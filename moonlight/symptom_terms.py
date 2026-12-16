"""Ticket PF3 (Harper's decisions, 16 Dec 2026): symptom terms out of protein and medicine lists.

A disease whose id starts with HP_ (a Human Phenotype Ontology term: a symptom or sign, such as
"Abnormal heart morphology") is left out of three lists:

    (a) the protein page's "Diseases linked to it" (the main list and the Wide groups box)
    (b) the protein page's New clues
    (c) the medicine page's New clues

It stays when its own Moonlight page is listed (pages.sqlite level 'listed'), or when it is on the
keep list, moonlight/symptom_terms_keep.json, in a row signed in signed_by and signed_on. A row
missing either keeps nothing.

This module is the one rule. Two readers call shown(): medicine_page.Medicines, as it reads a
medicine's clue rows, and protein_page.diseases_named, which every protein list goes through. So the
pages, their .json and the MCP answers are drawn from the same rows, and every count follows.
The HP_ disease pages themselves, search and the disease pages do not read it. No switch, no words.
"""

import functools
import json
import pathlib
from typing import FrozenSet, Optional

HERE = pathlib.Path(__file__).resolve().parent
KEEP_FILE = HERE / "symptom_terms_keep.json"
PREFIX = "HP_"
LISTED = "listed"  # pages.sqlite's level of a listed page (disease_page.LISTED)
KEYS = {"id", "name", "signed_by", "signed_on"}


class KeepListError(ValueError):
    pass


def read_keep(path: Optional[pathlib.Path] = None) -> list:
    """The keep list's rows, as written. A row must have exactly the four keys and an HP_ id."""
    rows = json.loads(pathlib.Path(path or KEEP_FILE).read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise KeepListError("symptom_terms_keep.json is not a list")
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != KEYS:
            raise KeepListError(f"symptom_terms_keep.json: a row needs exactly {sorted(KEYS)}: {row!r}")
        if not str(row["id"]).startswith(PREFIX):
            raise KeepListError(f"symptom_terms_keep.json: {row['id']!r} is not an {PREFIX} id")
        if row["id"] in seen:
            raise KeepListError(f"symptom_terms_keep.json: {row['id']} is there twice")
        seen.add(row["id"])
    return rows


def signed(row: dict) -> bool:
    return bool(str(row.get("signed_by") or "").strip()) and bool(str(row.get("signed_on") or "").strip())


@functools.lru_cache(maxsize=1)
def kept() -> FrozenSet[str]:
    """The ids the keep list keeps: its signed rows only."""
    return frozenset(row["id"] for row in read_keep() if signed(row))


def forget() -> None:
    """Read the keep list again on the next call (tests)."""
    kept.cache_clear()


def shown(disease_id: str, level: Optional[str]) -> bool:
    """False only for an HP_ term whose own page is not listed and that the keep list does not keep."""
    if not str(disease_id or "").startswith(PREFIX):
        return True
    return level == LISTED or disease_id in kept()
