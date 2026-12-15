"""Ticket UI1. Three small fixes Shreshth asked for (the new link words are signed by Kashish for the record).

EXAMPLE (each line below is a test; saved answers only, no network):
- The landing page has "Browse medicines, A to Z" (to /medicines) under "Browse diseases, A to Z" only with
  MEDICINE_PAGES_ENABLED on. Off: the page is byte for byte what it was.
- The boxed-warning box on a medicine page has normal line height, a semibold sentence, smaller padding, a
  solid left bar in the red warning lines' colour (coral at night) and a slightly stronger border. The same words
  and the same Source record link. Its text passes AA in day and night, and the bar passes 3 to 1.
- A trial row on the In trials tab always has the "Phase 3 · 30 trials" line under the disease name, left-aligned,
  at 360, 390 and 1280 px wide, for a short name and a long one, in day and night.
"""

import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from moonlight import api, medicine_page, site_chrome

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_medicine_pages_med3 as med3  # noqa: E402  (its _row, _entry and RECORD builders)

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "ui1" / "probe.js"
PAGE = ROOT / "web" / "index.html"
DISEASES_LINK = '<p class="browse-line"><a href="/diseases">Browse diseases, A to Z</a></p>'
MEDICINES_LINK = '<a href="/medicines">Browse medicines, A to Z</a>'
SOURCE = "https://dailymed.nlm.nih.gov/x"
WIDTHS = (360, 390, 1280)


# ------------------------------------------------------------ 1. the landing link

@pytest.fixture
def home(monkeypatch):
    def get(on):
        if on:
            monkeypatch.setenv(api.MEDICINE_PAGES_SETTING, "1")
        else:
            monkeypatch.delenv(api.MEDICINE_PAGES_SETTING, raising=False)
        api.forget_answers()
        return TestClient(api.app, follow_redirects=False).get("/").text
    yield get
    api.forget_answers()


def test_the_landing_page_links_to_the_medicines_only_with_the_switch_on(home):
    on = home(True)
    assert MEDICINES_LINK in on
    assert on.count(DISEASES_LINK) == 1 and on.index(DISEASES_LINK) < on.index(MEDICINES_LINK)  # under it
    assert f'<p class="browse-line">{MEDICINES_LINK}</p>' in on   # the same style as the diseases link
    assert MEDICINES_LINK not in home(False)


def test_with_the_switch_off_the_landing_page_is_byte_for_byte_the_file(home):
    off = home(False)
    # HP-1 (MAIN 8): the server writes the one footer's facts (build, Paper, data line), as on every page.
    page = site_chrome.with_home_chrome(PAGE.read_text(encoding="utf-8"), **api._index_extras())
    assert off == api._with_canonical(api._with_og_title(page, api._og_title("")), "http://testserver", "")
    assert "Browse medicines" not in off and 'href="/medicines"' not in off


def test_the_new_link_is_a_44_px_tap_target_in_the_same_style():
    css = PAGE.read_text(encoding="utf-8")
    assert ".browse-line{margin:14px 0 0;font-size:14px}.browse-line a{display:inline-flex;align-items:center;min-height:44px}" in css


# ---------------------------------------------- 2. the boxed box, and 3. trial rows

def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def _page(boxed=True, trials=(), tab=""):
    approved = [med3._entry("MONDO_9", "nine", "disease nine", warning="Red words about this one.")]
    row = med3._row(approved=approved, trials=list(trials), **({"boxed_warning_source": SOURCE} if boxed else {}))
    return medicine_page.render(row, med3.RECORD, tab=tab)


def _trial(n, name, phase="Phase 3", total=30):
    return med3._entry(f"MONDO_{n}", f"d{n}", name, trial_phase=phase, study_total=total)


SHORT, LONG = "Gout", "Chronic obstructive pulmonary disease with acute exacerbation and cor pulmonale"


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    node = _node()
    folder = tmp_path_factory.mktemp("ui1")
    trials = [_trial(1, SHORT), _trial(2, LONG), _trial(3, "Asthma", phase="Phase 2", total=1),
              _trial(4, LONG + " type two", phase="Phase 4", total=1200)]
    (folder / "page.html").write_text(_page(trials=trials, tab="trials"), encoding="utf-8")
    (folder / "bare.html").write_text(_page(boxed=False), encoding="utf-8")
    plan = [{"file": str(folder / "page.html"), "width": w, "mode": m} for w in WIDTHS for m in ("light", "dark")]
    plan.append({"file": str(folder / "bare.html"), "width": 390, "mode": "light"})
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    done = subprocess.run([node, str(PROBE), str(folder / "plan.json")], capture_output=True, text=True,
                          cwd=str(ROOT), timeout=240)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def _each(probe, mode=None):
    return [p for p in probe if p["file"].endswith("page.html") and (mode is None or p["mode"] == mode)]


def test_the_boxed_box_css_line_height_weight_bar_and_padding(probe):
    for p in _each(probe):
        b = p["boxed"]
        assert b["lineHeight"] == "normal" or float(b["lineHeight"][:-2]) / float(b["fontSize"][:-2]) <= 1.3, p["mode"]
        assert b["sentenceWeight"] == "600", "semibold sentence"
        assert b["barStyle"] == "solid" and float(b["barWidth"][:-2]) >= 4, "a solid left bar"
        assert float(b["borderWidth"][:-2]) >= 1.5, "a slightly stronger border"
        assert float(b["padTop"][:-2]) <= 8, "smaller padding"
    # the same colour as the red warning lines, which the page's own card carries
    for p in _each(probe):
        assert p["boxed"]["barColor"] == p["warning"]["border"], p["mode"]
    assert _each(probe, "light")[0]["boxed"]["barColor"] == [212, 0, 0]       # #D40000
    assert _each(probe, "dark")[0]["boxed"]["barColor"] == [240, 103, 94]     # #F0675E, coral


def test_the_two_lines_of_the_boxed_box_have_no_gap_between_them(probe):
    for p in _each(probe):
        b = p["boxed"]
        assert b["link"]["t"] - b["sentence"]["b"] <= 3, (p["width"], p["mode"])
        # Ticket PMFIX1 (R11): the link's own box is the 44 px tap target (it was a ::after); negative margins
        # keep it out of the layout, so the box heights below are unchanged.
        assert b["link"]["h"] >= 44, "44 px tap target kept, as the link's own box"
        assert b["box"]["h"] <= 100 if p["width"] >= 390 else b["box"]["h"] <= 130


def test_the_boxed_box_passes_AA_in_day_and_night(probe):
    for p in _each(probe):
        b = p["boxed"]
        assert b["textRatio"] >= 4.5 and b["linkRatio"] >= 4.5, (p["mode"], b["textRatio"], b["linkRatio"])
        assert b["barRatio"] >= 3 and b["barVsPage"] >= 3, (p["mode"], b["barRatio"], b["barVsPage"])


def test_the_boxed_box_keeps_its_words_and_source_link():
    page = _page()
    line = med3.element(page, "boxed-warning")
    assert med3.text_of(line) == med3.BOXED + " Source record"
    assert f'href="{SOURCE}"' in line and 'class="source-link"' in line and 'class="proof-note"' in line
    assert med3.BOXED not in _page(boxed=False)


def test_trial_rows_put_the_phase_line_under_the_name_left_aligned(probe):
    for p in _each(probe):
        assert len(p["rows"]) == 4
        lefts = set()
        for r in p["rows"]:
            m = r["meta"]
            assert m, r["name"]
            assert m["t"] >= r["nameBox"]["b"] - 2, (p["width"], r["name"], "under the name")
            assert m["l"] <= r["nameBox"]["l"] + 1, (p["width"], r["name"], "left, not right")
            assert m["l"] < r["li"]["l"] + r["li"]["w"] / 2
            assert m["r"] <= r["li"]["r"] + 0.5, "inside the row"
            assert r["metaText"].startswith("Phase ") and (" trial" in r["metaText"]), r["metaText"]
            lefts.add(round(m["l"]))
        assert len(lefts) == 1, (p["width"], "one layout for every row, short name or long", lefts)
        assert not p["overflow"], (p["width"], "no sideways scroll")


def test_a_trial_row_keeps_its_44_px_tap_target(probe):
    for p in _each(probe):
        for r in p["rows"]:
            assert r["link"]["h"] >= 44, (p["width"], r["name"])
