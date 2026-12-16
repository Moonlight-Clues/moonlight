"""Ticket CHEM1. SMILES and InChIKey under the molecule drawing, in their own labelled block.

No network. The codes are the ones in moonlight/medicine_facts.json (the SMILES the drawing is checked
against) and moonlight/medicine_inchikeys.json (the inchiKey of the same Open Targets row, made by
scripts/build_inchikeys.py). Every label word is UNSIGNED: it waits for Kashish's signature.
"""

import html as html_lib
import importlib.util
import json
import pathlib
import re
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import test_medicine_pages_med3 as med3  # noqa: E402  (its row builder and helpers)

from moonlight import chem_block, drawings, medicine_page  # noqa: E402

pytestmark = med3.pytestmark
FACTS = json.loads((ROOT / "moonlight" / "medicine_facts.json").read_text(encoding="utf-8"))
KEYS = json.loads((ROOT / "moonlight" / "medicine_inchikeys.json").read_text(encoding="utf-8"))
WORDS = json.loads((ROOT / "moonlight" / "chem_words.json").read_text(encoding="utf-8"))
ASPIRIN, ASPIRIN_SMILES, ASPIRIN_KEY = "CHEMBL25", "CC(=O)Oc1ccccc1C(=O)O", "BSYNRYMUTXBXSQ-UHFFFAOYSA-N"
DONANEMAB = "CHEMBL4297245"
CREDIT = "From ChEMBL data (CC BY-SA 3.0)"
SKIPPED = json.loads((drawings.DIR / "skipped.json").read_text(encoding="utf-8"))


def _row(chembl_id, name, kind="Small molecule", has_smiles=True):
    row = med3._row(approved=[med3._entry("MONDO_1", "a1", "approved disease 1")], drug_type=kind, has_smiles=has_smiles)
    row["id"], row["name"], row["slug"] = chembl_id, name, name.lower()
    return row


def _page(chembl_id, name, **more):
    return medicine_page.render(_row(chembl_id, name, **more), med3.RECORD)


def _text(fragment):
    return html_lib.unescape(re.sub(r"<[^>]+>", " ", fragment))


def _block(page):
    # R2-MEDICINE: the codes are a closed fold, "Chemical codes", under Proteins it acts on.
    found = re.search(r'(?s)<details class="wider-box" id="chem-fold">.*?</details>', page)
    return found.group(0) if found else ""


# ------------------------------------------------------------------ the words (all UNSIGNED)

def test_every_word_is_numbered_after_dr3s_m41_and_unsigned():
    words = WORDS["words"]
    assert [w["n"] for w in words] == [f"M{42 + k}" for k in range(len(words))]
    assert all(w["signed"] is False for w in words)
    assert {w["key"] for w in words} == {"title", "smiles", "inchikey", "credit"}


def test_the_credit_is_exactly_the_one_asked_for():
    credit = [w for w in WORDS["words"] if w["key"] == "credit"][0]
    assert credit["text"] == CREDIT == chem_block.WORDS["credit"]["text"]


def test_the_source_file_says_the_words_are_unsigned():
    assert "UNSIGNED" in chem_block.__doc__ and "UNSIGNED" in WORDS["note"]


# ------------------------------------------------------------------ the data

def test_aspirin_s_two_codes():
    assert chem_block.codes(ASPIRIN) == (ASPIRIN_SMILES, ASPIRIN_KEY)


def test_the_key_file_is_from_the_same_release_and_covers_exactly_the_smiles_in_the_facts():
    assert KEYS["release"] == FACTS["release"] == "26.12"
    with_smiles = {i for i, e in FACTS["medicines"].items() if e.get("smiles")}
    assert set(KEYS["keys"]) == with_smiles and len(with_smiles) == 5714
    assert all(re.fullmatch(r"[A-Z]{14}-[A-Z]{10}-[A-Z]", k) for k in KEYS["keys"].values())


def test_every_drawing_a_page_can_show_has_both_codes_and_the_smiles_is_the_one_the_drawing_was_checked_against():
    """A page can show a drawing only for a medicine in the facts file. 26.12 dropped some medicines (their old
    DR1 drawing files are still in moonlight/drawings, never reached by any page): they are not asked for codes."""
    files = sorted(drawings.DIR.glob("CHEMBL*.svg"))
    assert len(files) > 5000
    reachable = [p for p in files if p.stem in FACTS["medicines"]]
    unreachable = [p for p in files if p.stem not in FACTS["medicines"]]
    assert len(reachable) > 4500
    for path in reachable:
        smiles, key = chem_block.codes(path.stem)
        assert smiles == FACTS["medicines"][path.stem]["smiles"] and key == KEYS["keys"][path.stem], path.stem
    # an orphaned drawing has no codes at all, so a block could never be drawn for it
    assert all(chem_block.codes(p.stem) is None for p in unreachable)


def test_a_large_biologic_has_no_codes():
    assert FACTS["medicines"][DONANEMAB]["drugType"] == "Antibody" if DONANEMAB in FACTS["medicines"] else True
    assert chem_block.codes(DONANEMAB) is None and chem_block.codes("not an id") is None


# ------------------------------------------------------------------ the block

def test_the_block_for_aspirin():
    block = _block(_page(ASPIRIN, "Aspirin"))
    assert block
    assert "UNSIGNED" not in block  # a marker for us, never shown to a reader
    words = {w["key"]: w["text"] for w in WORDS["words"]}
    text = " ".join(_text(block).split())
    for key in ("title", "smiles", "inchikey", "credit"):
        assert words[key] in text
    assert f"<code>{ASPIRIN_SMILES}</code>" in block and f"<code>{ASPIRIN_KEY}</code>" in block
    assert text.endswith(CREDIT)


def test_the_block_sits_below_the_tabs_under_proteins_it_acts_on_as_a_closed_fold():
    # R2-MEDICINE moved it: it was under the drawing and the head, above the tabs.
    page = _page(ASPIRIN, "Aspirin")
    assert page.count('id="chem"') == 1
    figure, head_end, tabs, proteins, block, how = (
        page.index('<figure class="mol"'), page.index("</figure>"), page.index('id="tabs"'), page.index('id="proteins"'),
        page.index('id="chem"'), page.index('id="how-we-know"'))
    assert figure < head_end < tabs < proteins < block < how
    assert " open" not in re.search(r'<details class="wider-box" id="chem-fold"[^>]*>', page).group(0)
    assert page.index('<div class="med-head" id="medicine-head">') < figure
    # not inside the drawing's own spot (DR2's spot is unchanged), and not inside the head
    assert 'id="chem"' not in med3.element(page, "drawing")
    head = re.search(r'(?s)<div class="med-head" id="medicine-head">.*?</div></div>', page).group(0)
    assert 'id="chem"' not in head and 'class="chem"' not in head


def test_codes_are_escaped_and_wrap_instead_of_running_off_the_page(monkeypatch):
    monkeypatch.setattr(chem_block, "codes", lambda chembl_id: ("C<b>&\"'", "AAAAAAAAAAAAAA-BBBBBBBBBB-C"))
    block = chem_block.block_html(ASPIRIN)
    assert "<code>C&lt;b&gt;&amp;&quot;&#x27;</code>" in block
    assert "<b>" not in block
    assert "overflow-wrap:anywhere" in chem_block.CSS


def test_a_large_biologic_page_shows_nothing():
    page = _page(DONANEMAB, "Donanemab", kind="Antibody", has_smiles=False)
    assert 'id="chem"' not in page and CREDIT not in page and "SMILES" not in page and "InChIKey" not in page


@pytest.mark.parametrize("kind", ["Antibody", "Protein", "Enzyme", "Antibody drug conjugate"])
def test_every_protein_kind_shows_nothing_even_if_it_had_a_smiles(kind):
    page = _page(ASPIRIN, "Aspirin", kind=kind)
    assert 'id="chem"' not in page and CREDIT not in page


def test_a_molecule_with_no_drawing_shows_nothing_there_is_no_drawing_to_put_it_under():
    assert SKIPPED, "DR1 skips some molecules"
    skipped = sorted(SKIPPED)[0]
    page = _page(skipped, "Skipped")
    assert drawings.drawing_html(skipped, "Skipped") == "" and 'id="chem"' not in page


def test_a_medicine_with_no_smiles_shows_nothing():
    assert 'id="chem"' not in _page(ASPIRIN, "Aspirin", has_smiles=False)


def test_the_block_changes_nothing_else_on_the_page(monkeypatch):
    """The page with the block taken out is the page without it: its style is the one other piece (tested below)."""
    page = _page(ASPIRIN, "Aspirin")
    monkeypatch.setattr(chem_block, "codes", lambda chembl_id: None)  # R2-MEDICINE: the fold reads the codes
    plain = _page(ASPIRIN, "Aspirin")
    block = _block(page)
    assert block and page.replace(block, "", 1) == plain


def test_the_safety_line_and_the_credit_of_the_drawing_are_still_there():
    page = _page(ASPIRIN, "Aspirin")
    assert med3.SAFETY in _text(page).replace("\n", " ") or med3.SAFETY.split(".")[0] in _text(page)
    assert drawings.WORDS["credit"]["text"] in page and page.count(CREDIT) == 1


def test_the_page_carries_the_style_once():
    page = _page(ASPIRIN, "Aspirin")
    assert page.count(chem_block.CSS) == 1


# ------------------------------------------------------------------ the build script

def _script():
    spec = importlib.util.spec_from_file_location("build_inchikeys", ROOT / "scripts" / "build_inchikeys.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_build_takes_the_key_from_the_row_whose_smiles_is_the_facts_smiles(tmp_path):
    script = _script()
    facts = tmp_path / "facts.json"
    facts.write_text(json.dumps({"release": "26.09", "medicines": {
        "CHEMBL1": {"drugType": "Small molecule", "smiles": "CC(=O)O"},
        "CHEMBL3": {"drugType": "Antibody"}}}), encoding="utf-8")
    table = {"CHEMBL1": ("CC(=O)O", "QTBSBXVTEAMEQO-UHFFFAOYSA-N"), "CHEMBL3": (None, None)}
    out = tmp_path / "keys.json"
    keys = script.build(tmp_path, facts, out, read=lambda work: table)
    assert keys == {"CHEMBL1": "QTBSBXVTEAMEQO-UHFFFAOYSA-N"}
    assert json.loads(out.read_text(encoding="utf-8"))["keys"] == keys


@pytest.mark.parametrize("row,why", [
    (("CC(=O)OC", "QTBSBXVTEAMEQO-UHFFFAOYSA-N"), "not the facts file's SMILES"),
    (("CC(=O)O", None), "missing or malformed"),
    (("CC(=O)O", "short"), "missing or malformed"),
    (None, "no row"),
])
def test_the_build_stops_rather_than_guess(tmp_path, row, why):
    script = _script()
    facts = tmp_path / "facts.json"
    facts.write_text(json.dumps({"release": "26.09", "medicines": {
        "CHEMBL1": {"drugType": "Small molecule", "smiles": "CC(=O)O"}}}), encoding="utf-8")
    out = tmp_path / "keys.json"
    with pytest.raises(script.BuildError, match=why):
        script.build(tmp_path, facts, out, read=lambda work: {} if row is None else {"CHEMBL1": row})
    assert not out.exists()


# ------------------------------------------------------------------ nothing but medicine pages carries it

def test_the_style_is_not_in_the_shared_medicine_css_so_protein_and_guide_pages_do_not_get_it():
    """protein_page.py and guide_page.py reuse medicine_page.MED_CSS. The block exists only on medicine pages,
    so its style must not travel with MED_CSS (CI found a protein page's bytes changed by it)."""
    from moonlight import guide_page, protein_page
    assert chem_block.CSS not in medicine_page.MED_CSS and ".chem{" not in medicine_page.MED_CSS
    assert ".chem{" not in protein_page.PROTEIN_CSS
    assert ".chem{" not in getattr(guide_page, "GP_CSS", "")
    assert chem_block.CSS in medicine_page._head("t", None, None, "index")
