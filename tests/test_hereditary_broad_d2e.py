"""Ticket D2-E (Kashish's decision 4 A, 3 Dec 2026). "Hereditary disease" is
too broad for a wider-group box.

"Hereditary disease" holds almost every genetic disease, so a medicine
approved only for that group (asfotase alfa on fragile X and on heritable PAH)
says nothing about the disease whose page shows it. The group goes on
moonlight/broad_groups.json under the rule of ticket 3.18 (decision 25N-9):
a card that reaches the folded wider-group box only through a listed group is
not shown. A card that also reaches it through a group not on the list stays.

Saved files only, no network: tests/fixtures/pages_p4/proof_cut_26_09.sqlite.xz
(everything 18 diseases' pages read from the published 26.09 copy, which holds
fragile X and heritable PAH) and live_answers.json.gz, as test_pages_p4 uses.
"""

import json
import lzma
import pathlib
import sqlite3
import sys
from unittest.mock import patch

import pytest

from moonlight import api, engine, fetch, ot_copy
from moonlight.engine import parent_label

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_pages as P4  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "pages_p4"
HEREDITARY = "MONDO_0003847"
FRAGILE_X, HPAH, PAH = "MONDO_0010383", "MONDO_0017148", "MONDO_0015924"
HEREDITARY_LABEL = parent_label(["hereditary disease"])
PAH_LABEL = parent_label(["pulmonary arterial hypertension"])
ASFOTASE = "asfotase alfa"

# Every hand list as the site reads it (the conftest empties some by default), as test_pages_p4 does.
pytestmark = [pytest.mark.salt_parents, pytest.mark.wider_labels, pytest.mark.pmda_summaries,
              pytest.mark.approval_years]


@pytest.fixture(scope="module")
def cut(tmp_path_factory):
    path = tmp_path_factory.mktemp("d2e") / "proof_cut.sqlite"
    path.write_bytes(lzma.decompress((FIX / "proof_cut_26_09.sqlite.xz").read_bytes()))
    return path


def _rows(cut, broad):
    """The facts of fragile X and heritable PAH, as the build makes them, with
    the broad-groups file as `broad` (None = the real file)."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(fetch, "_post_json", fetch._post_json)
        mp.setattr(fetch, "_send", fetch._send)
        mp.setenv(ot_copy.FILE_ENV, str(cut))
        import conftest
        mp.setattr(conftest, "_years_on", True)
        if broad is not None:
            mp.setattr(engine, "_read_broad_groups", lambda: broad)
        P4.start_app(cut)
        try:
            out = {}
            for disease_id in (FRAGILE_X, HPAH):
                api.forget_answers()
                out[disease_id] = P4.build_row(disease_id, None)
            return out
        finally:
            P4.stop_app()
            ot_copy.forget()
            api.forget_answers()


def _real_list():
    return json.loads((ROOT / "moonlight" / "broad_groups.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def after(cut):
    return _rows(cut, None)


@pytest.fixture(scope="module")
def before(cut):
    """The same pages with "hereditary disease" taken off the list."""
    return _rows(cut, [e for e in _real_list() if e["disease_id"] != HEREDITARY])


def names(row):
    return [card["medicine"] for card in row["facts"].get("wider_group") or []]


# ---- the entry ----

def test_the_list_holds_hereditary_disease_in_the_files_format():
    entries = [e for e in _real_list() if e["disease_id"] == HEREDITARY]
    assert len(entries) == 1
    entry = entries[0]
    assert set(entry) == {"disease_id", "name", "date", "reason"}
    assert entry["name"] == "hereditary disease" and entry["date"] == "2026-12-03" and entry["reason"]
    assert HEREDITARY in engine.broad_group_ids()


def test_the_id_is_the_copys_own_hereditary_disease_and_both_pages_sit_inside_it(cut):
    lite = sqlite3.connect(cut)
    name, = lite.execute("select name from disease where id = ?", (HEREDITARY,)).fetchone()
    assert name == "hereditary disease"
    for disease_id in (FRAGILE_X, HPAH):
        parents, = lite.execute("select parents from disease where id = ?", (disease_id,)).fetchone()
        assert HEREDITARY in json.loads(parents)


# ---- the pages, before and after ----

def test_before_fragile_x_shows_asfotase_alfa_through_hereditary_disease(before):
    row = before[FRAGILE_X]
    assert names(row) == ["Asfotase Alfa"] or [n.casefold() for n in names(row)] == [ASFOTASE]
    assert row["facts"]["wider_group"][0]["label"] == HEREDITARY_LABEL
    assert row["approved_wider"] == 1


def test_fragile_x_has_no_wider_group_card(after):
    row = after[FRAGILE_X]
    assert not row["facts"].get("wider_group")
    assert row["approved_wider"] == 0
    assert row["approved_main"] == 0 and row["trials_tab"] >= 1  # its page stays listed
    assert row["level"] == "listed"


def test_heritable_pah_keeps_its_13_pah_group_cards(after, before):
    assert len(before[HPAH]["facts"]["wider_group"]) == 14
    cards = after[HPAH]["facts"]["wider_group"]
    assert len(cards) == 13 and after[HPAH]["approved_wider"] == 13
    assert {card["label"] for card in cards} == {PAH_LABEL}
    assert ASFOTASE not in {n.casefold() for n in names(after[HPAH])}
    # The 13 are the same 13 cards as before, untouched.
    kept = [c for c in before[HPAH]["facts"]["wider_group"] if c["label"] != HEREDITARY_LABEL]
    assert cards == kept
    assert after[HPAH]["approved_main"] == 0


def test_nothing_else_on_the_two_pages_changes(after, before):
    for disease_id in (FRAGILE_X, HPAH):
        a, b = after[disease_id]["facts"], before[disease_id]["facts"]
        assert {k: v for k, v in a.items() if k != "wider_group"} == \
            {k: v for k, v in b.items() if k != "wider_group"}


# ---- the rule, unchanged: a group not on the list still shows ----

def test_a_card_through_a_group_not_on_the_list_still_shows(before):
    # Heritable PAH's other wider group, pulmonary arterial hypertension, is not on the list.
    assert PAH not in engine.broad_group_ids()
    assert len(before[HPAH]["facts"]["wider_group"]) - 1 == 13
