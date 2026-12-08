"""Ticket 3D1. Run on main (without 3D1) to pin main's protein pages:

    python tests/3d1/make_before.py

It draws four protein pages of the small test site (tests/med3/helper.py) exactly as
tests/test_shape3d_3d1.py draws them, and writes their SHA-256 to protein_pages_before.json:
NR3C1 with its real AlphaFold drawing (moonlight/protein_shapes/P04150.csv.gz), and BMPR2, TP53 and INS,
which have no drawing. Saved files only, no network.

Pins: first made on main 36ab811 (6 Dec). Re-made on main 7dc7475 (6 Dec) after main's own PRT3b/PRT3c
print changes altered all four protein pages; the 3D1 branch with its three pieces taken out hashes to
exactly main's NR3C1 page (6b9081c1...), so the difference was main's, not 3D1's.
Re-made on main 6e9b10d (7 Dec) after AG7b's Privacy footer link (merged in 535e22d) altered all four
protein pages: main 7dc7475 still draws NR3C1 as 6b9081c1..., main 535e22d draws it as b7578c10..., the same
hash the 3D1 branch merged onto main gives with its three pieces taken out (MAIN 9's ruling, 7 Dec).
Re-made on main 2458aee (7 Dec), after the branch was rebased onto it: PRT3d's protein printout (merged in
2458aee) altered all four pages again, on top of AG7b's Privacy footer link. Main 9dfc571 (AG4 merged, PRT3d
not yet) still draws NR3C1 as b7578c10...; main 2458aee draws it as 94ddce90....
Re-made (CHROME1, 8 Dec) with tests/chrome.py's sha(): the page without its header and footer, plus the facts they
were drawn with. Each of the four pages drawn that day was first checked against its old SHA-256 (NR3C1 with 3D1's
three pieces taken out), so the pages did not change; a header or footer change never re-pins them again.
SEO2 (8 Dec) re-recorded all four again, still with tests/chrome.py's sha(). NR3C1 is the listed page: its pin is
chrome.sha() of the page with the new description, the opening sentence (after the full name) and the share-card
tags, and with 3D1's three pieces taken out. BMPR2, TP53 and INS stay unlisted, so they gain only the share tags,
and the pin is chrome.sha() of the whole page. The same day the opening sentence was shortened so it names the
symbol only (the full name stays on the line above and in the meta description) and given the same top margin as
"In UniProt's words"; that margin is in every protein page's own style, so all four pins were recorded again.
This file's main() hashes NR3C1 with the 3D button still in the page.
tests/test_seo2.py takes SEO2 back out and chrome.sha() gives the CHROME1 hashes (kept in
protein_pages_before_seo2.json).
SHARE1 (8 Dec) re-recorded the four pins again on top of those SEO2 pins, with tests/chrome.py's sha(), because
the Share button is on every protein page. NR3C1's pin stays the page with 3D1's pieces taken out, so this
script's writer (it hashes the full page, drawing included) is not the recorder. Taking the button out gives
SEO2's pins, kept in protein_pages_before_share1.json (the pins on main at f198424b).
"""

import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "med3"))

import chrome  # noqa: E402  (tests/chrome.py)
import test_protein_pages_pp2 as pp2  # noqa: E402

OUT = HERE / "protein_pages_before.json"
PAGES = ("/protein/nr3c1", "/protein/bmpr2", "/protein/tp53", "/protein/ins")
SHAPE_IDS = {pp2.NR3C1: "P04150"}


def draw(built, mp, folder):
    """{address: page text}, with NR3C1's real drawing and the default shapes folder."""
    ids = pathlib.Path(folder) / "ids_3d1.json"
    ids.write_text(json.dumps({"ids": SHAPE_IDS}))
    client = pp2._client(built, mp)
    mp.delenv("MOONLIGHT_SHAPES_DIR", raising=False)
    mp.setenv(pp2.protein_page.SHAPE_IDS_ENV, str(ids))
    out = {}
    for address in PAGES:
        got = client.get(address)
        assert got.status_code == 200, address
        out[address] = got.text
    return out


def build(folder):
    """The small site, as test_protein_pages_pp2.built makes it."""
    folder = pathlib.Path(folder)
    links = folder / "clue_links.jsonl"
    cut, pages = pp2.helper.build_pages(folder, clue_links=links)
    medicines = folder / "medicines.sqlite"
    pp2.MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
                  facts=pp2.MP2.DEFAULT_FACTS, addresses=pp2.MP2.DEFAULT_ADDRESSES)
    proteins = folder / "proteins.sqlite"
    pp2.PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "folder": folder}


def main():
    import tempfile
    folder = pathlib.Path(tempfile.mkdtemp(prefix="3d1-before-"))
    built = build(folder)
    with pytest.MonkeyPatch.context() as mp:
        pages = draw(built, mp, folder)
    pins = {address: chrome.sha(text) for address, text in pages.items()}  # CHROME1: without the header and footer
    OUT.write_text(json.dumps(pins, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(pins, indent=1))


if __name__ == "__main__":
    main()
