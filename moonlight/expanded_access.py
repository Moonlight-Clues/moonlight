"""Ticket EA1. Expanded access records: what is shown, what waits, what is left out. Data only, no HTML.

Behind EXPANDED_ACCESS_ENABLED (enabled() below), which stays off. Off, nothing in this module is read
by any page, and every page and answer is byte for byte what it was.

Three files, read here and nowhere else:

moonlight/expanded_access.json            every expanded access record in the ClinicalTrials.gov
                                          register, pinned: written by scripts/build_trials.py
                                          --expanded-access-out (NCT number, treatment names, conditions,
                                          who it covers, status, last confirmed month, linked trials; no
                                          title, sponsor, contact, person or location name). Its read_date
                                          is the pin date.
moonlight/expanded_access_decisions.csv   the decisions file (Sidha, Kashish and Shreshth, v7, 16 Dec
                                          2026). It decides everything:
    Final decision  "Include"            shown
                    "Include with flag"  shown, with no page: on the list page only
                    "Look closer"        waiting: shown nowhere and counted nowhere
                    "Reject"             left out: shown nowhere and counted nowhere, and listed on
                                         /corrections with its reason (corrections_rows below)
    Pages to show   replaces automatic matching: "Disease: <name>; Medicine: <name>", or "None (...)"
    Treatment shown where filled, replaces the register's intervention list
    Label           the rollover line under "who it covers"; a label that starts "CHECK:" shows nothing
    A record the file does not name is waiting.
moonlight/expanded_access_pages.json      each "Pages to show" name with its Open Targets 26.12 id,
                                          pinned by python -m moonlight.expanded_access_pins. A name the
                                          tool cannot match to exactly one id is listed under "unmatched"
                                          and gets no page (v7: Disease: Monkeypox); a decided page name in
                                          neither list stops the app: nothing is guessed.

A shown record is one the file includes whose status is AVAILABLE or TEMPORARILY_NOT_AVAILABLE and
whose last confirmed month is at most 24 months before the pin date's month. One confirmed more than 12
months before carries the amber note (17 of the 161 on 16 Dec 2026, with decisions file v7).

Names (treatments and conditions, the register's and the file's): the first letter made a capital, a
trailing full stop dropped, and quote marks dropped.
"""

import csv
import dataclasses
import datetime
import io
import json
import os
import pathlib
import re
from functools import lru_cache
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

HERE = pathlib.Path(__file__).resolve().parent
RECORDS_FILE = HERE / "expanded_access.json"
DECISIONS_FILE = HERE / "expanded_access_decisions.csv"
PAGES_FILE = HERE / "expanded_access_pages.json"
SETTING = "EXPANDED_ACCESS_ENABLED"

INCLUDE, FLAG, LOOK_CLOSER, REJECT = "Include", "Include with flag", "Look closer", "Reject"
DECISIONS = (INCLUDE, FLAG, LOOK_CLOSER, REJECT)
SHOWN_DECISIONS = (INCLUDE, FLAG)
DISEASE, MEDICINE = "Disease", "Medicine"
NO_PAGES = "None"                       # "None (list page, Other)"
CHECK = "CHECK:"                        # a label held for a person: shows nothing
AVAILABLE, TEMPORARILY = "AVAILABLE", "TEMPORARILY_NOT_AVAILABLE"
SHOWN_STATUSES = (AVAILABLE, TEMPORARILY)
MAX_MONTHS = 24
AMBER_AFTER_MONTHS = 12
ACCESS_TYPES = ("individual", "intermediate", "treatment")

# The decisions file's own column names, checked when it is read.
COLUMNS = ("#", "Record", "Title", "Final decision", "Reason", "Treatment shown", "Label", "Pages to show",
           "Last confirmed", "Changed by MAIN 14", "Team note")
RECORD_KEYS = ("nct_id", "treatments", "conditions", "access_types", "status", "last_confirmed", "linked_trials")

_NCT = re.compile(r"NCT\d{8}")
_MONTH = re.compile(r"(\d{4})-(\d{2})")
_QUOTES = "\"'“”‘’«»„"


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


class DecisionsError(ValueError):
    """The decisions file, the records file or the pins cannot be read as they must be."""


# ---------------------------------------------------------------- names

def clean_name(text: str) -> str:
    """Capitalise the first letter; drop a trailing full stop and quote marks."""
    out = "".join(ch for ch in str(text or "") if ch not in _QUOTES).strip()
    while out.endswith("."):
        out = out[:-1].rstrip()
    return out[:1].upper() + out[1:]


def _clean_all(names: Iterable[str]) -> Tuple[str, ...]:
    kept: List[str] = []
    for name in names:
        shown = clean_name(name)
        if shown and shown.casefold() not in {k.casefold() for k in kept}:
            kept.append(shown)
    return tuple(kept)


# ---------------------------------------------------------------- months

def month_index(month: str) -> int:
    found = _MONTH.match(month or "")
    if not found or not 1 <= int(found.group(2)) <= 12:
        raise ValueError(f"not a month like 2026-11: {month!r}")
    return int(found.group(1)) * 12 + int(found.group(2)) - 1


def months_before(pin_date: str, month: str) -> int:
    """How many whole calendar months `month` is before the pin date's month: 2025-09 before 2026-12-15 is 15."""
    return month_index(pin_date[:7]) - month_index(month)


# ---------------------------------------------------------------- the decisions file

@dataclasses.dataclass(frozen=True)
class Decision:
    nct: str
    decision: str
    reason: str
    treatment_shown: str                   # "" when the register's list is shown
    label: str                             # the rollover line, or "" (a CHECK: label is kept here as "")
    pages: Tuple[Tuple[str, str], ...]     # (Disease|Medicine, Open Targets name), in the file's order


def parse_pages(text: str) -> Tuple[Tuple[str, str], ...]:
    text = (text or "").strip()
    if not text or text.startswith(NO_PAGES):
        return ()
    pages = []
    for part in text.split(";"):
        kind, sep, name = part.partition(":")
        kind, name = kind.strip(), name.strip()
        if not sep or kind not in (DISEASE, MEDICINE) or not name:
            raise DecisionsError(f"Pages to show: cannot read {part.strip()!r}")
        pages.append((kind, name))
    return tuple(pages)


def parse_decisions(text: str) -> Dict[str, Decision]:
    reader = csv.DictReader(io.StringIO(text))
    if tuple(reader.fieldnames or ()) != COLUMNS:
        raise DecisionsError(f"the decisions file's columns are {reader.fieldnames}, not {list(COLUMNS)}")
    found: Dict[str, Decision] = {}
    for row in reader:
        if not any((value or "").strip() for value in row.values()):
            continue
        nct = (row["Record"] or "").strip()
        if not _NCT.fullmatch(nct):
            raise DecisionsError(f"not an NCT number: {nct!r}")
        if nct in found:
            raise DecisionsError(f"{nct} is in the decisions file twice")
        decision = (row["Final decision"] or "").strip()
        if decision not in DECISIONS:
            raise DecisionsError(f"{nct}: unknown decision {decision!r}")
        label = (row["Label"] or "").strip()
        found[nct] = Decision(nct, decision, (row["Reason"] or "").strip(), (row["Treatment shown"] or "").strip(),
                              "" if label.startswith(CHECK) else label, parse_pages(row["Pages to show"]))
    return found


def read_decisions(path: pathlib.Path = DECISIONS_FILE) -> Dict[str, Decision]:
    return parse_decisions(path.read_text(encoding="utf-8-sig"))


# ---------------------------------------------------------------- the pinned files

def read_records(path: pathlib.Path = RECORDS_FILE) -> Tuple[str, Dict[str, dict]]:
    """(the pin date, NCT number -> record). A record with a key outside RECORD_KEYS stops here."""
    data = json.loads(path.read_text(encoding="utf-8"))
    pin_date = data["read_date"]
    datetime.date.fromisoformat(pin_date)
    records: Dict[str, dict] = {}
    for record in data["records"]:
        if tuple(record) != RECORD_KEYS:
            raise DecisionsError(f"a record holds {sorted(record)}, not {list(RECORD_KEYS)}")
        records[record["nct_id"]] = record
    return pin_date, records


def read_pins(path: pathlib.Path = PAGES_FILE) -> Dict[str, str]:
    return dict(json.loads(path.read_text(encoding="utf-8"))["pages"])


def read_unmatched(path: pathlib.Path = PAGES_FILE) -> Dict[str, str]:
    """Names the pins tool could not match to exactly one id, with why: they get no page."""
    return dict(json.loads(path.read_text(encoding="utf-8")).get("unmatched", {}))


# ---------------------------------------------------------------- what is shown

@dataclasses.dataclass(frozen=True)
class Entry:
    """One shown record, ready for a page."""
    nct: str
    treatments: Tuple[str, ...]
    conditions: Tuple[str, ...]
    access_types: Tuple[str, ...]
    status: str
    confirmed: str                       # "2026-11"
    months: int                          # months before the pin date
    label: str                           # the rollover line, or ""
    disease_ids: Tuple[str, ...]         # the decided disease pages, in the file's order
    disease_names: Tuple[str, ...]       # their Open Targets names, the same order
    medicine_ids: Tuple[str, ...]
    linked_trials: Tuple[str, ...]
    flagged: bool                        # "Include with flag": no page, the list page only

    @property
    def amber(self) -> bool:
        return self.months > AMBER_AFTER_MONTHS

    @property
    def available(self) -> bool:
        return self.status == AVAILABLE


@dataclasses.dataclass(frozen=True)
class LeftOut:
    """One Reject, for /corrections."""
    nct: str
    reason: str
    treatments: Tuple[str, ...]
    conditions: Tuple[str, ...]


@dataclasses.dataclass(frozen=True)
class Data:
    pin_date: str
    entries: Tuple[Entry, ...]           # shown, newest confirmed first, then treatment A to Z, then NCT
    waiting: Tuple[str, ...]             # Look closer, and current records the file does not name
    left_out: Tuple[LeftOut, ...]        # Reject, in NCT order

    def shown_ids(self) -> frozenset:
        return frozenset(entry.nct for entry in self.entries)


def _is_current(record: Mapping, pin_date: str) -> bool:
    if record.get("status") not in SHOWN_STATUSES or not record.get("last_confirmed"):
        return False
    return 0 <= months_before(pin_date, record["last_confirmed"]) <= MAX_MONTHS


def build(decisions: Mapping[str, Decision], records: Mapping[str, dict], pins: Mapping[str, str],
          pin_date: str, unmatched: Iterable[str] = ()) -> Data:
    """unmatched: page names the pins tool recorded as not exactly one id; they get no page. Any other name with no
    pin stops the app."""
    unmatched = frozenset(unmatched) - set(pins)
    missing = sorted({f"{kind}: {name}" for d in decisions.values() for kind, name in d.pages}
                     - set(pins) - unmatched)
    if missing:
        raise DecisionsError("Pages to show names with no pinned id (run python -m moonlight.expanded_access_pins):\n"
                             + "\n".join(missing))
    entries: List[Entry] = []
    for nct, decision in decisions.items():
        record = records.get(nct)
        if decision.decision not in SHOWN_DECISIONS or record is None or not _is_current(record, pin_date):
            continue
        flagged = decision.decision == FLAG
        pages = () if flagged else tuple(p for p in decision.pages if f"{p[0]}: {p[1]}" not in unmatched)
        treatments = ((clean_name(decision.treatment_shown),) if decision.treatment_shown
                      else _clean_all(record["treatments"]))
        diseases = [(pins[f"{kind}: {name}"], name) for kind, name in pages if kind == DISEASE]
        entries.append(Entry(
            nct=nct, treatments=treatments, conditions=_clean_all(record["conditions"]),
            access_types=tuple(t for t in ACCESS_TYPES if t in record["access_types"]),
            status=record["status"], confirmed=record["last_confirmed"],
            months=months_before(pin_date, record["last_confirmed"]), label=decision.label,
            disease_ids=tuple(i for i, _ in diseases), disease_names=tuple(n for _, n in diseases),
            medicine_ids=tuple(pins[f"{kind}: {name}"] for kind, name in pages if kind == MEDICINE),
            linked_trials=tuple(record["linked_trials"]), flagged=flagged))
    entries.sort(key=lambda e: e.nct)
    entries.sort(key=lambda e: tuple(t.casefold() for t in e.treatments))
    entries.sort(key=lambda e: e.months)  # stable: newest confirmed first
    waiting = sorted({nct for nct, d in decisions.items() if d.decision == LOOK_CLOSER}
                     | {nct for nct, record in records.items()
                        if nct not in decisions and _is_current(record, pin_date)})
    left_out = []
    for nct in sorted(n for n, d in decisions.items() if d.decision == REJECT):
        record = records.get(nct) or {"treatments": [], "conditions": []}
        left_out.append(LeftOut(nct, decisions[nct].reason, _clean_all(record["treatments"]),
                                _clean_all(record["conditions"])))
    return Data(pin_date, tuple(entries), tuple(waiting), tuple(left_out))


@lru_cache(maxsize=1)
def current() -> Data:
    """The data from the three files, read once. A file that cannot be read as it must be raises."""
    pin_date, records = read_records()
    return build(read_decisions(), records, read_pins(), pin_date, read_unmatched())


def state_of(nct: str, data: Optional[Data] = None) -> str:
    """"shown", "waiting", "left out" or "not shown" (not current, or not in the register)."""
    data = data or current()
    if nct in data.shown_ids():
        return "shown"
    if nct in data.waiting:
        return "waiting"
    if nct in {row.nct for row in data.left_out}:
        return "left out"
    return "not shown"
