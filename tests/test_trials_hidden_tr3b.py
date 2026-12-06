"""Ticket TR3b. Hide 635 Open Targets trial pairs from Recruiting now only.

TR1 + TR2 (two models, 4 Dec) called 651 Open Targets-linked pairs unrelated
(fixtures/tr3_open_targets_pairs.csv). 16 of them are right after all, by
Open Targets' own exact synonyms: every pair on "Guillain-Barre syndrome,
familial" (MONDO_0007691, 11 CIDP trials) and every pair on "freckles"
(EFO_0003963, 5 melasma trials). The other 635 are moonlight/trials_hidden.json.

MAIN 8, decision (d): a hidden pair is left out of the page's Recruiting now
panel only (and so the printout's Recruiting section, which the page builds
from the same answer). Card trial rows, the In trials count line, and which
tab or box a medicine is in do not change. The list is deleted in the 26.12
move.

No network: the frozen trials file (tests/conftest.py) and saved Open Targets
answers (fixtures/MONDO_0015924) only.
"""

import csv
import datetime
import json
import pathlib
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import api, hand_list_moves, trials
from test_api import PAH_ID, offline, with_saved_targets  # noqa: F401  (offline is autouse there; used here too)

ROOT = pathlib.Path(__file__).resolve().parent.parent
HIDE_FILE = ROOT / "moonlight" / "trials_hidden.json"
SOURCE = "TR1 + TR2, two models, 4 Dec"
SYNONYM_RIGHT = {"MONDO_0007691": 11, "EFO_0003963": 5}  # GBS familial, freckles
TODAY = datetime.date(2026, 12, 1)  # the frozen file was checked on 30 Nov


def _pairs(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return [(row["disease_id"], row["nct_id"]) for row in csv.DictReader(handle)]


HIDE = json.loads(HIDE_FILE.read_text(encoding="utf-8"))
HIDDEN = [(entry["disease_id"], entry["nct_id"]) for entry in HIDE]
OPEN_TARGETS = _pairs(ROOT / "fixtures" / "tr3_open_targets_pairs.csv")
KEEP = _pairs(ROOT / "fixtures" / "tr3_keep_pairs.csv")
REGISTER = _pairs(ROOT / "fixtures" / "tr3_register_pairs.csv")
SIXTEEN = [pair for pair in OPEN_TARGETS if pair[0] in SYNONYM_RIGHT]


@pytest.fixture(scope="module")
def frozen():
    file = trials.Trials.open()
    assert file is not None, "the frozen trials file is missing"
    yield file
    file.close()


def _panel_ncts(disease_id, file):
    got = api._recruiting(disease_id, file, today=TODAY)
    return {item["nct_id"] for item in got["trials"]} if got else set()


# ---------------------------------------------------------------- the list

def test_the_list_is_the_651_without_the_16_synonym_pairs_in_the_same_order():
    assert len(OPEN_TARGETS) == 651
    assert len(SIXTEEN) == 16
    for disease_id, count in SYNONYM_RIGHT.items():
        assert sum(1 for pair in SIXTEEN if pair[0] == disease_id) == count
    assert HIDDEN == [pair for pair in OPEN_TARGETS if pair not in SIXTEEN]
    assert len(HIDDEN) == len(set(HIDDEN)) == 635


def test_every_entry_is_disease_nct_and_the_source_line():
    assert all(set(entry) == {"disease_id", "nct_id", "source"} for entry in HIDE)
    assert all(entry["source"] == SOURCE for entry in HIDE)


def test_no_keep_pair_and_no_register_pair_is_on_the_list():
    assert not set(HIDDEN) & set(KEEP)
    assert not set(HIDDEN) & set(REGISTER)


def test_the_app_reads_the_whole_list():
    # OT2 (MAIN 9, hand lists follow their disease): the 3 entries on EFO_0803536, a measurement in
    # 26.12, apply nowhere; every other entry applies to its disease (or a retired id's successor).
    applied = {(hand_list_moves.disease_for_hand_lists(d), n) for d, n in HIDDEN}
    applied = {(d, n) for d, n in applied if d is not None}
    assert sum(len(ncts) for ncts in api._HIDDEN_TRIALS.values()) == 632 == len(applied)
    assert {(d, n) for d, ncts in api._HIDDEN_TRIALS.items() for n in ncts} == applied


# ------------------------------------------------------ Recruiting now

def test_no_hidden_pair_is_on_its_pages_recruiting_now(frozen):
    by_disease = {}
    for disease_id, nct in HIDDEN:
        disease_id = hand_list_moves.disease_for_hand_lists(disease_id)  # OT2 (MAIN 9)
        if disease_id is not None:
            by_disease.setdefault(disease_id, set()).add(nct)
    for disease_id, ncts in by_disease.items():
        assert not _panel_ncts(disease_id, frozen) & ncts, disease_id


def test_the_frozen_file_really_had_them_before_hiding(frozen):
    """So the test above is not passing on an empty panel."""
    with patch.object(api, "_HIDDEN_TRIALS", {}):
        before = sum(1 for d, n in HIDDEN if n in _panel_ncts(d, frozen))
    assert before >= 600


def test_the_counts_and_countries_are_worked_out_without_the_hidden_trials(frozen):
    disease_id = "MONDO_0007896"  # acute monocytic leukemia: NCT03418038 hidden
    got = api._recruiting(disease_id, frozen, today=TODAY)
    assert "NCT03418038" not in {t["nct_id"] for t in got["trials"]}
    assert got["total"] == sum(t["status"] == "RECRUITING" for t in got["trials"])
    assert got["by_invitation_total"] == sum(t["status"] == trials.BY_INVITATION for t in got["trials"])
    for country in got["countries"]:
        assert country["count"] == sum(country["name"] in t["countries"] for t in got["trials"]
                                       if t["status"] == "RECRUITING")


def test_a_panel_left_with_no_recruiting_trial_is_not_shown(frozen):
    disease_id = "MONDO_0006513"  # estrogen-receptor negative breast cancer
    with patch.object(api, "_HIDDEN_TRIALS", {}):
        assert api._recruiting(disease_id, frozen, today=TODAY)["total"] >= 1
    assert api._recruiting(disease_id, frozen, today=TODAY)["total"] == 0


def test_the_99_keep_pairs_still_show_where_the_file_has_them(frozen):
    with patch.object(api, "_HIDDEN_TRIALS", {}):
        shown_before = [pair for pair in KEEP if pair[1] in _panel_ncts(pair[0], frozen)]
    assert len(shown_before) > 0
    assert [pair for pair in shown_before if pair[1] not in _panel_ncts(pair[0], frozen)] == []


def test_the_16_synonym_pairs_still_show(frozen):
    assert [pair for pair in SIXTEEN if pair[1] not in _panel_ncts(pair[0], frozen)] == []


def test_a_hidden_trial_is_hidden_only_on_its_own_page():
    item = {"nct_id": "NCT03418038", "title": "t", "phases": [], "countries": ["France"],
            "url": "u", "start_year": None, "status": "RECRUITING"}

    class Fake:
        checked = TODAY.isoformat()

        def recruiting_for(self, disease_id, today=None):
            return [dict(item)]

    assert api._recruiting("MONDO_0007896", Fake(), today=TODAY)["trials"] == []
    assert [t["nct_id"] for t in api._recruiting("OTHER_1", Fake(), today=TODAY)["trials"]] == \
        ["NCT03418038"]


# ------------------------------------------- cards, boxes and the count line

def test_a_card_keeps_its_trial_row_when_that_trial_is_hidden(frozen):
    """Decision (d): card rows stay. Neratinib's only trial on Familial
    gastric cancer is hidden from Recruiting now, but its card still shows it."""
    card = {"id": "CHEMBL180022", "medicine": "Neratinib", "forms": []}
    assert ("Orphanet_26106", "NCT05919108") in HIDDEN
    with patch.object(api, "_trials", frozen):
        api._add_trials([card], {card["id"]: {trials.study_url("NCT05919108")}}, "Familial gastric cancer")
    assert [row["nct_id"] for row in card["studies"]] == ["NCT05919108"]
    assert card["study_total"] == 1


def _pah_answer(frozen, hidden):
    api.forget_answers()
    with patch.object(api, "_trials", frozen), patch.object(api, "_today", return_value=TODAY), \
            patch.object(api, "_HIDDEN_TRIALS", hidden), patch.object(api, "remembered_version", return_value=None), \
            with_saved_targets():
        response = TestClient(api.app).get("/api/clues", params={"disease_id": PAH_ID})
    api.forget_answers()
    assert response.status_code == 200
    return response.json()


def test_every_card_stays_in_the_same_box_and_only_recruiting_now_changes(frozen):
    """PAH has one hidden pair. The whole answer is the same with or without
    the list, except the Recruiting now panel, which loses only that trial."""
    hidden_here = {n for d, n in HIDDEN if d == PAH_ID}
    assert len(hidden_here) == 1
    without = _pah_answer(frozen, {})
    hidden = _pah_answer(frozen, api._HIDDEN_TRIALS)
    assert {k: v for k, v in hidden.items() if k != "recruiting"} == \
        {k: v for k, v in without.items() if k != "recruiting"}
    before = [t["nct_id"] for t in without["recruiting"]["trials"]]
    after = [t["nct_id"] for t in hidden["recruiting"]["trials"]]
    assert hidden_here <= set(before)
    assert after == [n for n in before if n not in hidden_here]


# ------------------------------------------- pinned with the real list ON

def test_pah_recruiting_now_hides_exactly_one_row_and_keeps_36(frozen):
    """PAH, the real list, the frozen file. One row is hidden: NCT07362290
    (TSPO Occupancy in the Human Lung, by invitation, United Kingdom only).
    36 rows remain: 34 recruiting, 2 by invitation. The United States numbers
    are unchanged (21 recruiting, 2 by invitation)."""
    with patch.object(api, "_HIDDEN_TRIALS", {}):
        before = api._recruiting(PAH_ID, frozen, today=TODAY)
    after = api._recruiting(PAH_ID, frozen, today=TODAY)
    hidden = [t["nct_id"] for t in before["trials"] if t not in after["trials"]]
    assert hidden == ["NCT07362290"]
    assert (before["total"], before["by_invitation_total"], len(before["trials"])) == (34, 3, 37)
    assert (after["total"], after["by_invitation_total"], len(after["trials"])) == (34, 2, 36)
    assert after["trials"] == [t for t in before["trials"] if t["nct_id"] != "NCT07362290"]
    uk = [c for c in after["countries"] if c["name"] == "United Kingdom"]
    us = [c for c in after["countries"] if c["name"] == "United States"]
    assert uk == [{"name": "United Kingdom", "count": 7, "by_invitation_count": 1}]
    assert us == [{"name": "United States", "count": 21, "by_invitation_count": 2}]


def test_pah_answer_and_so_the_printout_carry_the_36(frozen):
    """The page's script and the printout's Recruiting section both read the
    answer's "recruiting"; the server page reads the same _recruiting."""
    answer = _pah_answer(frozen, api._HIDDEN_TRIALS)
    ncts = [t["nct_id"] for t in answer["recruiting"]["trials"]]
    assert len(ncts) == 36 and "NCT07362290" not in ncts
    assert answer["recruiting"]["by_invitation_total"] == 2


def test_the_panel_disappears_on_estrogen_receptor_negative_breast_cancer(frozen):
    """MONDO_0006513 has one recruiting trial in the file, NCT03011684, and it
    is hidden. With the list on, the server-drawn panel is there but hidden,
    exactly as for a disease with no recruiting trial."""
    from moonlight import disease_page
    disease_id = "MONDO_0006513"
    with patch.object(api, "_HIDDEN_TRIALS", {}):
        before = api._recruiting(disease_id, frozen, today=TODAY)
    after = api._recruiting(disease_id, frozen, today=TODAY)
    assert [t["nct_id"] for t in before["trials"]] == ["NCT03011684"] and before["total"] == 1
    assert after == {"checked": "2026-11-30", "total": 0, "by_invitation_total": 0,
                     "countries": [], "trials": []}
    shown = disease_page.recruiting_panel(before, True)
    gone = disease_page.recruiting_panel(after, True)
    assert shown.startswith('<section class="recruiting" id="recruiting-panel" aria-labelledby="recruiting-heading">')
    assert gone.startswith('<section class="recruiting" id="recruiting-panel" aria-labelledby="recruiting-heading" hidden>')


# --------------------- option (d): cards and the count line as on main

def test_pah_cards_trial_rows_and_count_line_are_mains(frozen):
    """With the list on, every trial card (In trials list and both folded
    boxes), its rows, its total and the In trials count line are exactly what
    main gives (main has no list: the same as an empty list)."""
    main = _pah_answer(frozen, {})
    now = _pah_answer(frozen, api._HIDDEN_TRIALS)
    keys = ("being_studied", "more_in_trials", "new_in_trials", "ctgov_only",
            "trials_count_line", "trials_sources_line", "all_trials")
    assert {k: now.get(k) for k in keys} == {k: main.get(k) for k in keys}
    cards = [c for k in ("being_studied", "more_in_trials", "new_in_trials") for c in main.get(k, [])]
    assert any(c.get("studies") for c in cards), "no trial card has rows: the test would prove nothing"


def test_every_hidden_trial_still_shows_as_a_card_row(frozen):
    """All 635: one card per disease linked to every trial hidden on that
    page. The card rows and totals are the same with the list on and off, and
    the hidden trials are among them."""
    by_disease = {}
    for disease_id, nct in HIDDEN:
        by_disease.setdefault(disease_id, set()).add(nct)

    def rows(hidden):
        cards = [{"id": disease_id, "medicine": "", "forms": []} for disease_id in sorted(by_disease)]
        links = {disease_id: {trials.study_url(n) for n in ncts} for disease_id, ncts in by_disease.items()}
        with patch.object(api, "_trials", frozen), patch.object(api, "_HIDDEN_TRIALS", hidden):
            api._add_trials(cards, links, "d")
        return {c["id"]: ([s["nct_id"] for s in c["studies"]], c["study_total"]) for c in cards}

    on, off = rows(api._HIDDEN_TRIALS), rows({})
    assert on == off
    assert all(total == len(by_disease[d]) for d, (_, total) in on.items())
    assert all(shown and set(shown) <= by_disease[d] for d, (shown, _) in on.items())
