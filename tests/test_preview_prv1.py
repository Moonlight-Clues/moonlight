"""Ticket PRV1. PREVIEW_MODE: a revision that cannot be indexed or counted, and is otherwise identical.

No network. The site is the MED3 test site (disease pages and medicine pages built from the cut of the
26.09 copy). Off or unset, every answer is the same bytes as with the setting absent; on, only the four
things in the contract change.
"""

import pathlib
import re
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402
import test_medicine_pages_med3 as med3  # noqa: E402
import chrome  # noqa: E402  (ticket CHROME1: tests/chrome.py)

from moonlight import api  # noqa: E402

pytestmark = helper.MARKS
built = med3.built  # the module-scoped site build, reused

PREVIEW = "PREVIEW_MODE"
DISEASE = "/disease/pulmonary-arterial-hypertension"
PAGES = ("/", DISEASE, "/medicine/sildenafil", "/medicines", "/no-such-page", "/disease/no-such-disease-here")
UMAMI = "cloud.umami.is"


def client(built, monkeypatch, value):
    site = med3._client(built, monkeypatch, on=True)
    if value is None:
        monkeypatch.delenv(PREVIEW, raising=False)
    else:
        monkeypatch.setenv(PREVIEW, value)
    return site


@pytest.fixture(autouse=True)
def _forget():
    yield
    api.forget_answers()


def test_the_pages_exist_in_this_site(built, monkeypatch):
    site = client(built, monkeypatch, None)
    assert [site.get(p).status_code for p in PAGES] == [200, 200, 200, 200, 404, 404]


@pytest.mark.parametrize("value", ["1", "true", "on", "yes", "TRUE", " On "])
@pytest.mark.parametrize("path", PAGES)
def test_on_every_answer_is_noindex_nofollow_and_uncounted(built, monkeypatch, value, path):
    answer = client(built, monkeypatch, value).get(path)
    assert answer.headers["x-robots-tag"] == "noindex, nofollow"
    if "text/html" in answer.headers.get("content-type", ""):
        assert UMAMI not in answer.text
        assert "<!DOCTYPE html>" in answer.text or "<html" in answer.text


@pytest.mark.parametrize("path", [DISEASE, "/medicine/sildenafil", "/medicines", "/disease/no-such-disease-here"])
def test_on_overrides_a_pages_own_robots_value(built, monkeypatch, path):
    off = client(built, monkeypatch, None).get(path)
    on = client(built, monkeypatch, "1").get(path)
    assert on.headers["x-robots-tag"] == "noindex, nofollow"
    if "x-robots-tag" in off.headers:
        assert off.headers["x-robots-tag"] == "noindex"
    assert len([k for k, _ in on.headers.raw if k.lower() == b"x-robots-tag"]) == 1


def test_on_robots_txt_disallows_everything_and_names_no_sitemap(built, monkeypatch):
    monkeypatch.setenv("SITEMAP_ENABLED", "1")
    answer = client(built, monkeypatch, "1").get("/robots.txt")
    assert answer.text == "User-agent: *\nDisallow: /\n"
    assert "sitemap" not in answer.text.lower()
    assert answer.headers["x-robots-tag"] == "noindex, nofollow"


@pytest.mark.parametrize("path", [DISEASE, "/medicine/sildenafil", "/medicines", "/disease/no-such-disease-here"])
def test_on_server_pages_differ_only_by_the_tag_and_the_footer_word(built, monkeypatch, path):
    off = client(built, monkeypatch, None).get(path).text
    on = client(built, monkeypatch, "1").get(path).text
    assert UMAMI in off
    build = chrome.FOOTER_PIECES["build"].replace("{fingerprint}", "000000000000").strip()  # CHROME1: tests/chrome.py's line
    assert build in off
    expect = re.sub(r'<script\b[^>]*cloud\.umami\.is[^>]*></script>\n?', "", off)
    expect = expect.replace(build, build.replace("</div>", " · preview</div>"), 1)
    assert on == expect


def test_on_home_page_loses_umami_and_gets_the_footer_word(built, monkeypatch):
    off = client(built, monkeypatch, None).get("/").text
    on = client(built, monkeypatch, "1").get("/").text
    assert UMAMI in off and UMAMI not in on
    assert "· preview" in on and "· preview" not in off
    # the one thing added is the small script after the fill; the rest is the file minus the tag
    stripped = re.sub(r'<script\b[^>]*cloud\.umami\.is[^>]*></script>\n?', "", off)
    added = on.replace(stripped.split("</body>")[0], "", 1)
    assert added.startswith("<script>(function(){var l=document.getElementById(\"build-line\")")


@pytest.mark.parametrize("value", [None, "", "0", "false", "off", "no", "maybe"])
def test_off_or_unset_is_byte_for_byte_as_today(built, monkeypatch, value):
    base = client(built, monkeypatch, None)
    baseline = {p: base.get(p) for p in (*PAGES, "/robots.txt")}
    other = client(built, monkeypatch, value)
    for path, was in baseline.items():
        now = other.get(path)
        assert now.status_code == was.status_code
        assert now.content == was.content
        assert {k: v for k, v in now.headers.items() if k != "date"} == {k: v for k, v in was.headers.items() if k != "date"}
        if now.headers.get("x-robots-tag"):
            assert now.headers["x-robots-tag"] != "noindex, nofollow"
    assert other.get("/robots.txt").text == (
        "User-agent: ClaudeBot\nDisallow: /\n\nUser-agent: GPTBot\nDisallow: /\n\n"  # BOT1
        "User-agent: meta-externalagent\nDisallow: /\n\nUser-agent: CCBot\nDisallow: /\n\nUser-agent: Google-Extended\nDisallow: /\n\nUser-agent: Applebot-Extended\nDisallow: /\n\nUser-agent: Reflectionbot\nDisallow: /\n\nUser-agent: DataForSeoBot\nDisallow: /\n\nUser-agent: MJ12bot\nDisallow: /\n\nUser-agent: *\nDisallow: /api/\n")
    assert UMAMI in other.get("/").text and "preview" not in other.get(DISEASE).text


def test_other_answers_keep_their_bytes_when_on(built, monkeypatch):
    off = client(built, monkeypatch, None).get("/api/version")
    on = client(built, monkeypatch, "1").get("/api/version")
    assert on.content == off.content
    assert on.headers["x-robots-tag"] == "noindex, nofollow"


def test_umami_is_only_ever_added_in_places_the_switch_covers():
    """STOP-AND-ASK check: the one Umami script is in web/index.html, which every page's tail reuses."""
    root = pathlib.Path(__file__).resolve().parent.parent
    hits = [str(p.relative_to(root)) for p in list((root / "moonlight").glob("*.py")) + list((root / "web").rglob("*.html"))
            if "cloud.umami.is/script.js" in p.read_text(encoding="utf-8")]
    assert hits == ["web/index.html"]
