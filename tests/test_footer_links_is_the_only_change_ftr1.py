"""Ticket FTR1. Proof that the footer's links group and its CSS are the only change to the saved pages (the re-pin's proof).

Every page the server draws holds web/index.html's footer and the CSS block around it. With every switch off (the
state the MED3 pins were recorded with) FTR1 changed that file in exactly two places on a drawn page:
  1. one CSS piece, inside the footer's own block (after "#paper-link{...}"): a comment marked "Ticket FTR1" and one
     "@media screen{...}" rule (screen only: print is the same);
  2. the footer note's four links are wrapped in one <span class="footer-links">...</span> (the same words, the same
     links, the same order; with Paper, Paper is inside the span too).
On the home page file the script's line that adds Paper (used only when the server did not draw it) also names the
span first. The Sources rows' CSS (guide_page.py's ".gp-sources small a") is on /guide only, which no pin holds.
Here each newly drawn page has exactly those pieces taken out, and must then hash to what it hashed to before FTR1:
tests/med3/disease_pages_before_ftr1.json, tests/ot2/disease_pages_26_12_before_ftr1.json and
tests/3d1/protein_pages_before_ftr1.json (the old pins, kept as they were on main 234bc0e). The live pins may be
re-pinned for FTR1, and nothing else about the pages changed. Saved files only, no network."""

import json
import pathlib
import re

import ag7b_privacy
import test_footer_is_the_only_change_ftr2 as ftr2  # FTR2 (8 Dec): its pieces are the newest, taken out first
import test_medicine_pages_med3 as med3
from test_medicine_pages_med3 import built, site_off  # noqa: F401  (fixtures)

helper = med3.helper
pytestmark = med3.pytestmark
HERE = pathlib.Path(__file__).resolve().parent
OLD_PINS = HERE / "med3" / "disease_pages_before_ftr1.json"
PAGE_FILE = HERE.parent / "web" / "index.html"

COMMENT = re.compile(r"/\* Ticket FTR1 .*?\*/\n", re.S)
RULE = ("@media screen{.footer-links{display:flex;align-items:center;gap:0 .45em;white-space:nowrap}"
        ".footer-links a{padding:0 8px;margin:0 -8px}#paper-link{display:inline-flex;min-width:0;text-align:start}}\n")
OPEN = '<span class="footer-links">'
SCRIPT_NEW = '(document.querySelector(".footer-links") || document.querySelector(".footer-note")).append(" · ", paper);'
SCRIPT_OLD = 'document.querySelector(".footer-note").append(" · ", paper);'


def without_ftr1(page):
    """The page with FTR1's pieces taken out: as it was drawn before FTR1."""
    comments = COMMENT.findall(page)
    assert len(comments) == 1 and page.count(comments[0] + RULE) == 1, "FTR1's CSS piece, once"
    page = page.replace(comments[0] + RULE, "", 1)
    assert page.count(OPEN) == 1, "the links' span, once"
    note = re.search(r'<div class="footer-note">[^<]*' + re.escape(OPEN) + r"(.*?)</span></div>", page, re.S)
    assert note and "<span" not in note.group(1) and note.group(1).count("<a ") in (2, 3, 4)  # 2 or 3 when an older proof took Privacy (and Paper) out first
    page = page.replace(OPEN, "", 1).replace(note.group(1) + "</span></div>", note.group(1) + "</div>", 1)
    return page.replace(SCRIPT_NEW, SCRIPT_OLD, 1)  # the home page's script only


def test_taking_out_the_footer_links_group_gives_back_the_old_hash_of_every_page(site_off, no_hidden_trials):
    old = json.loads(OLD_PINS.read_text(encoding="utf-8"))
    assert len(old) == 18 * len(helper.VIEWS)
    for address, wanted in old.items():
        page = site_off.get(address)
        assert page.status_code == 200
        assert helper.sha(ag7b_privacy.without_privacy(without_ftr1(ftr2.without_ftr2(page.text)))) == wanted, address


def test_the_pieces_are_in_the_live_page_file_once_each():
    file = ftr2.without_ftr2(PAGE_FILE.read_text(encoding="utf-8"))  # FTR2 (8 Dec) taken out first
    assert file.count("Ticket FTR1") == 1 and file.count(RULE) == 1
    assert without_ftr1(file).count("footer-links") == 0
    assert without_ftr1(file) != file


def test_the_proof_takes_nothing_else_out():
    """Every piece it takes out is only the CSS piece, the span's two tags and the script's one selector."""
    file = ftr2.without_ftr2(PAGE_FILE.read_text(encoding="utf-8"))  # FTR2 (8 Dec) taken out first
    plain = lambda text: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", text)))  # noqa: E731
    assert plain(without_ftr1(file)) == plain(file)  # the visible words are the same
