"""Ticket EA1: the expanded access list page in a real browser.

At 320, 390 and 768 px wide, light and dark, in Inter and in a wide font (DejaVu Sans):
no sideways scroll, every tap target at least 44 px, no cut label, the filter works,
and with scripts off every record is there to read.

The page is drawn from the real pinned data with every decided disease page listed,
so every department section, chip and link is on it. tests/ea1/probe.js measures it.
Skipped where node with playwright is not installed (CI installs both).
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from moonlight import expanded_access as ea
from moonlight import expanded_access_page as eap
from tests.test_expanded_access_ea1 import _listed_site

ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "ea1" / "probe.js"
WIDTHS = [320, 390, 768]
SCHEMES = ["light", "dark"]
FONTS = ["Inter", "DejaVu Sans"]


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    node = _node()
    data = ea.current()
    folder = tmp_path_factory.mktemp("ea1")
    page = folder / "expanded-access.html"
    page.write_text(eap.page(data, _listed_site(data)), encoding="utf-8")
    cfg = folder / "cfg.json"
    cfg.write_text(json.dumps({"widths": WIDTHS, "schemes": SCHEMES, "fonts": FONTS, "page": str(page)}))
    run = subprocess.run([node, str(PROBE), str(cfg)], capture_output=True, text=True, timeout=600, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def _views(result):
    widths = result["fontWidths"]
    for view in result["report"]:
        if abs(widths[view["font"]] - widths["monospace"]) < 0.5:
            continue   # the font is not installed here: the browser fell back to the default
        yield view


def test_both_fonts_really_load_and_the_wide_one_is_wider(result):
    widths = result["fontWidths"]
    missing = [f for f in FONTS if abs(widths[f] - widths["monospace"]) < 0.5]
    if missing:
        pytest.skip(f"font not installed here: {missing}")
    assert widths["DejaVu Sans"] > widths["Inter"]


def test_every_width_scheme_and_font_was_measured(result):
    assert {(v["width"], v["scheme"], v["font"]) for v in result["report"]} == {
        (w, s, f) for w in WIDTHS for s in SCHEMES for f in FONTS}


def test_no_sideways_scroll(result):
    for view in _views(result):
        assert view["scrollWidth"] <= view["clientWidth"], view
        assert view["filteredScroll"] <= 0, view


def test_every_tap_target_is_at_least_44px(result):
    for view in _views(result):
        assert view["small"] == [], (view["width"], view["scheme"], view["font"], view["small"])


def test_no_label_is_cut(result):
    for view in _views(result):
        assert view["cut"] == [], (view["width"], view["scheme"], view["font"], view["cut"])


def test_all_161_records_are_on_the_page_and_the_filter_hides_them_for_a_word_none_holds(result):
    for view in _views(result):
        assert view["records"] == 161
        assert view["filtered"]["rows"] == 0 and view["filtered"]["noneShown"], view["filtered"]
        assert "zzzzqqq" in view["filtered"]["message"]


def test_with_scripts_off_every_record_is_readable_and_the_filter_box_stays_hidden(result):
    off = result["scriptsOff"]
    assert off["records"] == 161
    assert off["scrollWidth"] <= off["clientWidth"]
    assert off["small"] == [] and off["cut"] == []
    assert off["filterShown"] is False


def test_the_amber_note_stays_on_one_line(result):
    """MAIN 14: "over a year ago" is never broken across lines (white-space: nowrap)."""
    for view in _views(result):
        assert view["ambers"] > 0 and view["amberBroken"] == [], (view["width"], view["font"], view["amberBroken"])
