"""Ticket CL5. Privacy and headers (AUD1 5.2, 5.3, 5.6, 5.8).

1. The Dockerfile starts uvicorn with --no-access-log.
2. A search query is never written to the disk cache or Firestore. Search
   results live in memory only, with a size limit.
3. One middleware puts four security headers on every response.
4. POST /api/report accepts only application/json.
5. The home page has the same Cache-Control as the disease pages.
6. DECISIONS.md says what Umami really receives.

No network.
"""

import re
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import api, cache, disease_page, fetch

ROOT = Path(__file__).resolve().parent.parent
HITS = {"data": {"search": {"hits": [
    {"id": "MONDO_0005148", "name": "type 2 diabetes mellitus", "entity": "disease",
     "category": ["disease"], "object": {"synonyms": []}}]}}}


@pytest.fixture(autouse=True)
def _version(monkeypatch):
    monkeypatch.setattr(fetch, "data_version", lambda: "26.09")
    fetch.forget_searches()
    yield
    fetch.forget_searches()


def client():
    return TestClient(api.app)


# 1
def test_dockerfile_turns_the_access_log_off():
    cmd = [line for line in (ROOT / "Dockerfile").read_text().splitlines()
           if line.startswith("CMD")]
    assert len(cmd) == 1 and "uvicorn" in cmd[0] and "--no-access-log" in cmd[0]


# 2
def _search_with_a_secret(tmp_path, monkeypatch, word="secretwordxyz"):
    monkeypatch.setenv(cache.FOLDER_VARIABLE, str(tmp_path))
    saved = []
    monkeypatch.setattr(cache, "_firestore_save", lambda *a, **k: saved.append(a))
    fetch.forget_searches()
    with patch.object(fetch, "_send", return_value=HITS), \
         patch.object(fetch, "_send_new_api", return_value=HITS):
        fetch.search_matches(word)
    return saved


def test_a_search_is_not_written_to_disk_or_firestore(tmp_path, monkeypatch):
    saved = _search_with_a_secret(tmp_path, monkeypatch)
    assert saved == []
    for path in tmp_path.rglob("*"):
        if path.is_file():
            assert "secretwordxyz" not in path.read_text(errors="ignore")


def test_a_search_is_not_in_the_cache_module_memory(tmp_path, monkeypatch):
    _search_with_a_secret(tmp_path, monkeypatch)
    assert not any("secretwordxyz" in str(place) for place in cache._memory)


def test_the_same_search_is_answered_from_memory(tmp_path, monkeypatch):
    monkeypatch.setenv(cache.FOLDER_VARIABLE, str(tmp_path))
    fetch.forget_searches()
    with patch.object(fetch, "_send", return_value=HITS) as old, \
         patch.object(fetch, "_send_new_api", return_value=HITS) as new:
        fetch.search_matches("diabetes")
        fetch.search_matches("diabetes")
        assert old.call_count + new.call_count == 1


def test_search_memory_has_a_size_limit(tmp_path, monkeypatch):
    monkeypatch.setenv(cache.FOLDER_VARIABLE, str(tmp_path))
    fetch.forget_searches()
    with patch.object(fetch, "_send", return_value=HITS), \
         patch.object(fetch, "_send_new_api", return_value=HITS):
        for number in range(fetch.SEARCH_MEMORY_LIMIT + 50):
            fetch.search_matches(f"word{number}")
    assert fetch.searches_kept() == fetch.SEARCH_MEMORY_LIMIT


# 3
FOUR = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "content-security-policy": "frame-ancestors 'none'",
    "referrer-policy": "strict-origin-when-cross-origin",
    "strict-transport-security": "max-age=31536000",
}


def _has_the_headers(answer):
    for name, value in FOUR.items():
        assert answer.headers.get(name) == value, name


def test_headers_on_the_home_page_the_api_and_a_404():
    c = client()
    for answer in (c.get("/"), c.get("/api/version"), c.get("/nothing-here"),
                   c.get("/api/search?q="), c.head("/")):
        _has_the_headers(answer)


def test_headers_on_an_error_from_a_route():
    answer = client().post("/api/report", content=b"x", headers={"content-type": "text/plain"})
    _has_the_headers(answer)


def test_headers_on_a_redirect(monkeypatch):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    answer = client().get("/", headers={"host": "x.run.app"}, follow_redirects=False)
    assert answer.status_code == 301
    _has_the_headers(answer)


def test_only_a_frame_rule_in_the_csp():
    csp = client().get("/").headers["content-security-policy"]
    assert csp == "frame-ancestors 'none'"


# 4
def test_report_refuses_other_content_types():
    c = client()
    for kind in ("text/plain", "application/x-www-form-urlencoded", "multipart/form-data"):
        assert c.post("/api/report", content=b'{"a": 1}', headers={"content-type": kind}
                      ).status_code == 415, kind
    assert c.post("/api/report", content=b'{"a": 1}').status_code == 415


def test_report_still_takes_json_with_a_charset():
    answer = client().post("/api/report", content=b'{"website": "robot"}',
                           headers={"content-type": "application/json; charset=utf-8"})
    assert answer.status_code == 200


# 5
def test_home_cache_control_is_the_disease_page_one():
    assert client().get("/").headers["cache-control"] == disease_page.CACHE_CONTROL
    assert disease_page.CACHE_CONTROL == "public, max-age=0, s-maxage=600"
    assert client().get("/?disease=MONDO_0005148").headers["cache-control"] == disease_page.CACHE_CONTROL


# 6
def test_decisions_says_what_umami_receives():
    text = (ROOT / "DECISIONS.md").read_text()
    line = [l for l in text.splitlines() if "Umami" in l]
    assert line, "no Umami line"
    joined = " ".join(line)
    for part in ("country", "hostname", "screen size", "language", "referring site",
                 "first part of the address", "IP address", "browser"):
        assert part in joined, part
    assert "It never gets the disease" in joined
