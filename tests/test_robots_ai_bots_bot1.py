"""Ticket BOT1: robots.txt names five training crawlers; the app answers 403 to four. No network."""

import pytest
from fastapi.testclient import TestClient

from moonlight import api

BOTS = ("ClaudeBot", "GPTBot", "Meta-ExternalAgent", "Google-Extended", "CCBot")
SITEMAP = f"Sitemap: {api.SITEMAP_INDEX_URL}\n"


def robots(monkeypatch, sitemap=None, preview=None):
    for name, value in (("SITEMAP_ENABLED", sitemap), ("PREVIEW_MODE", preview)):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)
    return TestClient(api.app).get("/robots.txt").text


def groups(text):
    return [g for g in text.strip().split("\n\n")]


@pytest.mark.parametrize("sitemap", [None, "1"])
def test_three_groups_each_disallow_everything_and_sit_above_the_star_group(monkeypatch, sitemap):
    text = robots(monkeypatch, sitemap=sitemap)
    for bot in BOTS:
        assert f"User-agent: {bot}\nDisallow: /\n" in text
    assert [g.splitlines()[0] for g in groups(text)][:6] == (
        [f"User-agent: {bot}" for bot in BOTS] + ["User-agent: *"])


def test_star_group_is_unchanged_with_the_sitemap_off(monkeypatch):
    text = robots(monkeypatch)
    assert text.endswith("User-agent: *\nDisallow: /api/\n")
    assert "Sitemap" not in text


def test_star_group_and_sitemap_line_are_unchanged_with_the_sitemap_on(monkeypatch):
    text = robots(monkeypatch, sitemap="1")
    assert text.endswith("User-agent: *\nAllow: /\nDisallow: /api/\n\n" + SITEMAP)


def test_other_agents_are_not_blocked(monkeypatch):
    text = robots(monkeypatch, sitemap="1")
    for name in ("Googlebot", "Claude-User", "ChatGPT-User", "OAI-SearchBot", "PerplexityBot"):
        assert name not in text


def test_preview_host_still_disallows_all(monkeypatch):
    text = robots(monkeypatch, sitemap="1", preview="1")
    assert text == "User-agent: *\nDisallow: /\n"


# ---- the app's 403 ----
CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
BLOCKED = [
    "Mozilla/5.0 (compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
    "Mozilla/5.0 AppleWebKit/537.36 (compatible; GPTBot/1.1; +https://openai.com/gptbot)",
    "meta-externalagent/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler)",
    "CCBot/2.0 (https://commoncrawl.org/faq/)",
    "mozilla/5.0 (compatible; claudebot/1.0)",  # case does not matter
]
ALLOWED = [
    "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "Mozilla/5.0 (compatible; Claude-User/1.0; +Claude-User@anthropic.com)",
    "Claude-SearchBot/1.0",
    "Mozilla/5.0 AppleWebKit/537.36 (compatible; ChatGPT-User/1.0; +https://openai.com/bot)",
    "Mozilla/5.0 AppleWebKit/537.36 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)",
    "Mozilla/5.0 AppleWebKit/537.36 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
    "Mozilla/5.0 AppleWebKit/537.36 (compatible; Perplexity-User/1.0)",
    CHROME,
]


@pytest.fixture
def web(monkeypatch):
    monkeypatch.delenv("PREVIEW_MODE", raising=False)
    return TestClient(api.app)


def test_blocked_agents_get_403_on_home_a_disease_page_and_the_api(web):
    for agent in BLOCKED:
        for path in ("/", "/disease/asthma", "/api/version"):
            answer = web.get(path, headers={"user-agent": agent})
            assert answer.status_code == 403, (agent, path)
            assert answer.headers["content-type"].startswith("text/plain")
            assert "Forbidden" in answer.text


def test_a_blocked_agent_never_reaches_a_route_or_the_database(web, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("a route ran")
    monkeypatch.setattr(api, "_home_rows", boom, raising=False)
    assert web.get("/", headers={"user-agent": BLOCKED[0]}).status_code == 403


def test_blocked_agent_can_still_read_robots_txt(web):
    for agent in BLOCKED:
        answer = web.get("/robots.txt", headers={"user-agent": agent})
        assert answer.status_code == 200 and "User-agent: CCBot" in answer.text


def test_search_user_fetchers_and_browsers_are_allowed(web):
    for agent in ALLOWED:
        for path in ("/", "/api/version"):
            assert web.get(path, headers={"user-agent": agent}).status_code == 200, (agent, path)


def test_google_extended_is_not_blocked_by_the_app(web):
    assert web.get("/", headers={"user-agent": "Google-Extended"}).status_code == 200


def test_no_user_agent_is_allowed(web):
    assert web.get("/api/version", headers={"user-agent": ""}).status_code == 200
