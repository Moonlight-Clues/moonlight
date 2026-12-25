"""Ticket SEOGUARD1. Standing SEO guard on the LIVE1 proof site (tests/live1_site.py).

Runs with every live switch and hand list, on the 18-disease proof build, the same way
tests/test_live_switches_live1.py does.
"""

import re
import xml.etree.ElementTree as ET

import pytest

import live1_site
from test_live_switches_live1 import TODAY

from moonlight import api, disease_page, medicine_page, page_limit, trials

pytest_plugins = ("test_live_switches_live1",)
pytestmark = live1_site.HAND_LIST_MARKS

HOST = disease_page.SITE
_NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
_PAGE = re.compile(
    r"^/(?:disease|medicine|protein|diseases|medicines|proteins|corrections|privacy|guide|trials|search|"
    r"departments)(?:/|$)|^/changes\.xml$|^/(?:disease|medicine)/[^/]+/changes\.xml$"
)
_HREF = re.compile(r'href="([^"]*)"')
# Ticket SWREC2: the proof site carries RATE_LIMIT_ENABLED=on from deploy/service.yaml, and the guard crawls every
# sitemap address from one client address. It asks as Googlebot, so it sees what a search engine sees, and
# page_limit.py never counts or limits it.
GOOGLEBOT = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"


@pytest.fixture
def client(live):
    """LIVE1's client, every request sent with Googlebot's user agent; the plain agent comes back after."""
    api.forget_visitors()
    page_limit.forget()
    plain = live[0]
    kept = plain.headers.get("user-agent")
    plain.headers["user-agent"] = GOOGLEBOT
    try:
        yield plain
    finally:
        if kept is None:
            del plain.headers["user-agent"]
        else:
            plain.headers["user-agent"] = kept
        page_limit.forget()
_CROSS_TAB = re.compile(r'href="(/[^"]*\?[^"]*\btab=)')


def _noindex(response) -> bool:
    if response.status_code != 200:
        return False
    robots = response.headers.get("x-robots-tag", "")
    if "noindex" in robots.casefold():
        return True
    return 'content="noindex' in response.text.casefold()


def _body(page: str) -> str:
    page = re.sub(r"(?is)<header\b.*?</header>", " ", page)
    page = re.sub(r"(?is)<footer\b.*?</footer>", " ", page)
    return page


def _anchor_has_nofollow(body: str, href: str) -> bool:
    quoted = re.escape(href)
    for tag in re.findall(rf"<a\b[^>]*\bhref=\"{quoted}\"[^>]*>", body, re.I):
        if re.search(r'\brel="[^"]*nofollow', tag, re.I):
            return True
    return False


def _sitemap_parts(client):
    """Every sitemap part named by the index (including medicines, proteins, trials, departments)."""
    index = client.get("/sitemap.xml").text
    parts = re.findall(r"<loc>([^<]+)</loc>", index)
    out = []
    for loc in parts:
        path = loc.removeprefix(HOST)
        if path.endswith(".xml"):
            out.append(path)
    return out


def _all_sitemap_page_paths(client):
    """Every page URL named in any sitemap (not part files themselves)."""
    found = []
    for path in _sitemap_parts(client):
        text = client.get(path).text
        root = ET.fromstring(text)
        if root.tag.endswith("sitemapindex"):
            continue
        for loc in root.findall(".//s:loc", _NS):
            url = (loc.text or "").removeprefix(HOST)
            found.append(url.split("?", 1)[0])
    return found


def _meta(html: str, name: str) -> str:
    found = re.findall(rf'<meta name="{re.escape(name)}" content="([^"]*)"', html)
    return found[0] if found else ""


def _expects_meta_description(path: str) -> bool:
    """Medicine and protein A–Z letter pages are indexable but have no meta description by design."""
    if path in ("/medicines/0-9", "/proteins/0-9"):
        return False
    if re.fullmatch(r"/(?:medicines|proteins)/[a-z]", path):
        return False
    return True


def _canonicals(html: str):
    return re.findall(r'<link rel="canonical" href="([^"]*)">', html)


def _indexable_medicine_slugs(client, built):
    slugs = set()
    for row in medicine_page.Medicines.open(built["medicines"])._all(
            "select slug from medicine where page = ?", (medicine_page.FULL,)):
        address = f"/medicine/{row['slug']}"
        if not _noindex(client.get(address)):
            slugs.add(row["slug"])
    return slugs


def test_every_sitemap_url_returns_200_and_is_indexable(client):
    paths = _all_sitemap_page_paths(client)
    assert paths, "the sitemaps named no page"
    for path in paths:
        answer = client.get(path)
        assert answer.status_code == 200, path
        assert not _noindex(answer), path


def test_sitemap_medicine_urls_match_indexable_medicine_pages(client, built):
    text = client.get("/sitemap-medicines.xml").text
    in_sitemap = set(re.findall(rf"{re.escape(HOST)}/medicine/([^<]+)</loc>", text))
    indexable = _indexable_medicine_slugs(client, built)
    assert in_sitemap == indexable and in_sitemap


def test_indexable_pages_have_canonical_title_and_description(client, built):
    paths = [p for p in _all_sitemap_page_paths(client) if not _noindex(client.get(p))]
    pages = disease_page.Pages.open(built["pages"])
    register = trials.Trials.open()
    titles = {}
    bad = []
    for path in paths:
        page = client.get(path)
        assert page.status_code == 200
        html = page.text
        canonicals = _canonicals(html)
        assert canonicals == [HOST + path], (path, canonicals)
        title_m = re.search(r"<title>([^<]*)</title>", html)
        assert title_m and title_m.group(1).strip(), path
        title = title_m.group(1).strip()
        assert title not in titles, (path, titles[title])
        titles[title] = path
        description = _meta(html, "description")
        # Ticket SAFE8, as EMP1b: a medicine page with nothing on its main list has no description; here its one
        # approved disease is in the supporting box. No new words are signed for it.
        only_box = path.startswith("/medicine/") and 'id="supporting-box" open' in html
        if _expects_meta_description(path) and not only_box:
            assert description, path
        if path.startswith("/disease/"):
            slug = path.removeprefix("/disease/")
            row = pages.by_slug(slug) if slug else None
            if row is not None and row["level"] == disease_page.LISTED:
                recruiting = api._recruiting(row["id"], register, today=TODAY) if register is not None else None
                _t, expected = disease_page.title_and_description(row, recruiting)
                if expected is not None and description != expected:
                    bad.append((path, description, expected))
    if register is not None:
        register.close()
    assert not bad, f"{len(bad)} disease descriptions disagree with SEO4, e.g. {bad[:3]}"


def test_robots_txt_names_sitemap_and_every_part_returns_200(client):
    robots = client.get("/robots.txt").text
    assert "/sitemap.xml" in robots
    for part in _sitemap_parts(client):
        answer = client.get(part)
        assert answer.status_code == 200, part


def test_indexable_pages_do_not_link_404_or_noindex_without_nofollow(client, built):
    pages = [p for p in _all_sitemap_page_paths(client) if _PAGE.match(p) and not _noindex(client.get(p))]
    tab_hits = []
    bad_links = []
    checked = {}
    for address in pages:
        response = client.get(address)
        body = _body(response.text)
        for href in _HREF.findall(body):
            if _CROSS_TAB.search(f'href="{href}"'):
                tab_hits.append((address, href))
        for href in _HREF.findall(body):
            path = href.split("#", 1)[0]
            if not _PAGE.match(path.split("?", 1)[0]):
                continue
            if path not in checked:
                checked[path] = client.get(path)
            target = checked[path]
            if target.status_code == 404:
                bad_links.append((address, href, 404))
            elif _noindex(target) and not _anchor_has_nofollow(body, href):
                bad_links.append((address, href, "noindex"))
    assert not tab_hits, tab_hits[:8]
    assert not bad_links, bad_links[:12]

def test_protein_clue_rows_with_the_same_name_and_one_url_none_sort_without_error(monkeypatch):
    from moonlight import data_json, protein_page

    rows = [{"disease": "Same name", "slug": "noindex-one", "medicines": []},
            {"disease": "Same name", "slug": "indexable-one", "medicines": []}]
    monkeypatch.setattr(protein_page, "clues_answer", lambda *a, **k: {"rows": rows, "ending": "end"})
    monkeypatch.setattr(protein_page, "diseases_named", lambda pages, ids: {})
    monkeypatch.setattr(data_json, "_protein_disease_url",
                        lambda pages, slug, tab="": None if slug == "noindex-one" else data_json._disease_url(slug, tab))

    class Proteins:
        def clue_rows(self, _id):
            return []

    tabs = data_json.protein_tabs({"id": "P1", "slug": "p1"}, [], [], [], None, None, Proteins(), None)
    urls = [r["url"] for r in tabs["new_clues"]["rows"]]
    assert sorted(urls, key=lambda u: u or "") == urls
    assert urls == [None, f"{HOST}/disease/indexable-one?tab=clues"]


def test_the_rate_limit_is_on_and_googlebot_passes_it(live):
    """Ticket SWREC2: a 301st disease page from a plain client is 429; the same from Googlebot is 200."""
    plain = live[0]
    assert page_limit.enabled()
    assert "googlebot" not in plain.headers.get("user-agent", "").lower()
    path = next(p for p in _all_sitemap_page_paths(plain) if p.startswith("/disease/"))
    page_limit.forget()
    try:
        for _ in range(page_limit.MAX_AN_HOUR):
            assert plain.get(path).status_code == 200, path
        assert plain.get(path).status_code == 429, path
        assert plain.get(path, headers={"User-Agent": GOOGLEBOT}).status_code == 200, path
    finally:
        page_limit.forget()
