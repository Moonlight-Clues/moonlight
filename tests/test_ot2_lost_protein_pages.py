"""Ticket OT2 (MAIN 9, 6 Dec). No protein address answers 404 after the move to 26.12.

A protein address is pinned for good (moonlight/protein_addresses.json). A protein that had a page
in 26.09 and has none in 26.12 keeps a short page at its address: its symbol and name, and
"The 26.12 data links this protein to no page on Moonlight." (UNSIGNED), noindex, not in the
protein sitemap. Its Open Targets id goes there too. scripts/build_proteins.py writes those
addresses to proteins.sqlite's gone table.

tests/fixtures/protein_addresses_26_09.json is protein_addresses.json as it was on 26.09. Every one
of its addresses must answer 200 or a redirect on a site built from the 26.12 proof cut. Saved files
only, no network.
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

from moonlight import api, disease_page, fetch, medicine_page, ot_copy, protein_page, protein_shape, trials, version  # noqa: E402

pytestmark = helper.MARKS
MP2 = helper.load_script("build_medicines")
PP1 = helper.load_script("build_proteins")
ADDRESSES_26_09 = pathlib.Path(__file__).resolve().parent / "fixtures" / "protein_addresses_26_09.json"
GONE_LINE = "The 26.12 data links this protein to no page on Moonlight."
SAFETY = ("For learning and research exploration, not medical advice. Never start, stop or change any "
          "medicine without a doctor.")


# ------------------------------------------------------------------ the rule, in the build

def test_a_pinned_protein_with_no_row_is_gone_with_its_symbol_and_name():
    rows = {"ENSG1": {"id": "ENSG1", "slug": "abc1"}}
    targets = {"ENSG2": {"symbol": "XYZ2", "name": "xyz protein 2"}}
    gone = PP1.gone_rows({"ENSG1": "abc1", "ENSG2": "xyz2", "ENSG3": "lost3"}, rows, targets)
    assert gone == {"xyz2": {"protein_id": "ENSG2", "symbol": "XYZ2", "name": "xyz protein 2"},
                    "lost3": {"protein_id": "ENSG3", "symbol": "", "name": ""}}


def test_a_file_built_before_ot2_still_opens_and_has_nothing_gone(tmp_path):
    path = tmp_path / "old.sqlite"
    lite = sqlite3.connect(path)
    lite.executescript(PP1.SCHEMA.replace(PP1.GONE_SCHEMA, ""))
    lite.commit()
    lite.close()
    proteins = protein_page.Proteins.open(path)
    assert proteins is not None
    assert proteins.gone("anything") is None


# ------------------------------------------------------------------ the site, from the 26.12 proof cut

@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("ot2_lost_proteins")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, cut_xz=helper.CUT_26_12, clue_links=links)
    medicines = folder / "medicines.sqlite"
    MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
              facts=MP2.DEFAULT_FACTS, addresses=MP2.DEFAULT_ADDRESSES)
    proteins = folder / "proteins.sqlite"
    PP1.build(pages, medicines, cut, proteins, log=lambda line: None, addresses=PP1.DEFAULT_ADDRESSES)
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "folder": folder}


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
    proteins = protein_page.Proteins.open(built["proteins"])
    monkeypatch.setattr(api, "_proteins", proteins)
    monkeypatch.setattr(api, "_protein_medicines", medicines)
    monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(built["folder"] / "no_shape_ids.json"))
    monkeypatch.setenv(protein_shape.SETTING, "1")
    monkeypatch.setenv(api.MEDICINE_PAGES_SETTING, "1")
    monkeypatch.delenv(api.MOVED_PERMANENT_SETTING, raising=False)
    yield TestClient(api.app, follow_redirects=False), proteins
    ot_copy.forget()
    api.forget_answers()


def _old_addresses():
    return json.loads(ADDRESSES_26_09.read_text(encoding="utf-8"))["slugs"]


def test_every_26_09_protein_address_answers_200_or_a_redirect(site):
    client, _proteins = site
    old = _old_addresses()
    assert len(old) == 13288
    bad = {}
    for slug in sorted(set(old.values())):
        answer = client.get(f"/protein/{slug}")
        if answer.status_code in (301, 302):
            target = answer.headers["location"]
            if not (target.startswith("/protein/") and client.get(target).status_code == 200):
                bad[slug] = (answer.status_code, target)
        elif answer.status_code != 200:
            bad[slug] = answer.status_code
    assert bad == {}


def _a_gone_address(proteins):
    for slug in sorted(set(_old_addresses().values())):
        found = proteins.gone(slug)
        if found and found["symbol"] and found["name"]:
            return slug, found
    raise AssertionError("no lost protein in the 26.12 proof site")


def test_a_lost_protein_keeps_a_short_noindex_page_with_its_symbol_name_and_the_line(site):
    client, proteins = site
    slug, found = _a_gone_address(proteins)
    page = client.get(f"/protein/{slug}")
    assert page.status_code == 200
    text = page.text
    assert GONE_LINE in text
    assert re.search(r'<meta name="robots" content="noindex', text)
    assert re.search(rf"<h1[^>]*>{re.escape(found['symbol'])}</h1>", text)
    assert found["name"] in text
    assert SAFETY in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))


def test_its_open_targets_id_goes_to_that_page(site):
    client, proteins = site
    slug, found = _a_gone_address(proteins)
    answer = client.get(f"/protein/{found['protein_id']}")
    assert answer.status_code == 302  # MAIN 9: 302 until MOVED_ADDRESSES_PERMANENT is on
    assert answer.headers["location"] == f"/protein/{slug}"


def test_a_lost_protein_is_not_in_the_protein_sitemap_or_the_index(site):
    _client, proteins = site
    slug, _found = _a_gone_address(proteins)
    assert f"/protein/{slug}<" not in protein_page.sitemap_text(proteins)
    assert all(row["slug"] != slug for row in proteins.listed())


def test_an_address_no_protein_ever_had_is_still_not_found(site):
    client, _proteins = site
    assert client.get("/protein/no-such-protein-anywhere").status_code == 404
