"""Ticket P6. /disease/<slug>: the disease page, drawn on the server.

The contract is DISEASE_PAGE_REVIEW.md (D-1), section 10's P6 checklist, with
Kashish's decisions Q1 to Q4 all A. Like a printed page from a library shelf:
the page arrives already drawn, so it opens with no script and a search engine
can read it.

Where everything comes from:

    pages.sqlite (ticket P4)  one row per disease: its name, level, release,
                              the Approved and In trials parts of /api/clues,
                              the numbers and the top 25 proteins. Built in the
                              image from Moonlight's Open Targets copy, the
                              trials file and every hand list.
    the trials file           the Recruiting now panel and its 14-day rule,
                              worked out when the page is asked for (api.py
                              hands it in), never when the file was built.
    web/index.html            the live page's own CSS, header, safety line,
                              footer words, templates and script, read from that
                              file, so the server page looks and behaves as today.

What the server never writes (Q1 A): a New clue, a New clues number, or a
point. The New clues panel is empty and marked data-nosnippet; the browser
fills it from /api/clues, as today.

The drawing of the Approved and In trials tabs follows web/index.html's own
draw(), approvedCard(), card(), trialBoxCard() and ctgovOnlyCard(), part for
part, and tests/test_disease_page_p6.py checks the result against today's page
in a real browser. With the script on, the page's script draws the same tabs
again from /api/clues (the same answer the row was made from), adds the parts
only a script can work (Report, Print, the order switch, the country picker)
and fills New clues.

Nothing here asks Open Targets, Gemini or anyone else.
"""

import contextvars
import functools
import html
import json
import os
import pathlib
import re
import sqlite3
import string
import threading
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from moonlight import (clingen_dosage, clingen_validity, description_credits, medicine_action, medicine_names,
                       not_diseases, orphanet_facts, r2_style, site_chrome, trial_lines, what_changed)
from moonlight.engine import EVIDENCE_NAMES, EVIDENCE_START, without_hidden_description
from moonlight.label_line_page import CSS as LABEL_LINE_CSS, SUPPORTING_TITLE  # ticket SAFE8
from moonlight.label_line_page import has_lines, has_supporting, label_note, script_with_lines

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_FILE = HERE / "pages.sqlite"
FILE_ENV = "MOONLIGHT_PAGES_FILE"
PAGE_FILE = HERE.parent / "web" / "index.html"

SITE = "https://moonlightclues.com"  # the canonical address (ticket P6, item 5)
# Item 2. Every ?tab= and ?order= is its own address, and so its own copy in any
# cache: nothing here tells a cache to drop the query. Browsers ask again each
# time; a shared cache may keep a copy for 10 minutes (Recruiting now is worked
# out per request, and its 14-day rule moves by whole days).
CACHE_CONTROL = "public, max-age=0, s-maxage=600"

TABS = ("approved", "trials", "clues")
FIRST_TAB = "approved"
LISTED = "listed"


def serves_noindex(row: dict) -> bool:
    """Whether this disease page is served with noindex (ticket SEO1).

    A page is indexable only when its level is listed. The sitemap uses this
    same function, so a URL in the sitemap is never a page the site marks noindex.
    """
    return row.get("level") != LISTED


# Ticket R2-STYLE: the proteins list shows r2_style.STEP rows, then the shared "Show {k} more" (it replaces
# "Show more proteins", D-1 row 19).
TOP_PROTEINS = r2_style.STEP
# Ticket HOME4 (item 7): the trial boxes show r2_style.STEP cards, then the shared "Show {k} more" (it replaces
# "Show all {n}", tickets 2.T14, T14b, T8). web/index.html's script draws the same steps, and Recruiting now's rows.
RECRUITING_US = "United States"

# ---------------------------------------------------------------- words
# Live words, each copied from web/index.html (a test checks each is still there).
DISEASE_LINE = "What open research data says about medicines and this disease. Nothing here is medical advice."
APPROVED_WORDS = ("Already approved for this disease in at least one country, according to the database. "
                  "Nothing here says how well any of them works. Listed A to Z.")
OLD_ORDER_WORDS = " Listed A to Z."
DOCTOR_LINE = "Talk to your doctor before changing any medicine."
CAUTION_LINE = "Never start, stop or change any medicine without a doctor."
APPROVED_EMPTY = ("The database lists no approved medicine under this exact name. That does not mean there is "
                  "none. Ask a doctor.")
NARROWER_TITLE = "Approved for a narrower disease"
WIDER_TITLE = "Approved for a wider group"
NO_REGULATOR_TITLE = "The database lists these as approved, but gives no regulator record for them."
WRONG_TITLE = "The database lists these as approved for this disease. They look like mistakes."
TAP_OPEN, TAP_CLOSE = "Tap to open", "Tap to close"
ORDER_NOTE = "Newest approvals are listed first. Newer does not mean better."
ORDER_NEWEST, ORDER_AZ = "Newest approval first", "A to Z"
FIRST_APPROVED = "First approved: {year} ({region})"
TRIALS_HEADING = "Already being studied for this disease"
TRIALS_WORDS = ("Medicines being tested for this disease. A separate research category, not a prediction of "
                "effectiveness. Not every trial is listed.")
FINISHED_NOTE = "'Finished' means the trial ended. It does not mean the medicine worked."
NOT_STUDIED = "No medicine in this data is being studied for this disease."
MORE_TRIALS_TITLE = "More medicines in trials for this disease. They do not act on one of the 25 proteins."
NEW_TRIALS_TITLE = ("New medicines being tested for this disease. The database records no approval for them "
                    "for any disease.")
CTGOV_ONLY_TITLE = "Medicines found only on ClinicalTrials.gov"
TRIAL_ROWS_HEAD = "Trials for this disease, newest first"
NO_DETAILS = "No trial details were found on ClinicalTrials.gov."
NO_SOURCE = "The database gives no source link for this medicine."
NO_STUDY = "No study of this disease was found for this medicine."
NO_PATH = ("This medicine does not act on one of the 25 proteins most linked to this disease, so no path is "
           "shown.")
MACHINE = " work as one."
W212 = "Medicines left out of this page"  # Kashish, decision 6 A, 3 Dec
LEFT_OUT_TITLE = W212
LEFT_OUT_WORDS = "Counts only. No medicine names are displayed here."
W213 = "No test in people yet for this disease"
W214_ONE, W214 = "1 record in the database", "{n} records in the database"
NOT_APPROVED_ANYWHERE, UNCLEAR_LINK = "Not approved anywhere", W213
NEW_SEARCH = "New search"
CARD_HELP = "How to read a card"
PRINT = "Print this page"
# Ticket SHARE1. New public words, UNSIGNED: Kashish signs them before they go live.
SHARE = "Share"
LINK_COPIED = "Link copied"
SHOW_MORE = "Show more"
ALSO_CALLED = "Also called: "
DESCRIPTION_SOURCE = "Source: Open Targets"
TAB_NAMES = {"approved": "Approved", "trials": "In trials", "clues": "New clues"}
TABS_LABEL = "Kinds of medicine for this disease"
PROBLEM = "Moonlight could not get the data."
PROBLEM_TEXT = "Please try again in a moment. Nothing is wrong with what you typed."
DID_YOU_MEAN = "Did you mean:"
RELEASE_LINE = site_chrome.RELEASE_LINE  # W35, ticket HP-1: the footer is drawn in site_chrome.py
TRIALS_CHECKED = "Trial details checked {date}."
RECRUITING_CAUTION = "Not every trial is listed. This is not advice to join one."
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December")
THE_COUNTRIES = ("United States", "United Kingdom", "Netherlands", "Philippines")

# D-P words (PAGE_DESIGN.md section 10) that D-1 uses as proposed. Unsigned.
W41 = "On this page"
W50 = ("How we know:", " from the Open Targets Platform {release}, read {read}, and ClinicalTrials.gov, checked "
       "{checked}. Each fact below names its source.")
W51 = "Hand corrections on this page: {n}."
W96 = "Strongest link first. Showing {k} of {n}. Source: Open Targets."
W104 = "Diseases"
W105 = "Proteins most linked to it"
W106 = "Disease"
W107 = "medicines approved for it"
W108 = "medicines in trials for it"
W109 = "proteins linked to it"
# Ticket G15: the same three tile words when the count is 1. Unsigned: Kashish signs them on her sheet.
W107_ONE = "medicine approved for it"
W108_ONE = "medicine in trials for it"
W109_ONE = "protein linked to it"
W121 = "approved for a wider group"
W137 = "{name}: approved medicines and clinical trials"
W138 = ("{n} medicines approved for {name} and {t} in trials, according to Open Targets and ClinicalTrials.gov. "
        "Not medical advice.")
# D-1 words W200 to W208 (DISEASE_PAGE_REVIEW.md section 11). Unsigned: they
# need Kashish's signature before the redirect switch goes on.
W201 = "Moonlight has no page for this disease."
W202 = "Moonlight has little of its own to say about {name}, so this page is not listed on search engines."
# Ticket LIST1 (MAIN 9, 6 Dec). W202's place on an unlisted page of moonlight/not_diseases.json only;
# kind is "process", "trait" or "label". UNSIGNED words: on Kashish's sheet with the three search tags.
W_LIST1 = "{name} is a {kind} in the research data, not a disease, so Moonlight does not list it with the diseases."
W203 = "No medicine is listed as approved for this exact name in Open Targets."
W203_WIDER = " {w} approved for a wider group,"
W203_END = " {t} in trials. Not medical advice."
# Ticket SEO2. A listed page with nothing on the main Approved list. UNSIGNED: Kashish signs
# before these go live. The red box and the no-regulator box stay on W209.
W203_TRIALS = "{t} medicines in trials for {name}."  # UNSIGNED
W203_TRIALS_ONE = "1 medicine in trials for {name}."  # UNSIGNED
W203_NAMED = "No medicine is listed as approved for {name} in Open Targets."  # UNSIGNED
W203_WIDER_STOP = " {w} approved for a wider group."  # UNSIGNED
W203_ADVICE = " Not medical advice."  # UNSIGNED
W204 = ("1 medicine approved for {name} and {t} in trials, according to Open Targets and ClinicalTrials.gov. "
        "Not medical advice.")
W205 = "{name}: medicines in clinical trials"
# Ticket SEO4 (Shreshth, 13 Dec 2026). Listed disease meta descriptions: one sentence from A/T/R on the page.
SEO4_A_T_R = "Explore medicines approved for {name}, medicines in clinical trials, and trials recruiting now."
SEO4_A_T = "Explore medicines approved for {name}, and medicines in clinical trials."
SEO4_A_R = "Explore medicines approved for {name}, and trials recruiting now."
SEO4_A = "Explore the medicines approved for {name}."
SEO4_T_R = "Explore medicines in clinical trials for {name}, and trials recruiting now."
SEO4_T = "Explore medicines in clinical trials for {name}."
SEO4_R = "Explore trials recruiting now for {name}."
SEO4_NONE = "Explore research leads for {name}, from public data."
# Ticket TITLE5 (signed Shreshth 2026-12-17, log L27 to L33). A listed page with trials recruiting now says so in its title,
# and its search description gives the page's own numbers.
L27_TITLE = "{name}: approved medicines, trials recruiting now"
L28_TITLE = "{name}: clinical trials recruiting now"
L29_SOME = "{r} trials recruiting now for {name}."
L30_ONE = "1 trial recruiting now for {name}."
L31_APPROVED = "Approved medicines: {n}."
L32_TRIALS = "Medicines in trials: {t}."
L33_SOURCES = "From Open Targets and ClinicalTrials.gov."
# Ticket FIRST1. The line above the tabs on a page that opens on In trials. UNSIGNED: goes into the next
# blog post. The ticket's words, word for word.
W_FIRST1 = ("No medicine is listed as approved for this exact name in Open Targets. "
            "{t} medicines are in trials for it.")  # UNSIGNED
W_FIRST1_ONE = ("No medicine is listed as approved for this exact name in Open Targets. "
                "1 medicine is in trials for it.")  # UNSIGNED
# Ticket D2-I. A listed page with nothing on its main Approved list and a card in the red or the
# no-regulator box: W203's "No medicine is listed as approved" would be untrue there, so it had no
# description. These words claim nothing about approvals. Signed by Kashish on 4 Dec 2026.
W209 = ("{t} medicines in trials for {name}, according to Open Targets and ClinicalTrials.gov. "
        "Not medical advice.")
W209_ONE = ("1 medicine in trials for {name}, according to Open Targets and ClinicalTrials.gov. "
            "Not medical advice.")
W206 = "New clues are worked out in your browser. Scripts are turned off here, so they cannot be shown."
W207 = "Breadcrumb"
W208 = ("How we know:", " from the Open Targets Platform {release}, read {read}. Each fact below names its source.")

BRAND = "Moonlight"

# ------------------------------------------------------- the live page's parts


def _one(pattern: str, text: str) -> str:
    found = re.search(pattern, text, re.S)
    if not found:
        raise RuntimeError(f"web/index.html has no part matching {pattern[:50]!r}")
    return found.group(1)


def share_button(button_id: str) -> str:
    """Ticket SHARE1. Beside Print, the same ghost button. Hidden until the page script runs."""
    return f'<button class="ghost-btn" type="button" id="{button_id}" hidden>{SHARE}</button>'


def top_actions(print_hidden: bool = False) -> str:
    """UI2: Print this page and New search, directly under the title block. Ticket R2-STYLE: the only row (the
    foot row is gone), the same bordered buttons at every width (r2_style.CSS).
    Its Print button has its own id (ids are never repeated); the page's one print handler serves both.
    Ticket SHARE1: Share sits in that row, beside Print."""
    hide = " hidden" if print_hidden else ""
    return (f'<div class="page-actions top-actions"><p class="print-line"><button class="ghost-btn" type="button" '
            f'id="print-page-top"{hide}>{PRINT}</button></p>{share_button("share-page-top")}'
            f'<a class="ghost-btn new-search" href="/">{NEW_SEARCH}</a></div>')


# Ticket SHARE1. On the three pages that draw Share. A short label still keeps a 44 px by 44 px tap.
# Up to 540 px the row uses DA14b's wrap (its own row under the crumbs). Three labels do not fit
# beside the crumbs, where two did down to 341 px. The crumb line keeps 44 px under it, the room
# a medicine page already keeps at 340 px, so the kind label starts below that row.
SHARE_CSS = (
    "#share-page,#share-page-top,#share-page-foot{display:inline-flex;align-items:center;justify-content:flex-start;"
    "box-sizing:border-box;min-width:44px;min-height:44px}"
    "@media(max-width:540px){"
    ".page-actions.top-actions,#found>.page-actions.top{top:48px;right:auto;left:0}"
    "body:has(.top-actions) .crumbs,"
    "body:has(#page-actions .ghost-btn):has(.prot-head) .crumbs{margin-bottom:44px}"
    "}"
)

_SHARE_JS = r"""
function address(){
  var link=document.querySelector('link[rel="canonical"]');
  if(!link)return"";
  var raw=link.getAttribute("href")||"";
  if(!raw)return"";
  try{
    var url=new URL(raw,document.baseURI);
    url.search="";
    url.hash="";
    return url.href;
  }catch(err){return""}
}
function copy(url,button){
  var clip=navigator.clipboard;
  if(!clip||typeof clip.writeText!=="function")return;
  clip.writeText(url).then(function(){
    button.textContent=COPIED;
    window.setTimeout(function(){button.textContent=WORD;},2000);
  },function(){});
}
function share(){
  var button=this,url=address();
  if(!url)return;
  var payload={title:document.title,url:url};
  if(typeof navigator.share==="function"){
    try{
      var pending=navigator.share(payload);
      if(pending&&typeof pending.catch==="function")pending.catch(function(){});
    }catch(err){}
    return;
  }
  copy(url,button);
}
var nodes=document.querySelectorAll("#share-page,#share-page-top,#share-page-foot");
for(var i=0;i<nodes.length;i++){nodes[i].hidden=false;nodes[i].addEventListener("click",share);}
"""


def share_script() -> str:
    """Ticket SHARE1. Shows Share, then shares the canonical address or copies it.
    Nothing is sent to Moonlight or anywhere else. No outside script."""
    words = f"var WORD={json.dumps(SHARE)},COPIED={json.dumps(LINK_COPIED)};\n"
    return "<script>\n(function(){\n\"use strict\";\n" + words + _SHARE_JS + "})();\n</script>\n"


# Ticket GROUP1 (signed Shreshth 2026-12-15): the words on the up and down badges of the disease, medicine and
# protein pages. Since ticket EXP1c-home (Kashish, 15 Dec 2026) web/index.html says them itself, so the home page's
# search results say them too; these pages read them from there and check they are there.
TURNS = {"up": "Turns it up", "down": "Turns it down"}


def _turns_words(page: str) -> str:
    """web/index.html, checked to carry GROUP1's words: the up and down badges end in TURNS, and the note its script
    writes under a card's proteins that work as one ends in MACHINE. A page without them stops here, never shows
    the old words."""
    if page.count(" + " + json.dumps(MACHINE) + ";") != 1:
        raise RuntimeError("web/index.html's script has no note on proteins that work as one with GROUP1's words")
    for kind, words in TURNS.items():
        if not re.search(rf'<template id="direction-{kind}">.*?</svg>{re.escape(words)}</span></template>', page,
                         flags=re.S):
            raise RuntimeError(f"web/index.html has no direction-{kind} badge with GROUP1's words")
    return page


def live_parts() -> Dict[str, str]:
    """The pieces of web/index.html this page reuses, read once."""
    page = _turns_words(PAGE_FILE.read_text(encoding="utf-8"))
    parts = {
        "style": _one(r"<style>(.*?)</style>", page),
        "night": _one(r"(<!-- night:start -->.*?<!-- night:end -->)", page),  # NV1
        "font": _one(r'(<link rel="preload" href="/fonts/[^"]+"[^>]*>)', page),
        "safety": _one(r'(<aside class="safety-band"><div class="safety" data-slot="safety-line".*?</span></div></div></aside>)', page),
        "clue_panel": _one(r'<section class="panel" data-slot="new-clues" id="panel-clues"[^>]*>(.*?)</section>', page),
        "loading": _one(r'<div id="loading"[^>]*>(.*?)\n    </div>', page),
        "register": _one(r'(<section id="register".*?</section>)', page),
        "tail": _one(r"(<!-- One medicine card\..*?)</body>", page),
        "warning_svg": _one(r'<p class="wrong-warning"[^>]*>(<svg.*?</svg>)', page),
        "recruiting_head": _one(r'(<div class="r-bar">.*?</div>)<span class="r-number"', page),
        "safety_svg": "",
    }
    for kind in ("up", "down", "mixed", "unknown"):
        parts["direction-" + kind] = _one(rf'<template id="direction-{kind}">(.*?)</template>', page)
    return parts


# The new parts' CSS (D-1 mockups, docs/disease_review/*.html). Everything else
# is the live page's own CSS.
NEW_CSS = """
/* ---- Ticket P6: the server-drawn disease page (D-1). Only the new parts. ---- */
body[data-page="disease"] .main{padding-top:0}
body[data-page="disease"] .results{margin-top:0}
#found{position:relative}
.crumbs{font-size:12px;color:var(--muted);padding:4px 0 0;display:flex;flex-wrap:wrap;gap:0 6px;align-items:center;list-style:none;margin:0}
.crumbs li{display:flex;align-items:center;gap:6px}
.crumbs li:last-child{flex-basis:100%;margin-top:-8px;line-height:1.4}
@media(min-width:760px){.crumbs li:last-child{flex-basis:auto;margin-top:0}}
.crumbs a{color:var(--muted);display:inline-flex;align-items:center;min-height:44px}
.g{display:inline-block;width:14px;height:14px;flex:none;color:var(--teal)}
.kind{display:inline-flex;align-items:center;gap:7px;font-size:11px;font-weight:750;text-transform:uppercase;letter-spacing:.13em;color:#267776;margin:6px 0 0}
.unlisted{background:var(--slate);border:1px solid var(--line);border-radius:9px;padding:10px 13px;font-size:13px;line-height:1.5;margin:12px 0 0}
.how{display:flex;gap:9px;align-items:flex-start;background:var(--paper);border:1px solid var(--line);border-radius:11px;padding:10px 12px;font-size:12.5px;line-height:1.5;margin:40px 0 0}
.how svg{flex:none;margin-top:2px;color:var(--teal)}
.how b{font-weight:750}
.how p{margin:0}.how p+p{margin-top:2px}
.how a{display:inline-flex;align-items:center;min-height:44px;color:#287D7C}
.tiles{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:16px 0 0}
.tiles.four{grid-template-columns:repeat(2,minmax(0,1fr))}
.tile{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:10px 12px;text-decoration:none;color:var(--navy);min-height:64px;display:flex;flex-direction:column}
.tile .num{font-family:"Space Grotesk",system-ui,sans-serif;font-size:24px;font-weight:700;letter-spacing:0;line-height:1.1}
.tile .lab{font-size:12px;color:var(--muted);line-height:1.35}
@media(hover:hover){a.tile:hover{border-color:var(--teal)}}
a.tile:active{background:var(--mist)}
a.tab{text-decoration:none;display:flex;align-items:center;justify-content:center;gap:4px;box-sizing:border-box}
.tabs{scroll-margin-top:64px}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
#proteins{scroll-margin-top:64px}
.plist{background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);box-shadow:0 4px 13px #101F3107;overflow:hidden}
.prow{padding:13px 16px;border-top:1px solid var(--line)}
.prow:first-child{border-top:0}
.pname{display:grid;grid-template-columns:12px minmax(0,1fr);align-items:center;gap:1px 8px;margin:0}
.pname .g{width:12px;height:12px}
.pname .full{grid-column:2}
.pname b{font-weight:750;font-size:15px}
.pname .full{font-size:12px;color:var(--muted);line-height:1.35}
.prow .protein-evidence{margin:5px 0 0}
details.more-proteins{margin-top:12px}
details.more-proteins summary{list-style:none;display:flex;align-items:center;justify-content:center;min-height:44px;padding:9px 12px;border:1px solid #287D7C;border-radius:9px;background:#fff;color:#287D7C;font-size:14px;font-weight:700;cursor:pointer}
details.more-proteins summary::-webkit-details-marker{display:none}
details.more-proteins[open] summary{margin-bottom:12px}
a.ghost-btn.new-search{display:inline-flex;align-items:center;min-height:44px;box-sizing:border-box}
.dym{list-style:none;margin:8px 0 0;padding:0}
.dym a{display:inline-flex;align-items:center;min-height:44px}
.toc{display:none}
.toc-label{font-size:11px;font-weight:750;text-transform:uppercase;letter-spacing:.1em;color:var(--muted);margin:0 0 4px}
.toc ul{list-style:none;margin:0;padding:0}
.toc a{display:flex;align-items:center;min-height:44px;font-size:13px;color:var(--navy);text-decoration:none}
.toc a:hover{color:#287D7C}
.toc a.clue .star{width:11px;height:11px;flex:none;margin-right:7px;fill:var(--gold);stroke:var(--navy);stroke-width:1.3;stroke-linejoin:round}
@media(min-width:760px){.tiles.four{grid-template-columns:repeat(4,minmax(0,1fr))}}
/* ---- Ticket D2-B: layout (DISEASE_PAGE_POLISH.md fixes 2.1 to 2.6, Kashish's decision 2 A). ---- */
/* 2.1 The New clues tab: facts on the left, ideas on the right behind a thin line. A small star,
   and navy when open where the fact tabs turn teal. No dashes, no new words, three tabs. */
.tab-name{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
.tab .star{width:13px;height:13px;flex:none;fill:var(--gold);stroke:var(--navy);stroke-width:1.3;stroke-linejoin:round}
.tab.clue{position:relative;margin-left:9px}
.tab.clue::before{content:"";position:absolute;left:-7px;top:7px;bottom:7px;width:1px;background:var(--line)}
.tab.clue[aria-selected="true"],.tab.clue.on{background:var(--navy);color:#fff}
.tab.clue[aria-selected="true"] .star,.tab.clue.on .star{stroke:var(--gold)}
@media(max-width:540px){
  /* Every tab puts its number under its name, so no tab ever wraps by itself. */
  a.tab{flex-direction:column;gap:1px;min-height:52px;padding:7px 2px}
  .tab-count{font-size:12px}
}
/* 2.2 and 2.5 Order and rhythm: name, the line under the name, description, tiles, tabs.
   One step of 16 px between blocks in the top part, 40 px before each section. */
#found>.under-name{margin:0 0 16px}
body[data-page="disease"] .about{margin:0}
body[data-page="disease"] .unlisted{margin:16px 0 0}
body[data-page="disease"] .tabs{margin-top:16px}
#first-tab-line{margin:16px 0 0}/* FIRST1: 16 px above the line, no box; the tabs keep their 16 px below it */
body[data-page="disease"] .section{margin-top:40px}
/* 2.3 The description: "Show more" and its source share one row. */
.about-foot{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:0 12px}
.about-foot .about-more{margin:0}
.about-foot .about-source{margin:0}
@media(max-width:540px){
  /* On a phone the description folds at 3 lines and "Also called" waits behind "Show more". */
  body[data-page="disease"] .about{--about-lines:3}
  body[data-page="disease"] .about.described:not(.open) .also-called{display:none}
  /* The last crumb repeats the heading right under it: kept for screen readers only. */
  .crumbs li:last-child{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;margin:0}
  .crumbs li:nth-last-child(2) .sep{display:none}
}
/* Print waits at the page's foot, beside New search. */
.page-actions .print-line{margin:0;display:flex}
.page-actions .print-line .ghost-btn{flex:1}
/* AF3: the button and the link of a pair draw the same underline wherever one shows: explicit, never "auto" on one and 3 px on the other. */
.page-actions .ghost-btn{text-decoration-thickness:1px;text-underline-offset:3px}
/* UI2: the same pair again, right under the title block: bordered buttons from 541 px, the same as the foot's. */
.page-actions.top-actions{margin:16px 0 0}
.page-actions.top-actions .ghost-btn{box-sizing:border-box;min-height:44px}
/* UI2, MAIN 8: on a phone (540 px and below) the pair is two small text links on the crumb line's own right
   side: no box, no height of their own (the page keeps its room, so the tiles do not move). Each link has a
   44 px tap area made of padding (18 px line + 13 px above and below), not of height. */
@media(max-width:540px){
  .page-actions.top-actions{position:absolute;top:4px;right:0;margin:0;gap:14px;flex-direction:row;flex-wrap:nowrap;z-index:1}
  .page-actions.top-actions .print-line{display:block}
  .page-actions.top-actions .ghost-btn{display:block;min-height:0;height:auto;padding:13px 2px;border:0;border-radius:0;background:none;
    font:inherit;font-size:12px;line-height:18px;font-weight:700;color:var(--teal-text,#287D7C);text-decoration:underline;
    text-decoration-thickness:1px;text-underline-offset:3px;cursor:pointer}
}
/* DA14b item 2: at 340 px and below the pair no longer fits beside the crumbs ("MediciPrint this page" at 320). It wraps
   onto its own row under the crumb line, at the left edge, and the room it needs is added under the crumbs (12 px on a
   disease page, 44 px on a medicine page, where the label sits right under the crumbs). Same words, same size, same 44 px tap areas. */
@media(max-width:340px){
  .page-actions.top-actions{top:48px;right:auto;left:0}
  body:has(.top-actions) .crumbs{margin-bottom:12px}
  body:has(.top-actions .ghost-btn):has(.med-head) .crumbs{margin-bottom:44px}  /* a medicine page's "MEDICINE" label sits right under the crumbs */
}
@media print{.page-actions{display:none!important}}
/* 2.4 Proteins on a wide screen: the name on the left, "Linked to this disease by" on the right. */
@media(min-width:760px){
  .prow{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:4px 24px;align-items:start}
  .prow .protein-evidence{margin:1px 0 0}
}
/* 2.6 An empty In trials tab looks like an empty Approved tab: the same box, the same type. */
#studied-note:not(:empty){border:1px solid var(--line);background:var(--paper);border-radius:12px;padding:17px;font-family:"Space Grotesk",system-ui,-apple-system,"Segoe UI",sans-serif;font-size:19px;font-weight:700;line-height:1.2;letter-spacing:-.035em;color:var(--navy)}
@media(min-width:1100px){
  body[data-page="disease"]:has(.toc-rail) .results{position:relative;left:128px}  /* DS1: only a page with a rail */
  .toc-rail{position:absolute;top:0;bottom:0;left:-256px;width:200px}
  .toc{display:block;position:sticky;top:64px;padding-top:58px}
}
"""

# Ticket DA2 (DA1 layout). No new public words. Homepage, header and footer are untouched.
DA2_CSS = """
/* Ticket DA2. */
.path-keep{display:inline-flex;align-items:center;gap:6px;max-width:100%}
.path-arrow{color:var(--teal-text)}
.direction{border:none;background:none;border-radius:0}
body[data-page=changes] .about-text{margin:0 0 8px}
@media(min-width:541px){
  body[data-kind="protein"] #found{display:flex;flex-direction:column}
  body[data-kind="protein"] #found>#breadcrumb{order:-4}
  body[data-kind="protein"] #found>.prot-head{order:-3}
  body[data-kind="protein"] #found>#uniprot-id{order:-2}
  body[data-kind="protein"] #found>#page-actions{order:-1}
}
"""
NEW_CSS += DA2_CSS
DA2_LINK_CSS = (
    '.card h3[data-slot="medicine-name"] a{display:inline-flex;align-items:center;'
    "min-height:44px;min-width:44px;margin:-8px 0;box-sizing:border-box}"
)
DA2_PROTEIN_LINK_CSS = (
    ".pname b a{display:inline-flex;align-items:center;justify-content:center;"
    "min-height:44px;min-width:44px;margin:-12px -6px;padding:0 6px;box-sizing:border-box}"
)
DA2_SCRIPT = """<script>
(function(){
function keep(path){
  var n=path.firstElementChild;
  while(n){
    var next=n.nextElementSibling;
    if(n.classList.contains("path-arrow")&&next&&next.classList.contains("path-node")){
      var wrap=document.createElement("span");
      wrap.className="path-keep";
      path.insertBefore(wrap,n);
      wrap.appendChild(n);
      wrap.appendChild(next);
      n=wrap.nextElementSibling;
    }else n=next;
  }
}
function all(){document.querySelectorAll(".path").forEach(keep)}
all();
var found=document.getElementById("found");
if(found&&window.MutationObserver)new MutationObserver(all).observe(found,{childList:true,subtree:true});
})();
</script>
"""

# Item 3 and D-1 section 9: with no script, nothing that needs one is drawn,
# folded words are shown whole, and the cards a "Show all" button would show are shown.
NOSCRIPT_CSS = (".print-line,.order-switch,.r-controls,.show-all,.report-row,#about-more{display:none!important}"
                ".about .about-text,.about .also-called{display:block!important;-webkit-line-clamp:none!important;"
                "line-clamp:none!important;overflow:visible!important}"
                "#more-trials-cards>.card[hidden],#new-trials-cards>.card[hidden],"
                "#ctgov-only-cards>.card[hidden]{display:block!important}")

DISEASE_GLYPH = ('<svg class="g" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="5.6" fill="none" '
                 'stroke="currentColor" stroke-width="2"></circle><circle cx="8" cy="8" r="1.8" '
                 'fill="currentColor"></circle></svg>')
PROTEIN_GLYPH = ('<svg class="g" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.6 13.6 4.8v6.4L8 14.4 2.4 '
                 '11.2V4.8z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"></path></svg>')
HOW_GLYPH = ('<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" '
             'fill="none" stroke="currentColor" stroke-width="2"></circle><path d="m16 16 5 5" stroke="currentColor" '
             'stroke-width="2"></path></svg>')

# Ticket D2-B, Kashish's decision 2 A (3 Dec): the New clues tab and its "On this page" link carry a small
# four-point star, gold with a navy edge (the gold of the dot after "Moonlight"). A picture only: no words.
STAR = ('<svg class="star" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.2 9.9 6.1 14.8 8 9.9 9.9 8 14.8 '
        '6.1 9.9 1.2 8 6.1 6.1z"></path></svg>')

def esc(text) -> str:
    return html.escape("" if text is None else str(text), quote=True)


def capital(text: str) -> str:
    """web/index.html's capital(): the first letter made a capital."""
    return text[:1].upper() + text[1:] if text else text


DISPLAY_NAMES_FILE = pathlib.Path(__file__).resolve().parent / "display_names.json"


@functools.lru_cache(maxsize=1)
def _display_names() -> Dict[str, str]:
    """id -> the name the page shows, from display_names.json. Missing file: no rows."""
    if not DISPLAY_NAMES_FILE.is_file():
        return {}
    data = json.loads(DISPLAY_NAMES_FILE.read_text(encoding="utf-8"))
    found = {}
    for row in data["names"]:
        if not {"id", "name", "signed"} <= set(row) or not isinstance(row["signed"], bool):
            raise ValueError(f"{DISPLAY_NAMES_FILE.name}: each row needs id, name and signed")
        if not str(row["id"]).strip() or not str(row["name"]).strip():
            raise ValueError(f"{DISPLAY_NAMES_FILE.name}: a row needs an id and a name")
        found[row["id"]] = row["name"]
    return found


def display_name(disease_id: str, database_name: str) -> str:
    """The name a disease page, a medicine or protein list, the title and the A to Z list show.

    A row in display_names.json replaces Open Targets' name. With no row, the
    first letter is made a capital: that is how the multiple sclerosis page
    shows "Multiple sclerosis". A row with signed false is UNSIGNED (on
    Kashish's sheet, next to any KEPT name for the same id in names.json) and
    is still shown. The page address does not change.
    """
    override = _display_names().get(disease_id or "")
    return override if override else capital(database_name)


def display_or_stored(disease_id: str, database_name: str) -> str:
    """The display-names row when this disease has one, otherwise the stored name.

    The stored letters stay as they are: a medicine page's description and
    /api/search already keep them, and the capital first letter is not added
    here. A list that already capitalises uses display_name instead.
    """
    override = _display_names().get(disease_id or "")
    return override if override else (database_name or "")


def num(n: int) -> str:
    """toLocaleString("en-US")."""
    return f"{n:,}"


def listed(words: Sequence[str]) -> str:
    words = list(words)
    if len(words) < 2:
        return "".join(words)
    return ", ".join(words[:-1]) + " and " + words[-1]


def day_words(iso: str) -> str:
    """"2026-11-30" -> "30 November 2026" (the page's dateWords); "" when unreadable."""
    found = re.match(r"(\d{4})-(\d{2})-(\d{2})", iso or "")
    if not found or not 1 <= int(found.group(2)) <= 12:
        return ""
    return f"{int(found.group(3))} {MONTHS[int(found.group(2)) - 1]} {found.group(1)}"


def short_day(iso: str) -> str:
    """"2026-11-30..." -> "30 Nov 2026", the How we know box's dates (D-1 mockups)."""
    long = day_words(iso)
    if not long:
        return ""
    d, month, year = long.split(" ")
    return f"{d} {month[:3]} {year}"


# ------------------------------------------------------------------ the file

class Pages:
    """pages.sqlite, opened read-only, once. Rows are read by slug or id."""

    def __init__(self, con: sqlite3.Connection, path: pathlib.Path):
        self._con = con
        self._lock = threading.Lock()
        self.path = path
        self.record = dict(self._all("select key, value from build"))

    @classmethod
    def open(cls, path: Optional[pathlib.Path] = None) -> Optional["Pages"]:
        """None when the file is missing or cannot be read: then no /disease/ page exists."""
        path = pathlib.Path(path or os.environ.get(FILE_ENV) or DEFAULT_FILE)
        if not path.is_file():
            return None
        try:
            con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False)
            con.row_factory = sqlite3.Row
            con.execute("select id from page limit 1").fetchall()
            return cls(con, path)
        except sqlite3.Error:
            return None

    def _all(self, sql: str, args: Sequence = ()) -> List[sqlite3.Row]:
        with self._lock:
            return self._con.execute(sql, args).fetchall()

    def by_slug(self, slug: str) -> Optional[dict]:
        rows = self._all("select * from page where slug = ?", (slug,))
        return _row(rows[0]) if rows else None

    def has_id(self, disease_id: str) -> bool:
        return bool(self._all("select 1 from page where id = ?", (disease_id,)))

    def listed_ids(self, ids: Iterable[str]) -> set:
        """Ticket SR1. The ids among these whose page is listed."""
        wanted = list(dict.fromkeys(ids))
        if not wanted:
            return set()
        marks = ",".join("?" * len(wanted))
        return {row["id"] for row in self._all(f"select id from page where level = ? and id in ({marks})",
                                               (LISTED, *wanted))}

    def names_of(self, ids: Iterable[str]) -> Dict[str, str]:
        """Ticket OLD1. id -> the page's own stored name (Open Targets' name, as written), for these ids."""
        wanted = list(dict.fromkeys(ids))
        if not wanted:
            return {}
        marks = ",".join("?" * len(wanted))
        return {row["id"]: row["name"] for row in self._all(f"select id, name from page where id in ({marks})",
                                                            tuple(wanted))}

    def slug_of(self, disease_id: str) -> Optional[str]:
        rows = self._all("select slug from page where id = ?", (disease_id,))
        return rows[0]["slug"] if rows else None

    def clash(self, bare: str) -> List[Tuple[str, str]]:
        """(slug, name) of each page whose slug is this bare slug plus its clash
        tail (build_addresses.clash_tails: -<prefix> or -<prefix>-<number>),
        when two or more share it. Otherwise []."""
        found = []
        pattern = bare.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "-%"
        for row in self._all("select id, slug, name from page where slug like ? escape '\\'", (pattern,)):
            prefix, _, number = row["id"].partition("_")
            tail = row["slug"][len(bare):]
            if tail in ("-" + prefix.lower(), f"-{prefix.lower()}-{number.lower()}"):
                found.append((row["slug"], row["name"]))
        return sorted(found) if len(found) >= 2 else []


def _row(row: sqlite3.Row) -> dict:
    found = dict(row)
    found["facts"] = json.loads(found["facts"])
    found["proteins"] = json.loads(found["proteins"])
    return found


# ------------------------------------------------------------------- cards

def _hidden(flag: bool) -> str:
    return " hidden" if flag else ""


def _study_phase_words(tokens) -> str:
    found = []
    for token in tokens if isinstance(tokens, list) else []:
        hit = re.fullmatch(r"(EARLY_)?PHASE_?(\d)", str(token))
        if hit:
            found.append((bool(hit.group(1)), hit.group(2)))
    if found and not any(early for early, _ in found):
        return "Phase " + "/".join(n for _, n in found)
    return " / ".join(("Early " if early else "") + "Phase " + n for early, n in found)


def _phase_and_started(tokens, year, checked: Optional[str] = None, status: str = "") -> str:
    """Ticket FIXR (V25): "Starts {year}" (trials_page.STARTS, L26) for a trial that has not started by the register's
    read date (checked), or that is Not yet recruiting; "Started {year}" otherwise, as web/index.html says it."""
    from moonlight import trials_page  # late: trials_page reads this module
    parts = [_study_phase_words(tokens)]
    if isinstance(year, int) and not isinstance(year, bool):
        later = trials_page.starts_later(year, checked if isinstance(checked, str) else None, str(status or ""))
        parts.append(trials_page.STARTS.format(year=year) if later else f"Started {year}")
    return " · ".join(p for p in parts if p)


def _shown_studies(card: dict) -> list:
    return card["studies"][:3] if isinstance(card.get("studies"), list) else []


# Ticket INT1. The sponsor and reason lines of the page being drawn (trial_lines.for_page); {} for none.
_TRIAL_LINES: "contextvars.ContextVar[trial_lines.Lines]" = contextvars.ContextVar("trial_lines", default={})
# Ticket MED1. The page's verb facts, or None when no Open Targets copy is open (cards stay as today).
_MED1: "contextvars.ContextVar[Optional[dict]]" = contextvars.ContextVar("med1", default=None)


def _study_row(trial: dict, checked: Optional[str] = None, closing: bool = False) -> str:
    tag = "a" if trial.get("url") else "span"
    href = f' href="{esc(trial["url"])}"' if trial.get("url") else ""
    phase = _phase_and_started(trial.get("phases"), trial.get("start_year"), checked, trial.get("status") or "")
    stage = f'<span class="phase-t">{esc(phase)}</span>' if phase else ""
    line = " · ".join(str(trial[k]) for k in ("status", "end", "role") if trial.get(k))
    return (f'<li><{tag} class="study-row"{href}><span class="sr1"><span class="nct">{esc(trial.get("nct_id"))}'
            f'</span>{stage}</span><span class="sr2">{esc(line)}</span>'
            f'{trial_lines.row_html(trial, _TRIAL_LINES.get(), closing)}</{tag}></li>')


def _studies_holder(card: dict, no_study_shown: bool) -> str:
    """fillStudies, then finishStudies."""
    rows = _shown_studies(card)
    if rows:
        more = ""
        if (card.get("study_total") or 0) > 3 and card.get("studies_url"):
            more = (f'<a class="all-studies" href="{esc(card["studies_url"])}">All {esc(card["study_total"])} '
                    f'trials on ClinicalTrials.gov</a>')
        last = trial_lines.last_with_reason(rows, _TRIAL_LINES.get())
        return (f'<div data-slot="studies"><p class="card-subhead">{TRIAL_ROWS_HEAD}</p><ul class="studies">'
                + "".join(_study_row(t, card.get("trials_checked"), place == last) for place, t in enumerate(rows))
                + f"</ul>{more}</div>")
    if no_study_shown or not isinstance(card.get("studies"), list):
        return ""
    return f'<div data-slot="studies"><p class="fine muted no-details">{NO_DETAILS}</p></div>'


def _ctgov_note(card: dict) -> str:
    if not card.get("ctgov_note"):
        return ""
    return f'<p class="proof-note" data-slot="ctgov-note">{esc(card["ctgov_note"])}</p>'


def _evidence_line(protein: dict) -> str:
    kinds = [k for k in protein.get("evidence") or [] if k in EVIDENCE_NAMES]
    if not kinds:
        return ""
    words = EVIDENCE_START + ", ".join(EVIDENCE_NAMES[k] for k in kinds) + "."
    start = EVIDENCE_START.rstrip()
    return (f'<span class="evidence-start">{esc(start)}</span><span>{esc(words[len(start):])}</span>')


def _protein_line(medicine_id: str, protein: dict, top: List[dict]) -> str:
    """Ticket MED1. The symbol line, or today's bare symbol when the protein cannot be named."""
    shown = medicine_action.shown_for(medicine_id, protein.get("symbol") or "", top) if _MED1.get() else None
    if not shown:
        return esc(protein.get("symbol"))
    return medicine_action.line_html(shown["verb"], shown["symbol"], shown["name"])


def _protein_rows(proteins: List[dict], is_clue: bool, medicine_id: str = "") -> Tuple[str, str]:
    parts = live_parts()
    rows, machines = [], {}
    top = (_MED1.get() or {}).get("top") or []
    for protein in proteins:
        extra = ""
        if protein.get("opposite_way"):
            extra += f'<p class="opposite-way" data-slot="opposite-way">{esc(protein["opposite_way"])}</p>'
        if protein.get("function"):
            extra += f'<p class="protein-function" data-slot="protein-function">{esc(protein["function"])}</p>'
        evidence = _evidence_line(protein) if is_clue else ""
        if evidence:
            extra += f'<p class="protein-evidence" data-slot="protein-evidence">{evidence}</p>'
        wrap = ' style="flex-wrap: wrap;"' if extra else ""
        badge = parts.get("direction-" + str(protein.get("direction")), parts["direction-unknown"])
        rows.append(f'<div class="protein-row" data-slot="protein"{wrap}><span class="protein-id">'
                    f'{_protein_line(medicine_id, protein, top)}</span>'
                    f'<span class="protein-facts">{badge}</span>{extra}</div>')
        if protein.get("piece_of_machine"):
            machines.setdefault(protein.get("machine"), []).append(protein.get("symbol"))
    notes = "".join(f'<p class="machine-note">{esc(listed(pieces))}{MACHINE}</p>' for pieces in machines.values())
    return "".join(rows), notes


def _path(card: dict, disease_name: str) -> str:
    symbols = [p.get("symbol") for p in card["proteins"]]
    head = "Research pathways" if len(symbols) > 1 else "Research pathway"
    arrow = '<span class="path-arrow" aria-hidden="true">→</span>'
    bits = []
    for i, (words, kind) in enumerate((
            (card["medicine"], ""), (" / ".join(symbols), " protein-node"), (disease_name, ""))):
        node = f'<span class="path-node{kind}">{esc(words)}</span>'
        bits.append(node if i == 0 else f'<span class="path-keep">{arrow}{node}</span>')
    return (f'<p class="card-subhead" data-part="path-head">{head}</p>'
            f'<div class="path" data-slot="path">{"".join(bits)}</div>')


def _year_of(card: dict) -> Optional[int]:
    first = card.get("first_approved")
    if not isinstance(first, dict):
        return None
    year = first.get("year")
    region = first.get("region")
    if isinstance(year, int) and not isinstance(year, bool) and 1800 <= year <= 2100 \
            and isinstance(region, str) and region.strip():
        return year
    return None


def _first_year_line(card: dict) -> str:
    year = _year_of(card)
    if year is None:
        return ""
    before, after = FIRST_APPROVED.replace("{region}", card["first_approved"]["region"].strip()).split("{year}")
    source = card["first_approved"].get("source")
    part = (f'<a href="{esc(source)}" class="source-link">{year}</a>' if isinstance(source, str) and source
            else str(year))
    return f'<p class="first-year" data-slot="first-year">{esc(before)}{part}{esc(after)}</p>'


# Ticket MED3. The medicine id -> /medicine/<slug> links of the page being drawn. None (always, unless
# MEDICINE_PAGES_ENABLED is on) draws every name as plain text, byte for byte as before.
_MEDICINE_LINKS: "contextvars.ContextVar[Optional[Dict[str, str]]]" = contextvars.ContextVar(
    "medicine_links", default=None)
# Ticket PP-3. The protein id -> /protein/<slug> links of the page being drawn (proteins.sqlite's own
# addresses). None (always, unless PROTEIN_PAGES_ENABLED is on) draws every protein name as plain text,
# byte for byte as before. Shared by the disease page's top-proteins chips and the medicine page.
_PROTEIN_LINKS: "contextvars.ContextVar[Optional[Dict[str, str]]]" = contextvars.ContextVar(
    "protein_links", default=None)
PROTEIN_LINK_CSS = (".pname b a{color:inherit;text-decoration:underline;text-decoration-color:var(--line);"
                    "text-underline-offset:4px}.pname b a:hover{text-decoration-color:currentColor}"
                    + DA2_PROTEIN_LINK_CSS)


def protein_symbol(protein: dict, or_id: bool = False) -> str:
    """A protein's symbol (its id when it has none and or_id), a link to its page when this page has an
    address for its id (PP-3). Without a link, exactly what the page wrote before."""
    symbol = esc((protein.get("symbol") or protein.get("id")) if or_id else protein.get("symbol"))
    slug = (_PROTEIN_LINKS.get() or {}).get(protein.get("id"))
    return f'<a href="/protein/{esc(slug)}">{symbol}</a>' if slug else symbol


LINK_CSS = ('.card h3[data-slot="medicine-name"] a{color:inherit;text-decoration:underline;'
            "text-decoration-color:var(--line);text-underline-offset:4px}"
            '.card h3[data-slot="medicine-name"] a:hover{text-decoration-color:currentColor}'
            # DS1b: a 46 px tap area for the name, grown upward into the card's padding (the Source record link sits 3 px
            # below the name, so the area must not reach down); the text keeps its size.
            '.card h3[data-slot="medicine-name"] a{position:relative}'
            '.card h3[data-slot="medicine-name"] a::after{content:"";position:absolute;'
            "top:min(0px,calc(100% - 46px));bottom:0;left:calc(50% - max(50%,23px));right:calc(50% - max(50%,23px))}"
            + DA2_LINK_CSS)
_LINK_SCRIPT = r"""<script>
/* Ticket MED3. The page script redraws cards from data and writes each medicine's name as plain text.
   This puts the link back, and links the New clues' names: only names /api/medicine-links gives. */
(function(){
"use strict";
var id=document.body.getAttribute("data-drawn-id"),names=null,asked=false;
if(!id||!window.MutationObserver||!window.fetch)return;
function link(){
  if(!names)return;
  var heads=document.querySelectorAll('h3[data-slot="medicine-name"]');
  for(var i=0;i<heads.length;i++){var h=heads[i];
    if(h.querySelector("a"))continue;
    var first=h.firstChild;
    if(!first||first.nodeType!==3)continue;
    var slug=Object.prototype.hasOwnProperty.call(names,first.nodeValue)?names[first.nodeValue]:null;
    if(!slug)continue;
    var a=document.createElement("a");a.href="/medicine/"+encodeURIComponent(slug);a.textContent=first.nodeValue;
    h.replaceChild(a,first)}
}
function ask(){
  if(asked){link();return}
  asked=true;
  fetch("/api/medicine-links?disease_id="+encodeURIComponent(id)).then(function(r){return r.ok?r.json():null})
   .then(function(d){if(d&&d.names){names=d.names;link()}}).catch(function(){});
}
var found=document.getElementById("found");
if(found)new MutationObserver(ask).observe(found,{childList:true,subtree:true});
})();
</script>
"""


def link_script() -> str:
    return _LINK_SCRIPT


def _name(card: dict, diagnostic: bool = True) -> str:
    name = shown = esc(card.get("medicine") or card.get("name"))
    slug = (_MEDICINE_LINKS.get() or {}).get(card.get("id"))
    if slug:  # ticket MED3: only with MEDICINE_PAGES_ENABLED on, and only when that page exists
        shown = f'<a href="/medicine/{esc(slug)}">{name}</a>'
    tag = card.get("diagnostic_tag") if diagnostic else None
    if tag:
        return (f'<h3 data-slot="medicine-name" data-diagnostic="{esc(tag)}" '
                f'aria-label="{name}, {esc(str(tag).lower())}">{shown}</h3>')
    return f'<h3 data-slot="medicine-name">{shown}</h3>'


def _only_the_name(card: dict) -> bool:
    """Ticket G15: the one form is the card's own name (any capitals), so a Forms line says nothing new."""
    forms = card.get("forms") or []
    name = card.get("medicine") or card.get("name") or ""
    return len(forms) == 1 and str(forms[0]).strip().casefold() == str(name).strip().casefold()


def _top(card: dict, first_year: str = "", forms: bool = True) -> str:
    # MAIN 9: a renamed medicine's database name shows only on its own page ("Database name")
    card = dict(card, forms=medicine_names.shown_forms(card.get("id"), card.get("forms")))
    forms_line = f'<p class="forms" data-slot="forms">Forms: {esc(", ".join(card.get("forms") or []))}</p>' \
        if forms and card.get("forms") and not _only_the_name(card) else ""
    return (f'<div class="card-top"><div class="card-title"><div>{_name(card)}{forms_line}{first_year}</div></div>'
            f'</div>')


def _records(card: dict) -> str:
    """Ticket D2-D: the record count (W214) sits in the card's foot, next to "Source record"."""
    count = card.get("reports")
    words = W214_ONE if count == 1 else W214.format(n=esc(count))
    return f'<span class="reports" data-slot="reports">{words}</span>'


def _source(card: dict, rows: list) -> str:
    if card.get("source") and not any(t.get("url") == card["source"] for t in rows):
        return f'<a class="source-link" data-slot="source" href="{esc(card["source"])}">Source record</a>'
    return ""


def approved_card(card: dict, disease_name: str, with_year: bool = False) -> str:
    """approvedCard(): baseCard(isClue false, no points) without rank, ending, phase or direction line."""
    lines = ""
    if card.get("label"):
        lines += f'<p class="where-label" data-slot="label">{esc(card["label"])}</p>'
    for key, slot in (("proof_note", "proof-note"), ("limit_note", "limit-note"),
                      ("withdrawal_note", "withdrawal-note"), ("wider_label_note", "wider-label-note"),
                      ("hand_note", "hand-note")):
        if card.get(key):
            lines += f'<p class="proof-note" data-slot="{slot}">{esc(card[key])}</p>'
    lines += label_note(card)
    if card.get("warning"):
        lines += (f'<p class="wrong-warning" data-slot="warning">{live_parts()["warning_svg"]}'
                  f'<span data-part="warning-words">{esc(card["warning"])}</span></p>')
    held = medicine_action.held_for(card.get("id") or "") if _MED1.get() and not card["proteins"] else []
    if card["proteins"]:
        rows, machines = _protein_rows(card["proteins"], False, card.get("id") or "")
        body = (_path(card, disease_name) + f'<div class="protein-list" data-part="proteins">{rows}</div>'
                f'<div data-part="machines">{machines}</div>')
    elif held:
        # Ticket MED1: a no-path card that holds a protein gets the same layout, then the note.
        # These proteins are not in the top 25, so the line is written from the held record.
        machines = ""
        rows = "".join(
            f'<div class="protein-row" data-slot="protein"><span class="protein-id">'
            f'{medicine_action.line_html(p["verb"], p["symbol"], p["name"])}</span>'
            f'<span class="protein-facts">{live_parts().get("direction-" + p["direction"], live_parts()["direction-unknown"])}'
            f'</span></div>'
            for p in held)
        notes = "".join(f'<p class="machine-note no-path" data-part="no-path">{esc(medicine_action.note(p["symbol"]))}</p>'
                        for p in held)
        path_card = dict(card, proteins=[{"symbol": p["symbol"]} for p in held])
        body = (_path(path_card, disease_name) + f'<div class="protein-list" data-part="proteins">{rows}</div>'
                f'<div data-part="machines">{machines}</div>{notes}')
    else:
        body = (f'<div class="protein-list" data-part="proteins"></div><div data-part="machines"></div>'
                f'<p class="machine-note no-path" data-part="no-path">{NO_PATH}</p>')
    foot = _source(card, []) or ("" if card.get("source") else f'<span class="fine muted" data-part="no-source">'
                                                                  f'{NO_SOURCE}</span>')
    foot += _records(card)
    symbols = ",".join(p.get("symbol", "") for p in card["proteins"]) or ",".join(p["symbol"] for p in held)
    return (f'<article class="card" data-slot="card" data-proteins="{esc(symbols)}">'
            f'{_top(card, _first_year_line(card) if with_year else "")}{_ctgov_note(card)}{lines}{body}'
            f'<div class="card-foot">{foot}</div></article>')


def studied_card(card: dict, disease_name: str) -> str:
    """card(clue, diseaseName, null): an In trials card. No record count, no points,
    no direction line, no catch box (tickets T13, 3.62, 3.68)."""
    rows = _shown_studies(card)
    no_study = bool(card.get("trial_phase")) and not card.get("source")
    proteins, machines = _protein_rows(card["proteins"], True, card.get("id") or "")
    foot = _source(card, rows)
    if not card.get("source"):
        foot += (f'<span class="fine muted" data-part="no-study">{NO_STUDY}</span>' if no_study
                 else f'<span class="fine muted" data-part="no-source">{NO_SOURCE}</span>')
    if card.get("trial_phase") and not rows:
        foot += f'<span class="phase" data-slot="phase">{esc(card["trial_phase"])}</span>'
    symbols = ",".join(p.get("symbol", "") for p in card["proteins"])
    return (f'<article class="card" data-slot="card" data-proteins="{esc(symbols)}">{_top(card)}'
            f'{_studies_holder(card, no_study)}{_ctgov_note(card)}{_path(card, disease_name)}'
            f'<div class="protein-list" data-part="proteins">{proteins}</div><div data-part="machines">{machines}'
            f'</div><div class="card-foot">{foot}</div></article>')


def trial_box_card(card: dict, hidden: bool = False) -> str:
    """trialBoxCard(): a card of a folded box on the In trials tab."""
    rows = _shown_studies(card)
    foot = ""
    if card.get("trial_phase") and not rows:
        foot += f'<span class="phase" data-slot="phase">{esc(card["trial_phase"])}</span>'
    no_study = not card.get("source")
    foot = _source(card, rows) + (f'<span class="fine muted" data-part="no-study">{NO_STUDY}</span>'
                                  if no_study else "") + foot
    return (f'<article class="card" data-slot="card"{_hidden(hidden)}>{_top(card)}'
            f'{_studies_holder(card, no_study)}{_ctgov_note(card)}<div class="card-foot">{foot}</div></article>')


def ctgov_only_card(item: dict, line: str, hidden: bool = False) -> str:
    return (f'<article class="card" data-slot="card"{_hidden(hidden)}><div class="card-top"><div class="card-title">'
            f'<div>{_name({"name": item.get("name")}, False)}</div></div></div>'
            f'<p class="proof-note" data-slot="ctgov-only-line">{esc(line or "")}</p><div class="card-foot"></div>'
            f'</article>')


# ------------------------------------------------------------------- the tabs

def _box(box_id: str, title: str, count: int, cards: str, opened: bool, caution: str = "",
         count_id: str = "", tap: bool = True, after: str = "") -> str:
    tap_words = f' <span data-part="tap">{TAP_CLOSE if opened else TAP_OPEN}</span>' if tap else ""
    return (f'<details class="wider-box" id="{box_id}"{" open" if opened else ""}><summary>{TRIANGLE_SVG}{title} '
            f'(<span id="{count_id}">{count}</span>){tap_words}</summary>{caution}'
            f'<div class="cards" id="{box_id.replace("-box", "-cards")}">{cards}</div>{after}</details>')


def _above_and_box(items: List[dict], boxed: Iterable[str]) -> Tuple[List[dict], List[dict]]:
    inside = set(boxed or [])
    return [i for i in items if i["id"] not in inside], [i for i in items if i["id"] in inside]


def _newest_first(items: List[dict]) -> List[dict]:
    def key(pair):
        place, item = pair
        year = _year_of(item)
        return (year is None, -(year or 0), place)
    return [item for _, item in sorted(enumerate(items), key=key)]


def approved_panel(facts: dict, disease_name: str, order: str, shown: bool) -> Tuple[str, Dict[str, int]]:
    """draw()'s Approved tab. Returns the panel and its numbers."""
    approved = facts.get("approved") or []
    wrong_ids = facts.get("wrong_approvals_box") or []
    not_wrong, _ = _above_and_box(approved, wrong_ids)
    not_wrong, supporting = _above_and_box(not_wrong, facts.get("supporting_box"))  # ticket SAFE8
    main, no_regulator = _above_and_box(not_wrong, facts.get("no_regulator_box"))
    narrower, _ = _above_and_box(facts.get("narrower") or [], wrong_ids)
    wider, _ = _above_and_box(facts.get("wider_group") or [], wrong_ids)
    card_of: Dict[str, dict] = {}
    for item in approved + (facts.get("narrower") or []) + (facts.get("wider_group") or []):
        card_of[item["id"]] = item  # a later list wins, as the page's Map does
    wrong = [card_of[i] for i in wrong_ids if i in card_of]

    with_years = any(_year_of(item) is not None for item in main)
    order = "az" if order == "az" else "newest"
    words = APPROVED_WORDS
    if with_years:
        shown_main = main if order == "az" else _newest_first(main)
        if order != "az" and words.endswith(OLD_ORDER_WORDS):
            words = words[:-len(OLD_ORDER_WORDS)]
    else:
        shown_main = main
    switch = ""
    if with_years:
        switch = (f'<p class="order-note" id="order-note"{_hidden(order == "az")}>{ORDER_NOTE}</p>'
                  f'<div class="order-switch" id="order-switch" role="group">'
                  f'<button type="button" data-order="newest" aria-pressed="{str(order == "newest").lower()}">'
                  f'{ORDER_NEWEST}</button><button type="button" data-order="az" '
                  f'aria-pressed="{str(order == "az").lower()}">{ORDER_AZ}</button></div>')
    else:
        switch = ('<p class="order-note" id="order-note" hidden></p><div class="order-switch" id="order-switch" '
                  'role="group" hidden><button type="button" data-order="newest" aria-pressed="true"></button>'
                  '<button type="button" data-order="az" aria-pressed="false"></button></div>')
    boxed = len(narrower) + len(wider)
    more = ("1 more approved medicine is in the folded box below." if boxed == 1
            else f"{boxed} more approved medicines are in the folded boxes below.")
    # Ticket G16 (decisions 12 A and 13 A): an empty main list shows its words, then the boxes. Not
    # above a red, no-regulator or supporting card: the database lists those as approved here (tickets 2.27, 2.42,
    # SAFE8).
    empty = not main and not wrong and not no_regulator and not supporting
    cards = "".join(approved_card(item, disease_name, with_years) for item in shown_main)
    doctor = f'<p class="doctor-line">{DOCTOR_LINE}</p>'
    parts = [
        f'<section class="panel" data-slot="approved" id="panel-approved" aria-labelledby="tab-approved"'
        f'{_hidden(not shown)}><h2 class="sr-only">Approved</h2>',
        f'<div id="approved-list"{_hidden(not main)}><p class="tab-words">{words}</p>{doctor}{switch}'
        f'<p class="more-line" id="more-line"{_hidden(not main or not boxed)}>{more if main and boxed else ""}</p>'
        f'<div class="cards" id="approved-cards">{cards}</div></div>',
        f'<div class="state-box empty-box" id="approved-empty"{_hidden(not empty)}><h3>{APPROVED_EMPTY}</h3></div>',
    ]
    if supporting:  # ticket SAFE8: straight under the main list, always folded, like the no-regulator box
        parts.append(_box("supporting-box", SUPPORTING_TITLE, len(supporting),
                          "".join(approved_card(i, disease_name) for i in supporting), False,
                          count_id="supporting-count"))
    if narrower:
        parts.append(_box("narrower-box", NARROWER_TITLE, len(narrower),
                          "".join(approved_card(i, disease_name) for i in narrower), not main, doctor,
                          "narrower-count"))
    if wider:
        parts.append(_box("wider-box", WIDER_TITLE, len(wider),
                          "".join(approved_card(i, disease_name) for i in wider), not main, doctor, "wider-count"))
    if no_regulator:
        parts.append(_box("no-regulator-box", NO_REGULATOR_TITLE, len(no_regulator),
                          "".join(approved_card(i, disease_name) for i in no_regulator), False,
                          count_id="no-regulator-count"))
    if wrong:
        parts.append(_box("wrong-box", WRONG_TITLE, len(wrong),
                          "".join(approved_card(i, disease_name) for i in wrong), False, count_id="wrong-count"))
    # The boxes the page's script looks up by id are always there, empty and hidden when not used.
    # Ticket SAFE8. A page with a label line has the script that draws the supporting box, so its place is there too.
    beside = (("supporting-box", SUPPORTING_TITLE, "supporting-count", ""),) if has_lines(facts) else ()
    for box_id, title, count_id, caution in (*beside,
                                             ("narrower-box", NARROWER_TITLE, "narrower-count", doctor),
                                             ("wider-box", WIDER_TITLE, "wider-count", doctor),
                                             ("no-regulator-box", NO_REGULATOR_TITLE, "no-regulator-count", ""),
                                             ("wrong-box", WRONG_TITLE, "wrong-count", "")):
        if f'id="{box_id}"' not in "".join(parts):
            parts.append(f'<details class="wider-box" id="{box_id}" hidden><summary>{TRIANGLE_SVG}{title} (<span id="{count_id}">'
                         f'</span>) <span data-part="tap">{TAP_OPEN}</span></summary>{caution}'
                         f'<div class="cards" id="{box_id.replace("-box", "-cards")}"></div></details>')
    parts.append("</section>")
    # Ticket G16: the tab counts its main list only. Each box shows its own count in its heading.
    return "".join(parts), {"approved": len(main), "main": len(main)}


def _steps(box_id: str, cards: List[str]) -> str:
    """Ticket HOME4: the cards after a box's first r2_style.STEP, as r2_style's nested steps; "" when there are none."""
    return r2_style.more_steps(box_id.replace("-box", "-cards"), cards[r2_style.STEP:], "div", "cards",
                               rest_id=box_id.replace("-box", "-rest"))


def _trial_box(box_id: str, title: str, cards: List[str], count_id: str) -> str:
    caution = f'<p class="doctor-line" data-part="caution">{CAUTION_LINE}</p>'
    if not cards:
        return (f'<details class="wider-box" id="{box_id}" hidden><summary>{TRIANGLE_SVG}{title} (<span id="{count_id}"></span>) '
                f'<span data-part="tap">{TAP_OPEN}</span></summary>{caution}'
                f'<div class="cards" id="{box_id.replace("-box", "-cards")}"></div></details>')
    return _box(box_id, title, len(cards), "".join(cards[:r2_style.STEP]), True, caution, count_id,
                after=_steps(box_id, cards))


def trials_panel(facts: dict, disease_name: str, shown: bool) -> Tuple[str, int]:
    """draw()'s In trials tab (without the Recruiting now panel, which sits above it)."""
    studied = facts.get("being_studied") or []
    more = facts.get("more_in_trials") or []
    new = facts.get("new_in_trials") or []
    every = studied + more + new
    finished = any(str(t.get("status") or "").startswith("Finished") for c in every for t in _shown_studies(c))
    count_line, sources_line = facts.get("trials_count_line"), facts.get("trials_sources_line")
    all_trials = facts.get("all_trials") or {}
    if all_trials.get("url") and all_trials.get("total"):
        all_line = (f'<p class="trials-count" id="all-trials-line"><a class="all-studies" id="all-trials-link" '
                    f'href="{esc(all_trials["url"])}">All {esc(all_trials["total"])} trials on ClinicalTrials.gov'
                    f'</a></p>')
    else:
        all_line = '<p class="trials-count" id="all-trials-line" hidden><a class="all-studies" id="all-trials-link" href="#"></a></p>'
    note = "" if (studied or more or new) else NOT_STUDIED
    only = facts.get("ctgov_only") or None
    only_items = only.get("cards") if only and isinstance(only.get("cards"), list) else []
    only_cards = [ctgov_only_card(item, only.get("line")) for item in only_items]
    if only_cards:
        # Ticket D2-H/D2-I: medicines (the cards in the box) first, trials second, as web/index.html writes it.
        trial_words = "1 trial" if only.get("trials") == 1 else f'{esc(only.get("trials"))} trials'
        trials_words = ("1 medicine" if len(only_cards) == 1 else f"{len(only_cards)} medicines") + ", " + trial_words
        after = _steps("ctgov-only-box", only_cards)  # ticket HOME4
        if only.get("more_url"):
            after += (f'<a id="ctgov-only-more" class="all-studies" href="{esc(only["more_url"])}">All '
                      f'{esc(only.get("trials"))} trials on ClinicalTrials.gov</a>')
        only_box = (f'<details class="wider-box" id="ctgov-only-box" open><summary>{TRIANGLE_SVG}{CTGOV_ONLY_TITLE} '
                    f'(<span id="ctgov-only-trials">{trials_words}</span>)</summary>'
                    f'<p class="trials-count" id="ctgov-only-note">{esc(only.get("note") or "")}</p>'
                    f'<div class="cards" id="ctgov-only-cards">{"".join(only_cards[:r2_style.STEP])}</div>{after}</details>')
    else:
        only_box = (f'<details class="wider-box" id="ctgov-only-box" hidden><summary>{TRIANGLE_SVG}{CTGOV_ONLY_TITLE} '
                    f'(<span id="ctgov-only-trials"></span>)</summary><p class="trials-count" id="ctgov-only-note">'
                    f'</p><div class="cards" id="ctgov-only-cards"></div></details>')
    panel = (
        f'<section class="panel studied" data-slot="studied" id="panel-trials" aria-labelledby="tab-trials"'
        f'{_hidden(not shown)}><h2>{TRIALS_HEADING}</h2><p class="section-desc">{TRIALS_WORDS}</p>'
        f'<p class="finished-note" id="finished-note"{_hidden(not finished)}>{FINISHED_NOTE}</p>'
        f'<p class="trials-count" id="trials-count-line"{_hidden(not count_line)}>{esc(count_line or "")}</p>'
        f'<p class="trials-count" id="trials-sources-line"{_hidden(not sources_line)}>{esc(sources_line or "")}</p>'
        f'{all_line}<p class="filter-note" id="studied-note">{note}</p>'
        f'<div class="cards" id="studied-cards">{"".join(studied_card(c, disease_name) for c in studied)}</div>'
        + _trial_box("more-trials-box", MORE_TRIALS_TITLE,
                     [trial_box_card(c) for c in more], "more-trials-count")
        + _trial_box("new-trials-box", NEW_TRIALS_TITLE,
                     [trial_box_card(c) for c in new], "new-trials-count")
        + only_box + "</section>")
    return panel, len(studied) + len(more) + len(new) + len(only_cards)


def trials_checked_line(facts: dict) -> str:
    """drawTrialNotes(): the "Trial details checked" line, from the trial cards' own date. Page content, at the
    foot of the results, above the footer (MAIN 8, HP-1)."""
    cards = (facts.get("being_studied") or []) + (facts.get("more_in_trials") or []) + (facts.get("new_in_trials") or [])
    checked = next((c["trials_checked"] for c in cards if isinstance(c.get("trials_checked"), str)), None)
    words = day_words(checked) if checked else ""
    return TRIALS_CHECKED.format(date=words) if words else ""


# ---------------------------------------------------------- Recruiting now

def _recruiting_trials(recruiting: dict, country: str) -> list:
    if not country:
        return recruiting["trials"]
    return [t for t in recruiting["trials"] if country in (t.get("countries") or [])]


def _by_invitation(item: dict) -> bool:
    return item.get("status") == "ENROLLING_BY_INVITATION"


def _invitation_words(m: int) -> str:
    if not m:
        return ""
    return ("1 more is" if m == 1 else f"{num(m)} more are") + " by invitation only. "


def recruiting_fact(recruiting: dict, country: str) -> str:
    """recruitingFact(), word for word."""
    day = "Checked on " + day_words(recruiting["checked"]) + "."
    recruiting_countries = [c for c in recruiting["countries"] if c["count"] >= 1]
    if country:
        items = _recruiting_trials(recruiting, country)
        invited = sum(1 for t in items if _by_invitation(t))
        n = len(items) - invited
        place = "the " + country if country in THE_COUNTRIES else country
        if n == 0 and invited >= 1:
            return (f"No trials are recruiting in {place}. " + ("1 is" if invited == 1 else f"{num(invited)} are")
                    + " by invitation only. " + day)
        return (("1 trial is" if n == 1 else f"{num(n)} trials are") + f" recruiting in {place}. "
                + _invitation_words(invited) + day)
    n, m = recruiting["total"], len(recruiting_countries)
    line = (("1 trial is" if n == 1 else f"{num(n)} trials are") + " recruiting in "
            + ("1 country" if m == 1 else f"{num(m)} countries") + ". "
            + _invitation_words(sum(1 for t in recruiting["trials"] if _by_invitation(t))) + day)
    if not any(c["name"] == RECRUITING_US for c in recruiting_countries):
        line = "No trial is recruiting in the United States. " + line
    return line


TRIALS_LINK = "See these on the trials page →"  # ticket TRIALS1 (UNSIGNED)


def recruiting_panel(recruiting: Optional[dict], shown: bool, trials_href: str = "") -> str:
    """drawRecruiting() and paintRecruiting() for the first pick, with the list
    shut (its rows are drawn by the browser, D-1 row 16). Always in the page,
    hidden when there is nothing to show: the script looks it up by id."""
    head = live_parts()["recruiting_head"]
    ok = (isinstance(recruiting, dict) and (recruiting.get("total") or 0) >= 1
          and isinstance(recruiting.get("trials"), list) and isinstance(recruiting.get("countries"), list))
    number = fact = options = toggle = number_class = ""
    if ok:
        pick = RECRUITING_US if any(c["name"] == RECRUITING_US and c["count"] >= 1
                                    for c in recruiting["countries"]) else ""
        items = _recruiting_trials(recruiting, pick)
        count = len(items) - sum(1 for t in items if _by_invitation(t))
        number = num(count)
        number_class = " d4" if count > 999 else " d3" if count > 99 else ""
        fact = recruiting_fact(recruiting, pick)
        for c in recruiting["countries"]:
            if c["count"] + (c.get("by_invitation_count") or 0) >= 1:
                label = c["name"] + (f' ({num(c["count"])})' if c["count"] >= 1 else " (by invitation only)")
                options += (f'<option value="{esc(c["name"])}"{" selected" if c["name"] == pick else ""}>'
                            f'{esc(label)}</option>')
        options += (f'<option value=""{" selected" if not pick else ""}>All countries ({num(recruiting["total"])})'
                    f'</option>')
        toggle = "See the trial" + ("" if len(items) == 1 else "s")
    return (f'<section class="recruiting" id="recruiting-panel" aria-labelledby="recruiting-heading"'
            f'{_hidden(not (ok and shown))}><div class="r-head">{head}'
            f'<span class="r-number{number_class}" id="recruiting-number" aria-hidden="true">{number}</span></div>'
            f'<p class="r-fact" id="recruiting-fact" aria-live="polite">{esc(fact)}</p>'
            f'<div class="r-controls"><div class="r-pick"><label class="r-label" for="recruiting-country">Country'
            f'</label><select class="r-select" id="recruiting-country">{options}</select></div>'
            f'<button class="r-toggle" type="button" id="recruiting-toggle" aria-expanded="false" '
            f'aria-controls="recruiting-list">{toggle}</button></div>'
            f'<p class="r-caution" id="recruiting-eu" hidden></p>'
            f'<p class="r-caution" id="recruiting-caution">{RECRUITING_CAUTION}</p>'
            + (f'<p class="r-caution"><a class="r-trials" href="{esc(trials_href)}" rel="nofollow" '
               f'style="display:inline-flex;align-items:center;min-height:44px">{TRIALS_LINK}</a></p>'
               if trials_href and ok else "")
            + f'</div><div class="r-list" id="recruiting-list" hidden><ul class="r-rows" id="recruiting-rows"></ul></div>'
            f'</section>')


# ------------------------------------------------------------------- the page

def opens_on_trials(row: dict) -> bool:
    """Ticket FIRST1. A listed page with nothing on its main Approved list and 1 or more in trials
    opens on the In trials tab. Only where W203 is true: a card in the red box, the no-regulator box or
    (ticket SAFE8) the supporting box is one the database lists as approved (D-1, ticket D2-I), so those pages
    keep Approved first."""
    return (row["level"] == LISTED and row["approved_main"] == 0 and row["trials_tab"] >= 1
            and not row["approved_red"] and not row["approved_no_regulator"]
            and not has_supporting(row))


def first_tab(row: dict) -> str:
    """The tab a page opens on when its address names none."""
    return "trials" if opens_on_trials(row) else FIRST_TAB


def first_tab_line(row: dict) -> str:
    """Ticket FIRST1. The line above the tabs, from the row's own count. Empty on every other page.
    Its type is .wrong-way-line's (muted, 13 px; the page's script finds the New clues line by its id, never
    by this class). Its one own rule, #first-tab-line, puts 16 px above it, as the tabs have 16 px below it."""
    if not opens_on_trials(row):
        return ""
    t = row["trials_tab"]
    words = W_FIRST1_ONE if t == 1 else W_FIRST1.format(t=num(t))
    return f'<p class="wrong-way-line" id="first-tab-line">{words}</p>'


# The page's script opens the tab its address names, or else FIRST_TAB. On a page that opens on In trials,
# its drawn copy opens In trials instead, so the script keeps the tab the server drew.
SCRIPT_FIRST_TAB = "currentTab = named || FIRST_TAB;"
SCRIPT_FIRST_TRIALS = 'currentTab = named || "trials";'


def _script_opening_on(tail: str, tab: str) -> str:
    if tab == FIRST_TAB:
        return tail
    if tail.count(SCRIPT_FIRST_TAB) != 1:
        raise ValueError("web/index.html: the drawn page's first-tab line is not there exactly once")
    return tail.replace(SCRIPT_FIRST_TAB, SCRIPT_FIRST_TRIALS)


def tab_href(tab: str, order: str) -> str:
    return f"?tab={tab}" + ("&order=az" if order == "az" else "") + "#tabs"


def empty_main_description(name: str, trials: int, wider: int) -> str:
    """Ticket SEO2. The search description when the main Approved list is empty and neither the
    red box nor the no-regulator box holds a card. Built only from this row's own numbers.
    UNSIGNED (W203_TRIALS, W203_TRIALS_ONE, W203_NAMED, W203_WIDER_STOP, W203_ADVICE)."""
    wider_words = W203_WIDER_STOP.format(w=num(wider)) if wider else ""
    if trials >= 1:
        opening = (W203_TRIALS_ONE if trials == 1 else W203_TRIALS).format(name=name, t=num(trials))
        return opening + " " + W203 + wider_words + W203_ADVICE
    return W203_NAMED.format(name=name) + wider_words + W203_ADVICE


# Ticket SEO2b. A disease search description over this many characters drops the wider-group
# clause (W203_WIDER_STOP). If it is still longer, the shorter sentence stays. No new words.
SEARCH_DESCRIPTION_LIMIT = 155


def _drop_wider_clause_when_long(description: Optional[str], wider: int) -> Optional[str]:
    """Drop " {w} approved for a wider group." when the description is over the limit.

    The clause is only the one empty_main_description adds, at the end, before the
    advice. Any other sentence is left as it is, including one that is still over
    the limit after the clause is gone."""
    if not description or not wider or len(description) <= SEARCH_DESCRIPTION_LIMIT:
        return description
    clause = W203_WIDER_STOP.format(w=num(wider))
    ending = clause + W203_ADVICE
    if description.endswith(ending):
        return description[:-len(ending)] + W203_ADVICE
    return description


# Ticket TITLE1. A document title over this many Unicode code points loses boilerplate
# it already has. The site suffix " | Moonlight" (12 code points) counts toward the limit.
TITLE_LIMIT = 60
_SITE_SUFFIX = f" | {BRAND}"
# Chunks that may follow a name, in the order the title already uses them.
# A shorter title is a prefix of these chunks, or the name plus the site suffix.
_TITLE_CHUNKS = (
    (": approved medicines", " and clinical trials", _SITE_SUFFIX),  # W137
    (": medicines", " in clinical trials", _SITE_SUFFIX),  # W205
    (" protein", ": linked diseases", " and medicines", _SITE_SUFFIX),  # W135
    (_SITE_SUFFIX,),
)


def shorten_title(title: str, name: str) -> str:
    """TITLE1. Over 60 code points, drop boilerplate the title already has.

    The name stays whole. The longest result that still fits is kept: a prefix
    of the old title (only a suffix of chunks dropped), or the name with the
    site suffix when that is longer. If the name alone is over 60, or the rest
    of the title is not one of those known endings, the title stays."""
    if len(title) <= TITLE_LIMIT or not name or not title.startswith(name) or len(name) > TITLE_LIMIT:
        return title
    rest = title[len(name):]
    chunks = next((one for one in _TITLE_CHUNKS if "".join(one) == rest), None)
    if chunks is None:
        return title
    candidates = [name]
    built = name
    for chunk in chunks:
        built += chunk
        candidates.append(built)
    if chunks[-1] == _SITE_SUFFIX and rest != _SITE_SUFFIX:
        candidates.append(name + _SITE_SUFFIX)
    fitting = [one for one in candidates if len(one) <= TITLE_LIMIT]
    return max(fitting, key=len) if fitting else title


# Ticket TITLE3 (TITLE2's Option W, drafts in docs/reports/seo_titles_top20_draft.csv) and TITLE4
# (the next 30 listed pages of the same 28-day Search Console export). UNSIGNED: the words need
# Kashish's signature before they go live. moonlight/title_overrides.json holds, for TITLE3's 20
# pages and TITLE4's 30, by disease id, a title and a description written as templates. The page's
# own row fills the numbers at build time; no count is written in the file. A page with no entry
# there is not touched.
TITLE_OVERRIDES_FILE = pathlib.Path(__file__).resolve().parent / "title_overrides.json"
_OVERRIDE_KEYS = {"page", "title", "description", "needs"}
_OVERRIDE_TITLE_FIELDS = {"name"}
_OVERRIDE_DESCRIPTION_FIELDS = {"name"}
_OVERRIDE_NEEDS = {"approved": "approved_main", "trials": "trials_tab"}


def _read_title_overrides() -> dict:
    """The one place the overrides file is read. Tests replace this."""
    return json.loads(TITLE_OVERRIDES_FILE.read_text(encoding="utf-8"))


_overrides_seen: list = [None, None]  # [the reader the answer came from, the answer]


def title_overrides() -> Dict[str, dict]:
    """Disease id -> {"page", "title", "description", "needs"}, read once per reader.

    "needs" lists the lists ("approved", "trials") that must hold a medicine for the words to be true.
    The words are plain text, never HTML: no & < > or quote. Titles may use only {name}; descriptions
    may use only {name} and must be SEO4 explore sentences (ticket SEO4). An entry written any other way
    raises ValueError: the file is never half read. The answer is kept until a test swaps the
    reader (_read_title_overrides), so swapping it and putting it back both read again."""
    reader = _read_title_overrides
    if _overrides_seen[0] is not reader:
        _overrides_seen[1] = _checked_title_overrides(reader())
        _overrides_seen[0] = reader
    return _overrides_seen[1]


def _checked_title_overrides(found) -> Dict[str, dict]:
    if not isinstance(found, dict):
        raise ValueError("title_overrides.json must be an object keyed by disease id")
    formatter = string.Formatter()
    for disease_id, entry in found.items():
        if not isinstance(entry, dict) or set(entry) != _OVERRIDE_KEYS:
            raise ValueError(f"{disease_id}: an override holds exactly {sorted(_OVERRIDE_KEYS)}")
        needs = entry["needs"]
        if (not isinstance(needs, list) or not needs or not set(needs) <= set(_OVERRIDE_NEEDS)
                or len(set(needs)) != len(needs)):
            raise ValueError(f"{disease_id}: needs must list approved and/or trials")
        for key in ("page", "title", "description"):
            text = entry[key]
            if not isinstance(text, str) or not text.strip() or text != text.strip():
                raise ValueError(f"{disease_id}: {key} must be non-empty text")
            if any(char in text for char in '&<>"\\') or any(ord(char) < 32 for char in text):
                raise ValueError(f"{disease_id}: {key} must be plain text, not escaped or HTML")
        desc = (entry["description"].format(name="Example disease")
                if "{name}" in entry["description"] else entry["description"])
        if desc not in _seo4_sentences("Example disease") and desc not in _seo4_sentences("IPEX"):
            raise ValueError(f"{disease_id}: the description must be one of SEO4's explore sentences")
        fields = {field for _, field, _, _ in formatter.parse(entry["title"]) if field is not None}
        if not fields <= _OVERRIDE_TITLE_FIELDS:
            raise ValueError(f"{disease_id}: title uses {sorted(fields - _OVERRIDE_TITLE_FIELDS)}")
        fields = {field for _, field, _, _ in formatter.parse(entry["description"]) if field is not None}
        if not fields <= _OVERRIDE_DESCRIPTION_FIELDS:
            raise ValueError(f"{disease_id}: description uses {sorted(fields - _OVERRIDE_DESCRIPTION_FIELDS)}")
    return found


def _override_description_label(entry: dict, shown: str) -> str:
    """The disease name SEO4's sentence uses for this override (IPEX, not the stored long name)."""
    text = entry["description"]
    if "{name}" in text:
        return shown
    found = re.match(r"^Explore .+ for (.+)\.$", text)
    if not found:
        raise ValueError(f"{entry['page']}: override description is not an SEO4 explore sentence")
    return found.group(1)


def _recruiting_now(recruiting: Optional[dict]) -> bool:
    """Ticket SEO4. R: at least one trial recruiting now, when the page could know it (api._recruiting)."""
    return isinstance(recruiting, dict) and (recruiting.get("total") or 0) >= 1


def _seo4_sentences(name: str) -> Tuple[str, ...]:
    return (SEO4_A_T_R.format(name=name), SEO4_A_T.format(name=name), SEO4_A_R.format(name=name),
            SEO4_A.format(name=name), SEO4_T_R.format(name=name), SEO4_T.format(name=name),
            SEO4_R.format(name=name), SEO4_NONE.format(name=name))


def _mid_sentence(shown: str, database_name: str) -> str:
    """Ticket CASE1. A disease name inside a sentence: the first letter in lower case, unless the
    first word is an acronym (HIV, IPEX, IgA) or the database's own name already starts with a
    capital (a proper noun: Crohn's). Titles do not use this."""
    first = shown.split(" ", 1)[0] if shown else ""
    if not first or any(ch.isupper() for ch in first[1:]) or (database_name or "")[:1].isupper():
        return shown
    return shown[0].lower() + shown[1:]


def search_description(row: dict, recruiting: Optional[dict] = None, *, label: Optional[str] = None) -> Optional[str]:
    """Ticket SEO4. One listed disease meta description from the page's own A/T/R flags.

    A: approved_main >= 1. T: trials_tab >= 1. R: recruiting['total'] >= 1 when recruiting is the
    trials file answer (None when it cannot be known: no file, stale checked date, or unreadable file).
    The name is the page's shown name (display_name), as in the title."""
    if row["level"] != LISTED:
        return None
    name = _mid_sentence(label if label is not None else display_name(row["id"], row["name"]), row["name"])
    a, t, r = row["approved_main"] >= 1, row["trials_tab"] >= 1, _recruiting_now(recruiting)
    if a and t and r:
        return SEO4_A_T_R.format(name=name)
    if a and t:
        return SEO4_A_T.format(name=name)
    if a and r:
        return SEO4_A_R.format(name=name)
    if a:
        return SEO4_A.format(name=name)
    if t and r:
        return SEO4_T_R.format(name=name)
    if t:
        return SEO4_T.format(name=name)
    if r:
        return SEO4_R.format(name=name)
    return SEO4_NONE.format(name=name)


def override_words(row: dict, shown: str, recruiting: Optional[dict] = None) -> Optional[Tuple[str, str]]:
    """Ticket TITLE3. This listed page's override, with its numbers filled in from the row, or None.

    None (so the standard words stand) when the id has no entry, when a list the words rely on is empty
    in this row, or when the filled-in words would be over 60 (title) or 155 (description) characters."""
    entry = title_overrides().get(row["id"])
    if entry is None or any(row[_OVERRIDE_NEEDS[need]] < 1 for need in entry["needs"]):
        return None
    raw_title = entry["title"].format(name=shown)
    if not raw_title.endswith(_SITE_SUFFIX):
        raw_title += _SITE_SUFFIX
    title = shorten_title(raw_title, shown)
    label = _override_description_label(entry, shown)
    description = search_description(row, recruiting, label=label)
    if len(title) > TITLE_LIMIT or description is None or len(description) >= SEARCH_DESCRIPTION_LIMIT:
        return None
    return title, description


def recruiting_words(row: dict, shown: str, recruiting: Optional[dict]) -> Optional[Tuple[Optional[str], str]]:
    """Ticket TITLE5. For a LISTED page with R (recruiting["total"] >= 1; by invitation never counts):
    (title, description). title is the first of L27 and L28, with and without the site suffix, that fits in
    TITLE_LIMIT (L27 only when approved_main >= 1), or None when none fits (today's title stands). The
    description is L29 or L30, then L31, L32 and L33 as they apply; too long drops L33, then L32, then L31;
    if even the first sentence is too long, today's SEO4 sentence. None when the page is not an R page."""
    if row["level"] != LISTED or not _recruiting_now(recruiting):
        return None
    total = recruiting["total"]
    forms = ([L27_TITLE] if row["approved_main"] >= 1 else []) + [L28_TITLE]
    title = next((one for form in forms for one in (form.format(name=shown) + _SITE_SUFFIX, form.format(name=shown))
                  if len(one) <= TITLE_LIMIT), None)
    name = _mid_sentence(shown, row["name"])
    first = (L30_ONE if total == 1 else L29_SOME).format(r=num(total), name=name)
    rest = []
    if row["approved_main"] >= 1:
        rest.append(L31_APPROVED.format(n=num(row["approved_main"])))
    if row["trials_tab"] >= 1:
        rest.append(L32_TRIALS.format(t=num(row["trials_tab"])))
    rest.append(L33_SOURCES)
    description = None
    for keep in (rest, rest[:-1], [one for one in rest if one.startswith("Approved")], []):
        one = " ".join([first] + keep)
        if len(one) < SEARCH_DESCRIPTION_LIMIT:
            description = one
            break
    return title, description or search_description(row, recruiting, label=shown)


def _standard_title(row: dict, shown: str) -> str:
    """W137, or W205 with no main Approved card. Ticket SAFE8: a page listed only for its supporting box has nothing
    approved and nothing in trials, so neither is true there; its title is the name alone, as on an unlisted page."""
    if row["approved_main"] < 1 and row["trials_tab"] < 1 and has_supporting(row):
        return shorten_title(f"{shown} | {BRAND}", shown)
    return shorten_title((W137 if row["approved_main"] >= 1 else W205).format(name=shown) + f" | {BRAND}", shown)


def title_and_description(row: dict, recruiting: Optional[dict] = None) -> Tuple[str, Optional[str]]:
    """D-1 section 7. Built only from the row's own numbers; never a clue.
    Ticket SEO4: listed meta descriptions are one SEO4 sentence from A/T/R; recruiting comes from the
    trials file at request time (api._recruiting), the same source as the Recruiting now panel.
    Ticket TITLE1: over 60 characters, boilerplate already in the title is dropped. The name stays whole.
    Ticket TITLE3 and TITLE4: a listed page whose id is in moonlight/title_overrides.json gets
    its title from the file and the same SEO4 description as other listed pages (see override_words)."""
    shown = display_name(row["id"], row["name"])
    if row["level"] != LISTED:
        return shorten_title(f"{shown} | {BRAND}", shown), None
    found = recruiting_words(row, shown, recruiting)  # ticket TITLE5: wins over an override when R is true
    if found is not None:
        title5, description5 = found
        if title5 is None:
            title5 = (override_words(row, shown, recruiting) or (
                _standard_title(row, shown),))[0]
        return title5, description5
    words = override_words(row, shown, recruiting)  # ticket TITLE3/TITLE4: only the pages with an entry
    if words is not None:
        return words
    title = _standard_title(row, shown)
    return title, search_description(row, recruiting, label=shown)


def structured_data(row: dict, canonical: str) -> str:
    """Ticket G13. The <script type="application/ld+json"> block for a LISTED
    page: a MedicalWebPage about one MedicalCondition. Only facts the page
    itself shows: the name (the h1), "Also called" (the same list), the
    canonical address, and the disease's own code (its MONDO, EFO or HP id,
    Ticket SD1). No review date, no clue, no points, no medicine and no claim about treatment. A kept-but-
    unlisted page, or a page with no name, gets "" (nothing is written)."""
    if row["level"] != LISTED:
        return ""
    facts = row["facts"]
    name = (facts.get("disease") or {}).get("name")
    if not isinstance(name, str) or not name.strip():
        return ""
    condition = {"@type": "MedicalCondition", "name": display_name(
        (facts.get("disease") or {}).get("id"), name), "url": canonical}
    also = [n for n in ((facts.get("about_disease") or {}).get("also_called") or []) if isinstance(n, str) and n]
    if also:
        condition["alternateName"] = also
    # Ticket SD1: the code is the id's own prefix and id; any other prefix gets no code key.
    disease_id = facts["disease"].get("id")
    if isinstance(disease_id, str):
        system, _, rest = disease_id.partition("_")
        if system in ("MONDO", "EFO", "HP") and rest:
            condition["code"] = {"@type": "MedicalCode", "codeValue": disease_id, "codingSystem": system}
    page = {"@context": "https://schema.org", "@type": "MedicalWebPage", "url": canonical, "about": condition}
    # "<", ">" and "&" are written as \u escapes so no text can end the script block.
    text = json.dumps(page, ensure_ascii=False, sort_keys=True)
    for char, escaped in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026")):
        text = text.replace(char, escaped)
    return f'<script type="application/ld+json">{text}</script>'


def _head(title: str, description: Optional[str], canonical: Optional[str], robots: str, extra_css: str = "",
          structured: str = "", share: bool = False, feed_href: str = "") -> str:
    parts = live_parts()
    lines = ['<!doctype html>', '<html lang="en">', "<head>", '<meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">',
             '<meta name="color-scheme" content="light dark">',
             '<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0D1626">',
             '<meta name="referrer" content="strict-origin-when-cross-origin">',
             f"<title>{esc(title)}</title>"]
    if description:
        lines.append(f'<meta name="description" content="{esc(description)}">')
    lines.append(f'<meta name="robots" content="{robots}">')
    lines.append(f'<meta property="og:title" content="{esc(title)}">')
    if description:
        lines.append(f'<meta property="og:description" content="{esc(description)}">')
    if canonical:
        lines.append(f'<link rel="canonical" href="{esc(canonical)}">')
        # Ticket SEO2. Share-card tags that were missing. og:title and og:description are already
        # written above. No og:image. The address is the canonical one: no tracking parameter.
        if share:
            lines.append(f'<meta property="og:url" content="{esc(canonical)}">')
            lines.append('<meta property="og:type" content="website">')
            lines.append('<meta property="og:site_name" content="Moonlight">')
    feed = what_changed.feed_link(feed_href)
    if feed:
        lines.append(feed)
    lines.append(parts["font"])
    lines.append(f"<style>{parts['style']}{NEW_CSS}{extra_css}</style>")
    lines.append(parts["night"])  # NV1: after every other sheet, so it wins; screen only
    lines.append(f"<noscript><style>{NOSCRIPT_CSS}</style></noscript>")
    if structured:
        lines.append(structured)
    lines.append("</head>")
    return "\n".join(lines)


def _footer(fingerprint: str, paper_url: str, release: str) -> str:
    """Ticket HP-1: the one footer, drawn in site_chrome.py: the same bytes on every page."""
    return site_chrome.footer(fingerprint, paper_url, release)


def _trials_checked(line: str) -> str:
    """MAIN 8 (HP-1): the "Trial details checked" line, as page content at the foot of the results."""
    return f'\n    <div class="trials-checked-line" id="trials-checked-line"{_hidden(not line)}>{line}</div>'



def _safety_banner() -> str:
    """The sticky safety line from web/index.html, with data-nosnippet (ticket SEO4). The home file stays unchanged."""
    banner = live_parts()["safety"]
    return banner.replace('<aside class="safety-band">', '<aside class="safety-band" data-nosnippet>', 1)


def _shell(head: str, main: str, footer: str, body_attrs: str = "", tail: str = "") -> str:
    return (f"{head}\n<body{body_attrs}>\n\n{site_chrome.header()}\n\n{_safety_banner()}\n\n"
            f'<main class="wrap main">\n{main}\n</main>\n\n{footer}\n{tail}</body>\n</html>\n')


# Ticket DS1b. The folded boxes' triangle: one flat inline SVG polygon, 16 px, drawn in every summary.
TRIANGLE_SVG = '<svg class="tri" aria-hidden="true" focusable="false" width="16" height="16" viewBox="0 0 16 16"><polygon points="4,2 4,14 14,8" fill="currentColor"/></svg>'


# Ticket DS1b. "Show more" used to appear only after the page script ran, which made the row 44 px taller after
# the first paint and pushed the tiles, tabs and cards down (CLS 0.095 on osteoarthritis). This is web/index.html's
# own fitAbout() test, run once as the page is read, so the button is right before anything is painted.
_ABOUT_FIT = ('<script>(function(){var a=document.getElementById("about"),m=document.getElementById("about-more"),'
              'n=document.getElementById("disease-also-called"),d=document.getElementById("disease-description");'
              'if(!a||!m||!n||!d||a.classList.contains("open"))return;'
              'var away=!n.hidden&&!!n.textContent&&getComputedStyle(n).display==="none";'
              'm.hidden=!(away||[d,n].some(function(e){return e.scrollHeight>e.clientHeight+1}))})()</script>')


def _about(about: dict, disease_id: str = "") -> str:
    names = about.get("also_called") or []
    description = about.get("description") or ""
    also = (f'<p id="disease-also-called" class="also-called">{esc(ALSO_CALLED + "; ".join(names))}</p>' if names
            else '<p id="disease-also-called" class="also-called" hidden></p>')
    # Ticket D2-B (fix 2.3): "Show more" and "Source: Open Targets" share one row under the description.
    foot = (f'<div class="about-foot"><button id="about-more" class="about-more" type="button" aria-expanded="false" '
            f'aria-controls="disease-description disease-also-called" hidden>{SHOW_MORE}</button>'
            f'<p class="fine muted about-source">{DESCRIPTION_SOURCE}</p></div>')
    # Ticket DEF1. The credit sits under the description. With the switch off, line_for is empty and
    # this string is the one above, character for character.
    credit = ""
    if description:
        line = description_credits.line_for(disease_id)
        if line:
            credit = f'<p class="fine muted description-credit" style="margin:6px 0 0">{esc(line)}</p>'
    text = (f'<div id="disease-about"><p id="disease-description" class="about-text">{esc(description)}</p>{credit}{foot}</div>'
            if description else
            f'<div id="disease-about" hidden><p id="disease-description" class="about-text"></p>{foot}</div>')
    described = " described" if description else ""
    return f'<div class="about{described}" id="about" data-slot="about-disease">{also}{text}</div>{_ABOUT_FIT}'


def _how_we_know(row: dict, record: dict) -> str:
    read = short_day(record.get("copy_built", ""))
    checked = short_day(record.get("trials_checked", ""))
    if row["trials_tab"] >= 1 and checked:
        start, rest = W50
        words = rest.format(release=esc(row["release"]), read=read, checked=checked)
    else:
        start, rest = W208
        words = rest.format(release=esc(row["release"]), read=read)
    return (f'<div class="how" id="how-we-know">{HOW_GLYPH}<div><p><b>{start}</b>{words}</p>'
            f'<p>{W51.format(n=row["corrections"])} <a href="/corrections">Corrections</a></p></div></div>')


def _tiles(row: dict, order: str) -> str:
    main = row["approved_main"]
    tiles = []
    # Ticket D2-H: every page gets this tile, even when its main list is empty and a folded
    # box (red warning, no regulator) holds cards. The number is the main list, as on the tab.
    tiles.append(("approved", num(main), W107_ONE if main == 1 else W107))
    if main == 0 and row["approved_wider"]:
        tiles.append(("approved", num(row["approved_wider"]), W121))
    tiles.append(("trials", num(row["trials_tab"]), W108_ONE if row["trials_tab"] == 1 else W108))
    out = []
    for tab, number, label in tiles:
        out.append(f'<a class="tile" data-tab-link="{tab}" href="{tab_href(tab, order)}"><span class="num">{number}'
                   f'</span><span class="lab">{label}</span></a>')
    protein_words = W109_ONE if row["proteins_total"] == 1 else W109
    if row["proteins"]:
        out.append(f'<a class="tile" href="#proteins"><span class="num">{num(row["proteins_total"])}</span>'
                   f'<span class="lab">{protein_words}</span></a>')
    else:
        out.append(f'<div class="tile"><span class="num">{num(row["proteins_total"])}</span>'
                   f'<span class="lab">{protein_words}</span></div>')
    four = " four" if len(out) == 4 else ""
    return f'<div class="tiles{four}" id="tiles">{"".join(out)}</div>'


def _toc(row: dict, order: str) -> str:
    links = "".join(f'<li><a{" class=" + chr(34) + "clue" + chr(34) if tab == "clues" else ""} data-tab-link="{tab}" '
                    f'href="{tab_href(tab, order)}">{STAR if tab == "clues" else ""}{TAB_NAMES[tab]}</a></li>'
                    for tab in TABS)
    if row["proteins"]:
        links += f'<li><a href="#proteins">{W105}</a></li>'
    return (f'<div class="toc-rail"><nav class="toc" aria-labelledby="toc-label"><p class="toc-label" id="toc-label">'
            f'{W41}</p><ul>{links}</ul></nav></div>')


def _proteins(row: dict) -> str:
    proteins = row["proteins"]
    if not proteins:
        return ""

    def one(p):
        evidence = _evidence_line(p)
        line = f'<p class="protein-evidence">{evidence}</p>' if evidence else ""
        full = f'<span class="full">{esc(p.get("name"))}</span>' if p.get("name") else ""
        return f'<div class="prow"><p class="pname">{PROTEIN_GLYPH}<b>{protein_symbol(p)}</b>{full}</p>{line}</div>'

    first, rest = proteins[:TOP_PROTEINS], proteins[TOP_PROTEINS:]
    more = r2_style.more_steps("protein-rows", [one(p) for p in rest], "div", "plist")  # R2-STYLE
    return (f'<section class="section" id="proteins" aria-labelledby="proteins-title">'
            f'<h2 id="proteins-title">{W105}</h2><p class="section-desc">'
            f'{W96.format(k=len(first), n=num(row["proteins_total"]))}</p>'
            f'<div class="plist" id="protein-rows">{"".join(one(p) for p in first)}</div>{more}</section>')


# The parts of today's page the page's script looks up by id but that a
# disease page does not show (the search, the guide, its loading lines). They
# wait in a template, hidden and empty; the script puts them in the page,
# hidden, so it runs unchanged.
QUIET_PARTS = ('<div hidden data-part="quiet"><section id="home" hidden><form id="search-form">'
               '<input id="disease-search" aria-label="Disease" tabindex="-1"></form><p id="search-note"></p>'
               '<div id="did-you-mean"><div id="suggestions"></div></div><ol id="disease-matches"></ol>'
               '<button id="new-search" type="button" tabindex="-1"></button></section>'
               '<section id="guide" hidden></section><div id="loading"></div><div id="problem">'
               '<p id="problem-text"></p></div><p id="disease-database-name"></p></div>')


def _clue_parts() -> str:
    """The New clues panel's own parts, in templates: not drawn, not read, and
    holding no clue. The script puts them in place when it runs."""
    parts = live_parts()
    loading = (f'<div id="clues-loading" class="state-box" role="status">{parts["loading"]}</div>')
    # The print register's own heading is an h1 on today's page. Here it waits in a
    # template as an h2 marked data-h1 (one h1 per page); the script makes it an h1 again.
    register = parts["register"].replace('<h1 data-reg="disease"></h1>', '<h2 data-reg="disease" data-h1></h2>')
    problem = (f'<div id="clues-problem" class="state-box empty-box" role="alert" hidden><h3>{PROBLEM}</h3>'
               f'<p>{PROBLEM_TEXT}</p></div>')
    return (f'<template id="drawn-clues-panel">{loading}{problem}<div id="clues-drawn" hidden>'
            f'{parts["clue_panel"]}</div></template>\n'
            f'<template id="drawn-register">{register}</template>\n'
            f'<template id="drawn-quiet">{QUIET_PARTS}</template>\n')


def render(row: dict, record: dict, *, tab: str = "", order: str = "", recruiting: Optional[dict] = None,
           fingerprint: str = "", paper_url: str = "", with_structured_data: bool = False,
           medicine_links: Optional[Dict[str, str]] = None,
           protein_links: Optional[Dict[str, str]] = None, release: str = "", trials_href: str = "",
           lines: Optional[trial_lines.Lines] = None) -> str:
    """The whole page for one pages.sqlite row. Ticket G13: with_structured_data
    (default off) adds the JSON-LD block to the head of a listed page; off, the
    page is byte for byte what it was. Ticket MED3: medicine_links (medicine id ->
    slug; None unless MEDICINE_PAGES_ENABLED is on) makes those medicines' names
    links; None, the page is byte for byte what it was. Ticket PP-3: protein_links (protein id -> slug,
    from proteins.sqlite; None unless PROTEIN_PAGES_ENABLED is on) does the same for the top-proteins
    chips. Ticket TRIALS1: trials_href ("" unless TRIALS_PAGE_ENABLED is on) adds "See these on the trials page →"
    under the Recruiting now panel; "", the page is byte for byte what it was. Ticket INT1: lines
    (trial_lines.for_page) adds each trial row's sponsor and reason; None or {}, byte for byte what it was."""
    token = _MEDICINE_LINKS.set(medicine_links)
    protein_token = _PROTEIN_LINKS.set(protein_links)
    lines_token = _TRIAL_LINES.set(lines or {})
    med1_token = _MED1.set(medicine_action.page_data(row))
    try:
        return _render(row, record, tab, order, recruiting, fingerprint, paper_url, with_structured_data,
                       medicine_links is not None, release, trials_href)
    finally:
        _MED1.reset(med1_token)
        _TRIAL_LINES.reset(lines_token)
        _PROTEIN_LINKS.reset(protein_token)
        _MEDICINE_LINKS.reset(token)


def unlisted_line(disease_id: str, name: str) -> str:
    """The line on an unlisted page: W202, or LIST1's line for a process, trait or broad label."""
    entry = not_diseases.get(disease_id)
    if entry is not None:
        return W_LIST1.format(name=display_name(disease_id, name), kind=entry.kind)
    return W202.format(name=name)


def _render(row: dict, record: dict, tab: str, order: str, recruiting: Optional[dict], fingerprint: str,
            paper_url: str, with_structured_data: bool, linked: bool, release: str = "",
            trials_href: str = "") -> str:
    opening = first_tab(row)  # ticket FIRST1
    tab = tab if tab in TABS else opening
    order = "az" if order == "az" else ""
    facts = row["facts"]
    name = facts["disease"]["name"]
    shown_name = display_name(facts["disease"]["id"], name)
    # Ticket FIXR (V24): the crumb is the heading's own display name ("Asthma", not "asthma").
    crumb_name = shown_name
    title, description = title_and_description(row, recruiting)
    listed_page = row["level"] == LISTED
    approved, numbers = approved_panel(facts, shown_name, order, tab == "approved")
    studied, trials_count = trials_panel(facts, shown_name, tab == "trials")
    recruiting_shown = tab == "trials" and recruiting is not None and (recruiting.get("total") or 0) >= 1
    tabs = []
    for one in TABS:
        on = one == tab
        # Ticket D2-I: New clues too, from the build's count of the main clues (the browser writes the same
        # number). A pages file built before D2-I has no such column: the number stays empty, as it was.
        count = {"approved": numbers["approved"], "trials": trials_count, "clues": row.get("clues_main")}.get(one)
        number = f"({count})" if count is not None else ""
        kind = " clue" if one == "clues" else ""
        tabs.append(f'<a class="tab{kind}{" on" if on else ""}" id="tab-{one}" data-tab="{one}" '
                    f'href="{tab_href(one, order)}"{" aria-current=" + chr(34) + "true" + chr(34) if on else ""}>'
                    f'<span class="tab-name">{STAR if one == "clues" else ""}{TAB_NAMES[one]}</span> '
                    f'<span class="tab-count" data-part="count">{number}</span></a>')
    left_out = facts.get("left_out") or {}
    unlisted = "" if listed_page else f'<p class="unlisted">{esc(unlisted_line(facts["disease"]["id"], name))}</p>'
    main = f"""<section id="results" class="results">
    <div id="found">
      <nav aria-label="{W207}" id="breadcrumb"><ol class="crumbs"><li><a href="/">{BRAND}</a><span class="sep" aria-hidden="true">›</span></li><li><a href="{esc(_letter_href(shown_name))}">{W104}</a><span class="sep" aria-hidden="true">›</span></li><li><span aria-current="page">{esc(crumb_name)}</span></li></ol></nav>
      <p class="kind">{DISEASE_GLYPH}<span>{W106}</span></p>
      <h1 id="disease-title">{esc(shown_name)}</h1>
      <p class="muted under-name">{DISEASE_LINE}</p>
      {_about(without_hidden_description(facts["disease"]["id"], facts.get("about_disease") or {}), facts["disease"]["id"])}{unlisted}
      {top_actions()}
      {_tiles(row, order)}
      {_toc(row, order)}{first_tab_line(row)}
      <nav class="tabs" data-slot="tabs" id="tabs" aria-label="{TABS_LABEL}">
        {"".join(tabs)}
      </nav>
      {recruiting_panel(recruiting, tab == "trials", trials_href)}
      <p class="card-help" id="card-help"{_hidden(recruiting_shown)}><a href="/?guide=1">{CARD_HELP}</a></p>
      {approved}
      {studied}
      <section class="panel" data-slot="new-clues" id="panel-clues" aria-labelledby="tab-clues" data-nosnippet{_hidden(tab != "clues")}><noscript><div class="state-box empty-box"><p>{W206}</p></div></noscript></section>
      {_proteins(row)}{clingen_dosage.disease_section(row["id"], display_or_stored(row["id"], name))}{clingen_validity.disease_section(row["id"], display_or_stored(row["id"], name))}{orphanet_facts.disease_section(row["id"])}
      {_how_we_know(row, record)}
      <section aria-labelledby="left-out-title" class="section" data-slot="left-out">
        <h2 id="left-out-title">{LEFT_OUT_TITLE}</h2>
        <p class="section-desc">{LEFT_OUT_WORDS}</p>
        <div class="left-out">
          <div class="count"><strong id="count-not-approved">{esc(left_out.get("not_approved", 0))}</strong><span>{NOT_APPROVED_ANYWHERE}</span></div>
          <div class="count"><strong id="count-unclear-link">{esc(left_out.get("unclear_link", 0))}</strong><span>{UNCLEAR_LINK}</span></div>
        </div>
      </section>
    </div>
{_trials_checked(trials_checked_line(facts))}
  </section>"""
    feed_href = f"/disease/{row['slug']}/changes.xml"  # ticket CHG1
    main = what_changed.place_box(
        main, what_changed.box_html(what_changed.lines_for_disease(row["id"]), feed_href, TRIANGLE_SVG))
    canonical = f"{SITE}/disease/{row['slug']}"
    head = _head(title, description, canonical, "index" if listed_page else "noindex",
                 extra_css=(LINK_CSS if linked else "") + (PROTEIN_LINK_CSS if _PROTEIN_LINKS.get() else "") + SHARE_CSS
                 + (LABEL_LINE_CSS if has_lines(facts) else "")  # ticket SAFE8
                 + (trial_lines.CSS if _TRIAL_LINES.get() else "")  # ticket INT1
                 + (medicine_action.CSS if _MED1.get() else "")  # ticket MED1: bold verb and symbol, no new colour
                 + r2_style.CSS,  # ticket R2-STYLE: last, so the shared style holds
                 structured=structured_data(row, canonical) if with_structured_data else "",
                 share=True, feed_href=feed_href)
    footer = _footer(fingerprint, paper_url, release or row["release"])
    attrs = (f' data-page="disease" data-drawn-id="{esc(row["id"])}" data-release="{esc(row["release"])}"')
    tail = _script_opening_on(live_parts()["tail"], opening)
    if has_lines(facts):  # ticket SAFE8: this page's own copy of the script; no other page's changes
        tail = script_with_lines(tail)
    if _TRIAL_LINES.get():  # ticket INT1: the same, and the lines in a block before the script that reads them
        tail = trial_lines.data_block(_TRIAL_LINES.get()) + trial_lines.script_with_lines(tail)
    if _MED1.get():  # ticket MED1: before the page script, so its fetch of /api/clues is seen
        tail = medicine_action.data_block(_MED1.get()) + medicine_action.SCRIPT + tail
    return _shell(head, main, footer, attrs,
                  _clue_parts() + tail
                  + (link_script() if linked else "") + share_script() + DA2_SCRIPT + r2_style.script())


def _letter_href(name: str) -> str:
    """Ticket IX1 (D-1 note a: "Diseases" becomes a link once a list page
    exists). The letter page the name sits under, or /diseases.

    Ticket SEO1 (MAIN 10). /diseases/<letter> exists only when a listed disease
    starts with that letter, which is the same index diseases_letter checks.
    When that index is loaded and the letter is not in it, the link is
    /diseases, the page that does exist. With no index loaded, the letter
    path stays, as it did before an index was built."""
    from moonlight import disease_index  # here, not at the top: disease_index imports this file
    key = disease_index.letter_of(name)
    if not key:
        return "/diseases"
    from moonlight import api  # here, not at the top: api imports this file
    index = api._index
    if index is not None and key not in index.keys:
        return "/diseases"
    return disease_index.letter_path(key)


def _small_page(title: str, h1: str, body: str, fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    main = (f'<section id="results" class="results"><div id="found"><h1 id="disease-title">{h1}</h1>{body}</div>'
            f'<div class="page-actions"><a class="ghost-btn new-search" href="/">{NEW_SEARCH}</a></div></section>')
    head = _head(title, None, None, "noindex")
    return _shell(head, main, _footer(fingerprint, paper_url, release), ' data-page="small"', _umami_only())


def _umami_only() -> str:
    """The visit counter only (its guard and its tag): a small page has nothing for the page script to do."""
    tail = live_parts()["tail"]
    start = tail.index("<!-- Counting visits with Umami.")
    return tail[start:]


def not_found_page(fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    return _small_page(f"{W201} | {BRAND}", esc(W201), "", fingerprint, paper_url, release)


# Ticket GONE1. UNSIGNED: new words, Kashish signs before they go live.
W_GONE = "This page is no longer here."
W_GONE_SEARCH = "Search Moonlight to find the disease by name."


def gone_page(fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    """The 410 page of a retired address with no page to go to: the small page, with its New search link."""
    return _small_page(f"{W_GONE} | {BRAND}", esc(W_GONE), f"<p>{esc(W_GONE_SEARCH)}</p>", fingerprint, paper_url, release)


def did_you_mean_page(choices: Sequence[Tuple[str, str]], fingerprint: str = "", paper_url: str = "",
                      release: str = "") -> str:
    items = "".join(f'<li><a href="/disease/{esc(slug)}">{esc(capital(name))}</a></li>' for slug, name in choices)
    return _small_page(f"{DID_YOU_MEAN} | {BRAND}", DID_YOU_MEAN, f'<ul class="dym">{items}</ul>',
                       fingerprint, paper_url, release)


SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
