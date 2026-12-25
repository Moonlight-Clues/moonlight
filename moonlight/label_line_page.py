"""Ticket SAFE8. The label lines on a disease page: the server's grey line, and the page script's share of them.

web/index.html is frozen (tests/test_frozen_files.py), so it is not touched. A disease page inlines that file's
script; on a page that carries a label line, and on no other, script_with_lines() puts the supporting box
and the grey line into the page's own copy, as disease_page._script_opening_on does for the first tab. Every other page
is byte for byte what it was. A place in web/index.html that is not there exactly once raises ValueError
(tests/test_zz_safe8_rows.py holds it).
"""

import html
import json
from typing import Tuple

from moonlight.engine import SUPPORTING_BOX_LABEL as SUPPORTING_TITLE  # signed Shreshth 2026-12-25


# The link sits in the line as its words do, so a line that wraps keeps the withdrawal line's spacing; the tap area is
# still 44 px or more high (the boxed warning's way). Only on a page that has a label line.
CSS = """
.proof-note[data-slot="label-note"] a.source-link{display:inline-block;position:relative;min-height:0}
.proof-note[data-slot="label-note"] a.source-link::after{content:"";position:absolute;left:-6px;right:-6px;top:-15px;bottom:-15px}
"""


def label_note(card: dict) -> str:
    """The engine's grey line (RETIRED_LINE or SUPPORTING_LINE) with the link to the label that was read, or "" for a
    card with none. The last grey line of a card, on a disease page and on a medicine page."""
    if not card.get("label_note"):
        return ""
    return (f'<p class="proof-note" data-slot="label-note">'
            f'{html.escape(card["label_note"], quote=True)} <a class="source-link" '
            f'href="{html.escape(card["label_note_url"], quote=True)}">Source record</a></p>')


def has_lines(facts: dict) -> bool:
    """True when a card of the page's Approved list carries a label line."""
    return any(card.get("label_note") for card in facts.get("approved") or [])


def has_supporting(row: dict) -> bool:
    """True when the page has a card in the box "Not a treatment for this disease."."""
    facts = row.get("facts") or {}
    if isinstance(facts, str):  # as it is stored in pages.sqlite
        facts = json.loads(facts)
    return bool(facts.get("supporting_box"))


# (what web/index.html says, how often, what a page with a label line says there instead)
_CHANGES: Tuple[Tuple[str, int, str], ...] = (
    ('''    byId("narrower-cards").replaceChildren();
''', 1, '''    byId("supporting-cards").replaceChildren();
    byId("narrower-cards").replaceChildren();
'''),
    # The piles: red first, then this box, then the no-regulator box.
    ('''    const notWrong = data.approved.filter(medicine => !wrongIds.has(medicine.id));
    const [approvedCards, noRegulatorCards] = aboveAndBox(notWrong, data.no_regulator_box, notWrongCards);
''', 1, '''    const besideIds = new Set(data.supporting_box || []);
    const notRed = data.approved.filter(medicine => !wrongIds.has(medicine.id));
    const [notBesideCards, supportingCards] = aboveAndBox(notRed, data.supporting_box, notWrongCards);
    const notWrong = notRed.filter(medicine => !besideIds.has(medicine.id));
    const [approvedCards, noRegulatorCards] = aboveAndBox(notWrong, data.no_regulator_box, notBesideCards);
'''),
    ('''    byId("narrower-cards").replaceChildren(...narrowerCards);
''', 1, '''    if (supportingCards.length) byId("approved-empty").hidden = true;
    byId("supporting-cards").replaceChildren(...supportingCards);
    byId("supporting-count").textContent = supportingCards.length;
    byId("supporting-box").hidden = !supportingCards.length;
    byId("supporting-box").open = false;  // always folded, like the no-regulator box
    tapWords(byId("supporting-box"));
    byId("narrower-cards").replaceChildren(...narrowerCards);
'''),
    ('''[noRegulatorCards, "approved", "no_regulator"],''', 1,
     '''[noRegulatorCards, "approved", "no_regulator"], [supportingCards, "approved", "supporting"],'''),
    # Print
    ('''    const inBox = medicine => wrongIds.has(medicine.id) || noRegulatorIds.has(medicine.id);
''', 1, '''    const inBox = medicine => wrongIds.has(medicine.id) || besideIds.has(medicine.id) || noRegulatorIds.has(medicine.id);
'''),
    ('''      [byId("narrower-box"), (data.narrower''', 1,
     '''      [byId("supporting-box"), notRed.filter(medicine => besideIds.has(medicine.id))],
      [byId("narrower-box"), (data.narrower'''),
    ('''    if (!slot(el, "warning").hidden) under.push(''', 1,
     '''    if (approved.label_note) under.push([approved.label_note, ""], [approved.label_note_url, ""]);
    if (!slot(el, "warning").hidden) under.push('''),
    ('''  byId("wrong-box").addEventListener("toggle"''', 1,
     '''  byId("supporting-box").addEventListener("toggle", event => tapWords(event.currentTarget));
  byId("wrong-box").addEventListener("toggle"'''),
    # One card's line, last of the grey lines. Made only for a card that has one, so no other card holds an empty link.
    ('''    if (medicine.warning) {  // on the corrections list for this disease
''', 1, '''    if (medicine.label_note) {
      const line = document.createElement("p"), link = document.createElement("a");
      line.className = "proof-note";
      line.dataset.slot = "label-note";
      link.className = "source-link";
      link.href = medicine.label_note_url;
      link.textContent = "Source record";
      line.append(medicine.label_note + " ", link);
      slot(el, "hand-note").after(line);
    }
    if (medicine.warning) {  // on the corrections list for this disease
'''),
)


def script_with_lines(tail: str) -> str:
    """The page's own copy of web/index.html's script, with the box and the grey line in it."""
    for was, times, now in _CHANGES:
        if tail.count(was) != times:
            raise ValueError(f"web/index.html: SAFE8 looks for this {times} time(s), found {tail.count(was)}: {was!r}")
        tail = tail.replace(was, now)
    return tail
