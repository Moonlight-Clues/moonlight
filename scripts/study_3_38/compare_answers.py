"""Step 3: for the 11 diseases, the answers built from the local files compared
with the live answers, question by question.

  python -I scripts/study_3_38/compare_answers.py <live_answers_dir> <out.json> [output]

Live side: the answers saved in fixtures/staging_3_36/live/ (branch
ccr-7ead4a40-t4kd5c, extracted to $S36) where they exist; the proteins that
folder does not hold come from <live_answers_dir>, recorded by run_pages.py.
Local side: LocalOT over the 26.09 downloads in $OT_LOCAL.
"""
import collections, glob, json, os, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import LOCAL, REPO, S36
sys.path.insert(0, str(REPO))
from local_ot import LocalOT
from moonlight import fetch, protein

live_dir, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
# third argument "output": proteins from the precomputed output/association_*_indirect datasets
L = LocalOT(str(LOCAL), association="output" if "output" in sys.argv[3:] else "otf")
diseases = json.loads((S36 / "diseases.json").read_text())


def saved(kind, name):
    j = json.loads((S36 / "live" / kind / name).read_text())
    return j["request"], j["answer"]["data"]


def withdrawn_ids(rows):
    return sorted(r["drug"]["id"] for r in rows if fetch._was_withdrawn(r["drug"]))


def report_key(r):
    return (r["url"], r.get("clinicalStage"), r.get("source"))


result = {}
for d in diseases:
    did = d["id"]
    r = {"name": d["name"]}
    # --- disease record, family ---------------------------------------
    req, live = saved("disease", f"{did}.json")
    r["disease_record_identical"] = live == L.send(req)["data"]
    req, live = saved("family", f"{did}.json")
    r["family_identical"] = live == L.send(req)["data"]

    # --- the disease's own medicine list ------------------------------
    req, live = saved("disease_drugs", f"{did}.ask1.json")
    lrows = live["disease"]["drugAndClinicalCandidates"]["rows"]
    lrows2 = saved("disease_drugs", f"{did}.ask2.json")[1]["disease"]["drugAndClinicalCandidates"]["rows"]
    orows = L.send(req)["data"]["disease"]["drugAndClinicalCandidates"]["rows"]
    lb = {x["drug"]["id"]: x for x in lrows}
    ob = {x["drug"]["id"]: x for x in orows}
    both = [k for k in lb if k in ob]
    r["list"] = {
        "rows_live": len(lrows), "rows_local": len(orows),
        "live_ask1_equals_ask2": lrows == lrows2,
        "rows_only_in_live": sorted(set(lb) - set(ob)), "rows_only_in_local": sorted(set(ob) - set(lb)),
        "row_order_identical": [x["drug"]["id"] for x in lrows] == [x["drug"]["id"] for x in orows],
        "stage_for_disease_same": sum(lb[k]["maxClinicalStage"] == ob[k]["maxClinicalStage"] for k in both),
        "stage_any_disease_same": sum(lb[k]["drug"]["maximumClinicalStage"] == ob[k]["drug"]["maximumClinicalStage"] for k in both),
        "reports_total_live": sum(len(x["clinicalReports"]) for x in lrows),
        "reports_total_local": sum(len(x["clinicalReports"]) for x in orows),
        "report_lists_identical_in_order": sum(
            [report_key(a) for a in lb[k]["clinicalReports"]] == [report_key(a) for a in ob[k]["clinicalReports"]] for k in both),
        "forms_same (parent + tablet forms)": sum(
            lb[k]["drug"]["parentMolecule"] == ob[k]["drug"]["parentMolecule"]
            and lb[k]["drug"]["childMolecules"] == ob[k]["drug"]["childMolecules"] for k in both),
        "rows_identical_all_fields": sum(lb[k] == ob[k] for k in both),
        "approved_rows_live": sum(x["maxClinicalStage"] == "APPROVAL" for x in lrows),
        "approved_rows_local": sum(x["maxClinicalStage"] == "APPROVAL" for x in orows),
        "withdrawal_report_rows_live": sum(any(a.get("clinicalStage") == "WITHDRAWAL" for a in x["clinicalReports"]) for x in lrows),
        "withdrawal_report_rows_local": sum(any(a.get("clinicalStage") == "WITHDRAWAL" for a in x["clinicalReports"]) for x in orows),
    }
    # --- withdrawn warnings --------------------------------------------
    wl, wo = withdrawn_ids(lrows), withdrawn_ids(orows)
    r["withdrawn_warnings"] = {
        "rows_flagged_live": len(wl), "rows_flagged_local": len(wo), "same_rows": wl == wo,
        "warning_lists_identical": sum(lb[k]["drug"]["drugWarnings"] == ob[k]["drug"]["drugWarnings"] for k in both),
        "only_live": sorted(set(wl) - set(wo)), "only_local": sorted(set(wo) - set(wl)),
    }

    # --- top 25 proteins, scores, kinds, descriptions -------------------
    req, live = saved("targets", f"{did}.json")
    lt = live["disease"]["associatedTargets"]
    ot = L.send(req)["data"]["disease"]["associatedTargets"]
    lids = [x["target"]["id"] for x in lt["rows"]]
    oids = [x["target"]["id"] for x in ot["rows"]]
    lm = {x["target"]["id"]: x for x in lt["rows"]}
    om = {x["target"]["id"]: x for x in ot["rows"]}
    shared = [i for i in lids if i in om]
    kinds_same = sum({k["id"]: k["score"] for k in lm[i]["datatypeScores"]} == {k["id"]: k["score"] for k in om[i]["datatypeScores"]} for i in shared)
    kinds_order = sum([k["id"] for k in lm[i]["datatypeScores"]] == [k["id"] for k in om[i]["datatypeScores"]] for i in shared)
    diffs = [abs(lm[i]["score"] - om[i]["score"]) for i in shared]
    r["proteins"] = {
        "count_all_associated_live": lt["count"], "count_all_associated_local": ot["count"],
        "top25_ids_live_equal_local_in_order": lids == oids,
        "top25_same_set": sorted(lids) == sorted(oids),
        "scores_exactly_equal": sum(lm[i]["score"] == om[i]["score"] for i in shared),
        "max_score_difference": max(diffs) if diffs else None,
        "evidence_kinds_and_scores_equal": kinds_same, "evidence_kinds_same_order": kinds_order,
        "therapeutic_areas_same": live["disease"]["therapeuticAreas"] == ot.get("therapeuticAreas", None)
        if False else live["disease"]["therapeuticAreas"] == L._targets(did, 1)["therapeuticAreas"],
        "evidence_kind_ids_live": sorted({k["id"] for i in lids for k in lm[i]["datatypeScores"]}),
        "evidence_kind_ids_local": sorted({k["id"] for i in oids for k in om[i]["datatypeScores"]}),
        "descriptions_equal": sum(lm[i]["target"] == om[i]["target"] for i in shared),
        "sentence_equal": sum(protein.sentence(lm[i]["target"]["functionDescriptions"])
                              == protein.sentence(om[i]["target"]["functionDescriptions"]) for i in shared),
        "compared": len(shared),
    }
    result[did] = r
    print(did, d["name"], flush=True)

# --- the batched "which medicines are these?" question (fetch_drug_facts) -----
batched = {"files": 0, "drugs": 0, "identical": 0}
for path in sorted(glob.glob(str(S36 / "live" / "batched_drugs" / "*.json"))):
    j = json.loads(open(path).read())
    mine = L.send(j["request"])["data"]
    batched["files"] += 1
    for key, live_drug in j["answer"]["data"].items():
        batched["drugs"] += 1
        batched["identical"] += live_drug == mine[key]
result["_batched_drugs"] = batched

# --- mechanisms of action, over every protein the 11 pages needed --------
moa = collections.Counter()
seen = set()
for p in sorted(glob.glob(str(live_dir / "*.json"))):
    data = (json.loads(open(p).read()).get("data") or {})
    t = data.get("target")
    if not (t and "drugAndClinicalCandidates" in t) or t["id"] in seen:
        continue
    seen.add(t["id"])
    local = L.send({"query": "query TargetDrugs", "variables": {"targetId": t["id"]}})["data"]["target"][
        "drugAndClinicalCandidates"]["rows"]
    lm = {x["drug"]["id"]: x["drug"] for x in t["drugAndClinicalCandidates"]["rows"]}
    for x in local:
        k = x["drug"]["id"]
        moa["medicine_rows"] += 1
        moa["moa_rows_identical_in_order"] += lm[k]["mechanismsOfAction"] == x["drug"]["mechanismsOfAction"]
        moa["action_types_same"] += (sorted({m["actionType"] for m in lm[k]["mechanismsOfAction"]["rows"]})
                                     == sorted({m["actionType"] for m in x["drug"]["mechanismsOfAction"]["rows"]}))
        moa["indications_same_set"] += (sorted(map(json.dumps, lm[k]["indications"]["rows"]))
                                        == sorted(map(json.dumps, x["drug"]["indications"]["rows"])))
        moa["indications_same_order"] += lm[k]["indications"] == x["drug"]["indications"]
result["_mechanisms_of_action"] = {"proteins": len(seen), **moa}
out.write_text(json.dumps(result, indent=1))
print("done")
