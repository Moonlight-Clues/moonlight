"""Glama ownership claim file on the main site. No network."""

import pytest
from fastapi.testclient import TestClient

from moonlight import api

PATH = "/.well-known/glama.json"
BODY = (b'{\n  "$schema": "https://glama.ai/mcp/schemas/connector.json",\n'
        b'  "claim": "glama_claim_GCu-II3usAdv_PX0fPZW-_GKGGxJdG82"\n}\n')
AGENTS = {
    "plain": None,
    "glama-style": "Mozilla/5.0 (compatible; Glama/1.0; +https://glama.ai)",
    "glama-bot": "GlamaBot/1.0 (+https://glama.ai/bot)",
}


@pytest.fixture(scope="module")
def client():
    return TestClient(api.app)


@pytest.mark.parametrize("agent", AGENTS)
def test_exact_bytes_200_json_no_redirect_no_cookie(client, agent):
    headers = {"User-Agent": AGENTS[agent]} if AGENTS[agent] else {}
    r = client.get(PATH, headers=headers, follow_redirects=False)
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/json"
    assert r.content == BODY
    assert "set-cookie" not in r.headers and len(r.cookies) == 0


def test_head_matches_get(client):
    g, h = client.get(PATH), client.head(PATH, follow_redirects=False)
    assert h.status_code == 200 and h.content == b""
    assert h.headers["content-type"] == g.headers["content-type"] == "application/json"


def test_token_is_one_constant():
    assert api.GLAMA_CLAIM_TOKEN == "glama_claim_GCu-II3usAdv_PX0fPZW-_GKGGxJdG82"


def test_blocked_crawler_is_still_blocked_elsewhere_but_not_here(client):
    ua = {"User-Agent": "GPTBot/1.2"}
    assert client.get("/.well-known/mcp.json", headers=ua).status_code == 403
    assert client.get(PATH, headers=ua).status_code == 200


def test_robots_and_sitemaps_do_not_mention_it(client, monkeypatch):
    monkeypatch.setenv("SITEMAP_ENABLED", "1")
    assert "glama" not in client.get("/robots.txt").text.lower()
    assert "glama" not in client.get("/sitemap.xml").text.lower()
