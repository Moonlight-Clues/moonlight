"""Ticket LIST2. Every GO id is a process.

A GO id is a biological process by definition, so this is the one place where
a rule by id is right (MAIN 9's "judged one by one" still holds for traits and
broad labels). Every GO_ disease page is treated as a LIST1 "process":
unlisted, tagged "Process" in search, with LIST1's own line on the page.
LIST1's guard stays: a page with a main Approved card stays listed and says
"Disease" (Shreshth decides those by hand).

The ticket's example: sleep (GO_0030431) is unlisted, and searching "sleep"
puts sleep disorder first.

No network: the pages files are P4's own table layout, filled by hand.
"""

import importlib.util
import pathlib
import sqlite3

import pytest

from moonlight import api, disease_page, fetch, not_diseases, one_search
from moonlight.one_search import Names
from moonlight.records import Disease

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P4 = _load("build_pages")

SLEEP = "GO_0030431"                # sleep: a GO process, not on LIST1's hand list
SLEEP_DISORDER = "MONDO_0100081"    # sleep disorder
SLEEP_APNEA = "MONDO_0005296"       # sleep apnea syndrome
SLEEP_WAKE = "MONDO_0003406"        # sleep-wake disorder
SHORT_SLEEP = "EFO_0004807"         # short sleep (a measurement)
TRIALS_ONLY = {"approved_main": 0, "trials_tab": 3}


# ------------------------------------------------------------ the rule by id

def test_sleep_is_not_on_the_hand_list_but_is_a_process():
    assert SLEEP not in not_diseases.entries()  # the rule is by id, not a new row
    entry = not_diseases.get(SLEEP)
    assert entry is not None
    assert (entry.id, entry.kind, entry.tag) == (SLEEP, "process", "Process")


def test_sleep_builds_as_an_unlisted_page():
    assert P4.level_of(SLEEP, TRIALS_ONLY) == "unlisted"


def test_sleep_is_tagged_process_in_search_when_unlisted():
    assert not_diseases.tag(SLEEP, listed=False) == "Process"


def test_the_guard_stays_a_go_page_with_a_main_approved_card_stays_listed_and_says_disease():
    counts = {"approved_main": 1, "trials_tab": 0}
    assert P4.level_of(SLEEP, counts) == "listed"
    assert not_diseases.tag(SLEEP, listed=True) == ""


@pytest.mark.parametrize("disease_id", [SLEEP_DISORDER, SHORT_SLEEP, "EFO_0000544", "HP_0002360", "MONDO_GO_1"])
def test_an_id_that_is_not_a_go_id_is_untouched(disease_id):
    assert not_diseases.get(disease_id) is None
    assert P4.level_of(disease_id, TRIALS_ONLY) == "listed"
    assert not_diseases.tag(disease_id, listed=False) == ""


def test_a_hand_list_go_row_keeps_its_own_words():
    entry = not_diseases.get("GO_0007613")
    assert entry.name == "memory" and entry.source.startswith("LIST1")


def test_sleep_page_has_list1s_line():
    assert disease_page.unlisted_line(SLEEP, "sleep") == (
        "Sleep is a process in the research data, not a disease, so Moonlight does not list it with the diseases.")


# ------------------------------------------------------------ one search (/search)

# The Open Targets 26.12 copy's own parents and areas for these five (moonlight_ot.sqlite, table disease).
COPY = {
    SLEEP: ('["GO_0032501"]', '["GO_0008150"]'),
    SLEEP_DISORDER: ('["MONDO_0005071"]', '["MONDO_0005071"]'),
    SLEEP_WAKE: ('["MONDO_0100081"]', '["MONDO_0005071"]'),
    SLEEP_APNEA: ('["MONDO_0005087","MONDO_0003406","HP_0002360"]',
                  '["OTAR_0000010","MONDO_0005071","EFO_0000651"]'),
    SHORT_SLEEP: ("[]", '["EFO_0001444"]'),
}


def _names():
    lite = sqlite3.connect(":memory:")
    lite.executescript(P4.SCHEMA)
    for disease_id, slug, name, counts in (
            (SLEEP, "sleep", "sleep", TRIALS_ONLY),
            (SLEEP_APNEA, "sleep-apnea-syndrome", "sleep apnea syndrome", {"approved_main": 1, "trials_tab": 3}),
            (SLEEP_DISORDER, "sleep-disorder", "sleep disorder", {"approved_main": 2, "trials_tab": 3}),
            (SLEEP_WAKE, "sleep-wake-disorder", "sleep-wake disorder", TRIALS_ONLY),
            (SHORT_SLEEP, "short-sleep", "short sleep", TRIALS_ONLY)):
        lite.execute("insert into page values (?,?,?,?,'26.12',0,0,0,0,0,0,0,0,0,0,0,0,'{}','[]')",
                     (disease_id, slug, P4.level_of(disease_id, counts), name))

    class Pages:
        def _all(self, sql, args=()):
            return lite.execute(sql, args).fetchall()

    class Copy:
        def rows(self, sql):
            return [(i, None, parents, areas) for i, (parents, areas) in COPY.items()]

    return Names.build(Pages(), copy=Copy())


def test_search_sleep_row_says_process():
    tags = {e.id: e.tag for e in _names().entries}
    assert tags[SLEEP] == "Process"
    assert tags[SLEEP_DISORDER] == ""
    html = one_search.answer_page(_names(), "sleep")
    assert '<span class="os-tag">Process</span>' in html


def test_search_sleep_puts_sleep_disorder_first():
    found = _names().search("sleep")
    assert [hit.entry.id for hit in found.exact] == [SLEEP]  # still found, still tagged
    assert found.diseases_first
    assert found.first.entry.id == SLEEP_DISORDER
    assert found.only is None  # never opened on its own


# ------------------------------------------------------------ home search (/api/search, SR1)

def test_home_search_sleep_puts_sleep_disorder_first(monkeypatch):
    class Pages:
        def listed_ids(self, ids):
            return {SLEEP_DISORDER, SLEEP_APNEA}

    monkeypatch.setattr(api, "_pages", Pages())
    monkeypatch.setattr(api, "_addresses", lambda: None)
    monkeypatch.setattr(api.ot_copy, "current", lambda: None)
    facts = api._search_facts([SLEEP, SLEEP_DISORDER])
    assert facts[SLEEP].not_disease and not facts[SLEEP].listed
    assert not facts[SLEEP_DISORDER].not_disease
    found = [fetch.Match(disease=Disease(id=i, name=n), also_called=())
             for i, n in ((SLEEP, "sleep"), (SLEEP_DISORDER, "sleep disorder"),
                          (SLEEP_APNEA, "sleep apnea syndrome"))]
    assert [m.disease.id for m in api.search_order("sleep", found)][0] == SLEEP_DISORDER
