"""Ticket SCI1c: the "For scientists" box (moonlight/science_box.py).

HBB, EGFR and NR3C1 from the committed protein_science.json.gz (SCI1b's file, read through row_for_slug). NR3C1 has
no site: the L15 empty line. LAMA1 has no lab structure: the other L15 line. A protein with no row draws nothing,
and the switch off draws nothing. Links go only to rcsb.org, uniprot.org and alphafold.ebi.ac.uk. The box is a plain
<details>, closed, with no script. No network.
"""
import html as htmllib
import re
import socket
from urllib.parse import urlparse

import pytest

from moonlight import protein_page, protein_science, science_box as box
from moonlight.disease_page import TAP_CLOSE, TAP_OPEN


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("SCI1c: no outside call")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv(protein_science.SETTING, "1")


def _box(slug, symbol):
    return box.html(protein_science.row_for_slug(slug), symbol)


def _text(page):
    return htmllib.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page)))


def _part(page, heading_id):
    start = page.index(f'id="{heading_id}"')
    return page[start:page.index("</section>", start)]


# ------------------------------------------------------------------ the switch and the missing row

def test_off_draws_nothing(monkeypatch):
    monkeypatch.delenv(protein_science.SETTING, raising=False)
    assert protein_science.row_for_slug("hbb")
    assert _box("hbb", "HBB") == ""


def test_a_protein_with_no_row_draws_nothing(on):
    assert protein_science.row_for_slug("tspan6") is None    # an address with no row in the file
    assert _box("tspan6", "TSPAN6") == ""
    assert _box("no-such-protein", "X") == ""
    assert box.html(None, "X") == ""


# ------------------------------------------------------------------ the fold

def test_a_closed_fold_with_its_title_and_line_and_no_script(on):
    page = _box("hbb", "HBB")
    assert page.startswith('<details class="sci" id="for-scientists"><summary')
    assert "<details " in page and " open" not in page.split(">", 1)[0]
    summary = page[page.index("<summary"):page.index("</summary>")]
    assert "For scientists" in summary
    assert "Ids, lab-measured structures and binding sites." in summary
    assert TAP_OPEN in summary and TAP_CLOSE in summary
    assert "<script" not in page and "onclick" not in page
    assert page.count("<details") == 1 and page.endswith("</details>")


# ------------------------------------------------------------------ HBB

def test_hbb_ids_and_size(on):
    ids = _text(_part(_box("hbb", "HBB"), "sci-ids-h"))
    assert "Ids and size" in ids
    assert "Ensembl id: ENSG00000244734" in ids
    assert f"{protein_page.P10} P68871" in ids
    assert "HGNC id: HGNC:4827" in ids
    assert "AlphaFold id: P68871" in ids
    assert "Length: 147 amino acids" in ids
    assert "Mass: 15,998 daltons" in ids
    assert "None listed" not in ids


def test_hbb_structures_sharpest_first_with_links_and_all_on_uniprot(on):
    part = _part(_box("hbb", "HBB"), "sci-pdb-h")
    text = _text(part)
    assert "Structures measured in a lab" in text
    assert "350 entries in the Protein Data Bank, according to UniProt. Sharpest first, by resolution." in text
    ids = re.findall(r'href="https://www\.rcsb\.org/structure/([0-9A-Z]{4})"', part)
    assert ids == ["2W72", "1IRD", "2DN1", "2DN2", "2DN3"]
    assert "2W72 · X-ray · 1.07 Å" in text
    assert "Chain B/D · amino acids 2 to 147" in text
    assert '<a href="https://www.uniprot.org/uniprotkb/P68871/entry#structure" rel="noopener">All 350 on UniProt</a>' in part
    assert text.index("2DN3") < text.index("All 350 on UniProt") < text.index(box.SOURCE_PDB)


def test_hbb_binding_sites_in_the_files_order(on):
    row = protein_science.row_for_slug("hbb")
    items = re.findall(r"<li>([^<]*)</li>", _part(_box("hbb", "HBB"), "sci-sites-h"))
    assert [htmllib.unescape(i) for i in items][:4] == [
        "Amino acid 2 · (2R)-2,3-bisphosphoglycerate", "Amino acid 3 · (2R)-2,3-bisphosphoglycerate",
        "Amino acid 64 · heme b", "Amino acid 83 · (2R)-2,3-bisphosphoglycerate"]
    assert len(items) == len(row["sites"]) == 6
    assert "distal binding residue" not in _box("hbb", "HBB")    # UniProt's note: no logged word


def test_hbb_source_lines(on):
    text = _text(_box("hbb", "HBB"))
    assert "Source: UniProt. CC BY 4.0. Ensembl id from Open Targets." in text
    assert "Source: Protein Data Bank, as listed by UniProt. CC0 1.0." in text


# ------------------------------------------------------------------ EGFR: a range and an active site

def test_egfr_active_site_and_ranges(on):
    page = _box("egfr", "EGFR")
    items = [htmllib.unescape(i) for i in re.findall(r"<li>([^<]*)</li>", _part(page, "sci-sites-h"))]
    assert items[:4] == ["Amino acid 837 · does the chemical step", "Amino acids 718–726 · ATP",
                         "Amino acid 745 · ATP", "Amino acids 790–791 · ATP"]
    assert "Proton acceptor" not in page
    assert "The amino acids that hold another molecule or do the chemical step, according to UniProt." in _text(page)
    assert "Mass: 134,277 daltons" in _text(page) and "Length: 1,210 amino acids" in _text(page)
    assert "All 388 on UniProt" in _text(page)


# ------------------------------------------------------------------ NR3C1: no sites, the L15 line

def test_nr3c1_has_no_sites_and_says_so(on):
    page = _box("nr3c1", "NR3C1")
    sites = _part(page, "sci-sites-h")
    assert "UniProt lists no binding site for NR3C1." in _text(sites)
    assert "<li>" not in sites and "The amino acids that hold" not in sites
    assert re.findall(r"rcsb\.org/structure/(\w+)", page) == ["4UDD", "5E69", "4HN5", "4P6W", "8A9G"]
    assert "All 58 on UniProt" in _text(page)


def test_no_lab_structure_says_so(on):
    row = protein_science.row_for_slug("lama1")
    assert row["structures"] == []
    part = _part(box.html(row, "LAMA1"), "sci-pdb-h")
    assert "UniProt lists no lab-measured structure for LAMA1." in _text(part)
    assert "rcsb.org" not in part and "All " not in part


def test_an_empty_id_says_none_listed(on):
    row = dict(protein_science.row_for_slug("hbb"), hgnc_id=None, alphafold_id=None)
    ids = _text(_part(box.html(row, "HBB"), "sci-ids-h"))
    assert "HGNC id: None listed" in ids and "AlphaFold id: None listed" in ids
    assert "alphafold.ebi.ac.uk" not in _part(box.html(row, "HBB"), "sci-ids-h")


def test_a_site_only_on_another_isoform_is_left_out(on):
    row = protein_science.row_for_slug("ace")
    page = box.html(row, "ACE")
    assert "414" not in _text(_part(page, "sci-sites-h"))
    assert len(box.shown_sites(row)) == len(row["sites"]) - 3


def test_a_method_with_no_word_shows_none(on):
    row = protein_science.row_for_slug("hbb")
    row = dict(row, structures=[dict(row["structures"][0], method="Other")])
    assert "Other" not in box.html(row, "HBB")


def test_symbols_and_names_are_escaped(on):
    row = dict(protein_science.row_for_slug("nr3c1"), structures=[])
    page = box.html(row, "<b>X</b>")
    assert "<b>X</b>" not in page and "&lt;b&gt;X&lt;/b&gt;" in page


# ------------------------------------------------------------------ links

@pytest.mark.parametrize("slug,symbol", [("hbb", "HBB"), ("egfr", "EGFR"), ("nr3c1", "NR3C1"), ("ace", "ACE")])
def test_links_only_to_rcsb_uniprot_and_alphafold(on, slug, symbol):
    page = _box(slug, symbol)
    hrefs = re.findall(r'href="([^"]+)"', page)
    assert hrefs
    for href in hrefs:
        url = urlparse(htmllib.unescape(href))
        assert url.scheme == "https" and url.netloc in box.ALLOWED_HOSTS, href
    assert {urlparse(h).netloc for h in hrefs} == set(box.ALLOWED_HOSTS)
    assert not re.search(r'\ssrc="', page)


def test_css_is_present_and_scoped():
    assert ".sci>summary" in box.CSS and "var(--paper)" in box.CSS
    css = re.sub(r"/\*.*?\*/", "", box.CSS, flags=re.S)
    for selector in re.findall(r"(?:^|})\s*([^{}@]+)\{", css):
        for one in selector.split(","):
            assert ".sci" in one, one
