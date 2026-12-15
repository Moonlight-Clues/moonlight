"""Ticket SEARCHP1 (MAIN 14, 14 Dec 2026). Search finds proteins by full name, British spelling and alias.

Today "haemoglobin" matches no protein, "hemoglobin" gives only diseases and one medicine, and "p53"
finds nothing. A protein is also found by its full name (proteins.sqlite's name), its Open Targets
synonyms (moonlight/protein_synonyms.json, made by scripts/build_proteins.py synonyms) and British or
American spelling (haem/hem, oe/e, ae/e, -our/-or). Found by, never shown: the row shows the symbol.
A family name offers its members on the exact-match list a visitor picks from. The site search and
moonlight_search alike. Disease and medicine results for these words do not change.

The names below are Open Targets 26.12's own (the copy's target table, checked 14 Dec 2026); the
diseases and the medicine are the live site's rows for "hemoglobin" on 14 Dec 2026.
"""

import importlib.util
import json
import pathlib
import sqlite3

import pytest

from moonlight import one_search
from moonlight.one_search import Entry, Names

ROOT = pathlib.Path(__file__).resolve().parent.parent

PROTEINS = [  # id, slug, symbol, full name (Open Targets 26.12)
    ("ENSG00000141510", "tp53", "TP53", "tumor protein p53"),
    ("ENSG00000067369", "tp53bp1", "TP53BP1", "tumor protein p53 binding protein 1"),
    ("ENSG00000244734", "hbb", "HBB", "hemoglobin subunit beta"),
    ("ENSG00000206172", "hba1", "HBA1", "hemoglobin subunit alpha 1"),
    ("ENSG00000188536", "hba2", "HBA2", "hemoglobin subunit alpha 2"),
    ("ENSG00000223609", "hbd", "HBD", "hemoglobin subunit delta"),
    ("ENSG00000146648", "egfr", "EGFR", "epidermal growth factor receptor"),
]
TP53_SYNONYMS = ["P53", "LFS1", "BCC7", "tumor suppressor p53", "cellular tumor antigen p53"]
DISEASES = [
    Entry("disease", "EFO_1001797", "hemoglobin-sc-disease", "Hemoglobin SC Disease"),
    Entry("disease", "MONDO_0044348", "hemoglobinopathy", "Hemoglobinopathy"),
    Entry("disease", "MONDO_0001117", "methemoglobinemia", "Methemoglobinemia"),
    Entry("disease", "MONDO_0007254", "breast-cancer", "Breast cancer"),
    Entry("disease", "MONDO_0018874", "acute-myeloid-leukemia", "Acute myeloid leukemia"),
]
MEDICINES = [Entry("medicine", "CHEMBL2109162", "hemoglobin-glutamer", "Hemoglobin Glutamer")]
HEMOGLOBINS = {"HBB", "HBA1", "HBA2", "HBD"}


def _names(with_proteins=True, synonyms=True):
    entries = list(DISEASES) + list(MEDICINES)
    protein_names = {}
    if with_proteins:
        entries += [Entry("protein", i, slug, symbol) for i, slug, symbol, _name in PROTEINS]
        protein_names = {i: [name] for i, _slug, _symbol, name in PROTEINS}
        if synonyms:
            protein_names["ENSG00000141510"] += TP53_SYNONYMS
    return Names(entries, hidden_names={("disease", "MONDO_0018874"): ["AML"]}, protein_names=protein_names)


def _symbols(hits):
    return [hit.entry.name for hit in hits]


def _not_proteins(found):
    """The disease and medicine rows, as the page lists them."""
    return ([(h.entry.kind, h.entry.id) for h in found.exact if h.entry.kind != "protein"],
            [(kind.key, [h.entry.id for h in hits]) for kind, hits in found.groups if kind.key != "protein"])


# ------------------------------------------------------------- the four words

@pytest.mark.parametrize("typed", ["haemoglobin", "hemoglobin", "Haemoglobin", "HEMOGLOBIN"])
def test_a_family_name_offers_its_members_on_the_pick_list(typed):
    found = _names().search(typed)
    assert set(_symbols(found.exact)) == HEMOGLOBINS
    assert all(hit.also is None for hit in found.exact)  # found by, never shown
    assert found.straight_to is None  # several members: the visitor picks


def _with_cd163(typed):
    entries = list(DISEASES) + [Entry("protein", i, slug, symbol) for i, slug, symbol, _n in PROTEINS]
    entries += [Entry("protein", "ENSG00000177575", "cd163", "CD163"), Entry("protein", "ENSG00000100000", "hbz", "HBZ")]
    protein_names = {i: [name] for i, _s, _y, name in PROTEINS}
    protein_names["ENSG00000177575"] = ["scavenger receptor cysteine-rich type 1 protein M130",
                                        "haemoglobin scavenger receptor"]
    protein_names["ENSG00000100000"] = ["hemoglobin subunit zeta"]
    return Names(entries, protein_names=protein_names).search(typed)


@pytest.mark.parametrize("typed", ["haemoglobin", "hemoglobin"])
def test_a_family_list_takes_no_protein_found_only_by_an_alias(typed):
    """SEARCHP2: CD163 is matched only by its alias; it goes to the Proteins group, not the pick list."""
    found = _with_cd163(typed)
    assert set(_symbols(found.exact)) == HEMOGLOBINS | {"HBZ"}
    proteins = [hit.entry.name for kind, hits in found.groups if kind.key == "protein" for hit in hits]
    assert "CD163" in proteins and "CD163" not in _symbols(found.exact)


@pytest.mark.parametrize("typed", ["p53", "P53"])
def test_p53_finds_tp53_by_its_synonym(typed):
    found = _names().search(typed)
    assert _symbols(found.exact) == ["TP53"]
    assert found.exact[0].also is None
    assert found.straight_to.href == "/protein/tp53"


@pytest.mark.parametrize("typed", ["tumour protein p53", "tumor protein p53", "Tumour Protein P53"])
def test_the_full_name_in_either_spelling_finds_tp53_first(typed):
    found = _names().search(typed)
    assert _symbols(found.exact) == ["TP53"]
    assert found.first.entry.href == "/protein/tp53"
    # the proteins whose names start with these words are offered below it
    assert [(kind.key, _symbols(hits)) for kind, hits in found.groups] == [("protein", ["TP53BP1"])]


def test_a_name_synonym_finds_its_protein():
    assert _symbols(_names().search("tumour suppressor p53").exact) == ["TP53"]


@pytest.mark.parametrize("typed", ["haemoglobin", "hemoglobin", "p53", "tumour protein p53"])
def test_disease_and_medicine_results_for_these_words_are_unchanged(typed):
    assert _not_proteins(_names().search(typed)) == _not_proteins(_names(with_proteins=False).search(typed))


def test_hemoglobin_still_lists_the_same_diseases_and_medicine():
    found = _names().search("hemoglobin")
    groups = {kind.key: _symbols(hits) for kind, hits in found.groups}
    assert groups == {"disease": ["Hemoglobin SC Disease", "Hemoglobinopathy", "Methemoglobinemia"],
                      "medicine": ["Hemoglobin Glutamer"]}


# --------------------------------------------- nothing else is changed by it

def test_a_whole_match_of_another_page_keeps_the_proteins_out():
    """A protein's name or synonym is read only when nothing matched whole, so "AML" (a disease's other
    name) still goes straight to the disease even if a protein had AML as a synonym."""
    names = Names(DISEASES + [Entry("protein", "P1", "x", "XYZ")], hidden_names={("disease", "MONDO_0018874"): ["AML"]},
                  protein_names={"P1": ["AML", "acute myeloid leukemia protein"]})
    found = names.search("AML")
    assert _symbols(found.exact) == ["Acute myeloid leukemia"] and found.straight_to.id == "MONDO_0018874"
    assert names.search("acute myeloid leukemia").straight_to.id == "MONDO_0018874"


def test_a_symbol_still_goes_straight_to_its_page():
    assert _names().search("EGFR").straight_to.href == "/protein/egfr"
    assert _names().search("HBB").straight_to.href == "/protein/hbb"


def test_the_spelling_pairs_are_read_for_protein_names_only():
    assert one_search.us_spelling("haemoglobin") == "hemoglobin"
    assert one_search.us_spelling("oestrogen receptor") == "estrogen receptor"
    assert one_search.us_spelling("tumours") == "tumors"
    # a disease is not found by a changed spelling: its own search is untouched
    assert _names().search("haemoglobinopathy").rows == []


def test_a_short_word_never_offers_a_family():
    """Rule 6: under four letters only whole names. "hem" is the start of no name, whole."""
    assert _names().search("hem").rows == []


def test_a_big_family_goes_in_the_proteins_group():
    many = [Entry("protein", f"S{n}", f"slc{n}", f"SLC{n}") for n in range(one_search.FAMILY_MOST + 1)]
    names = Names(many, protein_names={e.id: [f"solute carrier family {n}"] for n, e in enumerate(many)})
    found = names.search("solute carrier")
    assert found.exact == () and found.straight_to is None
    assert [(kind.key, len(hits)) for kind, hits in found.groups] == [("protein", one_search.FAMILY_MOST + 1)]


def test_one_member_alone_is_not_an_exact_match():
    names = Names([Entry("protein", "P1", "abc1", "ABC1")], protein_names={"P1": ["alpha beta gamma 1"]})
    found = names.search("alpha beta")
    assert found.exact == () and _symbols(found.rows) == ["ABC1"] and found.straight_to is None


def test_did_you_mean_reads_whole_names_only():
    assert {e.name for e in _names().whole_matches("p53")} == {"TP53"}
    assert _names().whole_matches("hemoglobin") == []


# ------------------------------------------------------------- the files

def _build_proteins_module():
    spec = importlib.util.spec_from_file_location("build_proteins", ROOT / "scripts" / "build_proteins.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _NoPages:
    def _all(self, sql, args=()):
        return []


def _protein_file(tmp_path, module):
    from moonlight import protein_page
    path = tmp_path / "proteins.sqlite"
    con = sqlite3.connect(path)
    con.executescript(module.SCHEMA)
    con.executemany("insert into protein values (?, ?, ?, ?, null, 'listed')", PROTEINS)
    con.commit()
    con.close()
    return protein_page.Proteins.open(path)


def test_names_build_reads_the_full_name_and_the_synonyms_file(tmp_path, monkeypatch):
    module = _build_proteins_module()
    synonyms = tmp_path / "protein_synonyms.json"
    module.write_synonyms({"ENSG00000141510": TP53_SYNONYMS}, synonyms, "26.12")
    monkeypatch.setattr(one_search, "PROTEIN_SYNONYMS", synonyms)
    monkeypatch.setattr(one_search.protein_synonyms, "__defaults__", (synonyms,))
    names = Names.build(_NoPages(), None, None, proteins=_protein_file(tmp_path, module))
    assert names.search("p53").straight_to.href == "/protein/tp53"
    assert set(_symbols(names.search("haemoglobin").exact)) == HEMOGLOBINS
    assert names.search("tumour protein p53").first.entry.href == "/protein/tp53"


def test_no_synonyms_file_adds_none(tmp_path):
    assert one_search.protein_synonyms(tmp_path / "missing.json") == {}


def test_the_synonyms_build_keeps_each_name_once_and_stops_on_another_release(tmp_path):
    module = _build_proteins_module()
    answers = [{"data": {"meta": {"dataVersion": {"year": "26", "month": "12"}}}},
               {"data": {"targets": {"count": 2, "rows": [
                   {"id": "ENSG00000141510", "approvedSymbol": "TP53",
                    "symbolSynonyms": [{"label": "P53", "source": "HGNC"}, {"label": "p53", "source": "uniprot"},
                                       {"label": "TP53", "source": "uniprot"}],
                    "nameSynonyms": [{"label": " tumor  suppressor p53", "source": "HGNC"}]},
                   {"id": "ENSG00000244734", "approvedSymbol": "HBB", "symbolSynonyms": [], "nameSynonyms": []}]}}}]
    asked = []

    def post(body):
        asked.append(body)
        return answers[len(asked) - 1]

    found = module.synonyms_of(["ENSG00000244734", "ENSG00000141510"], "26.12", post=post)
    assert found == {"ENSG00000141510": ["P53", "tumor suppressor p53"]}
    assert "symbolSynonyms{label source}" in asked[1]["query"] and "nameSynonyms{label source}" in asked[1]["query"]
    out = tmp_path / "protein_synonyms.json"
    module.write_synonyms(found, out, "26.12")
    assert one_search.protein_synonyms(out) == found
    assert json.loads(out.read_text())["release"] == "26.12"
    with pytest.raises(module.BuildError):
        module.synonyms_of(["ENSG00000141510"], "26.12",
                           post=lambda body: {"data": {"meta": {"dataVersion": {"year": "27", "month": "03"}}}})


# ------------------------------------------------------------- moonlight_search alike

def test_moonlight_search_gives_the_same_rows(monkeypatch):
    from moonlight import api, mcp_server
    names = _names()
    monkeypatch.setattr(api, "_one_search", names)
    monkeypatch.setattr(api, "_one_search_on", lambda: True)
    answer = mcp_server.search_answer("haemoglobin")
    exact = [row for row in answer["results"] if row["exact"]]
    assert {row["name"] for row in exact} == HEMOGLOBINS and all(row["kind"] == "protein" for row in exact)
    assert answer["goes_to"] is None
    p53 = mcp_server.search_answer("p53")
    assert p53["goes_to"].endswith("/protein/tp53")
    assert [row["name"] for row in p53["results"]] == ["TP53"]
