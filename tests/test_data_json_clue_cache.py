"""MAIN 9 fix on AG1 (PR 335). A disease's data address works out its New clues with api.clues, which
asks live Open Targets for the disease's record and family. The MCP service has no Firestore cache, so
the clue answer is kept in the process: one per (disease, release), at most 2,000, for 24 hours. A
failed live call is not kept: the clues tab is null, the rest of the answer comes, and the next call
tries again.
"""

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, fetch, ot_copy  # noqa: E402
from test_data_json_data1 import _client, built, get_json  # noqa: E402,F401

pytestmark = helper.MARKS
P4 = helper.load_script("build_pages")
PATH = "/disease/rheumatoid-arthritis.json"
RA = "MONDO_0008383"


@pytest.fixture
def counted(built, monkeypatch):  # noqa: F811
    """The site, with every Open Targets question answered from the copy and counted."""
    client = _client(built, monkeypatch)
    asked = []

    def answer(body):
        asked.append(body["query"])
        return P4.answer_from_copy(body)

    monkeypatch.setattr(fetch, "_post_json", answer)
    api.forget_answers()
    yield client, asked
    ot_copy.forget()
    api.forget_answers()


def forget_the_older_tray():
    """Empty /api/clues' own tray (ticket 3.6) but not the data addresses' cache, so only the new cache
    can save the second call."""
    with api._answers_lock:
        api._answers.clear()


def test_the_settings_are_the_tickets():
    assert api.DATA_CLUES_KEPT == 2000
    assert api.DATA_CLUES_SECONDS == 24 * 60 * 60


def test_two_calls_for_one_disease_make_one_live_call(counted):
    client, asked = counted
    _, first = get_json(client, PATH)
    live = len(asked)
    assert live >= 1 and first["tabs"]["new_clues"]["rows_total"] >= 1
    forget_the_older_tray()
    _, second = get_json(client, PATH)
    assert len(asked) == live  # no new live call
    assert second["tabs"]["new_clues"] == first["tabs"]["new_clues"]
    # Each section and each page of the clues reads the same kept answer.
    forget_the_older_tray()
    get_json(client, PATH + "?section=new_clues&detail=full")
    assert len(asked) == live


def test_after_24_hours_the_clues_are_asked_again(counted, monkeypatch):
    client, asked = counted
    clock = [1_000_000.0]
    monkeypatch.setattr(api, "_now", lambda: clock[0])
    get_json(client, PATH)
    live = len(asked)
    clock[0] += 24 * 60 * 60 - 1
    forget_the_older_tray()
    get_json(client, PATH)
    assert len(asked) == live
    clock[0] += 2
    forget_the_older_tray()
    get_json(client, PATH)
    assert len(asked) > live


def test_a_new_release_is_a_new_entry(monkeypatch):
    calls = []
    monkeypatch.setattr(ot_copy, "holds", lambda disease_id: True)
    monkeypatch.setattr(api, "clues", lambda disease_id: calls.append(disease_id) or {"new_clues": []})
    api.forget_answers()
    try:
        monkeypatch.setattr(ot_copy, "release", lambda: "26.09")
        api._copy_clues(RA)
        api._copy_clues(RA)
        monkeypatch.setattr(ot_copy, "release", lambda: "26.12")
        api._copy_clues(RA)
        assert calls == [RA, RA]
    finally:
        api.forget_answers()


def test_at_most_2000_entries_the_oldest_goes_first(monkeypatch):
    calls = []
    monkeypatch.setattr(ot_copy, "holds", lambda disease_id: True)
    monkeypatch.setattr(ot_copy, "release", lambda: "26.09")
    monkeypatch.setattr(api, "clues", lambda disease_id: calls.append(disease_id) or {"new_clues": []})
    api.forget_answers()
    try:
        for n in range(2001):
            api._copy_clues(f"MONDO_{n:07d}")
        assert len(api._data_clues) == 2000
        assert ("MONDO_0000000", "26.09") not in api._data_clues
        api._copy_clues("MONDO_0002000")  # still kept: no new call
        assert len(calls) == 2001
        api._copy_clues("MONDO_0000000")  # dropped: asked again
        assert len(calls) == 2002
    finally:
        api.forget_answers()


def test_a_failed_live_call_gives_a_null_clues_tab_and_is_not_kept(built, monkeypatch):  # noqa: F811
    client = _client(built, monkeypatch)  # DATA1's site: every Open Targets call is refused
    api.forget_answers()
    try:
        _, data = get_json(client, PATH)
        assert data["tabs"]["new_clues"] is None and "research" not in data
        assert data["tabs"]["approved"]["rows_total"] >= 1 and data["safety"]
        assert api._data_clues == {}
        # Open Targets answers again: the next call gets the clues.
        monkeypatch.setattr(fetch, "_post_json", P4.answer_from_copy)
        forget_the_older_tray()
        _, data = get_json(client, PATH)
        assert data["tabs"]["new_clues"]["rows_total"] >= 1
    finally:
        ot_copy.forget()
        api.forget_answers()


def test_forget_answers_empties_the_new_cache_too(monkeypatch):
    monkeypatch.setattr(ot_copy, "holds", lambda disease_id: True)
    monkeypatch.setattr(ot_copy, "release", lambda: "26.09")
    monkeypatch.setattr(api, "clues", lambda disease_id: {"new_clues": []})
    api._copy_clues(RA)
    assert api._data_clues
    api.forget_answers()
    assert not api._data_clues
