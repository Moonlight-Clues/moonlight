"""Set a permanent correction id aside when an older test reads a hand list.

The seven hand lists carry "id" (C-001, C-002, ...). Tests written before
that pin the other fields. without_correction_id removes only an id whose
value is a correction number, so a card's own medicine id stays.
"""

import re

_CORRECTION_ID = re.compile(r"^C-\d{3,}$")
_REPORT = re.compile(r"^E\d+$")


def without_correction_id(value):
    """A hand-list value with correction ids and report numbers removed.

    Other JSON is unchanged. A card's own medicine id stays.
    """
    if isinstance(value, list):
        return [without_correction_id(item) for item in value]
    if isinstance(value, dict):
        cid = value.get("id")
        if isinstance(cid, str) and _CORRECTION_ID.fullmatch(cid):
            value = {key: item for key, item in value.items() if key != "id"}
        report = value.get("report")
        if isinstance(report, str) and _REPORT.fullmatch(report):
            value = {key: item for key, item in value.items() if key != "report"}
    return value


# ---- Ticket 3.65: finding a hand list's entries by id ----
#
# Old tests used to count a hand list or read its end (len(entries) == 122 + ...,
# entries[:-6]). Every new entry broke them. They now find their own entries
# by id with the helpers below. tests/test_hand_lists_append_only.py guards the
# lists as a whole, against fixtures/hand_lists_snapshot.json.

import json as _json
import pathlib as _pathlib

_ROOT = _pathlib.Path(__file__).resolve().parent.parent
_LISTS = _ROOT / "moonlight"
_ID_PIN = _ROOT / "fixtures" / "correction_ids.json"

# The seven lists whose entries carry a permanent id, in the documented order.
HAND_LISTS_WITH_IDS = ("corrections", "approvals", "limits", "confirmed",
                       "withdrawals", "pmda_summaries", "salt_parents", "trial_remaps",
                       "trial_drops",  # ticket OBS34
                       "tree_cuts",  # ticket CORR8c
                       "label_lines")  # ticket SAFE8

# The fields that name an entry. Lists with a C-id first; trial_remaps is last in the snapshot.
IDENTITY = {name: ("id",) for name in HAND_LISTS_WITH_IDS
            if name not in ("trial_remaps", "trial_drops", "tree_cuts", "label_lines")}
IDENTITY.update({
    "left_out": ("medicine_id", "disease_id"),
    "source_overrides": ("medicine_id", "disease_id"),
    "broad_groups": ("disease_id",),
    "combination_only": ("medicine_id",),
    "diagnostic": ("medicine_id", "disease_id"),
    "wider_labels": ("medicine_id", "disease_id"),
    "abbreviations": ("abbreviation",),
    "discontinued": ("medicine_id", "disease_id"),
    "hidden_descriptions": ("id",),
    "trial_link_drops": ("disease_id", "nct_id"),  # ticket G19
    "protein_symbols": ("ensembl_id",),  # ticket PP-1b
    "card_notes": ("medicine_id", "disease_id"),  # ticket LBL1
    "narrower_hand": ("medicine_id", "disease_id"),  # ticket NARROW1
    "source_unlinks": ("medicine_id", "disease_id", "url"),  # ticket CORR5
    "trial_remaps": ("disease_id", "nct_id"),  # ticket REMAP1
    "trial_drops": ("disease_id", "nct_id"),  # ticket OBS34
    "tree_cuts": ("id",),  # ticket CORR8c
    "label_lines": ("id", "medicine_id", "disease_id"),  # ticket SAFE8
    "stop_reason_hidden": ("nct_id", "group"),  # ticket INT1; kept last: the snapshot only grows at the end
})
IDENTITY["salt_parents"] = ("id",)


def hand_list_entries(name):
    """Every entry of moonlight/<name>.json as written, id and report included.

    salt_parents.json is a dict keyed by salt id; here each row is a list
    item with its key written as "salt_id" (the shape of the snapshot).
    """
    held = _json.loads((_LISTS / f"{name}.json").read_text(encoding="utf-8"))
    if name == "salt_parents":
        return [{"salt_id": key, **row} for key, row in held.items()]
    return held


def pinned_id(name, medicine_id, disease_id=None):
    """The permanent id pinned for a pair in fixtures/correction_ids.json.

    A salt row is asked for by its salt id alone. Raises KeyError for a pair
    that was never pinned (or a list that carries no ids).
    """
    pinned = _json.loads(_ID_PIN.read_text(encoding="utf-8"))
    key = f"{name}|{medicine_id}" if name == "salt_parents" else f"{name}|{medicine_id}|{disease_id}"
    return pinned[key]


def by_id(name, *ids):
    """The entries of a list with these ids, in the order the ids are given.

    Each id must be on exactly one entry, else AssertionError. The entries
    come back as written (id included): wrap them in without_correction_id
    to compare them with a hand-written row.
    """
    entries = hand_list_entries(name)
    found = []
    for one in ids:
        hit = [entry for entry in entries if entry.get("id") == one]
        assert len(hit) == 1, f"{name}.json: id {one} is on {len(hit)} entries, not 1"
        found.append(hit[0])
    return found


def own_entries(name, pairs):
    """A ticket's own entries, found by their permanent id.

    pairs are (medicine_id, disease_id). For the seven lists with ids the id is
    the one pinned for the pair, and the entry is found by that id. For a list
    with no ids the pair is the name of the entry. Returned in the order of
    pairs, as written in the file.
    """
    if name in HAND_LISTS_WITH_IDS:
        return by_id(name, *[pinned_id(name, *pair) for pair in pairs])
    entries = hand_list_entries(name)
    found = []
    for pair in pairs:
        hit = [entry for entry in entries
               if (entry["medicine_id"], entry["disease_id"]) == tuple(pair)]
        assert len(hit) == 1, f"{name}.json: {pair} is on {len(hit)} entries, not 1"
        found.append(hit[0])
    return found


def in_file_order(name, entries):
    """True when these entries stand in the file in the order given (not necessarily next to each other)."""
    where = {}
    for place, entry in enumerate(hand_list_entries(name)):
        where.setdefault(_key(name, entry), place)
    places = [where[_key(name, entry)] for entry in entries]
    return places == sorted(places) and len(set(places)) == len(places)


def _key(name, entry):
    return tuple(entry[field] for field in IDENTITY[name])


def _pair(row):
    """(medicine_id, disease_id) of a hand-written row: a dict, a (medicine, disease) pair or a numbered tuple (n, medicine, disease, ...)."""
    if isinstance(row, dict):
        return (row["medicine_id"], row["disease_id"])
    return tuple(row) if len(row) == 2 else (row[1], row[2])


def own_in_order(name, rows, adjacent=False):
    """A ticket's own rows, found by id, which must stand in the file in this order.

    With adjacent=True they must also stand next to each other (a ticket that
    appended its rows as one block). Returns the entries as written, id included.
    """
    own = own_entries(name, [_pair(row) for row in rows])
    assert in_file_order(name, own), f"{name}.json: these entries are not in the expected order"
    if adjacent:
        places = [hand_list_entries(name).index(entry) for entry in own]
        assert places == list(range(places[0], places[0] + len(places))), (
            f"{name}.json: these entries are not next to each other")
    return own
