"""Ticket MP2b: the medicine facts MP1 needs (scripts/build_medicine_facts.py,
moonlight/medicine_facts.json), and MP2's rows leaving nameless forms off.

No network, no duckdb: the build reads the release's two tables through one
small function (read_sources); tests replace it with made-up rows.
"""

import importlib.util
import json
import pathlib
import sqlite3

import pytest

from moonlight import ot_copy

pytestmark = pytest.mark.salt_parents  # the real salt list, as the real build reads it

ROOT = pathlib.Path(__file__).resolve().parent.parent
FACTS_FILE = ROOT / "moonlight" / "medicine_facts.json"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MP2 = _load("build_medicines")
MF = _load("build_medicine_facts")
P4 = MP2.P4


def _tiny_copy(path, drugs, warnings=()):
    lite = sqlite3.connect(path)
    lite.executescript(P4.ot_copy_schema()["tables"])
    lite.execute("insert into meta values ('release', '26.09')")
    lite.executemany("insert into drug values (?,?,?,?,?)",
                     [(i, n, s, p, json.dumps(c)) for i, n, s, p, c in drugs])
    lite.executemany("insert into drug_warning(drug_id, warning_type) values (?,?)", warnings)
    lite.commit()
    lite.close()
    return path


def _families(tmp_path, drugs):
    return MP2.families_from_copy(ot_copy.Copy(_tiny_copy(tmp_path / "c.sqlite", drugs)))


def _warning(ids, kind, country="United States", year=None, urls=(), **more):
    return {"chemblIds": list(ids), "warningType": kind, "country": country, "year": year,
            "references": [{"id": u, "source": "x", "url": u} for u in urls], **more}


# ------------------------------------------------ item 3: nameless forms

def test_a_form_with_no_name_is_left_off_the_forms_list_but_is_still_a_form(tmp_path):
    families = _families(tmp_path, [
        ("CHEMBL1431", "METFORMIN", "APPROVAL", None, ["CHEMBL1703", "CHEMBL3094198"]),
        ("CHEMBL1703", "METFORMIN HYDROCHLORIDE", "APPROVAL", "CHEMBL1431", []),
        ("CHEMBL3094198", "CHEMBL3094198", "UNKNOWN", "CHEMBL1431", []),  # Open Targets: the id as the name
    ])
    family = families["CHEMBL1431"]
    assert family["forms"] == ["Metformin", "Metformin Hydrochloride"]
    assert "CHEMBL3094198" in family["form_ids"]  # its warnings and mechanisms still count


def test_a_card_that_lists_the_nameless_form_is_not_a_fold_problem(tmp_path):
    copy = _tiny_copy(tmp_path / "c.sqlite", [
        ("CHEMBL1431", "METFORMIN", "APPROVAL", None, ["CHEMBL3094198"]),
        ("CHEMBL3094198", "CHEMBL3094198", "UNKNOWN", "CHEMBL1431", []),
    ])
    card = {"id": "CHEMBL1431", "medicine": "Metformin", "forms": ["Metformin", "CHEMBL3094198"]}
    found = MP2.invert([("MONDO_1", "one", "One", "listed", {"approved": [card]})])
    problems = []
    rows = MP2.rows_for(found, ot_copy.Copy(copy), [], [], problems)
    assert rows["CHEMBL1431"]["forms"] == ["Metformin"]
    assert problems == []


def test_a_name_that_only_looks_like_an_id_in_part_is_kept(tmp_path):
    families = _families(tmp_path, [("CHEMBL9", "CHEMBL9 SODIUM", "APPROVAL", None, [])])
    assert families["CHEMBL9"]["forms"] == ["CHEMBL9 Sodium"]


# ------------------------------------------------ items 1 and 4: the facts

def _two_families(tmp_path):
    return _families(tmp_path, [
        ("CHEMBL1", "SITAXENTAN", "APPROVAL", None, ["CHEMBL2"]),
        ("CHEMBL2", "SITAXENTAN SODIUM", "APPROVAL", "CHEMBL1", []),
        ("CHEMBL3", "ADALIMUMAB", "APPROVAL", None, []),
        ("CHEMBL4", "ASPIRIN", "APPROVAL", None, []),
    ])


MOLECULES = {"CHEMBL1": ("Small molecule", "CC(=O)O"),
             "CHEMBL2": ("Small molecule", "CC(=O)[O-].[Na+]"),
             "CHEMBL3": ("Antibody", "NOT-A-SMILES"),
             "CHEMBL4": ("Small molecule", None)}


def test_drug_type_for_every_parent_and_a_smiles_for_small_molecules_only(tmp_path):
    facts = MF.facts_for(_two_families(tmp_path), {"CHEMBL1", "CHEMBL3", "CHEMBL4"}, MOLECULES, [])
    assert facts["CHEMBL1"]["drugType"] == "Small molecule" and facts["CHEMBL1"]["smiles"] == "CC(=O)O"
    assert facts["CHEMBL3"]["drugType"] == "Antibody" and "smiles" not in facts["CHEMBL3"]
    assert facts["CHEMBL4"]["drugType"] == "Small molecule" and "smiles" not in facts["CHEMBL4"]


def test_the_parent_s_own_smiles_is_used_not_a_salt_s(tmp_path):
    facts = MF.facts_for(_two_families(tmp_path), {"CHEMBL1"}, MOLECULES, [])
    assert facts["CHEMBL1"]["smiles"] == "CC(=O)O"


def test_a_withdrawal_on_a_salt_lands_on_the_parent_with_regions_year_and_links(tmp_path):
    warnings = [_warning(["CHEMBL2"], "Withdrawn", "United States; Japan", 2010,
                         ["https://a.example/1", "https://a.example/2", "https://a.example/1"])]
    facts = MF.facts_for(_two_families(tmp_path), {"CHEMBL1", "CHEMBL3"}, MOLECULES, warnings)
    assert facts["CHEMBL1"]["withdrawn"] == [{"regions": ["United States", "Japan"], "year": 2010,
                                              "sources": ["https://a.example/1", "https://a.example/2"]}]
    assert "withdrawn" not in facts["CHEMBL3"]


def test_a_withdrawal_with_no_year_or_no_link_is_kept_as_it_is(tmp_path):
    warnings = [_warning(["CHEMBL1"], "Withdrawn", "Worldwide", None, [])]
    facts = MF.facts_for(_two_families(tmp_path), {"CHEMBL1"}, MOLECULES, warnings)
    assert facts["CHEMBL1"]["withdrawn"] == [{"regions": ["Worldwide"], "year": None, "sources": []}]


def test_a_boxed_warning_is_a_yes_with_its_links_and_no_warning_text(tmp_path):
    warnings = [_warning(["CHEMBL2", "CHEMBL3"], "Black Box Warning", urls=["https://d.example/x"],
                         description="SECRET WORDS", toxicityClass="hepatotoxicity")]
    facts = MF.facts_for(_two_families(tmp_path), {"CHEMBL1", "CHEMBL3", "CHEMBL4"}, MOLECULES, warnings)
    assert facts["CHEMBL1"]["boxed_warning"] is True
    assert facts["CHEMBL1"]["boxed_warning_sources"] == ["https://d.example/x"]
    assert facts["CHEMBL3"]["boxed_warning"] is True  # one warning row may name two medicines
    assert facts["CHEMBL4"]["boxed_warning"] is False and "boxed_warning_sources" not in facts["CHEMBL4"]
    text = json.dumps(facts)
    assert "SECRET WORDS" not in text and "hepatotoxicity" not in text


def test_a_boxed_warning_and_a_withdrawal_are_not_mixed_up(tmp_path):
    warnings = [_warning(["CHEMBL1"], "Black Box Warning", urls=["https://d.example/x"]),
                _warning(["CHEMBL4"], " withdrawn ", "France", 2001, ["https://w.example/y"])]
    facts = MF.facts_for(_two_families(tmp_path), {"CHEMBL1", "CHEMBL4"}, MOLECULES, warnings)
    assert "withdrawn" not in facts["CHEMBL1"] and facts["CHEMBL1"]["boxed_warning"] is True
    assert facts["CHEMBL4"]["boxed_warning"] is False and len(facts["CHEMBL4"]["withdrawn"]) == 1


def test_a_warning_on_no_known_medicine_is_ignored_and_other_warning_types_too(tmp_path):
    warnings = [_warning(["CHEMBL999"], "Withdrawn", year=2000),
                _warning(["CHEMBL1"], "Something Else", urls=["https://z.example"])]
    facts = MF.facts_for(_two_families(tmp_path), {"CHEMBL1"}, MOLECULES, warnings)
    assert "withdrawn" not in facts["CHEMBL1"] and facts["CHEMBL1"]["boxed_warning"] is False


def test_a_wanted_medicine_that_is_not_a_family_stops_the_build(tmp_path):
    with pytest.raises(MF.BuildError, match="CHEMBL404"):
        MF.facts_for(_two_families(tmp_path), {"CHEMBL404"}, MOLECULES, [])


def test_a_parent_missing_from_the_release_table_has_no_type_and_no_smiles(tmp_path):
    facts = MF.facts_for(_two_families(tmp_path), {"CHEMBL1"}, {}, [])
    assert facts["CHEMBL1"]["drugType"] is None and "smiles" not in facts["CHEMBL1"]


def test_build_writes_a_stable_file_and_checks_withdrawn_against_the_rows(tmp_path, monkeypatch):
    copy = _tiny_copy(tmp_path / "c.sqlite", [
        ("CHEMBL1", "SITAXENTAN", "APPROVAL", None, ["CHEMBL2"]),
        ("CHEMBL2", "SITAXENTAN SODIUM", "APPROVAL", "CHEMBL1", []),
        ("CHEMBL3", "ADALIMUMAB", "APPROVAL", None, []),
    ], warnings=[("CHEMBL2", "Withdrawn")])
    rows = MP2.rows_for(MP2.invert([]), ot_copy.Copy(copy), [], [])
    medicines = tmp_path / "m.sqlite"
    MP2.write_rows(medicines, rows, {"release": "26.09"})
    withdrawn = [_warning(["CHEMBL2"], "Withdrawn", "France", 2005, ["https://w.example/1"])]
    monkeypatch.setattr(MF, "read_sources", lambda work: (MOLECULES, withdrawn))
    out = tmp_path / "facts.json"
    MF.build(medicines, copy, tmp_path / "work", out, log=lambda line: None)
    first = out.read_bytes()
    MF.build(medicines, copy, tmp_path / "work", out, log=lambda line: None)
    assert out.read_bytes() == first
    found = json.loads(first)
    assert found["release"] == "26.09" and sorted(found["medicines"]) == ["CHEMBL1", "CHEMBL3"]
    assert found["counts"] == {"medicines": 2, "small_molecules_with_smiles": 1, "withdrawn": 1,
                               "boxed_warning": 0, "boxed_warning_without_link": 0,
                               "withdrawn_without_year": 0, "withdrawn_without_link": 0}
    # a row marked withdrawn by the database but with no warning in the table is a stop
    monkeypatch.setattr(MF, "read_sources", lambda work: (MOLECULES, []))
    with pytest.raises(MF.BuildError, match="withdrawn"):
        MF.build(medicines, copy, tmp_path / "work", tmp_path / "x.json", log=lambda line: None)
    assert not (tmp_path / "x.json").exists()


# ----------------------------------------------- the checked-in file

ALLOWED = {"drugType", "smiles", "withdrawn", "boxed_warning", "boxed_warning_sources"}


def _file():
    return json.loads(FACTS_FILE.read_text(encoding="utf-8"))


def test_the_checked_in_file_has_only_the_allowed_keys_and_no_warning_text():
    medicines = _file()["medicines"]
    assert medicines
    for medicine_id, entry in medicines.items():
        assert medicine_id.startswith("CHEMBL"), medicine_id
        assert set(entry) <= ALLOWED and {"drugType", "boxed_warning"} <= set(entry), medicine_id
        assert isinstance(entry["boxed_warning"], bool)
        assert ("boxed_warning_sources" in entry) == entry["boxed_warning"]
        for link in entry.get("boxed_warning_sources", []):
            assert link.startswith("http"), medicine_id
        if "smiles" in entry:
            assert entry["drugType"] == "Small molecule", medicine_id
        for item in entry.get("withdrawn", []):
            assert set(item) == {"regions", "year", "sources"} and item["regions"], medicine_id
            assert all(link.startswith("http") for link in item["sources"])


def test_the_checked_in_counts_match_the_entries():
    found = _file()
    entries = found["medicines"].values()
    counts = found["counts"]
    assert counts["medicines"] == len(found["medicines"])
    assert counts["small_molecules_with_smiles"] == sum("smiles" in e for e in entries)
    assert counts["withdrawn"] == sum("withdrawn" in e for e in entries)
    assert counts["boxed_warning"] == sum(e["boxed_warning"] for e in entries)
    assert counts["boxed_warning_without_link"] == sum(
        e["boxed_warning"] and not e["boxed_warning_sources"] for e in entries)


def test_dexamethasone_phosphoric_acid_folds_into_dexamethasone_after_fold1():
    """Was: each keeps an entry until FOLD1. FOLD1 (two-level folding) and salt row C-312
    (Kashish, 4 Dec: CHEMBL1201302 -> CHEMBL384467) have landed, so the file rebuilt in OT2
    holds dexamethasone and no separate phosphoric acid entry (nor its child CHEMBL2021430)."""
    medicines = _file()["medicines"]
    assert "CHEMBL384467" in medicines
    assert "CHEMBL1201302" not in medicines and "CHEMBL2021430" not in medicines
