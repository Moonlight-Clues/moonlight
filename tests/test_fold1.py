"""Ticket FOLD1. Salts and esters fold fully (Kashish, 3 Dec: salts and esters
are the same medicine; every entry gives its source).

1. Folding follows parents to the top: Open Targets' own parent first, then
   moonlight/salt_parents.json, repeated until there is no parent. A loop in
   the list stops; it never hangs.
2. salt_parents.json gains SF1's 67 "fold" pairs (dexamethasone phosphoric
   acid, CHEMBL1201302, under dexamethasone among them), each with its ChEMBL
   link as source. SF1's 22 "don't fold" and 29 "unsure" get no entry; they
   are listed in docs/SF1_not_folded.md with SF1's reasons.
3. names.json: "Human Coagulation Factor VIII" (not "Viii").

Saved or made-up answers only, no network.
"""

import csv
import importlib.util
import json
import pathlib
import sqlite3
from unittest.mock import patch

import pytest

from moonlight import engine, explain, fetch, match, ot_copy
from moonlight.records import Disease

ROOT = pathlib.Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.salt_parents  # the real list, where a test reads it

SF1 = ROOT / "tests" / "fixtures" / "fold1" / "sf1_verdicts.tsv"
LIST_FILE = ROOT / "moonlight" / "salt_parents.json"
NOT_FOLDED = ROOT / "docs" / "SF1_not_folded.md"

DEXAMETHASONE = "CHEMBL384467"
DEXA_PHOSPHORIC_ACID = "CHEMBL1201302"  # an ester of dexamethasone (no OT parent)
DEXA_SODIUM_PHOSPHATE = "CHEMBL2021430"  # Open Targets' own child of the ester


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sf1_rows():
    """SF1's 118 rows: name, id, parent name, parent id, verdict, reason."""
    with SF1.open(encoding="utf-8") as handle:
        return [dict(zip(("name", "id", "parent_name", "parent", "verdict", "reason"), row))
                for row in csv.reader(handle, delimiter="\t")]


def real_list():
    return json.loads(LIST_FILE.read_text(encoding="utf-8"))


def hand(rows):
    """A made-up salt list: {salt: (parent, parent_name)}."""
    return {salt: {"parent": parent, "parent_name": name, "source": "https://example.org",
                   "date": "2026-12-04"} for salt, (parent, name) in rows.items()}


# ---- 1. folding follows parents to the top ----

def test_open_targets_parent_then_the_list_reaches_the_top():
    """Dexamethasone sodium phosphate: Open Targets says its parent is the
    phosphoric-acid ester; the list says the ester's parent is dexamethasone."""
    drug = {"id": DEXA_SODIUM_PHOSPHATE, "name": "DEXAMETHASONE SODIUM PHOSPHATE",
            "parentMolecule": {"id": DEXA_PHOSPHORIC_ACID, "name": "DEXAMETHASONE PHOSPHORIC ACID",
                               "drugWarnings": []}}
    salts = hand({DEXA_PHOSPHORIC_ACID: (DEXAMETHASONE, "Dexamethasone")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        assert fetch._parent_of(drug) == {"id": DEXAMETHASONE, "name": "Dexamethasone"}
    with patch.object(fetch, "_salt_parents", return_value={}):  # no row: one level, as before
        assert fetch._parent_of(drug) is drug["parentMolecule"]


def test_the_list_is_followed_more_than_one_step():
    salts = hand({"CHEMBL1": ("CHEMBL2", "Two"), "CHEMBL2": ("CHEMBL3", "Three")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        assert fetch._parent_of({"id": "CHEMBL1", "parentMolecule": None}) == {"id": "CHEMBL3", "name": "Three"}
        assert fetch._parent_of({"id": "CHEMBL2", "parentMolecule": None}) == {"id": "CHEMBL3", "name": "Three"}
        assert fetch._parent_of({"id": "CHEMBL3", "parentMolecule": None}) is None


def test_a_loop_in_the_list_stops_and_never_hangs():
    salts = hand({"CHEMBL1": ("CHEMBL2", "Two"), "CHEMBL2": ("CHEMBL1", "One"),
                  "CHEMBL5": ("CHEMBL5", "Itself")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        assert fetch._parent_of({"id": "CHEMBL1", "parentMolecule": None}) == {"id": "CHEMBL2", "name": "Two"}
        assert fetch._parent_of({"id": "CHEMBL2", "parentMolecule": None}) == {"id": "CHEMBL1", "name": "One"}
        assert fetch._parent_of({"id": "CHEMBL5", "parentMolecule": None}) is None


def test_the_hand_chain_top_follows_only_the_list():
    salts = hand({"CHEMBL1": ("CHEMBL2", "Two"), "CHEMBL2": ("CHEMBL3", "Three")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        assert fetch._hand_top("CHEMBL1") == "CHEMBL3"
        assert fetch._hand_top("CHEMBL3") is None


def _row(drug_id, name, parent=None, stage="APPROVAL", url=None):
    return {"maxClinicalStage": stage,
            "drug": {"id": drug_id, "name": name, "maximumClinicalStage": "APPROVAL",
                     "drugWarnings": [], "childMolecules": [],
                     "parentMolecule": ({"id": parent[0], "name": parent[1], "drugWarnings": []}
                                        if parent else None)},
            "clinicalReports": [{"url": url or f"https://example.org/{drug_id}",
                                 "clinicalStage": stage, "source": "FDA"}]}


def test_a_disease_list_folds_the_esters_child_into_dexamethasone_and_names_it_by_the_list():
    rows = [_row(DEXA_SODIUM_PHOSPHATE, "DEXAMETHASONE SODIUM PHOSPHATE",
                 parent=(DEXA_PHOSPHORIC_ACID, "DEXAMETHASONE PHOSPHORIC ACID")),
            _row(DEXAMETHASONE, "DEXAMETHASONE")]
    answer = {"data": {"disease": {"drugAndClinicalCandidates": {"count": 2, "rows": rows}}}}
    salts = hand({DEXA_PHOSPHORIC_ACID: (DEXAMETHASONE, "Dexamethasone")})
    with patch.object(fetch, "_post_json", return_value=answer), \
            patch.object(fetch, "_salt_parents", return_value=salts):
        families = fetch._list_families(Disease("MONDO_1", "d"))
        listed = fetch.fetch_approved(Disease("MONDO_1", "d"))
    assert list(families) == [DEXAMETHASONE]
    family = families[DEXAMETHASONE]
    assert [form[0] for form in family["forms"]] == [DEXAMETHASONE, DEXA_SODIUM_PHOSPHATE]
    assert family["hand_parent"] == (DEXAMETHASONE, "Dexamethasone")  # reached through the list
    assert [entry.id for entry in listed] == [DEXAMETHASONE]


def test_without_its_own_row_the_top_is_still_listed_first_by_the_lists_name():
    rows = [_row(DEXA_SODIUM_PHOSPHATE, "DEXAMETHASONE SODIUM PHOSPHATE",
                 parent=(DEXA_PHOSPHORIC_ACID, "DEXAMETHASONE PHOSPHORIC ACID"))]
    answer = {"data": {"disease": {"drugAndClinicalCandidates": {"count": 1, "rows": rows}}}}
    salts = hand({DEXA_PHOSPHORIC_ACID: (DEXAMETHASONE, "Dexamethasone")})
    with patch.object(fetch, "_post_json", return_value=answer), \
            patch.object(fetch, "_salt_parents", return_value=salts):
        listed = fetch.fetch_approved(Disease("MONDO_1", "d"))
    assert [(entry.id, entry.name) for entry in listed] == [(DEXAMETHASONE, "Dexamethasone")]
    assert listed[0].forms[0] == (DEXAMETHASONE, "Dexamethasone")


def test_a_trial_name_on_the_hand_list_reaches_the_top():
    salts = hand({"CHEMBL1": ("CHEMBL2", "Two"), "CHEMBL2": ("CHEMBL3", "Three")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        assert match._ids_for_key("one", {}, {}, {"one": "CHEMBL1"}) == {"CHEMBL3"}


def test_the_medicine_rows_fold_to_the_top_too(tmp_path):
    P4, MP2 = _load("build_pages"), _load("build_medicines")
    path = tmp_path / "c.sqlite"
    lite = sqlite3.connect(path)
    lite.executescript(P4.ot_copy_schema()["tables"])
    lite.execute("insert into meta values ('release', '26.09')")
    lite.executemany("insert into drug values (?,?,?,?,?)", [
        (DEXAMETHASONE, "DEXAMETHASONE", "APPROVAL", None, "[]"),
        (DEXA_PHOSPHORIC_ACID, "DEXAMETHASONE PHOSPHORIC ACID", "APPROVAL", None,
         json.dumps([DEXA_SODIUM_PHOSPHATE])),
        (DEXA_SODIUM_PHOSPHATE, "DEXAMETHASONE SODIUM PHOSPHATE", "APPROVAL", DEXA_PHOSPHORIC_ACID, "[]"),
        ("CHEMBL7", "LOOP A", "APPROVAL", None, "[]"),
        ("CHEMBL8", "LOOP B", "APPROVAL", None, "[]"),
    ])
    lite.commit()
    lite.close()
    salts = hand({DEXA_PHOSPHORIC_ACID: (DEXAMETHASONE, "Dexamethasone"),
                  "CHEMBL7": ("CHEMBL8", "Loop B"), "CHEMBL8": ("CHEMBL7", "Loop A")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        families = MP2.families_from_copy(ot_copy.Copy(path))
    assert DEXA_PHOSPHORIC_ACID not in families and DEXA_SODIUM_PHOSPHATE not in families
    assert families[DEXAMETHASONE]["form_ids"] == [DEXAMETHASONE, DEXA_PHOSPHORIC_ACID, DEXA_SODIUM_PHOSPHATE]
    # a loop stops: each of the two keeps exactly one family between them, nothing hangs
    assert sum(1 for key in families if key in ("CHEMBL7", "CHEMBL8")) >= 1


def test_the_engine_counts_a_two_step_hand_merge_as_merged_by_hand():
    salts = hand({"CHEMBL1": ("CHEMBL2", "Two"), "CHEMBL2": ("CHEMBL3", "Three")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        assert engine._joined_by_hand("CHEMBL3", [("CHEMBL1", "One")])
        assert not engine._joined_by_hand("CHEMBL3", [("CHEMBL3", "Three")])


# ---- 2. the list ----

def test_sf1_is_the_118_rows_67_22_29():
    rows = sf1_rows()
    assert len(rows) == 118
    counts = {}
    for row in rows:
        counts[row["verdict"]] = counts.get(row["verdict"], 0) + 1
    assert counts == {"fold": 67, "don't fold": 22, "unsure": 29}


def test_every_fold_pair_is_on_the_list_with_its_chembl_link():
    held = real_list()
    for row in sf1_rows():
        if row["verdict"] != "fold":
            continue
        entry = held[row["id"]]
        assert entry["parent"] == row["parent"], row["name"]
        assert entry["parent_name"] == row["parent_name"], row["name"]
        assert entry["source"] == f"https://www.ebi.ac.uk/chembl/explore/compound/{row['id']}", row["name"]
        assert entry["date"] == "2026-12-04", row["name"]


def test_dexamethasone_phosphoric_acid_is_under_dexamethasone():
    entry = real_list()[DEXA_PHOSPHORIC_ACID]
    assert (entry["parent"], entry["parent_name"]) == (DEXAMETHASONE, "Dexamethasone")


def test_no_dont_fold_or_unsure_row_has_an_entry():
    held = real_list()
    for row in sf1_rows():
        if row["verdict"] != "fold":
            assert row["id"] not in held, row["name"]


def test_the_new_rows_take_the_next_ids_in_sf1_order_dexamethasone_first():
    held = real_list()
    fold = [row["id"] for row in sf1_rows() if row["verdict"] == "fold"]
    order = [DEXA_PHOSPHORIC_ACID] + [salt for salt in fold if salt != DEXA_PHOSPHORIC_ACID]
    assert list(held)[-67:] == order
    assert [held[salt]["id"] for salt in order] == [f"C-{n}" for n in range(312, 312 + 67)]


def test_the_real_list_reads_and_every_new_salt_and_parent_has_a_name():
    fetch._SALT_PARENTS = None
    try:
        assert len(fetch._salt_parents()) == 77
    finally:
        fetch._SALT_PARENTS = None
    names = json.loads((ROOT / "moonlight" / "names.json").read_text(encoding="utf-8"))
    for row in sf1_rows():
        if row["verdict"] == "fold":
            assert row["id"] in names and row["parent"] in names, row["name"]


def test_the_not_folded_list_names_all_51_with_sf1s_reasons():
    text = NOT_FOLDED.read_text(encoding="utf-8")
    for row in sf1_rows():
        if row["verdict"] == "fold":
            assert f"| {row['id']} |" not in text, row["name"]
            continue
        line = next(line for line in text.splitlines() if f"| {row['id']} |" in line)
        assert row["name"] in line and row["verdict"] in line, row["name"]
        assert row["reason"].split(". ")[0] in line, row["name"]


# ---- 3. names.json ----

def test_human_coagulation_factor_viii_is_spelt_with_roman_numerals():
    names = json.loads((ROOT / "moonlight" / "names.json").read_text(encoding="utf-8"))
    assert names["CHEMBL2108175"] == "Human Coagulation Factor VIII"
    assert explain._display(names["CHEMBL2108175"]) == "Human Coagulation Factor VIII"
