"""Ticket 3D1. The protein's shape in 3D, on its page, only when the visitor taps.

Nothing changes until the tap. Under PV-1's drawing (protein_shape.shape_html) the page gets one button,
"View in 3D" (ticket 3D1b), with one line under it saying the tap loads the shape from AlphaFold DB (EMBL-EBI):
the visitor's own browser asks EBI, so they are told. Before the tap the page asks for nothing new: the
button, the line and a small script are all in the page, and no address in them is loaded until the tap
(tests/test_shape3d_3d1.py proves the page is otherwise byte for byte what it was).

On the tap, the page's small script loads view_js() from Moonlight (/shape3d/view-<hash>.js), which loads
3Dmol.js from Moonlight too (/shape3d/3Dmol-<version>-min.js, pinned in shape3d/pin.json, BSD-3-Clause,
its licence files beside it) and AlphaFold DB's model file for the protein's UniProt accession
(the .cif only: MAIN 9's 3D1 ruling, as 3Dmol.js 2.5.5 misreads AlphaFold DB's .bcif), then shows the cartoon shape coloured by AlphaFold's confidence in its
four standard bands, with a key. See shape3d/view.js.

Where the button shows: only where PV-1's drawing shows, that is a listed protein whose AlphaFold file is
pinned in protein_shape_ids.json. A protein with no AlphaFold model has no drawing, so no button.
No 3D on paper: print shows PV-1's still drawing only.

The AlphaFold version and address are pinned in shape3d/pin.json and checked at image build for a sample of
proteins (scripts/check_alphafold.py): if AlphaFold DB moves past the pinned version, the build fails.

Words: shape3d_words.json, all UNSIGNED. Behind PROTEIN_PAGES_ENABLED, as the whole protein page is.

Ticket SCI1d: "Show on the shape". shape3d/view.js is made into two scripts. VIEW_JS, today's view, leaves out every
/*+gold*/ part, so it is byte for byte what it was and keeps its name. VIEW_GOLD_JS keeps them: the same view, which
can also draw one binding or active site's amino acids in gold (GOLD, day and night) with a caption. A page loads
the gold one only when its "For scientists" box shows the site buttons (science_box.can_show); there "View in 3D"
loads it too, and opens with no gold. Same two hosts: Moonlight's /shape3d/ and alphafold.ebi.ac.uk.

Ticket FIXP (AUDIT-V2: V2, V4, V5). With a site shown, the gold view draws the rest of the shape in one soft grey, a little
see-through (GREY, SEE), with no confidence colours, so the site shows even from behind; the site's ribbon is gold and
its atoms are gold spheres; the view zooms so the site fills about a third of the stage (SHARE), the rest round it; and
the confidence key is hidden until "View in 3D". Both views fit the whole shape inside the stage, across as well as
down (view.js's fit(); 3Dmol.js's zoomTo fits the height only, which cut long shapes off on a phone). fit() is in
neither of the parts home_v3 copies from view.js, so the home page's 3D script is byte for byte as before.
"""

import hashlib
import html
import json
import pathlib
import re
from typing import Optional

from moonlight import protein_shape

HERE = pathlib.Path(__file__).resolve().parent
FOLDER = HERE / "shape3d"
WORDS_FILE = HERE / "shape3d_words.json"
PIN_FILE = FOLDER / "pin.json"
VIEW_TEMPLATE = FOLDER / "view.js"
ROUTE = "/shape3d/"
_ACC = protein_shape._ACC

# AlphaFold DB's four standard confidence bands (pLDDT), and its own colours for them, highest first.
BANDS = (
    {"key": "very_high", "above": 90, "colour": "#0053D6"},
    {"key": "confident", "above": 70, "colour": "#65CBF3"},
    {"key": "low", "above": 50, "colour": "#FFDB13"},
    {"key": "very_low", "above": None, "colour": "#FF7D45"},
)


def _load_words() -> dict:
    data = json.loads(WORDS_FILE.read_text(encoding="utf-8"))
    return {w["key"]: w for w in data["words"]}


WORDS = _load_words()
PIN = json.loads(PIN_FILE.read_text(encoding="utf-8"))
LIBRARY = PIN["library"]
ALPHAFOLD = PIN["alphafold"]
LIBRARY_FILE = FOLDER / LIBRARY["file"]


def model_base(acc: str) -> str:
    """AlphaFold DB's address for the model, without its ending (the view adds .cif)."""
    return ALPHAFOLD["model"].format(acc=acc, version=ALPHAFOLD["version"])


# ---- the view script, made once ------------------------------------------------------------

VIEW_CSS = (
    "dialog.s3d-view{box-sizing:border-box;width:min(94vw,760px);max-height:94vh;padding:16px;border:1px solid var(--line);"
    "border-radius:14px;background:var(--paper);color:var(--navy);overflow:auto}"
    "dialog.s3d-view::backdrop{background:#0D1626B3}"
    ".s3d-title{font-size:18px;margin:0 0 10px}"
    ".s3d-stage{position:relative;width:100%;height:min(64vh,520px);touch-action:none;border-radius:12px;"
    "border:1px solid var(--line);overflow:hidden}"
    ".s3d-stage:focus{outline:none}"
    ".s3d-stage:focus-visible,.s3d-close:focus-visible{outline:3px solid var(--focus,#287D7C);outline-offset:3px}"
    ".s3d-stage[data-pointer]:focus-visible{outline:none}"
    ".s3d-hint{font-size:13px;color:var(--muted);margin:8px 0 0}"
    ".s3d-key{margin:10px 0 0;font-size:14px}"
    ".s3d-key-title{margin:0 0 4px}"
    ".s3d-key ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:4px 16px}"
    ".s3d-key li{display:flex;align-items:center;gap:6px}"
    ".s3d-sw{display:inline-block;width:14px;height:14px;border-radius:3px;border:1px solid var(--line);flex:none}"
    ".s3d-credit{font-size:12px;color:var(--muted);margin:10px 0 12px}"
    ".s3d-close{min-height:44px;min-width:88px;padding:0 18px;border:1px solid var(--line);border-radius:999px;"
    "background:var(--paper);color:var(--navy);font:inherit;font-weight:650;cursor:pointer}"
    "dialog.s3d-view[open]{display:flex;flex-direction:column;overflow:hidden}"
    "dialog.s3d-view[open] .s3d-stage{flex:0 8 min(64vh,520px);height:auto;min-height:180px}"
    "dialog.s3d-view[open] .s3d-title,dialog.s3d-view[open] .s3d-hint,dialog.s3d-view[open] .s3d-key,"
    "dialog.s3d-view[open] .s3d-credit,dialog.s3d-view[open] .s3d-close{flex:none}"
    "@media(max-height:620px){dialog.s3d-view[open]{padding:12px}.s3d-title{margin-bottom:6px}"
    ".s3d-credit{margin:6px 0 8px}dialog.s3d-view[open] .s3d-key{flex:0 1 auto;min-height:56px;overflow-y:auto}}"
    "@media print{dialog.s3d-view{display:none!important}}"
)


def _js_value(value) -> str:
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")


GOLD = "#E9B45B"   # SCI1d: a site's amino acids, as the board draws them, day and night

# SCI1d: the caption under the title, "{place} in gold.", with a gold swatch. Only in the gold view.
GOLD_CSS = (
    ".s3d-gold{display:flex;align-items:center;gap:8px;margin:0 0 8px;font-size:14px;font-weight:650;overflow-wrap:anywhere}"
    ".s3d-gold .s3d-sw{background:" + GOLD + "}"
    "dialog.s3d-view[open] .s3d-gold{flex:none}"
)

_GOLD_PART = re.compile(r"/\*\+gold\*/.*?/\*-gold\*/", re.S)
_GOLD_MARK = re.compile(r"/\*[+-]gold\*/")


def view_js(gold: bool = False) -> str:
    """The script the tap loads: shape3d/view.js with the words, the library's address, the bands and
    the view's CSS put in. gold (SCI1d): keep the /*+gold*/ parts (marks taken out); otherwise leave them out."""
    template = VIEW_TEMPLATE.read_text(encoding="utf-8")
    text = _GOLD_MARK.sub("", template) if gold else _GOLD_PART.sub("", template)
    assert not _GOLD_MARK.search(text)
    words = {k: w["text"] for k, w in WORDS.items() if k not in ("button", "note")}
    words["credit"] = protein_shape.WORDS["credit"]["text"]   # as on the drawing
    words["close"] = protein_shape.WORDS["close"]["text"]
    for name, value in (("__WORDS__", words), ("__LIB__", ROUTE + LIBRARY["file"]),
                        ("__BANDS__", [{"key": b["key"], "above": b["above"], "colour": b["colour"]} for b in BANDS]),
                        ("__CSS__", VIEW_CSS + (GOLD_CSS if gold else ""))):
        assert text.count(name) == 1, name
        text = text.replace(name, _js_value(value))
    return text


VIEW_JS = view_js()
VIEW_NAME = f"view-{hashlib.sha256(VIEW_JS.encode('utf-8')).hexdigest()[:12]}.js"
VIEW_GOLD_JS = view_js(gold=True)   # SCI1d
VIEW_GOLD_NAME = f"view-{hashlib.sha256(VIEW_GOLD_JS.encode('utf-8')).hexdigest()[:12]}.js"


def asset(name: str) -> Optional[tuple]:
    """(bytes, media type) for a file served under /shape3d/, or None. Only these names, nothing else."""
    if name == VIEW_NAME:
        return VIEW_JS.encode("utf-8"), "text/javascript; charset=utf-8"
    if name == VIEW_GOLD_NAME:
        return VIEW_GOLD_JS.encode("utf-8"), "text/javascript; charset=utf-8"
    if name == LIBRARY["file"]:
        return LIBRARY_FILE.read_bytes(), "text/javascript; charset=utf-8"
    if name in LIBRARY["licence_files"]:
        return (FOLDER / name).read_bytes(), "text/plain; charset=utf-8"
    return None


# ---- what the page carries before the tap ---------------------------------------------------

# Ticket 3D1b. A small rotate mark, in the same line style as the drawing's zoom icon (protein_shape._MAGNIFIER).
_ROTATE = ('<svg class="s3d-ico" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
           'stroke-width="2" stroke-linecap="round" aria-hidden="true" focusable="false">'
           '<path d="M21 12a9 9 0 1 1-3-6.7M21 3v6h-6"/></svg>')


def block_html(acc, symbol, gold: bool = False) -> str:
    """The button, its line and an empty status line, under PV-1's drawing; or "" for no accession.
    gold (SCI1d): the button loads the gold view, for a page whose science box shows "Show on the shape"."""
    if not isinstance(acc, str) or not _ACC.fullmatch(acc):
        return ""
    esc = html.escape
    return (f'<div class="s3d" id="shape-3d" data-nosnippet>'
            f'<button type="button" class="s3d-open" id="shape-3d-open" aria-haspopup="dialog" '
            f'aria-describedby="shape-3d-note" data-model="{esc(model_base(acc))}" data-symbol="{esc(symbol)}" '
            f'data-view="{ROUTE}{VIEW_GOLD_NAME if gold else VIEW_NAME}" data-error="{esc(WORDS["error"]["text"])}" '
            f'data-loading="{esc(WORDS["loading"]["text"])}">'
            f'<span class="s3d-face"><span class="s3d-spin" aria-hidden="true"></span>{_ROTATE}'
            f'{esc(WORDS["button"]["text"])}</span></button>'
            f'<p class="s3d-note" id="shape-3d-note">{esc(WORDS["note"]["text"])}</p>'
            f'<p class="s3d-msg" role="status"></p></div>'
            f'<noscript><style>.s3d{{display:none}}</style></noscript>')


CSS = (
    "\n/* ---- Ticket 3D1: the button under the shape drawing. Only it: the view's own CSS comes with the tap. ---- */\n"
    "/* 3D1b: small outlined button. On a phone the 44px tap is padding, not border. */\n"
    ".s3d{margin:0 0 14px;max-width:420px}"
    ".s3d-open{display:inline-flex;border:0;background:transparent;padding:0;color:var(--teal-text);font-weight:400}"
    ".s3d-face{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--teal);border-radius:9px;"
    "padding:5px 12px;font-size:12px;font-weight:400;line-height:18px}"
    ".s3d-open:focus-visible{outline:3px solid var(--focus,#287D7C);outline-offset:3px}"
    ".s3d-ico{flex:none;display:block}"
    # Ticket CI2. Line-height in px, not 1.45: a unitless line-height made the note
    # 17.390625px, so the block was 53.390625px. A later layout (the drawing swapping
    # to its live canvas, or a font metric) then moved everything under it by a fraction
    # of a pixel and scored ~0.0003 extra CLS, which failed the before-the-tap equality.
    ".s3d-note{font-size:12px;line-height:18px;color:var(--muted);margin:6px 0 0}"
    ".s3d-msg{font-size:14px;line-height:20px;color:var(--navy);margin:6px 0 0}.s3d-msg:empty{display:none}"
    ".s3d-spin{display:none;width:16px;height:16px;border:2px solid var(--line);border-top-color:var(--teal-text);"
    "border-radius:50%;animation:s3d-turn .9s linear infinite}"
    ".s3d-busy .s3d-spin{display:inline-block}"
    "@keyframes s3d-turn{to{transform:rotate(360deg)}}"
    "@media (prefers-reduced-motion:reduce){.s3d-spin{animation-duration:4s}}"
    "@media(max-width:540px){.s3d-open{padding:7px 2px}}"
    # Ticket PMFIX1 (R15): 44 px of tap at every width, by the same padding as the phone rule.
    "@media(min-width:541px){.s3d-open{padding:7px 2px}}"
    "@media print{.s3d,dialog.s3d-view{display:none!important}}\n"
)

# The page's small script: on the tap (never before), load the view script once, then hand it the button.
JS = (
    '(function(){var b=document.getElementById("shape-3d-open");if(!b)return;var asked=false;'
    'b.addEventListener("click",function(){if(window.Moonlight3D)return window.Moonlight3D(b);if(asked)return;asked=true;'
    'var box=b.parentNode,msg=box.querySelector(".s3d-msg");box.classList.add("s3d-busy");msg.textContent=b.getAttribute("data-loading");'
    'var s=document.createElement("script");s.src=b.getAttribute("data-view");s.async=true;'
    's.onload=function(){box.classList.remove("s3d-busy");if(window.Moonlight3D)window.Moonlight3D(b);else s.onerror()};'
    's.onerror=function(){asked=false;s.remove();box.classList.remove("s3d-busy");msg.textContent=b.getAttribute("data-error")};'
    'document.head.appendChild(s)})})();'
)


def sizes(acc: str, symbol: str) -> dict:
    """Bytes, for the report: what the page carries before the tap, and what the tap loads from Moonlight."""
    import gzip
    page = (block_html(acc, symbol) + CSS + f"<script>{JS}</script>\n").encode("utf-8")
    lib = LIBRARY_FILE.read_bytes()
    view = VIEW_JS.encode("utf-8")
    return {"page": len(page), "page_gzip": len(gzip.compress(page, 6)),
            "view": len(view), "view_gzip": len(gzip.compress(view, 6)),
            "library": len(lib), "library_gzip": len(gzip.compress(lib, 6))}

