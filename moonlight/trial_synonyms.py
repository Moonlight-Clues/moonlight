"""Ticket TRIALSYN1. Recruiting and by-invitation trials linked through an
Open Targets exact synonym, for a synonym that adds 20 new links or fewer,
and only for a disease that has an Orphanet cross-reference.

Off unless TRIALS_SYNONYMS_ENABLED is set. With it off, this module is not
read and no page changes.

The links file is moonlight/trial_synonym_links.json, made by
scripts/build_trial_synonyms.py. Cleaning matches scripts/trial_synonyms_report.py:
5 or more characters, and a synonym shared by more than one disease is dropped.
A synonym that only repeats the disease's own name is not a second link.
Only interventional trials already in the pinned trials file are included.
A disease is kept only when the pinned Open Targets 26.12 disease data has a
dbXRefs value starting with "Orphanet:". Synonyms in
moonlight/trial_synonym_blocks.json are never a link.
A trial filed under more than 5 conditions is not linked.
A link is shown only when disease, trial, condition and synonym match a row
in moonlight/trial_synonym_allow.json.
"""

import json
import os
import pathlib
import unicodedata
from typing import Dict, Iterable, List, Optional, Set, Tuple

from moonlight import trials

SETTING = "TRIALS_SYNONYMS_ENABLED"
MAX_NEW_LINKS = 20
CONDITION_LINE = 5  # more than this many conditions: the trial is not linked
LINKS_FILE = pathlib.Path(__file__).with_name("trial_synonym_links.json")
BLOCKS_FILE = pathlib.Path(__file__).with_name("trial_synonym_blocks.json")
ALLOW_FILE = pathlib.Path(__file__).with_name("trial_synonym_allow.json")
ORPHANET_XREF = "Orphanet:"

_LINKS: Optional[Dict[str, List[dict]]] = None
_HIDDEN: Optional[Dict[str, frozenset]] = None
_ALLOW: Optional[Set[Tuple[str, str, str, str]]] = None


def has_orphanet_xref(dbxrefs: Optional[Iterable[str]]) -> bool:
    """True when the pinned disease row's dbXRefs holds an Orphanet id
    ("Orphanet:2073"). An Orphanet_ disease id with no such cross-reference
    does not count. Pure."""
    return any(isinstance(item, str) and item.startswith(ORPHANET_XREF) for item in dbxrefs or [])


def blocked_synonyms() -> List[dict]:
    """The block list, as written in the pinned disease data, each with a reason."""
    data = json.loads(BLOCKS_FILE.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("trial_synonym_blocks.json must be a list")
    return data


def _clean(text: str) -> str:
    """The same cleaning as build_trials.normalize_name: NFKD, drop combining
    marks, lower-case, strip. No other change."""
    plain = "".join(ch for ch in unicodedata.normalize("NFKD", text)
                    if not unicodedata.combining(ch))
    return plain.lower().strip()


def blocked_keys() -> Set[str]:
    """Cleaned spellings of the blocked synonyms. A link whose synonym cleans
    to one of these is left out."""
    keys = set()
    for entry in blocked_synonyms():
        written = entry.get("synonym") if isinstance(entry, dict) else None
        if not isinstance(written, str) or not written.strip():
            raise ValueError(f"a block needs a synonym: {entry!r}")
        keys.add(_clean(written))
    return keys


def synonym_is_blocked(synonym: str) -> bool:
    """True when this synonym, cleaned, is on the block list."""
    return _clean(synonym) in blocked_keys()


def eligible_rows(rows: Iterable[Tuple[str, str, str, str]], orphanet_ids: Set[str],
                  blocked: Set[str]) -> List[Tuple[str, str, str, str]]:
    """Rows whose disease has an Orphanet cross-reference and whose synonym
    is not blocked. rows are (disease id, NCT number, condition, synonym). Pure."""
    return [row for row in rows
            if row[0] in orphanet_ids and _clean(row[3]) not in blocked]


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


def one_each(rows: Iterable[Tuple[str, str, str, str]]) -> List[Tuple[str, str, str, str]]:
    """One row per (disease, trial): the first by condition, then synonym. Pure."""
    chosen: Dict[Tuple[str, str], Tuple[str, str, str, str]] = {}
    for row in rows:
        key = (row[0], row[1])
        if key not in chosen or (row[2], row[3]) < (chosen[key][2], chosen[key][3]):
            chosen[key] = row
    return [chosen[key] for key in sorted(chosen)]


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


def _allow() -> Set[Tuple[str, str, str, str]]:
    """(disease id, NCT, condition, synonym) rows the hand read marked right."""
    global _ALLOW
    if _ALLOW is None:
        data = json.loads(ALLOW_FILE.read_text(encoding="utf-8"))
        keys = set()
        for row in data.get("links") or []:
            disease_id = row.get("disease_id")
            nct = str(row.get("nct_id") or "").upper()
            condition = row.get("condition")
            synonym = row.get("synonym")
            if not all(isinstance(part, str) and part for part in (disease_id, nct, condition, synonym)):
                continue
            keys.add((disease_id, nct, condition, synonym))
        _ALLOW = keys
    return _ALLOW


def forget() -> None:
    """Drop the cached files. Tests that point a file elsewhere call this."""
    global _LINKS, _HIDDEN, _ALLOW
    _LINKS = None
    _HIDDEN = None
    _ALLOW = None


def _ordered(items: List[dict]) -> List[dict]:
    """The recruiting list's order: recruiting first, then by invitation;
    newest start year first; unknown years last; a tie goes to the higher NCT."""
    items.sort(key=lambda item: item.get("nct_id") or "", reverse=True)
    items.sort(key=lambda item: (item.get("start_year") is None, -(item.get("start_year") or 0)))
    items.sort(key=lambda item: 0 if item.get("status") == trials.RECRUITING else 1)
    return items


def direct_items(disease_id: str) -> List[dict]:
    """Synonym trials with 5 conditions or fewer, in the recruiting list's shape.
    Empty when the switch is off. A trial is included only when its disease,
    NCT, condition and synonym match the allow list. A trial filed under more
    than 5 conditions is not included, and neither is a trial hidden from this
    disease's recruiting panel."""
    if not enabled():
        return []
    hidden = _hidden().get(disease_id, frozenset())
    allowed = _allow()
    items = []
    for link in _links().get(disease_id, []):
        nct = str(link.get("nct_id") or "").upper()
        if not nct or nct in hidden:
            continue
        if int(link.get("condition_count") or 0) > CONDITION_LINE:
            continue
        if link.get("status") not in trials.SHOWN_STATUSES:
            continue
        condition = link.get("condition") if isinstance(link.get("condition"), str) else ""
        synonym = link.get("synonym") if isinstance(link.get("synonym"), str) else ""
        if (disease_id, nct, condition, synonym) not in allowed:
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
