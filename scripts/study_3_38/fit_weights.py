"""Step 3 (proteins): which datasource weights make view/association_otf add up to
the live overall scores? A plain search, kept so the choice can be checked.

  python -I scripts/study_3_38/fit_weights.py <out.json>

Three proteins whose live overall score was off with the first guess (the
weights 0.2 for europepmc, expression_atlas, impc; 1.0 for the rest) are used:
ABL1 and KIT for chronic myeloid leukemia, ENSG00000159339 for rheumatoid
arthritis. Each datasource named below is tried at 0.2, 0.5 and 1.0. The four
best sets and their summed error are saved.
"""
import itertools, json, math, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import LOCAL, S36
import duckdb

out = pathlib.Path(sys.argv[1])
con = duckdb.connect()
M = math.pi ** 2 / 6


def hs(values):
    values = sorted(values, reverse=True)
    return sum(s / (i + 1) ** 2 for i, s in enumerate(values)) / M


cases = []
for did, target in [("MONDO_0011996", "ENSG00000097007"), ("MONDO_0011996", "ENSG00000157404"),
                    ("MONDO_0008383", "ENSG00000159339")]:
    desc = con.execute(f"select descendants from read_parquet('{LOCAL}/output/disease/*.parquet') where id='{did}'").fetchall()[0][0]
    ids = ",".join(repr(i) for i in [did] + list(desc))
    live = [x for x in json.loads((S36 / "live/targets" / f"{did}.json").read_text())["answer"]["data"]["disease"]["associatedTargets"]["rows"]
            if x["target"]["id"] == target][0]["score"]
    rows = con.execute(f"select datasourceId,rowScore from read_parquet('{LOCAL}/view/association_otf/*.parquet') "
                       f"where targetId='{target}' and diseaseId in ({ids})").fetchall()
    by = {}
    for ds, s in rows:
        by.setdefault(ds, []).append(s)
    cases.append(({k: hs(v) for k, v in by.items()}, live, {"disease": did, "protein": target}))
names = ["cancer_gene_census", "eva_somatic", "uniprot_literature", "cancer_biomarkers", "eva",
         "clinical_precedence", "gwas_credible_sets", "impc", "expression_atlas", "europepmc"]
best = []
for combo in itertools.product([0.2, 0.5, 1.0], repeat=len(names)):
    W = dict(zip(names, combo))
    err = sum(abs(hs([v * W.get(k, 1) for k, v in dss.items()]) - live) for dss, live, _ in cases)
    best.append((err, W))
best.sort(key=lambda x: x[0])
out.write_text(json.dumps({"proteins": [c[2] for c in cases], "datasources_tried": names, "values_tried": [0.2, 0.5, 1.0],
                           "best": [{"summed_error": e, "weights": W} for e, W in best[:4]]}, indent=1))
for e, W in best[:4]:
    print(round(e, 6), W)
