"""Ticket MED3. /medicine/<slug>: the medicine page, drawn on the server.

The spec is MP1 (the medicine page, detailed design), with K1 to K7 all A.
The medicine page is the disease page turned around: the same header, tiles,
three tabs and cards, with diseases where the disease page has medicines.

Where everything comes from: medicines.sqlite. That file is
built in the image by scripts/build_medicines.py, which reads the built
disease pages (pages.sqlite) backwards. A disease is on this medicine's
Approved tab exactly when this medicine is on that disease's main Approved
list, and its card here is the card there: the same grey lines, the same red
words, the same Source record, the same record count. No medicine rule is
written in this file, and the medicine's own list in the database is never
read. The name printed for a listed disease is the display-names row when
there is one; otherwise it is the name this file stored. The address does
not change.

The whole feature sits behind one switch, MEDICINE_PAGES_ENABLED (api.py),
which is OFF unless it is set. Off, nothing in this file is reached.

What the server never writes here: a New clue. The New clues tab is empty in
the HTML and marked data-nosnippet; the browser fills it with link rows from
/api/medicine-clues. No points anywhere on the page.

Not built in this ticket, on purpose:
  - the molecule drawing (its own ticket, DR1): a small molecule's spot is an
    empty, unseen element;
  - M6, "Approved in: {regions}": the built pages keep one Source record per
    card, not which regulators wrote a record. Nothing is guessed from one link.
"""

import collections
import functools
import json
import os
import pathlib
import re
import sqlite3
import threading
import urllib.parse
from typing import Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

from moonlight import chem_block, disease_index, disease_page, drawings, medicine_names, r2_style, symptom_terms
from moonlight.disease_page import (BRAND, DISEASE_GLYPH, DOCTOR_LINE, HOW_GLYPH, SITE,
                                    TAB_NAMES, TAP_OPEN, TAP_CLOSE, W206, W207, esc, listed, num)

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_FILE = HERE / "medicines.sqlite"
TARGET_ORGANISMS_FILE = HERE / "target_organisms.json"  # ticket NP1, made by scripts/build_target_organisms.py
ORGANISM_WORDS_FILE = HERE / "organism_words.json"  # ticket NP1, UNSIGNED
HUMAN_TAX_ID = 9606
FILE_ENV = "MOONLIGHT_MEDICINES_FILE"

TABS = ("approved", "trials", "clues")
FIRST_TAB = "approved"
FULL, SHORT = "full", "short"
# MP1 section 4 (K2 A): how much of a long list shows first. Every row is in the HTML.
# Ticket R2-STYLE: every list shows r2_style.STEP rows, then "Show {k} more" opens the next STEP.
APPROVED_SHOWN = r2_style.STEP
TRIALS_SHOWN = r2_style.STEP
CLUES_SHOWN = r2_style.STEP
PROTEINS_SHOWN = r2_style.STEP
FORMS_SHOWN = 6
# The kinds of medicine that get "Protein medicine" where the drawing would be (MP1 section 3).
PROTEIN_KINDS = ("Antibody", "Protein", "Enzyme", "Antibody drug conjugate")

# ---------------------------------------------------------------- words
# UNSIGNED. Every word below with a W or M number is new (MP1 section 7) and waits for Kashish's
# signature. None is public: they are reached only with MEDICINE_PAGES_ENABLED on. A number never moves.
W40 = "Medicines"  # UNSIGNED
W47 = "Medicine"  # UNSIGNED
W52 = "diseases it is approved for"  # UNSIGNED
M1 = "disease it is approved for"  # UNSIGNED
W53 = "diseases it is in trials for"  # UNSIGNED
M2 = "disease it is in trials for"  # UNSIGNED
W54 = "proteins it acts on"  # UNSIGNED
M3 = "protein it acts on"  # UNSIGNED
W56 = ("Approved in at least one country, according to the database. Nothing here says how well it "
       "works.")  # UNSIGNED
M4 = "A to Z."  # UNSIGNED
M5 = "A to Z. Showing {k} of {n}."  # UNSIGNED
M6_NOT_DRAWN = "Approved in: {regions}"  # UNSIGNED, and not drawn: see the top of this file
M7 = "Being tested for these diseases."  # UNSIGNED
M8 = "Highest phase first, then most trials."  # UNSIGNED
NO_TRIALS = "No trials are listed for {name}."  # word L24 in MAIN's word log (FIXR, V14): words.json signed Shreshth 2026-12-17
M9 = "Highest phase first, then most trials. Showing {k} of {n}."  # UNSIGNED
W66 = "{n} trials"  # UNSIGNED
W113 = "{n} trial"  # UNSIGNED
W77 = ("Diseases whose own page lists {name} as a new clue. Connections worth reading about, never "
       "treatments.")  # UNSIGNED
W160 = "through {proteins}"  # UNSIGNED
W161 = "Read this clue on its page →"  # UNSIGNED
# Ticket R2-MEDICINE, word L4 in MAIN's word log (words.json signed Shreshth 2026-12-17): once above the New clues list when every
# clue goes through one protein; the rows then drop their own "through X" line.
CLUES_ONE_PROTEIN = "Each clue below goes through {symbol}."
M10 = "No disease page lists {name} as a new clue."  # UNSIGNED
W44 = "Proteins it acts on"  # UNSIGNED
W68 = "Medicines work by acting on proteins. Source: Open Targets."  # UNSIGNED
W69 = "{n} proteins that work as one"  # signed Shreshth 2026-12-15 (ticket GROUP1)
W70 = "Show the {n} proteins"  # UNSIGNED
W70_OPEN = "Show fewer"  # signed Shreshth 2026-12-15 (ticket GROUP1): an open group's button
W114 = "The database names no protein for this medicine."  # UNSIGNED
# Ticket NP1 (Shreshth chose option A): a medicine with no protein row whose mechanism names a protein of
# another living thing. The organism comes from ChEMBL_37 (target_organisms.json), its plain word from
# organism_words.json (an UNSIGNED draft); an organism with no word is shown by its scientific name.
W_NP1 = "It acts on {targets}. It is not a human protein, so no protein page is shown."  # UNSIGNED
W_NP1_PART = "{name} in {organisms}"  # UNSIGNED
M12 = "and {n} more"  # UNSIGNED (the end of a long Forms line)
NAME1_DATABASE_NAME = "Database name: {name}"  # UNSIGNED (ticket NAME1: under a renamed medicine's heading)
W162 = "Withdrawn: {where}, {year}, according to the database."  # UNSIGNED
# UNSIGNED, and not in MP1: W162 with the year left out, for a withdrawal the database gives no year for.
W162_NO_YEAR = "Withdrawn: {where}, according to the database."
W163 = "Sources"  # word L5 in MAIN's word log (R2-MEDICINE, was "Sources:"): words.json signed Shreshth 2026-12-17
W131 = "Moonlight has no page for this medicine."  # UNSIGNED
# UNSIGNED (ticket OT2, MAIN 9): a medicine that had a page and has none in this release keeps its address.
W_OT2_GONE = "The {release} data lists no approval for this medicine."  # UNSIGNED
W132 = "Moonlight shows medicines that are approved for at least one disease."  # UNSIGNED
W133 = "{name}: approvals, trials and proteins"  # UNSIGNED
# UNSIGNED. MP1 writes "and {n} more disease"; {s} is "s" when n is 2 or more.
W134 = ("{name} is approved for {disease} and {n} more disease{s}, and in trials for {t}, according to Open "
        "Targets. Not medical advice.")
M13 = "{name} is approved for {disease}, and in trials for {t}, according to Open Targets. Not medical advice."  # UNSIGNED
M14 = "Medicines, A to Z"  # UNSIGNED
M15 = "{n} medicines are approved for at least one disease in the database. Each has a page."  # UNSIGNED
M16 = "Or search every medicine by name"  # UNSIGNED
# UNSIGNED. MP1: "the /diseases lines with medicines for diseases". The same for the search page's own words.
IX_LANDING_DESCRIPTION = ("Medicines, A to Z, each with the diseases it is approved for, its trials and new clues, "
                          "from public research data.")  # CX1: cleared under the sprint rule, unsigned
IX_LETTER_H1 = "Medicines: {letter}"
IX_COUNT_MANY = "{n} medicines start with {letter}."
IX_COUNT_ONE = "1 medicine starts with {letter}."
IX_COUNT_DIGITS = "{n} medicines start with a number."
IX_COUNT_DIGITS_ONE = "1 medicine starts with a number."
IX_SEARCH_LABEL = "Search by medicine name"
IX_SEARCH_H1 = "Search the medicine list"
IX_SEARCH_FOUND = "Medicines matching “{q}”"
IX_SEARCH_NONE = "No medicine found"
IX_SEARCH_BACK = "Back to " + M14
IX_SEARCH_TITLE = "Search medicines"
# UNSIGNED (O1, Shreshth cleared). One grey line, only when the medicine has a boxed-warning source
# link (MAIN 8, 4 Dec): Moonlight never states a warning it cannot point to. Never the warning's text.
BOXED_WARNING_LINE = "The US label carries a boxed warning, its strongest safety warning."

# Signed or live already, used as they are.
PROTEIN_MEDICINE = "Protein medicine"  # signed, 4 Dec sheet, Part 2
WIDER_FIRST_LINE = "Not listed as approved for one exact disease."  # signed, 4 Dec sheet
WIDER_TITLE = disease_page.WIDER_TITLE
# Ticket MEDS2, ALL UNSIGNED except WIDER_FIRST_LINE (signed, 4 Dec). The first line under a full medicine page's
# name, in the disease page's lede class. {n} and {t} are the page's own numbers, the ones its tabs show, never New
# clues. A group's "trials" sentence is left out when {t} is 0. See first_line() and group_of().
MEDS2_A = "Listed as approved for {n} {diseases}"
MEDS2_A_TRIALS = ", and in trials for {t} {t_diseases}."
# B1 (Kashish, MAIN 11): no name (the heading shows it). Word L36 (COUNT1, MAIN 15, 17 Dec): the Approved tile now
# counts the no-regulator box, so the line no longer says those diseases are not counted.
MEDS2_B1 = "The database lists it as approved for {n} {diseases}, but gives no regulator record"
MEDS2_TRIALS = "In trials for {t} {t_diseases}."  # B1's and B2's second sentence, dropped when {t} is 0
MEDS2_C = "Not listed as approved for any disease. In trials for {t} {t_diseases}."
MEDS2_D = "Not listed as approved for any disease, and not in trials."
# Shreshth's rule (Kashish, MAIN 11): no "according to Open Targets" in an on-page first line. A description
# below keeps "Source: Open Targets" once.
MEDS2_B1_DESCRIPTION = ("{name}: the database lists it as approved, but gives no regulator record. "
                        "Source: Open Targets. Not medical advice.")  # word L37 (COUNT1, MAIN 15, 17 Dec)
# Ticket MEDS2 (Kashish, MAIN 11): a long one-word name wraps instead of running under the molecule drawing. On every
# medicine page (_head), not in MED_CSS: protein pages and the guide share MED_CSS and do not have this layout.
HEADING_CSS = "\n.med-title h1{overflow-wrap:anywhere}"
FIRST_LINE_CSS = "\n.med-title .under-name{margin:6px 0 0}"  # drawn on a full page only (a short page has no first line)
MEDS2_DESCRIPTION_MAX = 155  # characters; a description must be shorter than this
# Ticket EMP1. The disease page's own signed title for its no-regulator box (ticket 2.42, Kashish
# chose option A on 24 Nov), used as it is. That box has no first line of its own: each card in it
# carries its own grey line (NO_REGULATOR_LINE or Japan's), drawn by disease_card as on the disease page.
NO_REGULATOR_TITLE = disease_page.NO_REGULATOR_TITLE
SUPPORTING_TITLE = disease_page.SUPPORTING_TITLE  # ticket SAFE8: the same box, turned around
# Ticket LBL1 (9 Dec 2026): new words, UNSIGNED until Kashish signs them. The same sentence as engine.WITHDRAWAL_LINE.
WITHDRAWAL_LINE = ("The database records a withdrawal of this medicine in at least one country or region. "
                   "That does not mean it is withdrawn everywhere.")
TRIALS_LIVE_LINE = disease_page.TRIALS_WORDS.split(". ", 1)[1]  # "A separate research category, ..."
SHOW_ALL = "Show all {n}"  # R2-STYLE: no longer on this page's lists; the expanded access box (EA2) keeps it
SOURCE_RECORD = "Source record"
FORMS = "Forms: "
PRINT = disease_page.PRINT
DIRECTION_WORDS = {"up": "Turns it up", "down": "Turns it down", "mixed": "Mixed", "unknown": "Unknown"}

CAPSULE_GLYPH = ('<svg class="g" viewBox="0 0 16 16" aria-hidden="true"><rect x="1.6" y="5" width="12.8" height="6" '
                 'rx="3" fill="none" stroke="currentColor" stroke-width="2"></rect><path d="M8 5v6" '
                 'stroke="currentColor" stroke-width="2"></path></svg>')

# Only the new parts. Everything else is the live page's CSS and the disease page's (disease_page.NEW_CSS).
MED_CSS = """
/* ---- Ticket MED3: the medicine page (MP1). Only the new parts. ---- */
.med-head{display:flex;gap:16px;align-items:flex-start;justify-content:space-between}
.med-title{min-width:0;flex:1}
.med-title .forms{font-size:13px;margin:6px 0 0}
.med-title .first-year{font-size:13px}
.med-title .database-name{font-size:12px;margin:4px 0 0;color:var(--muted)}
.med-drawing{flex:none;width:140px}
.med-drawing:empty{display:none}
/* DS1 item 10: the badge is plain muted text: no border, fill or padding. */
.med-drawing.protein{width:auto;max-width:140px;margin-top:8px;font-size:13px;font-weight:400;color:var(--muted);text-align:right}
#found>.proof-note{margin:16px 0 0}
#found>.proof-note a{display:inline-flex;align-items:center;min-height:44px;margin-left:4px}
/* UI1: the boxed-warning box. Tighter and stronger: normal line height, a semibold sentence, a solid left bar in the
   warning colour (the red of .wrong-warning in index.html; coral at night), a slightly stronger border. The link is a
   normal line; its 44 px tap area is drawn around it and takes no room. */
:root{--bw-border:#7B8A94;--bw-link:#1F5C5D}
@media screen and (prefers-color-scheme:dark){html:not([data-mode="light"]){--bw-border:#5F7599;--bw-link:#79C7C2}}
@media screen{html[data-mode="dark"]{--bw-border:#5F7599;--bw-link:#79C7C2}}
#found>#boxed-warning.proof-note{line-height:normal;padding:6px 10px;border:2px solid var(--bw-border);border-left:5px solid var(--warn)}
#found>#boxed-warning .bw-sentence{display:block;font-weight:600;color:var(--navy);font-size:14px}
#found>#boxed-warning.proof-note a{display:inline-block;position:relative;min-height:0;margin:0;color:var(--bw-link);font-weight:650}
#found>#boxed-warning.proof-note a::after{content:"";position:absolute;left:-8px;right:-8px;top:-15px;bottom:-15px}
.card h3[data-slot="disease-name"]{display:flex;align-items:baseline;gap:8px}
.card h3[data-slot="disease-name"] .g{flex:none;align-self:center}
.card h3[data-slot="disease-name"] a{color:inherit;text-decoration:underline;text-decoration-color:var(--line);text-underline-offset:4px}
.card h3[data-slot="disease-name"] a:hover{text-decoration-color:currentColor}
.trows{list-style:none;margin:0;padding:0;background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);overflow:hidden}
.trow{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:2px 14px;padding:4px 16px;border-top:1px solid var(--line);min-height:52px}
/* UI1: one layout for every trial row, short name or long: the name, then "Phase 3 · 30 trials" under it, on the left
   (indented past the 14 px glyph and 8 px gap, to the name's first letter). The New clues rows (.crow) keep theirs. */
.trow:not(.crow){flex-direction:column;flex-wrap:nowrap;align-items:flex-start;justify-content:center;gap:0;padding:0 16px}
.trow:not(.crow) a{max-width:100%;box-sizing:border-box;align-items:flex-start;padding:11px 0}
.trow:not(.crow) a .g{margin-top:3px}
.trow:not(.crow) .tmeta{margin:-7px 0 8px 22px}
.trow:first-child{border-top:0}
.trow a{display:inline-flex;align-items:center;gap:8px;min-height:44px;font-weight:650;color:var(--teal-text);text-decoration:none;overflow-wrap:anywhere}
.trow a:hover{text-decoration:underline;text-underline-offset:3px}
.trow .g{flex:none}
.tmeta{font-size:12.5px;color:var(--muted);display:inline-flex;align-items:center;gap:6px;flex-wrap:wrap}
.crow .cname{font-weight:650;display:inline-flex;align-items:center;gap:8px;flex-basis:100%;padding-top:8px}
.crow a{font-weight:650;font-size:13.5px}
details.show-rest{margin:12px 0 0}
details.show-rest>summary{list-style:none;display:flex;align-items:center;justify-content:center;min-height:44px;padding:9px 12px;border:1px solid #287D7C;border-radius:9px;background:var(--paper);color:var(--teal-text);font-size:14px;font-weight:700;cursor:pointer}
details.show-rest>summary::-webkit-details-marker{display:none}
details.show-rest[open]>summary{display:none}
details.show-rest[open]{margin-top:17px}
details.show-rest[open]>.trows,details.show-rest[open]>.plist{margin-top:-5px}
.wider-first{font-size:13px;line-height:1.5;color:var(--muted);margin:0 0 12px}
/* ---- Ticket GROUP1: the Proteins it acts on box (proteins-mock-2 and proteins-mock-desktop). A row spans the box at
   every width (no two-column .prow grid here); an open group is one column at every width (Kashish, 15 Dec 2026: the
   page's column is 760 px, too narrow for two); no glyph; the direction is plain words. ---- */
#proteins .prow{display:block;padding:14px 20px}
#proteins .prow[data-kind="one"]{display:flex;align-items:flex-start;justify-content:space-between;gap:4px 16px}
#proteins .prow[data-kind="one"] .pname{display:block;flex:1 1 auto;min-width:0}
#proteins .pname b{display:block;font-size:17px;line-height:1.3}
#proteins .pname .full{display:block;font-size:14px;line-height:1.4;margin-top:2px;overflow-wrap:anywhere}
#proteins .prow[data-kind="one"]>.pdir{flex:none;margin:2px 0 0}
#proteins .pdir{margin:0}
#proteins .direction{border:0;background:none;padding:0;border-radius:0;color:var(--muted);font-size:14px;font-weight:500;gap:4px}
#proteins .pgroup li>b a,#proteins .pname b a{color:var(--teal-text);text-decoration:none}
#proteins .pgroup li>b a:hover,#proteins .pname b a:hover{text-decoration:underline;text-underline-offset:3px}
#proteins .ghead{margin:0;font-size:17px;font-weight:750;line-height:1.3;color:var(--navy);text-wrap:pretty}
#proteins .prow[data-kind="group"]>.pdir{margin:3px 0 0}
details.machine{margin:2px 0 0}
details.machine>summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;min-height:44px;color:var(--teal-text);font-size:15px;font-weight:650}
details.machine>summary::-webkit-details-marker{display:none}
details.machine[open] .shut,details.machine:not([open]) .opened{display:none}
.pgroup{list-style:none;margin:4px 0 0;padding:0}
.pgroup li{display:flex;align-items:baseline;gap:4px 16px;padding:10px 0;border-top:1px solid var(--line);break-inside:avoid}
.pgroup li>b{flex:0 0 5.6em;font-size:15px;font-weight:750;overflow-wrap:anywhere}
.pgroup li>b a{display:inline-flex;align-items:center;min-height:44px;margin:-12px 0}
.pgroup .pfull{flex:1 1 0;min-width:0;font-size:15px;line-height:1.4;overflow-wrap:anywhere}
.pgroup .pfull .pdir{display:block;margin:3px 0 0}
.pgroup .pfull .direction{font-size:13px}
.short-sources{margin:6px 0 0;padding-left:18px;font-size:13px;line-height:1.5}
.short-sources a{display:inline-flex;align-items:center;min-height:44px;overflow-wrap:anywhere}
.short-label{font-size:13px;font-weight:700;margin:16px 0 0}
/* ---- Ticket DS1 (DA14's top 10). The warning colour is web/index.html's --warn (item 9). ---- */
/* Item 3: Approved cards are tighter. */
#panel-approved .card{padding:12px 16px}
#panel-approved .card h3[data-slot="disease-name"]{font-size:17px}
#panel-approved .card .card-foot{margin-top:6px}
/* Item 8: 44 px tap areas around the card title link and the year link; the text keeps its size. */
.card h3[data-slot="disease-name"] a{position:relative}
/* DS1b: the area is made from top and bottom edges, not a height and a transform, so that Firefox, Chrome and Safari
   all give at least 44 px (Firefox gave 43 with the transform). 46 px, centred on the link, or the link's own height. */
#first-year a::after{content:"";position:absolute;left:0;right:0;top:calc(50% - max(50%,23px));bottom:calc(50% - max(50%,23px))}
/* DA14b: the card's name link grows its area upward only: the Source record link sits 6 px below it. */
.card h3[data-slot="disease-name"] a::after{content:"";position:absolute;left:calc(50% - max(50%,23px));right:calc(50% - max(50%,23px));top:min(0px,calc(100% - 46px));bottom:0}
#first-year a::after{left:calc(50% - max(50%,23px));right:calc(50% - max(50%,23px))}  /* DA14b: 46 px wide too */
/* DA14b: the "Phase . trials" line sits 7 px up into the link's padding; taps on it go to the link below. */
.trow:not(.crow) .tmeta{pointer-events:none}
#first-year a{position:relative;display:inline-block}
/* Item 6: the credit line on one line from 768 px, under the drawing's right edge. */
.med-drawing .mol{width:auto}
/* Items 1 and 5: 140 px from 541 to 767 px; 200 px from 768 px; on a phone 112 or 140 px (DR1's bonds, MAIN 8 Q1),
   beside the title. The tap area and magnifier follow the drawing's own width. */
@media(min-width:768px){
  .med-drawing{width:auto;max-width:50%}
  .med-drawing .mol-pic{width:200px;margin-left:auto}
  .med-drawing .mol-pic svg.mol-svg{width:200px}
  .med-drawing .mol-credit{white-space:nowrap;text-align:right}
}
@media(max-width:540px){
  .med-head{gap:12px}
  .med-drawing,.med-drawing .mol,.med-drawing .mol-pic svg.mol-svg{width:140px}
  .med-drawing:has(.mol[data-phone="112"]),.med-drawing .mol[data-phone="112"],.med-drawing .mol[data-phone="112"] .mol-pic svg.mol-svg{width:112px}
  .med-drawing.protein{width:auto;max-width:112px}
  .med-title h1{overflow-wrap:anywhere}
}
@media print{details.show-rest>summary,.page-actions{display:none!important}}
/* Ticket PRT2: on paper the wordmark and the safety line are black (#000). Print only; screen, day and night, are as they were. */
@media print{.site-header a.wordmark,.safety-inner,.safety-inner *{color:#000!important}}
/* Ticket PRT2b: on paper the header bar and the safety band have a white background (#fff), no dark fill. The safety icon stays, in black (it follows the text colour). Print only. */
@media print{.site-header,.safety-band,.safety{background:#fff!important}}
/* Ticket PRT3b. On paper every folded list prints in full (what a "Show more" holds, and each medicine's folded
   diseases), with no "Show more" link and no "Showing k of n." words, and a section's heading and its words stay with
   the first row under them. Print only; the screen, day and night, is as it was. */
@media print{details:not([open])::details-content{content-visibility:visible!important;display:block!important;height:auto!important}
details.show-rest>summary,.mrow details.mfor-rest>summary{display:none!important}
.order-note .showing{display:none}
.tab-words,.doctor-line,.order-note,.section-desc,.wider-first{break-after:avoid;page-break-after:avoid}}
""" + drawings.CSS

# Ticket DA2. Medicine-page layout only: 44 px tap boxes without bigger text, and a one-line last crumb at 1440.
DA2_CSS = """
/* Ticket DA2 / DA1-06: 44 px tap area by padding cancelled with a negative margin, so the line does not grow. */
.card h3[data-slot="disease-name"] a{display:inline-flex;align-items:center;min-height:44px;min-width:44px;margin:-12px 0;box-sizing:border-box}
#first-year a{min-width:44px;padding-left:8px;padding-right:8px;margin-left:-8px;margin-right:-8px;box-sizing:content-box;display:inline-flex;align-items:center;justify-content:center}
/* Ticket DA2 / DA1-05: at 760 px and up, a long last crumb stays on one line with an ellipsis. */
@media(min-width:760px){
  body[data-kind="medicine"] .crumbs{flex-wrap:nowrap;min-width:0}
  body[data-kind="medicine"] .crumbs li:last-child{flex:1 1 0;min-width:0;overflow:hidden}
  body[data-kind="medicine"] .crumbs li:last-child [aria-current="page"]{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
}
"""
MED_CSS += DA2_CSS

# Ticket PMFIX1 (MAIN 14, AUDIT-PM1). Medicine and protein pages only, after MED_CSS; not in MED_CSS, which the
# guide shares and which must stay byte for byte as it was there.
PMFIX1_CSS = """
/* Ticket PMFIX1 (R11): the warning's Source record link is itself 44 px tall; negative margins keep the line. */
#found>#boxed-warning.proof-note a{display:inline-flex;align-items:center;min-height:44px;margin:-14.5px 0 -14.5px -8px;padding:0 8px;box-sizing:border-box;position:static}
#found>#boxed-warning.proof-note a::after{content:none}
/* Ticket PMFIX1 (R26): rows a "Show all" or "Show more" opens join the list above them: one box, no seam.
   The list above loses its bottom corners; the rows below lose their top border and corners. */
.trows:has(~details.show-rest[open]>.trows),.mrows:has(~details.show-rest[open]>.mrows),.plist:has(~details.show-rest[open]>.plist){border-bottom-left-radius:0;border-bottom-right-radius:0}
details.show-rest[open]:has(>.trows,>.mrows,>.plist){margin-top:0}
details.show-rest[open]>.trows,details.show-rest[open]>.mrows,details.show-rest[open]>.plist{margin-top:0;border-top:0;border-top-left-radius:0;border-top-right-radius:0}
/* Ticket PMFIX1 (R01): a long card title wraps inside its card. */
.card h3[data-slot="disease-name"],.card h3[data-slot="disease-name"] span{overflow-wrap:anywhere;min-width:0}
.card h3[data-slot="disease-name"] a{overflow-wrap:anywhere}  /* its 44 px minimum width (DA2) stays */
.card .card-top,.card .card-title,.card .card-title>div{min-width:0;max-width:100%}
/* Ticket PMFIX1 (R06): a tile whose number is 0 stays, muted. */
.tile.zero{background:transparent;border-style:dashed}
.tile.zero .num{color:var(--muted)}
/* Ticket PMFIX1 (R29): the index pages' skip link (disease_index.IX_CSS's own rule). */
.ix-skip{position:absolute;left:8px;top:-60px;z-index:20;display:inline-flex;align-items:center;min-height:44px;padding:0 14px;background:var(--paper);color:var(--teal-text);border:2px solid var(--teal);border-radius:9px;font-weight:650}
.ix-skip:focus{top:8px}
@media print{.ix-skip{display:none!important}}
"""

# Ticket R2-MEDICINE (the REFRESH2 canvas, medicine boards). Medicine pages only, loaded just before r2_style.CSS. Only the
# variables the live page has, day and night. It never names the header, the safety band or the red boxed warning.
_SCOPE_CSS = 'body[data-kind="medicine"] #found'
R2_MEDICINE_CSS = f"""
/* ---- Ticket R2-MEDICINE: the medicine page to the REFRESH2 boards. ---- */
/* The name with the drawing beside it; the summary under them, full width, ending with the drawing's credit. */
{_SCOPE_CSS} .med-head{{align-items:flex-start;gap:12px}}
{_SCOPE_CSS} .med-sum .under-name{{margin:6px 0 0}}
{_SCOPE_CSS} .med-sum .database-name{{font-size:12px;margin:4px 0 0;color:var(--muted)}}
{_SCOPE_CSS} .med-sum .forms{{font-size:13px;margin:6px 0 0}}
{_SCOPE_CSS} .med-sum .first-year{{font-size:13px}}
{_SCOPE_CSS} .drawing-credit{{margin:5px 0 0;font-size:12px;line-height:1.4;color:var(--muted)}}
/* The drawing: 88 px, in its own box, the zoom mark on its bottom-right corner. The tap is the whole 88 px box
   (the zoom button covers it), so the mark can stay small and leave the molecule in sight. */
{_SCOPE_CSS} .med-drawing:not(.protein){{flex:none;width:88px;max-width:none}}
{_SCOPE_CSS} .med-drawing .mol{{width:88px;margin:0}}
{_SCOPE_CSS} .med-drawing .mol-pic{{position:relative;box-sizing:border-box;width:88px;height:88px;margin:0;padding:0;display:grid;place-items:center;border:1px solid var(--line);border-radius:14px;background:var(--paper)}}
{_SCOPE_CSS} .med-drawing .mol-pic svg.mol-svg{{width:78%;height:78%;max-width:none}}
{_SCOPE_CSS} .med-drawing .mol-open{{inset:0;min-height:44px;padding:0;align-items:flex-end;justify-content:flex-end;border-radius:14px}}
{_SCOPE_CSS} .med-drawing .mol-open svg{{box-sizing:border-box;width:28px;height:28px;padding:5px;border-radius:10px 0 13px 0;background:var(--mist);color:var(--teal-text)}}
/* The tiles are the tabs: three tiles, the open one marked by its teal edge. A 0 stays, dashed and muted. */
{_SCOPE_CSS} nav#tabs{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:14px 0 0;padding:0;background:none;border:0;border-radius:0;box-shadow:none}}
{_SCOPE_CSS} nav#tabs a.tab.tile{{display:flex;flex-direction:column;align-items:flex-start;justify-content:flex-start;gap:2px;box-sizing:border-box;min-width:0;min-height:68px;margin:0;padding:9px 10px 8px;border:1px solid var(--line);border-radius:12px;background:transparent;color:var(--navy);text-align:left;white-space:normal;letter-spacing:0;font-weight:400;text-decoration:none}}
{_SCOPE_CSS} nav#tabs a.tab.tile::before{{content:none}}
{_SCOPE_CSS} nav#tabs a.tab.tile .tab-count{{font-family:"Space Grotesk",system-ui,sans-serif;font-size:24px;line-height:1.05;font-weight:700;letter-spacing:-.03em;font-variant-numeric:tabular-nums;color:var(--navy)}}
{_SCOPE_CSS} nav#tabs a.tab.tile .tab-name{{display:block;font-size:12.5px;line-height:1.25;font-weight:400;color:var(--muted);white-space:normal;overflow-wrap:anywhere}}
{_SCOPE_CSS} nav#tabs a.tab.tile.on{{background:var(--paper);border-color:var(--teal);box-shadow:inset 0 -3px 0 var(--teal);color:var(--navy)}}
{_SCOPE_CSS} nav#tabs a.tab.tile.on .tab-name{{color:var(--navy);font-weight:600}}
{_SCOPE_CSS} nav#tabs a.tab.tile.zero{{border-style:dashed}}
{_SCOPE_CSS} nav#tabs a.tab.tile.zero .tab-count{{color:var(--muted)}}
@media(hover:hover){{{_SCOPE_CSS} nav#tabs a.tab.tile:not(.on):hover{{background:var(--mist);border-color:var(--teal)}}}}
@media(min-width:768px){{{_SCOPE_CSS} nav#tabs a.tab.tile .tab-count{{font-size:30px}}{_SCOPE_CSS} nav#tabs a.tab.tile .tab-name{{font-size:14px}}}}
{_SCOPE_CSS} .panel{{margin-top:12px}}
/* Approved (second round): flat rows in one box, as the boards draw them. The disease name on the left, Source
   record on the right, any note under the name in muted words. In the folds the rows are flat with no box. */
{_SCOPE_CSS} #panel-approved .cards{{display:block;margin:12px 0 0;padding:0 14px;background:var(--paper);border:1px solid var(--line);border-radius:14px;box-shadow:none}}
{_SCOPE_CSS} #panel-approved .cards:empty{{display:none}}
{_SCOPE_CSS} #panel-approved details.wider-box .cards{{margin:0;padding:0;background:none;border:0;border-radius:0}}
{_SCOPE_CSS} #panel-approved .cards>.card{{display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:10px;align-items:center;margin:0;padding:6px 0 10px;background:none;border:0;border-bottom:1px solid var(--line);border-radius:0;box-shadow:none}}
{_SCOPE_CSS} #panel-approved .cards>.card:last-child{{border-bottom:0}}
{_SCOPE_CSS} #panel-approved .card>*{{grid-column:1/-1;min-width:0}}
{_SCOPE_CSS} #panel-approved .card>.card-top{{grid-column:1;grid-row:1}}
{_SCOPE_CSS} #panel-approved .card>.card-foot{{grid-column:2;grid-row:1;margin:0;justify-content:flex-end;font-size:13px}}
{_SCOPE_CSS} #panel-approved .card>.card-foot a{{white-space:nowrap}}
{_SCOPE_CSS} #panel-approved .card h3[data-slot="disease-name"]{{margin:0;font-size:15.5px;font-weight:500}}
{_SCOPE_CSS} #panel-approved .card .proof-note{{margin:2px 0 0;padding:0;font-size:13px;line-height:1.45;color:var(--muted);background:none;border:0;border-radius:0}}
{_SCOPE_CSS} #panel-approved .card .wrong-warning{{margin:6px 0 4px}}
{_SCOPE_CSS} #panel-approved details.r2-more>.cards.r2-more-rows{{margin-top:0;border-top:0}}
{_SCOPE_CSS} #panel-approved details.r2-more>.cards.r2-more-rows>.card:first-child{{border-top:1px solid var(--line)}}
/* New clues through one protein: said once above the list, with its direction. */
{_SCOPE_CSS} #panel-clues .state-box h3{{overflow-wrap:anywhere}}
{_SCOPE_CSS} .clue-one{{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 10px;font-size:13.5px;line-height:1.45;color:var(--navy)}}
/* Chemical codes: a closed fold under Proteins it acts on; the codes inside are plain, no box of their own. */
{_SCOPE_CSS} #chem-fold .chem{{margin:0;padding:0 0 4px;border:0;border-radius:0;background:none}}
{_SCOPE_CSS} #chem-fold .chem dl{{margin:0}}
/* A withdrawn-only page: its sources as a list of rows, under their heading. */
{_SCOPE_CSS} #sources ul{{list-style:none;margin:0;padding:0 14px;background:var(--paper);border:1px solid var(--line);border-radius:var(--radius)}}
{_SCOPE_CSS} #sources li{{border-top:1px solid var(--line)}}
{_SCOPE_CSS} #sources li:first-child{{border-top:0}}
{_SCOPE_CSS} #sources li a{{display:flex;align-items:center;min-height:48px;font-size:15.5px;font-weight:500;color:var(--teal-text);overflow-wrap:anywhere}}
@media print{{{_SCOPE_CSS} #chem-fold>summary [data-part="tap"]{{display:none}}}}
"""

# Ticket FIXR (AUDIT-V2). Medicine pages only, after R2_MEDICINE_CSS and before r2_style.CSS; never in MED_CSS, which
# the guide and the protein page share.
FIXR_MEDICINE_CSS = f"""
/* V21: a protein link inside an open group is a 44 px tap across too (a plain row's link already is, PP-3). */
{_SCOPE_CSS} #proteins .pgroup li>b a{{min-width:44px;box-sizing:border-box}}
/* V14: L24 names the medicine, and a long name with no space breaks inside the line, never off the page. */
{_SCOPE_CSS} #panel-trials .tab-words{{overflow-wrap:anywhere}}
/* V11: on paper every tab prints, as on a protein page: the tiles hide, each panel prints under its tab's name
   (its own heading, kept for screen readers on the screen). New clues prints its rows once they were loaded, and
   otherwise its heading only. */
@media print{{{_SCOPE_CSS} .panel[hidden]{{display:block!important}}
{_SCOPE_CSS} .panel>h2.sr-only{{position:static;width:auto;height:auto;overflow:visible;clip:auto;white-space:normal;
margin:18px 0 8px;font-size:18px;line-height:1.3;color:#000;break-after:avoid;page-break-after:avoid}}
{_SCOPE_CSS} nav#tabs{{display:none!important}}}}
"""

# ------------------------------------------------------------------ the file

_JSON_COLUMNS = ("forms", "proteins", "withdrawal", "diseases", "extra", "clues")


def _parsed(row: sqlite3.Row) -> dict:
    found = dict(row)
    for key in _JSON_COLUMNS:
        found[key] = json.loads(found[key])
    # Ticket PF3: a symptom term (HP_) whose page is not listed, and not kept by hand, is not a New clue row here.
    found["clues"] = [c for c in found["clues"] if symptom_terms.shown(c.get("disease_id"), c.get("disease_level"))]
    return found


class Medicines:
    """medicines.sqlite, opened read-only, once."""

    def __init__(self, con: sqlite3.Connection, path: pathlib.Path):
        self._con = con
        self._lock = threading.Lock()
        self._links: Optional[Dict[str, str]] = None
        self._indexable: Optional[Dict[str, str]] = None
        self.path = path
        self.record = dict(self._all("select key, value from build"))
        try:  # ticket OT2: a file built before OT2 has no gone table, and nothing is gone
            self._all("select slug from gone limit 1")
            self._has_gone = True
        except sqlite3.Error:
            self._has_gone = False

    @classmethod
    def open(cls, path: Optional[pathlib.Path] = None) -> Optional["Medicines"]:
        """None when the file is missing, unreadable, or built before MED3: then no medicine page exists."""
        path = pathlib.Path(path or os.environ.get(FILE_ENV) or DEFAULT_FILE)
        if not path.is_file():
            return None
        try:
            con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False)
            con.row_factory = sqlite3.Row
            con.execute("select id, page, page_listed, extra, clues from medicine limit 1").fetchall()
            con.execute("select id from form limit 1").fetchall()
            con.execute("select slug from alias limit 1").fetchall()
            con.execute("select disease_id from clue limit 1").fetchall()
            return cls(con, path)
        except sqlite3.Error:
            return None

    def _all(self, sql: str, args: Sequence = ()) -> List[sqlite3.Row]:
        with self._lock:
            return self._con.execute(sql, args).fetchall()

    def by_slug(self, slug: str) -> Optional[dict]:
        """The row of the medicine whose page is at this slug. None for a medicine with no page."""
        rows = self._all("select * from medicine where slug = ? and page != ''", (slug,))
        return _parsed(rows[0]) if rows else None

    def by_id(self, medicine_id: str) -> Optional[dict]:
        rows = self._all("select * from medicine where id = ? and page != ''", (medicine_id,))
        return _parsed(rows[0]) if rows else None

    def form_ids(self, medicine_id: str) -> List[str]:
        """This medicine and every form filed under it. The page id comes first."""
        found = [medicine_id]
        for row in self._all("select id from form where medicine_id = ?", (medicine_id,)):
            if row["id"] not in found:
                found.append(row["id"])
        return found

    def listed_page_for_form(self, form_id: str) -> Optional[Tuple[str, str]]:
        """(slug, name) when this id is a form of a listed medicine page, else None."""
        rows = self._all(
            "select m.slug, m.name, m.page, m.forms, m.diseases, m.extra, m.proteins "
            "from form f join medicine m on m.id = f.medicine_id where f.id = ?", (form_id,))
        if not rows:
            return None
        row = {"slug": rows[0]["slug"], "name": rows[0]["name"], "page": rows[0]["page"],
               "forms": json.loads(rows[0]["forms"]), "diseases": json.loads(rows[0]["diseases"]),
               "extra": json.loads(rows[0]["extra"]), "proteins": json.loads(rows[0]["proteins"])}
        if not is_listed(row):
            return None
        return row["slug"], row["name"]

    def moved(self, text: str) -> Optional[str]:
        """Where an address that is not a page goes for good: a ChEMBL id (the medicine's own or a
        form's, any capitals) or the slug of a form's name -> the medicine's slug. None for anything else."""
        rows = self._all("select m.slug from form f join medicine m on m.id = f.medicine_id "
                         "where f.id = ? and m.page != ''", (text.upper(),))
        if not rows:
            rows = self._all("select m.slug from alias a join medicine m on m.id = a.medicine_id "
                             "where a.slug = ? and m.page != ''", (text,))
        return rows[0]["slug"] if rows else None

    def gone(self, text: str) -> Optional[dict]:
        """Ticket OT2. A pinned address (or its medicine's ChEMBL id, any capitals) whose medicine has no
        page in this release: {"slug", "medicine_id", "name", "to_slug"}. None for anything else."""
        if not self._has_gone:
            return None
        rows = self._all("select slug, medicine_id, name, to_slug from gone where slug = ?", (text,))
        if not rows and CHEMBL_ID.fullmatch(text):
            rows = self._all("select slug, medicine_id, name, to_slug from gone where medicine_id = ? "
                             "order by slug limit 1", (text.upper(),))
        return dict(rows[0]) if rows else None

    def clash(self, bare: str) -> List[Tuple[str, str]]:
        """(slug, name) of each page whose slug is this bare slug plus its own id as a tail
        ("insulin-chembl1"), when two or more share it. Otherwise []."""
        pattern = bare.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "-chembl%"
        found = [(r["slug"], r["name"]) for r in self._all(
            "select id, slug, name from medicine where page != '' and slug like ? escape '\\'", (pattern,))
            if r["slug"] == f"{bare}-{r['id'].lower()}"]
        return sorted(found) if len(found) >= 2 else []

    def links(self) -> Dict[str, str]:
        """medicine id -> slug, for every medicine with a page. Ticket LINK1's pin undo puts this
        set back into a .json route. A page links with indexable_links, which leaves out noindex."""
        if self._links is None:
            self._links = {r["id"]: r["slug"] for r in self._all("select id, slug from medicine where page != ''")}
        return self._links

    def indexable_links(self) -> Dict[str, str]:
        """medicine id -> slug, for every medicine whose page a search engine may list.
        Ticket LINK1: a disease page does not link a page the site serves with noindex."""
        if self._indexable is None:
            found = {}
            for r in self._all("select id, slug, page, diseases, extra from medicine where page != ''"):
                row = {"page": r["page"], "diseases": json.loads(r["diseases"]),
                       "extra": json.loads(r["extra"]), "proteins": []}
                if is_listed(row):
                    found[r["id"]] = r["slug"]
            self._indexable = found
        return self._indexable

    def names_on(self, disease_id: str, cards: Sequence[dict]) -> Dict[str, str]:
        """The name a disease page shows -> that medicine's slug, for each medicine on the page (its
        cards, and its New clues) whose page is indexable. A name two medicines share there is left out."""
        links = self.indexable_links()
        pairs = [(str(c.get("medicine") or c.get("name") or ""), links[c["id"]]) for c in cards if c.get("id") in links]
        pairs += [(r["name"], r["slug"]) for r in self._all(
            "select m.id, m.name, m.slug from clue c join medicine m on m.id = c.medicine_id "
            "where c.disease_id = ? and m.page != ''", (disease_id,)) if r["id"] in links]
        found: Dict[str, set] = {}
        for name, slug in pairs:
            found.setdefault(name, set()).add(slug)
        return {name: next(iter(slugs)) for name, slugs in sorted(found.items()) if name and len(slugs) == 1}

    def listed(self) -> List[dict]:
        """The listed pages: slug, name and the other forms' names. The one list the sitemap and
        /medicines are both made from (listed_rows). Ticket SEO1: a page the site serves with
        noindex (is_listed is false) is left out, even when page_listed still says 1."""
        out = []
        for r in self._all("select slug, name, forms, page, diseases, extra, proteins from medicine "
                           "where page = 'full' order by slug"):
            row = {"slug": r["slug"], "name": r["name"], "page": r["page"],
                   "forms": json.loads(r["forms"]), "diseases": json.loads(r["diseases"]),
                   "extra": json.loads(r["extra"]), "proteins": json.loads(r["proteins"])}
            if not is_listed(row):
                continue
            also = [f for f in row["forms"] if f.casefold() != r["name"].casefold()]
            out.append({"slug": row["slug"], "name": row["name"], "also_called": also})
        return out


def listed_rows(medicines: Medicines) -> List[dict]:
    """MED3 item 7: ONE function. /medicines and the sitemap's medicine part are both made from
    what this returns, so they can never differ."""
    return medicines.listed()


# The /medicines pages are the /diseases pages with these words (disease_index.Kind).
INDEX_KIND = disease_index.Kind(
    base="/medicines", item="/medicine/", glyph=CAPSULE_GLYPH, crumb=W40, h1=M14, definition="",
    scope=M15, scope_more="", search_link=M16, search_link_href="/medicines/search",
    letter_h1=IX_LETTER_H1, count_many=IX_COUNT_MANY, count_one=IX_COUNT_ONE, count_digits=IX_COUNT_DIGITS,
    count_digits_one=IX_COUNT_DIGITS_ONE, landing_title=M14, landing_description=IX_LANDING_DESCRIPTION,
    letter_title=IX_LETTER_H1, letter_title_digits=IX_LETTER_H1.format(letter="0–9"), letter_description=None,
    search_label=IX_SEARCH_LABEL, search_h1=IX_SEARCH_H1, search_found=IX_SEARCH_FOUND,
    search_none=IX_SEARCH_NONE, search_back=IX_SEARCH_BACK, search_title=IX_SEARCH_TITLE,
    other_href="/diseases", other_words=disease_index.BROWSE_DISEASES)  # HP-2


def index_of(medicines: Medicines) -> Optional[disease_index.Index]:
    """The /medicines index, built by the /diseases code. None when no page is listed or a name
    starts with neither a letter nor a number."""
    rows = listed_rows(medicines)
    if not rows:
        return None
    try:
        return disease_index.Index(rows, medicines.record.get("release", ""))
    except disease_index.IndexBuildError:
        return None


def sitemap_text(medicines: Medicines) -> str:
    """sitemap-medicines.xml: /medicines, its letter pages, then every listed page, from listed_rows."""
    index = index_of(medicines)
    paths = []
    if index is not None:
        paths = ["/medicines"] + [disease_index.letter_path(key, INDEX_KIND) for key in index.keys]
        paths += [f"/medicine/{row['slug']}" for row in sorted(listed_rows(medicines), key=lambda r: r["slug"])]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    lines += [f"<url><loc>{xml_escape(SITE + path)}</loc></url>" for path in paths]
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------- what a tab holds

def split_approved(diseases: dict, wide_groups: Sequence[str]) -> Tuple[List[dict], List[dict]]:
    """(main list, wider-group box) of the Approved tab, each A to Z as the build stored them.
    The diseases whose own main Approved list shows this medicine; a wide group (K1 A) goes in the
    box, outside the main list's count (the tile counts it, ticket COUNT1). A disease with no address cannot be
    linked, so it is not drawn."""
    wide = set(wide_groups or ())
    entries = [e for e in diseases.get("approved") or [] if e.get("disease_slug")]
    return ([e for e in entries if e["disease_id"] not in wide],
            [e for e in entries if e["disease_id"] in wide])


def no_regulator_rows(diseases: dict) -> List[dict]:
    """Ticket EMP1. The diseases whose own page shows this medicine in its folded "no regulator
    record" box, A to Z as the build stored them. Outside the main list's count; the Approved tile counts it
    (ticket COUNT1).
    A disease with no address cannot be linked, so it is not drawn."""
    return [e for e in diseases.get("no_regulator") or [] if e.get("disease_slug")]


def supporting_rows(diseases: dict) -> List[dict]:
    """Ticket SAFE8. The diseases whose own page shows this medicine in the folded box "Not a treatment for this
    disease.", A to Z as the build stored them, wide groups too. Counted nowhere under Approved, the tile included.
    A disease with no address cannot be linked, so it is not drawn."""
    return [e for e in diseases.get("supporting") or [] if e.get("disease_slug")]


def shows_something(row: dict) -> bool:
    """Ticket EMP1. False for a full page that would have nothing at all to show: no disease on
    its Approved tab, in either of its folded boxes or on its In trials tab, and no New clue row.
    Such a medicine gets no page (scripts/build_medicines.py), so no disease page links to it."""
    if row.get("page") != FULL:
        return bool(row.get("page"))
    numbers = numbers_of(row)
    return bool(numbers["approved"] or numbers["wide"] or numbers["trials"]
                or no_regulator_rows(row["diseases"]) or supporting_rows(row["diseases"])
                or any(c.get("disease_slug") for c in row.get("clues") or []))


def _phase_rank(words) -> float:
    """"Phase 2/3" -> 3, "Early Phase 1" -> 0.5, no phase -> -1."""
    numbers = [int(n) for n in re.findall(r"\d", str(words or ""))]
    if not numbers:
        return -1
    return max(numbers) - (0.5 if str(words).startswith("Early") else 0)


def _trial_total(card: dict) -> int:
    total = card.get("study_total")
    return total if isinstance(total, int) and not isinstance(total, bool) and total >= 1 else 0


def trial_rows(diseases: dict, main: Sequence[dict]) -> List[dict]:
    """The In trials tab's rows: every disease whose In trials tab shows this medicine (its list or
    either box), without the diseases already counted under Approved. Highest phase first, then most
    trials, then A to Z."""
    counted = {e["disease_id"] for e in main}
    found: Dict[str, dict] = {}
    for box in ("in_trials", "more_in_trials", "new_in_trials"):
        for entry in diseases.get(box) or []:
            if entry.get("disease_slug") and entry["disease_id"] not in counted:
                found.setdefault(entry["disease_id"], entry)
    return sorted(found.values(), key=lambda e: (-_phase_rank(e["card"].get("trial_phase")),
                                                 -_trial_total(e["card"]),
                                                 e["disease_name"].casefold(), e["disease_id"]))


def protein_rows(proteins: Sequence[dict]) -> List[List[dict]]:
    """One row per mechanism: a machine of many proteins is one row holding its pieces."""
    rows: "collections.OrderedDict" = collections.OrderedDict()
    for protein in proteins:
        key = protein.get("machine") if protein.get("piece_of_machine") else ("one", protein.get("id"))
        rows.setdefault(key, []).append(protein)
    return list(rows.values())


def numbers_of(row: dict) -> Dict[str, int]:
    """"approved" is the main list (listing, MEDS2's first line and the title go by it); "approved_tab" (ticket
    COUNT1) is every row the Approved tab holds: the main list, the wider-group box and the no-regulator box, a
    disease counted once. The Approved tile shows approved_tab."""
    main, wide = split_approved(row["diseases"], row["extra"].get("wide_groups"))
    tab = {e["disease_id"] for e in main + wide + no_regulator_rows(row["diseases"])}
    return {"approved": len(main), "approved_tab": len(tab), "wide": len(wide),
            "trials": len(trial_rows(row["diseases"], main)), "proteins": len(protein_rows(row["proteins"]))}


# ----------------------------------------------------------------- the parts

def _hidden(flag: bool) -> str:
    return " hidden" if flag else ""


def _disease_shown(entry: dict) -> str:
    """The name a medicine page prints for a disease it lists. The address stays the stored slug."""
    return disease_page.display_name(entry.get("disease_id") or "", entry.get("disease_name") or "")


def disease_may_link(entry: dict) -> bool:
    """A disease name is a link only when that page is one a search engine may list.

    Ticket LINK1. No slug: nothing to open. A level other than listed is noindex,
    the same rule as disease_page.serves_noindex. A row with no level (a hand-built
    example the build did not mark) keeps its link."""
    if not entry.get("disease_slug"):
        return False
    level = entry.get("disease_level")
    if not level:
        return True
    return level == disease_page.LISTED


def _disease_anchor(entry: dict, inner: str) -> str:
    if not disease_may_link(entry):
        return inner
    return f'<a href="/disease/{esc(entry["disease_slug"])}">{inner}</a>'


def disease_card(entry: dict) -> str:
    """One Approved card: the disease page's own card for this medicine and disease, with the
    disease's name where the medicine's was. Every line is the card's own, in the disease page's order,
    except the record count, which a medicine page does not show (R2-MEDICINE, L7)."""
    card = entry["card"]
    lines = ""
    for key, slot in (("proof_note", "proof-note"), ("limit_note", "limit-note"),
                      ("withdrawal_note", "withdrawal-note"), ("wider_label_note", "wider-label-note"),
                      ("hand_note", "hand-note")):
        if card.get(key):
            lines += f'<p class="proof-note" data-slot="{slot}">{esc(card[key])}</p>'
    lines += disease_page.label_note(card)  # ticket SAFE8
    if card.get("warning"):
        lines += (f'<p class="wrong-warning" data-slot="warning">{disease_page.live_parts()["warning_svg"]}'
                  f'<span data-part="warning-words">{esc(card["warning"])}</span></p>')
    foot = disease_page._source(card, []) or ("" if card.get("source") else
                                              f'<span class="fine muted" data-part="no-source">'
                                              f'{disease_page.NO_SOURCE}</span>')
    # Ticket R2-MEDICINE (word L7): no "{n} records in the database" on a medicine page's card; Source record stays.
    name = (f'<h3 data-slot="disease-name">{DISEASE_GLYPH}'
            f'{_disease_anchor(entry, esc(_disease_shown(entry)))}</h3>')
    return (f'<article class="card" data-slot="card" data-disease="{esc(entry["disease_id"])}">'
            f'<div class="card-top"><div class="card-title"><div>{name}</div></div></div>'
            f'{disease_page._ctgov_note(card)}{lines}<div class="card-foot">{foot}</div></article>')


def showing_words(words: str) -> str:
    """Ticket PRT3b: "Showing k of n." in its own span (the words are the same), so paper can leave it out."""
    return re.sub(r"Showing [\d,]+ of [\d,]+\.", lambda found: f'<span class="showing">{found.group(0)}</span>', words)


def approved_panel(row: dict, shown: bool) -> str:
    main, wide = split_approved(row["diseases"], row["extra"].get("wide_groups"))
    first, rest = main[:APPROVED_SHOWN], main[APPROVED_SHOWN:]
    order = ""
    # Ticket FIXR (V8): an empty main list has no intro sentence; the folds follow directly (COUNT1: the tile counts them).
    intro = f'<p class="tab-words">{W56}</p>' if main else ""
    if main:
        order = showing_words(M5.format(k=len(first), n=num(len(main)))) if rest else M4
        order = f'<p class="order-note" id="approved-order">{order}</p>'
    parts = [f'<section class="panel" data-slot="approved" id="panel-approved" aria-labelledby="tab-approved"'
             f'{_hidden(not shown)}><h2 class="sr-only">{TAB_NAMES["approved"]}</h2>'
             f'{intro}<p class="doctor-line">{DOCTOR_LINE}</p>{order}'
             f'<div class="cards" id="approved-cards">{"".join(disease_card(e) for e in first)}</div>']
    if rest:  # R2-STYLE: the shared "Show {k} more" steps
        parts.append(r2_style.more_steps("approved-cards", [disease_card(e) for e in rest], "div", "cards",
                                         rest_id="approved-rest"))
    supporting = supporting_rows(row["diseases"])
    if supporting:  # ticket SAFE8: straight under the main list. Open when that list is empty, as the box below
        opened = not main
        parts.append(f'<details class="wider-box" id="supporting-box"{" open" if opened else ""}><summary>{disease_page.TRIANGLE_SVG}'
                     f'{SUPPORTING_TITLE} <span id="supporting-count">({len(supporting)})</span> '
                     f'<span data-part="tap">{TAP_CLOSE if opened else TAP_OPEN}</span></summary>'
                     f'<div class="cards" id="supporting-cards">'
                     f'{"".join(disease_card(e) for e in supporting)}</div></details>')
    if wide:
        parts.append(f'<details class="wider-box" id="wider-box"><summary>{disease_page.TRIANGLE_SVG}{WIDER_TITLE} '
                     f'<span id="wider-count">({len(wide)})</span> <span data-part="tap">{TAP_OPEN}</span></summary>'
                     f'<p class="wider-first">{WIDER_FIRST_LINE}</p>'
                     f'<div class="cards" id="wider-cards">{"".join(disease_card(e) for e in wide)}</div></details>')
    no_regulator = no_regulator_rows(row["diseases"])
    if no_regulator:  # ticket EMP1: not in the main list's count (COUNT1: in the tile's). EMP1b: open when main is empty
        opened = not main
        parts.append(f'<details class="wider-box" id="no-regulator-box"{" open" if opened else ""}><summary>{disease_page.TRIANGLE_SVG}'
                     f'{NO_REGULATOR_TITLE} <span id="no-regulator-count">({len(no_regulator)})</span> '
                     f'<span data-part="tap">{TAP_CLOSE if opened else TAP_OPEN}</span></summary>'
                     f'<div class="cards" id="no-regulator-cards">'
                     f'{"".join(disease_card(e) for e in no_regulator)}</div></details>')
    parts.append("</section>")
    return "".join(parts)


def _trial_row(entry: dict) -> str:
    card = entry["card"]
    total = _trial_total(card)
    bits = [str(card["trial_phase"])] if card.get("trial_phase") else []
    if total:
        bits.append((W113 if total == 1 else W66).format(n=num(total)))
    meta = f'<span class="tmeta">{esc(" · ".join(bits))}</span>' if bits else ""
    inner = f'{DISEASE_GLYPH}<span>{esc(_disease_shown(entry))}</span>'
    return (f'<li class="trow" data-disease="{esc(entry["disease_id"])}">'
            f'{_disease_anchor(entry, inner)}{meta}</li>')


def trials_panel(row: dict, shown: bool) -> str:
    main, _wide = split_approved(row["diseases"], row["extra"].get("wide_groups"))
    rows = trial_rows(row["diseases"], main)
    first, rest = rows[:TRIALS_SHOWN], rows[TRIALS_SHOWN:]
    order = ""
    intro = f"{M7} {TRIALS_LIVE_LINE}" if rows else esc(NO_TRIALS.format(name=row["name"]))
    if rows:
        order = showing_words(M9.format(k=len(first), n=num(len(rows)))) if rest else M8
        order = f'<p class="order-note" id="trials-order">{order}</p>'
    out = (f'<section class="panel" data-slot="studied" id="panel-trials" aria-labelledby="tab-trials"'
           f'{_hidden(not shown)}><h2 class="sr-only">{TAB_NAMES["trials"]}</h2>'
           # Ticket FIXR (V14): no rows, L24 in place of the intro sentences.
           f'<p class="tab-words">{intro}</p>'
           f'<p class="doctor-line">{DOCTOR_LINE}</p>{order}')
    if rows:
        out += f'<ul class="trows" id="trials-rows">{"".join(_trial_row(e) for e in first)}</ul>'
    else:
        out += '<ul class="trows" id="trials-rows" hidden></ul>'
    if rest:  # R2-STYLE
        out += r2_style.more_steps("trials-rows", [_trial_row(e) for e in rest], "ul", "trows", rest_id="trials-rest")
    return out + "</section>"


def _direction(direction) -> str:
    parts = disease_page.live_parts()
    return parts.get("direction-" + str(direction), parts["direction-unknown"])


def _full_name(protein: dict, names: Dict[str, str]) -> str:
    return esc(names.get(protein.get("id") or "") or "")


def _protein_row(pieces: List[dict], names: Dict[str, str]) -> str:
    """Ticket GROUP1. A protein alone: its symbol and full name on the left, its direction at the right edge.
    A group: its heading, then its direction when every protein in it has the same one, then the button.
    Open, one line per protein: the symbol and the full name, with the protein's own direction under the
    name only when the group's directions differ. The button's words switch with CSS, so scripts can be off."""
    if len(pieces) == 1:  # ticket FIXR (V9): a group of one protein is that protein's plain row
        p = pieces[0]
        full = _full_name(p, names)
        full = f'<span class="full">{full}</span>' if full else ""
        return (f'<div class="prow" data-kind="one"><p class="pname"><b>{disease_page.protein_symbol(p, or_id=True)}'
                f'</b>{full}</p><p class="pdir">{_direction(p.get("direction"))}</p></div>')
    directions = {str(p.get("direction") or "unknown") for p in pieces}
    same = len(directions) == 1
    head = f'<p class="ghead">{W69.format(n=len(pieces))}</p>'
    if same:
        head += f'<p class="pdir">{_direction(next(iter(directions)))}</p>'
    items = []
    for p in pieces:
        full = _full_name(p, names)
        under = "" if same else f'<span class="pdir">{_direction(p.get("direction"))}</span>'
        items.append(f'<li><b>{disease_page.protein_symbol(p, or_id=True)}</b>'
                     f'<span class="pfull">{full}{under}</span></li>')
    return (f'<div class="prow" data-kind="group">{head}<details class="machine"><summary>'
            f'<span class="shut">{W70.format(n=len(pieces))}<span aria-hidden="true"> ▾</span></span>'
            f'<span class="opened">{W70_OPEN}<span aria-hidden="true"> ▴</span></span></summary>'
            f'<ul class="pgroup">{"".join(items)}</ul></details></div>')


@functools.lru_cache(maxsize=1)
def target_organisms() -> List[dict]:
    """Ticket NP1. Every row of target_organisms.json (ChEMBL_37, pinned; nothing is fetched)."""
    if not TARGET_ORGANISMS_FILE.exists():
        return []
    return json.loads(TARGET_ORGANISMS_FILE.read_text(encoding="utf-8"))["targets"]


@functools.lru_cache(maxsize=1)
def organism_words() -> Dict[str, str]:
    """Ticket NP1. Scientific name -> plain word (UNSIGNED draft)."""
    if not ORGANISM_WORDS_FILE.exists():
        return {}
    return json.loads(ORGANISM_WORDS_FILE.read_text(encoding="utf-8"))["words"]


def _joined(words: Sequence[str]) -> str:
    """"a", "a and b", "a, b and c"."""
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def non_human_line(medicine_id: str) -> str:
    """NP1's line for a medicine with no protein row, or "" (then W114 stays). Each target name once, in
    the file's order, with its organisms' plain words. A medicine is left out when any of its targets is
    a Homo sapiens protein or has no organism: those are for review, never for the page."""
    mine = [t for t in target_organisms() if t.get("medicine_id") == medicine_id and t.get("target_name")]
    if not mine or any(not t.get("organism") or t.get("tax_id") == HUMAN_TAX_ID
                       or t.get("organism") == "Homo sapiens" for t in mine):
        return ""
    words = organism_words()
    by_name: "collections.OrderedDict[str, List[str]]" = collections.OrderedDict()
    for target in mine:
        plain = words.get(target["organism"]) or target["organism"]
        found = by_name.setdefault(target["target_name"], [])
        if plain not in found:
            found.append(plain)
    parts = [W_NP1_PART.format(name=esc(name), organisms=esc(_joined(organisms)))
             for name, organisms in by_name.items()]
    return W_NP1.format(targets=" and ".join(parts))


def proteins_section(row: dict) -> str:
    rows = protein_rows(row["proteins"])
    names = row["extra"].get("protein_names") or {}
    head = (f'<section class="section" id="proteins" aria-labelledby="proteins-title">'
            f'<h2 id="proteins-title">{W44}</h2><p class="section-desc">{W68}</p>')
    if not rows:
        words = non_human_line(row["id"]) or W114
        return head + f'<p class="section-desc" id="no-proteins">{words}</p></section>'
    first, rest = rows[:PROTEINS_SHOWN], rows[PROTEINS_SHOWN:]
    out = head + f'<div class="plist" id="protein-rows">{"".join(_protein_row(r, names) for r in first)}</div>'
    if rest:  # R2-STYLE
        out += r2_style.more_steps("protein-rows", [_protein_row(r, names) for r in rest], "div", "plist",
                                   rest_id="proteins-rest")
    return out + "</section>"


def forms_line(row: dict) -> str:
    """Only when there is more than one named form: the medicine's own name first, then A to Z (as
    the build stored them); six names, then "and {n} more"."""
    # MAIN 9: a renamed medicine's database name shows only in its "Database name" line
    forms = [f for f in medicine_names.shown_forms(row["id"], row["forms"]) if isinstance(f, str) and f.strip()]
    if len(forms) < 2:
        return ""
    shown, more = forms[:FORMS_SHOWN], len(forms) - FORMS_SHOWN
    words = ", ".join(shown) + (" " + M12.format(n=more) if more > 0 else "")
    return f'<p class="forms" id="forms" data-slot="forms">{FORMS}{esc(words)}</p>'


def database_name_line(row: dict) -> str:
    """Ticket NAME1. One small line under the heading of a medicine shown by its plain name: the name
    the database gives it ("Database name: Tacrolimus Anhydrous"). "" for every other medicine."""
    database = row["extra"].get("database_name")
    if not isinstance(database, str) or not database.strip() or database == row["name"]:
        return ""
    return (f'<p class="database-name" id="database-name" data-slot="database-name">'
            f'{esc(NAME1_DATABASE_NAME.format(name=database))}</p>')


def first_year_line(row: dict) -> str:
    first = row["extra"].get("first_approved")
    line = disease_page._first_year_line({"first_approved": first}) if isinstance(first, dict) else ""
    return line.replace('<p class="first-year" data-slot="first-year">',
                        '<p class="first-year" id="first-year" data-slot="first-year">', 1)


def _drawing_figure(row: dict) -> str:
    """DR1's drawing of this medicine, inline ("" when it has none: a skipped molecule, or a
    medicine of a kind that is not drawn). Nothing here is fetched by the browser."""
    kind = row["extra"].get("drug_type")
    if kind in PROTEIN_KINDS or not row["extra"].get("has_smiles"):
        return ""
    # Ticket R2-MEDICINE: the credit is one line under the summary (drawing_credit), not the figure's caption.
    return re.sub(r'<figcaption class="mol-credit">.*?</figcaption>', "", drawings.drawing_html(row["id"], row["name"]),
                  count=1, flags=re.S)


def drawing_credit(row: dict) -> str:
    """Ticket R2-MEDICINE. DR1's credit, as one quiet line under the summary, only where the drawing is shown."""
    if not _drawing_figure(row):
        return ""
    return f'<p class="drawing-credit" id="drawing-credit">{esc(drawings.WORDS["credit"]["text"])}</p>'


def drawing_spot(row: dict) -> str:
    """Where the molecule drawing goes. A small molecule that has a drawing file (DR1) shows it,
    inline; one in skipped.json keeps the empty spot nobody sees. A protein medicine says so. A
    medicine of unknown kind gets a spot only if it has a SMILES (MAIN 8, 4 Dec); anything else
    gets nothing."""
    kind = row["extra"].get("drug_type")
    if kind in PROTEIN_KINDS:
        return f'<div class="med-drawing protein" id="drawing" data-drawing="protein">{PROTEIN_MEDICINE}</div>'
    if row["extra"].get("has_smiles"):
        return (f'<div class="med-drawing" id="drawing" data-drawing="molecule" data-chembl="{esc(row["id"])}">'
                f'{_drawing_figure(row)}</div>')
    return ""


def chem_fold(row: dict) -> str:
    """Ticket CHEM1 (UNSIGNED words), moved by R2-MEDICINE: the chemical codes as a closed fold under Proteins it
    acts on, titled with CHEM1's own "Chemical codes". Only where the page draws the molecule, so a large biologic,
    a skipped molecule and a medicine with no SMILES show nothing."""
    found = chem_block.codes(row["id"]) if _drawing_figure(row) else None
    if not found:
        return ""
    smiles, key = found
    words = chem_block.WORDS
    return (f'<details class="wider-box" id="chem-fold"><summary>{disease_page.TRIANGLE_SVG}{esc(words["title"]["text"])} '
            f'<span data-part="tap">{TAP_OPEN}</span></summary>'
            f'<div class="chem" id="chem" data-slot="chem"><dl><dt>{esc(words["smiles"]["text"])}</dt>'
            f'<dd><code>{esc(smiles)}</code></dd><dt>{esc(words["inchikey"]["text"])}</dt><dd><code>{esc(key)}</code>'
            f'</dd></dl><p class="chem-credit">{esc(words["credit"]["text"])}</p></div></details>')


def _how_we_know(row: dict, record: dict, with_trials: bool) -> str:
    read = disease_page.short_day(record.get("copy_built", ""))
    checked = disease_page.short_day(record.get("trials_checked", ""))
    release = esc(record.get("release", ""))
    if with_trials and checked:
        start, rest = disease_page.W50
        words = rest.format(release=release, read=read, checked=checked)
    else:
        start, rest = disease_page.W208
        words = rest.format(release=release, read=read)
    return (f'<div class="how" id="how-we-know">{HOW_GLYPH}<div><p><b>{start}</b>{words}</p>'
            f'<p>{disease_page.W51.format(n=row["extra"].get("corrections", 0))} '
            f'<a href="/corrections">Corrections</a></p></div></div>')


def clue_count(row: dict) -> int:
    """The New clues tile's number: the rows /api/medicine-clues gives (clues_answer). Never a clue itself."""
    return sum(1 for c in row.get("clues") or [] if c.get("disease_slug"))


def tab_tiles(numbers: Dict[str, int], clues: int, tab: str) -> str:
    """Ticket R2-MEDICINE. The tiles are the tabs: Approved, In trials and New clues, each with its count, the
    tab's own name under it. A tile is a link (?tab=...), so the tabs work with scripts off; a 0 stays, muted."""
    out = []
    # Ticket COUNT1: the Approved tile counts every row its tab holds (numbers_of's approved_tab).
    for one, n in (("approved", numbers["approved_tab"]), ("trials", numbers["trials"]), ("clues", clues)):
        on = one == tab
        cls = "tab tile" + (" clue" if one == "clues" else "") + (" zero" if n == 0 else "") + (" on" if on else "")
        current = ' aria-current="true"' if on else ""
        out.append(f'<a class="{cls}" id="tab-{one}" data-tab="{one}" href="{tab_href(one)}"{current}>'
                   f'<span class="tab-count" data-part="count">{num(n)}</span> <span class="tab-name">{TAB_NAMES[one]}</span></a>')
    # The nav's opening tag is the one it always had: expanded_access_box and guide_page find the tabs by it.
    return (f'<nav class="tabs" data-slot="tabs" id="tabs" aria-labelledby="medicine-title">'
            f'{"".join(out)}</nav>')


def _crumbs(name: str) -> str:
    return (f'<nav aria-label="{W207}" id="breadcrumb"><ol class="crumbs"><li><a href="/">{BRAND}</a>'
            f'<span class="sep" aria-hidden="true">›</span></li><li><a href="/medicines">{W40}</a>'
            f'<span class="sep" aria-hidden="true">›</span></li><li><span aria-current="page">{esc(name)}</span>'
            f'</li></ol></nav>')


def _kind_label() -> str:
    return f'<p class="kind" id="kind">{CAPSULE_GLYPH}<span>{W47}</span></p>'


# -------------------------------------------------------------- title, data

def is_listed(row: dict) -> bool:
    """K7 A, and ticket EMP1b (MAIN 8, 5 Dec): a full page with at least one card on its main
    Approved list, or at least one disease in its no-regulator box or (ticket SAFE8) its supporting
    box that is not a wide group (K1 A: a wide group never counts toward listing)."""
    if row.get("page") != FULL:
        return False
    wide = set(row["extra"].get("wide_groups") or ())
    return (numbers_of(row)["approved"] >= 1
            or any(e["disease_id"] not in wide
                   for e in no_regulator_rows(row["diseases"]) + supporting_rows(row["diseases"])))


def group_of(row: dict) -> str:
    """Ticket MEDS2. Which first line a full page gets: "A" a disease on the main Approved list; "B1" none
    there but the folded no-regulator box holds one; "B2" none of those but the wider-group box does; "C" no
    approval of either kind but In trials is not empty; "D" nothing. Counts are the page's own (numbers_of)."""
    numbers = numbers_of(row)
    if numbers["approved"]:
        return "A"
    if no_regulator_rows(row["diseases"]):
        return "B1"
    if numbers["wide"]:
        return "B2"
    return "C" if numbers["trials"] else "D"


def _diseases(n: int) -> str:
    return "disease" if n == 1 else "diseases"


def first_line(row: dict) -> str:
    """Ticket MEDS2. The one line under a full page's name. "" for a short page. When {t} is 0 the trials
    sentence is dropped, in every group that has one."""
    if row.get("page") != FULL:
        return ""
    numbers = numbers_of(row)
    t, group = numbers["trials"], group_of(row)
    trials = dict(t=num(t), t_diseases=_diseases(t))
    if group != "A" and supporting_rows(row["diseases"]):
        # Ticket SAFE8: with a supporting card on the page, the database lists the medicine as approved there too, so
        # "Not listed as approved for any disease" (C, D), "approved for 1 disease, but gives no regulator record" (B1)
        # and "only for a wider group" (B2) would be untrue. Only the trials sentence is left, or no line.
        return MEDS2_TRIALS.format(**trials) if t else ""
    if group == "A":
        n = numbers["approved"]
        return (MEDS2_A + (MEDS2_A_TRIALS if t else ".")).format(n=num(n), diseases=_diseases(n), **trials)
    if group == "B1":
        n = len(no_regulator_rows(row["diseases"]))
        head = MEDS2_B1.format(n=num(n), diseases=_diseases(n))
        return head + (". " + MEDS2_TRIALS.format(**trials) if t else ".")
    if group == "B2":
        return WIDER_FIRST_LINE + (" " + MEDS2_TRIALS.format(**trials) if t else "")
    if group == "C":
        return MEDS2_C.format(**trials)
    return MEDS2_D


def first_line_html(row: dict) -> str:
    words = first_line(row)
    return (f'<p class="muted under-name" id="first-line" data-slot="first-line">{esc(words)}</p>'
            if words else "")


def title_and_description(row: dict) -> Tuple[str, Optional[str]]:
    """MP1 section 5. Built only from numbers the server drew; never a New clue. Ticket MEDS2: a listed page
    with nothing on its main list but a disease in its no-regulator box (group B1) gets its own description."""
    name = row["name"]
    main, _wide = split_approved(row["diseases"], row["extra"].get("wide_groups"))
    if is_listed(row) and not main and group_of(row) == "B1" and not supporting_rows(row["diseases"]):  # SAFE8
        words = MEDS2_B1_DESCRIPTION.format(name=name)
        # A very long name makes the sentence too long for a search result: then the page keeps having none.
        return f"{name} | {BRAND}", (words if len(words) < MEDS2_DESCRIPTION_MAX else None)
    if not is_listed(row) or not main:  # EMP1b: no main-list disease, listed or not: no new words
        return f"{name} | {BRAND}", None
    trials = num(len(trial_rows(row["diseases"], main)))
    first, more = disease_page.display_or_stored(main[0].get("disease_id") or "",
                                                 main[0].get("disease_name") or ""), len(main) - 1
    if more == 0:
        return f"{W133.format(name=name)} | {BRAND}", M13.format(name=name, disease=first, t=trials)
    return (f"{W133.format(name=name)} | {BRAND}",
            W134.format(name=name, disease=first, n=num(more), s="s" if more > 1 else "", t=trials))


def structured_data(row: dict, canonical: str) -> str:
    """The JSON-LD block of a LISTED page (the 4 Dec rule for diseases): the name, its other names
    (the forms) and its code (the ChEMBL id). Nothing about what it treats. EMP1b (MAIN 8): a
    listed page with no main-list disease gets the name, the other names and the address only."""
    if not is_listed(row):
        return ""
    drug = {"@type": "MedicalEntity", "name": row["name"], "url": canonical}
    if split_approved(row["diseases"], row["extra"].get("wide_groups"))[0]:
        drug["code"] = {"@type": "MedicalCode", "codeValue": row["id"], "codingSystem": "ChEMBL"}
    also = [f for f in medicine_names.shown_forms(row["id"], row["forms"])  # MAIN 9: not the database name
            if isinstance(f, str) and f.strip() and f.casefold() != row["name"].casefold()]
    if also:
        drug["alternateName"] = also
    page = {"@context": "https://schema.org", "@type": "MedicalWebPage", "url": canonical, "about": drug}
    text = json.dumps(page, ensure_ascii=False, sort_keys=True)
    for char, escaped in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026")):
        text = text.replace(char, escaped)
    return f'<script type="application/ld+json">{text}</script>'


# ------------------------------------------------------------------ the script

def page_script(row: dict) -> str:
    """The page's own small script. With it off the page still works: tabs are links, "Show {k} more"
    is a folded part, and New clues shows the line that scripts are off. With it on: tabs switch
    without a new page, the box says Tap to close, Print works, and the New clues link rows are
    drawn from /api/medicine-clues. No clue is in this script or anywhere in the HTML."""
    parts = disease_page.live_parts()
    words = {"id": row["id"], "w77": W77.format(name=row["name"]), "m10": M10.format(name=row["name"]),
             "doctor": DOCTOR_LINE, "through": W160, "oneProtein": CLUES_ONE_PROTEIN, "read": W161, "showMore": r2_style.SHOW_K_MORE, "cap": CLUES_SHOWN,
             "step": r2_style.STEP, "cluesName": TAB_NAMES["clues"],
             "tapOpen": TAP_OPEN, "tapClose": TAP_CLOSE, "problem": disease_page.PROBLEM,
             "problemText": disease_page.PROBLEM_TEXT, "glyph": DISEASE_GLYPH,
             "badges": {k: parts["direction-" + k] for k in ("up", "down", "mixed", "unknown")}}
    script = _SCRIPT
    if supporting_rows(row["diseases"]):  # ticket SAFE8: the box's Tap words, only on a page that has the box
        script = script.replace('["wider-box",', '["supporting-box","wider-box",', 1)
    blob = json.dumps(words, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")
    return "<script>\n(function(){\n\"use strict\";\nvar W=" + blob + ";\n" + script + "})();\n</script>\n"


_SCRIPT = r"""
function byId(id){return document.getElementById(id)}
function make(tag,cls,text){var el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el}
var tabs=document.querySelectorAll("a.tab"),asked=false,drawn=false;
// Ticket FIXR (V20): New clues keeps the height of the panel it replaces until its rows are drawn.
function keepHeight(name){
  var panel=byId("panel-clues");if(name!=="clues"||drawn||!panel.hidden)return;
  for(var k=0;k<tabs.length;k++){var was=byId("panel-"+tabs[k].getAttribute("data-tab"));
    if(was&&!was.hidden){var h=was.getBoundingClientRect().height;
      if(h>0){panel.style.minHeight=h+"px";panel.setAttribute("aria-busy","true")}return}}
}
function settle(panel){panel.style.minHeight="";panel.removeAttribute("aria-busy")}
function heading(panel){panel.appendChild(make("h2","sr-only",W.cluesName))}
function select(name,push){
  keepHeight(name);
  for(var i=0;i<tabs.length;i++){var on=tabs[i].getAttribute("data-tab")===name;
    tabs[i].className=tabs[i].className.replace(/ on\b/,"")+(on?" on":"");
    if(on)tabs[i].setAttribute("aria-current","true");else tabs[i].removeAttribute("aria-current");
    byId("panel-"+tabs[i].getAttribute("data-tab")).hidden=!on}
  if(push){try{history.replaceState(null,"","?tab="+name)}catch(e){}}
  if(name==="clues")clues();
}
function onTab(ev){var name=this.getAttribute("data-tab");
  if(!name||ev.metaKey||ev.ctrlKey||ev.shiftKey)return;ev.preventDefault();select(name,true)}
for(var i=0;i<tabs.length;i++)tabs[i].addEventListener("click",onTab);
["wider-box","no-regulator-box","chem-fold"].forEach(function(id){var box=byId(id);
  if(box)box.addEventListener("toggle",function(){box.querySelector('[data-part="tap"]').textContent=box.open?W.tapClose:W.tapOpen})});
var prints=document.querySelectorAll("#print-page,#print-page-top");
function printPage(){window.print()}
for(var pb=0;pb<prints.length;pb++){prints[pb].hidden=false;prints[pb].addEventListener("click",printPage)}
// Ticket R2-STYLE: "Show {k} more" adds the next rows to the same list and moves focus to the first of them.
function stepButton(list,rows,shown,one){
  var button=make("button","r2-more-btn");button.type="button";button.id="clues-rest";
  function label(){button.textContent=W.showMore.replace("{k}",String(Math.min(W.step,rows.length-shown)))}
  label();
  button.addEventListener("click",function(){
    var first=null;rows.slice(shown,shown+W.step).forEach(function(r){var li=clueRow(r,one);if(!first)first=li;list.appendChild(li)});
    shown+=W.step;if(shown>=rows.length)button.remove();else label();
    if(first){var link=first.querySelector("a[href]");if(link)link.focus();else{first.tabIndex=-1;first.focus()}}});
  return button}
function clueRow(row,one){
  var li=make("li","trow crow"),name=make("span","cname");
  name.innerHTML=W.glyph;name.appendChild(make("span","",row.disease));li.appendChild(name);
  if(!one){var meta=make("span","tmeta");
  meta.appendChild(document.createTextNode(W.through.replace("{proteins}","").replace(/\s+$/,"")));
  row.proteins.forEach(function(p){meta.appendChild(make("b","",p.symbol));
    var badge=make("span");badge.innerHTML=W.badges[p.direction]||W.badges.unknown;meta.appendChild(badge.firstChild)});
  li.appendChild(meta)}
  if(row.slug){var link=make("a","",W.read);link.href="/disease/"+encodeURIComponent(row.slug);li.appendChild(link)}
  else{li.appendChild(make("span","",W.read))}
  return li}
function drawClues(data){
  var panel=byId("panel-clues");panel.textContent="";drawn=true;settle(panel);heading(panel);
  panel.appendChild(make("p","tab-words",W.w77));panel.appendChild(make("p","doctor-line",W.doctor));
  if(!data.rows.length){var none=make("div","state-box empty-box");none.appendChild(make("h3","",W.m10));panel.appendChild(none);return}
  // Ticket R2-MEDICINE (L4): every clue through one protein: said once above the list, with its direction.
  var one=data.one_protein||null;
  if(one){var line=make("p","clue-one");line.id="clue-one";
    line.appendChild(document.createTextNode(W.oneProtein.replace("{symbol}",one.symbol)+" "));
    var badge=make("span");badge.innerHTML=W.badges[one.direction]||W.badges.unknown;line.appendChild(badge.firstChild);
    panel.appendChild(line)}
  var list=make("ul","trows");list.id="clue-rows";panel.appendChild(list);
  data.rows.slice(0,W.cap).forEach(function(r){list.appendChild(clueRow(r,one))});
  if(data.rows.length>W.cap)panel.appendChild(stepButton(list,data.rows,W.cap,one));
  panel.appendChild(make("p","ending",data.ending));
}
function clues(){
  if(asked)return;asked=true;
  fetch("/api/medicine-clues?id="+encodeURIComponent(W.id)).then(function(r){if(!r.ok)throw new Error();return r.json()})
   .then(drawClues).catch(function(){asked=false;var panel=byId("panel-clues");panel.textContent="";settle(panel);heading(panel);
     var boxEl=make("div","state-box empty-box");boxEl.setAttribute("role","alert");
     boxEl.appendChild(make("h3","",W.problem));boxEl.appendChild(make("p","",W.problemText));panel.appendChild(boxEl)});
}
if(!byId("panel-clues").hidden)clues();
"""


# ------------------------------------------------------------------- the page

def _head(title: str, description: Optional[str], canonical: Optional[str], robots: str,
          structured: str = "", share: bool = False, feed_href: str = "", first_line: bool = False, label_lines: bool = False) -> str:
    css = MED_CSS + PMFIX1_CSS + HEADING_CSS + chem_block.CSS + (disease_page.PROTEIN_LINK_CSS if disease_page._PROTEIN_LINKS.get() else "")  # ticket PP-3
    if share:
        css += disease_page.SHARE_CSS
    if first_line:
        css += FIRST_LINE_CSS
    if label_lines:
        css += disease_page.LABEL_LINE_CSS  # ticket SAFE8
    css += R2_MEDICINE_CSS  # ticket R2-MEDICINE: the medicine boards' own parts (no rule of r2_style's is redone)
    css += FIXR_MEDICINE_CSS  # ticket FIXR: V11's paper, V21's tap
    css += r2_style.CSS  # ticket R2-STYLE: last, so the shared style holds
    # SEO2's share-card tags go on every medicine head. `share` here is only the Share button's CSS.
    return disease_page._head(title, description, canonical, robots, extra_css=css, structured=structured,
                              share=True, feed_href=feed_href)


def _shell(head: str, main: str, row_release: str, fingerprint: str, paper_url: str, tail: str,
           skip_to: str = "") -> str:
    footer = disease_page._footer(fingerprint, paper_url, row_release)
    page = disease_page._shell(head, main, footer, ' data-page="disease" data-kind="medicine"', tail)
    return with_skip_link(page, ' data-page="disease" data-kind="medicine"', skip_to) if skip_to else page


def with_skip_link(page: str, body_attrs: str, target: str) -> str:
    """Ticket PMFIX1 (R29): the index pages' skip link (disease_index.X14, its words and look), the first thing
    Tab reaches, to the page's first list."""
    body = f"<body{body_attrs}>\n"
    return page.replace(body, f'{body}<a class="ix-skip" href="#{esc(target)}">{disease_index.X14}</a>\n', 1)


def tab_href(tab: str) -> str:
    return f"?tab={tab}#tabs"


def withdrawal_on_a_card(row: dict) -> bool:
    """Ticket R2-MEDICINE. True when an Approved-tab card on this page (its main list or either folded box) carries
    the withdrawal note. That note is about this medicine: engine.withdrawal_notes puts it on a disease page's card
    for this medicine's own family (a WITHDRAWAL report on that disease's list, or a withdrawn medicine that came
    back on regulator evidence), and medicines.sqlite's database_withdrawal is the same family's withdrawn flag.
    Then the note shows once, on the card, and the page's own line is not drawn."""
    main, wide = split_approved(row["diseases"], row["extra"].get("wide_groups"))
    return any(e["card"].get("withdrawal_note")
               for e in main + wide + no_regulator_rows(row["diseases"]) + supporting_rows(row["diseases"]))


def boxed_warning_html(row: dict) -> str:
    """The red boxed-warning note, or "" when the medicine has no boxed-warning source."""
    link = row["extra"].get("boxed_warning_source")
    if not link:
        return ""
    return (f'<p class="proof-note" id="boxed-warning" data-slot="boxed-warning"><span class="bw-sentence">'
            f'{BOXED_WARNING_LINE}</span> <a class="source-link" href="{esc(link)}">{SOURCE_RECORD}</a></p>')


def _top(row: dict, with_drawing: bool) -> str:
    """Ticket R2-MEDICINE (the REFRESH2 boards). The kind and the name, with the drawing (88 px) beside them; then
    the summary under them, full width, ending with the drawing's credit line; then the red boxed warning, which
    keeps its live style (PMFIX1 R04: directly under the name and summary)."""
    return (f'{_crumbs(row["name"])}<div class="med-head" id="medicine-head"><div class="med-title">{_kind_label()}'
            f'<h1 id="medicine-title">{esc(row["name"])}</h1></div>{drawing_spot(row) if with_drawing else ""}</div>'
            f'<div class="med-sum" id="medicine-summary">{first_line_html(row) if with_drawing else ""}'
            f'{database_name_line(row)}{forms_line(row)}{first_year_line(row) if with_drawing else ""}'
            f'{drawing_credit(row) if with_drawing else ""}</div>'
            f'{boxed_warning_html(row) if with_drawing else ""}')


def render(row: dict, record: dict, *, tab: str = "", fingerprint: str = "", paper_url: str = "",
           with_structured_data: bool = False, protein_links: Optional[Dict[str, str]] = None,
           release: str = "", family_ids: Optional[Sequence[str]] = None) -> str:
    """The whole page for one medicines.sqlite row: the full page, or the short page of a
    withdrawn medicine no disease page shows. Ticket PP-3: protein_links (protein id -> slug, from
    proteins.sqlite; None unless PROTEIN_PAGES_ENABLED is on) makes protein names links; None, the
    page is byte for byte what it was."""
    token = disease_page._PROTEIN_LINKS.set(protein_links)
    try:
        return _render(row, record, tab, fingerprint, paper_url, with_structured_data, release, family_ids)
    finally:
        disease_page._PROTEIN_LINKS.reset(token)


def _change_box(row: dict, family_ids: Optional[Sequence[str]]) -> Tuple[str, str]:
    """(feed href, box html). The box is "" when this medicine has no line."""
    from moonlight import what_changed
    feed = f"/medicine/{row['slug']}/changes.xml"
    ids = tuple(family_ids) if family_ids else (row["id"],)
    box = what_changed.box_html(
        what_changed.lines_for_medicine(ids, slug=row["slug"]), feed, disease_page.TRIANGLE_SVG)
    return feed, box


def _render(row: dict, record: dict, tab: str, fingerprint: str, paper_url: str, with_structured_data: bool,
            release: str = "", family_ids: Optional[Sequence[str]] = None) -> str:
    if row.get("page") == SHORT:
        return short_page(row, record, fingerprint=fingerprint, paper_url=paper_url, release=release,
                          family_ids=family_ids)
    numbers = numbers_of(row)
    if tab not in TABS:
        # DS1 item 2, as MAIN 8 changed it for EMP1b (5 Dec): open on In trials only when Approved is 0
        # AND the no-regulator box is empty (that box starts open on the Approved tab), then on New
        # clues when In trials is 0 too.
        # Ticket PMFIX1 (R06): the Approved tab has content when its wider-group box holds a disease too.
        on_approved = (numbers["approved"] or numbers["wide"] or no_regulator_rows(row["diseases"])
                       or supporting_rows(row["diseases"]))  # ticket SAFE8
        tab = FIRST_TAB if on_approved else "trials" if numbers["trials"] else "clues"
    title, description = title_and_description(row)
    listed_page = is_listed(row)
    lines = ""
    if row["extra"].get("database_withdrawal") and not withdrawal_on_a_card(row):
        lines += f'<p class="proof-note" id="withdrawal-line" data-slot="withdrawal-note">{WITHDRAWAL_LINE}</p>'
    main = f"""<section id="results" class="results">
    <div id="found">
      {_top(row, True)}
      {lines}
      {disease_page.top_actions(True)}
      {tab_tiles(numbers, clue_count(row), tab)}
      {approved_panel(row, tab == "approved")}
      {trials_panel(row, tab == "trials")}
      <section class="panel" data-slot="new-clues" id="panel-clues" aria-labelledby="tab-clues" data-nosnippet{_hidden(tab != "clues")}><h2 class="sr-only">{TAB_NAMES["clues"]}</h2><noscript><div class="state-box empty-box"><p>{W206}</p></div></noscript></section>
      {proteins_section(row)}
      {chem_fold(row)}
      {_how_we_know(row, record, numbers["trials"] >= 1)}
    </div>
  </section>"""
    from moonlight import what_changed
    feed_href, box = _change_box(row, family_ids)
    main = what_changed.place_box(main, box)
    canonical = f"{SITE}/medicine/{row['slug']}"
    head = _head(title, description, canonical, "index" if listed_page else "noindex",
                 structured=structured_data(row, canonical) if with_structured_data else "",
                 share=True, feed_href=feed_href, first_line=True, label_lines='data-slot="label-note"' in main)
    return _shell(head, main, release or record.get("release", ""), fingerprint, paper_url,
                  page_script(row) + r2_style.script() + disease_page.share_script()
                  + (f"<script>{drawings.JS}</script>\n" if _drawing_figure(row) else "")
                  + disease_page._umami_only(), skip_to="tabs")


def _host(link: str) -> str:
    host = urllib.parse.urlsplit(link).netloc
    return host[4:] if host.startswith("www.") else host


def short_page(row: dict, record: dict, *, fingerprint: str = "", paper_url: str = "", release: str = "",
               family_ids: Optional[Sequence[str]] = None) -> str:
    """A withdrawn medicine that no disease page shows (1 Dec, Q7): its name, its forms, where and
    when it was withdrawn, and the sources. No tiles, tabs, drawing or proteins. Kept but unlisted."""
    seen, lines, sources = set(), "", []
    for item in row["extra"].get("withdrawn_details") or []:
        regions = [r for r in item.get("regions") or [] if isinstance(r, str) and r.strip()]
        year = item.get("year")
        for link in item.get("sources") or []:
            if isinstance(link, str) and link.startswith("https://") and link not in sources:
                sources.append(link)
        key = (tuple(regions), year)
        if not regions or key in seen:
            continue
        seen.add(key)
        words = (W162.format(where=listed(regions), year=year) if isinstance(year, int)
                 else W162_NO_YEAR.format(where=listed(regions)))
        lines += f'<p class="proof-note" data-slot="withdrawn">{esc(words)}</p>'
    if not lines:
        lines = f'<p class="proof-note" data-slot="withdrawal-note">{WITHDRAWAL_LINE}</p>'
    links = ""
    if sources:  # R2-MEDICINE: a section with its heading (L5), as a full page's sections are
        items = "".join(f'<li><a class="source-link" href="{esc(link)}">{esc(_host(link))}</a></li>'
                        for link in sources)
        links = (f'<section class="section" id="sources" aria-labelledby="sources-title"><h2 id="sources-title">{W163}'
                 f'</h2><ul class="short-sources" id="short-sources">{items}</ul></section>')
    from moonlight import what_changed
    # Ticket R2-MEDICINE (rofecoxib boards): the standard frame. The head as a full page draws it, the withdrawal
    # lines as its summary, then the one action row (Print, Share, New search), then the sources.
    main = (f'<section id="results" class="results"><div id="found">{_top(row, False)}'
            f'<div id="withdrawn">{lines}</div>{disease_page.top_actions(True)}{links}</div></section>')
    feed_href, box = _change_box(row, family_ids)
    main = what_changed.place_box(main, box)
    head = _head(f"{row['name']} | {BRAND}", None, f"{SITE}/medicine/{row['slug']}", "noindex", share=True,
                 feed_href=feed_href)
    return _shell(head, main, release or record.get("release", ""), fingerprint, paper_url,
                  "<script>\n" + _PRINT_SCRIPT + "</script>\n" + disease_page.share_script()
                  + disease_page._umami_only())


# Ticket R2-MEDICINE: a withdrawn-only page's Print button (hidden until this runs, as on a full page).
_PRINT_SCRIPT = ('(function(){"use strict";var b=document.getElementById("print-page-top");if(!b)return;'
                 'b.hidden=false;b.addEventListener("click",function(){window.print()})})();\n')


def not_found_page(fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    """W131 and W132: a medicine approved for nothing, a brand name, or any name Moonlight does not have."""
    return disease_page._small_page(f"{W131} | {BRAND}", esc(W131), f'<p class="muted under-name">{esc(W132)}</p>',
                                    fingerprint, paper_url, release)


def gone_page(name: str, release: str, fingerprint: str = "", paper_url: str = "") -> str:
    """Ticket OT2 (MAIN 9). A medicine that had a page and has none in this release: its name and one
    line (W_OT2_GONE, UNSIGNED). A small page: noindex, and in no sitemap or index."""
    line = W_OT2_GONE.format(release=release or "current")
    heading = esc(name) if name else esc(line)
    body = f'<p class="muted under-name" data-slot="no-approval">{esc(line)}</p>' if name else ""
    return disease_page._small_page(f"{name or line} | {BRAND}", heading, body, fingerprint, paper_url, release)


def clash_page(choices: Sequence[Tuple[str, str]], fingerprint: str = "", paper_url: str = "",
               release: str = "") -> str:
    """The bare slug two medicines share lists both, as the disease clash page does."""
    items = "".join(f'<li><a href="/medicine/{esc(slug)}">{esc(name)}</a> <span class="fine muted">'
                    f'{esc(slug.rsplit("-", 1)[-1].upper())}</span></li>' for slug, name in choices)
    return disease_page._small_page(f"{disease_page.DID_YOU_MEAN} | {BRAND}", disease_page.DID_YOU_MEAN,
                                    f'<ul class="dym">{items}</ul>', fingerprint, paper_url, release)


def clues_answer(row: dict) -> dict:
    """/api/medicine-clues: the New clues tab's link rows, A to Z. No points: they belong to one
    disease and stay on its page. The catch ending is the engine's own, said once."""
    from moonlight import explain
    rows = [{"disease": _disease_shown(c),
             "slug": c["disease_slug"] if disease_may_link(c) else "",
             "proteins": [{"symbol": p.get("symbol"), "direction": p.get("direction")} for p in c["proteins"]]}
            for c in row.get("clues") or [] if c.get("disease_slug")]
    many = len(rows) > 1 or any(len(r["proteins"]) > 1 for r in rows)
    return {"rows": rows, "ending": explain.ENDING_MANY if many else explain.ENDING, "one_protein": one_protein(rows)}


def one_protein(rows: Sequence[dict]) -> Optional[dict]:
    """Ticket R2-MEDICINE (L4). {"symbol", "direction"} when every clue row goes through the same one protein, with
    one direction; then the tab says it once above the list. None otherwise (each row keeps its "through X")."""
    found = {(p.get("symbol"), p.get("direction")) for r in rows for p in r["proteins"]}
    if not rows or len(found) != 1 or any(len(r["proteins"]) != 1 for r in rows):
        return None
    symbol, direction = next(iter(found))
    return {"symbol": symbol, "direction": direction} if symbol else None


def row_for_tests(**given) -> dict:
    """A row shaped as medicines.sqlite holds one, for tests that draw a made-up medicine."""
    row = {"id": "CHEMBL1", "slug": "x", "name": "X", "forms": ["X"], "proteins": [], "diseases": {},
           "withdrawal": {}, "clues": [], "page": FULL, "extra": {}}
    row.update(given)
    row["extra"] = {"drug_type": None, "has_smiles": False, "boxed_warning_source": None,
                    "database_withdrawal": False, "withdrawn_details": [], "first_approved": None,
                    "protein_names": {}, "wide_groups": [], "corrections": 0, **row["extra"]}
    return row


SLUG = disease_page.SLUG
CHEMBL_ID = re.compile(r"(?i)chembl[0-9]{1,12}")
