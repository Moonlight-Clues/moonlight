"""Ticket MCP5-D. moonlight_find_trials' sibling sentence before the safety line, UNSIGNED.

While MCP_TRIAL_DETAIL_ENABLED is on, the sibling is "For one trial's details, use moonlight_get_trial."
immediately before "For research and learning, not medical advice." With the switch off, the description
is main's sentences from the file, word for word. No network.
"""

import re

import anyio
import pytest
from mcp import Client

from moonlight import mcp_server

FIND = "moonlight_find_trials"
DETAIL_ON = "MCP_TRIAL_DETAIL_ENABLED"
TRIALS_ON = "MCP_TRIALS_TOOL_ENABLED"
SAFETY = "For research and learning, not medical advice."
SIBLING = "For one trial's details, use moonlight_get_trial."


def sentences(text):
    return [part for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part]


def listed(server=None):
    async def go():
        async with Client(server or mcp_server.server) as client:
            return (await client.list_tools()).tools
    return anyio.run(go)


def main_description():
    return " ".join(mcp_server.OPTIONAL_TOOLS[FIND]["sentences"])


@pytest.fixture
def trials_on(monkeypatch):
    monkeypatch.setenv(TRIALS_ON, "1")


def test_the_file_holds_the_new_sibling_words():
    said = mcp_server.OPTIONAL_TOOLS[FIND]
    assert said["sibling"] == SIBLING
    assert SIBLING not in main_description()


def test_with_the_detail_switch_off_the_description_is_mains_sentences(trials_on, monkeypatch):
    monkeypatch.delenv(DETAIL_ON, raising=False)
    text = mcp_server.description(FIND)
    assert text == main_description()
    assert "moonlight_get_trial" not in text
    parts = sentences(text)
    assert parts[-1] == SAFETY
    assert SIBLING not in parts
    tool = next(t for t in listed(mcp_server.build()) if t.name == FIND)
    assert tool.description == text


def test_with_the_detail_switch_on_the_sibling_sits_before_the_safety_line(trials_on, monkeypatch):
    monkeypatch.setenv(DETAIL_ON, "1")
    text = mcp_server.description(FIND)
    parts = sentences(text)
    assert parts[-2] == SIBLING
    assert parts[-1] == SAFETY
    assert text == main_description().replace(
        " " + SAFETY,
        " " + SIBLING + " " + SAFETY,
    )
    tool = next(t for t in listed(mcp_server.build()) if t.name == FIND)
    assert tool.description == text
    assert len(text.split()) <= 100