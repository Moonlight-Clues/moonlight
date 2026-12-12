"""Ticket MCP2 (counts by section). The MCP's two page tools answer small first.

1. moonlight_get_disease and moonlight_get_medicine with no section: the counts and the Approved list only.
   in_trials and new_clues come only when asked for by section. Nothing asks Open Targets for clues then.
2. counts.new_clues_opposite_way (a disease's folded "opposite way" box) sits next to new_clues, with the
   website's own heading as its means line, word for word (engine.OPPOSITE_BOX_LABEL). new_clues stays the
   main list's number, and new_clues + new_clues_opposite_way == tabs.new_clues.rows_total.
3. pages.sqlite stores that number as clues_opposite, beside clues_main (the D2-I rule, widened by MCP2).
4. The website's .json routes are as they were: no new count, all three tabs.

The small 26.12 site of AG3's tests; no network.
"""

import pathlib
import sqlite3
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_mcp_server_ag3 as ag3  # noqa: E402  (AG3's small site and client; its tests are not collected here)
from test_mcp_server_ag3 import built, site  # noqa: E402,F401  (the fixtures)

from moonlight import api, engine  # noqa: E402

pytestmark = ag3.helper.MARKS

call = ag3.call
LABEL = "These push the opposite way to the approved medicines for this disease."


def ask(tool, **arguments):
    return call([(tool, arguments)])[0]


def pages(built, sql):
    lite = sqlite3.connect(built["pages"])
    try:
        return lite.execute(sql).fetchall()
    finally:
        lite.close()


def listed_ids(built):
    return [r[0] for r in pages(built, "select id from page where level = 'listed' order by id")]


# ------------------------------------------------------------------ 2. the new count

def test_the_means_line_is_the_websites_own_heading():
    assert engine.OPPOSITE_BOX_LABEL == LABEL  # the words the page shows over the folded box


def test_the_new_count_sits_next_to_new_clues_with_the_headings_words(site, built):
    answer = ask("moonlight_get_disease", name_or_id=listed_ids(built)[0])
    keys = list(answer["counts"])
    assert keys.index("new_clues_opposite_way") == keys.index("new_clues") + 1
    assert answer["counts"]["new_clues_opposite_way"]["means"] == LABEL
    assert set(answer["counts"]["new_clues_opposite_way"]) == {"n", "means"}


def test_new_clues_n_is_still_the_main_lists_number(site, built):
    for disease_id, main in pages(built, "select id, clues_main from page where level = 'listed' order by id"):
        answer = ask("moonlight_get_disease", name_or_id=disease_id)
        assert answer["counts"]["new_clues"]["n"] == main, disease_id


# ------------------------------------------------------------------ 3. the stored number

def test_the_pages_file_stores_the_box_number_beside_the_main_one(built):
    columns = [r[1] for r in pages(built, "pragma table_info(page)")]
    assert [c for c in columns if "clue" in c] == ["clues_main", "clues_opposite"]
    assert pages(built, "select count(*) from page where clues_opposite > 0")[0][0] > 0


# ------------------------------------------------------------------ 1. small first answers

@pytest.mark.parametrize("tool, field, key", (("moonlight_get_disease", "name_or_id", "disease"),
                                              ("moonlight_get_medicine", "name", "medicine")))
def test_no_section_gives_the_counts_and_the_approved_list_only(site, built, tool, field, key):
    name = (listed_ids(built)[0] if key == "disease" else
            pages_medicine(built))
    plain = ask(tool, **{field: name})
    assert list(plain["tabs"]) == ["approved"]
    assert plain["counts"]  # every count still there
    asked = ask(tool, **{field: name, "section": "approved"})
    assert asked["tabs"] == plain["tabs"] and asked["counts"] == plain["counts"]
    for section in ("in_trials", "new_clues"):
        one = ask(tool, **{field: name, "section": section})
        assert list(one["tabs"]) == [section]
        assert one["counts"] == plain["counts"]


def pages_medicine(built):
    return ag3.rows_of(built, "medicines", "select slug from medicine where page = 'full' order by slug")[0][0]


def test_a_withdrawn_medicines_short_page_is_still_answered_with_no_section(site, built):
    short = ag3.rows_of(built, "medicines", "select slug from medicine where page = 'short' order by slug")
    assert short, "the small site holds a withdrawn medicine's short page"
    answer = ask("moonlight_get_medicine", name=short[0][0])
    assert "error" not in answer and answer["kind"] == "medicine" and "tabs" not in answer


def test_no_section_never_asks_for_the_clues(site, built, monkeypatch):
    def refuse_clues(disease_id):
        raise AssertionError("the clues were asked for with no section given")
    monkeypatch.setattr(api, "_copy_clues", refuse_clues)
    answer = ask("moonlight_get_disease", name_or_id=listed_ids(built)[0])
    assert list(answer["tabs"]) == ["approved"]


def test_a_cursor_without_a_section_is_still_refused(site, built):
    answer = ask("moonlight_get_disease", name_or_id=listed_ids(built)[0], cursor="1")
    assert answer["error"] == "bad_argument"


# ------------------------------------------------------------------ 4. the website is as it was

def test_the_json_route_has_all_three_tabs_and_no_new_count(site, built):
    slug = pages(built, "select slug from page where level = 'listed' order by id")[0][0]
    answer = site.get(f"/disease/{slug}.json").json()
    assert list(answer["tabs"]) == ["approved", "in_trials", "new_clues"]
    assert "new_clues_opposite_way" not in answer["counts"]
