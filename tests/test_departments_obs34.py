"""Ticket OBS34 (MAIN 13, Shreshth, 13 Dec 2026). After DOCTOR1i, 34 diseases on Obstetrics and
gynaecology were not reproductive diseases of either sex: Open Targets' "reproductive system or breast
disease" area (OTAR_0000017) filed them there. Each gets one place row, and departments names its home,
a department its own Open Targets areas already file it in. Grouped by the area that gives the home:

    endocrine system disorder   18 -> Endocrinology and metabolism
    infectious disease           9 -> Infectious diseases
    nervous system disorder      5 -> Neurology
    urinary system disorder      2 -> Nephrology and urology

Shreshth signed all 34 (MAIN 13, 13 Dec 2026). 29 rows take the disease out of Obstetrics and
gynaecology (take_out_of). The 3 precocious puberty rows, classic CAH and hyperprolactinemia have no
take_out_of: they stay in Obstetrics and gynaecology and keep Endocrinology and metabolism. On the 26.12
build Obstetrics and gynaecology goes from 216 to 187; every other department keeps its count. No network.
"""

import json
import pathlib

from moonlight import departments as dep

ROOT = pathlib.Path(__file__).resolve().parent.parent
HAND_DATA = json.loads(dep.HAND_LIST_FILE.read_text(encoding="utf-8"))
FIXTURE = json.loads((ROOT / "fixtures" / "departments_doctor1a" / "ot_26_12.json").read_text(encoding="utf-8"))
OBS_LISTED = json.loads((ROOT / "fixtures" / "departments_obs34" / "obs_gynae_26_12.json")
                        .read_text(encoding="utf-8"))["listed"]

OBS = "obstetrics-gynaecology"
ENDO, INF, NEURO, URO = "endocrinology-metabolism", "infectious-diseases", "neurology", "nephrology-urology"
HOMES = {
    ENDO: {"MONDO_0019933", "MONDO_0020528", "MONDO_0002787", "MONDO_0019165", "MONDO_0008728", "MONDO_0019612",
           "MONDO_0005804", "MONDO_0005152", "MONDO_0006802", "MONDO_0019613", "MONDO_0015791", "MONDO_0017582",
           "MONDO_0006373", "MONDO_0003381", "MONDO_0017611", "MONDO_0008300", "MONDO_0000088", "MONDO_0010911"},
    INF: {"MONDO_0012268", "MONDO_0005639", "MONDO_0005109", "MONDO_0005797", "EFO_0000180", "EFO_1001348",
          "MONDO_0006042", "MONDO_0004944", "MONDO_0006019"},
    NEURO: {"MONDO_0018544", "MONDO_0015339", "MONDO_0010247", "MONDO_0008840", "MONDO_0008056"},
    URO: {"MONDO_0003529", "MONDO_0006939"},
}
# Shreshth, MAIN 13: these five stay in Obstetrics and gynaecology (no take_out_of).
STAY = {"MONDO_0019165", "MONDO_0015791", "MONDO_0000088", "MONDO_0008728", "MONDO_0005804"}
GROUP = {ENDO: "endocrine system disorder", INF: "infectious disease", NEURO: "nervous system disorder",
         URO: "urinary system disorder"}


def _obs34_rows():
    return [r for r in dep.hand_list().values() if r.source.startswith("OBS34")]


def _areas(ids):
    return {i: tuple(FIXTURE["hand_list_ids"][i]["therapeutic_areas"]) for i in ids}


def test_34_rows_18_endocrine_9_infectious_5_nervous_2_urinary():
    rows = _obs34_rows()
    assert len(rows) == 34
    assert {slug: {r.id for r in rows if r.departments == (slug,)} for slug in HOMES} == HOMES
    assert sum(len(ids) for ids in HOMES.values()) == 34


def test_every_row_is_a_signed_place_row_and_29_take_the_disease_out_of_obs_and_gynae():
    for row in _obs34_rows():
        assert row.decision == dep.PLACE, row.id
        assert len(row.departments) == 1, row.id
        assert (row.signed_by, row.signed_on) == ("Shreshth", "2026-12-13"), row.id
        assert f"Open Targets area: {GROUP[row.departments[0]]}" in row.source, row.id
        assert row.take_out_of == (() if row.id in STAY else (OBS,)), row.id
    assert STAY <= HOMES[ENDO]
    assert sum(1 for r in _obs34_rows() if r.take_out_of) == 29
    unsigned = {r.id for r in dep.unsigned_place_rows()}
    assert not {r.id for r in _obs34_rows()} & unsigned


def test_the_rows_sit_at_the_end_after_the_563_older_rows():
    ids = [row["id"] for row in HAND_DATA]
    assert ids[563:] == [r.id for r in _obs34_rows()]


def test_each_disease_is_filed_in_obs_and_gynae_and_in_its_home_by_its_own_open_targets_areas():
    by_slug = {d.slug: set(d.area_ids) for d in dep.departments()}
    for row in _obs34_rows():
        have = set(FIXTURE["hand_list_ids"][row.id]["therapeutic_areas"])
        assert FIXTURE["hand_list_ids"][row.id]["name"] == row.name, row.id
        assert have & by_slug[OBS], row.id
        assert have & by_slug[row.departments[0]], row.id


def test_unsigned_the_34_would_stay_exactly_where_their_areas_file_them():
    rows = dict(dep.hand_list())
    ids = [r.id for r in _obs34_rows()]
    for i in ids:
        rows[i] = dep.Row(**dict(rows[i].__dict__, signed_by="", signed_on=""))
    without = {k: v for k, v in rows.items() if k not in ids}
    assert dep.build(_areas(ids), rows=rows) == dep.build(_areas(ids), rows=without)
    assert all(OBS in slugs for slugs in dep.build(_areas(ids), rows=rows).values())


def test_signed_29_leave_obs_and_gynae_5_stay_and_each_keeps_every_other_department():
    rows = dep.hand_list()
    ids = [r.id for r in _obs34_rows()]
    without = {k: v for k, v in rows.items() if k not in ids}
    before = dep.build(_areas(ids), rows=without)
    after = dep.build(_areas(ids), rows=rows)
    assert set(after) == set(ids)  # no disease loses every department
    for i in ids:
        assert rows[i].departments[0] in after[i], i
        if i in STAY:
            assert OBS in after[i] and ENDO in after[i], i
            assert set(after[i]) == set(before[i]), i
        else:
            assert OBS not in after[i], i
            assert set(after[i]) == set(before[i]) - {OBS}, i


def test_obs_and_gynae_goes_from_216_to_187_on_the_26_12_build():
    rows = dep.hand_list()
    without = {k: v for k, v in rows.items() if not v.source.startswith("OBS34")}
    assert len(OBS_LISTED) == 216
    assert len(dep.members(OBS_LISTED, rows=without)[OBS]) == 216
    after = dep.members(OBS_LISTED, rows=rows)
    assert len(after[OBS]) == 187
    assert set(OBS_LISTED) - set(after[OBS]) == {r.id for r in _obs34_rows() if r.id not in STAY}
