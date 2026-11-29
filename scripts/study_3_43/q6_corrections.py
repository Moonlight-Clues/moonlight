"""Question 6: for each entry in moonlight/corrections.json that touches the 11 diseases, does ChEMBL have the
same error? "Same error" = ChEMBL lists the medicine for that disease at phase 4 (approved), the claim a card
would make. The pair is also looked up in the saved Open Targets answers.

  python -I scripts/study_3_43/q6_corrections.py
"""
import collections, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import EXTRACTS, REPO, S36
import ot_view, chembl_view


def main():
    drugs, rows = ot_view.load()
    ch = chembl_view.Chembl()
    keys = chembl_view.disease_keys()
    eleven = {d["id"] for d in json.loads((S36 / "diseases.json").read_text())}
    entries = json.loads((REPO / "moonlight" / "corrections.json").read_text())
    mine = [e for e in entries if e["disease_id"] in eleven]
    out, summ = [], collections.Counter()
    for e in mine:
        f, did = e["medicine_id"], e["disease_id"]
        regs = ch.family_regs(f)
        phases, types = [], set()
        for r in regs:
            for drugind, phase, mesh, efo, term in ch.ind.get(r, []):
                if (mesh and "MESH:" + mesh in keys.get(did, ())) or (efo and efo.replace("_", ":") in keys.get(did, ())):
                    phases.append(phase)
                    types |= {rt for rt, _, _ in ch.ind_refs.get(drugind, [])}
        best = max((p or 0) for p in phases) if phases else None
        if not regs:
            cat = "medicine not in ChEMBL"
        elif best is None:
            cat = "ChEMBL has no indication for this disease: error did not start in ChEMBL"
        elif best >= 4:
            cat = "ChEMBL lists it as approved: same error in ChEMBL"
        else:
            cat = "ChEMBL lists it, not approved: ChEMBL differs from the card"
        ot_stage, _ = ot_view.stage_of_family(rows.get(did, {}), ot_view.family_ids(drugs, f))
        summ[cat] += 1
        out.append({"id": e["id"], "medicine": f, "name": (drugs.get(f) or ch.mol.get(f) or {}).get("name"), "disease": did,
                    "note": e.get("note"), "label": e.get("label"), "chembl_phase": best, "chembl_ref_types": sorted(types),
                    "open_targets_stage": ot_stage, "category": cat})
    res = {"summary": {"entries_in_file": len(entries), "touching_the_11": len(mine), "by_disease": dict(collections.Counter(e["disease_id"] for e in mine)),
                       "categories": dict(summ),
                       "open_targets_approved_too": sum(1 for o in out if o["open_targets_stage"] == "APPROVAL")},
           "entries": out}
    (EXTRACTS / "q6_corrections.json").write_text(json.dumps(res, indent=1))
    print(res["summary"])


if __name__ == "__main__":
    main()
