"""Ticket T0. The header tagline, without the word "free".

Change 7 wins. The header tagline reads, exactly:

    An open-source explorer of medicines and trials for any disease,
    built from public research data.

The tagline only. Saved files, no network. CHROME1: the tagline is part of the header, so its words are
tests/chrome.py's TAGLINE (the one place the tests know the header); this file checks the page shows them.
"""

import pathlib
import re

from fastapi.testclient import TestClient

import chrome  # ticket CHROME1 (tests/chrome.py)
from moonlight import api

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"

TAGLINE = chrome.TAGLINE


def tagline_of(html):
    """The words inside the header's tagline, and nothing around them."""
    found = re.findall(r'<p class="tagline">(.*?)</p>', html)
    assert len(found) == 1
    return found[0]


def test_the_header_tagline_is_change_7():
    page = PAGE_FILE.read_text(encoding="utf-8")
    assert tagline_of(page) == TAGLINE
    assert "free" not in tagline_of(page).lower()


def test_the_page_a_reader_opens_shows_that_tagline():
    page = TestClient(api.app).get("/").text
    assert tagline_of(page) == TAGLINE
    assert "free" not in tagline_of(page).lower()
