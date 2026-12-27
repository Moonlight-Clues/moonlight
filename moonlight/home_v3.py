"""Ticket HOME3. The new home page (canvas "HOME3: home page study"), behind HOME_V3_ENABLED.

OFF unless HOME_V3_ENABLED is 1, true, on or yes. Off, nothing here runs and the home page is exactly what it
was (HP-4, HP-8, DOCTOR1h and the rest, byte for byte). On, api.py hands render() today's page (web/index.html
with the shared header and footer) and what the build knows, and render() changes these pieces and no more:
the <title>, the header's tagline (shown from 760 px wide only), the home section, one style block before
</head>, a few rules inside the night view's own style element, and the one line in the page's script that
lets the box go to /search (HP-4's). home_page.py, department_pages.py and web/index.html are not changed:
this module reads their words and pieces as they are. With V3 on, api.py does not add DOCTOR1h's Departments
row (department_pages.with_home_row): Departments is one of the browse cards here instead.

If the page file no longer has any one of those pieces exactly once, render() gives the page back unchanged:
never half a new page.

The section, in the canvas's order:
1. The sky: tonight's moon (moon.svg) with "Tonight's moon" in a row above the headline (from 1260 px wide,
   beside the headline, 180 px, the words under it); HP-4's headline and line; the search box, its label kept
   for screen readers only; "Try" and three links; HP-4's guide line.
2. "Or browse": one card per section that is on, each in two lines (name; count). Counts are computed.
3. "For example": the breast cancer card (its page's own counts) and, beside it from 760 px, the ERBB2 card:
   the protein page's still drawing, large and centred, its credit line under it, and "View in 3D", which opens
   the protein page's own 3D view in the card itself. Nothing loads before the tap.
4. HP-4's three trust lines, in one bordered block with an icon each.

Words: the new words below are marked "# signed Shreshth 2026-12-13" (MAIN 13's HOME3 ticket) and pinned in
tests/test_home3.py. Reused as they stand, and signed in the same ticket: protein_page.W84 ("Full name:"),
disease_page.W107 and W108, shape3d's button, note and view words, and protein_shape's credit line. The last two
are marked "signed": true in shape3d_words.json and protein_shape_words.json (title, credit and close there).
From 760 px the two example cards are one height: the drawing is capped, centred and as large as fits.

Pass EXP1c of the EXP1 canvas ("Home browse grid"): while EXPANDED_ACCESS_ENABLED is on, a sixth card, Expanded access,
after Clinical trials, its count the records /expanded-access shows. Its two lines are expanded_access_page's, signed
by Shreshth 2026-12-15 (words.json). With six cards, from 360 px it sits beside Clinical
trials on the bottom row (ticket HOME4: under 360 px too, in two even columns) and from 760 px the cards
are 3 by 2. Those rules (SIX_CSS) are added only while the card is drawn: switch off, the page is as it was.

Ticket HOME4 (canvas "HOME4", Design Desk, 17 Dec; MAIN's ticket wins where they differ): the browse tiles take 14 px
corners, as the cards below them, and their names Space Grotesk (the page's own fallback stack, no new font load),
16 px, weight 650. Under 360 px the six tiles are one even grid of two columns (EXP1c's full-width rule is gone);
with five, the odd last tile is full width as before. While SCIENTIST_VIEW_ENABLED is on and ERBB2 has a science
row, the ERBB2 card has one text link after the 3D block, "More for scientists" (L34, signed Shreshth 2026-12-17),
to the protein page with ?box=science, which opens the For scientists box on the server (protein_page.py). It is
outside the 3D block, so it stays with scripts off and on paper. Otherwise nothing is drawn and the card is as before.

Ticket HOME7: while PAID_TIER_URL is set, paid_tier.py's band stands between "Or browse" and "For example", its CSS
after SIX_CSS. Off, the page is as it was.
"""

import hashlib
import html
import json
import pathlib
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

from moonlight import (department_pages, disease_page, expanded_access_page, home_page, paid_tier, protein_page,
                       protein_science, protein_shape, science_box, shape3d)
from moonlight.disease_page import num

SETTING = "HOME_V3_ENABLED"

# ---------------------------------------------------------------- the words
MOON = "Tonight's moon"  # signed Shreshth 2026-12-13
TRY = "Try"  # signed Shreshth 2026-12-13
EXAMPLE = "For example"  # signed Shreshth 2026-12-13
ON_ITS_PAGE = "On its page:"  # signed Shreshth 2026-12-13
NEW_CLUES = "new clues"  # signed Shreshth 2026-12-13
NEW_CLUES_LINE = ("Medicines approved for some other disease that act on a protein linked to this one. "
                  "Connections worth reading about, never treatments.")  # signed Shreshth 2026-12-13
BROWSE = "Or browse"  # signed Shreshth 2026-12-13
PAGES = "{n} pages"  # signed Shreshth 2026-12-13
SPECIALTIES = "{n} specialties"  # signed Shreshth 2026-12-13
RECRUITING = "{n} recruiting"  # signed Shreshth 2026-12-13
SCIENTISTS_LINK = "More for scientists"  # signed Shreshth 2026-12-17 (L34, ticket HOME4)
PAGE_ONE = "{n} " + home_page.H9_PAGE  # HP-4's own word, for a list of one page (never the case on the live site)

# The cards' names: the same words as HP-4's rows, TRIALS1's card and DOCTOR1h's row (Departments takes its own
# path from department_pages, as DOCTOR1h's row does).
KINDS = (("diseases", "Diseases", "/diseases"), ("medicines", "Medicines", "/medicines"),
         ("proteins", "Proteins", "/proteins"), ("departments", "Departments", department_pages.PATH),
         ("trials", "Clinical trials", "/trials"))

# The worked examples and the three "Try" links (canvas HOME3, signed with the words).
BREAST_CANCER = "MONDO_0007254"
ERBB2 = "ENSG00000141736"
TRY_DISEASE = ("asthma", "MONDO_0004979")
TRY_MEDICINE = ("metformin", "CHEMBL1431")
TRY_PROTEIN = ("EGFR", "ENSG00000146648")

# Every word the 3D view shows, as signed (they are read from their own files, never typed again here).
VIEW_WORDS = ("button", "note", "loading", "error", "title", "hint", "key", "very_high", "confident", "low",
              "very_low")

ROUTE = "/home3d/"
HERE = pathlib.Path(__file__).resolve().parent
VIEW_TEMPLATE = HERE / "home3d" / "view.js"


def enabled_value(value: Optional[str]) -> bool:
    return home_page.enabled_value(value)


class Card(NamedTuple):
    name: str
    line: str
    href: str


def cards(diseases: Optional[int] = None, medicines: Optional[int] = None, proteins: Optional[int] = None,
          departments: Optional[int] = None, trials: Optional[int] = None,
          expanded_access: Optional[int] = None) -> List[Card]:
    """The "Or browse" cards, in the signed order. A section that is off (None) has no card."""
    counts = {"diseases": diseases, "medicines": medicines, "proteins": proteins, "departments": departments,
              "trials": trials}
    out = []
    for key, name, href in KINDS:
        n = counts[key]
        if n is None:
            continue
        if key == "departments":
            line = SPECIALTIES.format(n=num(n))
        elif key == "trials":
            line = RECRUITING.format(n=num(n))
        else:
            line = (PAGE_ONE if n == 1 else PAGES).format(n=num(n))
        out.append(Card(name, line, href))
    if expanded_access is not None:  # pass EXP1c: expanded_access_page's words, signed Shreshth 2026-12-15
        out.append(Card(expanded_access_page.HOME_TILE,
                        expanded_access_page.HOME_TILE_LINE.format(n=num(expanded_access)), expanded_access_page.PATH))
    return out


# ---------------------------------------------------------------- what the build knows

def try_links(pages, medicine_links: Optional[Dict[str, str]], protein_links: Optional[Dict[str, str]]
              ) -> List[Tuple[str, str]]:
    """(word, address) for each "Try" link whose page is there. A page that is not: no link."""
    out = []
    slug = pages.slug_of(TRY_DISEASE[1]) if pages is not None else None
    if slug:
        out.append((TRY_DISEASE[0], "/disease/" + slug))
    slug = (medicine_links or {}).get(TRY_MEDICINE[1])
    if slug:
        out.append((TRY_MEDICINE[0], "/medicine/" + slug))
    slug = (protein_links or {}).get(TRY_PROTEIN[1])
    if slug:
        out.append((TRY_PROTEIN[0], "/protein/" + slug))
    return out


def disease_example(pages) -> Optional[dict]:
    """Breast cancer's card, read from its own page's row: the tiles' two counts and the New clues tab's count.
    None (no "For example" at all) if the page or its clue count is not in the build."""
    if pages is None:
        return None
    slug = pages.slug_of(BREAST_CANCER)
    row = pages.by_slug(slug) if slug else None
    if row is None or row.get("clues_main") is None:
        return None
    facts = row["facts"]
    return {"href": "/disease/" + slug, "name": disease_page.display_name(facts["disease"]["id"],
                                                                          facts["disease"]["name"]),
            "approved": row["approved_main"], "trials": row["trials_tab"], "clues": row["clues_main"],
            "proteins": [p.get("id") for p in row["proteins"]]}


def protein_example(disease: Optional[dict], proteins) -> Optional[dict]:
    """ERBB2's card, only when it is on breast cancer's list of most linked proteins, has a page and has a shape
    file. Else None: the disease card shows alone. Protein pages off (proteins is None): None too."""
    if disease is None or proteins is None or not protein_shape.enabled() or ERBB2 not in disease["proteins"]:
        return None
    row = proteins.by_id(ERBB2)
    slug = proteins.links().get(ERBB2)
    acc = protein_page.shape_ids().get(ERBB2)
    rows = protein_shape.load(acc) if row is not None and slug and acc else None
    if rows is None:
        return None
    # Ticket HOME4: the scientists link, only while the switch is on and the protein has a science row.
    science = protein_science.enabled() and protein_science.row_for_slug(slug) is not None
    return {"href": "/protein/" + slug, "symbol": row["symbol"], "name": row["name"], "acc": acc,
            "points": protein_shape.orient(rows), "science": science}


# ---------------------------------------------------------------- the 3D view, in the card

def _js_value(value) -> str:
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")


def _shared_parts() -> str:
    """The protein page's own view code (shape3d/view.js), the parts that load and draw the model, as they are:
    from its first line of code to its dialog (build), and from its keys to its own entry point. So the home
    card loads, reads and draws the shape exactly as the protein page does."""
    text = shape3d.VIEW_TEMPLATE.read_text(encoding="utf-8")
    start = text.index('"use strict";\n') + len('"use strict";\n')
    first = text[start:text.index("function build(symbol){")]
    second = text[text.index("function keys(v){"):text.index("window.Moonlight3D=")]
    return first + second


VIEW_CSS = (
    ".h3d-live[hidden]{display:none}"
    ".h3d-live .s3d-stage{position:relative;width:100%;aspect-ratio:1;touch-action:none;border-radius:12px;"
    "border:1px solid var(--line);overflow:hidden;background:var(--paper)}"
    ".h3d-live .s3d-stage:focus-visible,.h3d-live .s3d-close:focus-visible{outline:3px solid var(--focus,#287D7C);"
    "outline-offset:3px}"
    ".h3d-live .s3d-hint{font-size:13px;line-height:1.45;color:var(--muted);margin:8px 0 0}"
    ".h3d-live .s3d-key{margin:10px 0 0;font-size:14px;line-height:1.45}"
    ".h3d-live .s3d-key-title{margin:0 0 4px}"
    ".h3d-live .s3d-key ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:4px 16px}"
    ".h3d-live .s3d-key li{display:flex;align-items:center;gap:6px}"
    ".h3d-live .s3d-sw{display:inline-block;width:14px;height:14px;border-radius:3px;border:1px solid var(--line);flex:none}"
    ".h3d-live .s3d-close{margin:10px 0 0;min-height:44px;min-width:88px;padding:0 18px;border:1px solid var(--line);"
    "border-radius:999px;background:var(--paper);color:var(--navy);font:inherit;font-weight:650;cursor:pointer}"
    "@media print{.h3d-live{display:none!important}}"
)


def view_js() -> str:
    """The script the tap loads: the protein page's own loading and drawing code (shape3d/view.js) with the same
    words, library and colours put in, and home3d/view.js, which opens the view in the card instead of a dialog."""
    words = {k: w["text"] for k, w in shape3d.WORDS.items() if k not in ("button", "note")}
    words["credit"] = protein_shape.WORDS["credit"]["text"]
    words["close"] = protein_shape.WORDS["close"]["text"]
    text = VIEW_TEMPLATE.read_text(encoding="utf-8").replace("/*__SHARED__*/", _shared_parts(), 1)
    for name, value in (("__WORDS__", words), ("__LIB__", shape3d.ROUTE + shape3d.LIBRARY["file"]),
                        ("__BANDS__", [{"key": b["key"], "above": b["above"], "colour": b["colour"]}
                                       for b in shape3d.BANDS]),
                        ("__CSS__", VIEW_CSS)):
        assert text.count(name) == 1, name
        text = text.replace(name, _js_value(value))
    return text


VIEW_JS = view_js()
VIEW_NAME = f"view-{hashlib.sha256(VIEW_JS.encode('utf-8')).hexdigest()[:12]}.js"


def asset(name: str) -> Optional[tuple]:
    """(bytes, media type) for the one file served under /home3d/, or None."""
    if name == VIEW_NAME:
        return VIEW_JS.encode("utf-8"), "text/javascript; charset=utf-8"
    return None


# The card's small script: on the tap (never before), load the view script once, then hand it the button.
JS = (
    '(function(){var b=document.getElementById("home-3d-open");if(!b)return;var asked=false;'
    'b.addEventListener("click",function(){if(window.MoonlightHome3D)return window.MoonlightHome3D(b);if(asked)return;'
    'asked=true;var box=b.parentNode,msg=box.querySelector(".s3d-msg"),'
    'pic=document.querySelector("#"+b.getAttribute("aria-controls")+" svg");'
    'if(pic)b.setAttribute("data-w",pic.getBoundingClientRect().width);box.classList.add("s3d-busy");'
    'msg.textContent=b.getAttribute("data-loading");'
    'var s=document.createElement("script");s.src=b.getAttribute("data-view");s.async=true;'
    's.onload=function(){box.classList.remove("s3d-busy");if(window.MoonlightHome3D)window.MoonlightHome3D(b);else s.onerror()};'
    's.onerror=function(){asked=false;s.remove();box.classList.remove("s3d-busy");msg.textContent=b.getAttribute("data-error")};'
    'document.head.appendChild(s)})})();'
)

# ---------------------------------------------------------------- the section

TRUST_ICONS = (
    "M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1",
    "M4 20h4L19 9l-4-4L4 16v4zM13 7l4 4",
    "m8 7-5 5 5 5M16 7l5 5-5 5M13.5 5l-3 14",
)


def _icon(path: str) -> str:
    return ('<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="{path}"/></svg>')


def _moon(moon_svg: str) -> str:
    return f'<div class="h3-moon">{moon_svg}<span>{html.escape(MOON, quote=False)}</span></div>'


def _try(links: Sequence[Tuple[str, str]]) -> str:
    if not links:
        return ""
    chips = "".join(f'<a href="{html.escape(href)}">{html.escape(word)}</a>' for word, href in links)
    return f'<p class="h3-try"><span>{TRY}</span>{chips}</p>'


def _browse(found: Sequence[Card]) -> str:
    if not found:
        return ""
    items = "".join(f'<li><a href="{html.escape(c.href)}"><b>{html.escape(c.name)}</b>'
                    f'<span>{html.escape(c.line)}</span></a></li>' for c in found)
    return (f'<div class="h3-sec"><h2 class="h3-lab">{BROWSE}</h2>'
            f'<ul class="h3-br h3-n{len(found)}">{items}</ul></div>')


def _count(n: int, words: str, one: Optional[str] = None) -> str:
    return f'<li><b>{num(n)}</b><span>{one if (one and n == 1) else words}</span></li>'


def _disease_card(d: dict) -> str:
    return (f'<a class="h3-card h3-dis" href="{html.escape(d["href"])}">'
            f'<span class="h3-kind">{disease_page.W106}</span>'
            f'<span class="h3-nm">{html.escape(d["name"])}</span>'
            f'<span class="h3-kind">{ON_ITS_PAGE}</span>'
            f'<ul class="h3-ls">'
            + _count(d["approved"], disease_page.W107, disease_page.W107_ONE)
            + _count(d["trials"], disease_page.W108, disease_page.W108_ONE)
            + f'<li><b>{num(d["clues"])}</b><span>{NEW_CLUES}<small>{NEW_CLUES_LINE}</small></span></li>'
            f'</ul></a>')


def _protein_card(p: dict) -> str:
    esc = html.escape
    title = protein_shape.WORDS["title"]["text"].replace("{symbol}", p["symbol"])
    still = protein_shape.still_svg(p["points"], protein_shape.PAGE_BOX, title)
    w = shape3d.WORDS
    return (f'<div class="h3-card h3-pro">'
            f'<span class="h3-kind">{protein_page.W83}</span>'
            f'<a class="h3-sym" href="{esc(p["href"])}">{esc(p["symbol"])}</a>'
            f'<p class="h3-full"><span class="h3-kind">{protein_page.W84}</span> {esc(p["name"])}</p>'
            f'<div class="h3-pic" id="home-3d-still">{still}</div>'
            f'<p class="h3-credit">{esc(protein_shape.WORDS["credit"]["text"])}</p>'
            f'<div class="h3-3d" id="home-3d" data-nosnippet>'
            f'<button type="button" class="h3-v3" id="home-3d-open" aria-controls="home-3d-still" '
            f'aria-describedby="home-3d-note" data-model="{esc(shape3d.model_base(p["acc"]))}" '
            f'data-symbol="{esc(p["symbol"])}" data-view="{ROUTE}{VIEW_NAME}" data-error="{esc(w["error"]["text"])}" '
            f'data-loading="{esc(w["loading"]["text"])}"><span class="s3d-spin" aria-hidden="true"></span>'
            f'{esc(w["button"]["text"])}</button>'
            f'<p class="s3d-note" id="home-3d-note">{esc(w["note"]["text"])}</p>'
            f'<p class="s3d-msg" role="status"></p></div>'
            + _scientists(p) +
            f'<noscript><style>.h3-3d{{display:none}}</style></noscript>'
            f'<script>{JS}</script>'
            f'</div>')


def _scientists(p: dict) -> str:
    """Ticket HOME4: one text link to the protein page with its For scientists box open; "" without a science row."""
    if not p.get("science"):
        return ""
    href = f'{p["href"]}?box={protein_page.SCIENCE_BOX}#{science_box.BOX_ID}'
    return f'<p class="h3-sci-line"><a class="h3-sci" href="{html.escape(href)}">{SCIENTISTS_LINK}</a></p>'


def _examples(disease: Optional[dict], protein: Optional[dict]) -> str:
    if disease is None:
        return ""
    both = " h3-two" if protein else ""
    return (f'<div class="h3-sec"><h2 class="h3-lab h3-lab-strong">{EXAMPLE}</h2>'
            f'<div class="h3-ex{both}">{_disease_card(disease)}{_protein_card(protein) if protein else ""}</div></div>')


def _trust() -> str:
    corrections = f'<a href="{home_page.CORRECTIONS_PATH}">{home_page.H11_LINK}</a>'
    code = f'<a href="{home_page.CODE_URL}">{home_page.H12_LINK}</a>'
    # The full stop after "Corrections" and "GitHub" never wraps alone: the link and its full stop share one
    # unbreakable span (MAIN 13, 13 Dec). The words are HP-4's, unchanged.
    def kept(line: str, link: str) -> str:
        return line.replace("{link}.", '<span class="h3-nw">{link}.</span>').format(link=link)
    lines = (home_page.H10, kept(home_page.H11, corrections), kept(home_page.H12, code))
    items = "".join(f"<li>{_icon(icon)}<span>{line}</span></li>" for icon, line in zip(TRUST_ICONS, lines))
    return f'<div class="h3-sec"><ul class="h3-tr">{items}</ul></div>'


def _paid_tier() -> str:
    """Ticket HOME7: the Direction Map's band, on a line of its own; "" while PAID_TIER_URL is not set."""
    band = paid_tier.band()
    return f"    {band}\n" if band else ""


def section(proteins: bool, moon_svg: str, found: Sequence[Card], links: Sequence[Tuple[str, str]],
            disease: Optional[dict], protein: Optional[dict]) -> str:
    """The new home section. It keeps today's ids (home, search-form, disease-search): the page's script binds
    them when it loads; data-one-search tells that script to let the form go to /search (HP-4)."""
    heading = home_page.H2 if proteins else home_page.H2_NO_PROTEINS
    label = home_page.H4 if proteins else home_page.H4_NO_PROTEINS
    return (f'<section id="home" class="search-area h3">\n'
            f'    <div class="h3-sky">\n'
            f'      {_moon(moon_svg)}\n'
            f'      <h1>{heading}</h1>\n'
            f'      <p class="h3-sub">{home_page.H3} {home_page.H3_KEPT}</p>\n'
            f'      <form id="search-form" data-slot="search" data-one-search autocomplete="off" method="get" '
            f'action="{home_page.SEARCH_PATH}" role="search">\n'
            f'        <label for="disease-search" class="h3-sr">{label}</label>\n'
            f'        <div class="search-box">\n'
            f'          {home_page.SEARCH_GLYPH}\n'
            f'          <input id="disease-search" name="q" type="search" maxlength="{home_page.SEARCH_LONGEST}" '
            f'placeholder="{home_page.H5}">\n'
            f'          <button class="btn" type="submit">{home_page.H6}</button>\n'
            f'        </div>\n'
            f'      </form>\n'
            f'      {_try(links)}\n'
            f'      {home_page.GUIDE_LINE}\n'
            f'    </div>\n'
            f'    {_browse(found)}\n'
            f'{_paid_tier()}'
            f'    {_examples(disease, protein)}\n'
            f'    {_trust()}\n'
            f'  ')


# Only the new parts. Colours are the page's own variables where it has them, so the night view follows; the sky
# is HP-8's (day navy and cream, the header's grey-blue, the gold focus). Every link and button 44 px.
CSS = """<style id="home-v3">
/* Ticket HOME3 (canvas "HOME3: home page study"). */
@media (max-width:759.98px){.site-header .tagline{display:none}}
.main:has(> #home.h3:not([hidden])):has(> #results[hidden]){padding-bottom:28px}
#home.h3{max-width:760px}
.h3-sky{position:relative;background:#101F31;color:#F5F0E8;box-shadow:0 0 0 100vmax #101F31;clip-path:inset(0 -100vmax);margin-top:-28px;padding:16px 0 11px}
.h3-sky::after{content:"";position:absolute;left:0;right:0;bottom:0;height:1px;background:var(--line);box-shadow:0 0 0 100vmax var(--line);clip-path:inset(0 -100vmax)}
.h3-moon{display:flex;align-items:center;gap:10px;font-size:13px;line-height:1.4;color:#C4D2D9}
.h3-moon .home-moon{display:block;flex:none;width:44px;height:44px;margin:0}
#home.h3 h1{margin:8px 0 6px;font-size:35px;line-height:1.08;font-weight:700;letter-spacing:-.035em;color:#F5F0E8;max-width:none}
.h3-sub{margin:0 0 14px;color:#C4D2D9}
.h3-sr{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);clip-path:inset(50%);white-space:nowrap;border:0}
.h3-sky .search-box{border-color:#C7D7D9;box-shadow:none}
.h3-sky .search-box input{font-size:16px}
.h3-sky .search-box input::placeholder{color:var(--muted);opacity:1}
.h3-sky .btn{padding:11px 16px;font-size:14px}
.h3-try{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:10px 0 0;font-size:14px;line-height:1.3;color:#C4D2D9}
.h3-try a{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border:1px solid #36507A;border-radius:999px;color:#F5F0E8;text-decoration:none;font-weight:650;white-space:nowrap}
.h3-try a:hover{text-decoration:underline;text-underline-offset:3px}
.h3-sky .guide-line{margin:2px 0 0;color:#C4D2D9}
.h3-sky .guide-line a{color:#F5F0E8;display:inline-flex;align-items:center;min-height:44px}
.h3-sky a:focus-visible,.h3-sky .search-box:focus-within{outline-color:#E9B45B}
.h3-sec{padding-top:22px}
.h3-lab{margin:0 0 8px;font:400 12px/1.4 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;letter-spacing:0;color:var(--muted)}
.h3-lab-strong{font-weight:700;color:var(--navy)}
.h3-br{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.h3-br li:last-child:nth-child(odd){grid-column:1/-1}
.h3-br a{display:block;min-height:64px;height:100%;background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:10px 12px;text-decoration:none}
.h3-br b{display:block;font-family:"Space Grotesk",system-ui,-apple-system,"Segoe UI",sans-serif;font-weight:650;font-size:16px;line-height:1.4;color:var(--teal-text)}
.h3-br span{display:block;font-size:13px;line-height:1.4;color:var(--muted)}
.h3-ex{display:grid;grid-template-columns:minmax(0,1fr);gap:10px}
.h3-card{display:block;min-width:0;background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:14px;text-decoration:none;color:var(--navy)}
.h3-kind{display:block;font-size:12px;line-height:1.4;color:var(--muted)}
.h3-nm,.h3-sym{display:block;font-family:"Space Grotesk",system-ui,-apple-system,"Segoe UI",sans-serif;font-weight:700;font-size:20px;line-height:1.2;letter-spacing:-.02em;margin:2px 0 6px;color:var(--navy)}
.h3-sym{display:inline-flex;align-items:center;min-height:44px;margin:0;color:var(--teal-text);text-underline-offset:3px}
.h3-ls{list-style:none;margin:4px 0 0;padding:0;color:var(--navy)}
.h3-ls li{display:flex;gap:12px;align-items:baseline;padding:7px 0;border-top:1px solid var(--line);font-size:15px;line-height:1.4}
.h3-ls li:first-child{border-top:0}
.h3-ls b{flex:none;min-width:50px;font-family:"Space Grotesk",system-ui,-apple-system,"Segoe UI",sans-serif;font-size:22px;line-height:1}
.h3-ls small{display:block;font-size:12.5px;line-height:1.4;color:var(--muted);margin-top:2px}
.h3-full{margin:0 0 8px;font-size:14px;line-height:1.45}
.h3-full .h3-kind{display:inline}
.h3-pro{--ps-head:var(--teal-text);--ps-tail:color-mix(in srgb,var(--gold) var(--ps-gold-share,50%),var(--navy))}
.h3-pic[hidden]{display:none}
.h3-pic .ps-still{display:block;width:100%;height:auto;aspect-ratio:1}
.h3-pro .ps-h path{stroke:var(--paper)}
__COLOURS__
.h3-credit{margin:6px 0 0;font-size:12px;line-height:1.45;color:var(--muted)}
.h3-3d{margin:10px 0 0}
.h3-sci-line{margin:2px 0 0;font-size:14px;line-height:1.45}
.h3-sci-line a{display:inline-flex;align-items:center;min-height:44px;font-size:14px;color:var(--teal-text);text-decoration:underline;text-underline-offset:3px}
.h3-3d[hidden]{display:none}
.h3-v3{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 14px;border:0;border-radius:10px;background:#287D7C;color:#FFFFFF;font-weight:700;font-size:14px}
.h3-v3:hover{background:#2C7977}
.h3-3d .s3d-note{font-size:12px;line-height:18px;color:var(--muted);margin:6px 0 0}
.h3-3d .s3d-msg{font-size:14px;line-height:20px;color:var(--navy);margin:6px 0 0}.h3-3d .s3d-msg:empty{display:none}
.h3-3d .s3d-spin{display:none;width:16px;height:16px;border:2px solid #FFFFFF66;border-top-color:#FFFFFF;border-radius:50%;animation:h3-turn .9s linear infinite}
.h3-3d.s3d-busy .s3d-spin{display:inline-block}
@keyframes h3-turn{to{transform:rotate(360deg)}}
@media (prefers-reduced-motion:reduce){.h3-3d .s3d-spin{animation-duration:4s}}
.h3-tr{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:minmax(0,1fr);background:var(--paper);border:1px solid var(--line);border-radius:14px}
.h3-tr li{display:flex;align-items:center;gap:12px;padding:10px 14px;min-height:48px;font-size:14px;line-height:1.4;color:var(--navy);border-top:1px solid var(--line)}
.h3-tr li:first-child{border-top:0}
.h3-tr svg{flex:none;color:var(--teal-text)}
/* The link keeps a 44 px target without making its line taller than the others (MAIN 13, 13 Dec). */
.h3-tr a{display:inline-block;padding:12px 0;margin:-12px 0}
.h3-nw{white-space:nowrap}
@media (max-width:380px){.h3-try{gap:6px}.h3-try a{padding:0 10px}}
@media (hover:hover){.h3-br a:hover,a.h3-card:hover{border-color:var(--teal)}}
@media (min-width:760px){
.h3-sky{margin-top:-44px;padding:36px 0 23px}
#home.h3 h1{font-size:56px}
.h3-sec{padding-top:28px}
.h3-br{display:flex}.h3-br li{flex:1 1 0;min-width:0}
.h3-ex.h3-two{grid-template-columns:repeat(2,minmax(0,1fr))}
/* Side by side the two cards are one height: the drawing takes only the height the disease card leaves
   (contain:size keeps it from setting the height), centred and as large as fits, never under 160 px; if that
   floor makes the protein card the taller, the disease card's rows share the difference, so it has no empty
   foot either (MAIN 13, 13 Dec). */
.h3-ex.h3-two .h3-card{display:flex;flex-direction:column}
.h3-ex.h3-two .h3-pic:not([hidden]){flex:1 1 0;min-height:160px;contain:size;display:flex;align-items:center;justify-content:center}
.h3-ex.h3-two .h3-pic .ps-still{width:auto;height:100%;max-width:100%}
/* The three rows share the card's height equally, each number centred beside its label (MAIN 13, 13 Dec).
   A grid of 1fr rows, not flex: at 760 the third row's words need more than a third of the list, and flex
   rows cannot shrink below their words, so equal rows take the tallest row's height. */
.h3-ex.h3-two .h3-ls{flex:1 1 auto;display:grid;grid-auto-rows:1fr}
.h3-ex.h3-two .h3-ls li{flex:1 1 0;align-items:center}
.h3-tr{grid-template-columns:repeat(3,minmax(0,1fr))}
.h3-tr li{border-top:0;border-left:1px solid var(--line);min-height:64px}
.h3-tr li:first-child{border-left:0}
}
@media (min-width:1260px){
.h3-sky>.h3-moon{position:absolute;left:calc(100% + 48px);top:50%;margin-top:-104px;width:180px;flex-direction:column;gap:4px;text-align:center}
.h3-sky>.h3-moon .home-moon{width:180px;height:180px}
#home.h3 h1{margin-top:0}
}
@media print{.h3-moon{display:none!important}.h3-3d,.h3-try{display:none!important}}
</style>
""".replace("__COLOURS__", "".join(".h3-pro " + rule + "}" for rule in protein_shape._colour_css().split("}") if rule))

# Pass EXP1c: the grid with the Expanded access card, added to the style above only while that card is drawn. Six
# cards: two even columns at every width under 760 px (ticket HOME4 took out EXP1c's rule that made the last two full
# width under 360 px); from 760 px three across, two rows.
SIX_CSS = """/* Pass EXP1c (EXP1 canvas, "Home browse grid"): the sixth card. */
@media (min-width:760px){.h3-br.h3-n6{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}}
"""

# The night view's own style element (screen only, switched by the sun and moon button) gets these. #home: they
# must beat the day rules of the home-v3 style element, which comes later in the page.
NIGHT_CSS = """/* Ticket HOME3: the night sky is the night band, the header's colour at night. */
#home .h3-sky{background:var(--night-band);color:#E6DFD3;box-shadow:0 0 0 100vmax var(--night-band)}
#home.h3 .h3-sky h1{color:#E6DFD3}
#home .h3-moon,#home .h3-sub,#home .h3-try,#home .h3-sky .guide-line{color:#B6C4CF}
#home .h3-try a,#home .h3-sky .guide-line a{color:#E6DFD3}
#home .h3-sky .search-box{border-color:#4A6488}
#home .home-moon-lit{fill:#E6DFD3}
#home .h3-v3{background:var(--night-fill);color:var(--night-fill-text)}
#home .h3-v3:hover{background:#337F80}
"""


def render(page: str, *, proteins: bool, moon_svg: str, found: Sequence[Card], links: Sequence[Tuple[str, str]],
           disease: Optional[dict] = None, protein: Optional[dict] = None) -> str:
    """Today's page with HOME3's home. Unchanged if the file is not the shape this expects."""
    for piece in (home_page.OLD_TITLE, home_page.OLD_TAGLINE, home_page.OLD_SECTION_START, home_page.HEAD_END,
                  home_page.OLD_SUBMIT, home_page.NIGHT_START):
        if page.count(piece) != 1:
            return page
    start = page.index(home_page.OLD_SECTION_START)
    end = page.find(home_page.SECTION_END, start)
    if end < 0:
        return page
    title = home_page.H13 if proteins else home_page.H13_NO_PROTEINS
    tagline = home_page.H1 if proteins else home_page.H1_NO_PROTEINS
    page = page[:start] + section(proteins, moon_svg, found, links, disease, protein) + page[end:]
    night = page.index(home_page.NIGHT_START)
    close = page.index("</style>", night)
    page = page[:close] + NIGHT_CSS + page[close:]
    page = page.replace(home_page.OLD_TITLE, f"<title>{title}</title>", 1)
    page = page.replace(home_page.OLD_TAGLINE, f'<p class="tagline">{tagline}</p>', 1)
    css = CSS
    if any(card.href == expanded_access_page.PATH for card in found):
        css = css.replace("</style>\n", SIX_CSS + "</style>\n", 1)
    if paid_tier.url():  # ticket HOME7: off, the style is as it was
        css = css.replace("</style>\n", paid_tier.CSS + "</style>\n", 1)
    page = page.replace(home_page.HEAD_END, css + home_page.HEAD_END, 1)
    return page.replace(home_page.OLD_SUBMIT, home_page.NEW_SUBMIT, 1)
