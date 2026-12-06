"""Ticket NAME1. Proof that the plain names are the only change to the 18 proof disease pages.

tests/med3/disease_pages_before.json is re-recorded for NAME1 (48 of its 72 addresses change). Here
every page is drawn again with NAME1's names put back into the page's own saved cards (each card
NAME1 renamed gets its database name back, nothing else: name1_back.names_back_to_before), and it
must then hash to what it hashed to before NAME1: tests/med3/disease_pages_before_name1.json (the
old pins, kept as they were). A Forms line that NAME1 hides (ticket G15: the one form is now the
card's own name) comes back the same way, because it is drawn from the card. Saved files only, no
network (the same site as MED3's byte-for-byte test).
"""

import json
import pathlib

import pytest

import test_medicine_pages_med3 as med3
from name1_back import names_back_to_before
from test_medicine_pages_med3 import built, site_off  # noqa: F401  (fixtures)
from moonlight import disease_page

helper = med3.helper
pytestmark = med3.pytestmark
OLD_PINS = pathlib.Path(__file__).resolve().parent / "med3" / "disease_pages_before_name1.json"


@pytest.fixture
def names_back(monkeypatch):
    """Every disease page row as read from pages.sqlite, with NAME1's names put back."""
    drawn = disease_page.Pages.by_slug
    monkeypatch.setattr(disease_page.Pages, "by_slug",
                        lambda self, slug: names_back_to_before(drawn(self, slug)))


def test_with_the_names_put_back_every_page_hashes_as_before_name1(site_off, no_hidden_trials, names_back):
    old = json.loads(OLD_PINS.read_text(encoding="utf-8"))
    assert len(old) == 18 * len(helper.VIEWS)
    for address, wanted in old.items():
        page = site_off.get(address)
        assert page.status_code == 200
        assert helper.sha(page.text) == wanted, address


def test_the_re_recorded_pins_differ_where_a_renamed_medicine_is_on_the_page(site_off, no_hidden_trials):
    old = json.loads(OLD_PINS.read_text(encoding="utf-8"))
    new = json.loads(helper.BEFORE.read_text(encoding="utf-8"))
    assert set(old) == set(new)
    for address in old:
        page = site_off.get(address).text
        has_one = any(f'data-slot="medicine-name">{change["name"]}<' in page
                      for change in names_back_to_before.__globals__["RENAMED"].values())
        assert (old[address] != new[address]) == has_one, address
