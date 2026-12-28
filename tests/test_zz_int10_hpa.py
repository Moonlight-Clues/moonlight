"""Ticket INT10 (MAIN 18, 27 Dec 2026). Where a protein is found in the body, in the science box.

EXAMPLE: the Human Protein Atlas finds the most RNA for FGR (ENSG00000000938) in bone marrow, 196.5 nTPM. The FGR
page, inside "For scientists" and after the two ClinGen parts, says "RNA for FGR is highest in:" and then
"bone marrow: high", "spleen: medium", "appendix: medium", "lung: medium", "lymph node: medium" — five tissues at
most, highest first — with the Atlas's small print, a link to its own FGR page and its credit.

Shreshth's written yes under the V2.0 freeze, 27 Dec 2026, is in DECISIONS.md. The words are UNSIGNED until Kashish
signs them, so they are not in words.json; they are pinned here instead, and the module says so.
No network: the committed file and the protein page's own code.
INT10_BUILD=<folder with proteins.sqlite> also counts the pages of a real build.
"""

import html
import importlib.util
import io
import json
import os
import pathlib
import re
import sys
import zipfile

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import test_r2protein_protein_page as r2  # noqa: E402
from moonlight import guide_page, hpa_tissue, protein_page, protein_science, science_box  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
ATLAS = "https://www.proteinatlas.org/"
CREDIT = "Human Protein Atlas, version 26.0, proteinatlas.org. CC BY 4.0."
SMALL = ("RNA levels in healthy adult tissue. They show where the gene is switched on, not "
         "how much protein is made.")
FGR = "ENSG00000000938"

spec = importlib.util.spec_from_file_location("build_hpa_tissue", ROOT / "scripts" / "build_hpa_tissue.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.delenv(hpa_tissue.SETTING, raising=False)
    hpa_tissue._by_id.cache_clear()
    yield
    hpa_tissue._by_id.cache_clear()


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv(hpa_tissue.SETTING, "1")
    monkeypatch.setenv(protein_science.SETTING, "1")


def _rows(monkeypatch, *tissues, protein_id="ENSG00000141736", name="ERBB2"):
    """Put one gene's figures in place of the committed file's: (tissue, nTPM), as the Atlas gives them."""
    row = {"id": protein_id, "page": f"{ATLAS}{protein_id}-{name}", "tissues": [[t, n] for t, n in tissues]}
    monkeypatch.setattr(hpa_tissue, "_document", lambda: {"version": "26.0", "rows": [row]})
    hpa_tissue._by_id.cache_clear()


class _Pages(r2._Pages):
    def names_of(self, ids):
        return {i: name for i, _slug, name in self.rows if i in ids}


def _protein(symbol="ERBB2", protein_id="ENSG00000141736"):
    row = r2._row(symbol)
    row["id"] = protein_id
    return protein_page.render(row, r2.RECORD, medicines=r2._Medicines([]), pages=r2._Pages([]))


def _part(page):
    found = re.findall(r'<section class="sci-part" aria-labelledby="sci-tissue-h">.*?</section>', page, re.S)
    if found:
        assert len(found) == 1
        return found[0]
    # SCI3a: the sheet's tissue block, from its heading to Pathways or the end of the body row.
    start = page.find(science_box.TISSUE_HEAD)
    if start < 0:
        return ""
    end = page.find(SMALL, start)
    return page[start:end + len(SMALL) if end > start else start + 1200]


def _text(markup):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup))).strip()


def _items(page):
    rows = re.findall(r'<span class="sci-level">([^<]*)</span><span class="sci-tissues">([^<]*)</span>', _part(page))
    out = []
    for level, names in rows:
        for name in names.split(", "):
            out.append(f"{html.unescape(name)}: {level.lower()}")
    return out


# ------------------------------------------------------------------ the switch

@pytest.mark.parametrize("value", [None, "", "0", "off"])
def test_switch_off_changes_no_byte(monkeypatch, value):
    """Off, the page is main's: the pieces INT10 adds are the only difference between on and off."""
    monkeypatch.setenv(protein_science.SETTING, "1")
    if value is not None:
        monkeypatch.setenv(hpa_tissue.SETTING, value)
    protein_off = _protein("FGR", FGR)
    guide_off = guide_page.render(medicines_on=True, proteins_on=True)
    monkeypatch.setenv(hpa_tissue.SETTING, "1")
    protein_on = _protein("FGR", FGR)
    guide_on = guide_page.render(medicines_on=True, proteins_on=True)
    guide = guide_page.source_row(*hpa_tissue.guide_source(), "gp-what")
    assert guide and guide_on.count(guide) == 1
    assert guide_on.replace(guide, "") == guide_off
    assert "proteinatlas" not in guide_off and "Human Protein Atlas" not in guide_off
    # SCI3a: the sheet gains the tissue block; off, the Atlas is not named.
    assert "proteinatlas" not in protein_off and science_box.TISSUE_HEAD not in protein_off
    assert science_box.TISSUE_HEAD in protein_on and "proteinatlas" in protein_on


def test_no_box_no_panel(on, monkeypatch):
    monkeypatch.delenv(protein_science.SETTING)
    assert "proteinatlas" not in _protein("FGR", FGR)


# ------------------------------------------------------------------ the list

def test_fgr_shows_its_five_tissues_highest_first(on):
    page = _protein("FGR", FGR)
    assert _items(page) == ["bone marrow: high", "spleen: medium", "appendix: medium", "lung: medium",
                            "lymph node: medium"]
    said = _text(_part(page))
    assert said.startswith("Tissues with the most RNA (expression)")
    assert SMALL in said
    assert re.findall(r'href="([^"]*)"', _part(page)) == [f"{ATLAS}{FGR}-FGR"]
    assert "More" in said


def test_at_most_five_tissues_in_order(on, monkeypatch):
    _rows(monkeypatch, ("a", 500.0), ("b", 400.0), ("c", 300.0), ("d", 200.0), ("e", 150.0))
    assert _items(_protein()) == [f"{one}: high" for one in "abcde"]


@pytest.mark.parametrize("ntpm,said", [
    (100.0, "high"), (99.99, "medium"), (10.0, "medium"), (9.99, "low"), (1.0, "low"),
])
def test_each_level_boundary(on, monkeypatch, ntpm, said):
    _rows(monkeypatch, ("a tissue", ntpm))
    assert _items(_protein()) == [f"a tissue: {said}"]


def test_a_tissue_under_1_is_not_listed(on, monkeypatch):
    _rows(monkeypatch, ("kept", 1.0), ("dropped", 0.99))
    assert _items(_protein()) == ["kept: low"]
    assert "dropped" not in _part(_protein())


def test_tissue_names_are_the_atlas_s_own(on):
    """The Atlas writes them in lower case, with its own spellings; the page does not touch them."""
    names = [one.rsplit(":", 1)[0] for one in _items(_protein("FGR", FGR))]
    assert names == ["bone marrow", "spleen", "appendix", "lung", "lymph node"]
    rows = {r["id"]: r for r in hpa_tissue._document()["rows"]}
    assert [t for t, _n in rows[FGR]["tissues"]][:5] == names


# ------------------------------------------------------------------ mostly in, and not detected

def test_the_mostly_in_line_when_the_top_is_four_times_the_second(on, monkeypatch):
    _rows(monkeypatch, ("heart muscle", 400.0), ("liver", 100.0))
    assert "heart muscle" in _text(_part(_protein()))
    assert "It is found mostly in heart muscle." not in _part(_protein())


def test_no_mostly_in_line_just_under_four_times(on, monkeypatch):
    _rows(monkeypatch, ("heart muscle", 399.0), ("liver", 100.0))
    assert "found mostly in" not in _part(_protein())


def test_the_mostly_in_line_with_one_tissue_only(on, monkeypatch):
    """One figure and nothing to compare it with: no line, as there is no second."""
    _rows(monkeypatch, ("heart muscle", 400.0))
    assert "found mostly in" not in _part(_protein())


def test_a_second_of_zero_is_mostly_in(on, monkeypatch):
    _rows(monkeypatch, ("heart muscle", 4.0), ("liver", 0.0))
    assert "heart muscle" in _text(_part(_protein()))
    assert "It is found mostly in heart muscle." not in _part(_protein())


def test_not_detected_draws_no_list(on, monkeypatch):
    _rows(monkeypatch, ("a", 0.9), ("b", 0.0))
    part = _part(_protein())
    said = _text(part)
    assert ("The Human Protein Atlas does not detect RNA for ERBB2 in the tissues it measured." in said)
    assert "sci-level" not in part and "found mostly in" not in said
    assert SMALL in said
    assert re.findall(r'href="([^"]*)"', part) == [f"{ATLAS}ENSG00000141736-ERBB2"]


# ------------------------------------------------------------------ which page

def test_only_the_exact_ensembl_gene_id(on, monkeypatch):
    _rows(monkeypatch, ("a tissue", 50.0), protein_id="ENSG00000000001")
    assert _part(_protein("ERBB2", "ENSG00000000001"))
    assert _part(_protein("ERBB2", "ENSG00000000002")) == ""
    assert _part(_protein("ERBB2", "ensg00000000001")) == ""
    assert hpa_tissue.row_for("ENSG00000000002") is None


def test_the_panel_comes_after_the_two_clingen_parts(on, monkeypatch):
    from moonlight import clingen_dosage, clingen_validity
    monkeypatch.setenv(clingen_dosage.SETTING, "1")
    monkeypatch.setenv(clingen_validity.SETTING, "1")
    monkeypatch.setattr(clingen_dosage, "_document", lambda: {"file_date": "2026-12-26", "rows": [
        {"gene": "FGR", "disease_id": "MONDO_0000001", "kind": "loss", "score": 3, "chromosome": "17",
         "wording": "Sufficient evidence for dosage pathogenicity",
         "report": "https://search.clinicalgenome.org/kb/gene-dosage/FGR"}]})
    monkeypatch.setattr(clingen_validity, "_document", lambda: {"file_date": "2026-12-27", "rows": [
        {"gene": "FGR", "disease_id": "MONDO_0000001", "classification": "Definitive", "mode": "X-linked",
         "date": "2024-01-02", "report": "https://search.clinicalgenome.org/kb/gene-validity/CGGV:assertion_x"}]})
    clingen_dosage._shown.cache_clear()
    clingen_validity._shown.cache_clear()
    row = r2._row("FGR")
    row["id"] = FGR
    page = protein_page.render(row, r2.RECORD, medicines=r2._Medicines([]),
                               pages=_Pages([("MONDO_0000001", "a-slug", "a disease")]))
    assert page.index('id="sci-genetics"') < page.index(science_box.TISSUE_HEAD)
    assert 'id="sci-dosage-h"' not in page
    clingen_dosage._shown.cache_clear()
    clingen_validity._shown.cache_clear()


# ------------------------------------------------------------------ the Guide

def test_the_guide_row_only_with_the_switch_on(monkeypatch):
    rows = lambda: re.findall(r'<li><b>Human Protein Atlas</b> <span class="gp-what">(.*?)</span><small>(.*?)</small></li>',
                              guide_page._sources(proteins_on=True))
    monkeypatch.setenv(guide_page.SCIENTIST_SETTING, "1")
    assert rows() == []
    monkeypatch.setenv(hpa_tissue.SETTING, "1")
    ((what, said),) = rows()
    assert what == "Where a protein is found in the body"
    said = _text(said).replace("\u00a0", " ")
    assert said.startswith(CREDIT)
    assert "Data available from v26.proteinatlas.org." in said
    assert "Uhl\u00e9n M et al., Tissue-based map of the human proteome. Science (2015)." in said
    assert "DOI: 10.1126/science.1260419." in said
    assert all(name != "Human Protein Atlas" for name, _what, _credit in guide_page.SOURCES)  # /add, llms.txt, MCP


# ------------------------------------------------------------------ what it never says

def test_no_disease_medicine_or_direction_word(on):
    """Every line the committed file can draw, over every gene, with a neutral symbol."""
    said = {hpa_tissue.ITEM.format(tissue=t, level=hpa_tissue.level(n))
            for row in hpa_tissue._document()["rows"] for t, n in row["tissues"] if hpa_tissue.level(n)}
    words = " ".join(sorted(said)) + " " + _text(_part(_protein("FGR", FGR)))
    words = words.replace("sci-block", " ")
    assert not re.search(r"\b(free|turns?|raises?|lowers?|increases?|decreases?|activat\w*|inhibit\w*|block\w*|"
                         r"better|likel\w*|medicines?|drugs?|treat\w*|disease\w*|direction|points?|rank\w*|"
                         r"price|paid|cure\w*)\b", words, re.I)


def test_no_new_css(on, monkeypatch):
    _rows(monkeypatch, ("a tissue", 50.0))
    for part in (hpa_tissue.science_part("ENSG00000141736", "ERBB2"),):
        for name in {c for classes in re.findall(r'class="([^"]*)"', part) for c in classes.split()}:
            assert f".{name}" in science_box.CSS, name
    _rows(monkeypatch, ("a tissue", 0.1))
    for name in {c for classes in re.findall(r'class="([^"]*)"', hpa_tissue.science_part("ENSG00000141736", "ERBB2"))
                 for c in classes.split()}:
        assert f".{name}" in science_box.CSS, name


def test_names_are_escaped(on, monkeypatch):
    _rows(monkeypatch, ("a <b> tissue", 50.0))
    assert "a &lt;b&gt; tissue" in _part(_protein())


# ------------------------------------------------------------------ the words, UNSIGNED until Kashish signs

def test_the_words_are_unsigned_and_in_no_signed_list():
    """SCI3a: Kashish signed these words on 2026-12-28, and they are in words.json."""
    assert "Kashish" in hpa_tissue.__doc__ and "UNSIGNED" not in hpa_tissue.__doc__
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    assert rows["hpa_tissue.TITLE"]["signed_by"] == "Kashish"
    assert rows["hpa_tissue.TITLE"]["signed_on"] == "2026-12-28"
    assert "hpa_tissue" in (ROOT / "tests" / "test_words_words1.py").read_text(encoding="utf-8")
    assert [hpa_tissue.TITLE, hpa_tissue.LEAD, hpa_tissue.ITEM, hpa_tissue.MOSTLY, hpa_tissue.NOT_DETECTED,
            hpa_tissue.SMALL_PRINT, hpa_tissue.LINK, hpa_tissue.CREDIT, hpa_tissue.GUIDE_WHAT] == [
        "Where it is found in the body (Human Protein Atlas)",
        "RNA for {gene} is highest in:",
        "{tissue}: {level}",
        "It is found mostly in {tissue}.",
        "The Human Protein Atlas does not detect RNA for {gene} in the tissues it measured.",
        "RNA levels in healthy adult tissue. They show where the gene is switched on, not "
        "how much protein is made.",
        "See {gene} on the Human Protein Atlas",
        "Human Protein Atlas, version {version}, proteinatlas.org. CC BY 4.0.",
        "Where a protein is found in the body"]


# ------------------------------------------------------------------ the file and its builder

def test_the_committed_file():
    found = json.loads(hpa_tissue.DATA_FILE.read_text(encoding="utf-8"))
    assert (found["url"], found["version"], found["licence"]) == (builder.URL, "26.0", "CC BY 4.0")
    assert found["url"].endswith("rna_tissue_hpa.tsv.zip") and "consensus" not in found["url"]
    assert (found["file_date"], found["tissues_in_file"], found["tissues_kept"]) == ("2026-11-10", 40, 5)
    assert found["sha256"] == "7d509d12bab1a72b6b50762dcc899ddd2825677bd925116b1af26ce49b6775cd"
    assert len(found["rows"]) == 20162
    seen = set()
    for row in found["rows"]:
        assert set(row) == {"id", "page", "tissues"}
        assert re.fullmatch(r"ENSG\d{11}", row["id"]) and row["id"] not in seen
        seen.add(row["id"])
        assert row["page"].startswith(f"{ATLAS}{row['id']}-")
        assert 1 <= len(row["tissues"]) <= 5
        figures = [n for _t, n in row["tissues"]]
        assert figures == sorted(figures, reverse=True)


def _file(*rows, day=(2026, 11, 10), head=builder.HEAD):
    head = "\t".join(head)
    body = "\n".join("\t".join(str(cell) for cell in row) for row in rows)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as zipped:
        zipped.writestr(zipfile.ZipInfo(builder.INSIDE, (*day, 0, 0, 0)), f"{head}\n{body}\n")
    return out.getvalue()


def _gene(gene="ENSG00000000001", name="A1", tissue="liver", ntpm="5.0"):
    return (gene, name, tissue, "1.0", "1.0", ntpm)


def _forty(gene="ENSG00000000001", name="A1", first=("liver", "500.0")):
    rows = [_gene(gene, name, first[0], first[1])]
    rows += [_gene(gene, name, f"tissue {n}", str(n)) for n in range(1, builder.TISSUES)]
    return rows


def test_the_builder_keeps_the_five_highest_highest_first():
    found = builder.document(_file(*_forty()))
    ((row,),) = (found["rows"],)
    assert row["id"] == "ENSG00000000001" and row["page"] == f"{ATLAS}ENSG00000000001-A1"
    assert row["tissues"] == [["liver", 500.0], ["tissue 39", 39.0], ["tissue 38", 38.0],
                              ["tissue 37", 37.0], ["tissue 36", 36.0]]
    assert (found["file_date"], found["version"], found["tissues_kept"]) == ("2026-11-10", "26.0", 5)
    assert found["sha256"] and found["zip_sha256"] and found["bytes"]


def test_a_tie_keeps_the_tissue_whose_name_comes_first():
    rows = [_gene(tissue="zebra", ntpm="9.0"), _gene(tissue="apple", ntpm="9.0")]
    rows += [_gene(tissue=f"tissue {n}", ntpm="1.0") for n in range(1, builder.TISSUES - 1)]
    assert [t for t, _n in builder.document(_file(*rows))["rows"][0]["tissues"]][:2] == ["apple", "zebra"]


def test_genes_are_filed_by_their_id():
    rows = _forty("ENSG00000000002", "B1") + _forty("ENSG00000000001", "A1")
    assert [r["id"] for r in builder.document(_file(*rows))["rows"]] == ["ENSG00000000001", "ENSG00000000002"]


@pytest.mark.parametrize("make", [
    lambda: _file(*_forty()[:-1]),                                            # 39 tissues, not 40
    lambda: _file(*(_forty()[:-1] + [_gene(tissue="liver", ntpm="2.0")])),    # one tissue twice
    lambda: _file(*_forty(gene="ENSG1")),                                     # not an Ensembl gene id
    lambda: _file(*_forty()[:-1] + [_gene(name="B1", tissue="tissue 39")]),   # two names for one gene
    lambda: _file(*_forty(), head=(*builder.HEAD[:-1], "nTPMs")),             # a column written another way
    lambda: _file(),                                                          # no gene
    lambda: b"<html>an error page</html>",
])
def test_the_builder_stops_on_a_file_written_another_way(make):
    with pytest.raises(builder.BuildError):
        builder.document(make())


def test_the_builder_stops_on_a_figure_that_is_not_a_number():
    rows = _forty()
    rows[0] = _gene(tissue="liver", ntpm="plenty")
    with pytest.raises(builder.BuildError):
        builder.document(_file(*rows))


def test_the_builder_refuses_a_zip_that_holds_another_file():
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as zipped:
        zipped.writestr("rna_tissue_consensus.tsv", "Gene\n")
    with pytest.raises(builder.BuildError):
        builder.document(out.getvalue())


@pytest.mark.skipif(not os.environ.get("INT10_BUILD"), reason="needs a real build's proteins.sqlite")
def test_the_counts_on_a_real_build():
    folder = pathlib.Path(os.environ["INT10_BUILD"])
    found = json.loads(hpa_tissue.DATA_FILE.read_text(encoding="utf-8"))
    assert builder.counts(found, folder / "proteins.sqlite")["listed protein pages the file names"] == 997
