"""Ticket HP-1. Save every page type as an .html file, so main's pages and HP-1's can be compared line by line.

    HP1_OUT=<folder> python -m pytest tests/hp1/dump_pages.py -q -p no:cacheprovider

Run it once on main and once on the branch, then:

    python tests/hp1/page_diffs.py <main folder> <branch folder>

Every page is drawn by the real app (FastAPI's TestClient) from saved files only: MED3's 18 proof diseases
(72 addresses), the indexes and their letter and search pages, the medicine pages, /search, /corrections, the
home page and the small pages. The build line is fixed to one value. Each switch (MEDICINE_PAGES_ENABLED,
ONE_SEARCH_ENABLED, GUIDE_PAGE_ENABLED) is drawn off and on where it changes the page. No network.
"""

import datetime
import os
import pathlib
import sys
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "med3"))
sys.path.insert(0, str(HERE.parent))
import helper  # noqa: E402  (tests/med3/helper.py)
import test_one_search_hp3 as hp3  # noqa: E402  (its small_names)

from moonlight import api, disease_index, disease_page, fetch, medicine_page, ot_copy, trials, version  # noqa: E402

pytestmark = helper.MARKS
TODAY = datetime.date(2026, 12, 3)
MP2 = helper.load_script("build_medicines")
SWITCHES = ("MEDICINE_PAGES_ENABLED", "ONE_SEARCH_ENABLED", "GUIDE_PAGE_ENABLED")


def _name(address, switches):
    flat = address.strip("/").replace("/", "__").replace("?", "_q_").replace("&", "_").replace("=", "-") or "home"
    return f"{flat}{'__' + '+'.join(s.split('_')[0].lower() for s in switches) if switches else ''}.html"


def test_dump_every_page_type(tmp_path, monkeypatch):
    out = pathlib.Path(os.environ["HP1_OUT"])
    out.mkdir(parents=True, exist_ok=True)
    links = tmp_path / "clue_links.jsonl"
    cut, pages = helper.build_pages(tmp_path, clue_links=links)
    medicines_file = tmp_path / "medicines.sqlite"
    MP2.build(pages, cut, medicines_file, log=lambda line: None, clue_links=links,
              facts=pathlib.Path(__file__).resolve().parent.parent / "fixtures" / "medicine_facts_26_09.json", addresses=MP2.DEFAULT_ADDRESSES)
    monkeypatch.setenv(ot_copy.FILE_ENV, str(cut))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", helper.P4.refuse_http)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(pages))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(api, "_today", lambda: TODAY)
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    medicines = medicine_page.Medicines.open(medicines_file)
    monkeypatch.setattr(api, "_medicines", medicines)
    monkeypatch.setattr(api, "_medicine_index", medicine_page.index_of(medicines))
    monkeypatch.setattr(api, "_one_search", hp3.small_names())
    monkeypatch.setattr(api, "_corrections_page", None)
    monkeypatch.setattr(api, "_index", disease_index.Index([
        {"slug": slug, "name": slug.replace("-", " ").capitalize(), "also_called": []} for _id, slug in helper.proof_slugs()],
        release="26.09"))
    site = TestClient(api.app, follow_redirects=False)

    disease_addresses = [f"/disease/{slug}{view}" for _id, slug in helper.proof_slugs() for view in helper.VIEWS]
    some_medicines = sorted(row["slug"] for row in medicines.listed())[:6]
    plain = ["/", "/?guide=1", "/diseases", "/diseases/a", "/diseases/c", "/diseases/search?q=asthma", "/diseases/search",
             "/corrections", "/disease/no-such-disease"] + disease_addresses
    med = ["/medicines", "/medicines/s", "/medicines/search?q=sil", "/medicine/sildenafil",
           "/medicine/sildenafil?tab=trials", "/medicine/no-such-medicine"] + [f"/medicine/{s}" for s in some_medicines]
    found = ["/search?q=insulin", "/search", "/search?q=zzzz"]
    plans = [((), plain), (("MEDICINE_PAGES_ENABLED",), ["/", "/diseases"] + med),
             (("ONE_SEARCH_ENABLED",), ["/", "/diseases", disease_addresses[0], "/corrections"] + found),
             (("GUIDE_PAGE_ENABLED",), ["/", "/diseases", disease_addresses[0], "/corrections"]),
             (SWITCHES, ["/", "/diseases", disease_addresses[0], "/corrections"] + med[:4] + found[:1])]
    for switches, addresses in plans:
        for name in SWITCHES:
            if name in switches:
                monkeypatch.setenv(name, "1")
            else:
                monkeypatch.delenv(name, raising=False)
        api.forget_answers()
        for address in addresses:
            answer = site.get(address)
            assert answer.status_code in (200, 404), (address, answer.status_code)
            (out / _name(address, switches)).write_text(answer.text, encoding="utf-8")
    ot_copy.forget()
    api.forget_answers()
