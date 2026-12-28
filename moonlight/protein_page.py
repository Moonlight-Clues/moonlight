"""Ticket PP-2. /protein/<slug>: the protein page, drawn on the server.

Modelled on the medicine page (medicine_page.py), from PP-1's contract (PROTEIN_DATA_PP1.md,
section 4) and Kashish's seven answers (section 7, MAIN 8, 5 Dec).

Where everything comes from, and nothing else:
  - proteins.sqlite (scripts/build_proteins.py): the protein's symbol, name, UniProt's
    sentence, its UniProt id (ticket PROT1: the one Swiss-Prot accession in
    protein_uniprot.json, from Open Targets target proteinIds), its level and address, and
    ids only: the diseases whose top-proteins box holds it (with the rank, used for order
    only), the full-page medicines that act on it (with the direction from that medicine's
    own row) and its New clue rows (one per disease, with the medicines inside).
  - medicines.sqlite: each medicine's name, forms and Approved diseases, read from the very row
    its medicine page is drawn from (split_approved: the main list, and the wide groups apart).
  - pages.sqlite: each disease's name and address. A display-names row replaces
    the name a list prints. The address stays the one pages.sqlite holds.
  - protein_shape_ids.json: which AlphaFold file in protein_shapes/ is this protein's.
    Shape drawings only (scripts/pick_protein_shapes.py). The UniProt id on the page is the
    one in proteins.sqlite, not this file.
So a protein page can never show a link the disease and medicine pages do not show.

What the page never shows on the screen (Kashish, PP-1 answers 1 and 2): a rank, points, a score
or a count of diseases or medicines. Ticket PRT3c adds one print-only line, "Showing {k} of {n}.", on the
linked-disease list (hidden on the screen, UNSIGNED).
Ticket R2-STYLE (MAIN 14): long lists of diseases, medicines and New clue rows show 10 rows, then the shared
"Show {k} more" (r2_style.py), where k is the size of the next step (10, or what is left), never a total.
A medicine's own "Approved for" line keeps its "Show more" (PMFIX1, PF5): it is one line, not a list of rows.

What the server never writes here: a New clue. The New clues tab is empty in the HTML and
marked data-nosnippet; the browser fills it with link rows from /api/protein-clues, as the
medicine page does.

Ticket R2-PROTEIN (REFRESH2 canvas, protein boards): the tiles are the tabs (Medicines that act on it, Diseases
linked to it, New clues), each with its number; the page opens on the first with content. Below the tabs, on every
tab, "About {symbol}" holds the shape, the UniProt id and UniProt's words, and the science box's slot. The New
clues tile's number is the count of rows /api/protein-clues answers (the route works it out); the rows stay in
the browser. The tiles' numbers are the only counts on the screen besides "Show {k} more" and L3's ({n}).

The whole feature sits behind PROTEIN_PAGES_ENABLED (protein_shape.SETTING), OFF unless set.
Off, nothing in this file is reached. Unlisted pages send noindex.

Ticket PP-3 adds, behind the same switch: /proteins and its letter pages (disease_index.py's code, a
new Kind, listed proteins only, filed by symbol), sitemap-proteins.xml from the very rows the index
uses, and links(): protein id -> address, for the medicine and disease pages' protein names. An
address is always the one proteins.sqlite holds, never built from a symbol.
"""

import json
import os
import pathlib
import re
import sqlite3
import threading
from typing import Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

from moonlight import (clingen_dosage, clingen_validity, disease_index, disease_page, hpa_tissue, medicine_page,
                       protein_shape, r2_style, science_box, shape3d, symptom_terms)
from moonlight.disease_page import (BRAND, DISEASE_GLYPH, DOCTOR_LINE, PROTEIN_GLYPH, SITE, TAP_CLOSE,
                                    TAP_OPEN, W206, W207, esc, num)
from moonlight.medicine_page import CAPSULE_GLYPH

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_FILE = HERE / "proteins.sqlite"
FILE_ENV = "MOONLIGHT_PROTEINS_FILE"
SHAPE_IDS_FILE = HERE / "protein_shape_ids.json"
SHAPE_IDS_ENV = "MOONLIGHT_SHAPE_IDS_FILE"
LISTED, UNLISTED = "listed", "unlisted"

# How much of a long list shows first. Every row is in the HTML.
# Ticket R2-STYLE: every list shows r2_style.STEP rows, then "Show {k} more" opens the next STEP.
MEDICINES_SHOWN = r2_style.STEP
DISEASES_SHOWN = r2_style.STEP
DISEASES_PER_MEDICINE = 6   # a medicine's Approved diseases on its line before its own "Show more" (PF5, R23)
CLUES_SHOWN = r2_style.STEP  # PP-1 answer 2: the first 10, then (R2-STYLE) "Show {k} more"

SLUG = re.compile(r"[a-z0-9][a-z0-9-]*")              # build_proteins.SLUG
TARGET_ID = re.compile(r"(?i)ensg[0-9]{11}")

# ---------------------------------------------------------------- words
# UNSIGNED. W numbers are D-P's proposals (PAGE_DESIGN.md, section 10); P numbers are new in PP-2.
# None is public: they are reached only with PROTEIN_PAGES_ENABLED on. A number never moves.
W78 = "Proteins"  # UNSIGNED
W80 = "Diseases linked to it"  # UNSIGNED
W81 = "Medicines that act on it"  # UNSIGNED
W83 = "Protein"  # UNSIGNED
W84 = "Full name:"  # UNSIGNED
W91 = "In UniProt's words:"  # UNSIGNED
W99 = ("Approved for at least one disease, according to the database. "
       '<span class="az-screen">A to Z. </span>Source: Open Targets.')  # UNSIGNED. PRT3d: "A to Z." does not print
W135 = "{symbol} protein: linked diseases and medicines"  # UNSIGNED
# UNSIGNED (ticket OT2, MAIN 9): a protein that had a page and has none in this release keeps its address.
W_OT2_GONE = "The {release} data links this protein to no page on Moonlight."  # UNSIGNED
P1 = "Approved for:"  # UNSIGNED
P2 = "No medicine with a page on Moonlight acts on {symbol}."  # UNSIGNED (W119, made exact)
# UNSIGNED. Replaces W96 ("Strongest link first. Showing {k} of {n}."): no number (PP-1 answer 1).
P3 = "Diseases whose own page lists {symbol} among its most linked proteins. Strongest link first. Source: Open Targets."
P4 = "Wide groups of diseases linked to it"  # UNSIGNED (O2: their own box)
# UNSIGNED. Ticket PRT3c. The same words as W96's count ("Showing {k} of {n}."). Hidden on the screen
# (PP-1). On paper the linked-disease list keeps this line, because paper prints only the rows the
# screen shows by default.
P9 = "Showing {k} of {n}."
P10 = "UniProt id:"  # UNSIGNED (ticket PROT1)
P5 = ("Diseases whose own page lists a medicine that acts on {symbol} as a new clue, through {symbol}. "
      "Connections worth reading about, never treatments.")  # UNSIGNED (W77's pattern)
P7 = "No disease page lists a new clue through {symbol}."  # UNSIGNED (M10's pattern)
P8 = "Moonlight has no page for this protein."  # UNSIGNED (W131's pattern)
# Ticket R2-PROTEIN (REFRESH2 canvas, protein boards). MAIN's word log: signed Shreshth 2026-12-17 in words.json.
L1_ABOUT = "About {symbol}"  # L1: the heading below the tabs, on every tab
L3_CLUE_MEDICINES = "The medicines in these clues ({n})"  # L3: the closed fold at the top of New clues
# Ticket FIXP (AUDIT-V2), MAIN's word log, signed Shreshth 2026-12-17.
L23_HOW_WE_KNOW = "Each fact names its source."  # L23: the "How we know" line's last sentence (V15)
L25_NO_DISEASES = "No disease page lists {symbol} among its most linked proteins."  # L25: a Diseases tab with no row (V13)

# Live words, used as they are.
UNIPROT_CREDIT = "Written by UniProt, read through Open Targets. CC BY 4.0."  # web/index.html, sources list
WIDER_TITLE = disease_page.WIDER_TITLE  # "Approved for a wider group"
SHOW_MORE = disease_page.SHOW_MORE
PRINT = disease_page.PRINT
NEW_SEARCH = disease_page.NEW_SEARCH
FORMS = medicine_page.FORMS
# Ticket R2-PROTEIN: the tiles are the tabs. Their names are the live words: W81, W80 and the tab word "New clues".
TABS = ("medicines", "diseases", "clues")
SCIENCE_TAB = "science"
_tab_names = {"medicines": W81, "diseases": W80, "clues": disease_page.TAB_NAMES["clues"],
              SCIENCE_TAB: science_box.TITLE}

# Only the new parts. Lists, rows and folded boxes are the medicine page's (medicine_page.MED_CSS).
PROTEIN_CSS = """
/* ---- Ticket PP-2: the protein page. Only the new parts. ---- */
.prot-head .full-name{font-size:15px;margin:4px 0 0;color:var(--navy)}
.prot-head .full-name .lab{color:var(--muted)}
#found>.page-actions.top,#found>.page-actions.top .print-line{display:flex;flex-direction:row;flex-wrap:wrap;gap:8px;align-items:center;justify-content:flex-start;margin:12px 0 4px}
#found>.page-actions.top .ghost-btn{flex:none}
#found>.page-actions.top .print-line{margin:0}
/* BTN1 (MAIN 9): on a phone (540 px and below) the pair is two underlined text links on the crumb line's right side,
   the same as the medicine page's (disease_page UI2, MAIN 8): no box, a 44 px tap area made of padding. From 541 px, boxed as before. */
@media(max-width:540px){
  #found>.page-actions.top{position:absolute;top:4px;right:0;margin:0;gap:14px;flex-direction:row;flex-wrap:nowrap;z-index:1}
  #found>.page-actions.top .print-line{display:block}
  #found>.page-actions.top .ghost-btn{display:block;min-height:0;height:auto;padding:13px 2px;border:0;border-radius:0;background:none;
    font:inherit;font-size:12px;line-height:18px;font-weight:700;color:var(--teal-text,#287D7C);text-decoration:underline;
    text-decoration-thickness:1px;text-underline-offset:3px;cursor:pointer}
}
/* At 340 px and below the pair wraps onto its own row under the crumb line, with 44 px added under the crumbs for the "PROTEIN" label. */
@media(max-width:340px){
  #found>.page-actions.top{top:48px;right:auto;left:0}
  body:has(#page-actions .ghost-btn):has(.prot-head) .crumbs{margin-bottom:44px}
}
.uniprot{font-size:15px;line-height:1.55;margin:10px 0 0}
/* SEO2: the opening sentence gets the same space above as "In UniProt's words". */
#protein-lede{margin:10px 0 0}
.uniprot .lab{color:var(--muted)}
.uniprot-credit{font-size:12px;color:var(--muted);margin:4px 0 0}
.mrows{list-style:none;margin:0;padding:0;background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);overflow:hidden}
.mrow{padding:10px 16px;border-top:1px solid var(--line)}
.mrow:first-child{border-top:0}
.mrow .mname{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:0}
.mrow .mname a{display:inline-flex;align-items:center;gap:8px;min-height:44px;font-weight:650;color:var(--teal-text);text-decoration:none;overflow-wrap:anywhere}
.mrow .mname a:hover{text-decoration:underline;text-underline-offset:3px}
.mrow .mname .plain{display:inline-flex;align-items:center;gap:8px;min-height:44px;font-weight:650}
.mrow .forms{font-size:13px;color:var(--muted);margin:0 0 4px 22px}
.mrow .mfor{font-size:13.5px;line-height:1.5;margin:2px 0 4px 22px}
.mrow .mfor .lab{color:var(--muted)}
.mrow .mfor a{color:var(--teal-text);padding:14px 8px;margin:0 -8px}  /* AF1: a 44 px tap area by padding; inline, so it follows every wrapped line and takes no room */
/* Ticket PMFIX1 (PF5, R23): "Show more" sits at the end of the line; the names it opens continue that line,
   comma-separated, at the same indent, each with the 44 px tap area above. */
.mrow details.mfor-rest{display:inline}
.mrow details.mfor-rest::details-content{display:contents}
.mrow details.mfor-rest>summary{cursor:pointer;display:inline-flex;align-items:center;min-height:44px;margin:-13px 0 -13px 4px;vertical-align:middle;color:var(--teal-text);font-size:13px;font-weight:650}
.mrow details.mfor-rest>summary::-webkit-details-marker{display:none}
.mrow details.mfor-rest:not([open])>.mfor-more{display:none}
.mrow details.mfor-rest[open]>summary{display:none}
/* Ticket PMFIX1 (PF1): a linked disease's icon and name on one line, and a disease with no page the same, plain. */
#diseases .trow>.plain{display:inline-flex;align-items:flex-start;gap:8px;max-width:100%;box-sizing:border-box;padding:11px 0;min-height:44px;font-weight:400;overflow-wrap:anywhere}
#diseases .trow>.plain .g{flex:none;margin-top:3px}
@media print{.page-actions{display:none!important}}
/* Ticket PRT3c. On paper the linked-disease lists print the rows the screen shows by default:
   the first rows of "Diseases whose own page lists it", not the "Show more" rest, and not the rows
   inside "Wide groups of diseases" (that box stays closed until a tap). "Showing k of n." stays,
   for that list only (it is hidden on the screen). The New clues section prints: its heading, its
   words and the rows the screen shows by default, not the "Show all" rest. The box used to be
   hidden here, and its rows were drawn only when it was opened. Print only.
   Ticket FIX2 (V1): the Wide groups box now prints its rows under its heading, open or closed on screen (MED_CSS
   opens a closed fold on paper); only #wide-rows is no longer hidden here. */
@media print{.showing-print[hidden]{display:block!important}
#diseases-rest,#clues-rest{display:none!important}
[data-part="tap"]{display:none!important}}
/* Ticket FIXP (V1). On paper the Wide groups box prints its heading with its count ("Wide groups of diseases linked to
   it (n)"); since FIX2 its rows print under it. The count is print-only, as "Showing k of n." is. */
.wide-count-print{display:none}
@media print{#wide-box .wide-count-print{display:inline}#wide-box>summary svg{display:none}}
/* Ticket PRT3d. Honest partial lists on paper. "A to Z." does not print here. A heading whose box prints no
   rows does not print (FIXP, V1: the Wide groups heading now prints, with its count; FIX2: and its rows). The New clues intro box
   is whole, and its heading stays with it. The footer is whole on one page, its contact line with it. */
@media print{.az-screen,#clue-medicines{display:none!important}
.clue-intro{break-inside:avoid;page-break-inside:avoid;break-after:avoid;page-break-after:avoid}
.site-footer,.site-footer .wrap,.site-footer .footer-row{break-inside:avoid;page-break-inside:avoid}
.site-footer .footer-row{break-after:avoid;page-break-after:avoid}}
"""


# Ticket R2-PROTEIN (REFRESH2 canvas, protein boards). Loaded just before r2_style.CSS, which stays last. Only the page's variables, day
# and night. The tiles are the tabs; About below them; the medicine row's direction at the right of its name.
R2_PROTEIN_CSS = """
/* ---- Ticket R2-PROTEIN: the protein page on the REFRESH2 canvas. ---- */
body[data-kind="protein"] #found .prot-tabs{margin:14px 0 0}
body[data-kind="protein"] #found .prot-tabs .tile{min-height:68px;min-width:0;padding:9px 10px 8px;background:transparent;gap:2px}
body[data-kind="protein"] #found .prot-tabs .tile .lab{font-size:12.5px;line-height:1.25;overflow-wrap:anywhere}
body[data-kind="protein"] #found .prot-tabs .tile.on{background:var(--paper);border-color:var(--teal);box-shadow:inset 0 -3px 0 var(--teal)}
body[data-kind="protein"] #found .prot-tabs .tile.on .lab{color:var(--navy);font-weight:600}
body[data-kind="protein"] #found .prot-tabs .tile.zero{border-style:dashed}
body[data-kind="protein"] #found .prot-tabs .tile.zero .num{color:var(--muted)}
@media(min-width:768px){body[data-kind="protein"] #found .prot-tabs .tile .num{font-size:30px}body[data-kind="protein"] #found .prot-tabs .tile .lab{font-size:14px}}
body[data-kind="protein"] #found .panel{margin-top:12px}
body[data-kind="protein"] #found .panel[hidden]{display:none}
body[data-kind="protein"] #found .mrow .mname{flex-wrap:nowrap;justify-content:space-between}
body[data-kind="protein"] #found .mrow .mname>:is(a,.plain){min-width:0}
body[data-kind="protein"] #found .mrow .mname>.direction{flex:none;margin-left:auto}
body[data-kind="protein"] #found .crow{padding-top:0;padding-bottom:0}
body[data-kind="protein"] #found .crow>a.whole{display:flex;flex:1 1 100%;width:100%;align-items:center;gap:8px;min-height:48px;padding:8px 0;box-sizing:border-box;
  font-size:15.5px;line-height:1.35;font-weight:500;color:var(--teal-text);text-decoration:none;overflow-wrap:anywhere}
body[data-kind="protein"] #found .crow>a.whole:hover{text-decoration:underline;text-underline-offset:3px}
body[data-kind="protein"] #found .crow>a.whole .g{flex:none}
body[data-kind="protein"] #found .crow>a.whole .cn{flex:1;min-width:0}
body[data-kind="protein"] #found .crow>a.whole::after{content:"";flex:none;width:8px;height:8px;margin-right:3px;border-right:2px solid var(--teal);border-top:2px solid var(--teal);transform:rotate(45deg)}
body[data-kind="protein"] #found .mchips{list-style:none;margin:0;padding:8px 0 0;display:flex;flex-wrap:wrap;gap:6px 14px}
body[data-kind="protein"] #found .mchip{display:inline-flex;align-items:center;gap:6px;min-height:32px;font-size:14px;font-weight:500;color:var(--navy)}
body[data-kind="protein"] #found #clue-medicines{margin:0 0 12px}
body[data-kind="protein"] #found .about{margin-top:26px}
@media print{body[data-kind="protein"] #found .panel[hidden],body[data-kind="protein"] #found .print-head[hidden]{display:block!important}
body[data-kind="protein"] #found .prot-tabs{display:none!important}
body[data-kind="protein"] #found .print-head{break-after:avoid;page-break-after:avoid}}
"""
# Only with the shape (the page draws no shape CSS without it): the smaller shape in About.
R2_PROTEIN_SHAPE_CSS = """
body[data-kind="protein"] #found .about .ps{max-width:220px}
"""

# Ticket SCI3a: the fourth tab, the shape beside the name, and the sheet. Only on a page that has the tab.
# Ticket SCI3g: the For scientists label sits on the tiles' bottom line; the description uses the free
# width; Print sits under the text; the zoom button stays on the drawing's corner.
SCI3A_CSS = """
body[data-kind="protein"] #found .prot-hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(140px,220px);gap:8px 24px;align-items:start}
body[data-kind="protein"] #found .prot-hero.no-shape{grid-template-columns:minmax(0,1fr)}
body[data-kind="protein"] #found .prot-hero .prot-shape{min-width:0;justify-self:end;width:100%;max-width:220px}
body[data-kind="protein"] #found .prot-hero .ps{margin:0;max-width:220px}
body[data-kind="protein"] #found .prot-hero .ps-credit,body[data-kind="protein"] #found .prot-hero .s3d-note,body[data-kind="protein"] #found .sci3g-actions .s3d-note,body[data-kind="protein"] #found .sci3g-actions .s3d-msg{display:none}
body[data-kind="protein"] #found .prot-hero .s3d{margin:8px 0 0;max-width:220px}
body[data-kind="protein"] #found .prot-hero .uniprot{margin-top:8px}
body[data-kind="protein"] #found .prot-tabs.four{grid-template-columns:repeat(4,minmax(0,1fr))}
body[data-kind="protein"] #found .prot-tabs.four .tile .lab{margin-top:auto}
body[data-kind="protein"] #found .prot-tabs .tile.sci-tab{border-color:var(--gold);box-shadow:0 0 0 3px rgba(233,180,91,.22),0 0 16px rgba(233,180,91,.38);background:var(--paper)}
body[data-kind="protein"] #found .prot-tabs .tile.sci-tab .sci-mark{display:flex;align-items:center;height:1.1em;font-family:"Space Grotesk",system-ui,sans-serif;font-size:24px;font-weight:700;line-height:1.1}
body[data-kind="protein"] #found .prot-tabs .tile.sci-tab .sci-dot{display:block;width:12px;height:12px;margin:0;border-radius:50%;background:var(--gold);box-shadow:0 0 0 3px rgba(233,180,91,.28)}
@media(min-width:768px){body[data-kind="protein"] #found .prot-tabs .tile.sci-tab .sci-mark{font-size:30px}}
body[data-kind="protein"] #found .prot-tabs .tile.sci-tab.on{border-color:var(--gold);box-shadow:0 0 0 3px rgba(233,180,91,.28),0 0 18px rgba(233,180,91,.45),inset 0 -3px 0 var(--gold)}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)){display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:24px;align-items:start}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape))> #breadcrumb{grid-column:1/-1}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape))> .prot-hero{display:contents}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .prot-head{grid-column:1;grid-row:2;min-width:0}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .prot-shape,body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps{display:contents}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-pic{grid-column:2;grid-row:2;justify-self:end;position:relative;overflow:hidden;width:220px;max-width:220px}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-crop{display:block;position:relative;overflow:hidden;width:100%;height:100%}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-pic[style*="--sci3g-w"] .ps-still,body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-pic[style*="--sci3g-w"] canvas.ps-live{position:absolute;left:calc(-220px * var(--sci3g-l));top:calc(-220px * var(--sci3g-t));width:220px;height:220px;max-width:none;aspect-ratio:auto}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps figcaption{grid-column:1;grid-row:3;max-width:none;margin-top:8px}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-large{grid-column:1}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape))> .sci3g-actions{display:contents}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) #page-actions{grid-column:1;grid-row:4;justify-self:start;align-self:start}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .s3d{grid-column:2;grid-row:3;justify-self:end;align-self:start;max-width:220px;margin:8px 0 0;text-align:right}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .s3d-open{margin-left:auto}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape))> #tabs{grid-column:1/-1;grid-row:5}
body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape))> :not(#breadcrumb):not(.prot-hero):not(#page-actions):not(.sci3g-actions):not(#tabs){grid-column:1/-1}
@media(max-width:700px){
  body[data-kind="protein"] #found .prot-hero{grid-template-columns:minmax(0,1fr) 92px;gap:4px 12px}
  body[data-kind="protein"] #found .prot-hero.no-shape{grid-template-columns:minmax(0,1fr)}
  body[data-kind="protein"] #found .prot-hero .prot-shape,body[data-kind="protein"] #found .prot-hero .ps{display:contents}
  body[data-kind="protein"] #found .prot-hero .ps-pic{grid-column:2;max-width:92px;justify-self:end}
  body[data-kind="protein"] #found .prot-hero .ps figcaption,body[data-kind="protein"] #found .prot-hero .ps-cap{grid-column:1;max-width:none}
  body[data-kind="protein"] #found .prot-tabs.four{grid-template-columns:repeat(2,minmax(0,1fr))}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)){grid-template-columns:minmax(0,1fr) auto;column-gap:12px}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .prot-shape,body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps{display:contents}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-pic{width:92px;max-width:92px}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-pic[style*="--sci3g-w"]{display:flex;flex-direction:row;align-items:center;gap:4px;overflow:visible!important;width:auto!important;height:auto!important;max-width:none}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-pic[style*="--sci3g-w"] .ps-crop{width:max(44px,calc(92px * var(--sci3g-w)));height:max(56px,calc(92px * var(--sci3g-h)));min-height:56px;flex:none}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-pic[style*="--sci3g-w"] .ps-still,body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-pic[style*="--sci3g-w"] canvas.ps-live{left:calc(-92px * var(--sci3g-l));top:calc((max(56px,92px * var(--sci3g-h)) - 92px * var(--sci3g-h)) / 2 - 92px * var(--sci3g-t));width:92px;height:92px}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-pic[style*="--sci3g-w"] .ps-open{position:static;flex:none}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-pic{grid-column:2;justify-self:end}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps figcaption,body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-cap{grid-column:1;max-width:none}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape))> .sci3g-actions{display:flex;flex-wrap:wrap;align-items:center;gap:8px;grid-column:1/-1;grid-row:4;justify-self:stretch}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .sci3g-actions>#page-actions{display:contents}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .sci3g-actions .s3d{grid-column:auto;grid-row:auto;max-width:none;margin:0;justify-self:start}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .sci3g-actions .s3d-open{display:inline-flex;align-items:center;min-height:44px;padding:0;color:var(--teal-text)}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .sci3g-actions .s3d-face{box-sizing:border-box;min-height:44px;padding:0 13px;border:1px solid var(--line);border-radius:10px;font-size:12px;font-weight:600;line-height:1.2}
  /* Phone: only PROTEIN and the name sit beside the drawing. Full name, description and caption use the full width. */
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .prot-head{display:contents}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .prot-head .kind{grid-column:1;grid-row:2;align-self:start}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .prot-head h1{grid-column:1;grid-row:3;min-width:0;margin-bottom:0}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps-pic{grid-column:2;grid-row:2 / span 2;align-self:start}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .prot-head .full-name{grid-column:1/-1;grid-row:4;max-width:none}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .prot-head .uniprot{grid-column:1/-1;grid-row:5;max-width:none}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .ps figcaption{grid-column:1/-1;grid-row:6;max-width:none}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape))> .sci3g-actions{grid-row:7}
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape))> #tabs{grid-row:8}
}
@media(max-width:340px){
  body[data-kind="protein"] #found:has(> .prot-hero:not(.no-shape)) .sci3g-actions .s3d-face{padding:0 9px}
}
@media screen{body[data-kind="protein"]:has(#science:not([hidden])) #how-we-know{display:none}}
/* The design puts Print, Share and New search under the header. Today's page lifts that row
   above the title (r2_style order:-3). On a science page the title sits inside .prot-hero, so
   the same lift would put the row above the name. Keep it in document order, under the header. */
@media(min-width:541px){
  body[data-kind="protein"] #found:has(> .prot-hero)>#page-actions,
  body[data-kind="protein"] #found:has(> .prot-hero) .sci3g-actions>#page-actions{order:0}
}
@media print{
  body[data-kind="protein"] #found .sci-sheet{display:block}
}
"""


# ------------------------------------------------------------------ the files

class Proteins:
    """proteins.sqlite, opened read-only, once."""

    def __init__(self, con: sqlite3.Connection, path: pathlib.Path):
        self._con = con
        self._lock = threading.Lock()
        self.path = path
        self._links: Optional[Dict[str, str]] = None
        self.record = dict(self._all("select key, value from build"))
        try:  # ticket OT2: a file built before OT2 has no gone table, and nothing is gone
            self._all("select slug from gone limit 1")
            self._has_gone = True
        except sqlite3.Error:
            self._has_gone = False
        try:  # ticket PROT1: a file built before PROT1 has no UniProt ids
            self._all("select uniprot_id from protein_uniprot limit 1")
            self._has_uniprot = True
        except sqlite3.Error:
            self._has_uniprot = False

    @classmethod
    def open(cls, path: Optional[pathlib.Path] = None) -> Optional["Proteins"]:
        """None when the file is missing, unreadable, or not PP-1's: then no protein page exists."""
        path = pathlib.Path(path or os.environ.get(FILE_ENV) or DEFAULT_FILE)
        if not path.is_file():
            return None
        try:
            con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False)
            con.row_factory = sqlite3.Row
            con.execute("select id, slug, symbol, name, sentence, level from protein limit 1").fetchall()
            con.execute("select protein_id, disease_id, rank, wide from protein_disease limit 1").fetchall()
            con.execute("select protein_id, medicine_id, direction from protein_medicine limit 1").fetchall()
            con.execute("select protein_id, disease_id, medicines from protein_clue limit 1").fetchall()
            return cls(con, path)
        except sqlite3.Error:
            return None

    def _all(self, sql: str, args: Sequence = ()) -> List[sqlite3.Row]:
        with self._lock:
            return self._con.execute(sql, args).fetchall()

    def _row(self, where: str, value: str) -> Optional[dict]:
        rows = self._all(f"select * from protein where {where} = ?", (value,))
        if not rows:
            return None
        row = dict(rows[0])
        row["diseases"] = [(r["disease_id"], r["rank"], bool(r["wide"])) for r in self._all(
            "select disease_id, rank, wide from protein_disease where protein_id = ?", (row["id"],))]
        row["medicines"] = [(r["medicine_id"], r["direction"]) for r in self._all(
            "select medicine_id, direction from protein_medicine where protein_id = ?", (row["id"],))]
        row["has_clues"] = bool(self._all("select 1 from protein_clue where protein_id = ? limit 1", (row["id"],)))
        row["uniprot_id"] = None
        if self._has_uniprot:
            found = self._all("select uniprot_id from protein_uniprot where protein_id = ?", (row["id"],))
            if found:
                row["uniprot_id"] = found[0]["uniprot_id"]
        return row

    def by_slug(self, slug: str) -> Optional[dict]:
        return self._row("slug", slug)

    def gone(self, text: str) -> Optional[dict]:
        """Ticket OT2. A pinned address (or its protein's Open Targets id, any capitals) whose protein has
        no page in this release: {"slug", "protein_id", "symbol", "name"}. None for anything else."""
        if not self._has_gone:
            return None
        rows = self._all("select slug, protein_id, symbol, name from gone where slug = ?", (text,))
        if not rows and TARGET_ID.fullmatch(text):
            rows = self._all("select slug, protein_id, symbol, name from gone where protein_id = ? "
                             "order by slug limit 1", (text.upper(),))
        return dict(rows[0]) if rows else None

    def links(self) -> Dict[str, str]:
        """Ticket PP-3. protein id -> slug, for every protein that has a page (listed, or unlisted
        with a page: every row of the file is one). What a medicine or disease page links a protein to."""
        if self._links is None:
            self._links = {r["id"]: r["slug"] for r in self._all("select id, slug from protein")}
        return self._links

    def listed(self) -> List[dict]:
        """The listed pages, as index rows: the symbol is the name it is filed by, the protein's own name
        is the line under it. The one list /proteins and the sitemap's protein part are both made from.
        Ticket SEO1: is_listed is the same rule the page uses for noindex."""
        out = []
        for r in self._all("select slug, symbol, name, level from protein order by slug"):
            if not is_listed({"level": r["level"]}):
                continue
            row = {"slug": r["slug"], "name": r["symbol"], "also_called": []}
            if r["name"] and r["name"].casefold() != r["symbol"].casefold():
                row["detail"] = r["name"]
            out.append(row)
        return out

    def by_id(self, protein_id: str) -> Optional[dict]:
        return self._row("id", protein_id.upper())

    def slug_of(self, text: str) -> Optional[str]:
        """Where an address that is not a page goes for good: an Open Targets id (any capitals), or
        a slug in other capitals. None for anything else."""
        rows = (self._all("select slug from protein where id = ?", (text.upper(),)) if TARGET_ID.fullmatch(text)
                else self._all("select slug from protein where slug = ?", (text.lower(),)))
        return rows[0]["slug"] if rows else None

    def clash(self, bare: str) -> List[Tuple[str, str, str]]:
        """(slug, symbol, name) of each page whose slug is this bare symbol plus its own id
        ("cd99-ensg00000002586", PP-1 answer 6), when two or more share it. Otherwise []."""
        found = [(r["slug"], r["symbol"], r["name"]) for r in self._all(
            "select id, slug, symbol, name from protein where slug like ? escape '\\'",
            (bare.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "-ensg%",))
            if r["slug"] == f"{bare}-{r['id'].lower()}"]
        return sorted(found) if len(found) >= 2 else []

    def clue_rows(self, protein_id: str) -> List[Tuple[str, List[str]]]:
        """(disease id, medicine ids) of each New clue row: one row per disease (PP-1 answer 2a)."""
        return [(r["disease_id"], json.loads(r["medicines"])) for r in self._all(
            "select disease_id, medicines from protein_clue where protein_id = ?", (protein_id,))]


def shape_ids(path: Optional[pathlib.Path] = None) -> Dict[str, str]:
    """Open Targets id -> UniProt accession of its AlphaFold file. {} when the file is missing."""
    path = pathlib.Path(path or os.environ.get(SHAPE_IDS_ENV) or SHAPE_IDS_FILE)
    try:
        return dict(json.loads(path.read_text(encoding="utf-8")).get("ids") or {})
    except (OSError, ValueError, AttributeError):
        return {}


def diseases_named(pages: Optional[disease_page.Pages], ids: Sequence[str]) -> Dict[str, Tuple[str, str]]:
    """disease id -> (slug, name) from pages.sqlite, for the ids that have an address. Every list on the page goes
    through here (its diseases, its wide groups, its New clues), so ticket PF3's rule is applied here once: a symptom
    term (HP_) whose page is not listed, and not kept by hand, is left out."""
    found: Dict[str, Tuple[str, str]] = {}
    if pages is None:
        return found
    wanted = sorted(set(ids))
    for start in range(0, len(wanted), 500):
        part = wanted[start:start + 500]
        marks = ",".join("?" * len(part))
        for r in pages._all(f"select id, slug, name from page where slug is not null and id in ({marks})", part):
            found[r["id"]] = (r["slug"], r["name"])
    terms = [i for i in found if i.startswith(symptom_terms.PREFIX)]
    if terms:
        listed = pages.listed_ids(terms)
        for disease_id in terms:
            if not symptom_terms.shown(disease_id, symptom_terms.LISTED if disease_id in listed else None):
                del found[disease_id]
    return found


# ------------------------------------------------------------- what it holds

def disease_rows(row: dict, named: Dict[str, Tuple[str, str]]) -> Tuple[List[dict], List[dict]]:
    """(diseases most linked, wide groups): each {"id", "slug", "name"}. Ordered by rank (its place
    on that disease's own list), then A to Z. The rank is never shown (PP-1 answer 1)."""
    main, wide = [], []
    for disease_id, rank, is_wide in row["diseases"]:
        if disease_id not in named:
            continue
        slug, name = named[disease_id]
        entry = {"id": disease_id, "slug": slug, "name": name, "rank": rank}
        (wide if is_wide else main).append(entry)
    order = (lambda e: (e["rank"], e["name"].casefold(), e["id"]))
    return sorted(main, key=order), sorted(wide, key=order)


def medicine_entries(row: dict, medicines: Optional[medicine_page.Medicines]) -> List[dict]:
    """Each medicine that acts on it, A to Z: its medicines.sqlite row and the direction."""
    out = []
    for medicine_id, direction in row["medicines"]:
        found = medicines.by_id(medicine_id) if medicines is not None else None
        if found is None or found.get("page") != medicine_page.FULL:
            continue
        out.append({"row": found, "direction": direction})
    return sorted(out, key=lambda e: (e["row"]["name"].casefold(), e["row"]["id"]))


# ------------------------------------------------------------ the index (PP-3)
# The medicine index's words (medicine_page.M14 and the IX_ lines) with "protein" in place of "medicine",
# where the sentence still holds; two are made exact (listed = a listed medicine acts on it; the list is
# filed by symbol). Ticket REFRESH1: signed by Shreshth 2026-12-15, in words.json, with PX_SEARCH_HINT.
PX1 = "Proteins, A to Z"  # (M14)
PX2 = "{n} proteins are acted on by at least one approved medicine in the database. Each has a page."  # (M15)
PX3 = "Or search every protein by symbol"  # (M16)
PX_LANDING_DESCRIPTION = ("Proteins, A to Z, each with the diseases it is linked to, the medicines that act on it "
                          "and its new clues, from public research data.")  # (IX_LANDING_DESCRIPTION)
PX_LETTER_H1 = "Proteins: {letter}"  # (IX_LETTER_H1)
PX_COUNT_MANY = "{n} proteins start with {letter}."
PX_COUNT_ONE = "1 protein starts with {letter}."
PX_COUNT_DIGITS = "{n} proteins start with a number."
PX_COUNT_DIGITS_ONE = "1 protein starts with a number."
PX_SEARCH_LABEL = "Search by protein symbol"  # (IX_SEARCH_LABEL: "name" made exact, rows are filed by symbol)
PX_SEARCH_H1 = "Search the protein list"
PX_SEARCH_FOUND = "Proteins matching “{q}”"
PX_SEARCH_NONE = "No protein found"
PX_SEARCH_BACK = "Back to " + PX1
PX_SEARCH_TITLE = "Search proteins"
PX_SEARCH_HINT = "Type a symbol"  # REFRESH1: the box's placeholder

INDEX_KIND = disease_index.Kind(
    base="/proteins", item="/protein/", glyph=PROTEIN_GLYPH, crumb=W78, h1=PX1, definition="",
    scope=PX2, scope_more="", search_link=PX3, search_link_href="/proteins/search",
    letter_h1=PX_LETTER_H1, count_many=PX_COUNT_MANY, count_one=PX_COUNT_ONE, count_digits=PX_COUNT_DIGITS,
    count_digits_one=PX_COUNT_DIGITS_ONE, landing_title=PX1, landing_description=PX_LANDING_DESCRIPTION,
    letter_title=PX_LETTER_H1, letter_title_digits=PX_LETTER_H1.format(letter="0–9"), letter_description=None,
    search_label=PX_SEARCH_LABEL, search_h1=PX_SEARCH_H1, search_found=PX_SEARCH_FOUND,
    search_none=PX_SEARCH_NONE, search_back=PX_SEARCH_BACK, search_title=PX_SEARCH_TITLE,
    search_hint=PX_SEARCH_HINT, split_over=None)  # REFRESH1: a letter is one list, no "Jump to" chips


def listed_rows(proteins: Proteins) -> List[dict]:
    """ONE function. /proteins and the sitemap's protein part are both made from what this returns."""
    return proteins.listed()


def index_of(proteins: Proteins) -> Optional[disease_index.Index]:
    """The /proteins index, built by the /diseases code. None when no page is listed or a symbol
    starts with neither a letter nor a number."""
    rows = listed_rows(proteins)
    if not rows:
        return None
    try:
        return disease_index.Index(rows, proteins.record.get("release", ""))
    except disease_index.IndexBuildError:
        return None


def sitemap_text(proteins: Proteins) -> str:
    """sitemap-proteins.xml: /proteins, its letter pages, then every listed page, from listed_rows.
    An unlisted protein never appears."""
    index = index_of(proteins)
    paths = []
    if index is not None:
        paths = ["/proteins"] + [disease_index.letter_path(key, INDEX_KIND) for key in index.keys]
        paths += [f"/protein/{row['slug']}" for row in sorted(listed_rows(proteins), key=lambda r: r["slug"])]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    lines += [f"<url><loc>{xml_escape(SITE + path)}</loc></url>" for path in paths]
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def is_listed(row: dict) -> bool:
    return row.get("level") == LISTED


# ----------------------------------------------------------------- the parts

def _direction(direction) -> str:
    parts = disease_page.live_parts()
    return parts.get("direction-" + str(direction), parts["direction-unknown"])


def _disease_name(entry: dict) -> str:
    return esc(disease_page.display_name(entry.get("disease_id") or "", entry.get("disease_name") or ""))


def _disease_list(entries: List[dict]) -> str:
    """A medicine's Approved diseases as plain text (R2-PROTEIN): the first few, then the rest behind "Show more".
    Ticket PMFIX1 (PF5, R23): the rest continues the same line, after a comma, at the same indent."""
    first, rest = entries[:DISEASES_PER_MEDICINE], entries[DISEASES_PER_MEDICINE:]
    out = ", ".join(_disease_name(e) for e in first)
    if rest:
        out += (f'<details class="mfor-rest"><summary>{SHOW_MORE}</summary><span class="mfor-more">, '
                + ", ".join(_disease_name(e) for e in rest) + "</span></details>")
    return out


def _medicine_row(entry: dict, medicine_links: Optional[Dict[str, str]],
                  pages: Optional[disease_page.Pages]) -> str:
    """Ticket R2-PROTEIN: the name, its direction label at the right of the name line, the forms, then "Approved
    for:" with its diseases as plain text, no links. No "Approved for" line when it lists none (L8: the board's
    "no disease with a page on Moonlight" is not used)."""
    row = entry["row"]
    name = esc(row["name"])
    linked = medicine_links is not None and row["id"] in medicine_links
    name = (f'<a href="/medicine/{esc(row["slug"])}">{CAPSULE_GLYPH}<span>{name}</span></a>' if linked
            else f'<span class="plain">{CAPSULE_GLYPH}<span>{name}</span></span>')
    main, wide = medicine_page.split_approved(row["diseases"], row["extra"].get("wide_groups"))
    out = (f'<li class="mrow" data-medicine="{esc(row["id"])}"><p class="mname">{name}'
           f'{_direction(entry["direction"])}</p>{medicine_page.forms_line(row).replace(" id=" + chr(34) + "forms" + chr(34), "")}')
    if main:
        out += f'<div class="mfor" data-part="approved"><span class="lab">{P1}</span> {_disease_list(main)}</div>'
    if wide:
        out += f'<div class="mfor" data-part="wider"><span class="lab">{WIDER_TITLE}:</span> {_disease_list(wide)}</div>'
    return out + "</li>"


def _print_showing(k: int, n: int) -> str:
    """Ticket PRT3c/PRT3d. "Showing k of n." for the linked-disease list, only when rows are left out.
    Hidden on the screen."""
    if n <= 0 or k <= 0 or k >= n:  # PRT3d: no line when every row prints ("Showing 5 of 5." is never printed)
        return ""
    return f'<p class="showing-print" hidden>{esc(P9.format(k=num(k), n=num(n)))}</p>'


def _panel(one: str, open_tab: str, inside: str, extra: str = "") -> str:
    """One tab's panel. Ticket R2-PROTEIN: the tile is its name (aria-labelledby), so the panel has no heading.
    Scripts off, the tiles are links (?tab=) and the server opens the one asked for."""
    hidden = "" if one == open_tab else " hidden"
    # On paper the tiles do not print and every panel does, under its tab's name (print only, as PRT3 printed it).
    return (f'<section class="panel" id="{one}" data-tab-panel="{one}" aria-labelledby="tab-{one}"{extra}{hidden}>'
            f'<h2 class="print-head" hidden>{_tab_names[one]}</h2>{inside}</section>')


def medicines_section(row: dict, entries: List[dict], medicine_links: Optional[Dict[str, str]],
                      pages: Optional[disease_page.Pages] = None, open_tab: str = "medicines") -> str:
    if not entries:  # P2 as live: one grey line
        return _panel("medicines", open_tab,
                      f'<p class="section-desc" id="no-medicines">{esc(P2.format(symbol=row["symbol"]))}</p>')
    first, rest = entries[:MEDICINES_SHOWN], entries[MEDICINES_SHOWN:]
    out = (f'<p class="section-desc">{W99}</p><p class="doctor-line">{DOCTOR_LINE}</p>'
           f'<ul class="mrows" id="medicine-rows">{"".join(_medicine_row(e, medicine_links, pages) for e in first)}</ul>')
    if rest:  # R2-STYLE
        out += r2_style.more_steps("medicine-rows", [_medicine_row(e, medicine_links, pages) for e in rest], "ul",
                                   "mrows", rest_id="medicines-rest")
    return _panel("medicines", open_tab, out)


def _disease_row(entry: dict, pages: Optional[disease_page.Pages]) -> str:
    shown = disease_page.display_name(entry.get("id") or "", entry.get("name") or "")
    inner = f'{DISEASE_GLYPH}<span>{esc(shown)}</span>'
    linked = False
    if pages is not None:
        found = pages.by_slug(entry["slug"])
        linked = found is not None and not disease_page.serves_noindex(found)
    # Ticket PMFIX1 (PF1): with no page, the icon and the name still share one line, in plain weight, no link.
    inner = f'<a href="/disease/{esc(entry["slug"])}">{inner}</a>' if linked else f'<span class="plain">{inner}</span>'
    return f'<li class="trow" data-disease="{esc(entry["id"])}">{inner}</li>'


def diseases_section(row: dict, main: List[dict], wide: List[dict],
                     pages: Optional[disease_page.Pages] = None, open_tab: str = "diseases") -> str:
    if not main and not wide:  # FIXP (V13): L25 as one grey line, not the intro sentence
        return _panel("diseases", open_tab,
                      f'<p class="section-desc" id="no-diseases">{esc(L25_NO_DISEASES.format(symbol=row["symbol"]))}</p>')
    out = f'<p class="section-desc">{esc(P3.format(symbol=row["symbol"]))}</p>'
    if main:
        first, rest = main[:DISEASES_SHOWN], main[DISEASES_SHOWN:]
        out += f'<ul class="trows" id="disease-rows">{"".join(_disease_row(e, pages) for e in first)}</ul>'
        out += _print_showing(len(first), len(main))
        if rest:  # R2-STYLE
            out += r2_style.more_steps("disease-rows", [_disease_row(e, pages) for e in rest], "ul", "trows",
                                       rest_id="diseases-rest")
    if wide:
        out += (f'<details class="wider-box" id="wide-box"><summary>{disease_page.TRIANGLE_SVG}{P4} '
                f'<span data-part="tap">{TAP_OPEN}</span>'
                f'<span class="wide-count-print">({num(len(wide))})</span>'  # FIXP (V1): print-only, after the tap words'
                f'</summary><ul class="trows" id="wide-rows">{"".join(_disease_row(e, pages) for e in wide)}</ul></details>')
    return _panel("diseases", open_tab, out)


def clues_section(row: dict, count: int, open_tab: str = "clues") -> str:
    """Empty on the server: the browser fills #clue-panel from /api/protein-clues. Scripts off: W206.
    With no clue row: P7 as live, one grey line, and nothing is asked for."""
    if not count:
        return _panel("clues", open_tab,
                      f'<p class="section-desc" id="no-clues">{esc(P7.format(symbol=row["symbol"]))}</p>')
    return _panel("clues", open_tab,
                  f'<div class="clue-body" id="clue-panel"><noscript><div class="state-box empty-box"><p>{W206}</p>'
                  f'</div></noscript></div>', extra=" data-nosnippet")


def tiles(numbers: Dict[str, int], open_tab: str, science: bool = False) -> str:
    """Ticket R2-PROTEIN: the tiles are the tabs (one control). A tile whose number is 0 stays, muted.
    Ticket SCI3a: a fourth tab, For scientists, with the gold Moonlight dot, when the sheet has data."""
    out = []
    names = TABS + ((SCIENCE_TAB,) if science else ())
    for one in names:
        on = one == open_tab
        current = ' aria-current="true"' if on else ""
        if one == SCIENCE_TAB:
            cls = "tile ptab sci-tab" + (" on" if on else "")
            mark = '<span class="sci-mark"><span class="sci-dot" aria-hidden="true"></span></span>'
        else:
            n = numbers[one]
            cls = "tile ptab" + (" zero" if n == 0 else "") + (" on" if on else "")
            mark = f'<span class="num">{num(n)}</span>'
        out.append(f'<a class="{cls}" id="tab-{one}" data-tab="{one}" href="{medicine_page.tab_href(one)}"{current}>'
                   f'{mark}<span class="lab">{_tab_names[one]}</span></a>')
    four = " four" if science else ""
    return (f'<nav class="tiles prot-tabs{four}" id="tabs" data-slot="tabs" aria-labelledby="protein-title">'
            f'{"".join(out)}</nav>')


def first_tab(numbers: Dict[str, int], asked: str = "", science: bool = False) -> str:
    """The tab asked for (?tab=), or the first tab with content (HTT opens on Diseases), or Medicines.
    Ticket SCI3a: ?tab=science opens the science tab when that tab is on the page."""
    if asked == SCIENCE_TAB and science:
        return SCIENCE_TAB
    if asked in TABS:
        return asked
    return next((one for one in TABS if numbers[one]), TABS[0])


def science_row(row: dict) -> Optional[dict]:
    """protein_science.row_for_slug(the page's slug), or None (switch SCIENTIST_VIEW_ENABLED off, or no row)."""
    from moonlight import protein_science
    if not protein_science.enabled():
        return None
    return protein_science.row_for_slug(row["slug"])


def pathway_facts(row: dict) -> Optional[dict]:
    """Ticket SCI2: this protein's pathways and gene-change figures, or None (no box, or no row)."""
    from moonlight import protein_pathways
    return protein_pathways.facts_for(row["id"]) if science_row(row) else None


def _named(pages: disease_page.Pages):
    """The stored name of each disease that has a page here, as the page shows it."""
    return lambda ids: {i: disease_page.display_or_stored(i, name) for i, name in pages.names_of(ids).items()}


def dosage_part(row: dict, pages: Optional[disease_page.Pages]) -> str:
    """Ticket INT6: ClinGen's gene dosage lines for this protein's gene; "" with the switch off, no line or no pages file."""
    if pages is None:
        return ""
    return clingen_dosage.science_part(row["symbol"], _named(pages))


def validity_part(row: dict, pages: Optional[disease_page.Pages]) -> str:
    """Ticket INT9: ClinGen's gene and disease validity lines for this protein's gene; "" with the switch off, no line
    or no pages file."""
    if pages is None:
        return ""
    return clingen_validity.science_part(row["symbol"], _named(pages))


def tissue_part(row: dict) -> str:
    """Ticket INT10: where the Atlas finds this gene's RNA; "" with the switch off or a gene it does not name."""
    return hpa_tissue.science_part(row["id"], row["symbol"])


# Ticket HOME4: ?box=science opens the For scientists box on the server (the home page's ERBB2 card links to it), so it
# works in every browser and with scripts off. Any other value, or none, leaves the page as it was.
SCIENCE_BOX = "science"


def validity_rows(row: dict, pages: Optional[disease_page.Pages]) -> list:
    """ClinGen validity rows for the science sheet: disease name, rating, mode, record. [] with the switch off."""
    if pages is None or not hasattr(pages, "names_of"):
        return []
    found = clingen_validity.for_gene(row["symbol"])
    names = pages.names_of([item["disease_id"] for item in found]) if found else {}
    out = []
    for item in found:
        name = names.get(item["disease_id"])
        if name:
            out.append({"name": name, "classification": item["classification"], "mode": item.get("mode") or "",
                        "report": item.get("report") or ""})
    return out


def tissue_row(row: dict) -> Optional[dict]:
    """The Atlas row for this protein, or None."""
    return hpa_tissue.row_for(row["id"])


def science_slot(row: dict, shape_length: Optional[int] = None, box: str = "",
                 pages: Optional[disease_page.Pages] = None) -> str:
    """Ticket SCI3a: the science sheet for this page's protein. Switch off or no row: "".
    box is kept so old ?box=science links still open the science tab (render)."""
    found = science_row(row)
    if not found:
        return ""
    return science_box.sheet(found, row["symbol"], shape_length, pathway_facts(row),
                             validity_rows(row, pages), tissue_row(row))


def shape_length(row: dict, figure: str) -> Optional[int]:
    """Ticket SCI1d: the number of amino acids in the protein's pinned backbone (NB-1's file), only when the page
    shows 3D1's "View in 3D" (figure holds it); otherwise None."""
    if 'id="shape-3d-open"' not in figure:
        return None
    rows = protein_shape.load(shape_ids().get(row["id"]))
    return len(rows) if rows else None


def about_section(row: dict, figure: str, science: str = "") -> str:
    """Ticket R2-PROTEIN: below the tabs, on every tab. "About {symbol}" (L1), the smaller shape with its zoom
    on the picture corner and the 3D button, the UniProt id and UniProt's words, then the science box (SCI1c)."""
    inside = figure + _uniprot(row) + science
    if not inside:
        return ""
    return (f'<section class="section about" id="about" aria-labelledby="about-title">'
            f'<h2 id="about-title">{esc(L1_ABOUT.format(symbol=row["symbol"]))}</h2>{inside}</section>')


def shape_figure(row: dict, gold: bool = False) -> str:
    """PV-1's shape, or "" (no AlphaFold file for this protein, or the switch is off).
    Ticket 3D1: with the drawing, and only with it, the "See the shape in 3D" button under it.
    Ticket SCI1d: gold, the button loads the gold view (the science box shows "Show on the shape")."""
    acc = shape_ids().get(row["id"])
    figure = protein_shape.shape_html(acc, row["symbol"]) if acc else ""
    return figure + shape3d.block_html(acc, row["symbol"], gold) if figure else ""


# Ticket SCI3g: the header picture box, from the still's own backbone points. Fixed after load.
SCI3G_SQUARE = 220
SCI3G_PAD = 8
SCI3G_MIN = 44


def header_crop(acc: str):
    """The still's extent in the 600-unit square, as fractions of that square, or None."""
    rows = protein_shape.load(acc)
    if not rows:
        return None
    points = protein_shape.orient(rows)
    box = float(protein_shape.PAGE_BOX)
    scale = protein_shape._scale(points, protein_shape.PAGE_BOX)
    tube = min(protein_shape.TUBE * scale, box / protein_shape.MAX_TUBE)
    halo = tube * max(protein_shape.WIDTH) + max(2.0, tube * 0.55)
    pad = halo / 2 + SCI3G_PAD
    xs = [box / 2 + x * scale for x, _y, _z in points]
    ys = [box / 2 - y * scale for _x, y, _z in points]
    left, right = max(0.0, min(xs) - pad), min(box, max(xs) + pad)
    top, bottom = max(0.0, min(ys) - pad), min(box, max(ys) + pad)
    min_units = SCI3G_MIN / SCI3G_SQUARE * box

    def expand(a, b):
        if b - a >= min_units:
            return a, b
        extra = min_units - (b - a)
        a = max(0.0, a - extra / 2)
        b = min(box, a + min_units)
        a = max(0.0, b - min_units)
        return a, b

    left, right = expand(left, right)
    top, bottom = expand(top, bottom)
    return {"l": left / box, "t": top / box, "w": (right - left) / box, "h": (bottom - top) / box}


def crop_header_figure(figure: str, acc: str) -> str:
    """Put the fixed picture box on the header figure. Scripts off and print use the same box."""
    crop = header_crop(acc) if figure and acc else None
    if not crop or '<div class="ps-pic">' not in figure:
        return figure
    width, height = SCI3G_SQUARE * crop["w"], SCI3G_SQUARE * crop["h"]
    style = (f'--sci3g-l:{crop["l"]:.4f};--sci3g-t:{crop["t"]:.4f};'
             f'--sci3g-w:{crop["w"]:.4f};--sci3g-h:{crop["h"]:.4f};'
             f'width:{width:.1f}px;height:{height:.1f}px')
    figure = figure.replace('<div class="ps-pic">', f'<div class="ps-pic" style="{style}"><div class="ps-crop">', 1)
    return figure.replace('<button type="button" class="ps-open"',
                          '</div><button type="button" class="ps-open"', 1)


def _how_we_know(record: dict) -> str:
    """W208, with the copy's release and the day it was read: pages.sqlite's record (proteins.sqlite
    keeps no day of its own), so it says what the disease pages say. FIXP (V15): its last sentence is L23 here."""
    start, rest = disease_page.W208
    rest = rest.replace("Each fact below names its source.", L23_HOW_WE_KNOW)
    assert rest.endswith(L23_HOW_WE_KNOW)
    words = rest.format(release=esc(record.get("release", "")),
                        read=disease_page.short_day(record.get("copy_built", "")))
    return f'<div class="how" id="how-we-know">{disease_page.HOW_GLYPH}<div><p><b>{start}</b>{words}</p></div></div>'


def _crumbs(symbol: str) -> str:
    # Ticket PMFIX1 (R16): "Proteins" links to the /proteins index (PP-3, the same switch as this page).
    return (f'<nav aria-label="{W207}" id="breadcrumb"><ol class="crumbs"><li><a href="/">{BRAND}</a>'
            f'<span class="sep" aria-hidden="true">›</span></li><li><a href="{INDEX_KIND.base}">{W78}</a>'
            f'<span class="sep" aria-hidden="true">›</span></li><li><span aria-current="page">{esc(symbol)}</span>'
            f'</li></ol></nav>')


def _top(row: dict, lede: str = "", science: bool = False) -> str:
    # Ticket SEO2. The title block stays together: the symbol, then the full name. The opening
    # sentence follows that block, in the disease page's lede class (muted under-name).
    # No new colour, font or size.
    # Ticket SCI3a: with the science tab, UniProt's sentence replaces the counts sentence.
    if science and row.get("sentence"):
        sentence = f'<p class="uniprot" id="uniprot"><span class="lab">{W91}</span> {esc(row["sentence"])}</p>'
    else:
        sentence = (f'<p class="muted under-name" id="protein-lede">{esc(lede)}</p>' if lede else "")
    name = (f'<p class="full-name" id="full-name"><span class="lab">{W84}</span> {esc(row["name"])}</p>'
            if row.get("name") else "")
    return (f'<div class="prot-head"><p class="kind" id="kind">{PROTEIN_GLYPH}'
            f'<span>{W83}</span></p><h1 id="protein-title">{esc(row["symbol"])}</h1>{name}{sentence}</div>')


def _actions() -> str:
    """Print, Share and New search, under the title. Print and Share show when the script runs."""
    return (f'<div class="page-actions top" id="page-actions"><p class="print-line"><button class="ghost-btn" '
            f'type="button" id="print-page" hidden>{PRINT}</button></p>'
            f'{disease_page.share_button("share-page")}'
            f'<a class="ghost-btn new-search" href="/">{NEW_SEARCH}</a></div>')


def _uniprot(row: dict) -> str:
    """The UniProt id (PROT1), then UniProt's sentence when the copy has one short enough to keep.
    The id is shown on its own when there is no sentence. No new style: the sentence's classes."""
    parts = []
    if row.get("uniprot_id"):
        parts.append(f'<p class="uniprot" id="uniprot-id"><span class="lab">{P10}</span> {esc(row["uniprot_id"])}</p>')
    if row.get("sentence"):
        parts.append(f'<p class="uniprot" id="uniprot"><span class="lab">{W91}</span> {esc(row["sentence"])}</p>')
        parts.append(f'<p class="uniprot-credit">{UNIPROT_CREDIT}</p>')
    return "".join(parts)


def title_of(row: dict) -> str:
    """Listed: W135. Unlisted: the symbol only. TITLE1 drops boilerplate over 60 characters."""
    symbol = row["symbol"]
    if is_listed(row):
        return disease_page.shorten_title(f"{W135.format(symbol=symbol)} | {BRAND}", symbol)
    return disease_page.shorten_title(f"{symbol} | {BRAND}", symbol)


def _disease_count_words(diseases: int) -> str:
    return "1 disease" if diseases == 1 else f"{num(diseases)} diseases"


def description_of(row: dict, diseases: int, medicines: int) -> Optional[str]:
    """Ticket SEO2. The meta description of a listed page, from the counts the page itself lists.
    None for an unlisted page, and when the full name is missing: the sentence would then name
    an empty name. UNSIGNED."""
    full = (row.get("name") or "").strip()
    if not is_listed(row) or not full:
        return None
    symbol = row["symbol"]
    linked = _disease_count_words(diseases)
    if medicines == 0:
        return (f"{symbol} ({full}): linked to {linked}, according to Open Targets. "
                "Not medical advice.")
    acted = ("1 medicine that acts on it" if medicines == 1
             else f"{num(medicines)} medicines that act on it")
    return (f"{symbol} ({full}): linked to {linked}, with {acted}, according to Open Targets. "
            "Not medical advice.")


def lede_of(row: dict, diseases: int, medicines: int, release: str) -> Optional[str]:
    """Ticket SEO2. The opening sentence on a listed page, after the full-name line.
    The full name stays on that line and in the meta description; this sentence names the
    symbol only. The same singular and zero rules as description_of. None for an unlisted
    page, and when the full name is missing. UNSIGNED."""
    full = (row.get("name") or "").strip()
    if not is_listed(row) or not full:
        return None
    symbol = row["symbol"]
    linked = _disease_count_words(diseases)
    opening = f"{symbol} is a human protein. In Open Targets {release} it is linked to {linked}"
    if medicines == 0:
        return opening + "."
    acted = "1 medicine acts on it" if medicines == 1 else f"{num(medicines)} medicines act on it"
    return opening + f", and {acted}."


# ------------------------------------------------------------------ the script

def page_script(row: dict) -> str:
    """With scripts on: the tiles switch tabs without a new page, Print works, the folded boxes say Tap to
    close, and the New clues rows are drawn from /api/protein-clues when the page opens (ticket PRT3c: a print
    can show them without a tap). No clue is in this script or in the HTML."""
    parts = disease_page.live_parts()
    words = {"id": row["id"], "p5": P5.format(symbol=row["symbol"]),
             "doctor": DOCTOR_LINE, "l3": L3_CLUE_MEDICINES, "showMore": r2_style.SHOW_K_MORE, "cap": CLUES_SHOWN,
             "step": r2_style.STEP,
             "p9": P9, "tapOpen": TAP_OPEN, "tapClose": TAP_CLOSE, "problem": disease_page.PROBLEM,
             "problemText": disease_page.PROBLEM_TEXT, "glyph": DISEASE_GLYPH, "tri": disease_page.TRIANGLE_SVG,
             "badges": {k: parts["direction-" + k] for k in ("up", "down", "mixed", "unknown")}}  # FIXP (V7)
    blob = json.dumps(words, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")
    return "<script>\n(function(){\n\"use strict\";\nvar W=" + blob + ";\n" + _SCRIPT + "})();\n</script>\n"


_SCRIPT = r"""
function byId(id){return document.getElementById(id)}
function make(tag,cls,text){var el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el}
var prints=document.querySelectorAll("#print-page");
for(var pb=0;pb<prints.length;pb++){prints[pb].hidden=false;prints[pb].addEventListener("click",function(){window.print()})}
function tapWords(box){box.addEventListener("toggle",function(){var tap=box.querySelector('[data-part="tap"]');if(tap)tap.textContent=box.open?W.tapClose:W.tapOpen})}
var wide=byId("wide-box");if(wide)tapWords(wide);
// Ticket R2-PROTEIN: the tiles are the tabs. Scripts off they are links (?tab=); on, they switch in place.
var tabs=document.querySelectorAll("a.ptab[data-tab]");
function select(name){
  for(var i=0;i<tabs.length;i++){var on=tabs[i].getAttribute("data-tab")===name;
    tabs[i].className=tabs[i].className.replace(/ on\b/,"")+(on?" on":"");
    if(on)tabs[i].setAttribute("aria-current","true");else tabs[i].removeAttribute("aria-current");
    var panel=byId(tabs[i].getAttribute("data-tab"));if(panel)panel.hidden=!on}
  try{history.replaceState(null,"","?tab="+name)}catch(e){}
}
function onTab(ev){var name=this.getAttribute("data-tab");
  if(!name||ev.metaKey||ev.ctrlKey||ev.shiftKey)return;ev.preventDefault();select(name)}
for(var t=0;t<tabs.length;t++)tabs[t].addEventListener("click",onTab);
// Ticket R2-STYLE: "Show {k} more" adds the next rows to the same list and moves focus to the first of them.
function stepButton(list,rows,shown){
  var button=make("button","r2-more-btn");button.type="button";button.id="clues-rest";
  function label(){button.textContent=W.showMore.replace("{k}",String(Math.min(W.step,rows.length-shown)))}
  label();
  button.addEventListener("click",function(){
    var first=null;rows.slice(shown,shown+W.step).forEach(function(r){var li=clueRow(r);if(!first)first=li;list.appendChild(li)});
    shown+=W.step;if(shown>=rows.length)button.remove();else label();
    if(first){var link=first.querySelector("a[href]");if(link)link.focus();else{first.tabIndex=-1;first.focus()}}});
  return button}
// Ticket R2-PROTEIN (L6): the whole row is the link to the disease page's New clues tab. Plain row, no medicines.
function clueRow(row){
  var li=make("li","trow crow"),link=make("a","whole");
  link.href="/disease/"+encodeURIComponent(row.slug)+"?tab=clues";
  link.innerHTML=W.glyph;link.appendChild(make("span","cn",row.disease));
  li.appendChild(link);return li}
// L3: one closed fold, every medicine of these clues once, A to Z, with its direction. FIXP (V7): a medicine with no known
// direction shows "Unknown", as on the Medicines tab (every result shows a direction).
function medicineFold(rows){
  var seen={},list=[];
  rows.forEach(function(r){r.medicines.forEach(function(m){if(!seen[m.name]){seen[m.name]=1;list.push(m)}})});
  list.sort(function(a,b){var x=a.name.toLowerCase(),y=b.name.toLowerCase();return x<y?-1:x>y?1:0});
  var box=make("details","wider-box");box.id="clue-medicines";
  var sum=make("summary");sum.innerHTML=W.tri;sum.appendChild(document.createTextNode(W.l3.replace("{n}",list.length.toLocaleString("en-US"))+" "));
  sum.appendChild(make("span","",W.tapOpen)).setAttribute("data-part","tap");box.appendChild(sum);
  var chips=make("ul","mchips");
  list.forEach(function(m){var chip=make("li","mchip");chip.appendChild(make("span","",m.name));
    var badge=W.badges[m.direction]||W.badges.unknown;if(badge){var hold=make("span");hold.innerHTML=badge;chip.appendChild(hold.firstChild)}
    chips.appendChild(chip)});
  box.appendChild(chips);tapWords(box);return box}
function drawClues(data){
  var panel=byId("clue-panel");panel.textContent="";
  var intro=make("div","clue-intro");intro.appendChild(make("p","tab-words",W.p5));intro.appendChild(make("p","doctor-line",W.doctor));
  panel.appendChild(intro);
  if(!data.rows.length)return;
  panel.appendChild(medicineFold(data.rows));
  var list=make("ul","trows");list.id="clue-rows";panel.appendChild(list);
  data.rows.slice(0,W.cap).forEach(function(r){list.appendChild(clueRow(r))});
  if(data.rows.length>W.cap){
    // Ticket PRT3d. Paper prints the first rows only: say so. Hidden on the screen, shown in print.
    var line=make("p","showing-print",W.p9.replace("{k}",W.cap.toLocaleString("en-US")).replace("{n}",data.rows.length.toLocaleString("en-US")));
    line.hidden=true;panel.appendChild(line);
    panel.appendChild(stepButton(list,data.rows,W.cap))}
  panel.appendChild(make("p","ending",data.ending));
}
var asked=false;
function clues(){
  // Ticket PRT3c. Drawn when the page opens, not only when the tab is tapped, so paper can show the rows.
  if(asked||!byId("clue-panel"))return;asked=true;
  fetch("/api/protein-clues?id="+encodeURIComponent(W.id)).then(function(r){if(!r.ok)throw new Error();return r.json()})
   .then(drawClues).catch(function(){asked=false;var panel=byId("clue-panel");panel.textContent="";
     var boxEl=make("div","state-box empty-box");boxEl.setAttribute("role","alert");
     boxEl.appendChild(make("h3","",W.problem));boxEl.appendChild(make("p","",W.problemText));panel.appendChild(boxEl)});
}
var clueTab=byId("tab-clues");if(clueTab)clueTab.addEventListener("click",clues);
clues();
"""


# ------------------------------------------------------------------- the page

def render(row: dict, record: dict, *, medicines: Optional[medicine_page.Medicines],
           pages: Optional[disease_page.Pages], medicine_links: Optional[Dict[str, str]] = None,
           fingerprint: str = "", paper_url: str = "", release: str = "", clue_count: int = 0,
           tab: str = "", box: str = "") -> str:
    """The whole page for one proteins.sqlite row. medicine_links None (MEDICINE_PAGES_ENABLED
    off): the medicines are named without links. Otherwise medicine id -> slug for indexable
    pages only (ticket LINK1), the same map disease pages use.
    Ticket R2-PROTEIN: clue_count is the number of rows /api/protein-clues answers (the New clues tile); tab is
    the ?tab= asked for, scripts off. Ticket HOME4: box is the ?box= asked for; "science" opens the For scientists
    box (science_slot). The canonical address never carries it."""
    entries = medicine_entries(row, medicines)
    named = diseases_named(pages, [d for d, _rank, _wide in row["diseases"]])
    main, wide = disease_rows(row, named)
    # Ticket SEO2. The counts are the rows this page lists: diseases (the main list and the wide
    # groups) and the medicines with a page. The release is the one "How we know" says.
    how_record = {**record, **(pages.record if pages is not None else {})}
    disease_count, medicine_count = len(main) + len(wide), len(entries)
    lede = lede_of(row, disease_count, medicine_count, how_record.get("release", "")) or ""
    figure = shape_figure(row)
    # Ticket R2-PROTEIN: the tiles are the tabs; the page opens on the first tab with content (PMFIX1, R06).
    numbers = {"medicines": medicine_count, "diseases": disease_count, "clues": max(0, int(clue_count or 0))}
    # Ticket SCI3a: the sheet replaces the closed box. ?box=science and ?tab=science open that tab.
    science = science_slot(row, None, box, pages)
    if box == SCIENCE_BOX and science:
        tab = SCIENCE_TAB
    open_tab = first_tab(numbers, tab, bool(science))
    # Ticket SCI1d: the shape facts the science box needs, worked out here; with its buttons, the gold view.
    length = shape_length(row, figure)
    gold = bool(science) and science_box.can_show(science_row(row), length)
    if gold:
        figure = shape_figure(row, gold=True)
    if science and figure:
        figure = crop_header_figure(figure, shape_ids().get(row["id"]) or "")
    s3d = ""
    if science and figure and '<div class="s3d"' in figure:
        at = figure.index('<div class="s3d"')
        s3d, figure = figure[at:], figure[:at]
    if science:
        science = science_slot(row, length, box, pages)
    if science:
        shape = f'<div class="prot-shape">{figure}</div>' if figure else ""
        hero = "prot-hero" if figure else "prot-hero no-shape"
        head = (f'{_crumbs(row["symbol"])}<div class="{hero}">{_top(row, lede, True)}'
                f'{shape}</div>')
        panels_after = _panel(SCIENCE_TAB, open_tab, science)
        below = ""
    else:
        # Byte for byte the page before SCI3a when there is no science tab.
        head = f'{_crumbs(row["symbol"])}{_top(row, lede)}'
        panels_after = ""
        below = about_section(row, figure, "")
    body = f"""<section id="results" class="results">
    <div id="found">
      {head}
      {f'<div class="sci3g-actions">{_actions()}{s3d}</div>' if science and s3d else _actions()}
      {tiles(numbers, open_tab, bool(science))}
      {medicines_section(row, entries, medicine_links, pages, open_tab)}
      {diseases_section(row, main, wide, pages, open_tab)}
      {clues_section(row, numbers["clues"], open_tab)}
      {panels_after}{below}
      {_how_we_know(how_record)}
    </div>
  </section>"""
    canonical = f"{SITE}/protein/{row['slug']}"
    head = disease_page._head(title_of(row), description_of(row, disease_count, medicine_count), canonical,
                              "index" if is_listed(row) else "noindex",
                              extra_css=medicine_page.MED_CSS + medicine_page.PMFIX1_CSS + PROTEIN_CSS
                              + (protein_shape.CSS + shape3d.CSS if figure else "") + disease_page.SHARE_CSS
                              + R2_PROTEIN_CSS + (R2_PROTEIN_SHAPE_CSS if figure and not science else "")
                              + (SCI3A_CSS + science_box.SHEET_CSS if science else "")
                              + r2_style.CSS,  # ticket R2-STYLE: last, so the shared style holds
                              share=True)
    footer = disease_page._footer(fingerprint, paper_url, release or record.get("release", ""))  # HP-1: the one footer
    shape_js = protein_shape.JS
    if science and figure:
        # SCI3g crops the header canvas. Watch the crop box on this page only, so a page
        # with the science switch off keeps protein_shape.JS byte for byte.
        shape_js = shape_js.replace("io.observe(live)", 'io.observe(fig.querySelector(".ps-crop")||live)', 1)
    tail = (page_script(row) + r2_style.script() + (f"<script>{shape_js}</script>\n<script>{shape3d.JS}</script>\n" if figure else "")
            + (f"<script>{science_box.SHEET_JS}</script>\n" if gold else "")  # SCI3a, after 3D1's script
            + disease_page.share_script() + disease_page._umami_only())
    page = disease_page._shell(head, body, footer, ' data-page="disease" data-kind="protein"', tail)
    return medicine_page.with_skip_link(page, ' data-page="disease" data-kind="protein"', open_tab)  # R29


def clues_answer(row: dict, proteins: Proteins, medicines: Optional[medicine_page.Medicines],
                 pages: Optional[disease_page.Pages], medicine_links: Optional[Dict[str, str]] = None) -> dict:
    """/api/protein-clues: one link row per disease, A to Z, with the medicines inside (A to Z) and
    each medicine's direction on this protein. No points. The catch ending is said once."""
    from moonlight import explain
    clue_rows = proteins.clue_rows(row["id"])
    named = diseases_named(pages, [d for d, _m in clue_rows])
    direction = dict(row["medicines"])
    names: Dict[str, Tuple[str, str]] = {}
    out = []
    for disease_id, medicine_ids in clue_rows:
        if disease_id not in named:
            continue
        inside = []
        for medicine_id in medicine_ids:
            if medicine_id not in names:
                found = medicines.by_id(medicine_id) if medicines is not None else None
                names[medicine_id] = (found["name"], found["slug"]) if found else ("", "")
            name, slug = names[medicine_id]
            if name:
                inside.append({"name": name,
                               "slug": slug if medicine_links and medicine_id in medicine_links else None,
                               "direction": direction.get(medicine_id) or "unknown"})
        if not inside:
            continue
        slug, disease_name = named[disease_id]
        out.append({"disease": disease_page.display_name(disease_id, disease_name), "slug": slug,
                    "medicines": sorted(inside, key=lambda m: m["name"].casefold())})
    out.sort(key=lambda r: (r["disease"].casefold(), r["slug"]))
    many = len(out) > 1 or any(len(r["medicines"]) > 1 for r in out)
    return {"rows": out, "ending": explain.ENDING_MANY if many else explain.ENDING}


def not_found_page(fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    """No protein page at this address (P8)."""
    return disease_page._small_page(f"{P8} | {BRAND}", esc(P8), "", fingerprint, paper_url, release)


def gone_page(symbol: str, name: str, release: str, fingerprint: str = "", paper_url: str = "") -> str:
    """Ticket OT2 (MAIN 9). A protein that had a page and has none in this release: its symbol, its
    name and one line (W_OT2_GONE, UNSIGNED). A small page: noindex, and in no sitemap or index."""
    line = W_OT2_GONE.format(release=release or "current")
    heading = esc(symbol) if symbol else esc(line)
    body = (f'<p class="muted under-name">{esc(name)}</p>' if symbol and name else "")
    body += f'<p class="muted under-name" data-slot="no-page">{esc(line)}</p>' if symbol else ""
    shown = symbol or line
    return disease_page._small_page(
        disease_page.shorten_title(f"{shown} | {BRAND}", shown), heading, body, fingerprint, paper_url, release)


def clash_page(choices: Sequence[Tuple[str, str, str]], fingerprint: str = "", paper_url: str = "",
               release: str = "") -> str:
    """The bare symbol two proteins share lists both, as the medicine clash page does."""
    items = "".join(f'<li><a href="/protein/{esc(slug)}">{esc(symbol)}</a> <span class="fine muted">'
                    f'{esc(name)}</span></li>' for slug, symbol, name in choices)
    return disease_page._small_page(f"{disease_page.DID_YOU_MEAN} | {BRAND}", disease_page.DID_YOU_MEAN,
                                    f'<ul class="dym">{items}</ul>', fingerprint, paper_url, release)
