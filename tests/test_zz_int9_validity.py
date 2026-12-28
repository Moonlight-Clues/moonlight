"""Ticket INT9 (MAIN 18, 27 Dec 2026). ClinGen's gene and disease validity on a disease page and in the science box.

EXAMPLE: ClinGen rates the evidence that ABCD1 causes adrenoleukodystrophy (MONDO_0018544) as Definitive. That page,
and no other, says "ClinGen rates the evidence that ABCD1 causes adrenoleukodystrophy as definitive." with
"Inherited as: X-linked." under it and a link, "ClinGen's record", to that record's own page on ClinGen.
ClinGen's one record for ACAT2 and MONDO_0013548 is "No Known Disease Relationship", so that page shows nothing.

Shreshth's written yes under the V2.0 freeze, 27 Dec 2026, is in DECISIONS.md. The words are UNSIGNED until Kashish
signs them, so they are not in words.json; they are pinned here instead, and the module says so.
No network: the committed file, a real saved disease page, and the protein page's own code.
INT9_BUILD=<folder with pages.sqlite and proteins.sqlite> also counts the pages of a real build.
"""

import copy
import gzip
import html
import importlib.util
import json
import os
import pathlib
import re
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)
import test_r2protein_protein_page as r2  # noqa: E402
from moonlight import (clingen_dosage, clingen_validity, disease_page, guide_page, protein_page,  # noqa: E402
                       protein_science, science_box)

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures" / "emp1" / "hypertensive_disorder_page.json.gz"
RECORD = {"release": "26.12", "copy_built": "2026-12-20T00:00:00Z", "trials_checked": "2026-12-22"}
REPORT = "https://search.clinicalgenome.org/kb/gene-validity/"  # every record's own page, CGGV: or CGGCIEX:
CREDIT = ("Gene-Disease Validity classification obtained from the Clinical Genome Resource "
          "(www.clinicalgenome.org), accessed 27 Dec 2026.")
SPACED = CREDIT.replace("(www.clinicalgenome.org)", "( www.clinicalgenome.org )")  # the link, with the tags taken out
RATED = ("Definitive", "Strong", "Moderate", "Limited")
NEVER = "No Known Disease Relationship"

spec = importlib.util.spec_from_file_location("build_clingen_validity", ROOT / "scripts" / "build_clingen_validity.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.delenv(clingen_validity.SETTING, raising=False)
    monkeypatch.delenv(clingen_dosage.SETTING, raising=False)
    clingen_validity._shown.cache_clear()
    yield
    clingen_validity._shown.cache_clear()


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv(clingen_validity.SETTING, "1")
    monkeypatch.setenv(protein_science.SETTING, "1")


def _rows(monkeypatch, *rows):
    """Put these records in place of the committed file's: (gene, disease id, classification, mode)."""
    found = [{"gene": g, "disease_id": d, "classification": c, "mode": m, "date": "2024-01-02",
              "report": REPORT + g} for g, d, c, m in rows]
    monkeypatch.setattr(clingen_validity, "_document", lambda: {"file_date": "2026-12-27", "rows": found})
    clingen_validity._shown.cache_clear()


def _disease(disease_id="MONDO_0018544", name="adrenoleukodystrophy"):
    saved = json.loads(gzip.decompress(FIX.read_bytes()))
    facts = copy.deepcopy(saved["facts"])
    facts["disease"].update(id=disease_id, name=name)
    row = {**saved, "id": disease_id, "facts": facts, "corrections": 0, "release": "26.12", "proteins": [],
           "proteins_total": 0, **helper.P4.counts_of(facts)}
    row.setdefault("clues_main", 0)
    return disease_page.render(row, RECORD)


class _Pages(r2._Pages):
    def names_of(self, ids):
        return {i: name for i, _slug, name in self.rows if i in ids}


def _protein(symbol="ERBB2", *diseases):
    return protein_page.render(r2._row(symbol), r2.RECORD, medicines=r2._Medicines([]), pages=_Pages(diseases))


def _text(markup):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup))).strip()


def _group(page):
    found = re.findall(r'<section class="section" id="gene-validity".*?</section>', page, re.S)
    assert len(found) <= 1
    return found[0] if found else ""


def _part(page):
    found = re.findall(r'<section class="sci-part" aria-labelledby="sci-validity-h">.*?</section>', page, re.S)
    if found:
        assert len(found) == 1
        return found[0]
    # SCI3a: the science sheet's validity block, from its heading to the next sheet row or the sources line.
    start = page.find(science_box.VALIDITY_HEAD)
    if start < 0:
        return ""
    end = page.find('id="sci-body"', start)
    if end < 0:
        end = page.find('class="sci-sources"', start)
    return page[start:end if end > start else start + 800]


def _named(disease_id="MONDO_0018544", name="adrenoleukodystrophy"):
    return (disease_id, "a-slug", name)


# ------------------------------------------------------------------ the switch

@pytest.mark.parametrize("value", [None, "", "0", "off"])
def test_switch_off_changes_no_byte(monkeypatch, value):
    """Off, the page is main's: the pieces INT9 adds are the only difference between on and off."""
    monkeypatch.setenv(protein_science.SETTING, "1")
    _rows(monkeypatch, ("ERBB2", "MONDO_0018544", "Definitive", "Autosomal dominant"))
    draw = (_disease, lambda: guide_page.render(medicines_on=True, proteins_on=True))
    if value is not None:
        monkeypatch.setenv(clingen_validity.SETTING, value)
    off = [one() for one in draw]
    protein_off = _protein("ERBB2", _named())
    monkeypatch.setenv(clingen_validity.SETTING, "1")
    on_ = [one() for one in draw]
    protein_on = _protein("ERBB2", _named())
    guide = guide_page.source_row("ClinGen", clingen_validity.GUIDE_WHAT, "CC0 1.0.", "gp-what")
    for before, after, added in zip(off, on_, (_group(on_[0]), guide)):
        assert added and after.count(added) == 1
        assert after.replace(added, "") == before
        assert "ClinGen" not in before and "clinicalgenome" not in before
    # SCI3a: the science sheet gains the validity block and names ClinGen under it; off, neither is there.
    assert "clinicalgenome" not in protein_off and science_box.VALIDITY_HEAD not in protein_off
    assert science_box.VALIDITY_HEAD in protein_on and "clinicalgenome" in protein_on


def test_the_two_clingen_switches_are_each_on_their_own(monkeypatch):
    """INT6's panel draws with INT9's switch off, and INT9's with INT6's off."""
    monkeypatch.setenv(clingen_dosage.SETTING, "1")
    page = _disease("MONDO_0010604", "hemophilia B")                 # F9: a dosage ruling and a validity record
    assert "gene-dosage" in page and "gene-validity" not in page
    monkeypatch.delenv(clingen_dosage.SETTING)
    monkeypatch.setenv(clingen_validity.SETTING, "1")
    page = _disease("MONDO_0010604", "hemophilia B")
    assert "gene-validity" in page and "gene-dosage" not in page


# ------------------------------------------------------------------ a disease page

def test_a_record_clingen_names_shows_one_line_with_its_link(on):
    group = _group(_disease())
    assert _text(group) == ("Gene and disease link (ClinGen) ClinGen rates the evidence that ABCD1 causes "
                            "adrenoleukodystrophy as definitive. Inherited as: X-linked. ClinGen's record " + SPACED)
    assert group.count("<li>") == 1
    links = re.findall(r'href="([^"]*)"', group)
    assert links[0].startswith(REPORT) and links[1:] == ["https://www.clinicalgenome.org"]


def test_huntington_disease(on):
    assert _text(_group(_disease("MONDO_0007739", "Huntington disease"))).startswith(
        "Gene and disease link (ClinGen) ClinGen rates the evidence that HTT causes Huntington disease as definitive. "
        "Inherited as: Autosomal dominant.")


@pytest.mark.parametrize("said", RATED)
def test_each_rating_names_itself_in_lower_case(on, monkeypatch, said):
    _rows(monkeypatch, ("A1", "MONDO_0018544", said, "Autosomal dominant"))
    assert (f"ClinGen rates the evidence that A1 causes adrenoleukodystrophy as {said.lower()}."
            in _text(_group(_disease())))


def test_disputed_and_refuted_have_their_own_sentence(on, monkeypatch):
    _rows(monkeypatch, ("A1", "MONDO_0018544", "Disputed", None), ("B1", "MONDO_0018544", "Refuted", None))
    said = _text(_group(_disease()))
    order = ["ClinGen says the evidence that A1 causes adrenoleukodystrophy is disputed.",
             "ClinGen says the evidence does not support B1 causing adrenoleukodystrophy."]
    assert [said.count(one) for one in order] == [1, 1]
    assert sorted(order, key=said.index) == order
    assert "rates the evidence" not in said and "Inherited as" not in said


def test_a_disputed_or_refuted_record_still_names_the_mode_clingen_curated(on, monkeypatch):
    """The mode belongs to the record, which the line links to, and sits under the sentence that doubts it."""
    _rows(monkeypatch, ("A1", "MONDO_0018544", "Disputed", "Autosomal dominant"))
    said = _text(_group(_disease()))
    assert said.index("is disputed.") < said.index("Inherited as: Autosomal dominant.")


def test_no_known_relationship_draws_nothing(on, monkeypatch):
    _rows(monkeypatch, ("A1", "MONDO_0018544", NEVER, "Autosomal dominant"))
    assert _group(_disease()) == ""
    assert _part(_protein("A1", _named())) == ""


def test_acat2_s_one_record_is_no_known_relationship_so_that_page_shows_nothing(on):
    rows = [r for r in clingen_validity._document()["rows"] if r["disease_id"] == "MONDO_0013548"]
    assert [r["classification"] for r in rows] == [NEVER]
    assert _group(_disease("MONDO_0013548", "hypobetalipoproteinemia")) == ""


def test_an_undetermined_mode_draws_no_inheritance_line(on, monkeypatch):
    _rows(monkeypatch, ("A1", "MONDO_0018544", "Moderate", None))
    group = _group(_disease())
    assert "ClinGen rates the evidence that A1 causes adrenoleukodystrophy as moderate." in _text(group)
    assert "Inherited as" not in group


def test_only_the_exact_disease_and_the_exact_gene(on, monkeypatch):
    _rows(monkeypatch, ("ERBB2", "MONDO_0018544", "Definitive", "Autosomal dominant"))
    assert _group(_disease("MONDO_0018545", "another")) == ""       # a neighbouring id
    assert _group(_disease("MONDO_0001850", "a wider group")) == ""  # a wider disease
    assert _part(_protein("ERBB2", _named())) and _part(_protein("ERBB3", _named())) == ""
    assert not clingen_validity.for_gene("erbb2")


def test_one_line_a_gene_in_the_file_s_order(on, monkeypatch):
    _rows(monkeypatch, ("B1", "MONDO_0018544", "Definitive", "Autosomal dominant"),
          ("A1", "MONDO_0018544", "Limited", "Autosomal recessive"))
    group = _group(_disease())
    assert group.count("<li>") == 2
    said = _text(group)
    assert said.index("that B1 causes") < said.index("that A1 causes")


def test_names_are_escaped(on, monkeypatch):
    _rows(monkeypatch, ("ERBB2", "MONDO_0018544", "Definitive", "Autosomal dominant"))
    assert "a &lt;b&gt; {gene}" in _group(_disease(name="a <b> {gene}"))


def test_the_credit_carries_the_file_s_date(on, monkeypatch):
    assert CREDIT.replace("27 Dec 2026", "") and "accessed 27 Dec 2026." in _text(_group(_disease()))
    monkeypatch.setattr(clingen_validity, "_document",
                        lambda: {"file_date": "2027-03-04",
                                 "rows": [{"gene": "A1", "disease_id": "MONDO_0018544", "classification": "Limited",
                                           "mode": None, "date": "2024-01-02", "report": REPORT + "A1"}]})
    clingen_validity._shown.cache_clear()
    assert "accessed 4 Mar 2027." in _text(_group(_disease()))


# ------------------------------------------------------------------ the science box

def test_the_science_box_has_it_after_the_gene_dosage_part(on, monkeypatch):
    monkeypatch.setenv(clingen_dosage.SETTING, "1")
    monkeypatch.setattr(clingen_dosage, "_document", lambda: {"file_date": "2026-12-26", "rows": [
        {"gene": "ERBB2", "disease_id": "MONDO_0018544", "kind": "loss", "score": 3, "chromosome": "17",
         "wording": "Sufficient evidence for dosage pathogenicity",
         "report": "https://search.clinicalgenome.org/kb/gene-dosage/ERBB2"}]})
    clingen_dosage._shown.cache_clear()
    _rows(monkeypatch, ("ERBB2", "MONDO_0018544", "Moderate", "X-linked"))
    facts = {"pathways": [["R-HSA-1", "P", "T"]], "lof": {"seen": 2, "expected": 34.0, "upper": 0.2}}
    monkeypatch.setattr(protein_page, "pathway_facts", lambda _row: facts)
    page = _protein("ERBB2", _named())
    part = _part(page)
    said = _text(part)
    assert "Evidence that it causes a disease (gene-disease validity)" in said
    assert "adrenoleukodystrophy" in said and "Moderate" in said
    assert "Inherited as: X-linked." in said
    assert "clinicalgenome.org" in part
    assert 'id="sci-dosage-h"' not in page
    assert page.index('id="sci-genetics"') < page.index("Evidence that it causes a disease")
    clingen_dosage._shown.cache_clear()


def test_one_line_a_disease_on_a_protein_page(on, monkeypatch):
    _rows(monkeypatch, ("ERBB2", "MONDO_0000001", "Definitive", "Autosomal dominant"),
          ("ERBB2", "MONDO_0000002", "Disputed", None))
    part = _part(_protein("ERBB2", _named("MONDO_0000001", "one"), _named("MONDO_0000002", "two")))
    assert part.count('class="sci-site"') == 2
    said = _text(part)
    assert "one" in said and "Definitive" in said
    assert "two" in said and "Disputed" in said


def test_a_disease_with_no_page_here_has_no_name_so_no_line(on, monkeypatch):
    _rows(monkeypatch, ("ERBB2", "MONDO_0018544", "Definitive", "Autosomal dominant"))
    assert _part(_protein("ERBB2")) == ""


def test_no_box_no_line(on, monkeypatch):
    _rows(monkeypatch, ("ERBB2", "MONDO_0018544", "Definitive", "Autosomal dominant"))
    monkeypatch.delenv(protein_science.SETTING)
    assert "clinicalgenome" not in _protein("ERBB2", _named())


# ------------------------------------------------------------------ the Guide

def test_the_guide_has_one_clingen_row_never_two(monkeypatch):
    rows = lambda: re.findall(r'<li><b>ClinGen</b> <span class="gp-what">(.*?)</span><small>(.*?)</small></li>',
                              guide_page._sources(proteins_on=True))
    monkeypatch.setenv(guide_page.SCIENTIST_SETTING, "1")
    assert rows() == []
    monkeypatch.setenv(clingen_validity.SETTING, "1")
    assert rows() == [("Gene and disease validity", "CC0\u00a01.0.")]
    monkeypatch.setenv(clingen_dosage.SETTING, "1")
    assert rows() == [("Gene dosage rulings, Gene and disease validity", "CC0\u00a01.0.")]
    monkeypatch.delenv(clingen_validity.SETTING)
    assert rows() == [("Gene dosage rulings", "CC0\u00a01.0.")]  # INT6's row, byte for byte
    assert all(name != "ClinGen" for name, _what, _credit in guide_page.SOURCES)  # /add, llms.txt, MCP


# ------------------------------------------------------------------ what it never says

def test_no_direction_ranking_or_medicine_word(on):
    """Every line the committed file can draw, with a neutral disease name."""
    rows = [r for r in clingen_validity._document()["rows"] if r["classification"] in clingen_validity.DRAWN]
    assert len(rows) == 3660
    said = " ".join(clingen_validity.line(dict(r, gene="G"), "D") + " " + clingen_validity.inherited(r) for r in rows)
    said += _text(_group(_disease()))
    assert not re.search(r"\b(free|up|down|turns?|raises?|lowers?|increases?|decreases?|activat\w*|inhibit\w*|block\w*|"
                         r"more|less|better|likel\w*|medicines?|drugs?|treat\w*|direction|points?|rank\w*|price|paid)\b",
                         said, re.I)


def test_the_warning_is_where_it_was(on, monkeypatch):
    """The safety line stands where and as often as it did; the group sits after the first of them."""
    said = "Never start, stop or change any medicine without a doctor."
    page = _disease()
    monkeypatch.delenv(clingen_validity.SETTING)
    before = _disease()
    assert page.count(said) == before.count(said) >= 1
    assert page.index(said) < page.index("gene-validity")


def test_no_new_css(on, monkeypatch):
    page = _disease()
    used = re.findall(r'class="([^"]*)"', _group(page))
    style = "".join(re.findall(r"<style>(.*?)</style>", page, re.S))
    for name in {c for classes in used for c in classes.split()}:
        assert f".{name}" in style, name
    _rows(monkeypatch, ("A1", "MONDO_0018544", "Limited", "Autosomal recessive"))
    for name in {c for classes in re.findall(r'class="([^"]*)"', clingen_validity.science_part(
            "A1", lambda ids: dict.fromkeys(ids, "x"))) for c in classes.split()}:
        assert f".{name}" in science_box.CSS, name


# ------------------------------------------------------------------ the words, UNSIGNED until Kashish signs

def test_the_words_are_unsigned_and_in_no_signed_list():
    """SCI3a: Kashish signed these words on 2026-12-28, and they are in words.json."""
    assert "Kashish" in clingen_validity.__doc__ and "UNSIGNED" not in clingen_validity.__doc__
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    assert rows["clingen_validity.TITLE"]["signed_by"] == "Kashish"
    assert rows["clingen_validity.TITLE"]["signed_on"] == "2026-12-28"
    assert "clingen_validity" in (ROOT / "tests" / "test_words_words1.py").read_text(encoding="utf-8")
    assert [clingen_validity.TITLE, clingen_validity.LINE, clingen_validity.DISPUTED, clingen_validity.REFUTED,
            clingen_validity.INHERITED, clingen_validity.RECORD, clingen_validity.CREDIT,
            clingen_validity.GUIDE_WHAT] == [
        "Gene and disease link (ClinGen)",
        "ClinGen rates the evidence that {gene} causes {disease} as {classification}.",
        "ClinGen says the evidence that {gene} causes {disease} is disputed.",
        "ClinGen says the evidence does not support {gene} causing {disease}.",
        "Inherited as: {mode}.",
        "ClinGen's record",
        "Gene-Disease Validity classification obtained from the Clinical Genome Resource ({site}), accessed {date}.",
        "Gene and disease validity"]


# ------------------------------------------------------------------ the file and its builder

def test_the_committed_file():
    found = json.loads(clingen_validity.DATA_FILE.read_text(encoding="utf-8"))
    assert (found["url"], found["file_date"], found["licence"]) == (builder.URL, "2026-12-27", "CC0 1.0")
    assert found["sha256"] == "8db31397bafe8f1597aab736953a37cfe963c76ce65f3e80334c135994a7058c"
    assert (found["records_in_file"], len(found["rows"])) == (3771, 3710)
    seen = set()
    for row in found["rows"]:
        assert set(row) == {"gene", "disease_id", "classification", "mode", "report", "date"}
        assert re.fullmatch(r"MONDO_\d{7}", row["disease_id"]) and row["classification"] in clingen_validity.EVIDENCE
        assert row["mode"] in (None, "Autosomal dominant", "Autosomal recessive", "X-linked", "Semidominant",
                               "Mitochondrial")
        assert re.fullmatch(REPORT + r"(CGGV|CGGCIEX):assertion_\S+", row["report"])
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["date"])
        key = (row["gene"], row["disease_id"])
        assert key not in seen  # one record a pair
        seen.add(key)


HEAD = list(builder.HEAD)


def _file(*rows, day="FILE CREATED: 2026-12-27"):
    banner = ["+" * 11] * len(HEAD)
    lines = [[builder.BANNER] + [""] * 9, [day] + [""] * 9, banner, HEAD, banner, *rows]
    return "".join(",".join(f'"{cell}"' for cell in row) + "\n" for row in lines)


def _row(gene="A1", mondo="MONDO:0000001", moi="AD", said="Definitive", when="2024-03-14T16:00:00.000Z"):
    return (gene, "HGNC:1", "a disease", mondo, moi, "SOP10", said, REPORT + "x-1", when, "a panel")


def test_the_builder_reads_the_file_s_own_words():
    found = builder.document(_file(
        _row("B1", "MONDO:0000002", "XL", "Limited"),
        _row("A1", "MONDO:0000001", "AR", "Definitive"),
        _row("C1", "OMIM:1", "AD", "Strong"),                      # ClinGen names the disease by another id
        _row("D1", "MONDO:0000004", "UD", "Disputed")))
    assert [(r["gene"], r["disease_id"], r["classification"], r["mode"]) for r in found["rows"]] == [
        ("A1", "MONDO_0000001", "Definitive", "Autosomal recessive"),
        ("B1", "MONDO_0000002", "Limited", "X-linked"),
        ("D1", "MONDO_0000004", "Disputed", None)]
    assert (found["file_date"], found["records_in_file"]) == ("2026-12-27", 4)
    assert found["rows"][0]["date"] == "2024-03-14"


def test_one_pair_keeps_the_most_recent_record():
    found = builder.document(_file(
        _row("A1", said="Limited", when="2025-02-03T17:00:00.000Z"),
        _row("A1", said="Definitive", when="2019-01-01T00:00:00")))
    assert [(r["classification"], r["date"]) for r in found["rows"]] == [("Limited", "2025-02-03")]


def test_two_modes_classified_the_same_day_keep_the_one_with_the_most_evidence():
    """ClinGen curates some pairs twice, one mode each. One line a pair, so the page shows the stronger record."""
    rows = (_row("A1", moi="AD", said="Disputed"), _row("A1", moi="AR", said="Definitive"))
    for order in (rows, rows[::-1]):
        found = builder.document(_file(*order))
        assert [(r["classification"], r["mode"]) for r in found["rows"]] == [("Definitive", "Autosomal recessive")]


def test_spg7_is_that_case_in_the_committed_file():
    rows = [r for r in clingen_validity._document()["rows"]
            if (r["gene"], r["disease_id"]) == ("SPG7", "MONDO_0044970")]
    assert [(r["classification"], r["mode"]) for r in rows] == [("Definitive", "Autosomal recessive")]


@pytest.mark.parametrize("text", [
    _file(_row(said="Pretty good")),                 # a classification ClinGen did not use before
    _file(_row(moi="ZZ")),                           # a mode of inheritance it did not use before
    _file(_row(gene="A 1")),                         # not a gene symbol
    _file(_row(when="last Tuesday")),
    _file(_row(), day="FILE CREATED: yesterday"),
    _file(_row()).replace(builder.BANNER, "SOMETHING ELSE"),
    _file(_row()).replace("GENE SYMBOL", "GENE NAME"),
    _file(_row()).replace(REPORT, "https://example.com/"),
    "<html>an error page</html>"])
def test_the_builder_stops_on_a_file_written_another_way(text):
    with pytest.raises(builder.BuildError):
        builder.document(text)


@pytest.mark.skipif(not os.environ.get("INT9_BUILD"), reason="needs a real build's pages.sqlite and proteins.sqlite")
def test_the_counts_on_a_real_build():
    folder = pathlib.Path(os.environ["INT9_BUILD"])
    text = pathlib.Path(os.environ["INT9_FILE"]).read_bytes().decode("utf-8")
    found = builder.counts(text, folder / "pages.sqlite", folder / "proteins.sqlite")
    assert found["shown: listed disease pages with a line"] == 211
