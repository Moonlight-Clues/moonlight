"""Ticket NP1, part 1: the copy's moa table keeps Open Targets' targetName.

No network, no duckdb: fill_database is fed small rows, as tests/test_ot_copy_p2.py does.
A mechanism row of the old shape (chemblIds, actionType, targets) still builds, with no name.
"""

import importlib.util
import pathlib
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("build_ot_copy_np1", ROOT / "scripts" / "build_ot_copy.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ot = _load()


def _build(tmp_path, mechanisms):
    drugs = [("CHEMBL1483", "ALBENDAZOLE", "APPROVAL", None, []),
             ("CHEMBL25", "ASPIRIN", "APPROVAL", None, [])]
    indications = [("i1", "CHEMBL1483", "EFO_1", "APPROVAL", []), ("i2", "CHEMBL25", "EFO_1", "APPROVAL", [])]
    sources = ot.Sources(diseases=[], targets=[], drugs=drugs, warnings=[], mechanisms=mechanisms,
                         indications=indications, clinical_targets=[], reports=[])
    path = tmp_path / "db.sqlite"
    ot.fill_database(path, "26.09", sources, [], [], [], log=lambda line: None)
    with sqlite3.connect(path) as con:
        columns = [r[1] for r in con.execute("pragma table_info(moa)")]
        rows = con.execute("select drug_id, action_type, targets, target_name from moa order by seq").fetchall()
    return columns, rows


def test_moa_keeps_the_target_name_as_its_last_column(tmp_path):
    columns, rows = _build(tmp_path, [
        (["CHEMBL1483"], "INHIBITOR", [], "Tubulin"),
        (["CHEMBL25"], "INHIBITOR", ["ENSG00000095303"], "Cyclooxygenase"),
    ])
    assert columns == ["seq", "drug_id", "action_type", "targets", "target_name"]
    assert rows == [("CHEMBL1483", "INHIBITOR", "[]", "Tubulin"),
                    ("CHEMBL25", "INHIBITOR", '["ENSG00000095303"]', "Cyclooxygenase")]


def test_a_mechanism_row_without_a_name_still_builds(tmp_path):
    _, rows = _build(tmp_path, [(["CHEMBL1483"], "INHIBITOR", [])])
    assert rows == [("CHEMBL1483", "INHIBITOR", "[]", None)]


def test_the_real_build_reads_target_name_from_the_mechanism_files():
    text = (ROOT / "scripts" / "build_ot_copy.py").read_text(encoding="utf-8")
    assert "select chemblIds, actionType, targets, targetName " in text


# ------------------------------------------- part 2: scripts/build_target_organisms.py (no network)

def _load_organisms():
    spec = importlib.util.spec_from_file_location("build_target_organisms_np1",
                                                  ROOT / "scripts" / "build_target_organisms.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


org = _load_organisms()

CHEMBL = {
    "status.json": {"chembl_db_version": "ChEMBL_37", "chembl_release_date": "2026-05-01"},
    "mechanism.json?limit=1000&molecule_chembl_id__in=CHEMBL1483": {"mechanisms": [
        {"target_chembl_id": "CHEMBL2364705"}, {"target_chembl_id": "CHEMBL2364704"}]},
    "target/CHEMBL2364704.json": {"pref_name": "Tubulin", "organism": "Taeniidae", "tax_id": 6208},
    "target/CHEMBL2364705.json": {"pref_name": "Tubulin", "organism": "Nematoda", "tax_id": 6231},
}


def _tiny_files(tmp_path):
    med = tmp_path / "medicines.sqlite"
    with sqlite3.connect(med) as con:
        con.execute("create table medicine(id text, name text, proteins text, page text)")
        con.execute("create table form(id text primary key, medicine_id text)")
        con.executemany("insert into medicine values (?,?,?,?)", [
            ("CHEMBL1483", "Albendazole", "[]", "full"),
            ("CHEMBL25", "Aspirin", '[{"id": "ENSG00000095303"}]', "full"),   # has a protein row
            ("CHEMBL9", "Nonamed", "[]", "full"),                              # no target name
            ("CHEMBL8", "Shortone", "[]", "short")])                           # no full page
        con.executemany("insert into form values (?,?)", [("CHEMBL1483", "CHEMBL1483"), ("CHEMBL25", "CHEMBL25"),
                                                          ("CHEMBL9", "CHEMBL9"), ("CHEMBL8", "CHEMBL8")])
    copy = tmp_path / "copy.sqlite"
    with sqlite3.connect(copy) as con:
        con.execute("create table moa(seq integer primary key, drug_id text, action_type text, targets text, "
                    "target_name text)")
        con.executemany("insert into moa(drug_id, action_type, targets, target_name) values (?,?,?,?)", [
            ("CHEMBL1483", "INHIBITOR", "[]", "Tubulin"), ("CHEMBL25", "INHIBITOR", "[]", "Something"),
            ("CHEMBL9", "INHIBITOR", "[]", None), ("CHEMBL8", "INHIBITOR", "[]", "Other")])
    return med, copy


def test_the_organisms_script_reads_chembl_37_and_writes_one_row_per_target(tmp_path):
    med, copy = _tiny_files(tmp_path)
    medicines = org.named_medicines(med, copy)
    assert list(medicines) == ["CHEMBL1483"] and medicines["CHEMBL1483"]["target_names"] == ["Tubulin"]
    result = org.resolve(medicines, get=CHEMBL.__getitem__, log=lambda line: None)
    assert result["targets"] == [
        {"medicine_id": "CHEMBL1483", "target_name": "Tubulin", "chembl_target_id": "CHEMBL2364704",
         "organism": "Taeniidae", "tax_id": 6208},
        {"medicine_id": "CHEMBL1483", "target_name": "Tubulin", "chembl_target_id": "CHEMBL2364705",
         "organism": "Nematoda", "tax_id": 6231}]
    data = org.write(tmp_path / "out.json", result["status"], result["targets"])
    assert data["release"] == "ChEMBL_37" and data["sha256"] == org.body_sha256(result["targets"])


def test_the_organisms_script_stops_on_another_chembl_release(tmp_path):
    med, copy = _tiny_files(tmp_path)
    answers = dict(CHEMBL, **{"status.json": {"chembl_db_version": "ChEMBL_38"}})
    try:
        org.resolve(org.named_medicines(med, copy), get=answers.__getitem__, log=lambda line: None)
    except org.BuildError as error:
        assert "ChEMBL_38" in str(error)
    else:
        raise AssertionError("did not stop")


def test_the_organisms_script_stops_on_a_copy_without_target_names(tmp_path):
    med, _ = _tiny_files(tmp_path)
    old = tmp_path / "old.sqlite"
    with sqlite3.connect(old) as con:
        con.execute("create table moa(seq integer primary key, drug_id text, action_type text, targets text)")
    try:
        org.named_medicines(med, old)
    except org.BuildError as error:
        assert "target_name" in str(error)
    else:
        raise AssertionError("did not stop")
