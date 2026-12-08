"""Ticket SRCH1. Proof that the header's search box is the only change to the saved pages (the re-pin's proof).

Every page the server draws holds web/index.html's header CSS. With ONE_SEARCH_ENABLED off (the switch state the
MED3 pins were recorded with) SRCH1 changed that file in exactly three places, all inside the header's CSS block:
  1. one rule block added, marked "/* SRCH1 */": the search box's own rules (44 px, colours from the page's
     variables, nothing on paper's own, see 3);
  2. ",.hs :focus-visible" added to the header's existing gold focus-ring rule;
  3. ",.hs" added to the header's existing print rule, so the box is not printed (PRT3's way: hidden).
No header markup changes with the switch off: the icon and its script are drawn only with the switch on.
Here each newly drawn page has exactly those pieces taken out, and must then hash to what it hashed to before
SRCH1: tests/med3/disease_pages_before_srch1.json (the old pins, kept as they were: the pins on main at
2a94778). So tests/med3/disease_pages_before.json may be re-pinned for SRCH1, and nothing else about the pages
changed. The header with the switch on is covered by tests/test_search_srch1.py. Saved files only, no network.
"""

import json
import pathlib

import ag7b_privacy
import test_footer_links_is_the_only_change_ftr1 as ftr1  # FTR1 (7 Dec): its pieces are the newest, taken out first
import test_footer_is_the_only_change_ftr2 as ftr2  # FTR2 (8 Dec): its pieces are the newest, taken out first
import test_medicine_pages_med3 as med3
from test_medicine_pages_med3 import built, site_off  # noqa: F401  (fixtures)

helper = med3.helper
pytestmark = med3.pytestmark
OLD_PINS = pathlib.Path(__file__).resolve().parent / "med3" / "disease_pages_before_srch1.json"
PAGE_FILE = pathlib.Path(__file__).resolve().parent.parent / "web" / "index.html"

BOX_CSS = ("/* SRCH1 */.hs{display:flex;gap:8px;padding-top:12px}.hs *{min-height:44px;font-size:16px;border-radius:9px}"
           ".hs input{flex:1;min-width:0;padding:0 12px;background:var(--paper);color:var(--navy);border:1px solid #F5F0E873}"
           ".hs button{padding:0 16px;font-weight:650;background:#E9B45B;color:#101F31;border:0} ")
PIECES = ((BOX_CSS, ""),
          (".search-btn:focus-visible,.hs :focus-visible{", ".search-btn:focus-visible{"),
          ("@media print{.site-nav,.hs{display:none!important}}", "@media print{.site-nav{display:none!important}}"))


def without_search(page):
    """The page with SRCH1's three pieces taken out: as it was drawn before SRCH1."""
    for new, old in PIECES:
        assert page.count(new) == 1, new[:40]
        page = page.replace(new, old, 1)
    return page


def with_search(page):
    """The page as it was before SRCH1, with the three pieces put in (for tests that compare with an old recording)."""
    end = "/* HP-1 end */"
    assert page.count(end) == 1 and PIECES[0][1] == ""
    page = page.replace(end, BOX_CSS + end, 1)
    for new, old in PIECES[1:]:
        assert page.count(old) == 1, old[:40]
        page = page.replace(old, new, 1)
    return page


def test_taking_out_the_search_box_rules_gives_back_the_old_hash_of_every_page(site_off, no_hidden_trials):
    old = json.loads(OLD_PINS.read_text(encoding="utf-8"))
    assert len(old) == 18 * len(helper.VIEWS)
    for address, wanted in old.items():
        page = site_off.get(address)
        assert page.status_code == 200
        # FTR1 (7 Dec) changed the same pages after SRCH1: its pieces are taken out first
        # (tests/test_footer_links_is_the_only_change_ftr1.py proves they are its only change).
        assert helper.sha(ag7b_privacy.without_privacy(without_search(ftr1.without_ftr1(ftr2.without_ftr2(page.text))))) == wanted, address  # AG7b: its link too


def test_the_pieces_are_in_the_live_page_file_once_each():
    file = PAGE_FILE.read_text(encoding="utf-8")
    assert with_search(without_search(file)) == file
    assert file.count("SRCH1") == 1

