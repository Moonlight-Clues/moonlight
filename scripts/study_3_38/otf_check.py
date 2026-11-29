"""Step 3 (proteins): can the live API's scores be rebuilt from view/association_otf?

  python -I scripts/study_3_38/otf_check.py <out.json>

view/association_otf holds one row per piece of evidence (disease, protein,
datasource, datatype, rowScore). The API adds them up when asked ("on the
fly"). Here the same sums are done with DuckDB for the 11 diseases:

  indirect : a disease's evidence = its own rows + rows of every disease in its
             "descendants" list (disease dataset)
  datasource score = sum(rowScore_i / i^2) over rows sorted high to low, / (pi^2/6)
  overall  = the same sum over all the datasource scores (each times its
             datasource weight), sorted high to low, / (pi^2/6)
  datatype = the same sum over the UNweighted datasource scores of that
             datatype, divided by sum(1/i^2) for i = 1..(number of datasources
             of the datatype that have evidence). Found by fitting the saved
             live answers: with one datasource it is that datasource's own
             score, and the weights are not used here.

and compares the 25 best proteins, their scores and evidence kinds with the
saved live answers (fixtures/staging_3_36/live/targets/). The weights tried are
printed in the output so the choice is visible.
"""
import collections, json, math, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import LOCAL, S36
import duckdb

out = pathlib.Path(sys.argv[1])
# usage: otf_check.py <out.json> [equal]   ("equal": every weight 1.0, to show the 0.2 weights matter)
# The weights come from fit_weights.py (best fit to the saved live answers); every other datasource 1.0.
WEIGHTS = {} if "equal" in sys.argv[2:] else {"europepmc": 0.2, "expression_atlas": 0.2, "impc": 0.2, "cancer_biomarkers": 0.5}
MAXHS = math.pi ** 2 / 6
con = duckdb.connect()
diseases = json.loads((S36 / "diseases.json").read_text())
desc = dict(con.execute(f"select id, descendants from read_parquet('{LOCAL}/output/disease/*.parquet')").fetchall())
con.execute("create table m(root varchar, member varchar)")
for d in diseases:
    for member in [d["id"]] + list(desc.get(d["id"]) or []):
        con.execute("insert into m values (?,?)", [d["id"], member])
con.execute("create table w(datasourceId varchar, weight double)")
for k, v in WEIGHTS.items():
    con.execute("insert into w values (?,?)", [k, v])
con.execute(f"""create table r as
  select m.root, o.targetId, o.datasourceId, o.datatypeId, o.rowScore
  from read_parquet('{LOCAL}/view/association_otf/*.parquet') o join m on o.diseaseId = m.member""")
con.execute(f"""create table ds as
  select root, targetId, datasourceId, datatypeId,
         sum(rowScore / (rn * rn)) / {MAXHS} as score
  from (select *, row_number() over (partition by root, targetId, datasourceId order by rowScore desc) rn from r)
  group by all""")
con.execute("""create table dsw as
  select ds.*, ds.score * coalesce(w.weight, 1.0) as wscore from ds left join w using (datasourceId)""")
con.execute("""create table kind as
  select root, targetId, datatypeId,
         sum(score / (rn * rn)) / (select sum(1.0 / (i * i)) from range(1, 1 + max(n)) t(i)) as score
  from (select *, row_number() over (partition by root, targetId, datatypeId order by score desc) rn,
               count(*) over (partition by root, targetId, datatypeId) n from dsw)
  group by all""")
con.execute(f"""create table overall as
  select root, targetId, sum(wscore / (rn * rn)) / {MAXHS} as score
  from (select *, row_number() over (partition by root, targetId order by wscore desc) rn from dsw)
  group by all""")

result = {"weights_other_datasources": 1.0, "weights": WEIGHTS, "diseases": {}}
for d in diseases:
    live = json.loads((S36 / "live/targets" / f"{d['id']}.json").read_text())["answer"]["data"]["disease"]["associatedTargets"]
    lrows = live["rows"]
    top = con.execute("select targetId, score from overall where root=? order by score desc, targetId limit 25", [d["id"]]).fetchall()
    n_assoc = con.execute("select count(*) from overall where root=?", [d["id"]]).fetchall()[0][0]
    kinds = {}
    for t, k, s in con.execute("select targetId, datatypeId, score from kind where root=?", [d["id"]]).fetchall():
        kinds.setdefault(t, {})[k] = s
    lids = [x["target"]["id"] for x in lrows]
    oids = [t for t, _ in top]
    om = dict(top)
    shared = [i for i in lids if i in om]
    lscore = {x["target"]["id"]: x["score"] for x in lrows}
    diffs = [abs(lscore[i] - om[i]) for i in shared]
    kind_equal = 0
    kind_names_equal = 0
    kind_close = 0
    kind_max = 0.0
    kind_only = collections.Counter()
    for x in lrows:
        t = x["target"]["id"]
        lk = {k["id"]: k["score"] for k in x["datatypeScores"]}
        ok = {k: v for k, v in kinds.get(t, {}).items() if v > 0}
        kind_names_equal += sorted(lk) == sorted(ok)
        for k in set(lk) - set(ok):
            kind_only[f"{k}: only in live"] += 1
        for k in set(ok) - set(lk):
            kind_only[f"{k}: only rebuilt"] += 1
        kind_equal += sorted(lk) == sorted(ok) and all(abs(lk[k] - ok[k]) < 1e-9 for k in lk)
        if sorted(lk) == sorted(ok):
            worst = max([abs(lk[k] - ok[k]) for k in lk] or [0.0])
            kind_max = max(kind_max, worst)
            kind_close += worst < 1e-4
    result["diseases"][d["id"]] = {
        "name": d["name"], "associated_live": live["count"], "associated_rebuilt": n_assoc,
        "top25_same_order": lids == oids, "top25_same_set": sorted(lids) == sorted(oids),
        "scores_equal_1e-9": sum(1 for x in diffs if x < 1e-9), "max_score_difference": max(diffs) if diffs else None,
        "compared": len(shared), "kinds_names_equal": kind_names_equal, "kinds_names_and_scores_equal_1e-9": kind_equal,
        "kinds_same_names_and_scores_within_1e-4": kind_close, "kinds_max_score_difference": kind_max, "kind_name_differences": dict(kind_only),
        "first_order_mismatch": next(({"position": n + 1, "live_protein": a, "rebuilt_protein": b,
                                        "live_score_of_live_protein": lscore[a], "live_score_of_rebuilt_protein": lscore.get(b),
                                        "rebuilt_score_of_live_protein": om.get(a), "rebuilt_score_of_rebuilt_protein": om[b]}
                                       for n, (a, b) in enumerate(zip(lids, oids)) if a != b), None),
        "scores_within_1e-4": sum(1 for x in diffs if x < 1e-4),
        "worst_proteins": sorted(((round(abs(lscore[i] - om[i]), 6), i) for i in shared), reverse=True)[:3]}
    print(d["id"], d["name"], result["diseases"][d["id"]], flush=True)
out.write_text(json.dumps(result, indent=1))
