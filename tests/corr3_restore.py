"""Ticket CORR3. Put the old "Hand corrections on this page" number back into a drawn disease page, so older
"taking X out gives the old hash" proofs still hold.

CORR3 made each page's hand-corrections count include two more hand lists, source_overrides.json and card_notes.json
(before, it counted corrections.json alone). A page drawn now shows the bigger number; every older pin was recorded
with the old one. restore(page) is the undo: the number is replaced by what corrections.json alone gives for that
page's disease (the same rule as before: an entry on a retired id counts on its successor too, ticket OT2). The
disease is found from the page's own canonical address. Nothing else on a page is touched. It is the newest
change's undo, so it is applied first, before CORR2a's, UI3's, FIRST1's, LBL1's and the older ones.
"""

import json
import pathlib
import re

from moonlight import hand_list_moves
from corr5_restore import without_corr5  # ticket CORR5: its rows came after every pin
from corr8_restore import without_corr8  # ticket CORR8a

MOONLIGHT = pathlib.Path(__file__).resolve().parent.parent / "moonlight"
COUNT = re.compile(r"(Hand corrections on this page: )(\d+)(\.)")
CANONICAL = re.compile(r'<link rel="canonical" href="[^"]*/disease/([^"/?#]+)"')


def _disease_of(slug: str):
    slugs = json.loads((MOONLIGHT / "addresses.json").read_text(encoding="utf-8"))["slugs"]
    found = [i for i, s in slugs.items() if s == slug]
    return found[0] if len(found) == 1 else None


def old_count(disease_id: str) -> int:
    """What the page said before CORR3: corrections.json's entries for this disease, moves included."""
    rows = without_corr8(without_corr5(json.loads((MOONLIGHT / "corrections.json").read_text(encoding="utf-8"))))
    return sum(1 for row in rows if disease_id in hand_list_moves.applies_to(row["disease_id"]))


def restore(page: str) -> str:
    """The page with its hand-corrections number as before CORR3. A page without the line is returned as it is."""
    line, canonical = COUNT.search(page), CANONICAL.search(page)
    if not line:
        return page
    assert canonical, "a page with the count has no canonical disease address"
    disease_id = _disease_of(canonical.group(1))
    assert disease_id, f"no id for the address {canonical.group(1)}"
    return COUNT.sub(lambda m: f"{m.group(1)}{old_count(disease_id)}{m.group(3)}", page, count=1)
