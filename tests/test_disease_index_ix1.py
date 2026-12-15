"""Ticket IX1 (MAIN 7): the disease index, /diseases, and its own search.

No network. A small pages file is filled here with P4's own table layout
(build_pages.SCHEMA), so names, levels and "Also called" names are exact.
The real 26.09 list (3,273 listed pages) is checked in test_disease_index_ix1_real.py.
"""

import gzip
import html as html_lib
import importlib.util
import json
import pathlib
import re
import sqlite3
import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_index, disease_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
SAFETY = ("For learning and research exploration, not medical advice. Never start, stop or change any "
          "medicine without a doctor.")


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P4 = _load("build_pages")
G6 = _load("build_sitemap")
IX1 = _load("build_disease_index")

# (id, slug, level, name, also called)
ROWS = [
    ("EFO_0007411", "orthomyxoviridae-infectious-disease", "listed", "Orthomyxoviridae infectious disease",
     ["Orthomyxoviridae Infections", "flu", "influenza"]),
    ("MONDO_0007739", "huntington-disease", "listed", "Huntington disease",
     ["HD", "Huntington chorea", "Huntington's disease", "Huntington's"]),
    ("MONDO_0011299", "huntington-disease-like-1", "listed", "Huntington disease-like 1",
     ["Huntington's disease-like 1"]),
    ("MONDO_0005148", "type-2-diabetes-mellitus", "listed", "type 2 diabetes mellitus", ["T2D", "type 2 diabetes"]),
    ("MONDO_0005147", "type-1-diabetes-mellitus", "listed", "type 1 diabetes mellitus", ["T1D"]),
    ("MONDO_0000010", "mucopolysaccharidosis-type-10", "listed", "Mucopolysaccharidosis type 10", []),
    ("MONDO_0000002", "mucopolysaccharidosis-type-2", "listed", "Mucopolysaccharidosis type 2", []),
    ("MONDO_0000021", "spinocerebellar-ataxia-type-21", "listed", "Spinocerebellar ataxia type 21", []),
    ("MONDO_0000022", "22q11-2-deletion-syndrome", "listed", "22q11.2 deletion syndrome", []),
    ("MONDO_0000015", "15q11q13-microduplication-syndrome", "listed", "15q11q13 microduplication syndrome", []),
    ("MONDO_0000099", "quadriplegia", "listed", "Quadriplegia", []),
    ("MONDO_0000100", "cadasil", "listed", "CADASIL", []),
    ("MONDO_0000101", "cachexia", "listed", "cachexia", []),
    ("MONDO_0000102", "calcification", "listed", "Calcification", []),
    ("MONDO_0000103", "vitamin-b12-deficiency", "listed", "Vitamin B12 deficiency", []),
    ("MONDO_0000104", "vitamin-b-deficiency", "listed", "Vitamin B deficiency", []),
    ("MONDO_0000105", "kept-but-unlisted", "unlisted", "Influenza kept but unlisted", ["flu"]),
    ("EFO_0004352", "mortality", "listed", "mortality", []),  # a measurement: never listed
    ("GSSO_000703", None, "unlisted", "a skipped id", []),
]
LONG = "Very long disease name " * 8  # wraps, never cut


def _pages(path, rows):
    lite = sqlite3.connect(path)
    lite.executescript(P4.SCHEMA)
    lite.execute("insert into build values ('release', '26.09')")
    for disease_id, slug, level, name, also in rows:
        facts = json.dumps({"about_disease": {"also_called": also}})
        lite.execute("insert into page values (?,?,?,?,'26.09',0,0,0,0,0,0,0,0,0,0,0,0,?,'[]')",
                     (disease_id, slug, level, name, facts))
    lite.commit()
    lite.close()
    return path


ADDRESSES = {"slugs": {}, "measurements": ["EFO_0004352"]}


def _c_rows(n):
    """n listed names under C, spread over three two-letter groups."""
    heads = ["Ca", "Ch", "Co"]
    return [(f"MONDO_9{i:06d}", f"c-disease-{i}", "listed", f"{heads[i % 3]}disease {i}", []) for i in range(n)]


@pytest.fixture
def built(tmp_path):
    pages = _pages(tmp_path / "pages.sqlite", ROWS + _c_rows(201) +
                   [("MONDO_0000200", "very-long", "listed", LONG.strip(), [])])
    sitemap = tmp_path / "sitemap"
    G6.build(pages, sitemap, addresses=ADDRESSES, with_index=True)
    out = tmp_path / "index" / "diseases.json"
    result = IX1.build(pages, out, sitemap=sitemap, addresses=ADDRESSES)
    return {"pages": pages, "sitemap": sitemap, "index": out, "result": result}


@pytest.fixture
def site(built, monkeypatch):
    monkeypatch.setattr(api, "_index", disease_index.Index.open(built["index"]))
    monkeypatch.setattr(api, "_pages", None)
    monkeypatch.delenv("CANONICAL_HOST", raising=False)
    yield TestClient(api.app, follow_redirects=False)


def _locs(path):
    return [e.text for e in ET.parse(path).getroot().findall("s:url/s:loc", NS)]


def _names(page):
    """The names in the page's list, in order, as shown."""
    found = re.search(r'<div id="list" tabindex="-1">(.*?)</div><div class="ix-step">', page, re.S)
    assert found, "no list"
    return [html_lib.unescape(n) for n in re.findall(r'<a href="/disease/[^"]+">([^<]+)</a>', found.group(1))]


def _hits(page):
    """(name, also-called line or None) of each search result, in order."""
    out = []
    for body in re.findall(r'<a class="ix-hit" href="/disease/[^"]+">(.*?)</a>', page, re.S):
        name = html_lib.unescape(re.search(r"<span>([^<]+)</span>", body).group(1))
        also = re.search(r'<span class="ix-also">([^<]+)</span>', body)
        out.append((name, html_lib.unescape(also.group(1)) if also else None))
    return out


# ------------------------------------------------------------ the build

def test_the_index_lists_exactly_the_sitemaps_disease_pages(built):
    index = json.loads(built["index"].read_text())
    slugs = sorted(r["slug"] for r in index["rows"])
    sitemap = sorted(u.rsplit("/", 1)[-1] for u in _locs(built["sitemap"] / "sitemap-1.xml") if "/disease/" in u)
    assert slugs == sitemap and len(slugs) == len(set(slugs))
    assert built["result"]["sitemap"]["missing"] == [] and built["result"]["sitemap"]["extra"] == []
    for never in ("kept-but-unlisted", "mortality"):
        assert never not in slugs


def test_the_build_stops_when_the_sitemap_and_the_index_differ(built, tmp_path):
    part = built["sitemap"] / "sitemap-1.xml"
    part.write_text(part.read_text().replace("/disease/cadasil<", "/disease/not-a-page<"))
    with pytest.raises(IX1.Stop):
        IX1.build(built["pages"], tmp_path / "again.json", sitemap=built["sitemap"], addresses=ADDRESSES)
    assert not (tmp_path / "again.json").exists()


def test_a_name_that_starts_with_neither_a_letter_nor_a_number_stops_the_build(tmp_path):
    # EMP1b (MAIN 8, 5 Dec): leading punctuation is skipped now ("(odd) disease" is filed under O);
    # a name with nothing left after it still stops the build.
    pages = _pages(tmp_path / "pages.sqlite", [("MONDO_1", "odd", "listed", "(+)-", [])])
    with pytest.raises(IX1.Stop):
        IX1.build(pages, tmp_path / "out.json", addresses=ADDRESSES)


def test_the_sitemap_holds_the_landing_and_each_letter_page_but_never_search(built):
    locs = _locs(built["sitemap"] / "sitemap-1.xml")
    index_pages = [u for u in locs if "/diseases" in u]
    assert index_pages[0] == "https://moonlightclues.com/diseases"
    assert index_pages[1:] == [f"https://moonlightclues.com/diseases/{k}"
                               for k in ("0-9", "c", "h", "m", "o", "q", "s", "t", "v")]
    assert not any("search" in u for u in locs)


def test_the_sitemap_script_alone_still_writes_disease_pages_only():
    """G6's own tests call build() without the index; nothing changes for them."""
    assert G6.make(["a"]) == G6.make(["a"], index=())


# ------------------------------------------------------------ addresses

@pytest.mark.parametrize("path", ["/disease", "/disease/", "/diseases/"])
def test_no_slug_goes_to_the_index(site, path):
    r = site.get(path)
    assert r.status_code == 301 and r.headers["location"] == "/diseases"


def test_a_capital_letter_goes_to_the_small_one(site):
    r = site.get("/diseases/C")
    assert r.status_code == 301 and r.headers["location"] == "/diseases/c"


@pytest.mark.parametrize("path", ["/diseases/anything-else", "/diseases/b", "/diseases/09", "/diseases/ab"])
def test_anything_else_is_the_not_found_page(site, path):
    r = site.get(path)
    assert r.status_code == 404 and disease_page.W201 in r.text and r.headers["x-robots-tag"] == "noindex"


def test_with_no_index_file_there_is_no_index_page(monkeypatch):
    monkeypatch.setattr(api, "_index", None)
    client = TestClient(api.app, follow_redirects=False)
    assert client.get("/diseases").status_code == 404
    assert client.get("/diseases/search?q=flu").status_code == 404


# ------------------------------------------------------------ the landing

def test_the_landing_is_the_letter_grid_with_counts_0_9_first(site):
    page = site.get("/diseases").text
    cells = re.findall(r'<li><a href="(/diseases/[^"]+)"><b>([^<]+)</b><small>([^<]+)</small></a></li>', page)
    assert cells[0] == ("/diseases/0-9", "0–9", "2")
    assert [c[1] for c in cells] == ["0–9", "C", "H", "M", "O", "Q", "S", "T", "V"]
    assert ("/diseases/c", "C", "204") in cells  # 201 made-up names, CADASIL, Cachexia, Calcification
    assert ("/diseases/v", "V", "3") in cells
    assert 'id="list"' in page and 'class="ix-list' not in page  # the grid, no rows


def test_the_landing_counts_add_up_to_every_row(site, built):
    page = site.get("/diseases").text
    counts = [int(n) for n in re.findall(r"<small>([0-9,]+)</small></a></li>", page)[:9]]
    assert sum(counts) == built["result"]["rows"]


def test_the_landing_words_title_description_canonical_and_robots(site, built):
    page = site.get("/diseases").text
    n = built["result"]["rows"]
    assert "<title>Diseases A to Z: approved medicines and trials | Moonlight</title>" in page
    assert (f'<meta name="description" content="An A to Z list of {n} diseases with at least one approved '
            'medicine or trial, according to Open Targets and ClinicalTrials.gov. Not medical advice.">') in page
    assert page.count('rel="canonical"') == 1
    assert '<link rel="canonical" href="https://moonlightclues.com/diseases">' in page
    assert '<meta name="robots" content="index">' in page
    assert disease_index.X2 in page and disease_index.X5 in page
    assert SAFETY in page


# ------------------------------------------------------------ letter pages

def test_a_letter_page_lists_its_names_in_natural_order_whatever_the_capitals(site):
    names = _names(site.get("/diseases/m").text)
    assert names == ["Mucopolysaccharidosis type 2", "Mucopolysaccharidosis type 10"]
    names = _names(site.get("/diseases/v").text)
    # DW3's own sort (count.py) and mockups: "Vitamin B12" before "Vitamin B deficiency".
    # INDEX_DESIGN.md's prose says the other way round; flagged in the PR.
    assert names == [LONG.strip(), "Vitamin B12 deficiency", "Vitamin B deficiency"]
    names = _names(site.get("/diseases/t").text)
    assert names == ["Type 1 diabetes mellitus", "Type 2 diabetes mellitus"]


def test_the_first_letter_is_shown_as_a_capital(site):
    assert "Cachexia" in _names(site.get("/diseases/c").text)


def test_a_letter_over_200_names_gets_two_letter_headings_and_one_at_200_does_not(site):
    page = site.get("/diseases/c").text
    assert re.findall(r'<li><a href="#([a-z0-9-]+)">([^<]+)<small>', page) == [("ca", "Ca"), ("ch", "Ch"), ("co", "Co")]
    for key in ("ca", "ch", "co"):
        assert f'<section class="ix-sec" id="{key}">' in page
    assert page.count('<a href="#top">↑ Top</a>') == 3
    assert disease_index.SPLIT_OVER == 200
    small = site.get("/diseases/h").text
    assert 'class="ix-jump"' not in small and 'class="ix-sec"' not in small


def test_the_letter_page_words_title_description_canonical(site):
    page = site.get("/diseases/m").text
    assert "<title>Diseases starting with M | Moonlight</title>" in page
    assert ('content="2 diseases starting with M, from Mucopolysaccharidosis type 2 to Mucopolysaccharidosis '
            'type 10. Each page lists approved medicines and trials. Not medical advice."') in page
    assert '<link rel="canonical" href="https://moonlightclues.com/diseases/m">' in page
    assert '<meta name="robots" content="index">' in page
    # REFRESH1: the count is one gold number, then the rest of the sentence
    assert '<b class="ix-num">2</b><p class="ix-numl">diseases start with M.</p>' in page
    one = site.get("/diseases/q").text
    assert '<b class="ix-num">1</b><p class="ix-numl">disease starts with Q.</p>' in one  # REFRESH1
    digits = site.get("/diseases/0-9").text
    assert "<title>Diseases starting with a number | Moonlight</title>" in digits
    assert '<b class="ix-num">2</b><p class="ix-numl">diseases start with a number.</p>' in digits  # REFRESH1
    assert _names(digits) == ["15q11q13 microduplication syndrome", "22q11.2 deletion syndrome"]


def test_each_page_has_the_skip_link_first_and_the_search_form(site):
    for path in ("/diseases", "/diseases/c", "/diseases/m", "/diseases/search?q=flu"):
        page = site.get(path).text
        body = page[page.index("<body"):]
        first_link = re.search(r"<(a|input|button)\b[^>]*>", body).group(0)
        assert first_link == '<a class="ix-skip" href="#list">'
        assert 'id="list"' in page
        assert '<form class="ix-form" method="get" action="/diseases/search" role="search">' in page
        assert '<label for="ix-q" class="fine muted">Search by disease name</label>' in page
        assert re.search(r'<input id="ix-q" name="q" type="search"', page)


def test_rows_show_the_name_only(site):
    page = site.get("/diseases/h").text
    assert '<li><a href="/disease/huntington-disease">Huntington disease</a></li>' in page


def test_the_letter_page_steps_and_other_letters(site):
    page = site.get("/diseases/m").text
    assert '<div class="ix-step"><a href="/diseases/h">← H</a><a href="/diseases/o">O →</a></div>' in page
    assert '<a href="/diseases/m" aria-current="page">' in page
    first = site.get("/diseases/0-9").text
    assert '<div class="ix-step"><span></span><a href="/diseases/c">C →</a></div>' in first


def test_index_pages_are_drawn_with_no_script_of_their_own(site):
    for path in ("/diseases", "/diseases/c", "/diseases/search?q=flu"):
        page = site.get(path).text
        scripts = re.findall(r"<script\b[^>]*>", page)
        # Only the visit counter's guard and tag (the site's one outside asset), as on the not-found page.
        # NV1: plus the tiny night-view script in the head (the sun/moon button), first.
        assert len(scripts) == 3 and scripts[0] == "<script>" and "cloud.umami.is" in scripts[2]


def test_the_letter_page_html_is_under_30_kb_gzipped(site):
    for path in ("/diseases", "/diseases/c"):
        assert len(gzip.compress(site.get(path).content)) <= 30 * 1024


# ------------------------------------------------------------ search

def _search(site, q):
    r = site.get("/diseases/search", params={"q": q})
    assert r.status_code == 200
    assert r.headers["x-robots-tag"] == "noindex" and '<meta name="robots" content="noindex">' in r.text
    assert 'rel="canonical"' not in r.text
    return r.text


def test_flu_finds_orthomyxoviridae_through_its_other_name(site):
    page = _search(site, "flu")
    assert _hits(page)[0] == ("Orthomyxoviridae infectious disease", "also called flu")
    assert "Influenza kept but unlisted" not in page  # unlisted pages are never found here


def test_huntington_finds_the_disease_then_the_names_that_start_with_it(site):
    assert _hits(_search(site, "Huntington")) == [("Huntington disease", None), ("Huntington disease-like 1", None)]


@pytest.mark.parametrize("q", ["huntington's", "Huntington’s", "  HUNTINGTON'S "])
def test_an_apostrophe_finds_the_exact_other_name(site, q):
    assert _hits(_search(site, q))[0] == ("Huntington disease", "also called Huntington's")


def test_huntingtons_disease_names_the_other_name_it_was_found_by(site):
    assert _hits(_search(site, "huntington's disease"))[0] == ("Huntington disease", "also called Huntington's disease")


def test_type_2_comes_in_natural_order_and_not_inside_type_21(site):
    hits = [name for name, _ in _hits(_search(site, "type 2"))]
    assert hits == ["Type 2 diabetes mellitus", "Mucopolysaccharidosis type 2"]


def test_the_order_is_exact_name_exact_synonym_starts_with_then_holds():
    index = disease_index.Index([
        {"slug": "holds", "name": "Severe gout attack", "also_called": []},
        {"slug": "starts", "name": "Gout flare", "also_called": []},
        {"slug": "synonym", "name": "Podagra", "also_called": ["gout"]},
        {"slug": "exact", "name": "Gout", "also_called": []},
    ])
    assert [r["slug"] for r, _ in index.search("gout")] == ["exact", "synonym", "starts", "holds"]


def test_at_most_50_results():
    index = disease_index.Index([{"slug": f"s{i}", "name": f"Thing {i}", "also_called": []} for i in range(80)])
    found = index.search("thing")
    assert len(found) == 50 and found[0][0]["name"] == "Thing 0" and found[9][0]["name"] == "Thing 9"


def test_zzzz_finds_nothing_and_says_so_with_a_link_back(site):
    page = _search(site, "zzzz")
    assert _hits(page) == []
    assert '<p class="ix-none" role="status">No disease found</p>' in page
    assert '<a href="/diseases">Back to Diseases, A to Z</a>' in page


def test_the_query_is_kept_in_the_box_and_written_safely(site):
    page = _search(site, '<b>"flu"</b>')
    assert "<b>" not in page.split("<main", 1)[1].split("</main>", 1)[0].replace("<b>0", "")
    assert 'value="&lt;b&gt;&quot;flu&quot;&lt;/b&gt;"' in page


def test_an_empty_search_shows_the_box_and_the_way_back(site):
    page = _search(site, "")
    assert "No disease found" not in page and 'action="/diseases/search"' in page


# ------------------------------------------------------------ the rest of the site

def test_robots_txt_is_unchanged(site, monkeypatch):
    monkeypatch.delenv(api.SITEMAP_SETTING, raising=False)
    assert site.get("/robots.txt").text == (
        "User-agent: ClaudeBot\nDisallow: /\n\nUser-agent: GPTBot\nDisallow: /\n\nUser-agent: meta-externalagent\nDisallow: /\n\nUser-agent: CCBot\nDisallow: /\n\nUser-agent: Google-Extended\nDisallow: /\n\nUser-agent: Applebot-Extended\nDisallow: /\n\nUser-agent: Reflectionbot\nDisallow: /\n\nUser-agent: DataForSeoBot\nDisallow: /\n\nUser-agent: MJ12bot\nDisallow: /\n\n"  # BOT1
        "User-agent: *\nDisallow: /api/\n")
    monkeypatch.setenv(api.SITEMAP_SETTING, "1")
    assert site.get("/robots.txt").text == ("User-agent: ClaudeBot\nDisallow: /\n\nUser-agent: GPTBot\nDisallow: /\n\nUser-agent: meta-externalagent\nDisallow: /\n\nUser-agent: CCBot\nDisallow: /\n\nUser-agent: Google-Extended\nDisallow: /\n\nUser-agent: Applebot-Extended\nDisallow: /\n\nUser-agent: Reflectionbot\nDisallow: /\n\nUser-agent: DataForSeoBot\nDisallow: /\n\nUser-agent: MJ12bot\nDisallow: /\n\n"  # BOT1
                                            "User-agent: *\nAllow: /\nDisallow: /api/\n\n"
                                            "Sitemap: https://moonlightclues.com/sitemap.xml\n")


def test_the_home_page_search_is_a_plain_form_to_the_same_results_page():
    page = (ROOT / "web" / "index.html").read_text()
    form = re.search(r"<form id=\"search-form\"[^>]*>", page).group(0)
    assert 'method="get"' in form and 'action="/diseases/search"' in form
    assert re.search(r'<input id="disease-search" name="q" type="search"', page)
    assert '<a href="/diseases">Browse diseases, A to Z</a>' in page


def test_a_disease_pages_breadcrumb_links_to_its_letter_page():
    assert disease_page._letter_href("Pulmonary arterial hypertension") == "/diseases/p"
    assert disease_page._letter_href("22q11.2 deletion syndrome") == "/diseases/0-9"
    assert disease_page._letter_href("Échinococcose") == "/diseases/e"
    assert disease_page._letter_href("(+)-") == "/diseases"  # EMP1b: nothing left to file
    assert disease_page._letter_href("(odd)") == "/diseases/o"  # EMP1b: leading punctuation skipped
