"""Ticket MCP5-B2a. moonlight_get_trial, behind MCP_TRIAL_DETAIL_ENABLED (off by default).

One made-up trial in the small trials file from tests/trials1/trials1_helper.py, plus a pages file so the
linked diseases that have a Moonlight page can be named. The trial is not recruiting, so the list tool
would leave it out. No network.

The cases: the whole answer (exact JSON), an unknown NCT id (the existing no_match shape), tools/list
with the switch off matches main, and moonlight_find_trials names this tool as its sibling.
"""

import hashlib
import json
import pathlib
import re
import sys

import anyio
import pytest
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "trials1"))
import trials1_helper as helper  # noqa: E402  (tests/trials1/trials1_helper.py)

from moonlight import api, disease_page, mcp_server, trials  # noqa: E402

ON = "MCP_TRIAL_DETAIL_ENABLED"
TOOL = "moonlight_get_trial"
FIND = "moonlight_find_trials"
FIVE = ["moonlight_search", "moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein",
        "moonlight_list_corrections"]
# tools/list on main 3a32544405b101cc864f46c193e687cdb4f600a2, both trial switches unset, mcp 2.3.0.
# json.dumps(..., sort_keys=True, ensure_ascii=False) of each tool's model_dump(mode="json", by_alias=True).
MAIN_TOOLS_LIST = "0337c0955f7b5b576564d0b790a2bbf67eb1f053ab5cf2c728d383daddaf49c3"
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
JOIN = "The trial team decides who can join."
NUMBER = 111
NCT = helper.nct(NUMBER)  # NCT00000111
SENTINEL = "SENTINEL_SPONSOR_DO_NOT_RETURN"
SIBLING = "Its sibling tool is moonlight_get_trial."


def _row():
    """One study in the file's own shape, with modules the answer must not echo."""
    body = {"protocolSection": {
        "identificationModule": {"nctId": NCT, "briefTitle": "A fixture trial of siponimod"},
        "statusModule": {
            "overallStatus": "ACTIVE_NOT_RECRUITING",
            "startDateStruct": {"date": "2024-01-15", "type": "ACTUAL"},
            "completionDateStruct": {"date": "2026-11", "type": "ESTIMATED"},
        },
        "designModule": {"studyType": "INTERVENTIONAL", "phases": ["PHASE2", "PHASE3"]},
        "armsInterventionsModule": {"interventions": [
            {"name": "Siponimod", "type": "DRUG", "otherNames": ["BAF312"]},
            {"name": "Placebo", "type": "DRUG"}]},
        "eligibilityModule": {"eligibilityCriteria": SENTINEL},
    }, "sponsorModule": {"name": SENTINEL}, "resultsSection": {"outcome": SENTINEL}}
    # MS and breast cancer have pages; NOPAGE is linked in the file and has none.
    return (NUMBER, body, ["United States", "France"], [helper.MS, helper.NOPAGE, helper.BREAST], "2024-01-15")


# The whole answer. tokens is the server's own count of this JSON (UTF-8 bytes / 3, rounded up).
BODY = {
    "safety": SAFETY,
    "schema": "1",
    "nct_id": NCT,
    "title": "A fixture trial of siponimod",
    "overall_status": "ACTIVE_NOT_RECRUITING",
    "phases": ["PHASE2", "PHASE3"],
    "start_date": "2024-01-15",
    "completion_date": "2026-11",
    "countries": ["France", "United States"],
    "interventions": ["Siponimod", "Placebo"],
    "diseases": [
        {"name": "Multiple sclerosis", "id": helper.MS,
         "url": "https://moonlightclues.com/disease/multiple-sclerosis"},
        {"name": "Breast cancer", "id": helper.BREAST,
         "url": "https://moonlightclues.com/disease/breast-cancer"},
    ],
    "url": "https://clinicaltrials.gov/study/" + NCT,
    "checked_on": helper.CHECKED,
    "who_can_join": JOIN,
    "next_cursor": None,
    "tokens": 294,
    "token_method": "Estimated: the answer's UTF-8 bytes divided by 3, rounded up.",
}


@pytest.fixture
def site(tmp_path, monkeypatch):
    file, pages = tmp_path / "trials.sqlite", tmp_path / "pages.sqlite"
    helper.write_trials(file, [_row()])
    helper.write_pages(pages)
    monkeypatch.setattr(api, "_trials", trials.Trials.open(file))
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(pages))
    monkeypatch.delenv(ON, raising=False)
    monkeypatch.delenv("MCP_TRIALS_TOOL_ENABLED", raising=False)
    mcp_server.forget()
    yield
    mcp_server.forget()


def switch_on(monkeypatch):
    monkeypatch.setenv(ON, "1")
    return mcp_server.build()


def listed(server):
    async def go():
        async with Client(server) as client:
            return (await client.list_tools()).tools
    return anyio.run(go)


def call(server, nct_id, **more):
    async def go():
        async with Client(server) as client:
            result = await client.call_tool(TOOL, {"nct_id": nct_id, **more})
            return result.is_error, result.structured_content
    return anyio.run(go)


def dumps(tools):
    payload = [tool.model_dump(mode="json", by_alias=True) for tool in tools]
    return json.dumps(payload, sort_keys=True, ensure_ascii=False)


def sentences(text):
    return [part for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part]


# ---------------------------------------------------------------- the switch, and main's list
def test_off_by_default_tools_list_matches_main(site):
    assert not mcp_server.trial_detail_enabled()
    tools = listed(mcp_server.build())
    assert [tool.name for tool in tools] == FIVE
    assert TOOL not in dumps(tools)
    assert hashlib.sha256(dumps(tools).encode()).hexdigest() == MAIN_TOOLS_LIST


def test_the_new_tool_is_refused_while_the_switch_is_off(site):
    error, answer = call(mcp_server.build(), NCT)
    assert error  # unknown tool: nothing from the trials file is served
    assert answer is None or (isinstance(answer, dict) and "nct_id" not in answer)


@pytest.mark.parametrize("value", ["1", "true", "on", "yes"])
def test_on_values_list_the_tool_after_the_five(site, monkeypatch, value):
    monkeypatch.setenv(ON, value)
    names = [tool.name for tool in listed(mcp_server.build())]
    assert names == FIVE + [TOOL]


# ---------------------------------------------------------------- the whole answer
def test_one_fixture_trial_is_this_exact_json(site, monkeypatch):
    error, got = call(switch_on(monkeypatch), NCT)
    assert not error, got
    assert got == BODY
    assert json.dumps(got, ensure_ascii=False) == json.dumps(BODY, ensure_ascii=False)
    assert SENTINEL not in json.dumps(got)
    assert got["safety"] == SAFETY and got["who_can_join"] == JOIN
    assert got["tokens"] <= mcp_server.TOKEN_CAP


def test_lower_case_nct_is_the_same_trial(site, monkeypatch):
    error, got = call(switch_on(monkeypatch), NCT.lower())
    assert not error and got == BODY


def test_unknown_nct_is_the_existing_no_match_shape(site, monkeypatch):
    server = switch_on(monkeypatch)
    for typed in ("NCT99999999", "not-an-nct"):
        error, got = call(server, typed)
        assert not error, got
        expected = mcp_server._safe(mcp_server._error("no_match", kind="trial", typed=typed, tool=TOOL))
        assert got == expected
        assert got["error"] == "no_match" and list(got) == ["safety", "schema", "error", "message", "how_to_fix"]
        assert "moonlight_search" in got["how_to_fix"] and TOOL in got["how_to_fix"]


# ---------------------------------------------------------------- the description, the sibling, the schema
def test_the_description_is_the_draft_and_at_most_ninety_words(site, monkeypatch):
    tool = listed(switch_on(monkeypatch))[-1]
    said = mcp_server.WORDS["trial_detail"]
    assert tool.name == TOOL and tool.title == said["title"] and tool.description == said["description"]
    assert len(tool.description.split()) <= 90
    parts = sentences(tool.description)
    assert parts[0].startswith("Returns ") and "sponsor" in parts[0] and "eligibility" in parts[0]
    assert "results" in parts[0]
    assert parts[1].startswith("Use it when ")
    assert parts[2].startswith("Do not use it when ") and "use moonlight_find_trials instead" in parts[2]
    assert "Writes nothing" in parts[3] and "20,000 tokens" in parts[3] and "next_cursor" in parts[3]
    assert parts[4] == "For learning and research exploration, not medical advice."
    note = tool.annotations
    assert (note.read_only_hint, note.destructive_hint, note.idempotent_hint, note.open_world_hint) == (
        True, False, True, True)
    assert tool.output_schema["type"] == "object" and tool.output_schema["additionalProperties"] is True
    props = tool.input_schema["properties"]
    assert list(props) == ["nct_id", "cursor"] and tool.input_schema["required"] == ["nct_id"]
    assert props["nct_id"]["description"] == said["nct_id"]
    assert props["cursor"]["description"] == said["cursor"]


def test_find_trials_names_the_sibling_and_nothing_else_changes(site, monkeypatch):
    monkeypatch.setenv("MCP_TRIALS_TOOL_ENABLED", "1")
    tools = listed(mcp_server.build())
    find = next(tool for tool in tools if tool.name == FIND)
    said = mcp_server.OPTIONAL_TOOLS[FIND]
    assert SIBLING in said["more"] and SIBLING in find.description
    assert find.description == mcp_server.description(FIND)
    others = [part for part in said["more"] if part != SIBLING]
    without = find.description.replace(" " + SIBLING, "", 1)
    parts = list(said["lead"]) + [mcp_server.RESEARCH_ONLY, mcp_server.CITE] + others + [said["example"]]
    assert without == " ".join(parts)
    assert find.description.endswith(said["example"])
    for phrase in said["fields"]:
        assert phrase in find.description


def test_a_long_disease_list_stays_under_the_token_cap_and_reads_on(site, monkeypatch):
    big = [{"name": "N" * 80, "id": "MONDO_%07d" % i,
            "url": "https://moonlightclues.com/disease/" + "x" * 40} for i in range(400)]
    monkeypatch.setattr(mcp_server, "_moonlight_diseases", lambda ids: big)
    server = switch_on(monkeypatch)
    error, first = call(server, NCT)
    assert not error and first["tokens"] <= mcp_server.TOKEN_CAP
    assert first["next_cursor"] and len(first["diseases"]) < 400
    error, second = call(server, NCT, cursor=first["next_cursor"])
    assert not error and second["tokens"] <= mcp_server.TOKEN_CAP
    assert second["diseases"][0]["id"] != first["diseases"][0]["id"]


def test_with_the_switch_off_find_trials_list_still_matches_its_own_main_shape(site, monkeypatch):
    """The five tools stay byte for byte main's list. The sibling sentence is the one change to find_trials,
    and it is absent from the default list because that tool is off too."""
    off = dumps(listed(mcp_server.build()))
    assert hashlib.sha256(off.encode()).hexdigest() == MAIN_TOOLS_LIST
    monkeypatch.setenv("MCP_TRIALS_TOOL_ENABLED", "1")
    both_off_detail = listed(mcp_server.build())
    assert [tool.name for tool in both_off_detail] == FIVE + [FIND]
    assert SIBLING in both_off_detail[-1].description
    assert dumps(both_off_detail[:5]) == off
