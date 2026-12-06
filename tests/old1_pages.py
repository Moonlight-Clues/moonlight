"""Ticket OLD1. The small saved pages file (fixtures/old1_pages/pages.sqlite, make.py there says how it
was cut from the real 26.09 file) as the old search box reads it.

Since OLD1, /api/search answers from Moonlight's own pages file only. An old test that types words
into the old box gives it this file: old_box() puts these names where api.py keeps the old box's
names (api._old_search) and the pages file (api._pages), built exactly as api.py builds them when the app starts.
"""

import contextlib
import functools
import json
import pathlib
from unittest.mock import patch

from moonlight import api, disease_page, one_search

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES_FILE = ROOT / "fixtures" / "old1_pages" / "pages.sqlite"


@functools.lru_cache(maxsize=1)
def pages() -> disease_page.Pages:
    opened = disease_page.Pages.open(PAGES_FILE)
    assert opened is not None, "fixtures/old1_pages/pages.sqlite is missing: run make.py there"
    return opened


@functools.lru_cache(maxsize=1)
def names() -> one_search.Names:
    measurements = json.loads((ROOT / "moonlight" / "addresses.json").read_text(encoding="utf-8"))["measurements"]
    return one_search.Names.build(pages(), None, None, measurements)


@contextlib.contextmanager
def old_box():
    """The pages file and the old box's names, both from the small saved file, as api.py holds them."""
    with patch.object(api, "_pages", pages()), patch.object(api, "_old_search", names()):
        yield
