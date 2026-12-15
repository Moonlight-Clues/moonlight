"""Ticket APP1 (layout: ticket APP9). The protein panel on the shared frame, for moonlight_show_protein_shape.

SHAPE2's panel (moonlight/mcp_shape_view.py), moved onto the frame: the same data (mcp_shape_view.panel_data), PV-1's
still drawing, the symbol, full name and UniProt id, SHAPE2's two signed lines, and the same 3D behaviour: only the
"View in 3D" tap loads anything, through 3D1's view (shape3d/view.js) and the pinned 3Dmol.js, both inline, which ask
AlphaFold DB for the model's .cif. The CSP stays AlphaFold DB only.

Ticket APP9 (after app9-mock.html), three states:
    shape       the symbol, Full name and UniProt id on the left, PV-1's still on the right; SHAPE2's "loads from
                AlphaFold DB (EMBL-EBI) when you tap" line; then the outlined "View in 3D" button beside SHAPE2's
                credit (AlphaFold DB, CC BY 4.0, a link to the AlphaFold DB entry)
    3D          after the tap, 3D1's view as it is (its dialog, its signed hint, its key and Close)
    no shape    the symbol (from the answer's own message) and that message (APP7 C1)
The frame's "See the full page" opens the protein's page. mcp_shape_view.py itself is unchanged; with
MCP_APP_ENABLED off its panel is served exactly as before.
"""

import html
from typing import Optional

from moonlight import data_json, mcp_server, mcp_shape_view, protein_page, protein_shape, shape3d
from moonlight.app import frame

TOOL = mcp_shape_view.TOOL  # moonlight_show_protein_shape
URI = "ui://moonlight/app/protein-3.html"  # APP9: a new address, since hosts cache by URI
CSP = {"connectDomains": [mcp_shape_view.ALPHAFOLD_ORIGIN]}  # AlphaFold DB only, as SHAPE2
WORDS_FILE = "protein.json"
WORDS = frame.load_words(WORDS_FILE)
PAGE = data_json.SITE + "/protein/"
STILL = 120  # px, the drawing beside the names (APP9)
# By night the site keeps the shape's gold share at 60% (AF1); by day it is 50% (mcp_shape_view.GOLD_SHARE).
NIGHT_GOLD_SHARE = 60


def _still_rules(head: str, gold: str, navy: str, paper: str, share: int, prefix: str = "") -> str:
    """protein_shape.CSS's colour rules for the still as fixed colours (no variables, no color-mix), as
    mcp_shape_view.still_css() works them out, for any palette."""
    v = mcp_shape_view
    head_c = v._rgb(head)
    tail = v._mix(v._rgb(gold), v._rgb(navy), share)
    paper_c = v._rgb(paper)
    out = [f"{prefix}.ps-h path{{stroke:{paper}}}"]
    for step in range(protein_shape.STEPS):
        colour = v._mix(tail, head_c, round(100 * step / (protein_shape.STEPS - 1)))
        for layer in range(protein_shape.LAYERS):
            out.append(f"{prefix}.ps-l{layer} .ps-c{step}{{stroke:"
                       f"{v._hex(v._mix(colour, paper_c, protein_shape.FOG[layer]))}}}")
    return "".join(out)


def still_css() -> str:
    day, night = frame.LIGHT, frame.DARK
    return (_still_rules(day["teal-text"], day["gold"], day["navy"], day["paper"], mcp_shape_view.GOLD_SHARE)
            + _still_rules(night["teal-text"], night["gold"], night["navy"], night["paper"], NIGHT_GOLD_SHARE,
                           prefix=":root[data-theme=dark] "))


CSS = (
    ".pp-top{display:flex;gap:10px;align-items:flex-start}"
    ".pp-id{flex:1;min-width:0}"
    ".pp-line{margin:0;font-size:15px}.pp-line .lab{color:var(--muted);font-size:13px}"
    ".pp-none{margin:0;padding:10px 0 12px;font-size:15px;line-height:1.45}"
    f".pp-still{{flex:none;width:{STILL}px;margin-top:8px}}"
    ".pp-still svg{display:block;width:100%;height:auto;aspect-ratio:1}"
    "body.mf-open{min-height:600px}"
    + shape3d.CSS.strip()
    # The button (APP9): outlined, 14px, its 44px tap its own box; the credit beside it, a 44px muted link
    + ".s3d{margin:0;max-width:none}.s3d-note{margin:10px 0 8px;font-size:13px;line-height:1.45}"
    f".mf .s3d-open{{min-height:{frame.TAP}px;padding:0;align-items:center}}"
    f".mf .s3d-face{{min-height:{frame.TAP}px;padding:0 14px;border:1px solid var(--teal-text);border-radius:8px;"
    "font-size:14px;line-height:20px;gap:6px}"
    ".pp-fail{margin:4px 0 0;font-size:14px}"
    f".mf .pp-fail a{{display:block;padding:{frame.ROW_PAD} 0;line-height:1.45}}"
    ".pp-credit{margin:0;font-size:13px}"
    f".mf .pp-credit a{{display:flex;align-items:center;min-height:{frame.TAP}px;color:var(--muted);font-weight:400}}"
    ".pp-act{display:flex;flex-wrap:wrap;align-items:flex-start;gap:0 12px;margin-bottom:10px}"
    + still_css()
)


def body_html() -> str:
    """The panel's markup: no address anywhere in it (the links get theirs from the tool result)."""
    esc = html.escape
    words = mcp_shape_view.WORDS  # SHAPE2's two signed lines
    return (
        '<div id="pp-empty" hidden><h1 id="pp-none-symbol"></h1><p class="pp-none" id="pp-none"></p></div>'
        '<div id="pp-shape"><div class="pp-top"><div class="pp-id">'
        '<h1 id="pp-symbol"></h1>'
        f'<p class="pp-line" id="pp-full"><span class="lab">{esc(protein_page.W84)}</span> '
        '<span id="pp-full-text"></span></p>'
        f'<p class="pp-line"><span class="lab">{esc(protein_page.P10)}</span> <span id="pp-acc"></span></p>'
        '</div><div class="pp-still" id="pp-still"></div></div>'
        f'<p class="s3d-note" id="shape-3d-note">{esc(words["loads"])}</p>'
        '<div class="pp-act"><div class="s3d" id="shape-3d">'
        '<button type="button" class="s3d-open" id="shape-3d-open" aria-haspopup="dialog" '
        'aria-describedby="shape-3d-note">'
        '<span class="s3d-face"><span class="s3d-spin" aria-hidden="true"></span>' + shape3d._ROTATE
        + f'{esc(shape3d.WORDS["button"]["text"])}</span></button>'
        '<p class="s3d-msg" role="status"></p>'
        '<p class="pp-fail" id="pp-fail" hidden><a id="pp-fail-link"></a></p></div>'
        f'<p class="pp-credit"><a id="pp-entry">{esc(words["credit"])}</a></p></div></div>')


# The panel's script. It draws only what the frame hands it from the result's _meta; the one way to AlphaFold DB is
# the button's click, which calls 3D1's window.Moonlight3D, as SHAPE2's panel does.
SCRIPT = r"""
const PANEL=(()=>{
const W=__WORDS__,PAGE=__PAGE__,MODEL=__MODEL__,ENTRY=__ENTRY__,$=kit.$;
function still(svg){
  const doc=new DOMParser().parseFromString(String(svg||""),"image/svg+xml"),root=doc.documentElement;
  if(!root||root.nodeName!=="svg"||doc.getElementsByTagName("parsererror").length)return null;
  for(const el of [root,...root.querySelectorAll("*")]){
    if(!["svg","g","path","title"].includes(el.nodeName))return null;
    for(const at of [...el.attributes])if(/^on/i.test(at.name)||/href|src/i.test(at.name))return null}
  return document.importNode(root,true)}
let wired=false;
function wire(){
  if(wired)return;wired=true;
  const button=$("shape-3d-open"),msg=document.querySelector("#shape-3d .s3d-msg"),fail=$("pp-fail");
  button.addEventListener("click",()=>{
    if(!button.getAttribute("data-model")||!window.Moonlight3D)return;
    fail.hidden=true;document.body.classList.add("mf-open");window.Moonlight3D(button)});
  new MutationObserver(()=>{if(msg.textContent===W.error){fail.hidden=false;document.body.classList.remove("mf-open")}})
    .observe(msg,{childList:true,characterData:true,subtree:true});
  document.addEventListener("close",(e)=>{if(e.target&&e.target.id==="shape-3d-view")
    document.body.classList.remove("mf-open")},true)}
return {show(d){
  if(d&&typeof d==="object"&&d.mode==="no_shape"){
    if(typeof d.message!=="string"||!d.message)return false;
    $("pp-none-symbol").textContent=typeof d.symbol==="string"?d.symbol:"";$("pp-none-symbol").hidden=!d.symbol;
    $("pp-none").textContent=d.message;$("pp-empty").hidden=false;$("pp-shape").hidden=true;return true}
  $("pp-empty").hidden=true;$("pp-shape").hidden=false;
  if(!d||typeof d!=="object"||!kit.ok(d.page,PAGE)||!kit.ok(d.model,MODEL)||!kit.ok(d.entry,ENTRY)||
     !/^[A-Z0-9]{6,10}$/.test(d.uniprot||"")||typeof d.symbol!=="string")return false;
  const pic=still(d.still_svg);if(!pic)return false;
  $("pp-symbol").textContent=d.symbol;
  $("pp-full").hidden=!d.name;$("pp-full-text").textContent=d.name||"";
  $("pp-acc").textContent=d.uniprot;
  $("pp-still").replaceChildren(pic);
  const b=$("shape-3d-open");b.setAttribute("data-model",d.model);b.setAttribute("data-symbol",d.symbol);
  kit.link($("pp-entry"),d.entry);
  const back=$("pp-fail-link");back.textContent=d.symbol;kit.link(back,d.page);
  wire();return true}};
})();
"""


def script() -> str:
    return frame.fill(SCRIPT, {"__WORDS__": {"error": shape3d.WORDS["error"]["text"]}, "__PAGE__": PAGE,
                               "__MODEL__": shape3d.model_base("").split("AF-")[0],
                               "__ENTRY__": mcp_shape_view.ENTRY.format(acc="")}).strip()


def libraries():
    """3Dmol.js (pinned, hash-checked) and 3D1's view script, inline, with 3Dmol's licence notices."""
    try:
        library = mcp_shape_view._pinned(shape3d.LIBRARY)
        notices = "".join(mcp_shape_view._notice(shape3d.FOLDER / name) for name in shape3d.LIBRARY["licence_files"])
    except mcp_shape_view.PinMismatch as wrong:
        raise frame.NotServed(str(wrong)) from wrong
    return ((notices, library), ("", shape3d.VIEW_JS))


def _symbol_in(message: str) -> Optional[str]:
    """The symbol in a no_shape message, read back through the message's own signed template."""
    before, _, after = mcp_server.SHAPE_WORDS["errors"]["no_shape"]["message"].partition("{symbol}")
    if not _ or not message.startswith(before) or not message.endswith(after) or len(message) <= len(before + after):
        return None
    return message[len(before):len(message) - len(after)]


def no_shape(answer: dict) -> Optional[dict]:
    """Ticket APP7 C1, APP9. A no_shape answer's panel: the symbol, its own message, and its page (the footer's)."""
    message, url = answer.get("message"), answer.get("url")
    if not isinstance(message, str) or not message or not isinstance(url, str) or not url.startswith(PAGE):
        return None
    return {"mode": "no_shape", "symbol": _symbol_in(message), "message": message, "open_page": url}


def data(answer: dict) -> Optional[dict]:
    """The panel's data for a moonlight_show_protein_shape answer, or None: any other error answer, or a protein
    whose pinned AlphaFold file cannot be read (as SHAPE2's panel_data). A protein with no pinned shape shows its
    no_shape message (APP7 C1)."""
    if isinstance(answer, dict) and answer.get("error") == "no_shape":
        return no_shape(answer)
    if not isinstance(answer, dict) or answer.get("kind") != "protein_shape":
        return None
    url = answer.get("url")
    if not isinstance(url, str) or not url.startswith(PAGE):
        return None
    found = mcp_shape_view.panel_data(url[len(PAGE):])
    if found is None:
        return None
    return found


PANEL = frame.Panel(tool=TOOL, uri=URI, name="moonlight_app_protein", body=body_html(), script=script(),
                    words=WORDS_FILE, csp=CSP, data=data, css=CSS, libraries=libraries)
