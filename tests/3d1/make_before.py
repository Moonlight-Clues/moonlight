"""Ticket 3D1. The four protein pages of the small test site (tests/med3/helper.py) that
tests/test_shape3d_3d1.py checks: NR3C1 with its real AlphaFold drawing
(moonlight/protein_shapes/P04150.csv.gz), and BMPR2, TP53 and INS, which have no drawing. Saved files only,
no network.

PIN1b (MAIN 14, 14 Dec 2026): the hash pins this file used to write (protein_pages_before.json) are gone;
test_shape3d_3d1.py checks the pages' behaviour instead, so only draw() is left here.
"""

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "med3"))

import test_protein_pages_pp2 as pp2  # noqa: E402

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
