"""Ticket CHEM1. Proof that the chemical-codes block is the only change to the saved medicine-page words.

tests/ds1/words_before.json holds the visible words of four medicine pages (DS1's test 12). CHEM1 re-pinned
it. The old pins are kept, byte for byte as main had them, in tests/ds1/words_before_pre_chem1.json. Here:

  - the antibody page is the same words as before (a large biologic shows nothing);
  - on each of the three pages with a drawing, the new words are the old words with ONE run of words put in:
    "Chemical codes SMILES <the SMILES> InChIKey <the key> From ChEMBL data (CC BY-SA 3.0)", whose codes are
    the ones in the data files for that page's medicine; take that run out and the old words are back exactly.

Saved files only. No network.
"""

import json
import pathlib

from moonlight import chem_block

HERE = pathlib.Path(__file__).resolve().parent
OLD = json.loads((HERE / "ds1" / "words_before_pre_chem1.json").read_text(encoding="utf-8"))
NEW = json.loads((HERE / "ds1" / "words_before.json").read_text(encoding="utf-8"))
# DS1's four pages: the medicine each draws (tests/test_ds1_medicine_design.py _pages()).
MEDICINE = {"small112": "CHEMBL3301610", "long": "CHEMBL3301610", "small140": "CHEMBL192"}


def block_words(chembl_id):
    smiles, key = chem_block.codes(chembl_id)
    words = chem_block.WORDS
    return " ".join((words["title"]["text"], words["smiles"]["text"], smiles, words["inchikey"]["text"], key,
                     words["credit"]["text"]))


def test_the_same_four_pages_are_pinned_before_and_after():
    assert sorted(OLD) == sorted(NEW) == ["long", "protein", "small112", "small140"]


def test_the_antibody_page_is_word_for_word_what_it_was():
    assert NEW["protein"] == OLD["protein"]


def test_each_page_with_a_drawing_gained_exactly_the_block_and_nothing_else():
    for name, chembl_id in MEDICINE.items():
        block = block_words(chembl_id)
        assert NEW[name].count(block) == 1, name
        assert NEW[name].replace(" " + block, "", 1) == OLD[name], name
        assert len(NEW[name]) == len(OLD[name]) + 1 + len(block), name


def test_the_old_pins_are_main_s_own_bytes():
    """words_before_pre_chem1.json is main's words_before.json (36ab811) unchanged: its first line and size."""
    text = (HERE / "ds1" / "words_before_pre_chem1.json").read_text(encoding="utf-8")
    assert text.startswith('{\n "long": "Moonlight Guide') and text.endswith("\n}\n")
    assert json.dumps(OLD, indent=1, ensure_ascii=False) + "\n" == text
