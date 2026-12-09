"""Ticket G8. Every route that answers GET also answers HEAD, with the same
status and headers and no body. No POST route changes. The canonical-host
301 is still sent for HEAD on other hosts.

No network: the calls here use no search words, and the outside world is
blocked in the test run.
"""

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from moonlight import api

# Headers that may differ between two answers by nature.
_VARIES = {"date"}


def client():
    return TestClient(api.app, follow_redirects=False)


def _get_paths():
    return sorted({r.path for r in api.app.routes
                   if isinstance(r, APIRoute) and "GET" in r.methods
                   and "{" not in r.path})


def _same_headers(a, b):
    drop = lambda h: {k.lower(): v for k, v in h.items() if k.lower() not in _VARIES}
    return drop(a) == drop(b)


def test_there_are_get_routes_to_check():
    paths = _get_paths()
    for expected in ("/", "/api/version", "/api/clues", "/robots.txt"):
        assert expected in paths


@pytest.mark.parametrize("path", _get_paths())
def test_head_gives_the_get_status_and_headers_and_no_body(path):
    c = client()
    got = c.get(path)
    head = c.head(path)
    assert head.status_code == got.status_code
    assert head.content == b""
    assert _same_headers(head.headers, got.headers)


@pytest.mark.parametrize("path", ["/", "/api/version"])
def test_head_with_gzip_asked_keeps_the_get_headers(path):
    c = client()
    h = {"Accept-Encoding": "gzip"}
    got = c.get(path, headers=h)
    head = c.head(path, headers=h)
    assert head.status_code == got.status_code
    assert head.content == b""
    assert head.headers.get("content-encoding") == got.headers.get("content-encoding")
    assert head.headers.get("content-length") == got.headers.get("content-length")


def test_head_on_the_font_files_still_works():
    c = client()
    got = c.get("/fonts/missing.woff2")
    head = c.head("/fonts/missing.woff2")
    assert head.status_code == got.status_code
    assert head.content == b""


def test_post_route_is_unchanged():
    c = client()
    assert c.head("/api/report").status_code == 405
    assert c.get("/api/report").status_code == 405
    assert c.head("/api/report").headers.get("allow") == c.get("/api/report").headers.get("allow")


def test_get_answers_are_not_changed():
    c = client()
    assert c.get("/robots.txt").text == (
        "User-agent: ClaudeBot\nDisallow: /\n\nUser-agent: GPTBot\nDisallow: /\n\n"  # BOT1
        "User-agent: meta-externalagent\nDisallow: /\n\nUser-agent: CCBot\nDisallow: /\n\nUser-agent: Google-Extended\nDisallow: /\n\nUser-agent: Applebot-Extended\nDisallow: /\n\nUser-agent: Reflectionbot\nDisallow: /\n\nUser-agent: DataForSeoBot\nDisallow: /\n\nUser-agent: MJ12bot\nDisallow: /\n\nUser-agent: *\nDisallow: /api/\n")
    assert set(c.get("/api/version").json()) >= {"fingerprint", "revision"}


def test_other_host_head_still_gets_the_301(monkeypatch):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    c = client()
    head = c.head("/api/clues?disease=x", headers={"Host": "moonlight-x.run.app"})
    got = c.get("/api/clues?disease=x", headers={"Host": "moonlight-x.run.app"})
    assert head.status_code == 301 == got.status_code
    assert head.headers["location"] == "https://moonlightclues.com/api/clues?disease=x"
    assert head.content == b""
    # And the version check is still answered at any host, for HEAD too.
    assert c.head("/api/version", headers={"Host": "moonlight-x.run.app"}).status_code == 200


# ---- /disease/ pages (Ticket P6): the same rule, with P6's own saved pages ----
from tests.test_disease_page_p6 import built, site  # noqa: E402,F401  (fixtures)
from tests.test_disease_page_p6 import pytestmark as _p6_marks  # noqa: E402

pytestmark = _p6_marks

DISEASE_URLS = [
    "/disease/pulmonary-arterial-hypertension",                      # a page, 200
    "/disease/pulmonary-arterial-hypertension?tab=trials&order=az",  # a tab, 200
    "/disease/MONDO_0015924",                                        # an id: 301 to its page
    "/disease/no-such-disease-at-all",                               # not found: 404
    "/disease/pik3ca-related-overgrowth-spectrum",                   # clash pair: list of choices
]


@pytest.mark.parametrize("url", DISEASE_URLS)
def test_head_on_disease_pages_gives_the_get_status_and_headers_and_no_body(site, url):
    got = site.get(url)
    head = site.head(url)
    assert head.status_code == got.status_code
    assert head.content == b""
    assert _same_headers(head.headers, got.headers)
    assert head.headers.get("content-length") == got.headers.get("content-length")


def test_the_disease_cases_cover_200_301_and_404(site):
    codes = {site.get(u).status_code for u in DISEASE_URLS}
    assert {200, 301, 404} <= codes


def test_head_on_a_disease_page_keeps_noindex_and_gzip(site):
    h = {"Accept-Encoding": "gzip"}
    got = site.get("/disease/no-such-disease-at-all", headers=h)
    head = site.head("/disease/no-such-disease-at-all", headers=h)
    assert head.headers.get("x-robots-tag") == got.headers.get("x-robots-tag") == "noindex"
    assert head.headers.get("content-encoding") == got.headers.get("content-encoding")


def test_other_host_head_on_a_disease_page_still_gets_the_301(site, monkeypatch):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    head = site.head("/disease/pulmonary-arterial-hypertension?tab=trials",
                     headers={"Host": "moonlight-x.run.app"})
    assert head.status_code == 301
    assert head.headers["location"] == "https://moonlightclues.com/disease/pulmonary-arterial-hypertension?tab=trials"
    assert head.content == b""
