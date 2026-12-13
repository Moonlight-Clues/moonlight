"""Ticket REMAP1 (MAIN 13, 13 Dec 2026). Two samarium lexidronam trial remaps.

Open Targets linked NCT00429507 and NCT01886105 to plain Samarium (CHEMBL4300244).
Each trial is remapped to Samarium Lexidronam Pentasodium (CHEMBL2110561), logged on
/corrections, and allowed on trialgap_allow.json. Talaporfin NCT01924273 is out of scope.

No network. Sorts among zz.
"""

import json
import pathlib
from unittest.mock import patch

import pytest

from moonlight import corrections_page, engine
from moonlight.engine import sort_into_tabs
from moonlight.fetch import FAMILY_FIX_SETTING, DrugFact, OnList
from moonlight.filter import sort_paths
from moonlight.records import Medicine, MedicineForm

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOON = ROOT / "moonlight"
BREAST = "MONDO_0007254"
OSTEO = "MONDO_0009807"
FROM_ID = "CHEMBL4300244"
TO_ID = "CHEMBL2110561"
NCT_BREAST = "NCT00429507"
NCT_OSTEO = "NCT01886105"
LINK_BREAST = f"https://clinicaltrials.gov/study/{NCT_BREAST}"
LINK_OSTEO = f"https://clinicaltrials.gov/study/{NCT_OSTEO}"
REASON = "The trial uses samarium lexidronam (153Sm-EDTMP), not plain samarium."
MARK = "# signed Shreshth 2026-12-13"
SALT = dict(all_seen=False, missing_ids=("CHEMBL_SALT",), missing_stages=(("CHEMBL_SALT", "UNKNOWN"),))


@pytest.fixture(autouse=True)
def _fresh():
    engine.forget_trial_remaps()
    engine.forget_trialgap_allow()
    yield
    engine.forget_trial_remaps()
    engine.forget_trialgap_allow()


def _form(medicine_id, name, best="APPROVAL", stage="PHASE_2"):
    return MedicineForm(id=medicine_id, name=name, best_stage=best, disease_stage=stage)


def _entry(family_id, name, nct, stage="PHASE_2", best="APPROVAL", **extra):
    link = f"https://clinicaltrials.gov/study/{nct}"
    return OnList(
        medicine=Medicine(name=name, forms=(_form(family_id, name, best, stage),)),
        reports=((link, stage),),
        study_links=(link,),
        **SALT,
        **extra,
    )


def _rows():
    return json.loads((MOON / "trial_remaps.json").read_text(encoding="utf-8"))


def test_the_two_remap_rows_are_on_trial_remaps_json_once():
    rows = _rows()
    assert len(rows) == 2
    for row in rows:
        assert set(row) == engine.TRIAL_REMAP_KEYS
        assert row["from_medicine_id"] == FROM_ID
        assert row["to_medicine_id"] == TO_ID
    pairs = {(row["disease_id"], row["nct_id"]) for row in rows}
    assert pairs == {(BREAST, NCT_BREAST), (OSTEO, NCT_OSTEO)}
    assert {row["id"] for row in rows} == {"C-430", "C-431"}
    assert all(row["reason"] == REASON for row in rows)


def test_the_remap_line_and_reason_are_pinned_and_signed():
    assert corrections_page.TRIAL_REMAP_LINE == "Trial moved to the medicine it tests"
    assert corrections_page.TRIAL_REMAP_REASON == REASON
    source = (MOON / "corrections_page.py").read_text(encoding="utf-8")
    for line in (corrections_page.TRIAL_REMAP_LINE, corrections_page.TRIAL_REMAP_REASON):
        hits = [row for row in source.splitlines() if line in row]
        assert hits and all(row.rstrip().endswith(MARK) for row in hits), line


def test_each_remap_row_appears_on_the_corrections_log():
    rows = _rows()
    shown = corrections_page.rows()
    for row in rows:
        match = [r for r in shown if r.correction_id == row["id"]]
        assert len(match) == 1
        assert match[0].lines == (corrections_page.TRIAL_REMAP_LINE, row["reason"])
        assert match[0].source == row["source"]


def test_apply_remap_moves_the_trial_to_lexidronam(monkeypatch):
    monkeypatch.setenv(FAMILY_FIX_SETTING, "1")
    facts = {TO_ID: DrugFact(id=TO_ID, name="SAMARIUM LEXIDRONAM PENTASODIUM", best_stage="APPROVAL",
                             withdrawn=False, parent_id=None, parent_name=None)}
    with patch.object(engine.fetch, "fetch_drug_facts", return_value=facts):
        raw = [_entry(FROM_ID, "Samarium", NCT_BREAST)]
        remapped = engine.apply_trial_remaps(raw, BREAST)
    assert len(remapped) == 2
    from_row = next(e for e in remapped if e.medicine.forms[0].id == FROM_ID)
    to_row = next(e for e in remapped if e.medicine.forms[0].id == TO_ID)
    assert from_row.reports == () and from_row.study_links == ()
    assert to_row.reports[0][0] == LINK_BREAST
    allowed = engine.trialgap_allowed()
    assert (BREAST, TO_ID) in allowed
    assert (BREAST, FROM_ID) not in allowed
    tabs = sort_into_tabs(sort_paths([]), [], [], [], on_list=remapped, disease_id=BREAST)
    assert [card.id for card in tabs.more_in_trials] == [TO_ID]
    assert FROM_ID not in {card.id for card in tabs.new_in_trials + tabs.more_in_trials}


def test_osteosarcoma_remap_is_listed_and_allowed():
    engine.forget_trial_remaps()
    rows = _rows()
    osteo_row = next(r for r in rows if r["disease_id"] == OSTEO)
    assert osteo_row["nct_id"] == NCT_OSTEO
    assert (OSTEO, TO_ID) in engine.trialgap_allowed()