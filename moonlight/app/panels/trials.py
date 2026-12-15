"""Ticket APP2 (layout: ticket APP9, after app9-mock.html). The trials panel on the shared frame, for
moonlight_find_trials.

Data: the answer's own trials (at most 50, with their countries); no new field is asked of anything. It shows:
    the count line, with the checked date (the website's own "Checked on {date}.")
    a country filter inside the panel: "All countries ({n})", then "{Country} ({n})", most trials first. Ticket
    APP6: the counts are the disease's whole list in the trials file the tool reads (trials_page.counted), not only
    the 50 trials in the answer, and picking a country changes the count line to that country's own
    the first FIRST trials, one block each: its title (a link, two lines at most), then one line: its number (a
    link) · phase · start year; "Show all {n}" (medicine_page.SHOW_ALL, n the true total for the country picked)
    opens up to MOST, then "Show fewer" (both at the right end of the Country row, so three trials fit the
    first view); a list cut short ends with "Showing {k} of {n}." (protein_page.P9)
    the empty state: the checked date alone, the country asked for with its 0, and the answer's own note
No caution paragraph in the panel (APP9): the tool's text answer keeps it. The frame's "See the full page" opens the
trials page. Taps: the trial number opens ClinicalTrials.gov; the title opens the trial's place on the Moonlight
trials page. Every link goes through the frame's host-only link opener. The panel reads nothing from the network.
"""

import html
from typing import Optional

from moonlight import api, data_json, disease_page, mcp_server, medicine_page, trials_page
from moonlight.app import frame

TOOL = mcp_server.TRIALS_TOOL  # moonlight_find_trials
URI = "ui://moonlight/app/trials-3.html"  # APP9: a new address, since hosts cache by URI
CSP: dict = {}  # nothing outside is reached
WORDS_FILE = "trials.json"
WORDS = frame.load_words(WORDS_FILE)
REGISTER = "https://clinicaltrials.gov/"
FIRST = 3  # trials in the first view (APP9)
MOST = 10  # trials "Show all" opens

CSS = (
    ".tp-count{margin:8px 0 4px;font-size:15px}"
    # "Show all {n}" / "Show fewer" at the right end of the Country row, so three trials fit the first view
    ".tp-pick{display:flex;flex-wrap:nowrap;align-items:center;gap:0 10px;margin:0 0 4px}"
    ".mf .tp-pick .tp-more{flex:none;margin-left:auto}"
    ".tp-pick label{flex:none;font-size:13px;color:var(--muted)}"
    f".tp-pick select{{flex:0 1 auto;min-width:0;max-width:100%;min-height:{frame.TAP}px;padding:0 12px;"
    f"border:1px solid var(--line);border-radius:8px;background:{frame.SURFACE};color:var(--navy);font:inherit;"
    "font-size:14px}"
    # Under 360px the Country box keeps its whole label, count and all: Show all drops below the row there.
    "@media (max-width:359px){.tp-pick{flex-wrap:wrap}.tp-pick select{flex:none}}"
    ".tp-list{list-style:none;margin:0;padding:0}"
    ".tp-list li{margin:0;padding:0;border-bottom:1px solid var(--line)}.tp-list li:last-child{border-bottom:0}"
    # The title and the meta line are each at least 44px tall and their links fill them, padding only sideways:
    # no tap box crosses into a neighbour (APP7)
    f".mf a.tp-title{{display:flex;align-items:center;min-height:{frame.TAP}px;padding:4px 0 0;font-size:15px;"
    "line-height:1.3;font-weight:600}"
    ".tp-title span{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}"
    f".tp-meta{{display:flex;flex-wrap:wrap;align-items:center;min-height:{frame.TAP}px;margin:0;font-size:13px;"
    "line-height:1.45;color:var(--muted)}"
    ".mf .tp-nct{align-self:stretch;display:flex;align-items:center;padding:0 2px 0 0;font-weight:600}"
    ".tp-meta span::before{content:'\\00B7';margin:0 .4em}"
    ".tp-note{margin:0;padding:10px 0 12px;font-size:15px}"
)


def body_html() -> str:
    esc = html.escape
    return (
        '<p class="tp-count" id="tp-count"></p>'
        f'<div class="tp-pick" id="tp-pick"><label for="tp-country">{esc(trials_page.COUNTRY_LABEL)}</label>'
        '<select id="tp-country"></select>'
        '<button type="button" class="tp-more mf-tb" id="tp-more" hidden></button></div>'
        '<ol class="tp-list" id="tp-list"></ol><div id="tp-cut"></div>'
        '<p class="tp-note" id="tp-note" hidden></p>')


# The panel's script. It draws only what the frame hands it; a link is made only by kit.link (host-opened).
SCRIPT = r"""
const PANEL=(()=>{
const W=__WORDS__,PAGE=__PAGE__,REGISTER=__REGISTER__,FIRST=__FIRST__,MOST=__MOST__,$=kit.$;
let all=[],open=false,scopes=new Map(),first={value:"",line:""};
const cell=(n)=>n.toLocaleString("en-US");
// A scope: "" for all countries, else a country. Its n (trials there, recruiting or by invitation), its count line
// and its trials page, all worked out on the server from the whole list, not only the trials in the answer.
function scope(){return scopes.get($("tp-country").value)||null}
function chosen(){const v=$("tp-country").value;return v===""?all:all.filter((t)=>t.countries.includes(v))}
function line(){const v=$("tp-country").value,s=scope();
  $("tp-count").textContent=v===first.value?first.line:(s?s.line:first.line)}
// One trial, one block (APP7 C4): its title, then one line: its number · phase · start year.
function row(t){
  const li=document.createElement("li"),meta=document.createElement("p");meta.className="tp-meta";
  const a=document.createElement("a");a.className="mf-row tp-title";a.setAttribute("data-kind","title");
  const s=document.createElement("span");s.textContent=t.title;a.appendChild(s);kit.link(a,t.moonlight_url);
  const n=document.createElement("a");n.className="tp-nct";n.textContent=t.nct_id;kit.link(n,t.url);
  meta.appendChild(n);if(t.meta){const m=document.createElement("span");m.textContent=t.meta;meta.appendChild(m)}
  li.append(a,meta);return li}
function draw(){
  const list=chosen(),more=$("tp-more"),shown=open?list.slice(0,MOST):list.slice(0,FIRST);
  $("tp-list").replaceChildren(...shown.map(row));
  const s0=scope(),total=s0&&s0.n>=list.length?s0.n:list.length;  // the true total, not only the trials carried
  more.hidden=list.length<=FIRST;
  more.textContent=open?W.show_fewer:W.show_all.replace("{n}",cell(total));
  more.setAttribute("aria-expanded",open?"true":"false");
  const s=scope(),box=$("tp-cut");box.replaceChildren();
  if(s&&(open||list.length<=FIRST)&&shown.length<s.n)box.appendChild(kit.cut(shown.length,s.n));
  if(s&&kit.ok(s.page,PAGE))kit.page(s.page)}
function pick(keep){const sel=$("tp-country");sel.replaceChildren();
  for(const [name,s] of scopes){const o=document.createElement("option");o.value=name;
    o.textContent=name===""?W.all_countries.replace("{n}",cell(s.n))
      :W.country_option.replace("{country}",name).replace("{n}",cell(s.n));sel.appendChild(o)}
  sel.value=scopes.has(keep)?keep:""}
let wired=false;
function wire(){if(wired)return;wired=true;
  $("tp-country").addEventListener("change",()=>{open=false;line();draw()});
  $("tp-more").addEventListener("click",()=>{open=!open;draw()})}
return {show(d){
  if(!d||typeof d!=="object"||typeof d.count_line!=="string"||!Array.isArray(d.trials)||!Array.isArray(d.scopes))
    return false;
  const got=new Map();
  for(const s of d.scopes){if(!s||typeof s.name!=="string"||!Number.isInteger(s.n)||typeof s.line!=="string"||
     !kit.ok(s.page,PAGE))return false;got.set(s.name,{n:s.n,line:s.line,page:s.page})}
  const good=[];
  for(const t of d.trials){
    if(!t||typeof t.nct_id!=="string"||!/^NCT\d{8}$/.test(t.nct_id)||typeof t.title!=="string"||
       typeof t.meta!=="string"||!kit.ok(t.url,REGISTER)||!kit.ok(t.moonlight_url,PAGE)||
       !Array.isArray(t.countries))return false;
    good.push({nct_id:t.nct_id,title:t.title,meta:t.meta,url:t.url,moonlight_url:t.moonlight_url,
      countries:t.countries.filter((c)=>typeof c==="string")})}
  if(good.length&&!got.has(""))return false;
  all=good;open=false;scopes=got;
  first={value:typeof d.country==="string"&&got.has(d.country)?d.country:"",line:d.count_line};
  $("tp-count").textContent=d.count_line;
  const note=$("tp-note");note.hidden=!d.note;note.textContent=d.note||"";
  const none=!all.length;
  if(none){$("tp-list").replaceChildren();$("tp-more").hidden=true;$("tp-cut").replaceChildren();
    // the empty state: the country asked for, with its 0, as the only choice
    const asked=typeof d.country==="string"&&d.country?d.country:"",sel=$("tp-country");sel.replaceChildren();
    if(asked){const o=document.createElement("option");o.value=asked;
      o.textContent=W.country_option.replace("{country}",asked).replace("{n}",cell(0));sel.appendChild(o)}
    $("tp-pick").hidden=!asked}
  else{$("tp-pick").hidden=false;pick(first.value);wire();draw()}
  return true}};
})();
"""


def script() -> str:
    return frame.fill(SCRIPT, {
        "__WORDS__": {"all_countries": trials_page.ALL_COUNTRIES, "country_option": WORDS["country_option"],
                      "show_all": medicine_page.SHOW_ALL, "show_fewer": WORDS["show_fewer"]},
        "__PAGE__": data_json.SITE + "/", "__REGISTER__": REGISTER, "__FIRST__": FIRST, "__MOST__": MOST}).strip()


def _line(n: int, invited: int, day: str) -> str:
    say = WORDS["count_one"] if n == 1 else WORDS["count_many"].format(n=trials_page.num(n))
    if n == 0 and invited == 0:  # the empty state (APP9): the checked date alone
        return trials_page.CHECKED.format(date=day)
    return f"{say} {disease_page._invitation_words(invited)}{trials_page.CHECKED.format(date=day)}"


def _day(answer: dict) -> str:
    day = disease_page.day_words(answer.get("checked_on") or "")
    if not day:
        raise ValueError("no checked date")
    return day


def _count_line(answer: dict) -> str:
    """"12 trials are recruiting. 2 more are by invitation only. Checked on 30 November 2026."; the count is the
    answer's own, and so is the checked date."""
    n = answer.get("recruiting")
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("no count")
    invited = answer.get("by_invitation")
    invited = invited if isinstance(invited, int) and not isinstance(invited, bool) else 0
    return _line(n, invited, _day(answer))


def _scopes(answer: dict) -> list:
    """Ticket APP6. All countries, then each country, most trials first: its n (trials there, recruiting or by
    invitation), its count line and its trials page. Counted from the disease's whole list in the trials file the
    tool itself reads (the same index, the same hide list), not only the trials the answer carries."""
    disease_id = answer["disease"]["id"]
    index = trials_page.index_for(api._trials, api._today(), api.RECRUITING_USE_BY_DAYS, api._HIDDEN_TRIALS)
    if index is None or index.checked != answer.get("checked_on"):
        raise ValueError("not the file the answer was read from")
    slug = api._listed_for_trials()[disease_id][0]
    day = _day(answer)
    recruiting, invited, here, there = trials_page.counted(index.of(disease_id))

    def page(country: str = "") -> str:
        return data_json.SITE + trials_page._href(slug, country)

    out = [{"name": "", "n": recruiting + invited, "line": _line(recruiting, invited, day), "page": page()}]
    for name in sorted(set(here) | set(there), key=lambda c: (-(here.get(c, 0) + there.get(c, 0)), c)):
        n_here, n_there = here.get(name, 0), there.get(name, 0)
        out.append({"name": name, "n": n_here + n_there, "line": _line(n_here, n_there, day), "page": page(name)})
    return out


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
        out = {"count_line": _count_line(answer), "trials": trials,
               "note": answer.get("note") if isinstance(answer.get("note"), str) and not trials else "",
               "country": answer.get("country") if isinstance(answer.get("country"), str) else "",
               "scopes": _scopes(answer) if trials else []}
    except (KeyError, TypeError, ValueError):
        return None
    return out  # the footer opens the answer's own url: the trials page, for the country asked


PANEL = frame.Panel(tool=TOOL, uri=URI, name="moonlight_app_trials", body=body_html(), script=script(),
                    words=WORDS_FILE, csp=CSP, data=data, css=CSS)
