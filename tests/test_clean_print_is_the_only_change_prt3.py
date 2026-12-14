"""Ticket PRT3. Proof that clean printing is the only change to the disease pages (the re-pin's proof).

Every disease page the server draws holds web/index.html's CSS, its register and its script. PRT3 changed
web/index.html in exactly two places:
  1. one CSS block, added (the print rules: white page, black wordmark, no bar, tabs, buttons, breadcrumbs or
     zoom icons, nothing stuck to the screen, no card cut across a page);
  2. one script block, the print handler: the old Print-button handler is replaced by the before-print and
     after-print handling (with the phone's matchMedia), and Back to results forgets a print in progress.
Here each newly drawn page has exactly those pieces taken out (the CSS removed, the new script block put back to
the old one), and the page must then hash to what it hashed to before PRT3: tests/med3/disease_pages_before_prt3.json
(the old pins, kept as they were: NAME1's, the pins on main when PRT3 was re-pinned on top of them). So tests/med3/disease_pages_before.json may be re-pinned for PRT3, and nothing
else about the pages changed. CHROME1 (8 Dec): those pins hash each page without its header and footer (tests/chrome.py's
sha()); they were re-recorded only after the old proof, run that day, still gave every old hash. Saved files only, no network (the same site as MED3's byte-for-byte test).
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

import test_medicine_pages_med3 as med3
from test_medicine_pages_med3 import built, site_off  # noqa: F401  (fixtures)
import test_seo2 as seo2  # SEO2: descriptions and share tags, taken out before the pin

helper = med3.helper
pytestmark = med3.pytestmark  # the same data switches MED3 pinned the old hashes with
OLD_PINS = pathlib.Path(__file__).resolve().parent / "med3" / "disease_pages_before_prt3.json"
PAGE_FILE = pathlib.Path(__file__).resolve().parent.parent / "web" / "index.html"

# 1. The added CSS block, exactly as web/index.html has it.
CSS = "/* Ticket PRT3. Clean paper on every page kind, by every way of printing (the Print button, Ctrl+P, a phone's share-to-print):\n   a white page, the wordmark in black, no navy bar, no tabs, buttons, breadcrumbs or zoom icons, and no card cut across a page. Print only. */\n@media print{html,body{background:#fff!important}.site-header,.safety-band,.safety{background:#fff!important}.safety-band,.safety,.toc{position:static!important}.site-header a.wordmark{color:#000!important}.site-header .brand-dot{background:#000!important}.tabs,#breadcrumb,.crumbs,button{display:none!important}.register-safety,.card,.studied,.tile,.count,.how,.mrow,.prow,.trow,.state-box,.left-out,figure,.med-head,.prot-head{break-inside:avoid;page-break-inside:avoid}h2,h3{break-after:avoid;page-break-after:avoid}}\n"

# 1b. PRT3b (6 Dec) added one more CSS block, just before it: on the plain sheet a heading and its words stay with
# the first row under them. It is taken out and put back with the first block, so the proof still reaches the old pins.
CSS_B = "/* Ticket PRT3b. Each section's heading and its words stay with the first row under them. Print only. */\n@media print{.register h3,.register p:not(.register-foot){break-after:avoid;page-break-after:avoid}}\n"

# 1c. PRT3c (6 Dec) added one more CSS block, between those two: "Tap to open" / "Tap to close" do not print.
# Taken out with the others, so the proof still reaches the old pins.
CSS_C = "/* Ticket PRT3c. \"Tap to open\" and \"Tap to close\" are hints for the screen. They do not print, on any page kind. Print only. */\n@media print{[data-part=\"tap\"]{display:none!important}}\n"

# 2. The print handler before PRT3 ...
OLD_SCRIPT = '  function printThisPage() {\n    if (!shown) return;\n    drawRegister(shown);\n    register.hidden = false;\n    document.body.classList.add("registering");\n    window.scrollTo(0, 0);\n    window.print();\n  }\n  document.querySelectorAll("#print-page, #print-page-top").forEach(button => button.addEventListener("click", printThisPage));\n\n  /* Back to results: the page comes back just as it was. Nothing was changed in it. */\n  byId("register-back").addEventListener("click", () => {\n'
# ... and after.
NEW_SCRIPT = '  /* Ticket PRT3. Every way of printing gives the plain sheet: the Print button, Ctrl+P and a phone\'s share-to-print.\n     The browser says "before print" and "after print"; a phone that only switches to paper is heard through matchMedia.\n     Before: the sheet is drawn and shown. After: the screen is put back just as it was, scroll place and all. */\n  let beforePrinting = null;\n  const paper = window.matchMedia ? window.matchMedia("print") : null;\n  // The last place the page was scrolled to on screen. A phone may lay the page out on paper before it says so,\n  // and by then the place has moved.\n  let screenPlace = {x: window.scrollX, y: window.scrollY};\n  window.addEventListener("scroll", () => {\n    if (!beforePrinting && !(paper && paper.matches)) screenPlace = {x: window.scrollX, y: window.scrollY};\n  }, {passive: true});\n  function startPrinting(byPaper) {\n    if (beforePrinting || !shown) return;\n    const place = paper && paper.matches ? screenPlace : {x: window.scrollX, y: window.scrollY};\n    beforePrinting = {sheet: document.body.classList.contains("registering"), x: place.x, y: place.y, byPaper: byPaper === true};\n    if (beforePrinting.sheet) return;\n    drawRegister(shown);\n    register.hidden = false;\n    document.body.classList.add("registering");\n  }\n  function stopPrinting() {\n    if (!beforePrinting) return;\n    const was = beforePrinting;\n    beforePrinting = null;\n    if (was.sheet) return;\n    document.body.classList.remove("registering");\n    register.hidden = true;\n    window.scrollTo({left: was.x, top: was.y, behavior: "instant"});  // at once, not the page\'s smooth scroll\n  }\n  window.addEventListener("beforeprint", () => startPrinting(false));\n  window.addEventListener("afterprint", stopPrinting);\n  if (paper) {\n    // The switch back to the screen only ends a print the switch to paper began; the others end on "after print".\n    const follow = change => (change.matches ? startPrinting(true) : beforePrinting && beforePrinting.byPaper && stopPrinting());\n    if (paper.addEventListener) paper.addEventListener("change", follow); else if (paper.addListener) paper.addListener(follow);\n  }\n  function printThisPage() {\n    if (!shown) return;\n    startPrinting(false);\n    window.scrollTo({left: 0, top: 0, behavior: "instant"});\n    window.print();\n  }\n  document.querySelectorAll("#print-page, #print-page-top").forEach(button => button.addEventListener("click", printThisPage));\n\n  /* Back to results: the page comes back just as it was. Nothing was changed in it. */\n  byId("register-back").addEventListener("click", () => {\n    beforePrinting = null;  // ticket PRT3\n'


def without_clean_print(page):
    """The page with PRT3's pieces taken out: as it was drawn before PRT3."""
    assert page.count(CSS) == 1 and page.count(NEW_SCRIPT) == 1 and page.count(CSS_B) == 1 and page.count(CSS_C) == 1
    return page.replace(CSS_B + CSS_C + CSS, "", 1).replace(NEW_SCRIPT, OLD_SCRIPT, 1)


def with_clean_print(page):
    """A recording made before PRT3, with PRT3's pieces put in (for tests that compare with an old recording)."""
    assert page.count(CSS) == 0 and page.count(CSS_C) == 0 and page.count(OLD_SCRIPT) == 1
    anchor = page.index("/* Ticket SNAP2. On paper a long link or word wraps")
    anchor = page.index("\n", page.index("@media print{", anchor)) + 1
    return (page[:anchor] + CSS_B + CSS_C + CSS + page[anchor:]).replace(OLD_SCRIPT, NEW_SCRIPT, 1)


def test_taking_out_clean_print_gives_back_the_old_hash_of_every_page(site_off, no_hidden_trials, monkeypatch):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    old = json.loads(OLD_PINS.read_text(encoding="utf-8"))
    assert len(old) == 18 * len(helper.VIEWS)
    if os.environ.get("SEO4_PIN_RECORD") == "1":
        rec = {}
        for address in old:
            page = site_off.get(address)
            assert page.status_code == 200
            rec[address] = chrome.sha(without_clean_print(seo2.without_seo2(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(page.text)))))))))))))))
        OLD_PINS.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        old = rec
    for address, wanted in old.items():
        page = site_off.get(address)
        assert page.status_code == 200
        # CHROME1: the header and footer are left out of the pin. SEO2 and the Share button are taken out first.
        assert chrome.sha(without_clean_print(seo2.without_seo2(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(page.text))))))))))))))) == wanted, address


def test_the_pieces_are_in_the_live_page_file_once_each_and_the_old_handler_is_gone():
    file = PAGE_FILE.read_text(encoding="utf-8")
    assert file.count(CSS) == 1 and file.count(NEW_SCRIPT) == 1 and file.count(CSS_B) == 1 and file.count(CSS_C) == 1
    assert file.count(OLD_SCRIPT) == 0
    # Putting them back the other way round gives the page file as it was, and back again gives today's.
    assert with_clean_print(without_clean_print(file)) == file
