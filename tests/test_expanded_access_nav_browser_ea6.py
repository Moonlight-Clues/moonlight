"""Ticket EA6: getting around the expanded access list, in a real browser.

At 320, 390, 768 and 1280 px wide, light and dark, in Inter and in a wide font (DejaVu Sans):
each department heading has "↑ Top" on its right (the signed word "Top"); a chip tap lands the heading fully
visible below the sticky safety band. Ticket EA7b (MAIN 14) removed the round Top button: there is none at any width.
tests/ea6/probe.js measures it. Skipped where node with playwright is not installed (CI installs both).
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
PROBE = ROOT / "tests" / "ea6" / "probe.js"
WIDTHS = [320, 390, 768, 1280]
SMALL = [w for w in WIDTHS if w < 1024]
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
    folder = tmp_path_factory.mktemp("ea6")
    page = folder / "expanded-access.html"
    page.write_text(eap.page(data, _listed_site(data)), encoding="utf-8")
    cfg = folder / "cfg.json"
    cfg.write_text(json.dumps({"widths": WIDTHS, "schemes": ["light", "dark"], "fonts": FONTS, "page": str(page)}))
    run = subprocess.run([node, str(PROBE), str(cfg)], capture_output=True, text=True, timeout=900, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def _views(result):
    widths = result["fontWidths"]
    for view in result["report"]:
        if abs(widths[view["font"]] - widths["monospace"]) < 0.5:
            continue
        yield view


def test_every_combination_was_measured(result):
    assert {(v["width"], v["scheme"], v["font"]) for v in result["report"]} == {
        (w, s, f) for w in WIDTHS for s in ("light", "dark") for f in FONTS}


def test_every_heading_has_a_top_link_on_its_right_and_it_is_a_44px_target(result):
    for v in _views(result):
        assert v["tops"], v
        for t in v["tops"]:
            assert t["text"] == "↑ Top" and t["href"] == "#ea-chips", t
            assert t["w"] >= 44 and t["h"] >= 44, (v["width"], v["font"], t)
            assert t["rightOfHeading"] and t["afterCount"] and t["inside"] and t["lines"] == 1, (v["width"], v["font"], t)
        assert v["scrollWidth"] <= 0, v


def test_a_chip_tap_lands_the_heading_fully_visible_below_the_safety_band(result):
    for v in _views(result):
        for land in v["landings"]:
            assert land["hash"] == "#" + land["id"]
            assert land["headTop"] >= land["band"] - 0.5, (v["width"], v["scheme"], v["font"], land)
            assert land["headBottom"] <= land["vh"], land


def test_there_is_no_round_button_at_any_width(result):
    """EA7b (MAIN 14, AUDIT-EA1 fault 9): the floating Top button is gone; each department bar keeps its "↑ Top"."""
    for v in _views(result):
        assert v["fabAtTop"] is False and v["fab"] is None, (v["width"], v["fab"])


def test_with_scripts_off_the_top_links_stay_and_there_is_no_dead_button(result):
    off = result["scriptsOff"]
    assert off["fab"] == 0 and off["tops"] == off["secs"] > 0
