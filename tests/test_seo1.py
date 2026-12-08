"""Ticket SEO1. Sitemaps list only pages a search engine may index, a ?tab= view
points at the clean absolute address, an old /?disease=<id> link is one 301 to
that address, and a disease breadcrumb never links a letter page that does not
exist.

No network. The pages are small files filled here. Nothing in this file adds a
sentence the site shows.
"""

import importlib.util
import json
import pathlib
import re
import sqlite3
import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_index, disease_page, medicine_page, protein_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
HOST = disease_page.SITE
ADDRESSES = {"slugs": {"MONDO_0008661": "vitiligo"}, "measurements": []}

# P4's table, only the columns a page and the sitemap read. The rest are filled
# so the row is the shape pages.sqlite holds.
_PAGE_SCHEMA = """
create table build(key text primary key, value text not null);
create table page(
    id text primary key, slug text unique, level text not null, name text not null,
    release text not null, corrections integer not null,
    approved_rows integer not null, approved_main integer not null,
    approved_red_main integer not null, approved_narrower integer not null,
    approved_wider integer not null, approved_red integer not null,
    approved_no_regulator integer not null, trials_tab integer not null,
    clues_main integer not null, proteins_total integer not null,
    facts text not null, proteins text not null);
"""

# MED3's tables, so Medicines.open accepts the file.
_MEDICINE_SCHEMA = """
create table build(key text primary key, value text not null);
create table medicine(
    id text primary key, slug text unique not null, name text not null,
    listed integer not null, approved_anywhere integer not null, withdrawn integer not null,
    type text, n_diseases integer not null, n_approved integer not null,
    n_no_regulator integer not null, n_narrower integer not null, n_wider_group integer not null,
    n_red integer not null, n_in_trials integer not null, n_more_in_trials integer not null,
    n_new_in_trials integer not null, forms text not null, proteins text not null,
    withdrawal text not null, diseases text not null, page text not null,
    page_listed integer not null, extra text not null, clues text not null);
create table form(id text primary key, medicine_id text not null);
create table alias(slug text primary key, medicine_id text not null);
create table clue(disease_id text not null, medicine_id text not null,
    primary key (disease_id, medicine_id)) without rowid;
create table gone(slug text primary key, medicine_id text not null, name text not null, to_slug text);
"""

# PP-1's tables, so Proteins.open accepts the file.
_PROTEIN_SCHEMA = """
create table build(key text primary key, value text not null);
create table protein(
    id text primary key, slug text unique not null, symbol text not null,
    name text not null, sentence text, level text not null);
create table protein_disease(
    protein_id text not null, disease_id text not null, rank integer not null, wide integer not null,
    primary key (protein_id, disease_id)) without rowid;
create table protein_medicine(
    protein_id text not null, medicine_id text not null, direction text,
    primary key (protein_id, medicine_id)) without rowid;
create table protein_clue(
    protein_id text not null, disease_id text not null, medicines text not null,
    primary key (protein_id, disease_id)) without rowid;
create table gone(slug text primary key, protein_id text not null, symbol text not null, name text not null);
"""


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


G6 = _load("build_sitemap")


def _page(lite, disease_id, slug, level, name):
    facts = json.dumps({"disease": {"id": disease_id, "name": name},
                        "about_disease": {"also_called": []}})
    lite.execute("insert into page values (?,?,?,?,'26.09',0,0,0,0,0,0,0,0,0,0,0,?,'[]')",
                 (disease_id, slug, level, name, facts))


def _medicine(lite, chembl, slug, name, diseases, page_listed):
    extra = {"drug_type": None, "has_smiles": False, "boxed_warning_source": None,
             "database_withdrawal": False, "withdrawn_details": [], "first_approved": None,
             "protein_names": {}, "wide_groups": [], "corrections": 0}
    lite.execute(
        "insert into medicine values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (chembl, slug, name, 1, 1 if diseases else 0, 0, None,
         1 if diseases else 0, 1 if diseases else 0, 0, 0, 0, 0, 0, 0, 0,
         json.dumps([name]), "[]", "{}", json.dumps({"approved": diseases}),
         "full", page_listed, json.dumps(extra), "[]"))


def _approved(disease_id, slug, name, chembl):
    return {"disease_id": disease_id, "disease_slug": slug, "disease_name": name,
            "card": {"id": chembl, "medicine": "Testamab", "forms": ["Testamab"], "proteins": []}}


def _build(tmp_path):
    pages = tmp_path / "pages.sqlite"
    lite = sqlite3.connect(pages)
    lite.executescript(_PAGE_SCHEMA)
    lite.execute("insert into build values ('release', '26.09')")
    # Asthma is listed, so /diseases/a exists. Quadriplegia is kept but unlisted,
    # and no listed disease starts with Q, so /diseases/q does not exist.
    _page(lite, "MONDO_0004979", "asthma", "listed", "asthma")
    _page(lite, "MONDO_0001009", "quadriplegia", "unlisted", "quadriplegia")
    lite.commit()
    lite.close()

    medicines = tmp_path / "medicines.sqlite"
    lite = sqlite3.connect(medicines)
    lite.executescript(_MEDICINE_SCHEMA)
    lite.execute("insert into build values ('release', '26.09')")
    _medicine(lite, "CHEMBL1", "testamab", "Testamab",
              [_approved("MONDO_0004979", "asthma", "asthma", "CHEMBL1")], 1)
    # page_listed says 1, but the page has no approved disease, so the page is noindex.
    _medicine(lite, "CHEMBL9", "poisonpill", "Poisonpill", [], 1)
    lite.commit()
    lite.close()

    proteins = tmp_path / "proteins.sqlite"
    lite = sqlite3.connect(proteins)
    lite.executescript(_PROTEIN_SCHEMA)
    lite.execute("insert into build values ('release', '26.09')")
    lite.execute("insert into protein values ('ENSG00000000001', 'nr3c1', 'NR3C1', 'glucocorticoid receptor', '', 'listed')")
    lite.execute("insert into protein values ('ENSG00000000002', 'qrx', 'QRX', 'q protein', '', 'unlisted')")
    lite.commit()
    lite.close()

    index = tmp_path / "diseases.json"
    index.write_text(json.dumps({"release": "26.09", "rows": [
        {"slug": "asthma", "name": "Asthma", "also_called": []},
    ]}), encoding="utf-8")

    sitemap = tmp_path / "sitemap"
    G6.build(pages, sitemap, addresses={"slugs": {}, "measurements": []}, with_index=True)
    return {"pages": pages, "medicines": medicines, "proteins": proteins,
            "index": index, "sitemap": sitemap}


def _open_site(built):
    api._pages = disease_page.Pages.open(built["pages"])
    api._index = disease_index.Index.open(built["index"])
    api._medicines = medicine_page.Medicines.open(built["medicines"])
    api._medicine_index = medicine_page.index_of(api._medicines) if api._medicines is not None else None
    api._proteins = protein_page.Proteins.open(built["proteins"])
    api._protein_index = protein_page.index_of(api._proteins) if api._proteins is not None else None
    api._protein_medicines = api._medicines


def _close_site():
    for name in ("_pages", "_index", "_medicines", "_medicine_index",
                 "_proteins", "_protein_index", "_protein_medicines"):
        setattr(api, name, None)


@pytest.fixture
def site(tmp_path, monkeypatch):
    built = _build(tmp_path)
    monkeypatch.setenv("MOONLIGHT_PAGES_FILE", str(built["pages"]))
    monkeypatch.setenv(disease_index.FILE_ENV, str(built["index"]))
    monkeypatch.setenv(medicine_page.FILE_ENV, str(built["medicines"]))
    monkeypatch.setenv(protein_page.FILE_ENV, str(built["proteins"]))
    monkeypatch.setenv(api.MEDICINE_PAGES_SETTING, "on")
    monkeypatch.setenv(protein_page.protein_shape.SETTING, "on")
    monkeypatch.setenv(api.SITEMAP_SETTING, "on")
    monkeypatch.setenv("SITEMAP_DIR", str(built["sitemap"]))
    monkeypatch.delenv("CANONICAL_HOST", raising=False)
    monkeypatch.delenv(api.REDIRECT_SETTING, raising=False)
    _open_site(built)
    client = TestClient(api.app, follow_redirects=False)
    # The app's start-up reads the same files. Point the globals at them again
    # so this test does not depend on whether that start-up already ran.
    _open_site(built)
    yield client
    _close_site()


def _locs(xml_text):
    root = ET.fromstring(xml_text)
    return [element.text for element in root.findall(".//s:loc", NS)]


def _page_locs(client):
    """Every page address named by the sitemap index and its parts. A part file
    is not a page; the addresses inside it are."""
    found = []
    for loc in _locs(client.get("/sitemap.xml").text):
        path = loc.removeprefix(HOST)
        if path.endswith(".xml"):
            part = client.get(path)
            assert part.status_code == 200, path
            found += [one.removeprefix(HOST) for one in _locs(part.text)]
        else:
            found.append(path)
    return found


def _canonicals(html):
    return re.findall(r'<link rel="canonical" href="([^"]*)">', html)


def _crumb_hrefs(html):
    hrefs = []
    for block in re.findall(r'<ol class="crumbs">(.*?)</ol>', html, re.S):
        hrefs += re.findall(r'href="([^"]*)"', block)
    return hrefs


# --------------------------------------------------------------- sitemaps


def test_every_sitemap_url_is_a_page_a_search_engine_may_index(site):
    paths = _page_locs(site)
    assert paths, "the sitemap named no page"
    for path in paths:
        page = site.get(path.split("?", 1)[0])
        assert page.status_code == 200, path
        assert 'content="noindex"' not in page.text, path
    medicines = site.get("/sitemap-medicines.xml").text
    assert "/medicine/testamab" in medicines
    # page_listed is 1, but the page itself is noindex: it must not be listed.
    assert "/medicine/poisonpill" not in medicines
    diseases = site.get("/sitemap-1.xml").text
    assert "/disease/asthma" in diseases
    assert "/disease/quadriplegia" not in diseases


def test_the_disease_sitemap_uses_the_pages_own_noindex_rule(tmp_path, monkeypatch):
    """listed_rows and the disease page must share serves_noindex. If that
    function says every page is noindex, the sitemap is empty."""
    built = _build(tmp_path)
    monkeypatch.setattr(disease_page, "serves_noindex", lambda row: True)
    try:
        rows = G6.listed_rows(built["pages"], addresses={"slugs": {}, "measurements": []})
    except G6.SitemapError:
        rows = []
    assert rows == []


def test_the_protein_sitemap_uses_the_pages_own_noindex_rule(tmp_path, monkeypatch):
    built = _build(tmp_path)
    proteins = protein_page.Proteins.open(built["proteins"])
    monkeypatch.setattr(protein_page, "is_listed", lambda row: False)
    text = protein_page.sitemap_text(proteins)
    assert "/protein/" not in text


# --------------------------------------------------------------- canonical


@pytest.mark.parametrize("asked, clean", [
    ("/disease/asthma", "/disease/asthma"),
    ("/disease/asthma?tab=trials", "/disease/asthma"),
    ("/disease/asthma?tab=approved&order=az", "/disease/asthma"),
    ("/disease/quadriplegia?tab=clues", "/disease/quadriplegia"),
    ("/medicine/testamab", "/medicine/testamab"),
    ("/medicine/testamab?tab=trials", "/medicine/testamab"),
    ("/medicine/testamab?tab=approved&order=az", "/medicine/testamab"),
    ("/protein/nr3c1", "/protein/nr3c1"),
    ("/protein/nr3c1?tab=clues", "/protein/nr3c1"),
    ("/diseases", "/diseases"),
    ("/diseases?tab=approved", "/diseases"),
    ("/diseases/a?tab=trials&order=az", "/diseases/a"),
    ("/medicines?tab=approved", "/medicines"),
    ("/proteins?tab=clues", "/proteins"),
])
def test_a_tab_view_points_at_the_clean_absolute_address(site, asked, clean):
    page = site.get(asked)
    assert page.status_code == 200, asked
    assert _canonicals(page.text) == [HOST + clean]


# --------------------------------------------------------------- old /?disease=


# The two old addresses MAIN 10 names. The slugs are the ones addresses.json holds.
LEGACY = (
    ("MONDO_0008661", "vitiligo"),
    ("MONDO_0007950", "mastocytosis"),
)


def _legacy_pages(path):
    lite = sqlite3.connect(path)
    lite.executescript(_PAGE_SCHEMA)
    lite.execute("insert into build values ('release', '26.09')")
    for disease_id, slug in LEGACY:
        _page(lite, disease_id, slug, "listed", slug)
    lite.commit()
    lite.close()


@pytest.fixture
def door(tmp_path, monkeypatch):
    path = tmp_path / "addresses.json"
    path.write_text(json.dumps({"slugs": {disease_id: slug for disease_id, slug in LEGACY},
                                "measurements": ["EFO_0004352"]}), encoding="utf-8")
    pages = tmp_path / "pages.sqlite"
    _legacy_pages(pages)
    monkeypatch.setattr(api, "ADDRESSES_FILE", path)
    api._addresses.cache_clear()
    monkeypatch.setenv("MOONLIGHT_PAGES_FILE", str(pages))
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    monkeypatch.setenv(api.REDIRECT_SETTING, "on")
    client = TestClient(api.app, follow_redirects=False)
    api._pages = disease_page.Pages.open(pages)
    yield client
    api._addresses.cache_clear()
    api._pages = None


@pytest.mark.parametrize("disease_id, slug", LEGACY)
@pytest.mark.parametrize("host", [
    "moonlightclues.com",
    "www.moonlightclues.com",
    "moonlightclues.com:443",
    "moonlight-x.run.app",
])
def test_an_old_disease_link_is_one_301_to_the_absolute_page(door, host, disease_id, slug):
    answer = door.get("/?disease=" + disease_id, headers={"host": host, "x-forwarded-proto": "http"})
    assert answer.status_code == 301
    assert answer.headers["location"] == f"{HOST}/disease/{slug}"


@pytest.mark.parametrize("disease_id, slug", LEGACY)
def test_www_legacy_address_is_one_301_and_the_page_is_not_another_redirect(door, disease_id, slug):
    """MAIN 10. www.moonlightclues.com/?disease=<id> is one 301 straight to the
    disease page. The Location is the absolute https address, so there is no
    www hop and no second redirect. Plain / is a different request and is not
    this one."""
    first = door.get("/?disease=" + disease_id, headers={"host": "www.moonlightclues.com"})
    assert first.status_code == 301
    assert first.headers["location"] == f"{HOST}/disease/{slug}"
    second = door.get("/disease/" + slug, headers={"host": "moonlightclues.com"})
    assert second.status_code == 200
    assert "location" not in second.headers


def test_an_old_disease_link_keeps_tab_and_order_on_that_one_hop(door):
    answer = door.get("/?disease=MONDO_0008661&tab=trials&order=az",
                      headers={"host": "www.moonlightclues.com"})
    assert answer.status_code == 301
    assert answer.headers["location"] == HOST + "/disease/vitiligo?tab=trials&order=az"


def test_head_on_an_old_disease_link_is_the_same_one_301(door):
    answer = door.head("/?disease=MONDO_0008661", headers={"host": "www.moonlightclues.com"})
    assert answer.status_code == 301
    assert answer.headers["location"] == HOST + "/disease/vitiligo"
    assert answer.content == b""


def test_an_unknown_id_is_still_the_home_page(door):
    answer = door.get("/?disease=MONDO_9999999&tab=trials", headers={"host": "moonlightclues.com"})
    assert answer.status_code == 200
    assert "location" not in answer.headers
    on_www = door.get("/?disease=MONDO_9999999&tab=trials", headers={"host": "www.moonlightclues.com"})
    assert on_www.status_code == 301
    assert on_www.headers["location"] == "https://moonlightclues.com/?disease=MONDO_9999999&tab=trials"


def test_a_measurement_and_a_bad_id_still_go_home(door):
    for asked in ("/?disease=EFO_0004352", "/?disease=not-an-id"):
        answer = door.get(asked, headers={"host": "moonlightclues.com"})
        assert answer.status_code == 301, asked
        assert answer.headers["location"] == "/"


def test_plain_home_does_not_change_when_the_redirects_are_on(door, monkeypatch):
    on = door.get("/", headers={"host": "moonlightclues.com"})
    monkeypatch.delenv(api.REDIRECT_SETTING, raising=False)
    off = door.get("/", headers={"host": "moonlightclues.com"})
    assert on.status_code == 200 and off.status_code == 200
    assert "location" not in on.headers and "location" not in off.headers
    assert on.content == off.content
    www = door.get("/", headers={"host": "www.moonlightclues.com"})
    assert www.status_code == 301
    assert www.headers["location"] == "https://moonlightclues.com/"


def test_with_no_canonical_host_the_old_link_stays_a_relative_301(tmp_path, monkeypatch):
    path = tmp_path / "addresses.json"
    path.write_text(json.dumps({"slugs": {"MONDO_0008661": "vitiligo"}, "measurements": []}), encoding="utf-8")
    monkeypatch.setattr(api, "ADDRESSES_FILE", path)
    api._addresses.cache_clear()
    monkeypatch.delenv("CANONICAL_HOST", raising=False)
    monkeypatch.setenv(api.REDIRECT_SETTING, "on")
    monkeypatch.setattr(api, "_pages", None)
    client = TestClient(api.app, follow_redirects=False)
    api._pages = None
    try:
        answer = client.get("/?disease=MONDO_0008661&tab=trials")
        assert answer.status_code == 301
        assert answer.headers["location"] == "/disease/vitiligo?tab=trials"
    finally:
        api._addresses.cache_clear()


# --------------------------------------------------------------- breadcrumbs


_PAGES_WITH_CRUMBS = (
    "/disease/asthma",
    "/disease/asthma?tab=trials",
    "/disease/quadriplegia",
    "/disease/quadriplegia?tab=clues",
    "/diseases",
    "/diseases/a",
    "/diseases/search?q=asthma",
    "/medicine/testamab",
    "/medicine/testamab?tab=trials",
    "/medicines",
    "/medicines/t",
    "/medicines/search?q=testamab",
    "/protein/nr3c1",
    "/protein/nr3c1?tab=clues",
    "/protein/qrx",
    "/proteins",
    "/proteins/n",
    "/proteins/search?q=nr3c1",
    "/",
    "/corrections",
    "/privacy",
)


def test_no_breadcrumb_link_on_any_page_type_leads_to_a_404(site):
    # Q has no listed disease, so the letter page itself is a 404. A breadcrumb
    # must not point there.
    assert site.get("/diseases/q").status_code == 404
    seen = {}
    for asked in _PAGES_WITH_CRUMBS:
        page = site.get(asked)
        assert page.status_code == 200, asked
        for href in _crumb_hrefs(page.text):
            seen.setdefault(href.split("?", 1)[0].split("#", 1)[0], asked)
    assert seen, "no page drew a breadcrumb"
    for href, came_from in sorted(seen.items()):
        answer = site.get(href)
        assert answer.status_code != 404, f"{came_from} links {href}, which is a 404"
    quad = site.get("/disease/quadriplegia").text
    assert 'href="/diseases"' in quad
    assert 'href="/diseases/q"' not in quad
    asthma = site.get("/disease/asthma").text
    assert 'href="/diseases/a"' in asthma


def test_with_no_index_loaded_a_letter_link_stays_the_letter_page(monkeypatch):
    monkeypatch.setattr(api, "_index", None)
    assert disease_page._letter_href("Gout") == "/diseases/g"
    assert disease_page._letter_href("(+)-") == "/diseases"
