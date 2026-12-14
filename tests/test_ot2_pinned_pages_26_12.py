"""Ticket OT2. The pinned disease pages, drawn from Open Targets 26.12.

tests/med3/disease_pages_before.json pins the 72 addresses of the 18 proof
diseases drawn from the 26.09 proof cut; every test of the code's behaviour
keeps using that cut, unchanged. tests/ot2/disease_pages_26_12.json pins the
same 72 addresses drawn the same way from the 26.12 proof cut
(tests/fixtures/pages_p4/proof_cut_26_12.sqlite.xz, made by
scripts/build_pages.py cut from the 26.12 copy). docs/OT2_26_12_move.md gives
the difference between the two, page by page, by reason.

SEO2 (8 Dec) re-recorded all 72. Every address gains og:url, og:type and og:site_name.
Two diseases also change the meta description, on all four views (8 addresses): fragile X
syndrome and sclerosing cholangitis. Heritable pulmonary arterial hypertension is unlisted
on this cut, so it keeps no description. tests/test_seo2.py takes SEO2 back out and gets
the old hashes (kept in disease_pages_26_12_before_seo2.json).
SHARE1 (8 Dec) re-recorded all 72 again on top of those SEO2 pins, still with tests/chrome.py's
sha(), because the Share button sits in the page. tests/test_share_share1_pins.py takes the
button, its CSS and its script out and gets these SEO2 pins back (kept in
disease_pages_26_12_before_share1.json, the pins on main at f198424b).

SEO2b (8 Dec) re-recorded sclerosing cholangitis's four views. Its description was over 155
characters, so the wider-group clause is left out. Putting that clause back gives the SHARE1
hash. The other 68 addresses are unchanged, fragile X syndrome among them.

LBL1 (9 Dec) re-recorded all 72 again: the wider-group sentence and the withdrawal line have new words, and two hand
notes (card_notes.json) sit on cards. tests/test_lbl1_pins.py puts the old words back (tests/lbl1_restore.py)
and gets the pins that were on main before back (kept in disease_pages_26_12_before_lbl1.json). 60 of the 72 addresses changed.

CHG1's fixes (8 Dec) re-recorded all 72 again. The Open Targets lines are written when the
image is built, so they are not in this checkout: a proof page has the feed link, and a box
only where a hand correction says something. That box has a second sentence and a taller tap
on All changes. Taking the link and the box out still gives the hashes from before CHG1
(kept in disease_pages_26_12_before_chg1.json).

CHG1's wording (8 Dec) re-recorded the 28 addresses of the seven diseases whose box is a hand
correction. The first sentence under the title now names Open Targets' lists. The other 44
addresses are unchanged. Taking the link and the box out still gives the hashes from before CHG1.

Re-record (after a change that is meant to move these pages):

    OT2_RECORD=1 python -m pytest tests/test_ot2_pinned_pages_26_12.py -q -p no:cacheprovider

No network.
"""

import json
import os
import pathlib
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import chrome  # noqa: E402  (tests/chrome.py: the pins hash each page without its header and footer)
import chg2_restore  # ticket CHG2: All changes opens the page, undone first (tests/chg2_restore.py)
import da2_restore  # ticket DA2: layout CSS/HTML, undone first (tests/da2_restore.py)
import corr3_restore  # ticket CORR3: the newest change, undone first
import title1_restore  # ticket TITLE1: the newest change, undone first
import corr2a_restore  # ticket CORR2a: put back the old Source record links
import title3_restore  # ticket TITLE3/TITLE4: the newest change, undone first (tests/title3_restore.py)
import first1_restore  # noqa: E402  (ticket FIRST1: tests/first1_restore.py)
import ui3_restore  # ticket UI3: the newest change, undone first (tests/ui3_restore.py)
import seo4_restore  # ticket SEO4: undo newest first
import handnote1_restore  # ticket HANDNOTE1: the newest change, undone first (tests/handnote1_restore.py)

from moonlight import api, disease_page, fetch, ot_copy, trials, version  # noqa: E402

pytestmark = helper.MARKS
PINS = pathlib.Path(__file__).resolve().parent / "ot2" / "disease_pages_26_12.json"
TODAY = __import__("datetime").date(2026, 12, 3)  # the same day the 26.09 pins are drawn on


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    return helper.build_pages(tmp_path_factory.mktemp("ot2"), cut_xz=helper.CUT_26_12)


def draw(built, monkeypatch, alter=None):
    cut, pages = built
    monkeypatch.setenv(ot_copy.FILE_ENV, str(cut))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", helper.P4.refuse_http)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(pages))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(api, "_today", lambda: TODAY)
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    site = TestClient(api.app, follow_redirects=False)
    found = {}
    try:
        for _disease_id, slug in helper.proof_slugs():
            for view in helper.VIEWS:
                answer = site.get(f"/disease/{slug}{view}")
                assert answer.status_code == 200, slug
                text = alter(answer.text) if alter else answer.text
                found[f"/disease/{slug}{view}"] = chrome.sha(text)  # CHROME1
    finally:
        ot_copy.forget()
        api.forget_answers()
    return found


def test_every_pinned_page_on_26_12_is_drawn_as_pinned(built, monkeypatch, no_hidden_trials):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    real = chrome.sha
    monkeypatch.setattr(chrome, "sha", lambda text: real(da2_restore.restore(chg2_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(title1_restore.restore(handnote1_restore.restore(text))))))))))
    found = draw(built, monkeypatch)
    if os.environ.get("OT2_RECORD") == "1":
        PINS.parent.mkdir(parents=True, exist_ok=True)
        PINS.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    pins = json.loads(PINS.read_text(encoding="utf-8"))
    assert len(pins) == 18 * len(helper.VIEWS)
    assert sorted(pins) == sorted(json.loads(helper.BEFORE.read_text(encoding="utf-8")))  # the same 72 addresses
    assert found == pins


def test_chg1_taking_out_the_box_and_the_link_restores_the_26_12_pins(built, monkeypatch, no_hidden_trials):
    """Ticket CHG1. The same 72 addresses, with the feed link and the box taken out, match the pins from before it."""
    import chg1_pages
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # the same undo steps as the pin test above; CHG1 is the newest, so its pieces come out first
    real = chrome.sha
    monkeypatch.setattr(chrome, "sha", lambda text: real(da2_restore.restore(chg2_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(text)))))))))))
    found = draw(built, monkeypatch, alter=chg1_pages.without_what_changed)
    raw = draw(built, monkeypatch)
    chg1_path = pathlib.Path(__file__).resolve().parent / "ot2" / "disease_pages_26_12_before_chg1.json"
    if os.environ.get("OT2_CHG1_RECORD") == "1":
        chg1_path.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    old = json.loads(chg1_path.read_text())
    assert len(old) == 18 * len(helper.VIEWS)
    assert found == old
    assert raw != old
