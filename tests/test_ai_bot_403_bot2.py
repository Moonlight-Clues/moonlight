"""Ticket BOT2. Four AI training crawlers get 403 with an empty body; everyone else is untouched."""

import pytest
from fastapi.testclient import TestClient

from moonlight import api

BLOCKED = {
    "ClaudeBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
    "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; GPTBot/1.2; +https://openai.com/gptbot)",
    "meta-externalagent": "meta-externalagent/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler)",
    "CCBot": "CCBot/2.0 (https://commoncrawl.org/faq/)",
}

ALLOWED = {
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "bingbot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm) Chrome/116.0.1938.76 Safari/537.36",
    "Claude-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +Claude-User@anthropic.com)",
    "Claude-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-SearchBot/1.0; +searchbot@anthropic.com)",
    "ChatGPT-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot",
    "OAI-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot",
    "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
    "Perplexity-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)",
    "Meta-ExternalFetcher": "meta-externalfetcher/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler)",
    "facebookexternalhit": "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uagent.php)",
    "Safari": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Chrome": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
}

PATHS = ["/", "/disease/asthma", "/disease/asthma.json", "/api/version", "/api/clues"]


@pytest.fixture(scope="module")
def client():
    return TestClient(api.app)


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("name", BLOCKED)
def test_blocked_agent_gets_403(client, name, path):
    r = client.get(path, headers={"User-Agent": BLOCKED[name]})
    assert r.status_code == 403
    assert r.content == b""


def test_blocked_match_ignores_case(client):
    assert client.get("/", headers={"User-Agent": "xx claudebot/1 xx"}).status_code == 403


@pytest.mark.parametrize("name", BLOCKED)
def test_robots_txt_open_to_blocked_agent(client, name):
    assert client.get("/robots.txt", headers={"User-Agent": BLOCKED[name]}).status_code == 200


@pytest.mark.parametrize("name", ALLOWED)
def test_allowed_agent_gets_200(client, name):
    r = client.get("/api/version", headers={"User-Agent": ALLOWED[name]})
    assert r.status_code == 200
    assert client.get("/", headers={"User-Agent": ALLOWED[name]}).status_code == 200
