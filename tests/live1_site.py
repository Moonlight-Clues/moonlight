"""Ticket LIVE1 (MAIN 13). The site's switches as they are set live, read from the deploy files.

Shared by tests/test_live_switches_live1.py (every page type and MCP tool, opened once with the live set) and
tests/live1_plugin.py (the old suite run again with the live set, for MAIN's list). Nothing here changes how any
other test runs: a test sees this set only if it asks for it.

- WEBSITE: every plain value on the live service "moonlight" (deploy/service.yaml), plus the three switches the
  ticket adds: DOCTOR_VIEW_ENABLED, HOME_V3_ENABLED and DOCTOR_ALERTS_ENABLED, each "1". The Gemini key is a
  Secret Manager reference there (valueFrom), so it is not a value and is never set here.
- MCP: every plain value on the MCP service "moonlight-mcp" (deploy/mcp-service.yaml).
- HAND_LIST_MARKS: every marker in tests/conftest.py that puts a real hand list back (conftest blanks or trims
  them for every test without the marker). With all of them on, every hand list is the real file.

No network, no key. The deploy files are read as text: two lines, "- name:" then "value:".
"""

import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SERVICE = ROOT / "deploy" / "service.yaml"
MCP_SERVICE = ROOT / "deploy" / "mcp-service.yaml"
# The ticket's three: on for the test, though neither deploy file sets them yet.
EXTRAS = {"DOCTOR_VIEW_ENABLED": "1", "HOME_V3_ENABLED": "1", "DOCTOR_ALERTS_ENABLED": "1"}
HAND_LIST_MARKERS = ("salt_parents", "wider_labels", "pmda_summaries", "approval_years", "card_notes",
                     "corr5", "corr8", "corr8c", "deut2", "label_lines")
HAND_LIST_MARKS = [getattr(pytest.mark, name) for name in HAND_LIST_MARKERS]

_PAIR = re.compile(r"^\s*- name: (\S+)\s*\n\s*value: (.*?)\s*$", re.M)


def read_env(path: pathlib.Path) -> dict:
    """{name: value} for every env entry with a plain value. A valueFrom entry (a secret) is left out."""
    found = {}
    for name, value in _PAIR.findall(path.read_text(encoding="utf-8")):
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        found[name] = value
    return found


def website() -> dict:
    return {**read_env(SERVICE), **EXTRAS}


def mcp() -> dict:
    return read_env(MCP_SERVICE)


# On/off switches that do not end in _ENABLED (the code reads it as api.REDIRECT_SETTING).
OTHER_SWITCHES = ("DISEASE_ADDRESS_REDIRECTS",)


def switches(env: dict) -> dict:
    """Only the on/off switches (names ending _ENABLED, and OTHER_SWITCHES)."""
    return {name: value for name, value in env.items() if name.endswith("_ENABLED") or name in OTHER_SWITCHES}


def all_names() -> set:
    """Every name either live service sets (switches and other values), and the ticket's three."""
    return set(website()) | set(mcp())
