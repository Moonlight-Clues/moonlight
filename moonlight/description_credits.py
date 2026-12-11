"""Ticket DEF1. Credit the author of a disease description.

Off unless DESCRIPTION_CREDITS_ENABLED is set. With it off, this module is
not read for a page or an MCP answer, and both stay as they were.

The map is moonlight/description_credits.json, made by
scripts/build_description_credits.py from Open Targets 26.12 and MONDO
2026-10-06. A disease is in it when the text on the page equals that
disease's credited MONDO definition, character for character. The author is
orphanet, ncit, or other.

The Orphanet line, the NCIt line, and Orphanet's statement for an AI tool
are new public sentences. UNSIGNED: Kashish signs them before the switch
goes on.
"""

import json
import os
import pathlib
from typing import Optional

SETTING = "DESCRIPTION_CREDITS_ENABLED"
FILE = pathlib.Path(__file__).with_name("description_credits.json")
AUTHORS = ("orphanet", "ncit", "other")

# UNSIGNED
ORPHANET_LINE = ("Description by Orphanet, a rare-disease database. "
                 "© INSERM 1999. CC BY 4.0. http://www.orpha.net.")
# UNSIGNED
NCIT_LINE = "Description by the NCI Thesaurus. CC BY 4.0. National Cancer Institute."
# UNSIGNED. Orphanet asks an AI tool that uses its data to carry a statement.
ORPHANET_AI = ("This tool uses Orphanet data for this disease description. "
               "An answer based on that data may differ from Orphanet's own text. "
               "Orphanet is not responsible for the quality of this output.")

_AUTHORS: Optional[dict] = None


def enabled() -> bool:
    """The switch. Unset, empty, or anything but 1/true/on/yes: off."""
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def _map() -> dict:
    global _AUTHORS
    if _AUTHORS is None:
        data = json.loads(FILE.read_text(encoding="utf-8"))
        authors = data.get("authors")
        if not isinstance(authors, dict):
            raise ValueError("description_credits.json needs an authors object")
        for disease_id, author in authors.items():
            if author not in AUTHORS:
                raise ValueError(f"{disease_id} has an unknown author {author!r}")
        _AUTHORS = authors
    return _AUTHORS


def author(disease_id: str) -> Optional[str]:
    """orphanet, ncit, other, or None. None while the switch is off."""
    if not enabled() or not disease_id:
        return None
    found = _map().get(disease_id)
    return found if found in AUTHORS else None


def line_for(disease_id: str) -> Optional[str]:
    """The credit line for this disease, or None when there is nothing to add."""
    found = author(disease_id)
    if found == "orphanet":
        return ORPHANET_LINE
    if found == "ncit":
        return NCIT_LINE
    return None


def attach(answer: dict) -> dict:
    """An MCP disease answer. With the switch off, the same dict.

    When the switch is on and the disease's description is from Orphanet,
    the answer gains orphanet_statement. Any other answer is returned as it
    arrived.
    """
    if not enabled() or not isinstance(answer, dict) or answer.get("kind") != "disease":
        return answer
    if author(answer.get("id") or "") != "orphanet":
        return answer
    return {**answer, "orphanet_statement": ORPHANET_AI}
