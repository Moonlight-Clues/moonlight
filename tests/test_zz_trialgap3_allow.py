"""Ticket TRIALGAP3. An allow list for the cards TRIALGAP2 adds, behind the same switch.

With TRIALS_FAMILY_FIX_ENABLED on, TRIALGAP2 adds 1,342 In-trials cards. A hand
read of each card's source trial (Claude Duet's D1 read) marked 1,145 right,
58 wrong and 139 unsure. moonlight/trialgap_allow.json holds the right ones,
less 15 whose shown name is a bare id or a placeholder. CORR6 and GAP4 add the
unsure cards a second read marked right (GAP4 leaves out 4 more named only by an
element). A card the TRIALGAP2 seats add is shown only when its (disease id,
medicine id) is on that list.
Like a guest list at a door: a new guest comes in only if the name is on it.
Cards already shown with the switch off are never asked.

With the switch off, the list is never read, so every page is the one main draws.

The two pages are drawn from TRIALGAP2's own cut of the pinned 26.12 copy
(tests/fixtures/trialgap2/alzheimer_psoriasis.sqlite.xz). No network.
"""

import csv
import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_zz_trialgap2 as tg2  # noqa: E402

from moonlight import engine  # noqa: E402
from moonlight.engine import sort_into_tabs  # noqa: E402
from moonlight.fetch import FAMILY_FIX_SETTING  # noqa: E402
from moonlight.filter import sort_paths  # noqa: E402

pytestmark = tg2.helper.MARKS

ROOT = pathlib.Path(__file__).resolve().parent.parent
ALLOW = ROOT / "moonlight" / "trialgap_allow.json"
SECOND_READ = ROOT / "docs" / "reports" / "trial_unsure_second_read.csv"  # ticket GAP4
# CORR6's six still-unsure cards kept on the list (berubicin, LX-2931, NOX-100, magnesium lactate,
# sovleplenib, frenlosirsen); its other eight stay off.
CORR6_KEPT = {
    ("HP_0006775", "CHEMBL4650261"),
    ("MONDO_0005277", "CHEMBL6068765"),
    ("MONDO_0005468", "CHEMBL4301787"),
    ("MONDO_0008383", "CHEMBL1852164"),
    ("MONDO_0016743", "CHEMBL2110580"),
    ("MONDO_0018905", "CHEMBL5095034"),
}
ALZHEIMER = tg2.ALZHEIMER
PSORIASIS = tg2.PSORIASIS
NERAMEXANE = "CHEMBL2110954"
TAURO = "CHEMBL408701"  # taurolithocholic acid: its four trials test TUDCA (D1: wrong)
TAURO_DISEASES = ("HP_0001395", "MONDO_0004976", "MONDO_0005155", "MONDO_0005301")
CT = tg2.CT
SALT = dict(all_seen=False, missing_ids=("CHEMBL_SALT",), missing_stages=(("CHEMBL_SALT", "UNKNOWN"),))
PHASES = {"Early Phase 1", "Phase 1", "Phase 1/2", "Phase 2", "Phase 2/3", "Phase 3"}

# Right in the D1 read, but the name shown is a bare id, a placeholder or an element.
NEEDS_A_DISPLAY_NAME = {
    ("HP_0010992", "CHEMBL5095507"),  # "Parent Of TAS-303"
    ("MONDO_0004967", "CHEMBL3688339"),  # "Melk Inhibitor"
    ("MONDO_0005083", "CHEMBL4301607"),  # "CHEMBL4301607", psoriasis
    ("MONDO_0005140", "CHEMBL4300465"),  # "Radium"
    ("MONDO_0005233", "CHEMBL4300465"),  # "Radium"
    ("MONDO_0005494", "CHEMBL3688339"),  # "Melk Inhibitor"
    ("MONDO_0005627", "CHEMBL4302507"),  # "Cesium" (GammaTile)
    ("MONDO_0007254", "CHEMBL3688339"),  # "Melk Inhibitor"
    ("MONDO_0008170", "CHEMBL4300465"),  # "Radium"
    ("MONDO_0008315", "CHEMBL4300465"),  # "Radium"
    ("MONDO_0011122", "CHEMBL4301607"),  # "CHEMBL4301607", obesity disorder
    ("MONDO_0011996", "CHEMBL3688339"),  # "Melk Inhibitor"
    ("MONDO_0018874", "CHEMBL3688339"),  # "Melk Inhibitor"
    ("MONDO_0018881", "CHEMBL3688339"),  # "Melk Inhibitor"
    ("MONDO_0020076", "CHEMBL3688339"),  # "Melk Inhibitor"
    # Ticket GAP4: right in the second read, but named only by an element.
    ("MONDO_0002158", "CHEMBL4300465"),  # "Radium", fallopian tube cancer
    ("MONDO_0006206", "CHEMBL4300465"),  # "Radium"
    ("MONDO_0015686", "CHEMBL4300465"),  # "Radium"
    ("MONDO_0018177", "CHEMBL4302507"),  # "Cesium" (GammaTile), glioblastoma
}


@pytest.fixture(autouse=True)
def _fresh_list():
    engine.forget_trialgap_allow()
    yield
    engine.forget_trialgap_allow()


def _tabs(entries, disease_id):
    return sort_into_tabs(sort_paths([]), [], [], [], on_list=list(entries), disease_id=disease_id)


def _new_card(family_id, name):
    return tg2._entry(family_id, name, "PHASE_3", reports=((CT, "PHASE_3"),), study_links=(CT,), **SALT)


# ---------------------------------------------------------------- the list

def test_the_allow_list_has_one_row_per_right_card_with_a_real_name():
    data = json.loads(ALLOW.read_text(encoding="utf-8"))
    rows = data["cards"]
    # Ticket CORR6 (MAIN 13): READ2's second read of 14 unsure cards, 6 right and 8 off.
    # Ticket GAP4 (MAIN 13): the second read of the other 125, 111 right (107 added) and 14 wrong.
    # Ticket REMAP1: two samarium lexidronam cards on the list (CORR6 had their samarium cards off).
    assert len(rows) == 1245 == data["counts"]["allowed"]
    assert data["counts"] == {"read": 1342, "right": 1264, "wrong": 78, "unsure": 0,
                              "needs_a_display_name": 19, "allowed": 1245}
    pairs = [(row["disease_id"], row["medicine_id"]) for row in rows]
    assert len(set(pairs)) == len(pairs)
    for row in rows:
        assert set(row) == engine.TRIALGAP_ALLOW_KEYS
        assert row["phase"] in PHASES
        assert row["nct_ids"] and all(nct.startswith("NCT") for nct in row["nct_ids"])
        assert row["reason"].strip()
    assert not NEEDS_A_DISPLAY_NAME & set(pairs)
    assert len(NEEDS_A_DISPLAY_NAME) == 19
    assert engine.trialgap_allowed() == set(pairs)
    assert (ALZHEIMER, NERAMEXANE) in engine.trialgap_allowed()
    assert not {(disease, TAURO) for disease in TAURO_DISEASES} & engine.trialgap_allowed()


def test_gap4_follows_the_second_read_of_the_unsure_cards():
    """Ticket GAP4. Every RIGHT card of docs/reports/trial_unsure_second_read.csv is on the list
    unless named only by an element; every WRONG card stays off; the 14 still unsure follow CORR6
    (docs/reports/corr6_list.md: 6 kept, 8 off)."""
    with SECOND_READ.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 139
    verdict = {(row["disease_id"], row["medicine_id"]): row["new_verdict"] for row in rows}
    assert len(verdict) == 139
    allowed = engine.trialgap_allowed()
    right = {pair for pair, said in verdict.items() if said == "RIGHT"}
    wrong = {pair for pair, said in verdict.items() if said == "WRONG"}
    unsure = {pair for pair, said in verdict.items() if said == "STILL_UNSURE"}
    assert (len(right), len(wrong), len(unsure)) == (111, 14, 14)
    assert right - allowed == right & NEEDS_A_DISPLAY_NAME
    assert len(right & allowed) == 107
    assert not wrong & allowed
    assert unsure & allowed == CORR6_KEPT
    for pair in right & allowed:
        row = next(card for card in json.loads(ALLOW.read_text(encoding="utf-8"))["cards"]
                   if (card["disease_id"], card["medicine_id"]) == pair)
        assert row["reason"].endswith("(GAP4)")


def test_a_row_written_another_way_is_refused(monkeypatch):
    monkeypatch.setattr(engine, "_read_trialgap_allow",
                        lambda: {"cards": [{"disease_id": ALZHEIMER, "medicine_id": NERAMEXANE}]})
    with pytest.raises(ValueError):
        engine.trialgap_allowed()


# ---------------------------------------------------------------- the door, one card at a time

def test_with_the_switch_on_a_right_card_shows_and_a_wrong_one_does_not(monkeypatch):
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    shown = _tabs([_new_card(NERAMEXANE, "NERAMEXANE")], ALZHEIMER)
    assert [card.id for card in shown.new_in_trials] == [NERAMEXANE]
    tauro = _new_card(TAURO, "TAUROLITHOCHOLIC ACID")
    for disease_id in TAURO_DISEASES:
        assert _tabs([tauro], disease_id).new_in_trials == []
    # The seat rules alone (no page named) would add it: the list is what keeps it out.
    assert [card.id for card in _tabs([tauro], None).new_in_trials] == [TAURO]


def test_a_card_already_shown_with_the_switch_off_is_never_asked(monkeypatch):
    """Not on the list, but main already shows it: it stays, with the switch on too."""
    entry = tg2._entry("CHEMBL_OLD", "OLD", "PHASE_2", all_seen=True,
                       reports=((CT, "PHASE_2"),), study_links=(CT,))
    monkeypatch.delenv(FAMILY_FIX_SETTING, raising=False)
    assert [card.id for card in _tabs([entry], ALZHEIMER).new_in_trials] == ["CHEMBL_OLD"]
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    assert [card.id for card in _tabs([entry], ALZHEIMER).new_in_trials] == ["CHEMBL_OLD"]


def test_a_too_broad_parent_card_needs_the_list_too(monkeypatch):
    """The other TRIALGAP2 seat (more_in_trials) goes through the same door."""
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    entry = tg2._entry("CHEMBL_A", "ALPHA", "PHASE_2", best="APPROVAL",
                       reports=((CT, "PHASE_2"),), study_links=(CT,))
    broad = tg2._neighbour(tg2.BROAD, "immune system disorder")
    tabs = sort_into_tabs(sort_paths([]), [], [], [broad], on_list=[entry], disease_id=PSORIASIS)
    assert tabs.more_in_trials == []
    monkeypatch.setattr(engine, "_read_trialgap_allow", lambda: {"cards": [
        {"disease_id": PSORIASIS, "medicine_id": "CHEMBL_A", "nct_ids": ["NCT06774261"],
         "phase": "Phase 2", "reason": "test row"}]})
    engine.forget_trialgap_allow()
    tabs = sort_into_tabs(sort_paths([]), [], [], [broad], on_list=[entry], disease_id=PSORIASIS)
    assert [card.id for card in tabs.more_in_trials] == ["CHEMBL_A"]


def test_with_the_switch_off_the_list_is_never_read(monkeypatch):
    def refuse():
        raise AssertionError("the allow list was read with the switch off")

    monkeypatch.setattr(engine, "_read_trialgap_allow", refuse)
    monkeypatch.delenv(FAMILY_FIX_SETTING, raising=False)
    tauro = _new_card(TAURO, "TAUROLITHOCHOLIC ACID")
    assert _tabs([tauro], TAURO_DISEASES[0]).new_in_trials == []  # main's rule: not wholly seen


# ---------------------------------------------------------------- the two pages

@pytest.fixture(scope="module")
def on_pages(tmp_path_factory):
    engine.forget_trialgap_allow()
    folder = tmp_path_factory.mktemp("trialgap3-on")
    built = tg2._build(folder, [(ALZHEIMER, "alzheimer-disease"), (PSORIASIS, "psoriasis")], switch=True)
    engine.forget_trialgap_allow()
    return built


@pytest.fixture(scope="module")
def open_door_pages(tmp_path_factory):
    """The switch on with every TRIALGAP2 card let in: what TRIALGAP2 alone draws."""
    engine.forget_trialgap_allow()
    folder = tmp_path_factory.mktemp("trialgap3-open")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(engine, "_on_the_allow_list", lambda cards, rows, disease_id: cards)
        built = tg2._build(folder, [(ALZHEIMER, "alzheimer-disease"), (PSORIASIS, "psoriasis")],
                           switch=True)
    engine.forget_trialgap_allow()
    return built


@pytest.fixture(scope="module")
def off_pages(tmp_path_factory):
    """The switch off, with a list that may not be read."""
    engine.forget_trialgap_allow()
    folder = tmp_path_factory.mktemp("trialgap3-off")

    def refuse():
        raise AssertionError("the allow list was read with the switch off")

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(engine, "_read_trialgap_allow", refuse)
        built = tg2._build(folder, [(ALZHEIMER, "alzheimer-disease"), (PSORIASIS, "psoriasis")],
                           switch=False)
    engine.forget_trialgap_allow()
    return built


def test_alzheimer_shows_neramexane_with_the_switch_on(on_pages, monkeypatch):
    html = tg2._page(on_pages, monkeypatch, "alzheimer-disease")
    new = tg2._between(html, 'id="new-trials-cards"', 'id="ctgov-only-box"')
    assert "Neramexane" in new
    assert "Phase 1" in tg2._article(new, "Phenserine")


def test_psoriasis_keeps_tacrolimus_and_leaves_out_the_cards_not_on_the_list(
        on_pages, open_door_pages, monkeypatch):
    """Lomecitinib (unsure: the record names only BMS-986322) and the card named
    "CHEMBL4301607" (needs a display name) are TRIALGAP2 cards that stay out.
    Ticket DEUT1 (Shreshth, 13 Dec 2026): the trial is lomedeucitinib's, now its
    own medicine, so Lomecitinib is not a card even with the door open, and
    Lomedeucitinib shows whatever the list says."""
    opened = tg2._page(open_door_pages, monkeypatch, "psoriasis")
    opened_new = tg2._between(opened, 'id="new-trials-cards"', 'id="ctgov-only-box"')
    assert "CHEMBL4301607" in opened_new
    assert "Lomecitinib" not in opened_new and "Lomedeucitinib" in opened_new  # ticket DEUT1
    html = tg2._page(on_pages, monkeypatch, "psoriasis")
    more = tg2._between(html, 'id="more-trials-cards"', 'id="new-trials-box"')
    new = tg2._between(html, 'id="new-trials-cards"', 'id="ctgov-only-box"')
    assert "Tacrolimus" in more
    assert "Lomecitinib" not in new
    assert "Lomedeucitinib" in new  # ticket DEUT1
    assert "CHEMBL4301607" not in new
    assert "Hypericin" in new  # right in the D1 read


def test_with_the_switch_off_both_pages_are_drawn_without_reading_the_list(
        off_pages, on_pages, monkeypatch):
    for slug in ("alzheimer-disease", "psoriasis"):
        off = tg2._page(off_pages, monkeypatch, slug)
        assert "Neramexane" not in tg2._between(off, 'id="new-trials-box"', 'id="ctgov-only-box"')
    assert "Tacrolimus" not in tg2._between(tg2._page(off_pages, monkeypatch, "psoriasis"),
                                            'id="more-trials-box"', 'id="new-trials-box"')
