"""Ticket CORR2a, batch 1 of 5. Dead Source record links swapped for the same product's current label.

Each row of moonlight/source_overrides.json changes one thing: the link a card shows as its
Source record. The first tests use made-up rows (made-up ids, made-up addresses) to show that
swapping a link moves only that link: no line, box, count or flag, and no other card. The last
test reads the real list and checks this batch's rows are on it.

Named to sort last, so CI's four parts keep every other file where it is. No network.
"""

import dataclasses
from unittest.mock import patch

import pytest

from moonlight import engine

SET = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
OLD = SET + "00000000-0000-4000-8000-00000000000a"
NEW = SET + "00000000-0000-4000-8000-00000000000b"
MADE_UP = (("CHEMBL9990001", "MONDO_9990001"), ("CHEMBL9990001", "MONDO_9990002"),
           ("CHEMBL9990002", "MONDO_9990001"))
BATCH = [('CHEMBL57', 'MONDO_0012268', 'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5f6c3eed-2a5d-46ed-9a7c-59715f338a15'), ('CHEMBL57', 'MONDO_0005639', 'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5f6c3eed-2a5d-46ed-9a7c-59715f338a15'), ('CHEMBL57', 'MONDO_0005109', 'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5f6c3eed-2a5d-46ed-9a7c-59715f338a15'), ('CHEMBL57', 'MONDO_0005797', 'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5f6c3eed-2a5d-46ed-9a7c-59715f338a15'), ('CHEMBL57', 'EFO_1001348', 'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5f6c3eed-2a5d-46ed-9a7c-59715f338a15'), ('CHEMBL820', 'MONDO_0006115', 'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5cb9d285-1803-4a99-946a-d0b239b32df6'), ('CHEMBL820', 'MONDO_0011996', 'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5cb9d285-1803-4a99-946a-d0b239b32df6'), ('CHEMBL820', 'MONDO_0021367', 'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5cb9d285-1803-4a99-946a-d0b239b32df6'), ('CHEMBL1200370', 'MONDO_0011438', 'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=d449d7e2-5c25-406d-87ab-30809d292476'), ('CHEMBL532', 'MONDO_0011438', 'https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=d449d7e2-5c25-406d-87ab-30809d292476')]


def _rows():
    return [{"medicine_id": m, "disease_id": d, "url": NEW, "date": "2026-12-09",
             "note": "Dead link swapped for the same product's current label.",
             "evidence_file": "corr2_dead_links.md"} for m, d in MADE_UP]


def _card(medicine_id):
    return engine.ApprovedMedicine(id=medicine_id, name="x", forms=("x",), clue=None, listed_sources=(OLD,))


def test_a_made_up_row_changes_only_the_source_record_link():
    with patch.object(engine, "_read_source_overrides", return_value=_rows()):
        for medicine_id, disease_id in MADE_UP:
            before = _card(medicine_id)
            assert before.source_record == OLD
            after, = engine.override_sources([before], disease_id)
            assert after.source_record == NEW
            assert after == dataclasses.replace(before, source_override=NEW)


def test_a_made_up_row_leaves_other_cards_alone():
    with patch.object(engine, "_read_source_overrides", return_value=_rows()):
        other_disease, other_medicine = _card("CHEMBL9990001"), _card("CHEMBL9990003")
        assert engine.override_sources([other_disease], "MONDO_9990003") == [other_disease]
        assert engine.override_sources([other_medicine], "MONDO_9990001") == [other_medicine]


def test_a_made_up_row_keeps_the_order_and_count_of_cards():
    with patch.object(engine, "_read_source_overrides", return_value=_rows()):
        cards = [_card("CHEMBL9990003"), _card("CHEMBL9990001"), _card("CHEMBL9990002")]
        out = engine.override_sources(cards, "MONDO_9990001")
        assert [c.id for c in out] == [c.id for c in cards]
        assert [c.source_record for c in out] == [OLD, NEW, NEW]


def test_this_batchs_rows_are_on_the_real_list_with_the_new_link():
    links = engine.source_overrides()
    for medicine_id, disease_id, url in BATCH:
        assert links[(medicine_id, disease_id)] == url
        assert url.startswith(SET)
    assert len(BATCH) <= 10
