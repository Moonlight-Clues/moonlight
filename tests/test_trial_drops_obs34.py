"""Ticket OBS34 (MAIN 13, Shreshth, 13 Dec 2026). Fowler syndrome (MONDO_0009168) is a fetal brain
vasculopathy. Its one trial, NCT02428881, is "Botulinum Toxin A Injections in Patients With Fowler's
Syndrome": onabotulinumtoxinA for urinary retention (arms: complete retention, obstructed voiding), the
other Fowler's syndrome of the same name. Open Targets links the trial to MONDO_0009168; the register's
condition links it to Urinary retention (HP_0000016, Nephrology and urology).

moonlight/trial_drops.json is a new hand list in the correction number sequence. Row C-433 takes the
trial off MONDO_0009168 only and keeps it on HP_0000016. Shreshth signed it (MAIN 13, 13 Dec 2026):
the Botox card on the Fowler page shows 0 trials, not 1. An unsigned row changes no page and is not
listed on /corrections. A signed row is listed there like a trial_remaps row. No network.
"""

import json
import pathlib
from unittest.mock import patch

import pytest

from moonlight import correction_ids, corrections_page, departments as dep, engine
from moonlight.fetch import OnList
from moonlight.records import Medicine, MedicineForm

ROOT = pathlib.Path(__file__).resolve().parent.parent
FOWLER, RETENTION, NCT = "MONDO_0009168", "HP_0000016", "NCT02428881"
BOTOX = "CHEMBL1201477"  # any id: the drop works on the trial link, not the medicine
LINK = f"https://clinicaltrials.gov/study/{NCT}"
OTHER = "https://clinicaltrials.gov/study/NCT00000001"


@pytest.fixture(autouse=True)
def _fresh():
    engine.forget_trial_drops()
    yield
    engine.forget_trial_drops()


def _file():
    return json.loads((ROOT / "moonlight" / "trial_drops.json").read_text(encoding="utf-8"))


def _entry(*links, stage="PHASE_2"):
    form = MedicineForm(id=BOTOX, name="Botox", best_stage="APPROVAL", disease_stage=stage)
    return OnList(medicine=Medicine(name="Botox", forms=(form,)),
                  reports=tuple((link, stage) for link in links), study_links=tuple(links))


def _signed(rows=None):
    rows = rows if rows is not None else _file()
    return [dict(row, signed_by="Shreshth", signed_on="2026-12-13") for row in rows]


def _unsigned(rows=None):
    rows = rows if rows is not None else _file()
    return [dict(row, signed_by="", signed_on="") for row in rows]


def test_the_file_holds_one_row_c433_for_fowler_and_nct02428881_signed_by_shreshth():
    rows = _file()
    assert len(rows) == 1
    row = rows[0]
    assert row["id"] == "C-433"
    assert (row["disease_id"], row["nct_id"]) == (FOWLER, NCT)
    assert row["medicine_id"] == "CHEMBL1201574"  # onabotulinumtoxinA, as Open Targets files the trial
    assert row["source"] == LINK
    assert (row["signed_by"], row["signed_on"]) == ("Shreshth", "2026-12-13")
    assert "HP_0000016" in row["reason"]
    assert engine.trial_drops() == rows
    assert engine.dropped_trials(FOWLER) == frozenset({NCT})
    assert engine.dropped_trials(RETENTION) == frozenset()


def test_c433_is_in_the_correction_number_sequence_and_the_next_free_id_is_after_corr8a():
    found = correction_ids.identities()
    assert found[f"trial_drops|{FOWLER}|{NCT}"] == "C-433"
    assert "C-433" not in [v for k, v in found.items() if not k.startswith("trial_drops|")]
    assert correction_ids.next_id() == "C-710"  # SAFE9 C-700..C-709; CORR8a C-434..C-580; CORR8b C-590; C-581..C-589 for CORR8c; SAFE1 C-591..C-594; SAFE2 C-595..C-602; SAFE5 C-624..C-628 (C-627 held); SAFE6 C-629..C-646; SAFE7 C-647..C-660; SAFE8 C-661..C-698 (9 taken out); SAFE8B C-699


def test_unsigned_nothing_changes():
    with patch.object(engine, "_read_trial_drops", return_value=_unsigned()):
        assert engine.dropped_trials(FOWLER) == frozenset()
        raw = [_entry(LINK)]
        assert engine.apply_trial_drops(raw, FOWLER) == raw


def test_signed_the_trial_leaves_fowler_and_stays_on_urinary_retention():
    with patch.object(engine, "_read_trial_drops", return_value=_signed()):
        assert engine.dropped_trials(FOWLER) == frozenset({NCT})
        assert engine.dropped_trials(RETENTION) == frozenset()
        assert engine.apply_trial_drops([_entry(LINK)], FOWLER) == []  # 1 trial to 0
        kept = [_entry(LINK)]
        assert engine.apply_trial_drops(kept, RETENTION) == kept


def test_signed_a_medicine_with_another_trial_keeps_that_trial():
    with patch.object(engine, "_read_trial_drops", return_value=_signed()):
        [left] = engine.apply_trial_drops([_entry(LINK, OTHER)], FOWLER)
    assert left.reports == ((OTHER, "PHASE_2"),)
    assert left.study_links == (OTHER,)


def test_signed_the_api_page_has_no_in_trials_card_for_the_dropped_trial():
    from moonlight.engine import sort_into_tabs
    from moonlight.filter import sort_paths
    with patch.object(engine, "_read_trial_drops", return_value=_signed()):
        on_list = engine.apply_trial_drops([_entry(LINK)], FOWLER)
    tabs = sort_into_tabs(sort_paths([]), [], [], [], on_list=on_list, disease_id=FOWLER)
    shown = tabs.new_in_trials + tabs.more_in_trials
    assert BOTOX not in {card.id for card in shown}


def test_urinary_retention_sits_in_nephrology_and_urology():
    row = dep.hand_list()[RETENTION]
    assert row.decision == dep.PLACE and row.signed and row.departments == ("nephrology-urology",)


@pytest.mark.parametrize("change", [
    {"signed_by": "Kashish", "signed_on": "2026-12-13"},
    {"signed_by": "Shreshth", "signed_on": ""},
    {"signed_by": "", "signed_on": "2026-12-13"},
    {"nct_id": "NCT123"},
    {"source": "https://example.org/NCT02428881"},
    {"id": "433"},
    {"reason": ""},
    {"medicine_id": "botox"},
    {"medicine_id": ""},
    {"extra": "x"},
])
def test_a_badly_made_row_stops_the_build(change):
    with patch.object(engine, "_read_trial_drops", return_value=[dict(_file()[0], **change)]):
        with pytest.raises(ValueError):
            engine.trial_drops()


def test_the_same_trial_twice_stops_the_build():
    row = _file()[0]
    with patch.object(engine, "_read_trial_drops", return_value=[row, dict(row, id="C-999")]):
        with pytest.raises(ValueError):
            engine.trial_drops()


def _page_rows(drops):
    real = corrections_page._read

    def read(name):
        return drops if name == "trial_drops" else real(name)
    with patch.object(corrections_page, "_read", side_effect=read):
        return corrections_page.rows()


def test_corrections_lists_the_signed_drop_like_a_trial_remap():
    assert "trial_drops" in corrections_page.LISTS
    assert corrections_page.LINK_FIELD["trial_drops"] == "source"
    row = _file()[0]
    match = [r for r in corrections_page.rows() if r.correction_id == "C-433"]
    assert len(match) == 1
    shown = match[0]
    assert shown.disease == "Fowler syndrome"
    assert shown.medicine == "Onabotulinumtoxina"
    assert shown.lines == (corrections_page.TRIAL_DROP_LINE, row["reason"])
    assert shown.source == LINK
    assert shown.date == "2026-12-13"
    assert corrections_page.TRIAL_DROP_LINE == "Trial taken off this disease"


def test_the_drop_line_is_signed_by_shreshth_and_pinned_word_for_word():
    source = (ROOT / "moonlight" / "corrections_page.py").read_text(encoding="utf-8")
    assert 'TRIAL_DROP_LINE = "Trial taken off this disease"  # signed Shreshth 2026-12-13\n' in source


def test_corrections_leaves_out_an_unsigned_drop():
    assert "C-433" not in {r.correction_id for r in _page_rows(_unsigned())}
    assert "C-433" in {r.correction_id for r in _page_rows(_file())}


def test_names_json_names_the_drop_rows_ids():
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_names", ROOT / "scripts" / "build_names.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    assert "trial_drops.json" in builder.ROOT_LISTS
    names = json.loads((ROOT / "moonlight" / "names.json").read_text(encoding="utf-8"))
    assert names["CHEMBL1201574"] == "ONABOTULINUMTOXINA"
    assert names[FOWLER] == "Fowler syndrome"
