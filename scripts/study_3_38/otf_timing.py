"""Step 6 (build cost): how long does it take to add up view/association_otf for a
disease, the way LocalOT does it? A seeded random sample of diseases that have
associations is timed; the full-run time is the mean times the number of
diseases (a plain multiplication, not a measurement of a full run).

  python -I scripts/study_3_38/otf_timing.py <out.json> [sample_size=150]
"""
import json, pathlib, random, sys, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import LOCAL
from local_ot import LocalOT
import duckdb

out = pathlib.Path(sys.argv[1])
n = int(sys.argv[2]) if len(sys.argv) > 2 else 150
L = LocalOT(str(LOCAL))
ids = [r[0] for r in duckdb.sql(
    f"select distinct diseaseId from read_parquet('{LOCAL}/output/association_overall_indirect/*.parquet') order by 1").fetchall()]
random.Random(38).shuffle(ids)
times = []
for d in ids[:n]:
    if d not in L.disease:
        continue
    t = time.time()
    L._targets_otf(d, 25)
    times.append(time.time() - t)
mean = sum(times) / len(times)
res = {"diseases_with_associations": len(ids), "sample": len(times), "mean_seconds_per_disease": mean,
       "max_seconds": max(times), "full_run_hours_if_one_by_one": mean * len(ids) / 3600}
out.write_text(json.dumps(res, indent=1))
print(res)
