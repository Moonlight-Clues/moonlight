"""Ticket HP-3. How the files in this folder were made (run 5 Dec 2026).

    python fixtures/one_search/make.py

Needs the built files, as the Dockerfile makes them (nothing over the network
here): moonlight/pages.sqlite, moonlight/moonlight_ot.sqlite (26.09) and
moonlight/medicines.sqlite.

names_cut.json.xz     A cut of the names /search reads (one_search.Names.build):
                      every page any of DA8's 100 names finds, with only the
                      other names that are one of those 100 names. Searching
                      the cut for a DA8 name gives the rows the whole set gives;
                      the script checks that before it writes.
da8_first_rows.csv    For each DA8 name: the ids DA8 accepts as the right page
                      (as tests/test_search_order_sr1.py reads them), the first
                      row /search gives (or the page it goes straight to), and
                      right = Y when that row is an accepted page. why_wrong is
                      written by hand and kept when the script is run again.
da8_right_count.txt   How many of the 100 are right.
da16_names.csv        DA16's 40 names and their type (30 medicines, 10 proteins), as
                      MP relayed them from DA16_report.md on 5 Dec. Written by hand.
da16_first_rows.csv   For each DA16 name: the first row /search gives. For a medicine,
                      right = Y when that row is a medicine page found by its whole
                      name (its own name or one of its forms' names). Proteins have no
                      pages yet: their first row is recorded, right is left empty.
da16_right_count.txt  How many of the 30 medicines are right.
"""

import csv
import json
import lzma
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
from moonlight import disease_page, medicine_page, one_search, ot_copy  # noqa: E402
from moonlight.disease_index import fold  # noqa: E402

DA8 = ROOT / "fixtures" / "search_da8.csv"
FIRST = HERE / "da8_first_rows.csv"
DA16 = HERE / "da16_names.csv"
FIRST16 = HERE / "da16_first_rows.csv"
COLUMNS = ["term", "accepted_ids", "first_kind", "first_id", "first_name", "right", "why_wrong"]


def accepted(row, id_of_slug):
    """The ids DA8 counts as the right page (tests/test_search_order_sr1.py)."""
    def id_of(url):
        return id_of_slug.get(url.rsplit("/disease/", 1)[-1]) if url else None
    found = set()
    if row["right_page"].split(" ")[0].count("_") == 1:
        found.add(row["right_page"].split(" ")[0])
    if row["right_home"] == "Y" and row["home_first_id"]:
        found.add(row["home_first_id"])
    if row["right_index"] == "Y" and id_of(row["index_first_url"]):
        found.add(id_of(row["index_first_url"]))
    return found


def full_names():
    addresses = json.loads((ROOT / "moonlight" / "addresses.json").read_text(encoding="utf-8"))
    names = one_search.Names.build(disease_page.Pages.open(ROOT / "moonlight" / "pages.sqlite"),
                                   ot_copy.Copy(ROOT / "moonlight" / "moonlight_ot.sqlite"),
                                   medicine_page.Medicines.open(ROOT / "moonlight" / "medicines.sqlite"),
                                   addresses["measurements"])
    assert names is not None, "the built files are missing"
    return names, {slug: disease_id for disease_id, slug in addresses["slugs"].items()}


def cut_of(names, terms):
    wanted = {fold(term) for term in terms}
    for term in terms:  # two names typed together: each one is looked up whole
        two = one_search._TWO_NAMES.fullmatch(term)
        wanted |= {fold(part) for part in (two.groups() if two else ()) if part}
    kept = {}
    for term in terms:
        for hit in names.search(term).rows:
            kept[(hit.entry.kind, hit.entry.id)] = hit.entry
    other, hidden = {}, {}
    for folded, found in names._whole.items():
        if folded not in wanted:
            continue
        for at, also, _step in found:
            entry = names.entries[at]
            if fold(entry.name) == folded:
                continue
            # A name is kept as the page spells it when shown; a hidden one only needs to fold the same.
            (other if also else hidden).setdefault((entry.kind, entry.id), []).append(also or folded)
    other, hidden = ([[k, i, sorted(n)] for (k, i), n in sorted(found.items())] for found in (other, hidden))
    short = [[s, names.entries[at].kind, names.entries[at].id] for s, at in sorted(names._short.items())
             if (names.entries[at].kind, names.entries[at].id) in kept]
    entries = [[e.kind, e.id, e.slug, e.name, int(e.listed), list(e.parents), int(e.measurement)]
               for _key, e in sorted(kept.items())]
    return {"release": "26.09", "entries": entries, "other_names": other, "hidden_names": hidden,
            "ids": [], "short_forms": short}


def names_from(cut):
    return one_search.Names(
        [one_search.Entry(e[0], e[1], e[2], e[3], listed=bool(e[4]), parents=tuple(e[5]), measurement=bool(e[6]))
         for e in cut["entries"]],
        other_names={(k, i): n for k, i, n in cut["other_names"]},
        hidden_names={(k, i): n for k, i, n in cut["hidden_names"]},
        ids={extra: (k, i) for extra, k, i in cut["ids"]},
        short_forms={s: (k, i) for s, k, i in cut["short_forms"]})


def main():
    rows = list(csv.DictReader(DA8.open(encoding="utf-8")))
    da16 = list(csv.DictReader(DA16.open(encoding="utf-8")))
    terms = [row["term"] for row in rows] + [row["term"] for row in da16]
    names, id_of_slug = full_names()
    cut = cut_of(names, terms)
    small = names_from(cut)
    for term in terms:  # the cut answers as the whole set does
        whole, part = names.search(term), small.search(term)
        assert [(h.entry, h.also) for h in whole.rows] == [(h.entry, h.also) for h in part.rows], term
    (HERE / "names_cut.json.xz").write_bytes(lzma.compress(
        json.dumps(cut, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")))
    why = {}
    if FIRST.is_file():
        why = {row["term"]: row["why_wrong"] for row in csv.DictReader(FIRST.open(encoding="utf-8"))}
    right = 0
    with FIRST.open("w", encoding="utf-8", newline="") as out:
        sheet = csv.DictWriter(out, COLUMNS, lineterminator="\n")
        sheet.writeheader()
        for row in rows:
            first = names.search(row["term"]).first
            ok = bool(first) and first.entry.id in accepted(row, id_of_slug)
            right += ok
            sheet.writerow({"term": row["term"], "accepted_ids": " ".join(sorted(accepted(row, id_of_slug))),
                            "first_kind": first.entry.kind if first else "", "first_id": first.entry.id if first else "",
                            "first_name": first.entry.name if first else "", "right": "Y" if ok else "N",
                            "why_wrong": "" if ok else why.get(row["term"], "")})
    (HERE / "da8_right_count.txt").write_text(f"{right}\n", encoding="utf-8")
    print(f"{len(cut['entries'])} pages in the cut; {right} of {len(rows)} DA8 names right")
    why = {}
    if FIRST16.is_file():
        why = {row["term"]: row["why_wrong"] for row in csv.DictReader(FIRST16.open(encoding="utf-8"))}
    right = 0
    with FIRST16.open("w", encoding="utf-8", newline="") as out:
        sheet = csv.DictWriter(out, ["term", "type", "first_kind", "first_id", "first_name", "right", "why_wrong"],
                               lineterminator="\n")
        sheet.writeheader()
        for row in da16:
            found = names.search(row["term"])
            first = found.first
            mark = ""
            if row["type"] == "medicine":
                ok = bool(found.exact) and first.entry.kind == "medicine"
                right += ok
                mark = "Y" if ok else "N"
            sheet.writerow({"term": row["term"], "type": row["type"], "first_kind": first.entry.kind if first else "",
                            "first_id": first.entry.id if first else "",
                            "first_name": first.entry.name if first else "", "right": mark,
                            "why_wrong": "" if mark == "Y" else why.get(row["term"], "")})
    (HERE / "da16_right_count.txt").write_text(f"{right}\n", encoding="utf-8")
    print(f"{right} of {sum(1 for row in da16 if row['type'] == 'medicine')} DA16 medicines right")


if __name__ == "__main__":
    main()
