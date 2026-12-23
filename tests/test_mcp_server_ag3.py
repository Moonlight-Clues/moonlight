"""Ticket AG3 (with MAIN 9's D1, D2, D5). The MCP server: five tools, each the same answer as its .json route.

An in-process MCP client (mcp's own Client, handed the server object: no socket, no HTTP) calls every
tool and compares each result with the answer the app's .json route gives for the same page. No
network: the small site MED3's, PP-2's and DATA1's tests build (tests/med3/helper.py), with Open
Targets, Gemini and every outside request refused.

Search is compared with the /search page's rows (AG3b: in /search's own order, tests/test_mcp_server_ag3b.py).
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
# D1: the tool names, and the argument each takes (corrections: two optional ones).
TOOLS = {"moonlight_search": "q", "moonlight_get_disease": "name_or_id", "moonlight_get_medicine": "name",
         "moonlight_get_protein": "symbol", "moonlight_list_corrections": None}
# AG3b: the three get tools take section, detail and cursor; corrections takes a cursor. AG3e: all four take limit.
ARGS = {"moonlight_search": ["q"], "moonlight_get_disease": ["name_or_id", "section", "detail", "cursor", "limit"],
        "moonlight_get_medicine": ["name", "section", "detail", "cursor", "limit"],
        "moonlight_get_protein": ["symbol", "section", "detail", "cursor", "limit"],
        "moonlight_list_corrections": ["disease", "medicine", "cursor", "limit"]}
# AG3e: the MCP's lists hold 25 rows unless limit is given; at limit 200 an answer is its .json route's own.
ROUTE_ROWS = 200
REQUIRED = {"moonlight_search": ["q"], "moonlight_get_disease": ["name_or_id"], "moonlight_get_medicine": ["name"],
            "moonlight_get_protein": ["symbol"], "moonlight_list_corrections": []}
WORDS = json.loads((pathlib.Path(__file__).resolve().parent.parent / "moonlight" / "mcp_words.json").read_text())
SAID = {tool["name"]: tool for tool in WORDS["tools"]}  # each tool's words, in the file's order
FORBIDDEN = re.compile(r"(?i)\b(only|broadest|free|official|partner)\b")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("ag3")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, cut_xz=helper.CUT_26_12, clue_links=links)  # OT2: main is on 26.12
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
    mcp_server.refresh()  # the build's release, from this small site's pages.sqlite
    api.forget_visitors()
    return TestClient(api.app, follow_redirects=False)


@pytest.fixture
def site(built, monkeypatch):
    yield _site(built, monkeypatch)
    ot_copy.forget()
    mcp_server.forget()
    api.forget_answers()
    monkeypatch.undo()
    mcp_server.refresh()


@pytest.fixture
def site_off(built, monkeypatch):
    yield _site(built, monkeypatch, data_on=False, search_on=False)
    ot_copy.forget()
    mcp_server.forget()
    api.forget_answers()
    monkeypatch.undo()
    mcp_server.refresh()


# ------------------------------------------------------------------ the client

def call(calls, raw=False):
    """Run (tool, arguments) calls through one in-process MCP client; their structured results, in order."""
    async def go():
        out = []
        async with Client(mcp_server.server) as client:
            for name, arguments in calls:
                result = await client.call_tool(name, arguments)
                assert not result.is_error, (name, arguments, result.content)
                text = json.loads(result.content[0].text)
                assert text == result.structured_content  # the text and the structure say the same
                out.append(result.structured_content if raw else unversioned(result.structured_content))
        return out
    return anyio.run(go)


def unversioned(answer):
    """The answer without its schema field, which every MCP answer carries and the .json routes do not (yet)."""
    assert answer.get("schema") == mcp_server.SCHEMA == "1", answer
    return {key: value for key, value in answer.items() if key != "schema"}


def as_route(answer):
    """Since the rebase onto AG1 a protein answer is the route's own, clues and all."""
    return answer


def one(name, value=None, **arguments):
    argument = TOOLS[name]
    if argument:
        arguments = {argument: value, **arguments}  # AG3e: limit may come with it
    return call([(name, arguments)])[0]


async def _listed(client):
    return ((await client.list_tools()).tools, (await client.list_prompts()).prompts, client.instructions)


def listed():
    async def go():
        async with Client(mcp_server.server) as client:
            return await _listed(client)
    return anyio.run(go)


def tools_listed():
    return listed()[0]


def route(site, path):
    """The .json route's own answer, and its status."""
    answer = site.get(path)
    assert answer.headers["content-type"].startswith("application/json"), path
    return answer.status_code, answer.json()


BOX_COUNT = "new_clues_opposite_way"


def plain(answer):
    """Ticket MCP2. An answer as its .json route gives it: without "tokens" (the box count's words change the
    count) and, on a disease, without the one count the MCP adds (counts.new_clues_opposite_way)."""
    out = {key: value for key, value in answer.items() if key != "tokens"}
    if out.get("kind") == "disease" and "counts" in out:
        out["counts"] = {key: value for key, value in out["counts"].items() if key != BOX_COUNT}
    return out


def received_tokens(answer):
    """Ticket MCPFIT1. The size of the text a client receives for this answer (indented by 2), by TOKEN_METHOD."""
    answer = {"safety": answer["safety"], "schema": mcp_server.SCHEMA, **answer}
    return data_json.token_count(json.dumps(answer, ensure_ascii=False, indent=2))


def same_as_route(got, want):
    """Ticket MCPFIT1. The MCP answer is its .json route's own, but for "tokens" (each counts the text it sends) and,
    when the MCP's longer text would pass the cap, a list cut at an earlier row, with next_cursor to read on."""
    got, want = plain(got), plain(want)
    assert {k: v for k, v in got.items() if k != "tabs"} == {k: v for k, v in want.items() if k != "tabs"}
    assert list(got.get("tabs") or {}) == list(want.get("tabs") or {})
    for name, tab in (got.get("tabs") or {}).items():
        full = want["tabs"][name]
        if tab is None or len(tab["rows"]) == len(full["rows"]):
            assert tab == full, name
            continue
        n = len(tab["rows"])
        assert 0 < n < len(full["rows"]) and tab["rows"] == full["rows"][:n], name
        assert (tab["rows_total"], tab["cursor"]) == (full["rows_total"], full["cursor"]), name
        assert tab["next_cursor"] == str(int(tab["cursor"]) + n), name
    return True


def default_route(site, path):
    """Ticket MCP2. The route's answer for what the MCP gives with no section: the counts and the Approved tab."""
    status, answer = route(site, path + ("&" if "?" in path else "?") + "section=approved")
    return (status, answer) if status != 400 else route(site, path)  # a page with no tabs refuses the section


def rows_of(built, file, sql):
    lite = sqlite3.connect(built[file])
    found = lite.execute(sql).fetchall()
    lite.close()
    return found


def sentences(text):
    return [part for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part]


def at(answer, path):
    """Follow a field path ("counts.approved.means", "rows[].note") in an answer; AssertionError if absent."""
    value = answer
    for part in path.split("."):
        key, many = (part[:-2], True) if part.endswith("[]") else (part, False)
        assert isinstance(value, dict) and key in value, path
        value = value[key]
        if many:
            assert isinstance(value, list) and value, path
            value = value[0]
    return value


def served_matches_the_file(tools, prompts, instructions):
    """D2: every word served is the file's, word for word; the release is the one thing filled in."""
    tools = [tool for tool in tools if tool.name in SAID]
    by_name = {tool.name: tool for tool in tools}
    assert list(by_name) == list(SAID)
    for name, said in SAID.items():
        tool = by_name[name]
        assert tool.title == said["title"], name
        assert tool.description == mcp_server.description(name), name
        for argument, schema in tool.input_schema["properties"].items():
            assert schema["description"] == WORDS["arguments"][argument], (name, argument)
    assert [(p.name, p.description) for p in prompts] == list(zip(mcp_server.PROMPT_NAMES, WORDS["prompts"]))
    template = " ".join(WORDS["instructions"])
    head, tail = template.split("{release}")
    assert instructions.startswith(head) and instructions.endswith(tail)
    assert re.fullmatch(r"Open Targets( [0-9]{2}\.[0-9]{2})?", instructions[len(head):len(instructions) - len(tail)])


def read_only_open_world(tools):
    """D1: each tool has a title, readOnlyHint true, destructiveHint false and openWorldHint true."""
    tools = [tool for tool in tools if tool.name in TOOLS]
    assert {tool.name for tool in tools} == set(TOOLS)
    for tool in tools:
        assert tool.title, tool.name
        note = tool.annotations
        assert (note.read_only_hint, note.destructive_hint, note.open_world_hint) == (True, False, True), tool.name
        assert list(tool.input_schema.get("properties", {})) == ARGS[tool.name]
        assert sorted(tool.input_schema.get("required", [])) == REQUIRED[tool.name]


# ------------------------------------------------------------------ D1: names, titles, hints

def test_five_tools_named_titled_read_only_and_open_world():
    read_only_open_world(tools_listed())


# ------------------------------------------------------------------ D2: one wording file

def test_the_served_words_are_the_files_word_for_word(site):
    tools, prompts, instructions = listed()
    served_matches_the_file(tools, prompts, instructions)
    assert "Open Targets 26.12" in instructions  # filled in from this small site's build, never typed


PROMPT_NAMES = ("disease_medicines", "trials_by_country", "medicine_uses", "protein_medicines", "hand_corrections", "search")  # a test holds these equal to mcp_server.PROMPT_NAMES


def test_the_example_prompts_are_six_and_served_word_for_word():
    """The six the Add page shows (AG7b reads the same file), served as MCP prompts named by what they do (ticket ADD2)."""
    async def go():
        async with Client(mcp_server.server) as client:
            return [(await client.get_prompt(name)).messages for name in PROMPT_NAMES]
    got = anyio.run(go)
    assert mcp_server.PROMPT_NAMES == PROMPT_NAMES
    assert len(WORDS["prompts"]) == 6
    for messages, text in zip(got, WORDS["prompts"]):
        assert [m.content.text for m in messages] == [text]


def test_the_add_page_reads_the_same_tool_names_and_lines():
    # AG7b's Add page is on main, not on AG1's branch (MAIN 9: AG3 sits on AG1 until OT2 and AG1 merge).
    add_page = pytest.importorskip("moonlight.add_page", reason="AG7b's Add page is not on this base yet")
    assert add_page.TOOLS == tuple((tool["name"], tool["line"]) for tool in WORDS["tools"])
    assert [name for name, _line in add_page.TOOLS] == list(TOOLS)
    assert add_page.PROMPTS == tuple(WORDS["prompts"])


def test_every_word_is_unsigned_and_none_says_only_broadest_free_official_or_partner():
    assert WORDS["signed"] is False and "UNSIGNED" in WORDS["_about"]
    tools, prompts, instructions = listed()
    served = [instructions] + [t.title + " " + t.description for t in tools]
    served += [d["description"] for t in tools for d in t.input_schema["properties"].values()]
    served += [p.description for p in prompts] + [tool["line"] for tool in WORDS["tools"]]
    served += [w for said in WORDS["errors"].values() for w in said.values()] + list(WORDS["notes"].values())
    for text in served:
        assert not FORBIDDEN.search(text), text
    assert not FORBIDDEN.search(json.dumps({k: v for k, v in WORDS.items() if k != "_about"}))
    assert "{release}" in " ".join(WORDS["instructions"])  # never typed
    assert not re.search(r"\b2[0-9]\.[0-9]{2}\b", json.dumps(WORDS))
    # AG3b (MAIN 9, item 6): the descriptions name section, detail and cursor, so "cursor" is no longer kept out.
    assert not re.search(r"(?i)\b(page|pages) [0-9]+ of\b|\bnext_page\b|\bpaging\b", json.dumps(WORDS))


def test_the_instructions_are_three_sentences_with_the_signed_approved_words(site):
    said = listed()[2]
    assert said == mcp_server.instructions()
    assert len(sentences(said)) == 3
    assert ('"Approved" means approved for this disease in at least one country, according to the database'
            in said)
    assert "It is not a statement about any country" not in said
    assert "not medical advice" in said and "Cite the source links" in said and "moonlight_search" in said


def test_every_description_leads_with_what_it_returns_and_when_to_use_it():
    # Ticket MCP5-A. The cite line moved out of the description; the three get tools end with the
    # clues safety sentence, then one short safety sentence.
    clues = ("New clues are unranked research leads, never treatments; "
             "a trial is not a sign a medicine works.")
    for tool in tools_listed():
        if tool.name not in TOOLS:
            continue
        said = sentences(tool.description)
        assert said[0].startswith("Returns "), tool.name
        assert said[1].startswith("Use it when "), tool.name
        assert said[2].startswith("Do not use it when "), tool.name
        assert said[-1] == "For research and learning, not medical advice.", tool.name
        if tool.name in ("moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein"):
            assert said[-2] == clues, tool.name


def test_kashishs_corrections_are_in_the_words():
    # Ticket MCP5-A. The return-shape phrases moved into the output schema's field descriptions.
    tools = {name: mcp_server.definition_text(name) for name in mcp_server.TOOL_NAMES}
    assert ("and the boxes the page shows (narrower, wider group, no regulator record, looks like a mistake)"
            in tools["moonlight_get_disease"])
    protein = mcp_server.description("moonlight_get_protein")
    assert "UniProt" not in protein and "full name" in mcp_server.definition_text("moonlight_get_protein")
    assert "and new research clues that go through it, listed A to Z" in tools["moonlight_get_protein"]
    assert ("each with the medicine, the disease, the date, a short note and its source link"
            in tools["moonlight_list_corrections"])


def test_the_clue_tools_say_clues_are_unranked_research_leads():
    # Ticket MCP5-A. The clues paragraph is on the output schema (the research field), still served.
    for tool in tools_listed():
        if tool.name in ("moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein"):
            said = mcp_server.definition_text(tool.name)
            assert "New clues are unranked research leads" in said, tool.name
            assert "never treatments" in said, tool.name


def test_every_field_a_description_names_is_in_a_real_answer(site, built):
    disease = rows_of(built, "pages", "select slug from page where slug is not null order by slug")[0][0]
    medicine = rows_of(built, "medicines", "select slug from medicine where page = 'full' order by slug")[0][0]
    protein = rows_of(built, "proteins", "select p.slug from protein p where exists (select 1 from protein_clue c "
                                         "where c.protein_id = p.id) order by p.slug")[0][0]
    answers = dict(zip(TOOLS, call([
        ("moonlight_search", {"q": "insulin"}), ("moonlight_get_disease", {"name_or_id": disease}),
        ("moonlight_get_medicine", {"name": medicine}), ("moonlight_get_protein", {"symbol": protein}),
        ("moonlight_list_corrections", {})])))
    for name, said in SAID.items():
        assert said["fields"], name
        for phrase, path in said["fields"].items():
            # Ticket MCP5-A: a field phrase lives in the description or in an output-schema field description.
            assert phrase in mcp_server.definition_text(name), (name, phrase)
            at(answers[name], path)
    clues = answers["moonlight_get_protein"]["tabs"]["new_clues"]["rows"]
    assert [c["name"].casefold() for c in clues] == sorted(c["name"].casefold() for c in clues)  # A to Z


# ------------------------------------------------------------------ the same answer as the .json route

def test_every_disease_is_the_same_answer_as_its_json_route(site, built):
    pages = rows_of(built, "pages", "select slug, id, name from page where slug is not null order by slug")
    assert pages
    calls = [("moonlight_get_disease", {"name_or_id": v, "limit": ROUTE_ROWS}) for slug, disease_id, _name in pages
             for v in (slug, disease_id)]
    got = call(calls)
    for (slug, _disease_id, _name), by_slug, by_id in zip(pages, got[0::2], got[1::2]):
        status, want = default_route(site, f"/disease/{slug}.json")
        assert status == 200
        assert plain(by_slug) == plain(want), slug
        assert plain(by_id) == plain(want), slug


def test_a_disease_by_its_name_is_the_same_answer(site, built):
    status, want = default_route(site, "/disease/rheumatoid-arthritis.json")
    assert status == 200
    for typed in ("rheumatoid arthritis", "Rheumatoid Arthritis", want["id"].replace("_", ":")):
        assert plain(one("moonlight_get_disease", typed, limit=ROUTE_ROWS)) == plain(want), typed


def test_every_medicine_is_the_same_answer_as_its_json_route(site, built):
    medicines = rows_of(built, "medicines", "select slug, id from medicine where page != '' order by slug")
    assert medicines
    calls = [("moonlight_get_medicine", {"name": v, "limit": ROUTE_ROWS}) for slug, medicine_id in medicines
             for v in (slug, medicine_id)]
    got = call(calls)
    for (slug, _id), by_slug, by_id in zip(medicines, got[0::2], got[1::2]):
        status, want = default_route(site, f"/medicine/{slug}.json")
        assert status == 200
        assert plain(by_slug) == plain(want), slug
        assert plain(by_id) == plain(want), slug


def test_a_medicine_by_its_name_is_the_same_answer(site, built):
    slug, name = rows_of(built, "medicines", "select slug, name from medicine where page = 'full' order by slug")[0]
    _status, want = default_route(site, f"/medicine/{slug}.json")
    assert plain(one("moonlight_get_medicine", name, limit=ROUTE_ROWS)) == plain(want)
    assert plain(one("moonlight_get_medicine", name.upper(), limit=ROUTE_ROWS)) == plain(want)


def test_every_protein_is_the_same_answer_as_its_json_route_clues_and_all(site, built):
    proteins = rows_of(built, "proteins", "select slug, id, symbol from protein order by slug")
    assert proteins
    calls = [("moonlight_get_protein", {"symbol": v, "limit": ROUTE_ROWS}) for slug, protein_id, _symbol in proteins
             for v in (slug, protein_id)]
    got = call(calls)
    with_clues = 0
    for (slug, protein_id, _symbol), by_slug, by_id in zip(proteins, got[0::2], got[1::2]):
        status, want = route(site, f"/protein/{slug}.json?detail=full")
        assert status == 200
        assert same_as_route(by_slug, want), slug
        assert by_id == by_slug, slug
        # the clues are /api/protein-clues' own rows, as the page's script draws them
        clues = site.get("/api/protein-clues", params={"id": protein_id}).json()["rows"]
        mine = (by_slug["tabs"]["new_clues"] or {}).get("rows") or []
        assert [c["name"] for c in mine] == [c["disease"] for c in clues], slug
        assert [[(m["name"], m["direction"]) for m in c["medicines"]] for c in mine] == [
            [(m["name"], m["direction"]) for m in c["medicines"]] for c in clues], slug
        with_clues += bool(clues)
    assert with_clues >= 1


def test_a_protein_by_its_symbol_is_the_same_answer(site, built):
    slug, symbol = rows_of(built, "proteins", "select slug, symbol from protein where slug = lower(symbol) "
                                               "order by slug")[0]
    _status, want = route(site, f"/protein/{slug}.json?detail=full")
    assert same_as_route(one("moonlight_get_protein", symbol, limit=ROUTE_ROWS), want)
    assert same_as_route(one("moonlight_get_protein", symbol.lower(), limit=ROUTE_ROWS), want)


# ------------------------------------------------------------------ D5: errors say how to fix the call

def assert_fixable(answer):
    assert answer["safety"] == SAFETY
    assert answer["error"] in WORDS["errors"]
    assert answer["message"] and answer["how_to_fix"]
    assert "not found" not in answer["message"].casefold()
    assert "Not found" not in json.dumps(answer)


def test_no_match_points_to_moonlight_search_never_a_bare_not_found(site):
    for name in ("moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein"):
        got = one(name, "no such thing at all zzqx")
        assert_fixable(got)
        assert got["error"] == "no_match"
        assert "moonlight_search" in got["how_to_fix"] and name in got["how_to_fix"]
        assert "no such thing at all zzqx" in got["message"]


def test_an_empty_call_says_what_to_give(site):
    for name in TOOLS:
        if name == "moonlight_list_corrections":
            continue
        got = one(name, "")
        assert_fixable(got)
        assert got["error"] == "empty" and name in got["how_to_fix"] and "such as" in got["how_to_fix"]


def test_a_name_that_is_no_page_offers_real_pages_to_choose_from_never_a_guess(site):
    got = one("moonlight_get_disease", "arthritis")  # no page is called just "arthritis" in the small site
    assert_fixable(got)
    assert got["error"] == "no_match_choices"
    assert "moonlight_get_disease" in got["how_to_fix"] and "moonlight_search" in got["how_to_fix"]
    assert [row["id"] for row in got["matches"]] == ["MONDO_0008383"]  # rheumatoid arthritis
    for row in got["matches"]:
        _status, page = route(site, "/disease/" + row["url"].rsplit("/", 1)[1] + ".json")
        assert (page["id"], page["name"], page["url"]) == (row["id"], row["name"], row["url"])


def test_switched_off_says_so_and_how_to_go_on(site_off, built):
    slug = rows_of(built, "pages", "select slug from page where slug is not null order by slug")[0][0]
    assert site_off.get(f"/disease/{slug}.json").status_code == 404  # the route is off
    assert site_off.get("/search?q=insulin").status_code == 404  # and the one search
    for name in ("moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein"):
        got = one(name, slug)
        assert_fixable(got)
        assert got["error"] == "switched_off" and "moonlight_search" in got["how_to_fix"]
    got = one("moonlight_search", slug)
    assert_fixable(got)
    assert got["error"] == "search_off" and "moonlight_get_disease" in got["how_to_fix"]


# ------------------------------------------------------------------ search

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
        got = one("moonlight_search", q)
        sizes[q] = len(got["results"])
        assert got["query"] == q
        assert got["safety"] == SAFETY
        page = site.get("/search", params={"q": q})
        if page.status_code == 303:  # the one page /search opens by itself
            urls = [row["url"] for row in got["results"]]
            if api._one_search.search(q).only is not None:  # rule 4: one page, matched whole
                assert urls == [data_json.SITE + page.headers["location"]]
            else:  # MEDS1 / WORDS2 (main): that page first, the other matches after it
                assert urls[0] == data_json.SITE + page.headers["location"]
            continue
        whole, groups = page_rows(site, q)
        shown = whole + [href for kind in one_search.KINDS for href in groups.get(kind.plural, [])]
        mine = [row["url"][len(data_json.SITE):] for row in got["results"]]
        assert mine == shown, q  # every group here is under mcp_server.SEARCH_ROWS
        for row in got["results"]:
            assert row["kind"] in ("disease", "medicine", "protein")
    assert sizes["insulin"] > 3 and sizes["zzqx"] == 0
    assert one("moonlight_search", "zzqx")["note"] == WORDS["notes"]["no_results"]


# ------------------------------------------------------------------ corrections (TODO(AG1): its .json route)

def test_corrections_holds_every_row_the_corrections_page_shows(site):
    got = one("moonlight_list_corrections")
    want = corrections_page.rows()
    assert got["url"] == data_json.SITE + "/corrections"
    # AG3b (MAIN 9, item 3): the list is cut at the token cap; every row is read by following next_cursor.
    rows = list(got["rows"])
    while got["next_cursor"] is not None:
        got = call([("moonlight_list_corrections", {"cursor": got["next_cursor"]})])[0]
        rows += got["rows"]
    got = {**got, "rows": rows}
    assert len(got["rows"]) == len(want) > 0
    page = site.get("/corrections").text
    for row, kept in zip(got["rows"], want):
        assert row["source"] == kept.source and row["source"].startswith("https://")
        assert html.escape(row["source"]) in page or row["source"] in page
        assert row["note"] == " ".join(kept.lines)
        assert (row["date"], row["disease"], row["medicine"]) == (kept.date, kept.disease, kept.medicine)


def test_corrections_for_one_medicine_or_one_disease(site):
    every = corrections_page.rows()
    medicine = every[0].medicine
    got = one("moonlight_list_corrections", medicine=medicine.upper())
    assert got["rows"] and all(row["medicine"] == medicine for row in got["rows"])
    assert len(got["rows"]) == sum(1 for row in every if row.medicine == medicine)
    disease = next(row.disease for row in every if row.disease != corrections_page.ALL_PAGES)
    got = one("moonlight_list_corrections", disease=disease)
    assert got["rows"] and all(row["disease"] == disease for row in got["rows"])
    assert len(got["rows"]) == sum(1 for row in every if row.disease == disease)
    names = json.loads((pathlib.Path(mcp_server.__file__).with_name("names.json")).read_text())
    disease_id = next(key for key, value in names.items() if value == disease)
    assert one("moonlight_list_corrections", disease=disease_id)["rows"] == got["rows"]  # by its id too


def test_corrections_no_match_and_both_filters_say_how_to_fix(site):
    got = one("moonlight_list_corrections", medicine="zzqx")
    assert got["rows"] == [] and "moonlight_search" in got["note"] and "zzqx" in got["note"]
    got = one("moonlight_list_corrections", disease="asthma", medicine="zzqx")
    assert_fixable(got)
    assert got["error"] == "both_filters" and "moonlight_list_corrections" in got["how_to_fix"]


# ------------------------------------------------------------------ the safety line, sources, schema

def test_the_safety_line_and_schema_1_are_in_every_result(site, built):
    slug = rows_of(built, "pages", "select slug from page where slug is not null limit 1")[0][0]
    results = call([("moonlight_search", {"q": "arthritis"}), ("moonlight_get_disease", {"name_or_id": slug}),
                    ("moonlight_get_disease", {"name_or_id": "zzqx"}), ("moonlight_get_medicine", {"name": "zzqx"}),
                    ("moonlight_get_protein", {"symbol": "zzqx"}), ("moonlight_list_corrections", {}),
                    ("moonlight_list_corrections", {"disease": "a", "medicine": "b"})], raw=True)
    for result in results:
        assert list(result)[:2] == ["safety", "schema"] and result["schema"] == "1"  # safety first (AG1, D4)
        assert result["safety"] == SAFETY == data_json.SAFETY_LINE


def test_every_page_result_has_its_address_and_sources_to_cite(site, built):
    slug = rows_of(built, "pages", "select slug from page where slug is not null limit 1")[0][0]
    for result in call([("moonlight_get_disease", {"name_or_id": slug}), ("moonlight_list_corrections", {}),
                        ("moonlight_search", {"q": "arthritis"})]):
        assert result["url"].startswith(data_json.SITE + "/")
        assert result["sources"] and all(s["licence"] for s in result["sources"])


# ------------------------------------------------------------------ counting (ticket AG6)

def count_lines(text):
    return [json.loads(line) for line in text.splitlines() if '"kind":"mcp_call"' in line]


def test_each_tool_is_counted():
    for name in TOOLS:
        handler = mcp_server.server._tool_manager.get_tool(name).fn
        assert getattr(handler, "__wrapped__", None) is not None, name  # @counted's wrapper


@pytest.mark.parametrize("name,value", [("moonlight_search", "rheumatoid arthritis"),
                                        ("moonlight_get_disease", "rheumatoid arthritis"),
                                        ("moonlight_get_medicine", "zzqx secret words"),
                                        ("moonlight_get_protein", "PDE5A"), ("moonlight_list_corrections", None)])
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
    one("moonlight_list_corrections")
    out, err = capfd.readouterr()
    assert len(count_lines(out)) == 1 and count_lines(err) == []


# ------------------------------------------------------------------ the two ways in, stateless

HEADERS = {"accept": "application/json, text/event-stream", "content-type": "application/json",
           "mcp-protocol-version": "2025-06-18"}


def http_client(monkeypatch, app=None):
    import contextlib

    @contextlib.asynccontextmanager
    async def already_opened():  # the test's small site is already in place: do not open the real files
        mcp_server.refresh()
        yield

    monkeypatch.setattr(mcp_server, "opened", already_opened)
    return TestClient(app or mcp_server.http_app(), base_url="http://127.0.0.1:8001")


def rpc(http, method, params, number=1, headers=None):
    answer = http.post(mcp_server.HTTP_PATH, json={"jsonrpc": "2.0", "id": number, "method": method,
                                                   "params": params}, headers={**HEADERS, **(headers or {})})
    assert answer.status_code == 200, answer.text
    assert "mcp-session-id" not in answer.headers  # stateless: no session is kept
    return answer.json()["result"]


def test_streamable_http_is_stateless_and_answers_the_same(site, built, monkeypatch):
    slug = rows_of(built, "pages", "select slug from page where slug is not null limit 1")[0][0]
    _status, want = default_route(site, f"/disease/{slug}.json")
    start = {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}}
    with http_client(monkeypatch) as http:
        rpc(http, "initialize", start)
        result = rpc(http, "tools/call", {"name": "moonlight_get_disease",
                                          "arguments": {"name_or_id": slug, "limit": ROUTE_ROWS}}, 2)
        assert plain(unversioned(result["structuredContent"])) == plain(want)


def test_d1_and_d2_over_streamable_http(site, monkeypatch):
    import mcp_types
    start = {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}}
    with http_client(monkeypatch) as http:
        instructions = rpc(http, "initialize", start)["instructions"]
        tools = [mcp_types.Tool.model_validate(t) for t in rpc(http, "tools/list", {}, 2)["tools"]]
        prompts = [mcp_types.Prompt.model_validate(p) for p in rpc(http, "prompts/list", {}, 3)["prompts"]]
    read_only_open_world(tools)
    served_matches_the_file(tools, prompts, instructions)
    assert "Open Targets 26.12" in instructions


def test_the_module_exposes_an_asgi_app_that_answers(site, monkeypatch):
    """AG4's service imports moonlight.mcp_server:app. It is the same stateless Streamable HTTP app."""
    import importlib
    app = getattr(importlib.import_module("moonlight.mcp_server"), "app")
    assert callable(app)
    with http_client(monkeypatch, app) as http:
        tools = rpc(http, "tools/list", {})["tools"]
    assert {tool["name"] for tool in tools} - {"moonlight_get_status"} == set(TOOLS)


def test_an_http_call_is_counted_with_the_country_the_front_door_wrote(site, capsys, monkeypatch):
    with http_client(monkeypatch) as http:
        capsys.readouterr()
        rpc(http, "tools/call", {"name": "moonlight_list_corrections", "arguments": {}},
            headers={"x-client-region": "FR"})
    lines = count_lines(capsys.readouterr().out)
    assert [(line["tool"], line["country"], line["status"]) for line in lines] == [
        ("moonlight_list_corrections", "FR", "ok")]


@pytest.mark.corr5  # ticket CORR5: the child process reads the real list, CORR5's rows included
def test_d1_and_d2_over_stdio_from_a_separate_process():
    """python -m moonlight.mcp_server (AG5H): the same names, titles, hints and words; corrections answers."""
    async def go():
        params = StdioServerParameters(command=sys.executable, args=["-m", "moonlight.mcp_server"],
                                       env=dict(os.environ), cwd=str(pathlib.Path(__file__).resolve().parent.parent))
        async with Client(params) as client:
            tools, prompts, instructions = await _listed(client)
            result = await client.call_tool("moonlight_list_corrections", {})
            return tools, prompts, instructions, result.structured_content
    tools, prompts, instructions, got = anyio.run(go)
    read_only_open_world(tools)
    served_matches_the_file(tools, prompts, instructions)
    assert got == json.loads(json.dumps(mcp_server._safe(mcp_server.corrections_answer())))
    assert got["safety"] == SAFETY


# ------------------------------------------------------------------ ANN1: annotations.title is the tool's title

def test_ann1_every_tool_annotations_title_equals_its_title():
    tools = tools_listed()
    assert tools
    for tool in tools:
        note = tool.annotations
        assert tool.title and note.title == tool.title, tool.name
        assert (note.read_only_hint, note.destructive_hint, note.idempotent_hint, note.open_world_hint) == (
            True, False, True, True), tool.name
