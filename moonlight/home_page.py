"""Ticket HP-4. The home page as design A (HP1 study, step 3 A and step 6), behind HOME_V2_ENABLED.

With the switch off, nothing here runs and the home page is web/index.html byte for byte. With it on,
api.py hands render() today's page and the rows to print; render() changes five things and no more:
the <title> (H13), the tagline (H1), the home section (H2 to H6, H8 to H12), a small style block, and
one line in the page's script so the box goes to /search instead of the old disease search.

If the page file no longer has any one of those pieces exactly once, render() gives the page back
unchanged: never half a new page.

The words are H1 to H13 of the study's table "Unsigned wording for Kashish", as written, with MAIN 8's
changes: H10 is "Each card names its source.", and while PROTEIN_PAGES_ENABLED is off, H1, H2, H4, H9
and H13 leave out proteins. H7 (the header's "Guide" link) belongs to HP-1's header and is not here.
UNSIGNED: Kashish signs the words before the switch goes on.
"""

from typing import List, Optional, Sequence, Tuple

from moonlight.disease_page import esc, num

SETTING = "HOME_V2_ENABLED"

# ---------------------------------------------------------------- the words (UNSIGNED)
H1 = "An open-source explorer of diseases, medicines and proteins, built from public research data."
H1_NO_PROTEINS = "An open-source explorer of diseases and medicines, built from public research data."
H2 = "Look up a disease, a medicine or a protein."
H2_NO_PROTEINS = "Look up a disease or a medicine."
H3 = "Type a name to begin."
H3_KEPT = "Research clues, not treatment recommendations."  # today's second sentence, kept word for word
H4 = "Search diseases, medicines and proteins"
H4_NO_PROTEINS = "Search diseases and medicines"
H5 = "Type a name"
H6 = "Search"
H8 = "Or browse, A to Z"
H9 = "{kind} · {n} {pages} · A to Z"
H9_PAGES, H9_PAGE = "pages", "page"
H10 = "Each card names its source."
H11 = "Every change made by hand is listed: {link}."
H11_LINK = "Corrections"
H12 = "The code is open for anyone to read: {link}."
H12_LINK = "GitHub"
H13 = "Moonlight: look up a disease, a medicine or a protein"
H13_NO_PROTEINS = "Moonlight: look up a disease or a medicine"
# Kept word for word from today's home.
GUIDE_LINE = '<p class="guide-line">New here? <a href="#guide" data-guide>How to use Moonlight.</a></p>'

CODE_URL = "https://github.com/Moonlight-Clues/moonlight"  # CITATION.cff's repository-code
CORRECTIONS_PATH = "/corrections"
SEARCH_PATH = "/search"  # ticket HP-3's one search
SEARCH_LONGEST = 100     # the same as today's box and /api/search

# ---------------------------------------------------------------- today's page, as it is
OLD_TITLE = "<title>Moonlight</title>"
OLD_TAGLINE = ('<p class="tagline">An open-source explorer of medicines and trials for any disease, '
               'built from public research data.</p>')
OLD_SECTION_START = '<section id="home" class="search-area">'
SECTION_END = "</section>"
HEAD_END = "</head>"
OLD_SUBMIT = ('  byId("search-form").addEventListener("submit", event => {\n'
              '    event.preventDefault();\n')
NEW_SUBMIT = ('  byId("search-form").addEventListener("submit", event => {\n'
              '    if (event.currentTarget.hasAttribute("data-one-search")) return;  // ticket HP-4: a plain form to /search\n'
              '    event.preventDefault();\n')

SEARCH_GLYPH = ('<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                'stroke-width="1.8" aria-hidden="true"><circle cx="11" cy="11" r="7.5"/><path d="m17 17 4.5 4.5"/>'
                '</svg>')

# Only the new parts. Colours are the page's own variables, so the night view follows. Every link 44 px.
CSS = """<style id="home-v2">
/* Ticket HP-4: home as design A. */
.home-label{font-family:inherit;font-size:12px;font-weight:400;letter-spacing:0;color:var(--muted);margin:22px 0 8px}
.home-rows{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.home-row{display:flex;align-items:center;min-height:44px;padding:10px 14px;background:var(--paper);border:1px solid var(--line);border-radius:12px;text-decoration:none;color:var(--teal-text);font-size:15px}
.home-row:hover{border-color:var(--teal)}.home-row:active{background:var(--mist)}
.home-row b{font-weight:650}.home-row .home-count{color:var(--muted);font-variant-numeric:tabular-nums}
.home-trust{list-style:none;margin:22px 0 0;padding:0;font-size:13px;line-height:1.5;color:var(--muted)}
.home-trust li{display:flex;align-items:center;min-height:44px}
.home-trust a{display:inline-flex;align-items:center;min-height:44px}
#home .guide-line a{display:inline-flex;align-items:center;min-height:44px}
@media(min-width:760px){.home-rows{display:flex;flex-wrap:wrap}.home-row{white-space:nowrap}}
</style>
"""

Row = Tuple[str, int, str]  # (kind, how many pages, the A to Z list's address)


def enabled_value(value: Optional[str]) -> bool:
    return (value or "").strip().lower() in ("1", "true", "on", "yes")


def rows(diseases: Optional[int], medicines: Optional[int], proteins: Optional[int] = None) -> List[Row]:
    """The rows to print, in the study's order. A list that is not there (None) has no row."""
    found = (("Diseases", diseases, "/diseases"), ("Medicines", medicines, "/medicines"),
             ("Proteins", proteins, "/proteins"))
    return [(kind, n, href) for kind, n, href in found if n is not None]


def _row(kind: str, n: int, href: str) -> str:
    """H9: the kind in bold, then "· 3,273 pages · A to Z" in grey, as one line of words."""
    rest = H9.format(kind="", n=num(n), pages=H9_PAGE if n == 1 else H9_PAGES).strip()
    return (f'<li><a class="home-row" href="{esc(href)}"><span><b>{esc(kind)}</b> '
            f'<span class="home-count">{esc(rest)}</span></span></a></li>')


def section(found: Sequence[Row], proteins: bool) -> str:
    """The new home section. It keeps today's ids (search-form, disease-search) because the page's
    script binds them when it loads; data-one-search tells that script to let the form go."""
    heading = H2 if proteins else H2_NO_PROTEINS
    label = H4 if proteins else H4_NO_PROTEINS
    browse = ""
    if found:
        browse = (f'    <h2 class="home-label">{H8}</h2>\n'
                  f'    <ul class="home-rows">{"".join(_row(*r) for r in found)}</ul>\n')
    corrections = f'<a href="{CORRECTIONS_PATH}">{H11_LINK}</a>'
    code = f'<a href="{CODE_URL}">{H12_LINK}</a>'
    return (f'{OLD_SECTION_START}\n'
            f'    <div class="intro">\n'
            f'      <h1>{heading}</h1>\n'
            f'      <p>{H3} {H3_KEPT}</p>\n'
            f'    </div>\n'
            f'    <form id="search-form" data-slot="search" data-one-search autocomplete="off" method="get" '
            f'action="{SEARCH_PATH}" role="search">\n'
            f'      <label for="disease-search" class="fine muted">{label}</label>\n'
            f'      <div class="search-box">\n'
            f'        {SEARCH_GLYPH}\n'
            f'        <input id="disease-search" name="q" type="search" maxlength="{SEARCH_LONGEST}" '
            f'placeholder="{H5}">\n'
            f'        <button class="btn" type="submit">{H6}</button>\n'
            f'      </div>\n'
            f'    </form>\n'
            f'    {GUIDE_LINE}\n'
            f'{browse}'
            f'    <ul class="home-trust">'
            f'<li><span>{H10}</span></li>'
            f'<li><span>{H11.format(link=corrections)}</span></li>'
            f'<li><span>{H12.format(link=code)}</span></li>'
            f'</ul>\n'
            f'  ')


def render(page: str, found: Sequence[Row], proteins: bool) -> str:
    """Today's page with design A's home. Unchanged if the file is not the shape this expects."""
    for piece in (OLD_TITLE, OLD_TAGLINE, OLD_SECTION_START, HEAD_END, OLD_SUBMIT):
        if page.count(piece) != 1:
            return page
    start = page.index(OLD_SECTION_START)
    end = page.find(SECTION_END, start)
    if end < 0:
        return page
    title = H13 if proteins else H13_NO_PROTEINS
    tagline = H1 if proteins else H1_NO_PROTEINS
    page = page[:start] + section(found, proteins) + page[end:]
    page = page.replace(OLD_TITLE, f"<title>{title}</title>", 1)
    page = page.replace(OLD_TAGLINE, f'<p class="tagline">{tagline}</p>', 1)
    page = page.replace(HEAD_END, CSS + HEAD_END, 1)
    return page.replace(OLD_SUBMIT, NEW_SUBMIT, 1)
