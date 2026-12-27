"""Ticket SAFE1 (MAIN 15, 18 Dec 2026). Four wrong approvals leave the main Approved list.

Shreshth's yes, 18 Dec 2026: "Yes to SAFE1." A safety fix under the freeze rule: four rows on
moonlight/corrections.json, ids C-591 to C-594, each with the label its card links, each with a
sentence that is already on the list. No new words. No code change. No network.

  C-591  Naproxen on gastric ulcer: the combination-or-kit sentence (Vimovo, naproxen and esomeprazole,
         whose label indicates the ulcer risk reduction).
  C-592  Lorazepam on major depressive disorder: the "official label is for a different disease" sentence.
  C-593  Valproic acid on major depressive disorder: the same sentence.
  C-594  Lamotrigine on major depressive disorder: the same sentence.

Read on 18 Dec 2026: the lorazepam label's indications are anxiety disorders and anxiety associated with
depressive symptoms, which is not major depressive disorder. The valproic acid label (divalproex sodium ER)
and the lamotrigine label as DailyMed and openFDA hold them carry no indications text, only product data; no
word of either names major depressive disorder.
"""

import json
import pathlib

import pytest

from moonlight import corrections_page, data_json, engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORRECTIONS = ROOT / "moonlight" / "corrections.json"
SET = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
THE_DAY = "2026-12-18"
GASTRIC_ULCER = "MONDO_0001126"
MDD = "MONDO_0002009"
COMBINATION = engine.COMBINATION_NOTE
DIFFERENT = engine.SECOND_NOTE

# id: (medicine id, disease id, note, label setid)
NEW = {
    "C-591": ("CHEMBL154", GASTRIC_ULCER, COMBINATION, "9513589d-ef5d-4b8d-a90a-6adb6af2ae11"),  # naproxen
    "C-592": ("CHEMBL580", MDD, DIFFERENT, "0209bb1e-b8fa-4fa9-a533-4dda028bd369"),  # lorazepam
    "C-593": ("CHEMBL109", MDD, DIFFERENT, "4f40e035-fdad-42c9-bd31-c1582215f83e"),  # valproic acid
    "C-594": ("CHEMBL741", MDD, DIFFERENT, "0f2f7421-56d4-45d0-9d2d-dc1edaede039"),  # lamotrigine
}
PAIRS = {(medicine, disease) for medicine, disease, _note, _setid in NEW.values()}
NAMES = {"CHEMBL154": "Naproxen", "CHEMBL580": "Lorazepam", "CHEMBL109": "Valproic Acid",
         "CHEMBL741": "Lamotrigine"}


def _rows():
    return json.loads(CORRECTIONS.read_text(encoding="utf-8"))


def _card(medicine_id):
    return engine.ApprovedMedicine(id=medicine_id, name=NAMES[medicine_id].upper(),
                                   forms=((medicine_id, NAMES[medicine_id].upper()),), clue=None,
                                   listed_sources=())


def _without_ours(monkeypatch):
    rest = [row for row in engine._read_corrections() if row.get("id") not in NEW]
    monkeypatch.setattr(engine, "_read_corrections", lambda: rest)


# ---------------------------------------------------------------- the four rows

def test_the_four_rows_are_c591_to_c594_at_the_end_of_the_file():
    rows = _rows()
    ids = [row["id"] for row in rows]
    at = ids.index("C-591")
    assert ids[at:at + 4] == list(NEW)  # SAFE2's C-595..C-602 follow them (Shreshth's yes, 18 Dec 2026)
    by_id = {row["id"]: row for row in rows}
    for cid, (medicine, disease, note, setid) in NEW.items():
        assert by_id[cid] == {"id": cid, "medicine_id": medicine, "disease_id": disease,
                              "date": THE_DAY, "note": note, "label": SET + setid}


def test_no_pair_is_written_twice_and_no_other_row_changed():
    rows = _rows()
    pairs = [(row["medicine_id"], row["disease_id"]) for row in rows]
    assert len(pairs) == len(set(pairs))
    ids = [row["id"] for row in rows]
    assert len(rows) == 414  # SAFE9's C-700..C-702 (Shreshth, 27 Dec 2026) + 355 + SAFE2's eight rows (Shreshth's yes, 18 Dec 2026) + SAFE3's five (MAIN 17) + SAFE4's eight - C-537 + SAFE5's four + SAFE6's eighteen + SAFE7's fourteen
    assert ids[ids.index("C-591") - 1] == "C-590"  # the file's last row before ours


def test_each_note_is_a_sentence_already_on_the_list():
    for cid, (_m, _d, note, _s) in NEW.items():
        assert note in (COMBINATION, DIFFERENT)
        assert note in engine.RED_WORDS
        assert sum(row["note"] == note for row in _rows()) >= 2, cid


# ---------------------------------------------------------------- each card leaves the main Approved list

@pytest.mark.parametrize("cid", list(NEW))
def test_the_card_carries_its_red_note_on_its_disease_page(cid):
    medicine, disease, note, _setid = NEW[cid]
    assert engine.warning_words(disease)[medicine] == note
    assert medicine in engine.looks_wrong(disease)
    assert (medicine, disease) in engine.corrections()
    box = engine.wrong_approvals_box([_card(medicine)], disease)
    assert [card.id for card in box] == [medicine]


def _facts(disease, medicines):
    cards = [{"id": m, "medicine": NAMES[m], "name": NAMES[m]} for m in medicines]
    filler = [{"id": f"CHEMBL_FILLER{n}", "medicine": f"Filler {n}", "name": f"Filler {n}"} for n in (1, 2)]
    approved = filler[:1] + cards + filler[1:]
    wrong = [card.id for card in engine.wrong_approvals_box(
        [_card(m) for m in medicines], disease)]
    return {"approved": approved, "wrong_approvals_box": wrong}


# ---------------------------------------------------------------- counts drop, .json and MCP agree

@pytest.mark.parametrize("disease,medicines,dropped", [
    (GASTRIC_ULCER, ["CHEMBL154"], 1),
    (MDD, ["CHEMBL580", "CHEMBL109", "CHEMBL741"], 3),
])
def test_the_approved_count_drops_and_the_cards_sit_in_the_mistake_box(monkeypatch, disease, medicines, dropped):
    row = {"id": disease, "slug": "x", "facts": _facts(disease, medicines)}
    after = data_json.disease_numbers(row)
    assert after["approved"] == len(row["facts"]["approved"]) - dropped
    assert after["looks_like_a_mistake"] == dropped

    _without_ours(monkeypatch)
    before_row = {"id": disease, "slug": "x", "facts": _facts(disease, medicines)}
    before = data_json.disease_numbers(before_row)
    assert before["approved"] == len(before_row["facts"]["approved"])
    assert before["looks_like_a_mistake"] == 0
    assert before["approved"] - after["approved"] == dropped


@pytest.mark.parametrize("disease,medicines", [
    (GASTRIC_ULCER, ["CHEMBL154"]),
    (MDD, ["CHEMBL580", "CHEMBL109", "CHEMBL741"]),
])
def test_the_json_rows_and_the_counts_agree(disease, medicines):
    row = {"id": disease, "slug": "x", "facts": _facts(disease, medicines)}
    numbers = data_json.disease_numbers(row)
    tabs = data_json.disease_tabs(row, None, None)
    rows = tabs["approved"]["rows"] if isinstance(tabs["approved"], dict) and "rows" in tabs["approved"] \
        else tabs["approved"]
    boxes = {}
    for one in rows:
        boxes.setdefault(one.get("box"), []).append(one)
    assert sorted(r["id"] for r in boxes["looks_like_a_mistake"]) == sorted(medicines)
    assert len(boxes["main"]) == numbers["approved"]
    assert len(boxes["looks_like_a_mistake"]) == numbers["looks_like_a_mistake"]
    assert not {r["id"] for r in boxes["main"]} & set(medicines)


# ---------------------------------------------------------------- /corrections shows the rows

def test_the_four_rows_show_on_the_corrections_page_with_their_sentences():
    shown = {row.correction_id: row for row in corrections_page.rows() if row.correction_id in NEW}
    assert sorted(shown) == list(NEW)
    for cid, (_m, _d, note, _s) in NEW.items():
        assert shown[cid].shows == engine.RED_WORDS[note]


# ---------------------------------------------------------------- the medicines' other pages are unchanged

def test_the_four_medicines_have_no_other_new_row_and_other_diseases_are_untouched(monkeypatch):
    after = engine.corrections()
    _without_ours(monkeypatch)
    before = engine.corrections()
    assert after - before == PAIRS
    assert before - after == set()
    for medicine in NAMES:
        before_pairs = {pair for pair in before if pair[0] == medicine}
        after_pairs = {pair for pair in after if pair[0] == medicine}
        assert after_pairs - before_pairs == {pair for pair in PAIRS if pair[0] == medicine}
    # a disease none of the four names keeps exactly the red list it had
    for disease in sorted({d for _m, d in before} - {GASTRIC_ULCER, MDD}):
        assert {m for m, d in after if d == disease} == {m for m, d in before if d == disease}
