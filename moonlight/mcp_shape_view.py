"""Ticket SHAPE2. The protein's shape inside an AI chat, as an MCP App panel (off unless MCP_SHAPE_VIEW_ENABLED).

An assistant that supports MCP Apps (the io.modelcontextprotocol/ui extension) shows a small panel when it calls
moonlight_show_protein_shape (ticket SHAPE3 moved the panel there from moonlight_get_protein, which is text only):
PV-1's still drawing of the protein, its symbol, full name and UniProt id, one line saying where the 3D model comes
from, a "View in 3D" button and AlphaFold DB's credit. Only the tap loads anything:
3D1's view (shape3d/view.js, the same code and words as the protein page) asks AlphaFold DB for the model's .cif,
at the address pinned in shape3d/pin.json, and draws it coloured by AlphaFold's confidence, as the site does.

How it is wired (the MCP Apps specification, SEP-1865, 2026-01-26):
    1. moonlight_show_protein_shape's entry in tools/list carries _meta.ui.resourceUri = URI (and the older flat
       "ui/resourceUri" key, which the official ext-apps server helper also sets for older hosts).
    2. URI is a resource, mime type MIME: one self-contained HTML file, made once when the server is built.
       Its _meta.ui.csp lets the panel connect to alphafold.ebi.ac.uk and nowhere else.
    3. A protein whose AlphaFold file is pinned (protein_shape_ids.json, with its file in protein_shapes/) gets
       the panel's data in the tool result's _meta (DATA_KEY): hosts hand _meta to the panel and do not put it in
       the model's context. Any other protein gets neither of the panel's keys, and the panel stays hidden and draws
       nothing.
       The text answer (content and structuredContent) is the same, byte for byte, either way.

The HTML holds, inline and verbatim: 3Dmol.js (shape3d/pin.json's library, its sha256 checked), 3D1's view
script, and the official MCP Apps client (@modelcontextprotocol/ext-apps, app-with-deps build, pinned under
"mcp_apps_bridge" in the same pin file, its sha256 checked), with their licence notices. A file whose hash does not
match is never served: html() raises, and the server is then built with no panel at all. No CDN, ever.

The switch works only while PROTEIN_PAGES_ENABLED and DATA_JSON_ENABLED are on too, as the protein pages
themselves require. It is read when the server is built, like the other MCP switches. The moonlight-mcp service only:
the website does not import this file.

Words: mcp_shape_words.json, the two new panel lines, signed (approved by Shreshth, 11 Dec 2026). Every other word on the panel is already on the
protein page (protein_page.P10 and W84, shape3d_words.json, protein_shape_words.json).
"""

import hashlib
import html
import json
import os
import pathlib
import re
from typing import Optional

from moonlight import data_json, protein_page, protein_shape, shape3d

HERE = pathlib.Path(__file__).resolve().parent
SETTING = "MCP_SHAPE_VIEW_ENABLED"
URI = "ui://moonlight/shape3d.html"
MIME = "text/html;profile=mcp-app"
TOOL = "moonlight_show_protein_shape"  # ticket SHAPE3: the shape's own tool (was moonlight_get_protein)
DATA_KEY = "moonlight/shape"  # the panel's data, in the tool result's _meta
ALPHAFOLD_ORIGIN = "https://alphafold.ebi.ac.uk"
ENTRY = ALPHAFOLD_ORIGIN + "/entry/{acc}"  # AlphaFold DB's page for the model (the credit links to it)
CSP = {"connectDomains": [ALPHAFOLD_ORIGIN]}
RESOURCE_META = {"ui": {"csp": CSP, "prefersBorder": True}}
TOOL_META = {"ui": {"resourceUri": URI}, "ui/resourceUri": URI}
WORDS_FILE = HERE / "mcp_shape_words.json"
BRIDGE_KEY = "mcp_apps_bridge"
# The day palette of the site (web/index.html's :root). CSS variables from the site never reach a host's iframe,
# so the panel carries the day values, and the drawing's colours are worked out here, not with color-mix.
DAY = {"navy": "#101F31", "teal": "#429D9A", "teal-text": "#2F7778", "gold": "#E9B45B", "paper": "#FFFFFF",
       "line": "#D5E0E2", "muted": "#566877"}
GOLD_SHARE = 50  # protein_shape.CSS: by day the tail is gold 50% with navy


def enabled() -> bool:
    """True only when MCP_SHAPE_VIEW_ENABLED is 1, true, on or yes, and get_protein's own two switches are on."""
    own = os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")
    return own and data_json.enabled() and protein_shape.enabled()


def _load_words() -> dict:
    data = json.loads(WORDS_FILE.read_text(encoding="utf-8"))
    return {w["key"]: w["text"] for w in data["words"]}


WORDS = _load_words()


# ---- the pinned files ----------------------------------------------------------------------

class PinMismatch(ValueError):
    """A pinned file is not the file pin.json names: the panel is not served."""


def _pinned(entry: dict) -> str:
    path = shape3d.FOLDER / entry["file"]
    data = path.read_bytes()
    found = hashlib.sha256(data).hexdigest()
    if found != entry["sha256"] or len(data) != entry["bytes"]:
        raise PinMismatch(f"{entry['file']}: sha256 {found}, {len(data)} bytes; pin.json says "
                          f"{entry['sha256']}, {entry['bytes']} bytes")
    text = data.decode("utf-8")
    if re.search(r"(?i)</script|<!--", text):
        raise PinMismatch(f"{entry['file']} cannot be put inside a <script> as it is")
    return text


def _notice(path: pathlib.Path) -> str:
    """A licence file as an HTML comment, word for word."""
    text = path.read_text(encoding="utf-8")
    if "-->" in text or "<!--" in text:
        raise PinMismatch(f"{path.name} cannot be kept in an HTML comment as it is")
    return f"<!-- {path.name}\n{text}\n-->\n"


_EXPORTS = re.compile(r"export\{([^{}]*)\};\s*\Z")


def _bridge_module(text: str) -> str:
    """The client as one inline module: its own text, then its closing export clause turned into a plain object
    (window-free, module scope), so the panel's code in the same module can use App. Nothing else is touched."""
    found = _EXPORTS.search(text)
    if not found:
        raise PinMismatch("the MCP Apps client does not end with its export clause")
    names = {}
    for part in found.group(1).split(","):
        local, _, public = part.strip().partition(" as ")
        names[public.strip() or local.strip()] = local.strip()
    if "App" not in names:
        raise PinMismatch("the MCP Apps client exports no App")
    return text[:found.start()] + "const MoonlightApps={App:" + names["App"] + "};\n"


# ---- the colours of PV-1's drawing, by day ---------------------------------------------------

def _rgb(colour: str):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def _mix(a, b, share):
    """color-mix(in srgb, a share%, b): a times share plus b times the rest."""
    return tuple(a[k] * share / 100 + b[k] * (100 - share) / 100 for k in range(3))


def _hex(c) -> str:
    return "#" + "".join(f"{max(0, min(255, round(v))):02X}" for v in c)


def still_css() -> str:
    """protein_shape.CSS's colour rules for the still, as fixed day colours (no variables, no color-mix)."""
    head = _rgb(DAY["teal-text"])
    tail = _mix(_rgb(DAY["gold"]), _rgb(DAY["navy"]), GOLD_SHARE)
    paper = _rgb(DAY["paper"])
    out = [f".ps-h path{{stroke:{DAY['paper']}}}"]
    for step in range(protein_shape.STEPS):
        colour = _mix(tail, head, round(100 * step / (protein_shape.STEPS - 1)))
        for layer in range(protein_shape.LAYERS):
            out.append(f".ps-l{layer} .ps-c{step}{{stroke:{_hex(_mix(colour, paper, protein_shape.FOG[layer]))}}}")
    return "".join(out)


# ---- the panel -------------------------------------------------------------------------------

def _js(value) -> str:
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")


CSS = (
    ":root{" + "".join(f"--{k}:{v};" for k, v in DAY.items()) + "--focus:#287D7C}"
    "html,body{margin:0;padding:0;background:var(--paper);color:var(--navy)}"
    "body{font:15px/1.45 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}"
    "body.ml-open{min-height:600px}"
    ".ml{box-sizing:border-box;padding:14px 16px 16px;max-width:460px}"
    ".ml[hidden]{display:none}"
    ".ml h1{font-size:20px;line-height:1.3;margin:0}"
    ".ml a{color:var(--teal-text)}"
    ".ml a:focus-visible{outline:3px solid var(--focus);outline-offset:2px}"
    ".ml-line{margin:2px 0 0}.ml-line[hidden]{display:none}"
    ".ml .lab{color:var(--muted)}"
    ".ml-still{width:100%;max-width:320px;margin:10px 0 6px}"
    ".ml-still svg{display:block;width:100%;height:auto;aspect-ratio:1}"
    ".ml-credit{font-size:12px;color:var(--muted);margin:8px 0 0}"
    ".ml-credit a{color:var(--muted)}"
    ".ml-fail{font-size:14px;margin:4px 0 0}.ml-fail[hidden]{display:none}"
    + still_css() + shape3d.CSS.strip()
)

# The panel's own script. Before the tap it only draws what the tool result's _meta hands it (no address is
# loaded: the drawing is SVG markup, the links are plain links). The one way to AlphaFold DB is the button's
# click handler, which calls 3D1's window.Moonlight3D.
PANEL_JS = r"""
const W=__WORDS__,KEY=__KEY__,PAGE=__PAGE__,MODEL=__MODEL__,ENTRY=__ENTRY__;
const $=(id)=>document.getElementById(id);
const app=new MoonlightApps.App({name:"moonlight",version:"1"},{},{autoResize:true});
function ok(url,start){return typeof url==="string"&&url.indexOf(start)===0&&!/[\s"'<>\\]/.test(url)}
function link(a,url){a.href=url;a.target="_blank";a.rel="noopener noreferrer";
  a.addEventListener("click",(e)=>{e.preventDefault();app.openLink({url:url}).catch(()=>{window.open(url,"_blank","noopener")})})}
function still(svg){
  const doc=new DOMParser().parseFromString(String(svg||""),"image/svg+xml"),root=doc.documentElement;
  if(!root||root.nodeName!=="svg"||doc.getElementsByTagName("parsererror").length)return null;
  for(const el of [root,...root.querySelectorAll("*")]){
    if(!["svg","g","path","title"].includes(el.nodeName))return null;
    for(const at of [...el.attributes])if(/^on/i.test(at.name)||/href|src/i.test(at.name))return null}
  return document.importNode(root,true)}
function show(d){
  const box=$("ml");
  if(!d||typeof d!=="object"||!ok(d.page,PAGE)||!ok(d.model,MODEL)||!ok(d.entry,ENTRY)||
     !/^[A-Z0-9]{6,10}$/.test(d.uniprot||"")||typeof d.symbol!=="string"){box.hidden=true;return}
  const pic=still(d.still_svg);if(!pic){box.hidden=true;return}
  const name=$("ml-name");name.textContent=d.symbol;link(name,d.page);
  $("ml-full").hidden=!d.name;$("ml-full-text").textContent=d.name||"";
  $("ml-acc").textContent=d.uniprot;
  $("ml-still").replaceChildren(pic);
  const b=$("shape-3d-open");b.setAttribute("data-model",d.model);b.setAttribute("data-symbol",d.symbol);
  link($("ml-entry"),d.entry);
  const back=$("ml-fail-link");back.textContent=d.symbol;link(back,d.page);
  box.hidden=false}
app.ontoolresult=(result)=>show(result&&result._meta&&result._meta[KEY]);
const button=$("shape-3d-open"),msg=document.querySelector("#shape-3d .s3d-msg"),fail=$("ml-fail");
button.addEventListener("click",()=>{
  if(!button.getAttribute("data-model")||!window.Moonlight3D)return;
  fail.hidden=true;document.body.classList.add("ml-open");window.Moonlight3D(button)});
new MutationObserver(()=>{if(msg.textContent===W.error){fail.hidden=false;document.body.classList.remove("ml-open")}})
  .observe(msg,{childList:true,characterData:true,subtree:true});
document.addEventListener("close",(e)=>{if(e.target&&e.target.id==="shape-3d-view")document.body.classList.remove("ml-open")},true);
app.connect().catch(()=>{});
"""


def panel_js() -> str:
    text = PANEL_JS
    for name, value in (("__WORDS__", {"error": shape3d.WORDS["error"]["text"]}), ("__KEY__", DATA_KEY),
                        ("__PAGE__", data_json.SITE + "/protein/"),
                        ("__MODEL__", shape3d.model_base("").split("AF-")[0]),
                        ("__ENTRY__", ENTRY.format(acc=""))):
        assert text.count(name) == 1, name
        text = text.replace(name, _js(value))
    return text.strip()


def body_html() -> str:
    """The panel's markup: no address anywhere in it (the links get theirs from the tool result)."""
    esc = html.escape
    return (
        '<main class="ml" id="ml" hidden>'
        '<h1><a id="ml-name"></a></h1>'
        f'<p class="ml-line" id="ml-full"><span class="lab">{esc(protein_page.W84)}</span> <span id="ml-full-text"></span></p>'
        f'<p class="ml-line"><span class="lab">{esc(protein_page.P10)}</span> <span id="ml-acc"></span></p>'
        '<div class="ml-still" id="ml-still"></div>'
        f'<p class="s3d-note" id="shape-3d-note">{esc(WORDS["loads"])}</p>'  # signed (SHAPE2)
        '<div class="s3d" id="shape-3d">'
        '<button type="button" class="s3d-open" id="shape-3d-open" aria-haspopup="dialog" '
        'aria-describedby="shape-3d-note">'
        '<span class="s3d-face"><span class="s3d-spin" aria-hidden="true"></span>' + shape3d._ROTATE
        + f'{esc(shape3d.WORDS["button"]["text"])}</span></button>'
        '<p class="s3d-msg" role="status"></p>'
        '<p class="ml-fail" id="ml-fail" hidden><a id="ml-fail-link"></a></p></div>'
        f'<p class="ml-credit"><a id="ml-entry">{esc(WORDS["credit"])}</a></p>'  # signed (SHAPE2)
        '</main>')


def html_text() -> str:
    """The whole panel, one self-contained HTML file. Raises PinMismatch if a pinned file is not as pinned."""
    library = _pinned(shape3d.LIBRARY)
    bridge = _bridge_module(_pinned(shape3d.PIN[BRIDGE_KEY]))
    view = shape3d.VIEW_JS
    if re.search(r"(?i)</script|<!--", view):
        raise PinMismatch("shape3d/view.js cannot be put inside a <script> as it is")
    notices = "".join(_notice(shape3d.FOLDER / name) for name in
                      (*shape3d.LIBRARY["licence_files"], *shape3d.PIN[BRIDGE_KEY]["licence_files"]))
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>Moonlight</title>"
            f"<style>{CSS}</style></head><body>{body_html()}\n"
            + notices
            + f"<script>{library}</script>\n"
            + f"<script>{view}</script>\n"
            + f"<script type=\"module\">{bridge}\n{panel_js()}\n</script>\n"
            "</body></html>\n")


# ---- the tool result's _meta ------------------------------------------------------------------

def panel_data(slug: Optional[str]) -> Optional[dict]:
    """The panel's data for the protein at slug, or None: no protein, no pinned AlphaFold file, or no file."""
    from moonlight import api  # the files the app opened
    proteins = api._proteins
    row = proteins.by_slug(slug) if proteins is not None and slug else None
    if row is None:
        return None
    acc = protein_page.shape_ids().get(row["id"])
    rows = protein_shape.load(acc) if acc else None
    if rows is None:
        return None
    points = protein_shape.orient(rows)
    title = protein_shape.WORDS["title"]["text"].format(symbol=row["symbol"])
    return {"symbol": row["symbol"], "name": row.get("name") or "", "uniprot": acc,
            "page": data_json.SITE + f"/protein/{row['slug']}",
            "model": shape3d.model_base(acc), "entry": ENTRY.format(acc=acc),
            "still_svg": protein_shape.still_svg(points, protein_shape.PAGE_BOX, title)}


def result_meta(slug: Optional[str]) -> Optional[dict]:
    """The panel's keys for the tool result's _meta, for a protein with a pinned shape; else None (no panel keys)."""
    data = panel_data(slug)
    if data is None:
        return None
    return {"ui": {"resourceUri": URI}, DATA_KEY: data}
