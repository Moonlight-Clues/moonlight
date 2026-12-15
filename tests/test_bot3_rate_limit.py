"""Ticket BOT3 (MAIN 14). ElevenlabsCrawler joins the 403 list, and a per-IP hourly limit on
entity pages behind RATE_LIMIT_ENABLED (off). No network."""

import logging

import pytest
from fastapi.testclient import TestClient

from moonlight import api, page_limit

ELEVEN_CRAWLER = "Mozilla/5.0 (compatible; ElevenlabsCrawler/1.0; +https://elevenlabs.io)"
ELEVEN_BOT = "Mozilla/5.0 (compatible; ElevenlabsBot/1.0; +https://elevenlabs.io)"
BROWSER = "Mozilla/5.0 (X11; Linux x86_64) Firefox/120.0"


@pytest.fixture(autouse=True)
def fresh_counts():
    page_limit.forget()
    yield
    page_limit.forget()


@pytest.fixture
def client():
    return TestClient(api.app)


def _ip(n):
    return {"X-Forwarded-For": f"203.0.113.{n}", "User-Agent": BROWSER}


# ---- 1. ElevenlabsCrawler blocked, ElevenlabsBot allowed ----

def test_elevenlabs_crawler_gets_empty_403(client):
    r = client.get("/api/version", headers={"User-Agent": ELEVEN_CRAWLER})
    assert r.status_code == 403
    assert r.content == b""
    assert "ElevenlabsCrawler" in api.BLOCKED_AI_BOTS


def test_elevenlabs_bot_is_allowed(client):
    r = client.get("/api/version", headers={"User-Agent": ELEVEN_BOT})
    assert r.status_code == 200
    assert "ElevenlabsBot" not in api.BLOCKED_AI_BOTS


# ---- which paths are limited ----

@pytest.mark.parametrize("path", [
    "/disease/asthma", "/disease/asthma.json", "/medicine/aspirin", "/medicine/aspirin.json",
    "/protein/erbb2", "/protein/erbb2.json", "/trials", "/trials/", "/trials.json",
])
def test_entity_paths_are_limited(path):
    assert page_limit.limited_path(path)


@pytest.mark.parametrize("path", [
    "/", "/robots.txt", api.GLAMA_CLAIM_PATH, "/fonts/x.woff2", "/shape3d/view.js", "/home3d/view.js",
    "/diseases", "/medicines/a", "/proteins", "/api/version", "/sitemap.xml", "/diseasex",
])
def test_other_paths_are_never_limited(path):
    assert not page_limit.limited_path(path)


# ---- 2 and 6. under / over the limit ----

def _fill(monkeypatch, n, ip=1):
    """Count n visits for one address without drawing a page."""
    monkeypatch.setenv(page_limit.SETTING, "1")
    for _ in range(n):
        assert page_limit.take(f"203.0.113.{ip}") is None


def test_under_the_limit_passes(monkeypatch, client):
    _fill(monkeypatch, page_limit.MAX_AN_HOUR - 1)
    r = client.get("/disease/no-such-disease-bot3", headers=_ip(1))
    assert r.status_code != 429


def test_over_the_limit_gets_empty_429_with_retry_after(monkeypatch, client):
    _fill(monkeypatch, page_limit.MAX_AN_HOUR)
    for path in ("/disease/asthma", "/medicine/aspirin.json", "/protein/erbb2", "/trials"):
        r = client.get(path, headers=_ip(1))
        assert r.status_code == 429
        assert r.content == b""
        wait = int(r.headers["retry-after"])
        assert 1 <= wait <= page_limit.WINDOW_SECONDS


def test_another_address_is_not_limited(monkeypatch, client):
    _fill(monkeypatch, page_limit.MAX_AN_HOUR)
    assert client.get("/disease/no-such-disease-bot3", headers=_ip(2)).status_code != 429


def test_limit_answers_before_any_page_work(monkeypatch, client):
    _fill(monkeypatch, page_limit.MAX_AN_HOUR)

    class Boom:
        def __getattr__(self, name):
            raise AssertionError("page work ran")

    # Any use of the disease page module by a route or an inner middleware would raise.
    monkeypatch.setattr(api, "disease_page", Boom())
    r = client.get("/disease/asthma", headers=_ip(1))
    assert r.status_code == 429


def test_window_resets_after_an_hour(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(page_limit, "_now", lambda: clock[0])
    _fill(monkeypatch, page_limit.MAX_AN_HOUR)
    assert page_limit.take("203.0.113.1") is not None
    clock[0] += page_limit.WINDOW_SECONDS
    assert page_limit.take("203.0.113.1") is None


def test_client_address_is_the_entry_cloud_run_wrote(monkeypatch, client):
    # Earlier entries are whatever the visitor sent; the last one is Google's front door's.
    _fill(monkeypatch, page_limit.MAX_AN_HOUR, ip=9)
    spoof = {"X-Forwarded-For": "198.51.100.7, 203.0.113.9", "User-Agent": BROWSER}
    assert client.get("/disease/asthma", headers=spoof).status_code == 429
    other = {"X-Forwarded-For": "203.0.113.9, 198.51.100.7", "User-Agent": BROWSER}
    assert client.get("/disease/no-such-disease-bot3", headers=other).status_code != 429


# ---- 3. exempt paths and agents ----

@pytest.mark.parametrize("agent", [
    "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "DuckDuckBot/1.1; (+http://duckduckgo.com/duckduckbot.html)",
    "mozilla/5.0 (compatible; GOOGLEBOT/2.1)",
])
def test_search_engines_are_never_limited(monkeypatch, client, agent):
    _fill(monkeypatch, page_limit.MAX_AN_HOUR)
    r = client.get("/disease/no-such-disease-bot3", headers={"X-Forwarded-For": "203.0.113.1", "User-Agent": agent})
    assert r.status_code != 429


@pytest.mark.parametrize("path", ["/robots.txt", api.GLAMA_CLAIM_PATH, "/fonts/none.woff2", "/"])
def test_exempt_paths_pass_over_the_limit(monkeypatch, client, path):
    _fill(monkeypatch, page_limit.MAX_AN_HOUR)
    assert client.get(path, headers=_ip(1)).status_code != 429


def test_exempt_visits_do_not_count(monkeypatch, client):
    monkeypatch.setenv(page_limit.SETTING, "1")
    for _ in range(3):
        client.get("/robots.txt", headers=_ip(3))
        client.get("/disease/x", headers={"X-Forwarded-For": "203.0.113.3", "User-Agent": "Googlebot/2.1"})
    assert page_limit.count("203.0.113.3") == 0


# ---- 4. switch off changes nothing ----

@pytest.mark.parametrize("value", [None, "", "0", "off", "false"])
def test_switch_off_changes_nothing(monkeypatch, client, value):
    monkeypatch.setenv(page_limit.SETTING, "1")
    for _ in range(page_limit.MAX_AN_HOUR + 5):
        page_limit.take("203.0.113.1")
    if value is None:
        monkeypatch.delenv(page_limit.SETTING, raising=False)
    else:
        monkeypatch.setenv(page_limit.SETTING, value)
    page_limit.forget()
    before = [client.get(p, headers=_ip(1)) for p in ("/disease/asthma", "/trials", "/robots.txt")]
    # Many more visits with the switch off: same status and bytes every time, never a 429.
    for _ in range(page_limit.MAX_AN_HOUR + 5):
        client.get("/trials", headers=_ip(1))
    for path, first in zip(("/disease/asthma", "/trials", "/robots.txt"), before):
        again = client.get(path, headers=_ip(1))
        assert again.status_code == first.status_code != 429
        assert again.content == first.content
        assert "retry-after" not in again.headers
    assert page_limit.count("203.0.113.1") == 0


def test_switch_off_counts_nothing(monkeypatch, client):
    monkeypatch.delenv(page_limit.SETTING, raising=False)
    for _ in range(page_limit.MAX_AN_HOUR + 1):
        client.get("/disease/no-such-disease-bot3", headers=_ip(4))
    assert page_limit.count("203.0.113.4") == 0
    assert client.get("/disease/no-such-disease-bot3", headers=_ip(4)).status_code != 429


# ---- 5. one log line per limited address per hour ----

def test_one_log_line_per_limited_address_per_hour(monkeypatch, caplog):
    clock = [5000.0]
    monkeypatch.setattr(page_limit, "_now", lambda: clock[0])
    _fill(monkeypatch, page_limit.MAX_AN_HOUR, ip=5)
    with caplog.at_level(logging.INFO, logger=page_limit.LOGGER_NAME):
        for _ in range(10):
            page_limit.take("203.0.113.5")
        lines = [r.getMessage() for r in caplog.records if r.name == page_limit.LOGGER_NAME]
        assert len(lines) == 1
        assert "203.0.113.5" in lines[0] and str(page_limit.MAX_AN_HOUR + 1) in lines[0]
        clock[0] += page_limit.WINDOW_SECONDS
        _fill(monkeypatch, page_limit.MAX_AN_HOUR, ip=5)
        page_limit.take("203.0.113.5")
        lines = [r.getMessage() for r in caplog.records if r.name == page_limit.LOGGER_NAME]
        assert len(lines) == 2
