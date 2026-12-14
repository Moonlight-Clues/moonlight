"""Ticket APP4. The disease panel on the shared frame, for moonlight_get_disease.

Three tabs, as the disease page has them: Approved, In trials and New clues, each named as the page names it with
the page's own count. Approved and In trials show their first 2 rows; "Show all {n}" (medicine_page.SHOW_ALL, n the
open tab's own count: ticket APP7 C2) shows up to 10, and a list cut short ends with "Showing {k} of {n}." (k and n the tab's own rows and count; folded boxes keep their own titles and counts: APP7 C2)
(protein_page.P9) beside a Full page link to the tab's own address on the full page (ticket APP6). New clues shows its count (in the singular for one), the New clues tab's own
line and a link to that tab on the full page, and no rows.

A row is drawn as the page draws its card, from the .json route's own full rows: the medicine's name (a link to its
page where the page links it), the card's red line (a doctor's "looks like a mistake", in red), its label, its grey
lines, a trial's phase, and its source links. Rows from a folded box sit under that box's own title.

The panel's data goes in the result's _meta only, and is the same whatever section or limit the call asked for:
the first ROWS rows of Approved and of In trials, read with api.disease_json at detail=full (the code the tool
itself answers with), and the counts. No New clue rows, so no live Open Targets call is ever made for the panel.
The call's section only picks the tab the panel opens on.

The words: the page's own, read from where the page keeps them (disease_page.py, and web/index.html for the New
clues tab's line), and words/disease.json (UNSIGNED) for the few the page writes inline. A disease with no approved
medicine (Barth syndrome) shows the page's own empty state, APPROVED_EMPTY.
"""

import html
import json
import re
from typing import Optional

from moonlight import api, data_json, disease_page, medicine_page
from moonlight.app import frame

TOOL = "moonlight_get_disease"
URI = "ui://moonlight/app/disease-2.html"  # APP7 A2: a new address, since hosts cache by URI
CSP: dict = {}  # it reaches nothing: every row comes in the result's _meta
WORDS_FILE = "disease.json"
WORDS = frame.load_words(WORDS_FILE)
PAGE = data_json.SITE + "/disease/"
MEDICINE = data_json.SITE + "/medicine/"
FIRST = 2  # rows shown at first (ticket APP6: 3 made the first view too tall)
ROWS = 10  # rows "Show all" shows, and the rows a tab carries in _meta
TABS = (("approved", "approved"), ("in_trials", "trials"), ("new_clues", "clues"))  # data key, page key


def _clues_line() -> str:
    """The New clues tab's own line on the disease page (web/index.html), word for word."""
    panel = disease_page.live_parts()["clue_panel"]
    found = re.search(r'<p class="tab-words">(.*?)</p>', panel, re.S)
    if not found:
        raise ValueError("the New clues tab has no tab-words line")
    return html.unescape(found.group(1)).strip()


APPROVED_WORDS = disease_page.APPROVED_WORDS
APPROVED_WORDS_NEWEST = APPROVED_WORDS[:-len(disease_page.OLD_ORDER_WORDS)]  # as the page, when it has years
CLUES_LINE = _clues_line()
SCRIPT_WORDS = {
    "tabs": {key: disease_page.TAB_NAMES[page] for key, page in TABS},
    "approved": APPROVED_WORDS, "approved_newest": APPROVED_WORDS_NEWEST, "order_note": disease_page.ORDER_NOTE,
    "approved_empty": disease_page.APPROVED_EMPTY,
    "trials": disease_page.TRIALS_WORDS, "not_studied": disease_page.NOT_STUDIED,
    "clues": CLUES_LINE, "clues_one": WORDS["new_clues_one"], "clues_many": WORDS["new_clues_many"],
    "clues_link": WORDS["clues_link"], "show_all": medicine_page.SHOW_ALL,
    "sources": frame.WORDS["sources"],
    "boxes": {"narrower": disease_page.NARROWER_TITLE, "wider_group": disease_page.WIDER_TITLE,
              "no_regulator_record": disease_page.NO_REGULATOR_TITLE,
              "looks_like_a_mistake": disease_page.WRONG_TITLE,
              "more_in_trials": disease_page.MORE_TRIALS_TITLE, "new_in_trials": disease_page.NEW_TRIALS_TITLE,
              "ctgov_only": disease_page.CTGOV_ONLY_TITLE},
}

CSS = (
    ".dp-tabs{display:flex;margin:0 0 12px;border-bottom:1px solid var(--line)}"
    f".dp-tab{{flex:1 1 0;min-width:0;height:{frame.TAP}px;margin:0 0 -1px;padding:0 4px;border:0;"
    "border-bottom:2px solid transparent;background:transparent;color:var(--muted);font:inherit;font-size:14px;"
    "line-height:20px;font-weight:500;cursor:pointer;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}"
    ".dp-tab[aria-selected=true]{color:var(--navy);font-weight:650;border-bottom-color:var(--teal-text)}"
    ".dp-tab:focus-visible{outline:3px solid var(--focus);outline-offset:-3px}"
    ".dp-words{margin:0 0 4px;font-size:12px;line-height:1.4;color:var(--muted)}"
    ".dp-empty{margin:4px 0 8px;padding:12px;border:1px solid var(--line);border-radius:10px;font-size:15px;"
    "font-weight:650;line-height:1.35}"
    ".dp-rows{list-style:none;margin:0;padding:0}"
    ".dp-row{margin:0;padding:0;border-top:1px solid var(--line)}"
    ".dp-box{margin:12px 0 0;padding:0 0 4px;font-size:12px;font-weight:650;color:var(--muted)}"
    ".dp-top{display:flex;flex-wrap:wrap;align-items:center;gap:0 12px}"
    f".mf .dp-name{{margin-right:auto;padding:{frame.ROW_PAD} 0;font-size:15px;line-height:1.45;font-weight:600}}"
    "span.dp-name{color:var(--navy)}"
    ".dp-phase{font-size:12px;color:var(--muted)}"
    f".mf .dp-more{{padding:{(frame.TAP - 16) // 2}px 0;border:0;background:transparent;color:var(--teal-text);"
    "font:inherit;font-size:12px;line-height:16px;font-weight:650;cursor:pointer}"
    ".dp-more::after{content:' \\25BE'}.dp-more[aria-expanded=true]::after{content:' \\25B4'}"
    ".dp-detail{padding:0 0 4px}"
    ".dp-srcs{display:flex;flex-wrap:wrap;gap:0 16px}"
    f".mf a.dp-src{{display:block;padding:{frame.ROW_PAD} 0;font-size:12px;line-height:1.45;font-weight:600}}"
    ".dp-red{margin:0 0 4px;font-size:13px;line-height:1.4;font-weight:650;color:var(--red)}"
    ".dp-grey{margin:0 0 4px;font-size:12px;line-height:1.4;color:var(--muted)}"
    ".dp-count{margin:0 0 4px;font-size:15px;font-weight:650}"
    ".dp-count b{font-size:20px;font-weight:700}"
)


def body_html() -> str:
    """The tabs and their three panels: empty until the tool result hands the panel its data."""
    out = ['<div class="dp-tabs" role="tablist" id="dp-tabs">']
    for key, _page in TABS:
        out.append(f'<button type="button" class="dp-tab" role="tab" id="dp-tab-{key}" aria-selected="false" '
                   f'aria-controls="dp-panel-{key}" data-tab="{key}"></button>')
    out.append("</div>")
    for key, _page in TABS:
        out.append(f'<section class="dp-panel" role="tabpanel" id="dp-panel-{key}" aria-labelledby="dp-tab-{key}" '
                   'hidden></section>')
    return "".join(out)


# The panel's script. It draws only what the frame hands it from the result's _meta, with textContent only; every
# link goes through kit.link (https only, opened by the host).
SCRIPT = r"""
const PANEL=(()=>{
const W=__WORDS__,PAGE=__PAGE__,MEDICINE=__MEDICINE__,FIRST=__FIRST__,ROWS=__ROWS__,$=kit.$;
const KEYS=["approved","in_trials","new_clues"];
const num=(n)=>Number(n).toLocaleString("en-US");
const isNum=(n)=>typeof n==="number"&&Number.isInteger(n)&&n>=0;
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;
  if(text!==undefined)e.textContent=text;return e}
function label(url){try{const u=new URL(url),study=/^\/study\/(NCT\d{8})$/.exec(u.pathname);
  return study?study[1]:u.hostname.replace(/^www\./,"")}catch(e){return ""}}
let made=0;
// A row: its name (a link to its medicine page), its phase, and a Sources toggle on one line; its red line always
// under it; its grey lines and source links folded under the toggle, so two rows fit the first view.
function row(r){
  const li=el("li","dp-row"),top=el("div","dp-top");
  if(typeof r.url==="string"&&kit.ok(r.url,MEDICINE)){const a=el("a","dp-name",r.name);kit.link(a,r.url);top.appendChild(a)}
  else top.appendChild(el("span","dp-name",r.name));
  if(typeof r.phase==="string"&&r.phase)top.appendChild(el("span","dp-phase",r.phase));
  li.appendChild(top);
  if(typeof r.red==="string"&&r.red)li.appendChild(el("p","dp-red",r.red));
  const detail=el("div","dp-detail");detail.hidden=true;detail.id="dp-detail-"+(++made);
  if(typeof r.where==="string"&&r.where)detail.appendChild(el("p","dp-grey",r.where));
  for(const g of Array.isArray(r.grey)?r.grey:[])if(typeof g==="string"&&g)detail.appendChild(el("p","dp-grey",g));
  const srcs=el("div","dp-srcs"),seen={};
  for(const s of Array.isArray(r.sources)?r.sources:[]){let words=label(s);if(!words)continue;
    seen[words]=(seen[words]||0)+1;if(seen[words]>1)words+=" "+seen[words];
    const a=el("a","dp-src",words);if(kit.link(a,s))srcs.appendChild(a)}
  if(srcs.children.length)detail.appendChild(srcs);
  if(detail.children.length){
    const b=el("button","dp-more",W.sources);b.type="button";b.setAttribute("aria-expanded","false");
    b.setAttribute("aria-controls",detail.id);
    b.addEventListener("click",()=>{const open=detail.hidden;detail.hidden=!open;
      b.setAttribute("aria-expanded",open?"true":"false")});
    top.appendChild(b);li.appendChild(detail)}
  return li}
function list(t,shown){
  const ul=el("ul","dp-rows");let box="main";
  t.rows.slice(0,shown).forEach((r)=>{
    if(r.box!==box){box=r.box;if(W.boxes[box])ul.appendChild(el("li","dp-box",W.boxes[box]))}
    ul.appendChild(row(r))});
  return ul}
// The open tab's own count (APP7 C2): "Show all {n}" and the cut line "Showing {k} of {n}." both count the tab's
// own rows (box "main"); folded boxes keep their own titles and counts.
function tabCount(t){return isNum(t.count)&&t.count>0?t.count:t.total}
function cutLine(t,shown){
  if(!(isNum(t.count)&&t.count>0))  // no count of its own: every row counts, as before
    return t.total>t.rows.length&&kit.ok(t.page,PAGE)?kit.cut(shown,t.total,t.page):null;
  const k=t.rows.slice(0,shown).filter((r)=>(r.box||"main")==="main").length;
  return k<t.count&&kit.ok(t.page,PAGE)?kit.cut(k,t.count,t.page):null}
function rowsPart(p,t,note){
  const holder=el("div");p.appendChild(holder);
  const draw=(shown)=>{holder.replaceChildren(list(t,shown));
    if(note&&shown>FIRST)holder.appendChild(el("p","dp-words",note));
    if(shown<t.rows.length){const b=el("button","dp-all mf-tb",W.show_all.replace("{n}",num(tabCount(t))));b.type="button";
      b.addEventListener("click",()=>{draw(ROWS);const n=holder.querySelectorAll(".dp-row")[FIRST];
        const f=n&&n.querySelector("a");if(f)f.focus()});holder.appendChild(b)}
    else if(shown>FIRST){const c=cutLine(t,shown);if(c)holder.appendChild(c)}};
  draw(Math.min(FIRST,t.rows.length));
  if(t.rows.length<=FIRST){const c=cutLine(t,t.rows.length);if(c)p.appendChild(c)}}
function good(t){return t&&typeof t==="object"&&Array.isArray(t.rows)&&isNum(t.total)&&
  t.rows.every((r)=>r&&typeof r==="object"&&typeof r.name==="string")}
function approved(p,t){
  if(t.main>0)p.appendChild(el("p","dp-words",t.years?W.approved_newest:W.approved));
  if(t.empty)p.appendChild(el("p","dp-empty",W.approved_empty));
  rowsPart(p,t,t.main>0&&t.years?W.order_note:"")}
function trials(p,t){
  p.appendChild(el("p","dp-words",t.studied?W.trials:W.not_studied));
  rowsPart(p,t)}
function clues(p,t){
  if(isNum(t.count)){const c=el("p","dp-count");
    if(t.count===1)c.textContent=W.clues_one;
    else{const parts=W.clues_many.split("{n}");c.append(parts[0]);c.appendChild(el("b","",num(t.count)));c.append(parts.slice(1).join("{n}"))}
    p.appendChild(c)}
  p.appendChild(el("p","dp-words",W.clues));
  if(kit.ok(t.page,PAGE)){const a=el("a","mf-row",W.clues_link);kit.link(a,t.page);p.appendChild(a)}}
function pick(key){for(const k of KEYS){const on=k===key;$("dp-tab-"+k).setAttribute("aria-selected",on?"true":"false");
  $("dp-tab-"+k).tabIndex=on?0:-1;$("dp-panel-"+k).hidden=!on}}
let wired=false;
function wire(){if(wired)return;wired=true;
  for(const k of KEYS)$("dp-tab-"+k).addEventListener("click",()=>pick(k));
  $("dp-tabs").addEventListener("keydown",(e)=>{const i=KEYS.findIndex((k)=>$("dp-tab-"+k).getAttribute("aria-selected")==="true");
    const step=e.key==="ArrowRight"?1:e.key==="ArrowLeft"?-1:0;if(!step)return;e.preventDefault();
    const k=KEYS[(i+step+KEYS.length)%KEYS.length];pick(k);$("dp-tab-"+k).focus()})}
return {show(d){
  if(!d||typeof d!=="object"||!good(d.approved)||!good(d.in_trials)||!d.new_clues||typeof d.new_clues!=="object")
    return false;
  const counts={approved:d.approved.main,in_trials:d.in_trials.count,new_clues:d.new_clues.count};
  for(const k of KEYS){$("dp-tab-"+k).textContent=W.tabs[k]+(isNum(counts[k])?" ("+num(counts[k])+")":"");
    $("dp-panel-"+k).replaceChildren()}
  approved($("dp-panel-approved"),{...d.approved,count:d.approved.main});
  trials($("dp-panel-in_trials"),d.in_trials);
  clues($("dp-panel-new_clues"),d.new_clues);
  wire();pick(KEYS.includes(d.open)?d.open:"approved");return true}};
})();
"""


def script() -> str:
    return frame.fill(SCRIPT, {"__WORDS__": SCRIPT_WORDS, "__PAGE__": PAGE, "__MEDICINE__": MEDICINE,
                               "__FIRST__": FIRST, "__ROWS__": ROWS}).strip()


def _with_years(row: dict) -> bool:
    """True when the page lists the main Approved list newest first (some card has a first-approved year), as
    disease_page.approved_panel decides it."""
    facts = row["facts"]
    not_wrong, _ = disease_page._above_and_box(facts.get("approved") or [], facts.get("wrong_approvals_box") or [])
    main, _ = disease_page._above_and_box(not_wrong, facts.get("no_regulator_box"))
    return any(disease_page._year_of(item) is not None for item in main)


ROW_KEYS = ("name", "url", "red", "grey", "where", "phase", "sources", "box")


def _tab(slug: str, section: str) -> Optional[dict]:
    """One tab, the first ROWS rows at detail=full, read with the tool's own route; None if it does not answer."""
    answer = api.disease_json(slug, section, data_json.FULL, "", ROWS, box_count=True)
    if answer.status_code != 200:
        return None
    return json.loads(answer.body)


def _rows(tab: dict) -> list:
    out = []
    for found in tab.get("rows") or []:
        one = {k: found.get(k) for k in ROW_KEYS if found.get(k) not in (None, [], "")}
        one["name"] = str(found.get("name") or "")
        one.setdefault("box", "main")
        out.append(one)
    return out[:ROWS]


def _n(counts: dict, key: str) -> Optional[int]:
    found = (counts.get(key) or {}).get("n")
    return found if isinstance(found, int) and not isinstance(found, bool) else None


def data(answer: dict) -> Optional[dict]:
    """The panel's data for a moonlight_get_disease answer, or None (an error answer, a list of choices). The
    same whatever section or limit the call asked for: only the tab it opens on follows the section."""
    if not isinstance(answer, dict) or answer.get("kind") != "disease":
        return None
    url = answer.get("url")
    if not isinstance(url, str) or not url.startswith(PAGE):
        return None
    slug = url[len(PAGE):]
    pages = api._pages
    row = pages.by_slug(slug) if pages is not None and disease_page.SLUG.fullmatch(slug) else None
    if row is None:
        return None
    first, second = _tab(slug, "approved"), _tab(slug, "in_trials")
    if first is None or second is None:
        return None
    approved, trials = first["tabs"]["approved"], second["tabs"]["in_trials"]
    counts = first.get("counts") or {}
    main = _n(counts, "approved") or 0
    shown = set(answer.get("tabs") or ())
    opened = next((key for key, _page in TABS if shown == {key}), "approved")
    name = answer.get("name") if isinstance(answer.get("name"), str) else row["facts"]["disease"]["name"]
    page = PAGE + slug
    return {
        "open": opened,
        "approved": {"main": main, "years": _with_years(row),
                     "empty": not main and not _n(counts, "looks_like_a_mistake")
                     and not _n(counts, "no_regulator_record"),
                     "total": approved["rows_total"], "rows": _rows(approved), "page": page},
        "in_trials": {"count": _n(counts, "in_trials"), "studied": bool(_n(counts, "in_trials")),
                      "total": trials["rows_total"], "rows": _rows(trials), "page": page + "?tab=trials"},
        "new_clues": {"count": _n(counts, "new_clues"), "page": page + "?tab=clues"},
        "follow_up": WORDS["follow_up"].format(name=name),
    }


PANEL = frame.Panel(tool=TOOL, uri=URI, name="moonlight_app_disease", body=body_html(), script=script(),
                    words=WORDS_FILE, csp=CSP, data=data, css=CSS)
