"""Ticket INT8 (MAIN 18, 27 Dec 2026). Orphanet's facts about a rare disease, on its disease page.

EXAMPLE: Alexander disease (OrphaCode 58, exact MONDO_0008752) has ages "All ages" and inheritance "Autosomal dominant";
its Worldwide point prevalence class is "Unknown". Its page says "Usually starts: All ages." and "How it is inherited:
Autosomal dominant.", no "How common" line, and a credit that opens Orphanet's page for Alexander disease.

EXAMPLE (INT8b, MAIN 18): Huntington disease (MONDO_0007739) says "How common: 1-9 / 100 000 (Worldwide).", though no
expert has marked the record, and its ages read youngest first, "Usually starts: Childhood, Adolescent, Adult,
Elderly.", though the file has them the other way round.

Shreshth's written yes under the V2.0 freeze and the signed words were given in MAIN 18. No network: the committed file, a real saved disease page and small Orphadata files written here.
INT8_BUILD=<folder with pages.sqlite> and INT8_FILES=<folder with the three XML files> also count a real build.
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
from moonlight import clingen_dosage, description_credits, disease_page, guide_page, orphanet_facts  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures" / "emp1" / "hypertensive_disorder_page.json.gz"
RECORD = {"release": "26.12", "copy_built": "2026-12-20T00:00:00Z", "trials_checked": "2026-12-22"}
PAGE = "https://www.orpha.net/consor/cgi-bin/OC_Exp.php?lng=en&Expert="
CREDIT = ("Orphanet, 14 Dec 2026. CC BY 4.0. These figures are for research and do not replace a doctor's advice.")
CITED = ("Orphadata Science: Free access data from Orphanet. © INSERM 1999. Available on "
         "https://sciences.orphadata.com/. Data version 14 Dec 2026.")

spec = importlib.util.spec_from_file_location("build_orphanet_facts", ROOT / "scripts" / "build_orphanet_facts.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def _clear():
    orphanet_facts._by_id.cache_clear()
    orphanet_facts._document.cache_clear()


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    for setting in (orphanet_facts.SETTING, clingen_dosage.SETTING, description_credits.SETTING):
        monkeypatch.delenv(setting, raising=False)
    _clear()
    yield
    monkeypatch.undo()
    _clear()


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv(orphanet_facts.SETTING, "1")


def _row(monkeypatch, prevalence=(), ages=(), inheritance=(), ids=("Orphanet_7", "MONDO_0000007")):
    """Put one row in place of the committed file's."""
    row = {"ids": list(ids), "page": PAGE + "7", "prevalence": [list(p) for p in prevalence], "ages": list(ages),
           "inheritance": list(inheritance)}
    monkeypatch.setattr(orphanet_facts, "_document",
                        lambda: {"data_date": "2026-12-14", "rows": [row]})
    orphanet_facts._by_id.cache_clear()


def _disease(disease_id="MONDO_0008752", name="Alexander disease", proteins=()):
    saved = json.loads(gzip.decompress(FIX.read_bytes()))
    facts = copy.deepcopy(saved["facts"])
    facts["disease"].update(id=disease_id, name=name)
    row = {**saved, "id": disease_id, "facts": facts, "corrections": 0, "release": "26.12", "proteins": list(proteins),
           "proteins_total": len(proteins), **helper.P4.counts_of(facts)}
    row.setdefault("clues_main", 0)
    return disease_page.render(row, RECORD)


def _text(markup):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup))).strip()


def _group(page):
    found = re.findall(r'<section class="section" id="orphanet-facts".*?</section>', page, re.S)
    assert len(found) <= 1
    return found[0] if found else ""


def _lines(page):
    return [html.unescape(x) for x in re.findall(r"<p>(.*?)</p>", _group(page))]


# ------------------------------------------------------------------ the example

@pytest.mark.parametrize("disease_id", ["MONDO_0008752", "Orphanet_58"])
def test_alexander_disease(on, disease_id):
    page = _disease(disease_id)
    assert _text(_group(page)) == ("About this disease (Orphanet) Usually starts: All ages. "
                                   "How it is inherited: Autosomal dominant. " + CREDIT)
    assert re.findall(r'href="([^"]*)"', html.unescape(_group(page))) == [PAGE + "58"]


def test_huntington_disease(on):
    assert _lines(_disease("MONDO_0007739", "Huntington disease")) == [
        "How common: 1-9 / 100 000 (Worldwide).",
        "Usually starts: Childhood, Adolescent, Adult, Elderly.",
        "How it is inherited: Autosomal dominant."]


# ------------------------------------------------------------------ the switch

@pytest.mark.parametrize("value", [None, "", "0", "off"])
@pytest.mark.parametrize("described", ["", "1"])
def test_switch_off_changes_no_byte(monkeypatch, value, described):
    """Off, the page is main's: the pieces INT8 adds are the only difference between on and off."""
    monkeypatch.setenv(description_credits.SETTING, described)
    draw = (_disease, lambda: guide_page.render(medicines_on=True, proteins_on=True))
    if value is not None:
        monkeypatch.setenv(orphanet_facts.SETTING, value)
    off = [one() for one in draw]
    monkeypatch.setenv(orphanet_facts.SETTING, "1")
    on_ = [one() for one in draw]
    cited = CITED  # the small print as drawn
    drawn_credit = guide_page.unbroken(cited)
    guide_added = (" " + drawn_credit if described else guide_page.source_row("Orphanet", "", cited, "gp-what"))
    for before, after, added in zip(off, on_, (_group(on_[0]), guide_added)):
        assert added and after.count(added) == 1
        assert after.replace(added, "") == before
    assert "orphanet-facts" not in off[0] and "Orphadata" not in off[0] + off[1]


# ------------------------------------------------------------------ the Guide

def test_the_guide_cites_orphanet_as_asked_in_one_row(monkeypatch, on):
    rows = lambda: re.findall(r'<li><b>Orphanet</b> <span class="gp-what">(.*?)</span><small>(.*?)</small></li>',
                              guide_page._sources(proteins_on=True))
    assert [(what, _text(said)) for what, said in rows()] == [("", CITED.replace("CC BY 4.0", "CC\u00a0BY\u00a04.0"))]
    monkeypatch.setenv(description_credits.SETTING, "1")
    ((what, said),) = rows()
    assert what == "Rare disease descriptions"
    assert _text(said).replace("\u00a0", " ") == description_credits.ORPHANET_LINE + " " + CITED
    assert all("Orphadata" not in line for _name, _what, line in guide_page.SOURCES)  # /add, llms.txt, MCP


# ------------------------------------------------------------------ each line alone

@pytest.mark.parametrize("facts,line", [
    ({"prevalence": [("Worldwide", "1-9 / 100 000", True)]}, "How common: 1-9 / 100 000 (Worldwide)."),
    ({"ages": ["Childhood", "Infancy"]}, "Usually starts: Infancy, Childhood."),           # youngest first
    ({"inheritance": ["Autosomal recessive", "Autosomal dominant"]},
     "How it is inherited: Autosomal recessive, Autosomal dominant."),
])
def test_each_line_alone(on, monkeypatch, facts, line):
    _row(monkeypatch, **facts)
    assert _lines(_disease("MONDO_0000007")) == [line]


def test_all_three_in_order(on, monkeypatch):
    _row(monkeypatch, prevalence=[("Europe", "<1 / 1 000 000", True)], ages=["Adult"], inheritance=["Y-linked"])
    page = _disease("Orphanet_7")
    assert _lines(page) == ["How common: <1 / 1 000 000 (Europe).", "Usually starts: Adult.",
                            "How it is inherited: Y-linked."]
    assert "&lt;1 / 1 000 000" in _group(page)


@pytest.mark.parametrize("prevalence,line", [
    ([("Europe", "1-5 / 10 000", True), ("Worldwide", ">1 / 1000", False)], "How common: >1 / 1000 (Worldwide)."),
    ([("Worldwide", ">1 / 1000", False), ("Europe", "1-5 / 10 000", True)], "How common: >1 / 1000 (Worldwide)."),
    ([("Europe", "1-5 / 10 000", False)], "How common: 1-5 / 10 000 (Europe)."),
    ([("Worldwide", "Unknown", True), ("Europe", "1-5 / 10 000", False)], "How common: 1-5 / 10 000 (Europe)."),
    ([("Worldwide", "Not yet documented", False), ("Europe", "Unknown", False)], None),
])
def test_how_common_is_any_record_worldwide_then_europe(on, monkeypatch, prevalence, line):
    _row(monkeypatch, prevalence=prevalence)
    assert _lines(_disease("MONDO_0000007")) == ([line] if line else [])


@pytest.mark.parametrize("records,value", [
    ([(">1 / 1000", False), ("1-5 / 10 000", True)], "1-5 / 10 000"),                  # the expert's mark wins
    ([("1-5 / 10 000", False), ("1-9 / 1 000 000", False)], "1-9 / 1 000 000"),        # else the rarest class
    ([("6-9 / 10 000", True), ("<1 / 1 000 000", True), ("Unknown", True)], "<1 / 1 000 000"),
])
def test_several_classes_for_one_place_pick_the_same_one_in_any_order(on, monkeypatch, records, value):
    for order in (records, records[::-1]):
        _row(monkeypatch, prevalence=[("Worldwide", said, mark) for said, mark in order])
        assert _lines(_disease("MONDO_0000007")) == [f"How common: {value} (Worldwide)."]


def test_ages_are_youngest_first_and_a_term_not_in_the_list_goes_last(on, monkeypatch):
    every = ["All ages", "Elderly", "Adult", "Adolescent", "Childhood", "Infancy", "Neonatal", "Antenatal"]
    _row(monkeypatch, ages=["Zebra", *every, "Another"], inheritance=["Y-linked", "Autosomal dominant"])
    assert _lines(_disease("MONDO_0000007")) == [
        "Usually starts: " + ", ".join(every[::-1] + ["Zebra", "Another"]) + ".",
        "How it is inherited: Y-linked, Autosomal dominant."]                          # inheritance: the file's order


def test_a_term_that_says_there_is_no_answer_is_never_drawn(on, monkeypatch):
    _row(monkeypatch, ages=["No data available", "Not yet documented"],
         inheritance=["Not applicable", "Unknown", "No data available", "Not yet documented"])
    assert _group(_disease("MONDO_0000007")) == ""
    _row(monkeypatch, inheritance=["Not applicable", "Autosomal dominant"])
    assert _lines(_disease("MONDO_0000007")) == ["How it is inherited: Autosomal dominant."]


def test_only_the_exact_id(on, monkeypatch):
    _row(monkeypatch, ages=["Adult"])
    assert _group(_disease("MONDO_0000007")) and _group(_disease("Orphanet_7"))
    for other in ("MONDO_0000008", "Orphanet_70", "EFO_0000007", "HP_0000007"):
        assert _group(_disease(other, "Alexander disease")) == ""  # never a name either


def test_it_sits_after_the_proteins_and_after_gene_dosage(on, monkeypatch):
    monkeypatch.setenv(clingen_dosage.SETTING, "1")
    _row(monkeypatch, ages=["Adult"], ids=("MONDO_0018544",))
    page = _disease("MONDO_0018544", "adrenoleukodystrophy", [{"symbol": "ABCD1", "name": "x"}])
    places = [page.index(x) for x in ('id="proteins"', 'id="gene-dosage"', 'id="orphanet-facts"',
                                      'id="left-out-title"')]
    assert places == sorted(places)


def test_no_new_css(on):
    page = _disease()
    style = "".join(re.findall(r"<style>(.*?)</style>", page, re.S))
    for name in {c for classes in re.findall(r'class="([^"]*)"', _group(page)) for c in classes.split()}:
        assert f".{name}" in style, name


# ------------------------------------------------------------------ the builder

EXACT = "E (Exact mapping: the two concepts are equivalent)"
NARROWER = "NTBT (ORPHAcode is narrower than the targeted code used to represent it)"
BROADER = "BTNT (ORPHAcode is broader than the targeted code used to represent it)"


def _file(*disorders, extra=""):
    return (f'<NJDBOR date="2026-12-14 08:00:00" version="1.0"><DisorderList count="{len(disorders)}">'
            + "".join(disorders) + f"</DisorderList>{extra}</NJDBOR>").encode()


def _entry(code, inner="", active="true"):
    state = f"<Active>{active}</Active>" if active else ""
    return f"<Disorder><Name>x</Name>{state}<OrphaCode>{code}</OrphaCode>{inner}</Disorder>"


def _refs(*refs, extra=""):
    return "<DisorderExternalReferenceSourceAssociationList>" + "".join(
        f"<DisorderExternalReferenceSourceAssociation><DisorderMappingProximityRelationship><Name>{how}</Name>"
        f"</DisorderMappingProximityRelationship><Reference>{number}</Reference><ExternalReferenceSource>"
        f"<Source>{source}</Source></ExternalReferenceSource>{extra}</DisorderExternalReferenceSourceAssociation>"
        for source, number, how in refs) + "</DisorderExternalReferenceSourceAssociationList>"


def _prev(*records, extra=""):
    return "<DisorderPrevalenceAssociationList>" + "".join(
        f"<DisorderPrevalenceAssociation><Prevalence><PrevalenceType><Name>{kind}</Name></PrevalenceType>"
        f"<ExpertValidation>{mark}</ExpertValidation><PrevalenceClass><Name>{html.escape(said)}</Name></PrevalenceClass>"
        f"<PrevalenceContinent><Name>{place}</Name></PrevalenceContinent>{extra}</Prevalence>"
        f"</DisorderPrevalenceAssociation>" for kind, place, said, mark in records) + "</DisorderPrevalenceAssociationList>"


def _ages(ages=(), ways=()):
    return ("<DisorderAverageAgeOfOnsetAssociationList>" + "".join(
        f"<A><AverageAgeOfOnset><Name>{a}</Name></AverageAgeOfOnset></A>" for a in ages)
        + "</DisorderAverageAgeOfOnsetAssociationList><DisorderTypeOfInheritanceAssociationList>" + "".join(
        f"<A><TypeOfInheritance><Name>{w}</Name></TypeOfInheritance></A>" for w in ways)
        + "</DisorderTypeOfInheritanceAssociationList>")


def _three(product1, prevalence=(), ages=()):
    names = builder.FILES
    return {names[0]: _file(*product1), names[1]: _file(*(prevalence or [_entry("1", active="")])),
            names[2]: _file(*(ages or [_entry("1", active="")]))}


def _built(product1, codes, **files):
    ages = [_entry(c, _ages(["Adult"]), active="") for c in codes]
    return {r["ids"][0]: r["ids"][1:] for r in builder.document(_three(product1, ages=ages, **files))["rows"]}


def test_a_narrower_or_broader_match_is_not_a_match(on, monkeypatch):
    found = _built([_entry("1", _refs(("MONDO", "0000001", NARROWER), ("MONDO", "0000002", BROADER),
                                      ("OMIM", "3", EXACT), ("MONDO", "44", EXACT)))], ["1"])
    assert found == {"Orphanet_1": ["MONDO_0000044"]}  # the leading zeros the file leaves off are put back
    _row(monkeypatch, ages=["Adult"], ids=("Orphanet_1", *found["Orphanet_1"]))
    assert _group(_disease("MONDO_0000044"))
    assert _group(_disease("MONDO_0000001")) == _group(_disease("MONDO_0000002")) == ""


def test_an_id_two_entries_call_exact_goes_to_neither_and_an_inactive_entry_is_left_out():
    product1 = [_entry("1", _refs(("MONDO", "5", EXACT), ("MONDO", "6", EXACT))),
                _entry("2", _refs(("MONDO", "0000005", EXACT))),
                _entry("3", _refs(("MONDO", "6", EXACT)), active="false")]
    assert _built(product1, ["1", "2", "3"]) == {"Orphanet_1": ["MONDO_0000006"], "Orphanet_2": []}


def test_the_builder_keeps_two_records_for_one_place():
    found = builder.document(_three(
        [_entry("1")],
        prevalence=[_entry("1", _prev(("Point prevalence", "Europe", "1-5 / 10 000", ""),
                                      ("Point prevalence", "Europe", "1-9 / 100 000", "")), active="")]))
    assert found["rows"][0]["prevalence"] == [["Europe", "1-5 / 10 000", False], ["Europe", "1-9 / 100 000", False]]


def test_the_builder_keeps_point_prevalence_and_the_file_s_order():
    found = builder.document(_three(
        [_entry("1")],
        prevalence=[_entry("1", _prev(("Annual incidence", "Worldwide", "1-9 / 100 000", "true"),
                                      ("Point prevalence", "Europe", "<1 / 1 000 000", "true"),
                                      ("Point prevalence", "Worldwide", "Unknown", ""),
                                      ("Point prevalence", "Africa", ">1 / 1000", "true")), active="")],
        ages=[_entry("1", _ages(["Elderly", "Adult"], ["Y-linked", "Autosomal dominant"]), active="")]))
    assert found["rows"] == [{"ids": ["Orphanet_1"], "page": PAGE + "1",
                              "prevalence": [["Worldwide", "Unknown", False], ["Europe", "<1 / 1 000 000", True]],
                              "ages": ["Elderly", "Adult"], "inheritance": ["Y-linked", "Autosomal dominant"]}]
    assert found["data_date"] == "2026-12-14"


@pytest.mark.parametrize("files", [
    _three([_entry("1", "<NewColumn/>")]),
    _three([_entry("1", _refs(("MONDO", "1", EXACT), extra="<NewColumn/>"))]),
    _three([_entry("1")], prevalence=[_entry("1", _prev(("Point prevalence", "Europe", "Unknown", ""),
                                                        extra="<NewColumn/>"), active="")]),
    _three([_entry("1")], prevalence=[_entry("1", "<NewColumn/>", active="")]),
    _three([_entry("1")], ages=[_entry("1", "<NewColumn/>", active="")]),
    _three([_entry("1")], prevalence=[_entry("1", _prev(("Point prevalence", "Europe", "1 in 10", "")), active="")]),
    _three([_entry("1")], ages=[_entry("1", _ages(["Teenage"]), active="")]),
    _three([_entry("1")], ages=[_entry("1", _ages(ways=["Dominant"]), active="")]),
    _three([_entry("1", _refs(("MONDO", "1", "Close enough")))]),
    _three([_entry("1", _refs(("MONDO", "MONDO:1", EXACT)))]),
    {**_three([_entry("1")]), builder.FILES[1]: b"<html>an error page</html>"},
    {**_three([_entry("1")]), builder.FILES[2]: _file(_entry("1", active="")).replace(b"2026-12-14", b"2027-01-02")},
])
def test_the_builder_stops_on_a_file_written_another_way(files):
    with pytest.raises(builder.BuildError):
        builder.document(files)


# ------------------------------------------------------------------ the committed file

def test_the_committed_file():
    found = json.loads(orphanet_facts.DATA_FILE.read_text(encoding="utf-8"))
    assert (found["url"], found["data_date"], found["licence"]) == (builder.BASE, "2026-12-14", "CC BY 4.0")
    assert set(found["files"]) == set(builder.FILES)
    assert found["files"]["en_product1.xml"]["sha256"] == "ac15922c32b6cb61aad3a6a6e9087dcab51fbd337d41ffd4d59a914715c09174"
    ids = [i for row in found["rows"] for i in row["ids"]]
    assert len(ids) == len(set(ids)), "a page id in two rows"
    for row in found["rows"]:
        assert set(row) == {"ids", "page", "prevalence", "ages", "inheritance"}
        code = row["ids"][0].removeprefix("Orphanet_")
        assert code.isdigit() and row["page"] == PAGE + code
        assert all(re.fullmatch(r"MONDO_\d{7}", i) for i in row["ids"][1:])


@pytest.mark.skipif(not os.environ.get("INT8_BUILD"), reason="needs a real build's pages.sqlite and the three files")
def test_the_counts_on_a_real_build():
    folder = pathlib.Path(os.environ["INT8_FILES"])
    found = builder.document({name: (folder / name).read_bytes() for name in builder.FILES})
    assert found == json.loads(orphanet_facts.DATA_FILE.read_text(encoding="utf-8"))  # the committed file, rebuilt
    counted = builder.counts(found, pathlib.Path(os.environ["INT8_BUILD"]) / "pages.sqlite")
    print(json.dumps(counted, indent=1))
    assert counted["as drawn"]["pages with the group"] > 0


def test_the_words_are_signed():
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    said = {f"orphanet_facts.{n}": getattr(orphanet_facts, n) for n in ("TITLE", "COMMON", "STARTS", "INHERITED", "CREDIT")}
    said.update({f"guide_page.ORPHANET_FACTS_SOURCE/{n}": t for n, t in enumerate(guide_page.ORPHANET_FACTS_SOURCE)})
    for key, text in said.items():
        assert (rows[key]["text"], rows[key]["signed_by"], rows[key]["signed_on"]) == (text, "Shreshth", "2026-12-27")
