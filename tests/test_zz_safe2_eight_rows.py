"""Ticket SAFE2 (MAIN 16, 18 Dec 2026). Eight wrong approvals leave the main Approved list.

Shreshth's yes, 18 Dec 2026: "let us run SAFE2". A safety fix under the freeze rule: eight rows on
moonlight/corrections.json, ids C-595 to C-602, each with the label its live card links (checked with
moonlight_check_claim on 18 Dec 2026), each with a sentence that is already on the list. No new words.
No code change. No network.

Read on 18 Dec 2026, the Indications of each label:
  C-595  Ipratropium on seasonal allergic rhinitis: the 0.06% nasal spray is "indicated for the symptomatic
         relief of rhinorrhea associated with the common cold". Different disease.
  C-596  Ipratropium on atopic eczema: the 0.03% nasal spray, "rhinorrhea associated with allergic and
         nonallergic perennial rhinitis". Different disease.
  C-597  Sotagliflozin on nasopharyngeal neoplasm: Inpefa (NDA 216203), heart failure risk reduction.
  C-598  Delandistrogene moxeparvovec on Becker muscular dystrophy: Elevidys, "Duchenne muscular dystrophy".
  C-599  Stiripentol on MONDO_0014960: Diacomit (NDA 206709), "seizures associated with Dravet syndrome".
  C-600  Atorvastatin on hypertensive disorder: amlodipine and atorvastatin; "Amlodipine is indicated for
         the treatment of hypertension". Combination or kit.
  C-601  Magnesium oxide on iron deficiency anemia: Active FE, a multivitamin with iron, "indicated for the
         prevention and treatment of iron deficiency anemia". Combination or kit.
  C-602  Aspirin on cough: Alka-Seltzer Plus Severe Cold and Flu, a combination whose cough suppressant is
         dextromethorphan. Combination or kit.

Left out (the label names the card's disease, or neither sentence is true of it): titanium dioxide on
cancer (a sunscreen that "decreases the risk of skin cancer"), estetrol on pregnancy (Drovelis, "oral
contraceptive"), magnesium chloride on hemorrhage (Normosol-R, "moderate blood loss") and mycophenolic
acid on multiple sclerosis (NDA 214962 is Tascenso ODT, fingolimod, for multiple sclerosis).
"""

import json
import pathlib

import pytest

from moonlight import corrections_page, data_json, engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORRECTIONS = ROOT / "moonlight" / "corrections.json"
SET = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
THE_DAY = "2026-12-18"
FDA_PDF = "https://www.accessdata.fda.gov/drugsatfda_docs/label/"
COMBINATION = engine.COMBINATION_NOTE
DIFFERENT = engine.SECOND_NOTE

# id: (medicine id, disease id, note, label link)
NEW = {
    "C-595": ("CHEMBL1621597", "MONDO_0005324", DIFFERENT, SET + "36ab49ab-ed1e-4e1b-8a9a-d74f6c62619a"),
    "C-596": ("CHEMBL1621597", "MONDO_0004980", DIFFERENT, SET + "05c56190-e346-4674-a4f8-049ce632ce2d"),
    "C-597": ("CHEMBL3039507", "MONDO_0005375", DIFFERENT, FDA_PDF + "2023/216203s000lbl.pdf"),
    "C-598": ("CHEMBL4650241", "MONDO_0010311", DIFFERENT, "https://www.fda.gov/media/184855/download?attachment"),
    "C-599": ("CHEMBL1983350", "MONDO_0014960", DIFFERENT, FDA_PDF + "2018/206709s000,207223s000lbl.pdf"),
    "C-600": ("CHEMBL1487", "MONDO_0005044", COMBINATION, SET + "062bf1a0-9a29-4dee-a8cb-f0d051f4c0b1"),
    "C-601": ("CHEMBL1200572", "HP_0001891", COMBINATION, SET + "bf9624d8-b2ef-45a4-9ad6-a3b8701e76b7"),
    "C-602": ("CHEMBL25", "HP_0012735", COMBINATION, SET + "531a86b3-2915-6d55-e054-00144ff88e88"),
}
PAIRS = {(medicine, disease) for medicine, disease, _note, _label in NEW.values()}
DISEASES = sorted({disease for _m, disease, _n, _l in NEW.values()})
NAMES = {"CHEMBL1621597": "Ipratropium", "CHEMBL3039507": "Sotagliflozin",
         "CHEMBL4650241": "Delandistrogene Moxeparvovec", "CHEMBL1983350": "Stiripentol",
         "CHEMBL1487": "Atorvastatin", "CHEMBL1200572": "Magnesium Oxide", "CHEMBL25": "Aspirin"}
LEFT_OUT = {("CHEMBL1201136", "MONDO_0004992"), ("CHEMBL1230314", "EFO_0002950"),
            ("CHEMBL2219642", "MP_0001914"), ("CHEMBL866", "MONDO_0005301")}


def _rows():
    return json.loads(CORRECTIONS.read_text(encoding="utf-8"))


def _card(medicine_id):
    return engine.ApprovedMedicine(id=medicine_id, name=NAMES[medicine_id].upper(),
                                   forms=((medicine_id, NAMES[medicine_id].upper()),), clue=None,
                                   listed_sources=())


def _without_ours(monkeypatch):
    rest = [row for row in engine._read_corrections() if row.get("id") not in NEW]
    monkeypatch.setattr(engine, "_read_corrections", lambda: rest)


# ---------------------------------------------------------------- the eight rows

def test_the_eight_rows_are_c595_to_c602_at_the_end_of_the_file():
    rows = _rows()
    assert [row["id"] for row in rows[-60:-52]] == list(NEW)  # SAFE9's three, SAFE3's five, SAFE4's eight, SAFE5's four, SAFE6's eighteen and SAFE7's fourteen follow them
    by_id = {row["id"]: row for row in rows}
    for cid, (medicine, disease, note, label) in NEW.items():
        assert by_id[cid] == {"id": cid, "medicine_id": medicine, "disease_id": disease,
                              "date": THE_DAY, "note": note, "label": label}


def test_no_pair_is_written_twice_and_no_other_row_changed():
    rows = _rows()
    pairs = [(row["medicine_id"], row["disease_id"]) for row in rows]
    assert len(pairs) == len(set(pairs))
    assert len(rows) == 414  # SAFE9's C-700..C-702 (Shreshth, 27 Dec 2026)
    assert [row["id"] for row in rows[:-60]][-1] == "C-594"  # SAFE1's last row, the file's last before ours


def test_the_four_pairs_left_out_have_no_row():
    pairs = {(row["medicine_id"], row["disease_id"]) for row in _rows()}
    assert not pairs & LEFT_OUT


def test_each_note_is_a_sentence_already_on_the_list():
    for cid, (_m, _d, note, _s) in NEW.items():
        assert note in (COMBINATION, DIFFERENT)
        assert note in engine.RED_WORDS
        assert sum(row["note"] == note for row in _rows()) >= 2, cid


# ---------------------------------------------------------------- each card leaves the main Approved list

@pytest.mark.parametrize("cid", list(NEW))
def test_the_card_carries_its_red_note_on_its_disease_page(cid):
    medicine, disease, note, _label = NEW[cid]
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
    *[(d, [m for m, dd, _n, _l in NEW.values() if dd == d], 1) for d in DISEASES],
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
    *[(d, [m for m, dd, _n, _l in NEW.values() if dd == d]) for d in DISEASES],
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

def test_the_eight_rows_show_on_the_corrections_page_with_their_sentences():
    shown = {row.correction_id: row for row in corrections_page.rows() if row.correction_id in NEW}
    assert sorted(shown) == list(NEW)
    for cid, (_m, _d, note, _s) in NEW.items():
        assert shown[cid].shows == engine.RED_WORDS[note]


# ---------------------------------------------------------------- the medicines' other pages are unchanged

def test_the_seven_medicines_have_no_other_new_row_and_other_diseases_are_untouched(monkeypatch):
    after = engine.corrections()
    _without_ours(monkeypatch)
    before = engine.corrections()
    assert after - before == PAIRS
    assert before - after == set()
    for medicine in NAMES:
        before_pairs = {pair for pair in before if pair[0] == medicine}
        after_pairs = {pair for pair in after if pair[0] == medicine}
        assert after_pairs - before_pairs == {pair for pair in PAIRS if pair[0] == medicine}
    # a disease none of the eight names keeps exactly the red list it had
    for disease in sorted({d for _m, d in before} - set(DISEASES)):
        assert {m for m, d in after if d == disease} == {m for m, d in before if d == disease}
