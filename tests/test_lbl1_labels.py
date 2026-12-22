"""Ticket LBL1 (from issue 51). Three sentences change and two hand notes are added. All UNSIGNED.

1. Fluoxetine on bipolar disorder: the card's source label is the olanzapine and fluoxetine capsule
   (DailyMed setid 2f6ceda3-3edc-4427-98a6-23e3c930c44d), so the card says so. The note is on the bipolar
   disorder page (main list) and on every page that inherits the approval from it: bipolar II's wider-group
   box. Bipolar I's own card cites another label and carries no note.
2. The wider-group sentence. 3. The withdrawal line. 4. Lithium citrate: a hand note on its card.

Saved answers only (fixtures/lbl1/, see tests/lbl1_saved.py). clues_before_lbl1_<disease>.json is what main
(dd5a000) sent for each of the three pages from these same answers, before this ticket. No network.
"""

import json
import pathlib
import re
from unittest.mock import patch

import pytest

import lbl1_saved as saved
from lbl1_saved import (BIPOLAR, BIPOLAR_I, BIPOLAR_II, COMBINATION_LABEL, FLUOXETINE,
                        LITHIUM_CITRATE)

from moonlight import data_json, disease_page, engine, medicine_page

pytestmark = pytest.mark.card_notes  # the real moonlight/card_notes.json (conftest.py empties it otherwise)

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "fixtures" / "lbl1"

COMBINATION = "This approval is for a combination: olanzapine and fluoxetine."
LITHIUM = "This label covers lithium carbonate and lithium citrate."
WIDER = ("Not listed as approved for this exact disease. The database lists it as approved for {group}, "
         "a wider group that includes this disease. The label may name a narrower type.")
WITHDRAWAL = ("The database records a withdrawal of this medicine in at least one country or region. "
              "That does not mean it is withdrawn everywhere.")
OLD_WIDER = re.compile(r"Approved for (?P<group>.+), a wider group the database puts this disease in\.")
OLD_WITHDRAWAL = "The database records a withdrawal for this medicine in some country or region."
OLD_WIDER_WORDS = "a wider group the database puts this disease in"
BOXES = ("approved", "narrower", "wider_group")
SAFE3_RED = {"CHEMBL231068": engine.SECOND_NOTE, "CHEMBL426084": engine.COMBINATION_NOTE}  # ticket SAFE3


def before(disease_id):
    return json.loads((SAVED / f"clues_before_lbl1_{disease_id}.json").read_text(encoding="utf-8"))


def card(answer, box, medicine_id):
    found = [one for one in answer.get(box, []) if one["id"] == medicine_id]
    assert len(found) == 1, (box, medicine_id)
    return found[0]


@pytest.fixture(scope="module")
def pages():
    from lbl1_saved import page_answer
    return {one: page_answer(one) for one in (BIPOLAR, BIPOLAR_I, BIPOLAR_II)}


# ---------------------------------------------------------------- 1. fluoxetine and the combination

def test_the_note_is_in_the_hand_list_with_the_label_it_cites():
    entries = engine.card_notes_by_hand()
    fluoxetine = [one for one in entries if one.medicine_id == FLUOXETINE]
    assert [(one.disease_id, one.note, one.source) for one in fluoxetine] == [
        ("*", COMBINATION, COMBINATION_LABEL)]
    assert "setid=2f6ceda3-3edc-4427-98a6-23e3c930c44d" in COMBINATION_LABEL


def test_the_fluoxetine_row_on_the_bipolar_ii_page_says_it_is_a_combination(pages):
    row = card(pages[BIPOLAR_II], "wider_group", FLUOXETINE)
    assert row["hand_note"] == COMBINATION
    assert row["source"] == COMBINATION_LABEL  # the Source record still opens the label the note is about
    assert row["label"] == WIDER.format(group="bipolar disorder")
    html = disease_page.approved_card(row, "bipolar II disorder")
    assert f'<p class="proof-note" data-slot="hand-note">{COMBINATION}</p>' in html
    assert f'<p class="where-label" data-slot="label">{row["label"]}</p>' in html
    assert html.index('data-slot="label"') < html.index('data-slot="hand-note"')


def test_the_bipolar_disorder_page_shows_the_note_on_its_own_main_list(pages):
    row = card(pages[BIPOLAR], "approved", FLUOXETINE)
    assert row["hand_note"] == COMBINATION and row["source"] == COMBINATION_LABEL


def test_bipolar_i_cites_another_label_so_its_fluoxetine_card_has_no_note(pages):
    row = card(pages[BIPOLAR_I], "approved", FLUOXETINE)
    assert "hand_note" not in row
    assert row["source"] != COMBINATION_LABEL


def every_card(answer):
    return [(box, one) for box in BOXES for one in answer.get(box, [])]


@pytest.mark.parametrize("label,note", [(COMBINATION_LABEL, COMBINATION),
                                        ("https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
                                         "1a04cc23-61fa-455b-9718-2cdcf54036e0", LITHIUM)])
def test_a_note_is_on_every_card_that_opens_its_label_on_every_page_and_on_no_other(pages, label, note):
    """Call 1 of the review: the rule is the label, not the page (bipolar disorder, I, II)."""
    opened = 0
    for disease_id, answer in pages.items():
        for box, one in every_card(answer):
            if one.get("source") == label:
                opened += 1
                assert one.get("hand_note") == note, (disease_id, box, one["id"])
            else:
                assert one.get("hand_note") != note, (disease_id, box, one["id"])
    assert opened >= 2  # the combination label: bipolar disorder and bipolar II; lithium: all three


def test_bipolar_ii_page_fluoxetine_opens_the_combination_label_and_carries_the_note(pages):
    row = card(pages[BIPOLAR_II], "wider_group", FLUOXETINE)
    assert row["source"] == COMBINATION_LABEL and row["hand_note"] == COMBINATION


def test_bipolar_i_page_fluoxetine_opens_another_label_so_the_combination_note_is_not_on_it(pages):
    row = card(pages[BIPOLAR_I], "approved", FLUOXETINE)
    assert row["source"] == "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6f4e4e9f-9ded-452f-b3ef-ab6aa9c72952"
    assert "hand_note" not in row
    assert card(pages[BIPOLAR_I], "approved", LITHIUM_CITRATE)["hand_note"] == LITHIUM  # the lithium rule, same page


def test_no_other_card_on_the_three_pages_has_the_combination_note(pages):
    for disease_id, answer in pages.items():
        for box in BOXES:
            for one in answer.get(box, []):
                if one.get("hand_note") == COMBINATION:
                    assert one["id"] == FLUOXETINE and disease_id in (BIPOLAR, BIPOLAR_II), (disease_id, box)


def entry_for(medicine_id, disease_id, source):
    return {"medicine_id": medicine_id, "disease_id": disease_id, "date": "2026-12-09", "source": source,
            "note": "A note."}


def test_a_note_is_only_on_a_card_whose_source_record_is_the_label_it_is_about():
    bipolar_i_label = card(before(BIPOLAR_I), "approved", FLUOXETINE)["source"]
    assert bipolar_i_label != COMBINATION_LABEL
    wrong = patch.object(engine, "_read_card_notes",
                         return_value=[entry_for(FLUOXETINE, BIPOLAR_I, COMBINATION_LABEL)])
    right = patch.object(engine, "_read_card_notes",
                         return_value=[entry_for(FLUOXETINE, BIPOLAR_I, bipolar_i_label)])
    assert "hand_note" not in card(saved.page_answer(BIPOLAR_I, extra=[wrong]), "approved", FLUOXETINE)
    assert card(saved.page_answer(BIPOLAR_I, extra=[right]), "approved", FLUOXETINE)["hand_note"] == "A note."


def test_an_entry_for_every_page_follows_the_same_rule():
    wrong = patch.object(engine, "_read_card_notes",
                         return_value=[entry_for(FLUOXETINE, "*", COMBINATION_LABEL)])
    answers = {one: saved.page_answer(one, extra=[wrong]) for one in (BIPOLAR, BIPOLAR_I, BIPOLAR_II)}
    assert card(answers[BIPOLAR], "approved", FLUOXETINE)["hand_note"] == "A note."
    assert card(answers[BIPOLAR_II], "wider_group", FLUOXETINE)["hand_note"] == "A note."
    assert "hand_note" not in card(answers[BIPOLAR_I], "approved", FLUOXETINE)  # it opens another label


# ---------------------------------------------------------------- 4. lithium citrate

def test_lithium_citrate_carries_its_note_on_every_page_it_shows(pages):
    assert card(pages[BIPOLAR], "approved", LITHIUM_CITRATE)["hand_note"] == LITHIUM
    assert card(pages[BIPOLAR_I], "approved", LITHIUM_CITRATE)["hand_note"] == LITHIUM
    assert card(pages[BIPOLAR_II], "wider_group", LITHIUM_CITRATE)["hand_note"] == LITHIUM


def test_lithium_carbonate_has_no_note(pages):
    for answer in pages.values():
        for box in BOXES:
            for one in answer.get(box, []):
                if one["medicine"].startswith("Lithium") and one["id"] != LITHIUM_CITRATE:
                    assert "hand_note" not in one


# ---------------------------------------------------------------- 2. the wider-group sentence

def test_the_wider_group_sentence_for_one_group_is_the_tickets_own():
    assert engine.parent_label(["bipolar disorder"]) == WIDER.format(group="bipolar disorder")


def test_the_wider_group_sentence_for_two_groups_is_in_the_plural():
    assert engine.parent_label(["a", "b"]) == (
        "Not listed as approved for this exact disease. The database lists it as approved for a and b, "
        "wider groups that include this disease. The label may name a narrower type.")
    assert engine.parent_label(["a", "b", "c"]).count("wider groups that include this disease") == 1


def test_the_narrower_sentence_is_as_it_was():
    assert engine.child_label(["x"]) == (
        "Not listed as approved for this exact disease. Approved for x, which the database lists "
        "under this disease.")


# ---------------------------------------------------------------- 3. the withdrawal line

def test_the_withdrawal_line_is_the_new_words_everywhere_it_is_kept():
    assert engine.WITHDRAWAL_LINE == WITHDRAWAL
    assert medicine_page.WITHDRAWAL_LINE == WITHDRAWAL


# ---------------------------------------------------------------- the old sentences are gone

def test_no_old_sentence_is_left_in_the_code_or_the_words_files():
    kept = []
    for path in sorted((ROOT / "moonlight").glob("*.py")) + sorted((ROOT / "moonlight").glob("*.json")) + [
            ROOT / "cli.py", ROOT / "web" / "index.html"]:
        text = path.read_text(encoding="utf-8")
        if OLD_WITHDRAWAL in text or OLD_WIDER_WORDS in text:
            kept.append(path.name)
    assert sorted(set(kept)) == []  # the words they replaced are in docs/ and DECISIONS.md, as history


def test_no_old_sentence_is_on_any_of_the_three_pages(pages):
    for answer in pages.values():
        text = json.dumps(answer)
        assert OLD_WIDER_WORDS not in text and OLD_WITHDRAWAL not in text
    assert any(OLD_WIDER_WORDS in json.dumps(before(one)) for one in pages)  # and the old answers had it


def test_the_three_pages_differ_from_before_only_by_the_new_words_and_the_two_notes(pages):
    notes = {FLUOXETINE: COMBINATION, LITHIUM_CITRATE: LITHIUM}
    withdrawn = []
    for disease_id, now in pages.items():
        old = before(disease_id)
        rebuilt = json.loads(json.dumps(old))
        for box in BOXES:
            for one in rebuilt.get(box, []):
                found = OLD_WIDER.search(one.get("label") or "")
                if found:
                    one["label"] = WIDER.format(group=found.group("group"))
                if one.get("withdrawal_note") == OLD_WITHDRAWAL:
                    one["withdrawal_note"] = WITHDRAWAL
                    withdrawn.append((disease_id, one["id"]))
                if one["id"] in notes and (
                        (box == "approved" and disease_id == BIPOLAR and one["id"] == FLUOXETINE)
                        or one["id"] == LITHIUM_CITRATE
                        or (box == "wider_group" and disease_id == BIPOLAR_II and one["id"] == FLUOXETINE)):
                    one["hand_note"] = notes[one["id"]]
                # Ticket SAFE3 (MAIN 17): C-604 and C-607 put two cards of the bipolar disorder page in the red box.
                if disease_id == BIPOLAR and one["id"] in SAFE3_RED:
                    one["warning"] = SAFE3_RED[one["id"]]
        if disease_id == BIPOLAR:
            rebuilt["wrong_approvals_box"] = sorted(SAFE3_RED)
        assert now == rebuilt, disease_id
    assert withdrawn, "none of the three pages has a card with the withdrawal line, so it was not checked"


def test_every_wider_group_card_on_bipolar_ii_has_the_new_sentence(pages):
    rows = pages[BIPOLAR_II]["wider_group"]
    assert len(rows) >= 10
    assert {one["label"] for one in rows} == {WIDER.format(group="bipolar disorder")}


# ---------------------------------------------------------------- the .json routes' own rows

def test_the_json_row_of_a_card_carries_the_note_and_the_new_label(pages):
    row = card(pages[BIPOLAR_II], "wider_group", FLUOXETINE)
    made = data_json.approved_row(row, BIPOLAR_II, "wider_group", False, None)
    assert COMBINATION in made["grey"]
    assert made["where"] == WIDER.format(group="bipolar disorder")
    main = data_json.approved_row(card(pages[BIPOLAR], "approved", FLUOXETINE), BIPOLAR, "main", False, None)
    assert COMBINATION in main["grey"]


def test_the_json_row_of_a_card_with_no_note_is_as_it_was(pages):
    row = card(pages[BIPOLAR_I], "approved", FLUOXETINE)
    assert COMBINATION not in data_json.approved_row(row, BIPOLAR_I, "main", False, None)["grey"]


# ---------------------------------------------------------------- the hand list is read strictly

GOOD = {"medicine_id": "CHEMBL1", "disease_id": "*", "date": "2026-12-09",
        "source": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=x", "note": "A note."}


def read_as(monkeypatch, entries):
    monkeypatch.setattr(engine, "_read_card_notes", lambda: entries)
    return engine.card_notes_by_hand()


def test_a_good_entry_reads(monkeypatch):
    assert [one.note for one in read_as(monkeypatch, [GOOD])] == ["A note."]


@pytest.mark.parametrize("bad", [
    {k: v for k, v in GOOD.items() if k != "source"},
    {**GOOD, "extra": "no"},
    {**GOOD, "source": "http://dailymed.nlm.nih.gov/x"},
    {**GOOD, "note": ""},
    {**GOOD, "note": " padded "},
    {**GOOD, "date": "2026-13-40"},
    {**GOOD, "medicine_id": ""},
], ids=["no source", "extra key", "not https", "empty note", "padded note", "not a date", "no medicine"])
def test_a_badly_written_entry_stops_the_list(monkeypatch, bad):
    with pytest.raises(ValueError):
        read_as(monkeypatch, [bad])


def test_the_same_pair_twice_stops_the_list(monkeypatch):
    with pytest.raises(ValueError):
        read_as(monkeypatch, [GOOD, dict(GOOD, note="Another.")])


def test_the_list_must_be_a_list(monkeypatch):
    with pytest.raises(ValueError):
        read_as(monkeypatch, {})


def test_the_real_list_is_what_the_ticket_says():
    # Ticket LBL1 wrote the first two notes. Ticket COMBO1 appends more after them.
    found = [(one.medicine_id, one.disease_id, one.note) for one in engine.card_notes_by_hand()]
    assert found[:2] == [
        (FLUOXETINE, "*", COMBINATION), (LITHIUM_CITRATE, "*", LITHIUM)]
