"""Ticket DOCTOR1c. Doctor View's page builder: what the departments index and each department page show.

It reads DOCTOR1a's department data (departments.py) and the site's own build files, and returns plain
records. It writes no HTML and holds no words: DOCTOR1b draws the pages from these records, and every
word on them is for Kashish to sign. The department names come from departments.json (UNSIGNED there).

What each count is, and where it comes from (nothing is stored; every count is worked out from the files
in use, each time they change):

    a department's diseases   every listed disease (pages.sqlite level "listed") that departments.build()
                              places in it: by its Open Targets therapeutic areas in the copy, or by a
                              signed "place" row on the hand list; a disease in two departments counts
                              in both
    approved                  the disease page's own Approved tile: pages.sqlite approved_main
    recruiting                the disease page's own Recruiting now count: the trials index's
                              disease_recruiting (the same index /trials draws from), or None when there
                              is no trials index in use (no file, or a file too old to show)
    with an approved medicine approved >= 1
    with a trial recruiting   recruiting >= 1
    both, neither             the two above together, and neither of them

Diseases are filed A to Z as the Diseases A to Z files them (disease_index.letter_of and natural_key on
the shown name, disease_page.display_name). Off unless DOCTOR_VIEW_ENABLED is set (departments.enabled):
current() then answers None, and nothing on the site reads this module.
"""

import json
import threading
from dataclasses import dataclass
from typing import Dict, Iterable, Mapping, Optional, Sequence, Tuple

from moonlight import departments, disease_index, disease_page

ALL, APPROVED, RECRUITING, BOTH, NEITHER = "all", "approved", "recruiting", "both", "neither"
FILTERS = (ALL, APPROVED, RECRUITING, BOTH, NEITHER)
A_TO_Z, MOST_APPROVED, MOST_RECRUITING = "a-z", "approved", "recruiting"
ORDERS = (A_TO_Z, MOST_APPROVED, MOST_RECRUITING)
DEFAULT_ORDER = A_TO_Z
KEYS = disease_index.KEYS  # "0-9" first, then A to Z, as the Diseases A to Z


class ViewError(RuntimeError):
    """A listed disease the builder cannot file (no address or no letter). No page is better than half a page."""


@dataclass(frozen=True)
class Disease:
    id: str
    slug: str
    name: str                    # the shown name, as the disease page shows it
    letter: str                  # a key of KEYS
    approved: int                # the disease page's Approved tile
    recruiting: Optional[int]    # recruiting trials linked to it; None with no trials index

    @property
    def has_approved(self) -> bool:
        return self.approved >= 1

    @property
    def has_recruiting(self) -> bool:
        return bool(self.recruiting)

    def is_in(self, which: str) -> bool:
        if which == ALL:
            return True
        if which == APPROVED:
            return self.has_approved
        if which == RECRUITING:
            return self.has_recruiting
        if which == BOTH:
            return self.has_approved and self.has_recruiting
        if which == NEITHER:
            return not self.has_approved and not self.has_recruiting
        raise ValueError(f"{which!r} is not one of {FILTERS}")


@dataclass(frozen=True)
class Counts:
    diseases: int
    with_approved: int
    with_recruiting: Optional[int]   # None with no trials index, and so are both and neither
    both: Optional[int]
    neither: Optional[int]


def count(diseases: Sequence[Disease], trials_known: bool = True) -> Counts:
    approved = sum(1 for d in diseases if d.has_approved)
    if not trials_known:
        return Counts(len(diseases), approved, None, None, None)
    return Counts(len(diseases), approved,
                  sum(1 for d in diseases if d.has_recruiting),
                  sum(1 for d in diseases if d.has_approved and d.has_recruiting),
                  sum(1 for d in diseases if not d.has_approved and not d.has_recruiting))


def _a_to_z(disease: Disease) -> tuple:
    return (disease_index.natural_key(disease_index.filing_name(disease.name)), disease.id)


def ordered(diseases: Iterable[Disease], order: str = DEFAULT_ORDER) -> Tuple[Disease, ...]:
    """A to Z, or most first with ties A to Z. A missing recruiting count sorts as none."""
    rows = sorted(diseases, key=_a_to_z)
    if order == A_TO_Z:
        return tuple(rows)
    if order == MOST_APPROVED:
        return tuple(sorted(rows, key=lambda d: -d.approved))
    if order == MOST_RECRUITING:
        return tuple(sorted(rows, key=lambda d: -(d.recruiting or 0)))
    raise ValueError(f"{order!r} is not one of {ORDERS}")


@dataclass(frozen=True)
class DepartmentPage:
    slug: str
    name: str                              # from departments.json, UNSIGNED there
    diseases: Tuple[Disease, ...]          # A to Z
    counts: Counts
    letters: Tuple[Tuple[str, int], ...]   # every key of KEYS, in order, with how many diseases file under it
    trials_known: bool

    def first_letter(self) -> Optional[str]:
        """The first key with a disease: the letter a page opens on."""
        return next((key for key, n in self.letters if n), None)

    def under(self, letter: str) -> Tuple[Disease, ...]:
        return tuple(d for d in self.diseases if d.letter == letter)

    def shown(self, letter: Optional[str] = None, which: str = ALL,
              order: str = DEFAULT_ORDER) -> Tuple[Disease, ...]:
        """The diseases a list shows: one letter (or all), one filter, one order."""
        rows = self.diseases if letter is None else self.under(letter)
        return ordered((d for d in rows if d.is_in(which)), order)

    def counts_under(self, letter: Optional[str] = None) -> Counts:
        return count(self.diseases if letter is None else self.under(letter), self.trials_known)


@dataclass(frozen=True)
class IndexPage:
    departments: Tuple[Tuple[str, str, Counts], ...]   # (slug, name, counts), in departments.json's order
    listed: int                 # every listed disease
    in_a_department: int        # listed diseases in at least one department
    in_more_than_one: int
    in_none: int


@dataclass(frozen=True)
class View:
    index: IndexPage
    pages: Mapping[str, DepartmentPage]   # slug -> page
    release: str                          # the Open Targets release the copy holds
    checked: Optional[str]                # the trials file's checked day, or None with no trials index

    def page(self, slug: str) -> Optional[DepartmentPage]:
        return self.pages.get(slug)


# ---------------------------------------------------------------- building

@dataclass(frozen=True)
class Listed:
    """One listed disease page, as pages.sqlite holds it."""
    id: str
    slug: Optional[str]
    name: str           # the stored name
    approved: int       # approved_main


def build(listed: Sequence[Listed], areas: Mapping[str, Iterable[str]],
          recruiting: Optional[Mapping[str, int]], release: str = "", checked: Optional[str] = None,
          depts: Optional[Tuple[departments.Department, ...]] = None,
          rows: Optional[Mapping[str, departments.Row]] = None) -> View:
    """listed: every listed disease page. areas: disease id -> its Open Targets therapeutic area ids (a disease
    the copy does not hold may be missing). recruiting: the trials index's disease_recruiting, or None."""
    depts = departments.departments() if depts is None else depts
    by_id = {entry.id: entry for entry in listed}
    placed = departments.build({d: tuple(areas.get(d, ())) for d in by_id}, depts, rows)
    trials_known = recruiting is not None
    made: Dict[str, Disease] = {}
    for disease_id in placed:
        entry = by_id[disease_id]
        shown = disease_page.display_name(entry.id, entry.name)
        letter = disease_index.letter_of(shown)
        if not entry.slug or letter is None:
            raise ViewError(f"{entry.id}: a listed disease with no address or no letter")
        made[disease_id] = Disease(entry.id, entry.slug, shown, letter, int(entry.approved),
                                   int(recruiting.get(entry.id, 0)) if trials_known else None)
    members: Dict[str, list] = {d.slug: [] for d in depts}
    for disease_id, slugs in placed.items():
        for slug in slugs:
            members[slug].append(made[disease_id])
    pages = {}
    for dept in depts:
        diseases = ordered(members[dept.slug])
        letters = tuple((key, sum(1 for d in diseases if d.letter == key)) for key in KEYS)
        pages[dept.slug] = DepartmentPage(dept.slug, dept.name, diseases, count(diseases, trials_known),
                                          letters, trials_known)
    index = IndexPage(departments=tuple((d.slug, d.name, pages[d.slug].counts) for d in depts),
                      listed=len(by_id), in_a_department=len(placed),
                      in_more_than_one=sum(1 for slugs in placed.values() if len(slugs) > 1),
                      in_none=len(by_id) - len(placed))
    return View(index, pages, release, checked if trials_known else None)


def listed_of(pages) -> Tuple[Listed, ...]:
    """Every listed disease page in pages.sqlite (disease_page.Pages)."""
    return tuple(Listed(r["id"], r["slug"], r["name"], r["approved_main"]) for r in pages._all(
        "select id, slug, name, approved_main from page where level = 'listed'"))


def areas_of(copy) -> Dict[str, Tuple[str, ...]]:
    """disease id -> its therapeutic areas, from Moonlight's Open Targets copy (ot_copy.Copy)."""
    return {r[0]: tuple(json.loads(r[1] or "[]")) for r in copy.rows("select id, therapeutic_areas from disease")}


def from_files(pages, copy, trials_index=None) -> View:
    """The view from the files the site has open: pages.sqlite, the copy and the trials index (or None)."""
    recruiting = trials_index.disease_recruiting if trials_index is not None else None
    checked = trials_index.checked if trials_index is not None else None
    return build(listed_of(pages), areas_of(copy), recruiting, copy.release, checked)


_lock = threading.Lock()
_kept: Optional[Tuple[tuple, View]] = None


def department_slugs() -> Tuple[str, ...]:
    """Ticket DOCTOR1h: the 16 slugs from departments.json, the clean addresses; reads no build file."""
    return tuple(d.slug for d in departments.departments())


def current(pages, copy, trials_index=None) -> Optional[View]:
    """The view for the files in use, worked out once for each set of files. None when DOCTOR_VIEW_ENABLED is
    off, or when pages.sqlite or the copy is missing."""
    global _kept
    if not departments.enabled() or pages is None or copy is None:
        return None
    key = (id(pages), id(copy), id(trials_index))
    with _lock:
        if _kept is None or _kept[0] != key:
            _kept = (key, from_files(pages, copy, trials_index))
        return _kept[1]


def forget() -> None:
    global _kept
    with _lock:
        _kept = None
