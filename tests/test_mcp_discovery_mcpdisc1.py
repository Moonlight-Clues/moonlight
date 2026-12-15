"""Ticket MCPDISC1. One MCP Server Card (three addresses) and one AI Catalog (one address) on the main site.

The card follows modelcontextprotocol/experimental-ext-server-card (schema.ts, docs/discovery.md);
the catalog follows Agent-Card/ai-catalog (specification/ai-catalog.md). The card's words are
server.json's, and no other.
"""

import json
import pathlib

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
SERVER_JSON = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))

CARD_PATHS = ["/.well-known/mcp/server-card.json", "/.well-known/mcp.json", "/.well-known/mcp-server"]
CATALOG_PATHS = ["/.well-known/ai-catalog.json"]
ALL_PATHS = CARD_PATHS + CATALOG_PATHS
CARD_TYPE = "application/mcp-server-card+json"
CATALOG_TYPE = "application/ai-catalog+json"
TYPE_OF = {**{p: CARD_TYPE for p in CARD_PATHS}, **{p: CATALOG_TYPE for p in CATALOG_PATHS}}

CARD = {
    "$schema": "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
    "name": "com.moonlightclues/moonlight",
    "title": "Moonlight",
    "description": "Search diseases, medicines and proteins, find recruiting trials, and see a medicine's sources.",
    "version": "1.3.0",  # ticket EA3, Kashish 15 Dec 2026 (was 1.2.0, ticket APP8; was 1.1.0)
    "websiteUrl": "https://moonlightclues.com",
    "repository": {
        "url": "https://github.com/Moonlight-Clues/moonlight",
        "source": "github",
        "id": "1452190982",
    },
    "remotes": [{"type": "streamable-http", "url": "https://mcp.moonlightclues.com/mcp"}],
}
CATALOG = {
    "specVersion": "0.9",
    "entries": [
        {
            "identifier": "urn:air:moonlightclues.com:mcp:moonlight",
            "type": "application/mcp-server-card+json",
            "url": "https://moonlightclues.com/.well-known/mcp/server-card.json",
        }
    ],
}

BLOCKED = {
    "ClaudeBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
    "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; GPTBot/1.2; +https://openai.com/gptbot)",
    "meta-externalagent": "meta-externalagent/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler)",
    "CCBot": "CCBot/2.0 (https://commoncrawl.org/faq/)",
}
ALLOWED = {
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "Claude-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +Claude-User@anthropic.com)",
}


@pytest.fixture(scope="module")
def client():
    return TestClient(api.app)


def _bytes(obj) -> bytes:
    return json.dumps(obj, indent=2, ensure_ascii=False).encode("utf-8") + b"\n"


@pytest.mark.parametrize("path", ALL_PATHS)
def test_status_type_cache_and_no_cookie(client, path):
    r = client.get(path)
    assert r.status_code == 200
    assert r.headers["content-type"] == TYPE_OF[path]
    assert r.headers["cache-control"] == disease_page.CACHE_CONTROL
    assert "set-cookie" not in r.headers
    assert len(r.cookies) == 0


@pytest.mark.parametrize("path", CARD_PATHS)
def test_card_exact_body(client, path):
    assert client.get(path).content == _bytes(CARD)


@pytest.mark.parametrize("path", CATALOG_PATHS)
def test_catalog_exact_body(client, path):
    assert client.get(path).content == _bytes(CATALOG)


def test_three_card_paths_serve_the_same_bytes(client):
    assert len({client.get(p).content for p in CARD_PATHS}) == 1


def test_ard_json_is_not_served(client):
    # ARD may not accept this format, so the catalog has one address only
    assert client.get("/.well-known/ard.json").status_code == 404


def test_card_matches_server_json_field_by_field(client):
    card = client.get(CARD_PATHS[0]).json()
    for field in ("name", "title", "description", "version", "websiteUrl", "repository", "remotes"):
        assert card[field] == SERVER_JSON[field], field
    # no field server.json lacks; $schema is the spec's own (v1 card), not the registry's
    assert set(card) <= set(SERVER_JSON)
    assert card["$schema"] != SERVER_JSON["$schema"]
    assert card["remotes"] == [{"type": "streamable-http", "url": "https://mcp.moonlightclues.com/mcp"}]


def test_card_follows_the_spec_schema_limits(client):
    card = client.get(CARD_PATHS[0]).json()
    assert card["$schema"] == "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json"
    assert len(card["description"]) <= 100 and len(card["title"]) <= 100
    assert card["name"].count("/") == 1


def test_catalog_entry_points_at_the_card(client):
    entry = client.get("/.well-known/ai-catalog.json").json()["entries"][0]
    assert entry["url"].endswith(CARD_PATHS[0])
    assert entry["type"] == "application/mcp-server-card+json"
    assert entry["identifier"] == "urn:air:moonlightclues.com:mcp:moonlight"
    assert len(client.get("/.well-known/ai-catalog.json").json()["entries"]) == 1


@pytest.mark.parametrize("path", ALL_PATHS)
def test_head_matches_get_without_body(client, path):
    g, h = client.get(path), client.head(path)
    assert h.status_code == 200 and h.content == b""
    assert h.headers["content-type"] == g.headers["content-type"]
    assert h.headers["cache-control"] == g.headers["cache-control"]


@pytest.mark.parametrize("method", ["post", "put", "delete", "patch"])
@pytest.mark.parametrize("path", ALL_PATHS)
def test_only_get_and_head(client, method, path):
    assert getattr(client, method)(path).status_code == 405


def test_not_in_sitemap_and_robots_unchanged(client, monkeypatch):
    monkeypatch.setenv("SITEMAP_ENABLED", "1")
    robots = client.get("/robots.txt").text
    assert ".well-known" not in robots
    assert robots.startswith(api.AI_TRAINING_BOTS_ROBOTS)
    assert robots.endswith(f"User-agent: *\nAllow: /\nDisallow: /api/\n\nSitemap: {api.SITEMAP_INDEX_URL}\n")
    for name in ("sitemap.xml", "sitemap-medicines.xml", "sitemap-proteins.xml", "sitemap-1.xml"):
        assert ".well-known" not in client.get("/" + name).text


@pytest.mark.parametrize("path", ALL_PATHS)
@pytest.mark.parametrize("name", BLOCKED)
def test_blocked_ai_crawlers_still_get_403(client, name, path):
    r = client.get(path, headers={"User-Agent": BLOCKED[name]})
    assert r.status_code == 403 and r.content == b""


@pytest.mark.parametrize("path", ALL_PATHS)
@pytest.mark.parametrize("name", ALLOWED)
def test_googlebot_and_claude_user_get_200(client, name, path):
    r = client.get(path, headers={"User-Agent": ALLOWED[name]})
    assert r.status_code == 200
    assert r.content == client.get(path).content


def test_homepage_still_answers_and_does_not_mention_the_discovery_files(client):
    # web/index.html is not touched by this ticket (checked with git diff in the PR);
    # the server fills in its canonical link and build line, so its bytes are not the file's.
    r = client.get("/")
    assert r.status_code == 200
    assert ".well-known" not in r.text
