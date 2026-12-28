"""Ticket SCI3a (MAIN 18, 28 Dec 2026). The protein page's fourth tab and the science sheet.

EXAMPLE: ERBB2's page, with SCIENTIST_VIEW_ENABLED on, has a fourth tab "For scientists" after New clues,
with the gold Moonlight dot. The old closed box under About is gone. The shape sits beside the name.
The sheet has Identity, Structure, Genetics and In the body. TP53 has no science row, so no tab.
?box=science opens the science tab. No network.
"""

import html
import json
import pathlib
import re

import pytest

import test_r2protein_protein_page as r2
from moonlight import protein_page, protein_science, science_box

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORDS = ROOT / "moonlight" / "words.json"

NEW_WORDS = {
    "science_box.SHEET_IDENTITY": "Identity",
    "science_box.SHEET_STRUCTURE": "Structure",
    "science_box.SHEET_GENETICS": "Genetics",
    "science_box.SHEET_BODY": "In the body",
    "science_box.SHARPNESS": "Sharpness (resolution)",
    "science_box.AMINO_ACIDS_HEAD": "Amino acids",
    "science_box.ACTIVE_STEP": "Chemical step (active site)",
    "science_box.LOF_HEAD": "Changes that switch this gene off (loss of function)",
    "science_box.LOF_COUNTS": "{n} seen, about {m} expected",
    "science_box.VALIDITY_HEAD": "Evidence that it causes a disease (gene-disease validity)",
    "science_box.TISSUE_HEAD": "Tissues with the most RNA (expression)",
    "science_box.MORE": "More",
    "science_box.ALL_N": "All {n}",
    "science_box.SHOW_ALL_N": "Show all {n}",
    "science_box.SOURCES_LINE": "Sources: {sources}. Licences and dates are in the Guide.",
}


@pytest.fixture
def science_on(monkeypatch):
    monkeypatch.setenv(protein_science.SETTING, "1")


def _text(fragment):
    return r2._text(fragment)


def test_the_new_words_are_in_the_code_and_in_words_json():
    rows = {r["key"]: r for r in json.loads(WORDS.read_text(encoding="utf-8"))}
    for key, text in NEW_WORDS.items():
        assert getattr(science_box, key.split(".", 1)[1]) == text
        assert rows[key]["text"] == text
        assert rows[key]["signed_by"] in ("Shreshth", "Kashish")


def test_erbb2_has_the_fourth_tab_and_no_closed_box(science_on):
    page = r2.erbb2_page()
    tiles = r2._element(page, "tabs")
    assert 'id="tab-science"' in tiles
    assert tiles.index('id="tab-clues"') < tiles.index('id="tab-science"')
    science = re.search(r'<a class="([^"]*)" id="tab-science"[^>]*>(.*?)</a>', tiles, re.S)
    assert science and "sci-tab" in science.group(1)
    assert "sci-dot" in science.group(2) and "For scientists" in science.group(2)
    assert '<details class="sci" id="for-scientists">' not in page
    assert 'id="about"' not in page
    sheet = r2._element(page, "science")
    assert 'id="for-scientists"' in sheet
    for label in ("Identity", "Structure", "Genetics", "In the body"):
        assert label in sheet


def test_htt_and_the_switch_off_keep_todays_page(monkeypatch):
    monkeypatch.delenv(protein_science.SETTING, raising=False)
    off = r2.erbb2_page()
    assert 'id="tab-science"' not in off and 'id="about"' in off
    monkeypatch.setenv(protein_science.SETTING, "1")
    htt = r2.htt_page()
    assert protein_science.row_for_slug("htt") is None
    assert 'id="tab-science"' not in htt and 'id="about"' in htt


def test_the_shape_and_uniprot_sentence_move_into_the_header(science_on, monkeypatch):
    monkeypatch.setattr(protein_page, "shape_figure",
                        lambda row, gold=False: '<figure class="ps"><figcaption><span class="ps-cap">'
                        "A computer prediction of the shape of ERBB2, from the AlphaFold database. "
                        "It was not measured in a lab.</span></figcaption></figure>"
                        '<div class="s3d" id="shape-3d"><button id="shape-3d-open">View in 3D</button></div>')
    page = r2.erbb2_page()
    assert page.index('id="protein-title"') < page.index('class="ps"') < page.index('id="tabs"')
    assert page.count('class="ps"') == 1
    assert 'id="uniprot-id"' not in page
    assert 'id="protein-lede"' not in page
    assert "In UniProt's words:" in page
    assert page.index('id="full-name"') < page.index('id="uniprot"') < page.index('id="tabs"')
    assert "A computer prediction of the shape of ERBB2, from the AlphaFold database. It was not measured in a lab." in page


def test_the_erbb2_sheet_matches_the_design_facts(science_on, monkeypatch):
    monkeypatch.setenv("HPA_TISSUE_ENABLED", "1")
    monkeypatch.setenv("PROTEIN_PAGES_ENABLED", "1")
    page = r2.erbb2_page()
    sheet = _text(r2._element(page, "science"))
    assert "1,255 amino acids" in sheet and "137,910 daltons" in sheet
    assert "P04626" in sheet and "ENSG00000141736" in sheet and "HGNC:3430" in sheet
    assert "AlphaFold" not in sheet
    assert "Structures measured in a lab" in sheet and "All 63" in sheet
    assert "Sharpness (resolution)" in sheet and "Amino acids" in sheet
    assert "1MFG" in sheet and "1.25" in sheet and "1247-1255" in sheet.replace("–", "-")
    assert "8VB5" in sheet and "8JYR" in sheet
    assert "8U8X" not in sheet and "8JYQ" not in sheet  # only the three sharpest
    assert "Chain " not in sheet
    assert "Binding sites" in sheet and "Show on the shape" in sheet
    assert "ATP" in sheet and "726" in sheet and "753" in sheet
    assert "Chemical step (active site)" in sheet and "845" in sheet
    assert "Changes that switch this gene off (loss of function)" in sheet
    assert "61 seen, about 149 expected" in sheet
    assert science_box.COUNTS_SMALL in sheet
    assert "Fewer than expected." not in sheet
    assert "Most people counted carry one switched-off copy" not in sheet
    assert "Tissues with the most RNA (expression)" in sheet
    assert "skin, esophagus, parathyroid gland, colon, small intestine" in sheet
    assert sheet.count("Medium") == 1
    assert ("RNA levels in healthy adult tissue. They show where the gene is switched on, not how much protein is made."
            in sheet)
    assert "Show all 33" in sheet
    assert "Sources:" in page and "Licences and dates are in the " in page and ">Guide</a>." in page
    assert "How we know" not in r2._element(page, "science")
    assert "Source: UniProt" not in r2._element(page, "science")


def test_binding_sites_group_into_ranges():
    assert science_box.ranges([13, 14, 15, 16, 17, 18, 28, 29, 30, 116, 117, 119, 145, 146, 147]) == (
        "13–18, 28–30, 116–117, 119, 145–147")
    assert science_box.ranges([726, 727, 728, 729, 730, 731, 732, 733, 734, 753]) == "726–734, 753"
    assert science_box.sharpness(1) == "1.00 Å"
    assert science_box.sharpness(1.25) == "1.25 Å"


def test_box_science_opens_the_science_tab(science_on):
    plain = r2.erbb2_page()
    opened = r2.erbb2_page(box="science")
    assert re.search(r'<section class="panel" id="science"[^>]* hidden>', plain)
    assert re.search(r'<a class="[^"]* on" id="tab-science"', opened)
    assert not re.search(r'<section class="panel" id="science"[^>]* hidden>', opened)
    assert '<link rel="canonical"' not in opened or "box=" not in opened.split('rel="canonical"', 1)[1][:120]


def test_empty_rows_are_left_out_and_signed_empty_lines_stay(science_on, monkeypatch):
    row = dict(protein_science.row_for_slug("lamb4") or {}, slug="lamb4")
    monkeypatch.setattr(protein_page, "science_row", lambda _row: protein_science.row_for_slug("lamb4"))
    monkeypatch.setattr(protein_page, "pathway_facts", lambda _row: {"pathways": [], "lof": None})
    page = protein_page.render(r2._row("LAMB4", uniprot_id="A4D0S4"), r2.RECORD,
                               medicines=r2._Medicines([]), pages=r2._Pages([]))
    sheet = _text(r2._element(page, "science"))
    assert "UniProt lists no lab-measured structure for LAMB4." in sheet
    assert "UniProt lists no binding site for LAMB4." in sheet
    assert "Show all" not in sheet


def test_kras_groups_each_ligand_and_links_the_rating(science_on, monkeypatch):
    monkeypatch.setenv("CLINGEN_VALIDITY_ENABLED", "1")
    pages = r2._Pages([
        ("MONDO_0018997", "noonan", "Noonan syndrome"),
        ("MONDO_0015280", "cfc", "Cardiofaciocutaneous syndrome"),
        ("MONDO_0009026", "costello", "Costello syndrome"),
    ])
    pages.names_of = lambda ids: {i: n for i, _s, n in pages.rows if i in ids}
    row = r2._row("KRAS", uniprot_id="P01116")
    row["id"] = "ENSG00000133703"
    row["slug"] = "kras"
    page = protein_page.render(row, r2.RECORD, medicines=r2._Medicines([]), pages=pages)
    sheet = r2._element(page, "science")
    said = _text(sheet)
    assert "GTP" in said and "Mg(2+)" in said
    assert "Evidence that it causes a disease (gene-disease validity)" in said
    assert "Noonan syndrome" in said and "Definitive" in said
    assert said.index("Noonan syndrome") < said.index("Cardiofaciocutaneous syndrome") < said.index("Costello syndrome")
    assert "Disputed" in said
    assert said.count("Inherited as:") == 1
    assert "clinicalgenome.org" in sheet or "search.clinicalgenome.org" in sheet
    assert "1.00" in said  # 9IAW at 1.0 Å, two decimals


def test_show_on_the_shape_calls_show_all_and_marks_every_stretch(science_on, monkeypatch):
    monkeypatch.setenv("PROTEIN_PAGES_ENABLED", "1")
    page = r2.erbb2_page()
    sheet = r2._element(page, "for-scientists")
    assert "Moonlight3D.showAll" in science_box.SHEET_JS
    assert "data-show-all-sites" not in science_box.SHEET_JS
    assert 'class="sci-show"' not in page
    assert 'data-gold="726-734"' in sheet and 'data-gold="845-845"' in sheet


def test_dropped_lines_are_not_on_the_sheet(science_on):
    sheet = _text(r2._element(r2.erbb2_page(), "science"))
    for gone in ("Fewer than expected.", "Far fewer than expected.",
                 "Most people counted carry one switched-off copy and are usually well.",
                 "Ids and size", "Tap to open"):
        assert gone not in sheet
