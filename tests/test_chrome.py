"""Ticket CHROME1. The chrome (every page's header and footer), checked in one place.

Shreshth (8 Dec, 14:27 IST): "Footers will invariably change, this cannot be the process." tests/chrome.py holds the
chrome's pieces; this file checks them once: their text, their links, their order, and, in a real browser, their tap
areas and lines at 390 and 1440 px (and every width HP-1, FTR1 and FTR2 measured), day and night. Every other test
takes the chrome out (tests/chrome.py's without_chrome() and sha()) or asks tests/chrome.py for it.

A change to the header or footer: change web/index.html (and moonlight/site_chrome.py if it draws the change), then
tests/chrome.py's pieces and, where the words, links or order a reader sees change, this file. Then run
scripts/chrome_check.sh (CONTRIBUTING.md) before the pull request opens.

Moved here (old place -> here):
- tests/test_header_footer_hp1.py: every page draws the one header and footer; the header's order; the search button
  only with ONE_SEARCH_ENABLED; Guide's address; the tagline on the home page only; the corrections page's build line
  and Paper link; byte-identical chrome on one page of every type; the Sources address; and the browser test of 44 px
  targets, one line and one left edge.
- tests/test_footer_ftr2.py (all of it), tests/test_footer_links_ftr1.py (the footer's links group, in the markup and
  in a real browser), tests/test_footer_is_the_only_change_ftr2.py and tests/test_footer_links_is_the_only_change_ftr1.py
  (their checks on web/index.html), tests/test_search_is_the_only_change_srch1.py (SRCH1's three pieces in the file),
  tests/test_add_privacy_ag7b.py (the Privacy link on every kind of page), tests/test_design_pass.py,
  tests/test_corrections_page_2_66.py and tests/test_trial_rows_t4.py (the footer's words and order).
Needs node with playwright for the browser checks (skipped without).
"""

import html
import json
import pathlib
import re
import shutil
import subprocess
import sys
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import chrome  # noqa: E402
import test_header_footer_hp1 as hp1  # noqa: E402  (its every_page and the fixtures below)
from test_header_footer_hp1 import built, medicines_file, switches, with_disease_pages  # noqa: E402,F401  (fixtures)

from moonlight import api, corrections_page, home_page, site_chrome, version  # noqa: E402

pytestmark = hp1.pytestmark
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"
PROBE = ROOT / "tests" / "chrome1" / "probe.js"
FIXED = hp1.med3_site.FIXED_FINGERPRINT
SEARCH, GUIDE = site_chrome.ONE_SEARCH_SETTING, site_chrome.GUIDE_PAGE_SETTING

# What a reader sees, in order: the footer with a build, a Paper address and a release (FTR2, AG7b, HP-1, 2.66).
FOOTER_WORDS = ("Found something wrong or have any feedback? Contact hello@moonlightclues.com "
                "Moonlight · Research exploration only · Not clinical findings · Data from Open Targets, "
                "ClinicalTrials.gov and other public sources: Sources · Corrections · Privacy · Paper & Dataset "
                "For AI Assistants: MCP Server . Build 0123456789ab Data: Open Targets release 26.12")
FOOTER_LINKS = [("hello@moonlightclues.com", "mailto:hello@moonlightclues.com"), ("Sources", "/?guide=1"),
                ("Corrections", "/corrections"), ("Privacy", "/privacy"), ("Paper", "https://example.org/paper"),
                ("Dataset", "https://datasetcatalog.nlm.nih.gov/dataset?q=0003538636"), ("MCP Server", "/add")]


def _links(text):
    return [(chrome.plain(words), html.unescape(href)) for href, words in re.findall(r'<a [^>]*?href="([^"]*)"[^>]*>(.*?)</a>', text, re.S)]


# ---------------------------------------------------------------- the pieces are what the site draws

def test_the_home_file_is_the_pieces():
    """web/index.html's header and footer, its chrome CSS and the footer's script are tests/chrome.py's, once each
    (FTR1's, SRCH1's and FTR2's "pieces in the live page file once each" checks)."""
    file = PAGE_FILE.read_text(encoding="utf-8")
    assert chrome.check(file) == {"tagline": chrome.TAGLINE, "guide": "/?guide=1", "search": None, "fingerprint": "",
                                  "paper": "", "release": "", "sources": "/?guide=1"}
    for name, piece, pattern in chrome.REGIONS:
        assert pattern.findall(file) == [piece], name
    assert file.count("SRCH1") == 1 and file.count("Ticket FTR1") == 1 and file.count("FTR2") == 2
    assert site_chrome.parts()["header"] == chrome.header(home=True)
    assert site_chrome.parts()["footer"] == chrome.footer(agents_page=True)


@pytest.mark.parametrize("on", [(), (SEARCH,), (GUIDE,), (SEARCH, GUIDE), (SEARCH, GUIDE, site_chrome.PROTEIN_PAGES_SETTING)])
def test_site_chrome_draws_the_pieces_for_every_switch(switches, monkeypatch, on):
    switches(*on)
    if site_chrome.PROTEIN_PAGES_SETTING in on:
        monkeypatch.setenv(site_chrome.PROTEIN_PAGES_SETTING, "1")
    guide = "/guide" if GUIDE in on else "/?guide=1"
    sources = "/guide#sources" if GUIDE in on else "/?guide=1"
    label = (chrome.SEARCH_LABELS["proteins" if site_chrome.PROTEIN_PAGES_SETTING in on else "no_proteins"]
             if SEARCH in on else None)
    assert site_chrome.header() == chrome.header(guide=guide, search=label)
    assert site_chrome.header(home=True) == chrome.header(home=True, guide=guide)
    for facts in (("", "", ""), (FIXED, "", ""), ("0123456789ab", "https://example.org/p?a&b", "26.12")):
        assert site_chrome.footer(*facts) == chrome.footer(*facts, sources=sources)
    assert site_chrome.footer("not-a-build") == chrome.footer(sources=sources)


def test_the_addresses_are_the_dictated_ones():
    """FTR2: Paper, Dataset and MCP Server go to Shreshth's addresses."""
    assert version.DATA_URL == chrome.DATA_URL == "https://datasetcatalog.nlm.nih.gov/dataset?q=0003538636"  # ticket HOME4
    assert version.MCP_PAGE_URL == chrome.MCP_URL == "/add"
    assert version.PAPER_URL == chrome.PAPER_URL == "https://doi.org/10.5281/zenodo.24549100"


# ---------------------------------------------------------------- every page carries them

def _more_pages(monkeypatch):
    """The small pages every_page does not draw: /privacy, /guide and /add (their switches on)."""
    monkeypatch.setenv(GUIDE, "1")
    monkeypatch.setenv("AGENTS_PAGE_ENABLED", "1")
    api.forget_answers()
    client = TestClient(api.app, follow_redirects=False)
    return {name: client.get(address).text for name, address in
            (("privacy", "/privacy"), ("guide", "/guide"), ("add", "/add"))}


@pytest.mark.parametrize("on", [(), (SEARCH,), (GUIDE,), (SEARCH, GUIDE), hp1.SWITCHES])
def test_every_page_carries_exactly_the_pieces(switches, monkeypatch, with_disease_pages, on):
    """HP-1: every page draws the one header and footer; Guide goes to /guide only with its switch on; the search
    button only with ONE_SEARCH_ENABLED on and never on the home page; the tagline on the home page only."""
    switches(*on)
    pages = hp1.every_page(monkeypatch)
    assert "disease" in pages and "disease-trials" in pages
    for name, page in pages.items():
        facts = chrome.check(page)
        assert facts["guide"] == ("/guide" if GUIDE in on else "/?guide=1"), name
        assert facts["sources"] == ("/guide#sources" if GUIDE in on else "/?guide=1"), name
        assert facts["search"] == (None if name == "home" or SEARCH not in on else chrome.SEARCH_LABELS["no_proteins"]), name
        assert facts["tagline"] == (chrome.TAGLINE if name == "home" else None), name
        assert page.count(chrome.HEADER_PIECES["wordmark"]) == 1, name
        assert page.count('class="search-btn"') == (0 if name == "home" or SEARCH not in on else 1), name
        assert chrome.TAGLINE not in chrome.without_chrome(page), name  # the tagline is in the header, nowhere else
        if GUIDE not in on:
            assert 'href="/guide' not in chrome.header_of(page) + chrome.footer_of(page), name
        elif on == (GUIDE,):
            assert 'href="/?guide=1"' not in page, name  # HP-1: no link to today's guide is left on any page
        css = [name for name, _piece, pattern in chrome.REGIONS if pattern.search(page)]
        assert {"header CSS", "footer CSS", "theme button CSS"} <= set(css), name


def test_the_small_pages_carry_the_pieces_and_privacy_is_linked_from_every_kind_of_page(switches, monkeypatch):
    """AG7b: the footer links Privacy, once, on every kind of page (/, /corrections, /privacy and the rest)."""
    client = TestClient(api.app, follow_redirects=False)
    pages = {"home": client.get("/").text, "corrections": client.get("/corrections").text}
    pages.update(_more_pages(monkeypatch))
    for name, page in pages.items():
        chrome.check(page)
        assert chrome.footer_of(page).count('<a href="/privacy">Privacy</a>') == 1, name
        assert page.count('<a href="/privacy">Privacy</a>') == (1 if name != "add" else page.count('href="/privacy"')), name


def test_one_page_of_every_type_has_byte_identical_header_and_footer(switches, monkeypatch, with_disease_pages,
                                                                     medicines_file):
    """MAIN 8 (DA's check): one page of every type, drawn by the real app with every switch on and the real facts
    (build, Paper, release), has the very same header and footer bytes: tests/chrome.py's pieces."""
    switches(*hp1.SWITCHES)
    pages = hp1._every_page_from_the_app(monkeypatch, medicines_file)
    label = chrome.SEARCH_LABELS["proteins"]
    for name, page in pages.items():
        home = name == "home"
        assert chrome.header_of(page) == chrome.header(home=home, guide="/guide", search=label), name
        omit = name == "privacy"
        assert chrome.footer_of(page) == chrome.footer(FIXED, hp1.PAPER, "26.09", "/guide#sources", omit_contact=omit), name
    assert "search-btn" not in chrome.header_of(pages["home"])  # SRCH1: the home page's own box is the search
    assert chrome.TAGLINE in pages["home"] and chrome.TAGLINE not in pages["disease"]


def test_the_corrections_page_has_the_build_line_and_paper_link_like_every_page(switches, monkeypatch):
    monkeypatch.setattr(api.version, "FINGERPRINT", "0123456789ab")
    monkeypatch.setattr(api.version, "PAPER_URL", "https://example.org/paper")
    monkeypatch.setattr(api, "_corrections_page", None)
    page = TestClient(api.app).get("/corrections").text
    assert chrome.footer_of(page) == chrome.footer("0123456789ab", "https://example.org/paper", api._index_extras()["release"])
    assert corrections_page.page_html().count("var d=document.documentElement") == 1  # CX1 kept


# ---------------------------------------------------------------- text, links and order

def test_the_footer_reads_in_this_order_with_these_links():
    """FTR2's dictated words ("Paper & Dataset", then "For AI Assistants: MCP Server." on the next line), AG7b's
    Privacy, HP-1's Sources and data line, 2.66's order: contact line, note, links, build line."""
    footer = chrome.footer("0123456789ab", "https://example.org/paper", "26.12", agents_page=True)
    assert chrome.plain(footer) == FOOTER_WORDS
    assert _links(footer) == FOOTER_LINKS
    group = re.search(r'<span class="footer-links">(.*?)</span></div>', footer, re.S).group(1)
    assert chrome.plain(group) == chrome.FOOTER_LINKS_WORDS and group.count("<a ") == 5  # FTR1: one group
    ai = re.search(r'<div class="footer-note footer-ai">(.*?)</div>', footer, re.S).group(1)
    assert chrome.plain(ai).replace(" .", ".") == chrome.FOOTER_AI_WORDS
    order = [footer.index('class="contact"'), footer.index('<div class="footer-note">'),
             footer.index('class="footer-note footer-ai"'), footer.index('id="build-line"'), footer.index('id="release-line"')]
    assert order == sorted(order)
    assert ' &amp; <a id="data-link"' in footer and " & " not in footer  # " & " is plain text, written as HTML
    without = chrome.footer(agents_page=True)
    assert chrome.plain(without) == FOOTER_WORDS.replace(" · Paper & Dataset", "").replace(" Build 0123456789ab", "").replace(
        " Data: Open Targets release 26.12", "")
    assert 'id="release-line" hidden></div>' in without and 'id="build-line"></div>' in without


def test_the_header_reads_wordmark_guide_search_and_theme_in_that_order():
    header = chrome.header(search=chrome.SEARCH_LABELS["no_proteins"])
    at = [header.index(part) for part in ('<a class="wordmark" href="/">Moonlight</a>', '<a class="nav-link" href="/?guide=1">Guide</a>',
                                          '<a class="search-btn" href="/" aria-label="Search">', '<button type="button" class="theme-btn"')]
    assert at == sorted(at)
    assert _links(header) == [("Moonlight", "/"), ("Guide", "/?guide=1"), ("", "/")]  # SRCH1: the icon links home without scripts
    assert header.count("<a ") == 3 and header.count("<button type=") == 1  # SRCH1: the box's own button is in the script
    assert 'aria-label="Search"' in header and 'aria-label="Switch to night view"' in header
    assert chrome.plain(chrome.header(home=True)) == "Moonlight Guide " + chrome.TAGLINE


def test_the_chrome_links_outside_only_to_its_own_addresses():
    """Paper and Dataset are outside links when a Paper address is given; the MCP Server link is /add (ticket HUMAN1).
    Every other test checks pages without their chrome (tests/chrome.py)."""
    for text in (chrome.header(home=True), chrome.header(search="x"), chrome.footer(), chrome.footer(sources="/guide#sources")):
        assert re.findall(r'<a [^>]*href="https?:[^>]*>.*?</a>', text) == []
    with_paper = chrome.footer(paper=chrome.PAPER_URL)
    assert [h for _w, h in _links(with_paper) if h.startswith("http")] == [chrome.PAPER_URL, chrome.DATA_URL]
    assert with_paper.count('target="_blank"') == 2 and with_paper.count('rel="noopener noreferrer"') == 2
    assert f'<a href="{chrome.MCP_URL}">MCP Server</a>' in chrome.footer(paper=chrome.PAPER_URL, agents_page=True)


def test_no_footer_says_zenodo_and_home1s_row_is_gone():
    """FTR2: the word Zenodo is in no footer, and HOME1's row ("Data (Zenodo) · For AI assistants") is gone."""
    file = PAGE_FILE.read_text(encoding="utf-8")
    assert "zenodo" not in chrome.plain(chrome.footer("0123456789ab", version.PAPER_URL, "26.12")).lower()
    assert "HOME1" not in file and "home-links" not in file and "Zenodo" not in file
    assert "Data (Zenodo)" not in file and "For AI assistants" not in file


def test_the_footer_script_adds_paper_and_dataset_only_with_an_address():
    """FTR2: the home page's script (used only when the server did not draw Paper) builds "Paper & Dataset" as one
    group, the Dataset link only when /api/version carries its address."""
    script = chrome.FOOTER_SCRIPT
    assert 'group.className = "paper-data"' in script
    assert 'if (typeof v.data_url === "string" && v.data_url) {' in script
    assert 'data.id = "data-link"' in script and 'data.textContent = "Dataset"' in script
    assert 'group.append(" & ", data)' in script and '.append(" · ", group)' in script
    assert 'byId("build-line").textContent = "Build " + v.fingerprint' in script


def test_api_version_has_the_one_set_of_keys_and_the_page_facts_do_not_carry_data_url():
    with patch.object(api, "remembered_version", return_value=None):
        body = TestClient(api.app).get("/api/version").json()
    assert set(body) == chrome.VERSION_KEYS
    assert body["data_url"] == chrome.DATA_URL and body["paper_url"] == version.PAPER_URL
    assert "data_url" not in api._index_extras()


def test_the_chrome_css():
    """FTR2's one rule straight after the contact line; FTR1's links group, screen only (print untouched); SRCH1's
    three pieces in the header's block; HP-1's 44 px targets."""
    assert (".contact{color:var(--muted)}.contact a{user-select:text;-webkit-user-select:text}\n"
            "/* FTR2: the email and the MCP link keep a 44 px tap area as padding cancelled by a negative margin, so a line "
            "adds no space. */\n"
            ".site-footer .contact a,.site-footer .footer-ai a{display:inline;min-height:0;padding:16px 0;margin:-16px 0}"
            ".site-footer .footer-ai{margin-top:4px}\n") in chrome.FOOTER_CSS
    block = re.search(r"/\* Ticket FTR1.*?\*/\n(@media screen\{.*?\})\n", chrome.FOOTER_CSS, re.S).group(1)
    assert block.startswith("@media screen{") and ".footer-links" in block and "print" not in block
    assert "@media print{.footer" not in PAGE_FILE.read_text(encoding="utf-8")  # no print rule for the footer
    for piece in ("/* SRCH1 */.hs{display:flex;gap:8px;padding-top:12px}", ".search-btn:focus-visible,.hs :focus-visible{",
                  "@media print{.site-nav,.hs{display:none!important}}"):
        assert chrome.HEADER_CSS.count(piece) == 1, piece
    assert "width:44px;height:44px" in chrome.THEME_BUTTON_CSS and ".theme-btn{flex:none;min-width:44px;min-height:44px}" in chrome.THEME_BUTTON_CSS


def test_chrome_check_runs_every_test_that_knows_the_chrome():
    """CHROME1: make chrome-check catches what the full suite would for a chrome change. It runs every test file that
    imports tests/chrome.py, reaches the chrome by its class names, borrows another test file's chrome helper or runs
    such a file; and
    no test file outside that list writes the chrome's own words or addresses."""
    files = chrome.chrome_check_files()
    assert {"tests/test_chrome.py", "tests/test_api.py", "tests/test_header_footer_hp1.py",
            "tests/test_umami.py", "tests/test_trial_card_tidy_3_26.py",  # these two borrow a chrome helper
            "tests/test_leak_cl3b.py",  # it runs test_umami.py
            "tests/test_add_links_add1.py"} <= set(files)  # it measures the footer's Privacy and mailto: links on /add
    assert "tests/test_narrower_box.py" not in files  # it borrows only test_api.py's saved answers
    words = (chrome.NOTE_WORDS, chrome.FOOTER_AI_WORDS, chrome.FOOTER_LINKS_WORDS, chrome.TAGLINE, *chrome.OUTSIDE_ANCHORS,
             chrome.CONTACT_WORDS, 'class="footer-', 'class="wordmark"', 'class="theme-btn"')
    outside = {"tests/" + path.name: [w for w in words if w in path.read_text(encoding="utf-8")]
               for path in sorted(chrome.TESTS.glob("test_*.py")) if "tests/" + path.name not in files}
    assert {name: found for name, found in outside.items() if found} == {}


def test_without_chrome_takes_out_the_chrome_and_nothing_else():
    """The words a reader sees outside the chrome are the same with it taken out."""
    file = PAGE_FILE.read_text(encoding="utf-8")
    out = chrome.without_chrome(file)
    for name, piece, _pattern in chrome.REGIONS:
        assert piece not in out and f"/* chrome: {name} */" in out
    assert out.count("<!-- chrome: header -->") == 1 and out.count("<!-- chrome: footer -->") == 1
    words = lambda text: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", text)))  # noqa: E731
    rest = file.replace(chrome.header_of(file), "", 1).replace(chrome.footer_of(file), "", 1)
    assert words(out) == words(rest)
    with pytest.raises(AssertionError):
        chrome.check(file.replace("Not clinical findings", "Not clinical findings at all", 1))


# ---------------------------------------------------------------- in a real browser

def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


HP1_WIDTHS = [320, 360, 390, 1100, 1280, 1440]   # HP-1's widths, and 1440
FTR1_WIDTHS = [320, 390, 768, 1280, 1440]       # FTR1's widths, and 1440
FTR2_WIDTHS = [390, 1440]                       # FTR2's widths


@pytest.fixture(scope="module")
def seen(built, medicines_file, tmp_path_factory):
    """Every page type (HP-1's set, every switch on and HP-4's home), the home page and /guide (FTR1's set), and the
    home page with its night sky and /corrections (FTR2's set), measured once in a real browser."""
    node = _node()
    folder = tmp_path_factory.mktemp("chrome1")
    pages = {}
    with pytest.MonkeyPatch.context() as mp:
        site_chrome.parts.cache_clear()
        cut, db = built
        mp.setenv(hp1.ot_copy.FILE_ENV, str(cut))
        hp1.ot_copy.forget()
        mp.setattr(hp1.fetch, "_send", hp1.med3_site.P4.refuse_http)
        mp.setattr(api, "_pages", hp1.disease_page.Pages.open(db))
        mp.setattr(api, "_trials", hp1.trials.Trials.open())
        mp.setattr(api, "_today", lambda: hp1.med3.TODAY)
        mp.setattr(version, "FINGERPRINT", FIXED)
        for name in hp1.SWITCHES + (home_page.SETTING, "AGENTS_PAGE_ENABLED"):
            mp.setenv(name, "1")
        api.forget_answers()
        for name, page in hp1.every_page(mp).items():
            pages["hp1:" + name] = (page, HP1_WIDTHS)
    with pytest.MonkeyPatch.context() as mp:
        site_chrome.parts.cache_clear()
        mp.setattr(version, "FINGERPRINT", FIXED)
        for name in hp1.SWITCHES + (home_page.SETTING, "HOME_SKY_ENABLED"):
            mp.delenv(name, raising=False)
        mp.setenv("AGENTS_PAGE_ENABLED", "1")  # FTR2: FTR1 pages carry the footer-ai line while /add is on
        mp.setenv(GUIDE, "1")
        api.forget_answers()
        client = TestClient(api.app, follow_redirects=False)
        pages["ftr1:home"], pages["ftr1:guide"] = (client.get("/").text, FTR1_WIDTHS), (client.get("/guide").text, FTR1_WIDTHS)
        mp.delenv(GUIDE)
        mp.setenv(home_page.SETTING, "1")
        mp.setenv("HOME_SKY_ENABLED", "1")
        mp.setenv("AGENTS_PAGE_ENABLED", "1")
        mp.setattr(api, "_corrections_page", None)  # redraw with today's switches and footer facts
        api.forget_answers()
        client = TestClient(api.app, follow_redirects=False)
        pages["ftr2:home"], pages["ftr2:corrections"] = (client.get("/").text, FTR2_WIDTHS), (client.get("/corrections").text, FTR2_WIDTHS)
    hp1.ot_copy.forget()
    api.forget_answers()
    cfg = {"pages": {}}
    for name, (page, widths) in pages.items():
        f = folder / (name.replace(":", "-") + ".html")
        f.write_text(page, encoding="utf-8")
        cfg["pages"][name] = {"file": str(f), "widths": widths}
    (folder / "cfg.json").write_text(json.dumps(cfg))
    run = subprocess.run([node, str(PROBE), str(folder / "cfg.json")], capture_output=True, text=True, timeout=900, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def _each(seen, prefix):
    for name, widths in seen.items():
        if name.startswith(prefix):
            for width, modes in widths.items():
                for mode, m in modes.items():
                    yield (name, width, mode), m


def test_every_page_loads_the_sites_font_so_local_numbers_are_cis(seen):
    for where, m in _each(seen, ""):
        assert m["header"]["numbers"]["fontLoaded"], where


def test_44_px_header_targets_one_line_and_one_left_edge(seen):
    """HP-1 (MAIN 8): at every width, day and night: every header target at least 44 x 44, the header on one line,
    no sideways scroll, and the header, safety line, content and footer on one left edge."""
    for where, m in _each(seen, "hp1:"):
        m, name = m["header"], where[0].split(":")[1]
        assert m["headerCount"] == 1 and m["footerCount"] == 1, where
        numbers = json.dumps({"where": where, **m["numbers"]})  # a plain string: pytest prints it whole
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
        lefts = {m["header"]["left"], m["safety"]["left"], m["footer"]["left"], m["textLeft"]}
        assert len(lefts) == 1, (where, m["header"], m["safety"], m["footer"], m["textLeft"])
        assert m["targets"]["wordmark"]["left"] == m["header"]["left"], where


def test_the_footer_links_share_one_line_under_the_sentence_and_the_dots_gaps_are_equal(seen):
    """FTR1: "Sources · Corrections · Privacy · Paper & Dataset" are one group on one line under the sentence; the gap
    around every dot is the same; the group fits the note."""
    for where, m in _each(seen, "ftr1:"):
        f = m["links"]
        assert f["hasGroup"] and f["order"] == chrome.FOOTER_LINKS_WORDS, where
        assert f["fits"], where
        tops = {round(link["top"]) for link in f["links"]}
        assert len(f["links"]) == 4 and len(tops) == 1, (where, f["links"])
        assert f["sentenceBottom"] is not None and f["groupTop"] >= f["sentenceBottom"] - 1, (where, f)
        assert len(f["gaps"]) == 6, where
        assert max(f["gaps"]) - min(f["gaps"]) <= 0.5, (where, f["gaps"])
        assert f["groupWidth"] <= f["noteWidth"] + 0.5, where


def test_the_links_and_the_ai_line_each_stay_on_one_line_with_no_sideways_scroll(seen):
    """FTR2, at 390 and 1440, day and night."""
    for where, m in _each(seen, "ftr2:"):
        f = m["lines"]
        assert f["fits"], (where, f)
        assert f.get("hasContact") and f.get("hasAi"), where
        assert re.sub(r"\s+", " ", f["groupText"]).strip() == chrome.FOOTER_LINKS_WORDS, where
        assert len(f["groupLineTops"]) == 1, (where, f["groupLineTops"])
        assert f["aiText"] == chrome.FOOTER_AI_WORDS and len(f["aiLineTops"]) == 1, (where, f)


def test_the_email_and_the_mcp_link_keep_a_44_px_tap_area(seen):
    """FTR2, at 390 and 1440 (and every other width measured), day and night."""
    for where, m in _each(seen, ""):
        f = m["lines"]
        if not f.get("hasContact") or not f.get("hasAi"):
            continue  # ticket HUMAN1: /privacy omits the contact row (not in this fixture set)
        assert f["email"]["height"] >= 44, (where, f["email"])
        assert f["mcp"]["height"] >= 44, (where, f["mcp"])


def test_the_email_is_one_normal_line_from_contact_and_the_ai_line_adds_no_space(seen):
    for where, m in _each(seen, "ftr2:"):
        f = m["lines"]
        assert f.get("hasContact") and f.get("hasAi"), where
        if abs(f["emailTop"] - f["contactTop"]) > 1:  # the email wrapped to the next line (390): it starts right under
            assert 0 <= f["emailTop"] - f["contactBottom"] <= f["contactFont"] * 0.75, (where, f)
        assert f["aiBox"]["height"] <= f["aiFont"] * 2, (where, f["aiBox"])
        assert f["aiTop"] > f["noteBottom"], (where, f)
