"""Ticket NAME1. Proof that the plain names are the only change to the 18 proof disease pages.

tests/med3/disease_pages_before.json is re-recorded for NAME1 (48 of its 72 addresses change). Here
every page is drawn again with NAME1's names put back into the page's own saved cards (each card
NAME1 renamed gets its database name back, nothing else: name1_back.names_back_to_before), and it
must then hash to what it hashed to before NAME1: tests/med3/disease_pages_before_name1.json (the
old pins, kept as they were; CHROME1 re-recorded them without the header and footer, tests/chrome.py's
sha(), after the old proof still gave every old hash). A Forms line that NAME1 hides (ticket G15: the one form is now the
card's own name) comes back the same way, because it is drawn from the card. MAIN 9 also takes the
database name out of every forms list the site shows (medicine_names.shown_forms); which forms a
saved card held cannot be read back from the card, so the proof site is built, and drawn, with that
one function giving every form back (site_before). Saved files only, no network (the same site as
MED3's byte-for-byte test).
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
from name1_back import names_back_to_before
from test_medicine_pages_med3 import built, site_off  # noqa: F401  (fixtures)
from moonlight import api, disease_page, medicine_names, ot_copy

helper = med3.helper
pytestmark = med3.pytestmark
OLD_PINS = pathlib.Path(__file__).resolve().parent / "med3" / "disease_pages_before_name1.json"


def _every_form(_medicine_id, forms):
    return list(forms or [])


@pytest.fixture(scope="module")
def built_before(tmp_path_factory):
    """MED3's site, built with MAIN 9's forms rule switched off (every form kept)."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(medicine_names, "shown_forms", _every_form)
        folder = tmp_path_factory.mktemp("name1_before")
        links = folder / "clue_links.jsonl"
        cut, pages = helper.build_pages(folder, clue_links=links)
        out = folder / "medicines.sqlite"
        med3.MP2.build(pages, cut, out, log=lambda line: None, clue_links=links,
                       facts=med3.FACTS_26_09, addresses=med3.MP2.DEFAULT_ADDRESSES)  # OT2: the 26.09 cut's facts
    return {"cut": cut, "pages": pages, "medicines": out, "links": links}


@pytest.fixture
def site_before(built_before, monkeypatch):
    """That site, drawn with the forms rule still off."""
    monkeypatch.setattr(medicine_names, "shown_forms", _every_form)
    yield med3._client(built_before, monkeypatch, on=False)
    ot_copy.forget()
    api.forget_answers()


@pytest.fixture
def names_back(monkeypatch):
    """Every disease page row as read from pages.sqlite, with NAME1's names put back."""
    drawn = disease_page.Pages.by_slug
    monkeypatch.setattr(disease_page.Pages, "by_slug",
                        lambda self, slug: names_back_to_before(drawn(self, slug)))


def test_with_the_names_put_back_every_page_hashes_as_before_name1(site_before, no_hidden_trials, names_back, monkeypatch):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    old = json.loads(OLD_PINS.read_text(encoding="utf-8"))
    assert len(old) == 18 * len(helper.VIEWS)
    if os.environ.get("SEO4_PIN_RECORD") == "1":
        rec = {}
        for address in old:
            page = site_before.get(address)
            assert page.status_code == 200
            rec[address] = chrome.sha(prt3.without_clean_print(seo2.without_seo2(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(page.text)))))))))))))))
        OLD_PINS.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        old = rec
    for address, wanted in old.items():
        page = site_before.get(address)
        assert page.status_code == 200
        # PRT3 (6 Dec) re-pinned the same pages on top of NAME1: its pieces are taken out first
        # (tests/test_clean_print_is_the_only_change_prt3.py proves they are its only change).
        # CHROME1: the header and footer are left out of the pin. SEO2 and the Share button
        # are taken out first, so the pin stays the page from before NAME1.
        assert chrome.sha(prt3.without_clean_print(seo2.without_seo2(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(page.text))))))))))))))) == wanted, address


def test_the_re_recorded_pins_differ_where_a_renamed_medicine_is_on_the_page(site_off, no_hidden_trials):
    old = json.loads(OLD_PINS.read_text(encoding="utf-8"))
    # NAME1's re-recorded pins: since PRT3 re-pinned on top of them, kept in disease_pages_before_prt3.json.
    new = json.loads((OLD_PINS.parent / "disease_pages_before_prt3.json").read_text(encoding="utf-8"))
    assert set(old) == set(new)
    for address in old:
        page = site_off.get(address).text
        has_one = any(f'data-slot="medicine-name">{change["name"]}<' in page
                      for change in names_back_to_before.__globals__["RENAMED"].values())
        assert (old[address] != new[address]) == has_one, address
