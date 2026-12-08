"""Ticket 3.71. One front door, and the visitor limit behind it.

1. PROXIES_IN_FRONT comes from the environment variable of the same name
   when it is a whole number from 1 to 5, else 1. Read once at start.
2. GET /api/forwarded answers {"entries": N}: how many entries this
   request's X-Forwarded-For holds (0 when none). Only the count.
   /api/version is unchanged (Kashish chose (b), 2 Dec 2026).
3. With CANONICAL_HOST set, a GET or HEAD for any other Host (compared
   without its port) is answered with a 301 to https://<CANONICAL_HOST>,
   same path and query. Not for /api/version or /api/forwarded, never for
   another method, and nothing changes when CANONICAL_HOST is not set.

No network. The addresses are from the ranges kept for examples
(RFC 5737), so they belong to nobody.
"""

import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import api

ROOT = Path(__file__).resolve().parent.parent
RUN_APP = "moonlight-x.run.app"


def client():
    return TestClient(api.app, follow_redirects=False)


@pytest.fixture(autouse=True)
def fresh_visitors():
    api.forget_visitors()
    yield
    api.forget_visitors()


# ---- 1. PROXIES_IN_FRONT from the environment ----

@pytest.mark.parametrize("value, expected", [
    ("1", 1), ("2", 2), ("5", 5), (" 3 ", 3),
    (None, 1), ("", 1), ("0", 1), ("6", 1), ("-2", 1), ("2.5", 1),
    ("two", 1), ("+2", 1), ("99999999999999999999", 1),
])
def test_proxies_in_front_is_a_whole_number_from_1_to_5_else_1(value, expected):
    assert api._proxies_in_front(value) == expected


def _read_at_start(value):
    """Start a fresh Python, import the API with the variable set (or not),
    and say what PROXIES_IN_FRONT became. Importing asks nobody anything."""
    env = {k: v for k, v in os.environ.items() if k != "PROXIES_IN_FRONT"}
    if value is not None:
        env["PROXIES_IN_FRONT"] = value
    done = subprocess.run(
        [sys.executable, "-c", "from moonlight import api; print(api.PROXIES_IN_FRONT)"],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip().splitlines()[-1]


def test_proxies_in_front_is_read_from_the_environment_at_start():
    assert _read_at_start("2") == "2"
    assert _read_at_start("9") == "1"
    assert _read_at_start(None) == "1"


def test_the_visitor_is_the_entry_proxies_in_front_from_the_end():
    def visitor(header):
        return api._visitor(api.Request({"type": "http", "headers": [
            (b"x-forwarded-for", header.encode())], "client": ("192.0.2.1", 1)}))

    with patch.object(api, "PROXIES_IN_FRONT", 2):
        assert visitor("1.2.3.4, 203.0.113.7, 198.51.100.9") == "203.0.113.7"
        assert visitor("198.51.100.9") == "192.0.2.1"  # too few entries: the direct caller
    with patch.object(api, "PROXIES_IN_FRONT", 1):
        assert visitor("1.2.3.4, 203.0.113.7, 198.51.100.9") == "198.51.100.9"


def test_with_two_proxies_two_visitors_behind_one_front_door_get_their_own_limits():
    a = {"X-Forwarded-For": "203.0.113.7, 198.51.100.200"}
    b = {"X-Forwarded-For": "203.0.113.8, 198.51.100.200"}
    with patch.object(api, "_now", return_value=5000.0), \
            patch.object(api, "PROXIES_IN_FRONT", 2):
        for _ in range(api.MAX_A_MINUTE["search"]):
            api._take_place("search", _request(a))
        assert api._take_place("search", _request(a)) is None
        assert api._take_place("search", _request(b)) is not None


def _request(headers):
    return api.Request({"type": "http", "headers": [
        (k.lower().encode(), v.encode()) for k, v in headers.items()],
        "client": ("192.0.2.1", 1)})


# ---- 2. /api/forwarded counts the forwarding entries ----

def test_forwarded_says_how_many_forwarding_entries_there_are():
    assert client().get("/api/forwarded").json() == {"entries": 0}
    one = client().get("/api/forwarded", headers={"X-Forwarded-For": "203.0.113.7"})
    assert one.json() == {"entries": 1}
    three = client().get("/api/forwarded", headers={
        "X-Forwarded-For": "1.2.3.4, 203.0.113.7,198.51.100.9"})
    assert three.json() == {"entries": 3}


def test_forwarded_sends_the_count_and_never_an_address_and_stores_nothing():
    answer = client().get("/api/forwarded", headers={"X-Forwarded-For": "203.0.113.7, 198.51.100.9"})
    assert answer.status_code == 200
    assert answer.json() == {"entries": 2}
    assert "203.0.113.7" not in answer.text and "198.51.100.9" not in answer.text
    assert api.visitors_remembered() == 0


def test_the_count_is_never_logged(caplog, capsys):
    with caplog.at_level("DEBUG"):
        client().get("/api/forwarded", headers={"X-Forwarded-For": "203.0.113.7"})
    out = capsys.readouterr()
    assert "203.0.113.7" not in caplog.text + out.out + out.err


def test_version_is_unchanged():
    body = client().get("/api/version", headers={"X-Forwarded-For": "203.0.113.7"}).json()
    assert set(body) == {"fingerprint", "revision", "paper_url", "data_url", "release"}  # data_url: ticket FTR2


# ---- 3. The redirect to the one front door ----

def test_example_run_app_goes_to_moonlightclues_com(monkeypatch):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    answer = client().get("/?disease=MONDO_0015924", headers={"host": RUN_APP})
    assert answer.status_code == 301
    assert answer.headers["location"] == "https://moonlightclues.com/?disease=MONDO_0015924"


@pytest.mark.parametrize("path", [
    "/", "/corrections", "/robots.txt", "/api/search?q=asthma",
    "/api/clues?disease_id=MONDO_0015924&x=1", "/fonts/space-grotesk-latin-wght-normal.woff2",
    "/a%20b?q=a%26b",
])
def test_every_other_path_keeps_its_path_and_query(monkeypatch, path):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    answer = client().get(path, headers={"host": RUN_APP})
    assert answer.status_code == 301
    assert answer.headers["location"] == "https://moonlightclues.com" + path


def test_head_is_redirected_too(monkeypatch):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    answer = client().head("/?disease=MONDO_0015924", headers={"host": RUN_APP})
    assert answer.status_code == 301
    assert answer.headers["location"] == "https://moonlightclues.com/?disease=MONDO_0015924"


def test_a_report_post_on_run_app_is_answered_normally(monkeypatch):
    """A tab left open on run.app loses nothing: the POST is answered
    exactly as on the canonical host."""
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    there = client().post("/api/report", json={}, headers={"host": RUN_APP})
    here = client().post("/api/report", json={}, headers={"host": "moonlightclues.com"})
    assert there.status_code != 301 and "location" not in there.headers
    assert (there.status_code, there.json()) == (here.status_code, here.json())


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
def test_no_other_method_is_redirected(monkeypatch, method):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    answer = client().request(method, "/robots.txt", headers={"host": RUN_APP})
    assert answer.status_code != 301 and "location" not in answer.headers


def test_version_and_forwarded_are_answered_normally_on_any_host(monkeypatch):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    answer = client().get("/api/version?fresh=1", headers={"host": RUN_APP})
    assert answer.status_code == 200
    assert "fingerprint" in answer.json()
    counted = client().get("/api/forwarded", headers={
        "host": RUN_APP, "X-Forwarded-For": "203.0.113.7"})
    assert (counted.status_code, counted.json()) == (200, {"entries": 1})


def test_the_canonical_host_itself_is_answered_normally(monkeypatch):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    with patch.object(api, "fetch_disease", return_value=None):
        for host in ("moonlightclues.com", "MoonlightClues.com", "moonlightclues.com:443",
                     "moonlightclues.com:8080"):
            assert client().get("/", headers={"host": host}).status_code == 200
    assert client().get("/robots.txt", headers={"host": "moonlightclues.com"}).status_code == 200


def test_another_host_with_a_port_is_still_redirected(monkeypatch):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    answer = client().get("/robots.txt", headers={"host": RUN_APP + ":443"})
    assert answer.status_code == 301
    assert answer.headers["location"] == "https://moonlightclues.com/robots.txt"


def test_canonical_host_over_http_still_gets_the_https_canonical_link(monkeypatch):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    with patch.object(api, "fetch_disease", return_value=None):
        answer = client().get("/?disease=MONDO_1", headers={
            "host": "moonlightclues.com", "x-forwarded-proto": "http"})
    assert answer.status_code == 200
    assert '<link rel="canonical" href="https://moonlightclues.com/?disease=MONDO_1">' in answer.text
    assert answer.text.count('rel="canonical"') == 1


@pytest.mark.parametrize("value", [None, "", "   "])
def test_without_canonical_host_nothing_is_redirected(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("CANONICAL_HOST", raising=False)
    else:
        monkeypatch.setenv("CANONICAL_HOST", value)
    answer = client().get("/robots.txt", headers={"host": RUN_APP})
    assert answer.status_code == 200


def test_a_canonical_host_that_is_not_a_host_name_is_as_if_not_set(monkeypatch):
    # The same rule as the canonical link (ticket 3.50).
    monkeypatch.setenv("CANONICAL_HOST", 'a"><b')
    assert client().get("/robots.txt", headers={"host": RUN_APP}).status_code == 200


def test_the_redirect_cannot_be_sent_somewhere_else(monkeypatch):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    answer = client().get("//evil.example/x", headers={"host": RUN_APP})
    assert answer.status_code == 301
    assert answer.headers["location"].startswith("https://moonlightclues.com/")


def test_the_page_only_calls_relative_addresses():
    """The redirect is safe for the page: everything it asks of the API is a
    same-site address, so on moonlightclues.com nothing it calls is redirected."""
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    assert "run.app/" not in page
    for call in ('fetch("/api/version")', 'fetch("/api/report"'):
        assert call in page
