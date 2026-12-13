"""Ticket OBS34 (MAIN 13, Shreshth, 13 Dec 2026). After DOCTOR1i, 34 diseases on Obstetrics and
gynaecology were not reproductive diseases of either sex: Open Targets' "reproductive system or breast
disease" area (OTAR_0000017) filed them there. Each gets one UNSIGNED place row: take_out_of names
Obstetrics and gynaecology, and departments names its proposed home, a department its own Open Targets
areas already file it in. Grouped by the area that gives the home:

    endocrine system disorder   18 -> Endocrinology and metabolism
    infectious disease           9 -> Infectious diseases
    nervous system disorder      5 -> Neurology
    urinary system disorder      2 -> Nephrology and urology

Unsigned, nothing changes: Shreshth signs. Signed, each leaves Obstetrics and gynaecology and keeps
every other department. No network.
"""

import json
import pathlib

from moonlight import departments as dep

ROOT = pathlib.Path(__file__).resolve().parent.parent
HAND_DATA = json.loads(dep.HAND_LIST_FILE.read_text(encoding="utf-8"))
FIXTURE = json.loads((ROOT / "fixtures" / "departments_doctor1a" / "ot_26_12.json").read_text(encoding="utf-8"))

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


def test_every_row_is_an_unsigned_place_row_taking_the_disease_out_of_obs_and_gynae_only():
    for row in _obs34_rows():
        assert row.decision == dep.PLACE, row.id
        assert row.take_out_of == (OBS,), row.id
        assert len(row.departments) == 1, row.id
        assert row.signed_by == "" and row.signed_on == "", row.id
        assert f"Open Targets area: {GROUP[row.departments[0]]}" in row.source, row.id
    unsigned = {r.id for r in dep.unsigned_place_rows()}
    assert {r.id for r in _obs34_rows()} <= unsigned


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


def test_unsigned_the_34_stay_exactly_where_their_areas_file_them():
    rows = dep.hand_list()
    ids = [r.id for r in _obs34_rows()]
    without = {k: v for k, v in rows.items() if k not in ids}
    assert dep.build(_areas(ids), rows=rows) == dep.build(_areas(ids), rows=without)
    assert all(OBS in slugs for slugs in dep.build(_areas(ids), rows=rows).values())


def test_signed_each_leaves_obs_and_gynae_and_keeps_every_other_department():
    rows = dict(dep.hand_list())
    ids = [r.id for r in _obs34_rows()]
    before = dep.build(_areas(ids), rows=rows)
    for i in ids:
        rows[i] = dep.Row(**dict(rows[i].__dict__, signed_by=dep.SIGNER, signed_on="2026-12-13"))
    after = dep.build(_areas(ids), rows=rows)
    assert set(after) == set(ids)  # no disease loses every department
    for i in ids:
        assert OBS not in after[i], i
        assert set(after[i]) == set(before[i]) - {OBS}, i
        assert rows[i].departments[0] in after[i], i
