"""Ticket HP-7. The everyday-words list for the one search.

moonlight/everyday_words.json is written by hand and read by a person before
it ships. Each row holds exactly four things: the words as a person types
them, the kind of page (disease, medicine or protein), the one page id, and
a source note. No code adds to it.

The one search treats a row as an exact match (rule 1, one_search.py): when
what was typed, folded, is a row's words, that page goes first under "Exact
match", whatever its kind. A row whose page is not in Moonlight's files is
ignored by the search, so a row can never link nowhere.

Protein rows are used only when PROTEIN_PAGES_ENABLED is on (protein pages
are not live otherwise).
"""

import json
import os
import pathlib
import re
from dataclasses import dataclass
from typing import List, Optional

from moonlight.disease_index import fold

FILE = pathlib.Path(__file__).resolve().parent / "everyday_words.json"
KEYS = {"typed", "kind", "page_id", "source"}
KINDS = ("disease", "medicine", "protein")
PROTEIN_SETTING = "PROTEIN_PAGES_ENABLED"  # as protein_shape.SETTING
_PAGE_ID = re.compile(r"[A-Za-z]+[_:]?[0-9]+")  # MONDO_0002635, EFO_0803536, CHEMBL112, ENSG00000141736


@dataclass(frozen=True)
class Row:
    typed: str
    kind: str
    page_id: str
    source: str


def _read() -> object:
    """The one place the file is read. Tests replace this."""
    return json.loads(FILE.read_text(encoding="utf-8"))


def proteins_on() -> bool:
    return os.environ.get(PROTEIN_SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def rows(proteins_on: Optional[bool] = None) -> List[Row]:
    """The list in the file's order. A row not written the way the header says
    raises ValueError and the list is never half read. So does the same words
    written twice (compared the way the search compares them)."""
    if proteins_on is None:
        proteins_on = globals()["proteins_on"]()
    found = _read()
    if not isinstance(found, list):
        raise ValueError("everyday_words.json must hold a list.")
    kept: List[Row] = []
    seen = set()
    for item in found:
        if not isinstance(item, dict) or set(item) != KEYS:
            raise ValueError(f"A row must hold exactly {sorted(KEYS)}: {item!r}")
        typed, kind, page_id, source = (item[key] for key in ("typed", "kind", "page_id", "source"))
        if not all(isinstance(value, str) for value in (typed, kind, page_id, source)):
            raise ValueError(f"A row's four things must be text: {item!r}")
        if not typed or typed != typed.strip() or not fold(typed):
            raise ValueError(f"The typed words must be there, with no space at the ends: {item!r}")
        if kind not in KINDS:
            raise ValueError(f"The kind must be one of {KINDS}: {item!r}")
        if not _PAGE_ID.fullmatch(page_id):
            raise ValueError(f"Not a page id: {item!r}")
        if not source.strip():
            raise ValueError(f"A row needs a source note: {item!r}")
        if fold(typed) in seen:
            raise ValueError(f"These words are written twice: {item!r}")
        seen.add(fold(typed))
        if kind != "protein" or proteins_on:
            kept.append(Row(typed, kind, page_id, source))
    return kept
