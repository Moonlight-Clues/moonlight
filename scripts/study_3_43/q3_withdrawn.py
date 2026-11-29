"""Question 3: ChEMBL's withdrawn flag and warnings against Open Targets' drugWarnings and moonlight/withdrawals.json.

  python -I scripts/study_3_43/q3_withdrawn.py
Per medicine family on the 11 pages. Open Targets: Moonlight's own _was_withdrawn over every form of the
family seen in the saved answers (a warning of type "Withdrawn" on the form, its parent or a tablet form).
ChEMBL: any molecule of the family (as ChEMBL files it) with withdrawn_flag = 1, or a drug_warning of type
"Withdrawn". Also, form by form, the set of warning types on each side.
"""
import collections, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import EXTRACTS, REPO
import ot_view, chembl_view


def main():
    drugs, rows = ot_view.load()
    ch = chembl_view.Chembl()
    fams = sorted({f for _, _, f, _ in ot_view.page_cards()})
    names = {f: n for _, _, f, n in ot_view.page_cards()}
    recs, summ = [], collections.Counter()
    for f in fams:
        ids = ot_view.family_ids(drugs, f)
        ot_w = any(ot_view.was_withdrawn(drugs[i]) is True for i in ids if i in drugs)
        regs = ch.family_regs(f)
        flag = any((ch.by_reg[r]["withdrawn_flag"] or 0) == 1 for r in regs)
        wtype = any((w["type"] or "").strip().lower() == "withdrawn" for r in regs for w in ch.warn.get(r, []))
        cat = f"Open Targets {'withdrawn' if ot_w else 'not withdrawn'} | ChEMBL flag {int(flag)} | ChEMBL warning {int(wtype)}"
        summ[cat] += 1
        recs.append({"medicine": f, "name": names[f], "ot_withdrawn": ot_w, "chembl_flag": flag, "chembl_warning_withdrawn": wtype,
                     "in_chembl": bool(regs), "pattern": cat})
    ot_any = sum(1 for r in recs if r["ot_withdrawn"])
    ch_any = sum(1 for r in recs if r["chembl_flag"] or r["chembl_warning_withdrawn"])
    both = sum(1 for r in recs if r["ot_withdrawn"] and (r["chembl_flag"] or r["chembl_warning_withdrawn"]))
    # form by form: warning types
    forms = collections.Counter()
    form_diffs = []
    for i, d in drugs.items():
        if i not in ch.mol:
            forms["form not in ChEMBL"] += 1
            continue
        ot_set = sorted({(w.get("warningType") or "").strip().lower() for w in d.get("drugWarnings") or []})
        ch_set = sorted({(w["type"] or "").strip().lower() for w in ch.warn.get(ch.mol[i]["molregno"], [])})
        if ot_set == ch_set:
            forms["same warning types"] += 1
        else:
            forms["different warning types"] += 1
            form_diffs.append({"form": i, "name": d.get("name"), "open_targets": ot_set, "chembl": ch_set})
    # family by family: the set of warning types on each side (ChEMBL: drug_warning rows, plus the black_box_warning flag)
    fam_types = collections.Counter()
    fam_type_diffs = []
    for f in fams:
        ids = ot_view.family_ids(drugs, f)
        regs = ch.family_regs(f)
        ot_set = sorted({(w.get("warningType") or "").strip().lower() for i in ids if i in drugs for w in drugs[i].get("drugWarnings") or []}
                        | {(w.get("warningType") or "").strip().lower() for i in ids if i in drugs
                           for x in [drugs[i].get("parentMolecule") or {}] + (drugs[i].get("childMolecules") or []) for w in x.get("drugWarnings") or []})
        ch_rows = sorted({(w["type"] or "").strip().lower() for r in regs for w in ch.warn.get(r, [])})
        flag_bb = any((ch.by_reg[r]["black_box"] or 0) == 1 for r in regs)
        ch_set = sorted(set(ch_rows) | ({"black box warning"} if flag_bb else set()))
        if ot_set == ch_set:
            fam_types["same warning types"] += 1
        else:
            fam_types["different warning types"] += 1
            fam_type_diffs.append({"medicine": f, "name": names[f], "open_targets": ot_set, "chembl_drug_warning_rows": ch_rows,
                                   "chembl_black_box_flag": flag_bb})
    # hand list
    hand = []
    for e in json.loads((REPO / "moonlight" / "withdrawals.json").read_text()):
        f = e["medicine_id"]
        regs = ch.family_regs(f)
        hand.append({"id": e["id"], "medicine": f, "name": names.get(f) or (ch.mol.get(f) or {}).get("name"), "disease": e["disease_id"],
                     "date": e["date"], "source": e["source"], "on_a_page": f in names,
                     "open_targets_withdrawn": any(ot_view.was_withdrawn(drugs[i]) is True for i in ot_view.family_ids(drugs, f) if i in drugs) if f in drugs else None,
                     "chembl_flag": any((ch.by_reg[r]["withdrawn_flag"] or 0) == 1 for r in regs),
                     "chembl_withdrawn_warning": any((w["type"] or "").strip().lower() == "withdrawn" for r in regs for w in ch.warn.get(r, [])),
                     "chembl_warning_types": sorted({w["type"] for r in regs for w in ch.warn.get(r, [])})})
    types = collections.Counter((w["type"] or "") for ws in ch.warn.values() for w in ws)
    out = {"summary": {"medicines": len(recs), "patterns": dict(summ), "open_targets_withdrawn": ot_any, "chembl_withdrawn_either": ch_any,
                       "both": both, "forms_compared": sum(forms.values()), "forms": dict(forms), "family_warning_types": dict(fam_types),
                       "family_warning_type_pairs": {f"OT {a} | ChEMBL {b}": n for (a, b), n in collections.Counter(
                           (tuple(d["open_targets"]), tuple(sorted(set(d["chembl_drug_warning_rows"]) | ({"black box warning"} if d["chembl_black_box_flag"] else set())))) for d in fam_type_diffs).items()}, "chembl_warning_types": dict(types),
                       "hand_entries": len(hand)},
           "medicines": [r for r in recs if r["ot_withdrawn"] or r["chembl_flag"] or r["chembl_warning_withdrawn"]],
           "form_warning_type_differences": form_diffs, "family_warning_type_differences": fam_type_diffs, "withdrawals_json": hand}
    (EXTRACTS / "q3_withdrawn.json").write_text(json.dumps(out, indent=1))
    print(out["summary"])


if __name__ == "__main__":
    main()
