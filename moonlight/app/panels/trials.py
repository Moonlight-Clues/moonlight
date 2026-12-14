"""Ticket APP2. The trials panel on the shared frame, for moonlight_find_trials.

Data: the answer's own trials (at most 50, with their countries); no new field is asked of anything. It shows:
    the count line, with the checked date (the website's own "Checked on {date}.")
    a country filter inside the panel: "All countries ({n})", then "{Country} ({n})", most trials first
    the first trial: number, phase, start year, title; "Show all {n}" opens up to 10
    the caution line (the answer's own)
    the empty state: the answer's own note ("No trials are recruiting for ...")
Taps: the trial number opens ClinicalTrials.gov; the title row opens the trial's place on the Moonlight trials page.
Every link goes through the frame's host-only link opener. The panel reads nothing from the network.
"""

import html
from typing import Optional

from moonlight import data_json, disease_page, mcp_server, trials_page
from moonlight.app import frame

TOOL = mcp_server.TRIALS_TOOL  # moonlight_find_trials
URI = "ui://moonlight/app/trials.html"
CSP: dict = {}  # nothing outside is reached
WORDS_FILE = "trials.json"
WORDS = frame.load_words(WORDS_FILE)
REGISTER = "https://clinicaltrials.gov/"
FIRST = 1  # trials in the first view (the frame's 480 px first view at 390 wide)
MOST = 10  # trials "Show all" opens

CSS = (
    ".tp-count{margin:0 0 6px;font-size:14px}"
    ".tp-pick{display:flex;align-items:center;gap:8px;margin:0 0 4px}"
    ".tp-pick label{font-size:13px;color:var(--muted)}"
    f".tp-pick select{{flex:1;min-width:0;min-height:{frame.TAP}px;padding:0 8px;border:1px solid var(--line);"
    "border-radius:8px;background:var(--paper);color:var(--navy);font:inherit;font-size:14px}"
    ".tp-list{list-style:none;margin:0;padding:0}"
    ".tp-list li{border-top:1px solid var(--line)}"
    ".tp-meta{display:flex;flex-wrap:wrap;align-items:center;gap:0 10px;font-size:13px;color:var(--muted)}"
    f".mf .tp-nct{{display:inline-flex;align-items:center;min-height:{frame.TAP}px;font-weight:650}}"
    ".mf a.tp-title{padding:0 0 4px;line-height:1.35}"
    ".tp-title span{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}"
    f".tp-more{{min-height:{frame.TAP}px;padding:0 14px;border:1px solid var(--teal);border-radius:999px;"
    "background:transparent;color:var(--teal-text);font:inherit;font-size:14px;font-weight:650;cursor:pointer}"
    ".tp-note{margin:4px 0 0;font-size:14px}"
    ".tp-caution{margin:6px 0 0;font-size:12px;color:var(--muted)}"
)


def body_html() -> str:
    esc = html.escape
    return (
        '<p class="tp-count" id="tp-count"></p>'
        f'<div class="tp-pick" id="tp-pick"><label for="tp-country">{esc(WORDS["country_label"])}</label>'
        '<select id="tp-country"></select></div>'
        '<ol class="tp-list" id="tp-list"></ol>'
        f'<button type="button" class="tp-more" id="tp-more" hidden></button>'
        '<p class="tp-note" id="tp-note" hidden></p>'
        '<p class="tp-caution" id="tp-caution" role="note"></p>')


# The panel's script. It draws only what the frame hands it; a link is made only by kit.link (host-opened).
SCRIPT = r"""
const PANEL=(()=>{
const W=__WORDS__,PAGE=__PAGE__,REGISTER=__REGISTER__,FIRST=__FIRST__,MOST=__MOST__,$=kit.$;
let all=[],open=false;
const cell=(n)=>n.toLocaleString("en-US");
function counts(){const by=new Map();
  for(const t of all)for(const c of t.countries)by.set(c,(by.get(c)||0)+1);
  return [...by].sort((a,b)=>b[1]-a[1]||(a[0]<b[0]?-1:1))}
function chosen(){const v=$("tp-country").value;return v===""?all:all.filter((t)=>t.countries.includes(v))}
function row(t){
  const li=document.createElement("li"),meta=document.createElement("div");meta.className="tp-meta";
  const n=document.createElement("a");n.className="tp-nct";n.textContent=t.nct_id;kit.link(n,t.url);
  const m=document.createElement("span");m.textContent=t.meta;meta.append(n,m);
  const a=document.createElement("a");a.className="mf-row tp-title";a.setAttribute("data-kind","title");
  const s=document.createElement("span");s.textContent=t.title;a.appendChild(s);kit.link(a,t.moonlight_url);
  li.append(meta,a);return li}
function draw(){
  const list=chosen(),more=$("tp-more"),shown=open?list.slice(0,MOST):list.slice(0,FIRST);
  $("tp-list").replaceChildren(...shown.map(row));
  const room=Math.min(list.length,MOST);
  more.hidden=list.length<=FIRST;
  more.textContent=open?W.show_fewer:W.show_all.replace("{n}",cell(room));
  more.setAttribute("aria-expanded",open?"true":"false")}
function pick(){const sel=$("tp-country"),keep=sel.value;sel.replaceChildren();
  const first=document.createElement("option");first.value="";
  first.textContent=W.all_countries.replace("{n}",cell(all.length));sel.appendChild(first);
  for(const [name,n] of counts()){const o=document.createElement("option");o.value=name;
    o.textContent=W.country_option.replace("{country}",name).replace("{n}",cell(n));sel.appendChild(o)}
  sel.value=[...sel.options].some((o)=>o.value===keep)?keep:""}
let wired=false;
function wire(){if(wired)return;wired=true;
  $("tp-country").addEventListener("change",()=>{open=false;draw()});
  $("tp-more").addEventListener("click",()=>{open=!open;draw()})}
return {show(d){
  if(!d||typeof d!=="object"||typeof d.count_line!=="string"||!Array.isArray(d.trials)||
     typeof d.caution!=="string")return false;
  const good=[];
  for(const t of d.trials){
    if(!t||typeof t.nct_id!=="string"||!/^NCT\d{8}$/.test(t.nct_id)||typeof t.title!=="string"||
       typeof t.meta!=="string"||!kit.ok(t.url,REGISTER)||!kit.ok(t.moonlight_url,PAGE)||
       !Array.isArray(t.countries))return false;
    good.push({nct_id:t.nct_id,title:t.title,meta:t.meta,url:t.url,moonlight_url:t.moonlight_url,
      countries:t.countries.filter((c)=>typeof c==="string")})}
  all=good;open=false;
  $("tp-count").textContent=d.count_line;
  $("tp-caution").textContent=d.caution;
  const note=$("tp-note");note.hidden=!d.note;note.textContent=d.note||"";
  const none=!all.length;$("tp-pick").hidden=none;
  if(none){$("tp-list").replaceChildren();$("tp-more").hidden=true}
  else{pick();wire();draw()}
  return true}};
})();
"""


def script() -> str:
    return frame.fill(SCRIPT, {
        "__WORDS__": {"all_countries": trials_page.ALL_COUNTRIES, "country_option": WORDS["country_option"],
                      "show_all": WORDS["show_all"], "show_fewer": WORDS["show_fewer"]},
        "__PAGE__": data_json.SITE + "/", "__REGISTER__": REGISTER, "__FIRST__": FIRST, "__MOST__": MOST}).strip()


def _count_line(answer: dict) -> str:
    """"12 trials are recruiting. 2 more are by invitation only. Checked on 30 November 2026."; the count is the
    answer's own, and so is the checked date."""
    n = answer.get("recruiting")
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("no count")
    invited = answer.get("by_invitation")
    invited = invited if isinstance(invited, int) and not isinstance(invited, bool) else 0
    day = disease_page.day_words(answer.get("checked_on") or "")
    if not day:
        raise ValueError("no checked date")
    say = WORDS["count_one"] if n == 1 else WORDS["count_many"].format(n=trials_page.num(n))
    return f"{say} {disease_page._invitation_words(invited)}{trials_page.CHECKED.format(date=day)}"


def _trial(row: dict) -> dict:
    parts = [row["phase"]]
    if isinstance(row.get("start_year"), int):
        parts.append(trials_page.STARTED.format(year=row["start_year"]))
    return {"nct_id": row["nct_id"], "title": row["title"], "meta": " · ".join(parts), "url": row["url"],
            "moonlight_url": row["moonlight_url"], "countries": [c for c in row.get("countries") or [] if c]}


def data(answer: dict) -> Optional[dict]:
    """The panel's data for a moonlight_find_trials answer, or None: an error answer, or one the panel cannot read."""
    if not isinstance(answer, dict) or answer.get("kind") != "trials":
        return None
    try:
        trials = [_trial(row) for row in answer["trials"]]
        out = {"count_line": _count_line(answer), "trials": trials, "caution": answer["caution"],
               "note": answer.get("note") if isinstance(answer.get("note"), str) and not trials else ""}
        name = answer["disease"]["name"]
    except (KeyError, TypeError, ValueError):
        return None
    if not isinstance(out["caution"], str) or not isinstance(name, str):
        return None
    return {**out, "follow_up": WORDS["follow_up"].format(disease=name)}


PANEL = frame.Panel(tool=TOOL, uri=URI, name="moonlight_app_trials", body=body_html(), script=script(),
                    words=WORDS_FILE, csp=CSP, data=data, css=CSS)
