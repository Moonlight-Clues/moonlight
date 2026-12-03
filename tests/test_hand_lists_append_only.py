"""Ticket 3.65, changed by Ticket G9. One rule guards every hand list: no
entry is deleted and no entry changes its id; entries may be edited.

fixtures/hand_lists_snapshot.json holds the id of every entry of every hand
list in moonlight/ (for a list with no ids, the fields that name an entry),
one entry per line, in file order. This file checks the real lists against it:

  1. every pinned entry is still there under the same id (nothing deleted,
     no id changed). Its other fields may be edited: git keeps the history
     (Kashish, decision 1, 3 Dec 2026);
  2. the pinned entries are still in the same order, and any new entry sits
     after them, at the end of its list;
  3. every id is unique (and a list with no ids has no entry twice).

TO ADD AN ENTRY to a hand list: write it at the end of its file in moonlight/
and copy its id (or naming fields), as one line, to the end of that list in
the snapshot.
Nothing else in the tests needs to change: the older tests find their own
entries by id (tests/hand_ids.py) and never count a list or read its end.

An entry's id is the "id" it carries (C-001, ...). Salt parents are known by
their key in salt_parents.json; in the snapshot that key is written as
"salt_id". Four lists carry no ids; their entries are known by the fields
named in IDENTITY below.

TO EDIT an old entry's other fields: just edit it in moonlight/. Nothing here
changes.

TO DELETE an old entry, change its id, or reorder: this file fails on purpose;
the change needs Kashish's explicit approval and a snapshot edit she can see
in the pull request.
"""

import json
import pathlib

import pytest

from hand_ids import HAND_LISTS_WITH_IDS, IDENTITY, hand_list_entries

ROOT = pathlib.Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "fixtures" / "hand_lists_snapshot.json"
LISTS = tuple(IDENTITY)


def pinned():
    return json.loads(SNAPSHOT.read_text(encoding="utf-8"))


def identity(name, entry):
    return tuple(entry[field] for field in IDENTITY[name])


def test_the_snapshot_holds_exactly_the_hand_lists_this_rule_covers():
    assert tuple(pinned()) == LISTS


@pytest.mark.parametrize("name", LISTS)
def test_every_pinned_entry_is_still_there_under_the_same_id(name):
    now = {identity(name, entry) for entry in hand_list_entries(name)}
    gone = [identity(name, entry) for entry in pinned()[name]
            if identity(name, entry) not in now]
    assert not gone, f"{name}: entries deleted or re-keyed: {gone}"


def test_an_edited_field_is_allowed_but_a_deleted_or_re_keyed_entry_is_not():
    """The rule itself, on made-up rows: the old test failed on the first case."""
    old = [{"id": "C-001"}, {"id": "C-002"}]

    def gone(now):
        keys = {entry["id"] for entry in now}
        return [entry["id"] for entry in old if entry["id"] not in keys]

    assert gone([{"id": "C-001", "note": "edited"}, {"id": "C-002", "label": "new link"}]) == []
    assert gone([{"id": "C-001"}]) == ["C-002"]
    assert gone([{"id": "C-001"}, {"id": "C-003"}]) == ["C-002"]


@pytest.mark.parametrize("name", LISTS)
def test_the_pinned_entries_keep_their_order_and_new_entries_come_last(name):
    old = [identity(name, entry) for entry in pinned()[name]]
    now = [identity(name, entry) for entry in hand_list_entries(name)]
    assert now[:len(old)] == old, (
        f"{name}: the first {len(old)} entries must be the pinned ones, in the "
        f"pinned order; a new entry belongs after them")


@pytest.mark.parametrize("name", LISTS)
def test_every_entry_of_the_list_is_pinned_so_a_new_one_is_appended_to_the_snapshot(name):
    old = [identity(name, entry) for entry in pinned()[name]]
    now = [identity(name, entry) for entry in hand_list_entries(name)]
    assert now == old, (
        f"{name}: not in the snapshot yet: {now[len(old):]}. Copy each new entry, as one line, "
        f"to the end of \"{name}\" in fixtures/hand_lists_snapshot.json")


@pytest.mark.parametrize("name", LISTS)
def test_no_entry_is_written_twice(name):
    for entries in (hand_list_entries(name), pinned()[name]):
        keys = [identity(name, entry) for entry in entries]
        assert len(keys) == len(set(keys)), name


def test_every_id_is_unique_across_the_seven_lists_with_ids():
    for entries_of in (hand_list_entries, lambda name: pinned()[name]):
        ids = [entry["id"] for name in HAND_LISTS_WITH_IDS for entry in entries_of(name)]
        assert all(isinstance(one, str) and one for one in ids)
        assert len(ids) == len(set(ids))
