"""Ticket APP1 (design and hosts: ticket APP7; layout: ticket APP9). The shared frame: one self-contained HTML
file per panel, built from a Panel spec.

The page, top to bottom (ticket APP9, after app9-mock.html):
    body        the panel's own markup (the body slot), hidden until the tool result hands it data.
    footer      one line after a thin rule: "See the full page" left, a link to the panel's own page (a panel may
                change it: the disease panel names its open tab's address), and "Not medical advice." right, 12px
                muted. Bottom padding max(10px, the host's bottom safe area).
No band, no wordmark, no safety line, no footer Sources and no follow-up in the panel: the tool's text answer
still starts with the safety line, word for word, and it is unchanged.

Shared script (one inline module, after the pinned MCP Apps client, as mcp_shape_view.py inlines it):
    - theme: the host's (hostContext.theme, and its changes; ChatGPT's window.openai.theme), else
      prefers-color-scheme. Text colours are always the frame's own palettes; the surface is the host's
      --color-background-primary when its lightness fits the theme (dark under 20%, light over 85%), else the
      palette's paper (APP7 B2);
    - data: the tool result's _meta[DATA_KEY] (ui/notifications/tool-result); where the notice has none, ChatGPT's
      window.openai.toolResponseMetadata (itself, or its mcp_tool_result._meta / call_tool_result._meta), read at
      start, on connect and on every "openai:set_globals" event (APP7 A3). The model never sees it;
    - height: the client's autoResize (ui/notifications/size-changed), and window.openai.notifyIntrinsicHeight(h)
      after every show and resize where it exists; the page is never under MIN_HEIGHT px, so 0 is never reported;
    - links: every click on a link is stopped; a link opens only through the host: ui/open-link, else
      window.openai.openExternal. Nothing in the frame navigates by itself;
    - one console.info("moonlight-app", {connected, gotData, source, height}) once a panel shows (or, if none has
      after a few seconds, then), for a tester to paste. Console only.

Tap rule (APP7 B5): every link and button is at least TAP px tall, made by its own box (min-height or padding),
and no tap box crosses another. Links have no underline until hovered or focused.
First view: at most FIRST_VIEW px tall at 390px wide, light and dark (ticket APP6).
A list cut short: protein_page.P9 "Showing {k} of {n}." (kit.cut); the footer's link is the way to the whole list.

No CDN, ever: every script is inline. A pinned file whose hash is not pin.json's is never served (NotServed).
"""

import dataclasses
import html
import json
import pathlib
import re
from typing import Callable, Optional, Sequence, Tuple

from moonlight import data_json, mcp_shape_view, protein_page, shape3d

HERE = pathlib.Path(__file__).resolve().parent
WORDS_DIR = HERE / "words"
MIME = mcp_shape_view.MIME  # text/html;profile=mcp-app
DATA_KEY = "moonlight/app"  # the panel's data, in the tool result's _meta
SITE = data_json.SITE
TAP = 44
FIRST_VIEW = 460  # px, at 390px wide (ticket APP6); panels aim near 430, since fonts differ by machine
MIN_HEIGHT = 96  # px: the page is never shorter, so a host is never told 0 (APP7 A4)

# The frame's own palettes (APP7 B2): the text colours are always these; only the surface may be the host's. The
# names are the site's (web/index.html), so 3D1's view and PV-1's drawing read them as they do on the site.
# navy is the text colour, teal-text the link colour, paper the surface when the host's does not fit.
# APP9: mark-gold and tick are the claim marks' colours (app9-mock.html's --gold and --okink); gold stays the
# protein drawing's.
LIGHT = {"navy": "#101F31", "paper": "#FFFFFF", "teal": "#429D9A", "teal-text": "#2F7778", "gold": "#E9B45B",
         "line": "#D5E0E2", "muted": "#566877", "focus": "#287D7C", "red": "#B3261E", "mark-gold": "#B07A14",
         "tick": "#FFFFFF"}
DARK = {"navy": "#ECE7DD", "paper": "#1F1F1E", "teal": "#4FAFAB", "teal-text": "#79C7C2", "gold": "#E9B45B",
        "line": "rgba(255,255,255,.14)", "muted": "#A7B3C1", "focus": "#E9B45B", "red": "#FF8A80",
        "mark-gold": "#E9B45B", "tick": "#10201F"}
# The surfaces the text must read on (APP7 B2): the frame's own, and Claude's and ChatGPT's dark backgrounds.
SURFACES = {"light": ("#FFFFFF",), "dark": ("#1F1F1E", "#262624", "#212121")}
# A host's surface is taken only when it fits the theme: lightness under DARK_MOST by night, over LIGHT_LEAST by day.
DARK_MOST = 0.20
LIGHT_LEAST = 0.85


class NotServed(ValueError):
    """A panel that cannot be built as it is (a pinned file changed, or a script that cannot sit inline)."""


def load_words(name: str) -> dict:
    """words/<name>: key -> text."""
    data = json.loads((WORDS_DIR / name).read_text(encoding="utf-8"))
    return {w["key"]: w["text"] for w in data["words"]}


WORDS = load_words("frame.json")


@dataclasses.dataclass(frozen=True)
class Panel:
    """One panel on the frame.

    tool        the tool whose result opens the panel
    uri         its ui:// address (the resource)
    name        the resource's name
    body        the panel's markup, put in the body slot
    script      the panel's code, run inside the frame's module: it defines const PANEL = {show(data) -> bool}
    words       its words file in words/
    csp         _meta.ui.csp for the resource (the origins it may reach; {} for none)
    data        the tool's answer -> the panel's data (put in the result's _meta), or None for no panel
    css         the panel's own CSS (after the frame's)
    libraries   () -> ((notice_html, classic_script), ...): pinned files the panel needs, read when the HTML is built
    gate        () -> bool: ticket SCI1g, a panel that needs a switch besides MCP_APP_ENABLED; hook.attach leaves the
                panel (and its tool's tools/list entry) out while this is false. Always true unless a panel says so.
    """
    tool: str
    uri: str
    name: str
    body: str
    script: str
    words: str
    csp: dict
    data: Callable[[dict], Optional[dict]]
    css: str = ""
    libraries: Callable[[], Sequence[Tuple[str, str]]] = lambda: ()
    gate: Callable[[], bool] = lambda: True


def _vars(palette: dict) -> str:
    return "".join(f"--{k}:{v};" for k, v in palette.items())


SURFACE = "var(--host-paper,var(--paper))"  # the host's surface when it fits the theme, else the palette's
# A block link's padding that makes a one-line tap area of at least TAP px at line-height 1.45 (APP7 B5).
ROW_PAD = f"calc({TAP / 2 + 0.5}px - .725em)"
# An inline link's padding inside a sentence (APP7 B5): its box is at least TAP px tall, its line height unchanged.
INLINE_PAD = f"calc({TAP / 2 + 1}px - .5em)"

CSS = (
    ":root{" + _vars(LIGHT) + "color-scheme:light}"
    ":root[data-theme=dark]{" + _vars(DARK) + "color-scheme:dark}"
    "*,*::before,*::after{box-sizing:border-box}"
    f"html,body{{margin:0;padding:0;min-height:{MIN_HEIGHT}px;background:{SURFACE};color:var(--navy)}}"
    "body{font:15px/1.45 Inter,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;overflow-wrap:anywhere}"
    "[hidden]{display:none!important}"
    ".mf{width:100%}"
    ".mf a{color:var(--teal-text);text-decoration:none;text-underline-offset:3px}"
    ".mf a:hover,.mf a:focus-visible{text-decoration:underline}"
    ".mf a:focus-visible,.mf button:focus-visible,.mf summary:focus-visible,.mf select:focus-visible{"
    "outline:3px solid var(--focus);outline-offset:2px}"
    # The body (APP9): 4px above, 16px each side; title 18/650, text 15/1.45, small 13, micro 12.
    ".mf-body{padding:4px 16px 0}"
    ".mf h1{margin:8px 0 2px;font-size:18px;line-height:1.3;font-weight:650}"
    f".mf a.mf-row{{display:block;padding:{ROW_PAD} 0;line-height:1.45;font-weight:600}}"
    # A text button (B6): no border, weight 650, its 44px tap made by its own box.
    f".mf .mf-tb{{display:flex;align-items:center;min-height:{TAP}px;margin:0;padding:0;border:0;"
    "background:transparent;color:var(--teal-text);font:inherit;font-size:15px;line-height:20px;font-weight:650;"
    "cursor:pointer;text-align:left}"
    ".mf .mf-tb:hover{text-decoration:underline}"
    ".mf-cut{margin:0;padding:10px 0;font-size:13px;color:var(--muted)}"
    # The footer (APP9): one line after a thin rule, See the full page left, Not medical advice. right.
    ".mf-foot{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:0 12px;"
    "margin:2px 16px 0;padding:0 0 max(10px,var(--safe-b,0px));border-top:1px solid var(--line)}"
    f".mf a.mf-page{{display:flex;align-items:center;min-height:{TAP}px;font-size:14px;line-height:20px;"
    "font-weight:600}"
    ".mf a.mf-page::after{content:'\\00a0\\203A'}"
    ".mf-nma{font-size:12px;line-height:20px;color:var(--muted)}"
)

# Set before the first paint, from the device's own setting; the module then follows the host's theme.
THEME_JS = ('(function(){try{document.documentElement.dataset.theme=matchMedia("(prefers-color-scheme: dark)")'
            '.matches?"dark":"light"}catch(e){}})();')

# The frame's shared code: the client, the hosts (MCP Apps, and ChatGPT's window.openai), the theme and surface,
# links, and kit (what a panel's script may use).
FRAME_JS = r"""
const FW=__FRAME_WORDS__,KEY=__KEY__,SITE=__SITE__,MIN_H=__MIN_HEIGHT__,FIT=__FIT__;
const $=(id)=>document.getElementById(id);
const app=new MoonlightApps.App({name:"moonlight",version:"1"},{},{autoResize:true});
// ChatGPT's own globals, where the host has them (APP7 A3-A5). Read fresh each time: the host may set them late.
function OA(){try{const o=window.openai;return o&&typeof o==="object"?o:null}catch(e){return null}}
const has=(o,f)=>!!(o&&typeof o[f]==="function");
let connected=false;
const DARK_Q="(prefers-color-scheme: dark)";
let hostTheme=null,hostVars=null;
// The surface (APP7 B2): the host's --color-background-primary when its lightness fits the theme, else ours.
function lightness(c){const m=/^rgba?\(([^)]*)\)$/.exec(String(c||"").trim());if(!m)return -1;
  const p=m[1].split(/[\s,\/]+/).filter(Boolean).map(Number);
  if(p.length<3||p.slice(0,3).some((v)=>!isFinite(v))||(p.length>3&&p[3]<1))return -1;
  return (Math.max(p[0],p[1],p[2])+Math.min(p[0],p[1],p[2]))/510}
function surface(){const root=document.documentElement;root.style.removeProperty("--host-paper");
  const v=hostVars&&hostVars["--color-background-primary"];if(typeof v!=="string"||!v||!document.body)return;
  const probe=document.createElement("i");probe.hidden=true;probe.style.backgroundColor=v;
  if(!probe.style.backgroundColor)return;
  document.body.appendChild(probe);const c=getComputedStyle(probe).backgroundColor;probe.remove();
  const l=lightness(c),dark=root.dataset.theme==="dark";
  if(l>=0&&(dark?l<FIT.dark:l>FIT.light))root.style.setProperty("--host-paper",c)}
function theme(){const oa=OA(),t=hostTheme||(oa&&(oa.theme==="dark"||oa.theme==="light")?oa.theme:null);
  const dark=t?t==="dark":window.matchMedia(DARK_Q).matches;
  document.documentElement.dataset.theme=dark?"dark":"light";surface()}
function fromHost(ctx){if(!ctx||typeof ctx!=="object")return;
  if(ctx.theme==="dark"||ctx.theme==="light")hostTheme=ctx.theme;
  if(ctx.styles&&ctx.styles.variables&&typeof ctx.styles.variables==="object")hostVars=ctx.styles.variables;
  const s=ctx.safeAreaInsets;if(s&&typeof s==="object"&&isFinite(s.bottom)&&s.bottom>=0)
    document.documentElement.style.setProperty("--safe-b",Math.ceil(s.bottom)+"px");
  theme()}
window.matchMedia(DARK_Q).addEventListener("change",theme);
function ok(url,start){return typeof url==="string"&&url.indexOf(start)===0&&/^https:\/\/[^\s"'<>\\]+$/.test(url)}
// A link only shows where it goes; a tap asks the host to open it: ui/open-link, else ChatGPT's openExternal.
// Nothing navigates by itself.
function link(a,url){if(!ok(url,"https://")){a.removeAttribute("href");a.removeAttribute("data-url");return false}
  a.href=url;a.setAttribute("data-url",url);a.rel="noopener noreferrer";return true}
function caps(){try{return connected&&app.getHostCapabilities?app.getHostCapabilities()||{}:{}}catch(e){return {}}}
function external(url){const o=OA();if(has(o,"openExternal"))try{Promise.resolve(o.openExternal({href:url})).catch(()=>{})}catch(e){}}
function open(url){if(!ok(url,"https://"))return;const o=OA();
  if(connected&&(caps().openLinks||!has(o,"openExternal"))){app.openLink({url:url}).catch(()=>external(url));return}
  external(url)}
function stop(e){const a=e.target&&e.target.closest?e.target.closest("a"):null;if(!a)return;e.preventDefault();
  if(e.type==="click")open(a.getAttribute("data-url"))}
document.addEventListener("click",stop,true);document.addEventListener("auxclick",stop,true);
// A list cut short: "Showing {k} of {n}." (ticket APP9: the footer's link is the way to the whole list).
const num=(n)=>Number(n).toLocaleString("en-US");
function cut(k,n){const p=document.createElement("p");p.className="mf-cut";
  p.textContent=FW.showing.replace("{k}",num(k)).replace("{n}",num(n));return p}
// The footer's "See the full page": the panel's own page, or the address a panel names (the disease panel's tab).
function page(url){const a=$("mf-page");if(!link(a,url)||!ok(url,SITE+"/")){a.hidden=true;return false}
  a.hidden=false;return true}
const kit={$:$,ok:ok,link:link,cut:cut,num:num,page:page};
"""

FRAME_START = r"""
let last="",gotData=false,source="",told=false,lastH=0;
function foot(){$("mf-foot").hidden=$("mf-body").hidden}
// The height (APP7 A4): never under MIN_H, told to ChatGPT after every show and resize, beside autoResize.
function height(){return Math.max(MIN_H,Math.ceil(document.body.getBoundingClientRect().height))}
function tell(){const h=height(),o=OA();
  if(h!==lastH&&has(o,"notifyIntrinsicHeight")){lastH=h;try{o.notifyIntrinsicHeight(h)}catch(e){}}return h}
function report(){if(told)return;told=true;
  console.info("moonlight-app",{connected:connected,gotData:gotData,source:source,height:height()})}
function hide(){$("mf-body").hidden=true;last="";gotData=false;foot();tell()}
function show(d){
  if(!d||typeof d!=="object"||!ok(d.page,SITE+"/")){hide();return false}
  page(d.page);
  let shown=false;try{shown=PANEL.show(d.panel)===true}catch(e){shown=false}
  if(!shown){hide();return false}
  $("mf-body").hidden=false;foot();tell();return true}
// The data (APP7 A3): the notice's _meta, else ChatGPT's toolResponseMetadata (itself, or the tool result's _meta
// inside it). The same data twice is drawn once (ChatGPT sends its globals often).
const META=(m)=>m&&typeof m==="object"&&m[KEY]&&typeof m[KEY]==="object"?m[KEY]:null;
function fromOpenAI(m){if(m===undefined){const o=OA();m=o?o.toolResponseMetadata:null}
  if(!m||typeof m!=="object")return null;
  return META(m)||META(m.mcp_tool_result&&m.mcp_tool_result._meta)||META(m.call_tool_result&&m.call_tool_result._meta)}
function take(d,from){let s="";try{s=JSON.stringify(d)}catch(e){return}
  if(s===last)return;
  if(show(d)){last=s;gotData=true;source=from;tell();report()}}
app.ontoolresult=(result)=>{const d=META(result&&result._meta);
  if(d){take(d,"tool-result");return}
  const o=fromOpenAI();if(o){take(o,"openai");return}
  if(!gotData)hide()};
app.onhostcontextchanged=(ctx)=>{fromHost(ctx)};
window.addEventListener("openai:set_globals",(e)=>{theme();
  const g=e&&e.detail&&e.detail.globals,d=fromOpenAI(g&&"toolResponseMetadata" in g?g.toolResponseMetadata:undefined)||fromOpenAI();
  if(d)take(d,"set_globals")});
new ResizeObserver(()=>tell()).observe(document.body);
theme();{const d=fromOpenAI();if(d)take(d,"openai")}tell();
setTimeout(()=>{if(!gotData)report()},4000);
app.connect().then(()=>{connected=true;fromHost(app.getHostContext());
  if(!gotData){const d=fromOpenAI();if(d)take(d,"openai")}tell()}).catch(()=>{});
"""


def _js(value) -> str:
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")


def fill(text: str, values: dict) -> str:
    """Each __NAME__ placeholder, there exactly once, replaced by its value as JSON."""
    for name, value in values.items():
        if text.count(name) != 1:
            raise NotServed(f"{name} must be in the script exactly once")
        text = text.replace(name, _js(value))
    return text


def _inline(text: str, what: str) -> str:
    if re.search(r"(?i)</script|<!--", text):
        raise NotServed(f"{what} cannot be put inside a <script> as it is")
    return text


def bridge() -> Tuple[str, str]:
    """(licence notices, module text) of the pinned MCP Apps client, as mcp_shape_view.py inlines it."""
    entry = shape3d.PIN[mcp_shape_view.BRIDGE_KEY]
    try:
        text = mcp_shape_view._bridge_module(mcp_shape_view._pinned(entry))
        notices = "".join(mcp_shape_view._notice(shape3d.FOLDER / name) for name in entry["licence_files"])
    except mcp_shape_view.PinMismatch as wrong:
        raise NotServed(str(wrong)) from wrong
    return notices, text


def frame_js() -> str:
    return fill(FRAME_JS, {"__FRAME_WORDS__": {"showing": protein_page.P9},
                           "__KEY__": DATA_KEY,
                           "__SITE__": SITE,
                           "__MIN_HEIGHT__": MIN_HEIGHT,
                           "__FIT__": {"dark": DARK_MOST, "light": LIGHT_LEAST}}).strip()


def shell(body: str) -> str:
    """The frame's markup around a panel's body: the body slot, then the footer (ticket APP9)."""
    esc = html.escape
    return (
        '<div class="mf" id="mf">'
        f'<main class="mf-body" id="mf-body" hidden>{body}</main>'
        '<footer class="mf-foot" id="mf-foot" hidden>'
        f'<a class="mf-page" id="mf-page" hidden>{esc(WORDS["full_page"])}</a>'
        f'<span class="mf-nma">{esc(WORDS["not_advice"])}</span>'
        '</footer></div>')


def html_text(panel: Panel) -> str:
    """The whole panel, one self-contained HTML file. Raises NotServed if it cannot be built as it is."""
    notices, client = bridge()
    libraries = list(panel.libraries())
    scripts = "".join(f"<script>{_inline(code, panel.name)}</script>\n" for _notice, code in libraries)
    notices = "".join(notice for notice, _code in libraries) + notices
    # The frame's and the panel's code sit in their own block, so no name can clash with the client's own.
    module = "\n".join((client, "{", _inline(frame_js(), "the frame"), _inline(panel.script.strip(), panel.name),
                        FRAME_START.strip(), "}"))
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<script>{THEME_JS}</script>"
            f"<style>{CSS}{panel.css}</style></head><body>{shell(panel.body)}\n"
            + notices + scripts
            + f"<script type=\"module\">{module}\n</script>\n"
            "</body></html>\n")


def result_data(answer: dict, panel_data: Optional[dict]) -> Optional[dict]:
    """What the frame reads from the result's _meta[DATA_KEY]: the answer's page (the footer's link) and the panel's
    own data. None when the panel has nothing to show. No release (APP7 B7), no sources and no follow-up (APP9)."""
    if not isinstance(answer, dict) or not isinstance(panel_data, dict):
        return None
    panel_data = dict(panel_data)
    page = panel_data.pop("open_page", None) or answer.get("url")  # APP3: the claim answer has no url of its own
    if not isinstance(page, str) or not page.startswith(SITE + "/"):
        return None
    return {"page": page, "panel": panel_data}
