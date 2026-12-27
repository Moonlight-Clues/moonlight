"""Ticket INT8 (MAIN 18, 27 Dec 2026). Orphanet's facts about a rare disease, on its disease page.

How common it is, when it usually starts and how it is inherited, each in Orphanet's own terms and each drawn only when
Orphanet has that fact. The words are signed by Shreshth, 27 Dec 2026 (words.json), who gave the written yes the V2.0
freeze needs the same day.

The data is moonlight/orphanet_facts.json, made by scripts/build_orphanet_facts.py from three Orphadata Science files
(CC BY 4.0) and committed. No outside call.

Which page: a disease page whose id is exactly Orphanet_<OrphaCode>, or exactly the MONDO id Orphanet's own
cross-reference marks as exact. Never a broader or a narrower disease, never a name.

How common: the point prevalence class as Orphanet writes it, from any point prevalence record, expert validated or not
(MAIN 18, INT8b), for "Worldwide" if there is one, otherwise "Europe", otherwise no line. "Unknown" and "Not yet
documented" are not a figure. Should one place ever have several classes (none does in the 14 Dec 2026 files), the
expert validated record wins, then the rarest class, whatever the file's order.
Usually starts: Orphanet's terms, youngest first; a term not in that order goes last, as the file has it.
Inheritance: Orphanet's terms in the file's order. Neither draws a term that says there is no answer.

OFF unless ORPHANET_FACTS_ENABLED is 1, true, on or yes. Off, every page is byte for byte what it was.
"""

import functools
import html
import json
import os
import pathlib
from typing import List, Optional, Tuple

SETTING = "ORPHANET_FACTS_ENABLED"
DATA_FILE = pathlib.Path(__file__).with_name("orphanet_facts.json")
NOT_A_FIGURE = frozenset({"Unknown", "Not yet documented"})
NOT_AN_AGE = frozenset({"No data available", "Not yet documented"})
NOT_A_WAY = frozenset({"Not applicable", "Unknown", "No data available", "Not yet documented"})

# signed Shreshth 2026-12-27.
TITLE = "About this disease (Orphanet)"
COMMON = "How common: {value} ({place})."
STARTS = "Usually starts: {ages}."
INHERITED = "How it is inherited: {ways}."
CREDIT = "Orphanet, {version}. CC BY 4.0. These figures are for research and do not replace a doctor's advice."


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


@functools.lru_cache(maxsize=1)
def _document() -> dict:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=1)
def _by_id() -> dict:
    return {i: row for row in _document()["rows"] for i in row["ids"]}


def row_for(disease_id: str) -> Optional[dict]:
    return _by_id().get(disease_id) if enabled() else None


def data_day() -> str:
    """The date of Orphanet's files, "14 Dec 2026"."""
    from moonlight.disease_page import short_day  # imported late: disease_page imports this module
    return short_day(_document()["data_date"])


def _rarity(value: str) -> int:
    """A prevalence class's place, rarest first; a class not listed here goes after them."""
    order = ("<1 / 1 000 000", "1-9 / 1 000 000", "1-9 / 100 000", "1-5 / 10 000", "6-9 / 10 000", ">1 / 1000")
    return order.index(value) if value in order else len(order)


def _youth(age: str) -> int:
    """An age of onset's place, youngest first; a term not listed here goes last (sorted keeps those in file order)."""
    order = ("Antenatal", "Neonatal", "Infancy", "Childhood", "Adolescent", "Adult", "Elderly", "All ages")
    return order.index(age) if age in order else len(order)


def lines_of(row: dict) -> List[Tuple[str, str]]:
    """The lines a row draws, in their fixed order, as (which, words)."""
    out = []
    for place in ("Worldwide", "Europe"):
        said = [(not validated, _rarity(value), value) for where, value, validated in row["prevalence"]
                if where == place and value not in NOT_A_FIGURE]
        if said:
            out.append(("common", COMMON.format(value=min(said)[2], place=place)))
            break
    ages = sorted((a for a in row["ages"] if a not in NOT_AN_AGE), key=_youth)
    if ages:
        out.append(("starts", STARTS.format(ages=", ".join(ages))))
    ways = [w for w in row["inheritance"] if w not in NOT_A_WAY]
    if ways:
        out.append(("inherited", INHERITED.format(ways=", ".join(ways))))
    return out


def disease_section(disease_id: str) -> str:
    """The disease page's group, a heading and one plain paragraph a fact; "" with the switch off, no row or no line. The credit opens the disease's own
    Orphanet page."""
    row = row_for(disease_id)
    lines = lines_of(row) if row else []
    if not lines:
        return ""
    said = "".join(f"<p>{html.escape(words)}</p>" for _which, words in lines)
    credit = (f'<a href="{html.escape(row["page"], quote=True)}" rel="noopener">'
              f'{html.escape(CREDIT.format(version=data_day()))}</a>')
    return (f'<section class="section" id="orphanet-facts" aria-labelledby="orphanet-facts-title">'
            f'<h2 id="orphanet-facts-title">{html.escape(TITLE)}</h2>{said}'
            f'<p class="fine muted">{credit}</p></section>')
