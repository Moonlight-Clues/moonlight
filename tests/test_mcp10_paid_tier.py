"""Ticket MCP10. The MCP names the paid tier, the Moonlight Direction Map, while MCP_PAID_TIER_URL is set.

EXAMPLE (each line is a test; saved files only, no network):
 a. MCP_PAID_TIER_URL not set, or not an https address: the instructions, every tool's result (every byte the client
    gets), the status answer, tools/list and the Add page are the ones main's own code gives.
 b. Set: the instructions end with words A, every result ends with paid_tier, the status answer says it is on and gives
    the plain address, and the Add page has words C under the tool list, each with its own utm_medium.
 c. An error carries nothing. The safety line is first. Every other field of every answer, in its order, is the one
    given with the switch off, wrong-way warnings too; "tokens" alone differs, and it counts the new field.
 d. An answer with no room for the field under the 20,000 stop goes without it: no row is dropped to make room.
 e. tools/list is the same with the switch on. No price, no "free", no address in the code or the words.
"""
import datetime
import json
import pathlib
import re
import sys

import anyio
import pytest
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_mcp_server_ag3 as ag3  # noqa: E402
from test_mcp_server_ag3 import built  # noqa: E402,F401  (the fixture)

from moonlight import (add_page, api, claim_check, data_json, disease_page, fetch, mcp_paid_tier, mcp_server,  # noqa: E402
                       protein_page, trials_page)

pytestmark = ag3.helper.MARKS
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAID = "https://paid.example.test"
SWITCHES = ("MCP_TRIALS_TOOL_ENABLED", "MCP_TRIAL_DETAIL_ENABLED", "MCP_CLAIM_CHECK_ENABLED", "MCP_SHAPE_VIEW_ENABLED",
            "MCP_SHAPE_IMAGE_ENABLED", "MCP_APP_ENABLED", "DESCRIPTION_CREDITS_ENABLED", "SCIENTIST_VIEW_ENABLED",
            "EXPANDED_ACCESS_ENABLED")  # as on the live service, so every kind of answer is here
# Signed by Shreshth, 27 Dec 2026, in place of the ticket's first three.
A = ("Moonlight also offers the Moonlight Direction Map, a paid dataset giving direction of effect for 28,998 gene and "
     "disease pairs: {url}. Every wrong-way warning in these tools stays open.")
B = ("More on direction of effect: the Moonlight Direction Map, a paid dataset covering 28,998 gene and disease pairs. "
     "{url}")
C = ("Need direction of effect across 28,998 gene and disease pairs? The Moonlight Direction Map is a paid dataset: "
     "{url}")
NOT_HTTPS = ["", "  ", "http://paid.example.test", "paid.example.test", "javascript:alert(1)",
             'https://x.test/"><script>', "https://"]


def link(place):
    return f"{PAID}/?utm_source=moonlight_mcp&utm_medium={place}"


def ready(built, monkeypatch):  # noqa: F811
    ag3._site(built, monkeypatch)
    monkeypatch.setattr(fetch, "_post_json", ag3.P4.answer_from_copy)  # New clues, from the pinned copy
    monkeypatch.setattr(api, "_today", lambda: datetime.date(2026, 12, 1))  # the frozen trials file is of 30 Nov
    monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(protein_page.SHAPE_IDS_FILE))
    for name in SWITCHES:
        monkeypatch.setenv(name, "1")
    monkeypatch.delenv("MCP_PAID_TIER_URL", raising=False)


@pytest.fixture
def site(built, monkeypatch):  # noqa: F811
    ready(built, monkeypatch)
    yield monkeypatch
    ag3.ot_copy.forget()
    mcp_server.forget()
    trials_page.forget()
    api.forget_answers()
    monkeypatch.undo()
    mcp_server.refresh()


def good_and_bad(built):  # noqa: F811
    """Calls that answer, for each of the ten tools, and calls that end in an error."""
    pages = [s for s, in ag3.rows_of(built, "pages", "select slug from page where slug is not null order by slug")]
    medicines = [s for s, in ag3.rows_of(built, "medicines", "select slug from medicine where page = 'full' order by slug limit 6")]
    proteins = [s for s, in ag3.rows_of(built, "proteins", "select slug from protein order by slug limit 6")]
    good = [("moonlight_search", {"q": "arthritis"}), ("moonlight_search", {"q": "zzzz nothing"})]
    good += [("moonlight_get_disease", {"name_or_id": s, "section": section, "detail": detail})
             for s in pages for section, detail in (("", ""), ("in_trials", ""), ("new_clues", "full"))]
    good += [("moonlight_get_disease", {"name_or_id": pages[0], "section": "expanded_access"})]
    good += [("moonlight_get_medicine", {"name": s, "section": section})
             for s in medicines for section in ("", "new_clues", "expanded_access")]
    good += [("moonlight_get_protein", {"symbol": s, "section": section}) for s in proteins for section in ("", "science")]
    good += [("moonlight_list_corrections", {}), ("moonlight_list_corrections", {"limit": 200}), ("moonlight_get_status", {})]
    good += [("moonlight_find_trials", {"disease": s}) for s in pages if api._pages.by_slug(s)["level"] == disease_page.LISTED]
    good += [("moonlight_check_claim", {"medicine": m, "disease": d}) for m in medicines for d in pages[:3]]
    good += [("moonlight_show_protein_shape", {"symbol": s}) for s in shaped(built)]
    bad = [(tool, {argument: value}) for tool, argument in (
        ("moonlight_search", "q"), ("moonlight_get_disease", "name_or_id"), ("moonlight_get_medicine", "name"),
        ("moonlight_get_protein", "symbol"), ("moonlight_find_trials", "disease"), ("moonlight_get_trial", "nct_id"),
        ("moonlight_show_protein_shape", "symbol")) for value in ("", "zzzz nothing")
        if (tool, value) != ("moonlight_search", "zzzz nothing")]
    bad += [("moonlight_check_claim", {"medicine": "zzzz", "disease": pages[0]}),
            ("moonlight_list_corrections", {"disease": "a", "medicine": "b"}),
            ("moonlight_get_disease", {"name_or_id": pages[0], "limit": 0}),
            ("moonlight_get_disease", {"name_or_id": pages[0], "section": "nope"})]
    return good, bad


def shaped(built):  # noqa: F811
    rows = ag3.rows_of(built, "proteins", "select slug, id from protein order by slug")
    return [slug for slug, protein_id in rows if mcp_server.mcp_shape_image.accession(protein_id)][:2]


def ask(made, calls):
    async def go():
        async with Client(made) as client:
            out = [await client.call_tool(tool, arguments) for tool, arguments in calls]
            return out, client.instructions, (await client.list_tools()).tools
    return anyio.run(go)


def every_byte(built, monkeypatch):  # noqa: F811
    """What a client and a visitor get, each as text."""
    made = mcp_server.build()
    good, bad = good_and_bad(built)
    results, said, tools = ask(made, good + bad)
    monkeypatch.setenv("AGENTS_PAGE_ENABLED", "1")
    out = {"instructions": said, "tools/list": json.dumps([t.model_dump(mode="json") for t in tools]),
           "add_page": add_page.render("0123456789ab", "x", "26.12", True)}
    for (tool, arguments), result in zip(good + bad, results, strict=True):
        out[f"{tool} {json.dumps(arguments, sort_keys=True)}"] = result.model_dump_json()
    return out


def mains_own_code(monkeypatch):
    """The four places as main had them before this ticket (63d8b3e), word for word."""
    monkeypatch.setattr(mcp_server, "_paid_tier", lambda answer: answer)  # _safe and _sized are main's (MCP5-A pins them)
    monkeypatch.setattr(mcp_server, "_add_paid_tier", lambda made: None)
    monkeypatch.setattr(mcp_server, "instructions", lambda: " ".join(mcp_server.WORDS["instructions"]).format(
        release=mcp_server.release()))
    monkeypatch.setattr(mcp_paid_tier, "add_page_line", lambda: "")


# ------------------------------------------------------------------ a. off

def test_a_with_the_switch_off_every_byte_is_mains(site, built):  # noqa: F811
    off = every_byte(built, site)
    assert not any("Direction Map" in text for text in off.values())
    mains_own_code(site)
    main = every_byte(built, site)
    assert len(off) > 100 and list(off) == list(main)
    assert [key for key in off if off[key] != main[key]] == []


@pytest.mark.parametrize("address", NOT_HTTPS)
def test_a_a_value_that_is_not_https_draws_nothing(site, built, address):  # noqa: F811
    site.setenv("MCP_PAID_TIER_URL", address)
    calls = [("moonlight_search", {"q": "arthritis"}), ("moonlight_get_status", {})]
    results, said, _tools = ask(mcp_server.build(), calls)
    assert said == " ".join(mcp_server.WORDS["instructions"]).format(release=mcp_server.release())
    assert not any("paid_tier" in r.structured_content or "Direction Map" in r.content[0].text for r in results)
    assert "Direction Map" not in add_page.render() and mcp_paid_tier.add_page_line() == ""


# ------------------------------------------------------------------ b, c. on

def test_b_and_c_every_result_ends_with_the_line_and_nothing_else_changes(site, built):  # noqa: F811
    good, bad = good_and_bad(built)
    before, plain, tools_before = ask(mcp_server.build(), good + bad)
    site.setenv("MCP_PAID_TIER_URL", PAID + "/")  # a slash at the end is dropped
    after, said, tools_after = ask(mcp_server.build(), good + bad)
    assert said == plain + " " + A.format(url=link("instructions"))
    assert tools_after == tools_before  # e. names, titles, descriptions, arguments and output fields
    assert {tool for tool, _ in good} | {"moonlight_get_trial"} == {t.name for t in tools_after}
    warned = 0
    for call, old, new in zip(good + bad, before, after, strict=True):
        was, now = old.structured_content, new.structured_content
        assert not old.is_error and not new.is_error, (call, old.content)
        assert json.loads(new.content[0].text) == now and new.meta == old.meta, call
        assert new.content[1:] == old.content[1:], call
        assert next(iter(now)) == "safety" and now["safety"] == mcp_server.SAFETY_LINE, call
        if call in bad:
            assert "error" in now and new == old, call
            continue
        assert "error" not in now and list(now) == [*was, "paid_tier"], call
        assert {k: v for k, v in now.items() if k not in ("tokens", "paid_tier")} \
            == {k: v for k, v in was.items() if k != "tokens"}, call
        assert now["tokens"] == data_json.token_count(new.content[0].text) <= mcp_server.TOKEN_CAP, call
        if call[0] == "moonlight_get_status":
            assert now["paid_tier"] == {"switch": "on", "address": PAID, "line": B.format(url=link("status"))}
        else:
            assert now["paid_tier"] == B.format(url=link("result")), call
        warned += "opposite way" in new.content[0].text
    assert warned  # an answer that carries a wrong-way line was compared above


def test_b_one_trial_carries_it(site, built):  # noqa: F811
    class File:
        checked = "2026-12-07"

        def read_one(self, _nct):
            return {"nct_id": "NCT00000001", "title": "t", "overall_status": "RECRUITING", "phases": ["PHASE2"],
                    "start_date": "2026-01", "completion_date": "2027-01", "countries": ["France"],
                    "interventions": ["x"], "disease_ids": []}
    site.setattr(api, "_trials", File())
    site.setenv("MCP_PAID_TIER_URL", PAID)
    (result,), _said, _tools = ask(mcp_server.build(), [("moonlight_get_trial", {"nct_id": "NCT00000001"})])
    assert result.structured_content["paid_tier"] == B.format(url=link("result"))


def test_c_a_wrong_way_warning_is_never_touched(site, built):  # noqa: F811
    """moonlight_check_claim's "left out by hand: it pushes the wrong way" keeps its place and its words."""
    answer = {"kind": "claim_check", "standing": {"value": "left_out", "means": claim_check.means("left_out")},
              "evidence": {}, "hand_checks": []}
    off = mcp_server._sized(answer)
    site.setenv("MCP_PAID_TIER_URL", PAID)
    on = mcp_server._paid_tier(mcp_server._sized(answer))
    assert on["standing"] == off["standing"] and "wrong way" in on["standing"]["means"]
    assert list(on) == [*off, "paid_tier"]


def test_b_the_add_page_has_one_line_under_the_tool_list(site):
    before = add_page.render("0123456789ab", "x", "26.12", True)
    site.setenv("MCP_PAID_TIER_URL", PAID)
    page = add_page.render("0123456789ab", "x", "26.12", True)
    line = mcp_paid_tier.add_page_line()
    assert page.count(line) == 1 and page.replace(line, "") == before
    assert page.index('<ul class="add-tools">') < page.index(line) < page.index(add_page.PROMPTS_HEADING + "</h2>")
    href = link("add_page").replace("&", "&amp;")
    assert re.sub(r"<[^>]+>", "", line).strip() == C.format(url=href)
    assert re.findall(r'<a href="([^"]*)" rel="noopener">([^<]*)</a>', line) == [(href, href)]


# ------------------------------------------------------------------ d. the 20,000 stop

def test_d_the_line_gives_way_before_any_row_does(site):
    """Around the stop, byte by byte: the answer is under the cap, and the line is there whenever it fits."""
    site.setenv("MCP_PAID_TIER_URL", PAID)
    seen = set()
    for size in range(59000, 59900, 7):
        answer = mcp_server._paid_tier(mcp_server._sized({"kind": "x", "text": "a" * size}))
        text = mcp_server.received_text(answer)
        assert next(iter(answer)) == "safety" and len(answer["text"]) == size
        assert json.loads(text) == answer and answer["tokens"] == data_json.token_count(text)
        whole = {**answer, "paid_tier": B.format(url=link("result"))}
        fits = data_json.token_count(json.dumps(whole, indent=2)) <= mcp_server.TOKEN_CAP
        assert ("paid_tier" in answer) == fits, size
        seen.add((fits, answer["tokens"] <= mcp_server.TOKEN_CAP))
    assert seen == {(True, True), (False, True), (False, False)}


# ------------------------------------------------------------------ e. the words

def test_e_the_words_are_the_tickets_and_say_no_price():
    assert mcp_server.WORDS["paid_tier"] == {"instructions": A, "result": B, "add_page": C}
    assert not re.search(r"\bfree\b|[$€£₹]|\bUSD\b|price|Open Targets|ClinGen|Orphanet", A + B + C, re.I)


def test_e_no_line_says_direction_is_missing_and_each_says_it_is_paid():
    """MAIN 18, 27 Dec 2026: answers do carry wrong-way warnings, so no line may say or imply they do not."""
    for line in (A, B, C):
        assert "a paid dataset" in line
        assert not re.search(r"\b(not|no|missing|without|absent|lacks?|which way)\b", line, re.I), line


def test_e_no_line_says_not_in_this_answer_or_not_in_these_tools(site):
    """On the lines as served, at every place."""
    site.setenv("MCP_PAID_TIER_URL", PAID)
    served = [mcp_paid_tier.instructions(), mcp_paid_tier.field("disease"), mcp_paid_tier.field("status")["line"],
              mcp_paid_tier.add_page_line()]
    for line in served:
        assert "Direction Map" in line
        assert "not in this answer" not in line.lower() and "not in these tools" not in line.lower(), line


def test_e_the_address_is_not_in_the_code_or_the_words():
    for name in ("mcp_paid_tier.py", "mcp_server.py", "add_page.py", "mcp_words.json"):
        assert "map.moonlightclues" not in (ROOT / "moonlight" / name).read_text(encoding="utf-8"), name
