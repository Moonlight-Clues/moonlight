"""Ticket SHARE1. Taking the Share button back out gives SEO2's pin, and nothing else.

Pins are tests/chrome.py's sha(): the page without its header and footer, plus the facts the chrome was
drawn with. SEO2 (main at f198424ba0fed23ad39862954cc3d581ff9300b4) re-recorded the same pages. Those
pins are kept beside the Share re-recording:
  tests/med3/disease_pages_before_share1.json
  tests/ot2/disease_pages_26_12_before_share1.json
  tests/3d1/protein_pages_before_share1.json
For every re-pinned page, tests/chrome.py sha() of the page with the Share button, its CSS and its
script taken out equals that SEO2 pin.

SEO2b drops the wider-group clause from a long disease description. That clause is put back from the
tile on the page before the hash, so this test still checks the Share button against SEO2's pin.
Saved files only, no network.
"""

import json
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
import pytest
import test_ot2_pinned_pages_26_12 as ot2
import test_protein_pages_pp2 as pp2
import test_seo2 as seo2
import test_shape3d_3d1 as shape3d_test
import test_share_share1 as share1
from test_medicine_pages_med3 import built, site_off  # noqa: F401

helper = ot2.helper
pytestmark = helper.MARKS
HERE = pathlib.Path(__file__).resolve().parent
MED3_OLD = HERE / "med3" / "disease_pages_before_share1.json"
OT2_OLD = HERE / "ot2" / "disease_pages_26_12_before_share1.json"
P3D_OLD = HERE / "3d1" / "protein_pages_before_share1.json"


@pytest.fixture(scope="module")
def built_26_12(tmp_path_factory):
    return helper.build_pages(tmp_path_factory.mktemp("share1_ot2"), cut_xz=helper.CUT_26_12)


def test_taking_out_share_gives_back_the_26_09_disease_pins(site_off, no_hidden_trials, monkeypatch):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    old = json.loads(MED3_OLD.read_text(encoding="utf-8"))
    assert len(old) == 18 * len(helper.VIEWS)
    for address, wanted in old.items():
        page = site_off.get(address)
        assert page.status_code == 200
        assert chrome.sha(seo2.restore_wider_clause(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(page.text)))))))))))) == wanted, address


def test_taking_out_share_gives_back_the_26_12_disease_pins(built_26_12, monkeypatch, no_hidden_trials):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    real = chrome.sha
    monkeypatch.setattr(chrome, "sha", lambda text: real(seo2.restore_wider_clause(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(text)))))))))))))
    found = ot2.draw(built_26_12, monkeypatch)
    assert found == json.loads(OT2_OLD.read_text(encoding="utf-8")) and len(found) == 72


def _protein_site(folder):
    """The same small site test_shape3d_3d1's pages fixture draws from."""
    folder = pathlib.Path(folder)
    links = folder / "clue_links.jsonl"
    cut, pages = pp2.helper.build_pages(folder, clue_links=links)
    medicines = folder / "medicines.sqlite"
    pp2.MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
                  facts=pp2.FACTS_26_09, addresses=pp2.MP2.DEFAULT_ADDRESSES)
    proteins = folder / "proteins.sqlite"
    pp2.PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "folder": folder}


def test_taking_out_share_gives_back_the_26_09_disease_pins(site_off, no_hidden_trials, monkeypatch):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    old = json.loads(MED3_OLD.read_text(encoding="utf-8"))
    assert len(old) == 18 * len(helper.VIEWS)
    for address, wanted in old.items():
        page = site_off.get(address)
        assert page.status_code == 200
        assert chrome.sha(seo2.restore_wider_clause(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(page.text)))))))))))) == wanted, address


def test_taking_out_share_gives_back_the_26_12_disease_pins(built_26_12, monkeypatch, no_hidden_trials):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    real = chrome.sha
    monkeypatch.setattr(chrome, "sha", lambda text: real(seo2.restore_wider_clause(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(text)))))))))))))
    found = ot2.draw(built_26_12, monkeypatch)
    assert found == json.loads(OT2_OLD.read_text(encoding="utf-8")) and len(found) == 72


def _protein_site(folder):
    """The same small site test_shape3d_3d1's pages fixture draws from."""
    folder = pathlib.Path(folder)
    links = folder / "clue_links.jsonl"
    cut, pages = pp2.helper.build_pages(folder, clue_links=links)
    medicines = folder / "medicines.sqlite"
    pp2.MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
                  facts=pp2.FACTS_26_09, addresses=pp2.MP2.DEFAULT_ADDRESSES)
    proteins = folder / "proteins.sqlite"
    pp2.PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "folder": folder}


UI3_PRINT_NEW = ('var prints=document.querySelectorAll("#print-page,#print-page-foot");\n'
                 'for(var pb=0;pb<prints.length;pb++){prints[pb].hidden=false;'
                 'prints[pb].addEventListener("click",function(){window.print()})}')
UI3_PRINT_OLD = ('var print=byId("print-page");\n'
                 'if(print){print.hidden=false;print.addEventListener("click",function(){window.print()})}')


def test_taking_out_share_gives_back_the_protein_pins(tmp_path_factory):
    old = json.loads(P3D_OLD.read_text(encoding="utf-8"))
    assert len(old) == 4
    folder = tmp_path_factory.mktemp("share1-protein")
    site = _protein_site(folder)
    with pytest.MonkeyPatch.context() as mp:
        drawn = shape3d_test.BEFORE.draw(site, mp, folder)
    for address, wanted in old.items():
        page = share1.without_share(da2_restore.restore(chg2_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(drawn[address]))))))  # UI3 (first), then FIRST1: its CSS rule
        if address == "/protein/nr3c1":
            page = shape3d_test.without_3d(page)
        assert chrome.sha(page) == wanted, address
