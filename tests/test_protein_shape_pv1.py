"""Ticket PV-1. The protein's shape, drawn on its page.

EXAMPLE (the ticket's contract):
- The top of a protein page shows the protein's backbone as a ribbon-like line
  you can drag to turn, coloured head to tail, drawn by the page itself.
- It reads NB-1's compact file for the protein (gzip CSV, header
  residue,x,y,z,plddt, one row per residue), shipped in the image; nothing is
  loaded from outside. No library.
- A still picture drawn on the server for scripts-off, print and Google.
- Slow turn on open, once, unless reduced motion is set.
- Large view as for molecules, with no "Draw again".
- A small still picture for a medicine page, beside the protein's name.
- The AlphaFold credit line; nothing that suggests AlphaFold or Open Targets
  endorses Moonlight.
- A protein with no model shows no picture and no gap.
- Behind PROTEIN_PAGES_ENABLED.

No AlphaFold data is in the repo (MAIN's rule). Every shape here is made up in
the test: a coil of points 3.8 Å apart, like a real backbone's steps.
"""

import gzip
import json
import math
import pathlib
import re
import xml.etree.ElementTree as ET

import pytest

from moonlight import protein_shape

ROOT = pathlib.Path(__file__).resolve().parent.parent
ACC = "Q99999"   # a made-up accession for the made-up shape


def _coil(n):
    """n made-up backbone points: a wound coil, about 3.8 Å from one to the next."""
    rows = []
    for i in range(n):
        t = i * 0.6
        rows.append((i + 1, 9 * math.cos(t) + 0.05 * i * math.cos(i / 40),
                     9 * math.sin(t) + 0.05 * i * math.sin(i / 40), 1.5 * i, 50 + (i % 50)))
    return rows


def _write(folder, acc, rows, header="residue,x,y,z,plddt"):
    text = header + "\n" + "".join(f"{r},{x:.3f},{y:.3f},{z:.3f},{p:.2f}\n" for r, x, y, z, p in rows)
    path = pathlib.Path(folder) / f"{acc}.csv.gz"
    path.write_bytes(gzip.compress(text.encode("ascii")))
    return path


@pytest.fixture
def shapes(tmp_path, monkeypatch):
    monkeypatch.setenv("MOONLIGHT_SHAPES_DIR", str(tmp_path))
    monkeypatch.setenv("PROTEIN_PAGES_ENABLED", "1")
    _write(tmp_path, ACC, _coil(300))
    return tmp_path


# ---- reading NB-1's file ----------------------------------------------------------

def test_reads_the_compact_file(shapes):
    rows = protein_shape.load(ACC)
    assert len(rows) == 300
    assert rows[0][0] == 1 and rows[-1][0] == 300
    assert rows[0][1:4] == pytest.approx((9.0, 0.0, 0.0), abs=1e-3)


@pytest.mark.parametrize("acc", ["../etc/passwd", "q99999", "", None, "Q99999.csv"])
def test_only_a_plain_accession_names_a_file(shapes, acc):
    assert protein_shape.load(acc) is None


def test_a_file_with_the_wrong_header_is_not_drawn(shapes):
    _write(shapes, "P11111", _coil(20), header="residue,x,y,z")
    assert protein_shape.load("P11111") is None
    assert protein_shape.shape_html("P11111", "TEST") == ""


def test_residues_must_run_head_to_tail(shapes):
    rows = _coil(20)
    rows[5], rows[6] = rows[6], rows[5]
    _write(shapes, "P22222", rows)
    assert protein_shape.load("P22222") is None


# ---- no model: no picture and no gap ----------------------------------------------

def test_no_model_no_picture_no_gap(shapes):
    assert protein_shape.shape_html("P00000", "NONE") == ""
    assert protein_shape.small_html("P00000", "NONE") == ""


def test_behind_the_switch(shapes, monkeypatch):
    monkeypatch.delenv("PROTEIN_PAGES_ENABLED")
    assert protein_shape.shape_html(ACC, "TEST") == ""
    assert protein_shape.small_html(ACC, "TEST") == ""
    for value in ("0", "false", "off", ""):
        monkeypatch.setenv("PROTEIN_PAGES_ENABLED", value)
        assert protein_shape.shape_html(ACC, "TEST") == ""
    for value in ("1", "true", "on", "yes", " ON "):
        monkeypatch.setenv("PROTEIN_PAGES_ENABLED", value)
        assert protein_shape.shape_html(ACC, "TEST") != ""


# ---- the still picture (scripts off, print, Google) -------------------------------

def _still(html):
    return re.search(r'<svg [^>]*class="ps-still".*?</svg>', html, re.S).group(0)


def test_the_still_picture_is_on_the_page_without_scripts(shapes):
    html = protein_shape.shape_html(ACC, "TEST")
    svg = _still(html)
    ET.fromstring(svg)   # well-formed
    assert 'role="img"' in svg
    assert "<title>" + protein_shape.WORDS["title"]["text"].format(symbol="TEST") + "</title>" in svg
    # Drawn as lines, nothing loaded: no <image>, no href, no url( in the picture.
    assert "<image" not in svg and "href" not in svg and "url(" not in svg


def test_the_still_is_coloured_head_to_tail(shapes):
    svg = _still(protein_shape.shape_html(ACC, "TEST"))
    steps = {int(n) for n in re.findall(r'class="ps-c(\d+)', svg)}
    assert steps == set(range(protein_shape.STEPS))
    # The colours come from the page's own variables, so night view recolours the still too.
    css = protein_shape.CSS
    assert "--ps-head:var(--teal-text)" in css
    assert "var(--gold)" in css and "var(--paper)" in css


def test_the_still_follows_the_chain_in_order(shapes):
    """Every residue's place is in the still: the line's pieces, end to end, visit
    every residue once, head to tail (pieces join where the colour or depth steps)."""
    plan = protein_shape.still_plan(protein_shape.orient(protein_shape.load(ACC)), protein_shape.PAGE_BOX)
    covered = sorted(i for piece in plan for i in range(piece["first"], piece["last"]))
    assert covered == list(range(299))   # 300 points, 299 links between them


def test_far_parts_are_drawn_first(shapes):
    plan = protein_shape.still_plan(protein_shape.orient(protein_shape.load(ACC)), protein_shape.PAGE_BOX)
    layers = [piece["layer"] for piece in plan]
    assert layers == sorted(layers)


def test_print_shows_the_still_not_the_canvas():
    assert "@media print{.ps canvas,.ps-open{display:none!important}.ps .ps-still{display:block!important}}" in protein_shape.CSS


# ---- the moving drawing (the page draws it) ---------------------------------------

def _points(html):
    raw = re.search(r'data-xyz="([^"]*)"', html).group(1)
    nums = [int(v) for v in raw.split(",")]
    out, x, y, z = [], 0, 0, 0
    for i in range(0, len(nums), 3):
        x, y, z = x + nums[i], y + nums[i + 1], z + nums[i + 2]
        out.append((x / 10, y / 10, z / 10))
    return out


def test_the_page_carries_the_backbone_itself(shapes):
    """The points ride in the page (tenths of an Å, each step from the one before),
    turned as the still is, so the moving drawing starts exactly where the still is."""
    html = protein_shape.shape_html(ACC, "TEST")
    points = _points(html)
    oriented = protein_shape.orient(protein_shape.load(ACC))
    assert len(points) == 300
    for got, want in zip(points, oriented):
        assert got == pytest.approx(want, abs=0.051 * 300)   # rounding can add up along the chain
    # Rounded one step at a time from the true places, so it never drifts.
    assert points[-1] == pytest.approx(oriented[-1], abs=0.051)


def test_widest_side_faces_the_reader(shapes):
    pts = protein_shape.orient(protein_shape.load(ACC))
    spread = [max(p[k] for p in pts) - min(p[k] for p in pts) for k in range(3)]
    assert spread[0] >= spread[1] >= spread[2]
    for k in range(3):
        assert sum(p[k] for p in pts) / len(pts) == pytest.approx(0, abs=1e-6)


def test_no_library_and_nothing_from_outside():
    js = protein_shape.JS
    assert "import" not in js and "fetch(" not in js and "XMLHttpRequest" not in js
    assert "http" not in js and "http" not in protein_shape.CSS


def test_slow_turn_once_unless_reduced_motion():
    js = protein_shape.JS
    assert 'matchMedia("(prefers-reduced-motion: reduce)")' in js
    assert "turned=true" in js     # the turn runs once
    assert "DRAG" in js or "pointerdown" in js


def test_drag_turns_and_keys_turn():
    js = protein_shape.JS
    for event in ("pointerdown", "pointermove", "pointerup", "keydown"):
        assert event in js
    # The page's drawing lets a phone scroll up and down; the large view takes every direction.
    assert ".ps-live{" in protein_shape.CSS and "touch-action:pan-y" in protein_shape.CSS
    assert "touch-action:none" in protein_shape.CSS


def test_night_view_redraws():
    assert '"data-mode"' in protein_shape.JS   # web/index.html's sun/moon switch sets data-mode on <html>


# ---- the large view ---------------------------------------------------------------

def test_large_view_as_for_molecules_without_draw_again(shapes):
    html = protein_shape.shape_html(ACC, "TEST")
    assert re.search(r'<dialog class="ps-large" aria-label="[^"]+">', html)
    assert f'>{protein_shape.WORDS["close"]["text"]}</button>' in html
    assert "Draw again" not in html and "again" not in html
    # The open button is hidden until the script runs: with scripts off the still simply stays.
    assert re.search(r'<button type="button" class="ps-open" aria-label="[^"]+" hidden>', html)


# ---- the credit and the words -------------------------------------------------------

def test_credit_line_and_no_endorsement(shapes):
    html = protein_shape.shape_html(ACC, "TEST")
    assert protein_shape.WORDS["credit"]["text"] in html
    assert protein_shape.WORDS["caption"]["text"].format(symbol="TEST") in html
    low = html.lower()
    for word in ("endorse", "official", "partner", "approved by", "in collaboration", "logo"):
        assert word not in low


def test_every_word_is_unsigned_until_kashish_signs():
    words = json.loads((ROOT / "moonlight" / "protein_shape_words.json").read_text(encoding="utf-8"))
    assert words["ticket"] == "PV-1"
    # Ticket HOME3 (MAIN 13, 13 Dec 2026): Shreshth signed the three the home page shows; the rest wait.
    assert {w["key"]: w["signed"] for w in words["words"]} == {"title": True, "caption": False, "credit": True,
                                                               "open": False, "close": True}
    assert {w["key"] for w in words["words"]} == {"title", "caption", "credit", "open", "close"}


def test_the_symbol_is_escaped(shapes):
    html = protein_shape.shape_html(ACC, '<b>"X"</b>')
    assert '<b>"X"</b>' not in html


# ---- the small still (medicine pages) ---------------------------------------------

def test_small_still_beside_the_name(shapes):
    small = protein_shape.small_html(ACC, "TEST")
    svg = re.search(r"<svg .*?</svg>", small, re.S).group(0)
    ET.fromstring(svg)
    assert 'aria-hidden="true"' in svg      # the name beside it already says which protein
    assert "data-xyz" not in small and "<dialog" not in small and "<canvas" not in small
    assert len(small) < len(protein_shape.shape_html(ACC, "TEST")) / 3


# ---- sizes (for the report) --------------------------------------------------------

def test_size_numbers(shapes):
    sizes = protein_shape.sizes(ACC, "TEST")
    assert sizes["residues"] == 300
    assert sizes["file"] == (shapes / f"{ACC}.csv.gz").stat().st_size
    assert sizes["page"] == len(protein_shape.shape_html(ACC, "TEST").encode("utf-8"))
    assert 0 < sizes["page_gzip"] < sizes["page"]
