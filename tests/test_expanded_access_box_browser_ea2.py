"""Ticket EA2: the expanded access box and the trial-card row in a real browser.

Every box state on the EXP1 canvas, drawn into real pages (the proof diseases' disease pages, a medicine page, the
/trials list): at 320, 390 and 768 px wide, light and dark, in Inter and in a wide font (DejaVu Sans), closed, open,
and with every "Show all" fold open. No sideways scroll, every tap target at least 44 px, no cut label, the amber
words on one line, and at 390 wide three rows plus the safety block under 700 px. With scripts off the box and its
folds open by hand and every row is there. The Recruiting now rows the page's own script draws get the trial-card
row, and tapping it opens the box.

The states use the real pinned records where one exists; "Temporarily not available" is a fixture record (no real
record is in that state on 15 Dec 2026). tests/ea2/probe.js measures. Skipped where node with playwright is not
installed (CI installs both). Screenshots of each state at 390 go to EA2_SHOTS when that is set.
"""
import dataclasses
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_page, expanded_access as ea, expanded_access_box as box
from moonlight import expanded_access_page as eap, fetch, medicine_page, ot_copy, trials, trials_page, version
from tests import test_disease_page_p6 as p6  # noqa: E402  (its door to the saved live answers)
from tests import test_expanded_access_box_ea2 as ea2

ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "ea2" / "probe.js"
WIDTHS = [320, 390, 768]
SCHEMES = ["light", "dark"]
FONTS = ["Inter", "DejaVu Sans"]
LIMIT_AT_390 = 700
pytestmark = ea2.pytestmark


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def _onto(entries, page_id, page_name):
    """The same records, filed on one page as well (for the row-states board, which gathers them)."""
    return [dataclasses.replace(e, disease_ids=(page_id,) + e.disease_ids, disease_names=(page_name,) + e.disease_names)
            for e in entries]


def _states(data):
    """(name, kind, disease or medicine id, shown name, entries) for each box state on the canvas."""
    by = {e.nct: e for e in data.entries}
    paused = lambda e: dataclasses.replace(e, status=ea.TEMPORARILY)  # noqa: E731  (fixture: no real one today)
    rows = [by[n] for n in ("NCT06834074", "NCT06048081", "NCT06173024", "NCT01476163", "NCT06872489",
                            "NCT06799221", "NCT04777734")]   # long names, amber, the label, no access type
    longest = by["NCT03145545"]   # the longest treatment name shown, made temporarily not available here
    return [
        ("disease-eight", "disease", ea2.NSCLC, "Non-small cell lung carcinoma", box.for_disease(data, ea2.NSCLC)),
        ("disease-wide-cancer", "disease", ea2.CANCER, "Cancer", box.for_disease(data, ea2.CANCER)),
        ("disease-one", "disease", ea2.MENINGIOMA, "Meningioma", box.for_disease(data, ea2.MENINGIOMA)),
        ("disease-two-label", "disease", ea2.FABRY, "Fabry disease", box.for_disease(data, ea2.FABRY)),
        ("disease-no-recruiting", "disease-quiet", "MONDO_0008723", "Very long chain acyl-CoA dehydrogenase deficiency",
         box.for_disease(data, "MONDO_0008723")),
        ("row-states", "disease", "ROWS", "Row states", _onto(rows + [paused(longest)], "ROWS", "Row states")),
        ("only-temporary", "disease", "MONDO_0011382", "Sickle cell disease",
         [paused(e) for e in _onto([longest], "MONDO_0011382", "Sickle cell disease")]),
        ("mixed-folds", "disease", "MIXED", "Mixed", _onto(rows[:4], "MIXED", "Mixed")
         + [paused(e) for e in _onto(rows[2:6] + [longest], "MIXED", "Mixed")]),
        ("medicine-two", "medicine", ea2.DUPILUMAB, "Dupilumab", box.for_medicine(data, [ea2.DUPILUMAB])),
        ("medicine-stale", "medicine", ea2.ZOLBETUXIMAB, "Zolbetuximab", box.for_medicine(data, [ea2.ZOLBETUXIMAB])),
    ]


@pytest.fixture(scope="module")
def result(built, tmp_path_factory):
    node = _node()
    cut, pages = built
    folder = tmp_path_factory.mktemp("ea2")
    data = ea.current()
    listed = {d: (d.lower().replace("_", "-"), f"Name of {d}") for e in data.entries for d in e.disease_ids}
    meds = {m: m.lower() for e in data.entries for m in e.medicine_ids}
    with pytest.MonkeyPatch.context() as mp:
        file = folder / "trials.sqlite"
        ea2.helper.write_trials(file)
        mp.setenv(ot_copy.FILE_ENV, str(cut))
        ot_copy.forget()
        mp.setattr(fetch, "_send", ea2.med3_site.P4.refuse_http)
        mp.setattr(version, "FINGERPRINT", "abcdef012345")
        mp.setattr(api, "_trials", trials.Trials.open(file))
        mp.setattr(api, "_pages", disease_page.Pages.open(pages))
        mp.setenv(trials_page.SETTING, "1")
        mp.setattr(api, "_today", lambda: __import__("datetime").date(2026, 12, 8))
        mp.delenv(ea.SETTING, raising=False)
        trials_page.forget()
        client = TestClient(api.app, follow_redirects=False)
        busy = client.get("/disease/pulmonary-arterial-hypertension?tab=trials").text   # 3 recruiting
        quiet = client.get("/disease/epilepsy").text                                     # none recruiting
        medicine = medicine_page.render(medicine_page.row_for_tests(id="CHEMBLX", slug="x", name="X"), ea2.MED_RECORD)
        written = []
        for name, kind, page_id, shown, entries in _states(data):
            states = ea.Data(data.pin_date, tuple(entries), (), ())
            if kind == "medicine":
                html = box.with_medicine_box(medicine, states, [page_id], shown, listed, {})
            else:
                html = box.with_disease_box(quiet if kind == "disease-quiet" else busy, states, page_id, shown,
                                            listed, meds, ea2.DEPARTMENTS)
            out = folder / f"{name}.html"
            out.write_text(html, encoding="utf-8")
            written.append({"name": name, "file": str(out), "kind": kind})
        # the trial-card rows: one record listed as available, one (fixture) temporarily not available
        scene = ea2._data(ea2._entry("NCT00000951", [ea2.PAH], linked=["NCT00000110"]),
                          ea2._entry("NCT00000952", [ea2.PAH], status=ea.TEMPORARILY, linked=["NCT00000109"]))
        mp.setenv(ea.SETTING, "1")
        mp.setattr(eap, "unsigned_rows", lambda: [])  # as once Shreshth has signed
        mp.setattr(ea, "current", lambda: scene)
        base = folder / "trials-list-off.html"   # the same list with the switch off, to compare with
        mp.delenv(ea.SETTING)
        base.write_text(client.get("/trials/pulmonary-arterial-hypertension").text, encoding="utf-8")
        written.append({"name": "trial-cards-off", "file": str(base), "kind": "trials"})
        mp.setenv(ea.SETTING, "1")
        listing = folder / "trials-list.html"
        listing.write_text(client.get("/trials/pulmonary-arterial-hypertension").text, encoding="utf-8")
        written.append({"name": "trial-cards", "file": str(listing), "kind": "trials"})
        recruiting = folder / "recruiting.html"
        recruiting.write_text(client.get("/disease/pulmonary-arterial-hypertension?tab=trials").text, encoding="utf-8")
        mp.setattr(fetch, "_post_json", p6._door_for_today(cut))   # the saved live answers the copy lacks
        clues = folder / "clues.json"
        clues.write_text(client.get("/api/clues?disease_id=" + ea2.PAH).text, encoding="utf-8")
        trials_page.forget()
        ot_copy.forget()
        api.forget_answers()
    shots = os.environ.get("EA2_SHOTS", "")
    if shots:
        Path(shots).mkdir(parents=True, exist_ok=True)
    cfg = folder / "cfg.json"
    cfg.write_text(json.dumps({"widths": WIDTHS, "schemes": SCHEMES, "fonts": FONTS, "pages": written, "shots": shots,
                               "recruiting": {"file": str(recruiting), "clues": str(clues), "nct": "NCT00000110"}}))
    run = subprocess.run([node, str(PROBE), str(cfg)], capture_output=True, text=True, timeout=900, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    found = json.loads(run.stdout)
    found["states"] = {s[0]: len(s[4]) for s in _states(data)}
    found["first"] = {s[0]: min(3, sum(e.available for e in s[4])) + min(3, sum(not e.available for e in s[4]))
                      for s in _states(data)}
    return found


built = ea2.built


def _views(result):
    widths = result["fontWidths"]
    for view in result["report"]:
        if abs(widths[view["font"]] - widths["monospace"]) < 0.5:
            continue   # the font is not installed here: the browser fell back to the default
        yield view


def _measures(view):
    return [m for m in (view["closed"], view["opened"], view["all"]) if m]


def test_both_fonts_really_load_and_the_wide_one_is_wider(result):
    widths = result["fontWidths"]
    missing = [f for f in FONTS if abs(widths[f] - widths["monospace"]) < 0.5]
    if missing:
        pytest.skip(f"font not installed here: {missing}")
    assert widths["DejaVu Sans"] > widths["Inter"]


def test_every_state_width_scheme_and_font_was_measured(result):
    names = {p for p, _ in [(v["page"], 0) for v in result["report"]]}
    assert names == set(result["states"]) | {"trial-cards", "trial-cards-off"}
    for name in names:
        assert {(v["width"], v["scheme"], v["font"]) for v in result["report"] if v["page"] == name} == {
            (w, s, f) for w in WIDTHS for s in SCHEMES for f in FONTS}


def test_no_script_error(result):
    for view in result["report"]:
        assert view["errors"] == [], (view["page"], view["errors"])


def test_no_sideways_scroll(result):
    # MAIN 14 (PR 531): /trials too, with and without the trial-card row, at every width and in both fonts.
    for view in _views(result):
        for m in _measures(view):
            assert m["scrollWidth"] <= m["clientWidth"], (view["page"], view["width"], view["font"])


def test_the_trials_list_at_320_does_not_scroll_sideways_in_either_font(result):
    """It used to scroll 4 px in DejaVu Sans: the card's top line (number and phase) could not wrap."""
    seen = set()
    for view in _views(result):
        if view["kind"] == "trials" and view["width"] == 320:
            assert view["closed"]["scrollWidth"] <= view["closed"]["clientWidth"], (view["page"], view["font"])
            seen.add(view["font"])
    # every font that really loads on this machine (CI has no Inter: _views leaves out a fallback font), and always
    # DejaVu Sans, the wide one that scrolled
    widths = result["fontWidths"]
    assert seen == {f for f in FONTS if abs(widths[f] - widths["monospace"]) >= 0.5} and "DejaVu Sans" in seen


def test_every_tap_target_is_at_least_44px(result):
    for view in _views(result):
        for m in _measures(view):
            assert m["small"] == [], (view["page"], view["width"], view["scheme"], view["font"], m["small"])


def test_no_label_is_cut(result):
    for view in _views(result):
        for m in _measures(view):
            assert m["cut"] == [], (view["page"], view["width"], view["scheme"], view["font"], m["cut"])


def test_the_box_is_closed_first_then_the_safety_block_comes_first(result):
    for view in _views(result):
        if view["kind"] == "trials":
            continue
        assert view["closed"]["open"] is False and view["closed"]["rows"] == 0
        assert view["opened"]["open"] is True and view["opened"]["safeFirst"], (view["page"], view["width"])


def test_three_rows_then_every_row_after_show_all(result):
    for view in _views(result):
        if view["kind"] == "trials":
            continue
        n = result["states"][view["page"]]
        assert view["all"]["rows"] == n == view["all"]["rowsInHtml"], view["page"]
        # three listed as available, and three temporarily not available under their own heading
        assert view["opened"]["rows"] == result["first"][view["page"]], (view["page"], view["opened"]["rows"])


def test_three_rows_and_the_safety_block_fit_in_700px_at_390(result):
    for view in _views(result):
        if view["kind"] == "trials" or view["width"] != 390:
            continue
        assert 0 < view["opened"]["threeRows"] < LIMIT_AT_390, (view["page"], view["font"], view["opened"]["threeRows"])


def test_the_amber_words_stay_on_one_line(result):
    seen = 0
    for view in _views(result):
        for m in _measures(view):
            assert m["amberBroken"] == [], (view["page"], view["width"], view["font"])
            seen += m["ambers"]
    assert seen


def test_dark_is_dark(result):
    for view in _views(result):
        if view["kind"] != "trials" and view["scheme"] == "dark":
            light = next(v for v in result["report"] if v["page"] == view["page"] and v["scheme"] == "light"
                         and v["width"] == view["width"] and v["font"] == view["font"])
            assert view["opened"]["paper"] != light["opened"]["paper"], view["page"]


def test_the_trial_list_has_its_two_rows(result):
    for view in _views(result):
        if view["kind"] == "trials":
            assert view["closed"]["trialRows"] == (2 if view["page"] == "trial-cards" else 0), view["page"]


def test_with_scripts_off_every_row_is_readable(result):
    for found in result["scriptsOff"]:
        m = found["all"]
        assert m["small"] == [] and m["cut"] == [], found["page"]
        assert m["scrollWidth"] <= m["clientWidth"], found["page"]
        if found["kind"] == "trials":
            assert m["trialRows"] == (2 if found["page"] == "trial-cards" else 0)
        else:
            assert found["closed"]["open"] is False and m["open"] is True
            assert m["rows"] == result["states"][found["page"]], found["page"]


def test_the_recruiting_rows_get_the_trial_card_row_and_it_opens_the_box(result):
    found = result["recruiting"]
    assert found["errors"] == []
    assert found["rows"] == 2   # United States is picked first: two of the three PAH trials
    assert found["marked"] == ["NCT00000110", "NCT00000109"] or sorted(found["marked"]) == ["NCT00000109",
                                                                                           "NCT00000110"]
    assert found["href"] == "#expanded-access" and box.TRIAL_ROW in found["text"]
    assert found["height"] >= 44 and found["nested"] is False
    assert found["boxOpenAfterTap"] is True
