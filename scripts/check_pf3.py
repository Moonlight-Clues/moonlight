"""Ticket PF3. Report only: what PF3's rule (moonlight/symptom_terms.py) takes out of the three lists.

    python scripts/check_pf3.py [--pages moonlight/pages.sqlite] [--medicines moonlight/medicines.sqlite]
                                [--proteins moonlight/proteins.sqlite] [--table]

Reads built databases (read-only) and prints:

    terms left out    HP_ diseases taken out of at least one row of the three lists
    rows removed      (a) the protein pages' "Diseases linked to it", main list and Wide groups box,
                      (b) the protein pages' New clue rows (one per protein and disease),
                      (c) the medicine pages' New clue rows (one per full medicine page and disease)

and, with --table, one line per term left out: id, level, a main, a wide, b, c, name. It also says how
many terms the keep list holds back, how many pages are left with nothing in the lists the rule touches, and
how many protein pages are left with nothing at all.
It changes nothing and asks no network, so NB or MAIN can run it on any build.
"""

import argparse
import collections
import json
import pathlib
import sqlite3
import sys
from typing import Dict, List, Optional

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from moonlight import symptom_terms  # noqa: E402

DEFAULT = {name: ROOT / "moonlight" / f"{name}.sqlite" for name in ("pages", "medicines", "proteins")}
PARTS = ("a_main", "a_wide", "b", "c")


def _ro(path: pathlib.Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{pathlib.Path(path).resolve().as_uri()}?mode=ro", uri=True)


def count(pages: pathlib.Path, medicines: pathlib.Path, proteins: pathlib.Path) -> dict:
    lite = _ro(pages)
    page = {i: (level, name) for i, level, name in
            lite.execute("select id, level, name from page where slug is not null")}
    lite.close()

    removed: Dict[str, collections.Counter] = collections.defaultdict(collections.Counter)  # term -> part -> rows
    held: Dict[str, collections.Counter] = collections.defaultdict(collections.Counter)  # kept terms' rows
    emptied = {"protein_diseases": 0, "protein_clues": 0, "medicine_clues": 0, "protein_pages": 0}
    left: Dict[str, collections.Counter] = collections.defaultdict(collections.Counter)  # protein -> rows left

    def tally(disease_id: str, part: str) -> bool:
        """True when the row stays. Counts a row the rule removes, and a row the keep list holds."""
        level = page[disease_id][0] if disease_id in page else None
        if symptom_terms.shown(disease_id, level):
            if disease_id.startswith(symptom_terms.PREFIX) and level != symptom_terms.LISTED:
                held[disease_id][part] += 1
            return True
        removed[disease_id][part] += 1
        return False

    lite = _ro(proteins)
    diseases: Dict[str, List[tuple]] = collections.defaultdict(list)
    for protein_id, disease_id, wide in lite.execute("select protein_id, disease_id, wide from protein_disease"):
        diseases[protein_id].append((disease_id, wide))
    for protein_id, rows in diseases.items():
        kept = [tally(d, "a_wide" if wide else "a_main") for d, wide in rows if d in page]
        left[protein_id]["diseases"] += sum(kept)
        if kept and not any(kept):
            emptied["protein_diseases"] += 1
    clues: Dict[str, List[str]] = collections.defaultdict(list)
    for protein_id, disease_id in lite.execute("select protein_id, disease_id from protein_clue"):
        clues[protein_id].append(disease_id)
    for protein_id, rows in clues.items():
        kept = [tally(d, "b") for d in rows if d in page]
        left[protein_id]["clues"] += sum(kept)
        if kept and not any(kept):
            emptied["protein_clues"] += 1
    for protein_id, in lite.execute("select distinct protein_id from protein_medicine"):
        left[protein_id]["medicines"] += 1
    emptied["protein_pages"] = sum(1 for (protein_id,) in lite.execute("select id from protein")
                                   if not any(left[protein_id].values()))
    lite.close()

    lite = _ro(medicines)
    for (text,) in lite.execute("select clues from medicine where page = 'full'"):
        rows = [c for c in json.loads(text) if c.get("disease_slug")]
        kept = []
        for c in rows:
            level = c.get("disease_level")
            if symptom_terms.shown(c["disease_id"], level):
                if c["disease_id"].startswith(symptom_terms.PREFIX) and level != symptom_terms.LISTED:
                    held[c["disease_id"]]["c"] += 1
                kept.append(True)
            else:
                removed[c["disease_id"]]["c"] += 1
                kept.append(False)
        if kept and not any(kept):
            emptied["medicine_clues"] += 1
    lite.close()

    totals = {part: sum(c[part] for c in removed.values()) for part in PARTS}
    table = [{"id": i, "level": page.get(i, (None, ""))[0], "name": page.get(i, (None, ""))[1],
              **{part: removed[i][part] for part in PARTS}} for i in sorted(removed)]
    return {"terms": len(removed), "rows": sum(totals.values()), "totals": totals, "table": table,
            "kept_terms": len(held), "kept_rows": sum(sum(c.values()) for c in held.values()),
            "kept_absent": sorted(symptom_terms.kept() - set(page)), "emptied": emptied}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name, path in DEFAULT.items():
        parser.add_argument(f"--{name}", type=pathlib.Path, default=path)
    parser.add_argument("--table", action="store_true", help="print the per-term table too")
    args = parser.parse_args(argv)
    for name in DEFAULT:
        if not getattr(args, name).is_file():
            print(f"check_pf3: {getattr(args, name)} is missing", file=sys.stderr)
            return 2
    found = count(args.pages, args.medicines, args.proteins)
    t = found["totals"]
    print(f"Terms left out: {found['terms']:,}")
    print(f"List rows removed: {found['rows']:,}")
    print(f"  (a) main list {t['a_main']:,}, Wide groups {t['a_wide']:,}")
    print(f"  (b) protein New clues {t['b']:,}")
    print(f"  (c) medicine New clues {t['c']:,}")
    print(f"Keep list: {len(symptom_terms.kept())} signed rows; {found['kept_terms']} unlisted terms held in "
          f"{found['kept_rows']:,} rows; not on any page: {', '.join(found['kept_absent']) or 'none'}")
    e = found["emptied"]
    print(f"Left with no row: {e['protein_diseases']} proteins' disease lists, {e['protein_clues']} proteins' "
          f"New clues, {e['medicine_clues']} medicines' New clues")
    print(f"Protein pages left with nothing in any list (no disease, no medicine, no New clue): {e['protein_pages']}")
    if args.table:
        print("id\tlevel\ta_main\ta_wide\tb\tc\tname")
        for row in found["table"]:
            print(f"{row['id']}\t{row['level']}\t{row['a_main']}\t{row['a_wide']}\t{row['b']}\t{row['c']}\t{row['name']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
