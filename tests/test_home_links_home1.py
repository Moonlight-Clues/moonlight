"""Ticket HOME1: one quiet row on the home page: Paper · Data (Zenodo) · For AI assistants.
New words "Data (Zenodo)" and "For AI assistants" are UNSIGNED. Saved files only, no network.
Paper's address is filled by the page script from /api/version, as the footer's Paper link is."""
import pathlib
import re

HOME = (pathlib.Path(__file__).resolve().parent.parent / "web" / "index.html").read_text(encoding="utf-8")
ROW = re.search(r'<div class="home-links" id="home-links">(.*?)</div>', HOME, re.S).group(1)
FOOTER = re.search(r'<footer class="site-footer">.*?</footer>', HOME, re.S).group(0)


def test_the_row_has_the_two_new_links_with_exact_urls():
    assert '<a href="https://doi.org/10.5281/zenodo.24960362" target="_blank" rel="noopener noreferrer">Data (Zenodo)</a>' in ROW
    assert '<a href="https://mcp.moonlightclues.com/" target="_blank" rel="noopener noreferrer">For AI assistants</a>' in ROW
    assert ROW.index("Data (Zenodo)") < ROW.index("For AI assistants")


def test_the_row_holds_two_links_only_and_no_paper_slot_or_script():
    assert len(re.findall(r"<a\b", ROW)) == 2
    assert "home-paper" not in HOME  # no slot, no script that fills one


def test_exactly_one_paper_link_on_the_page_the_footers():
    assert HOME.count('paper.id = "paper-link"') == 1 and HOME.count('textContent = "Paper"') == 1
    assert "Paper" not in re.sub(r"<[^>]+>", "", ROW)


def test_the_dot_sits_only_between_the_two_links_never_leading():
    css = HOME[HOME.index(".home-links{"):][:300]
    assert ".home-links>a+a::before" in css and "first-child" not in css
    assert "display:inline-block;text-decoration:none" in css  # the dot is not underlined, as the footer's are not


def test_the_row_is_in_the_home_view_so_results_and_guide_hide_it():
    home = HOME[HOME.index('<section id="home"'):HOME.index('<section id="results"')]
    assert 'id="home-links"' in home


def test_the_footer_and_its_paper_link_are_unchanged():
    assert ('<span class="footer-links"><a href="/?guide=1">Sources</a> · <a href="/corrections">Corrections</a> · '
            '<a href="/privacy">Privacy</a></span>') in FOOTER
    assert "Zenodo" not in FOOTER and "For AI assistants" not in FOOTER
    assert 'paper.id = "paper-link"' in HOME and 'paper.textContent = "Paper";' in HOME
    assert '#paper-link{display:inline-flex;min-width:0;text-align:start}' in HOME  # FTR1 css


def test_the_row_looks_like_the_footers_links():
    assert 'footer-note home-links' not in HOME  # the footer's own class is left to the footer (FTR1's probe reads the first)
    own = HOME[HOME.index(".home-links{"):][:200]
    assert "font-size:11px" in own and "color:var(--muted)" in own  # the footer note's size and colour
    css = re.search(r"\.home-links\{[^}]*\}", HOME).group(0)
    assert "flex-wrap:wrap" in css and "white-space:nowrap" in HOME[HOME.index(".home-links"):][:200]
