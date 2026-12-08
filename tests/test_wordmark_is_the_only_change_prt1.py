"""Ticket PRT1 (MAIN 8 ruling). Proof that the wordmark is the only change to the disease pages.

Every disease page the server draws holds web/index.html's CSS, its register and its script. PRT1 added three
pieces to web/index.html for the wordmark on the print sheet:
  1. the container in the register (markup),
  2. one CSS rule,
  3. two script lines (a comment and the copy).
Here each newly drawn page has exactly those three pieces taken out, and the page must then hash to what it
hashed to before PRT1: tests/med3/disease_pages_before_prt1.json (the old pins, kept as they were). So
tests/med3/disease_pages_before.json may be re-pinned for the wordmark, and nothing else about the pages
changed. Saved files only, no network (the same site as MED3's byte-for-byte test).
"""

import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import ag7b_privacy  # noqa: E402  (ticket AG7b)
import json
import pathlib

import pytest

import test_medicine_pages_med3 as med3
import test_clean_print_is_the_only_change_prt3 as prt3
import test_search_is_the_only_change_srch1 as srch1  # SRCH1 (6 Dec)
import test_footer_links_is_the_only_change_ftr1 as ftr1  # FTR1 (7 Dec): its pieces are the newest, taken out first
import test_footer_is_the_only_change_ftr2 as ftr2  # FTR2 (8 Dec): its pieces are the newest, taken out first
from test_medicine_pages_med3 import built, site_off  # noqa: F401  (fixtures)
from test_name1_pages_proof import built_before, names_back, site_before  # noqa: F401  (fixtures: NAME1's names and forms put back, its old pins predate them)

helper = med3.helper
pytestmark = med3.pytestmark  # the same data switches MED3 pinned the old hashes with
OLD_PINS = pathlib.Path(__file__).resolve().parent / "med3" / "disease_pages_before_prt1.json"

# The three added pieces, exactly as web/index.html has them.
CONTAINER = '      <div class="register-brand" data-reg="brand"></div>\n'
CSS_RULE = '.register-brand{margin:0 0 12px}.register-brand .wordmark{color:#000}\n'
SCRIPT = ('    // Ticket PRT1: the site header\'s own wordmark, copied (never typed again), above the disease name. No tagline (MAIN 8).\n'
          '    const mark = document.querySelector(".site-header .wordmark"); if (mark) reg("brand").replaceChildren(mark.cloneNode(true));\n')
ADDED = (CONTAINER, CSS_RULE, SCRIPT)


def without_the_wordmark(page):
    for piece in ADDED:
        assert page.count(piece) == 1, piece[:60]
        page = page.replace(piece, "", 1)
    return page


def test_taking_out_the_wordmark_gives_back_the_old_hash_of_every_page(site_before, no_hidden_trials, names_back):
    old = json.loads(OLD_PINS.read_text(encoding="utf-8"))
    assert len(old) == 18 * len(helper.VIEWS)
    for address, wanted in old.items():
        page = site_before.get(address)
        assert page.status_code == 200
        # PRT3 (6 Dec) changed the same pages after PRT1: its pieces are taken out first
        # (tests/test_clean_print_is_the_only_change_prt3.py proves they are its only change).
        assert helper.sha(without_the_wordmark(prt3.without_clean_print(ag7b_privacy.without_privacy(srch1.without_search(ftr1.without_ftr1(ftr2.without_ftr2(page.text))))))) == wanted, address


def test_the_three_pieces_are_in_the_live_page_file_once_each():
    file = (pathlib.Path(__file__).resolve().parent.parent / "web" / "index.html").read_text(encoding="utf-8")
    for piece in ADDED:
        assert file.count(piece) == 1, piece[:60]
