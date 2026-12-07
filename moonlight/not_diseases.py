"""Ticket LIST1. Entries Open Targets files as diseases that are not diseases.

moonlight/not_diseases.json is written by hand. Each entry was judged one by
one (MAIN 9, 6 Dec: never by a keyword in the name), and each row holds:

    id       the Open Targets id, as the page has it ("GO_0007613")
    kind     "process"  a biological process (a GO id): Memory, Wound healing
             "trait"    a measurement or trait (an EFO id under Open Targets'
                        measurement or phenotype areas): Short-term memory
             "label"    a broad label, not one disease: Complication
    name     the name the page shows, for the person reading the list
    why      one line: why it is not a disease
    source   who decided, and where

What it changes (Shreshth chose option A, 6 Dec):
- The page stays at its address, but is unlisted: noindex, and out of every
  sitemap and the Diseases A to Z (all three already follow pages.sqlite's
  level, which scripts/build_pages.py sets from this list).
- In search its row says its kind, "Process", "Trait" or "Label", in place of
  "Disease", and a real disease found by the same words ranks above it.

One guard (MAIN 9): an entry whose page has a main Approved card is never
unlisted by this list. It stays listed and keeps "Disease"; Shreshth decides
those by hand (docs/LIST1_not_diseases.md).

The three tags are new words on the site: UNSIGNED until Kashish signs them.

Ticket LIST2 (7 Dec): every GO id is a process. A GO id is a biological
process by definition, so this is the one rule by id: a GO_ page that is not
on the hand list is treated exactly as a "process" row of it (unlisted, tagged
"Process", LIST1's line). The guard above holds for it too. Traits and broad
labels are still judged one by one; a hand-list GO row keeps its own words.
"""

import json
import pathlib
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, Optional

FILE = pathlib.Path(__file__).resolve().parent / "not_diseases.json"
KEYS = {"id", "kind", "name", "why", "source"}
# The tag a search row shows, per kind. UNSIGNED words (LIST1): Kashish signs them.
TAGS = {"process": "Process", "trait": "Trait", "label": "Label"}
_ID = re.compile(r"[A-Za-z]+_[0-9A-Za-z]+")


@dataclass(frozen=True)
class Entry:
    id: str
    kind: str
    name: str
    why: str
    source: str

    @property
    def tag(self) -> str:
        return TAGS[self.kind]


class ListError(ValueError):
    """The hand list is badly made. The build stops."""


def _read() -> object:
    """The one place the file is read. Tests replace this."""
    return json.loads(FILE.read_text(encoding="utf-8"))


def parse(data: object) -> Dict[str, Entry]:
    """id -> Entry. Any badly made row raises ListError."""
    if not isinstance(data, list):
        raise ListError("not_diseases.json must be a list")
    found: Dict[str, Entry] = {}
    for at, row in enumerate(data):
        if not isinstance(row, dict) or set(row) != KEYS:
            raise ListError(f"row {at}: must have exactly the keys {sorted(KEYS)}")
        if not all(isinstance(row[key], str) and row[key].strip() for key in KEYS):
            raise ListError(f"row {at}: every value must be words")
        if not _ID.fullmatch(row["id"]):
            raise ListError(f"row {at}: {row['id']!r} is not an id")
        if row["kind"] not in TAGS:
            raise ListError(f"row {at}: kind {row['kind']!r} is not one of {sorted(TAGS)}")
        if row["kind"] == "process" and not row["id"].startswith("GO_"):
            raise ListError(f"row {at}: a process is a GO id, not {row['id']}")
        if row["id"] in found:
            raise ListError(f"row {at}: {row['id']} is in the list twice")
        found[row["id"]] = Entry(**row)
    return found


@lru_cache(maxsize=1)
def entries() -> Dict[str, Entry]:
    return parse(_read())


# Ticket LIST2: the words an entry made by the GO rule carries (no page shows them).
GO_PREFIX = "GO_"
GO_WHY = "A GO id is a biological process by definition."
GO_SOURCE = "LIST2, 7 Dec 2026: every GO id is a process"


def get(disease_id: str) -> Optional[Entry]:
    """The hand list's row, or, for any other GO id, a "process" entry (LIST2)."""
    entry = entries().get(disease_id)
    if entry is None and disease_id.startswith(GO_PREFIX) and _ID.fullmatch(disease_id):
        entry = Entry(id=disease_id, kind="process", name=disease_id, why=GO_WHY, source=GO_SOURCE)
    return entry


def unlists(disease_id: str, approved_main: int) -> bool:
    """Does this list (or LIST2's GO rule) make the page unlisted? Never when it has a main Approved card."""
    return get(disease_id) is not None and not approved_main


def tag(disease_id: str, listed: bool) -> str:
    """The kind a search row shows in place of "Disease": only for an unlisted entry of the list."""
    entry = get(disease_id)
    return entry.tag if entry is not None and not listed else ""
