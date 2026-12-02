"""Ticket 3.64: C3 glomerulopathy approvals C1 and C2.

Waiting for Kashish's signature on C1 and C2.
The study is C3G_AUDIT.md on branch ticket-3-63-c3g-audit, section
"Proposed hand-list entries".

  C1  iptacopan on C3 glomerulopathy      approvals.json   (C-306)
  C2  pegcetacoplan on C3 glomerulopathy  confirmed.json   (C-307)

Saved answers only: fixtures/c3g_3_64/ holds the Open Targets answers for the
three pages (C3 glomerulopathy, dense deposit disease, C3 glomerulonephritis),
asked live on 1 Dec 2026 with fetch.py's own questions and saved as sent. No
network. The hand lists are the real files.

"Before" is the same page built with the two new entries taken out of the
lists, so "nothing else changes" is a comparison, not a memory.
"""

import json
from hand_ids import by_id
import pathlib
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import api, engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "fixtures" / "c3g_3_64"
LISTS = ROOT / "moonlight"

C3G, DDD, C3GN = "MONDO_0018013", "MONDO_0019736", "MONDO_0013892"
IPTACOPAN, PEGCETACOPLAN = "CHEMBL4594448", "CHEMBL4298211"

# The signed words, exactly. They already exist in the code.
ADDED_LINE = "This approval is missing from the database. We added it from the official label."
NO_RECORD_LINE = "The database lists this as approved, but gives no regulator record for it."

# The labels, as read on DailyMed on 1 Dec 2026.
DAILYMED = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
FABHALTA = DAILYMED + "a76b5845-6e21-4d3b-ad07-cd8df1b60bee"
EMPAVELI = DAILYMED + "c23d89e9-b00b-4520-e053-2995a90a95af"

NEW_ENTRIES = [("approvals", IPTACOPAN, C3G), ("confirmed", PEGCETACOPLAN, C3G)]
NEW_PAIRS = {(medicine, disease) for _, medicine, disease in NEW_ENTRIES}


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


def _without_new(reader):
    """The real list, minus this ticket's entries."""
    def read():
        return [entry for entry in reader()
                if (entry["medicine_id"], entry["disease_id"]) not in NEW_PAIRS]
    return read


def page(disease_id, before=False):
    """What /api/clues sends for this disease, from the saved answers and the
    real hand lists. before=True takes this ticket's entries out of the lists."""
    api.forget_visitors()
    guards = [patch(name, side_effect=AssertionError("network used")) for name in (
        "requests.request", "requests.post", "requests.get",
        "requests.sessions.Session.request")]
    guards.append(patch("moonlight.fetch._post_json", side_effect=saved_post_json))
    if before:
        for reader in ("_read_approvals", "_read_confirmed"):
            guards.append(patch.object(engine, reader, _without_new(getattr(engine, reader))))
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


def _ids(answer, name):
    return [item["id"] if isinstance(item, dict) else item for item in answer.get(name, [])]


def approved_tab(answer):
    """The cards the Approved tab counts: web/index.html draw() shows main list
    + narrower box + wider box, and leaves out the red box and the no-regulator box."""
    folded_away = set(_ids(answer, "wrong_approvals_box")) | set(_ids(answer, "no_regulator_box"))
    main = [i for i in _ids(answer, "approved") if i not in folded_away]
    return main + _ids(answer, "narrower_group") + _ids(answer, "wider_group")


def in_trials(answer):
    """The In trials tab: the list plus both folded boxes (and the register-only box)."""
    return (_ids(answer, "being_studied") + _ids(answer, "more_in_trials")
            + _ids(answer, "new_in_trials") + _ids(answer, "ctgov_only"))


@pytest.fixture(scope="module")
def pages():
    return {disease: page(disease) for disease in (C3G, DDD, C3GN)}


@pytest.fixture(scope="module")
def pages_before():
    return {disease: page(disease, before=True) for disease in (C3G, DDD, C3GN)}


# ---- the starting point: the saved pages show the gaps the audit found ----

def test_before_the_approved_tab_is_empty_and_in_trials_has_eight(pages_before):
    answer = pages_before[C3G]
    assert approved_tab(answer) == []
    assert len(in_trials(answer)) == 8


def test_before_iptacopan_is_only_a_trial_card(pages_before):
    assert set(where(pages_before[C3G], IPTACOPAN)) == {"being_studied"}


def test_before_pegcetacoplan_is_in_the_no_regulator_box(pages_before):
    answer = pages_before[C3G]
    assert PEGCETACOPLAN in answer["no_regulator_box"]
    assert where(answer, PEGCETACOPLAN)["approved"]["proof_note"] == NO_RECORD_LINE


# ---- C1 and C2: the Approved tab shows both medicines ----

def test_the_approved_tab_shows_both_medicines(pages):
    assert sorted(approved_tab(pages[C3G])) == sorted([IPTACOPAN, PEGCETACOPLAN])


def test_iptacopan_is_on_approved_only_with_the_added_line(pages):
    held = where(pages[C3G], IPTACOPAN)
    assert set(held) == {"approved"}, f"on {sorted(held)}, not only Approved"
    card = held["approved"]
    assert card["proof_note"] == ADDED_LINE
    assert card["source"] == FABHALTA
    assert "warning" not in card


def test_pegcetacoplan_has_left_the_no_regulator_box(pages):
    answer = pages[C3G]
    assert PEGCETACOPLAN not in answer.get("no_regulator_box", [])
    card = where(answer, PEGCETACOPLAN)["approved"]
    assert "proof_note" not in card  # no grey "no regulator record" line
    assert card["source"] == EMPAVELI  # the label confirms it
    assert "warning" not in card


def test_in_trials_drops_from_eight_to_seven(pages, pages_before):
    after, before = in_trials(pages[C3G]), in_trials(pages_before[C3G])
    assert len(before) == 8 and len(after) == 7
    assert IPTACOPAN not in after
    assert set(before) - set(after) == {IPTACOPAN}


# ---- the other two pages are unchanged ----

@pytest.mark.parametrize("disease", [DDD, C3GN])
def test_dense_deposit_disease_and_c3_glomerulonephritis_pages_are_unchanged(
        pages, pages_before, disease):
    assert pages[disease] == pages_before[disease]


def test_the_two_other_pages_still_show_pegcetacoplan_in_the_wider_box(pages):
    for disease in (DDD, C3GN):
        assert _ids(pages[disease], "wider_group") == [PEGCETACOPLAN]
        assert approved_tab(pages[disease]) == [PEGCETACOPLAN]


# ---- nothing else on the C3G page changes ----

def _without_ids(answer, ids):
    cleaned = {}
    for name, value in answer.items():
        if isinstance(value, list):
            value = [item for item in value
                     if (item.get("id") if isinstance(item, dict) else item) not in ids]
        cleaned[name] = value
    return cleaned


def test_nothing_else_on_the_c3g_page_changes(pages, pages_before):
    touched = {IPTACOPAN, PEGCETACOPLAN}
    after = _without_ids(pages[C3G], touched)
    before = _without_ids(pages_before[C3G], touched)
    # The page leaves an empty box out; an absent list counts as empty.
    before.setdefault("no_regulator_box", [])
    after.setdefault("no_regulator_box", [])
    assert after == before


def test_the_new_cards_do_not_pull_other_cards_off_the_page(pages, pages_before):
    def everyone(answer):
        return {item["id"] if isinstance(item, dict) else item
                for value in answer.values() if isinstance(value, list) for item in value}
    assert everyone(pages[C3G]) == everyone(pages_before[C3G])


# ---- the hand lists and names.json ----

def _read(name):
    return json.loads((LISTS / f"{name}.json").read_text(encoding="utf-8"))


def _entry(list_name, medicine, disease):
    found = [e for e in _read(list_name)
             if e["medicine_id"] == medicine and e["disease_id"] == disease]
    assert len(found) == 1, f"{list_name}.json should hold {medicine} on {disease} once"
    return found[0]


def test_the_new_entries_take_the_next_two_free_ids_and_their_labels():
    assert _entry("approvals", IPTACOPAN, C3G)["id"] == "C-306"
    assert _entry("confirmed", PEGCETACOPLAN, C3G)["id"] == "C-307"
    assert _entry("approvals", IPTACOPAN, C3G)["label"] == FABHALTA
    assert _entry("confirmed", PEGCETACOPLAN, C3G)["label"] == EMPAVELI


def test_the_new_entries_are_the_last_of_their_files_and_have_the_usual_shape():
    # Ticket 3.65: found by id, not as the last of the file.
    (approvals_new,), (confirmed_new,) = by_id("approvals", "C-306"), by_id("confirmed", "C-307")
    assert approvals_new == {
        "id": "C-306", "medicine_id": IPTACOPAN, "name": "Iptacopan", "disease_id": C3G,
        "date": "2026-12-01", "label": FABHALTA}
    assert confirmed_new == {
        "id": "C-307", "medicine_id": PEGCETACOPLAN, "disease_id": C3G,
        "date": "2026-12-01", "label": EMPAVELI}
    assert "limited" not in approvals_new  # no "only some people" line


def test_names_json_has_every_new_name():
    names = _read("names")
    assert names.get(IPTACOPAN) == "IPTACOPAN"
    assert names.get(PEGCETACOPLAN) == "PEGCETACOPLAN"
    assert names.get(C3G) == "complement 3 glomerulopathy"
