"""Ticket DA2. Undo DA2 layout CSS and HTML on a drawn page, so older pin hashes still hold.

DA2 (MAIN 12) fixes DA1 layout faults: the trials Country gap, the /add address wrap and column,
/changes entry spacing, pathway arrows (keep + darker teal), 44 px tap boxes, direction pills
without a button look, the UniProt id order on protein pages at desktop, and the medicine
breadcrumb ellipsis. restore(page) takes those pieces out. A page that never carried them is
returned as it is.

It is the newest change's undo, so it is applied first, before the undo of any older change.
"""

import re

from moonlight import add_page, disease_page, medicine_page, trials_page, what_changed

PATH_KEEP = re.compile(
    r'<span class="path-keep">(<span class="path-arrow"[^>]*>.*?</span>'
    r'<span class="path-node[^"]*"[^>]*>.*?</span>)</span>',
    re.S,
)


def restore(page: str) -> str:
    """The page as before DA2: no DA2 CSS or script, pathway arrows ungrouped, no extra wbr."""
    for block in (
        disease_page.DA2_CSS,
        disease_page.DA2_LINK_CSS,
        disease_page.DA2_PROTEIN_LINK_CSS,
        disease_page.DA2_SCRIPT,
        medicine_page.DA2_CSS,
        add_page.DA2_CSS,
        what_changed.DA2_CSS,
        trials_page.DA2_CSS,
    ):
        if block:
            page = page.replace(block, "")
    page = PATH_KEEP.sub(r"\1", page)
    page = re.sub(r"<wbr\s*/?>", "", page, flags=re.I)
    return page
