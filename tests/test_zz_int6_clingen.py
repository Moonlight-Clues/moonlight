"""Ticket INT6 (MAIN 18, 26 Dec 2026). ClinGen's gene dosage rulings on a disease page and in the science box.

EXAMPLE: ClinGen scores losing one copy of ABCD1 as 3 for adrenoleukodystrophy (MONDO_0018544). That page, and no
other, says "ClinGen: losing one copy of ABCD1 causes adrenoleukodystrophy. Evidence: Sufficient evidence for dosage
pathogenicity." and the line opens ClinGen's report for ABCD1. ClinGen scores all eight Leigh syndrome genes
(MONDO_0009723) as 30, "both copies", so that page shows nothing.

The words are PENDING. No network: the committed file, a real saved disease page, and the protein page's own code.
INT6_BUILD=<folder with pages.sqlite and proteins.sqlite> also counts the pages of a real build.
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
from moonlight import clingen_dosage, disease_page, guide_page, protein_page, protein_science, science_box  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures" / "emp1" / "hypertensive_disorder_page.json.gz"
RECORD = {"release": "26.12", "copy_built": "2026-12-20T00:00:00Z", "trials_checked": "2026-12-22"}
REPORT = "https://search.clinicalgenome.org/kb/gene-dosage/"
SAID = {3: "Sufficient evidence for dosage pathogenicity", 2: "Some evidence for dosage pathogenicity",
        1: "Little evidence for dosage pathogenicity"}
NEVER = {0: "No evidence available", 30: "Gene associated with autosomal recessive phenotype",
         40: "Dosage sensitivity unlikely"}
CREDIT = ("Gene Dosage Sensitivity classification obtained from the Clinical Genome Resource "
          "(www.clinicalgenome.org), accessed 26 Dec 2026.")

spec = importlib.util.spec_from_file_location("build_clingen_dosage", ROOT / "scripts" / "build_clingen_dosage.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.delenv(clingen_dosage.SETTING, raising=False)
    clingen_dosage._shown.cache_clear()
    yield
    clingen_dosage._shown.cache_clear()


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv(clingen_dosage.SETTING, "1")
    monkeypatch.setenv(protein_science.SETTING, "1")


def _rows(monkeypatch, *rows):
    """Put these rulings in place of the committed file's: (gene, disease id, kind, score)."""
    found = [{"gene": g, "disease_id": d, "kind": k, "score": s, "wording": {**SAID, **NEVER}[s], "report": REPORT + g}
             for g, d, k, s in rows]
    monkeypatch.setattr(clingen_dosage, "_document", lambda: {"file_date": "2026-12-26", "rows": found})
    clingen_dosage._shown.cache_clear()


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
    found = re.findall(r'<section class="section" id="gene-dosage".*?</section>', page, re.S)
    assert len(found) <= 1
    return found[0] if found else ""


def _part(page):
    found = re.findall(r'<section class="sci-part" aria-labelledby="sci-dosage-h">.*?</section>', page, re.S)
    assert len(found) <= 1
    return found[0] if found else ""


# ------------------------------------------------------------------ the switch

@pytest.mark.parametrize("value", [None, "", "0", "off"])
def test_switch_off_changes_no_byte(monkeypatch, value):
    """Off, the page is main's: the pieces INT6 adds are the only difference between on and off."""
    monkeypatch.setenv(protein_science.SETTING, "1")
    _rows(monkeypatch, ("ERBB2", "MONDO_0018544", "loss", 3))
    named = ("MONDO_0018544", "x", "adrenoleukodystrophy")
    draw = (_disease, lambda: _protein("ERBB2", named), lambda: guide_page.render(medicines_on=True, proteins_on=True))
    if value is not None:
        monkeypatch.setenv(clingen_dosage.SETTING, value)
    off = [one() for one in draw]
    monkeypatch.setenv(clingen_dosage.SETTING, "1")
    on = [one() for one in draw]
    guide = guide_page.source_row(*guide_page.CLINGEN_SOURCE, "gp-what")
    for before, after, added in zip(off, on, (_group(on[0]), _part(on[1]), guide)):
        assert added and after.count(added) == 1
        assert after.replace(added, "") == before
        assert "ClinGen" not in before and "clinicalgenome" not in before


# ------------------------------------------------------------------ a disease page

def test_a_pair_clingen_names_shows_one_line_with_its_link(on):
    group = _group(_disease())
    assert _text(group) == ("Gene dosage (ClinGen) ClinGen: losing one copy of ABCD1 causes adrenoleukodystrophy. "
                            "Evidence: Sufficient evidence for dosage pathogenicity. " + CREDIT.replace(
                                "(www.clinicalgenome.org)", "( www.clinicalgenome.org )"))
    assert group.count("<li>") == 1
    assert re.findall(r'href="([^"]*)"', group) == [REPORT + "ABCD1", "https://www.clinicalgenome.org"]


def test_the_gain_line(on, monkeypatch):
    _rows(monkeypatch, ("PLP1", "MONDO_0018544", "loss", 3), ("PLP1", "MONDO_0018544", "gain", 1))
    said = _text(_group(_disease()))
    assert ("ClinGen: gaining a copy of PLP1 causes adrenoleukodystrophy. "
            "Evidence: Little evidence for dosage pathogenicity.") in said
    assert said.index("losing one copy") < said.index("gaining a copy")


@pytest.mark.parametrize("score", sorted(NEVER))
def test_scores_0_30_and_40_show_nothing(on, monkeypatch, score):
    for kind in ("loss", "gain"):
        _rows(monkeypatch, ("ERBB2", "MONDO_0018544", kind, score))
        assert _group(_disease()) == ""
        assert _part(_protein("ERBB2", ("MONDO_0018544", "x", "x"))) == ""


def test_leigh_syndrome_shows_nothing(on):
    """The report's top page: eight genes, every one score 30."""
    rows = [r for r in clingen_dosage._document()["rows"] if r["disease_id"] == "MONDO_0009723"]
    assert [r["score"] for r in rows] == [30] * 8
    assert _group(_disease("MONDO_0009723", "Leigh syndrome")) == ""


def test_only_the_exact_disease_and_the_exact_gene(on, monkeypatch):
    _rows(monkeypatch, ("ERBB2", "MONDO_0018544", "loss", 3))
    assert _group(_disease("MONDO_0018545", "another")) == ""
    named = ("MONDO_0018544", "x", "adrenoleukodystrophy")
    assert _part(_protein("ERBB2", named)) and _part(_protein("ERBB3", named)) == ""
    assert not clingen_dosage.for_gene("erbb2")


def test_names_are_escaped(on, monkeypatch):
    _rows(monkeypatch, ("ERBB2", "MONDO_0018544", "loss", 3))
    assert "a &lt;b&gt; {gene}" in _group(_disease(name="a <b> {gene}"))


# ------------------------------------------------------------------ the science box

def test_the_science_box_has_it_after_sci2_s_parts(on, monkeypatch):
    _rows(monkeypatch, ("ERBB2", "MONDO_0018544", "loss", 2))
    facts = {"pathways": [["R-HSA-1", "P", "T"]], "lof": {"seen": 2, "expected": 34.0, "upper": 0.2}}
    monkeypatch.setattr(protein_page, "pathway_facts", lambda _row: facts)
    page = _protein("ERBB2", ("MONDO_0018544", "x", "adrenoleukodystrophy"))
    part = _part(page)
    assert ("ClinGen: losing one copy of ERBB2 causes adrenoleukodystrophy. "
            "Evidence: Some evidence for dosage pathogenicity.") in _text(part)
    assert re.findall(r'href="([^"]*)"', part) == [REPORT + "ERBB2", "https://www.clinicalgenome.org"]
    places = [page.index(f'id="{i}"') for i in ("sci-paths-h", "sci-lof-h", "sci-dosage-h", "sci-ids-h")]
    assert places == sorted(places)


def test_a_disease_with_no_page_here_has_no_name_so_no_line(on, monkeypatch):
    _rows(monkeypatch, ("ERBB2", "MONDO_0018544", "loss", 3))
    assert _part(_protein("ERBB2")) == ""


def test_no_box_no_line(on, monkeypatch):
    _rows(monkeypatch, ("ERBB2", "MONDO_0018544", "loss", 3))
    monkeypatch.delenv(protein_science.SETTING)
    assert "clinicalgenome" not in _protein("ERBB2", ("MONDO_0018544", "x", "x"))


# ------------------------------------------------------------------ what it never says

def test_no_direction_ranking_or_medicine_word(on):
    """Every line the committed file can draw, with a neutral disease name."""
    rows = [r for r in clingen_dosage._document()["rows"] if r["score"] in clingen_dosage.SHOWN]
    assert len(rows) == 564
    said = " ".join(clingen_dosage.line(dict(r, gene="G"), "D") for r in rows) + _text(_group(_disease()))
    assert not re.search(r"\b(up|down|turns?|raises?|lowers?|increases?|decreases?|activat\w*|inhibit\w*|block\w*|more|less|"
                         r"better|likel\w*|medicines?|drugs?|treat\w*|direction|points?|rank\w*|price|paid)\b", said, re.I)


def test_no_new_css(on):
    page = _disease()
    used = re.findall(r'class="([^"]*)"', _group(page))
    style = "".join(re.findall(r"<style>(.*?)</style>", page, re.S))
    for name in {c for classes in used for c in classes.split()}:
        assert f".{name}" in style, name
    for name in {c for classes in re.findall(r'class="([^"]*)"', clingen_dosage.science_part(
            "ABCD1", lambda ids: dict.fromkeys(ids, "x"))) for c in classes.split()}:
        assert f".{name}" in science_box.CSS, name


# ------------------------------------------------------------------ the file and its builder

def test_the_committed_file():
    found = json.loads(clingen_dosage.DATA_FILE.read_text(encoding="utf-8"))
    assert (found["url"], found["file_date"], found["licence"]) == (builder.URL, "2026-12-26", "CC0 1.0")
    assert found["sha256"] == "6f201e68f3103f24e9037bde7d0d0a077780a9032e226ab6397fc9709644196e"  # the file INT6S counted
    for row in found["rows"]:
        assert set(row) == {"gene", "disease_id", "kind", "score", "wording", "report"}
        assert re.fullmatch(r"MONDO_\d{7}", row["disease_id"]) and row["kind"] in ("loss", "gain")
        assert row["wording"] == {**SAID, **NEVER}[row["score"]] and row["report"] == REPORT + row["gene"]


HEAD = ["Gene Symbol", "Haploinsufficiency Score", "Haploinsufficiency Description", "Triplosensitivity Score",
        "Triplosensitivity Description", "Haploinsufficiency Disease ID", "Triplosensitivity Disease ID"]


def _file(*rows, day="#26 Dec,2026"):
    return "\n".join(["#ClinGen Gene Curation Results", day, "#" + "\t".join(HEAD), *("\t".join(r) for r in rows)]) + "\n"


def test_the_builder_reads_the_file_s_own_words():
    found = builder.document(_file(
        ("B1", "3", SAID[3], "1", SAID[1], "MONDO:0000002", "MONDO:0000003"),
        ("A1", "30", NEVER[30], "Not yet evaluated", "Not yet evaluated", "MONDO:0000001", "MONDO:0000001"),
        ("C1", "1", SAID[1], "-1", "", "", "MONDO:0000004"),       # no disease id; a score ClinGen gives no words
        ("D1", "2", SAID[2], "0", NEVER[0], "OMIM:1", "")))
    assert [(r["gene"], r["disease_id"], r["kind"], r["score"]) for r in found["rows"]] == [
        ("A1", "MONDO_0000001", "loss", 30), ("B1", "MONDO_0000002", "loss", 3), ("B1", "MONDO_0000003", "gain", 1)]
    assert found["file_date"] == "2026-12-26"


@pytest.mark.parametrize("text", [
    _file(("A1", "3", "Something else", "0", NEVER[0], "MONDO:0000001", "")),
    _file(("A1", "7", "New", "0", NEVER[0], "MONDO:0000001", "")),
    _file(("A 1", "3", SAID[3], "0", NEVER[0], "MONDO:0000001", "")),
    _file(("A1", "3", SAID[3], "0", NEVER[0], "MONDO:0000001", ""), day="#yesterday"),
    "<html>an error page</html>"])
def test_the_builder_stops_on_a_file_written_another_way(text):
    with pytest.raises(builder.BuildError):
        builder.document(text)


@pytest.mark.skipif(not os.environ.get("INT6_BUILD"), reason="needs a real build's pages.sqlite and proteins.sqlite")
def test_the_counts_on_a_real_build():
    folder = pathlib.Path(os.environ["INT6_BUILD"])
    text = pathlib.Path(os.environ["INT6_FILE"]).read_bytes().decode("utf-8")
    found = list(builder.counts(text, folder / "pages.sqlite", folder / "proteins.sqlite").values())
    assert found[1:3] == [113, 182]  # INT6S's counts: any score


def test_the_words_are_pending():
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    for name in ("TITLE", "LOSS", "GAIN", "CREDIT"):
        assert rows[f"clingen_dosage.{name}"]["text"] == getattr(clingen_dosage, name)
        assert rows[f"clingen_dosage.{name}"]["signed_by"] == "Pending V2.0"
