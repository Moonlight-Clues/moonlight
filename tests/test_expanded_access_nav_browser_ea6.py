"""Ticket EA6: getting around the expanded access list, in a real browser.

At 320, 390, 768 and 1280 px wide, light and dark, in Inter and in a wide font (DejaVu Sans):
each department heading has "↑ Top" on its right (the signed word "Top"); a chip tap lands the heading fully
visible below the sticky safety band; on phones and tablets a round Top button (44 px or more, bottom right) appears
once the chips have scrolled off and takes the reader back to them with focus; at 1280 it is not there.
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


def test_the_round_button_is_hidden_at_the_top_and_shown_below_on_phones_and_tablets(result):
    for v in _views(result):
        assert v["fabAtTop"] is False, v
        if v["width"] in SMALL:
            fab = v["fab"]
            assert fab["shown"] and fab["tag"] == "BUTTON" and fab["text"].endswith("Top"), fab
            assert fab["w"] >= 44 and fab["h"] >= 44, fab
            assert 0 <= fab["rightGap"] <= 24 and 0 <= fab["bottomGap"] <= 24, fab   # bottom right
            assert fab["round"] in ("50%", "26px"), fab
        else:
            assert v["fab"]["shown"] is False, v["fab"]


def test_the_round_button_differs_between_light_and_night_and_stays_readable(result):
    colours = {}
    for v in _views(result):
        if v["width"] in SMALL:
            colours.setdefault(v["scheme"], set()).add((v["fab"]["bg"], v["fab"]["color"]))
    if colours:
        assert colours["light"] == {("rgb(16, 31, 49)", "rgb(255, 255, 255)")}
        assert colours["dark"] == {("rgb(233, 180, 91)", "rgb(16, 31, 49)")}


def test_the_round_button_takes_the_reader_to_the_chips_and_moves_focus_there(result):
    for v in _views(result):
        if v["width"] not in SMALL:
            continue
        after = v["afterFab"]
        assert after["focusOnChips"] and after["fabHidden"], (v["width"], v["font"], after)
        # the chips block can be taller than a phone screen (17 chips): its top, with the label, is what must be in view
        assert after["band"] - 0.5 <= after["top"] < after["vh"], after


def test_with_scripts_off_the_top_links_stay_and_there_is_no_dead_button(result):
    off = result["scriptsOff"]
    assert off["fab"] == 0 and off["tops"] == off["secs"] > 0
