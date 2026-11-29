"""Question 4: ChEMBL's parent / salt table (molecule_hierarchy) against the families Open Targets gives,
and against moonlight/salt_parents.json.

  python -I scripts/study_3_43/q4_families.py
Open Targets side: for each family on the 11 pages, every form seen in the saved answers with the
parentMolecule and childMolecules the API sent. ChEMBL side: molecule_hierarchy.parent_molregno.
"""
import collections, json, sys, pathlib
import duckdb
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import EXTRACTS, REPO, OT_LOCAL
import ot_view, chembl_view


def main():
    drugs, rows = ot_view.load()
    ch = chembl_view.Chembl()
    # Open Targets' drug_molecule (the same 26.09 data the API serves) fills the forms the saved answers never mention
    ot_table = {i: (p, c) for i, p, c in duckdb.sql(
        f"select id, parentId, childChemblIds from read_parquet('{OT_LOCAL}/output/drug_molecule/*.parquet')").fetchall()}
    fams = sorted({f for _, _, f, _ in ot_view.page_cards()})
    forms = collections.Counter()
    form_diffs = []
    fam_c = collections.Counter()
    fam_diffs = []
    extras = collections.Counter()
    for f in fams:
        ids = ot_view.family_ids(drugs, f)
        # per form
        for i in sorted(ids):
            d = drugs.get(i)
            if i not in ch.mol:
                forms["form not in ChEMBL"] += 1
                continue
            if d is None and i not in ot_table:
                forms["form not in Open Targets"] += 1
                continue
            ot_parent = (d.get("parentMolecule") or {}).get("id") if d is not None else ot_table[i][0]
            d = d or {"name": ch.mol[i]["name"]}
            ch_parent = ch.parent_id(i)
            ch_parent_eff = None if ch_parent in (None, i) else ch_parent
            if ot_parent == ch_parent_eff:
                forms["same parent" if ot_parent else "same: no parent in both"] += 1
            else:
                kind = ("Open Targets gives no parent, ChEMBL does" if ot_parent is None else
                        "Open Targets gives a parent, ChEMBL does not" if ch_parent_eff is None else "different parents")
                forms[kind] += 1
                form_diffs.append({"form": i, "name": d.get("name"), "family_on_page": f, "kind": kind,
                                   "open_targets_parent": ot_parent, "chembl_parent": ch_parent_eff})
        # per family: children sets
        top = drugs.get(f)
        ot_children = {c["id"] for c in (top or {}).get("childMolecules") or []} | {
            i for i, x in drugs.items() if (x.get("parentMolecule") or {}).get("id") == f}
        reg = ch.reg(f)
        ch_children = {ch.by_reg[r]["id"] for r in ch.children.get(reg, [])} if reg else set()
        if reg is None:
            fam_c["family head not in ChEMBL"] += 1
        elif ot_children == ch_children:
            fam_c["same tablet forms"] += 1
        else:
            kind = ("only Open Targets has extra forms" if ot_children > ch_children else
                    "only ChEMBL has extra forms" if ch_children > ot_children else "each has forms the other lacks")
            fam_c[kind] += 1
            extra = sorted(ch_children - ot_children)
            for e in extra:
                where = ("molecule has no record in Open Targets drug_molecule" if e not in ot_table else
                         "Open Targets lists it with the same parent, but not under the parent's childMolecules" if ot_table[e][0] == f else
                         "Open Targets gives it no parent" if not ot_table[e][0] else "Open Targets gives it another parent")
                extras[where] += 1
            fam_diffs.append({"family": f, "name": (top or {}).get("name"), "kind": kind,
                              "only_open_targets": sorted(ot_children - ch_children), "only_chembl": extra})
    hand = []
    for salt, e in json.loads((REPO / "moonlight" / "salt_parents.json").read_text()).items():
        d = drugs.get(salt)
        ch_parent = ch.parent_id(salt)
        reg = ch.reg(salt)
        row = ("no molecule_hierarchy row" if reg is None or reg not in ch.parent else
               "its own parent (no salt link)" if ch.parent[reg] == reg else "a different parent")
        hand.append({"id": e["id"], "salt": salt, "salt_name": (d or ch.mol.get(salt) or {}).get("name"), "hand_parent": e["parent"],
                     "hand_parent_name": e["parent_name"], "salt_in_chembl": salt in ch.mol, "chembl_hierarchy_says_salt_is": row, "hand_parent_in_chembl": e["parent"] in ch.mol,
                     "hand_parent_chembl_children": sorted(ch.by_reg[r]["id"] for r in ch.children.get(ch.reg(e["parent"]), [])), "chembl_parent": None if ch_parent == salt else ch_parent,
                     "agrees_with_chembl": (None if ch_parent == salt else ch_parent) == e["parent"],
                     "open_targets_parent": ((d or {}).get("parentMolecule") or {}).get("id"),
                     "salt_in_saved_answers": d is not None})
    out = {"summary": {"families": len(fams), "forms": dict(forms), "forms_compared": sum(forms.values()), "families_children": dict(fam_c), "chembl_only_children_by_open_targets_status": dict(extras),
                       "hand_entries": len(hand), "hand_agree_with_chembl": sum(1 for h in hand if h["agrees_with_chembl"])},
           "form_differences": form_diffs, "family_differences": fam_diffs, "salt_parents_json": hand}
    (EXTRACTS / "q4_families.json").write_text(json.dumps(out, indent=1))
    print(out["summary"])


if __name__ == "__main__":
    main()
