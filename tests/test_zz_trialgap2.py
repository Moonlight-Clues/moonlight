"""Ticket TRIALGAP2. Two seats behind TRIALS_FAMILY_FIX_ENABLED, off unless set.

With the switch off, a page is the one main draws. With it on:
- a medicine approved for nothing joins "New medicines in trials" when every
  relative missing from this disease's list is in our copy and unapproved
  (Neramexane on Alzheimer disease);
- a medicine approved only through a group that is too broad stays in the
  trial box (Tacrolimus on psoriasis);
- a new card's phase is the ClinicalTrials.gov report's phase when there
  is one, and that link is listed before a TTD page (Phenserine on
  Alzheimer disease is Phase 1, not the TTD Phase 3). A card already
  shown keeps the phase and the link it shows with the switch off.

The two pages are drawn from tests/fixtures/trialgap2/alzheimer_psoriasis.sqlite.xz,
a cut of the pinned Open Targets 26.12 copy (moonlight/ot_pin.json) holding
Alzheimer disease (MONDO_0004975), psoriasis (MONDO_0005083) and what their
pages read. No network.
"""

import lzma
import os
import pathlib
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import chrome  # noqa: E402
import chg2_restore  # noqa: E402
import da2_restore  # ticket DA2: layout CSS/HTML, undone first (tests/da2_restore.py)
import corr2a_restore  # noqa: E402
import corr3_restore  # noqa: E402
import title3_restore  # noqa: E402  (ticket TITLE3/TITLE4: tests/title3_restore.py)
import first1_restore  # noqa: E402
import test_ot2_pinned_pages_26_12 as ot2  # noqa: E402
import title1_restore  # noqa: E402
import ui3_restore  # noqa: E402
import handnote1_restore  # ticket HANDNOTE1: the newest change, undone first (tests/handnote1_restore.py)

from moonlight import api, disease_page, fetch, ot_copy, trials, version  # noqa: E402
from moonlight.engine import PARENT, Neighbour, sort_into_tabs  # noqa: E402
from moonlight.fetch import FAMILY_FIX_SETTING, Listed, OnList  # noqa: E402
from moonlight.filter import sort_paths  # noqa: E402
from moonlight.records import Disease, Medicine, MedicineForm  # noqa: E402

pytestmark = helper.MARKS

ROOT = pathlib.Path(__file__).resolve().parent.parent
CUT = ROOT / "tests" / "fixtures" / "trialgap2" / "alzheimer_psoriasis.sqlite.xz"
ALZHEIMER = "MONDO_0004975"
PSORIASIS = "MONDO_0005083"
BROAD = "MONDO_0005046"  # immune system disorder, on broad_groups.json
REAL_PARENT = "MONDO_0002406"  # dermatitis, not on that list
CT = "https://clinicaltrials.gov/study/NCT06774261"
TTD = "https://ttd.idrblab.cn/data/drug/details/D07CIN"
ATC = "https://atcddd.fhi.no/atc_ddd_index/?code=L02BG05"
TAURO_TRIAL = "https://clinicaltrials.gov/study/NCT03878654"
ASTHMA = "MONDO_0004979"
TAURO = "CHEMBL408701"
AZIMILIDE = "CHEMBL123558"
FLUTTER = "MONDO_0005310"
AZIMILIDE_TRIAL = "https://clinicaltrials.gov/study/NCT00035464"
INUPADENANT = "CHEMBL4650331"
HNSCC = "MONDO_0010150"
INUPADENANT_TRIAL = "https://clinicaltrials.gov/study/NCT05060432"


def _form(family_id, name, best, stage, withdrawn=False):
    return MedicineForm(id=family_id, name=name, best_stage=best, disease_stage=stage,
                        withdrawn=withdrawn)


def _entry(family_id, name, stage, best="PHASE_3", withdrawn=False, all_seen=True,
           missing_ids=(), missing_stages=(), reports=None, study_links=()):
    if reports is None:
        reports = ((f"https://example.org/{family_id}", stage),)
    return OnList(medicine=Medicine(name=name, forms=(_form(family_id, name, best, stage, withdrawn),)),
                  reports=tuple(reports), all_seen=all_seen, study_links=tuple(study_links),
                  missing_ids=tuple(missing_ids), missing_stages=tuple(missing_stages))


def _tabs(entries, neighbours=()):
    return sort_into_tabs(sort_paths([]), [], [], list(neighbours), on_list=list(entries))


def _neighbour(disease_id, name, family_id="CHEMBL_A", medicine="ALPHA"):
    listed = Listed(id=family_id, name=medicine, forms=((family_id, medicine),), sources=(), approved=True)
    return Neighbour(PARENT, Disease(id=disease_id, name=name), approved=(listed,), withdrawn=())


def _build(folder, slugs, switch):
    """pages.sqlite for these (id, slug) pairs. switch on fills the two seats."""
    import conftest
    cut = folder / "cut.sqlite"
    cut.write_bytes(lzma.decompress(CUT.read_bytes()))
    out = folder / "pages.sqlite"
    if switch:
        os.environ[FAMILY_FIX_SETTING] = "1"
    else:
        os.environ.pop(FAMILY_FIX_SETTING, None)
    try:
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(fetch, "_post_json", fetch._post_json)
            mp.setattr(fetch, "_send", fetch._send)
            mp.setenv(ot_copy.FILE_ENV, str(cut))
            mp.setattr(conftest, "_years_on", True)
            helper.P4.build(cut, out, slugs, workers=1, log=lambda line: None)
    finally:
        os.environ.pop(FAMILY_FIX_SETTING, None)
        helper.P4.stop_app()
        ot_copy.forget()
        api.forget_answers()
    return cut, out


@pytest.fixture(scope="module")
def on_pages(tmp_path_factory):
    folder = tmp_path_factory.mktemp("trialgap2-on")
    return _build(folder, [(ALZHEIMER, "alzheimer-disease"), (PSORIASIS, "psoriasis")], switch=True)


def _page(built, monkeypatch, slug):
    cut, pages = built
    monkeypatch.delenv(FAMILY_FIX_SETTING, raising=False)
    monkeypatch.setenv(ot_copy.FILE_ENV, str(cut))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", helper.P4.refuse_http)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(pages))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(api, "_today", lambda: ot2.TODAY)
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    site = TestClient(api.app, follow_redirects=False)
    try:
        answer = site.get(f"/disease/{slug}?tab=trials")
    finally:
        ot_copy.forget()
        api.forget_answers()
    assert answer.status_code == 200, slug
    return answer.text


def _between(html, start, end):
    at = html.index(start)
    return html[at:html.index(end, at)]


def _article(html, name):
    found = ["<article" + part.split("</article>", 1)[0]
             for part in html.split("<article") if name in part]
    assert len(found) == 1, (name, len(found))
    return found[0]


# ---------------------------------------------------------------- the rules, one at a time

def test_the_switch_is_off_unless_it_is_set(monkeypatch):
    monkeypatch.delenv(FAMILY_FIX_SETTING, raising=False)
    assert FAMILY_FIX_SETTING == "TRIALS_FAMILY_FIX_ENABLED"
    assert fetch.family_fix_on() is False


def test_a_missing_unapproved_relative_joins_the_new_box_only_with_the_switch_on(monkeypatch):
    """Like neramexane: the salt has no row here, and our copy says it is not approved.
    MAIN 12: the new card also has a ClinicalTrials.gov link."""
    entry = _entry("CHEMBL_A", "NERAMEXANE", "PHASE_3", all_seen=False,
                   missing_ids=("CHEMBL_SALT",), missing_stages=(("CHEMBL_SALT", "UNKNOWN"),),
                   reports=((CT, "PHASE_3"),), study_links=(CT,))
    monkeypatch.delenv(FAMILY_FIX_SETTING, raising=False)
    assert _tabs([entry]).new_in_trials == []
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    assert [card.id for card in _tabs([entry]).new_in_trials] == ["CHEMBL_A"]


def test_an_approved_relative_stays_out(monkeypatch):
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    entry = _entry("CHEMBL_A", "ALPHA", "PHASE_2", all_seen=False,
                   missing_ids=("CHEMBL_SALT",), missing_stages=(("CHEMBL_SALT", "APPROVAL"),))
    assert _tabs([entry]).new_in_trials == []


def test_a_relative_missing_from_the_copy_stays_out(monkeypatch):
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    entry = _entry("CHEMBL_A", "ALPHA", "PHASE_2", all_seen=False,
                   missing_ids=("CHEMBL_GONE",), missing_stages=())
    assert _tabs([entry]).new_in_trials == []


def test_a_withdrawn_medicine_stays_out_with_the_switch_on(monkeypatch):
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    entry = _entry("CHEMBL_A", "ALPHA", "PHASE_2", withdrawn=True, all_seen=False,
                   missing_ids=("CHEMBL_SALT",), missing_stages=(("CHEMBL_SALT", "PHASE_1"),))
    assert _tabs([entry]).new_in_trials == []


def test_only_a_too_broad_parent_stays_in_the_trial_box_with_the_switch_on(monkeypatch):
    entry = _entry("CHEMBL_A", "ALPHA", "PHASE_2", best="APPROVAL",
                   reports=((CT, "PHASE_2"),), study_links=(CT,))
    broad = _neighbour(BROAD, "immune system disorder")
    monkeypatch.delenv(FAMILY_FIX_SETTING, raising=False)
    off = _tabs([entry], [broad])
    assert off.more_in_trials == [] and off.wider_group == []
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    on = _tabs([entry], [broad])
    assert [card.id for card in on.more_in_trials] == ["CHEMBL_A"]
    assert on.wider_group == []


def test_a_new_card_with_only_a_ttd_or_atc_link_stays_out(monkeypatch):
    """MAIN 12. A seat this ticket adds needs a ClinicalTrials.gov link.
    Talabostat and Trovirdine had only a TTD page. Vorozole had only the ATC index."""
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    salt = dict(missing_ids=("CHEMBL_SALT",), missing_stages=(("CHEMBL_SALT", "UNKNOWN"),),
                all_seen=False)
    ttd = _entry("CHEMBL_TTD", "TALABOSTAT", "PHASE_3", reports=((TTD, "PHASE_3"),), **salt)
    atc = _entry("CHEMBL_ATC", "VOROZOLE", "PHASE_2", reports=((ATC, "PHASE_2"),), **salt)
    both = _tabs([ttd, atc])
    assert both.new_in_trials == []
    broad = _neighbour(BROAD, "immune system disorder")
    parent = _entry("CHEMBL_A", "ALPHA", "PHASE_2", best="APPROVAL",
                    reports=((TTD, "PHASE_2"),))
    assert _tabs([parent], [broad]).more_in_trials == []
    # The same family card joins once a register link is there.
    seated = _entry("CHEMBL_TTD", "TALABOSTAT", "PHASE_3",
                    reports=((TTD, "PHASE_3"), (CT, "PHASE_3")), study_links=(CT,), **salt)
    assert [card.id for card in _tabs([seated]).new_in_trials] == ["CHEMBL_TTD"]


def test_a_card_already_shown_keeps_its_ttd_link(monkeypatch):
    """MAIN 12. Cards already on main are not asked for a register link,
    and they keep the phase and the first link they show with the switch off."""
    entry = _entry("CHEMBL_A", "ALPHA", "PHASE_3", all_seen=True,
                   reports=((TTD, "PHASE_3"), (CT, "PHASE_1")), study_links=(CT,))
    monkeypatch.delenv(FAMILY_FIX_SETTING, raising=False)
    off = _tabs([entry]).new_in_trials[0]
    assert off.stage == "PHASE_3" and off.sources[0] == TTD
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    on = _tabs([entry]).new_in_trials[0]
    assert on.stage == "PHASE_3" and on.sources[0] == TTD


def test_taurolithocholic_acid_on_asthma_is_left_out():
    """MAIN 12. NCT03878654 tests TUDCA, a different molecule. The row carries
    the trial link as its source. A reason is not a key this file accepts."""
    import json
    from moonlight.engine import keep_out, left_out_by_hand, pushes_wrong_way
    rows = json.loads((ROOT / "moonlight" / "left_out.json").read_text(encoding="utf-8"))
    found = [row for row in rows if row.get("medicine_id") == TAURO and row.get("disease_id") == ASTHMA]
    assert found == [{
        "medicine_id": TAURO,
        "disease_id": ASTHMA,
        "date": "2026-12-10",
        "source": TAURO_TRIAL,
    }]
    assert (TAURO, ASTHMA) in left_out_by_hand()
    assert TAURO in pushes_wrong_way(ASTHMA)
    card = _tabs([_entry(TAURO, "TAUROLITHOCHOLIC ACID", "PHASE_1", all_seen=True,
                         reports=((CT, "PHASE_1"),), study_links=(CT,))]).new_in_trials[0]
    assert keep_out([card], [TAURO]) == []


def test_azimilide_and_inupadenant_are_left_out():
    """MAIN 12. Azimilide's trial is atrial fibrillation only. Inupadenant's
    head and neck arms do not give inupadenant. Each row uses the trial link
    the pinned copy records for that pair."""
    import json
    from moonlight.engine import left_out_by_hand
    rows = json.loads((ROOT / "moonlight" / "left_out.json").read_text(encoding="utf-8"))
    wanted = [
        {"medicine_id": AZIMILIDE, "disease_id": FLUTTER, "date": "2026-12-10",
         "source": AZIMILIDE_TRIAL},
        {"medicine_id": INUPADENANT, "disease_id": HNSCC, "date": "2026-12-10",
         "source": INUPADENANT_TRIAL},
    ]
    assert [row for row in rows if row.get("medicine_id") in {AZIMILIDE, INUPADENANT}] == wanted
    assert {(AZIMILIDE, FLUTTER), (INUPADENANT, HNSCC)} <= left_out_by_hand()


def test_a_real_wider_group_stays_in_its_box(monkeypatch):
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    entry = _entry("CHEMBL_A", "ALPHA", "PHASE_2", best="APPROVAL")
    tabs = _tabs([entry], [_neighbour(REAL_PARENT, "dermatitis")])
    assert [card.id for card in tabs.wider_group] == ["CHEMBL_A"]
    assert tabs.more_in_trials == []


def test_the_phase_comes_from_the_register_only_for_a_new_card(monkeypatch):
    """Phenserine is a new card: TTD says Phase 3, the register link says Phase 1.
    The register link is listed first even when TTD is written first and the
    two reports share a stage."""
    salt = dict(all_seen=False, missing_ids=("CHEMBL_SALT",),
                missing_stages=(("CHEMBL_SALT", "UNKNOWN"),))
    entry = _entry("CHEMBL74926", "PHENSERINE", "PHASE_3",
                   reports=((TTD, "PHASE_3"), (CT, "PHASE_1")), study_links=(CT,), **salt)
    monkeypatch.delenv(FAMILY_FIX_SETTING, raising=False)
    assert _tabs([entry]).new_in_trials == []
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    on = _tabs([entry]).new_in_trials[0]
    assert on.stage == "PHASE_1" and on.sources[0] == CT and TTD in on.sources[1:]
    same_stage = _entry("CHEMBL_B", "BETA", "PHASE_2",
                        reports=((TTD, "PHASE_2"), (CT, "PHASE_2")), study_links=(CT,), **salt)
    listed = _tabs([same_stage]).new_in_trials[0]
    assert listed.sources[0] == CT and TTD in listed.sources[1:]
    # A card already in the other trial box keeps its phase. A new broad-parent
    # card takes the register's phase and lists that link first.
    shown = _entry("CHEMBL_OLD", "OLD", "PHASE_3", best="APPROVAL",
                   reports=((TTD, "PHASE_3"), (CT, "PHASE_1")), study_links=(CT,))
    kept = _tabs([shown]).more_in_trials[0]
    assert kept.stage == "PHASE_3" and kept.sources[0] == TTD
    parent = _entry("CHEMBL_A", "ALPHA", "PHASE_3", best="APPROVAL",
                    reports=((TTD, "PHASE_3"), (CT, "PHASE_1")), study_links=(CT,))
    added = _tabs([parent], [_neighbour(BROAD, "immune system disorder")]).more_in_trials[0]
    assert added.stage == "PHASE_1" and added.sources[0] == CT


def test_a_new_card_is_not_added_when_its_trial_is_already_on_another_card(monkeypatch):
    """(+)-Pentazocine on bipolar disorder. Pentazocine's card already has
    NCT00125931, and that is the new card's only ClinicalTrials.gov link."""
    shared = "https://clinicaltrials.gov/study/NCT00125931"
    other = "https://clinicaltrials.gov/study/NCT00431184"
    salt = dict(all_seen=False, missing_ids=("CHEMBL_SALT",),
                missing_stages=(("CHEMBL_SALT", "UNKNOWN"),))
    shown = _entry("CHEMBL100116", "PENTAZOCINE", "PHASE_2", best="APPROVAL", all_seen=False,
                   reports=((shared, "PHASE_2"), (other, "PHASE_2")),
                   study_links=(shared, other))
    extra = _entry("CHEMBL60542", "(+)-PENTAZOCINE", "PHASE_2", best="PHASE_2",
                   reports=((shared, "PHASE_2"),), study_links=(shared,), **salt)
    monkeypatch.delenv(FAMILY_FIX_SETTING, raising=False)
    off = _tabs([shown, extra])
    assert [card.id for card in off.more_in_trials] == ["CHEMBL100116"]
    assert off.new_in_trials == []
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    on = _tabs([shown, extra])
    assert [card.id for card in on.more_in_trials] == ["CHEMBL100116"]
    assert on.new_in_trials == []
    # One register link that no other card has still earns the seat.
    both = _entry("CHEMBL_BOTH", "BOTH", "PHASE_2", best="PHASE_2",
                  reports=((shared, "PHASE_2"), (CT, "PHASE_2")),
                  study_links=(shared, CT), **salt)
    seated = _tabs([shown, both])
    assert [card.id for card in seated.new_in_trials] == ["CHEMBL_BOTH"]
    # Two new cards and one trial: the first kept card stays, the copy does not.
    first = _entry("CHEMBL_A", "ALPHA", "PHASE_2", best="PHASE_2",
                   reports=((CT, "PHASE_2"),), study_links=(CT,), **salt)
    second = _entry("CHEMBL_B", "BETA", "PHASE_2", best="PHASE_2",
                    reports=((CT, "PHASE_2"),), study_links=(CT,), **salt)
    pair = _tabs([second, first])
    assert [card.id for card in pair.new_in_trials] == ["CHEMBL_A"]


# ---------------------------------------------------------------- the two pages

def test_alzheimer_shows_neramexane_and_phenserine_at_phase_1(on_pages, monkeypatch):
    html = _page(on_pages, monkeypatch, "alzheimer-disease")
    new = _between(html, 'id="new-trials-cards"', 'id="ctgov-only-box"')
    assert "Neramexane" in new
    card = _article(new, "Phenserine")
    assert "Phase 1" in card
    assert "Phase 3" not in card
    assert CT in card
    assert TTD not in card


def test_psoriasis_shows_tacrolimus(on_pages, monkeypatch):
    html = _page(on_pages, monkeypatch, "psoriasis")
    more = _between(html, 'id="more-trials-cards"', 'id="new-trials-box"')
    assert "Tacrolimus" in more


# ---------------------------------------------------------------- switch off matches main

@pytest.fixture(scope="module")
def pinned(tmp_path_factory):
    os.environ.pop(FAMILY_FIX_SETTING, None)
    return helper.build_pages(tmp_path_factory.mktemp("trialgap2-off"), cut_xz=helper.CUT_26_12)


def test_with_the_switch_off_the_pinned_pages_match_main(pinned, monkeypatch, no_hidden_trials):
    """The 72 proof addresses, switch off, hash to the pins on main."""
    monkeypatch.delenv(FAMILY_FIX_SETTING, raising=False)
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)
    real = chrome.sha
    monkeypatch.setattr(
        chrome, "sha",
        lambda text: real(da2_restore.restore(chg2_restore.restore(first1_restore.restore(corr2a_restore.restore(
            ui3_restore.restore(corr3_restore.restore(title1_restore.restore(handnote1_restore.restore(text))))))))))
    found = ot2.draw(pinned, monkeypatch)
    pins = __import__("json").loads(ot2.PINS.read_text(encoding="utf-8"))
    assert found == pins
