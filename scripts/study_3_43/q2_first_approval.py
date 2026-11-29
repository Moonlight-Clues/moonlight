"""Question 2: ChEMBL's first_approval against moonlight/approval_years.json.

  python -I scripts/study_3_43/q2_first_approval.py
All 2,022 entries are compared (key = medicine family id, as Moonlight reads it), and then the same
for the main Approved cards of the 11 pages: a card with a year line, and a card with ChEMBL's year
but no entry. Writes fixtures/chembl_3_43/q2_first_approval.json (summary + every difference).
Which year is right is not decided here.
"""
import collections, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import EXTRACTS, REPO
import ot_view, chembl_view


def main():
    ch = chembl_view.Chembl()
    entries = json.loads((REPO / "moonlight" / "approval_years.json").read_text())
    rows, summary = [], collections.Counter()
    for mid, e in entries.items():
        m = ch.mol.get(mid)
        if m is None:
            cat, theirs = "medicine not in ChEMBL molecule_dictionary", None
        elif m["first_approval"] is None:
            cat, theirs = "ChEMBL has no year", None
        else:
            theirs = int(m["first_approval"])
            cat = "same year" if theirs == e["year"] else "different year"
        if cat == "different year":
            cat_dir = "ChEMBL earlier" if theirs < e["year"] else "ChEMBL later"
            summary[cat_dir] += 1
        summary[cat] += 1
        rows.append({"medicine": mid, "name": (m or {}).get("name"), "moonlight_year": e["year"], "moonlight_region": e.get("region"),
                     "chembl_year": theirs, "category": cat, "moonlight_source": e.get("source")})
    # the 11 pages: main Approved cards
    cards = [(d, f, n) for d, s, f, n in ot_view.page_cards() if s == "approved"]
    page = collections.Counter()
    page_rows = []
    for d, f, n in cards:
        e = entries.get(f)
        m = ch.mol.get(f)
        theirs = int(m["first_approval"]) if m and m["first_approval"] is not None else None
        if e and theirs is not None:
            cat = "same year" if e["year"] == theirs else "different year"
        elif e:
            cat = "Moonlight has a year, ChEMBL has none"
        elif theirs is not None:
            cat = "ChEMBL has a year, Moonlight has no entry"
        else:
            cat = "neither has a year"
        page[cat] += 1
        page_rows.append({"disease": d, "medicine": f, "name": n, "moonlight_year": (e or {}).get("year"), "chembl_year": theirs, "category": cat})
    out = {"summary": {"entries": len(entries), **dict(summary), "page_cards": len(cards), "page": dict(page),
                       "distinct_page_medicines": len({f for _, f, _ in cards}),
                       "entries_for_page_medicines": len({f for _, f, _ in cards if f in entries}),
                       "regions": dict(collections.Counter(e.get("region") for e in entries.values()))},
           "differences": [r for r in rows if r["category"] != "same year"],
           "page_differences": [r for r in page_rows if r["category"] not in ("same year", "neither has a year")]}
    (EXTRACTS / "q2_first_approval.json").write_text(json.dumps(out, indent=1))
    print(out["summary"])


if __name__ == "__main__":
    main()
