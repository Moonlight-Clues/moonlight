"""Tickets HP-1 and HP-2 (MAIN 8, 5 Dec). One header and one footer everywhere; the lists link to each other.

EXAMPLE (each line below is a test; saved files only, no network):
- Every page (home, disease, medicine, both indexes and their letter and search pages, /search, /corrections,
  the small pages) draws one header and one footer, both from moonlight/site_chrome.py.
- Header: the wordmark links home, then "Guide", then the search button (only with ONE_SEARCH_ENABLED on; it
  opens /search), then the sun/moon button. The tagline is on the home page only.
- "Guide" goes to /guide with GUIDE_PAGE_ENABLED on, otherwise to /?guide=1.
- With every switch off the home page is byte for byte web/index.html (as UI1 asks).
- In a real browser, at 320 (MAIN 8: DA tests there), 360, 390, 1100 and 1280 px, day and night: every header target is at least 44 x 44, the
  header fits on one line, and the header, safety line, content and footer share one left edge.
- MAIN 8 (DA's check): one page of every type, drawn by the real app with the real facts (build, Paper,
  release), has the very same header bytes and the very same footer bytes (home's tagline aside). The home
  page's wordmark links home and its footer carries the data line too. A disease page's "Trial details
  checked" line is page content above the footer. The note's data words end in "Sources", linking to the guide.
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

from moonlight import (api, corrections_page, disease_index, disease_page, fetch, home_page, medicine_page, one_search,
                       ot_copy, protein_page, protein_shape, site_chrome, trials, version)

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_medicine_pages_med3 as med3  # noqa: E402  (its _row, _entry and RECORD)
import test_one_search_hp3 as hp3  # noqa: E402  (its small_names)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper as med3_site  # noqa: E402  (tests/med3/helper.py: the 18 proof diseases)
FACTS_26_09 = pathlib.Path(__file__).resolve().parent / "fixtures" / "medicine_facts_26_09.json"  # OT2: the facts of the 26.09 proof cut

pytestmark = med3_site.MARKS  # the hand lists on, as MED3's site is built

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "web" / "index.html"
PROBE = ROOT / "tests" / "hp1" / "probe.js"
SWITCHES = (site_chrome.ONE_SEARCH_SETTING, site_chrome.GUIDE_PAGE_SETTING, api.MEDICINE_PAGES_SETTING)
TAGLINE = ("An open-source explorer of medicines and trials for any disease, "
           "built from public research data.")
WORDMARK = '<a class="wordmark" href="/">Moonlight</a>'
SEARCH_BUTTON = '<a class="search-btn" href="/" aria-label="Search">'  # SRCH1: a link home without scripts, not /search
INDEX = disease_index.Index([
    {"slug": "type-2-diabetes", "name": "Type 2 diabetes mellitus", "also_called": ["T2D"]},
    {"slug": "tuberculosis", "name": "Tuberculosis", "also_called": []},
    {"slug": "gout", "name": "Gout", "also_called": []}])
MEDICINE_INDEX = disease_index.Index([{"slug": "sildenafil", "name": "Sildenafil", "also_called": []}])


MP2 = med3_site.load_script("build_medicines")
PP1 = med3_site.load_script("build_proteins")  # MAIN 8: the protein page (PP-2) carries the one header and footer too
PAPER = "https://doi.org/10.5281/zenodo.24549100"


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """pages.sqlite for MED3's 18 proof diseases, so a real disease page can be drawn."""
    return med3_site.build_pages(tmp_path_factory.mktemp("hp1"))


@pytest.fixture(scope="module")
def medicines_file(built, tmp_path_factory):
    """medicines.sqlite built from those pages, as the image builds it."""
    cut, pages = built
    folder = tmp_path_factory.mktemp("hp1_medicines")
    links, out = folder / "clue_links.jsonl", folder / "medicines.sqlite"
    rebuilt = med3_site.build_pages(folder, clue_links=links)[1]
    MP2.build(rebuilt, cut, out, log=lambda line: None, clue_links=links,
              facts=FACTS_26_09, addresses=MP2.DEFAULT_ADDRESSES)
    PP1.build(rebuilt, out, cut, folder / "proteins.sqlite", log=lambda line: None)  # as the image builds it
    return out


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
        for name in SWITCHES + (home_page.SETTING,):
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
    footer_row = site_chrome.parts()["footer_row"]
    footer_note = re.search(r'<div class="footer-note">(.*?)</div>', site_chrome.footer()).group(1)
    footer_note = footer_note.removesuffix("</span>")  # FTR1: Paper (when there is one) comes inside the links' span, before its end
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
    header = site_chrome.header()  # SRCH1: not the home page's, which has no search icon
    at = [header.index(part) for part in (WORDMARK, '<a class="nav-link" href="/?guide=1">Guide</a>',
                                          SEARCH_BUTTON, '<button type="button" class="theme-btn"')]
    assert at == sorted(at)
    assert header.count("<a ") == 3 and header.count("<button type=") == 1  # SRCH1: the box's own button is in the script


def test_the_search_button_is_there_only_with_one_search_on(switches, monkeypatch):
    for name, page in every_page(monkeypatch).items():
        assert SEARCH_BUTTON not in page and 'class="search-btn"' not in page, name
    switches(site_chrome.ONE_SEARCH_SETTING)
    for name, page in every_page(monkeypatch).items():
        assert page.count(SEARCH_BUTTON) == (0 if name == "home" else 1), name  # SRCH1: the home box is the search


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


def test_with_every_switch_off_the_home_page_is_the_file_with_the_footers_facts(switches, monkeypatch):
    """MAIN 8: the home footer is every page's footer, so the server writes its build, Paper and data line.
    Everything else, the header included, is byte for byte the file. With no facts it is the file exactly."""
    file = PAGE.read_text(encoding="utf-8")
    served = TestClient(api.app, follow_redirects=False).get("/").text
    with_facts = site_chrome.with_home_chrome(file, **api._index_extras())
    assert served == api._with_canonical(api._with_og_title(with_facts, api._og_title("")), "http://testserver", "")
    assert site_chrome.header(home=True) == site_chrome.parts()["header"]
    assert site_chrome.with_home_chrome(file) == file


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


# AF1: the disease page's trials tab at 320 px used to run past the screen (a trial row's phase label,
# span.phase-t, did not wrap). The label wraps now, and the tests below watch it on every proof disease.


def _probe(node, pages, widths, tmp_path):
    files = {}
    for name, page in pages.items():
        f = tmp_path / f"{name}.html"
        f.write_text(page, encoding="utf-8")
        files[name] = str(f)
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"pages": files, "widths": widths}))
    run = subprocess.run([node, str(PROBE), str(cfg)], capture_output=True, text=True, timeout=600, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_af1_the_disease_pages_trials_tab_fits_at_320(switches, monkeypatch, with_disease_pages, tmp_path):
    node = _node()
    switches(*SWITCHES, home_page.SETTING)
    page = every_page(monkeypatch)["disease-trials"]
    for mode, m in _probe(node, {"disease-trials": page}, [320], tmp_path)["disease-trials"]["320"].items():
        assert m["pageFits"], "page wider than the screen: " + json.dumps({"mode": mode, **m["numbers"]})


def test_af1_every_proof_disease_trials_tab_fits_at_320(switches, monkeypatch, with_disease_pages, tmp_path):
    """The 18 proof diseases' trials tabs, day and night, at 320 (13 of them ran 5 to 14 px past the edge)."""
    node = _node()
    switches(*SWITCHES, home_page.SETTING)
    client = TestClient(api.app, follow_redirects=False)
    pages = {slug: client.get(f"/disease/{slug}?tab=trials").text for _id, slug in med3_site.proof_slugs()}
    assert len(pages) == 18 and all("phase-t" in page or "study-row" not in page for page in pages.values())
    for slug, widths in _probe(node, pages, [320], tmp_path).items():
        for mode, m in widths["320"].items():
            assert m["pageFits"], (slug, mode, "page wider than the screen: " + json.dumps(m["numbers"]))


def test_44_px_targets_one_line_and_one_left_edge_in_a_real_browser(switches, monkeypatch, with_disease_pages,
                                                                   tmp_path):
    node = _node()
    switches(*SWITCHES, home_page.SETTING)  # MAIN 8: HP-4's home on too, with the shared header
    pages = every_page(monkeypatch)
    assert "disease" in pages and "disease-trials" in pages
    seen = _probe(node, pages, [320, 360, 390, 1100, 1280], tmp_path)
    for name, widths in seen.items():
        for width, modes in widths.items():
            for mode, m in modes.items():
                where = (name, width, mode)
                assert m["headerCount"] == 1 and m["footerCount"] == 1, where
                # MAIN 8: a failing size prints its numbers (page width, the header row's parts, gaps and padding,
                # and every element past the screen), so CI's browser shows what pushes.
                numbers = json.dumps({"where": where, **m["numbers"]})  # a plain string: pytest prints it whole
                assert m["numbers"]["fontLoaded"], "the site's font did not load: " + numbers
                assert m["brandFits"], "header row wider than its box: " + numbers
                assert m["pageFits"], "page wider than the screen: " + numbers
                assert m["tagline"] == (name == "home"), where
                for target, box in m["targets"].items():
                    if target == "search" and name == "home":
                        assert box is None, where  # SRCH1: the home page's own box is the search
                        continue
                    assert box and box["shown"], (where, target)
                    assert box["height"] >= 44 and box["width"] >= 44, (where, target, box)
                if name == "home":
                    assert m["paper"] and m["paper"]["shown"], where  # the real paper_url: the footer has Paper
                if m["paper"]:
                    assert m["paper"]["width"] >= 44, (where, "paper", m["paper"])  # MAIN 8: 44 px wide
                crowded = m["crowdedTheme"]  # MAIN 8: the theme button keeps its 44 x 44 when the row is full
                assert crowded["width"] >= 44 and crowded["height"] >= 44, (where, "crowded theme", crowded)
                # The words of the page start where the header, the safety line and the footer start.
                lefts = {m["header"]["left"], m["safety"]["left"], m["footer"]["left"], m["textLeft"]}
                assert len(lefts) == 1, (where, m["header"], m["safety"], m["footer"], m["textLeft"])
                assert m["targets"]["wordmark"]["left"] == m["header"]["left"], where


# ---------------------------------------------------------- MAIN 8: byte-identical across page types

def _every_page_from_the_app(monkeypatch, medicines_file):
    """One page of every type, each asked of the real app with every switch on and the real footer facts."""
    medicines = medicine_page.Medicines.open(medicines_file)
    monkeypatch.setattr(api, "_medicines", medicines)
    monkeypatch.setattr(api, "_medicine_index", medicine_page.index_of(medicines))
    proteins = protein_page.Proteins.open(medicines_file.parent / "proteins.sqlite")
    monkeypatch.setattr(api, "_proteins", proteins)
    monkeypatch.setattr(api, "_protein_medicines", medicines)
    monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(medicines_file.parent / "no_shape_ids.json"))
    monkeypatch.setenv(protein_shape.SETTING, "1")
    protein = sorted(r["slug"] for r in proteins._all("select slug from protein"))[0]
    monkeypatch.setattr(api, "_index", disease_index.Index(
        [{"slug": slug, "name": slug.replace("-", " ").capitalize(), "also_called": []}
         for _id, slug in med3_site.proof_slugs()], release="26.09"))
    monkeypatch.setattr(api, "_one_search", hp3.small_names())
    monkeypatch.setattr(api, "_corrections_page", None)
    monkeypatch.setattr(version, "PAPER_URL", PAPER)
    one_search.forget_everything()
    client = TestClient(api.app, follow_redirects=False)
    medicine = sorted(row["slug"] for row in medicines.listed())[0]
    # GUIDE_PAGE_ENABLED is on (every switch on): the guide is its own page, /guide (HP-6).
    addresses = {"home": "/", "guide": "/guide", "disease": "/disease/asthma",
                 "protein": "/protein/" + protein, "protein-not-found": "/protein/no-such-page",
                 "disease-trials": "/disease/asthma?tab=trials", "disease-not-found": "/disease/no-such-page",
                 "diseases": "/diseases", "diseases-letter": "/diseases/a", "diseases-search": "/diseases/search?q=as",
                 "medicines": "/medicines", "medicines-letter": "/medicines/" + medicine[0],
                 "medicines-search": "/medicines/search?q=" + medicine[:3], "medicine": "/medicine/" + medicine,
                 "medicine-not-found": "/medicine/no-such-page", "search": "/search?q=insulin",
                 "search-nothing": "/search?q=zzzz", "corrections": "/corrections"}
    pages = {}
    for name, address in addresses.items():
        answer = client.get(address)
        assert answer.status_code in (200, 404), (name, answer.status_code)
        pages[name] = answer.text
    return pages


def test_one_page_of_every_type_has_byte_identical_header_and_footer(switches, monkeypatch, with_disease_pages,
                                                                     medicines_file):
    switches(*SWITCHES)
    pages = _every_page_from_the_app(monkeypatch, medicines_file)
    tagline = site_chrome.parts()["tagline"]
    headers = {name: _the("header", "site-header", page).replace(tagline, "", 1 if name in ("home", "guide") else 0)
               for name, page in pages.items()}
    # SRCH1: the home page's header is the others' without the search icon and its script (its own box is the search).
    icon = site_chrome.search_button()
    assert icon in headers["disease"] and "search-btn" not in headers["home"]
    headers["home"] = headers["home"].replace('</nav>', icon + '</nav>', 1)
    footers = {name: _the("footer", "site-footer", page) for name, page in pages.items()}
    assert len(set(headers.values())) == 1, sorted(set(headers.values()))
    assert len(set(footers.values())) == 1, {f: [n for n in footers if footers[n] == f] for f in set(footers.values())}
    footer = footers["home"]
    assert footer == site_chrome.footer(med3_site.FIXED_FINGERPRINT, PAPER, "26.09")
    assert "Build 000000000000" in footer and "Data: Open Targets release 26.09" in footer
    assert '<a href="/corrections">Corrections</a>' in footer and '<a id="paper-link" href="' + PAPER in footer
    assert ('<a id="data-link" href="https://doi.org/10.5281/zenodo.24960362"' in footer
            and ">MCP Server</a>.</div>" in footer)  # FTR2: Paper & Dataset, and the AI line
    assert 'id="release-line">Data: Open Targets release 26.09</div>' in footer  # shown, not hidden
    assert ("Data from Open Targets, ClinicalTrials.gov and other public sources: "
            '<span class="footer-links"><a href="/guide#sources">Sources</a>') in footer  # FTR1: the links are one group
    assert WORDMARK in headers["home"] and tagline in pages["home"] and tagline not in pages["disease"]


def test_the_sources_link_goes_to_todays_guide_while_the_guide_page_is_off(switches):
    assert ("other public sources: <span class=\"footer-links\"><a href=\"/?guide=1\">Sources</a>") in site_chrome.footer()
    switches(site_chrome.GUIDE_PAGE_SETTING)
    assert ("other public sources: <span class=\"footer-links\"><a href=\"/guide#sources\">Sources</a>") in site_chrome.footer()


def test_the_trial_details_line_is_page_content_above_the_footer(switches, monkeypatch, with_disease_pages):
    page = TestClient(api.app).get("/disease/asthma?tab=trials").text
    line = re.search(r'<div class="trials-checked-line" id="trials-checked-line">Trial details checked [^<]+</div>',
                     page)
    assert line, "the disease page names the day its trial details were checked"
    assert page.count('id="trials-checked-line"') == 1
    assert line.start() < page.index("</main>") < page.index('<footer class="site-footer">')
    assert "trials-checked-line" not in _the("footer", "site-footer", page)
    home = PAGE.read_text(encoding="utf-8")
    results = home[home.index('<section id="results"'):home.index("</main>")]
    assert '<div class="trials-checked-line" id="trials-checked-line" hidden></div>' in results
    assert "trials-checked-line" not in _the("footer", "site-footer", home)
