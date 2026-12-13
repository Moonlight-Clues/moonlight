"""Ticket DOCTOR1i (MAIN 13, Shreshth, 13 Dec 2026). Obstetrics and gynaecology takes Open Targets'
whole "reproductive system or breast disease" area (OTAR_0000017), so male diseases sat on its page.

1. A signed "place" row may carry take_out_of: the departments it takes the disease out of, even when
   an area id files it there. Its other departments stay. A place row without the key works exactly as
   before, and an unsigned row takes nothing out.
2. The rows DOCTOR1i adds: male-only diseases go to Nephrology and urology and out of Obstetrics and
   gynaecology; both-sexes diseases stay and Nephrology and urology is added. All UNSIGNED until
   Shreshth signs them, so today no department changes.

No network.
"""

import copy
import dataclasses
import json
import pathlib
from unittest.mock import patch

import pytest

from moonlight import departments as dep

ROOT = pathlib.Path(__file__).resolve().parent.parent
HAND_DATA = json.loads(dep.HAND_LIST_FILE.read_text(encoding="utf-8"))
FIXTURE = json.loads((ROOT / "fixtures" / "departments_doctor1a" / "ot_26_12.json").read_text(encoding="utf-8"))

OBS, URO, ONC = "obstetrics-gynaecology", "nephrology-urology", "oncology"
REPRO, CANCER = "OTAR_0000017", "MONDO_0045024"
DEPTS = (dep.Department(URO, "Nephrology and urology", ("EFO_0003086",)),
         dep.Department(OBS, "Obstetrics and gynaecology", (REPRO,)),
         dep.Department(ONC, "Oncology", (CANCER,)))
SLUGS = [d.slug for d in DEPTS]

MALE_ONLY = {"MONDO_0010811", "MONDO_0005082", "MONDO_0005362", "MONDO_0005372"}   # a sample of list a
BOTH_SEXES = {"MONDO_0002146", "MONDO_0018555"}                                    # a sample of list b
FEMALE_STAYS = {"MONDO_0007254", "MONDO_0005140", "MONDO_0005628"}  # list c: breast cancer, ovarian carcinoma,
#                                                                       male breast carcinoma (breast: no change)


def _row(disease_id, departments, take_out_of=(), signed=False, decision="place"):
    return dep.Row(id=disease_id, name=disease_id, decision=decision, departments=tuple(departments),
                   reason="why", source="test", signed_by=dep.SIGNER if signed else "",
                   signed_on="2026-12-13" if signed else "", take_out_of=tuple(take_out_of))


def _rows(*rows):
    return {r.id: r for r in rows}


# ---------------------------------------------------------------- 1. the rule

def test_a_signed_row_takes_a_disease_out_of_one_department_and_its_others_stay():
    # The ticket's example: prostate cancer sits in Obs and gynae and Oncology by its areas.
    listed = {"PROSTATE": (REPRO, CANCER), "OVARY": (REPRO, CANCER)}
    rows = _rows(_row("PROSTATE", [URO], take_out_of=[OBS], signed=True))
    assert dep.build(listed, DEPTS, rows) == {"PROSTATE": (URO, ONC), "OVARY": (OBS, ONC)}


def test_an_unsigned_row_takes_nothing_out_and_adds_nothing():
    listed = {"PROSTATE": (REPRO, CANCER)}
    rows = _rows(_row("PROSTATE", [URO], take_out_of=[OBS]))
    assert dep.build(listed, DEPTS, rows) == {"PROSTATE": (OBS, ONC)}


def test_a_place_row_without_take_out_of_works_as_before():
    listed = {"HYPOGONADISM": (REPRO,)}
    rows = _rows(_row("HYPOGONADISM", [URO], signed=True))
    assert dep.build(listed, DEPTS, rows) == {"HYPOGONADISM": (URO, OBS)}


def test_the_members_follow_the_take_out():
    listed = {"PROSTATE": (REPRO,), "OVARY": (REPRO,)}
    rows = _rows(_row("PROSTATE", [URO], take_out_of=[OBS], signed=True))
    assert dep.members(listed, DEPTS, rows) == {URO: ("PROSTATE",), OBS: ("OVARY",), ONC: ()}


def test_a_take_out_on_a_retired_id_applies_to_its_successor():
    listed = {"NEW": (REPRO,)}
    rows = _rows(_row("OLD", [URO], take_out_of=[OBS], signed=True))
    with patch.object(dep.hand_list_moves, "successor_for_hand_lists", lambda d: "NEW" if d == "OLD" else None):
        assert dep.build(listed, DEPTS, rows) == {"NEW": (URO,)}


def test_a_take_out_row_parses_and_a_row_without_one_still_parses():
    data = [
        {"id": "MONDO_1", "name": "a", "decision": "place", "departments": [URO], "take_out_of": [OBS],
         "reason": "r", "source": "s", "signed_by": "", "signed_on": ""},
        {"id": "MONDO_2", "name": "b", "decision": "place", "departments": [URO],
         "reason": "r", "source": "s", "signed_by": "Shreshth", "signed_on": "2026-12-13"},
    ]
    rows = dep.parse_hand_list(data, SLUGS)
    assert rows["MONDO_1"].take_out_of == (OBS,) and rows["MONDO_2"].take_out_of == ()


GOOD = {"id": "MONDO_1", "name": "a", "decision": "place", "departments": [URO], "take_out_of": [OBS],
        "reason": "r", "source": "s", "signed_by": "", "signed_on": ""}


@pytest.mark.parametrize("change", [
    lambda r: r.update(take_out_of=[]),                                   # empty
    lambda r: r.update(take_out_of=OBS),                                  # not a list
    lambda r: r.update(take_out_of=[OBS, OBS]),                           # twice
    lambda r: r.update(take_out_of=["emergency"]),                        # not a department
    lambda r: r.update(take_out_of=[URO]),                                # added and taken out at once
    lambda r: r.update(decision="leave out", departments=[]),             # only a place row takes out
    lambda r: r.update(departments=[]),                                   # a place row still adds one or more
    lambda r: r.update(take_out=[OBS]),                                   # a misspelt key
])
def test_a_badly_made_take_out_row_stops_the_build(change):
    row = copy.deepcopy(GOOD)
    change(row)
    with pytest.raises(dep.ListError):
        dep.parse_hand_list([row], SLUGS)


# ---------------------------------------------------------------- 2. the rows DOCTOR1i adds

def _doctor1i_rows():
    return [r for r in dep.hand_list().values() if "DOCTOR1i" in r.source]


def test_the_doctor1i_rows_are_all_unsigned_place_rows_for_nephrology_and_urology():
    rows = _doctor1i_rows()
    assert rows
    for row in rows:
        assert row.decision == dep.PLACE and row.departments == (URO,), row.id
        assert not row.signed, row.id
        assert row.take_out_of in ((), (OBS,)), row.id


def test_29_male_only_rows_and_14_both_sexes_rows():
    rows = _doctor1i_rows()
    assert len([r for r in rows if r.take_out_of]) == 29
    assert len([r for r in rows if not r.take_out_of]) == 14


def test_male_only_rows_take_out_of_obs_and_gynae_and_both_sexes_rows_do_not():
    rows = dep.hand_list()
    for disease_id in MALE_ONLY:
        assert rows[disease_id].take_out_of == (OBS,), disease_id
    for disease_id in BOTH_SEXES:
        assert rows[disease_id].take_out_of == (), disease_id
        assert rows[disease_id].departments == (URO,), disease_id
    for disease_id in FEMALE_STAYS:
        assert disease_id not in rows, disease_id


def test_the_doctor1i_rows_sit_at_the_end_after_the_520_older_rows():
    ids = [row["id"] for row in HAND_DATA]
    doctor1i = [r.id for r in _doctor1i_rows()]
    assert ids[-len(doctor1i):] == doctor1i
    assert len(ids) - len(doctor1i) == 520


def test_every_doctor1i_row_is_filed_in_obs_and_gynae_by_its_open_targets_area():
    areas = {d.slug: d.area_ids for d in dep.departments()}
    for row in _doctor1i_rows():
        have = set(FIXTURE["hand_list_ids"][row.id]["therapeutic_areas"])
        assert have.intersection(areas[OBS]), row.id
        assert FIXTURE["hand_list_ids"][row.id]["name"] == row.name, row.id


def test_while_unsigned_the_doctor1i_rows_change_no_department():
    areas = {r.id: tuple(FIXTURE["hand_list_ids"][r.id]["therapeutic_areas"]) for r in _doctor1i_rows()}
    rows = dep.hand_list()
    without = {k: v for k, v in rows.items() if k not in areas}
    assert dep.build(areas, rows=rows) == dep.build(areas, rows=without)


def test_once_signed_male_only_diseases_leave_obs_and_gynae_and_keep_their_other_departments():
    areas = {r.id: tuple(FIXTURE["hand_list_ids"][r.id]["therapeutic_areas"]) for r in _doctor1i_rows()}
    signed = {k: (dataclasses.replace(v, signed_by=dep.SIGNER, signed_on="2026-12-13")
                  if "DOCTOR1i" in v.source else v) for k, v in dep.hand_list().items()}
    before, after = dep.build(areas, rows={k: v for k, v in signed.items() if k not in areas}), dep.build(areas, rows=signed)
    for row in _doctor1i_rows():
        assert URO in after[row.id], row.id
        if row.take_out_of:
            assert OBS not in after[row.id], row.id
            assert set(after[row.id]) == (set(before[row.id]) - {OBS}) | {URO}, row.id
        else:
            assert set(after[row.id]) == set(before[row.id]) | {URO}, row.id
