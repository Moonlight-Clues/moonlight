"""Question 1: does ChEMBL list each medicine on the 11 pages for the page's disease, at what phase,
with what kind of reference? Compared with the saved Open Targets answers.

  python -I scripts/study_3_43/q1_indications.py
Writes fixtures/chembl_3_43/q1_indications.json (summary + every pair).

Pair = (medicine family on a card, the disease whose page shows the card).
 Open Targets side: the stage of the family's rows on that disease's own list (strongest form).
 ChEMBL side: indications of the family (parent and every molecule ChEMBL files under it) whose
   MeSH or EFO id is one of the page disease's ids (its own id and its MESH:/EFO: cross-references).
 Stage words are lined up as: APPROVAL=4, PHASE_3=3, PHASE_2=2, PHASE_1=1, EARLY_PHASE_1=0.5.
   OT words with no ChEMBL number (PHASE_2_3, PHASE_1_2, PHASE_4, UNKNOWN, IND, PRECLINICAL, WITHDRAWAL) are
   never "the same stage"; the pair table below shows each combination.
"""
import collections, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import EXTRACTS
import ot_view, chembl_view

# OT stage words that cover two ChEMBL phases: a ChEMBL number inside the range is "compatible"
RANGE = {"PHASE_1_2": (1.0, 2.0), "PHASE_2_3": (2.0, 3.0)}
STAGE_NUM = {"APPROVAL": 4.0, "PHASE_3": 3.0, "PHASE_2": 2.0, "PHASE_1": 1.0, "EARLY_PHASE_1": 0.5}
OT_KIND = {"DailyMed": "label", "FDA": "label", "EMA Human Drugs": "label", "PMDA": "label",
           "ClinicalTrials.gov": "trial", "ATC": "ATC"}
CH_KIND = {}  # filled from the data: see kind_of_chembl


def kind_of_chembl(ref_type):
    t = (ref_type or "").lower()
    if t in ("dailymed", "fda", "ema", "pmda", "hma", "emea") or "label" in t or "fda" in t or "ema" in t:
        return "label"
    if "clinicaltrial" in t or t == "ctgov":
        return "trial"
    if t == "atc":
        return "ATC"
    return "other"


def main():
    drugs, rows = ot_view.load()
    ch = chembl_view.Chembl()
    keys = chembl_view.disease_keys()
    cards = ot_view.page_cards()
    pairs = {}
    for did, section, fam, name in cards:
        pairs.setdefault((did, fam), {"disease": did, "medicine": fam, "name": name, "sections": []})["sections"].append(section)
    out, miss_in_chembl = [], 0
    for (did, fam), p in sorted(pairs.items()):
        ids = ot_view.family_ids(drugs, fam)
        ot_stage, ot_reports = ot_view.stage_of_family(rows.get(did, {}), ids)
        ot_kinds = sorted({OT_KIND.get(s, "other") for _, _, s in ot_reports})
        regs = ch.family_regs(fam)
        if not regs:
            miss_in_chembl += 1
        best, ch_refs, via = None, [], set()
        for r in regs:
            for drugind, phase, mesh, efo, term in ch.ind.get(r, []):
                hit = []
                if mesh and ("MESH:" + mesh) in keys.get(did, ()):
                    hit.append("mesh")
                if efo and efo.replace("_", ":") in keys.get(did, ()):
                    hit.append("efo")
                if hit:
                    via.update(hit)
                    best = phase if best is None or (phase or 0) > best else best
                    ch_refs += ch.ind_refs.get(drugind, [])
        ch_kinds = sorted({kind_of_chembl(rt) for rt, _, _ in ch_refs})
        compatible = in_both_same = False
        in_ot = ot_stage is not None
        in_ch = best is not None
        if in_ot and in_ch:
            cat = "same pair, same stage" if STAGE_NUM.get(ot_stage) == best else "same pair, different stage"
            compatible = cat == "same pair, same stage" or (ot_stage in RANGE and best in RANGE[ot_stage])
        elif in_ch:
            cat = "only in ChEMBL"
        elif in_ot:
            cat = "only in Open Targets"
        else:
            cat = "in neither"
        out.append({**p, "ot_stage": ot_stage, "chembl_phase": best, "category": cat, "stage_compatible": compatible, "mapped_by": sorted(via),
                    "ot_reference_kinds": ot_kinds, "chembl_reference_kinds": ch_kinds,
                    "chembl_ref_types": sorted({rt for rt, _, _ in ch_refs}),
                    "medicine_in_chembl": bool(regs)})

    groups = {"Approved": ("approved",), "In trials": ("being_studied", "more_in_trials", "new_in_trials"),
              "Folded: narrower / wider": ("narrower", "wider_group"), "New clues": ("new_clues",)}
    summary = {"pairs": len(out), "medicines_not_in_chembl": miss_in_chembl,
               "all": dict(collections.Counter(o["category"] for o in out)), "by_group": {}, "by_disease": {}}
    for g, secs in groups.items():
        sel = [o for o in out if set(o["sections"]) & set(secs)]
        summary["by_group"][g] = {"pairs": len(sel), **collections.Counter(o["category"] for o in sel)}
    for o in out:
        d = summary["by_disease"].setdefault(o["disease"], collections.Counter())
        d[o["category"]] += 1
    summary["by_disease"] = {k: dict(v) for k, v in summary["by_disease"].items()}
    summary["stage_pairs"] = {f"{o}|{c}": n for (o, c), n in collections.Counter(
        (x["ot_stage"], x["chembl_phase"]) for x in out if x["ot_stage"] and x["chembl_phase"] is not None).items()}
    summary["chembl_ref_types_seen"] = dict(collections.Counter(t for o in out for t in o["chembl_ref_types"]))
    summary["reference_kinds"] = {c: {"pairs": sum(1 for o in out if o["category"] == c),
                                      "ot_has_label": sum(1 for o in out if o["category"] == c and "label" in o["ot_reference_kinds"]),
                                      "chembl_has_label": sum(1 for o in out if o["category"] == c and "label" in o["chembl_reference_kinds"]),
                                      "ot_has_trial": sum(1 for o in out if o["category"] == c and "trial" in o["ot_reference_kinds"]),
                                      "chembl_has_trial": sum(1 for o in out if o["category"] == c and "trial" in o["chembl_reference_kinds"]),
                                      "ot_has_atc": sum(1 for o in out if o["category"] == c and "ATC" in o["ot_reference_kinds"]),
                                      "chembl_has_atc": sum(1 for o in out if o["category"] == c and "ATC" in o["chembl_reference_kinds"])}
                                  for c in set(o["category"] for o in out)}
    diff = [o for o in out if o["category"] == "same pair, different stage"]
    summary["different_stage_but_compatible_range"] = sum(1 for o in diff if o["stage_compatible"])
    summary["different_stage_ChEMBL_higher"] = sum(1 for o in diff if not o["stage_compatible"] and (o["chembl_phase"] or 0) > STAGE_NUM.get(o["ot_stage"], -1))
    summary["different_stage_ChEMBL_lower"] = sum(1 for o in diff if not o["stage_compatible"] and (o["chembl_phase"] or 0) < STAGE_NUM.get(o["ot_stage"], 99))
    summary["different_stage_OT_word_has_no_chembl_number"] = sum(1 for o in diff if not o["stage_compatible"] and o["ot_stage"] not in STAGE_NUM and o["ot_stage"] not in RANGE)
    summary["mapped_by"] = dict(collections.Counter(",".join(o["mapped_by"]) for o in out if o["mapped_by"]))
    (EXTRACTS / "q1_indications.json").write_text(json.dumps({"summary": summary, "pairs": out}, indent=1))
    print(json.dumps(summary["all"]), summary["pairs"])


if __name__ == "__main__":
    main()
