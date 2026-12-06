"""Ticket AG3. The MCP server: five tools, each the same answer as its .json route.

An in-process MCP client (mcp's own Client, handed the server object: no socket, no HTTP) calls every
tool and compares each result with the answer the app's .json route gives for the same page. No
network: the small site MED3's, PP-2's and DATA1's tests build (tests/med3/helper.py), with Open
Targets, Gemini and every outside request refused.

TODO(AG2): search is compared with the /search page's rows until /search.json lands; then compare
           with that route.
TODO(AG1): corrections is compared with the /corrections page's rows until its .json lands; then
           compare with that route.
"""

import html
import json
import os
import pathlib
import re
import sqlite3
import sys

import anyio
import pytest
import requests
from fastapi.testclient import TestClient
from mcp import Client, StdioServerParameters

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import (api, corrections_page, data_json, disease_page, explain, fetch, mcp_counts,  # noqa: E402
                       mcp_server,
                       medicine_page, one_search, ot_copy, protein_page, protein_shape, trials, version)

pytestmark = helper.MARKS

MP2 = helper.load_script("build_medicines")
PP1 = helper.load_script("build_proteins")
P4 = helper.load_script("build_pages")
TODAY = "2026-12-05"
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
TOOLS = {"search": "q", "disease": "name_or_id", "medicine": "name", "protein": "symbol", "corrections": None}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("ag3")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, clue_links=links)
    medicines = folder / "medicines.sqlite"
    MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
              facts=MP2.DEFAULT_FACTS, addresses=MP2.DEFAULT_ADDRESSES)
    proteins = folder / "proteins.sqlite"
    PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "folder": folder}


def refuse(*args, **kwargs):
    raise AssertionError("the MCP server asked an outside host")


def _site(built, monkeypatch, data_on=True, search_on=True):
    monkeypatch.setenv(ot_copy.FILE_ENV, str(built["cut"]))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", P4.refuse_http)
    monkeypatch.setattr(fetch, "_post_json", P4.refuse_http)
    monkeypatch.setattr(explain, "_gemini_request", refuse)
    monkeypatch.setattr(requests.Session, "request", refuse)  # no outside call of any kind
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(built["pages"]))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(api, "_today", lambda: TODAY)
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    medicines = medicine_page.Medicines.open(built["medicines"])
    proteins = protein_page.Proteins.open(built["proteins"])
    monkeypatch.setattr(api, "_medicines", medicines)
    monkeypatch.setattr(api, "_medicine_index", medicine_page.index_of(medicines))
    monkeypatch.setattr(api, "_proteins", proteins)
    monkeypatch.setattr(api, "_protein_medicines", medicines)
    monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(built["folder"] / "no_shape_ids.json"))
    for setting, wanted in ((data_json.SETTING, data_on), (api.MEDICINE_PAGES_SETTING, True),
                            (protein_shape.SETTING, True), (api.ONE_SEARCH_SETTING, search_on)):
        if wanted:
            monkeypatch.setenv(setting, "1")
        else:
            monkeypatch.delenv(setting, raising=False)
    known = api._addresses()
    names = one_search.Names.build(api._pages, ot_copy.current(), medicines,
                                   known[1] if known is not None else (), proteins=proteins)
    monkeypatch.setattr(api, "_one_search", names if search_on else None)
    mcp_server.forget()
    api.forget_visitors()
    return TestClient(api.app, follow_redirects=False)


@pytest.fixture
def site(built, monkeypatch):
    yield _site(built, monkeypatch)
    ot_copy.forget()
    mcp_server.forget()
    api.forget_answers()


@pytest.fixture
def site_off(built, monkeypatch):
    yield _site(built, monkeypatch, data_on=False, search_on=False)
    ot_copy.forget()
    mcp_server.forget()
    api.forget_answers()


# ------------------------------------------------------------------ the client

def call(calls):
    """Run (tool, arguments) calls through one in-process MCP client; their structured results, in order."""
    async def go():
        out = []
        async with Client(mcp_server.server) as client:
            for name, arguments in calls:
                result = await client.call_tool(name, arguments)
                assert not result.is_error, (name, arguments, result.content)
                text = json.loads(result.content[0].text)
                assert text == result.structured_content  # the text and the structure say the same
                out.append(unversioned(result.structured_content))
        return out
    return anyio.run(go)


def unversioned(answer):
    """The answer without its schema field, which every MCP answer carries and the .json routes do not (yet)."""
    assert answer.get("schema") == mcp_server.SCHEMA == "1", answer
    return {key: value for key, value in answer.items() if key != "schema"}


def one(name, value=None):
    argument = TOOLS[name]
    return call([(name, {argument: value} if argument else {})])[0]


def tools_listed():
    async def go():
        async with Client(mcp_server.server) as client:
            return (await client.list_tools()).tools
    return anyio.run(go)


def route(site, path):
    """The .json route's own answer, and its status."""
    answer = site.get(path)
    assert answer.headers["content-type"].startswith("application/json"), path
    return answer.status_code, answer.json()


def rows_of(built, file, sql):
    lite = sqlite3.connect(built[file])
    found = lite.execute(sql).fetchall()
    lite.close()
    return found


# ------------------------------------------------------------------ the tools and their words

def test_five_tools_each_read_only_with_one_argument():
    tools = {tool.name: tool for tool in tools_listed()}
    assert set(tools) == set(TOOLS)
    for name, argument in TOOLS.items():
        properties = tools[name].input_schema.get("properties", {})
        assert list(properties) == ([argument] if argument else []), name
        note = tools[name].annotations
        assert note.read_only_hint is True and note.destructive_hint is False and note.open_world_hint is False


def test_every_description_says_what_it_returns_not_advice_and_cite_the_sources():
    for tool in tools_listed():
        words = tool.description
        assert "Returns" in words, tool.name
        assert "For research and learning, not medical advice" in words, tool.name
        assert "Cite the source links" in words, tool.name


def sentences(text):
    return [part for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part]


def test_every_description_leads_with_what_it_returns_and_when_to_use_it():
    for tool in tools_listed():
        said = sentences(tool.description)
        assert said[0].startswith("Returns "), tool.name
        assert said[1].startswith("Use it when "), tool.name
        rest = " ".join(said[2:])
        assert rest.startswith(mcp_server.RESEARCH_ONLY + " " + mcp_server.CITE), tool.name


def test_the_server_instructions_say_the_same_in_three_sentences():
    async def go():
        async with Client(mcp_server.server) as client:
            return client.instructions
    said = anyio.run(go)
    assert said == mcp_server.INSTRUCTIONS
    assert len(sentences(said)) == 3
    assert "not medical advice" in said and "Cite the source links" in said
    assert "unranked research leads" in said
    assert "UNSIGNED" in pathlib.Path(mcp_server.__file__).read_text().split("INSTRUCTIONS =")[0].rsplit("\n\n", 1)[-1]


def test_every_answer_is_versioned_with_schema_1(site, built):
    slug = rows_of(built, "pages", "select slug from page where slug is not null limit 1")[0][0]
    async def go():
        async with Client(mcp_server.server) as client:
            out = []
            for name, arguments in (("search", {"q": "arthritis"}), ("disease", {"name_or_id": slug}),
                                    ("disease", {"name_or_id": "zzqx"}), ("medicine", {"name": "zzqx"}),
                                    ("protein", {"symbol": "zzqx"}), ("corrections", {})):
                out.append((await client.call_tool(name, arguments)).structured_content)
            return out
    for answer in anyio.run(go):
        assert answer["schema"] == "1"
        assert list(answer)[0] == "schema"  # first, so a reader sees the version before anything else


def test_the_clue_tools_say_clues_are_unranked_research_leads():
    for tool in tools_listed():
        if tool.name in ("disease", "medicine", "protein"):
            assert "New clues are unranked research leads" in tool.description, tool.name
            assert "never treatments" in tool.description, tool.name
    assert "unranked research leads" in mcp_server.INSTRUCTIONS


# ------------------------------------------------------------------ the same answer as the .json route

def test_every_disease_is_the_same_answer_as_its_json_route(site, built):
    pages = rows_of(built, "pages", "select slug, id, name from page where slug is not null order by slug")
    assert pages
    calls = [("disease", {"name_or_id": v}) for slug, disease_id, _name in pages for v in (slug, disease_id)]
    got = call(calls)
    for (slug, _disease_id, _name), by_slug, by_id in zip(pages, got[0::2], got[1::2]):
        status, want = route(site, f"/disease/{slug}.json")
        assert status == 200
        assert by_slug == want, slug
        assert by_id == want, slug


def test_a_disease_by_its_name_is_the_same_answer(site, built):
    status, want = route(site, "/disease/rheumatoid-arthritis.json")
    assert status == 200
    for typed in ("rheumatoid arthritis", "Rheumatoid Arthritis", want["id"].replace("_", ":")):
        assert one("disease", typed) == want, typed


def test_every_medicine_is_the_same_answer_as_its_json_route(site, built):
    medicines = rows_of(built, "medicines", "select slug, id from medicine where page != '' order by slug")
    assert medicines
    calls = [("medicine", {"name": v}) for slug, medicine_id in medicines for v in (slug, medicine_id)]
    got = call(calls)
    for (slug, _id), by_slug, by_id in zip(medicines, got[0::2], got[1::2]):
        status, want = route(site, f"/medicine/{slug}.json")
        assert status == 200
        assert by_slug == want, slug
        assert by_id == want, slug


def test_a_medicine_by_its_name_is_the_same_answer(site, built):
    slug, name = rows_of(built, "medicines", "select slug, name from medicine where page = 'full' order by slug")[0]
    _status, want = route(site, f"/medicine/{slug}.json")
    assert one("medicine", name) == want
    assert one("medicine", name.upper()) == want


def test_every_protein_is_the_same_answer_as_its_json_route(site, built):
    proteins = rows_of(built, "proteins", "select slug, id, symbol from protein order by slug")
    assert proteins
    calls = [("protein", {"symbol": v}) for slug, protein_id, _symbol in proteins for v in (slug, protein_id)]
    got = call(calls)
    for (slug, _id, _symbol), by_slug, by_id in zip(proteins, got[0::2], got[1::2]):
        status, want = route(site, f"/protein/{slug}.json")
        assert status == 200
        assert by_slug == want, slug
        assert by_id == want, slug


def test_a_protein_by_its_symbol_is_the_same_answer(site, built):
    slug, symbol = rows_of(built, "proteins", "select slug, symbol from protein where slug = lower(symbol) "
                                               "order by slug")[0]
    _status, want = route(site, f"/protein/{slug}.json")
    assert one("protein", symbol) == want
    assert one("protein", symbol.lower()) == want


def test_a_page_not_found_is_the_routes_not_found_with_the_safety_line(site):
    _status, want = route(site, "/disease/no-such-disease.json")
    for name in ("disease", "medicine", "protein"):
        got = one(name, "no such thing at all zzqx")
        assert got["error"] == want["error"] == "Not found"
        assert got["safety"] == SAFETY
        assert one(name, "") == want


def test_a_name_that_is_no_page_offers_real_pages_to_choose_from_never_a_guess(site):
    got = one("disease", "arthritis")  # no page is called just "arthritis" in the small site
    assert got["error"] == "Not found" and got["safety"] == SAFETY
    assert [row["id"] for row in got["matches"]] == ["MONDO_0008383"]  # rheumatoid arthritis
    for row in got["matches"]:
        assert row["kind"] == "disease"
        _status, page = route(site, "/disease/" + row["url"].rsplit("/", 1)[1] + ".json")
        assert (page["id"], page["name"], page["url"]) == (row["id"], row["name"], row["url"])


def test_switch_off_every_tool_answers_as_its_route_does(site_off, built):
    slug = rows_of(built, "pages", "select slug from page where slug is not null order by slug")[0][0]
    want = data_json.not_found()
    assert site_off.get(f"/disease/{slug}.json").status_code == 404  # the route is off
    assert site_off.get("/search?q=insulin").status_code == 404  # and the one search
    for name in ("disease", "medicine", "protein", "search"):
        assert one(name, slug) == want, name


# ------------------------------------------------------------------ search (TODO(AG2): its .json route)

def page_rows(site, q):
    """The /search page's rows, each group shown whole (all=<group>): (whole matches, {group: rows})."""
    def groups(text):
        out = {}
        for part in text.split('<h2 class="os-group"')[1:]:
            key = re.match(r'(?: id="([a-z]+)")?>', part).group(1) or "whole"
            out[key] = [html.unescape(h) for h in re.findall(r'<a class="os-row" href="([^"]+)"', part)]
        return out
    first = groups(site.get("/search", params={"q": q}).text)
    whole = {key: groups(site.get("/search", params={"q": q, "all": key}).text)[key] for key in first if key != "whole"}
    return first.get("whole", []), whole


def test_search_finds_the_rows_the_search_page_shows_in_the_same_order(site, built):
    sizes = {}
    for q in ("arthritis", "rheumatoid arthritis", "insulin", "PDE5A", "asthma", "zzqx"):
        got = one("search", q)
        sizes[q] = len(got["results"])
        assert got["query"] == q
        assert got["safety"] == SAFETY
        page = site.get("/search", params={"q": q})
        if page.status_code == 303:  # rule 4: one page, matched whole
            assert [row["url"] for row in got["results"]] == [data_json.SITE + page.headers["location"]]
            continue
        whole, groups = page_rows(site, q)
        shown = whole + [href for kind in one_search.KINDS for href in groups.get(kind.plural, [])]
        mine = [row["url"][len(data_json.SITE):] for row in got["results"]]
        assert mine == shown, q  # every group here is under mcp_server.SEARCH_ROWS
        for row in got["results"]:
            assert row["kind"] in ("disease", "medicine", "protein")
    assert sizes["insulin"] > 3 and sizes["zzqx"] == 0


# ------------------------------------------------------------------ corrections (TODO(AG1): its .json route)

def test_corrections_holds_every_row_the_corrections_page_shows(site):
    got = one("corrections")
    want = corrections_page.rows()
    assert got["url"] == data_json.SITE + "/corrections"
    assert len(got["rows"]) == len(want) > 0
    page = site.get("/corrections").text
    for row, kept in zip(got["rows"], want):
        assert row["source"] == kept.source and row["source"].startswith("https://")
        assert html.escape(row["source"]) in page or row["source"] in page
        assert row["shows"] == list(kept.lines)
        assert (row["date"], row["disease"], row["medicine"]) == (kept.date, kept.disease, kept.medicine)


# ------------------------------------------------------------------ the safety line and the sources

def test_the_safety_line_is_in_every_result(site, built):
    slug = rows_of(built, "pages", "select slug from page where slug is not null limit 1")[0][0]
    results = call([("search", {"q": "arthritis"}), ("disease", {"name_or_id": slug}),
                    ("medicine", {"name": "nothing such"}), ("protein", {"symbol": "nothing-such"}),
                    ("corrections", {})])
    for result in results:
        assert result["safety"] == SAFETY == data_json.SAFETY_LINE


def test_every_page_result_has_its_address_and_sources_to_cite(site, built):
    slug = rows_of(built, "pages", "select slug from page where slug is not null limit 1")[0][0]
    for result in call([("disease", {"name_or_id": slug}), ("corrections", {}), ("search", {"q": "arthritis"})]):
        assert result["url"].startswith(data_json.SITE + "/")
        assert result["sources"] and all(s["licence"] for s in result["sources"])


# ------------------------------------------------------------------ counting (ticket AG6)

def count_lines(text):
    return [json.loads(line) for line in text.splitlines() if '"kind":"mcp_call"' in line]


def test_each_tool_is_counted():
    tools = {tool.name: tool for tool in tools_listed()}
    for name in TOOLS:
        handler = mcp_server.server._tool_manager.get_tool(name).fn
        assert getattr(handler, "__wrapped__", None) is not None, name  # @counted's wrapper
    assert set(tools) == set(TOOLS)


@pytest.mark.parametrize("name,value", [("search", "rheumatoid arthritis"), ("disease", "rheumatoid arthritis"),
                                        ("medicine", "zzqx secret words"), ("protein", "PDE5A"),
                                        ("corrections", None)])
def test_a_tool_call_emits_one_count_line_and_never_its_words(site, capsys, monkeypatch, name, value):
    monkeypatch.setattr(mcp_counts, "_today", lambda: TODAY)
    capsys.readouterr()
    one(name, value)
    out = capsys.readouterr().out
    lines = count_lines(out)
    assert len(lines) == 1, out
    assert lines[0] == {"kind": "mcp_call", "tool": name, "country": "", "status": "ok",
                        "duration_ms": lines[0]["duration_ms"], "day": TODAY}
    if value:
        assert value not in out and value.lower() not in out


def test_building_the_server_leaves_the_apps_logging_as_it_was(capfd, monkeypatch):
    """The SDK's MCPServer() calls logging.basicConfig. Without the guard every count line was written twice
    (AG6's stdout line, then again on stderr through the root logger), and the root level changed."""
    import logging
    root = logging.getLogger()
    monkeypatch.setattr(root, "handlers", [])
    monkeypatch.setattr(root, "level", logging.WARNING)
    mcp_server.build()
    assert root.handlers == [] and root.level == logging.WARNING
    capfd.readouterr()
    one("corrections")
    out, err = capfd.readouterr()
    assert len(count_lines(out)) == 1 and count_lines(err) == []


def test_an_http_call_is_counted_with_the_country_the_front_door_wrote(site, capsys, monkeypatch):
    import contextlib

    @contextlib.asynccontextmanager
    async def already_opened():
        yield

    monkeypatch.setattr(mcp_server, "opened", already_opened)
    headers = {"accept": "application/json, text/event-stream", "content-type": "application/json",
               "mcp-protocol-version": "2025-06-18", "x-client-region": "FR"}
    ask = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "corrections", "arguments": {}}}
    with TestClient(mcp_server.http_app(), base_url="http://127.0.0.1:8001") as http:
        capsys.readouterr()
        answer = http.post(mcp_server.HTTP_PATH, json=ask, headers=headers)
        assert answer.status_code == 200, answer.text
    lines = count_lines(capsys.readouterr().out)
    assert [(line["tool"], line["country"], line["status"]) for line in lines] == [("corrections", "FR", "ok")]


# ------------------------------------------------------------------ the two ways in, stateless

def test_streamable_http_is_stateless_and_answers_the_same(site, built, monkeypatch):
    import contextlib

    @contextlib.asynccontextmanager
    async def already_opened():  # the test's small site is already in place: do not open the real files
        yield

    monkeypatch.setattr(mcp_server, "opened", already_opened)
    slug = rows_of(built, "pages", "select slug from page where slug is not null limit 1")[0][0]
    _status, want = route(site, f"/disease/{slug}.json")
    headers = {"accept": "application/json, text/event-stream", "content-type": "application/json"}
    start = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                        "clientInfo": {"name": "test", "version": "0"}}}
    ask = {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
           "params": {"name": "disease", "arguments": {"name_or_id": slug}}}
    with TestClient(mcp_server.http_app(), base_url="http://127.0.0.1:8001") as http:
        first = http.post(mcp_server.HTTP_PATH, json=start, headers=headers)
        assert first.status_code == 200, first.text
        assert "mcp-session-id" not in first.headers  # stateless: no session is kept
        answer = http.post(mcp_server.HTTP_PATH, json=ask,
                           headers={**headers, "mcp-protocol-version": "2025-06-18"})
        assert answer.status_code == 200, answer.text
        result = answer.json()["result"]
        assert unversioned(result["structuredContent"]) == want


def test_the_module_exposes_an_asgi_app_that_answers(site, built, monkeypatch):
    """AG4's service imports moonlight.mcp_server:app. It is the same stateless Streamable HTTP app."""
    import contextlib
    import importlib

    @contextlib.asynccontextmanager
    async def already_opened():
        yield

    monkeypatch.setattr(mcp_server, "opened", already_opened)
    app = getattr(importlib.import_module("moonlight.mcp_server"), "app")
    assert callable(app)
    headers = {"accept": "application/json, text/event-stream", "content-type": "application/json",
               "mcp-protocol-version": "2025-06-18"}
    ask = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    with TestClient(app, base_url="http://127.0.0.1:8001") as http:
        answer = http.post(mcp_server.HTTP_PATH, json=ask, headers=headers)
        assert answer.status_code == 200, answer.text
        assert "mcp-session-id" not in answer.headers
        assert {tool["name"] for tool in answer.json()["result"]["tools"]} == set(TOOLS)


def test_stdio_answers_corrections_from_a_separate_process():
    async def go():
        params = StdioServerParameters(command=sys.executable, args=["-m", "moonlight.mcp_server"],
                                       env=dict(os.environ), cwd=str(pathlib.Path(__file__).resolve().parent.parent))
        async with Client(params) as client:
            result = await client.call_tool("corrections", {})
            return result.structured_content
    got = anyio.run(go)
    assert unversioned(got) == json.loads(json.dumps(mcp_server.corrections_answer()))
    assert got["safety"] == SAFETY
