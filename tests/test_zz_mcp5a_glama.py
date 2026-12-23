"""Ticket MCP5-A. Glama scores each tool description. The six descriptions are short, UNSIGNED,
and each names a sibling tool. Titles are plain and longer than the tool name. Tool answers stay
the bytes the answer functions return: the output schema describes fields and does not reshape them.

No network. tools/list is read in-process.
"""

import hashlib
import inspect
import re

import anyio
from mcp import Client

from moonlight import data_json, mcp_server

SAFETY = "For research and learning, not medical advice."
CLUES_IN_DESC = (
    "New clues are unranked research leads, never treatments; "
    "a trial is not a sign a medicine works."
)
SIX = ("moonlight_search", "moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein",
       "moonlight_list_corrections", "moonlight_find_trials")
GETS = ("moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein")
# Source of the functions that build answers, hashed so a quiet edit cannot change a tool answer.
# DEF1: disease_answer calls description_credits.attach. With the switch off, attach returns the
# same dict, so the answer matches main apart from the build fingerprint.
ANSWER_SOURCES = {
    "search_answer": "b680299e612fea4a2a5a71541355a5a962073c6f4e06530460c770514b66ac17",
    "_search_row": "26162160fc35f84c32c358d3c69bb0fc2460f1ab454a776a784729eef14bf43c",
    "_search_section": "f993aaaa1ca775dc19434b7a9866cf7739050a7ce8c152df39ea5b0df8304022",
    "corrections_answer": "9cf0de26ad3a3801696f026b5afb02428d2a1f63cc5d9caccba17acbc0f06523",  # SRC2: three regulators
    "trials_answer": "ffac5647a3d25838de5dac3d59cd981f4aac6fd0cfb8a6fbb3564f5d2159ad4d",
    "_safe": "56d5df637dcf8d513a4c622b5041722b4a2cd833cdd24aa1d8f8a96d44cc8574",
    "_sized": "b27af77049f28eb12ddbacc33c19f6aa50f4b56960caaf6d6d9356568179e313",  # MCPFIT1: counted on the received text
    "_error": "ce989692bd5c12c1a29c41afedfaffb1fd2d11a4cfd7efaa9358da807c99bc3d",
    "_page_answer": "8223b33d0d909ec85d2798968fa2bbfc2a80433cfeace9cacbeb743b017254aa",  # MCP2: no section is the Approved tab, and a disease carries the box count; MCPFIT1: counted on the received text
    "_body": "2ece2f81e48508ccee2d560352af4ad88ab25b214c31d6da364764b5d6d3605d",  # MCP2: **more, the disease route's box_count; MCPFIT1: counted on the received text
    "disease_answer": "a9430777d97fdd96aeb5c266e493d2868df1aa42fef9ef86bdc9473cf516d87f",
    "medicine_answer": "7d1043fc32966dda27a0fefd47bb80c983e7e0e8253b4b78ac526261afe33a5b",
    "protein_answer": "4e47aa86a78b017db405e7783c8af946971edb3c202c318d9d5051550a5ac841",  # SCI1f: section science while the switch is on
    "_trial_disease": "af470d152a8937faf7dfe215075a8508f5226c29d033ef44edab58fc2aeae322",
    "_page_number": "ce9b5098f6ce5ed0132300e0122d3897211d3081759c8d533e7d99ecfb3421d9",
    "_rows": "eec55d5431605e6222db001e7075583f68303ebe67ecb40b1c85ec025735ce0c",
    "_bad_limit": "3319d405e80a4f397c1440e33e5949b3fdaff67e8796f6815b038db20132c91e",
}


def sentences(text):
    return [part for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part]


def listed(server=None):
    async def go():
        async with Client(server or mcp_server.server) as client:
            return (await client.list_tools()).tools
    return anyio.run(go)


def test_each_description_is_at_most_100_words_and_names_a_sibling():
    for name in SIX:
        said = mcp_server.description(name)
        parts = sentences(said)
        assert len(said.split()) <= 100, (name, len(said.split()))
        assert parts[0].startswith("Returns "), name
        assert parts[1].startswith("Use it when "), name
        do_not = parts[2]
        if name == "moonlight_find_trials":
            do_not = parts[2] + " " + parts[3]
            assert do_not == (
                "Do not use it for medicines being tested for a disease; use moonlight_get_disease. "
                "If the disease name is not known, use moonlight_search first."), name
        else:
            assert do_not.startswith("Do not use it when "), name
        assert "use moonlight_" in do_not, name
        named = re.findall(r"moonlight_[a-z_]+", do_not)
        assert named and all(other in SIX and other != name for other in named), (name, named)
        token_line = parts[-3] if name in GETS else parts[-2]
        assert token_line and "20,000" in token_line, name
        assert said.count("20,000") == 1, name
        assert "changes nothing" in token_line, name
        if name in GETS:
            assert parts[-2] == CLUES_IN_DESC, name
        assert parts[-1] == SAFETY, name
        assert any(part.startswith("Example: " + name) for part in parts), name
    for name in GETS:
        assert "use moonlight_search first" in mcp_server.description(name), name
    assert "no next_cursor" in mcp_server.description("moonlight_search")
    assert "follow next_cursor" in mcp_server.description("moonlight_get_disease")
    assert "follow next_cursor" in mcp_server.description("moonlight_list_corrections")
    assert "page_after" in mcp_server.description("moonlight_find_trials")


def test_get_descriptions_hold_the_clues_safety_sentence_word_for_word():
    for name in GETS:
        assert CLUES_IN_DESC in mcp_server.description(name), name


def test_q_may_be_several_words_and_the_words_are_unsigned():
    assert 'several words' in mcp_server.description("moonlight_search")
    assert mcp_server.WORDS["signed"] is False
    assert "MCP5-A" in mcp_server.WORDS["_about"] and "UNSIGNED" in mcp_server.WORDS["_about"]


def test_titles_are_plain_longer_than_the_name_and_tools_list_serves_them(monkeypatch):
    tools = {tool.name: tool for tool in listed()}
    assert list(tools) == list(SIX[:5]) + ["moonlight_get_status"]
    for name, tool in tools.items():
        title = tool.title
        if name == "moonlight_get_status":
            assert title == mcp_server.WORDS["status_tool"]["title"]
            continue
        assert title == mcp_server.TOOLS[name]["title"]
        assert 2 <= len(title.split()) <= 6, (name, title)
        assert title != name and len(title) > len(name), (name, title)
    # The sixth tool is registered only while its switch is on. build() reads the switch.
    monkeypatch.setenv(mcp_server.TRIALS_TOOL_SETTING, "1")
    made = mcp_server.build()
    six = {tool.name: tool.title for tool in listed(made)}
    assert six["moonlight_find_trials"] == mcp_server.OPTIONAL_TOOLS["moonlight_find_trials"]["title"]
    assert six["moonlight_find_trials"] == "Recruiting trials for one disease"
    assert len(six["moonlight_find_trials"]) > len("moonlight_find_trials")
    assert list(six) == list(SIX[:5]) + ["moonlight_get_status", SIX[5]]


def test_the_result_safety_line_is_unchanged():
    assert data_json.SAFETY_LINE == mcp_server.SAFETY_LINE == (
        "For learning and research exploration, not medical advice. "
        "Never start, stop or change any medicine without a doctor.")


def test_answer_builders_are_the_main_sources():
    for name, digest in ANSWER_SOURCES.items():
        src = inspect.getsource(getattr(mcp_server, name))
        assert hashlib.sha256(src.encode()).hexdigest() == digest, name


def test_the_output_schema_does_not_reshape_an_answer():
    """A published field description must not change the dict the tool returns."""
    sample = {"safety": mcp_server.SAFETY_LINE, "schema": "1", "z": None, "n": 1,
              "rows": [{"a": True}], "flag": False, "extra": "kept"}
    for name in SIX[:5]:
        info = mcp_server.server._tool_manager.get_tool(name)
        schema = info.output_schema
        assert schema["additionalProperties"] is True and schema["type"] == "object", name
        assert schema["properties"] and all(item.get("description") for item in schema["properties"].values())
        got = info.fn_metadata.convert_result(dict(sample))
        assert got.structured_content == sample, name
