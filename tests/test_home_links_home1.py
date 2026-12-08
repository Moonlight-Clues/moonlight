"""Ticket HOME1: one quiet row on the home page: Paper · Data (Zenodo) · For AI assistants.
New words "Data (Zenodo)" and "For AI assistants" are UNSIGNED. Saved files only, no network.
Paper's address is filled by the page script from /api/version, as the footer's Paper link is."""
import pathlib
import re

HOME = (pathlib.Path(__file__).resolve().parent.parent / "web" / "index.html").read_text(encoding="utf-8")
ROW = re.search(r'<div class="footer-note home-links" id="home-links">(.*?)</div>', HOME, re.S).group(1)
FOOTER = re.search(r'<footer class="site-footer">.*?</footer>', HOME, re.S).group(0)


def test_the_row_has_the_two_new_links_with_exact_urls():
    assert '<a href="https://doi.org/10.5281/zenodo.24960362" target="_blank" rel="noopener noreferrer">Data (Zenodo)</a>' in ROW
    assert '<a href="https://mcp.moonlightclues.com/" target="_blank" rel="noopener noreferrer">For AI assistants</a>' in ROW
    assert ROW.index("Data (Zenodo)") < ROW.index("For AI assistants")


def test_paper_comes_first_in_the_row_from_the_versions_paper_url():
    assert ROW.startswith('<span id="home-paper-slot"></span>')
    script = HOME[HOME.index('const slot = byId("home-paper-slot")'):]
    assert "v.paper_url" in script[:400] and 'a.textContent = "Paper"' in script[:600]


def test_the_row_adds_no_heading_box_badge_icon_or_extra_text():
    assert not re.search(r"<(h\d|img|svg|button|ul)\b", ROW)
    text = re.sub(r"<[^>]+>", "", ROW)
    assert text == "Data (Zenodo)For AI assistants"  # Paper and the dots are drawn by the script and CSS
    for word in ("free", "only", "broadest"):
        assert word not in text.lower()


def test_the_footer_and_its_paper_link_are_unchanged():
    assert ('<span class="footer-links"><a href="/?guide=1">Sources</a> · <a href="/corrections">Corrections</a> · '
            '<a href="/privacy">Privacy</a></span>') in FOOTER
    assert "Zenodo" not in FOOTER and "For AI assistants" not in FOOTER
    assert 'paper.id = "paper-link"' in HOME and 'paper.textContent = "Paper";' in HOME
    assert '#paper-link{display:inline-flex;min-width:0;text-align:start}' in HOME  # FTR1 css


def test_the_row_looks_like_the_footers_links():
    assert 'class="footer-note home-links"' in HOME  # the footer note's size (11px) and colour
    css = re.search(r"\.home-links\{[^}]*\}", HOME).group(0)
    assert "flex-wrap:wrap" in css and "white-space:nowrap" in HOME[HOME.index(".home-links"):][:200]
