"""Ticket SRCH1. Proof that the header's search box is the only change to the saved pages (the re-pin's proof).

Every page the server draws holds web/index.html's header CSS. With ONE_SEARCH_ENABLED off (the switch state the
MED3 pins were recorded with) SRCH1 changed that file in exactly three places, all inside the header's CSS block:
  1. one rule block added, marked "/* SRCH1 */": the search box's own rules (44 px, colours from the page's
     variables, nothing on paper's own, see 3);
  2. ",.hs :focus-visible" added to the header's existing gold focus-ring rule;
  3. ",.hs" added to the header's existing print rule, so the box is not printed (PRT3's way: hidden).
No header markup changes with the switch off: the icon and its script are drawn only with the switch on.
CHROME1 (8 Dec): the header's CSS block is part of the chrome, which tests/chrome.py owns and checks exactly
(HEADER_CSS holds SRCH1's three pieces; tests/test_chrome.py checks the file holds it). The pins as they were before
SRCH1, tests/med3/disease_pages_before_srch1.json, now hash each page without its chrome (tests/chrome.py's sha()):
each was re-recorded only after today's page, with SRCH1's pieces and every later chrome piece taken out, still gave
the old hash. So every page, outside its chrome, is still what it was before SRCH1. The header with the switch on is
covered by tests/test_search_srch1.py. Saved files only, no network.
"""

import json
import os
import pathlib

import chrome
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
import test_medicine_pages_med3 as med3
import test_seo2 as seo2  # descriptions and share tags sit outside the chrome
import test_share_share1 as share1  # SHARE1: the button is the newest piece of the page, taken out first
from test_medicine_pages_med3 import built, site_off  # noqa: F401  (fixtures)

helper = med3.helper
pytestmark = med3.pytestmark
OLD_PINS = pathlib.Path(__file__).resolve().parent / "med3" / "disease_pages_before_srch1.json"


def test_without_the_chrome_every_page_hashes_as_before_srch1(site_off, no_hidden_trials, monkeypatch):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    old = json.loads(OLD_PINS.read_text(encoding="utf-8"))
    assert len(old) == 18 * len(helper.VIEWS)
    if os.environ.get("SEO4_PIN_RECORD") == "1":
        rec = {}
        for address in old:
            page = site_off.get(address)
            assert page.status_code == 200
            rec[address] = chrome.sha(seo2.without_seo2(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(page.text))))))))))))))
        OLD_PINS.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        old = rec
    for address, wanted in old.items():
        page = site_off.get(address)
        assert page.status_code == 200
        assert chrome.sha(seo2.without_seo2(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(page.text)))))))))))))) == wanted, address
