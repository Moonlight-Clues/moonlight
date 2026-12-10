"""Ticket MEDS2. Undo MEDS2 on a drawn medicine page, so older "taking X out gives the old hash" proofs still hold.

MEDS2 (Kashish, 10 Dec) put one line under the name on every full medicine page (id="first-line", the disease
page's lede class), one CSS rule for it, and, for a listed page whose only approvals are in the no-regulator box,
a search description (the meta description and og:description lines), and one heading rule, .med-title h1{overflow-wrap:anywhere},
on every medicine page. restore(page) takes those four out. A page
without them (a disease page, a protein page, a short medicine page, a page drawn before MEDS2) is returned as it is.

It is the newest change's undo, so it is applied first, before CORR3's, CORR2a's, UI3's, FIRST1's, LBL1's and the
older ones. No pin in the repository holds a medicine page today (every pinned address is /disease/...), so no pin
needed it to hold; it is here so the first pin that does can use it, and tests/test_zz_meds2_first_line.py proves it.
"""

import re

from moonlight import medicine_page

CSS_RULE = medicine_page.FIRST_LINE_CSS
HEADING_RULE = "\n.med-title h1{overflow-wrap:anywhere}"  # the long-name fix: on every medicine page, short or full
FIRST_LINE = re.compile(r'<p class="muted under-name" id="first-line" data-slot="first-line">[^<]*</p>')
B1_DESCRIPTION = re.compile(
    r'<meta (?:name="description"|property="og:description") content="[^"]*: not counted as approved on Moonlight; '
    r'the database gives no regulator record\. Source: Open Targets\. Not medical advice\.">\n')


def restore(page: str) -> str:
    assert page.count(CSS_RULE) <= 1 and page.count(HEADING_RULE) <= 1
    return B1_DESCRIPTION.sub("", FIRST_LINE.sub("", page.replace(CSS_RULE, "").replace(HEADING_RULE, "")))
