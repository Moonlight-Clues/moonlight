"""Ticket EA7b (MAIN 14, from AUDIT-EA1): the expanded access list, folded and tidied, in a real browser.

At 320, 390, 768 and 1280 px wide, light and night, in Inter and in a wide font (DejaVu Sans):
- every department fold is closed at first; a chip tap, or an address ending #<department> (where
  /expanded-access/<department> lands), opens that fold only and lands its bar below the safety band;
- while the filter has text, the big number, the chip counts and the fold counts are the matches only, chips and
  folds with no match hide, the matching folds open, and the results come straight after the filter's band; Clear
  puts every number and fold back;
- below 768 each value carries its caption (the signed HEADS words) and the column headings hide; at 768 and up the
  headings show and the captions do not;
- every link in a row, every fold bar, "and {n} more" and "↑ Top" is 44 px tall or more; no floating button;
- no "who the record covers" line holds a semicolon; a disease with no page is muted;
- no sideways scroll and no cut label, folds closed or open;
- /corrections: no sideways scroll at 768, cards up to 1000 px and the table from 1001, also in DejaVu Sans.
The page height at 390 with every fold closed is printed (pytest -s) for the report.
tests/ea7b/probe.js measures it. Skipped where node with playwright is not installed (CI installs both).
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from moonlight import corrections_page
from moonlight import expanded_access as ea
from moonlight import expanded_access_page as eap
from tests.test_expanded_access_ea1 import _listed_site

ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "ea7b" / "probe.js"
WIDTHS = [320, 390, 768, 1280]
SCHEMES = ["light", "dark"]
FONTS = ["Inter", "DejaVu Sans"]
WORD = "duchenne"
TARGET = "oncology"


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


@pytest.fixture(scope="module")
def drawn():
    data = ea.current()
    site = _listed_site(data)
    return data, site, eap.sections(data, site)


@pytest.fixture(scope="module")
def result(tmp_path_factory, drawn):
    node = _node()
    data, site, _ = drawn
    folder = tmp_path_factory.mktemp("ea7b")
    page = folder / "expanded-access.html"
    page.write_text(eap.page(data, site), encoding="utf-8")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv(ea.SETTING, "1")
        corrections = folder / "corrections.html"
        corrections.write_text(corrections_page.page_html(), encoding="utf-8")
    cfg = folder / "cfg.json"
    cfg.write_text(json.dumps({"widths": WIDTHS, "schemes": SCHEMES, "fonts": FONTS, "page": str(page),
                               "corrections": str(corrections), "word": WORD, "hashTarget": TARGET}))
    run = subprocess.run([node, str(PROBE), str(cfg)], capture_output=True, text=True, timeout=1500, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def _views(result):
    widths = result["fontWidths"]
    for view in result["report"]:
        if abs(widths[view["font"]] - widths["monospace"]) < 0.5:
            continue   # the font is not installed here: the browser fell back to the default
        yield view


def _where(v):
    return v["width"], v["scheme"], v["font"]


def test_every_combination_was_measured(result):
    assert {_where(v) for v in result["report"]} == {(w, s, f) for w in WIDTHS for s in SCHEMES for f in FONTS}


def test_both_fonts_really_load(result):
    """As EA1's own check: where a font is not installed (CI has only one of the two), its views are left out of
    the other checks, and this says so."""
    widths = result["fontWidths"]
    missing = [f for f in FONTS if abs(widths[f] - widths["monospace"]) < 0.5]
    if missing:
        pytest.skip(f"font not installed here: {missing}")
    assert len(list(_views(result))) == len(result["report"])


def test_every_fold_is_closed_at_first_and_the_page_is_short(result, drawn):
    for v in _views(result):
        closed = v["closed"]
        assert closed["open"] == [] and closed["overflow"] <= 0, _where(v)
        assert [s["id"] for s in closed["secs"]] == [slug for slug, _, _ in drawn[2]]
        assert closed["height"] < v["allOpenHeight"] / 4, (_where(v), closed["height"], v["allOpenHeight"])
    at_390 = sorted({(v["scheme"], v["font"], v["closed"]["height"]) for v in _views(result) if v["width"] == 390})
    print("\nEA7b page height at 390, every fold closed:", at_390)


def test_a_chip_tap_opens_its_fold_only_and_lands_the_bar_below_the_band(result, drawn):
    for v in _views(result):
        assert len(v["chipTaps"]) == len(drawn[2])
        for tap in v["chipTaps"]:
            assert tap["open"] and tap["others"] == 1, (_where(v), tap)
            assert tap["band"] - 0.5 <= tap["top"] and tap["bottom"] <= tap["vh"], (_where(v), tap)


def test_an_address_ending_with_a_department_opens_that_fold(result):
    for v in _views(result):
        got = v["fromAddress"]
        assert got["open"] and got["others"] == 1, (_where(v), got)
        assert got["band"] - 0.5 <= got["top"] < got["vh"], (_where(v), got)


def test_while_filtering_every_number_is_the_matches_only(result, drawn):
    data, site, groups = drawn
    matched = [e for e in data.entries if WORD in eap.haystack(e, site)]
    assert matched
    per = {slug: sum(1 for e in entries if e in matched) for slug, _, entries in groups}
    for v in _views(result):
        f = v["filtered"]
        available = sum(1 for e in matched if e.available)
        assert f["big"] == str(available) == str(f["seenAvailable"]), (_where(v), f["big"])
        assert f["line"] == (eap.NUMBER_LINE_ONE if available == 1 else eap.NUMBER_LINE)
        for s in f["secs"]:
            n = per[s["id"]]
            assert s["shown"] == bool(n) and s["rows"] == n, (_where(v), s)
            if n:
                assert s["open"] and s["count"] == str(n), (_where(v), s)
                assert s["word"] == (eap.RECORD_ONE if n == 1 else eap.RECORDS)
        for c in f["chips"]:
            assert c["shown"] == bool(per[c["id"]]), (_where(v), c)
            if per[c["id"]]:
                assert c["count"] == str(per[c["id"]])


def test_while_filtering_the_results_sit_directly_under_what_this_does_not_mean(result):
    """MAIN 14, PR 551 round: "What this does not mean" keeps its place; the results lift to sit under it."""
    for v in _views(result):
        f = v["filtered"]
        assert f["afterSky"] == ["ea-not", "ea-sec"], (_where(v), f["afterSky"])
        assert v["closed"]["afterSky"] == ["ea-not", "ea-note"], (_where(v), v["closed"]["afterSky"])
        assert f["firstRowTop"] is not None and f["firstRowTop"] > f["filterBottom"]
        assert f["overflow"] <= 0


def test_clear_puts_every_number_and_fold_back(result):
    for v in _views(result):
        assert v["cleared"] == v["closed"], _where(v)


def test_chips_read_a_to_z_with_other_last(result):
    for v in _views(result):
        names = [c["name"] for c in v["closed"]["chips"]]
        named = [n for n in names if n != eap.OTHER]
        assert named == sorted(named, key=str.casefold), names
        assert eap.OTHER not in names or names[-1] == eap.OTHER
        # MAIN 14, PR 551 round: the folds follow the chips
        assert [s["id"] for s in v["closed"]["secs"]] == [c["id"] for c in v["closed"]["chips"]]


def test_captions_below_768_and_column_headings_from_768(result):
    for v in _views(result):
        rows = v["rows"]
        assert rows["capWords"] and set(rows["capWords"]) == set(eap.HEADS)
        if v["width"] < 768:
            assert rows["capsShown"] == rows["caps"] and not rows["headShown"], _where(v)
            assert rows["capStyle"]["size"] == "11px" and rows["capStyle"]["weight"] == "700"  # as on /corrections
        else:
            assert rows["capsShown"] == 0 and rows["headShown"], _where(v)


def test_every_link_and_bar_is_44px_tall_and_there_is_no_floating_button(result):
    for v in _views(result):
        assert v["fab"] == 0
        assert v["rows"]["links"] > 300 and v["rows"]["small"] == [], (_where(v), v["rows"]["small"][:5])


def test_who_lines_hold_no_semicolon_and_a_disease_with_no_page_is_muted(result):
    for v in _views(result):
        rows = v["rows"]
        assert rows["whySemi"] == 0, _where(v)
        assert rows["nolinkColour"] and rows["nolinkColour"] != rows["textColour"], _where(v)


def test_no_sideways_scroll_and_no_cut_label_with_every_fold_open(result):
    for v in _views(result):
        assert v["rows"]["overflow"] <= 0 and v["rows"]["cut"] == [], (_where(v), v["rows"]["cut"][:5])


def test_with_scripts_off_the_folds_start_closed_and_each_opens_by_hand(result):
    off = result["scriptsOff"]
    assert off["closed"] == 0 and off["opened"] == off["folds"] > 0 and off["records"] == 163


def test_corrections_cards_up_to_1000_and_no_sideways_scroll(result):
    """MAIN 14, PR 551 round 2: at 901 px the table scrolled sideways in a wide font (44 px in DejaVu Sans), so the
    stacked cards stay up to 1000 px and the table starts at 1001."""
    widths = result["fontWidths"]
    dejavu = abs(widths["DejaVu Sans"] - widths["monospace"]) >= 0.5
    for key, got in result["corrections"].items():
        width, scheme, font = key.split("-", 2)
        if font == "DejaVu Sans" and not dejavu:
            continue   # not installed here: the browser fell back to the default
        assert got["overflow"] <= 0, (key, got)
        assert got["table"] == ("block" if int(width) <= 1000 else "table"), (key, got)
        assert got["ea"] == 17


def test_the_table_at_1001_px_in_dejavu_sans_does_not_scroll_sideways(result):
    if abs(result["fontWidths"]["DejaVu Sans"] - result["fontWidths"]["monospace"]) < 0.5:
        pytest.skip("DejaVu Sans is not installed here")
    for scheme in SCHEMES:
        got = result["corrections"][f"1001-{scheme}-DejaVu Sans"]
        assert got["table"] == "table" and got["overflow"] <= 0, (scheme, got)
