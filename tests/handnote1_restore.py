"""Ticket HANDNOTE1. Undo HANDNOTE1 on a drawn page, so the older "taking X out gives the old hash" proofs still hold.

HANDNOTE1 (MAIN 14, 14 Dec) changed web/index.html only, and a drawn disease or medicine page carries that file's
templates and script (disease_page.live_parts()["tail"]):
  1. the card template gains one hand-note slot (and its comment line), under the wider-label line;
  2. approvedCard() gains the four lines that fill it from the API's hand_note;
  3. trialBoxCard() and ctgovOnlyCard() drop "hand-note" with the other grey lines.

restore(page) takes all three back out. It is the newest change's undo, so it is applied first, before the undo of
any older change. A page drawn without the script's tail is returned as it is. No pin is re-recorded.
"""

SLOT = ('    <!-- Ticket HANDNOTE1. A hand note from card_notes.json, the API\'s words, last of the grey lines. -->\n'
        '    <p class="proof-note" data-slot="hand-note" hidden></p>\n')
FILL = ('    if (medicine.hand_note) {  // ticket HANDNOTE1: a hand note on this card. The API\'s words\n'
        '      slot(el, "hand-note").textContent = medicine.hand_note;\n'
        '      slot(el, "hand-note").hidden = false;\n'
        '    }\n')
LISTED = '"wider-label-note", "hand-note", "warning"'
UNLISTED = '"wider-label-note", "warning"'


def restore(page: str) -> str:
    """The page without HANDNOTE1's slot, its fill lines and the two list entries."""
    assert page.count(SLOT) <= 1 and page.count(FILL) <= 1 and page.count(LISTED) in (0, 2)
    return page.replace(SLOT, "").replace(FILL, "").replace(LISTED, UNLISTED)
