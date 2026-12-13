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

Ticket HP-8 ("Night sky", HP2 study), behind HOME_SKY_ENABLED and only with HOME_V2_ENABLED on: render() is
handed tonight's moon (moon.svg) and puts the headline, its line, the box's label, the box and the guide line
on a navy sky with the moon above them (beside them, in the right margin, from 1260 px wide). Same parts,
same order, same words; the moon has no words. Without moon_svg, render() is exactly HP-4's.
"""

from typing import List, Optional, Sequence, Tuple

from moonlight.disease_page import esc, num

SETTING = "HOME_V2_ENABLED"
SKY_SETTING = "HOME_SKY_ENABLED"  # ticket HP-8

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

# Ticket HP-8. Every rule is for screens: printed, the page is HP-4's and the moon is left off. Colours are
# the site's own: the day navy #101F31 and cream #F5F0E8, the header's pale grey-blue #C4D2D9 (the tagline),
# and the gold #E9B45B that the header already uses for focus. The box keeps its own fill.
SKY_CSS = """<style id="home-sky">
/* Ticket HP-8: Night sky (HP2 study). Screen only. */
@media screen{
#home h1{font-size:35px;line-height:1.1;font-weight:700;letter-spacing:-.035em}
.home-sky{background:#101F31;box-shadow:0 0 0 100vmax #101F31;clip-path:inset(0 -100vmax);margin-top:-28px;padding:20px 0 22px}
.home-sky h1{color:#F5F0E8}
.home-sky .intro p,.home-sky label,.home-sky .guide-line{color:#C4D2D9}
.home-sky .guide-line a{color:#F5F0E8}
.home-sky a:focus-visible,.home-sky .search-box:focus-within{outline-color:#E9B45B}
.home-sky .intro{margin-bottom:20px}
.home-moon{display:block;width:64px;height:64px;margin:0 0 4px}
}
@media screen and (min-width:760px){#home h1{font-size:clamp(35px,4.375vw,56px)}.home-sky{margin-top:-44px;padding:36px 0 28px}}
@media screen and (min-width:1260px){.home-sky{position:relative}.home-sky>.home-moon{position:absolute;left:calc(100% + 48px);top:50%;width:180px;height:180px;margin:-90px 0 0}}
@media screen and (prefers-reduced-motion:no-preference){.home-moon-lit{animation:home-moon-in .8s ease-out}}
@keyframes home-moon-in{from{opacity:0}}
@media print{.home-moon{display:none!important}}
</style>
"""
# The night view's own style element (screen only, switched by the sun and moon button) gets these.
SKY_NIGHT_CSS = """/* Ticket HP-8: the night sky is the night band, the header's colour at night. #home: these must beat the
   day rules of the home-sky style element, which comes later in the page. */
#home .home-sky{background:var(--night-band);box-shadow:0 0 0 100vmax var(--night-band)}
#home .home-sky h1{color:#E6DFD3}
#home .home-sky .intro p,#home .home-sky label,#home .home-sky .guide-line{color:#B6C4CF}
#home .home-sky .guide-line a{color:#E6DFD3}
#home .home-sky .home-moon-lit{fill:#E6DFD3}
"""
NIGHT_START = '<style id="night" media="screen and (prefers-color-scheme: dark)">'
SKY_START = '<div class="home-sky">'
SKY_END = '</div><!-- /home-sky -->'

Row = Tuple[str, int, str]  # (kind, how many pages, the A to Z list's address)


def enabled_value(value: Optional[str]) -> bool:
    return (value or "").strip().lower() in ("1", "true", "on", "yes")


def rows(diseases: Optional[int], medicines: Optional[int], proteins: Optional[int] = None) -> List[Row]:
    """The rows to print, in the study's order. A list that is not there (None) has no row."""
    found = (("Diseases", diseases, "/diseases"), ("Medicines", medicines, "/medicines"),
             ("Proteins", proteins, "/proteins"))
    return [(kind, n, href) for kind, n, href in found if n is not None]


def trials_row(n: int) -> Row:
    """Ticket TRIALS1: the card under Proteins, in Shreshth's words: "Clinical trials · 27,104 recruiting · by disease
    and country". The count is computed by the caller from the trials file."""
    return ("Clinical trials", n, "/trials")


def departments_row(n: int) -> Row:
    """Ticket DOCTOR1h: Shreshth's row, second in order, signed 13 Dec 2026: "Departments · 16 specialties · A to Z".
    The count is the departments index's own count; the row is added only while DOCTOR_VIEW_ENABLED is on."""
    return ("Departments", n, "/departments")


def _row(kind: str, n: int, href: str) -> str:
    """H9: the kind in bold, then "· 3,273 pages · A to Z" in grey, as one line of words."""
    rest = H9.format(kind="", n=num(n), pages=H9_PAGE if n == 1 else H9_PAGES).strip()
    if href == "/trials":  # ticket TRIALS1
        rest = f"· {num(n)} recruiting · by disease and country"
    if href == "/departments":  # ticket DOCTOR1h
        rest = f"· {num(n)} specialties · A to Z"  # "Departments · {n} specialties · A to Z", signed Shreshth 2026-12-13
    return (f'<li><a class="home-row" href="{esc(href)}"><span><b>{esc(kind)}</b> '
            f'<span class="home-count">{esc(rest)}</span></span></a></li>')


def section(found: Sequence[Row], proteins: bool, moon_svg: Optional[str] = None,
            trials: Optional[int] = None, departments: Optional[int] = None) -> str:
    """The new home section. It keeps today's ids (search-form, disease-search) because the page's
    script binds them when it loads; data-one-search tells that script to let the form go.
    HP-8: with moon_svg, the moon, headline, line, label, box and guide line sit in the sky block."""
    heading = H2 if proteins else H2_NO_PROTEINS
    label = H4 if proteins else H4_NO_PROTEINS
    browse = ""
    if departments is not None:  # ticket DOCTOR1h: second in order, after Diseases
        found = list(found)
        found.insert(min(1, len(found)), departments_row(departments))
    if trials is not None:  # ticket TRIALS1: the fourth row, only when /trials is live
        found = list(found) + [trials_row(trials)]
    if found:
        browse = (f'    <h2 class="home-label">{H8}</h2>\n'
                  f'    <ul class="home-rows">{"".join(_row(*r) for r in found)}</ul>\n')
    corrections = f'<a href="{CORRECTIONS_PATH}">{H11_LINK}</a>'
    code = f'<a href="{CODE_URL}">{H12_LINK}</a>'
    sky_open = f"    {SKY_START}{moon_svg}\n" if moon_svg else ""
    sky_close = f"    {SKY_END}\n" if moon_svg else ""
    return (f'{OLD_SECTION_START}\n'
            f'{sky_open}'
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
            f'{sky_close}'
            f'{browse}'
            f'    <ul class="home-trust">'
            f'<li><span>{H10}</span></li>'
            f'<li><span>{H11.format(link=corrections)}</span></li>'
            f'<li><span>{H12.format(link=code)}</span></li>'
            f'</ul>\n'
            f'  ')


def render(page: str, found: Sequence[Row], proteins: bool, moon_svg: Optional[str] = None,
           trials: Optional[int] = None, departments: Optional[int] = None) -> str:
    """Today's page with design A's home. Unchanged if the file is not the shape this expects.
    HP-8: with moon_svg, the night sky too; if the night view's style is not there exactly once, HP-4's page."""
    if moon_svg and page.count(NIGHT_START) != 1:
        moon_svg = None
    for piece in (OLD_TITLE, OLD_TAGLINE, OLD_SECTION_START, HEAD_END, OLD_SUBMIT):
        if page.count(piece) != 1:
            return page
    start = page.index(OLD_SECTION_START)
    end = page.find(SECTION_END, start)
    if end < 0:
        return page
    title = H13 if proteins else H13_NO_PROTEINS
    tagline = H1 if proteins else H1_NO_PROTEINS
    page = page[:start] + section(found, proteins, moon_svg, trials, departments) + page[end:]
    if moon_svg:
        night = page.index(NIGHT_START)
        close = page.index("</style>", night)
        page = page[:close] + SKY_NIGHT_CSS + page[close:]
    page = page.replace(OLD_TITLE, f"<title>{title}</title>", 1)
    page = page.replace(OLD_TAGLINE, f'<p class="tagline">{tagline}</p>', 1)
    page = page.replace(HEAD_END, CSS + (SKY_CSS if moon_svg else "") + HEAD_END, 1)
    return page.replace(OLD_SUBMIT, NEW_SUBMIT, 1)
