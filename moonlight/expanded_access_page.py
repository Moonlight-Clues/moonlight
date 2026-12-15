"""Ticket EA1. The expanded access list page, /expanded-access, drawn on the server, behind EXPANDED_ACCESS_ENABLED.

Design: the EXP1 canvas, "List page" boards (320, 390 and 768, light and dark, Inter and a wider font). Every word here
is new and UNSIGNED: each one is listed in moonlight/expanded_access_words.json, and while that file holds any row the
app will not start with the switch on (check_words below). When Shreshth signs, the rows move into words.json and that
file empties in the same pull request.

Off (the default): /expanded-access is the plain 404 of an address the site never had, the trials page and
/corrections are byte for byte what they were, and nothing here is read.

On: one row for each shown record (expanded_access.py decides which), under each department its decided disease pages
belong to, the others under Other. Every row is in the page with scripts off; the only script is the filter box, which
is not drawn without it. The trials landing page gets one line linking here, and each Reject is a row on /corrections.
"""

import html
import json
import pathlib
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from moonlight import disease_page, expanded_access
from moonlight.disease_index import X11 as TOP   # the signed word "Top", as on the A to Z letter pages
from moonlight.disease_page import BRAND, day_words, esc, num

PATH = "/expanded-access"
CANONICAL = disease_page.SITE + PATH  # ticket EA5
WORDS_FILE = pathlib.Path(__file__).resolve().parent / "expanded_access_words.json"
REGISTER = "https://clinicaltrials.gov/study/"
SHOWN_NAMES = 2               # names before "and N more"
OTHER_SLUG = "other"
CHIPS_ID = "ea-chips"          # ticket EA6: where "Top" goes back to: the department label and chips

# ---------------------------------------------------------------- the words
# Signed by Shreshth 2026-12-15 (ticket EAW1), in words.json; the four "What this does not mean" lines (NOT_LINES) are
# signed by Kashish 2026-12-15. expanded_access_words.json holds no row: the app does not start with the switch on
# while it holds one.
TITLE = "Expanded access records"
DESCRIPTION = ("Treatments still being studied that a company or hospital has told ClinicalTrials.gov it may provide "
               "outside a trial. A public register, not an offer.")
H1_START = "Expanded access records."
H1_GOLD = "A public register, not an offer."
SUB = ("Treatments still being studied that a company or hospital has told ClinicalTrials.gov it may provide "
       "outside a trial.")
NUMBER_LINE_ONE = "record shown here, listed as available."
NUMBER_LINE = "records shown here, each listed as available."
TEMPORARY_LINE = "{n} more shown, listed as temporarily not available."
CHECKED = "Checked on {date}. A record not confirmed in two years is left out."
FILTER_LABEL = "Filter by treatment or disease"
FILTER_HINT = "Type a name"
CLEAR = "Clear"
NO_MATCH = "No record matches “{q}”."
BY_DEPARTMENT = "By department"
NOT_TITLE = "What this does not mean"
NOT_LINES = ("These are records in a public register. They are not offers of treatment.",
             "A record says a company or hospital may provide a treatment outside a trial. It does not say who would "
             "be accepted.",
             "Moonlight cannot tell you whether a record is still open.",
             "Only a doctor can ask for it for their patient.")
PLACE_NOTE = ("A record that names several diseases is listed under each department those diseases belong to. "
              "Records Moonlight could not place are under Other.")
OTHER = "Other"
RECORD_ONE = "record"
RECORDS = "records"
HEADS = ("Treatment", "Disease", "Who the record covers", "Last confirmed", "Register record")
WHO = {"individual": "One patient at a time", "intermediate": "A group of patients",
       "treatment": "A wider group of patients"}
WHO_NONE = "Not given in the record"
CONFIRMED = "Confirmed {month}"
OLD = "over a year ago"
MORE = "and {n} more"
TEMPORARY_HEADING = "Temporarily not available"
SPONSORED_TITLE = "sponsored listings."
SPONSORED_LINE = "No record pays to be listed here or to be shown higher."
SOURCE_NOTE = ("Records from ClinicalTrials.gov, checked on {date}. A record is shown only after a person has read it. "
               "Some records are left out by hand. Each one is on the {corrections}, with the reason.")
CORRECTIONS_LINK = "Corrections page"
TRIALS_WAY = ("{link}: treatments still being studied that a company or hospital has told ClinicalTrials.gov it may "
              "provide outside a trial.")
TRIALS_WAY_LINK = "Expanded access records"
# The home page's sixth "Or browse" tile (EXP1 canvas, pass EXP1c, "Home browse grid"), drawn by home_v3.py while this
# switch is on: its name, and its line with the count of records this page shows. Signed by Shreshth 2026-12-15 (EA4).
HOME_TILE = "Expanded access"
HOME_TILE_LINE = "{n} records"
# The /corrections row of a Reject: its card line, then the decisions file's own reason, dated 15 Dec 2026. No names
# (ticket EAW1).
LEFT_OUT_LINE = "Expanded access record {nct} left out"
DECIDED_ON = "2026-12-15"

SEARCH_GLYPH = ('<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
                'stroke-linecap="round" aria-hidden="true" focusable="false"><circle cx="11" cy="11" r="7"/>'
                '<path d="M20 20l-3.5-3.5"/></svg>')


# ---------------------------------------------------------------- the unsigned-words gate

def unsigned_rows() -> list:
    """The rows of expanded_access_words.json: every word here that is not signed yet."""
    if not WORDS_FILE.exists():
        return []
    return list(json.loads(WORDS_FILE.read_text(encoding="utf-8")))


def check_words() -> None:
    """With the switch on, the app does not start while any word is unsigned (Kashish, 15 Dec 2026)."""
    rows = unsigned_rows()
    if rows:
        raise RuntimeError(f"{expanded_access.SETTING} is on, but moonlight/expanded_access_words.json still holds "
                           f"{len(rows)} unsigned words. Shreshth signs them, they move into words.json, then the "
                           f"switch can go on.")


def check_reasons(data: Optional["expanded_access.Data"] = None) -> None:
    """Every left-out record's reason is one of the five signed reasons (corrections_page.EXPANDED_ACCESS_REASONS,
    signed by Shreshth 2026-12-15), word for word; any other stops the app with the records that give it."""
    from moonlight import corrections_page
    data = data or expanded_access.current()
    wrong = [f"{item.nct}: {item.reason!r}" for item in data.left_out
             if item.reason not in corrections_page.EXPANDED_ACCESS_REASONS]
    if wrong:
        raise RuntimeError("A left-out expanded access record gives a reason that is not one of the five signed "
                           "reasons (corrections_page.EXPANDED_ACCESS_REASONS):\n" + "\n".join(wrong))


def check(data: Optional["expanded_access.Data"] = None) -> None:
    """Both gates: no unsigned word, and every left-out reason signed."""
    check_words()
    check_reasons(data)


# ---------------------------------------------------------------- the site's facts, handed in by api.py

class Site:
    """diseases: listed disease id -> (slug, shown name). placed: listed disease id -> department slugs, in
    departments.json's order. departments: (slug, name) in that order. medicines: medicine id -> slug of its listed
    page. trials_on: whether /trials is live (the band at the foot links to it only then)."""

    def __init__(self, diseases: Mapping[str, Tuple[str, str]], placed: Mapping[str, Sequence[str]],
                 departments: Sequence[Tuple[str, str]], medicines: Mapping[str, str],
                 extras: Mapping[str, str], trials_on: bool = False):
        self.diseases, self.placed, self.departments = diseases, placed, tuple(departments)
        self.medicines, self.extras, self.trials_on = medicines, extras, trials_on


def departments_of(entry: "expanded_access.Entry", site: Site) -> Tuple[str, ...]:
    """The department slugs of the record's decided disease pages that are listed, in the file's order; () is Other."""
    found = set()
    for disease_id in entry.disease_ids:
        if disease_id in site.diseases:
            found.update(site.placed.get(disease_id, ()))
    return tuple(slug for slug, _ in site.departments if slug in found)


def sections(data: "expanded_access.Data", site: Site) -> List[Tuple[str, str, List["expanded_access.Entry"]]]:
    """(slug, name, entries) for each department with a record, in the file's order, then Other."""
    by_slug: Dict[str, List] = {slug: [] for slug, _ in site.departments}
    other = []
    for entry in data.entries:
        slugs = departments_of(entry, site)
        for slug in slugs:
            by_slug[slug].append(entry)
        if not slugs:
            other.append(entry)
    out = [(slug, name, by_slug[slug]) for slug, name in site.departments if by_slug[slug]]
    if other:
        out.append((OTHER_SLUG, OTHER, other))
    return out


# ---------------------------------------------------------------- one row

def _some(items: Sequence[str]) -> Tuple[str, int]:
    """The first SHOWN_NAMES joined by "; " (already escaped and linked), and how many are left."""
    return "; ".join(items[:SHOWN_NAMES]), max(0, len(items) - SHOWN_NAMES)


def _more(left: int) -> str:
    return f' <span class="ea-mu">{esc(MORE.format(n=num(left)))}</span>' if left else ""


def month_words(month: str) -> str:
    year, number = month.split("-")
    return f"{disease_page.MONTHS[int(number) - 1]} {year}"


def who_words(entry: "expanded_access.Entry") -> str:
    return "; ".join(WHO[t] for t in entry.access_types) or WHO_NONE


def _treatment_cell(entry: "expanded_access.Entry", site: Site) -> str:
    slug = site.medicines.get(entry.medicine_ids[0]) if len(entry.medicine_ids) == 1 else None
    names = [f'<a href="/medicine/{esc(slug)}">{esc(t)}</a>' if slug else esc(t) for t in entry.treatments]
    shown, left = _some(names)
    return shown + _more(left)


def _disease_cell(entry: "expanded_access.Entry", site: Site) -> str:
    if entry.disease_ids:
        names = []
        for disease_id, name in zip(entry.disease_ids, entry.disease_names):
            listed = site.diseases.get(disease_id)
            names.append(f'<a href="/disease/{esc(listed[0])}">{esc(listed[1])}</a>' if listed
                         else esc(expanded_access.clean_name(name)))
    else:
        names = [esc(c) for c in entry.conditions]
    if not names:   # ticket EA7a: the register lists no condition; never an empty disease line
        return f'<span class="ea-gap">{esc(WHO_NONE)}</span>'
    shown, left = _some(names)
    return shown + _more(left)


def haystack(entry: "expanded_access.Entry", site: Site) -> str:
    """Every name the filter looks at, lower case: treatments, the register's conditions and the decided pages."""
    shown = [site.diseases[d][1] for d in entry.disease_ids if d in site.diseases]
    return " | ".join(list(entry.treatments) + list(entry.conditions) + list(entry.disease_names) + shown).casefold()


def row(entry: "expanded_access.Entry", site: Site) -> str:
    roll = f'<span class="ea-roll">{esc(entry.label)}</span>' if entry.label else ""
    old = f' <span class="ea-am">{esc(OLD)}</span>' if entry.amber else ""
    return (f'<li class="ea-row" data-ea="{esc(haystack(entry, site))}">'
            f'<div class="ea-med">{_treatment_cell(entry, site)}</div>'
            f'<div class="ea-dis">{_disease_cell(entry, site)}</div>'
            f'<div class="ea-who">{esc(who_words(entry))}{roll}</div>'
            f'<div class="ea-date">{esc(CONFIRMED.format(month=month_words(entry.confirmed)))}{old}</div>'
            f'<a class="ea-nct" href="{REGISTER}{esc(entry.nct)}" rel="noopener" target="_blank">{esc(entry.nct)}'
            f' <span aria-hidden="true">↗</span></a></li>')


def _list(entries: Iterable["expanded_access.Entry"], site: Site) -> str:
    heads = "".join(f"<span>{esc(h)}</span>" for h in HEADS)
    rows = "".join(row(e, site) for e in entries)
    return f'<div class="ea-head" aria-hidden="true">{heads}</div><ul class="ea-list">{rows}</ul>'


def _section(slug: str, name: str, entries: Sequence["expanded_access.Entry"], site: Site) -> str:
    available = [e for e in entries if e.available]
    paused = [e for e in entries if not e.available]
    word = RECORD_ONE if len(entries) == 1 else RECORDS
    parts = [f'<div data-ea-part>{_list(available, site)}</div>' if available else ""]
    if paused:
        parts.append(f'<div class="ea-paused" data-ea-part><h3>{esc(TEMPORARY_HEADING)}</h3>{_list(paused, site)}</div>')
    return (f'<section class="ea-sec" id="{esc(slug)}" aria-labelledby="{esc(slug)}-h" data-ea-sec>'
            f'<div class="ea-sec-head"><h2 id="{esc(slug)}-h">{esc(name)}</h2>'
            f'<p class="ea-cnt"><b>{num(len(entries))}</b> <span>{esc(word)}</span></p>'
            f'<a class="ea-top" href="#{CHIPS_ID}"><span aria-hidden="true">↑</span> {esc(TOP)}</a></div>{"".join(parts)}</section>')


# ---------------------------------------------------------------- the page

CSS = """
/* Ticket EA1: the expanded access list page (EXP1 canvas, List page). */
.ea-page{display:flex;flex-direction:column;gap:18px;min-width:0;--ea-amber:#7A5208;--ea-amber-bg:#FBF1DC}
.ea-page [hidden]{display:none!important}
.ea-sky{background:var(--night-band,#101F31);box-shadow:0 0 0 100vmax var(--night-band,#101F31);clip-path:inset(0 -100vmax);margin-top:-28px;padding:16px 0 26px;display:flex;flex-direction:column;gap:14px;color:#F5F0E8;min-width:0}
.ea-crumb{display:inline-flex;align-items:center;min-height:44px;font-size:13px;color:#F5F0E8}
.ea-sky h1{font-size:32px;line-height:1.1;font-weight:700;letter-spacing:-.03em;color:#fff;margin:0;text-wrap:balance;overflow-wrap:anywhere}
.ea-sky h1 em{font-style:normal;color:#E9B45B}
.ea-sub{margin:10px 0 0;font-size:15.5px;line-height:1.5;color:#E6DFD3}
.ea-number{font-family:"Space Grotesk",system-ui,-apple-system,"Segoe UI",sans-serif;font-weight:700;font-size:76px;line-height:.95;letter-spacing:-.04em;color:#E9B45B}
.ea-number-line{font-family:"Space Grotesk",system-ui,sans-serif;font-weight:500;font-size:20px;line-height:1.25;margin:4px 0 6px;color:#E6DFD3}
.ea-number-fact{font-size:13px;line-height:1.5;margin:0;color:#C4D2D9}
.ea-label{display:block;font-size:12px;color:#C4D2D9;margin:0 0 5px}
.ea-box{display:flex;align-items:center;gap:10px;min-height:52px;padding:0 6px 0 14px;border-radius:12px;background:#fff;color:#101F31}
.ea-box svg{color:#2F7778;flex:none}
.ea-box input{flex:1;min-width:0;border:0;outline:0;background:transparent;color:#101F31;font-size:16px;min-height:44px;padding:0}
.ea-box input::placeholder{color:#566877}
.ea-clear{flex:none;display:inline-flex;align-items:center;min-height:44px;padding:0 10px;border:0;background:none;color:#2F7778;font-size:14px;font-weight:650;cursor:pointer}
.ea-box:focus-within,.ea-chip:focus-visible,.ea-crumb:focus-visible,.ea-clear:focus-visible{outline:3px solid #E9B45B;outline-offset:2px}
.ea-none{margin:12px 0 0;font-size:15px;color:#fff}
.ea-by{margin-top:14px}
.ea-chips{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.ea-chip{display:inline-flex;align-items:center;gap:7px;min-height:44px;max-width:100%;box-sizing:border-box;padding:6px 14px;border:1px solid #3B5068;border-radius:22px;color:#fff;text-decoration:none;font-size:14px;line-height:1.25}
.ea-chip b{font-weight:650}.ea-chip span{color:#C4D2D9}
.ea-chip:hover{border-color:#E9B45B}
.ea-not{background:var(--paper);border:1px solid var(--line);border-left:4px solid var(--teal);border-radius:0 12px 12px 0;padding:12px 16px}
.ea-not h2{font-family:"Space Grotesk",system-ui,sans-serif;font-size:16px;line-height:1.3;margin:0 0 4px}
.ea-not ul{margin:0;padding-left:18px;font-size:13.5px;line-height:1.5}
.ea-note{font-size:12.5px;line-height:1.5;color:var(--muted);margin:0}
.ea-sec{min-width:0;scroll-margin-top:var(--ea-below-band)}
.ea-page{--ea-below-band:96px}
#ea-chips{scroll-margin-top:var(--ea-below-band)}#ea-chips:focus{outline:0}#ea-chips:focus-visible{outline:3px solid #E9B45B;outline-offset:4px;border-radius:8px}
.ea-sec-head{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;margin:0 0 8px}
.ea-sec-head h2{flex:1 1 auto}
.ea-top{flex:none;align-self:center;margin-left:-4px;display:inline-flex;align-items:center;justify-content:flex-end;min-height:44px;min-width:44px;font-size:12px;color:var(--teal-text);text-decoration:none;white-space:nowrap}
.ea-top:hover{text-decoration:underline;text-underline-offset:3px}.ea-top:focus-visible{outline:3px solid #E9B45B;outline-offset:2px}
.ea-fab{position:fixed;right:max(14px,env(safe-area-inset-right));bottom:max(14px,env(safe-area-inset-bottom));z-index:8;width:52px;height:52px;border-radius:50%;border:2px solid #E9B45B;background:#101F31;color:#fff;box-shadow:0 3px 12px rgba(16,31,49,.35);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:0;padding:0;font:650 12px/1.1 system-ui,-apple-system,"Segoe UI",sans-serif;cursor:pointer}
.ea-fab span{font-size:16px;line-height:1}
.ea-fab:focus-visible{outline:3px solid #E9B45B;outline-offset:3px}
.ea-fab[hidden]{display:none}
@media(min-width:1024px){.ea-fab{display:none}}
.ea-sec-head h2{font-family:"Space Grotesk",system-ui,sans-serif;font-size:22px;line-height:1.15;letter-spacing:-.02em;color:var(--teal-text);margin:0;overflow-wrap:anywhere;min-width:0}
.ea-cnt{margin:0;text-align:right;flex:none}
.ea-cnt b{display:block;font-family:"Space Grotesk",system-ui,sans-serif;font-size:30px;line-height:1;letter-spacing:-.03em}
.ea-cnt span{display:block;font-size:12px;color:var(--muted)}
.ea-head{display:none}
.ea-list{list-style:none;margin:0;padding:0 12px;background:var(--paper);border:1px solid var(--line);border-radius:14px}
.ea-row{padding:10px 0 2px;border-top:1px solid var(--line);min-width:0}
.ea-row:first-child{border-top:0}
.ea-med{font-weight:650;font-size:16px;line-height:1.35;overflow-wrap:anywhere}
.ea-dis{font-size:14px;line-height:1.4;overflow-wrap:anywhere;margin-top:2px}
.ea-who,.ea-date,.ea-gap{font-size:12.5px;color:var(--muted);line-height:1.4;overflow-wrap:anywhere}
.ea-who{margin-top:4px}
.ea-roll{display:block;color:var(--navy);font-weight:650;margin-top:1px}
.ea-mu{color:var(--muted)}
.ea-am{color:var(--ea-amber);background:var(--ea-amber-bg);border-radius:4px;padding:0 4px;font-weight:650;white-space:nowrap}
.ea-nct{display:inline-flex;align-items:center;min-height:44px;font-weight:650;font-size:14px;white-space:nowrap}
.ea-paused{margin-top:12px}
.ea-paused h3{font-size:15px;margin:0 0 6px}
.ea-zero{display:flex;align-items:center;gap:16px;background:var(--night-band,#101F31);color:#F5F0E8;border-radius:14px;padding:14px 18px}
.ea-zero>b{font-family:"Space Grotesk",system-ui,sans-serif;font-weight:700;font-size:56px;line-height:1;color:#E9B45B}
.ea-zero strong{display:block;font-family:"Space Grotesk",system-ui,sans-serif;font-size:19px;line-height:1.2}
.ea-zero span{display:block;font-size:13.5px;line-height:1.45;color:#E6DFD3}
.ea-small{margin:0;font-size:12.5px;line-height:1.5;color:var(--muted)}
.ea-band{background:#E9B45B;box-shadow:0 0 0 100vmax #E9B45B;clip-path:inset(0 -100vmax);color:#101F31;padding:28px 0;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:16px}
.ea-band p{font-family:"Space Grotesk",system-ui,sans-serif;font-weight:700;font-size:26px;line-height:1.15;letter-spacing:-.03em;margin:0}
.ea-band a{display:inline-flex;align-items:center;min-height:48px;padding:0 20px;border-radius:10px;background:#101F31;color:#fff;font-weight:650;font-size:15px;text-decoration:none;white-space:nowrap}
.ea-band a:focus-visible{outline:3px solid #101F31;outline-offset:3px}
@media(min-width:760px){
.ea-sky{margin-top:-44px;padding:30px 0 34px;display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);column-gap:36px;align-items:center}
.ea-big{grid-column:2;grid-row:1/3}.ea-tools{grid-column:1}
.ea-sky h1{font-size:40px}.ea-number{font-size:112px}.ea-number-line{font-size:22px}
.ea-head,.ea-row{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1.3fr) minmax(0,1fr) 132px 138px;column-gap:14px;align-items:start}
.ea-head{padding:0 12px 6px;font-size:12px;color:var(--muted);font-weight:650}
.ea-row{padding:10px 0}
.ea-dis,.ea-who{margin-top:0}.ea-who,.ea-date,.ea-gap{font-size:13px}.ea-nct{margin-top:-12px}
}
@media screen and (prefers-color-scheme:dark){html:not([data-mode="light"]) .ea-page{--ea-amber:#E9B45B;--ea-amber-bg:#3A3320}html:not([data-mode="light"]) .ea-fab{background:#E9B45B;border-color:#fff;color:#101F31}}
@media screen{html[data-mode="dark"] .ea-page{--ea-amber:#E9B45B;--ea-amber-bg:#3A3320}html[data-mode="dark"] .ea-fab{background:#E9B45B;border-color:#fff;color:#101F31}}
@media print{.ea-filter,.ea-band a,.ea-top,.ea-fab{display:none!important}}
"""

# The filter. Only help: with scripts off it is not drawn, and every row is in the page.
SCRIPT = """<script>(function(){
var f=document.getElementById("ea-filter");if(!f)return;f.hidden=false;
var q=document.getElementById("ea-q"),c=document.getElementById("ea-clear"),none=document.getElementById("ea-none"),
rows=[].slice.call(document.querySelectorAll("[data-ea]")),secs=[].slice.call(document.querySelectorAll("[data-ea-sec],[data-ea-part],[data-ea-chip]"));
function run(){var v=q.value.trim().toLowerCase(),any=false;c.hidden=!v;
rows.forEach(function(r){var on=!v||r.getAttribute("data-ea").indexOf(v)>=0;r.hidden=!on;if(on)any=true});
secs.forEach(function(s){var id=s.getAttribute("data-ea-chip"),box=id?document.getElementById(id):s;
s.hidden=!!(box&&!box.querySelector("[data-ea]:not([hidden])"))});
if(v&&!any){none.textContent=none.getAttribute("data-words").replace("{q}",q.value.trim());none.hidden=false}else{none.hidden=true}}
q.addEventListener("input",run);c.addEventListener("click",function(){q.value="";run();q.focus()});
})()</script>"""

# Ticket EA6: the round Top button for phones and tablets (CSS hides it from 1024 px). Made by the script, so with scripts
# off there is no dead button; the "Top" links in each heading still work. It shows once the chips have scrolled off
# above the screen, and takes the reader back to them and moves focus there.
FAB_SCRIPT = ("<script>(function(){var t=document.getElementById(\"" + CHIPS_ID + "\");if(!t)return;"
              "var b=document.createElement(\"button\");b.type=\"button\";b.className=\"ea-fab\";b.hidden=true;"
              "b.innerHTML='<span aria-hidden=\"true\">\\u2191</span>'+" + json.dumps(TOP) + ";document.body.appendChild(b);"
              "function check(){b.hidden=!(t.getBoundingClientRect().bottom<0)}"
              "if(\"IntersectionObserver\" in window){new IntersectionObserver(function(e){"
              "b.hidden=e[0].isIntersecting||e[0].boundingClientRect.bottom>=0},{threshold:0}).observe(t)}"
              "else{addEventListener(\"scroll\",check,{passive:true});check()}"
              "b.addEventListener(\"click\",function(){var m=matchMedia(\"(prefers-reduced-motion: reduce)\").matches;"
              "t.scrollIntoView({behavior:m?\"auto\":\"smooth\",block:\"start\"});t.focus({preventScroll:true})})})()</script>")


def body(data: "expanded_access.Data", site: Site) -> str:
    """The page's main part."""
    groups = sections(data, site)
    available = sum(1 for e in data.entries if e.available)
    paused = len(data.entries) - available
    date = day_words(data.pin_date)
    chips = "".join(f'<li data-ea-chip="{esc(slug)}"><a class="ea-chip" href="#{esc(slug)}"><b>{esc(name)}</b> '
                    f'<span>{num(len(entries))}</span></a></li>' for slug, name, entries in groups)
    temporary = f'<p class="ea-number-fact">{esc(TEMPORARY_LINE.format(n=num(paused)))}</p>' if paused else ""
    not_lines = "".join(f"<li>{esc(line)}</li>" for line in NOT_LINES)
    corrections = f'<a href="/corrections">{esc(CORRECTIONS_LINK)}</a>'
    band = (f'<section class="ea-band"><p>{disease_page_band()}</p><a href="/trials">{esc(_trials_band_button())} '
            f'<span aria-hidden="true">→</span></a></section>' if site.trials_on else "")
    return (
        f'<div class="ea-page" id="expanded-access">'
        f'<section class="ea-sky" aria-labelledby="ea-h1">'
        f'<div class="ea-lead"><a class="ea-crumb" href="/">{BRAND}</a>'
        f'<h1 id="ea-h1">{esc(H1_START)} <em>{esc(H1_GOLD)}</em></h1><p class="ea-sub">{esc(SUB)}</p></div>'
        f'<div class="ea-big"><div class="ea-number">{num(available)}</div>'
        f'<p class="ea-number-line">{esc(NUMBER_LINE_ONE if available == 1 else NUMBER_LINE)}</p>{temporary}'
        f'<p class="ea-number-fact">{esc(CHECKED.format(date=date))}</p></div>'
        f'<div class="ea-tools"><div class="ea-filter" id="ea-filter" hidden role="search">'
        f'<label class="ea-label" for="ea-q">{esc(FILTER_LABEL)}</label>'
        f'<div class="ea-box">{SEARCH_GLYPH}<input id="ea-q" type="search" autocomplete="off" maxlength="100" '
        f'placeholder="{esc(FILTER_HINT)}"><button class="ea-clear" id="ea-clear" type="button" hidden>{esc(CLEAR)}'
        f'</button></div><p class="ea-none" id="ea-none" role="status" hidden data-words="{esc(NO_MATCH)}"></p></div>'
        f'<div id="{CHIPS_ID}" tabindex="-1"><p class="ea-label ea-by" id="ea-by">{esc(BY_DEPARTMENT)}</p>'
        f'<nav aria-labelledby="ea-by"><ul class="ea-chips">{chips}</ul></nav></div></div></section>'
        f'<section class="ea-not" aria-labelledby="ea-not-h"><h2 id="ea-not-h">{esc(NOT_TITLE)}</h2><ul>{not_lines}</ul>'
        f'</section><p class="ea-note">{esc(PLACE_NOTE)}</p>'
        + "".join(_section(slug, name, entries, site) for slug, name, entries in groups) +
        f'<div class="ea-zero"><b aria-hidden="true">0</b><div><strong>0 {esc(SPONSORED_TITLE)}</strong>'
        f'<span>{esc(SPONSORED_LINE)}</span></div></div>'
        f'<p class="ea-small">{esc(SOURCE_NOTE).format(date=esc(date), corrections=corrections)}</p>'
        f'{band}</div>')


def disease_page_band() -> str:
    from moonlight import trials_page  # the trials page's own band words, already on the site
    return trials_page.BAND


def _trials_band_button() -> str:
    from moonlight import trials_page
    return trials_page.BAND_BUTTON


def page(data: "expanded_access.Data", site: Site) -> str:
    """The whole page. Ticket EA5: indexable, with its canonical address, and in sitemap-expanded-access.xml."""
    head = disease_page._head(f"{TITLE} | {BRAND}", DESCRIPTION, CANONICAL, "index", extra_css=CSS)
    footer = disease_page._footer(**site.extras)
    return disease_page._shell(head, body(data, site), footer, ' data-page="expanded-access"',
                               disease_page._umami_only() + SCRIPT + FAB_SCRIPT)


def sitemap_text() -> str:
    """sitemap-expanded-access.xml (ticket EA5): /expanded-access and nothing else."""
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"<url><loc>{esc(CANONICAL)}</loc></url>\n</urlset>\n")


# ---------------------------------------------------------------- the trials page's one line

def trials_line() -> str:
    link = f'<a href="{PATH}">{esc(TRIALS_WAY_LINK)}</a>'
    return f'<p class="t-small ea-way">{esc(TRIALS_WAY).format(link=link)}</p>'


_band_start = '<section class="t-band">'


def with_trials_line(page_text: str) -> str:
    """The /trials landing page, with its line just above the gold band (after the source and caution lines)."""
    at = page_text.find(_band_start)
    if at < 0:
        return page_text
    return page_text[:at] + trials_line() + page_text[at:]


# ---------------------------------------------------------------- /corrections

def corrections_rows(data: Optional["expanded_access.Data"] = None) -> List[Tuple[str, str, str, Tuple[str, ...], str]]:
    """(date, disease, medicine, lines, source) for each Reject: the register's conditions and treatment names, the
    card line and the decisions file's reason (no names, ticket EAW1); the source is the register record."""
    data = data or expanded_access.current()
    check_reasons(data)
    return [(DECIDED_ON, "; ".join(item.conditions), "; ".join(item.treatments),
             (LEFT_OUT_LINE.format(nct=item.nct), item.reason), REGISTER + item.nct)
            for item in data.left_out]
