"""Ticket BOT1: robots.txt gives six training crawlers their own groups. No network."""

import pytest
from fastapi.testclient import TestClient

from moonlight import api

BLOCKED = ("ClaudeBot", "GPTBot", "meta-externalagent", "CCBot", "Google-Extended", "Applebot-Extended")
NOT_BLOCKED = ("Googlebot", "bingbot", "Claude-User", "Claude-SearchBot", "ChatGPT-User", "OAI-SearchBot",
               "PerplexityBot", "Meta-ExternalFetcher", "facebookexternalhit")
SITEMAP = f"Sitemap: {api.SITEMAP_INDEX_URL}\n"


def robots(monkeypatch, sitemap=None, preview=None):
    for name, value in (("SITEMAP_ENABLED", sitemap), ("PREVIEW_MODE", preview)):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)
    return TestClient(api.app).get("/robots.txt").text


@pytest.mark.parametrize("sitemap", [None, "1"])
def test_three_groups_each_disallow_everything_and_sit_above_the_star_group(monkeypatch, sitemap):
    text = robots(monkeypatch, sitemap=sitemap)
    groups = text.strip().split("\n\n")
    assert groups[:6] == [f"User-agent: {bot}\nDisallow: /" for bot in BLOCKED]
    assert groups[6].startswith("User-agent: *\n")


@pytest.mark.parametrize("sitemap", [None, "1"])
def test_no_comment_lines_in_robots_txt(monkeypatch, sitemap):
    assert "#" not in robots(monkeypatch, sitemap=sitemap)


def test_the_list_is_one_name_per_line_and_drives_the_text(monkeypatch):
    assert api.AI_TRAINING_BOTS == BLOCKED
    monkeypatch.setattr(api, "AI_TRAINING_BOTS_ROBOTS", "User-agent: Example\nDisallow: /\n\n")
    assert robots(monkeypatch).startswith("User-agent: Example\nDisallow: /\n\nUser-agent: *\n")


def test_star_group_is_unchanged_with_the_sitemap_off(monkeypatch):
    text = robots(monkeypatch)
    assert text.endswith("User-agent: *\nDisallow: /api/\n")
    assert "Sitemap" not in text


def test_star_group_and_sitemap_line_are_unchanged_with_the_sitemap_on(monkeypatch):
    text = robots(monkeypatch, sitemap="1")
    assert text.endswith("User-agent: *\nAllow: /\nDisallow: /api/\n\n" + SITEMAP)


@pytest.mark.parametrize("agent", NOT_BLOCKED)
def test_these_agents_are_not_blocked(monkeypatch, agent):
    for sitemap in (None, "1"):
        assert agent.lower() not in robots(monkeypatch, sitemap=sitemap).lower()


def test_the_app_does_not_block_by_user_agent(monkeypatch):
    monkeypatch.delenv("PREVIEW_MODE", raising=False)
    web = TestClient(api.app)
    for agent in BLOCKED:
        assert web.get("/api/version", headers={"user-agent": agent}).status_code == 200


def test_preview_host_still_disallows_all(monkeypatch):
    assert robots(monkeypatch, sitemap="1", preview="1") == "User-agent: *\nDisallow: /\n"
