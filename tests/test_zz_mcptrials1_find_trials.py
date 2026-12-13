"""Ticket MCPTRIALS1. A sixth MCP tool, moonlight_find_trials, behind MCP_TRIALS_TOOL_ENABLED (off by default).

Made-up data only: the small trials file and pages file of tests/trials1/trials1_helper.py (multiple sclerosis with
five recruiting trials and one by invitation, a disease with none, breast cancer with 1,205). Every expected number
is worked out here from the file with plain SQL and JSON, never read back from the tool. No network.

The cases: the switch off (five tools, the sixth refused) and on (six); the answer's fields; the country; the hide
list; the order; 50 a page and reading on; zero trials; no match; a stale file; the size limit; and that nothing the
other five tools or the homepage serve changes by a byte when the switch is on.
"""

import datetime
import json
import pathlib
import sqlite3
import sys
import zlib

import anyio
import pytest
from fastapi.testclient import TestClient
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "trials1"))
import trials1_helper as helper  # noqa: E402  (tests/trials1/trials1_helper.py)

from moonlight import add_page, api, data_json, disease_page, mcp_server, mcp_service, one_search, ot_copy  # noqa: E402
from moonlight import trials, trials_page, version  # noqa: E402

ON = "MCP_TRIALS_TOOL_ENABLED"
TOOL = "moonlight_find_trials"
FIVE = ["moonlight_search", "moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein",
        "moonlight_list_corrections"]
STATUS = "moonlight_get_status"
CORE = FIVE + [STATUS]  # MCP5-C: status is always on; TOOL_NAMES stays the five
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
TODAY = datetime.date(2026, 12, 9)
MS, BREAST, EMPTY = helper.MS, helper.BREAST, helper.EMPTY


# ---------------------------------------------------------------- the expected numbers, from the file itself
def _file_rows(path):
    con = sqlite3.connect(path)
    zdict = con.execute("select zdict from meta").fetchone()[0]
    found = {}
    for nct, start, blob, countries in con.execute("select nct_id, start_date, study, countries from studies"):
        opened = zlib.decompressobj(zdict=zdict)
        study = json.loads(opened.decompress(blob) + opened.flush())["protocolSection"]
        found[nct] = {"status": study["statusModule"]["overallStatus"], "countries": json.loads(countries),
                      "title": study["identificationModule"]["briefTitle"], "start": start,
                      "phases": study["designModule"]["phases"], "diseases": set()}
    for disease, nct in con.execute("select disease_id, nct_id from study_diseases"):
        found[nct]["diseases"].add(disease)
    return found


def shown_of(rows, disease, country=None):
    return [n for n, r in rows.items() if disease in r["diseases"] and r["status"] in trials.SHOWN_STATUSES
            and (country is None or country in r["countries"])]


@pytest.fixture
def made(tmp_path):
    file, pages = tmp_path / "trials.sqlite", tmp_path / "pages.sqlite"
    helper.write_trials(file)
    helper.write_pages(pages)
    return file, pages, _file_rows(file)


@pytest.fixture
def site(made, monkeypatch):
    file, pages, rows = made
    monkeypatch.setattr(version, "FINGERPRINT", "abcdef012345")
    monkeypatch.setattr(api, "_trials", trials.Trials.open(file))
    opened = disease_page.Pages.open(pages)
    monkeypatch.setattr(api, "_pages", opened)
    monkeypatch.setattr(api, "_old_search", one_search.Names.build(opened, None, None, ()))
    monkeypatch.setattr(api, "_one_search", None)
    monkeypatch.setattr(api, "_today", lambda: TODAY)
    monkeypatch.setattr(api, "_HIDDEN_TRIALS", {})
    monkeypatch.delenv(ON, raising=False)
    monkeypatch.delenv("TRIALS_PAGE_ENABLED", raising=False)
    ot_copy.forget()
    mcp_server.forget()
    trials_page.forget()
    yield rows
    trials_page.forget()
    mcp_server.forget()


def switch_on(monkeypatch):
    monkeypatch.setenv(ON, "1")
    return mcp_server.build()


def run(server, calls, raw=False):
    """(tool, arguments) calls through one in-process MCP client; the structured answers, in order."""
    async def go():
        out = []
        async with Client(server) as client:
            for name, arguments in calls:
                result = await client.call_tool(name, arguments)
                out.append(result if raw else (result.is_error, result.structured_content))
        return out
    return anyio.run(go)


def find(server, disease, **more):
    (error, answer), = run(server, [(TOOL, {"disease": disease, **more})])
    assert not error, answer
    assert answer["safety"] == SAFETY and list(answer)[:2] == ["safety", "schema"] and answer["schema"] == "1"
    return answer


def listed(server):
    async def go():
        async with Client(server) as client:
            return (await client.list_tools()).tools, client.instructions
    return anyio.run(go)


# ---------------------------------------------------------------- the switch
def test_off_by_default_five_tools_and_the_sixth_refused(site):
    assert not mcp_server.trials_tool_enabled()
    server = mcp_server.build()
    tools, _ = listed(server)
    assert [tool.name for tool in tools] == CORE
    assert list(mcp_server.TOOL_NAMES) == FIVE
    (error, answer), = run(server, [(TOOL, {"disease": "multiple sclerosis"})])
    assert error  # an unknown tool: the server says so, and no trial is served


@pytest.mark.parametrize("value", ["0", "", "no", "off", "false"])
def test_other_values_stay_off(site, monkeypatch, value):
    monkeypatch.setenv(ON, value)
    assert [tool.name for tool in listed(mcp_server.build())[0]] == CORE


@pytest.mark.parametrize("value", ["1", "true", "on", "yes", " YES "])
def test_on_values_give_six(site, monkeypatch, value):
    monkeypatch.setenv(ON, value)
    assert [tool.name for tool in listed(mcp_server.build())[0]] == CORE + [TOOL]


def test_the_five_tools_and_instructions_are_byte_for_byte_the_same_with_the_switch_on(site, monkeypatch):
    off_tools, off_instructions = listed(mcp_server.build())
    on_tools, on_instructions = listed(switch_on(monkeypatch))
    dump = lambda tool: json.dumps(tool.model_dump(mode="json", by_alias=True), sort_keys=True)  # noqa: E731
    assert [dump(t) for t in on_tools[:len(CORE)]] == [dump(t) for t in off_tools]
    assert on_instructions == off_instructions
    assert [t.name for t in on_tools] == CORE + [TOOL]


def test_other_answers_are_byte_for_byte_the_same_with_the_switch_on(site, monkeypatch):
    calls = [("moonlight_search", {"q": "multiple sclerosis"}), ("moonlight_search", {"q": "pain"}),
             ("moonlight_list_corrections", {}), ("moonlight_get_disease", {"name_or_id": "multiple sclerosis"})]
    before = [r.content[0].text for r in run(mcp_server.build(), calls, raw=True)]
    after = [r.content[0].text for r in run(switch_on(monkeypatch), calls, raw=True)]
    assert before == after


def test_the_words_of_the_five_are_not_touched():
    words = json.loads((pathlib.Path(mcp_server.WORDS_FILE)).read_text(encoding="utf-8"))
    assert [t["name"] for t in words["tools"]] == FIVE
    assert list(mcp_server.TOOLS) == FIVE and TOOL not in mcp_server.TOOLS
    assert TOOL not in mcp_server.DESCRIPTIONS


# ---------------------------------------------------------------- the answer
def test_multiple_sclerosis_the_same_trials_as_the_page(site, monkeypatch):
    rows = site
    answer = find(switch_on(monkeypatch), "multiple sclerosis")
    expected = shown_of(rows, MS)
    assert answer["count"] == len(expected) == 6
    assert (answer["recruiting"], answer["by_invitation"]) == (5, 1)
    assert answer["shown"] == "shown 6 of 6" and "cut_short" not in answer and answer["page_after"] is None
    assert answer["checked_on"] == helper.CHECKED and answer["page"] == 1
    assert answer["disease"] == {"id": MS, "name": "Multiple sclerosis",
                                 "url": disease_page.SITE + "/disease/multiple-sclerosis"}
    assert answer["url"] == disease_page.SITE + "/trials/multiple-sclerosis"
    assert answer["sources"] == [data_json.CLINICAL_TRIALS]
    assert "not advice to join" in answer["caution"] and "not a prediction" in answer["caution"]
    got = [t["nct_id"] for t in answer["trials"]]
    assert sorted(got) == sorted(expected)
    # the page's own order: recruiting first, newest start first, ties to the higher NCT number, by invitation last
    page_order = [r.nct for r in trials_page.index_for(api._trials, TODAY, 14, {}).of(MS)]
    assert got == page_order and got[-1] == helper.nct(106) and answer["trials"][-1]["status"].endswith("invitation")


def test_each_trial_has_the_ticket_fields(site, monkeypatch):
    rows = site
    answer = find(switch_on(monkeypatch), MS)  # an id works as well as a name
    by = {t["nct_id"]: t for t in answer["trials"]}
    one = by[helper.nct(101)]  # "MS trial one", phase 2, United States and France
    assert one == {"nct_id": helper.nct(101), "title": "MS trial one", "phase": "Phase 2", "start_year": 2026,
                   "status": "recruiting", "countries": ["France", "United States"],
                   "url": trials.study_url(helper.nct(101)) + trials.CONTACTS_ANCHOR,
                   "moonlight_url": disease_page.SITE + "/trials/multiple-sclerosis"}
    assert by[helper.nct(103)]["phase"] == "Phase 1/2" and by[helper.nct(104)]["phase"] == "Phase 3"
    assert by[helper.nct(106)]["status"] == "enrolling by invitation"
    assert all(t["url"].startswith("https://clinicaltrials.gov/study/NCT") for t in answer["trials"])
    for t in answer["trials"]:
        assert t["countries"] == sorted(rows[t["nct_id"]]["countries"]) and t["title"] == rows[t["nct_id"]]["title"]


def test_a_trial_with_no_phase_says_phase_not_given_and_no_year_when_no_date(site, monkeypatch):
    answer = find(switch_on(monkeypatch), "pulmonary arterial hypertension")
    by = {t["nct_id"]: t for t in answer["trials"]}
    nothing = by[helper.nct(109)]  # "PAH no phase": phases NA, no start date
    assert nothing["phase"] == "Phase not given" and nothing["start_year"] is None
    assert [t["nct_id"] for t in answer["trials"]][-1] == helper.nct(109)  # unknown dates last


def test_country_keeps_only_trials_naming_it(site, monkeypatch):
    rows = site
    server = switch_on(monkeypatch)
    answer = find(server, "multiple sclerosis", country="France")
    assert sorted(t["nct_id"] for t in answer["trials"]) == sorted(shown_of(rows, MS, "France")) and answer["count"] == 3
    assert answer["country"] == "France" and answer["url"].endswith("/trials/multiple-sclerosis/france")
    assert all(t["moonlight_url"] == answer["url"] for t in answer["trials"])
    assert find(server, "multiple sclerosis", country="france")["count"] == 3  # spelling of the capitals is forgiven


def test_zero_trials_in_a_country_is_an_answer_not_an_error(site, monkeypatch):
    answer = find(switch_on(monkeypatch), "multiple sclerosis", country="South Korea")  # the ticket's empty pair
    assert answer["count"] == 0 and answer["trials"] == [] and answer["page_after"] is None
    assert answer["note"] == "No trials are recruiting for Multiple sclerosis in South Korea. Checked on 7 December 2026."
    assert "error" not in answer


def test_zero_trials_for_a_disease(site, monkeypatch):
    answer = find(switch_on(monkeypatch), "rare thing")
    assert answer["count"] == 0 and answer["trials"] == [] and "error" not in answer
    assert answer["note"] == "No trials are recruiting for Rare thing. Checked on 7 December 2026."
    assert answer["shown"] == "shown 0 of 0" and answer["checked_on"] == helper.CHECKED


def test_a_country_no_trial_names(site, monkeypatch):
    answer = find(switch_on(monkeypatch), "multiple sclerosis", country="Narnia")
    assert answer["count"] == 0 and "error" not in answer
    assert answer["note"].startswith('No trial in the register names the country "Narnia".')


def test_no_match_says_so_and_points_to_search(site, monkeypatch):
    answer = find(switch_on(monkeypatch), "zzzz not a disease")
    assert answer["error"] == "no_match" and "moonlight_search" in answer["how_to_fix"]
    assert "trials" not in answer


def test_empty_disease_says_what_to_give(site, monkeypatch):
    answer = find(switch_on(monkeypatch), "  ")
    assert answer["error"] == "empty" and "moonlight_find_trials" in answer["message"]


def test_a_disease_with_no_listed_page_is_no_match(site, monkeypatch):
    answer = find(switch_on(monkeypatch), helper.NOPAGE)  # linked in the trials file, no page: /trials does not list it
    assert answer["error"] == "no_match"


def test_the_hide_list_is_the_pages(site, monkeypatch):
    server = switch_on(monkeypatch)
    before = find(server, "multiple sclerosis")["count"]
    monkeypatch.setattr(api, "_HIDDEN_TRIALS", {MS: frozenset({helper.nct(101).upper()})})
    trials_page.forget()
    after = find(server, "multiple sclerosis")
    assert after["count"] == before - 1 and helper.nct(101) not in [t["nct_id"] for t in after["trials"]]
    page = trials_page.index_for(api._trials, TODAY, 14, api._HIDDEN_TRIALS)
    assert [t["nct_id"] for t in after["trials"]] == [r.nct for r in page.of(MS)]


def test_a_file_checked_long_ago_is_not_shown_as_recruiting(site, monkeypatch):
    monkeypatch.setattr(api, "_today", lambda: datetime.date(2026, 12, 25))  # 18 days after the file's date
    trials_page.forget()
    answer = find(switch_on(monkeypatch), "multiple sclerosis")
    assert answer["error"] == "trials_unavailable" and "trials" not in answer


def test_no_trials_file_is_the_same_unavailable_answer(site, monkeypatch):
    monkeypatch.setattr(api, "_trials", None)
    assert find(switch_on(monkeypatch), "multiple sclerosis")["error"] == "trials_unavailable"


def test_works_when_the_trials_page_itself_is_off(site, monkeypatch):
    assert not trials_page.enabled()
    assert find(switch_on(monkeypatch), "multiple sclerosis")["count"] == 6


# ---------------------------------------------------------------- 50 a page, and reading on
def test_fifty_a_page_and_page_after_reads_on(site, monkeypatch):
    rows = site
    server = switch_on(monkeypatch)
    total = len(shown_of(rows, BREAST))
    assert total == helper.BREAST_RECRUITING == 1205
    seen, page = [], 1
    while page:
        answer = find(server, "breast cancer", page=page)
        assert answer["count"] == total and answer["page"] == page
        assert len(answer["trials"]) == (50 if page < 25 else 5)
        assert answer["shown"] == f"shown {len(answer['trials'])} of {total}"
        seen += [t["nct_id"] for t in answer["trials"]]
        assert answer["page_after"] == (page + 1 if page < 25 else None)
        if page < 25:
            assert "page " + str(page + 1) in answer["cut_short"] and str(total) in answer["cut_short"]
        page = answer["page_after"]
    assert seen == [r.nct for r in trials_page.index_for(api._trials, TODAY, 14, {}).of(BREAST)]  # newest first, no repeat
    assert len(set(seen)) == total
    starts = [rows[n]["start"] for n in seen]
    assert starts == sorted(starts, reverse=True)  # newest start first


def test_each_trial_links_the_trials_page_it_sits_on(site, monkeypatch):
    server = switch_on(monkeypatch)
    page11 = find(server, "breast cancer", page=11)  # trials 501 to 550: the second page of /trials (500 rows a page)
    assert {t["moonlight_url"] for t in page11["trials"]} == {disease_page.SITE + "/trials/breast-cancer?page=2"}
    page10 = find(server, "breast cancer", page=10)
    assert {t["moonlight_url"] for t in page10["trials"]} == {disease_page.SITE + "/trials/breast-cancer"}


def test_a_page_past_the_end_says_so(site, monkeypatch):
    answer = find(switch_on(monkeypatch), "breast cancer", page=26)
    assert answer["trials"] == [] and answer["page_after"] is None and answer["count"] == 1205
    assert "no rows from here" in answer["cut_short"]


@pytest.mark.parametrize("page", [0, -1, "2", "x", True, 1.5, None])
def test_a_bad_page_says_how_to_fix(site, monkeypatch, page):
    answer = find(switch_on(monkeypatch), "breast cancer", page=page)
    assert answer["error"] == "bad_page" and TOOL in answer["how_to_fix"] and "trials" not in answer


def test_page_two_point_zero_is_page_two(site, monkeypatch):
    assert find(switch_on(monkeypatch), "breast cancer", page=2.0)["page"] == 2


# ---------------------------------------------------------------- the size limit
def test_a_full_page_of_the_longest_trials_is_under_the_token_cap(site, monkeypatch):
    # 50 trials with 300-character titles in 120 countries each: far more than a real page, still under the cap.
    big = trials_page.Row("NCT00000001", "x" * 300, ("PHASE2",), 2026, tuple(f"Country number {n}" for n in range(120)),
                          False, "https://clinicaltrials.gov/study/NCT00000001#contacts", (MS,))
    fake = trials_page.Index("2026-12-07", [big] * 60, 60, 0, {}, frozenset(), {MS: list(range(60))}, {MS: 60})
    monkeypatch.setattr(trials_page, "index_for", lambda *a, **k: fake)
    answer = find(switch_on(monkeypatch), "multiple sclerosis")
    assert len(answer["trials"]) == 50 and answer["page_after"] == 2
    assert answer["tokens"] <= mcp_server.TOKEN_CAP
    assert answer["tokens"] > mcp_server.TOKEN_CAP * 0.4 or answer["trials"][0].get("countries_total")
    if any("countries_total" in t for t in answer["trials"]):  # trimmed countries say how many there are
        assert all(t["countries_total"] == 120 and len(t["countries"]) in (10, 0) for t in answer["trials"])


def test_a_usual_page_is_small(site, monkeypatch):
    assert find(switch_on(monkeypatch), "breast cancer")["tokens"] < 8000


# ---------------------------------------------------------------- the words
def test_the_tool_is_described_in_the_files_words(site, monkeypatch):
    tools, _ = listed(switch_on(monkeypatch))
    tool = tools[-1]
    said = mcp_server.OPTIONAL_TOOLS[TOOL]
    assert tool.name == TOOL and tool.title == said["title"] and tool.description == mcp_server.description(TOOL)
    # Ticket MCP5-A. The example stays in the description; the safety sentence is the short one at the end.
    assert said["example"] in tool.description
    assert tool.description.endswith(" For research and learning, not medical advice.")
    props = tool.input_schema["properties"]
    assert list(props) == ["disease", "country", "page"] and tool.input_schema["required"] == ["disease"]
    assert props["page"]["minimum"] == 1 and props["page"]["default"] == 1
    assert tool.annotations.read_only_hint is True
    for phrase, field in said["fields"].items():
        # Ticket MCP5-A. Field phrases moved to the output schema's field descriptions.
        assert phrase in mcp_server.definition_text(TOOL), phrase
    assert said["line"] == dict(add_page.TRIALS_TOOL)[TOOL]


def test_the_three_modules_read_one_switch_name():
    assert mcp_server.TRIALS_TOOL_SETTING == add_page.TRIALS_TOOL_SETTING == mcp_service.TRIALS_TOOL_SETTING == ON
    assert mcp_service.TRIALS_TOOL == add_page.TRIALS_TOOL[0][0] == TOOL


def test_every_field_the_description_names_is_in_the_answer(site, monkeypatch):
    answer = find(switch_on(monkeypatch), "multiple sclerosis")
    for field in mcp_server.OPTIONAL_TOOLS[TOOL]["fields"].values():
        value = answer
        for part in field.split("."):
            key, many = (part[:-2], True) if part.endswith("[]") else (part, False)
            assert key in value, field
            value = value[key][0] if many else value[key]


# ---------------------------------------------------------------- the Add page, the service page, the card, the homepage
def add_text():
    return add_page.render(fingerprint="abcdef012345")


def test_add_page_lists_the_served_tools_with_the_switch_off(site):
    """ADD4: /add follows mcp_service_tools.json, so find_trials is listed whatever this site's switch says."""
    page = add_text()
    assert "The ten tools" in page and TOOL in page and "The six tools" not in page
    assert "moonlight_get_status" in page


def test_add_page_does_not_follow_the_find_trials_switch(site, monkeypatch):
    off = add_text()
    monkeypatch.setenv(ON, "1")
    on = add_text()
    line = mcp_server.OPTIONAL_TOOLS[TOOL]["line"]
    assert f"<li><b>{TOOL}.</b> {line}</li>" in on and "The ten tools" in on
    for name, five in add_page.TOOLS:  # the five lines are word for word what they were
        assert f"<li><b>{name}.</b> {five}</li>" in off and f"<li><b>{name}.</b> {five}</li>" in on
    assert on == off


def test_service_root_redirects_to_the_add_page_and_does_not_change_with_the_trials_switch(site, monkeypatch):
    from fastapi.testclient import TestClient

    async def inner(scope, receive, send):
        if scope["type"] == "http":
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b""})

    client = TestClient(mcp_service.McpService(inner), base_url="https://mcp.moonlightclues.com",
                        follow_redirects=False)
    assert client.get("/").status_code == 301 and client.get("/").headers["location"] == mcp_service.AGENTS_PAGE
    monkeypatch.setenv(ON, "1")
    assert client.get("/").status_code == 301 and client.get("/").headers["location"] == mcp_service.AGENTS_PAGE


def test_server_card_and_catalog_do_not_change(site, monkeypatch):
    client = TestClient(api.app, follow_redirects=False)
    paths = ("/.well-known/mcp/server-card.json", "/.well-known/mcp.json", "/.well-known/mcp-server",
             "/.well-known/ai-catalog.json")
    before = [client.get(p).content for p in paths]
    monkeypatch.setenv(ON, "1")
    assert [client.get(p).content for p in paths] == before
    assert TOOL.encode() not in b"".join(before)


def test_homepage_is_byte_for_byte_the_same(site, monkeypatch):
    client = TestClient(api.app, follow_redirects=False)
    paths = ("/", "/trials", "/diseases", "/corrections")
    before = [(client.get(p).status_code, client.get(p).content) for p in paths]
    monkeypatch.setenv(ON, "1")
    after = [(client.get(p).status_code, client.get(p).content) for p in paths]
    assert after == before
