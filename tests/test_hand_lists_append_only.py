"""Ticket 3.65. One rule guards every hand list: append only.

fixtures/hand_lists_snapshot.json holds every entry of every hand list in
moonlight/ exactly as it stood when ticket 3.65 was made, one entry per line,
in file order. This file checks the real lists against it:

  1. every pinned entry is still there, word for word (nothing changed,
     nothing deleted);
  2. the pinned entries are still in the same order, and any new entry sits
     after them, at the end of its list;
  3. every id is unique (and a list with no ids has no entry twice).

TO ADD AN ENTRY to a hand list: write it at the end of its file in moonlight/
and copy the same entry, as one line, to the end of that list in the snapshot.
Nothing else in the tests needs to change: the older tests find their own
entries by id (tests/hand_ids.py) and never count a list or read its end.

An entry's id is the "id" it carries (C-001, ...). Salt parents are known by
their key in salt_parents.json; in the snapshot that key is written as
"salt_id". Four lists carry no ids; their entries are known by the fields
named in IDENTITY below.

TO CHANGE OR DELETE an old entry, or to reorder: that is not an append. This
file fails on purpose; the change needs Kashish's explicit approval and a
snapshot edit she can see in the pull request.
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
def test_every_pinned_entry_is_still_there_unchanged(name):
    now = {identity(name, entry): entry for entry in hand_list_entries(name)}
    gone, changed = [], []
    for entry in pinned()[name]:
        key = identity(name, entry)
        if key not in now:
            gone.append(key)
        elif now[key] != entry:
            changed.append(key)
    assert not gone, f"{name}: entries deleted or re-keyed: {gone}"
    assert not changed, f"{name}: entries changed: {changed}"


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
