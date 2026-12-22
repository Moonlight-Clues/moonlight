"""Ticket CORR8a (MAIN 13, 13 Dec 2026). 147 UNSIGNED wrong-approval rows on corrections.json.

Source: tests/fixtures/corr8a/CORR8_proposal.csv. The full list is docs/reports/corr8a_list.md.
"""

import csv
import json
import pathlib

import pytest

from moonlight import engine

import corr8_restore  # noqa: E402

pytestmark = pytest.mark.corr8

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORRECTIONS = ROOT / "moonlight" / "corrections.json"
CSV = ROOT / "tests" / "fixtures" / "corr8a" / "CORR8_proposal.csv"
LOG = ROOT / "docs" / "reports" / "corr8a_list.md"
MOONLIGHT_JSON = ROOT / "moonlight"
FIRST_ID, LAST_ID = 434, 580
THE_DAY = "2026-12-13"

COMBO = engine.COMBINATION_NOTE
SECOND = engine.SECOND_NOTE


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _csv_rows():
    return list(csv.DictReader(CSV.read_text(encoding="utf-8").splitlines()))


def _expected_note(decision):
    if decision in ("Supplement or medical food", "Kit or inactive ingredient"):
        return COMBO
    return SECOND


def _ours():
    return [row for row in _load(CORRECTIONS) if FIRST_ID <= int(row["id"].split("-")[1]) <= LAST_ID]


def test_every_csv_pair_is_one_correction_with_c434_through_c580():
    csv_rows = _csv_rows()
    assert len(csv_rows) == 147
    ours = _ours()
    # Ticket SAFE4 (MAIN 17) removed C-537, idelalisib on indolent lymphoma; the number is not used again.
    assert [row["id"] for row in ours] == [f"C-{n}" for n in range(FIRST_ID, LAST_ID + 1) if n != 537]
    assert len(ours) == 146
    by_pair = {(row["medicine_id"], row["disease_id"]): row for row in ours}
    for row in csv_rows:
        pair = (row["medicine_id"], row["disease_id"])
        if pair == ("CHEMBL2216870", "MONDO_0017594"):  # SAFE4: C-537 removed
            assert pair not in by_pair
            continue
        assert pair in by_pair
        entry = by_pair[pair]
        assert set(entry) == {"id", "medicine_id", "disease_id", "date", "note", "label"}
        assert entry["date"] == THE_DAY
        assert entry["note"] == _expected_note(row["decision"])
        assert entry["label"] == row["dailymed_url"].strip()
        assert engine.warning_words(entry["disease_id"])[entry["medicine_id"]] == entry["note"]
    all_pairs = [(row["medicine_id"], row["disease_id"]) for row in _load(CORRECTIONS)]
    assert len(all_pairs) == len(set(all_pairs))


def test_older_tests_see_the_list_without_corr8as_rows():
    kept = corr8_restore.without_corr8(_load(CORRECTIONS))
    assert not any(row.get("id") in corr8_restore.CORR8_IDS for row in kept)
    assert len(_load(CORRECTIONS)) - len(kept) == 146  # SAFE4 removed C-537


def test_no_other_hand_list_file_changed_except_corrections_and_names():
    """CORR8a's rows belong only in moonlight/corrections.json and moonlight/names.json."""
    allowed = {"corrections.json", "names.json"}
    corr8_ids = {f"C-{n}" for n in range(FIRST_ID, LAST_ID + 1)}
    for path in sorted(MOONLIGHT_JSON.glob("*.json")):
        if path.name in allowed:
            continue
        text = path.read_text(encoding="utf-8")
        for cid in corr8_ids:
            assert f'"{cid}"' not in text, path.name


def test_corr8a_log_lists_all_147_rows():
    text = LOG.read_text(encoding="utf-8")
    for cid in (f"C-{n}" for n in range(FIRST_ID, LAST_ID + 1)):
        assert cid in text