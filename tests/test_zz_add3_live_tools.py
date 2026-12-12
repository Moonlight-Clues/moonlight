"""Ticket ADD3. The Add page lists every tool the MCP lists for the current switches.

One shared source with mcp_server.py; no hand count. The heading is "The N tools" from that
list's length. SHAPE and CHECK1 example prompts are UNSIGNED and only shown while their
switches are on. Saved files only; nothing here touches the network.

EXAMPLE:
- tools/list and the Add page name the same tools, in the same order, for every combination of
  MCP_TRIALS_TOOL_ENABLED, MCP_TRIAL_DETAIL_ENABLED, MCP_SHAPE_VIEW_ENABLED,
  MCP_SHAPE_IMAGE_ENABLED and MCP_CLAIM_CHECK_ENABLED.
- With today's live switches (trials and trial-detail on, SHAPE and CHECK off) the page heading
  is "The eight tools" and the eight lines are the live MCP's. The rest of the page (prompts,
  setup, sources) does not change when those two trial switches flip.
- "Show me the shape of the PDE5A protein." only while MCP_SHAPE_VIEW_ENABLED or
  MCP_SHAPE_IMAGE_ENABLED is on.
- "Is atomoxetine approved for Alzheimer disease? Check it with Moonlight." only while
  MCP_CLAIM_CHECK_ENABLED is on.
- New tools' Add-page sentences are mcp_words.json titles when the file has no "line".
"""

import html as html_
import itertools
import json
import pathlib
import re
import sys

import anyio
import pytest
from fastapi.testclient import TestClient
from mcp import Client

from moonlight import add_page, api, mcp_server

ROOT = pathlib.Path(__file__).resolve().parents[1]
TRIALS = mcp_server.TRIALS_TOOL_SETTING
DETAIL = mcp_server.DETAIL_SETTING
SHAPE_VIEW = "MCP_SHAPE_VIEW_ENABLED"
SHAPE_IMAGE = "MCP_SHAPE_IMAGE_ENABLED"
CLAIM = "MCP_CLAIM_CHECK_ENABLED"
SWITCHES = (TRIALS, DETAIL, SHAPE_VIEW, SHAPE_IMAGE, CLAIM)
SHAPE_PROMPT = "Show me the shape of the PDE5A protein."
CLAIM_PROMPT = "Is atomoxetine approved for Alzheimer disease? Check it with Moonlight."
TODAY_EIGHT = (
    "moonlight_search",
    "moonlight_get_disease",
    "moonlight_get_medicine",
    "moonlight_get_protein",
    "moonlight_list_corrections",
    "moonlight_get_status",
    "moonlight_find_trials",
    "moonlight_get_trial",
)
CORE_SIX = TODAY_EIGHT[:6]
HEADINGS = {
    5: "The five tools",
    6: "The six tools",
    7: "The seven tools",
    8: "The eight tools",
    9: "The nine tools",
    10: "The ten tools",
    11: "The eleven tools",
    12: "The twelve tools",
}
TOOLS_SECTION = re.compile(
    r'<section class="add-block"><h2>The \w+ tools</h2>\n<ul class="add-tools">.*?</ul></section>\n',
    re.S,
)


def _set_switches(monkeypatch, on):
    for name in SWITCHES:
        monkeypatch.delenv(name, raising=False)
    for name in on:
        monkeypatch.setenv(name, "1")


def _mcp_names(monkeypatch, on):
    _set_switches(monkeypatch, on)
    server = mcp_server.build()

    async def go():
        async with Client(server) as client:
            return tuple(tool.name for tool in (await client.list_tools()).tools)

    return anyio.run(go)


def _page_names():
    return tuple(name for name, _line in add_page.tools())


def _plain(text):
    text = re.sub(r"<wbr\s*/?>", "", text, flags=re.I)
    return re.sub(r"\s+", " ", html_.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def _main(page):
    return page[page.index("<main"):page.index("</main>")]


def _rest(page):
    return TOOLS_SECTION.sub("TOOLS\n", page)


def _add(fingerprint="abcdef012345"):
    return add_page.render(fingerprint=fingerprint)


# ---------------------------------------------------------------- shared source, every switch combination
@pytest.mark.parametrize("on", list(itertools.chain.from_iterable(
    itertools.combinations(SWITCHES, n) for n in range(len(SWITCHES) + 1))))
def test_the_add_page_lists_the_same_tools_the_mcp_lists(monkeypatch, on):
    names = _mcp_names(monkeypatch, on)
    assert mcp_server.listed_tool_names() == names
    assert _page_names() == add_page.SERVED_TOOLS  # ADD4: /add follows mcp_service_tools.json, not the switches
    page = _add()
    heading = HEADINGS[len(add_page.SERVED_TOOLS)]
    assert f"<h2>{heading}</h2>" in page
    assert "The five tools" not in page or heading == "The five tools"
    words = _plain(_main(page))
    for name, line in add_page.tools():
        assert f"{name}. {line}" in words


def test_listed_tool_names_is_the_one_source_with_no_hand_count():
    source = (ROOT / "moonlight" / "mcp_server.py").read_text(encoding="utf-8")
    assert "def listed_tool_names(" in source
    add_source = (ROOT / "moonlight" / "add_page.py").read_text(encoding="utf-8")
    assert "listed_tool_names" in add_source
    assert "len(listed) > len(TOOLS)" not in add_source


# ---------------------------------------------------------------- today's eight, SHAPE and CHECK off
def test_today_s_switches_show_the_eight_live_tools(monkeypatch):
    _set_switches(monkeypatch, (TRIALS, DETAIL))
    assert mcp_server.listed_tool_names() == TODAY_EIGHT
    assert _page_names() == add_page.SERVED_TOOLS  # ADD4: the MCP service's ten, whatever this site's switches say
    page = _add()
    assert "<h2>The ten tools</h2>" in page
    assert "The five tools" not in page and "The six tools" not in page
    words = _plain(_main(page))
    assert mcp_server.tool_line("moonlight_get_status") in words
    assert mcp_server.tool_line("moonlight_get_trial") == "Find the clinical trial with the NCT number."
    assert "Find the clinical trial with the NCT number." in words
    assert SHAPE_PROMPT not in page
    assert CLAIM_PROMPT not in page
    assert page.count("<h2>Example prompts</h2>") == 1
    assert [p for p in add_page.shown_prompts()] == list(add_page.PROMPTS)
    assert len(add_page.PROMPTS) == 6


def test_with_shape_and_check_off_only_the_heading_and_list_change(monkeypatch):
    """Re-pin (ADD4): flipping this site's trial switches changes nothing on /add; it follows mcp_service_tools.json."""
    _set_switches(monkeypatch, ())
    six = _add()
    _set_switches(monkeypatch, (TRIALS,))
    seven = _add()
    _set_switches(monkeypatch, (TRIALS, DETAIL))
    eight = _add()
    assert six == seven == eight
    for page in (six, seven, eight):
        assert "<h2>The ten tools</h2>" in page
        for name in add_page.SERVED_TOOLS:
            assert f"<li><b>{name}.</b> " in page
    assert _page_names() == add_page.SERVED_TOOLS


def test_new_tool_lines_come_from_the_file_title_when_there_is_no_line():
    words = json.loads((ROOT / "moonlight" / "mcp_words.json").read_text(encoding="utf-8"))
    assert words["trial_detail"]["title"] == "Get one clinical trial"
    assert words["trial_detail"]["line"] == "Find the clinical trial with the NCT number."
    assert mcp_server.tool_line("moonlight_get_trial") == words["trial_detail"]["line"]
    assert mcp_server.tool_line("moonlight_get_status") == words["status_tool"]["line"]
    assert mcp_server.tool_line("moonlight_search") == words["tools"][0]["line"]


def test_a_tool_with_no_line_falls_back_to_its_title_plus_a_full_stop(monkeypatch):
    """Every live tool now has a line; a made-up record still gets the title plus a full stop."""
    monkeypatch.setattr(
        mcp_server, "tool_record",
        lambda name: {"name": name, "title": "A made-up tool title"})
    assert mcp_server.tool_line("made_up_tool") == "A made-up tool title."


def test_every_add_page_tool_line_ends_with_a_full_stop(monkeypatch):
    """MAIN 12 review of ADD3: a title with no end punctuation gets a full stop on the Add page."""
    for on in itertools.chain.from_iterable(
            itertools.combinations(SWITCHES, n) for n in range(len(SWITCHES) + 1)):
        _set_switches(monkeypatch, on)
        for name, line in add_page.tools():
            assert line.endswith("."), (name, line)


# ---------------------------------------------------------------- example prompts, UNSIGNED
def test_the_shape_prompt_is_only_on_while_a_shape_switch_is_on(monkeypatch):
    _set_switches(monkeypatch, (TRIALS, DETAIL))
    assert SHAPE_PROMPT not in _add()
    monkeypatch.setenv(SHAPE_VIEW, "1")
    view = _add()
    assert SHAPE_PROMPT in view
    assert CLAIM_PROMPT not in view
    monkeypatch.delenv(SHAPE_VIEW)
    monkeypatch.setenv(SHAPE_IMAGE, "1")
    image = _add()
    assert SHAPE_PROMPT in image
    monkeypatch.setenv(SHAPE_VIEW, "1")
    both = _add()
    assert _plain(_main(both)).count(SHAPE_PROMPT) == 1


def test_the_claim_prompt_is_only_on_while_the_check_switch_is_on(monkeypatch):
    _set_switches(monkeypatch, (TRIALS, DETAIL))
    assert CLAIM_PROMPT not in _add()
    monkeypatch.setenv(CLAIM, "1")
    page = _add()
    assert CLAIM_PROMPT in page
    assert SHAPE_PROMPT not in page


def test_the_new_prompts_and_headings_are_unsigned():
    source = (ROOT / "moonlight" / "add_page.py").read_text(encoding="utf-8")
    for line in (SHAPE_PROMPT, CLAIM_PROMPT, HEADINGS[7], HEADINGS[8]):
        hits = [row for row in source.splitlines() if line in row]
        assert hits and all("UNSIGNED" in row for row in hits), line
    assert add_page.SHAPE_PROMPT == SHAPE_PROMPT
    assert add_page.CLAIM_PROMPT == CLAIM_PROMPT


def test_the_add_page_and_mcp_server_read_the_same_shape_and_check_switch_names():
    assert add_page.SHAPE_VIEW_SETTING == mcp_server.SHAPE_VIEW_SETTING == SHAPE_VIEW
    assert add_page.SHAPE_IMAGE_SETTING == mcp_server.SHAPE_IMAGE_SETTING == SHAPE_IMAGE
    assert add_page.CLAIM_CHECK_SETTING == mcp_server.CLAIM_CHECK_SETTING == CLAIM


def test_copy_events_grow_only_when_the_extra_prompts_are_on(monkeypatch):
    _set_switches(monkeypatch, (TRIALS, DETAIL))
    off = _add()
    names = re.findall(r'data-umami-event="([^"]+)"', off)
    assert names == ["copy-address"] + [f"copy-prompt-{n}" for n in range(1, 7)]
    monkeypatch.setenv(SHAPE_VIEW, "1")
    monkeypatch.setenv(CLAIM, "1")
    on = _add()
    names = re.findall(r'data-umami-event="([^"]+)"', on)
    assert names == ["copy-address"] + [f"copy-prompt-{n}" for n in range(1, 9)]
    assert SHAPE_PROMPT in on and CLAIM_PROMPT in on


# ---------------------------------------------------------------- homepage, header, footer
def test_homepage_header_and_footer_do_not_change(monkeypatch):
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import chrome  # noqa: E402

    client = TestClient(api.app, follow_redirects=False)
    _set_switches(monkeypatch, ())
    before = client.get("/").text
    _set_switches(monkeypatch, SWITCHES)
    after = client.get("/").text
    assert after == before
    assert chrome.header_of(after) == chrome.header_of(before)
    assert chrome.footer_of(after) == chrome.footer_of(before)


# ---------------------------------------------------------------- CHECK1: the claim tool joins the list
def test_the_claim_tool_is_listed_only_while_its_switch_is_on(monkeypatch):
    _set_switches(monkeypatch, (TRIALS, DETAIL))
    assert "moonlight_check_claim" not in mcp_server.listed_tool_names()
    assert "moonlight_check_claim" in _page_names()  # ADD4: /add lists what the MCP service serves
    names = _mcp_names(monkeypatch, (TRIALS, DETAIL, CLAIM))
    assert names == TODAY_EIGHT + ("moonlight_check_claim",)
    assert mcp_server.listed_tool_names() == names
    assert _page_names() == add_page.SERVED_TOOLS
    page = _add()
    assert "<h2>The ten tools</h2>" in page
    assert "moonlight_check_claim. Check a medicine and disease pair." in _plain(_main(page))
