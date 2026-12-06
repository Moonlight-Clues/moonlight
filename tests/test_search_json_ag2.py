"""Ticket AG2. /search.json?q= gives the same results as /search, from Moonlight's own files.
Behind SEARCH_JSON_ENABLED (and, because it reads the same names, ONE_SEARCH_ENABLED), off at merge.

No network: the small hand-made names of HP-3's tests. Every outside door is refused in the
fixture, so a call to Open Targets, Gemini or anything else would fail the test.
"""

import re
import socket
from unittest.mock import patch

import pytest
import requests
from fastapi.testclient import TestClient

from moonlight import api, one_search, site_chrome
from tests.test_one_search_hp3 import small_names

SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
SETTING = "SEARCH_JSON_ENABLED"
QUERIES = ["insulin", "diabetes", "autism", "type 2 diabetes mellitus", "T2DM", "sildenafil citrate", "MS",
           "DCMP", "CHEMBL1737", "multiple sclerosis", "aspirn", "xyzzy", "", "   ", "what is diabetes?"]


@pytest.fixture
def refused():
    """Every way out of the program is a failure."""
    def no(*args, **kwargs):
        raise AssertionError("a network call was made")
    with patch.object(requests.sessions.Session, "request", no), \
            patch.object(socket.socket, "connect", no), patch.object(one_search, "suggest_names", no):
        yield


@pytest.fixture
def client(monkeypatch, refused):
    monkeypatch.setenv(SETTING, "1")
    monkeypatch.setenv(api.ONE_SEARCH_SETTING, "1")
    api.forget_visitors()
    with patch.object(api, "_one_search", small_names()):
        yield TestClient(api.app, follow_redirects=False)


def page_hrefs(html):
    return re.findall(r'<a class="os-row" href="([^"]+)"', html)


def test_off_by_default_is_a_404_like_any_unknown_address(monkeypatch, refused):
    monkeypatch.delenv(SETTING, raising=False)
    monkeypatch.setenv(api.ONE_SEARCH_SETTING, "1")
    with patch.object(api, "_one_search", small_names()):
        client = TestClient(api.app, follow_redirects=False)
        never = client.get("/an-address-the-site-never-had")
        off = client.get("/search.json?q=insulin")
        assert off.status_code == 404
        assert off.content == never.content
        assert off.headers["content-type"] == never.headers["content-type"]
        assert client.get("/search?q=insulin").status_code == 200  # /search itself is untouched


def test_the_switch_word_is_read_like_the_others(monkeypatch, refused):
    monkeypatch.setenv(api.ONE_SEARCH_SETTING, "1")
    with patch.object(api, "_one_search", small_names()):
        client = TestClient(api.app, follow_redirects=False)
        for word, status in (("true", 200), ("On", 200), ("yes", 200), ("0", 404), ("", 404), ("no", 404)):
            monkeypatch.setenv(SETTING, word)
            assert client.get("/search.json?q=insulin").status_code == status, word


def test_it_needs_the_one_search_too(monkeypatch, refused):
    monkeypatch.setenv(SETTING, "1")
    monkeypatch.delenv(api.ONE_SEARCH_SETTING, raising=False)
    with patch.object(api, "_one_search", small_names()):
        assert TestClient(api.app).get("/search.json?q=insulin").status_code == 404
    monkeypatch.setenv(api.ONE_SEARCH_SETTING, "1")
    with patch.object(api, "_one_search", None):  # no names file built
        assert TestClient(api.app).get("/search.json?q=insulin").status_code == 404


@pytest.mark.parametrize("q", QUERIES)
def test_same_results_in_the_same_order_as_search(client, q):
    page = client.get("/search", params={"q": q})
    data = client.get("/search.json", params={"q": q})
    assert data.status_code == 200
    body = data.json()
    rows = ([r["address"] for r in body["exact"]]
            + [r["address"] for g in body["groups"] for r in g["results"]])
    if page.status_code == 303:  # /search sends a whole-name match straight to its page
        assert body["goes_to"] == page.headers["location"]
        assert rows == [body["goes_to"]] or rows[:1] == [body["goes_to"]]
    else:
        assert body["goes_to"] is None
        assert rows == page_hrefs(page.text)
    assert body["query"] == q.strip()


def test_each_result_has_type_id_name_and_address(client):
    body = client.get("/search.json?q=insulin").json()
    kinds = [g["type"] for g in body["groups"]]
    assert kinds == ["disease", "medicine"]  # rule 2: this order
    for group in body["groups"]:
        for row in group["results"]:
            assert set(row) >= {"type", "id", "name", "address"}
            assert row["type"] == group["type"]
    glargine = next(r for g in body["groups"] for r in g["results"] if r["id"] == "CHEMBL1201631")
    assert (glargine["type"], glargine["name"], glargine["address"]) == (
        "medicine", "Insulin glargine", "/medicine/insulin-glargine")


def test_a_group_shows_three_rows_and_says_how_many_there_are(client):
    body = client.get("/search.json?q=insulin").json()
    disease = body["groups"][0]
    assert len(disease["results"]) == one_search.ROWS_SHOWN == 3
    assert disease["total"] > 3
    whole = client.get("/search.json?q=insulin&all=diseases").json()["groups"][0]
    assert len(whole["results"]) == whole["total"] == disease["total"]
    page = client.get("/search?q=insulin&all=diseases")
    assert [r["address"] for r in whole["results"]] == page_hrefs(page.text)[:whole["total"]]


def test_a_shown_other_name_comes_with_the_result(client):
    body = client.get("/search.json?q=T2DM").json()
    row = body["exact"][0] if body["exact"] else body["groups"][0]["results"][0]
    assert row["name"] == "Type 2 diabetes mellitus"
    assert row["also"] == "T2DM"


def test_the_safety_line_is_in_every_answer(client):
    for q in ("insulin", "xyzzy", "", "autism"):
        assert client.get("/search.json", params={"q": q}).json()["safety"] == SAFETY


def test_answers_are_noindex_and_not_saved(client):
    answer = client.get("/search.json?q=insulin")
    assert answer.headers["x-robots-tag"] == "noindex"
    assert answer.headers["cache-control"] == "no-store"
    assert answer.headers["content-type"].startswith("application/json")


def test_too_long_is_refused_as_api_search_does(client):
    long = "a" * (api.MAX_SEARCH_LETTERS + 1)
    answer = client.get("/search.json", params={"q": long})
    assert answer.status_code == 400
    assert answer.json()["detail"] == api.TOO_LONG
    assert client.get("/search.json", params={"q": "a" * api.MAX_SEARCH_LETTERS}).status_code == 200


def test_the_visitors_61st_search_in_a_minute_is_refused(client):
    limit = api.MAX_A_MINUTE["search"]
    for _ in range(limit):
        assert client.get("/search.json?q=insulin").status_code == 200
    over = client.get("/search.json?q=insulin")
    assert over.status_code == 429
    assert over.json()["detail"] == api.TOO_MANY


def test_it_shares_the_search_notepad_with_the_other_search_addresses(client):
    limit = api.MAX_A_MINUTE["search"]
    for _ in range(limit - 1):
        assert client.get("/search/did-you-mean?q=insulin").status_code == 200
    assert client.get("/search.json?q=insulin").status_code == 200
    assert client.get("/search.json?q=insulin").status_code == 429


def test_no_network_call_is_made(client):
    for q in QUERIES:
        client.get("/search.json", params={"q": q})  # the `refused` fixture fails the test on any call


def test_the_switch_name_is_one_place():
    assert site_chrome.SEARCH_JSON_SETTING == SETTING == api.SEARCH_JSON_SETTING
