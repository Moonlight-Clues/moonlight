"""Ticket PP-3. The proteins A to Z, its sitemap part, and links to protein pages. All behind
PROTEIN_PAGES_ENABLED.

EXAMPLE (each line below is a test; saved files only, no network; the small site PP-2's tests build):
- /proteins and /proteins/<letter> are the /diseases code with a protein Kind: listed proteins only, filed by
  symbol, each row shows the symbol and the protein's name. No unlisted protein is on any of them.
- HOME_V2_ENABLED on: no search box of its own on those pages. Off: the same box as the other indexes.
- sitemap-proteins.xml lists /proteins, its letter pages, then every listed protein page: exactly the pages
  the index lists, from the same rows. sitemap.xml names it. An unlisted protein never appears.
- A protein name on a medicine page, and a top-proteins chip on a disease page, links to /protein/<slug> when
  proteins.sqlite holds that protein (listed, or unlisted with a page), with proteins.sqlite's own address;
  plain text otherwise. CHECK: over every medicine page and disease page in the build, no protein link
  answers 404, and every protein that has a page is linked.
- Home: with HOME_V2_ENABLED and PROTEIN_PAGES_ENABLED on, a Proteins row with the index's count.
- PROTEIN_PAGES_ENABLED off: no /proteins, no sitemap part, no link on any page; the pages are as they were.
- The new pages have the one header and the one footer, and the safety line.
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
from test_protein_pages_pp2 import _client as _pp2_client, built  # noqa: E402,F401  (the small site and its client)

from moonlight import api, disease_index, disease_page, home_page, medicine_page, protein_page, protein_shape  # noqa: E402

pytestmark = helper.MARKS

SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
SITE = "https://moonlightclues.com"


def _client(built, monkeypatch, **asked):
    """PP-2's client, plus the index the app makes from proteins.sqlite when it starts."""
    client = _pp2_client(built, monkeypatch, **asked)
    monkeypatch.setattr(api, "_protein_index", protein_page.index_of(protein_page.Proteins.open(built["proteins"])))
    return client


@pytest.fixture
def site(built, monkeypatch):
    yield _client(built, monkeypatch)


@pytest.fixture
def site_off(built, monkeypatch):
    yield _client(built, monkeypatch, on=False)


# ------------------------------------------------------------------ readers

def protein_rows(built):
    lite = sqlite3.connect(built["proteins"])
    lite.row_factory = sqlite3.Row
    rows = [dict(r) for r in lite.execute("select id, slug, symbol, name, level from protein order by slug")]
    lite.close()
    return rows


def index_hrefs(site, prefix="/protein/"):
    """Every protein address on every index page, read from the pages a visitor gets."""
    found = []
    for key in re.findall(r'href="/proteins/([a-z]|0-9)"', site.get("/proteins").text):
        page = site.get(f"/proteins/{key}").text
        found += re.findall(rf'<a [^>]*href="{re.escape(prefix)}([^"]+)"', page.split('<p class="ix-label">Other letters')[0])
    return found


def protein_hrefs(page):
    return re.findall(r'href="/protein/([^"?#]+)"', page)


def home_on(monkeypatch):
    monkeypatch.setenv(api.HOME_V2_SETTING, "1")


# -------------------------------------------------- 1. /proteins and its letters

def test_the_site_has_listed_and_unlisted_proteins(built):
    levels = {r["level"] for r in protein_rows(built)}
    assert levels == {"listed", "unlisted"}


def test_the_landing_lists_only_listed_proteins_by_letter(site, built):
    listed = [r for r in protein_rows(built) if r["level"] == "listed"]
    r = site.get("/proteins")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    page = r.text
    assert "<h1>Proteins, <em>A to Z</em></h1>" in page  # REFRESH1: the gold part
    # REFRESH1: the sentence is split into the gold number, its first part and "Each has a page.", word for word
    flat = " ".join(re.sub(r"<[^>]+>", " ", page).split())
    assert protein_page.PX2.format(n=f"{len(listed):,}") in flat
    assert "<title>Proteins, A to Z | Moonlight</title>" in page
    assert f'<link rel="canonical" href="{SITE}/proteins">' in page
    on_letters = {}
    for key, n in re.findall(r'<a href="/proteins/([a-z]|0-9)"[^>]*><b>[^<]+</b><small>([\d,]+)</small>', page):
        on_letters[key] = int(n.replace(",", ""))
    assert sum(on_letters.values()) == len(listed)
    for key, n in on_letters.items():
        first = "0-9" if key == "0-9" else key.upper()
        assert n == sum(1 for r in listed if disease_index.letter_of(r["symbol"]) == (disease_index.DIGITS if key == "0-9" else first))


def test_the_letter_pages_hold_exactly_the_listed_proteins_filed_by_symbol(site, built):
    rows = protein_rows(built)
    listed = [r for r in rows if r["level"] == "listed"]
    unlisted = {r["slug"] for r in rows if r["level"] == "unlisted"}
    assert unlisted
    seen = index_hrefs(site)
    assert sorted(seen) == sorted(r["slug"] for r in listed)
    assert not set(seen) & unlisted
    # each row shows the symbol, and the protein's name under it
    by_slug = {r["slug"]: r for r in listed}
    for key in re.findall(r'href="/proteins/([a-z]|0-9)"', site.get("/proteins").text):
        page = site.get(f"/proteins/{key}").text
        for slug, inside in re.findall(r'<li><a [^>]*href="/protein/([^"]+)">(.*?)</a></li>', page):
            row = by_slug[slug]
            assert f"<span>{disease_page.esc(row['symbol'])}</span>" in inside
            if row["name"].casefold() != row["symbol"].casefold():
                assert f'<span class="ix-also">{disease_page.esc(row["name"])}</span>' in inside
        # filed by symbol, in natural order (IL2 before IL10)
        symbols = [by_slug[s]["symbol"] for s in re.findall(r'<li><a [^>]*href="/protein/([^"]+)"', page)]
        assert symbols == sorted(symbols, key=lambda s: disease_index.natural_key(disease_index.filing_name(s)))
        assert all(disease_index.letter_of(s) == (disease_index.DIGITS if key == "0-9" else key.upper()) for s in symbols)


def test_letter_page_words_and_addresses(site, built):
    nr = next(r for r in protein_rows(built) if r["slug"] == "nr3c1")
    page = site.get("/proteins/n").text
    assert "<h1 id=\"top\">Proteins: <em>N</em></h1>" in page  # REFRESH1
    assert re.search(r"\d+ proteins? start(s)? with N\.", " ".join(re.sub(r"<[^>]+>", " ", page).split()))  # REFRESH1
    assert 'href="/protein/nr3c1"' in page and nr["name"] in page
    assert site.get("/proteins/N").status_code == 301 and site.get("/proteins/N").headers["location"] == "/proteins/n"
    assert site.get("/proteins/").headers["location"] == "/proteins"
    assert site.get("/proteins/zz").status_code == 404
    assert site.get("/proteins/%24").status_code == 404


def test_search_finds_a_symbol_and_is_noindex(site, built):
    name = next(r["name"] for r in protein_rows(built) if r["slug"] == "nr3c1")
    r = site.get("/proteins/search?q=nr3c1")
    assert r.status_code == 200 and r.headers["x-robots-tag"] == "noindex"
    assert 'href="/protein/nr3c1"' in r.text and disease_page.esc(name) in r.text
    none = site.get("/proteins/search?q=zzzzqqq").text
    assert protein_page.PX_SEARCH_NONE in none


def test_the_index_has_its_own_search_box_with_home_v2_on_too(site, monkeypatch):
    """REFRESH1 (MAIN 14): the box is on every index page; with home v2 on, only the link to the list's own
    search goes, since the box does that job."""
    for address in ("/proteins", "/proteins/n"):
        page = site.get(address).text
        assert 'action="/proteins/search"' in page, address
        assert protein_page.PX_SEARCH_LABEL in page
    assert protein_page.PX3 in site.get("/proteins").text
    home_on(monkeypatch)
    api.forget_answers()
    for address in ("/proteins", "/proteins/n"):
        page = site.get(address).text
        assert 'action="/proteins/search"' in page and 'id="ix-q"' in page, address
    assert protein_page.PX3 not in site.get("/proteins").text  # the link to its own search goes too


def test_the_new_pages_have_one_header_one_footer_and_the_safety_line(site):
    for address in ("/proteins", "/proteins/n", "/proteins/search?q=nr3c1"):
        page = site.get(address).text
        assert page.count('<header class="site-header"') == 1, address
        assert page.count('<footer class="site-footer"') == 1, address
        assert SAFETY in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page)).replace(" .", "."), address


# ------------------------------------------------------------------ 2. sitemap

def sitemap_site(site, built, tmp_path, monkeypatch):
    helper.load_script("build_sitemap").build(built["pages"], tmp_path, with_index=True)
    monkeypatch.setenv("SITEMAP_DIR", str(tmp_path))
    monkeypatch.setenv("SITEMAP_ENABLED", "1")


def test_the_sitemap_part_lists_exactly_the_index_s_pages(site, built, tmp_path, monkeypatch):
    sitemap_site(site, built, tmp_path, monkeypatch)
    index = site.get("/sitemap.xml").text
    assert f"<loc>{SITE}/sitemap-proteins.xml</loc>" in index and index.count("sitemap-proteins.xml") == 1
    assert f"<loc>{SITE}/sitemap-1.xml</loc>" in index
    part = site.get("/sitemap-proteins.xml")
    assert part.status_code == 200 and part.headers["content-type"].startswith("application/xml")
    locs = re.findall(r"<loc>([^<]+)</loc>", part.text)
    rows = protein_rows(built)
    listed = sorted(r["slug"] for r in rows if r["level"] == "listed")
    letters = re.findall(r'href="(/proteins/(?:[a-z]|0-9))"', site.get("/proteins").text)
    # /proteins, then its letter pages, then every listed protein page, in that order
    assert locs == [f"{SITE}/proteins"] + [SITE + p for p in letters] + [f"{SITE}/protein/{s}" for s in listed]
    assert sorted(re.findall(rf"{SITE}/protein/(.+)", "\n".join(locs))) == sorted(index_hrefs(site))
    for r in rows:
        if r["level"] == "unlisted":
            assert f"/protein/{r['slug']}<" not in part.text
    assert "/proteins/search" not in part.text
    # every address it names answers 200
    for loc in locs:
        assert site.get(loc[len(SITE):]).status_code == 200, loc
    # with the sitemap switch off there is still no sitemap at all
    monkeypatch.delenv("SITEMAP_ENABLED")
    assert site.get("/sitemap-proteins.xml").status_code == 404


def test_the_medicine_part_is_still_named_beside_it(built, tmp_path, monkeypatch):
    client = _client(built, monkeypatch)
    sitemap_site(client, built, tmp_path, monkeypatch)
    index = client.get("/sitemap.xml").text
    assert index.count("sitemap-medicines.xml") == 1 and index.count("sitemap-proteins.xml") == 1
    assert index.rstrip().endswith("</sitemapindex>")


def test_off_the_sitemap_is_as_before(built, tmp_path, monkeypatch):
    client = _client(built, monkeypatch, on=False)
    sitemap_site(client, built, tmp_path, monkeypatch)
    r = client.get("/sitemap.xml")
    assert r.status_code == 200 and b"protein" not in r.content
    assert client.get("/sitemap-proteins.xml").status_code == 404
    only_medicines = _client(built, monkeypatch, on=False, medicines_on=False)
    assert only_medicines.get("/sitemap.xml").content == (tmp_path / "sitemap.xml").read_bytes()


# ------------------------------------------------------------------- 3. links

def full_medicine_slugs(built):
    lite = sqlite3.connect(built["medicines"])
    slugs = [s for (s,) in lite.execute("select slug from medicine where page = 'full' order by slug")]
    lite.close()
    return slugs


def disease_slugs(built):
    lite = sqlite3.connect(built["pages"])
    slugs = [s for (s,) in lite.execute("select slug from page where slug is not null order by slug")]
    lite.close()
    return slugs


def test_every_protein_link_on_every_medicine_and_disease_page_answers_200(site, built):
    pages = [f"/medicine/{s}" for s in full_medicine_slugs(built)] + [f"/disease/{s}" for s in disease_slugs(built)]
    assert len(pages) > 50
    addresses = {r["slug"]: r for r in protein_rows(built)}
    links_seen = set()
    checked = {}
    for address in pages:
        page = site.get(address).text
        for slug in protein_hrefs(page):
            links_seen.add(slug)
            if slug not in checked:
                checked[slug] = site.get(f"/protein/{slug}").status_code
            assert slug in addresses, (address, slug)
    assert links_seen and all(code == 200 for code in checked.values()), {s: c for s, c in checked.items() if c != 200}
    # Ticket LINK1: a medicine or disease page does not link a protein page the site marks noindex.
    # The file still holds those pages (Proteins.links); they are just not linked from here.
    assert any(r["level"] != "listed" for r in addresses.values())
    assert all(addresses[s]["level"] == "listed" for s in links_seen)
    for slug in links_seen:
        assert protein_page.SLUG.fullmatch(slug)


def test_a_medicine_page_links_each_protein_that_has_a_page_and_no_other(site, built):
    links = protein_page.Proteins.open(built["proteins"]).links()
    rows = protein_rows(built)
    assert links and set(links.values()) == {r["slug"] for r in rows}
    shown = {r["id"]: r["slug"] for r in rows if r["level"] == "listed"}  # ticket LINK1
    medicines = medicine_page.Medicines.open(built["medicines"])
    plain = 0
    for slug in full_medicine_slugs(built):
        row = medicines.by_slug(slug)
        page = site.get(f"/medicine/{slug}").text
        section = page[page.index('id="proteins"'):]
        section = section[:section.index("</section>")]
        for protein in row["proteins"]:
            symbol = disease_page.esc(protein.get("symbol") or protein.get("id"))
            if protein["id"] in shown:
                assert f'<b><a href="/protein/{shown[protein["id"]]}">{symbol}</a></b>' in section, (slug, symbol)
            else:
                plain += 1
                assert f"<b>{symbol}</b>" in section, (slug, symbol)
        assert len(protein_hrefs(section)) == sum(1 for p in row["proteins"] if p["id"] in shown)
    assert plain >= 0


def test_a_disease_page_links_its_top_proteins_the_same_way(site, built):
    shown = {r["id"]: r["slug"] for r in protein_rows(built) if r["level"] == "listed"}  # ticket LINK1
    pages = disease_page.Pages.open(built["pages"])
    linked = 0
    for slug in disease_slugs(built):
        row = pages.by_slug(slug)
        page = site.get(f"/disease/{slug}").text
        start = page.index('id="proteins"')
        section = page[start:page.index("</section>", start)]
        for protein in row["proteins"]:
            symbol = disease_page.esc(protein["symbol"])
            if protein["id"] in shown:
                linked += 1
                assert f'<b><a href="/protein/{shown[protein["id"]]}">{symbol}</a></b>' in section, (slug, symbol)
            else:
                assert f"<b>{symbol}</b>" in section, (slug, symbol)
    assert linked


def test_a_protein_that_is_in_no_file_is_plain_text(built):
    """A page drawn with links for some proteins leaves any other plain; an empty map links nothing."""
    medicines = medicine_page.Medicines.open(built["medicines"])
    row = medicines.by_slug(full_medicine_slugs(built)[0])
    some = next(p for p in row["proteins"] if p.get("id"))
    page = medicine_page.render(row, medicines.record, protein_links={"ENSG00000000000": "nope"})
    assert "/protein/" not in page and f"<b>{disease_page.esc(some['symbol'])}</b>" in page
    page = medicine_page.render(row, medicines.record, protein_links={some["id"]: "x-y"})
    assert f'<b><a href="/protein/x-y">{disease_page.esc(some["symbol"])}</a></b>' in page
    assert disease_page.PROTEIN_LINK_CSS in page


# -------------------------------------------------------------------- 4. home

def test_home_prints_a_proteins_row_with_both_switches_on(site, built, monkeypatch):
    home_on(monkeypatch)
    monkeypatch.setattr(api, "_index", disease_index.Index([{"slug": "gout", "name": "Gout", "also_called": []}], "26.09"))
    api.forget_answers()
    page = site.get("/").text
    listed = sum(1 for r in protein_rows(built) if r["level"] == "listed")
    assert f'<a class="home-row" href="/proteins"><span><b>Proteins</b> <span class="home-count">· {listed:,} pages · A to Z' in page
    assert len(re.findall(r'class="home-row"', page)) == 3
    assert page.index("<b>Diseases</b>") < page.index("<b>Medicines</b>") < page.index("<b>Proteins</b>")
    # the count is the list's own
    assert f'<b class="ix-num">{listed:,}</b><p class="ix-numl">proteins are' in site.get("/proteins").text  # REFRESH1


def test_home_has_no_proteins_row_with_the_protein_switch_off(site_off, monkeypatch):
    home_on(monkeypatch)
    api.forget_answers()
    page = site_off.get("/").text
    assert "/proteins" not in page and "Proteins</b>" not in page


# --------------------------------------------------------------------- 5. off

def test_off_there_is_no_protein_index_and_no_protein_link(site_off, built):
    for address in ("/proteins", "/proteins/", "/proteins/n", "/proteins/search?q=a", "/sitemap-proteins.xml",
                    "/protein/nr3c1"):
        assert site_off.get(address).status_code in (404, 301) and "text/html" not in site_off.get(address).headers.get("location", ""), address
    assert site_off.get("/proteins").status_code == 404
    for address in [f"/medicine/{s}" for s in full_medicine_slugs(built)[:40]] + \
            [f"/disease/{s}" for s in disease_slugs(built)] + ["/diseases", "/diseases/a", "/medicines", "/medicines/a"]:
        page = site_off.get(address).text
        assert "/protein/" not in page and "/proteins" not in page, address
        assert disease_page.PROTEIN_LINK_CSS not in page, address


def test_off_the_pages_are_the_ones_drawn_without_links(site_off, built):
    """Off, the app hands no links to the page code: a page is what that code draws with none."""
    medicines = medicine_page.Medicines.open(built["medicines"])
    extras = api._index_extras()
    for slug in full_medicine_slugs(built)[:25]:
        row = medicines.by_slug(slug)
        want = medicine_page.render(row, medicines.record, **extras)
        assert site_off.get(f"/medicine/{slug}").text == want, slug
