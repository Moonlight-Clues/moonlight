"""Ticket OT2 (MAIN 9, 6 Dec). No search result points at a disease id 26.12 retired.

A retired id (moonlight/moved_addresses.json) has no page in 26.12. The files Moonlight's searches
read hold none: disease_search.sqlite (rebuilt from 26.12), the everyday words and the abbreviations.
(/api/search asks Open Targets 26.12 itself, whose index has no retired id.) Any retired id someone
still has as a link answers a redirect (410 when it has no successor), never 404. Saved files only, no network.
"""

import json
import pathlib
import sqlite3

from fastapi.testclient import TestClient

from moonlight import api

ROOT = pathlib.Path(__file__).resolve().parent.parent
HERE = ROOT / "moonlight"
RETIRED = json.loads((HERE / "moved_addresses.json").read_text(encoding="utf-8"))["retired"]


# ------------------------------------------------------------------ the files the searches read

def test_the_search_file_is_built_from_26_12_and_holds_no_retired_id():
    lite = sqlite3.connect(HERE / "disease_search.sqlite")
    try:
        assert lite.execute("select ot_release from meta").fetchone()[0] == "26.12"
        ids = {row[0] for table in ("diseases", "found", "stops")
               for row in lite.execute(f"select disease_id from {table}")}
    finally:
        lite.close()
    assert ids and not ids & set(RETIRED)


def test_no_everyday_word_or_abbreviation_opens_a_retired_id():
    words = json.loads((HERE / "everyday_words.json").read_text(encoding="utf-8"))
    assert not {row["page_id"] for row in words} & set(RETIRED)
    text = (HERE / "abbreviations.json").read_text(encoding="utf-8")
    assert not [old for old in RETIRED if f'"{old}"' in text]


# ------------------------------------------------------------------ an old link still lands

def test_every_retired_id_as_a_link_answers_a_redirect(monkeypatch):
    """Its /disease/<id> address, and its old /?disease=<id> link with the redirects on."""
    monkeypatch.setattr(api, "_pages", None)
    monkeypatch.setenv(api.REDIRECT_SETTING, "1")
    client = TestClient(api.app, follow_redirects=False)
    for old, entry in RETIRED.items():
        # GONE1 (Kashish, 9 Dec): a retired id with no successor answers 410, not a redirect.
        answers = (410,) if entry["to"] is None else (301, 302)
        assert client.get(f"/disease/{old}").status_code in answers, old
        assert client.get("/", params={"disease": old}).status_code in answers, old
