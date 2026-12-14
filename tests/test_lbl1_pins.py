import seo4_restore  # ticket SEO4
"""Ticket LBL1. The disease pages' pins were drawn again. With LBL1's new words put back (tests/lbl1_restore.py:
the two sentences, and the hand note's paragraph out), every one of the 72 pages on each pin set hashes to what it
hashed to before LBL1, kept in tests/med3/disease_pages_before_lbl1.json and
tests/ot2/disease_pages_26_12_before_lbl1.json (the pins on main before this ticket).
The pages that did not change keep their old hash in the new pin files too. No network."""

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
import lbl1_restore
import handnote1_restore  # ticket HANDNOTE1: the newest change, undone first (tests/handnote1_restore.py)
import pytest
import test_ot2_pinned_pages_26_12 as ot2
from test_medicine_pages_med3 import built, site_off  # noqa: F401

helper = ot2.helper
pytestmark = helper.MARKS
HERE = pathlib.Path(__file__).resolve().parent
MED3_OLD = HERE / "med3" / "disease_pages_before_lbl1.json"
MED3_NEW = HERE / "med3" / "disease_pages_before.json"
OT2_OLD = HERE / "ot2" / "disease_pages_26_12_before_lbl1.json"
OT2_NEW = HERE / "ot2" / "disease_pages_26_12.json"


@pytest.fixture(scope="module")
def built_26_12(tmp_path_factory):
    return helper.build_pages(tmp_path_factory.mktemp("lbl1_ot2"), cut_xz=helper.CUT_26_12)


def test_putting_lbl1s_words_back_gives_the_26_09_pins_of_before(site_off, no_hidden_trials, monkeypatch):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    old = json.loads(MED3_OLD.read_text(encoding="utf-8"))
    assert len(old) == 18 * len(helper.VIEWS)
    if os.environ.get("LBL1_RECORD") == "1":
        rec = {}
        for address in old:
            page = site_off.get(address)
            assert page.status_code == 200
            rec[address] = chrome.sha(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(page.text))))))))))))
        MED3_OLD.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        old = rec
    for address, wanted in old.items():
        page = site_off.get(address)
        assert page.status_code == 200
        assert chrome.sha(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(page.text)))))))))))) == wanted, address


def test_putting_lbl1s_words_back_gives_the_26_12_pins_of_before(built_26_12, monkeypatch, no_hidden_trials):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    real = chrome.sha
    monkeypatch.setattr(chrome, "sha", lambda text: real(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(text)))))))))))))
    found = ot2.draw(built_26_12, monkeypatch)
    if os.environ.get("LBL1_RECORD") == "1":
        OT2_OLD.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    assert found == json.loads(OT2_OLD.read_text(encoding="utf-8")) and len(found) == 72


@pytest.mark.parametrize("new,old", [(MED3_NEW, MED3_OLD), (OT2_NEW, OT2_OLD)])
def test_the_new_pin_files_hold_the_same_addresses_and_some_pages_changed(new, old):
    n, o = (json.loads(p.read_text(encoding="utf-8")) for p in (new, old))
    assert sorted(n) == sorted(o) and len(n) == 72
    assert any(n[k] != o[k] for k in n)
