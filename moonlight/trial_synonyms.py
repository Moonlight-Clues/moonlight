"""Ticket TRIALSYN1. Recruiting and by-invitation trials linked through an
Open Targets exact synonym, for a synonym that adds 20 new links or fewer.

Off unless TRIALS_SYNONYMS_ENABLED is set. With it off, this module is not
read and no page changes.

The links file is moonlight/trial_synonym_links.json, made by
scripts/build_trial_synonyms.py. Cleaning matches scripts/trial_synonyms_report.py:
5 or more characters, and a synonym shared by more than one disease is dropped.
The 20 counts recruiting and by-invitation trials, interventional and
observational together. A disease's own name is included only when the trial
is not already linked and that name adds 20 such trials or fewer.
A trial filed under more than 5 conditions is not mixed with the direct trials
and is not counted in the In trials number.
"""

import json
import os
import pathlib
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from moonlight import trials

SETTING = "TRIALS_SYNONYMS_ENABLED"
MAX_NEW_LINKS = 20
CONDITION_LINE = 5  # more than this many conditions: the separate line
# UNSIGNED. New words, not signed yet.
AMONG_OTHERS = "Also lists this condition among others"
LINKS_FILE = pathlib.Path(__file__).with_name("trial_synonym_links.json")

_LINKS: Optional[Dict[str, List[dict]]] = None
_HIDDEN: Optional[Dict[str, frozenset]] = None


def enabled() -> bool:
    """The switch. Unset, empty, or anything but 1/true/on/yes: off."""
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def rare_rows(rows: Iterable[Tuple[str, str, str, str]],
              max_links: int = MAX_NEW_LINKS) -> List[Tuple[str, str, str, str]]:
    """Keep the rows of a (synonym, disease) that adds at most max_links
    distinct trials. Exactly max_links is kept. rows are
    (disease id, NCT number, condition, synonym). Pure."""
    by_synonym: Dict[Tuple[str, str], Set[str]] = {}
    rows = list(rows)
    for disease_id, nct, _condition, synonym in rows:
        by_synonym.setdefault((synonym, disease_id), set()).add(nct)
    keep = {key for key, ncts in by_synonym.items() if len(ncts) <= max_links}
    return [row for row in rows if (row[3], row[0]) in keep]


def unshared_own_names(rows: Sequence[dict], listed: Set[str], normalize,
                       min_length: int = 5) -> Dict[str, Dict[str, str]]:
    """A listed disease's own name, when TRIALSYN1a would skip it for being the
    name again, and nobody else claims it. {cleaned name: {disease id: the name
    as written}}. A name under min_length, or claimed by another disease as its
    name or as an exact synonym, is left out. Pure."""
    claims: Dict[str, Set[str]] = {}
    names: Dict[str, Tuple[str, str]] = {}
    for row in rows:
        disease_id = row.get("id")
        if not disease_id:
            continue
        written = row.get("name") or ""
        key = normalize(written)
        if key:
            claims.setdefault(key, set()).add(disease_id)
        if disease_id in listed and key and len(key) >= min_length:
            names[disease_id] = (key, written)
        for synonym in row.get("exactSynonyms") or []:
            synonym_key = normalize(synonym)
            if synonym_key and synonym_key != key:
                claims.setdefault(synonym_key, set()).add(disease_id)
    index: Dict[str, Dict[str, str]] = {}
    for disease_id, (key, written) in names.items():
        if claims.get(key) == {disease_id}:
            index.setdefault(key, {})[disease_id] = written
    return index


def one_each(rows: Iterable[Tuple[str, str, str, str]]) -> List[Tuple[str, str, str, str]]:
    """One row per (disease, trial): the first by condition, then synonym. Pure."""
    chosen: Dict[Tuple[str, str], Tuple[str, str, str, str]] = {}
    for row in rows:
        key = (row[0], row[1])
        if key not in chosen or (row[2], row[3]) < (chosen[key][2], chosen[key][3]):
            chosen[key] = row
    return [chosen[key] for key in sorted(chosen)]


def is_among_others(condition_count: int, line: int = CONDITION_LINE) -> bool:
    """More than `line` conditions. Exactly `line` stays with the direct list. Pure."""
    return condition_count > line


def _hidden() -> Dict[str, frozenset]:
    """The same hidden list the recruiting panel uses (ticket TR3b), including
    a moved disease id's successor. Imported here so this module does not load
    the API at import time."""
    global _HIDDEN
    if _HIDDEN is None:
        from moonlight import api
        _HIDDEN = api._HIDDEN_TRIALS
    return _HIDDEN


def _links() -> Dict[str, List[dict]]:
    global _LINKS
    if _LINKS is None:
        grouped: Dict[str, List[dict]] = {}
        if LINKS_FILE.exists():
            data = json.loads(LINKS_FILE.read_text(encoding="utf-8"))
            for link in data.get("links") or []:
                grouped.setdefault(link["disease_id"], []).append(link)
        _LINKS = grouped
    return _LINKS


def forget() -> None:
    """Drop the cached file. Tests that point the file elsewhere call this."""
    global _LINKS, _HIDDEN
    _LINKS = None
    _HIDDEN = None


def _ordered(items: List[dict]) -> List[dict]:
    """The recruiting list's order: recruiting first, then by invitation;
    newest start year first; unknown years last; a tie goes to the higher NCT."""
    items.sort(key=lambda item: item.get("nct_id") or "", reverse=True)
    items.sort(key=lambda item: (item.get("start_year") is None, -(item.get("start_year") or 0)))
    items.sort(key=lambda item: 0 if item.get("status") == trials.RECRUITING else 1)
    return items


def _items(disease_id: str, among: bool) -> List[dict]:
    if not enabled():
        return []
    hidden = _hidden().get(disease_id, frozenset())
    items = []
    for link in _links().get(disease_id, []):
        nct = str(link.get("nct_id") or "").upper()
        if not nct or nct in hidden:
            continue
        if is_among_others(int(link.get("condition_count") or 0)) != among:
            continue
        if link.get("status") not in trials.SHOWN_STATUSES:
            continue
        items.append({
            "nct_id": nct,
            "title": link.get("title") or "",
            "phases": list(link.get("phases") or []),
            "countries": list(link.get("countries") or []),
            "url": trials.study_url(nct) + trials.CONTACTS_ANCHOR,
            "start_year": link.get("start_year"),
            "status": link.get("status"),
        })
    return _ordered(items)


def direct_items(disease_id: str) -> List[dict]:
    """Synonym trials with 5 conditions or fewer, in the recruiting list's shape.
    Empty when the switch is off. Never includes a trial filed under more than
    5 conditions, and never a trial hidden from this disease's recruiting panel."""
    return _items(disease_id, among=False)


def among_items(disease_id: str) -> List[dict]:
    """Synonym trials filed under more than 5 conditions. Empty when the switch
    is off. These stay out of the recruiting list and out of the In trials number."""
    return _items(disease_id, among=True)
