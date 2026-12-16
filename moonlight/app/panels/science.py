"""Ticket SCI1g. The science panel on the shared frame, for moonlight_get_protein with section "science" (SCI1f).

Needs both MCP_APP_ENABLED and SCIENTIST_VIEW_ENABLED: hook.attach leaves the panel out while protein_science is off
(PANEL.gate), so with either switch off the tools/list entry and every answer are as they were. data(answer) gives
the panel's data only when the answer has a "science" key whose value is not null; every other call (other sections,
no section, HTT with no row) gets none, and its answer is untouched.

The look (the same order as the protein page's "For scientists" box, science_box.py):
    the title and its line (L10), then three folds, closed until tapped:
    Ids and size (L11); Structures measured in a lab (L12: at most 5, sharpest first, each linked to RCSB PDB, then
    "All {n} on UniProt"); Binding sites (L13: binding and active sites, as the page labels them).
    The two L14 source lines, each with its link, at the bottom. An empty section has SCI1c's own line (L15).

No new words, and no words.json row: every word is imported from science_box, protein_page (P10) and
protein_science_mcp (the L14 lines), never copied. The data is made here, in Python, from the same functions the
page's box uses, so the panel's script only draws strings it is handed.

csp {}: the panel fetches nothing. A link is drawn only for the hosts in science_box.ALLOWED_HOSTS, here and again
in the script, and a tap opens it through the frame's open-link and nowhere else.
"""

import re
from typing import Optional
from urllib.parse import urlparse

from moonlight import data_json, protein_science, protein_science_mcp, science_box
from moonlight.app import frame
from moonlight.disease_page import num
from moonlight.protein_page import P10

TOOL = "moonlight_get_protein"
URI = "ui://moonlight/app/science-1.html"
CSP: dict = {}  # the panel fetches nothing; every link opens through the host
WORDS_FILE = "science.json"
WORDS = frame.load_words(WORDS_FILE)  # empty: the panel has no words of its own
PAGE = data_json.SITE + "/protein/"
MAX_STRUCTURES = 5
HOSTS = list(science_box.ALLOWED_HOSTS)
ID = re.compile(r"^[A-Za-z0-9]{4,12}$")  # a PDB, UniProt, Ensembl or AlphaFold id, before it goes in an address


def _url(template: str, value) -> str:
    """The address for an id, or "" when the id is not plain or the address is not on an allowed host."""
    if not isinstance(value, str) or not ID.match(value):
        return ""
    return _allowed(template.format(id=value))


def _allowed(url: str) -> str:
    parts = urlparse(url)
    return url if parts.scheme == "https" and parts.hostname in HOSTS else ""


def _id_row(label: str, value, template: str = "") -> dict:
    return {"label": label, "value": value if isinstance(value, str) and value else None,
            "url": _url(template, value) if template else ""}


def _size_row(word: str, value) -> dict:
    if value in (None, ""):
        return {"label": word.split("{n}")[0].strip(), "value": None, "url": "", "text": ""}
    return {"label": "", "value": None, "url": "", "text": word.format(n=num(int(value)))}


def _structures(row: dict, symbol: str) -> dict:
    items = []
    for s in sorted(row.get("structures") or [], key=lambda s: s["rank"])[:MAX_STRUCTURES]:
        facts = []
        method = science_box.METHOD_WORDS.get(s.get("method") or "")
        if method:
            facts.append(method)
        resolution = science_box._resolution(s.get("resolution"))
        if resolution:
            facts.append(resolution)
        chains = []
        for chain, span in s.get("chains") or []:
            a, _, b = str(span).partition("-")
            if a and b:
                chains.append(science_box.CHAIN.format(c=chain, a=a, b=b))
        items.append({"id": s["pdb_id"], "url": _url(science_box.RCSB_ENTRY, s["pdb_id"]),
                      "rest": science_box.DOT + science_box.DOT.join(facts) if facts else "", "chains": chains})
    out = {"heading": science_box.STRUCTURES_HEADING, "line": "", "items": items, "all": None, "empty": ""}
    if not items:
        out["empty"] = science_box.NO_STRUCTURE.format(symbol=symbol)
        return out
    total = row.get("structures_total") or 0
    out["line"] = science_box.STRUCTURES_LINE.format(n=num(total))
    if row.get("uniprot_id"):
        url = _url(science_box.UNIPROT_STRUCTURES, row["uniprot_id"])
        if url:
            out["all"] = {"text": science_box.ALL_ON_UNIPROT.format(n=num(total)), "url": url}
    return out


def _sites(row: dict, symbol: str) -> dict:
    items = []
    for s in science_box.shown_sites(row):
        what = science_box.ACTIVE if s["kind"] == "active" else (s.get("ligand") or "")
        items.append({"text": science_box._place(s) + (science_box.DOT + what if what else "")})
    out = {"heading": science_box.SITES_HEADING, "line": "", "items": items, "empty": ""}
    if items:
        out["line"] = science_box.SITES_LINE
    else:
        out["empty"] = science_box.NO_SITE.format(symbol=symbol)
    return out


def data(answer: dict) -> Optional[dict]:
    """The panel's data for a moonlight_get_protein answer, or None: no "science" key, "science" null (a page with
    no row, HTT), an error, or anything that is not a science section."""
    if not isinstance(answer, dict) or not isinstance(answer.get("science"), dict):
        return None
    row = answer["science"].get("row")
    symbol, url = answer.get("name"), answer.get("url")
    if not isinstance(row, dict) or not isinstance(symbol, str) or not symbol:
        return None
    if not isinstance(url, str) or not url.startswith(PAGE):
        return None
    uniprot = row.get("uniprot_id")
    named = isinstance(uniprot, str) and bool(ID.match(uniprot))
    sources = [{"line": line["line"], "url": _allowed(line["url"]) if (named or line["url"] == protein_science_mcp.PDB_URL) else ""}
               for line in protein_science_mcp.source_lines(uniprot if named else "")]
    return {
        "title": science_box.TITLE, "line": science_box.LINE, "none": science_box.NONE_LISTED,
        "ids_heading": science_box.IDS_HEADING,
        "ids": [_id_row(science_box.ENSEMBL_ID, row.get("protein_id")),
                _id_row(P10, uniprot, science_box.UNIPROT_ENTRY),
                _id_row(science_box.HGNC_ID, row.get("hgnc_id")),
                _id_row(science_box.ALPHAFOLD_ID, row.get("alphafold_id"), science_box.ALPHAFOLD_ENTRY)],
        "sizes": [_size_row(science_box.LENGTH, row.get("length")), _size_row(science_box.MASS, row.get("mass"))],
        "structures": _structures(row, symbol), "sites": _sites(row, symbol), "sources": sources}


CSS = (
    ".sci-line{margin:0 0 8px;font-size:13px;line-height:1.45;color:var(--muted)}"
    ".sci-fold{border-top:1px solid var(--line)}"
    ".sci-fold:last-of-type{border-bottom:1px solid var(--line)}"
    f".sci-fold>summary{{display:flex;align-items:center;gap:10px;min-height:48px;padding:0;cursor:pointer;"
    "list-style:none;font-size:15px;font-weight:650}"
    ".sci-fold>summary::-webkit-details-marker{display:none}"
    ".sci-tri{flex:none;width:9px;height:9px;border-right:2px solid var(--teal-text);"
    "border-bottom:2px solid var(--teal-text);transform:rotate(-45deg)}"
    ".sci-fold[open]>summary .sci-tri{transform:rotate(45deg);margin-top:-4px}"
    ".sci-in{padding:0 0 10px 19px;min-width:0}"
    ".sci-in .sci-line{margin-top:0}"
    ".sci-ids{margin:0;padding:0}"
    ".sci-id{display:flex;flex-wrap:wrap;align-items:center;column-gap:6px;min-height:28px;font-size:14px;"
    "line-height:1.5;overflow-wrap:anywhere}"
    ".sci-id dt{font-weight:650}.sci-id dd{margin:0;min-width:0}"
    ".sci-none{color:var(--muted)}"
    f".mf a.sci-a{{display:inline-flex;align-items:center;min-height:{frame.TAP}px;font-weight:650}}"
    ".sci-list,.sci-sites,.sci-chains{list-style:none;margin:0;padding:0}"
    ".sci-pdb{padding:0 0 6px;border-top:1px solid var(--line);font-size:14px;line-height:1.4}"
    ".sci-pdb:first-child{border-top:0}"
    ".sci-pdb-top{display:flex;flex-wrap:wrap;align-items:center}"
    ".sci-rest{white-space:pre-wrap}"
    ".sci-chains li{font-size:13px;color:var(--muted)}"
    ".sci-sites li{padding:4px 0;border-top:1px solid var(--line);font-size:14px;line-height:1.45}"
    ".sci-sites li:first-child{border-top:0}"
    ".sci-empty{margin:0;padding:2px 0 6px;font-size:14px}"
    ".sci-src{margin:0;font-size:12px;line-height:1.45;color:var(--muted)}"
    f".mf a.sci-s{{display:flex;align-items:center;min-height:{frame.TAP}px;font-size:12px;line-height:1.45;"
    "font-weight:400;color:var(--muted)}"
    ".sci-sources{margin:6px 0 4px}"
)


def body_html() -> str:
    """The panel's markup: the folds' headings are the words the data brings, set by the script."""
    folds = "".join(
        f'<details class="sci-fold" id="sci-{name}"><summary><i class="sci-tri" aria-hidden="true"></i>'
        f'<span id="sci-{name}-head"></span></summary><div class="sci-in" id="sci-{name}-body"></div></details>'
        for name in ("ids", "structures", "sites"))
    return (f'<div id="sci-box"><h1 id="sci-title"></h1><p class="sci-line" id="sci-intro"></p>{folds}'
            f'<div class="sci-sources" id="sci-sources"></div></div>')


SCRIPT = r"""
const PANEL=(()=>{
const HOSTS=__HOSTS__,$=kit.$;
const str=(v)=>typeof v==="string"?v:"";
const arr=(v)=>Array.isArray(v)?v:[];
function good(url){if(!kit.ok(url,"https://"))return false;try{return HOSTS.includes(new URL(url).hostname)}catch(e){return false}}
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
function link(cls,text,url){if(!good(url))return null;const a=el("a",cls,text);return kit.link(a,url)?a:null}
function ids(d,box){
  const dl=el("dl","sci-ids");
  const row=(label,value,url)=>{const r=el("div","sci-id");
    if(label){r.appendChild(el("dt","",label))}
    const dd=el("dd","");
    if(value===null||value===undefined){dd.appendChild(el("span","sci-none",str(d.none)))}
    else{const a=url?link("sci-a",str(value),url):null;dd.appendChild(a||document.createTextNode(str(value)))}
    r.appendChild(dd);return r};
  for(const r of arr(d.ids))dl.appendChild(row(str(r.label),r.value,r.url));
  for(const s of arr(d.sizes)){
    if(str(s.text)){const r=el("div","sci-id",s.text);dl.appendChild(r)}
    else dl.appendChild(row(str(s.label),null,""))}
  box.replaceChildren(dl)}
function structures(s,box){
  box.replaceChildren();
  if(str(s.empty)){box.appendChild(el("p","sci-empty",s.empty));return}
  if(str(s.line))box.appendChild(el("p","sci-line",s.line));
  const ol=el("ol","sci-list");
  for(const i of arr(s.items)){const li=el("li","sci-pdb"),top=el("span","sci-pdb-top");
    top.appendChild(link("sci-a",str(i.id),i.url)||el("span","",str(i.id)));
    if(str(i.rest))top.appendChild(el("span","sci-rest",i.rest));
    li.appendChild(top);
    const chains=arr(i.chains);
    if(chains.length){const ul=el("ul","sci-chains");for(const c of chains)ul.appendChild(el("li","",str(c)));li.appendChild(ul)}
    ol.appendChild(li)}
  box.appendChild(ol);
  if(s.all&&typeof s.all==="object"){const a=link("sci-a",str(s.all.text),s.all.url);
    if(a){const p=el("p","sci-all");p.appendChild(a);box.appendChild(p)}}}
function sites(s,box){
  box.replaceChildren();
  if(str(s.empty)){box.appendChild(el("p","sci-empty",s.empty));return}
  if(str(s.line))box.appendChild(el("p","sci-line",s.line));
  const ul=el("ul","sci-sites");
  for(const i of arr(s.items))ul.appendChild(el("li","",str(i.text)));
  box.appendChild(ul)}
function credits(list,box){
  box.replaceChildren();
  for(const s of arr(list)){const text=str(s.line);if(!text)continue;
    const a=link("sci-s",text,s.url);box.appendChild(a||el("p","sci-src",text))}}
return {show(d){
  if(!d||typeof d!=="object"||!str(d.title)||!d.structures||!d.sites)return false;
  $("sci-title").textContent=d.title;$("sci-intro").textContent=str(d.line);
  $("sci-ids-head").textContent=str(d.ids_heading);
  $("sci-structures-head").textContent=str(d.structures.heading);
  $("sci-sites-head").textContent=str(d.sites.heading);
  ids(d,$("sci-ids-body"));structures(d.structures,$("sci-structures-body"));sites(d.sites,$("sci-sites-body"));
  credits(d.sources,$("sci-sources"));
  for(const id of ["sci-ids","sci-structures","sci-sites"])$(id).open=false;
  return true}};
})();
"""


def script() -> str:
    return frame.fill(SCRIPT, {"__HOSTS__": HOSTS}).strip()


PANEL = frame.Panel(tool=TOOL, uri=URI, name="moonlight_app_science", body=body_html(), script=script(),
                    words=WORDS_FILE, csp=CSP, data=data, css=CSS, gate=protein_science.enabled)
