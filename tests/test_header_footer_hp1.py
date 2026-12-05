"""Tickets HP-1 and HP-2 (MAIN 8, 5 Dec). One header and one footer everywhere; the lists link to each other.

EXAMPLE (each line below is a test; saved files only, no network):
- Every page (home, disease, medicine, both indexes and their letter and search pages, /search, /corrections,
  the small pages) draws one header and one footer, both from moonlight/site_chrome.py.
- Header: the wordmark links home, then "Guide", then the search button (only with ONE_SEARCH_ENABLED on; it
  opens /search), then the sun/moon button. The tagline is on the home page only.
- "Guide" goes to /guide with GUIDE_PAGE_ENABLED on, otherwise to /?guide=1.
- With every switch off the home page is byte for byte web/index.html (as UI1 asks).
- In a real browser, at 360, 390 and 1280 px, day and night: every header target is at least 44 x 44, the
  header fits on one line, and the header, safety line, content and footer share one left edge.
- HP-2: /diseases links to /medicines (when medicine pages exist) and to the guide; /medicines links to
  /diseases and the guide, in words the site already shows. The disease page's "Diseases" crumb is a link.
"""

import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from moonlight import (api, corrections_page, disease_index, disease_page, fetch, medicine_page, one_search,
                       ot_copy, site_chrome, trials, version)

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_medicine_pages_med3 as med3  # noqa: E402  (its _row, _entry and RECORD)
import test_one_search_hp3 as hp3  # noqa: E402  (its small_names)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper as med3_site  # noqa: E402  (tests/med3/helper.py: the 18 proof diseases)

pytestmark = med3_site.MARKS  # the hand lists on, as MED3's site is built

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "web" / "index.html"
PROBE = ROOT / "tests" / "hp1" / "probe.js"
SWITCHES = (site_chrome.ONE_SEARCH_SETTING, site_chrome.GUIDE_PAGE_SETTING, api.MEDICINE_PAGES_SETTING)
TAGLINE = ("An open-source explorer of medicines and trials for any disease, "
           "built from public research data.")
WORDMARK = '<a class="wordmark" href="/">Moonlight</a>'
SEARCH_BUTTON = '<a class="search-btn" href="/search" aria-label="Search">'
INDEX = disease_index.Index([
    {"slug": "type-2-diabetes", "name": "Type 2 diabetes mellitus", "also_called": ["T2D"]},
    {"slug": "tuberculosis", "name": "Tuberculosis", "also_called": []},
    {"slug": "gout", "name": "Gout", "also_called": []}])
MEDICINE_INDEX = disease_index.Index([{"slug": "sildenafil", "name": "Sildenafil", "also_called": []}])


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """pages.sqlite for MED3's 18 proof diseases, so a real disease page can be drawn."""
    return med3_site.build_pages(tmp_path_factory.mktemp("hp1"))


@pytest.fixture
def with_disease_pages(built, monkeypatch):
    cut, pages = built
    monkeypatch.setenv(ot_copy.FILE_ENV, str(cut))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", med3_site.P4.refuse_http)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(pages))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(api, "_today", lambda: med3.TODAY)
    monkeypatch.setattr(version, "FINGERPRINT", med3_site.FIXED_FINGERPRINT)
    yield
    ot_copy.forget()
    api.forget_answers()


@pytest.fixture
def switches(monkeypatch):
    def set_to(*on):
        for name in SWITCHES:
            if name in on:
                monkeypatch.setenv(name, "1")
            else:
                monkeypatch.delenv(name, raising=False)
        api.forget_answers()
    set_to()
    yield set_to
    api.forget_answers()


def every_page(monkeypatch):
    """Every page type, drawn by the real builders and the real app. name -> HTML."""
    monkeypatch.setattr(api, "_one_search", hp3.small_names())
    monkeypatch.setattr(api, "_corrections_page", None)
    one_search.forget_everything()
    client = TestClient(api.app, follow_redirects=False)
    row = med3._row(approved=[med3._entry("MONDO_1", "gout", "Gout")])
    pages = {
        "home": client.get("/").text,
        "diseases": disease_index.landing(INDEX),
        "diseases-letter": disease_index.letter_page(INDEX, "T"),
        "diseases-search": disease_index.search_page(INDEX, "gout"),
        "medicines": disease_index.landing(MEDICINE_INDEX, kind=medicine_page.INDEX_KIND, other=True),
        "medicines-letter": disease_index.letter_page(MEDICINE_INDEX, "S", kind=medicine_page.INDEX_KIND),
        "medicines-search": disease_index.search_page(MEDICINE_INDEX, "sil", kind=medicine_page.INDEX_KIND),
        "medicine": medicine_page.render(row, med3.RECORD),
        "medicine-not-found": medicine_page.not_found_page(),
        "corrections": client.get("/corrections").text,
        "disease-not-found": disease_page.not_found_page(),
        "did-you-mean": disease_page.did_you_mean_page([("gout", "gout")]),
    }
    if api._pages is not None and api._pages.has_id("MONDO_0004979"):  # asthma, one of the proof diseases
        pages["disease"] = client.get("/disease/asthma").text
        pages["disease-trials"] = client.get("/disease/asthma?tab=trials").text
    if site_chrome.one_search_on():
        pages["search"] = client.get("/search?q=insulin").text
        pages["search-nothing"] = client.get("/search?q=zzzz").text
    return pages


def _the(tag, cls, page):
    found = re.findall(rf'<{tag} class="{cls}"[^>]*>.*?</{tag}>', page, re.S)
    assert len(found) == 1, (tag, len(found))
    return found[0]


# ---------------------------------------------------------- one header, one footer

@pytest.mark.parametrize("on", [(), (site_chrome.ONE_SEARCH_SETTING,), (site_chrome.GUIDE_PAGE_SETTING,),
                                (site_chrome.ONE_SEARCH_SETTING, site_chrome.GUIDE_PAGE_SETTING)])
def test_every_page_draws_the_one_header_and_footer(switches, monkeypatch, with_disease_pages, on):
    switches(*on)
    footer_row, footer_note = site_chrome.parts()["footer_row"], site_chrome.parts()["footer_note"]
    pages = every_page(monkeypatch)
    assert "disease" in pages and "disease-trials" in pages
    for name, page in pages.items():
        header = _the("header", "site-header", page)
        assert header == site_chrome.header(home=name == "home"), name
        footer = _the("footer", "site-footer", page)
        assert footer_row in footer and f'<div class="footer-note">{footer_note}' in footer, name
        assert footer.count('id="build-line"') == 1 and footer.count('id="release-line"') == 1, name


def test_the_header_is_wordmark_guide_search_and_theme_in_that_order(switches):
    switches(site_chrome.ONE_SEARCH_SETTING)
    header = site_chrome.header()
    at = [header.index(part) for part in (WORDMARK, '<a class="nav-link" href="/?guide=1">Guide</a>',
                                          SEARCH_BUTTON, '<button type="button" class="theme-btn"')]
    assert at == sorted(at)
    assert header.count("<a ") == 3 and header.count("<button") == 1


def test_the_search_button_is_there_only_with_one_search_on(switches, monkeypatch):
    for name, page in every_page(monkeypatch).items():
        assert SEARCH_BUTTON not in page and 'href="/search"' not in page, name
    switches(site_chrome.ONE_SEARCH_SETTING)
    for name, page in every_page(monkeypatch).items():
        assert page.count(SEARCH_BUTTON) == 1, name


def test_guide_goes_to_the_guide_page_only_with_its_switch_on(switches, monkeypatch):
    for name, page in every_page(monkeypatch).items():
        assert '<a class="nav-link" href="/?guide=1">Guide</a>' in page, name
    switches(site_chrome.GUIDE_PAGE_SETTING)
    for name, page in every_page(monkeypatch).items():
        assert '<a class="nav-link" href="/guide">Guide</a>' in page, name
        assert 'href="/?guide=1"' not in page, name


def test_the_tagline_is_on_the_home_page_only(switches, monkeypatch):
    for on in ((), SWITCHES):
        switches(*on)
        for name, page in every_page(monkeypatch).items():
            assert (TAGLINE in page) == (name == "home"), name
            assert page.count(WORDMARK) == 1, name


def test_with_every_switch_off_the_home_page_is_the_file(switches):
    served = TestClient(api.app, follow_redirects=False).get("/").text
    assert served == api._with_canonical(api._with_og_title(PAGE.read_text(encoding="utf-8"), api._og_title("")),
                                         "http://testserver", "")
    assert site_chrome.header(home=True) == site_chrome.parts()["header"]


def test_the_corrections_page_has_the_build_line_and_paper_link_like_every_page(switches, monkeypatch):
    monkeypatch.setattr(api.version, "FINGERPRINT", "0123456789ab")
    monkeypatch.setattr(api.version, "PAPER_URL", "https://example.org/paper")
    monkeypatch.setattr(api, "_corrections_page", None)
    page = TestClient(api.app).get("/corrections").text
    assert site_chrome.footer("0123456789ab", "https://example.org/paper") in page
    assert corrections_page.page_html().count("var d=document.documentElement") == 1  # CX1 kept


# ---------------------------------------------------------- HP-2: the lists link to each other

def _client(monkeypatch):
    monkeypatch.setattr(api, "_index", INDEX)
    monkeypatch.setattr(api, "_medicines", object())
    monkeypatch.setattr(api, "_medicine_index", MEDICINE_INDEX)
    return TestClient(api.app, follow_redirects=False)


def test_diseases_links_to_medicines_only_when_medicine_pages_exist_and_always_to_the_guide(switches, monkeypatch):
    client = _client(monkeypatch)
    off = client.get("/diseases").text
    assert 'href="/medicines"' not in off
    assert '<p class="ix-search">New here? <a href="/?guide=1">How to use Moonlight.</a></p>' in off
    switches(api.MEDICINE_PAGES_SETTING, site_chrome.GUIDE_PAGE_SETTING)
    on = client.get("/diseases").text
    assert '<p class="ix-search"><a href="/medicines">Browse medicines, A to Z</a></p>' in on
    assert '<p class="ix-search">New here? <a href="/guide">How to use Moonlight.</a></p>' in on


def test_medicines_links_to_diseases_and_the_guide(switches, monkeypatch):
    switches(api.MEDICINE_PAGES_SETTING)
    page = _client(monkeypatch).get("/medicines").text
    assert '<p class="ix-search"><a href="/diseases">Browse diseases, A to Z</a></p>' in page
    assert '<p class="ix-search">New here? <a href="/?guide=1">How to use Moonlight.</a></p>' in page


def test_the_new_links_use_words_the_site_already_shows():
    home = PAGE.read_text(encoding="utf-8")
    assert '<a href="/diseases">Browse diseases, A to Z</a>' in home
    assert "New here? <a href=\"#guide\" data-guide>How to use Moonlight.</a>" in home
    assert api.BROWSE_MEDICINES_LINE == '<p class="browse-line"><a href="/medicines">Browse medicines, A to Z</a></p>'


def test_the_disease_pages_diseases_crumb_is_a_link():
    source = (ROOT / "moonlight" / "disease_page.py").read_text(encoding="utf-8")
    assert '<li><a href="{esc(_letter_href(shown_name))}">{W104}</a>' in source
    assert disease_page._letter_href("Gout") == "/diseases/g"
    assert disease_page.W104 == "Diseases"


# ---------------------------------------------------------- in a real browser

def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def test_44_px_targets_one_line_and_one_left_edge_in_a_real_browser(switches, monkeypatch, with_disease_pages,
                                                                   tmp_path):
    node = _node()
    switches(*SWITCHES)
    files = {}
    pages = every_page(monkeypatch)
    assert "disease" in pages
    for name, page in pages.items():
        f = tmp_path / f"{name}.html"
        f.write_text(page, encoding="utf-8")
        files[name] = str(f)
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"pages": files, "widths": [360, 390, 1100, 1280]}))
    run = subprocess.run([node, str(PROBE), str(cfg)], capture_output=True, text=True, timeout=600, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    seen = json.loads(run.stdout)
    for name, widths in seen.items():
        for width, modes in widths.items():
            for mode, m in modes.items():
                where = (name, width, mode)
                assert m["headerCount"] == 1 and m["footerCount"] == 1, where
                assert m["brandFits"] and m["pageFits"], where
                assert m["tagline"] == (name == "home"), where
                for target, box in m["targets"].items():
                    assert box and box["shown"], (where, target)
                    assert box["height"] >= 44 and box["width"] >= 44, (where, target, box)
                # The words of the page start where the header, the safety line and the footer start.
                lefts = {m["header"]["left"], m["safety"]["left"], m["footer"]["left"], m["textLeft"]}
                assert len(lefts) == 1, (where, m["header"], m["safety"], m["footer"], m["textLeft"])
                assert m["targets"]["wordmark"]["left"] == m["header"]["left"], where
