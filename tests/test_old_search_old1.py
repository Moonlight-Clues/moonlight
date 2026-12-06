"""Ticket OLD1. Nothing typed into the old search path leaves Moonlight.

/api/search (the old search box on web/index.html) answers from Moonlight's
own files only, the same way /search finds diseases (one_search.Names). No
Gemini call and no Open Targets call. The answer keeps its shape (matches,
did_you_mean, also_called, short_names); did_you_mean is always empty.

No network and no built file: the names are the saved cut of the real files
that HP-3's tests use (fixtures/one_search/names_cut.json.xz), diseases only.
The first disease for DA8's 100 everyday words is checked in test_search_order_sr1.py (MAIN 9, 6 Dec).
"""

import json
import lzma
import pathlib
import socket
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import abbreviations, api, one_search

import old1_pages  # the small saved pages file
from moonlight.one_search import Entry, Names

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "fixtures" / "one_search"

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


def test_the_old_box_keeps_its_words_stored_names_and_the_typed_also_called_name(client, sealed):
    """The old box writes "Database name: <name>" and W34 with the page's own stored name, as before
    (not /search's capital first letter). A word on HP-7's everyday list ("diabetes" -> diabetes
    mellitus) still brings the page's own "Also called" name it is, so the box heads with the typed word."""
    with old1_pages.old_box():
        data = client.get("/api/search", params={"q": "diabetes"}).json()
        dcmp = client.get("/api/search", params={"q": "dcmp"}).json()
    assert data["matches"][0] == {"id": "MONDO_0005015", "name": "diabetes mellitus"}
    assert data["also_called"]["MONDO_0005015"] == "diabetes"
    assert dcmp["short_names"] == {"MONDO_0005021": "DCMP is a short name for dilated cardiomyopathy."}


FOUR_ROWS = {  # MAIN 9: HP-7's everyday-words rows, signed and unchanged
    "high cholesterol": "HP_0003124", "tooth decay": "MONDO_0005276", "UTI": "MONDO_0100338",
    "Crohn's": "MONDO_0005011"}


@pytest.mark.parametrize("words", list(FOUR_ROWS))
def test_the_old_box_opens_the_page_search_opens_for_hp7s_rows(client, sealed, monkeypatch, words):
    """MAIN 9: /api/search honours the everyday-words rows exactly as /search does. Both routes read the
    same small saved pages file (a real 26.09 cut holding the rows' pages), each built as api.py builds it."""
    monkeypatch.setenv(api.ONE_SEARCH_SETTING, "1")
    measurements = json.loads((ROOT / "moonlight" / "addresses.json").read_text(encoding="utf-8"))["measurements"]
    search_names = one_search.Names.build(old1_pages.pages(), None, None, measurements)
    missing = {(row.typed, row.page_id) for row in search_names.missing_everyday()}
    assert (words, FOUR_ROWS[words]) not in missing  # this row is not dropped for want of its page
    with old1_pages.old_box(), patch.object(api, "_one_search", search_names):
        old_box = client.get("/api/search", params={"q": words}).json()["matches"]
        page = TestClient(api.app, follow_redirects=False).get("/search", params={"q": words})
    found = search_names.search(words)
    assert old_box[0]["id"] == found.first.entry.id == FOUR_ROWS[words]
    if page.status_code == 303:  # rule 4: /search goes straight to the one page
        assert page.headers["location"] == found.first.entry.href
    else:
        assert page.status_code == 200 and found.first.entry.href in page.text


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
