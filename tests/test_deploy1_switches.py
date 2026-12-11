"""Ticket DEPLOY1. The deploy files list the switches that are already on live.

No network. These read deploy/service.yaml and deploy/mcp-service.yaml only.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAIN_YAML = ROOT / "deploy" / "service.yaml"
MCP_YAML = ROOT / "deploy" / "mcp-service.yaml"

# The website: the 2 it had plus the 12 DEPLOY1 adds (live on moonlight-00375-s6r, 11 Dec 2026).
WEBSITE_ON = {
    "SITEMAP_ENABLED": "on", "STRUCTURED_DATA_ENABLED": "on",
    "MEDICINE_PAGES_ENABLED": "on", "ONE_SEARCH_ENABLED": "on", "PROTEIN_PAGES_ENABLED": "on",
    "GUIDE_PAGE_ENABLED": "on", "HOME_V2_ENABLED": "on", "HOME_SKY_ENABLED": "on",
    "AGENTS_PAGE_ENABLED": "1", "TRIALS_PAGE_ENABLED": "1", "MCP_TRIALS_TOOL_ENABLED": "1",
    "CORRECTIONS_KEEP_TRIALS_ENABLED": "1", "TRIALS_SYNONYMS_ENABLED": "1", "MCP_TRIAL_DETAIL_ENABLED": "1",
    # Ticket DEPLOY3.
    "DESCRIPTION_CREDITS_ENABLED": "1", "NARROWER_HAND_LIST_ENABLED": "1", "TRIALS_FAMILY_FIX_ENABLED": "1",
}
# The MCP: the 4 it had plus the 4 DEPLOY1 adds, plus the 1 COUNT2 adds (live on moonlight-mcp-00014-m5p, 11 Dec 2026).
MCP_ON = {
    "DATA_JSON_ENABLED": "1", "MEDICINE_PAGES_ENABLED": "1", "ONE_SEARCH_ENABLED": "1",
    "PROTEIN_PAGES_ENABLED": "1", "MCP_TRIALS_TOOL_ENABLED": "1", "CORRECTIONS_KEEP_TRIALS_ENABLED": "1",
    "TRIALS_SYNONYMS_ENABLED": "1", "MCP_TRIAL_DETAIL_ENABLED": "1",
    # Ticket DEPLOY3.
    "DESCRIPTION_CREDITS_ENABLED": "1", "NARROWER_HAND_LIST_ENABLED": "1", "TRIALS_FAMILY_FIX_ENABLED": "1",
    "MCP_CLIENT_NAMES_ENABLED": "1",  # ticket COUNT2: the MCP service alone
    # Ticket DEPLOY4: turned on live on moonlight-mcp by Shreshth, 18:23 IST, 11 Dec 2026.
    "MCP_CLAIM_CHECK_ENABLED": "1", "MCP_SHAPE_VIEW_ENABLED": "1", "MCP_SHAPE_IMAGE_ENABLED": "1",
}
# Off live, and must stay out of both files.
OFF = ("SEARCH_JSON_ENABLED",)
# Ticket COUNT2: on in the MCP file only, never in the website's.
MCP_ONLY = ("MCP_CLIENT_NAMES_ENABLED",)


def env_of(path):
    """name -> quoted value, read from the file itself."""
    return dict(re.findall(r'- name: ([A-Z0-9_]+)\n\s+value: "([^"]*)"', path.read_text(encoding="utf-8")))


def test_website_has_its_17_switches_on():
    env = env_of(MAIN_YAML)
    assert len(WEBSITE_ON) == 17
    for name, value in WEBSITE_ON.items():
        assert env.get(name) == value, name


def test_mcp_has_its_15_switches_on():
    env = env_of(MCP_YAML)
    assert len(MCP_ON) == 15
    for name, value in MCP_ON.items():
        assert env.get(name) == value, name


def test_the_mcp_only_switch_is_not_in_the_website_file():
    text = MAIN_YAML.read_text(encoding="utf-8")
    for name in MCP_ONLY:
        assert name not in text, name


def test_the_two_off_switches_are_in_neither_file():
    for path in (MAIN_YAML, MCP_YAML):
        text = path.read_text(encoding="utf-8")
        for name in OFF:
            assert name not in text, (path.name, name)


def test_each_switch_is_listed_once():
    for path in (MAIN_YAML, MCP_YAML):
        names = re.findall(r"- name: ([A-Z0-9_]+)\n", path.read_text(encoding="utf-8"))
        assert len(names) == len(set(names)), path.name