"""Ticket 3.55: kidney fixes K1 to K5, before the specialist meeting.

Waiting for Kashish's signature on kidney fixes K1 to K5.
The study is KIDNEY_AUDIT.md on branch ticket-3-53-kidney-audit, section
"Quick hand-list fixes".

  K1  sparsentan on focal segmental glomerulosclerosis   approvals.json
  K2  obinutuzumab on lupus nephritis                     approvals.json
  K3  atacicept on IgA nephropathy                        approvals.json
  K4  tafamidis on hereditary ATTR amyloidosis            confirmed.json
  K5  nine vitamin cards on chronic kidney disease        corrections.json

Saved answers only: fixtures/kidney_3_55/ holds the Open Targets answers for
the five diseases, asked live on 1 Dec 2026 with fetch.py's own questions and
saved as sent. No network. The hand lists are the real files.

"Before" is the same page built with the new entries taken out of the three
lists, so "nothing else changes" is a comparison, not a memory.
"""

import json
import pathlib
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import api, engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "fixtures" / "kidney_3_55"
LISTS = ROOT / "moonlight"

FSGS, LUPUS_NEPHRITIS, IGAN, HATTR, CKD = (
    "MONDO_0100313", "MONDO_0005556", "MONDO_0005342", "EFO_0700065", "MONDO_0005300")

SPARSENTAN, OBINUTUZUMAB, ATACICEPT = "CHEMBL539423", "CHEMBL1743048", "CHEMBL1742986"
TAFAMIDIS = "CHEMBL2103837"
VITAMINS = {
    "CHEMBL196": "Ascorbic Acid", "CHEMBL857": "Biotin", "CHEMBL2110563": "Cyanocobalamin",
    "CHEMBL1622": "Folic Acid", "CHEMBL573": "Niacin", "CHEMBL1594": "Pantothenic Acid",
    "CHEMBL1364": "Pyridoxine", "CHEMBL1534": "Riboflavin", "CHEMBL1547": "Thiamine Ion",
}

# The signed words, exactly. They already exist in the code.
ADDED_LINE = "This approval is missing from the database. We added it from the official label."
RED_WORDS = "This looks like a mistake in the database. The official label is for a different disease."
NO_RECORD_LINE = "The database lists this as approved, but gives no regulator record for it."

# The labels, as read on DailyMed on 1 Dec 2026.
DAILYMED = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
FILSPARI = DAILYMED + "d7354af1-f304-f4d9-e053-2995a90ab219"
GAZYVA = DAILYMED + "df12ceb2-5b4b-4ab5-a317-2a36bf2a3cda"
TRUTAKNA = DAILYMED + "24aa29f6-ccff-45d3-89af-4d26e525cef8"
VYNDAQEL = DAILYMED + "1b4121ee-a733-4456-a917-be2603477839"
NEPHROCAPS = DAILYMED + "2e1625cd-7337-4eed-95b1-b371c7169b97"

# Each new entry, as (list file, medicine, disease).
NEW_ENTRIES = (
    [("approvals", SPARSENTAN, FSGS), ("approvals", OBINUTUZUMAB, LUPUS_NEPHRITIS),
     ("approvals", ATACICEPT, IGAN), ("confirmed", TAFAMIDIS, HATTR)]
    + [("corrections", medicine, CKD) for medicine in VITAMINS]
)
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
        for reader in ("_read_approvals", "_read_confirmed", "_read_corrections"):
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


@pytest.fixture(scope="module")
def pages():
    return {disease: page(disease) for disease in (FSGS, LUPUS_NEPHRITIS, IGAN, HATTR, CKD)}


@pytest.fixture(scope="module")
def pages_before():
    return {disease: page(disease, before=True)
            for disease in (FSGS, LUPUS_NEPHRITIS, IGAN, HATTR, CKD)}


# ---- the starting point: the saved pages show the gaps the audit found ----

@pytest.mark.parametrize("disease, medicine, tab", [
    (FSGS, SPARSENTAN, "being_studied"),
    (LUPUS_NEPHRITIS, OBINUTUZUMAB, "being_studied"),
    (IGAN, ATACICEPT, "new_in_trials"),
])
def test_before_the_fix_the_three_medicines_are_only_trial_cards(
        pages_before, disease, medicine, tab):
    assert set(where(pages_before[disease], medicine)) == {tab}


def test_before_the_fix_tafamidis_is_in_the_no_regulator_box(pages_before):
    answer = pages_before[HATTR]
    assert TAFAMIDIS in answer["no_regulator_box"]
    assert where(answer, TAFAMIDIS)["approved"]["proof_note"] == NO_RECORD_LINE


def test_before_the_fix_the_vitamins_are_plain_approved_cards(pages_before):
    for medicine in VITAMINS:
        card = where(pages_before[CKD], medicine)["approved"]
        assert "warning" not in card
        assert medicine not in pages_before[CKD]["wrong_approvals_box"]


# ---- K1, K2, K3: on Approved, with the "added from the official label" line ----

@pytest.mark.parametrize("disease, medicine, label", [
    (FSGS, SPARSENTAN, FILSPARI),
    (LUPUS_NEPHRITIS, OBINUTUZUMAB, GAZYVA),
    (IGAN, ATACICEPT, TRUTAKNA),
])
def test_the_three_added_cards_are_on_approved_with_the_line(
        pages, disease, medicine, label):
    held = where(pages[disease], medicine)
    assert set(held) == {"approved"}, f"on {sorted(held)}, not only Approved"
    card = held["approved"]
    assert card["proof_note"] == ADDED_LINE
    assert card["source"] == label
    assert "warning" not in card


# ---- K4: tafamidis has left the "no regulator record" box ----

def test_tafamidis_has_left_the_no_regulator_box(pages):
    answer = pages[HATTR]
    assert TAFAMIDIS not in answer.get("no_regulator_box", [])
    card = where(answer, TAFAMIDIS)["approved"]  # still on the Approved tab
    assert "proof_note" not in card  # no grey "no regulator record" line
    assert card["source"] == VYNDAQEL  # the label confirms it


# ---- K5: the nine vitamin cards are red and folded ----

@pytest.mark.parametrize("medicine", sorted(VITAMINS))
def test_each_vitamin_card_is_red_and_folded(pages, medicine):
    answer = pages[CKD]
    held = where(answer, medicine)
    assert "approved" in held, "the card must stay, not be hidden"
    assert held["approved"]["warning"] == RED_WORDS
    assert medicine in answer["wrong_approvals_box"]  # folded with the red cards


def test_the_red_box_on_ckd_holds_the_nine_vitamins_and_the_two_it_had(pages):
    held = set(pages[CKD]["wrong_approvals_box"])
    assert held == set(VITAMINS) | {"CHEMBL501122", "CHEMBL1229"}


# ---- nothing else on those pages changes ----
#
# Three effects follow from the new entries by rules that already exist. Each
# is pinned by name below and left out of the general comparison, so the
# comparison stays strict about everything else.

ANGIOTENSIN_II = "CHEMBL408403"


def _without_ids(answer, ids):
    """The page with these medicines taken out of every list of cards or ids.
    A list the page leaves out when it is empty counts as empty."""
    cleaned = {}
    for name, value in answer.items():
        if isinstance(value, list):
            value = [item for item in value
                     if (item.get("id") if isinstance(item, dict) else item) not in ids]
        cleaned[name] = value
    return cleaned


def _set_known_effects_aside(answer, disease):
    answer = json.loads(json.dumps(answer))
    if disease == HATTR:
        answer.setdefault("no_regulator_box", [])  # the page drops an empty box
    if disease == FSGS:
        answer.pop("opposite_way_box", None)
        for card in answer["new_clues"]:
            if card["id"] == ANGIOTENSIN_II:
                for protein in card["proteins"]:
                    protein.pop("opposite_way", None)
    if disease == IGAN:
        answer["left_out"].pop("not_approved", None)
    return answer


@pytest.mark.parametrize("disease", [FSGS, LUPUS_NEPHRITIS, IGAN, HATTR, CKD])
def test_nothing_else_on_the_page_changes(pages, pages_before, disease):
    touched = {medicine for medicine, asked in NEW_PAIRS if asked == disease}
    assert touched, "this page should have a change"
    after = _set_known_effects_aside(_without_ids(pages[disease], touched), disease)
    before = _set_known_effects_aside(_without_ids(pages_before[disease], touched), disease)
    assert after == before


def test_effect_1_fsgs_angiotensin_ii_is_now_opposite_way(pages, pages_before):
    # FSGS had no approved medicine, so the opposite-way rule had nothing to
    # compare with. Sparsentan (AGTR1, down) is now approved; angiotensin II
    # (AGTR1, up) is the opposite way to it, so the existing rule folds it.
    assert "opposite_way_box" not in pages_before[FSGS]
    assert pages[FSGS]["opposite_way_box"] == [ANGIOTENSIN_II]
    card = where(pages[FSGS], ANGIOTENSIN_II)["new_clues"]
    assert card["proteins"][0]["opposite_way"] == (
        "Opposite way to the approved medicines for this disease.")


def test_effect_2_igan_one_fewer_medicine_is_left_out_as_not_approved(pages, pages_before):
    # Atacicept was counted as "not approved"; now it is approved.
    before = pages_before[IGAN]["left_out"]["not_approved"]
    assert pages[IGAN]["left_out"]["not_approved"] == before - 1


def test_effect_3_hattr_the_no_regulator_box_is_now_empty(pages, pages_before):
    assert pages_before[HATTR]["no_regulator_box"] == [TAFAMIDIS]
    assert pages[HATTR].get("no_regulator_box", []) == []


@pytest.mark.parametrize("disease", [FSGS, LUPUS_NEPHRITIS, IGAN, CKD])
def test_the_new_cards_do_not_pull_other_cards_off_the_page(pages, pages_before, disease):
    # Same medicines on the whole page, except where a card changes box.
    def everyone(answer):
        return {item["id"] if isinstance(item, dict) else item
                for value in answer.values() if isinstance(value, list) for item in value}
    assert everyone(pages[disease]) == everyone(pages_before[disease])


# ---- the three hand lists and names.json ----

def _read(name):
    return json.loads((LISTS / f"{name}.json").read_text(encoding="utf-8"))


def _entry(list_name, medicine, disease):
    found = [e for e in _read(list_name)
             if e["medicine_id"] == medicine and e["disease_id"] == disease]
    assert len(found) == 1, f"{list_name}.json should hold {medicine} on {disease} once"
    return found[0]


def test_the_new_entries_carry_their_label_and_a_new_permanent_id():
    ids = []
    for list_name, medicine, disease in NEW_ENTRIES:
        entry = _entry(list_name, medicine, disease)
        assert entry["label"].startswith(DAILYMED)
        ids.append(entry["id"])
    assert len(set(ids)) == 13, "13 entries, 13 different ids"
    # They start at the next free number and run on without a gap.
    numbers = sorted(int(i[2:]) for i in ids)
    assert numbers == list(range(numbers[0], numbers[0] + 13))
    assert numbers[0] >= 293


def test_the_approvals_name_the_medicine_and_the_label():
    for medicine, disease, label in [(SPARSENTAN, FSGS, FILSPARI),
                                     (OBINUTUZUMAB, LUPUS_NEPHRITIS, GAZYVA),
                                     (ATACICEPT, IGAN, TRUTAKNA)]:
        entry = _entry("approvals", medicine, disease)
        assert entry["label"] == label
        assert "limited" not in entry  # no "only some people" line: Kashish has not decided it


def test_the_vitamin_entries_use_the_one_red_sentence_and_the_one_label():
    for medicine in VITAMINS:
        entry = _entry("corrections", medicine, CKD)
        assert entry["note"] == RED_WORDS
        assert entry["label"] == NEPHROCAPS


def test_tafamidis_is_confirmed_by_its_label():
    assert _entry("confirmed", TAFAMIDIS, HATTR)["label"] == VYNDAQEL


def test_names_json_has_every_new_name():
    names = _read("names")
    wanted = {
        "CHEMBL539423": "SPARSENTAN", "CHEMBL1743048": "OBINUTUZUMAB",
        "CHEMBL1742986": "ATACICEPT", "CHEMBL196": "ASCORBIC ACID", "CHEMBL573": "NIACIN",
        "CHEMBL1594": "PANTOTHENIC ACID", "CHEMBL1534": "RIBOFLAVIN",
        "CHEMBL1547": "THIAMINE ION",
        "MONDO_0100313": "focal segmental glomerulosclerosis",
        "MONDO_0005556": "lupus nephritis",
        # OT2 (MAIN 9): 26.12 retired EFO_0700065; names.json names it through its successor
        # (moved_addresses.json), MONDO_0007100. Was "hereditary ATTR amyloidosis" (26.09).
        "EFO_0700065": "familial amyloid neuropathy",
    }
    for one, name in wanted.items():
        assert names.get(one) == name, one
