"""Ticket BTN1. The protein page's top Print / New search pair follows the medicine page's phone rule.

Ruling (MAIN): the protein page copies the medicine page's 540 px phone rule (disease_page.NEW_CSS,
which every server-drawn page carries in its head), so both pages show the pair as two underlined
links on a phone (540 px and below) and as boxed buttons from 541 px up. From 541 px the protein
page keeps drawing the pair exactly as PP-2 wrote it. Disease pages are untouched: the copied rule
lives in PROTEIN_CSS, which only the protein page's head carries. No wording change: the two
controls keep PP-2's own words (test_protein_pages_pp2 still checks them). Screen only: the print
sheet keeps hiding the pair, as it already did.

No pin covers this pair, so nothing is re-pinned: the med3 pins hold disease pages byte for byte,
and no protein page has a pin. The proof below shows the change reaches the protein page alone.

No network: the small PP-2 site (test_protein_pages_pp2.built) draws the pages here.
"""

import pathlib
import re
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from test_protein_pages_pp2 import built, site  # noqa: E402,F401  (fixtures: the small PP-2 site)
from moonlight import disease_page  # noqa: E402

pytestmark = helper.MARKS  # the same data switches the small site builds with

# The pair's own selectors on each page: the protein page's, and the medicine page's rule
# in disease_page.NEW_CSS that BTN1 copies.
MINE = ("#found>.page-actions.top", "#found>.page-actions.top .print-line",
        "#found>.page-actions.top .ghost-btn")
MEDICINE = (".page-actions.top-actions", ".page-actions.top-actions .print-line",
            ".page-actions.top-actions .ghost-btn")

STYLE = re.compile(r"(?s)<style>(.*?)</style>")


def _flat(text):
    """One space wherever whitespace ran: lines and indentation gone, words and CSS kept."""
    return " ".join(text.split())


def _styles(page):
    return _flat("".join(STYLE.findall(page)))


def _rule(css, selector):
    """The declarations of one rule, whitespace flattened. The selector is matched exactly and
    followed by "{", so a longer selector that begins with it never matches in its place."""
    hit = re.search(re.escape(_flat(selector)) + r"\{([^{}]*)\}", css)
    assert hit, selector
    return hit.group(1)


def _phone_blocks(css, query="(max-width:540px)"):
    """Every media block with this query, whole (braces counted; a block holds rules only)."""
    out, at = [], 0
    while (start := css.find("@media" + query + "{", at)) >= 0:
        i, depth = start + len("@media" + query), 1
        while depth:
            i += 1
            depth += (css[i] == "{") - (css[i] == "}")
        out.append(css[start:i + 1])
        at = i + 1
    return out


def test_on_a_phone_the_pair_is_the_medicine_page_s_pair(site):
    page = site.get("/protein/nr3c1").text
    css = _styles(page)
    blocks = [b for b in _phone_blocks(css) if MINE[0] in b]
    assert len(blocks) == 1  # one 540 px rule for the pair, and the pair in no other phone block
    mine = [_rule(blocks[0], sel) for sel in MINE]
    # the medicine page's own phone rule, from NEW_CSS's own 540 px block
    medicine_css = _flat(disease_page.NEW_CSS)
    medicine_block = [b for b in _phone_blocks(medicine_css) if ".page-actions.top-actions .ghost-btn" in b]
    assert len(medicine_block) == 1
    medicine = [_rule(medicine_block[0], sel) for sel in MEDICINE]
    # BTN1's ruling: the medicine page's own phone rule, copied declaration for declaration.
    assert mine == medicine
    assert "border:0" in mine[2] and "text-decoration:underline" in mine[2]  # links, not boxes, on a phone
    assert "position:absolute" in mine[0]  # on the crumb line's own right side, as the medicine page


def test_from_541px_and_on_paper_nothing_changed(site):
    page = site.get("/protein/nr3c1").text
    css = _styles(page)
    # PP-2's own rules still draw the pair from 541 px: boxed buttons, under the title block.
    assert _rule(css, "#found>.page-actions.top,#found>.page-actions.top .print-line") == (
        "display:flex;flex-direction:row;flex-wrap:wrap;gap:8px;align-items:center;"
        "justify-content:flex-start;margin:12px 0 4px")
    assert _rule(css, "#found>.page-actions.top .ghost-btn") == "flex:none"
    # Printing is out of scope: the print sheet still hides the pair, as before.
    assert "@media print{#clue-box,.page-actions{display:none!important}}" in css


def test_the_proof_only_the_protein_page_s_pair_changed(site):
    protein = site.get("/protein/nr3c1").text
    assert "#found>.page-actions.top .ghost-btn" in _styles(protein)  # BTN1's rule is on the protein page
    for address, name in (("/medicine/sildenafil", "the medicine page"), ("/disease/cushing-syndrome", "a disease page")):
        css = _styles(site.get(address).text)
        assert "#found>.page-actions.top" not in css, name  # ... and reaches no other page
        assert ".page-actions.top-actions .ghost-btn" in css, name  # the medicine page's own rule stays as it was