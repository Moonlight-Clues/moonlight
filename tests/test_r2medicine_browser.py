"""Ticket R2-MEDICINE in a real browser: the medicine boards' pages at 320 and 1280 px, light and night, in Inter and
in a wide font (DejaVu Sans). No sideways scroll and every tap at least 44 px, on each tab with every fold open and
every "Show {k} more" pressed. The order down the page is the boards' order, and the tiles switch the tabs.

Pages drawn by the page code itself from made-up rows (Metformin with long lists through one protein, a doxapram
whose Approved boxes are folded and whose clues go through two proteins, a protein medicine with a long name, and
rofecoxib, withdrawn only). tests/r2medicine/probe.js measures. Skipped where node with playwright is not installed
(CI installs both). Screenshots go to R2MEDICINE_SHOTS when that is set.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from moonlight import medicine_page

from test_medicine_pages_med3 import RECORD, _entry, _row
from test_r2medicine_medicine_page import _clue, _metformin, _rofecoxib

ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "r2medicine" / "probe.js"
WIDTHS = [320, 1280]
SCHEMES = ["light", "dark"]
FONTS = ["Inter", "DejaVu Sans"]


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def _pages():
    metformin = _metformin()
    metformin["diseases"]["approved"] += [_entry(f"MONDO_7{n:03d}", f"a{n:03d}", f"approved disease number {n:03d}")
                                          for n in range(12)]
    metformin["diseases"]["in_trials"] += [
        _entry(f"MONDO_6{n:03d}", f"t{n:03d}", "Metabolic dysfunction-associated steatotic liver disease " + str(n),
               trial_phase="Phase 2/3", study_total=n + 1) for n in range(25)]
    metformin["clues"] = [_clue(n, ("NDUFS4", "down")) for n in range(15)]
    doxapram = _row(approved=[_entry("MONDO_0005087", "lung-disorder", "Lung disorder")], wide=["MONDO_0005087"],
                    trials=[_entry("MONDO_0002258", "apnea", "Apnea", trial_phase="Phase 3", study_total=1)],
                    drug_type="Small molecule", has_smiles=True)
    doxapram["diseases"]["no_regulator"] = [_entry("MONDO_0005086", "respiratory-system-disorder",
                                                   "Respiratory system disorder")]
    doxapram.update(id="CHEMBL1431", name="Doxapram", slug="doxapram",
                    clues=[_clue(n, ("KCNK3", "down")) for n in range(8)] + [_clue(9, ("KCNK3", "down"), ("KCNK9", "down"))])
    biologic = _row(approved=[_entry("MONDO_0005147", "type-1-diabetes", "Type 1 diabetes mellitus")],
                    drug_type="Antibody", boxed_warning_source="https://dailymed.nlm.nih.gov/x")
    biologic.update(name="Trastuzumabderuxtecanpegolumabextended", slug="long")
    return [("metformin", metformin), ("doxapram", doxapram), ("biologic", biologic), ("rofecoxib", _rofecoxib())]


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    node = _node()
    folder = tmp_path_factory.mktemp("r2medicine")
    pages = []
    for name, row in _pages():
        file = folder / f"{name}.html"
        file.write_text(medicine_page.render(row, RECORD), encoding="utf-8")
        pages.append({"name": name, "file": str(file), "clues": medicine_page.clues_answer(row)})
    config = folder / "config.json"
    config.write_text(json.dumps({"widths": WIDTHS, "schemes": SCHEMES, "fonts": FONTS, "pages": pages,
                                  "shots": os.environ.get("R2MEDICINE_SHOTS", "")}))
    done = subprocess.run([node, str(PROBE), str(config)], capture_output=True, text=True, timeout=900, cwd=ROOT)
    assert done.returncode == 0, done.stderr
    report = json.loads(done.stdout)
    assert len(report) == len(pages) * len(WIDTHS) * len(SCHEMES) * len(FONTS)
    return report


def _states(probe):
    for item in probe:
        for state, m in item["states"].items():
            yield item, state, m


def test_no_sideways_scroll_and_nothing_off_the_page(probe):
    for item, state, m in _states(probe):
        where = (item["page"], state, item["width"], item["scheme"], item["font"])
        assert m["scrollWidth"] <= m["clientWidth"], where
        assert not m["off"], (where, m["off"][:5])


def test_every_tap_is_at_least_44_px(probe):
    for item, state, m in _states(probe):
        assert not m["small"], ((item["page"], state, item["width"], item["scheme"], item["font"]), m["small"][:5])


def test_no_script_error(probe):
    for item in probe:
        assert not item["errors"], (item["page"], item["errors"])


def test_the_boards_order_down_the_page(probe):
    for item in probe:
        t = item["states"]["first"]["tops"]
        if item["page"] == "rofecoxib":
            assert t["withdrawn"] < t["print-page-top"] < t["sources"] and t["tabs"] is None
            continue
        assert t["first-line"] < t["print-page-top"] < t["tabs"] < t["proteins"] < t["how-we-know"]
        if t["boxed-warning"] is not None:
            assert t["first-line"] < t["boxed-warning"] < t["print-page-top"]
        if t["chem-fold"] is not None:
            assert t["drawing-credit"] < t["print-page-top"] and t["proteins"] < t["chem-fold"] < t["how-we-know"]


def test_the_drawing_is_88_px_beside_the_name_with_its_zoom_on_the_corner(probe):
    for item in probe:
        m = item["states"]["first"]
        if item["page"] in ("metformin", "doxapram"):
            assert m["drawing"] == 88 and m["besideName"], item["page"]
            assert m["zoom"]["corner"], item["page"]  # the mark on the corner; the tap is the whole box (taps test)
            assert min(m["zoomTap"]) >= 80, item["page"]  # the whole box inside its 1 px border
        else:
            assert m["drawing"] is None


def test_the_tiles_are_the_tabs_and_open_on_the_first_tab_with_content(probe):
    for item in probe:
        if item["page"] == "rofecoxib":
            continue
        tiles = item["states"]["first"]["tiles"]
        assert [t["text"].split(" ", 1)[1] for t in tiles] == ["Approved", "In trials", "New clues"]
        assert len({t["top"] for t in tiles}) == 1 and all(t["h"] >= 44 for t in tiles)
        assert tiles[0]["on"] and item["states"]["first"]["panels"] == ["panel-approved"]  # doxapram too
        assert item["states"]["clues"]["panels"] == ["panel-clues"]


def test_new_clues_through_one_protein_say_it_once(probe):
    for item in probe:
        clues = item["states"].get("clues")
        if item["page"] == "metformin":
            assert clues["clueOne"].startswith("Each clue below goes through NDUFS4.") and "Turns it down" in clues["clueOne"]
            assert clues["clueRows"] == 15 and clues["clueMeta"] == 0
        if item["page"] == "doxapram":
            assert clues["clueOne"] is None and clues["clueMeta"] == clues["clueRows"] == 9


def test_the_warning_keeps_its_red_edge_day_and_night(probe):
    for item in probe:
        if item["page"] in ("metformin", "biologic"):
            assert item["states"]["first"]["warning"].endswith(" 5px"), item["page"]


def test_approved_cards_are_flat_rows_in_one_box(probe):
    """Second round: the Approved tab's cards are flat rows in one box (the folds' rows flat, no box), as the boards
    draw them: the disease name on the left, Source record on the right, any note under the name in muted words."""
    seen = {"main": 0, "folded": 0, "notes": 0}
    for item in probe:
        rows = item["states"].get("approved", {}).get("approvedRows", [])
        for one in rows:
            where = (item["page"], item["width"], item["scheme"], item["font"], one)
            assert one["sourceRight"] and one["notesUnder"] and one["notesMuted"] and one["cardFlat"], where
            assert one["boxFlat"] if one["folded"] else one["boxPaper"], where
            seen["folded" if one["folded"] else "main"] += 1
            seen["notes"] += one["notes"]
    assert seen["main"] and seen["folded"] and seen["notes"], seen
