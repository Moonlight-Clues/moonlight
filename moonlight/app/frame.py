"""Ticket APP1. The shared frame: one self-contained HTML file per panel, built from a Panel spec.

The page, top to bottom:
    header      44px: the wordmark, and a "Full page" link to the answer's own page on moonlightclues.com.
    safety      the safety line, directly under the header, baked into the HTML: data_json.SAFETY_LINE, the same
                constant every tool answer starts with (mcp_server.SAFETY_LINE). Red and bold, by day and night.
    body        the panel's own markup (the body slot), hidden until the tool result hands it data.
    footer      "Sources" (folded: the answer's sources, each link with a 44px tap area), the release name alone
                ("Open Targets 26.12", ticket APP6), and "Ask a follow-up", shown only when the host says it accepts
                messages (hostCapabilities.message).

Shared script (one inline module, after the pinned MCP Apps client, as mcp_shape_view.py inlines it):
    - theme: the host's (hostContext.theme, and its changes), else prefers-color-scheme; the frame's own light and
      dark palettes (it never relies on the host's CSS variables);
    - resize notices: the client's autoResize (ui/notifications/size-changed on every size change);
    - links: every click on a link is stopped, and a link opens only through the host's open-link request
      (ui/open-link); nothing in the frame navigates by itself;
    - the panel's data comes only from the tool result's _meta[DATA_KEY]; the model never sees it.

Tap rule: a row link (a.mf-row) fills its 44px row; a source link has a 44px tap area and spacing between links.
First view: at most FIRST_VIEW px tall at 390px wide, measured locally (ticket APP6); CI's fonts draw about
CI_FONT_EXTRA px taller, so the browser tests, which run only in CI, allow FIRST_VIEW + CI_FONT_EXTRA.
A list cut short (ticket APP6): protein_page.P9 "Showing {k} of {n}." beside a "Full page" link (kit.cut).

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
SAFETY_LINE = data_json.SAFETY_LINE  # the same constant the tools return
SITE = data_json.SITE
HEADER = 44
TAP = 44
FIRST_VIEW = 460  # px, at 390px wide, measured locally (ticket APP6)
CI_FONT_EXTRA = 20  # px: CI's fonts run about 17 px taller than local, so CI allows FIRST_VIEW + this (480)

# The frame's own palettes. A host's CSS variables never reach here, so both are spelled out. The names are the
# site's (web/index.html), so 3D1's view and PV-1's drawing read them as they do on the site.
LIGHT = {"navy": "#101F31", "paper": "#FFFFFF", "teal": "#429D9A", "teal-text": "#2F7778", "gold": "#E9B45B",
         "line": "#D5E0E2", "muted": "#566877", "focus": "#287D7C", "red": "#B3261E", "band": "#101F31",
         "band-text": "#F5F0E8"}
DARK = {"navy": "#E6DFD3", "paper": "#1B2A45", "teal": "#4FAFAB", "teal-text": "#79C7C2", "gold": "#E9B45B",
        "line": "#33476A", "muted": "#A7B3C1", "focus": "#E9B45B", "red": "#FF8A80", "band": "#0D1626",
        "band-text": "#F5F0E8"}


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


def _vars(palette: dict) -> str:
    return "".join(f"--{k}:{v};" for k, v in palette.items())


CSS = (
    ":root{" + _vars(LIGHT) + "color-scheme:light}"
    ":root[data-theme=dark]{" + _vars(DARK) + "color-scheme:dark}"
    "*,*::before,*::after{box-sizing:border-box}"
    "html,body{margin:0;padding:0;background:var(--paper);color:var(--navy)}"
    "body{font:15px/1.45 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;overflow-wrap:anywhere}"
    "[hidden]{display:none!important}"
    ".mf{max-width:600px}"
    ".mf a{color:var(--teal-text);text-underline-offset:3px}"
    ".mf a:focus-visible,.mf button:focus-visible,.mf summary:focus-visible{outline:3px solid var(--focus);"
    "outline-offset:2px}"
    f".mf-head{{display:flex;align-items:center;justify-content:space-between;gap:8px;height:{HEADER}px;"
    "padding:0 4px 0 14px;background:var(--band);color:var(--band-text)}"
    ".mf-mark{font-size:17px;font-weight:750;letter-spacing:.01em}"
    f".mf .mf-full{{display:inline-flex;align-items:center;min-height:{TAP}px;padding:0 10px;color:var(--band-text);"
    "font-size:14px;font-weight:650}"
    ".mf .mf-full:focus-visible{outline-color:var(--gold);outline-offset:-3px}"
    ".mf-safety{margin:0;padding:8px 14px;font-size:13px;line-height:1.4;font-weight:700;color:var(--red);"
    "border-bottom:1px solid var(--line)}"
    ".mf-body{padding:10px 14px 0}"
    f".mf a.mf-row{{display:flex;align-items:center;min-height:{TAP}px}}"
    ".mf-foot{display:flex;flex-wrap:wrap;align-items:center;gap:0 14px;margin-top:8px;padding:0 14px 6px;"
    "border-top:1px solid var(--line);font-size:13px}"
    f".mf-src summary{{display:inline-flex;align-items:center;min-height:{TAP}px;cursor:pointer;"
    "color:var(--teal-text);font-weight:650}"
    ".mf-src[open]{flex-basis:100%}"
    ".mf-src ul{list-style:none;margin:0 0 6px;padding:0}"
    ".mf-src li{margin:0;padding:0}.mf-src li+li{margin-top:6px}"
    f".mf a.mf-src-link{{display:inline-flex;align-items:center;min-height:{TAP}px;padding:0 2px}}"
    ".mf-src-name{display:inline-flex;align-items:center;min-height:24px}"
    ".mf-src-use{display:block;color:var(--muted);font-size:12px}"
    f".mf-ask{{min-height:{TAP}px;padding:0 14px;border:1px solid var(--teal);border-radius:999px;"
    "background:transparent;color:var(--teal-text);font:inherit;font-size:13px;font-weight:650;cursor:pointer}"
    ".mf-rel{margin-left:auto;color:var(--muted);font-size:12px}"
    ".mf-cut{display:flex;flex-wrap:wrap;align-items:center;gap:0 12px;margin:0;font-size:13px;color:var(--muted)}"
    ".mf .mf-cut a.mf-row{display:inline-flex;font-weight:650}"
)

# Set before the first paint, from the device's own setting; the module then follows the host's theme.
THEME_JS = ('(function(){try{document.documentElement.dataset.theme=matchMedia("(prefers-color-scheme: dark)")'
            '.matches?"dark":"light"}catch(e){}})();')

# The frame's shared code: the client, the theme, links, and kit (what a panel's script may use).
FRAME_JS = r"""
const FW=__FRAME_WORDS__,KEY=__KEY__,SITE=__SITE__;
const $=(id)=>document.getElementById(id);
const app=new MoonlightApps.App({name:"moonlight",version:"1"},{},{autoResize:true});
const DARK_Q="(prefers-color-scheme: dark)";
let hostTheme=null;
function theme(){const dark=hostTheme?hostTheme==="dark":window.matchMedia(DARK_Q).matches;
  document.documentElement.dataset.theme=dark?"dark":"light"}
function fromHost(ctx){if(ctx&&(ctx.theme==="dark"||ctx.theme==="light")){hostTheme=ctx.theme;theme()}}
window.matchMedia(DARK_Q).addEventListener("change",theme);
function ok(url,start){return typeof url==="string"&&url.indexOf(start)===0&&/^https:\/\/[^\s"'<>\\]+$/.test(url)}
// A link only shows where it goes; a tap asks the host to open it (ui/open-link). Nothing navigates by itself.
function link(a,url){if(!ok(url,"https://")){a.removeAttribute("href");a.removeAttribute("data-url");return false}
  a.href=url;a.setAttribute("data-url",url);a.rel="noopener noreferrer";return true}
function stop(e){const a=e.target&&e.target.closest?e.target.closest("a"):null;if(!a)return;e.preventDefault();
  const url=a.getAttribute("data-url");if(e.type==="click"&&ok(url,"https://"))app.openLink({url:url}).catch(()=>{})}
document.addEventListener("click",stop,true);document.addEventListener("auxclick",stop,true);
// A list cut short: "Showing {k} of {n}." beside a Full page link to where the whole list is (ticket APP6).
const num=(n)=>Number(n).toLocaleString("en-US");
function cut(k,n,url){const p=document.createElement("p");p.className="mf-cut";
  const s=document.createElement("span");s.textContent=FW.showing.replace("{k}",num(k)).replace("{n}",num(n));
  p.appendChild(s);const a=document.createElement("a");a.className="mf-row";a.textContent=FW.full_page;
  if(link(a,url))p.appendChild(a);return p}
const kit={$:$,ok:ok,link:link,cut:cut,num:num};
"""

FRAME_START = r"""
let followUp="";
function canAsk(){const c=app.getHostCapabilities&&app.getHostCapabilities();return !!(c&&c.message)}
function askState(){$("mf-ask").hidden=!(followUp&&canAsk())}
$("mf-ask").addEventListener("click",()=>{if(!followUp||!canAsk())return;
  app.sendMessage({role:"user",content:[{type:"text",text:followUp}]}).catch(()=>{})});
function sources(list){const ul=$("mf-src-list");ul.replaceChildren();
  for(const s of Array.isArray(list)?list:[]){if(!s||typeof s.name!=="string")continue;
    const li=document.createElement("li");let name;
    if(s.url&&ok(s.url,"https://")){name=document.createElement("a");name.className="mf-src-link";link(name,s.url)}
    else{name=document.createElement("span");name.className="mf-src-name"}
    name.textContent=s.name;li.appendChild(name);
    if(typeof s.used_for==="string"&&s.used_for){const u=document.createElement("span");u.className="mf-src-use";
      u.textContent=s.used_for;li.appendChild(u)}
    ul.appendChild(li)}
  $("mf-src").hidden=!ul.children.length}
function hide(){$("mf-body").hidden=true;$("mf-foot").hidden=true;$("mf-full").hidden=true;followUp="";askState()}
function show(d){
  if(!d||typeof d!=="object"||!ok(d.page,SITE+"/")){hide();return}
  let shown=false;try{shown=PANEL.show(d.panel)===true}catch(e){shown=false}
  if(!shown){hide();return}
  link($("mf-full"),d.page);$("mf-full").hidden=false;
  sources(d.sources);
  const rel=typeof d.release==="string"?d.release:"";
  $("mf-rel").textContent=rel;$("mf-rel").hidden=!rel;
  followUp=typeof d.follow_up==="string"?d.follow_up:"";askState();
  $("mf-body").hidden=false;$("mf-foot").hidden=false}
app.ontoolresult=(result)=>show(result&&result._meta&&result._meta[KEY]);
app.onhostcontextchanged=(ctx)=>fromHost(ctx);
app.connect().then(()=>{fromHost(app.getHostContext());askState()}).catch(()=>{});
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
    return fill(FRAME_JS, {"__FRAME_WORDS__": {"showing": protein_page.P9, "full_page": WORDS["full_page"]},
                           "__KEY__": DATA_KEY,
                           "__SITE__": SITE}).strip()


def shell(body: str) -> str:
    """The frame's markup around a panel's body: header, safety line, body slot, footer."""
    esc = html.escape
    return (
        '<div class="mf" id="mf">'
        f'<header class="mf-head"><span class="mf-mark">{esc(WORDS["wordmark"])}</span>'
        f'<a class="mf-full" id="mf-full" hidden>{esc(WORDS["full_page"])}</a></header>'
        f'<p class="mf-safety" id="mf-safety" role="note">{esc(SAFETY_LINE)}</p>'
        f'<main class="mf-body" id="mf-body" hidden>{body}</main>'
        '<footer class="mf-foot" id="mf-foot" hidden>'
        f'<details class="mf-src" id="mf-src"><summary>{esc(WORDS["sources"])}</summary>'
        '<ul id="mf-src-list"></ul></details>'
        f'<button type="button" class="mf-ask" id="mf-ask" hidden>{esc(WORDS["ask"])}</button>'
        '<span class="mf-rel" id="mf-rel" hidden></span>'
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
            f"<title>{html.escape(WORDS['wordmark'])}</title>"
            f"<script>{THEME_JS}</script>"
            f"<style>{CSS}{panel.css}</style></head><body>{shell(panel.body)}\n"
            + notices + scripts
            + f"<script type=\"module\">{module}\n</script>\n"
            "</body></html>\n")


def _sources(answer: dict) -> list:
    out = []
    for source in answer.get("sources") or []:
        if not isinstance(source, dict) or not isinstance(source.get("name"), str):
            continue
        row = {"name": source["name"]}
        if isinstance(source.get("used_for"), str):
            row["used_for"] = source["used_for"]
        url = source.get("url")
        if isinstance(url, str) and url.startswith("https://"):
            row["url"] = url
        out.append(row)
    return out


def result_data(answer: dict, panel_data: Optional[dict]) -> Optional[dict]:
    """What the frame reads from the result's _meta[DATA_KEY]: the answer's page, release and sources, the
    follow-up the panel offers, and the panel's own data. None when the panel has nothing to show."""
    if not isinstance(answer, dict) or not isinstance(panel_data, dict):
        return None
    panel_data = dict(panel_data)
    page = panel_data.pop("open_page", None) or answer.get("url")  # APP3: the claim answer has no url of its own
    if not isinstance(page, str) or not page.startswith(SITE + "/"):
        return None
    follow_up = panel_data.pop("follow_up", "")
    release = answer.get("release")
    return {"page": page, "release": release if isinstance(release, str) else "", "sources": _sources(answer),
            "follow_up": follow_up if isinstance(follow_up, str) else "", "panel": panel_data}
