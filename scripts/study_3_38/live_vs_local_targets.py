"""Step 3 (medicine lists, per protein): every live answer to "which medicines
act on this protein?" recorded by run_pages.py, compared with the local answer.

  python -I scripts/study_3_38/live_vs_local_targets.py <live_answers_dir> <out.json> [--reask N]

For each protein: live rows vs local rows, how many differ, report totals.
With --reask N, each protein whose kept live answer differs is asked live N
more times, to show whether live gives the same answer twice.
"""
import collections, glob, json, os, pathlib, sys, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import LOCAL, REPO
sys.path.insert(0, str(REPO))
from local_ot import LocalOT
from moonlight import fetch

live_dir, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
reask = int(sys.argv[sys.argv.index("--reask") + 1]) if "--reask" in sys.argv else 0
L = LocalOT(str(LOCAL))


def reports(rows):
    return sum(len(r["clinicalReports"]) for r in rows)


answers = collections.defaultdict(list)  # protein -> [rows per ask]
for path in sorted(glob.glob(str(live_dir / "*.json"))):
    data = json.loads(open(path).read()).get("data") or {}
    t = data.get("target")
    if t and "drugAndClinicalCandidates" in t:
        answers[t["id"]].append(t["drugAndClinicalCandidates"]["rows"])

result = {"proteins": len(answers), "identical": 0, "differ": []}
for target, asks in sorted(answers.items()):
    local = L.send({"query": "query TargetDrugs", "variables": {"targetId": target}})["data"]["target"][
        "drugAndClinicalCandidates"]["rows"]
    kept = max(asks, key=reports)  # Moonlight keeps the answer with the most reports
    if kept == local:
        result["identical"] += 1
        continue
    live_by, local_by = {r["drug"]["id"]: r for r in kept}, {r["drug"]["id"]: r for r in local}
    rows_differ = sum(1 for k in live_by if k in local_by and live_by[k] != local_by[k])
    entry = {"protein": target, "asks_recorded": len(asks), "live_rows": len(kept), "local_rows": len(local),
             "live_reports_kept": reports(kept), "live_reports_per_ask": [reports(a) for a in asks],
             "local_reports": reports(local), "rows_only_in_live": sorted(set(live_by) - set(local_by)),
             "rows_only_in_local": sorted(set(local_by) - set(live_by)), "rows_with_different_content": rows_differ}
    links = []  # only where the totals match: the reports are the same, so differing links are compared one to one
    for k in live_by if reports(kept) == reports(local) else []:
        if k in local_by:
            a, b = [r["url"] for r in live_by[k]["clinicalReports"]], [r["url"] for r in local_by[k]["clinicalReports"]]
            for x, y in zip(a, b):
                if x != y:
                    links.append({"medicine": k, "live_link": x, "file_link": y,
                                  "live_characters_not_in_file_link": sorted(set(x) - set(y)),
                                  "file_characters_not_in_live_link": sorted(set(y) - set(x))})
    entry["links_that_differ"] = links[:3]
    entry["links_that_differ_count"] = len(links)
    if reask:
        import requests
        body = {"query": fetch.TARGET_DRUGS_QUERY, "variables": {"targetId": target}}
        again = []
        for _ in range(reask):
            rows = requests.post(fetch.URL, json=body, timeout=60).json()["data"]["target"][
                "drugAndClinicalCandidates"]["rows"]
            again.append(reports(rows))
            time.sleep(1)
        entry["live_reports_fresh_asks"] = again
    result["differ"].append(entry)
    print(entry, flush=True)
out.write_text(json.dumps(result, indent=1))
print(result["proteins"], "proteins;", result["identical"], "identical;", len(result["differ"]), "differ")
