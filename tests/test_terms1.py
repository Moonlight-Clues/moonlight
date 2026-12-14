"""Ticket TERMS1. One page for privacy and terms at /privacy; /terms goes to /privacy#terms. Saved files only."""

import html as html_
import pathlib
import re

from fastapi.testclient import TestClient

from moonlight import add_page, api, privacy_page, site_chrome

ROOT = pathlib.Path(__file__).resolve().parents[1]
MARK = "# signed Shreshth 2026-12-12"
SIX = [
    "Moonlight is a site for research and learning. It is not medical advice. Never start, stop or change any medicine without a doctor.",
    "Moonlight reads public data from Open Targets, ClinicalTrials.gov and medicine regulators, and corrects it by hand where it can. It may still contain mistakes, so check each source before relying on it.",
    "You may use the website and the agent service for any lawful purpose. Please don't overload the service; very heavy use is slowed down.",
    "Moonlight's code is open source under the MIT licence. The data keeps the licence of its source, listed on the Sources page.",
    "Moonlight is provided as it is, with no promise that it is complete, correct or always available. As far as the law allows, Moonlight is not responsible for any loss that comes from using it.",
    "These terms may change, and the date at the top shows the current version.",
]
TERMS_6_MARK = "# signed Shreshth 2026-12-13"


def _page():
    return TestClient(api.app, follow_redirects=False).get("/privacy").text


def _plain(text):
    text = re.sub(r"</?a\b[^>]*>", "", text)  # a link is part of its sentence
    return re.sub(r"\s+", " ", html_.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def _main(page):
    return page[page.index("<main"):page.index("</main>")]


def test_title_heading_contents_and_date_are_pinned():
    page = _page()
    assert "<title>Privacy and terms | " in page
    assert page.count("<h1") == 1 and "<h1>Privacy and terms</h1>" in page
    main = _main(page)
    assert _plain(re.search(r'<nav class="pv-contents".*?</nav>', main, re.S).group(0)) == "Privacy · Terms"
    assert "Last changed 12 December 2026" in _plain(main)
    assert _plain(main).index("Privacy · Terms") < _plain(main).index("Last changed 12 December 2026") < _plain(main).index("What the agent service records")


def test_the_six_paragraphs_and_heading_are_exact_and_signed():
    assert privacy_page.TERMS_HEADING == "Terms of use"
    got = [privacy_page.TERMS_1, privacy_page.TERMS_2, privacy_page.TERMS_3, privacy_page.TERMS_4,
           privacy_page.TERMS_5, privacy_page.TERMS_6]
    assert got == SIX
    words = _plain(_main(_page()))
    for line in SIX:
        assert words.count(line) == 1, line
    source = (ROOT / "moonlight" / "privacy_page.py").read_text(encoding="utf-8")
    for line in SIX[:-1] + ["Terms of use", "Privacy and terms", "Last changed 12 December 2026"]:
        hits = [r for r in source.splitlines() if f'"{line}"' in r]
        assert hits and all(r.rstrip().endswith(MARK) for r in hits), line
    hits = [r for r in source.splitlines() if f'"{SIX[-1]}"' in r]
    assert hits and all(r.rstrip().endswith(TERMS_6_MARK) for r in hits)


def test_links_in_the_terms():
    main = _main(_page())
    terms = main[main.index('id="terms"'):]
    terms = terms[:terms.index("</section>")]
    assert f'<a href="{site_chrome.sources_href()}">Sources page</a>' in terms
    assert "hello@moonlightclues.com" not in terms


def test_section_order():
    main = _main(_page())
    heads = re.findall(r"<h2>(.*?)</h2>", main)
    assert heads == ["What the agent service records", "What the website counts", "Terms of use", "Contact"]
    assert main.index('id="terms"') > main.index("What the website counts")
    assert main.count('id="terms"') == 1


import pytest


@pytest.mark.parametrize("path", ["/terms", "/term"])
def test_terms_and_term_redirect_permanently_to_the_section(path):
    a = TestClient(api.app, follow_redirects=False).get(path)
    assert a.status_code == 301 and a.headers["location"] == "/privacy#terms"


def test_css_rules_are_on_this_page_only():
    page = _page()
    for rule in ('[data-page="privacy"] main .wrap{max-width:760px}',
                 '[data-page="privacy"] main.wrap{max-width:760px}',  # <main> is itself the .wrap
                 ".pv-block p a{display:inline;min-height:0;padding:13px 0}",
                 "#terms{scroll-margin-top:96px}"):
        assert rule in page, rule
    assert "gap:0 .45em" in page and "min-height:44px" in page
    assert 'data-page="privacy"' in page
    assert "pv-contents" not in (ROOT / "web" / "index.html").read_text(encoding="utf-8")


def test_the_add_page_reads_as_before(monkeypatch):
    monkeypatch.setenv("AGENTS_PAGE_ENABLED", "1")
    page = TestClient(api.app).get("/add").text
    assert 'href="/privacy"' in page and ">Privacy<" in page
    assert "Privacy and terms" not in page
