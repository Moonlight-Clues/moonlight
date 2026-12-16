"""Ticket EA3. The expanded access view inside the disease and medicine panels, behind EXPANDED_ACCESS_ENABLED.

Off (the default), nothing here is used: hook.attach serves the disease and medicine panels exactly as they were,
at their APP9 addresses (disease-3, medicine-3), and every resource is byte for byte what it was.

On, hook.attach serves each of the two panels at a new address (URIS: hosts cache a panel by its address), with
this view added beside the panel's own body. A tool result whose answer holds the expanded_access section (asked for
by name) shows this view in the APP9 frame; any other result shows the panel as it was, from the panel's own data.

The view, top to bottom:
    heading     "Expanded access records" (EA1's title) with the number of records
    red line    K6, in the frame's red, as the disease panel's red line (signed by Kashish 2026-12-15, expanded_access_mcp.K6)
    rows        compact, FIRST at first, each name on one line (an ellipsis where it is longer, the whole name in its
                title): the treatment (the decisions file's "Treatment shown"), then "and {n} more", and the register
                record (NCT number, a 44px link opened through the host) at the right end; one disease, then
                "and {n} more"; the confirmed month with the amber note ("over a year ago", one line) and "Temporarily not
                available" where it is; the label, where the decisions file gives one. Names are plain text.
                Who the record covers is in the text answer, not in the compact row.
    last row    "Checked on {date}." (trials_page.CHECKED, signed) and, at its right end, "Show all {n}"
                (medicine_page.SHOW_ALL), which opens up to MOST rows, then protein_page.P9 "Showing {k} of {n}." when
                cut short
The footer's "See the full page" opens /expanded-access. No new words here: K6 is expanded_access_mcp's.
"""

import dataclasses
from typing import Optional

from moonlight import expanded_access_mcp, expanded_access_page, medicine_page
from moonlight.app import frame

URIS = {"moonlight_get_disease": "ui://moonlight/app/disease-4.html",
        "moonlight_get_medicine": "ui://moonlight/app/medicine-4.html"}
FIRST = 3   # rows in the first view (at most frame.FIRST_VIEW px at 390, both hosts, both fonts)
MOST = 10   # rows Show all opens, and the rows the panel's data carries

WORDS = {
    "title": expanded_access_page.TITLE, "more": expanded_access_page.MORE, "old": expanded_access_page.OLD,
    "paused": expanded_access_page.TEMPORARY_HEADING, "show_all": medicine_page.SHOW_ALL,
}

CSS = (
    ":root{--ea-amber:#7A5208;--ea-amber-bg:#FBF1DC}"
    ":root[data-theme=dark]{--ea-amber:#E9B45B;--ea-amber-bg:#3A3320}"
    ".mf .eav-h{margin:8px 0 2px}"
    # The last row: the checked date left, "Show all {n}" at its right end, one 44px row
    f".eav-foot{{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:0 12px;"
    f"min-height:{frame.TAP}px}}"
    ".eav-red{margin:0 0 2px;font-size:13px;line-height:1.4;font-weight:650;color:var(--red)}"
    ".eav-rows{list-style:none;margin:0;padding:0}"
    ".eav-row{margin:0;padding:5px 0;border-bottom:1px solid var(--line)}"
    # Compact rows: each name on one line, cut with an ellipsis where it is longer, its "and {n} more" always seen
    ".eav-line{display:flex;align-items:baseline;gap:4px;min-width:0;margin:0}"
    ".eav-name{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}"
    ".eav-mu{flex:none;color:var(--muted);font-weight:400;white-space:nowrap}"
    ".eav-t{font-size:15px;line-height:20px;font-weight:650}"
    ".eav-d{font-size:14px;line-height:19px}"
    # Ticket EA7a: no condition in the register: "Not given in the record", muted like the meta line
    ".eav-d.eav-gap{font-size:12.5px;color:var(--muted)}"
    # The meta line: confirmed, the amber note, paused. The register record sits at the treatment line's right end,
    # its 44px tap made by its own box, reaching into the row's own space only (5px above, the disease line below)
    # Each part whole and on one line; the line wraps between parts where they do not fit (320px, a wide font)
    ".eav-w{display:flex;flex-wrap:wrap;align-items:center;gap:0 6px;font-size:12.5px;line-height:18px;"
    "color:var(--muted)}"
    ".eav-w>span{white-space:nowrap}"
    f".mf a.eav-nct{{flex:none;align-self:center;display:flex;align-items:center;min-height:{frame.TAP}px;"
    "margin:-12px 0 -12px auto;padding-left:8px;font-size:13px;font-weight:650;white-space:nowrap}"
    ".eav-l{margin:0;font-size:12.5px;line-height:18px;color:var(--navy);font-weight:650;overflow:hidden;"
    "text-overflow:ellipsis;white-space:nowrap}"
    ".eav-am{color:var(--ea-amber);background:var(--ea-amber-bg);border-radius:4px;padding:0 4px;font-weight:650;"
    "white-space:nowrap}"
    ".eav-c{margin:0;font-size:12px;line-height:1.35;color:var(--muted)}"
    ".eav-empty{margin:6px 0 8px;font-size:14px}"
)

BODY = ('<section class="eav" id="eav" hidden><h1 class="eav-h" id="eav-h"></h1>'
        '<p class="eav-red" id="eav-red"></p><ul class="eav-rows" id="eav-rows"></ul><div id="eav-more"></div>'
        '<div class="eav-foot"><p class="eav-c" id="eav-c"></p>'
        '<button type="button" class="mf-tb" id="eav-all" aria-controls="eav-rows" hidden></button></div></section>')

# The view's code: PANEL_BASE is the panel's own; PANEL shows one or the other. textContent only; every link
# through kit.link (https only, opened by the host).
SCRIPT = r"""
const PANEL=(()=>{
const EW=__EA_WORDS__,FIRST=__EA_FIRST__,MOST=__EA_MOST__,REG=__EA_REGISTER__,$=kit.$;
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;
  if(text!==undefined)e.textContent=text;return e}
const isNum=(n)=>typeof n==="number"&&Number.isInteger(n)&&n>=0;
const str=(v)=>typeof v==="string"?v:"";
let openAll=null,wired=false;
// One name on one line (cut with an ellipsis where it is longer; its whole name in the title), then "and {n} more"
function line(cls,name,n){const p=el("p","eav-line "+cls),s=el("span","eav-name",name);s.title=name;p.appendChild(s);
  if(isNum(n)&&n>0)p.appendChild(el("span","eav-mu",EW.more.replace("{n}",kit.num(n))));return p}
function row(r){const li=el("li","eav-row");
  const top=line("eav-t",str(r.treatment),r.treatment_more);li.appendChild(top);
  if(kit.ok(r.url,REG)){const a=el("a","eav-nct",str(r.nct));if(kit.link(a,r.url))top.appendChild(a)}
  li.appendChild(line(r.disease_none===true?"eav-d eav-gap":"eav-d",str(r.disease),r.disease_more));
  const w=el("div","eav-w");w.appendChild(el("span","",str(r.confirmed)));
  if(r.amber===true)w.appendChild(el("span","eav-am",EW.old));
  if(r.paused===true)w.appendChild(el("span","","· "+EW.paused));
  li.appendChild(w);
  if(str(r.label)){const l=el("p","eav-l",r.label);l.title=r.label;li.appendChild(l)}
  return li}
function view(d){
  const rows=(Array.isArray(d.rows)?d.rows:[]).filter((r)=>r&&typeof r==="object"&&str(r.treatment));
  const n=isNum(d.count)?d.count:rows.length;
  $("eav-h").textContent=EW.title+" ("+kit.num(n)+")";
  $("eav-red").textContent=str(d.red);$("eav-red").hidden=!str(d.red);
  $("eav-c").textContent=str(d.checked);$("eav-c").hidden=!str(d.checked);
  const ul=$("eav-rows"),box=$("eav-more"),all=$("eav-all");
  const draw=(open)=>{const shown=rows.slice(0,open?MOST:FIRST);ul.replaceChildren(...shown.map(row));box.replaceChildren();
    all.hidden=open||rows.length<=FIRST;
    if(!shown.length&&str(d.empty)){box.appendChild(el("p","eav-empty",d.empty));return}
    if(open&&n>shown.length)box.appendChild(kit.cut(shown.length,n))};
  all.textContent=EW.show_all.replace("{n}",kit.num(n));
  openAll=()=>{draw(true);const f=ul.children[FIRST];const a=f&&f.querySelector("a");if(a)a.focus()};
  if(!wired){wired=true;all.addEventListener("click",()=>{if(openAll)openAll()})}
  draw(false);return true}
return {show(d){const ea=!!(d&&typeof d==="object"&&d.mode==="expanded_access");
  $("eav").hidden=!ea;$("eav-base").hidden=ea;
  if(ea)return view(d);
  return PANEL_BASE.show(d)}};
})();
"""


def _script(base: frame.Panel) -> str:
    own = base.script.replace("const PANEL=", "const PANEL_BASE=", 1)
    if own == base.script:
        raise frame.NotServed(f"{base.name}'s script has no PANEL to wrap")
    return own + "\n" + frame.fill(SCRIPT, {"__EA_WORDS__": WORDS, "__EA_FIRST__": FIRST, "__EA_MOST__": MOST,
                                            "__EA_REGISTER__": expanded_access_page.REGISTER}).strip()


def _data(base: frame.Panel):
    def data(answer: dict) -> Optional[dict]:
        found = expanded_access_mcp.panel_data(answer, most=MOST)
        if found is None:
            return base.data(answer)  # any other answer: the panel's own data, as it was
        return {**found, "open_page": expanded_access_mcp.LIST_PAGE}
    return data


def wrap(base: frame.Panel) -> frame.Panel:
    """The panel at its new address, with the expanded access view beside its own body."""
    return dataclasses.replace(
        base, uri=URIS[base.tool], body=f'<div id="eav-base">{base.body}</div>{BODY}', script=_script(base),
        css=base.css + CSS, data=_data(base))


def applies(panel: frame.Panel) -> bool:
    return panel.tool in URIS and expanded_access_mcp.enabled()
