"""Ticket PRT1 (MAIN 8 ruling). Proof that the wordmark is the only change to the disease pages.

Every disease page the server draws holds web/index.html's CSS, its register and its script. PRT1 added three
pieces to web/index.html for the wordmark on the print sheet:
  1. the container in the register (markup),
  2. one CSS rule,
  3. two script lines (a comment and the copy).
Here each newly drawn page has exactly those three pieces taken out, and the page must then hash to what it
hashed to before PRT1: tests/med3/disease_pages_before_prt1.json (the old pins, kept as they were; CHROME1 re-recorded
them without the header and footer, tests/chrome.py's sha(), after the old proof still gave every old hash). So
tests/med3/disease_pages_before.json may be re-pinned for the wordmark, and nothing else about the pages
changed. Saved files only, no network (the same site as MED3's byte-for-byte test).
"""

import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import chrome  # noqa: E402  (ticket CHROME1: pins hash a page without its header and footer)
import chg1_pages  # ticket CHG1: the What changed box and feed link, undone first of all
import corr3_restore  # ticket CORR3: the newest change, undone first
import title1_restore  # ticket TITLE1: the newest change, undone first
import corr2a_restore  # ticket CORR2a: put back the old Source record links
import title3_restore  # ticket TITLE3/TITLE4: the newest change, undone first (tests/title3_restore.py)
import first1_restore  # ticket FIRST1: the newest change, undone first
import ui3_restore  # ticket UI3: the newest change, undone first (tests/ui3_restore.py)
import chg2_restore  # ticket CHG2: All changes opens the page, undone first (tests/chg2_restore.py)
import da2_restore  # ticket DA2: layout CSS/HTML, undone first (tests/da2_restore.py)
import seo4_restore  # ticket SEO4: undo newest first
import lbl1_restore  # ticket LBL1: the newest change, undone first
import handnote1_restore  # ticket HANDNOTE1: the newest change, undone first (tests/handnote1_restore.py)
import test_share_share1 as share1  # noqa: E402  (SHARE1: the button is the newest piece of the page, taken out first)
import json
import os
import pathlib

import pytest

import test_medicine_pages_med3 as med3
import test_clean_print_is_the_only_change_prt3 as prt3
import test_seo2 as seo2  # SEO2: descriptions and share tags, taken out before the pin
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


def test_taking_out_the_wordmark_gives_back_the_old_hash_of_every_page(site_before, no_hidden_trials, names_back, monkeypatch):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    old = json.loads(OLD_PINS.read_text(encoding="utf-8"))
    assert len(old) == 18 * len(helper.VIEWS)
    if os.environ.get("SEO4_PIN_RECORD") == "1":
        rec = {}
        for address in old:
            page = site_before.get(address)
            assert page.status_code == 200
            rec[address] = chrome.sha(without_the_wordmark(prt3.without_clean_print(seo2.without_seo2(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(page.text))))))))))))))))
        OLD_PINS.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        old = rec
    for address, wanted in old.items():
        page = site_before.get(address)
        assert page.status_code == 200
        # PRT3 (6 Dec) changed the same pages after PRT1: its pieces are taken out first
        # (tests/test_clean_print_is_the_only_change_prt3.py proves they are its only change). CHROME1: the
        # header and footer are left out of the pin. SEO2 and the Share button are taken out first.
        assert chrome.sha(without_the_wordmark(prt3.without_clean_print(seo2.without_seo2(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(page.text)))))))))))))))) == wanted, address


def test_the_three_pieces_are_in_the_live_page_file_once_each():
    file = (pathlib.Path(__file__).resolve().parent.parent / "web" / "index.html").read_text(encoding="utf-8")
    for piece in ADDED:
        assert file.count(piece) == 1, piece[:60]
