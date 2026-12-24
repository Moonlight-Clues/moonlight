"""Ticket AG3e. Smaller first answers from the MCP: a limit on the rows of each list, 25 unless given.

1. The four list tools (get_disease, get_medicine, get_protein, list_corrections) take limit, a whole number from
   1 to 200, default 25; any other value answers bad_argument with how_to_fix. The 20,000-token cap still applies.
2. moonlight_search keeps its 25 of each kind.
3. Each tool's description ends with one example call, on one line.
4. Each get tool's description names the codes its "error" field can hold.
5. The site's .json routes are byte for byte what they were before AG3e (tests/fixtures/ag3e, recorded on main
   before the change), and take no limit.

The small 26.12 site of tests/med3/helper.py, as AG3's tests; no network.
"""

import hashlib
import json
import pathlib
import re
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import corr2a_restore  # ticket CORR2a: put back the old Source record links
import group1_restore  # ticket GROUP1: put back the old proteins count sentence
import link1_restore  # ticket LINK1: put back the old ?tab= addresses and the links to noindex pages
import src2_restore  # ticket SRC2: draw with main's sources (the only thing SRC2 changed in a route)
import test_mcp_server_ag3 as ag3  # noqa: E402  (AG3's small site and client; its tests are not collected here)
from test_mcp_server_ag3 import built, site  # noqa: E402,F401  (the fixtures)

from moonlight import corrections_page, data_json, mcp_server  # noqa: E402

pytestmark = ag3.helper.MARKS

ROOT = pathlib.Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "ag3e" / "json_routes_before.json"
SHEET = ROOT / "docs" / "ag3e" / "SHEET_AG3E.md"
WORDS = ag3.WORDS
call, rows_of, route = ag3.call, ag3.rows_of, ag3.route
LISTS = ("moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein", "moonlight_list_corrections")
GETS = {"moonlight_get_disease": "name_or_id", "moonlight_get_medicine": "name", "moonlight_get_protein": "symbol"}
# MAIN 9 (option A): a first plain answer far below the old 20,000. 25 rows a list measured asthma 6,192 and
# breast cancer 6,357 on this cut, so a disease is held under 6,500; corrections (2,265) under 6,000.
FIRST_DISEASE_MOST = 6500  # tokens
FIRST_CORRECTIONS_MOST = 6000  # tokens


def ask(tool_name, **arguments):
    return call([(tool_name, arguments)])[0]


def raw(tool_name, **arguments):
    return call([(tool_name, arguments)], raw=True)[0]


def first_of(built, kind):
    sql = {"medicine": "select slug from medicine where page = 'full' order by slug",
           "protein": "select slug from protein order by slug"}[kind]
    return rows_of(built, kind + "s", sql)[0][0]


def check_tab(name, tab, limit):
    rows, total, start = tab["rows"], tab["rows_total"], int(tab["cursor"])
    assert len(rows) == min(limit, max(0, total - start)), (name, len(rows), limit, total)
    assert tab["shown"] == f"shown {len(rows)} of {total}", name
    after = start + len(rows)
    assert tab["next_cursor"] == (str(after) if after < total else None), name
    assert ("cut_short" in tab) == (not (start == 0 and after == total)), name


def served_tokens(answer):
    """The answer's size counted on the JSON the tool served (the way tokens counts itself)."""
    return data_json.token_count(json.dumps(answer, ensure_ascii=False, separators=(",", ":")))


# ------------------------------------------------------------------ 1. the default, 25

def test_the_default_gives_25_rows_a_list_with_shown_and_cut_short(site):
    asthma = ask("moonlight_get_disease", name_or_id="asthma")
    assert list(asthma["tabs"]) == ["approved"]  # MCP2: no section is the counts and the Approved list
    tabs = {**asthma["tabs"], **ask("moonlight_get_disease", name_or_id="asthma", section="in_trials")["tabs"]}
    assert tabs["approved"]["rows_total"] > 25 and tabs["in_trials"]["rows_total"] > 25
    for name, tab in tabs.items():
        if tab is not None:
            check_tab(name, tab, 25)
    approved = asthma["tabs"]["approved"]
    assert approved["shown"] == f"shown 25 of {approved['rows_total']}"
    assert approved["cut_short"] == data_json.CUT_SHORT.format(
        first=1, last=25, total=approved["rows_total"],
        again=data_json.AGAIN_TAB.format(section="approved", cursor=25))
    every = corrections_page.rows()
    first = ask("moonlight_list_corrections")
    assert len(first["rows"]) == 25 and first["next_cursor"] == "25" and first["rows_total"] == len(every)
    assert first["shown"] == f"shown 25 of {len(every)}"
    assert first["cut_short"] == data_json.CUT_SHORT.format(
        first=1, last=25, total=len(every), again=WORDS["reading_on"]["again_corrections"].format(cursor=25))


def test_the_default_is_25_for_a_medicine_and_a_protein_too(site, built):
    for tool, argument, kind in (("moonlight_get_medicine", "name", "medicine"),
                                 ("moonlight_get_protein", "symbol", "protein")):
        got = ask(tool, **{argument: first_of(built, kind)})
        for name, tab in got["tabs"].items():
            if tab is not None:
                check_tab(name, tab, 25)


def test_a_list_shorter_than_the_limit_is_whole_and_not_cut_short(site):
    fits = ask("moonlight_get_disease", name_or_id="cushing-syndrome")  # 8 approved, 6 in trials on this cut
    for name, tab in fits["tabs"].items():
        if tab is not None:
            assert tab["rows_total"] <= 25 and len(tab["rows"]) == tab["rows_total"], name
            assert tab["next_cursor"] is None and "cut_short" not in tab, name


# ------------------------------------------------------------------ 1. limit 5 and limit 200

def test_limit_5_gives_5_rows_a_list(site, built):
    asthma = ask("moonlight_get_disease", name_or_id="asthma", limit=5)
    for name, tab in asthma["tabs"].items():
        if tab is not None:
            check_tab(name, tab, 5)
    one = ask("moonlight_get_disease", name_or_id="asthma", section="in_trials", limit=5, cursor="5")
    tab = one["tabs"]["in_trials"]
    assert tab["cursor"] == "5" and tab["next_cursor"] == "10" and len(tab["rows"]) == 5
    corrections = ask("moonlight_list_corrections", limit=5)
    assert len(corrections["rows"]) == 5 and corrections["next_cursor"] == "5"
    assert corrections["shown"] == f"shown 5 of {corrections['rows_total']}"
    for tool, argument, kind in (("moonlight_get_medicine", "name", "medicine"),
                                 ("moonlight_get_protein", "symbol", "protein")):
        got = ask(tool, **{argument: first_of(built, kind)}, limit=5)
        for name, tab in got["tabs"].items():
            if tab is not None:
                check_tab(name, tab, 5)


def test_limit_200_is_the_json_routes_own_answer_and_stays_under_the_cap(site, built):
    # MCP2: no section is the Approved list only; the cut list, In trials, is asked for by its section.
    _status, want = route(site, "/disease/asthma.json?section=in_trials")
    got = ask("moonlight_get_disease", name_or_id="asthma", section="in_trials", limit=200)
    assert ag3.same_as_route(got, want)  # MCPFIT1: the MCP's longer text is cut at an earlier row
    assert got["tabs"]["in_trials"]["rows_total"] > len(got["tabs"]["in_trials"]["rows"]) > 25  # the cap cut it
    assert got["tokens"] <= data_json.TOKEN_CAP
    medicine = first_of(built, "medicine")
    _status, want = ag3.default_route(site, f"/medicine/{medicine}.json")
    assert ag3.plain(ask("moonlight_get_medicine", name=medicine, limit=200)) == ag3.plain(want)
    protein = first_of(built, "protein")
    _status, want = route(site, f"/protein/{protein}.json?detail=full")
    assert ag3.same_as_route(ask("moonlight_get_protein", symbol=protein, limit=200), want)
    corrections = ask("moonlight_list_corrections", limit=200)
    assert 25 < len(corrections["rows"]) <= 200 and corrections["tokens"] <= data_json.TOKEN_CAP
    assert corrections["shown"] == f"shown {len(corrections['rows'])} of {corrections['rows_total']}"


# ------------------------------------------------------------------ 1. any other value

@pytest.mark.parametrize("bad", [0, 201, "x", -1, "25", 2.5, True, None])
def test_any_other_limit_answers_bad_argument_with_how_to_fix(site, built, bad):
    for tool in LISTS:
        arguments = {"limit": bad}
        if tool in GETS:
            arguments[GETS[tool]] = "asthma" if tool == "moonlight_get_disease" else first_of(
                built, tool.rsplit("_", 1)[1])
        got = raw(tool, **arguments)
        assert list(got)[:2] == ["safety", "schema"], (tool, bad)
        assert got["error"] == "bad_argument", (tool, bad, got)
        assert got["message"] == WORDS["errors"]["bad_limit"]["message"].format(typed=json.dumps(bad)), (tool, bad)
        assert got["how_to_fix"] == WORDS["errors"]["bad_limit"]["how_to_fix"].format(tool=tool), (tool, bad)
        assert "1 to 200" in got["how_to_fix"] and tool in got["how_to_fix"]


def test_a_whole_number_sent_as_a_float_is_taken(site):
    assert len(ask("moonlight_list_corrections", limit=7.0)["rows"]) == 7


# ------------------------------------------------------------------ 1. a cursor walk at limit 25

def walk(tool, take, **arguments):
    seen, cursor, parts = [], "", 0
    while True:
        got = ask(tool, **arguments, cursor=cursor) if cursor else ask(tool, **arguments)
        rows, after = take(got)
        assert len(rows) <= 25
        seen += rows
        parts += 1
        if after is None:
            return seen, parts
        assert int(after) == len(seen)  # next_cursor goes on from the last row shown
        cursor = after


def test_a_cursor_walk_at_25_reads_asthmas_in_trials_once_each_and_ends_with_null(site):
    def take(got):
        tab = got["tabs"]["in_trials"]
        return [(row["id"], row["box"]) for row in tab["rows"]], tab["next_cursor"]
    seen, parts = walk("moonlight_get_disease", take, name_or_id="asthma", section="in_trials", limit=25)
    every = []
    cursor = "0"
    while cursor is not None:  # the route's own list, read at its own 200
        _status, part = route(site, f"/disease/asthma.json?section=in_trials&cursor={cursor}")
        every += [(row["id"], row["box"]) for row in part["tabs"]["in_trials"]["rows"]]
        cursor = part["tabs"]["in_trials"]["next_cursor"]
    assert seen == every and len(set(seen)) == len(seen) > 25
    assert parts == -(-len(every) // 25)


def test_a_cursor_walk_at_25_reads_every_correction_once_and_ends_with_null(site):
    def take(got):
        return [(row["correction_id"], row["date"], row["medicine"], row["disease"]) for row in got["rows"]], \
            got["next_cursor"]
    seen, parts = walk("moonlight_list_corrections", take, limit=25)
    every = [(row.correction_id, row.date, row.medicine, row.disease) for row in corrections_page.rows()]
    assert seen == every and len(seen) > 25
    assert parts == -(-len(every) // 25)


# ------------------------------------------------------------------ 1. small first answers

def test_the_first_plain_answer_of_every_disease_is_under_6500_tokens_and_corrections_under_6000(site, built):
    slugs = [slug for (slug,) in rows_of(built, "pages", "select slug from page where slug is not null order by slug")]
    assert "asthma" in slugs and len(slugs) > 10
    calls = [("moonlight_get_disease", {"name_or_id": slug}) for slug in slugs] + [("moonlight_list_corrections", {})]
    answers = call(calls, raw=True)
    for (tool, arguments), got in zip(calls, answers):
        most = FIRST_CORRECTIONS_MOST if tool == "moonlight_list_corrections" else FIRST_DISEASE_MOST
        assert "error" not in got, (tool, arguments)
        assert got["tokens"] < most, (tool, arguments, got["tokens"])
        assert served_tokens(got) < most, (tool, arguments)


# ------------------------------------------------------------------ 2. search keeps 25

def test_search_keeps_25_of_each_kind_and_takes_no_limit():
    assert mcp_server.SEARCH_ROWS == 25
    listed = {tool.name: tool for tool in ag3.tools_listed()}
    assert list(listed["moonlight_search"].input_schema["properties"]) == ["q"]
    for tool in LISTS:
        schema = listed[tool].input_schema["properties"]["limit"]
        assert schema["type"] == "integer" and schema["minimum"] == 1 and schema["maximum"] == 200
        assert schema["default"] == 25 and schema["description"] == WORDS["arguments"]["limit"]
        assert "limit" not in listed[tool].input_schema.get("required", [])


# ------------------------------------------------------------------ 3 and 4. the descriptions

def test_every_description_ends_with_one_example_call_on_one_line():
    # Ticket MCP5-A. The example call stays one sentence inside the description. The safety sentence is last.
    for tool in WORDS["tools"]:
        said = mcp_server.description(tool["name"])
        example = tool["example"]
        assert example in said, tool["name"]
        assert said.endswith(" For research and learning, not medical advice."), tool["name"]
        assert example.startswith(f"Example: {tool['name']} with ") and example.endswith(".")
        assert "\n" not in example and len(ag3.sentences(example)) == 1, tool["name"]
    assert (WORDS["tools"][1]["example"] ==
            'Example: moonlight_get_disease with name_or_id "asthma", section "in_trials", limit 50.')


def test_each_get_description_names_the_error_codes_its_error_field_holds():
    # Ticket MCP5-A. The code list moved from the description to the output schema's error field.
    reachable = {"switched_off", "empty", "bad_argument", "no_match", "no_match_choices"}
    for tool in GETS:
        line = WORDS["tools"][list(mcp_server.TOOLS).index(tool)]["output"]["error"]
        assert "machine" in line and line in mcp_server.definition_text(tool), tool
        assert line not in mcp_server.description(tool), tool
        named = set(re.findall(r"\b[a-z]+(?:_[a-z]+)+\b|\bempty\b", line.split(":", 1)[1])) - {"how_to_fix"}
        want = reachable | ({"moved_no_page"} if tool == "moonlight_get_disease" else set())
        assert named == want, (tool, named ^ want)
        assert named <= set(WORDS["errors"]), tool


def test_the_new_words_are_unsigned_and_on_kashishs_sheet():
    assert WORDS["signed"] is False and "AG3e" in WORDS["_about"] and "UNSIGNED" in WORDS["_about"]
    sheet = SHEET.read_text(encoding="utf-8")
    assert "UNSIGNED" in sheet
    new = [WORDS["arguments"]["limit"]] + list(WORDS["errors"]["bad_limit"].values())
    for tool in WORDS["tools"]:
        assert tool["example"] in tool["ag3e"], tool["name"]
        new += tool["ag3e"]
        for sentence in tool["ag3e"]:
            # Ticket MCP5-A. The example stays in the description. The other sentences moved to the output schema.
            if sentence == tool["example"]:
                assert sentence in mcp_server.description(tool["name"]), (tool["name"], sentence)
            else:
                assert sentence in mcp_server.definition_text(tool["name"]), (tool["name"], sentence)
                assert sentence not in mcp_server.description(tool["name"]), (tool["name"], sentence)
    for words in new:
        assert words in sheet, words


# ------------------------------------------------------------------ 5. the .json routes, byte for byte

def test_remap1_breast_cancer_json_route_digests(site):
    """Ticket REMAP1. Breast-cancer routes in json_routes_before.json after trial remap."""
    import os

    before = json.loads(BEFORE.read_text(encoding="utf-8"))
    record = os.environ.get("REMAP1_AG3E") == "1"
    with src2_restore.main_sources():
        for path, (status, digest) in before.items():
            if "breast-cancer" not in path:
                continue
            answer = site.get(path)
            undone = group1_restore.restore_bytes(link1_restore.restore_bytes(answer.content))
            got = hashlib.sha256(corr2a_restore.restore_bytes(undone)).hexdigest()
            if record:
                before[path] = [answer.status_code, got]
            else:
                assert (answer.status_code, got) == (status, digest), path
    if record:
        BEFORE.write_text(json.dumps(before, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        pytest.skip("recorded breast-cancer digests in json_routes_before.json")


def test_the_json_routes_are_byte_identical_to_before_and_take_no_limit(site):
    # Ticket SAFE4 (MAIN 17) re-recorded the 11 pneumonia digests: C-620 moves hydrocortisone to the red box.
    # SAFE7 C-649: asthma's 11 digests follow aclidinium into the red box. On the proof site
    # aclidinium's page is gone, so its 11 routes answer 404. On the live site the page stays.
    before = json.loads(BEFORE.read_text(encoding="utf-8"))
    assert len(before) > 1000
    import count1_restore  # ticket COUNT1: draw without approved_tab (the only thing COUNT1 changed in a route)
    with src2_restore.main_sources(), count1_restore.before_count1():  # SRC2's undo wraps the rest: LINK1's undo draws a route again
        for path, (status, digest) in before.items():
            answer = site.get(path)
            undone = group1_restore.restore_bytes(link1_restore.restore_bytes(answer.content))  # newest undo first
            assert (answer.status_code, hashlib.sha256(corr2a_restore.restore_bytes(undone)).hexdigest()) == (status, digest), path
    for path in ("/disease/asthma.json", "/disease/asthma.json?section=in_trials"):
        joined = "&" if "?" in path else "?"
        assert site.get(path + joined + "limit=5").content == site.get(path).content, path
