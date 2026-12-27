"""Ticket HP-1. One header and one footer for every page.

Like one rubber stamp used on every sheet: every page (home, disease, medicine, the protein page when it
exists, both indexes and their letter and search pages, /search, /corrections and the small pages) prints
its header and footer from here, so they can never drift apart.

Where the pieces live
    web/index.html  holds the one copy of the header and footer markup and their CSS (its
                    <header class="site-header">, <footer class="site-footer"> and the line of CSS marked
                    "Ticket HP-1"). That file is the home page, so the home page needs no second copy; it
                    is the header with every switch off.
    this file       reads those pieces once and draws them for a page: the header with or without the
                    tagline (home only), the Guide link's address, and the search button when
                    ONE_SEARCH_ENABLED is on; the footer with the build, Dataset, trials and release lines.

The header: the wordmark (a link home), the "Guide" link (H7), the search icon (only with
ONE_SEARCH_ENABLED on, and never on the home page, whose own box is the search; SRCH1: it opens a search box
in the header, and without scripts it is a plain link home) and the sun/moon button. Every target is 44 px.
"Guide" goes to /guide when GUIDE_PAGE_ENABLED is on, otherwise to /?guide=1 (today's guide).

Nothing here asks the network.
"""

import functools
import html
import os
import pathlib
import re
from typing import Dict

from moonlight import paid_tier, version

PAGE_FILE = pathlib.Path(__file__).resolve().parent.parent / "web" / "index.html"

ONE_SEARCH_SETTING = "ONE_SEARCH_ENABLED"
SEARCH_JSON_SETTING = "SEARCH_JSON_ENABLED"  # ticket AG2
GUIDE_PAGE_SETTING = "GUIDE_PAGE_ENABLED"
AGENTS_PAGE_SETTING = "AGENTS_PAGE_ENABLED"  # ticket AG7b: /add; FTR2's MCP line only while on
OLD_GUIDE = "/?guide=1"   # today's guide, opened on the home page
GUIDE_PAGE = "/guide"     # the guide's own page, once GUIDE_PAGE_ENABLED is on
SEARCH_PAGE = "/search"
SEARCH_WORD = "Search"    # the search box's own button word (IX1), as the search button's name
GUIDE_LINK = f'<a class="nav-link" href="{OLD_GUIDE}">Guide</a>'
# MAIN 8 (HP-1): the footer note's data words end in "Sources", a link to where the guide names them.
SOURCES_LINK = f'<a href="{OLD_GUIDE}">Sources</a>'
SOURCES_ON_GUIDE_PAGE = GUIDE_PAGE + "#sources"
SEARCH_GLYPH = ('<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                'stroke-width="1.8" aria-hidden="true"><circle cx="11" cy="11" r="7.5"/><path d="m17 17 4.5 4.5"/>'
                '</svg>')
# Ticket SRCH1. Without scripts the icon is a plain link to the home page, whose own box is the search. The script
# turns it into a button that opens a search box in the header itself (made when first opened, so a page that
# never opens it carries no form). The words are HP-4's signed words (home_page.H4, H4_NO_PROTEINS and H5, H6).
SEARCH_LINK = f'<a class="search-btn" href="/" aria-label="{SEARCH_WORD}">{SEARCH_GLYPH}</a>'
PROTEIN_PAGES_SETTING = "PROTEIN_PAGES_ENABLED"  # as HP-4's home: the label names proteins only when they exist
SEARCH_SCRIPT = (
    '<script>(function(){var a=document.currentScript.previousSibling,w=a.closest(".wrap"),'
    'f=document.createElement("form"),i;f.className="hs";f.action="{page}";f.setAttribute("role","search");'
    "f.innerHTML='<input name=q type=search maxlength={longest} aria-label=\"{label}\" "
    "placeholder=\"{hint}\"><button>{button}</button>';i=f.firstChild;"
    'a.setAttribute("role","button");a.setAttribute("aria-expanded",!1);'
    'function s(x){x?w.appendChild(f):f.remove();a.setAttribute("aria-expanded",x);(x?i:a).focus()}'
    'function t(e){e.preventDefault();s(!f.isConnected)}'
    'a.onclick=t;a.onkeydown=function(e){e.key==" "&&t(e)};'
    'w.onkeydown=function(e){e.key=="Escape"&&f.isConnected&&s(!1)}})()</script>')
RELEASE_LINE = "Data: Open Targets release {release}"  # W35


def _switch(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "on", "yes")


def one_search_on() -> bool:
    return _switch(ONE_SEARCH_SETTING)


def search_json_on() -> bool:
    """Ticket AG2: /search.json also needs the one search itself (the same names)."""
    return _switch(SEARCH_JSON_SETTING) and one_search_on()


def search_button() -> str:
    """The header's search icon with its script. The box's label is home_page.H4 (H4_NO_PROTEINS while protein
    pages are off, as HP-4's home does), the placeholder H5 and the button H6: words already signed."""
    from moonlight import home_page  # late: home_page needs nothing from here
    label = home_page.H4 if _switch(PROTEIN_PAGES_SETTING) else home_page.H4_NO_PROTEINS
    return SEARCH_LINK + (SEARCH_SCRIPT.replace("{page}", SEARCH_PAGE).replace("{longest}", str(home_page.SEARCH_LONGEST))
                          .replace("{label}", html.escape(label)).replace("{hint}", html.escape(home_page.H5))
                          .replace("{button}", html.escape(home_page.H6)))


def guide_page_on() -> bool:
    return _switch(GUIDE_PAGE_SETTING)


def agents_page_on() -> bool:
    return _switch(AGENTS_PAGE_SETTING)


def guide_href() -> str:
    return GUIDE_PAGE if guide_page_on() else OLD_GUIDE


def _one(pattern: str, text: str) -> str:
    found = re.search(pattern, text, re.S)
    if not found:
        raise RuntimeError(f"web/index.html has no part matching {pattern[:50]!r}")
    return found.group(1)


@functools.lru_cache(maxsize=1)
def parts() -> Dict[str, str]:
    """The header, footer and their CSS, read once from web/index.html."""
    page = PAGE_FILE.read_text(encoding="utf-8")
    found = {
        "header": _one(r'(<header class="site-header">.*?</header>)', page),
        "tagline": _one(r'(\n  <p class="tagline">.*?</p>)', page),
        "footer": _one(r'(<footer class="site-footer">.*?</footer>)', page),
        "footer_row": _one(r'(<div class="footer-row">.*?</div>)', page),
        "footer_note": _one(r'<div class="footer-note">(.*?)</div>', page),
        "button": _one(r'(<button type="button" class="theme-btn".*?</button>)', page),
        # The header's CSS beyond the wordmark, dot and tagline: the sun/moon button's rules, then HP-1's links.
        "header_css": _one(r"(\.theme-btn\{display:none.*?@media print\{\.theme-btn\{display:none!important\}\})", page)
        + "\n" + _one(r"(/\* Ticket HP-1: the shared header\..*?/\* HP-1 end \*/)", page),
        "footer_css": _one(r"(\.footer-row\{.*?\n\.trials-checked-line\{[^}]*\})", page),
    }
    if GUIDE_LINK not in found["header"]:
        raise RuntimeError("web/index.html's header has no Guide link")
    if SOURCES_LINK not in found["footer_note"]:
        raise RuntimeError("web/index.html's footer note has no Sources link")
    found["footer_ai"] = _one(r'(<div class="footer-note footer-ai">.*?</div>)', page)
    expected = found["footer"] if agents_page_on() else found["footer"].replace(f"  {found['footer_ai']}\n", "", 1)
    if expected != footer_from(found):
        raise RuntimeError("web/index.html's footer is not the one footer site_chrome.py draws")
    return found


def header(home: bool = False) -> str:
    """The header for one page. The tagline is on the home page only; so is the lack of a search icon (SRCH1: the
    home page's own box is the search)."""
    text = parts()["header"]
    if not home:
        text = text.replace(parts()["tagline"], "", 1)
    link = GUIDE_LINK.replace(f'href="{OLD_GUIDE}"', f'href="{guide_href()}"', 1)
    if one_search_on() and not home:
        link += search_button()
    return text.replace(GUIDE_LINK, link, 1)


def with_home_chrome(page: str, fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    """The home page (web/index.html as text) with its header drawn for today's switches and its footer drawn
    with the site's facts, like every other page. With every switch off and no facts it is the file's own
    header and footer, so the page is byte for byte the file."""
    page = page.replace(parts()["header"], header(home=True), 1)
    return page.replace(parts()["footer"], footer(fingerprint, paper_url, release), 1)


def _hidden(hide: bool) -> str:
    return " hidden" if hide else ""


def sources_href() -> str:
    """"Sources": /guide#sources with GUIDE_PAGE_ENABLED on, otherwise today's guide, /?guide=1."""
    return SOURCES_ON_GUIDE_PAGE if guide_page_on() else OLD_GUIDE


# FTR2 / HUMAN1: Shreshth's words live in web/index.html. footer_from drops the line when /add is off.


def footer_from(found: Dict[str, str], fingerprint: str = "", paper_url: str = "", release: str = "",
                sources: str = OLD_GUIDE, omit_contact: bool = False) -> str:
    esc = html.escape
    note = found["footer_note"].replace(SOURCES_LINK, f'<a href="{esc(sources)}">Sources</a>', 1)
    # FTR3: "Dataset" alone, Shreshth's words. paper_url is one of the site's facts every page is drawn with; its
    # address is not shown, and a page drawn without the facts has no Dataset link, as before.
    data = (f' · <a id="data-link" href="{esc(version.DATA_URL)}" target="_blank" rel="noopener noreferrer">Dataset</a>'
            if paper_url else "")
    build = f"Build {esc(fingerprint)}" if re.fullmatch(r"[0-9a-f]{12}", fingerprint or "") else ""
    release_words = RELEASE_LINE.format(release=esc(release)) if release else ""
    if data:  # FTR1: Dataset joins the group of links, inside its span
        assert note.endswith("</span>"), "the footer note ends in its links' group"
        note = note[:-len("</span>")] + data + "</span>"
    row = "" if omit_contact else f'  {found["footer_row"]}\n'
    ai = f"  {found['footer_ai']}\n" if agents_page_on() else ""
    return (f'<footer class="site-footer"><div class="wrap">\n{row}'
            f'  <div class="footer-note">{note}</div>\n'
            f'{ai}'
            f'  <div class="build-line" id="build-line">{build}</div>\n'
            f'  <div class="build-line" id="release-line"{_hidden(not release_words)}>{release_words}</div>\n'
            f"</div></footer>")


def footer(fingerprint: str = "", paper_url: str = "", release: str = "", omit_contact: bool = False) -> str:
    """The one footer: the contact line, the note (with Dataset when the site's facts are given), the build line and the
    data line ("Data: Open Targets release ..."). The same three facts on every page make every footer the
    same bytes. A disease page's "Trial details checked" line is page content, above the footer (MAIN 8).
    On /privacy alone the contact line is left out (ticket HUMAN1)."""
    text = footer_from(parts(), fingerprint, paper_url, release, sources_href(), omit_contact=omit_contact)
    line = paid_tier.footer_line()  # ticket HOME7: "" while PAID_TIER_URL is not set
    after = "  " + (parts()["footer_ai"] if agents_page_on() else '<div class="build-line" id="build-line">')
    return text.replace(after, line + after, 1) if line else text
