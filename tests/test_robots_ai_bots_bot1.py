"""Ticket BOT1: robots.txt blocks ClaudeBot, GPTBot and Meta-ExternalAgent. No network."""

import pytest
from fastapi.testclient import TestClient

from moonlight import api

BOTS = ("ClaudeBot", "GPTBot", "Meta-ExternalAgent")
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
    assert [g.splitlines()[0] for g in groups(text)][:4] == [
        "User-agent: ClaudeBot", "User-agent: GPTBot", "User-agent: Meta-ExternalAgent", "User-agent: *"]


def test_star_group_is_unchanged_with_the_sitemap_off(monkeypatch):
    text = robots(monkeypatch)
    assert text.endswith("User-agent: *\nDisallow: /api/\n")
    assert "Sitemap" not in text


def test_star_group_and_sitemap_line_are_unchanged_with_the_sitemap_on(monkeypatch):
    text = robots(monkeypatch, sitemap="1")
    assert text.endswith("User-agent: *\nAllow: /\nDisallow: /api/\n\n" + SITEMAP)


def test_other_agents_are_not_blocked(monkeypatch):
    text = robots(monkeypatch, sitemap="1")
    for name in ("Googlebot", "Claude-User", "ChatGPT-User"):
        assert name not in text


def test_preview_host_still_disallows_all(monkeypatch):
    text = robots(monkeypatch, sitemap="1", preview="1")
    assert text == "User-agent: *\nDisallow: /\n"
