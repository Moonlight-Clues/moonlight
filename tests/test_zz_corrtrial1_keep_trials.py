"""Ticket CORRTRIAL1. A hand correction removes a false approval; it does not hide real trials.

Eight medicine-disease pairs on corrections.json land in the In-trials boxes
and then keep_out hides them. With CORRECTIONS_KEEP_TRIALS_ENABLED on, an
approval-type correction that has a ClinicalTrials.gov study for this disease
stays in the box; a trial-type or unclear correction still keeps it out. Off
(the default) every page is byte for byte what it was.

The eight pairs were found by running the build's own placement (api._find
plus keep_out of looks_wrong) on the pinned Open Targets 26.12 copy.

New public words: none.
"""

import json
import lzma
import os
import pathlib
import re
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import chrome  # noqa: E402
import da2_restore  # ticket DA2: layout CSS/HTML, undone first (tests/da2_restore.py)
import handnote1_restore  # ticket HANDNOTE1: the newest change, undone first (tests/handnote1_restore.py)

from moonlight import api, disease_page, engine, fetch, ot_copy, trials, version  # noqa: E402

pytestmark = helper.MARKS

ROOT = pathlib.Path(__file__).resolve().parent.parent
CUT_XZ = ROOT / "tests" / "fixtures" / "corrtrial1" / "cut_26_12.sqlite.xz"
PINS = ROOT / "tests" / "corrtrial1" / "pages_off.json"
TODAY = __import__("datetime").date(2026, 12, 3)
SETTING = "CORRECTIONS_KEEP_TRIALS_ENABLED"

ALZHEIMER = "MONDO_0004975"
ALZHEIMER_SLUG = "alzheimer-disease"
CIRRHOSIS = "MONDO_0005155"
CIRRHOSIS_SLUG = "cirrhosis-of-liver"
WANTED = ((ALZHEIMER, ALZHEIMER_SLUG), (CIRRHOSIS, CIRRHOSIS_SLUG))

ATOMOXETINE = "CHEMBL641"
GUANFACINE = "CHEMBL862"
HYDROCHLOROTHIAZIDE = "CHEMBL435"
RESMETIROM = "CHEMBL3261331"
SEMAGLUTIDE = "CHEMBL2108724"
SODIUM_CHLORIDE = "CHEMBL1200574"
CONIVAPTAN = "CHEMBL1755"
MIRTAZAPINE = "CHEMBL654"

ATOMOXETINE_NCT = "NCT00191009"
GUANFACINE_NCT = "NCT03116126"

# The eight pairs that keep_out of looks_wrong hides from the In-trials boxes
# on the pinned 26.12 copy, with the class each reason supports.
APPROVAL_TYPE = (
    ("C-001", ATOMOXETINE, ALZHEIMER),
    ("C-002", GUANFACINE, ALZHEIMER),
    ("C-096", SODIUM_CHLORIDE, "MONDO_0005252"),  # heart failure
    ("C-098", MIRTAZAPINE, "MONDO_0013600"),  # insomnia
    ("C-139", CONIVAPTAN, "MONDO_0005252"),
)
TRIAL_TYPE = (
    ("C-088", RESMETIROM, CIRRHOSIS),
    ("C-090", SEMAGLUTIDE, CIRRHOSIS),
)
UNCLEAR = (
    ("C-119", HYDROCHLOROTHIAZIDE, "MONDO_0005081"),  # preeclampsia; title does not name it
)

# Guide and protein pages are not the homepage (MAIN 12, SRC1).
HOME_PATHS = ("web/", "moonlight/home_page.py", "moonlight/site_chrome.py")

P4 = helper.load_script("build_pages")


def _build(folder, on):
    """pages.sqlite for Alzheimer and cirrhosis, from the 26.12 cut."""
    import conftest
    cut = folder / "cut.sqlite"
    cut.write_bytes(lzma.decompress(CUT_XZ.read_bytes()))
    out = folder / "pages.sqlite"
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(fetch, "_post_json", fetch._post_json)
        mp.setattr(fetch, "_send", fetch._send)
        mp.setenv(ot_copy.FILE_ENV, str(cut))
        mp.setattr(conftest, "_years_on", True)
        if on:
            mp.setenv(SETTING, "1")
        else:
            mp.delenv(SETTING, raising=False)
        try:
            P4.build(cut, out, list(WANTED), workers=1, log=lambda line: None)
        finally:
            P4.stop_app()
            ot_copy.forget()
            api.forget_answers()
    return cut, out


def _site(built, monkeypatch, on):
    cut, pages = built
    monkeypatch.setenv(ot_copy.FILE_ENV, str(cut))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", P4.refuse_http)
    monkeypatch.setattr(fetch, "_post_json", P4.refuse_http)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(pages))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(api, "_today", lambda: TODAY)
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    if on:
        monkeypatch.setenv(SETTING, "1")
    else:
        monkeypatch.delenv(SETTING, raising=False)
    return TestClient(api.app, follow_redirects=False)


@pytest.fixture(scope="module")
def built_off(tmp_path_factory):
    return _build(tmp_path_factory.mktemp("corrtrial1_off"), on=False)


@pytest.fixture(scope="module")
def built_on(tmp_path_factory):
    return _build(tmp_path_factory.mktemp("corrtrial1_on"), on=True)


def pages_of(built, monkeypatch, on):
    site = _site(built, monkeypatch, on)
    found = {}
    try:
        for _disease_id, slug in WANTED:
            for view in helper.VIEWS:
                answer = site.get(f"/disease/{slug}{view}")
                assert answer.status_code == 200, (slug, view, answer.status_code)
                found[f"/disease/{slug}{view}"] = answer.text
    finally:
        ot_copy.forget()
        api.forget_answers()
    return found


@pytest.fixture
def off_pages(built_off, monkeypatch):
    return pages_of(built_off, monkeypatch, on=False)


@pytest.fixture
def on_pages(built_on, monkeypatch):
    return pages_of(built_on, monkeypatch, on=True)


def trial_boxes(html):
    """The two folded In-trials boxes, as HTML (empty string if missing)."""
    more = re.search(r'<details class="wider-box" id="more-trials-box".*?</details>', html, flags=re.S)
    new = re.search(r'<details class="wider-box" id="new-trials-box".*?</details>', html, flags=re.S)
    return (more.group(0) if more else "", new.group(0) if new else "")


def cards_in(box):
    return re.findall(r'<article class="card" data-slot="card".*?</article>', box, flags=re.S)


def one_card(box, name):
    found = [one for one in cards_in(box) if re.search(rf">\s*{re.escape(name)}\s*<", one)]
    assert len(found) == 1, (name, len(found), [re.search(r"<h3[^>]*>.*?</h3>", c, flags=re.S) for c in found])
    return found[0]


def in_trials_html(html):
    more, new = trial_boxes(html)
    return more + new


# ---- classification (no Open Targets cut) ---------------------------------


def test_the_switch_name_is_corrections_keep_trials_enabled():
    assert api.KEEP_TRIALS_SETTING == SETTING
    assert api._keep_trials_on() is False


def test_the_eight_pairs_are_classed_without_guessing():
    for cid, medicine_id, disease_id in APPROVAL_TYPE:
        assert engine.correction_trial_kind(medicine_id, disease_id) == engine.KIND_APPROVAL, cid
    for cid, medicine_id, disease_id in TRIAL_TYPE:
        assert engine.correction_trial_kind(medicine_id, disease_id) == engine.KIND_TRIAL, cid
    for cid, medicine_id, disease_id in UNCLEAR:
        assert engine.correction_trial_kind(medicine_id, disease_id) == engine.KIND_UNCLEAR, cid
    # C-005 is atomoxetine on Huntington: not one of the eight, so not guessed.
    assert engine.correction_trial_kind(ATOMOXETINE, "MONDO_0007739") == engine.KIND_UNCLEAR
    assert engine.correction_trial_kind("CHEMBL_NOT_A_CORRECTION", ALZHEIMER) == engine.KIND_UNCLEAR


def test_an_approval_type_correction_is_shown_when_it_has_a_clinicaltrials_gov_study():
    studies = {ATOMOXETINE: {"https://clinicaltrials.gov/study/" + ATOMOXETINE_NCT}}
    hide = engine.still_hide_from_trial_boxes(ALZHEIMER, studies)
    assert ATOMOXETINE not in hide
    assert GUANFACINE in hide  # no study handed over
    assert ATOMOXETINE in engine.looks_wrong(ALZHEIMER)


def test_a_trial_type_correction_stays_hidden_even_with_a_clinicaltrials_gov_study():
    studies = {RESMETIROM: {"https://clinicaltrials.gov/study/NCT03900429"}}
    hide = engine.still_hide_from_trial_boxes(CIRRHOSIS, studies)
    assert RESMETIROM in hide
    assert SEMAGLUTIDE in hide


def test_an_unclear_correction_stays_hidden_even_with_a_clinicaltrials_gov_study():
    studies = {HYDROCHLOROTHIAZIDE: {"https://clinicaltrials.gov/study/NCT03298802"}}
    hide = engine.still_hide_from_trial_boxes("MONDO_0005081", studies)
    assert HYDROCHLOROTHIAZIDE in hide


# ---- whole pages, switch on ----------------------------------------------


def test_the_whole_alzheimer_page_shows_atomoxetine_and_guanfacine_in_trials(on_pages):
    html = on_pages[f"/disease/{ALZHEIMER_SLUG}?tab=trials"]
    more, new = trial_boxes(html)
    box = more + new
    atomoxetine = one_card(box, "Atomoxetine")
    guanfacine = one_card(box, "Guanfacine")
    assert ATOMOXETINE_NCT in atomoxetine
    assert f"https://clinicaltrials.gov/study/{ATOMOXETINE_NCT}" in atomoxetine
    assert "Phase 2/3" in atomoxetine
    assert GUANFACINE_NCT in guanfacine
    assert f"https://clinicaltrials.gov/study/{GUANFACINE_NCT}" in guanfacine
    assert "Phase 3" in guanfacine


def test_resmetirom_is_still_absent_from_the_cirrhosis_in_trials_boxes(on_pages):
    html = on_pages[f"/disease/{CIRRHOSIS_SLUG}?tab=trials"]
    box = in_trials_html(html)
    assert "Resmetirom" not in box
    assert "CHEMBL3261331" not in box
    assert "NCT03900429" not in box


def test_the_approved_tab_is_unchanged_with_the_switch_on(built_off, built_on):
    """CORRTRIAL1 must not move a card on the Approved tab."""
    def facts(built, disease_id):
        import sqlite3
        _cut, pages = built
        con = sqlite3.connect(pages)
        row = con.execute("select facts from page where id=?", (disease_id,)).fetchone()
        con.close()
        return json.loads(row[0])

    for disease_id in (ALZHEIMER, CIRRHOSIS):
        off, on = facts(built_off, disease_id), facts(built_on, disease_id)
        for key in ("approved", "narrower", "wider_group", "wrong_approvals_box", "no_regulator_box"):
            assert off.get(key) == on.get(key), (disease_id, key)


# ---- switch off: pages match main ----------------------------------------


def test_with_the_switch_off_atomoxetine_and_guanfacine_stay_out_of_in_trials(off_pages):
    html = off_pages[f"/disease/{ALZHEIMER_SLUG}?tab=trials"]
    box = in_trials_html(html)
    assert "Atomoxetine" not in box
    assert "Guanfacine" not in box
    assert ATOMOXETINE_NCT not in box
    assert GUANFACINE_NCT not in box


def test_with_the_switch_off_pages_match_main(off_pages):
    import seo4_restore  # ticket SEO4: undo newest first
    found = {address: chrome.sha(da2_restore.restore(seo4_restore.restore(handnote1_restore.restore(html)))) for address, html in off_pages.items()}
    if os.environ.get("CORRTRIAL1_RECORD") == "1":
        PINS.parent.mkdir(parents=True, exist_ok=True)
        PINS.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    pins = json.loads(PINS.read_text(encoding="utf-8"))
    assert found == pins


def test_the_home_page_header_and_footer_are_unchanged():
    text = (ROOT / "moonlight" / "home_page.py").read_text(encoding="utf-8")
    assert text.startswith('"""Ticket HP-4.')
    assert 'SETTING = "HOME_V2_ENABLED"' in text
    assert (
        'H1 = "An open-source explorer of diseases, medicines and proteins, built from public '
        'research data."'
        in text
    )
