"""Ticket SAFE9 (MAIN 18, 27 Dec 2026). Ten label-backed entries from APCHK1.

Signed by Shreshth, 27 Dec 2026. A safety fix under the V2.0 freeze (a wrong approval). No new words, no code.

  C-700..C-702  moonlight/corrections.json: the medicine comes off Approved for that disease.
  C-703..C-709  moonlight/label_lines.json, kind "supporting" (SAFE8's words): the card moves to the folded box
                "Not a treatment for this disease." and is not counted under Approved.

The eleventh pair of the ticket, estradiol valerate on endometriosis, has no entry (MAIN 18, ruling 1): the salt
is on the Estradiol card, which C-705 moves to the folded box.

tests/fixtures/safe9/pages.json.gz holds the nine disease pages as main 5a6f4b03 built them (Open Targets 26.12,
trials 2026-12-22), before these entries. The tests put the hand lists on them the way api._build_clues does.
The label links are the ones in the ticket's source rows. No network.
"""

import copy
import gzip
import json
import pathlib
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)
import test_medicine_pages_med3 as med3  # noqa: E402

from moonlight import claim_check, corrections_page, data_json, disease_page, engine, medicine_page, ot_copy  # noqa: E402

pytestmark = [pytest.mark.label_lines, pytest.mark.corr5, pytest.mark.corr8, *helper.MARKS]  # the lists as the site reads them

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOON = ROOT / "moonlight"
P4, MP2 = helper.P4, med3.MP2
FIX = ROOT / "tests" / "fixtures" / "safe9" / "pages.json.gz"
SET = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
THE_DAY = "2026-12-27"
RECORD = {"release": "26.12", "copy_built": "2026-12-22T00:00:00Z", "trials_checked": "2026-12-22"}

GASTRIC, DUODENAL, DYSPEPSIA = "MONDO_0001126", "MONDO_0005412", "MONDO_0002268"
POSTENCEPHALITIC, SECONDARY = "MONDO_0001945", "MONDO_0006966"
ENDOMETRIOSIS, FIBROIDS, MENORRHAGIA = "MONDO_0005133", "MONDO_0007886", "HP_0000132"
RHINITIS = "MONDO_0005324"

# id: (medicine id as written, disease id, note, label setid)
CORRECTIONS = {
    "C-700": ("CHEMBL25", GASTRIC, engine.COMBINATION_NOTE, "bce0eb08-7eac-4437-ba88-fafac350a8f6"),  # aspirin
    "C-701": ("CHEMBL521", DUODENAL, engine.COMBINATION_NOTE, "21688404-41fb-487e-8ba0-aea4431a42fa"),  # ibuprofen
    "C-702": ("CHEMBL25", DUODENAL, engine.SECOND_NOTE, "23daa359-d40f-4f64-81be-6d154f41df9f"),  # aspirin
}
# id: (medicine id as written, disease id, the card it is on, label setid)
SUPPORTING = {
    "C-703": ("CHEMBL1200748", POSTENCEPHALITIC, "CHEMBL1201236", "ff8e105b-7415-42d4-bbb2-b36cfb8945a5"),  # carbidopa
    "C-704": ("CHEMBL1200748", SECONDARY, "CHEMBL1201236", "ff8e105b-7415-42d4-bbb2-b36cfb8945a5"),
    "C-705": ("CHEMBL135", ENDOMETRIOSIS, "CHEMBL135", "fc3feb73-cc84-43a8-aa32-b262460495e8"),  # estradiol
    "C-706": ("CHEMBL135", FIBROIDS, "CHEMBL135", "fc3feb73-cc84-43a8-aa32-b262460495e8"),
    "C-707": ("CHEMBL1511", MENORRHAGIA, "CHEMBL135", "02c91fba-9c47-43ef-ac78-e82369798834"),  # the valerate
    "C-708": ("CHEMBL112", RHINITIS, "CHEMBL112", "e608d214-cc46-4a24-ac85-1040e36e7403"),  # acetaminophen
    "C-709": ("CHEMBL25", DYSPEPSIA, "CHEMBL25", "49b73bd5-6465-05eb-e054-00144ff88e88"),  # aspirin
}
OURS = set(CORRECTIONS) | set(SUPPORTING)
# (card id, disease id) of every card that leaves Approved
MOVED_RED = {(medicine, disease) for medicine, disease, _note, _set in CORRECTIONS.values()}
MOVED_BESIDE = {(card, disease) for _medicine, disease, card, _set in SUPPORTING.values()}
NAMES = {"CHEMBL25": "Aspirin", "CHEMBL521": "Ibuprofen", "CHEMBL1200748": "Carbidopa", "CHEMBL135": "Estradiol",
         "CHEMBL1511": "Estradiol Valerate", "CHEMBL112": "Acetaminophen"}
# The forms the page holds for a card with more than one, from the 26.12 copy.
FORMS = {"CHEMBL1201236": ("CHEMBL1201236", "CHEMBL1200748"),
         "CHEMBL135": ("CHEMBL135", "CHEMBL1200430", "CHEMBL1200973", "CHEMBL1511")}
# disease: (Approved count before, after). Aspirin on the two ulcers sat in the "no regulator record" box,
# so it was never in the count.
APPROVED = {GASTRIC: (6, 6), DUODENAL: (17, 16), POSTENCEPHALITIC: (2, 1), SECONDARY: (2, 1),
            ENDOMETRIOSIS: (9, 8), FIBROIDS: (4, 3), MENORRHAGIA: (5, 4), RHINITIS: (37, 36), DYSPEPSIA: (14, 13)}


def _saved():
    return {row["id"]: row for row in json.loads(gzip.decompress(FIX.read_bytes()))["rows"]}


def _on_page(row):
    """The saved page with today's hand lists put on it, the way api._build_clues puts them on."""
    facts = copy.deepcopy(row["facts"])
    disease = row["id"]
    lists = {key: facts.get(key) or [] for key in ("approved", "narrower", "wider_group")}
    # the fields of engine.ApprovedMedicine that the box rules read
    cards = {key: [SimpleNamespace(id=c["id"], name=c["medicine"].upper(), clue=None, proof_note=c.get("proof_note"))
                   for c in found]
             for key, found in lists.items()}
    listed = [SimpleNamespace(id=card_id, forms=[(form, form) for form in forms]) for card_id, forms in FORMS.items()]
    lines = engine.label_lines(SimpleNamespace(approved=cards["approved"]), disease, listed)
    words = engine.warning_words(disease)
    for key, found in lists.items():
        for card in found:
            if card["id"] in words:
                card["warning"] = words[card["id"]]
    for card in lists["approved"]:
        if card["id"] in lines:
            card.update(label_note=lines[card["id"]].line, label_note_url=lines[card["id"]].label)
    red = [m.id for m in engine.wrong_approvals_box(cards["approved"], disease, cards["narrower"],
                                                    cards["wider_group"])]
    beside = [m.id for m in engine.supporting_box(cards["approved"], disease, lines)]
    record = [m.id for m in engine.no_regulator_box(cards["approved"], disease) if m.id not in beside]
    for key, found in (("wrong_approvals_box", red), ("supporting_box", beside), ("no_regulator_box", record)):
        facts.pop(key, None)
        if found:
            facts[key] = found
    out = {**row, "facts": facts, **P4.counts_of(facts)}
    out["level"] = P4.level_of(disease, out, len(beside))
    return out


def _main_ids(row):
    facts = row["facts"]
    off = {i for key in ("wrong_approvals_box", "supporting_box", "no_regulator_box") for i in facts.get(key) or ()}
    return [c["id"] for c in facts["approved"] if c["id"] not in off]


def _without_ours(monkeypatch):
    red = [row for row in engine._read_corrections() if row.get("id") not in OURS]
    lines = [row for row in engine._read_label_lines() if row.get("id") not in OURS]
    monkeypatch.setattr(engine, "_read_corrections", lambda: red)
    monkeypatch.setattr(engine, "_read_label_lines", lambda: lines)


def _file(name):
    return json.loads((MOON / f"{name}.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ the entries

def test_the_three_corrections_are_c700_to_c702_at_the_end_of_the_file():
    rows = _file("corrections")
    assert [row["id"] for row in rows[-3:]] == list(CORRECTIONS)
    for row in rows[-3:]:
        medicine, disease, note, setid = CORRECTIONS[row["id"]]
        assert row == {"id": row["id"], "medicine_id": medicine, "disease_id": disease, "date": THE_DAY,
                       "note": note, "label": SET + setid}
    pairs = [(row["medicine_id"], row["disease_id"]) for row in rows]
    assert len(pairs) == len(set(pairs))


def test_the_seven_supporting_rows_are_c703_to_c709_at_the_end_of_the_file():
    rows = _file("label_lines")
    assert [row["id"] for row in rows[-7:]] == list(SUPPORTING)
    for row in rows[-7:]:
        medicine, disease, _card, setid = SUPPORTING[row["id"]]
        assert row == {"id": row["id"], "medicine_id": medicine, "disease_id": disease, "date": THE_DAY,
                       "kind": "supporting", "label": SET + setid}
    assert len(engine.label_lines_by_hand()) == len(rows)


def test_estradiol_valerate_on_endometriosis_has_no_entry():
    for name in ("corrections", "label_lines"):
        assert ("CHEMBL1511", ENDOMETRIOSIS) not in {(r["medicine_id"], r["disease_id"]) for r in _file(name)}
    assert not {"CHEMBL135", "CHEMBL1511"} & engine.looks_wrong(ENDOMETRIOSIS)


# ------------------------------------------------------------------ the pages

@pytest.mark.parametrize("disease", list(APPROVED))
def test_without_these_entries_the_harness_gives_the_page_as_it_was_built(monkeypatch, disease):
    _without_ours(monkeypatch)
    row = _saved()[disease]
    after = _on_page(row)
    for key in ("wrong_approvals_box", "supporting_box", "no_regulator_box"):
        assert after["facts"].get(key) == row["facts"].get(key), key
    assert after["approved_main"] == row["approved_main"] == APPROVED[disease][0]
    assert after["level"] == row["level"]


@pytest.mark.parametrize("cid", list(CORRECTIONS))
def test_a_corrected_card_is_off_approved_and_in_the_mistake_box(cid):
    medicine, disease, note, _setid = CORRECTIONS[cid]
    row = _on_page(_saved()[disease])
    assert medicine in row["facts"]["wrong_approvals_box"] and medicine not in _main_ids(row)
    assert medicine not in (row["facts"].get("no_regulator_box") or [])  # the red box wins
    card = next(c for c in row["facts"]["approved"] if c["id"] == medicine)
    assert card["warning"] == engine.RED_WORDS[note] and "label_note" not in card


@pytest.mark.parametrize("cid", list(SUPPORTING))
def test_a_supporting_card_is_in_the_folded_box_and_not_counted(cid):
    _medicine, disease, card_id, setid = SUPPORTING[cid]
    saved = _saved()[disease]
    assert card_id in _main_ids(saved)  # it was under Approved
    row = _on_page(saved)
    assert card_id in row["facts"]["supporting_box"] and card_id not in _main_ids(row)
    card = next(c for c in row["facts"]["approved"] if c["id"] == card_id)
    assert (card["label_note"], card["label_note_url"]) == (engine.SUPPORTING_LINE, SET + setid)
    assert "warning" not in card


@pytest.mark.parametrize("disease", list(APPROVED))
def test_the_page_the_json_and_the_mcp_answer_agree(disease):
    row = _on_page(_saved()[disease])
    before, after = APPROVED[disease]
    assert row["approved_main"] == after and len(_main_ids(row)) == after and row["level"] == "listed"
    moved = sum(d == disease for card, d in MOVED_RED | MOVED_BESIDE)
    in_record_box_before = sum(card in (_saved()[disease]["facts"].get("no_regulator_box") or ())
                               for card, d in MOVED_RED | MOVED_BESIDE if d == disease)
    assert before - after == moved - in_record_box_before

    # data_json.disease_answer is the .json route's answer and moonlight_get_disease's
    answer = data_json.disease_answer(row)
    rows = answer["tabs"]["approved"]["rows"]
    boxes = {}
    for one in rows:
        boxes.setdefault(one["box"], []).append(one["id"])
    assert answer["counts"]["approved"]["n"] == after == len(boxes.get("main", []))
    beside = sorted(card for card, d in MOVED_BESIDE if d == disease)
    assert sorted(boxes.get("supports_the_treatment", [])) == beside
    assert answer["counts"].get("supports_the_treatment", {}).get("n", 0) == len(beside)
    red = [card for card, d in MOVED_RED if d == disease]
    assert set(red) <= set(boxes.get("looks_like_a_mistake", []))
    assert answer["counts"]["looks_like_a_mistake"]["n"] == len(boxes.get("looks_like_a_mistake", []))

    # moonlight_check_claim reads the same answer
    for card, d in MOVED_RED | MOVED_BESIDE:
        if d == disease:
            expected = "looks_like_a_mistake" if (card, d) in MOVED_RED else "supports_the_treatment"
            standing, _found = claim_check.standing_of(answer, set(FORMS.get(card, (card,))), disease)
            assert standing == expected, card


@pytest.mark.parametrize("disease", list(APPROVED))
def test_the_disease_page_draws_each_card_in_its_box(tmp_path, disease):
    row = _on_page(_saved()[disease])
    out = tmp_path / "pages.sqlite"
    P4.write_rows(out, [row], RECORD)
    pages = disease_page.Pages.open(out)
    stored = pages.by_slug(row["slug"])
    page = disease_page.render(stored, pages.record, tab="approved")
    main = med3.element(page, "approved-cards")
    cards = {c["id"]: c["medicine"] for c in row["facts"]["approved"]}
    for card, d in MOVED_RED | MOVED_BESIDE:
        if d == disease:
            assert f">{cards[card]}<" not in main, card
    beside = [card for card, d in MOVED_BESIDE if d == disease]
    if beside:
        box = med3.element(page, "supporting-box")
        assert all(cards[card] in box for card in beside) and box.count(engine.SUPPORTING_LINE) == len(beside)
    else:
        assert "supporting-box" not in page
    assert stored["approved_main"] == APPROVED[disease][1]


# ------------------------------------------------------------------ the medicines' own pages

def test_the_medicine_pages_and_their_json_say_the_same(tmp_path):
    rows = [_on_page(row) for row in _saved().values()]
    ids = sorted({card for card, _d in MOVED_RED | MOVED_BESIDE})
    names = {c["id"]: c["medicine"] for row in rows for c in row["facts"]["approved"]}
    copy_file = med3._tiny_copy(tmp_path / "copy.sqlite", [(i, names[i].upper(), "APPROVAL", None, []) for i in ids])
    found = MP2.invert([(r["id"], r["slug"], r["name"], r["level"], r["facts"]) for r in rows])
    built = MP2.rows_for(found, ot_copy.Copy(copy_file), [], [], addresses={i: names[i].lower() for i in ids})
    out = tmp_path / "medicines.sqlite"
    MP2.write_rows(out, {i: built[i] for i in ids}, RECORD)
    medicines = medicine_page.Medicines.open(out)
    nine = set(APPROVED)
    for card in ids:
        row = medicines.by_slug(names[card].lower())
        answer = data_json.medicine_answer(row, medicines.record)
        box_of = {}
        for one in answer["tabs"]["approved"]["rows"]:
            box_of.setdefault(one["box"], set()).add(one["url"].rsplit("/", 1)[-1])
        slug = {r["id"]: r["slug"] for r in rows}
        beside = {slug[d] for c, d in MOVED_BESIDE if c == card}
        red = {slug[d] for c, d in MOVED_RED if c == card}
        assert box_of.get("supports_the_treatment", set()) == beside, card
        assert answer["counts"].get("supports_the_treatment", {}).get("n", 0) == len(beside)
        assert not (beside | red) & box_of.get("main", set()), card
        assert answer["counts"]["approved"]["n"] == len(box_of.get("main", set()))
        assert medicine_page.numbers_of(row)["approved"] == len(box_of.get("main", set()))
    assert nine == {r["id"] for r in rows}


# ------------------------------------------------------------------ /corrections

def test_corrections_lists_all_ten_with_their_sentence_and_label():
    shown = {row.correction_id: row for row in corrections_page.rows() if row.correction_id in OURS}
    assert set(shown) == OURS
    for cid, (medicine, _disease, note, setid) in CORRECTIONS.items():
        assert (shown[cid].medicine, shown[cid].shows, shown[cid].source) == (
            NAMES[medicine], engine.RED_WORDS[note], SET + setid), cid
    for cid, (medicine, _disease, _card, setid) in SUPPORTING.items():
        assert (shown[cid].medicine, shown[cid].shows, shown[cid].source) == (
            NAMES[medicine], engine.SUPPORTING_LINE, SET + setid), cid
