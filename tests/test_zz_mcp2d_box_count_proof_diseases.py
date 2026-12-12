"""Ticket MCP2 (the box count adds up). On the 18 proof diseases of AG1's small site, whose New clues tabs hold
real rows: counts.new_clues + counts.new_clues_opposite_way == tabs.new_clues.rows_total, the two counts are the
rows' own box field counted, and the stored clues_opposite is /api/clues' folded-box ids counted.

No network: the same small site and the same two answered GraphQL questions as test_data_json_ag1.py.
"""

import pathlib
import sqlite3
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import helper  # noqa: E402  (tests/med3/helper.py)
from test_data_json_ag1 import site  # noqa: E402,F401  (AG1's site: the copy answers the family question)
from test_data_json_data1 import built, disease_slugs  # noqa: E402,F401

from moonlight import mcp_server  # noqa: E402

pytestmark = helper.MARKS


def test_new_clues_and_the_box_add_up_to_the_rows_of_the_tab(site, built):  # noqa: F811
    slugs = disease_slugs(built)
    assert len(slugs) == 18
    boxed_somewhere = clue_pages = 0
    for slug in slugs:
        disease_id = site.get(f"/disease/{slug}.json").json()["id"]
        answer = mcp_server.disease_answer(disease_id, section="new_clues", limit=200)
        tab = answer["tabs"]["new_clues"]
        main, box = answer["counts"]["new_clues"]["n"], answer["counts"]["new_clues_opposite_way"]["n"]
        assert main + box == tab["rows_total"], slug
        if tab["next_cursor"] is None:
            boxes = [row["box"] for row in tab["rows"]]
            assert (boxes.count("main"), boxes.count("opposite_way")) == (main, box), slug
        clues = site.get("/api/clues", params={"disease_id": disease_id}).json()
        folded = set(clues.get("opposite_way_box") or [])
        assert box == len([c for c in clues["new_clues"] if c["id"] in folded]), slug
        clue_pages += bool(tab["rows_total"])
        boxed_somewhere += bool(box)
    assert clue_pages >= 10 and boxed_somewhere >= 1  # not 0 + 0 everywhere
