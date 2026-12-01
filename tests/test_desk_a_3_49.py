"""Ticket 3.49: desk batch A corrections (rows 1, 2, 4 and 5).

Waiting for Kashish's signature on desk batch A, rows 1, 2, 4 and 5.
The study is DESK_A.md on branch ticket-d-a-approval-labels (commit 34dd017).

  Row 1  sarilumab on polymyalgia rheumatica (PMR)    approvals.json     moves to Approved
  Row 2  secukinumab on PMR                            approvals.json     moves to Approved
  Row 4  diphenhydramine on Meniere's disease          corrections.json   red words
  Row 5  ezogabine on Behcet's disease                 corrections.json   red words
                                                       withdrawals.json   EU withdrawal line
  Row 3  betahistine on Meniere's is on hold: its card must not change.

Saved answers only: fixtures/desk_a_3_49/ holds the Open Targets answers for
the three diseases, asked live on 30 Nov 2026 with fetch.py's own questions
and saved as sent. No network. The hand lists are the real files.
"""

import json
import pathlib
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import api, engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "fixtures" / "desk_a_3_49"

PMR, MENIERE, BEHCET = "MONDO_0019735", "MONDO_0007972", "MONDO_0007191"
SARILUMAB, SECUKINUMAB = "CHEMBL2108730", "CHEMBL1743068"
BETAHISTINE, DIPHENHYDRAMINE, EZOGABINE = "CHEMBL24441", "CHEMBL657", "CHEMBL41355"

# The signed words, exactly. They already exist in the code.
ADDED_LINE = "This approval is missing from the database. We added it from the official label."
RED_WORDS = "This looks like a mistake in the database. The official label is for a different disease."
EU_LINE = "Its approval was withdrawn in the EU. It may still be sold elsewhere."


def saved_post_json(body):
    query, variables = body["query"], body["variables"]
    if "targetId" in variables:
        kind, asked = "target_drugs", variables["targetId"]
    else:
        asked = variables["diseaseId"]
        if "parents" in query:
            kind = "family"
        elif "associatedTargets" in query:
            kind = "associated_targets"
        elif "drugAndClinicalCandidates" in query:
            kind = "disease_drugs"
        else:
            kind = "disease"
    file = SAVED / kind / f"{asked}.response.json"
    assert file.exists(), f"no saved answer for {kind} {asked}"
    return json.loads(file.read_text(encoding="utf-8"))


def page(disease_id):
    """What /api/clues sends for this disease, from the saved answers and the
    real hand lists."""
    api.forget_visitors()
    guards = [patch(name, side_effect=AssertionError("network used")) for name in (
        "requests.request", "requests.post", "requests.get",
        "requests.sessions.Session.request")]
    guards.append(patch("moonlight.fetch._post_json", side_effect=saved_post_json))
    for guard in guards:
        guard.start()
    try:
        response = TestClient(api.app).get("/api/clues", params={"disease_id": disease_id})
    finally:
        for guard in guards:
            guard.stop()
        api.forget_visitors()
    assert response.status_code == 200
    return response.json()


def where(answer, medicine_id):
    """Every list of the page that holds this medicine's card: name -> card."""
    found = {}
    for name, value in answer.items():
        if isinstance(value, list):
            for item in value:
                if isinstance(item, dict) and item.get("id") == medicine_id:
                    found[name] = item
    return found


@pytest.fixture(scope="module")
def pmr():
    return page(PMR)


@pytest.fixture(scope="module")
def meniere():
    return page(MENIERE)


@pytest.fixture(scope="module")
def behcet():
    return page(BEHCET)


# ---- rows 1 and 2: the two PMR cards are on Approved, with the line ----

@pytest.mark.parametrize("medicine_id", [SARILUMAB, SECUKINUMAB])
def test_the_pmr_cards_are_on_approved_with_the_line(pmr, medicine_id):
    held = where(pmr, medicine_id)
    assert set(held) == {"approved"}, f"on {sorted(held)}, not only Approved"
    assert held["approved"]["proof_note"] == ADDED_LINE
    assert "warning" not in held["approved"]


# ---- row 4: diphenhydramine on Meniere's has the red words ----

def test_diphenhydramine_on_meniere_has_the_red_words(meniere):
    card = where(meniere, DIPHENHYDRAMINE)["approved"]
    assert card["warning"] == RED_WORDS
    assert DIPHENHYDRAMINE in meniere["wrong_approvals_box"]


# ---- row 5: ezogabine on Behcet's has the red words and the EU line ----

def test_ezogabine_on_behcet_has_the_red_words_and_the_eu_line(behcet):
    held = where(behcet, EZOGABINE)
    assert "approved" in held, "the card must stay, not be hidden"
    card = held["approved"]
    assert card["warning"] == RED_WORDS
    assert card["withdrawal_note"] == EU_LINE
    assert EZOGABINE in behcet["wrong_approvals_box"]  # red and folded


# ---- row 3: betahistine on Meniere's is unchanged ----

def test_betahistine_on_meniere_is_unchanged(meniere):
    held = where(meniere, BETAHISTINE)
    assert set(held) == {"being_studied"}
    card = held["being_studied"]
    assert card["trial_phase"] == "Phase 2"
    assert card["source"] == "https://clinicaltrials.gov/study/NCT06544434"
    for key in ("warning", "proof_note", "withdrawal_note"):
        assert key not in card


# ---- the entries themselves ----

def _load(name):
    return json.loads((ROOT / "moonlight" / f"{name}.json").read_text(encoding="utf-8"))


def test_the_five_entries_have_ids_c288_to_c292_in_the_right_files():
    def ids(name):
        return {e["id"]: e for e in _load(name)}
    assert ids("approvals")["C-288"]["medicine_id"] == SARILUMAB
    assert ids("approvals")["C-289"]["medicine_id"] == SECUKINUMAB
    assert ids("corrections")["C-290"]["medicine_id"] == DIPHENHYDRAMINE
    assert ids("corrections")["C-291"]["medicine_id"] == EZOGABINE
    assert ids("withdrawals")["C-292"]["medicine_id"] == EZOGABINE
    assert ids("withdrawals")["C-292"]["region"] == "EU"
    assert ids("withdrawals")["C-292"]["date"] == "2026-11-30"


def test_nothing_is_hidden_and_the_app_still_reads_every_list():
    # engine raises ValueError on a half-written entry; reading must work.
    assert engine.approvals_by_hand()
    assert engine.corrections()
    assert engine.withdrawals_by_hand()
