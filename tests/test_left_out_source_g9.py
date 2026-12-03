"""Ticket G9, Kashish's decision 9 (3 Dec 2026): every left_out.json entry added
after 3 Dec 2026 carries a "source" field: a link, or a DECISIONS.md reference
(like "DECISIONS.md 2026-12-03").

The entries that stood in the file on 3 Dec are exempt. They are named, by
medicine and disease, in fixtures/left_out_exempt_g9.json. That file is never
added to: a new entry has to carry its source instead.

The engine accepts an optional "source" on a left-out entry
(engine.LEFT_OUT_EXTRA_KEY); the last tests below check that.
"""

import json
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
EXEMPT = ROOT / "fixtures" / "left_out_exempt_g9.json"

LINK = re.compile(r"^https?://\S+$")
DECISIONS_REFERENCE = re.compile(r"^DECISIONS\.md( \S.*)?$")


def is_a_source(value):
    return isinstance(value, str) and bool(LINK.match(value) or DECISIONS_REFERENCE.match(value))


def pair(entry):
    return (entry["medicine_id"], entry["disease_id"])


def entries_needing_a_source(entries, exempt):
    return [entry for entry in entries if pair(entry) not in exempt]


def load_exempt():
    return {pair(entry) for entry in json.loads(EXEMPT.read_text(encoding="utf-8"))}


def test_every_entry_added_after_3_dec_has_a_source():
    entries = json.loads(LEFT_OUT.read_text(encoding="utf-8"))
    bad = [pair(entry) for entry in entries_needing_a_source(entries, load_exempt())
           if not is_a_source(entry.get("source"))]
    assert not bad, f"left_out.json entries with no source (a link or a DECISIONS.md reference): {bad}"


def test_the_exempt_entries_are_still_in_the_list_and_nothing_else_is_exempt():
    entries = json.loads(LEFT_OUT.read_text(encoding="utf-8"))
    assert load_exempt() <= {pair(entry) for entry in entries}
    assert len(load_exempt()) == 61  # the entries of 3 Dec; this number never grows


def test_the_rule_on_made_up_rows():
    exempt = {("CHEMBL1", "MONDO_1")}
    old = {"medicine_id": "CHEMBL1", "disease_id": "MONDO_1", "date": "2026-11-19"}
    bare = {"medicine_id": "CHEMBL2", "disease_id": "MONDO_1", "date": "2026-12-04"}
    linked = dict(bare, source="https://example.org/label")
    cited = dict(bare, source="DECISIONS.md 2026-12-03")
    assert entries_needing_a_source([old, bare, linked, cited], exempt) == [bare, linked, cited]
    assert [e for e in [bare, linked, cited] if is_a_source(e.get("source"))] == [linked, cited]


@pytest.mark.parametrize("value", [None, "", "label", "ftp://x", "see DECISIONS.md", "https://", 5])
def test_a_source_must_be_a_link_or_a_decisions_reference(value):
    assert not is_a_source(value)


# ---- the engine reads a "source" (G9, decision 9) ----

from unittest import mock  # noqa: E402

from moonlight import engine  # noqa: E402

NEW_ENTRY = {"medicine_id": "CHEMBL999", "disease_id": "MONDO_9", "date": "2026-12-04"}


def read_with(entries):
    with mock.patch.object(engine, "_read_left_out", return_value=entries):
        return engine.left_out_by_hand()


def test_a_new_entry_with_a_source_loads():
    assert read_with([dict(NEW_ENTRY, source="https://example.org/label")]) == {("CHEMBL999", "MONDO_9")}
    assert read_with([dict(NEW_ENTRY, source="DECISIONS.md 2026-12-03")]) == {("CHEMBL999", "MONDO_9")}


def test_an_entry_with_a_source_and_a_correction_id_loads():
    assert read_with([dict(NEW_ENTRY, id="C-999", source="https://example.org/x")]) == {("CHEMBL999", "MONDO_9")}


def test_an_entry_without_a_source_still_loads_the_old_ones_need_this():
    assert read_with([NEW_ENTRY]) == {("CHEMBL999", "MONDO_9")}


@pytest.mark.parametrize("bad", [dict(NEW_ENTRY, source=""), dict(NEW_ENTRY, source=5),
                                 dict(NEW_ENTRY, source="a label"), dict(NEW_ENTRY, reason="x"),
                                 dict(NEW_ENTRY, source="https://e.org/x", reason="x")])
def test_a_bad_source_or_any_other_extra_key_is_still_refused(bad):
    with pytest.raises(ValueError):
        read_with([bad])
