"""Ticket BOT3. Reflectionbot, DataForSeoBot and MJ12bot join the 403 list and robots.txt. No network."""

import pytest
from fastapi.testclient import TestClient

from moonlight import api

NEW = {
    "Reflectionbot": "Mozilla/5.0 (compatible; Reflectionbot/1.0; +https://reflection.ai)",
    "DataForSeoBot": "Mozilla/5.0 (compatible; DataForSeoBot/1.0; +https://dataforseo.com/dataforseo-bot)",
    "MJ12bot": "Mozilla/5.0 (compatible; MJ12bot/v1.4.8; http://mj12bot.com/)",
}
OPEN = {
    "ExaSearchBot": "Mozilla/5.0 (compatible; ExaSearchBot/1.0; +https://exa.ai/bot)",
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "ChatGPT-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot",
    "Claude-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +Claude-User@anthropic.com)",
}
PATHS = ["/", "/disease/asthma", "/api/version"]


@pytest.fixture(scope="module")
def client():
    return TestClient(api.app)


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("name", NEW)
def test_new_bot_gets_empty_403(client, name, path):
    r = client.get(path, headers={"User-Agent": NEW[name]})
    assert r.status_code == 403
    assert r.content == b""


def test_match_ignores_case(client):
    assert client.get("/", headers={"User-Agent": "x mj12BOT/1 x"}).status_code == 403


@pytest.mark.parametrize("name", NEW)
def test_robots_txt_stays_readable_to_new_bots(client, name):
    assert client.get("/robots.txt", headers={"User-Agent": NEW[name]}).status_code == 200


@pytest.mark.parametrize("name", OPEN)
def test_open_agents_are_not_blocked(client, name):
    assert client.get("/api/version", headers={"User-Agent": OPEN[name]}).status_code == 200
    assert name.lower() not in api.BLOCKED_AI_BOTS_LOWER if hasattr(api, "BLOCKED_AI_BOTS_LOWER") else True
    assert name.lower() not in client.get("/robots.txt").text.lower()


@pytest.mark.parametrize("sitemap", [None, "1"])
def test_robots_has_a_disallow_group_for_each_new_bot(monkeypatch, client, sitemap):
    if sitemap is None:
        monkeypatch.delenv("SITEMAP_ENABLED", raising=False)
    else:
        monkeypatch.setenv("SITEMAP_ENABLED", sitemap)
    monkeypatch.delenv("PREVIEW_MODE", raising=False)
    text = client.get("/robots.txt").text
    for name in NEW:
        assert f"User-agent: {name}\nDisallow: /\n\n" in text
    assert text.index("User-agent: MJ12bot") < text.index("User-agent: *")
