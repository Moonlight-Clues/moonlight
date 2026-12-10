"""Ticket 3.54. Metformin's two wrong-way clues are left out by hand.

Source: WRONG_WAY_CLUES.md (ticket 3.52, branch claude/ticket-3-52-wrong-way-clues-q41obo).

  L1: metformin (CHEMBL1431) on Leber hereditary optic neuropathy (MONDO_0010788).
  L2: metformin (CHEMBL1431) on Leigh syndrome (MONDO_0009723).

Reason for each: "The disease comes from complex I not working well enough;
this medicine turns complex I down."  Waiting for Kashish's signature on L1
and L2. The file moonlight/left_out.json holds ids and dates, and (ticket G9)
one optional source link. A reason key is refused, so the labels and the
reason live here.

Saved files only: fixtures/left_out_3_54/ holds the live Open Targets answers
(data release 26.09, read on 1 Dec 2026) for both pages, and the /api/clues
answer each page gave BEFORE the change. The tests replace fetch._post_json
with those files and block every other network call. No network.
"""

import hashlib
from hand_ids import own_in_order
import json
import pathlib
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import api, engine, fetch

# The saved pages were read with the approval-year file on, as the live app
# has it (idebenone shows "first approved EU 2015"), so this file opts in
# to the same, as conftest.py allows (ticket 3.22).
pytestmark = pytest.mark.approval_years

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT_FILE = ROOT / "moonlight" / "left_out.json"
SAVED = ROOT / "fixtures" / "left_out_3_54"

METFORMIN = "CHEMBL1431"
LEBER = "MONDO_0010788"  # Leber hereditary optic neuropathy
LEIGH = "MONDO_0009723"  # Leigh syndrome
THE_DAY = "2026-12-01"
OLD_COUNT = 59  # entries before this ticket
L1 = {"medicine_id": METFORMIN, "disease_id": LEBER, "date": THE_DAY}
L2 = {"medicine_id": METFORMIN, "disease_id": LEIGH, "date": THE_DAY}
ONE_LEFT_OUT = "1 medicine left out because it pushes the wrong way for this disease."


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _key(body):
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]


_ANSWERS = None


def saved_post_json(body):
    """Stands in for fetch._post_json with fixtures/left_out_3_54/."""
    global _ANSWERS
    if _ANSWERS is None:
        _ANSWERS = load(SAVED / "open_targets_answers.json")["answers"]
    row = _ANSWERS[_key(body)]
    assert row["query"] == body["query"] and row["variables"] == body["variables"]
    return row["answer"]


def no_network(*args, **kwargs):
    raise AssertionError("a test reached the network")


def clues(disease_id, entries=None):
    """The real /api/clues for the saved page. entries=None reads the real
    left-out file; a list pretends the file holds exactly those entries."""
    with patch.object(fetch, "_post_json", saved_post_json), \
            patch("requests.Session.send", no_network), patch("requests.sessions.Session.send", no_network):
        if entries is None:
            response = TestClient(api.app).get("/api/clues", params={"disease_id": disease_id})
        else:
            with patch.object(engine, "_read_left_out", lambda: entries):
                response = TestClient(api.app).get("/api/clues", params={"disease_id": disease_id})
    assert response.status_code == 200
    return response.json()


def before(disease_id):
    return load(SAVED / f"{disease_id}.before.json")


def card_ids(answer):
    return {tab: [card["id"] for card in answer[tab]]
            for tab in ("approved", "being_studied", "new_clues", "more_in_trials", "new_in_trials")}


# ---- the file ----

def test_the_file_holds_the_59_old_entries_then_l1_and_l2():
    entries = load(LEFT_OUT_FILE)
    # Ticket 3.65: no count and no end slice; L1 and L2 are found by their pairs, as one block after the 59.
    assert own_in_order("left_out", [L1, L2], adjacent=True) == [L1, L2]
    assert entries[OLD_COUNT:OLD_COUNT + 2] == [L1, L2]
    assert all({"medicine_id", "disease_id", "date"} <= set(entry) <= {"medicine_id", "disease_id", "date", "source"}
               for entry in entries)


def test_no_pair_is_written_twice():
    pairs = [(entry["medicine_id"], entry["disease_id"]) for entry in load(LEFT_OUT_FILE)]
    assert len(pairs) == len(set(pairs))


def test_the_engine_reads_metformin_for_the_two_pages_only():
    assert engine.pushes_wrong_way(LEBER) == {METFORMIN}
    assert engine.pushes_wrong_way(LEIGH) == {METFORMIN}
    others = {disease for medicine, disease in engine.left_out_by_hand() if medicine == METFORMIN}
    assert others == {LEBER, LEIGH}


# ---- the saved "before" is the real page ----

@pytest.mark.parametrize("disease_id", [LEBER, LEIGH])
def test_before_metformin_was_the_one_new_clue(disease_id):
    saved = before(disease_id)
    assert card_ids(saved)["new_clues"] == [METFORMIN]
    assert "wrong_way_line" not in saved
    assert METFORMIN not in sum((ids for tab, ids in card_ids(saved).items() if tab != "new_clues"), [])


@pytest.mark.parametrize("disease_id", [LEBER, LEIGH])
def test_without_the_two_entries_the_saved_answers_give_the_saved_before_page(disease_id):
    old_file = load(LEFT_OUT_FILE)[:OLD_COUNT]
    assert clues(disease_id, entries=old_file) == before(disease_id)


# ---- the change ----

@pytest.mark.parametrize("disease_id", [LEBER, LEIGH])
def test_metformin_no_longer_shows_as_a_new_clue(disease_id):
    answer = clues(disease_id)
    assert METFORMIN not in card_ids(answer)["new_clues"]
    assert answer["new_clues"] == []
    assert answer["wrong_way_line"] == ONE_LEFT_OUT


@pytest.mark.parametrize("disease_id", [LEBER, LEIGH])
def test_nothing_else_on_the_page_changes(disease_id):
    answer = clues(disease_id)
    expected = dict(before(disease_id))
    expected["new_clues"] = []
    expected["wrong_way_line"] = ONE_LEFT_OUT
    assert answer == expected
    assert card_ids(answer) == {**card_ids(before(disease_id)), "new_clues": []}
