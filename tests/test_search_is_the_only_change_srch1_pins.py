"""Ticket SRCH1. The same proof for the two other sets of pinned pages: OT2's 26.12 disease pages
(tests/ot2/disease_pages_26_12.json) and 3D1's four protein pages (tests/3d1/protein_pages_before.json).
SRCH1's three pieces are in the header's CSS, part of the chrome (tests/chrome.py). Each page drawn now, without its
chrome (tests/chrome.py's sha(), as CHROME1 re-recorded them), must hash to the pins as they were before SRCH1, kept
in tests/ot2/disease_pages_26_12_before_srch1.json and tests/3d1/protein_pages_before_srch1.json. Saved files only,
no network."""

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
import lbl1_restore  # ticket LBL1: the newest change, undone first
import seo4_restore  # ticket SEO4: undo newest first
import handnote1_restore  # ticket HANDNOTE1: the newest change, undone first (tests/handnote1_restore.py)
import test_ot2_pinned_pages_26_12 as ot2
import test_seo2 as seo2
import test_share_share1 as share1  # SHARE1: the button is the newest piece of the page, taken out first
import test_shape3d_3d1 as shape3d_test
import pytest
from test_protein_pages_pp2 import built  # noqa: F401  (fixture: 3D1's small site)
from test_shape3d_3d1 import pages  # noqa: F401  (fixture: its four protein pages)

helper = ot2.helper
pytestmark = helper.MARKS
HERE = pathlib.Path(__file__).resolve().parent
OT2_OLD = HERE / "ot2" / "disease_pages_26_12_before_srch1.json"
P3D_OLD = HERE / "3d1" / "protein_pages_before_srch1.json"


@pytest.fixture(scope="module")
def built_26_12(tmp_path_factory):
    return helper.build_pages(tmp_path_factory.mktemp("srch1_ot2"), cut_xz=helper.CUT_26_12)


def test_without_the_chrome_ot2s_26_12_pages_hash_as_before_srch1(built_26_12, monkeypatch, no_hidden_trials):
    """OT2's pin test hashes each page it draws without its chrome (tests/chrome.py's sha())."""
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    sha = chrome.sha
    monkeypatch.setattr(chrome, "sha", lambda text: sha(seo2.without_seo2(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(text)))))))))))))))
    found = ot2.draw(built_26_12, monkeypatch)
    if os.environ.get("SEO4_PIN_RECORD") == "1":
        OT2_OLD.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    assert found == json.loads(OT2_OLD.read_text(encoding="utf-8")) and len(found) == 72


def test_without_the_chrome_3d1s_protein_pages_hash_as_before_srch1(pages):
    old = json.loads(P3D_OLD.read_text(encoding="utf-8"))
    assert len(old) == 4
    found = {}
    for address in old:
        page = seo2.without_seo2(share1.without_share(da2_restore.restore(chg2_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(seo4_restore.restore(handnote1_restore.restore(pages["pages"][address])))))))))  # UI3 first, then FIRST1: its CSS rule
        if address == "/protein/nr3c1":
            page = shape3d_test.without_3d(page)
        found[address] = chrome.sha(page)
    if os.environ.get("SEO4_PIN_RECORD") == "1":
        P3D_OLD.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for address, wanted in old.items():
        assert found[address] == wanted, address
