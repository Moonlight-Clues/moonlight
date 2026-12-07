"""Ticket OT2 (MAIN 9, 6 Dec). No medicine address answers 404 after the move to 26.12.

A medicine address is pinned for good (moonlight/medicine_addresses.json). A medicine that had a
page in 26.09 and has none in 26.12 keeps its address:
  - its old id is now a form of a medicine that has a page: 301 to that page;
  - otherwise a short page: its name and "The 26.12 data lists no approval for this medicine."
    (UNSIGNED), noindex, and not in the medicine sitemap.
scripts/build_medicines.py writes those addresses to medicines.sqlite's gone table.

tests/fixtures/medicine_addresses_26_09.json is medicine_addresses.json as it was on 26.09 (before
OT2 pinned the 26.12 medicines). Every one of its addresses must answer 200 or 301 on a site built
from the 26.12 proof cut, except EMP1's empty medicines (approved, nothing to show), which keep
EMP1's 404. Saved files only, no network.
"""

import json
import pathlib
import re
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, disease_page, fetch, medicine_page, ot_copy, trials, version  # noqa: E402

pytestmark = helper.MARKS
MP2 = helper.load_script("build_medicines")
ADDRESSES_26_09 = pathlib.Path(__file__).resolve().parent / "fixtures" / "medicine_addresses_26_09.json"
GONE_LINE = "The 26.12 data lists no approval for this medicine."
SAFETY = ("For learning and research exploration, not medical advice. Never start, stop or change any "
          "medicine without a doctor.")


# ------------------------------------------------------------------ the rule, in the build

def _row(medicine_id, slug, name, page, form_ids=None):
    return {"id": medicine_id, "slug": slug, "name": name, "page": page,
            "form_ids": form_ids or [medicine_id]}


def test_a_pinned_address_with_no_page_is_gone_with_its_name():
    rows = {"CHEMBL1": _row("CHEMBL1", "aspirin", "Aspirin", "full"),
            "CHEMBL2": _row("CHEMBL2", "oldmed", "Oldmed", "")}
    gone = MP2.gone_rows({"CHEMBL1": "aspirin", "CHEMBL2": "oldmed", "CHEMBL3": "lostmed"}, rows,
                         names={"CHEMBL3": "Lostmed"})
    assert gone == {"oldmed": {"medicine_id": "CHEMBL2", "name": "Oldmed", "to_slug": None},
                    "lostmed": {"medicine_id": "CHEMBL3", "name": "Lostmed", "to_slug": None}}


def test_an_old_id_that_is_now_a_form_of_a_medicine_with_a_page_goes_there():
    rows = {"CHEMBL1": _row("CHEMBL1", "dexamethasone", "Dexamethasone", "full", ["CHEMBL1", "CHEMBL9"])}
    gone = MP2.gone_rows({"CHEMBL1": "dexamethasone", "CHEMBL9": "dexamethasone-phosphate"}, rows, names={})
    assert gone == {"dexamethasone-phosphate": {"medicine_id": "CHEMBL9", "name": "", "to_slug": "dexamethasone"}}


def test_an_emp1_empty_medicine_is_not_gone_it_keeps_emp1s_404():
    rows = {"CHEMBL6": dict(_row("CHEMBL6", "emptymed", "Emptymed", ""), approved_anywhere=1)}
    assert MP2.gone_rows({"CHEMBL6": "emptymed"}, rows, names={}) == {}


def test_a_short_page_withdrawn_medicine_is_not_gone():
    rows = {"CHEMBL5": _row("CHEMBL5", "withdrawnmed", "Withdrawnmed", "short")}
    assert MP2.gone_rows({"CHEMBL5": "withdrawnmed"}, rows, names={}) == {}


def test_a_file_built_before_ot2_still_opens_and_has_nothing_gone(tmp_path):
    path = tmp_path / "old.sqlite"
    lite = sqlite3.connect(path)
    lite.executescript(MP2.SCHEMA.replace(MP2.GONE_SCHEMA, ""))
    lite.execute("insert into build values ('release', '26.09')")
    lite.commit()
    lite.close()
    medicines = medicine_page.Medicines.open(path)
    assert medicines is not None
    assert medicines.gone("anything") is None


# ------------------------------------------------------------------ the site, from the 26.12 proof cut

@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("ot2_lost")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, cut_xz=helper.CUT_26_12, clue_links=links)
    out = folder / "medicines.sqlite"
    MP2.build(pages, cut, out, log=lambda line: None, clue_links=links,
              facts=MP2.DEFAULT_FACTS, addresses=MP2.DEFAULT_ADDRESSES)
    return {"cut": cut, "pages": pages, "medicines": out}


@pytest.fixture
def site(built, monkeypatch):
    monkeypatch.setenv(ot_copy.FILE_ENV, str(built["cut"]))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", helper.P4.refuse_http)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(built["pages"]))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    medicines = medicine_page.Medicines.open(built["medicines"])
    monkeypatch.setattr(api, "_medicines", medicines)
    monkeypatch.setattr(api, "_medicine_index", medicine_page.index_of(medicines))
    monkeypatch.setenv("MEDICINE_PAGES_ENABLED", "1")
    yield TestClient(api.app, follow_redirects=False), medicines
    ot_copy.forget()
    api.forget_answers()


def _old_addresses():
    return json.loads(ADDRESSES_26_09.read_text(encoding="utf-8"))["slugs"]


def _emp1_empty(built):
    """EMP1's empty medicines on this site: approved, nothing to show, so they answer 404 (EMP1's rule)."""
    lite = sqlite3.connect(built["medicines"])
    try:
        return {slug for (slug,) in lite.execute(
            "select slug from medicine where page = '' and approved_anywhere = 1")}
    finally:
        lite.close()


def test_every_26_09_medicine_address_answers_200_or_a_redirect(site, built):
    """Every one, except EMP1's empty medicines (approved, nothing to show), which answer 404 as EMP1 rules.
    On this small site (18 diseases) many approved medicines have nothing to show; the full 26.12 build's
    numbers are in docs/OT2_26_12_move.md."""
    client, _medicines = site
    old = _old_addresses()
    assert len(old) == 4313
    emp1 = _emp1_empty(built)
    answers = {}
    for slug in sorted(set(old.values())):
        answer = client.get(f"/medicine/{slug}")
        answers[slug] = answer.status_code
        if answer.status_code in (301, 302):
            target = answer.headers["location"]
            assert target.startswith("/medicine/"), slug
            assert client.get(target).status_code == 200, (slug, target)
    assert {s: code for s, code in answers.items() if code not in (200, 301, 302) and s not in emp1} == {}
    assert all(answers[s] == 404 for s in emp1 if s in answers)
    assert sum(1 for code in answers.values() if code == 200) > len(emp1)  # the short pages are most of them


def _a_gone_address(medicines):
    for slug in sorted(set(_old_addresses().values())):
        found = medicines.gone(slug)
        if found and not found["to_slug"] and found["name"]:
            return slug, found
    raise AssertionError("no lost medicine in the 26.12 proof site")


def test_a_lost_medicine_keeps_a_short_noindex_page_with_its_name_and_the_line(site):
    client, medicines = site
    slug, found = _a_gone_address(medicines)
    page = client.get(f"/medicine/{slug}")
    assert page.status_code == 200
    text = page.text
    assert GONE_LINE in text
    assert re.search(r'<meta name="robots" content="noindex', text)
    assert re.search(rf"<h1[^>]*>{re.escape(found['name'])}</h1>", text)
    assert SAFETY in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))


def test_its_old_chembl_id_goes_to_that_page(site):
    client, medicines = site
    slug, found = _a_gone_address(medicines)
    answer = client.get(f"/medicine/{found['medicine_id'].lower()}")
    assert answer.status_code == 302  # MAIN 9: 302 until MOVED_ADDRESSES_PERMANENT is on
    assert answer.headers["location"] == f"/medicine/{slug}"


def test_a_lost_medicine_is_not_in_the_medicine_sitemap_or_the_index(site):
    client, medicines = site
    slug, _found = _a_gone_address(medicines)
    sitemap = medicine_page.sitemap_text(medicines)
    assert f"/medicine/{slug}<" not in sitemap
    assert all(row["slug"] != slug for row in medicine_page.listed_rows(medicines))


def test_an_address_no_medicine_ever_had_is_still_not_found(site):
    client, _medicines = site
    assert client.get("/medicine/no-such-medicine-anywhere").status_code == 404
