"""Step 6: build the per-release Moonlight database (SQLite) holding ONLY what
Moonlight reads, from the 26.09 downloads, and measure it.

  python -I scripts/study_3_38/build_release_db.py <db_path>

Writes fixtures/local_copy_3_38/release_db_sizes.json (sizes and row counts).
The database itself is not committed. Rows keep the order the API gives
(ascending id of clinical_indication / clinical_target); the hash id is then
dropped and the order is kept as an integer.
"""
import gzip, json, os, pathlib, sqlite3, sys, time
import duckdb
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import LOCAL, EXTRACTS, REPO

db_path = pathlib.Path(sys.argv[1])
if db_path.exists():
    db_path.unlink()
O = f"{LOCAL}/output"
con = duckdb.connect()
P = lambda ds: f"read_parquet('{O}/{ds}/*.parquet')"
t0 = time.time()

def step(msg):
    print(f"[{time.time()-t0:5.0f}s] {msg}", flush=True)

# --- what Moonlight reads: the top 25 proteins of each disease -------------
con.execute(f"""create table top as
  select diseaseId, targetId, associationScore, rank from (
    select diseaseId, targetId, associationScore,
           row_number() over (partition by diseaseId order by associationScore desc, targetId) as rank
    from (select diseaseId, targetId, associationScore from {P('association_overall_indirect')})
  ) where rank <= 25""")
step("top 25 per disease")
con.execute(f"""create table top_kind as
  select d.diseaseId, d.targetId, d.aggregationValue as kind, d.associationScore as score
  from {P('association_by_datatype_indirect')} d
  join top t on t.diseaseId = d.diseaseId and t.targetId = d.targetId""")
step("evidence kinds of those")
con.execute(f"create table n_assoc as select count(*) n from {P('association_overall_indirect')}")

con.execute(f"""create table ind as
  select row_number() over (order by id) seq, drugId, diseaseId, maxClinicalStage, clinicalReportIds
  from {P('clinical_indication')}""")
con.execute(f"""create table tgt as
  select row_number() over (order by id) seq, drugId, targetId, clinicalReportIds
  from {P('clinical_target')} where targetId in (select targetId from top)""")
con.execute("""create table need_drug as
  select drugId id from ind union select drugId from tgt""")
con.execute(f"""create table drug as
  select id, name, maximumClinicalStage, parentId, childChemblIds from {P('drug_molecule')}
  where id in (select id from need_drug)
     or id in (select parentId from {P('drug_molecule')} where id in (select id from need_drug) and parentId is not null)
     or id in (select unnest(childChemblIds) from {P('drug_molecule')} where id in (select id from need_drug))""")
con.execute("""create table rep_need as
  select distinct r from (select unnest(clinicalReportIds) r from ind union all select unnest(clinicalReportIds) from tgt)""")
con.execute(f"""create table rep as
  select row_number() over (order by id) seq, id, url, clinicalStage, source from {P('clinical_report')}
  where id in (select r from rep_need)""")
step("tables built in DuckDB")

lite = sqlite3.connect(db_path)
lite.executescript("""
create table meta(key text primary key, value text);
create table disease(id text primary key, name text, description text, exact text, related text, narrow text, broad text, parents text, children text, therapeutic_areas text);
create table top_target(disease_id text, rank integer, target_id text, score real, primary key(disease_id, rank));
create table top_target_kind(disease_id text, target_id text, kind text, score real);
create table target(id text primary key, symbol text, name text, function_texts text);
create table drug(id text primary key, name text, max_stage text, parent_id text, children text);
create table drug_warning(drug_id text, warning_type text);
create table moa(drug_id text, action_type text, targets text);
create table report(seq integer primary key, url text, stage text, source text);
create table indication(seq integer primary key, drug_id text, disease_id text, stage text);
create table indication_report(indication_seq integer, report_seq integer);
create table target_drug(seq integer primary key, drug_id text, target_id text);
create table target_drug_report(target_drug_seq integer, report_seq integer);
""")
J = lambda v: json.dumps(list(v) if v is not None else [], ensure_ascii=False, separators=(",", ":"))
def put(table, rows, n):
    lite.executemany(f"insert into {table} values ({','.join('?'*n)})", rows)

put("meta", [("release", "26.09")], 2)
put("disease", [(i, nm, ds, J(s["hasExactSynonym"]), J(s["hasRelatedSynonym"]), J(s["hasNarrowSynonym"]),
                 J(s["hasBroadSynonym"]), J(pa), J(ch), J(ta)) for i, nm, ds, s, pa, ch, ta in con.execute(
    f"select id,name,description,synonyms,parents,children,therapeuticAreas from {P('disease')}").fetchall()], 10)
put("top_target", con.execute("select diseaseId,rank,targetId,associationScore from top order by 1,2").fetchall(), 4)
put("top_target_kind", con.execute("select diseaseId,targetId,kind,score from top_kind order by 1,2,3").fetchall(), 4)
put("target", [(i, a, b, J(c)) for i, a, b, c in con.execute(
    f"select id,approvedSymbol,approvedName,functionDescriptions from {P('target')} where id in (select targetId from top)").fetchall()], 4)
put("drug", [(i, n, s, p, J(c)) for i, n, s, p, c in con.execute("select * from drug").fetchall()], 5)
put("drug_warning", [(c, w) for ids, w in con.execute(
    f"select chemblIds, warningType from {P('drug_warning')}").fetchall() for c in ids
    if con.execute("select 1 from drug where id=?", [c]).fetchall()], 2)
put("moa", [(c, a, J(t)) for ids, a, t in con.execute(
    f"select chemblIds, actionType, targets from {P('drug_mechanism_of_action')}").fetchall() for c in ids
    if con.execute("select 1 from drug where id=?", [c]).fetchall()], 3)
put("report", con.execute("select seq,url,clinicalStage,source from rep order by seq").fetchall(), 4)
con.execute("create table rseq as select id, seq from rep")
put("indication", con.execute("select seq,drugId,diseaseId,maxClinicalStage from ind order by seq").fetchall(), 4)
put("indication_report", con.execute("select i.seq, r.seq from (select seq, unnest(clinicalReportIds) rid from ind) i join rseq r on r.id = i.rid order by 1,2").fetchall(), 2)
put("target_drug", con.execute("select seq,drugId,targetId from tgt order by seq").fetchall(), 3)
put("target_drug_report", con.execute("select t.seq, r.seq from (select seq, unnest(clinicalReportIds) rid from tgt) t join rseq r on r.id = t.rid order by 1,2").fetchall(), 2)
lite.commit()
step("SQLite filled")
lite.execute("vacuum")
lite.close()

# --- measure ---------------------------------------------------------------
size = db_path.stat().st_size
with open(db_path, "rb") as f, gzip.open(str(db_path) + ".gz", "wb", compresslevel=6) as g:
    while chunk := f.read(1 << 20):
        g.write(chunk)
gz = pathlib.Path(str(db_path) + ".gz").stat().st_size
lite = sqlite3.connect(db_path)
tables = {}
try:
    for name, nbytes in lite.execute("select name, sum(pgsize) from dbstat group by name"):
        tables[name] = nbytes
except sqlite3.Error:
    pass
counts = {t: lite.execute(f"select count(*) from {t}").fetchone()[0] for (t,) in lite.execute(
    "select name from sqlite_master where type='table'").fetchall()}
repo_files = {p: (REPO / "moonlight" / p).stat().st_size for p in ("trials.sqlite", "disease_search.sqlite")}
out = {"database_bytes": size, "database_gzip_bytes": gz, "rows": counts,
       "bytes_per_table_and_index": tables, "associations_in_indirect_overall": con.execute("select n from n_assoc").fetchone()[0],
       "repo_files_bytes": repo_files}
(EXTRACTS / "release_db_sizes.json").write_text(json.dumps(out, indent=1))
os.remove(str(db_path) + ".gz")
print(json.dumps({k: v for k, v in out.items() if k != "bytes_per_table_and_index"}, indent=1))
