"""Ticket 3.47. The hand list of abbreviations for the search (W34).

moonlight/abbreviations.json is written by hand. Each entry holds exactly
three things: the abbreviation (capital letters, no spaces at the ends), the
one Open Targets disease id it stands for, and a source note saying where it
came from. No code adds to it.

When what was typed, trimmed and put in capitals, is exactly an entry, that
disease comes first in the search and W34 goes under it. Open Targets does
not know the abbreviation: the disease's name is Open Targets' own.
"""

import json
import pathlib
import re
from dataclasses import dataclass
from typing import Dict, Optional

FILE = pathlib.Path(__file__).resolve().parent / "abbreviations.json"
KEYS = {"abbreviation", "disease_id", "source"}
_DISEASE_ID = re.compile(r"[A-Za-z]+_\d+")  # like MONDO_0005021 or EFO_0000270

# W34. Kashish's words, ticket 3.47.
SHORT_NAME_LINE = "{abbreviation} is a short name for {name}."


@dataclass(frozen=True)
class Abbreviation:
    abbreviation: str
    disease_id: str
    source: str


def _read() -> object:
    """The one place the file is read. Tests replace this."""
    return json.loads(FILE.read_text(encoding="utf-8"))


def by_hand() -> Dict[str, Abbreviation]:
    """The list, abbreviation -> entry, in the file's order.

    An entry not written the way the header says raises ValueError, and the
    list is never half read. So does an abbreviation written twice.
    """
    rows = _read()
    if not isinstance(rows, list):
        raise ValueError("abbreviations.json must hold a list.")
    found: Dict[str, Abbreviation] = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != KEYS:
            raise ValueError(f"An abbreviation must hold exactly {sorted(KEYS)}: {row!r}")
        short, disease_id, source = row["abbreviation"], row["disease_id"], row["source"]
        if not all(isinstance(value, str) for value in (short, disease_id, source)):
            raise ValueError(f"An abbreviation's three things must be text: {row!r}")
        if not short or short != short.strip().upper() or " " in short:
            raise ValueError(f"An abbreviation must be capitals with no spaces: {row!r}")
        if not _DISEASE_ID.fullmatch(disease_id):
            raise ValueError(f"Not a disease id: {row!r}")
        if not source.strip():
            raise ValueError(f"An abbreviation needs a source note: {row!r}")
        if short in found:
            raise ValueError(f"An abbreviation is written twice: {row!r}")
        found[short] = Abbreviation(short, disease_id, source)
    return found


def entry_for(text: str) -> Optional[Abbreviation]:
    """The entry whose abbreviation is exactly these words, or None."""
    return by_hand().get(text.strip().upper())


def short_name_line(abbreviation: str, name: str) -> str:
    """W34, built from the list's abbreviation and the disease's own name."""
    return SHORT_NAME_LINE.format(abbreviation=abbreviation, name=name)
