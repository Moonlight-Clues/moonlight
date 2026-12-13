"""Ticket HUMAN1 (MAIN 13, signed Shreshth 13 Dec 2026). Deletions and links only."""

import html as html_
import pathlib
import re
import subprocess

import pytest
from fastapi.testclient import TestClient

import chrome
from test_header_footer_hp1 import built, every_page, switches, with_disease_pages  # noqa: F401

from moonlight import api, mcp_service, privacy_page, site_chrome, version

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAGE_FILE = ROOT / "web" / "index.html"
EMAIL = "hello@moonlightclues.com"
CONTACT_SNIPPET = "Found something wrong or have any feedback? Contact"
MCP_OLD = 'href="https://mcp.moonlightclues.com/" target="_blank" rel="noopener noreferrer"'
MCP_NEW = 'href="/add">MCP Server</a>'
ADD = "https://moonlightclues.com/add"
PUBLIC = "mcp.moonlightclues.com"


def _plain(text):
    return re.sub(r"\s+", " ", html_.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def _footer(page):
    return page[page.index("<footer"):page.index("</footer>")]


def _main(page):
    return page[page.index("<main"):page.index("</main>")]


def test_terms_6_is_exact_and_signed():
    want = "These terms may change, and the date at the top shows the current version."
    assert privacy_page.TERMS_6 == want
    hits = [line for line in (ROOT / "moonlight" / "privacy_page.py").read_text(encoding="utf-8").splitlines()
            if want in line]
    assert len(hits) == 1 and hits[0].rstrip().endswith("# signed Shreshth 2026-12-13")


def test_privacy_body_has_the_email_once_and_footer_leaves_out_the_contact_line():
    page = TestClient(api.app).get("/privacy").text
    assert _plain(_main(page)).count(EMAIL) == 1
    assert _main(page).count(f"mailto:{EMAIL}") == 1
    foot = _footer(page)
    assert EMAIL not in foot
    assert CONTACT_SNIPPET not in _plain(foot)


def test_home_disease_and_add_keep_the_footer_contact_line(switches, monkeypatch, with_disease_pages):
    switches()
    monkeypatch.setenv("AGENTS_PAGE_ENABLED", "1")
    client = TestClient(api.app)
    pages = {"home": client.get("/").text, "disease": every_page(monkeypatch)["disease"],
             "add": client.get("/add").text}
    for name, text in pages.items():
        foot = _plain(_footer(text))
        assert foot.count(EMAIL) == 1, name
        assert CONTACT_SNIPPET in foot, name
        assert 'class="footer-note footer-ai"' in text, name


def test_footer_mcp_link_is_add_in_site_chrome_when_the_add_page_is_on(monkeypatch):
    monkeypatch.setenv("AGENTS_PAGE_ENABLED", "1")
    site_chrome.parts.cache_clear()
    assert version.MCP_PAGE_URL == "/add"
    ai = site_chrome.parts()["footer_ai"]
    assert MCP_NEW in ai
    assert "target=" not in ai and 'rel="' not in ai
    assert MCP_NEW in site_chrome.footer()
    file = PAGE_FILE.read_text(encoding="utf-8")
    assert MCP_NEW in file and MCP_OLD not in file
    assert 'class="footer-note footer-ai"' in file


def test_web_index_html_diff_against_main_only_changes_the_mcp_footer_href():
    diff = subprocess.run(
        ["git", "diff", "origin/main", "--", "web/index.html"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    lines = diff.splitlines()
    assert len([line for line in lines if line.startswith("@@")]) == 1
    changed = [line for line in lines if line.startswith("+") and not line.startswith("+++")]
    removed = [line for line in lines if line.startswith("-") and not line.startswith("---")]
    assert len(changed) == 1 and len(removed) == 1
    assert "mcp.moonlightclues.com" in removed[0] and "footer-note footer-ai" in removed[0]
    assert 'href="/add">' in changed[0] and "target=" not in changed[0]


def test_home_and_privacy_show_footer_add_link_when_agents_on(monkeypatch):
    monkeypatch.setenv("AGENTS_PAGE_ENABLED", "1")
    site_chrome.parts.cache_clear()
    client = TestClient(api.app)
    for path in ("/", "/privacy"):
        answer = client.get(path)
        assert answer.status_code == 200, path
        foot = _footer(answer.text)
        assert 'href="/add">MCP Server</a>' in foot, path


def test_agents_off_no_page_links_add_or_shows_the_footer_ai_line(monkeypatch):
    monkeypatch.delenv("AGENTS_PAGE_ENABLED", raising=False)
    client = TestClient(api.app)
    for path in ("/", "/privacy", "/corrections"):
        page = client.get(path).text
        assert 'href="/add"' not in page, path
        assert 'class="footer-note footer-ai"' not in page, path


@pytest.mark.parametrize("method", ["get", "head"])
def test_mcp_host_root_redirects_permanently_to_add(method):
    async def inner(scope, receive, send):
        if scope["type"] == "http":
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b""})

    client = TestClient(mcp_service.McpService(inner), base_url=f"https://{PUBLIC}", follow_redirects=False)
    answer = getattr(client, method)("/", follow_redirects=False)
    assert answer.status_code == 301
    assert answer.headers["location"] == ADD


def test_mcp_version_and_mcp_path_are_untouched_by_the_root_redirect():
    async def inner(scope, receive, send):
        if scope["type"] == "http":
            await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"application/json")]})
            await send({"type": "http.response.body", "body": b"{}"})

    client = TestClient(mcp_service.McpService(inner), base_url=f"https://{PUBLIC}", follow_redirects=False)
    assert client.get("/version").status_code == 200
    assert client.post("/mcp", json={}).status_code == 200