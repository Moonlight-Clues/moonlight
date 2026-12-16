"""Ticket DOCTOR1a. Doctor View's departments, as data only. No page reads this yet; DOCTOR1c's page
builder is its one reader.

Two hand-written files, read here and nowhere else:

moonlight/departments.json: the 16 hospital departments (Shreshth, MAIN 12, 12 Dec 2026:
ENT is the 16th, and there is no emergency department). Each has a slug, a name and the
Open Targets therapeutic area ids that file a disease in it, with each area's name as
Moonlight's Open Targets 26.12 copy has it. The names are new words on the site: UNSIGNED
until Kashish signs them.

moonlight/department_hand_list.json: PREP2's hand list, one row for each listed disease that
Open Targets files in no department (519 rows, judged row by row, never by keyword; ticket DOCTOR1c
added a 520th, HP_0002086, a Pulmonology place row, Shreshth, MAIN 13). Ticket DOCTOR1i (MAIN 13,
13 Dec 2026) added place rows for diseases Open Targets already files, on its Obstetrics and
gynaecology page: male-only diseases move to Nephrology and urology, and both-sexes ones are added
there too. Each row:

    id           the Open Targets id
    name         the name, for the person reading the list
    decision     "place"      add the disease to the departments named (416 rows from PREP2,
                              PREP2's 34 ENT rows, placed in Ear, nose and throat, and DOCTOR1c's one)
                 "leave out"  a procedure, normal state, lab finding or body process (30 rows)
                 "unsure"     out of the beta until a clinician decides (18 rows)
                 "emergency"  no emergency department, so it stays out (21 rows)
    departments  the slugs a "place" row adds; empty for every other decision
    take_out_of  optional, a "place" row only (ticket DOCTOR1i): the slugs a signed row takes the
                 disease out of, even when an area id files it there; its other departments stay.
                 A row without this key works exactly as before.
    reason       one line: why
    source       who decided, and where
    signed_by    empty until Shreshth signs the row: then "Shreshth"
    signed_on    empty until he signs it: then the day, as 2026-12-12

How a row counts. Shreshth signs a row by writing "Shreshth" in signed_by and the day in
signed_on, both at once. Only a signed "place" row adds a disease to a department: an
unsigned one adds nothing, so the disease stays out of every department until he signs it.
Only a signed "place" row takes a disease out of the departments in its take_out_of: an unsigned
one takes nothing out, so the area ids still file the disease where they did.
A "leave out", "unsure" or "emergency" row keeps its disease out of every department, signed
or not, even when an area id would file it somewhere; staying out is the safe side.

A department lists a disease when Moonlight lists the disease (pages.sqlite level "listed")
and its Open Targets areas hold one of the department's area ids, or a signed "place" row
names the department, unless a signed "place" row names the department in take_out_of. A disease can sit in more than one department. Symptoms with an organ
home stay where PREP2 placed them (MAIN 12). Every count is computed from the build files at
request time, never stored. A hand-list row keyed by a retired id applies to its successor
too (ticket OT2, hand_list_moves.applies_to).

The pages that will use this sit behind DOCTOR_VIEW_ENABLED (enabled() below). Nothing in
this module changes any page today, the switch on or off.
"""

import datetime
import json
import os
import pathlib
import re
import sqlite3
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, Iterable, List, Mapping, Optional, Tuple

from moonlight import hand_list_moves

HERE = pathlib.Path(__file__).resolve().parent
DEPARTMENTS_FILE = HERE / "departments.json"
HAND_LIST_FILE = HERE / "department_hand_list.json"
SETTING = "DOCTOR_VIEW_ENABLED"

PLACE, LEAVE_OUT, UNSURE, EMERGENCY = "place", "leave out", "unsure", "emergency"
DECISIONS = (PLACE, LEAVE_OUT, UNSURE, EMERGENCY)
OUT = (LEAVE_OUT, UNSURE, EMERGENCY)
SIGNER = "Shreshth"
ROW_KEYS = {"id", "name", "decision", "departments", "reason", "source", "signed_by", "signed_on"}
TAKE_OUT_OF = "take_out_of"  # ticket DOCTOR1i: optional on a place row
_ID = re.compile(r"[A-Za-z]+_[0-9A-Za-z]+")
_SLUG = re.compile(r"[a-z]+(-[a-z]+)*")
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


class ListError(ValueError):
    """A department file is badly made. The build stops."""


@dataclass(frozen=True)
class Department:
    slug: str
    name: str
    area_ids: Tuple[str, ...]


@dataclass(frozen=True)
class Row:
    id: str
    name: str
    decision: str
    departments: Tuple[str, ...]
    reason: str
    source: str
    signed_by: str
    signed_on: str
    take_out_of: Tuple[str, ...] = ()

    @property
    def signed(self) -> bool:
        return bool(self.signed_by)


# ---------------------------------------------------------------- reading the files

def _read(path: pathlib.Path) -> object:
    """The one place the files are read. Tests replace this."""
    return json.loads(path.read_text(encoding="utf-8"))


def parse_departments(data: object) -> Tuple[Department, ...]:
    """The departments, in file order. Any badly made entry raises ListError."""
    if not isinstance(data, dict) or not isinstance(data.get("departments"), list):
        raise ListError("departments.json must hold a list under \"departments\"")
    found: List[Department] = []
    slugs, areas_seen = set(), set()
    for at, entry in enumerate(data["departments"]):
        if not isinstance(entry, dict) or set(entry) != {"slug", "name", "areas"}:
            raise ListError(f"department {at}: must have exactly the keys areas, name, slug")
        slug, name, areas = entry["slug"], entry["name"], entry["areas"]
        if not isinstance(slug, str) or not _SLUG.fullmatch(slug):
            raise ListError(f"department {at}: {slug!r} is not a slug")
        if slug in slugs:
            raise ListError(f"department {at}: {slug} is in the list twice")
        if not isinstance(name, str) or not name.strip():
            raise ListError(f"department {at}: the name must be words")
        if not isinstance(areas, list) or not areas:
            raise ListError(f"department {at}: needs at least one area")
        ids = []
        for area in areas:
            if (not isinstance(area, dict) or set(area) != {"id", "open_targets_name"}
                    or not isinstance(area["id"], str) or not _ID.fullmatch(area["id"])):
                raise ListError(f"department {at}: an area must be {{id, open_targets_name}} with an id")
            if area["id"] in areas_seen:
                raise ListError(f"department {at}: area {area['id']} is in two departments")
            areas_seen.add(area["id"])
            ids.append(area["id"])
        slugs.add(slug)
        found.append(Department(slug=slug, name=name, area_ids=tuple(ids)))
    return tuple(found)


def parse_hand_list(data: object, slugs: Iterable[str]) -> Dict[str, Row]:
    """id -> Row. Any badly made row raises ListError."""
    known = set(slugs)
    if not isinstance(data, list):
        raise ListError("department_hand_list.json must be a list")
    found: Dict[str, Row] = {}
    for at, row in enumerate(data):
        if not isinstance(row, dict) or set(row) - {TAKE_OUT_OF} != ROW_KEYS:
            raise ListError(f"row {at}: must have exactly the keys {sorted(ROW_KEYS)}, "
                            f"and {TAKE_OUT_OF} only if it takes a disease out")
        for key in ROW_KEYS - {"departments", "signed_by", "signed_on"}:
            if not isinstance(row[key], str) or not row[key].strip():
                raise ListError(f"row {at}: {key} must be words")
        if not _ID.fullmatch(row["id"]):
            raise ListError(f"row {at}: {row['id']!r} is not an id")
        if row["id"] in found:
            raise ListError(f"row {at}: {row['id']} is in the list twice")
        if row["decision"] not in DECISIONS:
            raise ListError(f"row {at}: decision {row['decision']!r} is not one of {list(DECISIONS)}")
        depts = row["departments"]
        if not isinstance(depts, list) or not all(isinstance(d, str) for d in depts):
            raise ListError(f"row {at}: departments must be a list of slugs")
        if len(set(depts)) != len(depts):
            raise ListError(f"row {at}: a department is named twice")
        unknown = [d for d in depts if d not in known]
        if unknown:
            raise ListError(f"row {at}: {unknown} are not departments")
        if row["decision"] == PLACE and not depts:
            raise ListError(f"row {at}: a place row names at least one department")
        if row["decision"] != PLACE and depts:
            raise ListError(f"row {at}: only a place row names departments")
        take_out = row.get(TAKE_OUT_OF, [])
        if TAKE_OUT_OF in row:
            if row["decision"] != PLACE:
                raise ListError(f"row {at}: only a place row takes a disease out of a department")
            if not isinstance(take_out, list) or not take_out or not all(isinstance(d, str) for d in take_out):
                raise ListError(f"row {at}: {TAKE_OUT_OF} must be a list of one or more slugs")
            if len(set(take_out)) != len(take_out):
                raise ListError(f"row {at}: a department is taken out of twice")
            unknown = [d for d in take_out if d not in known]
            if unknown:
                raise ListError(f"row {at}: {unknown} are not departments")
            both = [d for d in take_out if d in depts]
            if both:
                raise ListError(f"row {at}: {both} are both added and taken out")
        signed_by, signed_on = row["signed_by"], row["signed_on"]
        if not isinstance(signed_by, str) or not isinstance(signed_on, str):
            raise ListError(f"row {at}: signed_by and signed_on are words, or empty")
        if bool(signed_by) != bool(signed_on):
            raise ListError(f"row {at}: signed_by and signed_on are filled together")
        if signed_by and signed_by != SIGNER:
            raise ListError(f"row {at}: only {SIGNER} signs this list")
        if signed_on:
            if not _DAY.fullmatch(signed_on):
                raise ListError(f"row {at}: signed_on is a day, as 2026-12-12")
            try:
                datetime.date.fromisoformat(signed_on)
            except ValueError:
                raise ListError(f"row {at}: {signed_on} is not a day") from None
        found[row["id"]] = Row(id=row["id"], name=row["name"], decision=row["decision"],
                               departments=tuple(depts), reason=row["reason"], source=row["source"],
                               signed_by=signed_by, signed_on=signed_on, take_out_of=tuple(take_out))
    return found


@lru_cache(maxsize=1)
def departments() -> Tuple[Department, ...]:
    return parse_departments(_read(DEPARTMENTS_FILE))


@lru_cache(maxsize=1)
def hand_list() -> Dict[str, Row]:
    return parse_hand_list(_read(HAND_LIST_FILE), (d.slug for d in departments()))


def by_slug(slug: str) -> Optional[Department]:
    return next((d for d in departments() if d.slug == slug), None)


def and_spellings() -> Dict[str, str]:
    """Ticket ADDR1. A department name written with "-and-" in the address, mapped to its real slug.

    Read from departments.json only. "Obstetrics and gynaecology" is written
    obstetrics-and-gynaecology and belongs at obstetrics-gynaecology. "Ear, nose and throat"
    is written ear-nose-and-throat. A name with no separate "and" adds nothing.
    """
    found: Dict[str, str] = {}
    for dept in departments():
        written = re.sub(r"[^a-z0-9]+", "-", dept.name.casefold().replace(",", " ")).strip("-")
        if written != dept.slug and "-and-" in written:
            found[written] = dept.slug
    return found


# ---------------------------------------------------------------- the map

def _rules(rows: Mapping[str, Row]) -> Tuple[Dict[str, Tuple[str, ...]], set, Dict[str, set]]:
    """(disease id -> departments its signed place row adds, ids kept out, disease id -> departments
    its signed place row takes it out of (DOCTOR1i)), each row also keyed by its successor when the
    release retired its id (OT2)."""
    added: Dict[str, Tuple[str, ...]] = {}
    kept_out = set()
    taken_out: Dict[str, set] = {}
    for row in rows.values():
        for disease_id in hand_list_moves.applies_to(row.id):
            if disease_id != row.id and disease_id in rows:
                continue  # the successor's own row wins (OT2)
            if row.decision in OUT:
                kept_out.add(disease_id)
            elif row.signed:
                added[disease_id] = tuple(dict.fromkeys(added.get(disease_id, ()) + row.departments))
                taken_out.setdefault(disease_id, set()).update(row.take_out_of)
    return added, kept_out, taken_out


def departments_of(disease_id: str, areas: Iterable[str],
                   depts: Optional[Tuple[Department, ...]] = None,
                   rows: Optional[Mapping[str, Row]] = None) -> Tuple[str, ...]:
    """The slugs of every department a listed disease sits in, in file order."""
    return build({disease_id: tuple(areas)}, depts, rows).get(disease_id, ())


def build(listed: Mapping[str, Iterable[str]],
          depts: Optional[Tuple[Department, ...]] = None,
          rows: Optional[Mapping[str, Row]] = None) -> Dict[str, Tuple[str, ...]]:
    """listed: every listed disease id -> its Open Targets therapeutic area ids.
    Returns disease id -> the slugs of its departments, for each disease in one or more."""
    depts = departments() if depts is None else depts
    rows = hand_list() if rows is None else rows
    added, kept_out, taken_out = _rules(rows)
    found: Dict[str, Tuple[str, ...]] = {}
    for disease_id, areas in listed.items():
        if disease_id in kept_out:
            continue
        have = set(areas)
        slugs = {d.slug for d in depts if have.intersection(d.area_ids)}
        slugs.update(added.get(disease_id, ()))
        slugs.difference_update(taken_out.get(disease_id, ()))
        if slugs:
            found[disease_id] = tuple(d.slug for d in depts if d.slug in slugs)
    return found


def members(listed: Mapping[str, Iterable[str]],
            depts: Optional[Tuple[Department, ...]] = None,
            rows: Optional[Mapping[str, Row]] = None) -> Dict[str, Tuple[str, ...]]:
    """slug -> the ids of its diseases, sorted; every department appears, even an empty one."""
    depts = departments() if depts is None else depts
    out: Dict[str, List[str]] = {d.slug: [] for d in depts}
    for disease_id, slugs in build(listed, depts, rows).items():
        for slug in slugs:
            out[slug].append(disease_id)
    return {slug: tuple(sorted(ids)) for slug, ids in out.items()}


def listed_from_files(pages_path: pathlib.Path, ot_path: pathlib.Path) -> Dict[str, Tuple[str, ...]]:
    """Every listed disease in pages.sqlite -> its therapeutic areas in the Open Targets copy.
    A listed page the copy does not hold gets no areas (it can still be placed by hand)."""
    with sqlite3.connect(f"file:{pages_path}?mode=ro", uri=True) as pages:
        listed = [r[0] for r in pages.execute("select id from page where level = 'listed'")]
    with sqlite3.connect(f"file:{ot_path}?mode=ro", uri=True) as ot:
        areas = {r[0]: tuple(json.loads(r[1] or "[]"))
                 for r in ot.execute("select id, therapeutic_areas from disease")}
    return {disease_id: areas.get(disease_id, ()) for disease_id in listed}


def unsigned_place_rows(rows: Optional[Mapping[str, Row]] = None) -> Tuple[Row, ...]:
    """The place rows still waiting on Shreshth's signature, in file order."""
    rows = hand_list() if rows is None else rows
    return tuple(r for r in rows.values() if r.decision == PLACE and not r.signed)
