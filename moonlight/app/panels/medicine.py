"""Ticket APP5. The medicine panel on the shared frame, for moonlight_get_medicine.

What it shows, top to bottom (the frame's header and safety line above it, its footer below):
    name            the answer's own name (the medicine page's heading)
    type line       Open Targets' drugType for the medicine, exactly as it comes ("Small molecule", "Antibody", ...);
                    none when the data says "Unknown" or nothing
    drawing         DR1's molecule drawing, beside the name, only where the medicine page draws it (a small molecule
                    with a drawing file); its <title> is drawing_words.json's M11, "Drawing of the {name} molecule".
                    A medicine with no drawing shows none, and the name takes the whole width: no gap
    three tiles     the medicine page's own three tiles: diseases it is approved for, in trials for, proteins it acts
                    on, with the answer's own counts and the page's words (W52/M1, W53/M2, W54/M3)
    boxed warning   medicine_page.BOXED_WARNING_LINE, red, with the official label's link (the medicine's
                    boxed_warning_source), named DailyMed when it is a DailyMed address, else the page's "Source record"
    withdrawal      the answer's own withdrawal line, when it has one (as the medicine page shows it)
    approved        under medicine_page.W52 (always shown, on a phone too: ticket APP7 C3), up to SHOWN of the
                    answer's Approved rows in the main box (the exact diseases) as links in one line, then
                    "Show all {n}" (medicine_page.SHOW_ALL, n the medicine's approved count), which opens up to MOST
                    rows, each its own 44px row; a list cut short ends with protein_page.P9 "Showing {k} of {n}."
                    beside a Full page link to the medicine page's Approved tab (ticket APP6)

The panel's data goes only in the result's _meta (frame.DATA_KEY): the text answer is unchanged. The drawing is
inline in that data: the panel loads nothing, so its CSP names no origin.
"""

import html
import re
from typing import Optional

from moonlight import api, data_json, drawings, medicine_page
from moonlight.app import frame

TOOL = "moonlight_get_medicine"
URI = "ui://moonlight/app/medicine-2.html"  # APP7 A2: a new address, since hosts cache by URI
CSP: dict = {}  # nothing is fetched: the drawing comes in the result's _meta
WORDS_FILE = "medicine.json"
WORDS = frame.load_words(WORDS_FILE)
PAGE = data_json.SITE + "/medicine/"
DAILYMED = "https://dailymed.nlm.nih.gov/"
TAB = "?tab=approved#tabs"  # the medicine page's Approved tab, as its tile links it (medicine_page)
UNKNOWN_TYPE = "Unknown"  # Open Targets' own word for a medicine of no known type: no type line
DRAWING = 48  # px, the drawing beside the name: no taller than the name and type, so the first view stays short
SHOWN = 3  # approved diseases shown at first (APP7 C3)
MOST = 10  # approved diseases "Show all" opens
# The page's tiles, in the page's order: (count key, the word for 1, the word for any other number).
TILES = (("approved", medicine_page.M1, medicine_page.W52),
         ("in_trials", medicine_page.M2, medicine_page.W53),
         ("proteins", medicine_page.M3, medicine_page.W54))


CSS = (
    ".md-top{display:flex;gap:12px;align-items:flex-start}"
    # The type beside the name, on the name's line where it fits, so the first view stays short
    ".md-id{flex:1;min-width:0;display:flex;flex-wrap:wrap;align-items:baseline;column-gap:8px}"
    ".md-type{margin:0;font-size:13px;color:var(--muted)}"
    f".md-pic{{flex:none;width:{DRAWING}px}}"
    ".md-pic svg{display:block;width:100%;height:auto;color:var(--teal-text)}"
    ".md-pic svg path{stroke-width:1.1px}"
    ".md-tiles{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:12px 0 0;padding:0;"
    "list-style:none}"
    ".md-tile{margin:0;padding:4px 8px;border:1px solid var(--line);border-radius:10px}"
    ".md-n{display:block;font-size:20px;font-weight:700;line-height:24px}"
    ".md-lab{display:block;font-size:12px;line-height:16px;color:var(--muted)}"
    ".md-warn{margin:12px 0 0;padding:0 0 0 10px;border-left:3px solid var(--red);color:var(--red);"
    "font-size:14px;font-weight:650;line-height:1.45}"
    f".mf .md-warn a{{padding:{frame.INLINE_PAD} 0}}"
    ".md-note{margin:12px 0 0;font-size:13px;color:var(--muted)}"
    ".md-list{margin:12px 0 0}"
    ".md-head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:0 12px}"
    ".md-h{margin:0;font-size:13px;line-height:20px;font-weight:650;color:var(--muted)}"
# Up to three names on a line, each a 44px tap in its own 44px row (never covering the next line's), then Show all
    ".md-rows{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;align-items:center}"
    ".md-rows li{display:flex;align-items:center;margin:0;padding:0;min-width:0}"
    ".md-rows li+li::before{content:'\\00B7';margin:0 .4em;color:var(--muted)}"
    f".mf .md-rows a.mf-row{{display:block;padding:{frame.ROW_PAD} 0;line-height:1.45}}"
    ".md-rows li.md-all-li::before{content:none}.md-rows li.md-all-li{margin-left:12px}"
    ".md-rows.md-open li{display:block;flex:0 0 100%;border-top:1px solid var(--line)}"
    ".md-rows.md-open li::before{content:none}"
    f".mf .md-rows.md-open a.mf-row{{display:block;padding:{frame.ROW_PAD} 0;line-height:1.45}}"
    ".md-plain{font-weight:600}"
    f".md-open .md-plain{{display:block;padding:{frame.ROW_PAD} 0}}"
    ".md-list .mf-cut{border-top:1px solid var(--line)}"
)


def body_html() -> str:
    """The panel's markup: no address and no medicine's words in it (they come from the tool result)."""
    esc = html.escape
    return (
        '<div class="md-top"><div class="md-id">'
        '<h1 id="md-name"></h1>'
        '<p class="md-type" id="md-type" hidden></p>'
        '</div><div class="md-pic" id="md-pic" hidden></div></div>'
        '<ul class="md-tiles" id="md-tiles" hidden></ul>'
        '<p class="md-warn" id="md-warn" hidden><span id="md-warn-line"></span> <a id="md-warn-link"></a></p>'
        '<p class="md-note" id="md-withdrawal" hidden></p>'
        '<section class="md-list" id="md-list" hidden><div class="md-head">'
        f'<h2 class="md-h" id="md-h">{esc(medicine_page.W52)}</h2>'
        '</div><ul class="md-rows" id="md-rows"></ul>'
        '<button type="button" class="md-all mf-tb" id="md-all" aria-controls="md-rows" hidden></button><div id="md-more"></div></section>')


# The panel's script. It draws only what the frame hands it from the result's _meta. The drawing is taken in only
# when it is the plain shapes DR1 draws: no script, no link, no style, nothing that could reach out.
SCRIPT = r"""
const PANEL=(()=>{
const PAGE=__PAGE__,SHOWN=__SHOWN__,MOST=__MOST__,SHOW_ALL=__SHOW_ALL__,$=kit.$;
const PARTS=["svg","g","path","text","tspan","circle","title"];
function drawing(svg){
  if(typeof svg!=="string"||!svg)return null;
  const doc=new DOMParser().parseFromString(svg,"image/svg+xml"),root=doc.documentElement;
  if(!root||root.nodeName!=="svg"||doc.getElementsByTagName("parsererror").length)return null;
  for(const el of [root,...root.querySelectorAll("*")]){
    if(!PARTS.includes(el.nodeName))return null;
    for(const at of [...el.attributes])if(/^on/i.test(at.name)||/href|src|style/i.test(at.name))return null}
  return document.importNode(root,true)}
function text(v){return typeof v==="string"?v:""}
return {show(d){
  if(!d||typeof d!=="object"||typeof d.name!=="string"||!d.name)return false;
  $("md-name").textContent=d.name;
  $("md-type").textContent=text(d.type);$("md-type").hidden=!text(d.type);
  const pic=d.drawing?drawing(d.drawing):null;
  if(pic)$("md-pic").replaceChildren(pic);else $("md-pic").replaceChildren();
  $("md-pic").hidden=!pic;
  const tiles=$("md-tiles");tiles.replaceChildren();
  for(const t of Array.isArray(d.tiles)?d.tiles:[]){
    if(!t||!Number.isInteger(t.n)||typeof t.label!=="string")continue;
    const li=document.createElement("li"),n=document.createElement("span"),lab=document.createElement("span");
    li.className="md-tile";n.className="md-n";lab.className="md-lab";
    n.textContent=String(t.n);lab.textContent=t.label;li.append(n,lab);tiles.appendChild(li)}
  tiles.hidden=!tiles.children.length;
  const w=d.warning,warn=$("md-warn"),wl=$("md-warn-link");
  if(w&&typeof w.line==="string"&&w.line&&typeof w.link==="string"&&kit.link(wl,w.url)){
    $("md-warn-line").textContent=w.line;wl.textContent=w.link;warn.hidden=false}
  else{warn.hidden=true;wl.textContent=""}
  $("md-withdrawal").textContent=text(d.withdrawal);$("md-withdrawal").hidden=!text(d.withdrawal);
  const rows=(Array.isArray(d.approved)?d.approved:[]).filter((r)=>r&&typeof r.name==="string"&&r.name);
  const m=d.more,cutOk=m&&Number.isInteger(m.k)&&Number.isInteger(m.n)&&m.k<m.n&&kit.ok(m.page,PAGE);
  const total=cutOk?m.n:rows.length;
  // Up to SHOWN diseases in one line, then "Show all {n}"; open, up to MOST rows, then the cut line (APP7 C3).
  const all=$("md-all");
  const draw=(open)=>{const ul=$("md-rows"),shown=rows.slice(0,open?MOST:SHOWN);
    ul.className="md-rows"+(open?" md-open":"");ul.replaceChildren();
    for(const r of shown){const li=document.createElement("li");let el;
      if(r.url&&kit.ok(r.url,"https://")){el=document.createElement("a");el.className="mf-row";kit.link(el,r.url)}
      else{el=document.createElement("span");el.className="md-plain"}
      el.textContent=r.name;li.appendChild(el);ul.appendChild(li)}
    const hold=document.createElement("li");hold.className="md-all-li";hold.appendChild(all);
    all.hidden=open||total<=shown.length;
    if(all.hidden)$("md-list").appendChild(all);else ul.appendChild(hold);
    all.textContent=SHOW_ALL.replace("{n}",kit.num(total));all.setAttribute("aria-expanded",open?"true":"false");
    const box=$("md-more");box.replaceChildren();
    if(cutOk&&(open||rows.length<=SHOWN)&&shown.length<m.n)box.appendChild(kit.cut(shown.length,m.n,m.page))};
  all.onclick=()=>{draw(true);const f=$("md-rows").querySelectorAll("li")[SHOWN];
    const a=f&&f.querySelector("a");if(a)a.focus()};
  draw(false);
  $("md-list").hidden=!rows.length;
  return true}};
})();
"""


def script() -> str:
    return frame.fill(SCRIPT, {"__PAGE__": PAGE, "__SHOWN__": SHOWN, "__MOST__": MOST,
                               "__SHOW_ALL__": medicine_page.SHOW_ALL}).strip()


def type_line(row: dict) -> Optional[str]:
    """Open Targets' drugType as it comes; None for "Unknown" or no type."""
    kind = row["extra"].get("drug_type")
    if not isinstance(kind, str) or not kind.strip() or kind.strip() == UNKNOWN_TYPE:
        return None
    return kind.strip()


def drawing_svg(row: dict, name: str) -> Optional[str]:
    """DR1's drawing as the panel shows it, or None where the medicine page draws none (medicine_page's own rule:
    a protein medicine, no SMILES, or no drawing file). The record (data-mol) and the inline colour are taken out;
    the <title> is M11 with the answer's name, as drawings.drawing_html() makes it."""
    if not medicine_page._drawing_figure(row):
        return None
    svg = drawings.load(row["id"])
    if svg is None:
        return None
    title = html.escape(drawings.title_for(name), quote=False)
    svg = re.sub(r' data-mol="[^"]*"', "", svg, count=1)
    svg = re.sub(r' style="[^"]*"', "", svg, count=1)
    svg = re.sub(r"<title>.*?</title>", lambda _: f"<title>{title}</title>", svg, count=1, flags=re.S)
    return svg.strip()


def tiles(answer: dict) -> list:
    """The page's three tiles, with the answer's own counts. None of them when the answer has no counts (a
    withdrawn medicine's short page)."""
    counts = answer.get("counts") or {}
    out = []
    for key, one, many in TILES:
        n = (counts.get(key) or {}).get("n")
        if isinstance(n, int) and not isinstance(n, bool):
            out.append({"n": n, "label": one if n == 1 else many})
    return out if len(out) == len(TILES) else []


def warning(answer: dict, row: dict) -> Optional[dict]:
    """The boxed-warning line with its label link, or None. Only when the answer carries the line, and the line is
    never shown without its link (medicine_page's rule: never a warning Moonlight cannot point to)."""
    line = answer.get("boxed_warning")
    url = row["extra"].get("boxed_warning_source")
    if not isinstance(line, str) or not line or not isinstance(url, str) or not url.startswith("https://"):
        return None
    link = WORDS["label_link"] if url.startswith(DAILYMED) else medicine_page.SOURCE_RECORD
    return {"line": line, "url": url, "link": link}


def approved(answer: dict) -> tuple:
    """(the Approved tab's rows in its main box, each {name, url}, and {k, n, page} when the list is cut short, else
    None: k rows shown of the n the medicine is approved for, and the medicine page's Approved tab, where all n are).
    Only from the first row of the tab: an answer that starts further down shows no list."""
    tab = (answer.get("tabs") or {}).get("approved")
    if not isinstance(tab, dict) or str(tab.get("cursor", "0")) != "0":
        return [], None
    rows = []
    for row in tab.get("rows") or []:
        if not isinstance(row, dict) or row.get("box", "main") != "main" or not isinstance(row.get("name"), str):
            continue
        url = row.get("url")
        rows.append({"name": row["name"], "url": url if isinstance(url, str) and url.startswith("https://") else None})
    n = ((answer.get("counts") or {}).get("approved") or {}).get("n")
    url = answer.get("url")
    more = ({"k": len(rows), "n": n, "page": url + TAB} if rows and isinstance(n, int) and not isinstance(n, bool)
            and len(rows) < n and isinstance(url, str) and url.startswith(PAGE) else None)
    return rows, more


def data(answer: dict) -> Optional[dict]:
    """The panel's data for a moonlight_get_medicine answer, or None: an error answer, a choice of matches, or a
    medicine whose row the site does not hold."""
    if not isinstance(answer, dict) or answer.get("kind") != "medicine" or answer.get("error"):
        return None
    url, name = answer.get("url"), answer.get("name")
    if not isinstance(url, str) or not url.startswith(PAGE) or not isinstance(name, str) or not name:
        return None
    medicines = api._medicines
    row = medicines.by_slug(url[len(PAGE):]) if medicines is not None else None
    if row is None or row["id"] != answer.get("id"):
        return None
    rows, more = approved(answer)
    withdrawal = answer.get("withdrawal")
    return {"name": name, "type": type_line(row), "drawing": drawing_svg(row, name), "tiles": tiles(answer),
            "warning": warning(answer, row), "withdrawal": withdrawal if isinstance(withdrawal, str) else None,
            "approved": rows, "more": more, "follow_up": WORDS["follow_up"].format(name=name)}


PANEL = frame.Panel(tool=TOOL, uri=URI, name="moonlight_app_medicine", body=body_html(), script=script(),
                    words=WORDS_FILE, csp=CSP, data=data, css=CSS)
