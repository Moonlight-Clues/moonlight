"""Ticket MED3. Write tests/med3/disease_pages_before.json: every proof disease
page as main drew it BEFORE MED3 (commit 3ed7a92), one SHA-256 per address.

Run once, in a checkout of that commit with this folder copied in:

    python -m pytest tests/med3/make_before.py -q -p no:cacheprovider

SR1 redrew it on main (all 72 addresses: its 6 search script lines). FOLD1 (MAIN 8, 4 Dec)
re-recorded it after merging that main: 44 of the 72 addresses (11 of the 18 pages) change
again, every changed card a fold listed in docs/FOLD1_changes.md, and each address is
SR1's drawing plus those folds.

DS1 (MAIN 8, 5 Dec) re-recorded all 72 addresses after merging main 81aefbd (DR3): each differs from
main only by DS1's style lines and the safety line's <aside> landmark, and its visible words are the
same (docs/ds1/README.md, tests/ds1/page_diffs.py).

UI2 (MAIN 8, 5 Dec) re-recorded all 72 addresses: each differs only by UI2's style lines, the Print this page /
New search row under the title, and the print handler's lines (the same words, repeated once).

HP-1 (MAIN 8, 5 Dec) re-recorded all 72 addresses after merging main 43fee7d (UI2): each differs from main only
by the shared header (Guide link, no tagline), the one footer (data line, Sources link), the trials line moved
from the footer to the foot of the results, the home script's release-line lines and CSS lines; the words
outside the header and footer are the same (tests/hp1/dump_pages.py, tests/hp1/page_diffs.py).
Then (MAIN 8, 5 Dec) all 72 again for one CSS rule: the sun/moon button keeps a 44 x 44 tap area in a full
header row (".theme-btn{flex:none;min-width:44px;min-height:44px}"); every one of 115 dumped pages differs
by that one line only.
Then (MAIN 8, 5 Dec) all 72 again for two CSS changes: at 380 px and under the header's gaps tighten and the
wordmark steps down one size (one line to 320 px), and the footer's Paper link gets a 44 px wide tap area; every
one of 115 dumped pages differs by those two lines only.
Then (MAIN 8, 5 Dec) all 72 again for one CSS rule: at 340 px and under, 2 px gaps and the wordmark one more
size down (24 px), for 16 px or more to spare at 320.
Then (AF1, 5 Dec) all 72 again for one CSS rule, ".study-row .phase-t" (white-space:nowrap -> text-align:right, so a
trial row's phase label wraps at 320), plus the night view's two AF1 lines (the shape's open button, the shape's gold share).
Then (AF3, 5 Dec) all 72 again for one CSS rule, ".page-actions .ghost-btn{text-decoration-thickness:1px;
text-underline-offset:3px}", and the same two properties on the phone's top-row pair, so Print this page and New search
draw one underline.
Then (PRT1, MAIN 8, 6 Dec) all 72 again for the print sheet's wordmark: one container in the register, one CSS
rule and two script lines. tests/test_wordmark_is_the_only_change_prt1.py takes exactly those out and gets the old
hashes back (kept in disease_pages_before_prt1.json).
Then (NAME1, MAIN 9, 6 Dec) 48 of the 72 again, on 12 of the 18 pages, for the plain medicine names (Tacrolimus
Anhydrous is shown as Tacrolimus). tests/test_name1_pages_proof.py puts NAME1's names back into each page's saved
cards and gets the old hashes back (kept in disease_pages_before_name1.json); test_wordmark_is_the_only_change_prt1.py
puts them back too.
Then (PRT3, MAIN 9, 6 Dec) all 72 again, on top of NAME1's, for clean printing: one CSS block and the print
handler. tests/test_clean_print_is_the_only_change_prt3.py takes exactly those out and gets NAME1's hashes back
(kept in disease_pages_before_prt3.json).
Then (SRCH1, 6 Dec) all 72 again, on top of OT2's (26.12), for the header's search box rules: one CSS block, ",.hs
:focus-visible" on the gold focus ring and ",.hs" on the print rule (all in the header CSS; the header markup is
the same with the switch off). tests/test_search_is_the_only_change_srch1.py takes exactly those out and gets
OT2's hashes back (kept in disease_pages_before_srch1.json).

test_medicine_pages_med3.py then checks that, with MEDICINE_PAGES_ENABLED off,
today's code draws the same bytes. Only the build line in the footer is fixed
to one value on both sides (it changes with every commit).
Then (PRT3b, 6 Dec) all 72 again for one print-only CSS block (the plain sheet's headings and words stay with the
first row under them). tests/test_clean_print_is_the_only_change_prt3.py takes it out with PRT3's pieces and gets
the old hashes back.
Then (PRT3c, 6 Dec) all 72 again for one print-only CSS block ("Tap to open" and "Tap to close" do not print).
The same proof takes it out with the other print pieces and gets the old hashes back.
Then (CHROME1, 8 Dec) all 72 again, once, for a new way of pinning: each pin is tests/chrome.py's sha(), the page
with its header and footer (and their CSS and the footer's script) taken out, plus the facts the chrome was drawn
with, after the chrome is checked against tests/chrome.py's pieces. Before writing them, each page drawn that day was
checked against the old pin (its old SHA-256 without the Privacy link), so the page itself did not change. From now on
a change to the header or footer is made in tests/chrome.py and never re-pins these pages.
Then (SEO2, 8 Dec) all 72 again, still with tests/chrome.py's sha(). The share-card lines and, on three diseases,
the meta description sit outside the chrome, so the pin moves. fragile X syndrome, heritable pulmonary arterial
hypertension and sclerosing cholangitis change the description on all four views (12 addresses). The other 60
keep their description. tests/test_seo2.py takes SEO2 back out and chrome.sha() gives the CHROME1 hashes
(kept in disease_pages_before_seo2.json).
Then (SHARE1, 8 Dec) all 72 again, on top of those SEO2 pins, still with tests/chrome.py's sha(), because the
Share button sits in the page, not in the chrome. tests/test_share_share1_pins.py takes the button, its CSS
and its script out and gets SEO2's pins back (kept in disease_pages_before_share1.json, the pins on main at
f198424b).
Then (SEO2b, 8 Dec) 8 addresses: heritable pulmonary arterial hypertension and sclerosing cholangitis, all four
views. Each description was over 155 characters, so the wider-group clause is left out. Putting that clause back
gives the SHARE1 hash. The other 64 addresses are unchanged, fragile X syndrome among them.

LBL1 (9 Dec) re-recorded all 72 again: the wider-group sentence and the withdrawal line have new words, and two hand
notes (card_notes.json) sit on cards. tests/test_lbl1_pins.py puts the old words back (tests/lbl1_restore.py)
and gets the pins that were on main before back (kept in disease_pages_before_lbl1.json). 60 of the 72 addresses changed.

Then (CHG1, 8 Dec) all 72 again, for a What changed box at the foot of the results and a feed link in the head.
A page with nothing to say has the link and no box. test_medicine_pages_med3.py and
test_ot2_pinned_pages_26_12.py take both pieces out and get the old hashes back (kept in
disease_pages_before_chg1.json and tests/ot2/disease_pages_26_12_before_chg1.json).
Then (CHG1, 8 Dec, the fixes) all 72 again. The Open Targets lines are written when the image
is built, so they are not in this checkout: a proof page has the feed link, and a box only
where a hand correction says something. That box has a second sentence and a taller tap on
All changes. Taking the link and the box out still gives the hashes from before CHG1.
Then (CHG1, 8 Dec, the wording) the 28 addresses of the seven diseases whose box is a hand
correction: acute myeloid leukemia, asthma, cystic fibrosis, depressive disorder, pulmonary
arterial hypertension, rheumatoid arthritis and type 2 diabetes mellitus, all four views.
The first sentence under the title now names Open Targets' lists. The other 44 addresses
are unchanged. Taking the link and the box out still gives the hashes from before CHG1.
"""

import datetime
import json
import pathlib
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import helper as med3_site  # noqa: E402  (tests/med3/helper.py)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import chrome  # noqa: E402  (tests/chrome.py)
import chg2_restore  # noqa: E402  (ticket CHG2: All changes opens the page, undone first)
import da2_restore  # ticket DA2: layout CSS/HTML, undone first (tests/da2_restore.py)
import corr2a_restore, corr3_restore, first1_restore, title1_restore, title3_restore, ui3_restore  # noqa: E402  (the pin is the page with these newer changes undone, as the pin tests read it)

from moonlight import api, disease_page, fetch, ot_copy, trials, version  # noqa: E402

pytestmark = med3_site.MARKS
TODAY = datetime.date(2026, 12, 3)


def test_write_the_pages_as_they_are_today(tmp_path, monkeypatch, no_hidden_trials):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # TR3b: as the check reads them
    cut, pages = med3_site.build_pages(tmp_path)
    monkeypatch.setenv(ot_copy.FILE_ENV, str(cut))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", med3_site.P4.refuse_http)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(pages))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(api, "_today", lambda: TODAY)
    monkeypatch.setattr(version, "FINGERPRINT", med3_site.FIXED_FINGERPRINT)
    site = TestClient(api.app, follow_redirects=False)
    found = {}
    for _disease_id, slug in med3_site.proof_slugs():
        for view in med3_site.VIEWS:
            answer = site.get(f"/disease/{slug}{view}")
            assert answer.status_code == 200
            # CHROME1: the pins are of the page without its header and footer (tests/chrome.py), so a change to the
            # chrome never re-pins them.
            found[f"/disease/{slug}{view}"] = chrome.sha(da2_restore.restore(chg2_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(title1_restore.restore(answer.text))))))))
    med3_site.BEFORE.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    ot_copy.forget()
    api.forget_answers()
