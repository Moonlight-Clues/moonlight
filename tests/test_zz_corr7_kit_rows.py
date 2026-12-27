"""Ticket CORR7 (MAIN 13, 12 Dec 2026). CORR5's kit rows and follow-ups, as Shreshth approved them.

1. A fourth red note, the combination sentence (engine.COMBINATION_NOTE), for a combination
   or kit label whose indication belongs to another medicine in it. 33 corrections carry it:
   CORR5's 29 combination and kit rows, and four new ones, C-426 to C-429: sodium bicarbonate
   on esophagitis, ferrous fumarate on anaemia, folic acid on anaemia (the three CORR5 left out
   of the narrower box) and clavulanic acid on lower respiratory tract infection (taken out of
   the narrower box, approved by Shreshth on 12 Dec).
2. Deferiprone on sickle cell disease leaves the corrections (C-396) for the narrower box:
   "transfusional iron overload in sickle cell disease".
3. Amphotericin B on candidiasis stays in the narrower box: its label's indication (ABELCET,
   read on DailyMed on 12 Dec) is invasive fungal infections and does not name candidiasis.
4. CORR5's narrower rows are signed: signed_by "Shreshth", signed_on "2026-12-12".

Like re-sorting a lost-property box: a few things go back to the right owner's shelf, and
each tag now says why. No network. The file sorts among zz.
"""

import json
import pathlib

import pytest

from moonlight import corrections_page, engine
from moonlight.engine import (NARROWER_HAND_SETTING, ApprovedMedicine, Tabs, move_to_narrower,
                              narrower_by_hand, narrower_hand_label)

pytestmark = pytest.mark.corr5  # CORR5's rows are on for this file; tests/conftest.py sets them aside elsewhere

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOON = ROOT / "moonlight"
LOG = ROOT / "docs" / "reports" / "corr7_list.md"
CORR5_LOG = ROOT / "docs" / "reports" / "corr5_list.md"
SET = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
THE_DAY = "2026-12-12"
HOME_PATHS = ("web/", "moonlight/home_page.py", "moonlight/site_chrome.py")

COMBINATION = ("This looks like a mistake in the database. The official label is for a combination or kit, "
               "and another medicine in it treats this disease.")
CORR5_COMBINATION = tuple(f"C-{n}" for n in (387, 388, 389, 390, 391, 393, 395, 397, 398, 399, 400, 401, 402,
                                             403, 405, 406, 411, 412, 413, 414, 416, 417, 418, 419, 420, 421,
                                             422, 423, 424))
CORR5_OTHER = tuple(f"C-{n}" for n in (392, 394, 404, 407, 408, 409, 410, 415))  # keep the second note
# id: (medicine id, disease id, label setid)
NEW = {
    "C-426": ("CHEMBL1353", "MONDO_0001409", "a107804e-b308-4e79-9447-07d93016f70f"),  # sodium bicarbonate
    "C-427": ("CHEMBL1200640", "EFO_0004272", "3c2df670-f894-48e5-b08a-6ad5d293429b"),  # ferrous fumarate
    "C-428": ("CHEMBL1622", "EFO_0004272", "0722734e-5a30-47af-99a3-2512848b45cd"),  # folic acid
    "C-429": ("CHEMBL777", "MONDO_0024355", "ffb158a1-83ba-4100-9221-175aa986dc3e"),  # clavulanic acid
}
DEFERIPRONE = ("CHEMBL70927", "MONDO_0011382")
DEFERIPRONE_WORDS = "transfusional iron overload in sickle cell disease"
FERRIPROX = SET + "946718ff-df43-1baa-74d1-e5bcfbe8ad86"
AMPHOTERICIN_B = ("CHEMBL267345", "MONDO_0002026")
CLAVULANIC = ("CHEMBL777", "MONDO_0024355")


def _json(name):
    return json.loads((MOON / name).read_text(encoding="utf-8"))


def _by_id():
    return {row["id"]: row for row in _json("corrections.json")}


def _corr5_narrower_pairs():
    """The 53 rows CORR5 added to the narrower box, read from CORR5's own log."""
    added = CORR5_LOG.read_text(encoding="utf-8").split("### Added (53)")[1].split("Four subtypes")[0]
    pairs = []
    for line in added.splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) == 5 and cells[0].startswith("CHEMBL"):
            pairs.append((cells[0], cells[1]))
    assert len(pairs) == 53
    return pairs


# ---------------------------------------------------------------- 1. the combination sentence

def test_the_combination_sentence_is_the_approved_words_exactly():
    assert engine.COMBINATION_NOTE == COMBINATION
    assert engine.CORRECTION_NOTES[3] == COMBINATION  # SAFE4's sentence follows it
    assert engine.RED_WORDS[COMBINATION] == COMBINATION  # the card shows the note itself
    assert "doctor" not in COMBINATION.lower()


@pytest.mark.parametrize("almost", [COMBINATION.lower(), COMBINATION[:-1], COMBINATION + " Shreshth said so."])
def test_a_note_that_is_almost_the_combination_sentence_is_refused(monkeypatch, almost):
    entries = [{"medicine_id": "C1", "disease_id": "D1", "date": THE_DAY, "note": almost}]
    monkeypatch.setattr(engine, "_read_corrections", lambda: entries)
    with pytest.raises(ValueError):
        engine.corrections()


def test_corr5s_29_combination_rows_carry_it_and_its_other_8_keep_the_second_note():
    rows = _by_id()
    for cid in CORR5_COMBINATION:
        assert rows[cid]["note"] == COMBINATION, cid
        assert engine.warning_words(rows[cid]["disease_id"])[rows[cid]["medicine_id"]] == COMBINATION
    for cid in CORR5_OTHER:
        assert rows[cid]["note"] == engine.SECOND_NOTE, cid


def test_the_four_new_rows_are_c426_to_c429_with_the_combination_sentence():
    rows = _by_id()
    for cid, (medicine, disease, setid) in NEW.items():
        row = rows[cid]
        assert set(row) == {"id", "medicine_id", "disease_id", "date", "note", "label"}
        assert (row["medicine_id"], row["disease_id"], row["label"]) == (medicine, disease, SET + setid)
        assert (row["date"], row["note"]) == (THE_DAY, COMBINATION)
        assert engine.warning_words(disease)[medicine] == COMBINATION
    assert sum(row["note"] == COMBINATION for row in rows.values()) == 68  # SAFE9's C-700 and C-701 (Shreshth, 27 Dec 2026) + 33 + CORR8a's 27 combo/kit rows + SAFE1's C-591 + SAFE2's C-600..C-602 (Shreshth's yes, 18 Dec 2026) + SAFE3's C-603, C-604 (MAIN 17)
    pairs = [(row["medicine_id"], row["disease_id"]) for row in _json("corrections.json")]
    assert len(pairs) == len(set(pairs))


def test_a_new_row_goes_in_the_red_box_with_the_combination_words():
    medicine, disease, _ = NEW["C-428"]
    card = ApprovedMedicine(id=medicine, name="FOLIC ACID", forms=((medicine, "FOLIC ACID"),), clue=None,
                            listed_sources=())
    assert engine.wrong_approvals_box([card], disease) == [card]


def test_the_corrections_page_shows_the_combination_sentence():
    shown = [row for row in corrections_page.rows() if row.correction_id in NEW]
    assert len(shown) == 4
    assert all(row.shows == COMBINATION for row in shown)


# ---------------------------------------------------------------- 2. deferiprone and clavulanic acid

def test_deferiprone_left_the_corrections_for_the_narrower_box():
    assert "C-396" not in _by_id()
    assert DEFERIPRONE not in engine.corrections()
    entry, = [entry for entry in narrower_by_hand() if (entry.medicine_id, entry.disease_id) == DEFERIPRONE]
    assert entry.subtype == DEFERIPRONE_WORDS
    row, = [row for row in _json("narrower_hand.json") if (row["medicine_id"], row["disease_id"]) == DEFERIPRONE]
    assert row["source"] == FERRIPROX
    assert (row["date"], row["signed_by"], row["signed_on"]) == (THE_DAY, "Shreshth", THE_DAY)
    assert 1 <= len(row["quote"].split()) <= 15 and "transfusional iron overload" in row["quote"]


def test_switch_on_deferiprone_moves_to_the_narrower_box_with_its_words(monkeypatch):
    monkeypatch.setenv(NARROWER_HAND_SETTING, "1")
    medicine, disease = DEFERIPRONE
    card = ApprovedMedicine(id=medicine, name="DEFERIPRONE", forms=((medicine, "DEFERIPRONE"),), clue=None,
                            listed_sources=())
    moved = move_to_narrower(Tabs(approved=[card], being_studied=[], new_clues=[], left_out={}), disease)
    assert moved.approved == []
    assert [one.label for one in moved.narrower] == [narrower_hand_label(DEFERIPRONE_WORDS)]
    assert engine.wrong_approvals_box([card], disease) == []


def test_clavulanic_acid_left_the_narrower_box():
    assert CLAVULANIC not in {(entry.medicine_id, entry.disease_id) for entry in narrower_by_hand()}
    assert _by_id()["C-429"]["medicine_id"] == CLAVULANIC[0]


# ---------------------------------------------------------------- 3. amphotericin B and the signatures

def test_amphotericin_b_stays_in_the_narrower_box():
    entry, = [entry for entry in narrower_by_hand() if (entry.medicine_id, entry.disease_id) == AMPHOTERICIN_B]
    assert entry.subtype == "invasive fungal infections"
    assert AMPHOTERICIN_B not in engine.corrections()


def test_corr5s_52_remaining_narrower_rows_are_signed_by_shreshth():
    rows = {(row["medicine_id"], row["disease_id"]): row for row in _json("narrower_hand.json")}
    corr5 = [pair for pair in _corr5_narrower_pairs() if pair != CLAVULANIC]
    assert len(corr5) == 52
    for pair in corr5:
        assert (rows[pair]["signed_by"], rows[pair]["signed_on"]) == ("Shreshth", THE_DAY), pair
    assert len(narrower_by_hand()) == 105  # CORR8b added four narrower rows (unsigned)


def test_the_three_left_out_rows_are_still_not_in_the_narrower_box():
    listed = {(entry.medicine_id, entry.disease_id) for entry in narrower_by_hand()}
    for cid in ("C-426", "C-427", "C-428"):
        assert NEW[cid][:2] not in listed


# ---------------------------------------------------------------- the log and the homepage

def test_the_log_names_every_change():
    log = LOG.read_text(encoding="utf-8")
    for cid in (*NEW, *CORR5_COMBINATION, "C-396"):
        assert cid in log, cid
    assert COMBINATION in log
    assert DEFERIPRONE_WORDS in log and FERRIPROX in log
    assert SET + "5587db37-f21a-4a39-a319-e1077032ced9" in log  # amphotericin B's label, read


def test_the_homepage_is_untouched():
    text = (ROOT / "moonlight" / "home_page.py").read_text(encoding="utf-8")
    assert text.startswith('"""Ticket HP-4.')
    assert 'SETTING = "HOME_V2_ENABLED"' in text
    assert (
        'H1 = "An open-source explorer of diseases, medicines and proteins, built from public '
        'research data."'
        in text
    )
