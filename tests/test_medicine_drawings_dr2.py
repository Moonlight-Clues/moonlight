"""Ticket DR2. DR1's drawings on the medicine page, still behind MEDICINE_PAGES_ENABLED.

No network. The page is the one MED3's test site builds (its fixtures are reused).
"""

import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_medicine_pages_med3 import (RECORD, SILDENAFIL, _row, built, element, site, site_off,  # noqa: E402,F401
                                       text_of)

from moonlight import drawings, medicine_page  # noqa: E402

SKIPPED = json.loads((drawings.DIR / "skipped.json").read_text(encoding="utf-8"))


def _spot(page):
    return element(page, "drawing")


def test_sildenafil_shows_its_drawing(site, built):
    slug = _slug_of(built, SILDENAFIL)
    page = site.get(f"/medicine/{slug}").text
    spot = _spot(page)
    assert '<svg xmlns="http://www.w3.org/2000/svg"' in spot and 'class="mol-svg"' in spot
    assert spot.count('class="mol-svg"') == 1
    # The same file DR1 made, drawn by DR1's own function (small drawing, large view, key). R2-MEDICINE: its credit
    # is one line under the summary, so the figure's own caption is left out of the spot.
    caption = '<figcaption class="mol-credit">' + drawings.WORDS["credit"]["text"] + "</figcaption>"
    assert drawings.drawing_html(SILDENAFIL, "Sildenafil").replace(caption, "", 1) in spot
    assert "mol-credit" not in spot and "mol-large" in spot and "mol-key" in spot
    assert page.count(drawings.WORDS["credit"]["text"]) == 1 and 'id="drawing-credit"' in page


def _slug_of(built, medicine_id):
    import sqlite3
    with sqlite3.connect(built["medicines"]) as db:
        return db.execute("select slug from medicine where id=?", (medicine_id,)).fetchone()[0]


def test_drawing_is_inline_no_extra_request(site, built):
    page = site.get(f"/medicine/{_slug_of(built, SILDENAFIL)}").text
    assert "<img" not in _spot(page) and ".svg" not in _spot(page)
    assert "<object" not in page and "<embed" not in page


def test_the_page_carries_the_drawing_style_and_script(site, built):
    page = site.get(f"/medicine/{_slug_of(built, SILDENAFIL)}").text
    assert drawings.CSS in page and drawings.JS in page


def test_a_skipped_molecule_shows_no_drawing():
    for chembl_id in list(SKIPPED)[:5]:
        page = medicine_page.render(_with_id(chembl_id), RECORD)
        spot = _spot(page)
        assert text_of(spot) == "" and "<svg" not in spot, chembl_id
        assert 'data-drawing="molecule"' in spot
        assert "<figure" not in page and drawings.JS not in page


def _with_id(chembl_id):
    row = _row(drug_type="Small molecule", has_smiles=True)
    row["id"] = chembl_id
    return row


def test_eculizumab_says_protein_medicine():
    row = _row(drug_type="Antibody")
    row["id"], row["name"], row["slug"] = "CHEMBL1201577", "Eculizumab", "eculizumab"
    page = medicine_page.render(row, RECORD)
    assert text_of(_spot(page)) == "Protein medicine"
    assert "<figure" not in page and drawings.JS not in page


def test_off_the_medicine_address_is_a_404(site_off, built):
    assert site_off.get(f"/medicine/{_slug_of(built, SILDENAFIL)}").status_code == 404


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def test_the_large_view_opens_and_closes_by_keyboard(site, built, tmp_path):
    node = _node()
    page = site.get(f"/medicine/{_slug_of(built, SILDENAFIL)}").text
    saved = tmp_path / "page.html"
    saved.write_text(page, encoding="utf-8")
    out = subprocess.run([node, str(HERE / "drawings_dr2" / "probe.js"), str(saved)],
                         capture_output=True, text=True, timeout=180)
    assert out.returncode == 0, out.stderr[-2000:]
    got = json.loads(out.stdout)
    assert got["before"] is False and got["reached"], "Tab reaches the drawing's button"
    assert got["afterEnter"] is True, "Enter opens the large view"
    assert got["afterEscape"] is False and got["focusBack"], "Escape closes it, focus goes back"
    assert got["afterClose"] is False, "the Close button closes it"
