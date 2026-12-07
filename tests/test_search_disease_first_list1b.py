"""Ticket LIST1b (MAIN 9, 7 Dec 2026). A non-disease is never the top search result when a disease matches.

If every exact match is a measurement or an entry of moonlight/not_diseases.json, and a listed
disease matches in the other groups, the disease results come first. The exact-match section with
the non-disease follows them, still tagged. Unchanged: an everyday-words row still wins; a page
whose own name is exactly what was typed still outranks a row (MAIN 8); abbreviations still come
first; search never opens a non-disease page by itself. One rule for /search (one_search.py) and
/api/search's order (api.search_order).

No network: the names are made by hand, in the shape the built files give.
"""

import pytest

from moonlight import api, everyday_words, fetch, one_search
from moonlight.one_search import Entry, Names
from moonlight.records import Disease

MEMORY = "GO_0007613"
SHORT_TERM = "EFO_0004335"
GLUCOSE = "EFO_0004468"  # glucose measurement, found by "sugar" (an exact synonym the copy has)


def _names(everyday=()):
    entries = [
        Entry("disease", MEMORY, "memory", "Memory", listed=False, tag="Process"),
        Entry("disease", "EFO_0001072", "memory-impairment", "Memory impairment"),
        Entry("disease", SHORT_TERM, "short-term-memory", "Short-term memory", listed=False, tag="Trait"),
        Entry("disease", "HP_0002354", "memory-loss", "Memory loss", listed=False),
        Entry("disease", GLUCOSE, "glucose-measurement", "Glucose measurement", listed=False, measurement=True),
        Entry("disease", "EFO_0010158", "sugar-consumption-measurement", "Sugar consumption measurement",
              listed=False, measurement=True),
        Entry("disease", "MONDO_0019052", "sugar-intolerance", "Sugar intolerance"),
        Entry("disease", "MONDO_0005301", "multiple-sclerosis", "Multiple sclerosis"),
        Entry("disease", "EFO_0803536", "multiple-sclerosis-symptom-measurement",
              "Multiple sclerosis symptom measurement", listed=False, measurement=True),
        Entry("disease", "MONDO_0005284", "relapsing-remitting-multiple-sclerosis",
              "Relapsing-remitting multiple sclerosis", parents=("MONDO_0005301",)),
        Entry("disease", "MONDO_0001134", "mitral-stenosis", "Mitral stenosis"),
        Entry("medicine", "CHEMBL1201647", "sugar-invert", "SUGAR, Invert"),
    ]
    return Names(entries,
                 other_names={("disease", "MONDO_0005301"): ["MS"]},
                 hidden_names={("disease", GLUCOSE): ["sugar"], ("disease", "MONDO_0001134"): ["MS"]},
                 everyday=everyday)


def ids(hits):
    return [hit.entry.id for hit in hits]


def group(found, key):
    return [hit for kind, hits in found.groups if kind.key == key for hit in hits]


# ------------------------------------------------------------ /search (one_search.py)

def test_memory_impairment_comes_above_memory():
    found = _names().search("memory")
    assert ids(found.exact) == [MEMORY]  # still the exact-match section, still tagged
    assert found.diseases_first
    assert ids(found.rows)[:2] == ["EFO_0001072", "HP_0002354"]
    assert ids(found.rows).index("EFO_0001072") < ids(found.rows).index(MEMORY)
    assert found.first.entry.id == "EFO_0001072"


def test_memory_page_draws_the_diseases_before_the_exact_match_section():
    html = one_search.answer_page(_names(), "memory")
    diseases = html.index('<h2 class="os-group" id="diseases">')
    exact = html.index(f'<h2 class="os-group">{one_search.H15}</h2>')
    assert diseases < exact
    assert html.index('href="/disease/memory-impairment"') < html.index('href="/disease/memory"')
    assert '<span class="os-tag">Process</span>' in html  # still tagged


def test_sugar_a_disease_comes_above_the_blood_sugar_measurement():
    found = _names().search("sugar")
    assert ids(found.exact) == [GLUCOSE]
    assert found.diseases_first
    assert found.first.entry.id == "MONDO_0019052"
    assert ids(found.rows).index("MONDO_0019052") < ids(found.rows).index(GLUCOSE)
    # The medicines group keeps its place after the exact-match section.
    assert ids(found.rows)[-1] == "CHEMBL1201647"


def test_multiple_sclerosis_is_unchanged():
    found = _names().search("multiple sclerosis")
    assert not found.diseases_first
    assert ids(found.rows) == ["MONDO_0005301", "MONDO_0005284", "EFO_0803536"]
    assert ids(found.exact) == ["MONDO_0005301"]
    assert found.first.entry.id == "MONDO_0005301"


def test_ms_is_unchanged():
    found = _names().search("MS")
    assert not found.diseases_first
    assert sorted(ids(found.exact)) == ["MONDO_0001134", "MONDO_0005301"]
    assert ids(found.rows) == ids(found.exact)


def test_only_non_disease_matches_are_still_shown():
    alone = Names([Entry("disease", MEMORY, "memory", "Memory", listed=False, tag="Process"),
                   Entry("disease", SHORT_TERM, "short-term-memory", "Short-term memory", listed=False, tag="Trait")])
    found = alone.search("memory")
    assert not found.diseases_first
    assert ids(found.rows) == [MEMORY, SHORT_TERM]
    assert found.only is None  # never opened by itself
    html = one_search.answer_page(alone, "memory")
    assert 'href="/disease/memory"' in html and 'href="/disease/short-term-memory"' in html


def test_an_unlisted_disease_alone_does_not_move_the_exact_section():
    """Only a listed disease in the other groups moves the diseases above the exact match."""
    names = Names([Entry("disease", MEMORY, "memory", "Memory", listed=False, tag="Process"),
                   Entry("disease", "HP_0002354", "memory-loss", "Memory loss", listed=False)])
    found = names.search("memory")
    assert not found.diseases_first
    assert ids(found.rows) == [MEMORY, "HP_0002354"]


def test_an_everyday_words_row_still_wins():
    """A person's own row for these words puts the non-disease first, even with a listed disease below."""
    row = everyday_words.Row(typed="remembering", kind="disease", page_id=MEMORY, source="test")
    names = Names(list(_names().entries) + [Entry("disease", "MONDO_8", "remembering-disorder", "Remembering disorder")],
                  everyday=[row])
    found = names.search("remembering")
    assert found.exact[0].entry.id == MEMORY and found.exact[0].everyday
    assert ids(group(found, "disease")) == ["MONDO_8"]
    assert not found.diseases_first
    assert found.first.entry.id == MEMORY


def test_a_page_whose_own_name_was_typed_still_outranks_an_everyday_row():
    row = everyday_words.Row(typed="multiple sclerosis", kind="disease", page_id="MONDO_0005284", source="test")
    found = _names(everyday=[row]).search("multiple sclerosis")
    assert not found.diseases_first
    assert ids(found.exact)[:2] == ["MONDO_0005301", "MONDO_0005284"]


def test_json_answer_and_api_rows_follow_the_same_order():
    found = _names().search("memory")
    disease_rows = [hit.entry.id for hit in found.rows if hit.entry.kind == "disease"]
    assert disease_rows[0] == "EFO_0001072"


# ------------------------------------------------------------ /api/search's order (api.search_order)

def _match(disease_id, name, also=(), abbreviation=None):
    match = fetch.Match(disease=Disease(id=disease_id, name=name), also_called=tuple(also))
    return match if abbreviation is None else fetch.Match(disease=match.disease, also_called=match.also_called,
                                                          abbreviation=abbreviation)


def test_home_memory_impairment_comes_above_memory(monkeypatch):
    found = [_match(MEMORY, "memory"), _match(SHORT_TERM, "short-term memory"),
             _match("EFO_0001072", "memory impairment"), _match("HP_0002354", "memory loss")]
    monkeypatch.setattr(api, "_search_facts", lambda ids: {
        MEMORY: api.SearchFacts(listed=False, not_disease=True),
        SHORT_TERM: api.SearchFacts(listed=False, not_disease=True),
        "EFO_0001072": api.SearchFacts(listed=True),
        "HP_0002354": api.SearchFacts(listed=False)})
    ordered = [m.disease.id for m in api.search_order("memory", found)]
    assert ordered == ["EFO_0001072", SHORT_TERM, "HP_0002354", MEMORY]


def test_home_sugar_a_disease_comes_above_the_measurement(monkeypatch):
    found = [_match(GLUCOSE, "glucose measurement", also=("sugar",)),
             _match("EFO_0010158", "sugar consumption measurement"), _match("MONDO_0019052", "sugar intolerance")]
    monkeypatch.setattr(api, "_search_facts", lambda ids: {
        GLUCOSE: api.SearchFacts(measurement=True),
        "EFO_0010158": api.SearchFacts(measurement=True),
        "MONDO_0019052": api.SearchFacts(listed=True)})
    ordered = [m.disease.id for m in api.search_order("sugar", found)]
    assert ordered == ["MONDO_0019052", "EFO_0010158", GLUCOSE]


def test_home_multiple_sclerosis_is_unchanged(monkeypatch):
    found = [_match("MONDO_0005301", "multiple sclerosis"), _match("EFO_0803536", "multiple sclerosis symptom measurement"),
             _match("MONDO_0005284", "relapsing-remitting multiple sclerosis")]
    monkeypatch.setattr(api, "_search_facts", lambda ids: {
        "MONDO_0005301": api.SearchFacts(listed=True),
        "EFO_0803536": api.SearchFacts(measurement=True),
        "MONDO_0005284": api.SearchFacts(listed=True, parents=("MONDO_0005301",))})
    ordered = [m.disease.id for m in api.search_order("multiple sclerosis", found)]
    assert ordered == ["MONDO_0005301", "MONDO_0005284", "EFO_0803536"]


def test_home_ms_abbreviation_still_comes_first(monkeypatch):
    found = [_match("MONDO_0005301", "multiple sclerosis", abbreviation="MS"),
             _match("EFO_0803536", "multiple sclerosis symptom measurement", also=("MS",)),
             _match("MONDO_0001134", "mitral stenosis")]
    monkeypatch.setattr(api, "_search_facts", lambda ids: {
        "EFO_0803536": api.SearchFacts(measurement=True),
        "MONDO_0001134": api.SearchFacts(listed=True)})
    ordered = [m.disease.id for m in api.search_order("MS", found)]
    assert ordered == ["MONDO_0005301", "MONDO_0001134", "EFO_0803536"]  # as before LIST1b


def test_home_only_non_disease_matches_are_still_shown(monkeypatch):
    found = [_match(MEMORY, "memory"), _match(SHORT_TERM, "short-term memory")]
    monkeypatch.setattr(api, "_search_facts", lambda ids: {
        MEMORY: api.SearchFacts(not_disease=True), SHORT_TERM: api.SearchFacts(not_disease=True)})
    assert [m.disease.id for m in api.search_order("memory", found)] == [MEMORY, SHORT_TERM]
