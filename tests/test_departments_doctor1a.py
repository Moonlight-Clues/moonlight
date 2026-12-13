"""Ticket DOCTOR1a. Doctor View's department data, no pages.

MAIN 12 (Shreshth, 12 Dec 2026): 16 departments, ENT the 16th, no emergency department;
PREP2's 416 placements; the 30 leave-out rows out; the 18 unsure rows out of the beta;
symptoms with an organ home stay; the hand-list file is signed row by row by Shreshth.
Homepage untouched; everything behind DOCTOR_VIEW_ENABLED.

No network: the Open Targets 26.12 facts are in fixtures/departments_doctor1a/ot_26_12.json,
read from Moonlight's own copy (its sha256 is in the fixture and equals ot_pin.json).
"""

import copy
import json
import pathlib
import sqlite3
from unittest.mock import patch

import pytest

from moonlight import departments as dep

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXTURE = json.loads((ROOT / "fixtures" / "departments_doctor1a" / "ot_26_12.json").read_text(encoding="utf-8"))
DEPT_DATA = json.loads(dep.DEPARTMENTS_FILE.read_text(encoding="utf-8"))
HAND_DATA = json.loads(dep.HAND_LIST_FILE.read_text(encoding="utf-8"))
ENT = "ear-nose-throat"


# ---------------------------------------------------------------- the 16 departments

def test_there_are_16_departments_and_ent_is_the_16th():
    depts = dep.departments()
    assert len(depts) == 16
    assert depts[-1].slug == ENT and depts[-1].name == "Ear, nose and throat"
    assert [d.slug for d in depts] == [
        "cardiology", "neurology", "psychiatry", "nephrology-urology", "haematology", "immunology",
        "endocrinology-metabolism", "gastroenterology-hepatology", "pulmonology", "dermatology",
        "oncology", "infectious-diseases", "ophthalmology", "rheumatology-orthopaedics",
        "obstetrics-gynaecology", ENT]


def test_there_is_no_emergency_department():
    injury = "OTAR_0000009"  # Open Targets' injury, poisoning or other complication
    for d in dep.departments():
        assert "emergency" not in d.slug and "emergency" not in d.name.lower()
        assert injury not in d.area_ids


def test_every_area_id_exists_in_open_targets_26_12_with_its_name():
    assert FIXTURE["release"] == "26.12"
    assert FIXTURE["sha256"] == json.loads((ROOT / "moonlight" / "ot_pin.json").read_text())["sha256"]
    areas = {a["id"]: a["name"] for a in FIXTURE["therapeutic_areas"]}
    for entry in DEPT_DATA["departments"]:
        for area in entry["areas"]:
            assert area["id"] in areas, area["id"]
            assert area["open_targets_name"] == areas[area["id"]], area["id"]


def test_ent_uses_the_ear_area():
    assert dep.by_slug(ENT).area_ids == ("MONDO_0021205",)
    assert {a["id"]: a["name"] for a in FIXTURE["therapeutic_areas"]}["MONDO_0021205"] == "disorder of ear"


def test_the_department_names_are_marked_unsigned():
    assert DEPT_DATA["words"].startswith("UNSIGNED")


def test_the_real_copy_agrees_when_it_is_here():
    """In the image build the copy is present; in CI it is not, and the fixture stands for it."""
    path = ROOT / "moonlight" / "moonlight_ot.sqlite"
    if not path.exists():
        pytest.skip("moonlight_ot.sqlite is a build file, not in git")
    with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as c:
        names = dict(c.execute("select id, name from disease"))
    for d in dep.departments():
        for area in d.area_ids:
            assert area in names, area


# ---------------------------------------------------------------- the hand list

def _older_rows():
    """The rows before ticket DOCTOR1i (MAIN 13, 13 Dec 2026), which added 43 unsigned place rows at the end;
    tests/test_departments_doctor1i.py checks those."""
    return {k: r for k, r in dep.hand_list().items()
            if "DOCTOR1i" not in r.source and not r.source.startswith("OBS34")}  # OBS34: tests/test_departments_obs34.py


def _counts():
    found = {}
    for row in _older_rows().values():
        found[row.decision] = found.get(row.decision, 0) + 1
    return found


def test_the_hand_list_has_prep2s_519_rows_and_doctor1cs_one():
    # HAND1 (Shreshth, 13 Dec 2026): Gingival bleeding moves to unsure; everything else unchanged in count.
    assert len(_older_rows()) == 520
    assert len(dep.hand_list()) == 520 + 43 + 34  # DOCTOR1i, OBS34
    assert _counts() == {"place": 450, "leave out": 30, "unsure": 19, "emergency": 21}


def test_416_placements_plus_34_ent_rows():
    place = [r for r in _older_rows().values() if r.decision == dep.PLACE]
    ent_only = [r for r in place if r.departments == (ENT,)]
    assert len(ent_only) == 34
    assert len([r for r in place if ENT not in r.departments]) == 411  # HAND1: five more place rows name ENT


def test_hand1_shreshth_signed_the_list_on_13_dec_except_fowler_syndrome():
    # HAND1: every row signed on 2026-12-13 except Fowler syndrome (MONDO_0009168), still an unsigned place row.
    rows = _older_rows()
    assert rows["MONDO_0009168"].decision == dep.PLACE and not rows["MONDO_0009168"].signed
    for row in rows.values():
        if row.id == "MONDO_0009168":
            continue
        assert row.signed_by == dep.SIGNER and row.signed_on == "2026-12-13", row.id
    assert [r.id for r in dep.unsigned_place_rows(rows)] == ["MONDO_0009168"]


def test_hand1_the_changed_rows():
    rows = dep.hand_list()
    assert rows["HP_0002321"].departments == ("neurology", ENT)
    assert rows["EFO_0009847"].departments == ("neurology", ENT)
    assert rows["HP_0010307"].departments == ("pulmonology", ENT)
    assert rows["MONDO_0019501"].departments == ("ophthalmology", ENT)
    assert rows["HP_0000155"].departments == (ENT, "dermatology")
    assert rows["EFO_0004714"].departments == ("nephrology-urology", "obstetrics-gynaecology", "psychiatry")
    assert rows["MONDO_0018105"].departments == ("endocrinology-metabolism", "ophthalmology", "neurology")
    assert rows["MONDO_0011502"].departments == ("endocrinology-metabolism", "ophthalmology", "neurology")
    assert rows["HP_0000225"].decision == "unsure" and rows["HP_0000225"].departments == ()
    assert rows["HP_0000225"].reason == "Mostly dental; no dental department."
    assert rows["MONDO_0002409"].reason == "Ear disorder; ENT."


def test_every_hand_list_id_exists_in_open_targets_26_12():
    for disease_id, row in dep.hand_list().items():
        assert disease_id in FIXTURE["hand_list_ids"], disease_id
        assert FIXTURE["hand_list_ids"][disease_id]["name"] == row.name, disease_id


def test_no_row_is_signed_by_anyone_but_shreshth():
    for row in dep.hand_list().values():
        assert row.signed_by in ("", dep.SIGNER), row.id
        assert bool(row.signed_by) == bool(row.signed_on), row.id


def test_symptoms_with_an_organ_home_stay():
    rows = dep.hand_list()
    assert rows["HP_0100749"].decision == "place" and rows["HP_0100749"].departments == ("cardiology",)  # chest pain
    assert rows["HP_0001945"].departments == ("infectious-diseases",)  # fever


def test_the_out_rows_named_in_prep2():
    rows = dep.hand_list()
    assert rows["MP_0001845"].decision == "leave out"  # inflammation
    assert rows["EFO_0002950"].decision == "leave out"  # pregnancy
    assert rows["HP_0012531"].decision == "unsure"  # pain
    assert rows["EFO_0009516"].decision == "emergency"  # burn


# ---------------------------------------------------------------- how a row counts

DEPTS = (dep.Department("cardiology", "Cardiology", ("MONDO_0004995",)),
         dep.Department("haematology", "Haematology", ("MONDO_0005570",)),
         dep.Department(ENT, "Ear, nose and throat", ("MONDO_0021205",)))


def _row(disease_id, decision, departments=(), signed=False):
    return dep.Row(id=disease_id, name=disease_id, decision=decision, departments=tuple(departments),
                   reason="why", source="test", signed_by=dep.SIGNER if signed else "",
                   signed_on="2026-12-12" if signed else "")


def _rows(*rows):
    return {r.id: r for r in rows}


def test_area_ids_file_a_disease_and_it_can_sit_in_two():
    listed = {"A": ("MONDO_0004995", "MONDO_0005570"), "B": ("EFO_0000651",)}
    assert dep.build(listed, DEPTS, {}) == {"A": ("cardiology", "haematology")}


def test_an_unsigned_place_row_adds_nothing():
    listed = {"HP_1": ("EFO_0000651",)}
    assert dep.build(listed, DEPTS, _rows(_row("HP_1", "place", ["cardiology"]))) == {}


def test_a_signed_place_row_adds_its_departments():
    listed = {"HP_1": ("EFO_0000651",)}
    rows = _rows(_row("HP_1", "place", ["haematology", "cardiology"], signed=True))
    assert dep.build(listed, DEPTS, rows) == {"HP_1": ("cardiology", "haematology")}


def test_a_signed_place_row_adds_to_what_the_areas_give():
    listed = {"A": ("MONDO_0004995",)}
    rows = _rows(_row("A", "place", ["haematology"], signed=True))
    assert dep.build(listed, DEPTS, rows) == {"A": ("cardiology", "haematology")}


@pytest.mark.parametrize("decision", ["leave out", "unsure", "emergency"])
@pytest.mark.parametrize("signed", [False, True])
def test_an_out_row_keeps_its_disease_out_even_when_an_area_files_it(decision, signed):
    listed = {"A": ("MONDO_0021205",), "B": ("MONDO_0021205",)}
    assert dep.build(listed, DEPTS, _rows(_row("A", decision, signed=signed))) == {"B": (ENT,)}


def test_a_row_for_a_disease_that_is_not_listed_adds_nothing():
    rows = _rows(_row("HP_1", "place", ["cardiology"], signed=True))
    assert dep.build({}, DEPTS, rows) == {}


def test_members_lists_every_department_sorted():
    listed = {"B": ("MONDO_0004995",), "A": ("MONDO_0004995",)}
    assert dep.members(listed, DEPTS, {}) == {"cardiology": ("A", "B"), "haematology": (), ENT: ()}


def test_departments_of_one_disease():
    assert dep.departments_of("A", ["MONDO_0005570"], DEPTS, {}) == ("haematology",)


def test_a_row_on_a_retired_id_applies_to_its_successor():
    listed = {"NEW": ("EFO_0000651",)}
    rows = _rows(_row("OLD", "place", ["cardiology"], signed=True))
    with patch.object(dep.hand_list_moves, "successor_for_hand_lists", lambda d: "NEW" if d == "OLD" else None):
        assert dep.build(listed, DEPTS, rows) == {"NEW": ("cardiology",)}


def test_the_successors_own_row_wins():
    listed = {"NEW": ("EFO_0000651",)}
    rows = _rows(_row("OLD", "leave out"), _row("NEW", "place", ["cardiology"], signed=True))
    with patch.object(dep.hand_list_moves, "successor_for_hand_lists", lambda d: "NEW" if d == "OLD" else None):
        assert dep.build(listed, DEPTS, rows) == {"NEW": ("cardiology",)}


def test_unsigned_place_rows_are_listed_for_signing():
    rows = _rows(_row("A", "place", ["cardiology"]), _row("B", "place", ["cardiology"], signed=True),
                 _row("C", "unsure"))
    assert [r.id for r in dep.unsigned_place_rows(rows)] == ["A"]


def test_listed_from_files(tmp_path):
    pages, ot = tmp_path / "pages.sqlite", tmp_path / "ot.sqlite"
    with sqlite3.connect(pages) as c:
        c.execute("create table page(id text, level text)")
        c.executemany("insert into page values (?, ?)", [("A", "listed"), ("B", "unlisted"), ("C", "listed")])
    with sqlite3.connect(ot) as c:
        c.execute("create table disease(id text, therapeutic_areas text)")
        c.executemany("insert into disease values (?, ?)", [("A", '["MONDO_0004995"]'), ("B", '["MONDO_0004995"]')])
    assert dep.listed_from_files(pages, ot) == {"A": ("MONDO_0004995",), "C": ()}


# ---------------------------------------------------------------- badly made files stop the build

def _bad_hand(change):
    data = copy.deepcopy(HAND_DATA[:3])
    for row in data:
        row["signed_by"] = row["signed_on"] = ""
    change(data)
    with pytest.raises(dep.ListError):
        dep.parse_hand_list(data, [d.slug for d in dep.departments()])


def test_the_real_files_parse():
    dep.parse_departments(DEPT_DATA)
    dep.parse_hand_list(HAND_DATA, [d.slug for d in dep.departments()])


@pytest.mark.parametrize("change", [
    lambda d: d[0].update(signed_by="Kashish", signed_on="2026-12-12"),
    lambda d: d[0].update(signed_by="Shreshth"),
    lambda d: d[0].update(signed_on="2026-12-12"),
    lambda d: d[0].update(signed_by="Shreshth", signed_on="12 Dec"),
    lambda d: d[0].update(signed_by="Shreshth", signed_on="2026-02-30"),
    lambda d: d[0].update(decision="maybe"),
    lambda d: d[0].update(departments=["emergency"]),
    lambda d: d[0].update(departments=[]),
    lambda d: d[0].update(decision="leave out"),
    lambda d: d[1].update(id=d[0]["id"]),
    lambda d: d[0].pop("reason"),
    lambda d: d[0].update(id="not an id"),
])
def test_a_badly_made_hand_list_row_stops_the_build(change):
    _bad_hand(change)


def test_a_signed_row_by_shreshth_parses():
    data = copy.deepcopy(HAND_DATA[:1])
    data[0]["signed_by"] = data[0]["signed_on"] = ""
    data[0].update(signed_by="Shreshth", signed_on="2026-12-12")
    rows = dep.parse_hand_list(data, [d.slug for d in dep.departments()])
    assert next(iter(rows.values())).signed


@pytest.mark.parametrize("change", [
    lambda d: d["departments"].append(copy.deepcopy(d["departments"][0])),
    lambda d: d["departments"][1]["areas"].append(copy.deepcopy(d["departments"][0]["areas"][0])),
    lambda d: d["departments"][0].update(areas=[]),
    lambda d: d["departments"][0].update(slug="Cardiology"),
    lambda d: d["departments"][0].pop("name"),
])
def test_a_badly_made_departments_file_stops_the_build(change):
    data = copy.deepcopy(DEPT_DATA)
    change(data)
    with pytest.raises(dep.ListError):
        dep.parse_departments(data)


# ---------------------------------------------------------------- nothing else changes

def test_the_switch_is_off_unless_set(monkeypatch):
    monkeypatch.delenv(dep.SETTING, raising=False)
    assert not dep.enabled()
    monkeypatch.setenv(dep.SETTING, "1")
    assert dep.enabled()


def test_no_page_reads_the_departments_yet():
    """Data only: no module, script or page uses it, so the homepage and every page are untouched."""
    for path in list((ROOT / "moonlight").glob("*.py")) + list((ROOT / "scripts").glob("*.py")):
        if path.name in ("departments.py", "doctor_view.py"):  # DOCTOR1c: the page builder reads it; no page reads that
            continue
        text = path.read_text(encoding="utf-8")
        assert "import departments" not in text and "departments as" not in text, path.name
        assert "department_hand_list" not in text, path.name
    assert "department" not in (ROOT / "web" / "index.html").read_text(encoding="utf-8").lower()
