"""Ticket MEDS1. Other spellings of a medicine, from the WHO list and the US/UK pairs.

moonlight/list_spellings.json names the source. Search finds each other name
as a hidden name of that medicine's page (found, not printed as a new line).
The ids are the pages PR 332 already opened under the other spelling.
"""

import json
import pathlib
from typing import List, Tuple

FILE = pathlib.Path(__file__).resolve().parent / "list_spellings.json"
KEYS = {"other_name", "medicine_id", "source"}
OPTIONAL = {"page_slug"}


def _read() -> object:
    """The one place the file is read. Tests replace this."""
    return json.loads(FILE.read_text(encoding="utf-8"))


def pairs() -> List[Tuple[str, str, str]]:
    """(other name, medicine id, page slug) in the file's order.

    A row not written the way the header says raises ValueError. So does the
    same other name written twice.
    """
    found = _read()
    if not isinstance(found, dict) or not isinstance(found.get("rows"), list) or not str(found.get("source") or "").strip():
        raise ValueError("list_spellings.json must name its source and hold a list of rows.")
    kept: List[Tuple[str, str, str]] = []
    seen = set()
    for item in found["rows"]:
        if not isinstance(item, dict) or not KEYS <= set(item) <= KEYS | OPTIONAL:
            raise ValueError(f"A spelling row must hold {sorted(KEYS)}: {item!r}")
        other, medicine_id, source = item["other_name"], item["medicine_id"], item["source"]
        slug = item.get("page_slug", "")
        if not all(isinstance(value, str) and value.strip() for value in (other, medicine_id, source, slug)):
            raise ValueError(f"A spelling row's texts must be filled in: {item!r}")
        if other != other.strip() or "\n" in other:
            raise ValueError(f"The other name must be one line with no space at the ends: {item!r}")
        key = other.casefold()
        if key in seen:
            raise ValueError(f"This other name is written twice: {item!r}")
        seen.add(key)
        kept.append((other, medicine_id, slug))
    return kept
