"""Ticket FTR2. The footer's links, exactly as Shreshth dictated (8 Dec, 13:12 IST), and a tighter "Contact" line (13:15).

EXAMPLE (each line below is a test; saved files only, no network):
- Every footer shows "Sources · Corrections · Privacy · Paper & Dataset" and, on the next line,
  "For AI Assistants: MCP Server." (Shreshth's own words), on a server-drawn page and on the home page.
- "Paper" goes to the study (version.PAPER_URL), "Dataset" to https://doi.org/10.5281/zenodo.24960362,
  "MCP Server" to https://mcp.moonlightclues.com/. " & ", "For AI Assistants: " and the full stop are plain text.
- The word Zenodo is in no footer, and HOME1's row ("Data (Zenodo) · For AI assistants") is gone from the home page.
- /api/version carries data_url; the footer facts every page is drawn with do not.
- In a real browser at 390 and 1440, day and night: the links stay on one line, the AI line on one line, no sideways
  scroll; the email's and the MCP link's tap areas are at least 44 px tall; the email sits one normal line from
  "Contact" (no extra space), and the AI line under the note is one normal line tall.
Needs node with playwright for the browser checks (skipped without).
"""

import html
import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, site_chrome, version  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"
PROBE = ROOT / "tests" / "ftr2" / "probe.js"
WIDTHS = [390, 1440]
LINKS = "Sources · Corrections · Privacy · Paper & Dataset"
AI_WORDS = "For AI Assistants: MCP Server."
DATA = "https://doi.org/10.5281/zenodo.24960362"
MCP = "https://mcp.moonlightclues.com/"
pytestmark = helper.MARKS


@pytest.fixture
def pages(monkeypatch):
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    monkeypatch.setenv("HOME_V2_ENABLED", "1")
    monkeypatch.setenv("HOME_SKY_ENABLED", "1")
    api.forget_answers()
    client = TestClient(api.app, follow_redirects=False)
    found = {"home": client.get("/").text, "corrections": client.get("/corrections").text}
    api.forget_answers()
    return found


def _footer(page):
    return re.search(r'<footer class="site-footer">.*?</footer>', page, re.S).group(0)


def _plain(text):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip())


def test_the_addresses_are_the_dictated_ones():
    assert version.DATA_URL == DATA
    assert version.MCP_PAGE_URL == MCP
    assert version.PAPER_URL == "https://doi.org/10.5281/zenodo.24549100"  # unchanged


def test_every_footer_shows_the_links_and_the_ai_line(pages):
    for name, page in pages.items():
        footer = _footer(page)
        group = re.search(r'<span class="footer-links">(.*?)</span></div>', footer, re.S).group(1)
        assert _plain(group) == LINKS, name
        ai = re.search(r'<div class="footer-note footer-ai">(.*?)</div>', footer, re.S).group(1)
        assert _plain(ai).replace(" .", ".") == AI_WORDS, name
        assert footer.index('class="footer-note footer-ai"') > footer.index('<div class="footer-note">'), name


def test_each_link_goes_to_its_own_address_and_the_joins_are_plain_text(pages):
    for name, page in pages.items():
        footer = _footer(page)
        assert ('<span class="paper-data"><a id="paper-link" href="%s" target="_blank" rel="noopener noreferrer">Paper</a>'
                ' &amp; <a id="data-link" href="%s" target="_blank" rel="noopener noreferrer">Dataset</a></span>'
                % (version.PAPER_URL, DATA)) in footer, name
        assert ('<div class="footer-note footer-ai">For AI Assistants: <a href="%s" target="_blank" '
                'rel="noopener noreferrer">MCP Server</a>.</div>' % MCP) in footer, name
        assert footer.count("<a ") == 7, name  # email, Sources, Corrections, Privacy, Paper, Dataset, MCP Server


def test_no_footer_says_zenodo_and_home1s_row_is_gone(pages):
    for name, page in pages.items():
        assert "zenodo" not in _plain(_footer(page)).lower(), name
        assert "home-links" not in page and "Data (Zenodo)" not in page and "For AI assistants" not in page, name
    file = PAGE_FILE.read_text(encoding="utf-8")
    assert "HOME1" not in file and "home-links" not in file and "Zenodo" not in file
    assert "Zenodo" not in site_chrome.footer("0123456789ab", version.PAPER_URL, "26.12")


def test_the_home_file_footer_has_the_ai_line_and_the_script_adds_dataset_only_with_an_address():
    file = PAGE_FILE.read_text(encoding="utf-8")
    footer = _footer(file)
    assert _plain(re.search(r'<div class="footer-note footer-ai">(.*?)</div>', footer).group(1)).replace(" .", ".") == AI_WORDS
    script = file[file.index("function readVersion()"):][:2000]
    assert 'group.className = "paper-data"' in script
    assert 'if (typeof v.data_url === "string" && v.data_url) {' in script
    assert 'data.id = "data-link"' in script and 'data.textContent = "Dataset"' in script
    assert 'group.append(" & ", data)' in script and '.append(" · ", group)' in script


def test_api_version_carries_data_url_but_the_page_facts_do_not():
    from unittest.mock import patch
    with patch.object(api, "remembered_version", return_value=None):
        body = TestClient(api.app).get("/api/version").json()
    assert body["data_url"] == DATA and body["paper_url"] == version.PAPER_URL
    assert "data_url" not in api._index_extras()


def test_the_one_new_css_rule_is_straight_after_the_contact_line():
    file = PAGE_FILE.read_text(encoding="utf-8")
    assert (".contact{color:var(--muted)}.contact a{user-select:text;-webkit-user-select:text}\n"
            "/* FTR2: the email and the MCP link keep a 44 px tap area as padding cancelled by a negative margin, so a line "
            "adds no space. */\n"
            ".site-footer .contact a,.site-footer .footer-ai a{display:inline;min-height:0;padding:15px 0;margin:-15px 0}"
            ".site-footer .footer-ai{margin-top:4px}\n") in file
    assert file.count("FTR2") == 2  # the CSS comment and the script's comment


# ---------------------------------------------------------------- in a real browser

def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def _probe(pages, tmp_path, widths=WIDTHS, shots=None):
    files = {}
    for name, page in pages.items():
        f = tmp_path / f"{name}.html"
        f.write_text(page, encoding="utf-8")
        files[name] = str(f)
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"pages": files, "widths": widths, "shots": str(shots) if shots else None}))
    run = subprocess.run([_node(), str(PROBE), str(cfg)], capture_output=True, text=True, timeout=600, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


@pytest.fixture
def seen(pages, tmp_path):
    return _probe(pages, tmp_path)


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("name", ["home", "corrections"])
def test_the_links_and_the_ai_line_each_stay_on_one_line_with_no_sideways_scroll(seen, name, width, mode):
    f = seen[name][str(width)][mode]
    assert f["fits"], f
    assert re.sub(r"\s+", " ", f["groupText"]).strip() == LINKS
    assert len(f["groupLineTops"]) == 1, f["groupLineTops"]
    assert f["aiText"] == AI_WORDS and len(f["aiLineTops"]) == 1, f


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("name", ["home", "corrections"])
def test_the_email_and_the_mcp_link_keep_a_44_px_tap_area(seen, name, width, mode):
    f = seen[name][str(width)][mode]
    assert f["email"]["height"] >= 44, f["email"]
    assert f["mcp"]["height"] >= 44, f["mcp"]


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("name", ["home", "corrections"])
def test_the_email_is_one_normal_line_from_contact_and_the_ai_line_adds_no_space(seen, name, width, mode):
    f = seen[name][str(width)][mode]
    if abs(f["emailTop"] - f["contactTop"]) > 1:  # the email wrapped to the next line (390): it starts right under
        assert 0 <= f["emailTop"] - f["contactBottom"] <= f["contactFont"] * 0.75, f
    # The AI line is one normal line tall: the MCP link's 44 px tap area adds no space to it, and it sits below the note.
    assert f["aiBox"]["height"] <= f["aiFont"] * 2, f["aiBox"]
    assert f["aiTop"] > f["noteBottom"], f
