"""Ticket APP4 (layout: ticket APP9, after app9-mock.html). The disease panel on the shared frame, for
moonlight_get_disease.

Three tabs, as the disease page has them: Approved, In trials and New clues, each named as the page names it with
the page's own count, 14px, each tab as wide as its label (never cut: at 320px a label may wrap inside its 44px tab).
No meaning line and no order note (APP9). Approved and In trials show their first FIRST rows; "Show all {n}"
(medicine_page.SHOW_ALL, n the open tab's own count) shows up to ROWS, then "Showing {k} of {n}." (protein_page.P9)
when the tab's count is more than the rows it shows: k counts the shown rows the tab's count covers (Approved: its
main list; In trials: every box of the tab, as disease_page.trials_panel counts it). Folded boxes keep their
own titles. New clues shows its count (in the singular for one) and the first sentence of the New clues tab's own
line, and no rows. The frame's "See the full page" opens the open tab's own address on the full page.

A row is drawn as the page draws its card, from the .json route's own full rows: the medicine's name (a link to its
page where the page links it), a trial's phase, and a "Sources" toggle on one line; the card's red line (a doctor's
"looks like a mistake", in red) always under it; its grey lines and source links folded under the toggle.

The panel's data goes in the result's _meta only, and is the same whatever section or limit the call asked for:
the first ROWS rows of Approved and of In trials, read with api.disease_json at detail=full (the code the tool
itself answers with), and the counts. No New clue rows, so no live Open Targets call is ever made for the panel.
The call's section only picks the tab the panel opens on. A disease with no approved medicine (Barth syndrome) shows
the page's own empty state, APPROVED_EMPTY.
"""

import html
import json
import re
from typing import Optional

from moonlight import api, data_json, disease_page, medicine_page
from moonlight.app import frame

TOOL = "moonlight_get_disease"
URI = "ui://moonlight/app/disease-5.html"  # SAFE8 (one more box title): a new address, since hosts cache by URI
CSP: dict = {}  # it reaches nothing: every row comes in the result's _meta
WORDS_FILE = "disease.json"
WORDS = frame.load_words(WORDS_FILE)
PAGE = data_json.SITE + "/disease/"
MEDICINE = data_json.SITE + "/medicine/"
FIRST = 5  # rows shown at first (APP9)
ROWS = 10  # rows "Show all" shows, and the rows a tab carries in _meta
TABS = (("approved", "approved"), ("in_trials", "trials"), ("new_clues", "clues"))  # data key, page key


def _clues_line() -> str:
    """The first sentence of the New clues tab's own line on the disease page (web/index.html), word for word."""
    panel = disease_page.live_parts()["clue_panel"]
    found = re.search(r'<p class="tab-words">(.*?)</p>', panel, re.S)
    if not found:
        raise ValueError("the New clues tab has no tab-words line")
    line = html.unescape(found.group(1)).strip()
    first = re.match(r"(.+?\.)(\s|$)", line)
    if not first:
        raise ValueError("the New clues tab's line has no sentence")
    return first.group(1)


CLUES_LINE = _clues_line()
# The rows each tab's count covers: Approved, its main list (counts.approved); In trials, every box of the tab, as
# disease_page.trials_panel counts it (studied + more + new + ClinicalTrials.gov only).
COUNTED = {"approved": ["main"], "in_trials": ["main", "more_in_trials", "new_in_trials", "ctgov_only"]}
SCRIPT_WORDS = {
    "tabs": {key: disease_page.TAB_NAMES[page] for key, page in TABS},
    "approved_empty": disease_page.APPROVED_EMPTY,
    "clues": CLUES_LINE, "clues_one": WORDS["new_clues_one"], "clues_many": WORDS["new_clues_many"],
    "show_all": medicine_page.SHOW_ALL, "sources": frame.WORDS["sources"],
    "boxes": {"supports_the_treatment": disease_page.SUPPORTING_TITLE,  # ticket SAFE8
              "narrower": disease_page.NARROWER_TITLE, "wider_group": disease_page.WIDER_TITLE,
              "no_regulator_record": disease_page.NO_REGULATOR_TITLE,
              "looks_like_a_mistake": disease_page.WRONG_TITLE,
              "more_in_trials": disease_page.MORE_TRIALS_TITLE, "new_in_trials": disease_page.NEW_TRIALS_TITLE,
              "ctgov_only": disease_page.CTGOV_ONLY_TITLE},
}

CSS = (
    # The tabs (APP9): each as wide as its label, 14px, 18px apart, each label on one line, never cut. Where the
    # three do not fit with room to spare (320px, or a wide font), the script steps the gap down to 4px and then the
    # tabs' font down to 12px (fitTabs); only past that does the tab bar scroll sideways, inside itself, never the page.
    ".dp-tabs{display:flex;gap:0 18px;margin:0;overflow-x:auto;overflow-y:hidden;scrollbar-width:none;"
    "box-shadow:inset 0 -1px 0 var(--line)}"
    ".dp-tabs::-webkit-scrollbar{display:none}"
    f".dp-tab{{flex:none;white-space:nowrap;min-height:{frame.TAP}px;margin:0;padding:4px 0;border:0;"
    "border-bottom:2px solid transparent;background:transparent;color:var(--muted);font:inherit;font-size:14px;"
    "line-height:18px;font-weight:500;cursor:pointer;text-align:left}"
    ".dp-tab[aria-selected=true]{color:var(--navy);font-weight:650;border-bottom-color:var(--teal-text)}"
    ".dp-tab:focus-visible{outline:3px solid var(--focus);outline-offset:-3px}"
    ".dp-empty{margin:0;padding:10px 0 12px}"
    ".dp-rows{list-style:none;margin:0;padding:0}"
    ".dp-row{margin:0;padding:0;border-bottom:1px solid var(--line)}"
    ".dp-box{margin:0;padding:12px 0 4px;font-size:13px;font-weight:650;color:var(--muted)}"
    f".dp-top{{display:flex;align-items:stretch;min-height:{frame.TAP}px}}"
    ".mf .dp-name{flex:1;min-width:0;display:flex;align-items:center;padding:0;font-size:15px;line-height:1.3;"
    "font-weight:600}"
    "span.dp-name{color:var(--teal-text)}"
    ".dp-phase{flex:none;align-self:center;margin:0 14px 0 8px;font-size:13px;color:var(--muted)}"
    ".mf .dp-more{flex:none;padding:0 0 0 8px;border:0;background:transparent;color:var(--teal-text);"
    "font:inherit;font-size:13px;line-height:16px;font-weight:650;cursor:pointer}"
    ".dp-more::after{content:' \\25BE'}.dp-more[aria-expanded=true]::after{content:' \\25B4'}"
    ".dp-detail{padding:0 0 4px}"
    ".dp-srcs{display:flex;flex-wrap:wrap;gap:0 16px}"
    f".mf a.dp-src{{display:block;padding:{frame.ROW_PAD} 0;font-size:13px;line-height:1.45;font-weight:600}}"
    ".dp-red{margin:-4px 0 8px;font-size:13px;line-height:1.4;font-weight:650;color:var(--red)}"
    ".dp-grey{margin:0 0 4px;font-size:13px;line-height:1.4;color:var(--muted)}"
    ".dp-count{margin:8px 0 2px;font-size:18px;line-height:1.3;font-weight:650}"
    ".dp-words{margin:0 0 10px;font-size:14px;line-height:1.45;color:var(--muted)}"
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
const num=kit.num;
const isNum=(n)=>typeof n==="number"&&Number.isInteger(n)&&n>=0;
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;
  if(text!==undefined)e.textContent=text;return e}
function label(url){try{const u=new URL(url),study=/^\/study\/(NCT\d{8})$/.exec(u.pathname);
  return study?study[1]:u.hostname.replace(/^www\./,"")}catch(e){return ""}}
let made=0;
// A row: its name (a link to its medicine page), its phase, and a Sources toggle on one 44px line; its red line
// always under it; its grey lines and source links folded under the toggle.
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
// The rows shown, under their boxes' titles; "Showing {k} of {n}." straight after the last row the tab's count
// covers, when the count is more than those rows (k: the shown rows the count covers).
function list(t,shown,withCut){
  const out=el("div"),ul=el("ul","dp-rows");out.appendChild(ul);let box="main",cur=ul;
  const rows=t.rows.slice(0,shown),counted=(r)=>t.counted.includes(r.box||"main");
  const k=rows.filter(counted).length;let lastCounted=-1;rows.forEach((r,i)=>{if(counted(r))lastCounted=i});
  const cutHere=withCut&&isNum(t.count)&&k<t.count;
  rows.forEach((r,i)=>{
    if((r.box||"main")!==box){box=r.box||"main";if(W.boxes[box]){out.appendChild(el("p","dp-box",W.boxes[box]));
      cur=el("ul","dp-rows");out.appendChild(cur)}}
    cur.appendChild(row(r));
    if(cutHere&&i===lastCounted){out.appendChild(kit.cut(k,t.count));cur=el("ul","dp-rows");out.appendChild(cur)}});
  if(cutHere&&lastCounted<0)out.insertBefore(kit.cut(0,t.count),out.firstChild);
  for(const u of [...out.querySelectorAll("ul")])if(!u.children.length)u.remove();
  return out}
function rowsPart(p,t){
  const holder=el("div");p.appendChild(holder);
  const draw=(shown)=>{const more=shown<Math.min(ROWS,t.rows.length);
    holder.replaceChildren(list(t,shown,!more));
    if(more){const n=isNum(t.count)&&t.count>0?t.count:t.total;
      const b=el("button","dp-all mf-tb",W.show_all.replace("{n}",num(n)));b.type="button";
      b.addEventListener("click",()=>{draw(ROWS);const f=holder.querySelectorAll(".dp-row")[FIRST];
        const a=f&&f.querySelector("a,button");if(a)a.focus()});holder.appendChild(b)}};
  draw(Math.min(FIRST,t.rows.length))}
function good(t){return t&&typeof t==="object"&&Array.isArray(t.rows)&&isNum(t.total)&&
  t.rows.every((r)=>r&&typeof r==="object"&&typeof r.name==="string")}
function clues(p,t){
  if(isNum(t.count))p.appendChild(el("h2","dp-count",t.count===1?W.clues_one:W.clues_many.replace("{n}",num(t.count))));
  p.appendChild(el("p","dp-words",W.clues))}
let pages={};
// The tabs fit whatever the font (PR 526): from 18px apart at 14px, the gap steps down 2px at a time to 4px, then the
// font 1px at a time to 12px, until all three fit with SPARE px over; below that the bar scrolls sideways. The width
// measured is the widest of the three ways one tab can be picked (bold), so the size stays when another is picked.
const SPARE=20;
function fitTabs(){const bar=$("dp-tabs"),tabs=KEYS.map((k)=>$("dp-tab-"+k));if(!bar.clientWidth)return;
  let gap=18,size=14;
  const set=()=>{bar.style.columnGap=gap+"px";for(const t of tabs)t.style.fontSize=size+"px"};
  const width=()=>tabs[tabs.length-1].getBoundingClientRect().right-tabs[0].getBoundingClientRect().left;
  const need=()=>{let most=0;for(const b of tabs){for(const t of tabs)t.style.fontWeight=t===b?"650":"500";
    most=Math.max(most,width())}return most+SPARE};
  set();
  while(need()>bar.clientWidth&&(gap>4||size>12)){if(gap>4)gap=Math.max(4,gap-2);else size-=1;set()}
  for(const t of tabs)t.style.fontWeight=""}
function pick(key){for(const k of KEYS){const on=k===key;$("dp-tab-"+k).setAttribute("aria-selected",on?"true":"false");
  $("dp-tab-"+k).tabIndex=on?0:-1;$("dp-panel-"+k).hidden=!on}
  fitTabs();
  const bar=$("dp-tabs"),b=bar.getBoundingClientRect(),t=$("dp-tab-"+key).getBoundingClientRect();
  if(t.left<b.left)bar.scrollLeft-=b.left-t.left;else if(t.right>b.right)bar.scrollLeft+=t.right-b.right;
  if(kit.ok(pages[key],PAGE))kit.page(pages[key])}
let wired=false;
function wire(){if(wired)return;wired=true;
  if(typeof ResizeObserver==="function")new ResizeObserver(()=>fitTabs()).observe($("dp-tabs"));
  addEventListener("resize",fitTabs);
  if(document.fonts&&document.fonts.ready)document.fonts.ready.then(fitTabs,()=>{});
  for(const k of KEYS)$("dp-tab-"+k).addEventListener("click",()=>pick(k));
  $("dp-tabs").addEventListener("keydown",(e)=>{const i=KEYS.findIndex((k)=>$("dp-tab-"+k).getAttribute("aria-selected")==="true");
    const step=e.key==="ArrowRight"?1:e.key==="ArrowLeft"?-1:0;if(!step)return;e.preventDefault();
    const k=KEYS[(i+step+KEYS.length)%KEYS.length];pick(k);$("dp-tab-"+k).focus()})}
return {show(d){
  if(!d||typeof d!=="object"||!good(d.approved)||!good(d.in_trials)||!d.new_clues||typeof d.new_clues!=="object")
    return false;
  const counts={approved:d.approved.main,in_trials:d.in_trials.count,new_clues:d.new_clues.count};
  pages={approved:d.approved.page,in_trials:d.in_trials.page,new_clues:d.new_clues.page};
  for(const k of KEYS){$("dp-tab-"+k).textContent=W.tabs[k]+(isNum(counts[k])?" ("+num(counts[k])+")":"");
    $("dp-panel-"+k).replaceChildren()}
  const a=$("dp-panel-approved");
  if(d.approved.empty)a.appendChild(el("p","dp-empty",W.approved_empty));
  rowsPart(a,{...d.approved,count:d.approved.main,counted:Array.isArray(d.approved.counted)?d.approved.counted:["main"]});
  rowsPart($("dp-panel-in_trials"),{...d.in_trials,counted:Array.isArray(d.in_trials.counted)?d.in_trials.counted:["main"]});
  clues($("dp-panel-new_clues"),d.new_clues);
  wire();pick(KEYS.includes(d.open)?d.open:"approved");return true}};
})();
"""


def script() -> str:
    return frame.fill(SCRIPT, {"__WORDS__": SCRIPT_WORDS, "__PAGE__": PAGE, "__MEDICINE__": MEDICINE,
                               "__FIRST__": FIRST, "__ROWS__": ROWS}).strip()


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
    page = PAGE + slug
    return {
        "open": opened,
        "approved": {"main": main, "counted": COUNTED["approved"],
                     "empty": not main and not _n(counts, "looks_like_a_mistake")
                     and not _n(counts, "no_regulator_record") and not _n(counts, "supports_the_treatment"),
                     "total": approved["rows_total"], "rows": _rows(approved), "page": page},
        "in_trials": {"count": _n(counts, "in_trials"), "counted": COUNTED["in_trials"],
                      "total": trials["rows_total"], "rows": _rows(trials), "page": page + "?tab=trials"},
        "new_clues": {"count": _n(counts, "new_clues"), "page": page + "?tab=clues"},
    }


PANEL = frame.Panel(tool=TOOL, uri=URI, name="moonlight_app_disease", body=body_html(), script=script(),
                    words=WORDS_FILE, csp=CSP, data=data, css=CSS)
