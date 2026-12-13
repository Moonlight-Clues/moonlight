"""Ticket LIST1. Processes, traits and broad labels are kept but unlisted.

Shreshth chose option A (6 Dec): a GO biological process, an EFO measurement
or trait, or a broad label (Complication) keeps its page at its address, but
the page is unlisted (noindex, out of every sitemap and the Diseases A to Z),
and in search it says its kind ("Process", "Trait" or "Label") and ranks
below a real disease found by the same words. MAIN 9: each entry is judged
by hand; one with a main Approved card stays listed (Shreshth decides).

No network: the pages files here are P4's own table layout, filled by hand.
"""

import importlib.util
import json
import pathlib
import sqlite3
from unittest.mock import patch

import pytest

from moonlight import api, disease_index, everyday_words, fetch, not_diseases, one_search
from moonlight.one_search import Entry, Names
from moonlight.records import Disease

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "LIST1_not_diseases.md"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P4 = _load("build_pages")
G6 = _load("build_sitemap")

MEMORY, SHORT_TERM, COMPLICATION = "GO_0007613", "EFO_0004335", "EFO_0009518"


# ------------------------------------------------------------ the ticket's examples

@pytest.mark.parametrize("disease_id, kind, tag, name", [
    (MEMORY, "process", "Process", "memory"),
    (SHORT_TERM, "trait", "Trait", "short-term memory"),
    (COMPLICATION, "label", "Label", "complication"),
])
def test_the_three_examples_are_on_the_list_with_their_kind(disease_id, kind, tag, name):
    entry = not_diseases.get(disease_id)
    assert entry is not None
    assert (entry.kind, entry.tag, entry.name) == (kind, tag, name)


@pytest.mark.parametrize("disease_id", [MEMORY, SHORT_TERM, COMPLICATION])
def test_the_three_examples_build_as_unlisted_pages(disease_id):
    # On 26.12 each has In trials cards and no main Approved card: listed before LIST1.
    assert P4.level_of(disease_id, {"approved_main": 0, "trials_tab": 4}) == "unlisted"


def test_a_real_disease_is_untouched():
    assert P4.level_of("MONDO_0005148", {"approved_main": 0, "trials_tab": 4}) == "listed"


def test_an_entry_with_a_main_approved_card_stays_listed_and_says_disease():
    """MAIN 9: such an entry is Shreshth's to decide; the list never unlists it."""
    with patch.object(not_diseases, "entries", return_value=not_diseases.parse(
            [{"id": "GO_0042697", "kind": "process", "name": "menopause", "why": "test", "source": "test"}])):
        assert P4.level_of("GO_0042697", {"approved_main": 2, "trials_tab": 9}) == "listed"
        assert not_diseases.tag("GO_0042697", listed=True) == ""
        assert P4.level_of("GO_0042697", {"approved_main": 0, "trials_tab": 9}) == "unlisted"
        assert not_diseases.tag("GO_0042697", listed=False) == "Process"


# ------------------------------------------------------------ the hand list itself

def test_the_list_reads_and_every_row_was_judged():
    rows = json.loads(not_diseases.FILE.read_text(encoding="utf-8"))
    found = not_diseases.parse(rows)
    assert len(found) == len(rows)
    for entry in found.values():
        assert entry.why.strip() and entry.source.strip()
        if entry.kind == "process":
            assert entry.id.startswith("GO_")


@pytest.mark.parametrize("row, words", [
    ({"id": "GO_1", "kind": "disease", "name": "n", "why": "w", "source": "s"}, "kind"),
    ({"id": "EFO_1", "kind": "process", "name": "n", "why": "w", "source": "s"}, "GO id"),
    ({"id": "GO_1", "kind": "process", "name": "n", "why": "", "source": "s"}, "words"),
    ({"id": "GO_1", "kind": "process", "name": "n", "why": "w"}, "keys"),
])
def test_a_badly_made_row_stops_the_build(row, words):
    with pytest.raises(not_diseases.ListError, match=words):
        not_diseases.parse([row])


def test_an_id_twice_stops_the_build():
    row = {"id": "GO_1", "kind": "process", "name": "n", "why": "w", "source": "s"}
    with pytest.raises(not_diseases.ListError, match="twice"):
        not_diseases.parse([row, dict(row)])


def test_every_entry_is_in_the_report_for_shreshth_and_kashish():
    text = DOC.read_text(encoding="utf-8")
    for disease_id in not_diseases.entries():
        assert f"`{disease_id}`" in text, disease_id


# ------------------------------------------------------------ sitemap and A to Z

def _pages(path, rows):
    """rows: (id, slug, name, counts). The level is the build's own (P4.level_of)."""
    lite = sqlite3.connect(path)
    lite.executescript(P4.SCHEMA)
    for disease_id, slug, name, counts in rows:
        lite.execute("insert into page values (?,?,?,?,'26.12',0,0,?,0,0,0,0,0,?,0,0,0,'{}','[]')",
                     (disease_id, slug, P4.level_of(disease_id, counts), name,
                      counts["approved_main"], counts["trials_tab"]))
    lite.commit()
    lite.close()
    return path


TRIALS_ONLY = {"approved_main": 0, "trials_tab": 3}
ROWS = [(MEMORY, "memory", "memory", TRIALS_ONLY),
        (SHORT_TERM, "short-term-memory", "short-term memory", TRIALS_ONLY),
        (COMPLICATION, "complication", "complication", TRIALS_ONLY),
        ("EFO_0001072", "memory-impairment", "memory impairment", TRIALS_ONLY),
        ("MONDO_0004975", "alzheimer-disease", "Alzheimer disease", {"approved_main": 5, "trials_tab": 3})]


def test_out_of_every_sitemap(tmp_path):
    pages = _pages(tmp_path / "pages.sqlite", ROWS)
    out = tmp_path / "out"
    G6.build(pages, out, addresses={"slugs": {}, "measurements": []})
    text = "".join(p.read_text() for p in out.iterdir())
    for slug in ("/disease/memory<", "/disease/short-term-memory<", "/disease/complication<"):
        assert slug not in text
    assert "/disease/memory-impairment<" in text and "/disease/alzheimer-disease<" in text


def test_out_of_the_diseases_a_to_z(tmp_path):
    pages = _pages(tmp_path / "pages.sqlite", ROWS)
    rows = [{"slug": slug, "name": name} for _i, slug, name, _a in G6.listed_rows(pages, {"measurements": []})]
    index = disease_index.Index(rows)
    slugs = {row["slug"] for row in index.rows}
    assert slugs == {"memory-impairment", "alzheimer-disease"}
    assert index.keys == ["A", "M"]


# ------------------------------------------------------------ one search (/search)

def _names():
    entries = [
        Entry("disease", MEMORY, "memory", "Memory", listed=False, tag="Process"),
        Entry("disease", "EFO_0001072", "memory-impairment", "Memory impairment"),
        Entry("disease", SHORT_TERM, "short-term-memory", "Short-term memory", listed=False, tag="Trait"),
        Entry("disease", "HP_0002354", "memory-loss", "Memory loss", listed=False),
        Entry("disease", COMPLICATION, "complication", "Complication", listed=False, tag="Label"),
        Entry("disease", "MONDO_0002429", "postoperative-complication", "Postoperative complication"),
    ]
    return Names(entries, other_names={("disease", "MONDO_0002429"): ["complication"]})


def test_search_point_2_memory_is_never_first_like_a_measurement():
    """MAIN 9: treated exactly as a measurement: never first, even when the typed words are its whole name."""
    found = _names().search("memory")
    # The only whole match: it heads "Exact match", as a lone measurement does (and never opens: point 3).
    assert [hit.entry.id for hit in found.exact] == [MEMORY]
    group = [hit.entry.id for kind, hits in found.groups for hit in hits if kind.key == "disease"]
    assert group == ["EFO_0001072", "HP_0002354", SHORT_TERM]
    # With a real disease of the same whole name, the real one goes first.
    names = Names(list(_names().entries) + [Entry("disease", "MONDO_9", "memory-x", "Memory", listed=False)])
    assert [hit.entry.id for hit in names.search("memory").exact] == ["MONDO_9", MEMORY]


def test_search_point_2_complication_is_never_first_among_whole_matches():
    found = _names().search("complication")
    assert [hit.entry.id for hit in found.exact] == ["MONDO_0002429", COMPLICATION]


def test_search_point_2_an_everyday_words_row_may_choose_one():
    """As for a measurement (HP-7): a person's own row for these words puts the entry first, and may open it."""
    row = everyday_words.Row(typed="remembering", kind="disease", page_id=MEMORY, source="test")
    found = Names(list(_names().entries), everyday=[row]).search("remembering")
    assert found.exact[0].entry.id == MEMORY and found.exact[0].everyday
    assert found.only is not None and found.only.id == MEMORY


@pytest.mark.parametrize("words", ["memory", "complication"])
def test_search_point_3_never_opens_on_its_own(words):
    """MAIN 9: like a measurement, never where a search lands by itself: the results list shows it."""
    alone = Names([Entry("disease", MEMORY, "memory", "Memory", listed=False, tag="Process"),
                   Entry("disease", COMPLICATION, "complication", "Complication", listed=False, tag="Label")])
    found = alone.search(words)
    assert len(found.exact) == 1 and not found.groups
    assert found.only is None
    html = one_search.answer_page(alone, words)
    assert f'href="/disease/{words}"' in html


def test_search_rows_say_process_trait_or_label():
    html = one_search.answer_page(_names(), "memory")
    assert '<span class="os-tag">Process</span>' in html
    assert '<span class="os-tag">Trait</span>' in html
    assert html.count('<span class="os-tag">Disease</span>') == 2  # memory impairment, memory loss


def test_search_reads_the_kind_from_the_list_for_unlisted_entries_only():
    lite = sqlite3.connect(":memory:")
    lite.executescript(P4.SCHEMA)
    for disease_id, slug, name, level in ((MEMORY, "memory", "memory", "unlisted"),
                                          (COMPLICATION, "complication", "complication", "listed"),
                                          ("EFO_0001072", "memory-impairment", "memory impairment", "listed")):
        lite.execute("insert into page values (?,?,?,?,'26.12',0,0,0,0,0,0,0,0,0,0,0,0,'{}','[]')",
                     (disease_id, slug, level, name))

    class Pages:
        def _all(self, sql, args=()):
            return lite.execute(sql, args).fetchall()

    names = Names.build(Pages())
    tags = {e.id: e.tag for e in names.entries}
    # A listed entry keeps "Disease" (it has a main Approved card: Shreshth decides).
    assert tags == {MEMORY: "Process", COMPLICATION: "", "EFO_0001072": ""}


# ------------------------------------------------------------ home search (/api/search, SR1)

def _match(disease_id, name, also=()):
    return fetch.Match(disease=Disease(id=disease_id, name=name), also_called=tuple(also))


def test_home_search_point_2_memory_is_never_first(monkeypatch):
    found = [_match(MEMORY, "memory"), _match(SHORT_TERM, "short-term memory"),
             _match("EFO_0001072", "memory impairment"), _match("HP_0002354", "memory loss")]
    monkeypatch.setattr(api, "_search_facts", lambda ids: {
        MEMORY: api.SearchFacts(listed=False, not_disease=True),
        SHORT_TERM: api.SearchFacts(listed=False, not_disease=True),
        "EFO_0001072": api.SearchFacts(listed=True),
        "HP_0002354": api.SearchFacts(listed=False)})
    ordered = [m.disease.id for m in api.search_order("memory", found)]
    # MAIN 9: as a measurement (SR1 step 4): "memory" is exact, but the first real disease moves above it.
    # LIST1b (MAIN 9, 7 Dec): every exact match is a non-disease and a listed disease matches, so the exact one follows.
    assert ordered == ["EFO_0001072", SHORT_TERM, "HP_0002354", MEMORY]


def test_home_search_complication_is_never_first(monkeypatch):
    found = [_match(COMPLICATION, "complication"), _match("MONDO_0002429", "postoperative complication")]
    monkeypatch.setattr(api, "_search_facts", lambda ids: {
        COMPLICATION: api.SearchFacts(listed=False, not_disease=True),
        "MONDO_0002429": api.SearchFacts(listed=True)})
    assert [m.disease.id for m in api.search_order("complication", found)] == ["MONDO_0002429", COMPLICATION]


def test_home_search_facts_mark_an_unlisted_entry_of_the_list(monkeypatch):
    class Pages:
        def listed_ids(self, ids):
            return {"EFO_0001072"}

    monkeypatch.setattr(api, "_pages", Pages())
    monkeypatch.setattr(api, "_addresses", lambda: None)
    monkeypatch.setattr(api.ot_copy, "current", lambda: None)
    facts = api._search_facts([MEMORY, "EFO_0001072"])
    assert facts[MEMORY].not_disease and not facts[MEMORY].listed
    assert not facts["EFO_0001072"].not_disease
