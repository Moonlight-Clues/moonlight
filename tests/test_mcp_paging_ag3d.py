"""Ticket AG3d. MCP paging honesty: an AI client must not state a part of a list as its total.

1. Every paged section of every tool answer says "shown N of TOTAL" beside next_cursor, and a cut-short
   line whenever its rows are not the whole list (a later part included).
2. in_trials rows keep their trial phase, with or without detail.
3. Every get_disease and search answer carries the safety line, word for word, as before.
4. The tool descriptions tell clients to follow next_cursor before stating any total.
5. Both shapes: a section that fits on one page, and one cut short with next_cursor.
6. The new words are UNSIGNED and on Kashish's sheet.

The small 26.12 site of tests/med3/helper.py, as AG3's tests; no network.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_mcp_server_ag3 as ag3  # noqa: E402  (AG3's small site and client; its tests are not collected here)
from test_mcp_server_ag3 import built, site  # noqa: E402,F401  (the fixtures)

from moonlight import corrections_page, data_json, mcp_server  # noqa: E402

pytestmark = ag3.helper.MARKS

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHEET = ROOT / "docs" / "ag3d" / "SHEET_AG3D.md"
WORDS = ag3.WORDS
SAID = ag3.SAID
call, one, rows_of, route = ag3.call, ag3.one, ag3.rows_of, ag3.route
# The site's safety band, typed out here so a change to it fails this test (no ticket may weaken it).
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")


def ask(tool_name, **arguments):
    return call([(tool_name, arguments)])[0]


def ask_raw(tool_name, **arguments):
    return call([(tool_name, arguments)], raw=True)[0]


def cut_disease(built):
    """A disease whose in_trials list is longer than one answer holds (rheumatoid arthritis on this cut)."""
    for (slug,) in rows_of(built, "pages", "select slug from page where slug is not null order by slug"):
        tab = ask("moonlight_get_disease", name_or_id=slug, section="in_trials")["tabs"]["in_trials"]
        if tab and tab["next_cursor"]:
            return slug
    raise AssertionError("no disease on this cut has a list cut short")


def check_tab(name, tab):
    """What every section says about itself (AG3d): shown, and cut_short exactly when it is not the whole list."""
    rows, total, start = tab["rows"], tab["rows_total"], int(tab["cursor"])
    assert tab["shown"] == f"shown {len(rows)} of {total}", (name, tab["shown"])
    after = start + len(rows)
    whole = start == 0 and after == total
    assert ("cut_short" in tab) == (not whole), (name, tab.get("cut_short"))
    assert tab["next_cursor"] == (str(after) if after < total else None)
    if after < total:
        assert tab["cut_short"] == data_json.CUT_SHORT.format(
            first=start + 1, last=after, total=total,
            again=data_json.AGAIN_TAB.format(section=name, cursor=after))
    elif start and rows:
        assert tab["cut_short"] == data_json.CUT_SHORT_LAST.format(first=start + 1, last=after, total=total)
    elif start:
        assert tab["cut_short"] == data_json.CUT_SHORT_PAST.format(total=total)


# ------------------------------------------------------------------ 1 and 5. the two shapes

def test_a_section_that_fits_on_one_page_says_shown_n_of_n_and_no_cut_short_line(site, built):
    slug = rows_of(built, "pages", "select slug from page where slug is not null order by slug")[0][0]
    got = ask("moonlight_get_disease", name_or_id=slug)
    fitted = 0
    for name, tab in got["tabs"].items():
        if tab is None:
            continue
        check_tab(name, tab)
        if tab["next_cursor"] is None:
            fitted += 1
            assert tab["shown"] == f"shown {tab['rows_total']} of {tab['rows_total']}"
            assert "cut_short" not in tab
    assert fitted


def test_a_section_cut_short_says_shown_n_of_total_with_next_cursor_and_the_cut_short_line(site, built):
    slug = cut_disease(built)
    first = ask("moonlight_get_disease", name_or_id=slug, section="in_trials", limit=ag3.ROUTE_ROWS)  # AG3e
    tab = first["tabs"]["in_trials"]
    n, total = len(tab["rows"]), tab["rows_total"]
    assert n < total and tab["next_cursor"] == str(n)
    assert tab["shown"] == f"shown {n} of {total}"
    assert tab["cut_short"] == (f"Cut short: this is part of a longer list, rows 1 to {n} of {total}. Ask again "
                                f"with section \"in_trials\" and cursor \"{n}\" to read on, and read to the end "
                                f"before stating any total.")
    check_tab("in_trials", tab)
    # every later part says it too, the last part included, and the .json route says the same
    cursor = tab["next_cursor"]
    while cursor:
        got = ask("moonlight_get_disease", name_or_id=slug, section="in_trials", cursor=cursor, limit=ag3.ROUTE_ROWS)
        check_tab("in_trials", got["tabs"]["in_trials"])
        _status, want = route(site, f"/disease/{slug}.json?section=in_trials&cursor={cursor}")
        assert ag3.plain(got) == ag3.plain(want)  # MCP2: the MCP's disease answer holds one more count
        last, cursor = got["tabs"]["in_trials"], got["tabs"]["in_trials"]["next_cursor"]
    assert last["cut_short"].startswith("Cut short: this is the last part of a longer list")
    past = ask("moonlight_get_disease", name_or_id=slug, section="in_trials", cursor=str(total + 5))
    assert past["tabs"]["in_trials"]["shown"] == f"shown 0 of {total}"
    assert past["tabs"]["in_trials"]["cut_short"] == data_json.CUT_SHORT_PAST.format(total=total)


def test_every_section_of_every_get_tool_says_shown_and_cut_short(site, built):
    medicine = rows_of(built, "medicines", "select slug from medicine where page = 'full' order by slug")[0][0]
    protein = rows_of(built, "proteins", "select slug from protein order by slug")[0][0]
    for name, argument, value in (("moonlight_get_disease", "name_or_id", cut_disease(built)),
                                  ("moonlight_get_medicine", "name", medicine),
                                  ("moonlight_get_protein", "symbol", protein)):
        for detail in ("", "full"):
            got = ask(name, **{argument: value, "detail": detail})
            assert got["tokens"] <= data_json.TOKEN_CAP
            for section, tab in got["tabs"].items():
                if tab is not None:
                    check_tab(section, tab)


def test_corrections_say_shown_and_cut_short_in_both_shapes(site):
    every = corrections_page.rows()
    first = ask("moonlight_list_corrections")
    n = len(first["rows"])
    assert n < len(every) and first["next_cursor"] == str(n)
    assert first["shown"] == f"shown {n} of {len(every)}"
    assert first["cut_short"] == data_json.CUT_SHORT.format(
        first=1, last=n, total=len(every), again=WORDS["reading_on"]["again_corrections"].format(cursor=n))
    assert "the same disease or medicine" in first["cut_short"]
    last = ask("moonlight_list_corrections", cursor=str(len(every) - 1))
    assert last["shown"] == f"shown 1 of {len(every)}" and last["next_cursor"] is None
    assert last["cut_short"] == data_json.CUT_SHORT_LAST.format(first=len(every), last=len(every), total=len(every))
    medicine = every[0].medicine
    fits = ask("moonlight_list_corrections", medicine=medicine)
    assert fits["next_cursor"] is None and fits["shown"] == f"shown {fits['rows_total']} of {fits['rows_total']}"
    assert "cut_short" not in fits


def test_search_says_shown_for_each_kind_and_cut_short_when_more_match(site, monkeypatch):
    got = ask("moonlight_search", q="syndrome")
    kinds = {row["kind"] for row in got["results"] if not row["exact"]}
    assert kinds and set(got["sections"]) == kinds
    for kind, part in got["sections"].items():
        listed = sum(1 for row in got["results"] if row["kind"] == kind and not row["exact"])
        assert part["shown"] == f"shown {listed} of {part['rows_total']}"
        assert "cut_short" not in part and not got["more"].get(kind)
    monkeypatch.setattr(mcp_server, "SEARCH_ROWS", 1)
    cut = ask("moonlight_search", q="syndrome")
    cut_kinds = [kind for kind, part in cut["sections"].items() if part["rows_total"] > 1]
    assert cut_kinds
    for kind in cut_kinds:
        part = cut["sections"][kind]
        assert part["shown"] == f"shown 1 of {part['rows_total']}"
        assert cut["more"][kind] == part["rows_total"] - 1
        assert part["cut_short"] == WORDS["reading_on"]["cut_short_search"].format(
            shown=1, total=part["rows_total"], kind=kind)


# ------------------------------------------------------------------ 2. trial phases

def test_in_trials_rows_keep_their_trial_phase_without_detail(site, built):
    slug = cut_disease(built)
    brief = ask("moonlight_get_disease", name_or_id=slug, section="in_trials")["tabs"]["in_trials"]["rows"]
    full = ask("moonlight_get_disease", name_or_id=slug, section="in_trials",
               detail="full")["tabs"]["in_trials"]["rows"]
    assert brief and all("phase" in row for row in brief)
    for short, long in zip(brief, full):  # the same rows in the same order (a full answer may hold fewer)
        assert (short["id"], short["box"], short["phase"]) == (long["id"], long["box"], long["phase"])
    assert any(row["phase"] for row in brief)
    assert tuple(brief[0]) == data_json.TRIAL_BRIEF_KEYS == data_json.BRIEF_KEYS + ("phase",)
    approved = ask("moonlight_get_disease", name_or_id=slug, section="approved")["tabs"]["approved"]["rows"]
    assert all(tuple(row) == data_json.BRIEF_KEYS for row in approved)  # other lists as before
    medicine = rows_of(built, "medicines", "select slug from medicine where page = 'full' order by slug")
    trials = [r for (m,) in medicine
              for r in ask("moonlight_get_medicine", name=m, section="in_trials")["tabs"]["in_trials"]["rows"]]
    assert trials and all("phase" in row for row in trials)


# ------------------------------------------------------------------ 3. the safety line

def test_every_get_disease_and_search_answer_carries_the_safety_line_word_for_word(site, built):
    assert data_json.SAFETY_LINE == mcp_server.SAFETY_LINE == SAFETY
    slug = cut_disease(built)
    answers = [ask_raw("moonlight_get_disease", name_or_id=slug),
               ask_raw("moonlight_get_disease", name_or_id=slug, section="in_trials", cursor="1"),
               ask_raw("moonlight_get_disease", name_or_id="no such disease at all"),
               ask_raw("moonlight_get_disease", name_or_id=""),
               ask_raw("moonlight_get_disease", name_or_id=slug, section="nope"),
               ask_raw("moonlight_search", q="arthritis"),
               ask_raw("moonlight_search", q="zzzzqqq"),
               ask_raw("moonlight_search", q="")]
    for answer in answers:
        assert list(answer)[0] == "safety" and answer["safety"] == SAFETY, answer


# ------------------------------------------------------------------ 4. the descriptions

def test_the_descriptions_tell_clients_to_follow_next_cursor_before_stating_any_total():
    # Ticket MCP5-A. The description says to follow next_cursor once. The shown/cut_short narration
    # moved to the output schema's field descriptions, and is still served there.
    for name in ("moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein",
                 "moonlight_list_corrections"):
        said = mcp_server.description(name)
        blob = mcp_server.definition_text(name)
        assert "follow next_cursor" in said and "next_cursor" in said, name
        assert "before you state any total" in blob and "cut_short" in blob, name
        assert '"shown 200 of 263"' in blob or '"shown 186 of 377"' in blob, name
    search = mcp_server.definition_text("moonlight_search")
    assert "sections" in search and "cut_short" in search and "total" in search
    for name in ("moonlight_get_disease", "moonlight_get_medicine"):
        assert "an in_trials row its trial phase too" in mcp_server.definition_text(name)


# ------------------------------------------------------------------ 6. unsigned, on the sheet

def test_the_new_words_are_unsigned_and_on_kashishs_sheet():
    assert WORDS["signed"] is False and "AG3d" in WORDS["_about"] and "UNSIGNED" in WORDS["_about"]
    sheet = SHEET.read_text(encoding="utf-8")
    assert "UNSIGNED" in sheet
    new = [data_json.SHOWN, data_json.CUT_SHORT, data_json.CUT_SHORT_LAST, data_json.CUT_SHORT_PAST,
           data_json.AGAIN_TAB] + list(WORDS["reading_on"].values())
    for tool in WORDS["tools"]:
        new += tool.get("ag3d", [])
    for words in new:
        assert words in sheet, words
    for tool in WORDS["tools"]:
        for sentence in tool.get("ag3d", []):
            # Ticket MCP5-A. These sentences moved from the description to the output schema.
            assert sentence in mcp_server.definition_text(tool["name"]), (tool["name"], sentence)
            assert sentence not in mcp_server.description(tool["name"]), (tool["name"], sentence)
