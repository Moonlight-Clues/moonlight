"""Ticket MCPFIT1. The 20,000 limit is measured on the text a client receives.

The MCP server sends each answer indented, about half as long again as the compact form the .json routes send.
"tokens" was counted on the compact form, so an answer that said 18,890 went out as 83,759 bytes (27,920 by
TOKEN_METHOD) and clients cut it part way.

    1. The four pages a reviewer named, section new_clues, detail full, limit 200: under the cap as received, and
       next_cursor reads every row, once each. Their whole answers are the 26.12 build's own
       (tests/fixtures/mcpfit1/named_pages.json.xz, made from pages.sqlite and the Open Targets copy).
    2. The ten tools: the largest answer the small 26.12 site can give is under the cap as received, says its
       received size in "tokens" and is JSON.
    3. An answer already under the cap keeps every row.

No network. The received text is result.content[0].text from an in-process MCP client.
"""

import json
import lzma
import pathlib
import sys

import anyio
import pytest
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_mcp_server_ag3 as ag3  # noqa: E402  (AG3's small site; its tests are not collected here)
from test_mcp_server_ag3 import built  # noqa: E402,F401  (the fixture)

from moonlight import api, data_json, fetch, mcp_server, protein_page, trials_page  # noqa: E402

pytestmark = ag3.helper.MARKS
CAP = 20000
FIXTURE = pathlib.Path(__file__).resolve().parent / "fixtures" / "mcpfit1" / "named_pages.json.xz"
NAMED = json.loads(lzma.decompress(FIXTURE.read_bytes()))
SWITCHES = ("MCP_TRIALS_TOOL_ENABLED", "MCP_TRIAL_DETAIL_ENABLED", "MCP_CLAIM_CHECK_ENABLED", "MCP_SHAPE_VIEW_ENABLED",
            "DESCRIPTION_CREDITS_ENABLED", "SCIENTIST_VIEW_ENABLED")
TEN = ["moonlight_search", "moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein",
       "moonlight_list_corrections", "moonlight_get_status", "moonlight_find_trials", "moonlight_get_trial",
       "moonlight_check_claim", "moonlight_show_protein_shape"]


def size(text):
    """TOKEN_METHOD, worked out here on the received text: UTF-8 bytes divided by 3, rounded up."""
    return -(-len(text.encode("utf-8")) // 3)


@pytest.fixture
def server(built, monkeypatch):
    ag3._site(built, monkeypatch)
    monkeypatch.setattr(fetch, "_post_json", ag3.P4.answer_from_copy)  # New clues, from the pinned copy
    monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(protein_page.SHAPE_IDS_FILE))
    for name in SWITCHES:
        monkeypatch.setenv(name, "1")
    yield mcp_server.build()
    ag3.ot_copy.forget()
    mcp_server.forget()
    trials_page.forget()
    api.forget_answers()
    monkeypatch.undo()
    mcp_server.refresh()


def received(made, calls):
    """[(the text, the answer read from it)] for each (tool, arguments), checked against the cap and its own count."""
    async def go():
        async with Client(made) as client:
            return [await client.call_tool(tool, arguments) for tool, arguments in calls]
    out = []
    for (tool, arguments), result in zip(calls, anyio.run(go), strict=True):
        assert not result.is_error, (tool, arguments, result.content)
        text = result.content[0].text
        answer = json.loads(text)
        assert size(text) <= CAP, (tool, arguments, size(text))
        assert text == mcp_server.received_text(answer), (tool, arguments)  # what is measured is what is sent
        if "error" not in answer:
            assert answer["tokens"] == size(text), (tool, arguments)
            assert answer["token_method"] == data_json.TOKEN_METHOD
        out.append((text, answer))
    return out


# ------------------------------------------------------------------ 1. the four named pages

@pytest.mark.parametrize("disease_id", sorted(NAMED))
def test_a_named_page_fits_as_received_and_reads_to_its_last_clue(server, monkeypatch, disease_id):
    page = NAMED[disease_id]
    monkeypatch.setattr(mcp_server, "_disease_slug", lambda text: page["slug"])
    monkeypatch.setattr(api._pages, "by_slug", lambda slug: {"id": disease_id, "slug": slug, "name": page["name"]})
    monkeypatch.setattr(api, "_copy_clues", lambda _id: None)
    monkeypatch.setattr(data_json, "disease_answer", lambda *a, **k: json.loads(json.dumps(page["answer"])))
    whole = page["answer"]["tabs"]["new_clues"]["rows"]
    rows, cursor = [], ""
    while True:
        (_text, answer), = received(server, [("moonlight_get_disease", {
            "name_or_id": page["name"], "section": "new_clues", "detail": "full", "cursor": cursor, "limit": 200})])
        tab = answer["tabs"]["new_clues"]
        assert tab["rows"] and tab["rows_total"] == len(whole)
        rows += tab["rows"]
        cursor = tab["next_cursor"]
        assert ("cut_short" in tab) == (len(tab["rows"]) < len(whole))
        if cursor is None:
            break
        assert cursor == str(len(rows))
    assert rows == whole


def test_the_reviewers_page_was_over_as_received_when_counted_compact():
    """The fault itself: hypokalemic periodic paralysis, all 109 clues in one answer."""
    answer = data_json.shaped(NAMED["MONDO_0008223"]["answer"], "new_clues", "full", "", 200)
    assert len(answer["tabs"]["new_clues"]["rows"]) == 109 and answer["tokens"] <= CAP  # the .json route's own count
    assert size(mcp_server.received_text(answer)) > CAP


# ------------------------------------------------------------------ 2. the ten tools

def _largest(built):
    """Calls whose answers are the largest this site can give, for each tool."""
    pages = ag3.rows_of(built, "pages", "select slug from page where slug is not null order by slug")
    medicines = ag3.rows_of(built, "medicines", "select slug from medicine where page = 'full' order by slug limit 40")
    proteins = ag3.rows_of(built, "proteins", "select slug from protein order by slug")
    calls = [("moonlight_search", {"q": q}) for q in ("disease", "cancer", "a", "arthritis", "insulin")]
    calls += [("moonlight_get_disease", {"name_or_id": slug, "section": section, "detail": "full", "limit": 200})
              for slug, in pages for section in ("approved", "in_trials", "new_clues")]
    calls += [("moonlight_get_medicine", {"name": slug, "section": section, "detail": "full", "limit": 200})
              for slug, in medicines for section in ("approved", "in_trials", "new_clues")]
    calls += [("moonlight_get_protein", {"symbol": slug, "section": section, "detail": "full", "limit": 200})
              for slug, in proteins for section in ("", "science")]
    calls += [("moonlight_list_corrections", {"limit": 200, "cursor": cursor}) for cursor in ("", "100", "300")]
    calls += [("moonlight_get_status", {})]
    calls += [("moonlight_find_trials", {"disease": slug}) for slug, in pages]
    calls += [("moonlight_show_protein_shape", {"symbol": slug}) for slug, in proteins[:40]]
    return calls


def test_the_largest_answer_of_every_tool_fits_as_received(server, built, monkeypatch):
    assert {tool.name for tool in server._tool_manager.list_tools()} == set(TEN)
    # A trial in every country and linked to every page, with long names; and a page of 50 trials in 120 countries.
    ids = [row for row, in ag3.rows_of(built, "pages", "select id from page where slug is not null order by id")]
    countries = [f"Country number {n}" for n in range(200)]
    one = {"nct_id": "NCT00000001", "title": "é" * 300, "overall_status": "RECRUITING", "phases": ["PHASE2"],
           "start_date": "2026-01", "completion_date": "2027-01", "countries": countries,
           "interventions": ["x" * 200] * 20, "disease_ids": ids * 60}

    class File:
        checked = "2026-12-07"

        def read_one(self, _nct):
            return json.loads(json.dumps(one))
    row = trials_page.Row("NCT00000001", "é" * 300, ("PHASE2",), 2026, tuple(countries[:120]), False,
                          "https://clinicaltrials.gov/study/NCT00000001#contacts", tuple(ids))
    index = trials_page.Index("2026-12-07", [row] * 60, 60, 0, {}, frozenset(), {i: list(range(60)) for i in ids},
                              {i: 60 for i in ids})
    monkeypatch.setattr(trials_page, "index_for", lambda *a, **k: index)
    monkeypatch.setattr(api, "_listed_for_trials", lambda: {i: ("asthma", "Asthma") for i in ids})
    # Every medicine shown in trials for asthma, checked as a claim: the largest is a claim with trials and hand rows.
    asthma = data_json.disease_answer(api._pages.by_slug("asthma"), None, {}, "")
    pairs = [r["id"] for r in asthma["tabs"]["in_trials"]["rows"][:40]] + \
            [r["id"] for r in asthma["tabs"]["approved"]["rows"][:40]]
    calls = _largest(built) + [("moonlight_check_claim", {"medicine": m, "disease": "asthma"}) for m in pairs]
    got = received(server, calls)
    monkeypatch.setattr(api, "_trials", File())
    calls += [("moonlight_get_trial", {"nct_id": "NCT00000001"})]
    got += received(server, calls[-1:])
    largest = {}
    for (tool, _arguments), (text, answer) in zip(calls, got, strict=True):
        if "error" not in answer:
            largest[tool] = max(largest.get(tool, 0), size(text))
    assert set(largest) == set(TEN)  # every tool gave a real answer
    # The long lists really reached the cap, so the cut was tried and not only the small answers.
    for tool in ("moonlight_get_disease", "moonlight_list_corrections", "moonlight_get_trial"):
        assert largest[tool] > CAP * 0.6, (tool, largest)


# ------------------------------------------------------------------ 3. what must not change

def test_an_answer_under_the_cap_as_received_keeps_every_row(server, monkeypatch):
    """Malignant hyperthermia (75 clues) and Alport syndrome (50): 19,302 and 13,621 as received, under the cap."""
    for disease_id, count in (("MONDO_0018493", 75), ("MONDO_0018965", 50)):
        whole = NAMED[disease_id]["answer"]
        with mcp_server._measured():
            now = data_json.shaped(whole, "new_clues", "full", "", 200)
        then = data_json.shaped(whole, "new_clues", "full", "", 200)
        assert len(now["tabs"]["new_clues"]["rows"]) == count
        assert {k: v for k, v in now.items() if k != "tokens"} == {k: v for k, v in then.items() if k != "tokens"}


def test_the_json_routes_still_count_the_text_they_send():
    whole = NAMED["MONDO_0018965"]["answer"]
    with mcp_server._measured():
        pass
    answer = data_json.shaped(whole, "new_clues", "full", "", 200)
    assert answer["tokens"] == data_json.token_count(data_json.body_of(answer))


def test_moved_from_and_the_orphanet_statement_are_counted_before_the_rows_are_cut(monkeypatch):
    """Both are put on the answer after its rows are cut, so the cut has to leave room for them."""
    monkeypatch.setattr(mcp_server.description_credits, "attach", lambda a: {**a, "orphanet_statement": "x" * 900})
    whole = NAMED["MONDO_0008223"]["answer"]
    with mcp_server._measured("MONDO_0000001"):
        answer = data_json.shaped(whole, "new_clues", "full", "", 200)
    sent = {**answer, "moved_from": "MONDO_0000001", "orphanet_statement": "x" * 900}
    assert answer["tokens"] == size(mcp_server.received_text(sent)) <= CAP
