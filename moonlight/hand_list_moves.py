"""Ticket OT2 (MAIN 9, 6 Dec 2026): hand lists follow their disease. A safety ruling.

The hand-list files are never edited for a release move. When they are read, an entry keyed by
a disease id the release retired applies to that id's successor, from moonlight/moved_addresses.json
(made by scripts/build_addresses.py --moves). An entry whose id is now a measurement, or was
retired with no successor, applies nowhere. This covers confirmed.json, corrections.json,
trials_hidden.json and trial_link_drops.json; each reader calls disease_for_hand_lists.

report() lists every such entry (list, entry, old disease, successor, applied or not), for Kashish
to re-key the files for the record.
"""

import functools
import json
import pathlib
from typing import Dict, List, Optional

HERE = pathlib.Path(__file__).resolve().parent
MOVED_FILE = HERE / "moved_addresses.json"
LISTS = ("confirmed.json", "corrections.json", "trials_hidden.json", "trial_link_drops.json")
_MEASUREMENT = "a measurement"


@functools.lru_cache(maxsize=1)
def _retired() -> Dict[str, dict]:
    """old id -> its moved_addresses.json entry. A missing file moves nothing."""
    try:
        return dict(json.loads(MOVED_FILE.read_text(encoding="utf-8"))["retired"])
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def disease_for_hand_lists(disease_id: str) -> Optional[str]:
    """The disease a hand-list entry keyed by disease_id applies to now: the id itself, unless the
    release retired it. Merged into a successor: the successor. A measurement now, or retired with
    no successor: None (the entry applies nowhere)."""
    entry = _retired().get(disease_id)
    if entry is None:
        return disease_id
    if str(entry.get("why", "")).startswith(_MEASUREMENT) or not entry.get("to"):
        return None
    return entry["to"]


def report(root: pathlib.Path = HERE) -> List[dict]:
    """Every entry of the four lists keyed by a moved id, in list and file order:
    {"list", "entry", "medicine_or_trial", "old_disease", "successor", "applied"}."""
    rows = []
    for name in LISTS:
        entries = json.loads((root / name).read_text(encoding="utf-8"))
        for entry in entries:
            old = entry.get("disease_id")
            if old not in _retired():
                continue
            now = disease_for_hand_lists(old)
            rows.append({"list": name, "entry": entry.get("id") or f"{old} {entry.get('nct_id', '')}".strip(),
                         "medicine_or_trial": entry.get("medicine_id") or entry.get("nct_id") or "",
                         "old_disease": old, "successor": now, "applied": now is not None})
    return rows
