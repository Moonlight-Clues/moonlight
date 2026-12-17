"""Ticket EA2. The expanded access box on disease and medicine pages, and the trial-card row that links to it.

Design: the EXP1 canvas (pass EXP1c), boards "Open box on a disease page", "Box: medicine page, no trials, none",
"Row states", "Scripts off" and "Trial card link". Behind EXPANDED_ACCESS_ENABLED (expanded_access.enabled()), which
stays off. Off, nothing here is read and every page is byte for byte what it was: api.py calls the with_* functions
below only while the switch is on, and each one only adds to a page that is already drawn.

What is drawn comes from EA1's data module and nothing else: expanded_access.current()'s shown entries, each with
the disease and medicine pages the decisions file's "Pages to show" names (pinned to ids in
expanded_access_pages.json). Nothing is matched here. A Reject, a Look closer and a record the file does not name
are not in those entries, so they cannot reach a page.

Words: the box's own words (the safety lines by Kashish, the rest by Shreshth, 2026-12-15) are in
expanded_access_box_words.py and words.json. The title, the temporary heading and the checked line are the list
page's signed words (expanded_access_page). Nothing here is in the holding file, expanded_access_words.json.

The box:
- On a disease page, directly under Recruiting now; on a medicine page, above the tabs. A <details>, closed.
- Drawn when the page has at least one shown record, whether or not a trial is recruiting. No record: not drawn.
- Inside: the safety block first, then compact rows (treatment, disease, who the record covers, last confirmed
  month, register link). Three rows, then "Show all {n}", a second <details>, so it works with scripts off.
- Records listed as temporarily not available sit under their own heading, "Temporarily not available ({n})".
- On a wide page (WIDE below), the wide-group line.
- A row on a disease page leads with that page's own disease. A name never links to the page it is on.

The trial-card row, "An expanded access record is linked to this trial": on a trial card whose trial is one of a drawn
record's linked trials. On a disease page the cards are the Recruiting now rows (drawn by the page's script, so the
row is added by this module's small script, from the box's own data); on /trials they are drawn by the server.
"""

import json
import re
import urllib.parse
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from moonlight import expanded_access, expanded_access_page as eap
from moonlight.expanded_access_box_words import (COUNT_MANY, COUNT_NONE, COUNT_ONE, K1, K2, K3, K8, LIST_LINK,
                                                 STATUS_AVAILABLE, STATUS_TEMPORARY, TRIAL_ROW, TRIAL_UNDER, WIDE_LINE)
from moonlight.medicine_page import SHOW_ALL     # "Show all {n}", already signed
from moonlight.protein_page import P9 as SHOWING  # "Showing {k} of {n}.", already signed
from moonlight.disease_page import TAP_CLOSE, TAP_OPEN, day_words, esc, num

BOX_ID = "expanded-access"
SHOWN_FIRST = 3               # rows before "Show all {n}"

# The title, the temporary heading and the checked line are the list page's own words, signed by Shreshth
# 2026-12-15 (ticket EAW1): eap.TITLE, eap.TEMPORARY_HEADING (with the count after it) and eap.CHECKED. The box adds
# no word of its own that is not signed.

# The wide pages: disease id -> the department slug the wide-group line names. A hand list (not words): Cancer is the
# one the boards draw. check() stops the app if a slug is not a department. The departments' names are handed in by
# api.py (departments.py), as the list page's are.
WIDE = {"MONDO_0004992": "oncology"}


def check(departments: Mapping[str, str]) -> None:
    """Every department WIDE names is one of departments.json's (departments: slug -> name)."""
    slugs = set(departments)
    wrong = sorted(slug for slug in WIDE.values() if slug not in slugs)
    if wrong:
        raise RuntimeError(f"expanded_access_box.WIDE names departments that are not in departments.json: {wrong}")


# ---------------------------------------------------------------- which records a page draws

def for_disease(data: "expanded_access.Data", disease_id: str) -> List["expanded_access.Entry"]:
    """The shown records whose decided pages name this disease, in the data's order (newest confirmed first)."""
    return [e for e in data.entries if disease_id in e.disease_ids]


def for_medicine(data: "expanded_access.Data", ids: Iterable[str]) -> List["expanded_access.Entry"]:
    """The shown records whose decided pages name this medicine or one of its forms (ids: the family's ids)."""
    family = set(ids)
    return [e for e in data.entries if family & set(e.medicine_ids)]


# ---------------------------------------------------------------- one row

class Here:
    """The page a box is on. kind: "disease" or "medicine". page_id: the disease id, or the medicine's family ids.
    name: the page's own shown name (a disease page's first name in each row). diseases: listed disease id ->
    (slug, shown name). medicines: medicine or form id -> the slug of its listed page. departments: department slug ->
    name, for the wide-group line."""

    def __init__(self, kind: str, page_ids: Sequence[str], name: str, diseases: Mapping[str, Tuple[str, str]],
                 medicines: Mapping[str, str], departments: Optional[Mapping[str, str]] = None):
        self.kind, self.page_ids, self.name = kind, tuple(page_ids), name
        self.diseases, self.medicines, self.departments = diseases, medicines, departments or {}


def _some(items: Sequence[str]) -> str:
    shown = "; ".join(items[:eap.SHOWN_NAMES])
    left = max(0, len(items) - eap.SHOWN_NAMES)
    return shown + (f' <span class="eab-mu">{esc(eap.MORE.format(n=num(left)))}</span>' if left else "")


def treatment_cell(entry: "expanded_access.Entry", here: Here) -> str:
    """The list page's treatment cell, except that on the medicine's own page no name links."""
    slug = None
    if len(entry.medicine_ids) == 1 and not (here.kind == "medicine" and entry.medicine_ids[0] in here.page_ids):
        slug = here.medicines.get(entry.medicine_ids[0])
    return _some([f'<a href="/medicine/{esc(slug)}">{esc(t)}</a>' if slug else esc(t) for t in entry.treatments])


def disease_cell(entry: "expanded_access.Entry", here: Here) -> str:
    """The decided disease pages, linked where listed. On a disease page its own disease comes first, unlinked."""
    if not entry.disease_ids:
        if not entry.conditions:   # ticket EA7a: the register lists no condition; never an empty disease line
            return f'<span class="eab-gap">{esc(eap.WHO_NONE)}</span>'
        return _some([esc(c) for c in entry.conditions])
    names = []
    own = [p for p in zip(entry.disease_ids, entry.disease_names) if here.kind == "disease" and p[0] in here.page_ids]
    others = [p for p in zip(entry.disease_ids, entry.disease_names) if p not in own]
    for disease_id, name in own:  # ticket EA7b: muted, so the page's own disease reads as where you are
        names.append(f'<span class="eab-own">{esc(here.name or expanded_access.clean_name(name))}</span>')
    for disease_id, name in others:
        listed = here.diseases.get(disease_id)
        names.append(f'<a href="/disease/{esc(listed[0])}">{esc(listed[1])}</a>' if listed
                     else esc(expanded_access.clean_name(name)))
    return _some(names)


def row(entry: "expanded_access.Entry", here: Here) -> str:
    """One compact row: the list page's five parts, its rollover label and its amber words."""
    roll = f'<span class="eab-roll">{esc(entry.label)}</span>' if entry.label else ""
    old = f' <span class="eab-am">{esc(eap.OLD)}</span>' if entry.amber else ""
    return (f'<li class="eab-row" data-eab-nct="{esc(entry.nct)}">'
            f'<div class="eab-med">{treatment_cell(entry, here)}</div>'
            f'<div class="eab-dis">{disease_cell(entry, here)}</div>'
            f'<div class="eab-who">{esc(eap.who_words(entry))}{roll}</div>'
            f'<div class="eab-date">{esc(eap.CONFIRMED.format(month=eap.month_words(entry.confirmed)))}{old}</div>'
            f'<a class="eab-nct" href="{eap.REGISTER}{esc(entry.nct)}" rel="noopener" target="_blank">'
            f'{esc(entry.nct)} <span aria-hidden="true">↗</span></a></li>')


def _rows(entries: Sequence["expanded_access.Entry"], here: Here, part: str) -> str:
    """Three rows, then the rest in a second fold that opens with scripts off. "Showing {k} of {n}." only while
    rows are hidden (ticket EA7b)."""
    heads = "".join(f"<span>{esc(h)}</span>" for h in eap.HEADS)
    first = "".join(row(e, here) for e in entries[:SHOWN_FIRST])
    out = f'<div class="eab-head" aria-hidden="true">{heads}</div><ul class="eab-list">{first}</ul>'
    rest = entries[SHOWN_FIRST:]
    if rest:
        n = num(len(entries))
        out += (f'<details class="eab-all" id="{BOX_ID}-{part}-all"><summary class="eab-more">'
                f'<span class="eab-count">{esc(SHOWING.format(k=num(SHOWN_FIRST), n=n))}</span>'
                f'<span class="eab-show">{esc(SHOW_ALL.format(n=n))}</span></summary>'
                f'<ul class="eab-list eab-rest">{"".join(row(e, here) for e in rest)}</ul></details>')
    return out


def wide_line(here: Here) -> str:
    if here.kind != "disease":
        return ""
    slug = next((WIDE[i] for i in here.page_ids if i in WIDE), None)
    if not slug:
        return ""
    department = here.departments.get(slug, "")
    if not department:
        return ""
    # The signed line names the page twice: the first {name} as the page writes it, the second in lower case
    # ("one kind of cancer"; MAIN 14, PR 531).
    first, rest = WIDE_LINE.split("{name}", 1)
    line = (first + "{name}" + rest.replace("{name}", "{lower}")).format(
        name=here.name, lower=here.name.lower(), department=department)
    return f'<p class="eab-wide">{esc(line)}</p>'


def _linked(entries: Sequence["expanded_access.Entry"]) -> Dict[str, str]:
    """Linked trial -> "available" or "temporary", for the trial-card rows. A trial two drawn records link to is
    "available" if either is."""
    found: Dict[str, str] = {}
    for entry in entries:
        for nct in entry.linked_trials:
            if found.get(nct) != "available":
                found[nct] = "available" if entry.available else "temporary"
    return found


def box(entries: Sequence["expanded_access.Entry"], here: Here, pin_date: str) -> str:
    """The closed box, or "" when the page has no record."""
    if not entries:
        return ""
    available = [e for e in entries if e.available]
    paused = [e for e in entries if not e.available]
    n = len(available)
    count = COUNT_NONE if not n else COUNT_ONE if n == 1 else COUNT_MANY.format(n=num(n))
    parts = [f'<p class="eab-safe"><b>{esc(K1)}</b> {esc(K2)} {esc(K3)} {esc(K8)}</p>']
    if available:
        parts.append(_rows(available, here, "available"))
    if paused:
        parts.append(f'<div class="eab-temp"><h3 class="eab-temp-h">{esc(eap.TEMPORARY_HEADING)} ({num(len(paused))})'
                     f'</h3>{_rows(paused, here, "temporary")}</div>')
    parts.append(wide_line(here))
    parts.append(f'<a class="eab-idx" href="{eap.PATH}">{esc(LIST_LINK)} <span aria-hidden="true">→</span></a>')
    parts.append(f'<p class="eab-src">{esc(eap.CHECKED.format(date=day_words(pin_date)))}</p>')
    trials = esc(json.dumps(_linked(entries), sort_keys=True, separators=(",", ":")))
    words = esc(json.dumps({"row": TRIAL_ROW, "available": trial_under("available"),
                            "temporary": trial_under("temporary")}, separators=(",", ":")))
    return (f'<details class="eab" id="{BOX_ID}" data-eab-trials="{trials}" data-eab-words="{words}">'
            f'<summary class="eab-sum"><i class="eab-tri" aria-hidden="true"></i><span class="eab-t">'
            f'<span>{esc(eap.TITLE)}</span><small>{esc(count)}</small></span>'
            f'<span class="eab-tap eab-tap-open">{TAP_OPEN}</span><span class="eab-tap eab-tap-close">{TAP_CLOSE}'
            f'</span></summary><div class="eab-in">{"".join(parts)}</div></details>')


# ---------------------------------------------------------------- the trial-card row

def trial_under(state: str) -> str:
    """The line under the trial-card row: its status, then that it is a register record."""
    return TRIAL_UNDER.format(status=STATUS_AVAILABLE if state == "available" else STATUS_TEMPORARY)


def trial_row(state: str, href: str) -> str:
    small = trial_under(state)
    return (f'<a class="t-ea" href="{esc(href)}"><span><b>{esc(TRIAL_ROW)}</b><small>{esc(small)}</small></span>'
            f'<i aria-hidden="true">→</i></a>')


# ---------------------------------------------------------------- the CSS and the one script

CSS = """
/* Ticket EA2: the expanded access box (EXP1 canvas, pass EXP1c). */
.eab{--eab-amber:#7A5208;--eab-amber-bg:#FBF1DC;background:var(--paper);border:1px solid var(--line);border-radius:12px;margin:14px 0;min-width:0}
.eab>summary{display:flex;align-items:center;gap:10px;min-height:60px;padding:8px 14px;cursor:pointer;list-style:none}
.eab>summary::-webkit-details-marker{display:none}
.eab>summary:focus-visible,.eab-more:focus-visible{outline:3px solid var(--focus,#E9B45B);outline-offset:2px}
.eab-tri{width:9px;height:9px;flex:none;border-right:2px solid var(--teal-text);border-bottom:2px solid var(--teal-text);transform:rotate(-45deg)}
.eab[open]>summary .eab-tri{transform:rotate(45deg);margin-top:-4px}
.eab-t{flex:1;min-width:0;font-weight:700;font-size:16px;line-height:1.3}
.eab-t>span{display:block}.eab-t small{display:block;font-weight:400;font-size:12.5px;color:var(--muted)}
.eab-tap{display:none;font-size:12px;color:var(--teal-text);font-weight:650;white-space:nowrap}
.eab-in{border-top:1px solid var(--line);padding:12px 14px}
.eab-safe{margin:0 0 6px;padding:9px 12px;border-radius:8px;background:var(--mist);font-size:13px;line-height:1.45}
.eab-safe b{display:block;margin-bottom:2px}
.eab-head{display:none}
.eab-list{list-style:none;margin:0;padding:0}
.eab-row{padding:8px 0 0;border-top:1px solid var(--line);min-width:0}
.eab-list:not(.eab-rest)>.eab-row:first-child{border-top:0}
.eab-med{font-weight:650;font-size:15.5px;line-height:1.35;overflow-wrap:anywhere}
/* Ticket FIX2 (V21, V26): a treatment name's link is a 44 px tap, as /corrections "Source record": the area is drawn
   around it and takes no room, so the text, its line and the row keep their height. Only 8 px above the link (inside
   the row's own top space), the rest below it, so it reaches no link in the row before; a disease link under it in the
   same row sits above the area and keeps its own tap. */
.eab-med a{position:relative}
.eab-med a::after{content:"";position:absolute;left:0;right:0;top:-8px;bottom:-8px;min-height:44px}
.eab-dis a{position:relative}
.eab-dis{font-size:14px;line-height:1.4;overflow-wrap:anywhere;margin-top:2px}
.eab-who,.eab-date,.eab-gap{font-size:12.5px;color:var(--muted);line-height:1.4;overflow-wrap:anywhere}
.eab-who{margin-top:4px}
.eab-roll{display:block;color:var(--navy);font-weight:650;margin-top:1px}
.eab-mu{color:var(--muted)}
.eab-own{color:var(--muted)}
.eab-am{color:var(--eab-amber);background:var(--eab-amber-bg);border-radius:4px;padding:0 4px;font-weight:650;white-space:nowrap}
.eab-nct{display:inline-flex;align-items:center;gap:4px;min-height:44px;font-weight:650;font-size:14px;white-space:nowrap}
.eab-all>summary{list-style:none}.eab-all>summary::-webkit-details-marker{display:none}
.eab-more{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:4px;cursor:pointer}
.eab-count{font-size:13px;color:var(--muted);margin:6px 0 0}
.eab-show{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border:1px solid var(--teal-text);border-radius:999px;color:var(--teal-text);font-weight:650;font-size:14px;white-space:nowrap}
.eab-all[open]>summary{display:none}
.eab-temp{margin-top:14px;border-top:1px solid var(--line);padding-top:10px}
.eab-temp-h{display:block;font-weight:700;font-size:14px;margin:0 0 8px}
.eab-temp .eab-list:not(.eab-rest)>.eab-row:first-child{border-top:0}
.eab-wide{margin:12px 0 0;padding:10px 12px;border:1px dashed var(--line);border-radius:8px;font-size:13.5px;line-height:1.45}
.eab-idx{display:inline-flex;align-items:center;gap:6px;min-height:44px;font-weight:650;font-size:14.5px;margin-top:6px}
.eab-src{font-size:12px;color:var(--muted);margin:10px 0 0;line-height:1.45}
.t-ea{display:flex;align-items:center;gap:10px;min-height:52px;padding:6px 12px;border:1px solid var(--line);border-radius:10px;background:var(--mist);text-decoration:none;margin-top:6px}
.t-ea span{flex:1;min-width:0}.t-ea b{display:block;font-size:13.5px;font-weight:650;line-height:1.3}
.t-ea small{display:block;font-size:12.5px;color:var(--muted);line-height:1.35}.t-ea i{font-style:normal;font-weight:700}
.t-ea:focus-visible{outline:3px solid var(--focus,#E9B45B);outline-offset:2px}
@media(min-width:760px){
.eab-tap-open{display:inline}.eab[open]>summary .eab-tap-open{display:none}.eab[open]>summary .eab-tap-close{display:inline}
.eab-head,.eab-row{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1.3fr) minmax(0,1fr) 132px 138px;column-gap:14px;align-items:start}
.eab-head{padding:6px 0 4px;font-size:12px;color:var(--muted);font-weight:650}
.eab-row{padding:8px 0}
.eab-dis,.eab-who{margin-top:0}.eab-who,.eab-date,.eab-gap{font-size:13px}.eab-nct{margin-top:-12px}
}
@media screen and (prefers-color-scheme:dark){html:not([data-mode="light"]) .eab{--eab-amber:#E9B45B;--eab-amber-bg:#3A3320}}
@media screen{html[data-mode="dark"] .eab{--eab-amber:#E9B45B;--eab-amber-bg:#3A3320}}
@media print{.eab{break-inside:avoid}}
@media print{.eab-tap{display:none!important}}  /* ticket FIXR (V18): "Tap to open" never prints */
"""

# Only help. With scripts off the box and both folds open by hand and every row is in the page. With scripts on:
# a link to #expanded-access opens the box, and each Recruiting now row whose trial a drawn record links to gets
# the trial-card row (the rows are drawn by the page's own script, after this one).
SCRIPT = """<script>(function(){
var box=document.getElementById("expanded-access");if(!box)return;
var trials=JSON.parse(box.getAttribute("data-eab-trials")||"{}"),words=JSON.parse(box.getAttribute("data-eab-words")||"{}");
function show(){if(location.hash==="#expanded-access")box.open=true}
window.addEventListener("hashchange",show);show();
document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest('a[href="#expanded-access"]');if(a)box.open=true});
function mark(){var list=document.getElementById("recruiting-rows");if(!list)return;
[].forEach.call(list.children,function(li){if(li.querySelector(".t-ea"))return;var n=li.querySelector(".r-nct"),s=n&&trials[n.textContent.trim()];if(!s)return;
var a=document.createElement("a");a.className="t-ea";a.href="#expanded-access";var t=document.createElement("span"),b=document.createElement("b"),m=document.createElement("small"),i=document.createElement("i");
b.textContent=words.row;m.textContent=words[s];i.textContent="→";i.setAttribute("aria-hidden","true");t.append(b,m);a.append(t,i);li.append(a)})}
var list=document.getElementById("recruiting-rows");if(list&&window.MutationObserver){new MutationObserver(mark).observe(list,{childList:true});mark()}
})()</script>"""

_HEAD_END = "</head>"
_BODY_END = "</body>"


def _with_css_and_script(page: str, script: bool) -> str:
    if page.count(_HEAD_END) != 1 or page.count(_BODY_END) != 1:
        raise ValueError("a page without exactly one </head> and one </body>")
    page = page.replace(_HEAD_END, f'<style id="eab-css">{CSS}</style>{_HEAD_END}')
    return page.replace(_BODY_END, SCRIPT + _BODY_END) if script else page


# ---------------------------------------------------------------- the pages

# Recruiting now ends here (disease_page.recruiting_panel): the box goes straight after it.
_recruiting_end = '<ul class="r-rows" id="recruiting-rows"></ul></div></section>'
# The medicine page's tabs start here (medicine_page._render): the box goes straight before them.
_medicine_tabs = '<nav class="tabs" data-slot="tabs" id="tabs" aria-labelledby="medicine-title">'


def with_disease_box(page: str, data: "expanded_access.Data", disease_id: str, name: str,
                     diseases: Mapping[str, Tuple[str, str]], medicines: Mapping[str, str],
                     departments: Optional[Mapping[str, str]] = None) -> str:
    """A disease page with its box under Recruiting now; the page unchanged when it has no record."""
    entries = for_disease(data, disease_id)
    if not entries:
        return page
    if page.count(_recruiting_end) != 1:
        raise ValueError("the disease page's Recruiting now panel is not there exactly once")
    drawn = box(entries, Here("disease", (disease_id,), name, diseases, medicines, departments), data.pin_date)
    return _with_css_and_script(page.replace(_recruiting_end, _recruiting_end + drawn), True)


def with_medicine_box(page: str, data: "expanded_access.Data", family_ids: Sequence[str], name: str,
                      diseases: Mapping[str, Tuple[str, str]], medicines: Mapping[str, str]) -> str:
    """A medicine page with its box above the tabs; the page unchanged when it has no record."""
    entries = for_medicine(data, family_ids)
    if not entries:
        return page
    if page.count(_medicine_tabs) != 1:
        raise ValueError("the medicine page's tabs are not there exactly once")
    drawn = box(entries, Here("medicine", tuple(family_ids), name, diseases, medicines), data.pin_date)
    return _with_css_and_script(page.replace(_medicine_tabs, drawn + _medicine_tabs), True)


_TRIAL_ROW = re.compile(r'<li class="t-row"><div class="t-top"><span class="t-nct">(NCT\d{8})</span>.*?'
                        r'(?=<div class="t-foot">)', re.S)


def with_trial_rows(page: str, data: "expanded_access.Data", disease_id: str,
                    diseases: Mapping[str, Tuple[str, str]]) -> str:
    """A /trials list page with the row on each trial card a drawn record links to. The row links to the box on
    the list's own disease page when the record is drawn there, else on the first listed disease page the
    decisions file names for it. A record drawn on no listed page gives no row."""
    where: Dict[str, Tuple[str, str]] = {}   # trial -> (state, href)
    for entry in data.entries:
        pages = [d for d in entry.disease_ids if d in diseases]
        if not pages:
            continue
        page_id = disease_id if disease_id in pages else pages[0]
        href = f'/disease/{urllib.parse.quote(diseases[page_id][0], safe="-")}#{BOX_ID}'
        state = "available" if entry.available else "temporary"
        for nct in entry.linked_trials:
            if nct not in where or (where[nct][0] != "available" and state == "available"):
                where[nct] = (state, href)
    if not where:
        return page
    changed = _TRIAL_ROW.sub(lambda m: m.group(0) + trial_row(*where[m.group(1)]) if m.group(1) in where
                             else m.group(0), page)
    return changed if changed == page else _with_css_and_script(changed, False)
