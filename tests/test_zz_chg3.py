"""Ticket CHG3. An approval we added by hand is not an Open Targets change.

A pair in moonlight/approvals.json gets no "newly listed as approved" line. It gets no "no longer in trials"
line either, unless Open Targets itself no longer has a trial row for the pair.

No network. The built files and the copy are tiny ones made here; approvals.json is the real file.
"""

import importlib.util
import json
import pathlib
import sqlite3

import pytest

from moonlight import what_changed

ROOT = pathlib.Path(__file__).resolve().parent.parent

PAIRS = [
    ("MONDO_0005090", "schizophrenia", "Schizophrenia", "CHEMBL21536", "Xanomeline"),
    ("MONDO_0002009", "major-depressive-disorder", "Major depressive disorder", "CHEMBL3306803", "Lumateperone"),
]


def _script():
    spec = importlib.util.spec_from_file_location("chg3_build_changes", ROOT / "scripts" / "build_changes.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


def _built(tmp_path, monkeypatch, disease_id, slug, disease, medicine_id, name, ot_stage="PHASE_3"):
    """The document for one pair: in trials in the previous release, on the Approved list now."""
    pages = tmp_path / "pages.sqlite"
    con = sqlite3.connect(pages)
    con.execute("create table build (key text primary key, value text)")
    con.executemany("insert into build values (?, ?)",
                    [("release", "26.12"), ("copy_built", "2026-12-06T23:31:57Z")])
    con.execute("create table page (id text, slug text, name text, level text, facts text)")
    con.execute("insert into page values (?, ?, ?, 'listed', ?)",
                (disease_id, slug, disease, json.dumps({"approved": [{"id": medicine_id, "medicine": name}]})))
    con.commit()
    con.close()
    medicines = tmp_path / "medicines.sqlite"
    con = sqlite3.connect(medicines)
    con.execute("create table medicine (id text, slug text, name text, page text, diseases text, extra text, "
                "proteins text, forms text)")
    diseases = {"approved": [{"disease_id": disease_id, "disease_slug": slug, "disease_name": disease, "card": {}}]}
    con.execute("insert into medicine values (?, ?, ?, 'full', ?, ?, '[]', ?)",
                (medicine_id, name.lower(), name, json.dumps(diseases),
                 json.dumps({"wide_groups": [], "corrections": 0}), json.dumps([name])))
    con.commit()
    con.close()
    copy = tmp_path / "copy.sqlite"
    con = sqlite3.connect(copy)
    con.execute("create table drug (id text primary key, parent_id text)")
    con.execute("create table indication (drug_id text, disease_id text, stage text)")
    con.execute("insert into drug values (?, null)", (medicine_id,))
    if ot_stage:
        con.execute("insert into indication values (?, ?, ?)", (medicine_id, disease_id, ot_stage))
    con.commit()
    con.close()
    previous = tmp_path / "previous.json"
    previous.write_text(json.dumps({
        "release": "26.09", "disease_ids": [disease_id], "medicine_ids": [medicine_id],
        "diseases": {disease_id: {"t": [[medicine_id, name]]}},
        "medicines": {medicine_id: {"t": [[disease_id, disease]]}},
    }), encoding="utf-8")
    script = _script()
    monkeypatch.setattr(script, "COPY", copy, raising=False)
    return script.build(pages, medicines, previous)[0]


def _texts(document, disease_id, medicine_id):
    return ([line.text for line in what_changed.lines_for_disease(disease_id, document, [])],
            [line.text for line in what_changed.lines_for_medicine([medicine_id], document, [])])


@pytest.mark.parametrize("pair", PAIRS, ids=[pair[4] for pair in PAIRS])
def test_our_own_approval_is_not_an_open_targets_change(tmp_path, monkeypatch, pair):
    document = _built(tmp_path, monkeypatch, *pair)
    assert _texts(document, pair[0], pair[3]) == ([], [])


@pytest.mark.parametrize("pair", PAIRS, ids=[pair[4] for pair in PAIRS])
def test_a_trial_row_open_targets_dropped_keeps_its_line(tmp_path, monkeypatch, pair):
    disease_id, _slug, disease, medicine_id, name = pair
    document = _built(tmp_path, monkeypatch, *pair, ot_stage=None)
    assert _texts(document, disease_id, medicine_id) == (
        [f"Open Targets 26.12 compared with 26.09: no longer in trials for this disease: {name}."],
        [f"Open Targets 26.12 compared with 26.09: no longer in trials for: {disease}."])


def test_an_open_targets_approval_not_on_our_list_keeps_its_line(tmp_path, monkeypatch):
    document = _built(tmp_path, monkeypatch, "MONDO_0005090", "schizophrenia", "Schizophrenia",
                      "CHEMBL_NOT_OURS", "Testmed", ot_stage="APPROVAL")
    disease, medicine = _texts(document, "MONDO_0005090", "CHEMBL_NOT_OURS")
    assert "Open Targets 26.12 compared with 26.09: newly listed as approved for this disease: Testmed." in disease
    assert "Open Targets 26.12 compared with 26.09: newly listed as approved for: Schizophrenia." in medicine
