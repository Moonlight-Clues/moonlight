"""Ticket CORR6 (MAIN 13, 12 Dec 2026). READ2's 36 verdicts, with MAIN 13's changes.

Approval rows (22):
- 14 go to the box "Approved for a narrower disease" (narrower_hand.json). Six of them, the
  bare "Atrophy" rows of the estrogens, were already there from NARROW1, so 8 are new here:
  acetylcysteine, clomiphene, dopamine ("cardiac decompensation"), doxepin, fluoxetine
  ("with olanzapine"), terbutaline, ospemifene and baclofen ("spasticity from spinal cord
  injury or disease").
- 5 go to the same box and open a new label (source_overrides.json as well): iron dextran
  (INFeD), diphenhydramine on dizziness, nausea and vomiting, and ramipril.
- 2 stay approved and open a new link: aspirin on myalgia, loratadine on perennial allergic
  rhinitis (the UK leaflet; a card shows one Source link, so the US label is in the log).
- 1 becomes "This looks like a mistake": intrinsic factor on anaemia (C-425; CORR5 holds
  C-387 to C-424).

Trial cards (14): 6 go on trialgap_allow.json in CORR6, 8 stay off it then. REMAP1 remaps two samarium trials onto the allow list.

Like moving library books: some go to a smaller shelf, some get a new label on the spine,
one goes back to the returns desk. No network. The file sorts among zz.
"""

import json
import pathlib
import re

import pytest

from moonlight import engine
from moonlight.engine import (NARROWER_HAND_SETTING, ApprovedMedicine, Tabs, move_to_narrower,
                              narrower_hand_label)

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOON = ROOT / "moonlight"
LOG = ROOT / "docs" / "reports" / "corr6_list.md"
SET = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
INFED = SET + "94b01b1e-794b-4bea-8e24-2e54683fc023"
DIPHENHYDRAMINE_INJ = SET + "6d1aa0e2-036d-4382-a458-fc0300dba7cb"
RAMIPRIL = SET + "3806abdc-6aec-4252-bd79-e2c115b849aa"
ASPIRIN = SET + "26942d32-d6e6-464d-8fc4-ffd9806d3e62"
LORATADINE_UK = "https://medicines.org.uk/emc/product/8911/xpil/print"
LORATADINE_US = SET + "53fbf8c1-cbfb-4440-94d2-9662f2cc9ca2"
HOME_PATHS = ("web/", "moonlight/home_page.py", "moonlight/site_chrome.py")

# (medicine id, disease id): the subtype the box shows.
NEW_NARROWER = {
    ("CHEMBL600", "MONDO_0021178"): "hepatic injury which may occur following the ingestion of a "
                                    "potentially hepatotoxic quantity of acetaminophen",  # acetylcysteine / injury
    ("CHEMBL2355051", "MONDO_0008487"): "ovulatory dysfunction in women desiring pregnancy",  # clomiphene / PCOS
    ("CHEMBL59", "MONDO_0005009"): "cardiac decompensation",  # dopamine / congestive heart failure
    ("CHEMBL1628227", "MONDO_0004985"): "depression and/or anxiety in manic-depressive disorders",  # doxepin
    ("CHEMBL41", "MONDO_0004985"): "acute depressive episodes in bipolar I disorder, with olanzapine",
    ("CHEMBL1760", "MONDO_0003781"): "reversible bronchospasm associated with bronchitis",  # terbutaline
    ("CHEMBL2105395", "EFO_1000096"): "dyspareunia or vaginal dryness, symptoms of vulvar and vaginal atrophy, "
                                      "due to menopause",  # ospemifene: Shreshth's words; the label names both
    ("CHEMBL701", "MONDO_0002545"): "spasticity from spinal cord injury or disease",  # baclofen
    ("CHEMBL1201544", "EFO_0004272"): "documented iron deficiency",  # iron dextran / anaemia
    ("CHEMBL657", "EFO_0009847"): "motion sickness",  # diphenhydramine / dizziness
    ("CHEMBL657", "HP_0002018"): "motion sickness",  # diphenhydramine / nausea
    ("CHEMBL657", "HP_0002013"): "motion sickness",  # diphenhydramine / vomiting
    ("CHEMBL1168", "MONDO_0005010"): "risk of developing a major cardiovascular event because of a history "
                                     "of coronary artery disease",  # ramipril
}
# Already in the narrower box from NARROW1 (re-read live 12 Dec): not written again.
ATROPHY_ALREADY = ("CHEMBL135", "CHEMBL1201649", "CHEMBL1201466", "CHEMBL1201468", "CHEMBL494753",
                   "CHEMBL1201467")
ATROPHY = "EFO_1000096"
NEW_LINKS = {
    ("CHEMBL1201544", "EFO_0004272"): INFED,
    ("CHEMBL657", "EFO_0009847"): DIPHENHYDRAMINE_INJ,
    ("CHEMBL657", "HP_0002018"): DIPHENHYDRAMINE_INJ,
    ("CHEMBL657", "HP_0002013"): DIPHENHYDRAMINE_INJ,
    ("CHEMBL1168", "MONDO_0005010"): RAMIPRIL,
    ("CHEMBL25", "HP_0003326"): ASPIRIN,  # stays approved
    ("CHEMBL998", "MONDO_0024332"): LORATADINE_UK,  # stays approved
}
STAYS_APPROVED = (("CHEMBL25", "HP_0003326"), ("CHEMBL998", "MONDO_0024332"))
MISTAKE = ("CHEMBL1201645", "EFO_0004272")  # intrinsic factor / anaemia
TRIALS_ON = (("MONDO_0016743", "CHEMBL2110580"), ("MONDO_0008383", "CHEMBL1852164"),
             ("MONDO_0005468", "CHEMBL4301787"), ("MONDO_0005277", "CHEMBL6068765"),
             ("MONDO_0018905", "CHEMBL5095034"), ("HP_0006775", "CHEMBL4650261"),
             # Ticket REMAP1 (MAIN 13, 13 Dec 2026): samarium lexidronam after remap from plain samarium.
             ("MONDO_0007254", "CHEMBL2110561"), ("MONDO_0009807", "CHEMBL2110561"))
TRIALS_OFF = (("MONDO_0018177", "CHEMBL2103792"),  # agatolimod
              ("MONDO_0004169", "CHEMBL286494"),  # hypericin
              ("MONDO_0008094", "CHEMBL2111186"),  # talaporfin
              ("MONDO_0002009", "CHEMBL4802293"),  # tebitorexant
              ("MONDO_0000448", "CHEMBL6000618"),  # crelosidenib
              ("MONDO_0005083", "CHEMBL5316168"))  # lomecitinib


def _json(name):
    return json.loads((MOON / name).read_text(encoding="utf-8"))


def _card(card_id, old_link):
    return ApprovedMedicine(id=card_id, name=card_id, forms=((card_id, card_id),), clue=None,
                            listed_sources=(old_link,), approval_sources=(old_link,),
                            regulator_record=True, regulator_sources=(old_link,))


# ---------------------------------------------------------------- the lists

def test_the_thirteen_new_narrower_rows_are_on_the_list_once_with_their_box_words():
    rows = [row for row in _json("narrower_hand.json")
            if (row["medicine_id"], row["disease_id"]) in NEW_NARROWER]
    assert len(rows) == 13
    for row in rows:
        assert row["subtype"] == NEW_NARROWER[(row["medicine_id"], row["disease_id"])]
        assert row["date"] == "2026-12-12"
        assert (row["signed_by"], row["signed_on"]) == ("Shreshth", "2026-12-12")  # MAIN 13, 12 Dec 2026
        assert 1 <= len(row["quote"].split()) <= 15
        new = NEW_LINKS.get((row["medicine_id"], row["disease_id"]))
        if new:
            assert row["source"] == new


def test_only_this_tickets_rows_carry_a_signature():
    # Ticket CORR7 (12 Dec 2026) signs CORR5's rows and adds deferiprone, all with signed_on 2026-12-12;
    # tests/test_zz_corr7_kit_rows.py checks those. Every row signed here is still signed.
    signed = {(row["medicine_id"], row["disease_id"]) for row in _json("narrower_hand.json") if "signed_by" in row}
    assert set(NEW_NARROWER) <= signed


def test_a_signature_comes_whole(tmp_path, monkeypatch):
    row = {"medicine_id": "CHEMBL1", "disease_id": "MONDO_1", "subtype": "a form", "source": SET + "x",
           "date": "2026-12-12", "quote": "a form"}
    for extra, ok in (({}, True), ({"signed_by": "Shreshth", "signed_on": "2026-12-12"}, True),
                      ({"signed_by": "Shreshth"}, False), ({"signed_on": "2026-12-12"}, False),
                      ({"signed_by": "Shreshth", "signed_on": "12 Dec"}, False)):
        monkeypatch.setattr(engine, "_read_narrower_hand", lambda extra=extra: [{**row, **extra}])
        if ok:
            assert len(engine.narrower_by_hand()) == 1
        else:
            with pytest.raises(ValueError):
                engine.narrower_by_hand()


def test_main13_box_words():
    assert NEW_NARROWER[("CHEMBL59", "MONDO_0005009")] == "cardiac decompensation"
    assert "with olanzapine" in NEW_NARROWER[("CHEMBL41", "MONDO_0004985")]
    assert NEW_NARROWER[("CHEMBL1628227", "MONDO_0004985")] == "depression and/or anxiety in manic-depressive disorders"
    assert NEW_NARROWER[("CHEMBL701", "MONDO_0002545")] == "spasticity from spinal cord injury or disease"


def test_the_six_atrophy_rows_from_narrow1_are_not_written_twice():
    rows = _json("narrower_hand.json")
    for medicine_id in ATROPHY_ALREADY:
        mine = [row for row in rows if (row["medicine_id"], row["disease_id"]) == (medicine_id, ATROPHY)]
        assert len(mine) == 1 and mine[0]["date"] == "2026-12-11"


def test_seven_cards_open_their_new_link():
    links = engine.source_overrides()
    for pair, link in NEW_LINKS.items():
        assert links[pair] == link
    rows = [row for row in _json("source_overrides.json") if row["evidence_file"] == "corr6_list.md"]
    assert {(row["medicine_id"], row["disease_id"]) for row in rows} == set(NEW_LINKS)


def test_intrinsic_factor_on_anaemia_is_a_mistake_c425():
    rows = [row for row in _json("corrections.json") if (row["medicine_id"], row["disease_id"]) == MISTAKE]
    assert len(rows) == 1
    assert rows[0]["id"] == "C-425"
    assert rows[0]["note"].startswith("This looks like a mistake in the database.")
    assert rows[0]["label"] == SET + "5e273c62-e582-4a40-90aa-c7c723cbcdf1"
    assert MISTAKE not in {(row["medicine_id"], row["disease_id"]) for row in _json("narrower_hand.json")}


def test_eight_trial_cards_are_on_the_allow_list_and_six_stay_off():
    engine.forget_trialgap_allow()
    allowed = engine.trialgap_allowed()
    for pair in TRIALS_ON:
        assert pair in allowed
    for pair in TRIALS_OFF:
        assert pair not in allowed
    agatolimod = [line for line in LOG.read_text(encoding="utf-8").splitlines() if "Agatolimod" in line]
    assert agatolimod and all("the record names only CpG-ODN" in line for line in agatolimod)
    assert not any("CpG-28" in line for line in agatolimod)


# ---------------------------------------------------------------- the cards

@pytest.mark.parametrize("pair", sorted(NEW_NARROWER))
def test_switch_on_each_card_moves_to_the_narrower_box_with_its_words(monkeypatch, pair):
    monkeypatch.setenv(NARROWER_HAND_SETTING, "1")
    medicine_id, disease_id = pair
    old = SET + "00000000-0000-4000-8000-0000000c0600"
    tabs = Tabs(approved=[_card(medicine_id, old), _card("CHEMBL_NEIGHBOUR", old)], being_studied=[],
                new_clues=[], left_out={}, narrower=[])
    moved = move_to_narrower(tabs, disease_id)
    assert [card.id for card in moved.approved] == ["CHEMBL_NEIGHBOUR"]
    card, = moved.narrower
    assert card.label == narrower_hand_label(NEW_NARROWER[pair])
    after, = engine.override_sources([card], disease_id)
    assert after.source_record == NEW_LINKS.get(pair, old)


def test_switch_off_nothing_moves(monkeypatch):
    monkeypatch.delenv(NARROWER_HAND_SETTING, raising=False)
    tabs = Tabs(approved=[_card("CHEMBL41", ASPIRIN)], being_studied=[], new_clues=[], left_out={}, narrower=[])
    assert move_to_narrower(tabs, "MONDO_0004985") is tabs


@pytest.mark.parametrize("pair", STAYS_APPROVED)
def test_aspirin_and_loratadine_stay_approved_with_their_new_link(monkeypatch, pair):
    monkeypatch.setenv(NARROWER_HAND_SETTING, "1")
    medicine_id, disease_id = pair
    old = SET + "4ca79a79-b977-40e5-87d6-fd7d7a1240a9"
    tabs = Tabs(approved=[_card(medicine_id, old)], being_studied=[], new_clues=[], left_out={}, narrower=[])
    moved = move_to_narrower(tabs, disease_id)
    assert [card.id for card in moved.approved] == [medicine_id] and moved.narrower == []
    after, = engine.override_sources(moved.approved, disease_id)
    assert after.source_record == NEW_LINKS[pair]


# ---------------------------------------------------------------- the log and the home page

def test_the_log_lists_all_36_rows_and_both_loratadine_links():
    text = LOG.read_text(encoding="utf-8")
    rows = re.findall(r"^\| \d+ \|.*\|$", text, flags=re.M)
    assert len(rows) == 36
    assert LORATADINE_UK in text and LORATADINE_US in text
    assert text.index(LORATADINE_UK) < text.index(LORATADINE_US)
    assert "C-425" in text


def test_the_home_page_is_untouched():
    text = (ROOT / "moonlight" / "home_page.py").read_text(encoding="utf-8")
    assert text.startswith('"""Ticket HP-4.')
    assert 'SETTING = "HOME_V2_ENABLED"' in text
    assert (
        'H1 = "An open-source explorer of diseases, medicines and proteins, built from public '
        'research data."'
        in text
    )
