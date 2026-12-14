"""Ticket CORR5. Wrong approvals off, narrower forms boxed, one wrong link taken off.

Source: corr5_wrong_rows.csv and approval_unsure_second_read.csv (MAIN 12's
leftovers), read live on build 20102a45514c on 12 Dec 2026. The full list, row by
row, is docs/reports/corr5_list.md.

1. 38 rows go under "looks like a mistake": corrections C-387 to C-424, each with the
   sentence already on the corrections list and the label that was read. Isopropyl
   alcohol on ankylosing spondylitis is already C-379 and is not written twice; its
   psoriatic arthritis partner is new. Omeprazole on duodenal and gastric ulcer stays
   approved. Iron dextran on anaemia is left for READ2.
2. Loratadine on perennial allergic rhinitis is not a mistake. Its card only stops
   showing the desloratadine label (source_unlinks.json, new). It stays approved.
3. The named-form and one-setting rows go in narrower_hand.json (NARROW1's list,
   behind NARROWER_HAND_LIST_ENABLED). 29 were already there from NARROW1, 53 are new.
   Three are left out because the label's indication belongs to another ingredient.

No new public sentence. No network. Homepage untouched.

Ticket CORR7 (12 Dec 2026, approved by Shreshth) changed three things checked here, and
tests/test_zz_corr7_kit_rows.py checks them in full: 29 of the 38 rows now carry the
combination sentence (engine.COMBINATION_NOTE); C-396, deferiprone on sickle cell disease,
left the corrections for the narrower box; and clavulanic acid on lower respiratory tract
infection left the narrower box for the corrections (C-429).
"""

import csv
import json
import pathlib

import pytest

from moonlight import engine
from moonlight.engine import (NARROWER_HAND_SETTING, ApprovedMedicine, Tabs, move_to_narrower,
                              narrower_by_hand, narrower_hand_label, source_unlinks, unlink_sources)

import corr5_restore  # noqa: E402  (tests/corr5_restore.py)

pytestmark = pytest.mark.corr5  # CORR5's rows are on for this file; tests/conftest.py sets them aside elsewhere

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORRECTIONS = ROOT / "moonlight" / "corrections.json"
NARROWER = ROOT / "moonlight" / "narrower_hand.json"
UNLINKS = ROOT / "moonlight" / "source_unlinks.json"
LOG = ROOT / "docs" / "reports" / "corr5_list.md"
THE_DAY = "2026-12-12"
NOTE = engine.SECOND_NOTE
SET = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="

# (id, medicine id, disease id, label setid): the 38 rows, in the file's order.
WRONG = (
    ("C-387", "CHEMBL1491", "HP_0003124", "909fad96-a941-443a-a39f-4f93607410fb"),  # amlodipine
    ("C-388", "CHEMBL1491", "MONDO_0021187", "062bf1a0-9a29-4dee-a8cb-f0d051f4c0b1"),
)
FIRST_ID, LAST_ID = 387, 424
ISOPROPYL = "CHEMBL582"
ANKYLOSING = "MONDO_0005306"
PSORIATIC_ARTHRITIS = "MONDO_0011849"
LORATADINE = "CHEMBL998"
PERENNIAL_RHINITIS = "MONDO_0024332"
DESLORATADINE = SET + "2a90b899-7746-43dc-ac8a-e754428eb30c"
CLARITIN_FDA = ("https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?"
                "event=overview.process&ApplNo=019658")
OMEPRAZOLE = "CHEMBL1503"
DUODENAL_ULCER = "MONDO_0005412"
GASTRIC_ULCER = "MONDO_0001126"
IRON_DEXTRAN = "CHEMBL1201544"
ANAEMIA = "EFO_0004272"
# Left out of the narrower list: the label's indication belongs to another ingredient.
NARROWER_LEFT_OUT = (
    ("CHEMBL1353", "MONDO_0001409"),  # sodium bicarbonate: omeprazole and sodium bicarbonate capsules
    ("CHEMBL1200640", ANAEMIA),  # ferrous fumarate: the label gives megaloblastic anaemia to folate
    ("CHEMBL1622", ANAEMIA),  # folic acid: an iron kit, for anaemias that respond to oral iron
)
# (medicine id, disease id, subtype): a few of the 53 new rows, read back exactly.
NEW_NARROWER = (
    ("CHEMBL46", "HP_0002018", "postoperative nausea and/or vomiting"),  # ondansetron
    ("CHEMBL1201572", "MONDO_0011429", "polyarticular juvenile idiopathic arthritis"),  # etanercept
    ("CHEMBL4297723", "MONDO_0005096", "metastatic cutaneous squamous cell carcinoma"),  # cemiplimab
    ("CHEMBL902", "MONDO_0001409", "esophagitis due to GERD"),  # famotidine
    ("CHEMBL1463", "MONDO_0002026", "serious infections caused by susceptible strains of Candida"),
)
HOME_PATHS = ("web/", "moonlight/home_page.py", "moonlight/site_chrome.py")
# Ticket CORR7: what moved after CORR5.
CORR7_GONE = "C-396"  # deferiprone on sickle cell disease: now in the narrower box
CORR7_COMBINATION = {f"C-{n}" for n in (387, 388, 389, 390, 391, 393, 395, 397, 398, 399, 400, 401, 402, 403,
                                        405, 406, 411, 412, 413, 414, 416, 417, 418, 419, 420, 421, 422, 423, 424)}
CORR7_TO_CORRECTIONS = {("CHEMBL777", "MONDO_0024355")}  # clavulanic acid: C-429


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _ours():
    return [row for row in _load(CORRECTIONS)
            if FIRST_ID <= int(row["id"].split("-")[1]) <= LAST_ID]


# ---------------------------------------------------------------- 1. the 38 wrong rows

def test_the_38_rows_are_corrections_with_the_existing_sentence_and_the_label_read():
    ours = _ours()
    assert [row["id"] for row in ours] == [f"C-{n}" for n in range(FIRST_ID, LAST_ID + 1) if f"C-{n}" != CORR7_GONE]
    assert len(ours) == 37  # CORR7 moved C-396 to the narrower box
    for row in ours:
        assert set(row) == {"id", "medicine_id", "disease_id", "date", "note", "label"}
        assert row["date"] == THE_DAY
        assert row["note"] == (engine.COMBINATION_NOTE if row["id"] in CORR7_COMBINATION else NOTE)
        assert row["label"].startswith(SET), row
        assert engine.warning_words(row["disease_id"])[row["medicine_id"]] == row["note"]
    by_id = {row["id"]: row for row in ours}
    for cid, medicine, disease, setid in WRONG:
        assert (by_id[cid]["medicine_id"], by_id[cid]["disease_id"], by_id[cid]["label"]) == (
            medicine, disease, SET + setid)
    pairs = [(row["medicine_id"], row["disease_id"]) for row in _load(CORRECTIONS)]
    assert len(pairs) == len(set(pairs))


def test_ankylosing_spondylitis_stays_c379_and_its_psoriatic_arthritis_partner_moves():
    rows = _load(CORRECTIONS)
    on_as = [row["id"] for row in rows if (row["medicine_id"], row["disease_id"]) == (ISOPROPYL, ANKYLOSING)]
    assert on_as == ["C-379"]
    on_psa = [row for row in _ours() if (row["medicine_id"], row["disease_id"]) == (ISOPROPYL, PSORIATIC_ARTHRITIS)]
    assert len(on_psa) == 1
    assert on_psa[0]["label"] == SET + "608d4f0d-b19f-46d3-749a-7159aa5f933d"  # the Humira kit


def test_loratadine_omeprazole_and_iron_dextran_are_not_corrections():
    pairs = {(row["medicine_id"], row["disease_id"]) for row in _load(CORRECTIONS)}
    for pair in ((LORATADINE, PERENNIAL_RHINITIS), (OMEPRAZOLE, DUODENAL_ULCER),
                 (OMEPRAZOLE, GASTRIC_ULCER), (IRON_DEXTRAN, ANAEMIA)):
        assert pair not in pairs, pair
    # Iron dextran on anaemia was left for READ2. CORR6 placed it (dated 2026-12-12, "documented
    # iron deficiency"); CORR5 adds no row for it either way.
    iron = [row for row in _load(NARROWER) if (row["medicine_id"], row["disease_id"]) == (IRON_DEXTRAN, ANAEMIA)]
    assert len(iron) <= 1
    assert all(row["subtype"] == "documented iron deficiency" for row in iron)


def test_a_wrong_card_goes_in_the_red_box():
    card = ApprovedMedicine(id="CHEMBL1491", name="AMLODIPINE", forms=(("CHEMBL1491", "AMLODIPINE"),),
                            clue=None, listed_sources=())
    assert engine.wrong_approvals_box([card], "HP_0003124") == [card]


# ---------------------------------------------------------------- 2. the loratadine link

def test_the_unlink_list_holds_only_the_loratadine_desloratadine_link():
    assert source_unlinks() == {(LORATADINE, PERENNIAL_RHINITIS): {DESLORATADINE}}
    rows = _load(UNLINKS)
    assert len(rows) == 1 and rows[0]["date"] == THE_DAY and rows[0]["reason"].strip()


def _loratadine(**more):
    return ApprovedMedicine(id=LORATADINE, name="LORATADINE", forms=((LORATADINE, "LORATADINE"),), clue=None,
                            listed_sources=(CLARITIN_FDA, DESLORATADINE),
                            approval_sources=(DESLORATADINE, CLARITIN_FDA), regulator_record=True,
                            regulator_sources=(DESLORATADINE, CLARITIN_FDA), **more)


def test_the_loratadine_card_loses_only_the_desloratadine_link_and_stays_where_it_was():
    other = ApprovedMedicine(id="CHEMBL_A", name="ALPHA", forms=(("CHEMBL_A", "ALPHA"),), clue=None,
                             listed_sources=(DESLORATADINE,), approval_sources=(DESLORATADINE,))
    tabs = Tabs(approved=[other, _loratadine()], being_studied=[], new_clues=[], left_out={})
    assert tabs.approved[1].source_record == DESLORATADINE
    after = unlink_sources(tabs, PERENNIAL_RHINITIS)
    assert [card.id for card in after.approved] == ["CHEMBL_A", LORATADINE]
    card = after.approved[1]
    assert card.source_record == CLARITIN_FDA
    assert DESLORATADINE not in card.sources + card.approval_sources + card.regulator_sources
    assert card.regulator_record is True
    assert after.approved[0] is other  # a card the list does not name is untouched


def test_the_link_stays_on_every_other_page_and_in_the_folded_boxes_it_comes_off():
    tabs = Tabs(approved=[_loratadine()], being_studied=[], new_clues=[], left_out={})
    assert unlink_sources(tabs, "MONDO_0005324") is tabs  # another page: the same object back
    boxed = Tabs(approved=[], being_studied=[], new_clues=[], left_out={},
                 narrower=[_loratadine()], wider_group=[_loratadine()])
    after = unlink_sources(boxed, PERENNIAL_RHINITIS)
    assert after.narrower[0].source_record == CLARITIN_FDA
    assert after.wider_group[0].source_record == CLARITIN_FDA


@pytest.mark.parametrize("bad", [
    {"medicine_id": "CHEMBL_A", "disease_id": "D", "url": "https://a", "date": "2026-12-12"},  # no reason
    {"medicine_id": "CHEMBL_A", "disease_id": "D", "url": "http://a", "date": "2026-12-12", "reason": "x"},
    {"medicine_id": "CHEMBL_A", "disease_id": "D", "url": "https://a", "date": "12 Dec", "reason": "x"},
    {"medicine_id": "CHEMBL_A", "disease_id": "D", "url": "https://a", "date": "2026-12-12", "reason": " "},
])
def test_an_unlink_not_written_the_right_way_is_refused(monkeypatch, bad):
    monkeypatch.setattr(engine, "_read_source_unlinks", lambda: [bad])
    with pytest.raises(ValueError):
        source_unlinks()


def test_the_same_unlink_twice_is_refused(monkeypatch):
    row = _load(UNLINKS)[0]
    monkeypatch.setattr(engine, "_read_source_unlinks", lambda: [row, dict(row)])
    with pytest.raises(ValueError):
        source_unlinks()


# ---------------------------------------------------------------- 3. the narrower rows

def test_the_narrower_list_reads_and_holds_the_new_rows():
    entries = {(entry.medicine_id, entry.disease_id): entry for entry in narrower_by_hand()}
    # NARROW1's 35, CORR6's 13 and CORR5's 53. CORR7 took one out (clavulanic acid) and put one in (deferiprone).
    assert len(entries) == 105  # CORR8b added four narrower rows (unsigned)
    for medicine, disease, subtype in NEW_NARROWER:
        assert entries[(medicine, disease)].subtype == subtype
    for pair in NARROWER_LEFT_OUT:
        assert pair not in entries, pair


def test_every_ticket_row_marked_right_is_on_the_list_or_left_out_by_name():
    second_read = ROOT / "tests" / "fixtures" / "corr5" / "narrower_rows.csv"
    with second_read.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 85
    listed = {(entry.medicine_id, entry.disease_id) for entry in narrower_by_hand()}
    for row in rows:
        pair = (row["medicine_id"], row["disease_id"])
        if pair in CORR7_TO_CORRECTIONS:
            assert pair not in listed, row
            continue
        assert (pair in listed) != (pair in NARROWER_LEFT_OUT), row


def test_switch_on_a_new_row_moves_into_the_narrower_box(monkeypatch):
    monkeypatch.setenv(NARROWER_HAND_SETTING, "1")
    card = ApprovedMedicine(id="CHEMBL46", name="ONDANSETRON", forms=(("CHEMBL46", "ONDANSETRON"),),
                            clue=None, listed_sources=())
    tabs = Tabs(approved=[card], being_studied=[], new_clues=[], left_out={})
    moved = move_to_narrower(tabs, "HP_0002018")
    assert moved.approved == []
    assert [one.label for one in moved.narrower] == [
        narrower_hand_label("postoperative nausea and/or vomiting")]


def test_switch_off_the_new_rows_change_nothing(monkeypatch):
    monkeypatch.delenv(NARROWER_HAND_SETTING, raising=False)
    card = ApprovedMedicine(id="CHEMBL46", name="ONDANSETRON", forms=(("CHEMBL46", "ONDANSETRON"),),
                            clue=None, listed_sources=())
    tabs = Tabs(approved=[card], being_studied=[], new_clues=[], left_out={})
    assert move_to_narrower(tabs, "HP_0002018") is tabs


# ---------------------------------------------------------------- the log and the homepage

def test_the_log_names_every_row():
    log = LOG.read_text(encoding="utf-8")
    for row in _ours():
        assert row["id"] in log
    assert "CHEMBL998" in log and "2a90b899-7746-43dc-ac8a-e754428eb30c" in log
    for medicine, disease in NARROWER_LEFT_OUT:
        assert medicine in log


def test_the_homepage_is_untouched():
    text = (ROOT / "moonlight" / "home_page.py").read_text(encoding="utf-8")
    assert text.startswith('"""Ticket HP-4.')
    assert 'SETTING = "HOME_V2_ENABLED"' in text
    assert (
        'H1 = "An open-source explorer of diseases, medicines and proteins, built from public '
        'research data."'
        in text
    )


def test_older_tests_see_the_lists_without_corr5s_rows():
    """tests/conftest.py sets aside CORR5's rows for unmarked tests: menthol on asthma (a pinned proof page) is
    among them. Deferiprone on sickle cell disease (a saved page) was C-396; CORR7 took it off the list."""
    rows = json.loads((ROOT / "moonlight" / "corrections.json").read_text(encoding="utf-8"))
    kept = corr5_restore.without_corr5(rows)
    # CORR7 also sets aside its four new rows, C-426 to C-429: 37 + 4.
    assert len(rows) - len(kept) == 41
    assert {row["id"] for row in rows} - {row["id"] for row in kept} == \
        (corr5_restore.CORR5_IDS - {CORR7_GONE}) | corr5_restore.CORR7_IDS
    gone = {(row["medicine_id"], row["disease_id"]) for row in rows if row["id"] in corr5_restore.CORR5_IDS}
    assert ("CHEMBL256087", "MONDO_0004979") in gone
    assert ("CHEMBL70927", "MONDO_0011382") not in {(row["medicine_id"], row["disease_id"]) for row in rows}
    assert ("CHEMBL256087", "MONDO_0004979") in engine.corrections()  # this file is marked corr5
