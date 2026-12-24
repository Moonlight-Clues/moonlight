"""Ticket LBL1. The .json routes and the MCP answers carry the new sentences where they carried the old ones.

The small site MED3's, PP-2's and AG3's tests build (tests/med3/helper.py, the 26.12 proof cut): every
disease page's /disease/<slug>.json, every /medicine/<slug>.json, and the MCP's own get_disease and
get_medicine answers for the same pages. No network.

The wider-group sentence is a card's "where" in a disease answer (detail=full: a brief row has no "where");
the withdrawal line is a medicine answer's "withdrawal" and a card's grey line. The two hand notes are covered with their cards in
tests/test_lbl1_labels.py (the proof cut holds neither bipolar disorder nor fluoxetine).
"""

import json
import re

import pytest

import test_mcp_server_ag3 as ag3
from test_mcp_server_ag3 import built, call, site  # noqa: F401

from moonlight import medicine_page

pytestmark = ag3.pytestmark

WIDER = re.compile(r"^Not listed as approved for this exact disease\. The database lists it as approved for .+, "
                   r"(a wider group that includes|wider groups that include) this disease\. "
                   r"The label may name a narrower type\.$")
OLD_WIDER_WORDS = "the database puts this disease in"
OLD_WITHDRAWAL = "The database records a withdrawal for this medicine in some country or region."
NEW_WITHDRAWAL = ("The database records a withdrawal of this medicine in at least one country or region. "
                  "That does not mean it is withdrawn everywhere.")


def all_text(answer):
    return json.dumps(answer, ensure_ascii=False)


def disease_slugs(built):
    import sqlite3
    with sqlite3.connect(built["pages"]) as db:
        return [row[0] for row in db.execute("select slug from page order by slug")]


def medicine_slugs(built):
    import sqlite3
    with sqlite3.connect(built["medicines"]) as db:
        return [row[0] for row in db.execute("select slug from medicine where page != '' order by slug")]


def where_lines(node, found):
    if isinstance(node, dict):
        if isinstance(node.get("where"), str):
            found.append(node["where"])
        for value in node.values():
            where_lines(value, found)
    elif isinstance(node, list):
        for value in node:
            where_lines(value, found)
    return found


def test_a_disease_json_wider_group_row_has_the_new_sentence_and_no_json_route_has_the_old(site, built):
    wider = []
    for slug in disease_slugs(built):
        response = site.get(f"/disease/{slug}.json?detail=full")
        assert response.status_code == 200, slug
        text = response.text
        assert OLD_WIDER_WORDS not in text and OLD_WITHDRAWAL not in text, slug
        wider += [line for line in where_lines(response.json(), []) if "wider group" in line]
    assert wider, "the proof cut holds no wider-group card, so nothing was checked"
    assert all(WIDER.match(line) for line in wider), [line for line in wider if not WIDER.match(line)][:3]


def test_a_medicine_json_withdrawal_is_the_new_sentence_and_no_route_has_the_old(site, built):
    withdrawals = []
    for slug in medicine_slugs(built):
        response = site.get(f"/medicine/{slug}.json?detail=full")
        assert response.status_code == 200, slug
        assert OLD_WITHDRAWAL not in response.text, slug
        if response.json().get("withdrawal"):
            withdrawals.append(response.json()["withdrawal"])
    assert withdrawals, "the proof cut holds no withdrawn medicine, so nothing was checked"
    assert set(withdrawals) == {NEW_WITHDRAWAL}


def test_the_mcp_answers_say_the_same_new_words(site, built):
    wider, withdrawals = [], []
    for slug in disease_slugs(built):
        answer = call([("moonlight_get_disease", {"name_or_id": slug, "detail": "full", "limit": ag3.ROUTE_ROWS})])[0]
        assert OLD_WIDER_WORDS not in all_text(answer) and OLD_WITHDRAWAL not in all_text(answer), slug
        wider += [line for line in where_lines(answer, []) if "wider group" in line]
    for slug in medicine_slugs(built):
        answer = call([("moonlight_get_medicine", {"name": slug, "detail": "full", "limit": ag3.ROUTE_ROWS})])[0]
        assert OLD_WITHDRAWAL not in all_text(answer), slug
        if answer.get("withdrawal"):
            withdrawals.append(answer["withdrawal"])
    assert wider and all(WIDER.match(line) for line in wider)
    assert withdrawals and set(withdrawals) == {NEW_WITHDRAWAL}


def test_the_medicine_page_prints_the_new_withdrawal_line(site, built):
    shown = [slug for slug in medicine_slugs(built)
             if medicine_page.WITHDRAWAL_LINE in site.get(f"/medicine/{slug}").text]
    assert shown and medicine_page.WITHDRAWAL_LINE == NEW_WITHDRAWAL


def test_every_route_is_what_it_was_before_but_for_lbl1s_words_and_the_token_cap(site):
    """tests/fixtures/ag3e/json_routes_before_lbl1.json holds the digests the routes had before LBL1. With the new
    words put back, a route is byte for byte that; the only others are routes the 3000-token cap cut one row
    shorter because the new sentence is longer (they say "shown N of M"), never a route that changed otherwise."""
    import hashlib
    import pathlib
    import lbl1_back
    import group1_restore  # ticket GROUP1: put back the old proteins count sentence
    import link1_restore
    import src2_restore  # ticket SRC2: draw with main's sources (the only thing SRC2 changed in a route)
    before = json.loads((pathlib.Path(__file__).parent / "fixtures" / "ag3e" / "json_routes_before_lbl1.json")
                        .read_text(encoding="utf-8"))
    # SAFE7 C-649: asthma's digests follow aclidinium into the red box. On the proof site
    # aclidinium's 11 medicine routes answer 404. On the live site the page stays.
    import count1_restore  # ticket COUNT1: draw without approved_tab (the only thing COUNT1 changed in a route)
    cut = []
    with src2_restore.main_sources(), count1_restore.before_count1():  # SRC2's undo wraps the rest: LINK1's undo draws a route again
        for path, (status, digest) in before.items():
            answer = site.get(path)
            assert answer.status_code == status, path
            undone = group1_restore.restore_bytes(link1_restore.restore_bytes(answer.content))  # newest undo first, then LBL1's words
            if hashlib.sha256(lbl1_back.old_route_bytes(undone)).hexdigest() == digest:
                continue
            assert re.search(r"shown \d+ of \d+", answer.content.decode("utf-8")), path
            cut.append(path)
    assert len(cut) <= 20, cut
