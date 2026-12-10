"""Ticket MCP5-C. A status tool, and the empty resources capability is dropped.

moonlight_get_status takes no arguments and returns this build's Open Targets release, fingerprint,
trials-register read date, page counts, and which tools are switched off.

The SDK advertised resources while listing none. This ticket stops advertising them: Moonlight has no
resource templates (there is no get-a-trial-by-id tool to match a trial template), so claiming the
capability was a lie. The five original tools' answers stay as they were. New words are UNSIGNED.

The small 26.12 site of tests/med3/helper.py, as AG3's tests, plus tests/trials1's small trials file
for the register date. No network.
"""

import json
import pathlib
import re
import sqlite3
import subprocess
import sys

import anyio
import pytest
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "trials1"))
import trials1_helper as trials_helper  # noqa: E402

from moonlight import (api, disease_page, mcp_server, medicine_page,  # noqa: E402
                       protein_page, trials, version)

pytestmark = helper.MARKS

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATUS = "moonlight_get_status"
FIVE = ["moonlight_search", "moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein",
        "moonlight_list_corrections"]
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
FIELDS = ("release", "build", "register_read_on", "counts", "switched_off")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("mcp5c")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, cut_xz=helper.CUT_26_12, clue_links=links)
    medicines = folder / "medicines.sqlite"
    proteins = folder / "proteins.sqlite"
    MP2 = helper.load_script("build_medicines")
    PP1 = helper.load_script("build_proteins")
    MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
              facts=MP2.DEFAULT_FACTS, addresses=MP2.DEFAULT_ADDRESSES)
    PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    trials_file = folder / "trials.sqlite"
    trials_helper.write_trials(trials_file)
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins,
            "trials": trials_file, "folder": folder}


@pytest.fixture
def site(built, monkeypatch):
    import test_mcp_server_ag3 as ag3
    client = ag3._site(built, monkeypatch)
    monkeypatch.setattr(api, "_trials", trials.Trials.open(built["trials"]))
    mcp_server.refresh()
    yield client
    ag3.ot_copy.forget()
    mcp_server.forget()
    api.forget_answers()
    monkeypatch.undo()
    mcp_server.refresh()


def call(name, arguments=None, raw=False):
    """One in-process tool call; its structured result."""
    async def go():
        async with Client(mcp_server.server) as client:
            result = await client.call_tool(name, arguments or {})
            assert not result.is_error, (name, arguments, result.content)
            text = json.loads(result.content[0].text)
            assert text == result.structured_content
            return result.structured_content
    answer = anyio.run(go)
    if raw:
        return answer
    assert answer.get("schema") == mcp_server.SCHEMA == "1", answer
    return {key: value for key, value in answer.items() if key != "schema"}


def listed_tools(server=None):
    async def go():
        async with Client(server or mcp_server.server) as client:
            return (await client.list_tools()).tools, client.server_capabilities
    return anyio.run(go)


def sentences(text):
    return [part for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part]


def listed_page_counts(built):
    """The listed pages in the files themselves, counted here, not read back from the tool."""
    pages = sqlite3.connect(built["pages"])
    diseases = pages.execute("select count(*) from page where level = ? and slug is not null",
                             (disease_page.LISTED,)).fetchone()[0]
    pages.close()
    medicines = medicine_page.Medicines.open(built["medicines"])
    proteins = protein_page.Proteins.open(built["proteins"])
    return {"diseases": diseases, "medicines": len(medicines.listed()), "proteins": len(proteins.listed())}


# ---------------------------------------------------------------- the status tool
def test_status_is_listed_with_no_arguments(site):
    tools, _caps = listed_tools()
    by_name = {tool.name: tool for tool in tools}
    assert STATUS in by_name
    assert [tool.name for tool in tools][:5] == FIVE
    tool = by_name[STATUS]
    assert tool.title
    schema = tool.input_schema
    assert schema.get("type") == "object"
    assert schema.get("properties", {}) == {}
    assert schema.get("required", []) in ([], None)
    note = tool.annotations
    assert (note.read_only_hint, note.destructive_hint) == (True, False)


def test_status_returns_the_listed_fields_with_no_arguments(site, built):
    answer = call(STATUS, {})
    assert answer["safety"] == SAFETY
    for field in FIELDS:
        assert field in answer, field
    assert answer["release"] == mcp_server.release()
    assert "Open Targets" in answer["release"]
    assert answer["build"] == version.FINGERPRINT == helper.FIXED_FINGERPRINT
    assert answer["register_read_on"] == trials_helper.CHECKED
    assert answer["counts"] == listed_page_counts(built)
    assert set(answer["counts"]) == {"diseases", "medicines", "proteins"}
    assert all(isinstance(n, int) and n >= 0 for n in answer["counts"].values())
    assert answer["counts"]["diseases"] >= 1
    assert isinstance(answer["switched_off"], list)
    assert all(isinstance(name, str) and name.startswith("moonlight_") for name in answer["switched_off"])
    assert STATUS not in answer["switched_off"]
    assert "moonlight_find_trials" in answer["switched_off"]  # its switch is off by default
    assert "moonlight_search" not in answer["switched_off"]
    assert "moonlight_get_disease" not in answer["switched_off"]
    assert "moonlight_get_medicine" not in answer["switched_off"]
    assert "moonlight_get_protein" not in answer["switched_off"]
    said = json.loads(mcp_server.WORDS_FILE.read_text(encoding="utf-8"))["status_tool"]
    text = mcp_server.description(STATUS)
    for phrase, path in said["fields"].items():
        assert phrase in text, phrase
        value = answer
        for part in path.split("."):
            assert part in value, path
            value = value[part]


def test_status_takes_no_arguments_key_either(site):
    raw = call(STATUS, None, raw=True)
    assert raw["schema"] == "1" and raw["safety"] == SAFETY
    assert raw["build"] == helper.FIXED_FINGERPRINT


def test_switched_off_names_the_tools_that_refuse(built, monkeypatch):
    import test_mcp_server_ag3 as ag3
    try:
        ag3._site(built, monkeypatch, data_on=False, search_on=False)
        monkeypatch.setattr(api, "_trials", trials.Trials.open(built["trials"]))
        mcp_server.refresh()
        answer = call(STATUS, {})
        off = answer["switched_off"]
        assert "moonlight_search" in off
        assert "moonlight_get_disease" in off
        assert "moonlight_get_medicine" in off
        assert "moonlight_get_protein" in off
        assert "moonlight_find_trials" in off
        assert "moonlight_list_corrections" not in off
        assert STATUS not in off
    finally:
        ag3.ot_copy.forget()
        mcp_server.forget()
        api.forget_answers()
        mcp_server.refresh()


def test_status_description_does_not_mention_next_cursor_and_states_no_arguments(site):
    text = mcp_server.description(STATUS)
    assert "next_cursor" not in text
    assert "It takes no arguments." in text


def test_status_description_shape_word_count_and_unsigned(site):
    tools, _caps = listed_tools()
    tool = next(t for t in tools if t.name == STATUS)
    text = tool.description
    assert text == mcp_server.description(STATUS)
    words = text.split()
    assert len(words) <= 90, (len(words), text)
    parts = sentences(text)
    assert parts[0].startswith("Returns ")
    assert parts[1].startswith("Use it when ")
    assert parts[2].startswith("Do not use it when ")
    assert "use moonlight_search instead" in parts[2]
    assert any("writes nothing" in s for s in parts)
    assert any("It takes no arguments." in s for s in parts)
    assert any("not medical advice" in s for s in parts)
    words_file = json.loads(mcp_server.WORDS_FILE.read_text(encoding="utf-8"))
    assert words_file["signed"] is False
    assert "UNSIGNED" in words_file["_about"]
    said = words_file["status_tool"]
    assert said["name"] == STATUS
    assert " ".join(said["description"]) == text
    assert STATUS not in [t["name"] for t in words_file["tools"]]  # the five stay the five


# ---------------------------------------------------------------- resources
def test_resources_are_not_advertised(site):
    _tools, caps = listed_tools()
    dumped = caps.model_dump(mode="json", exclude_none=True)
    assert "resources" not in dumped
    assert caps.resources is None
    low = mcp_server.server._lowlevel_server
    for method in ("resources/list", "resources/templates/list", "resources/read"):
        assert method not in low._request_handlers, method


def test_resources_list_is_not_a_method(site):
    async def go():
        async with Client(mcp_server.server) as client:
            try:
                result = await client.list_resources()
            except Exception as err:
                return ("error", str(err))
            return ("ok", result)
    kind, detail = anyio.run(go)
    assert kind == "error", detail


# ---------------------------------------------------------------- the five stay as they were
def test_existing_tool_answers_stay_the_same_as_the_json_routes(site, built):
    import test_mcp_server_ag3 as ag3
    slug = ag3.rows_of(built, "pages", "select slug from page where slug is not null order by slug")[0][0]
    medicine = ag3.rows_of(built, "medicines", "select slug from medicine where page = 'full' order by slug")[0][0]
    protein = ag3.rows_of(built, "proteins", "select slug from protein order by slug")[0][0]
    disease = call("moonlight_get_disease", {"name_or_id": slug, "limit": ag3.ROUTE_ROWS})
    status, want = ag3.route(site, f"/disease/{slug}.json")
    assert status == 200 and disease == want
    got_med = call("moonlight_get_medicine", {"name": medicine, "limit": ag3.ROUTE_ROWS})
    status, want_med = ag3.route(site, f"/medicine/{medicine}.json")
    assert status == 200 and got_med == want_med
    got_prot = call("moonlight_get_protein", {"symbol": protein, "limit": ag3.ROUTE_ROWS})
    status, want_prot = ag3.route(site, f"/protein/{protein}.json?detail=full")
    assert status == 200 and got_prot == want_prot
    search = call("moonlight_search", {"q": "arthritis"})
    assert search["safety"] == SAFETY and "results" in search
    corrections = call("moonlight_list_corrections", {})
    assert corrections["safety"] == SAFETY and "rows" in corrections


def test_the_five_tools_are_not_renamed():
    assert list(mcp_server.TOOL_NAMES) == FIVE
    assert STATUS not in mcp_server.TOOL_NAMES
    assert mcp_server.STATUS_TOOL == STATUS


def test_homepage_diff_against_main_is_empty():
    base = "origin/main"
    diff = subprocess.run(["git", "diff", base, "--", "web/index.html"], cwd=ROOT,
                          capture_output=True, text=True, check=True)
    assert diff.stdout == ""
    for rel in ("moonlight/site_chrome.py", "moonlight/home_page.py"):
        extra = subprocess.run(["git", "diff", base, "--", rel], cwd=ROOT,
                               capture_output=True, text=True, check=True)
        assert extra.stdout == "", rel
