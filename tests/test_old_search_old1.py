"""Ticket OLD1. Nothing typed into the old search path leaves Moonlight.

/api/search (the old search box on web/index.html) answers from Moonlight's
own files only, the same way /search finds diseases (one_search.Names). No
Gemini call and no Open Targets call. The answer keeps its shape (matches,
did_you_mean, also_called, short_names); did_you_mean is always empty.

No network and no built file: the names are the saved cut of the real files
that HP-3's tests use (fixtures/one_search/names_cut.json.xz), diseases only,
and DA8's 100 everyday words are SR1's own list (fixtures/search_da8.csv).
"""

import csv
import json
import lzma
import pathlib
import socket
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import abbreviations, api, one_search
from moonlight.one_search import Entry, Names

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "fixtures" / "one_search"
DA8_TERMS = [row["term"] for row in csv.DictReader((ROOT / "fixtures" / "search_da8.csv").open(encoding="utf-8"))]
DA8_FIRST = {row["term"]: row for row in csv.DictReader((SAVED / "da8_first_rows.csv").open(encoding="utf-8"))}

TEN = ["asthma", "flu", "lupus", "high blood pressure", "multiple myeloma",
       "heart attack", "Crohn's", "MS", "type 2 diabetes", "migraine"]


def _disease_names() -> Names:
    """The saved cut of the real files, built as api.py builds the old box's names: diseases only."""
    data = json.loads(lzma.decompress((SAVED / "names_cut.json.xz").read_bytes()))
    entries = [Entry(e[0], e[1], e[2], e[3], listed=bool(e[4]), parents=tuple(e[5]), measurement=bool(e[6]))
               for e in data["entries"] if e[0] == "disease"]
    return Names(entries,
                 other_names={(k, i): names for k, i, names in data["other_names"]},
                 hidden_names={(k, i): names for k, i, names in data["hidden_names"]},
                 ids={extra: (k, i) for extra, k, i in data["ids"]},
                 # as Names.build: the short-form hand list itself
                 short_forms={a.abbreviation: ("disease", a.disease_id) for a in abbreviations.by_hand().values()})


@pytest.fixture(scope="module")
def names():
    return _disease_names()


def _refuse(*_args, **_kwargs):
    raise AssertionError("nothing typed into /api/search may leave Moonlight")


@pytest.fixture
def sealed(names):
    """The network is blocked, and every way to Gemini or Open Targets is a caller that fails."""
    with patch.object(api, "_old_search", names), \
            patch.object(socket.socket, "connect", side_effect=_refuse), \
            patch("moonlight.fetch._post_json", side_effect=_refuse) as open_targets, \
            patch("moonlight.fetch.search_matches", side_effect=_refuse) as open_targets_search, \
            patch("moonlight.api.search_diseases", side_effect=_refuse) as api_search, \
            patch("moonlight.api.search_matches", side_effect=_refuse) as api_matches, \
            patch("moonlight.translate._gemini_request", side_effect=_refuse) as gemini, \
            patch("moonlight.translate.did_you_mean", side_effect=_refuse) as guesses, \
            patch("moonlight.one_search.suggest_names", side_effect=_refuse) as one_guesses:
        api.forget_visitors()
        yield [open_targets, open_targets_search, api_search, api_matches, gemini, guesses, one_guesses]
        api.forget_visitors()


@pytest.fixture(scope="module")
def client():
    return TestClient(api.app)


def test_ten_searches_answer_with_the_network_blocked(client, sealed):
    for words in TEN:
        answer = client.get("/api/search", params={"q": words})
        assert answer.status_code == 200, (words, answer.text)
        data = answer.json()
        assert data["matches"], words
        assert set(data) <= {"matches", "did_you_mean", "also_called", "short_names"}
        assert {"matches", "did_you_mean", "also_called"} <= set(data)
        assert data["did_you_mean"] == []
        assert all(set(match) == {"id", "name"} for match in data["matches"])


def test_neither_gemini_nor_open_targets_is_reached(client, sealed):
    for words in TEN + ["no such disease anywhere", "a" * 100]:
        assert client.get("/api/search", params={"q": words}).status_code == 200
    for caller in sealed:
        caller.assert_not_called()


@pytest.mark.parametrize("words", DA8_TERMS)
def test_sr1_order_for_the_everyday_words_is_the_order_search_shows(client, sealed, names, words):
    """The old box lists the diseases in exactly the order /search shows them (SR1's order:
    whole names first, listed before unlisted, a parent before its subtype, a measurement
    never first), and its first row is the disease /search's saved first row is for DA8."""
    api.forget_visitors()  # a hundred searches: the cost guard is not what is tested here
    got = [match["id"] for match in client.get("/api/search", params={"q": words}).json()["matches"]]
    wanted = [hit.entry.id for hit in names.search(words).rows][:api.OLD_SEARCH_ROWS]
    assert got == wanted
    saved = DA8_FIRST[words]
    if saved["first_kind"] == "disease":
        assert got[0] == saved["first_id"]


# The first row the old route gave (Open Targets' 10 hits in SR1's order, worked out below from SR1's
# own saved answers) and the first row now differ for these 14 of DA8's 100 words, and only these.
# Each is /search's own first row (fixtures/one_search/da8_first_rows.csv says why for each).
NOW_LIKE_SEARCH = "now /search's first row"
FIRST_ROW_CHANGED = {
    # right before, not now (4)
    "high cholesterol": "was right (HP_0003124 from Open Targets' hits); " + NOW_LIKE_SEARCH + ": nothing found",
    "tooth decay": "was right (MONDO_0005276); " + NOW_LIKE_SEARCH + ": nothing found",
    "UTI": "was right (MONDO_0005247); " + NOW_LIKE_SEARCH + ": nothing found (under four letters)",
    "Crohn's": "was right (MONDO_0005011); " + NOW_LIKE_SEARCH + ": Crohn's colitis",
    # right now, not before (3)
    "fatty liver disease with inflammation (MASH)": "Open Targets found nothing; now MONDO_0007027, right",
    "tumor (any kind)": "was HP_0003330, wrong; now MONDO_0005070, right",
    "COVID": "was long COVID-19, wrong; now MONDO_0100096, right",
    # wrong before and wrong now (7)
    "heart and blood vessel disease": "was MONDO_0024644, wrong; now nothing found",
    "protein in the urine": "was MONDO_0009563, wrong; now nothing found",
    "gum disease": "was MONDO_0005002, wrong; now nothing found",
    "BP": "was MONDO_0010811, wrong; now nothing found",
    "sinus infection": "was HP_0002788, wrong; now nothing found",
    "MS": "was MONDO_0006861, wrong; now the measurement EFO_0803536, wrong (SR1: until 26.12)",
    "sugar": "was EFO_0003917, wrong; now EFO_0010158, wrong (SR1: until 26.12)",
}
SR1_SAVED = json.loads((ROOT / "fixtures" / "search_da8" / "opentargets_search.json").read_text(encoding="utf-8"))["answers"]
SR1_CUT = json.loads((ROOT / "fixtures" / "search_da8" / "copy_cut.json").read_text(encoding="utf-8"))


def _old_route_first(words):
    """What the old /api/search put first, from SR1's saved Open Targets answers and copy cut."""
    from moonlight import fetch

    def facts(ids):
        return {i: api.SearchFacts(listed=SR1_CUT[i]["listed"], parents=tuple(SR1_CUT[i]["parents"]),
                                   measurement=SR1_CUT[i]["measurement"]) for i in ids if i in SR1_CUT}

    fetch.forget_searches()
    try:
        with patch("moonlight.fetch._post_json", side_effect=lambda body: SR1_SAVED[body["variables"]["text"]]), \
                patch("moonlight.api._search_facts", side_effect=facts), \
                patch("moonlight.abbreviations.entry_for", return_value=None):
            order = api.search_order(words, fetch.search_matches(words))
    finally:
        fetch.forget_searches()
    return order[0].disease.id if order else ""


def test_the_first_row_for_sr1s_everyday_words_is_unchanged_but_for_fourteen_named(names):
    changed = {}
    for words in DA8_TERMS:
        now = [hit.entry.id for hit in names.search(words).rows][:1]
        if (now[0] if now else "") != _old_route_first(words):
            changed[words] = now
    assert sorted(changed) == sorted(FIRST_ROW_CHANGED)
    assert len(DA8_TERMS) - len(changed) == 86


def test_also_called_and_the_short_name_line_still_come(client, sealed, names):
    data = client.get("/api/search", params={"q": "lupus"}).json()
    found = {hit.entry.id: hit.also for hit in names.search("lupus").rows if hit.also}
    assert data["matches"] and data["also_called"] == found
    assert "short_names" not in data
    # The hand list's one short form (DCMP) names a page the saved cut does not hold: a small set here.
    short = abbreviations.by_hand()["DCMP"]
    small = Names([Entry("disease", short.disease_id, "dilated-cardiomyopathy", "Dilated cardiomyopathy")],
                  short_forms={short.abbreviation: ("disease", short.disease_id)})
    with patch.object(api, "_old_search", small):
        data = client.get("/api/search", params={"q": "dcmp"}).json()
    assert data["matches"] == [{"id": short.disease_id, "name": "Dilated cardiomyopathy"}]
    assert data["short_names"] == {
        short.disease_id: abbreviations.short_name_line("DCMP", "Dilated cardiomyopathy")}


def test_the_cost_guard_length_limit_and_sixty_a_visitor_are_kept(client, sealed):
    visitor = {"X-Forwarded-For": "203.0.113.9"}
    with patch("moonlight.api._now", return_value=1000.0):
        for _ in range(60):
            assert client.get("/api/search", params={"q": "asthma"}, headers=visitor).status_code == 200
        refused = client.get("/api/search", params={"q": "asthma"}, headers=visitor)
        assert refused.status_code == 429 and refused.json() == {"detail": api.TOO_MANY}
    api.forget_visitors()
    long = client.get("/api/search", params={"q": "a" * 101})
    assert long.status_code == 400 and long.json() == {"detail": api.TOO_LONG}
    for caller in sealed:
        caller.assert_not_called()


def test_with_no_pages_file_the_old_box_finds_nothing_and_asks_nobody(client, sealed):
    with patch.object(api, "_old_search", None):
        data = client.get("/api/search", params={"q": "asthma"}).json()
    assert data == {"matches": [], "did_you_mean": [], "also_called": {}}
    for caller in sealed:
        caller.assert_not_called()


def test_the_app_builds_the_old_box_names_from_its_own_files_whatever_the_switches(monkeypatch):
    built = []

    def build(pages, copy, medicines, measurements=(), proteins=None):
        built.append((pages, medicines, proteins))
        return None

    monkeypatch.delenv(api.ONE_SEARCH_SETTING, raising=False)
    with patch.object(one_search.Names, "build", side_effect=build), TestClient(api.app):
        pass
    assert built and built[-1][1] is None and built[-1][2] is None  # diseases only
