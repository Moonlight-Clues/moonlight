"""Ticket PV-1. The protein's shape, drawn on its page.

Nothing here is live: no page calls this yet (MAIN wires it in after the PV-1
report), everything is behind PROTEIN_PAGES_ENABLED, and the words in
protein_shape_words.json are unsigned until Kashish signs them.

Each protein's backbone comes from NB-1's compact file, shipped in the image:
<SHAPES_DIR>/<UniProt accession>.csv.gz (default moonlight/protein_shapes/), gzip CSV with the header
residue,x,y,z,plddt and one row per residue (the CA atom of AlphaFold DB's
model AF-<acc>-F1, in Å, UniProt numbering). Nothing is loaded from outside and
no library is used: the standard library on the server, plain JS on the page.
pLDDT is read but not drawn (a colour for it would carry a meaning: Kashish's
call first).

1. orient(rows): the backbone centred and turned so its widest side faces the
   reader (pure-Python principal axes; never a mirror image).
2. still_plan / still_svg: the still picture, drawn on the server, for
   scripts-off, print and Google. One line, head to tail in STEPS colour steps,
   in LAYERS depth layers drawn far to near, each layer edged in the page's
   paper colour so a near strand clearly crosses over a far one. The colours are
   the page's own CSS variables, so night view recolours it.
3. shape_html(acc, symbol): the protein page's figure. It holds the still, the
   backbone itself (data-xyz: tenths of an Å, each point as a step from the one
   before), and the large view (a <dialog>, as for molecules, no "Draw again").
   With scripts on, JS draws the same line on a <canvas> as a ribbon-like tube,
   in exactly the still's position, turns it slowly once (not with reduced
   motion), and lets the reader drag (or use the arrow keys) to turn it.
4. small_html(acc, symbol): the small still beside the protein's name on a
   medicine page. Decorative: the name next to it says which protein it is.
5. A protein with no model, or an unreadable file, gives "": no picture, no gap.
"""

import gzip
import html
import json
import math
import os
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
WORDS_FILE = HERE / "protein_shape_words.json"
SETTING = "PROTEIN_PAGES_ENABLED"
HEADER = "residue,x,y,z,plddt"
_ACC = re.compile(r"[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9](?:[A-Z][A-Z0-9]{2}[0-9]){1,2}")  # UniProt's own pattern

STEPS = 12          # colour steps from head to tail
LAYERS = 4          # depth layers in the still, far to near
PAGE_BOX = 600      # the still's drawing units (shown at most 420 px wide)
SMALL_BOX = 120
SMALL_EVERY = 3     # the small still keeps every third residue
EDGE = 0.04         # empty edge, as a part of the box
TUBE = 2.4          # the line's width, in Å, at middle depth
MAX_TUBE = 45       # a small protein's line is never wider than the box over this
NEAR_JOINTS = 6     # canvas: pieces each way coloured again over a joint
FOG = (56, 70, 85, 100)          # percent of the line's colour, far to near (the rest is paper)
WIDTH = (0.72, 0.86, 1.0, 1.14)  # line width, far to near, times TUBE


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def shapes_dir() -> pathlib.Path:
    return pathlib.Path(os.environ.get("MOONLIGHT_SHAPES_DIR") or HERE / "protein_shapes")


def _load_words() -> dict:
    data = json.loads(WORDS_FILE.read_text(encoding="utf-8"))
    return {w["key"]: w for w in data["words"]}


WORDS = _load_words()


# ---- reading NB-1's file ----------------------------------------------------------------

def load(acc):
    """[(residue, x, y, z, plddt), ...] head to tail, or None (no file, or not NB-1's format)."""
    if not isinstance(acc, str) or not _ACC.fullmatch(acc):
        return None
    path = shapes_dir() / f"{acc}.csv.gz"
    if not path.is_file():
        return None
    try:
        lines = gzip.decompress(path.read_bytes()).decode("ascii").splitlines()
        if not lines or lines[0].strip() != HEADER:
            return None
        rows = []
        for line in lines[1:]:
            if not line.strip():
                continue
            r, x, y, z, p = line.split(",")
            rows.append((int(r), float(x), float(y), float(z), float(p)))
    except (OSError, ValueError, UnicodeDecodeError, EOFError):
        return None
    if len(rows) < 2 or any(b[0] <= a[0] for a, b in zip(rows, rows[1:])):
        return None
    return rows


# ---- turning it to face the reader -------------------------------------------------------

def _eigen(m):
    """Eigenvalues and eigenvectors of a symmetric 3x3 matrix (Jacobi), largest first."""
    a = [row[:] for row in m]
    v = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    for _ in range(60):
        p, q = max(((0, 1), (0, 2), (1, 2)), key=lambda ij: abs(a[ij[0]][ij[1]]))
        if abs(a[p][q]) < 1e-12:
            break
        theta = (a[q][q] - a[p][p]) / (2 * a[p][q])
        t = (1 if theta >= 0 else -1) / (abs(theta) + math.sqrt(theta * theta + 1))
        c = 1 / math.sqrt(t * t + 1)
        s = t * c
        for k in range(3):
            akp, akq = a[k][p], a[k][q]
            a[k][p], a[k][q] = c * akp - s * akq, s * akp + c * akq
        for k in range(3):
            apk, aqk = a[p][k], a[q][k]
            a[p][k], a[q][k] = c * apk - s * aqk, s * apk + c * aqk
        for k in range(3):
            vkp, vkq = v[k][p], v[k][q]
            v[k][p], v[k][q] = c * vkp - s * vkq, s * vkp + c * vkq
    pairs = sorted(((a[i][i], [v[k][i] for k in range(3)]) for i in range(3)), key=lambda e: -e[0])
    return [e[0] for e in pairs], [e[1] for e in pairs]


def orient(rows):
    """The backbone's points [(x, y, z)], centred, widest side across (x), then up (y),
    depth toward the reader (z). A turn only, never a mirror: the protein's handedness stays."""
    pts = [(r[1], r[2], r[3]) for r in rows]
    n = len(pts)
    mean = [sum(p[k] for p in pts) / n for k in range(3)]
    c = [(p[0] - mean[0], p[1] - mean[1], p[2] - mean[2]) for p in pts]
    cov = [[sum(p[i] * p[j] for p in c) / n for j in range(3)] for i in range(3)]
    _, (ax, ay, _) = _eigen(cov)

    def dot(p, a):
        return p[0] * a[0] + p[1] * a[1] + p[2] * a[2]
    # Same way round every time: the head on the left, and above the middle.
    if dot(c[0], ax) > 0:
        ax = [-e for e in ax]
    if dot(c[0], ay) < 0:
        ay = [-e for e in ay]
    az = [ax[1] * ay[2] - ax[2] * ay[1], ax[2] * ay[0] - ax[0] * ay[2], ax[0] * ay[1] - ax[1] * ay[0]]
    return [(dot(p, ax), dot(p, ay), dot(p, az)) for p in c]


def radius(points) -> float:
    """The farthest point from the middle: the drawing fits this, so turning never clips it."""
    return max(math.sqrt(x * x + y * y + z * z) for x, y, z in points) or 1.0


# ---- the still picture -------------------------------------------------------------------

def _scale(points, box):
    return (box / 2) * (1 - 2 * EDGE) / radius(points)


def still_plan(points, box):
    """The still's pieces, far layers first. Each piece is a run of links along the chain
    with one depth layer and one colour step: {"first", "last", "layer", "step"}
    (points first..last, links first..last-1)."""
    n = len(points)
    r = radius(points)
    pieces = []
    for i in range(n - 1):
        z = (points[i][2] + points[i + 1][2]) / 2
        layer = min(LAYERS - 1, int((z + r) / (2 * r) * LAYERS))
        step = min(STEPS - 1, int(i / max(1, n - 2) * STEPS))
        last = pieces[-1] if pieces else None
        if last and last["last"] == i and last["layer"] == layer and last["step"] == step:
            last["last"] = i + 1
        else:
            pieces.append({"first": i, "last": i + 1, "layer": layer, "step": step})
    return sorted(pieces, key=lambda p: p["layer"])   # stable: chain order within a layer


def still_svg(points, box, title=None, cls="ps-still"):
    s = _scale(points, box)
    xy = [(round(box / 2 + x * s), round(box / 2 - y * s)) for x, y, _ in points]
    tube = min(TUBE * s, box / MAX_TUBE)
    plan = still_plan(points, box)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {box} {box}" class="{cls}" '
           + ('role="img"' if title else 'aria-hidden="true" focusable="false"')
           + ' fill="none" stroke="#2F7778" stroke-linecap="round" stroke-linejoin="round">']
    if title:
        out.append(f"<title>{html.escape(title, quote=False)}</title>")
    for layer in range(LAYERS):
        mine = [p for p in plan if p["layer"] == layer]
        if not mine:
            continue
        paths = [(p["step"], "M" + " ".join(f"{x} {y}" for x, y in xy[p["first"]:p["last"] + 1])) for p in mine]
        width = tube * WIDTH[layer]
        out.append(f'<g class="ps-h" stroke-width="{width + max(2.0, tube * 0.55):.1f}" stroke-linecap="butt">'
                   + "".join(f'<path d="{d}"/>' for _, d in paths) + "</g>")
        out.append(f'<g class="ps-l{layer}" stroke-width="{width:.1f}">'
                   + "".join(f'<path class="ps-c{step}" d="{d}"/>' for step, d in paths) + "</g>")
    out.append("</svg>")
    return "".join(out)


# ---- the page's figure ---------------------------------------------------------------------

def _steps_attr(points) -> str:
    """Tenths of an Å, each point as a step from the one before, rounded from the true place
    (so rounding never drifts along the chain)."""
    out, prev = [], (0, 0, 0)
    for p in points:
        q = tuple(round(v * 10) for v in p)
        out.extend(str(q[k] - prev[k]) for k in range(3))
        prev = q
    return ",".join(out)


_MAGNIFIER = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
              'stroke-linecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21M10.5 8v5M8 10.5h5"/></svg>')


def _words(key, symbol):
    return WORDS[key]["text"].format(symbol=symbol)


def shape_html(acc, symbol) -> str:
    """The protein page's shape figure, or "" (switch off, no model, unreadable file).
    The page needs CSS and JS (below) once each."""
    if not enabled():
        return ""
    rows = load(acc)
    if rows is None:
        return ""
    points = orient(rows)
    title = _words("title", symbol)
    esc = html.escape
    return (f'<figure class="ps" data-xyz="{_steps_attr(points)}" data-r="{radius(points):.2f}">'
            + '<div class="ps-pic">' + still_svg(points, PAGE_BOX, title)
            + f'<canvas class="ps-live" role="img" aria-label="{esc(title)}" tabindex="0" hidden></canvas>'
            + f'<button type="button" class="ps-open" aria-label="{esc(WORDS["open"]["text"])}" hidden>{_MAGNIFIER}</button></div>'
            + f'<figcaption><span class="ps-cap">{esc(_words("caption", symbol))}</span>'
            + f'<span class="ps-credit">{esc(WORDS["credit"]["text"])}</span></figcaption>'
            + f'<dialog class="ps-large" aria-label="{esc(title)}">'
            + f'<canvas class="ps-big" role="img" aria-label="{esc(title)}" tabindex="0"></canvas>'
            + f'<button type="button" class="ps-close">{esc(WORDS["close"]["text"])}</button></dialog></figure>')


def small_html(acc, symbol) -> str:
    """The small still beside the protein's name on a medicine page, or ""."""
    if not enabled():
        return ""
    rows = load(acc)
    if rows is None:
        return ""
    points = orient(rows)
    kept = points[::SMALL_EVERY] + ([points[-1]] if (len(points) - 1) % SMALL_EVERY else [])
    return '<span class="ps-small">' + still_svg(kept, SMALL_BOX, None, "ps-mini") + "</span>"


def sizes(acc, symbol) -> dict:
    """Bytes, for the report: NB-1's file in the image, and what one page carries."""
    rows = load(acc)
    page = shape_html(acc, symbol).encode("utf-8")
    small = small_html(acc, symbol).encode("utf-8")
    return {"residues": len(rows), "file": (shapes_dir() / f"{acc}.csv.gz").stat().st_size,
            "page": len(page), "page_gzip": len(gzip.compress(page, 6)),
            "small": len(small), "small_gzip": len(gzip.compress(small, 6))}


# ---- CSS and JS ----------------------------------------------------------------------------

def _colour_css() -> str:
    steps = "".join(f".ps-c{k}{{--c:color-mix(in srgb,var(--ps-tail) {round(100 * k / (STEPS - 1))}%,var(--ps-head))}}"
                    for k in range(STEPS))
    layers = "".join(f".ps-l{k} path{{stroke:color-mix(in srgb,var(--c) {FOG[k]}%,var(--paper))}}" for k in range(LAYERS))
    return steps + layers


CSS = (
    # Head: the page's text teal. Tail: the site's gold, deepened with navy; at night --navy is the light text
    # colour, so the same rule gives a light gold. AF1: by day the gold share is 50% (the near layers hold 3 to 1
    # on the cream); the night view sets --ps-gold-share back to the 60% it always had.
    ".ps,.ps-small{--ps-head:var(--teal-text);--ps-tail:color-mix(in srgb,var(--gold) var(--ps-gold-share,50%),var(--navy))}"
    ".ps{margin:8px 0 12px;width:100%;max-width:420px}"
    ".ps-pic{position:relative}"
    ".ps-still,.ps canvas.ps-live{display:block;width:100%;height:auto;aspect-ratio:1}"
    ".ps canvas[hidden],.ps-on .ps-still{display:none}"
    ".ps-h path{stroke:var(--paper)}"
    + _colour_css() +
    # The page's drawing lets a phone scroll up and down (a sideways drag turns it); the large view takes every direction.
    ".ps-live{touch-action:pan-y;cursor:grab;border-radius:12px}"
    ".ps-live:focus-visible,.ps-big:focus-visible,.ps-open:focus-visible,.ps-close:focus-visible{outline:3px solid var(--focus,#287D7C);outline-offset:3px}"
    ".ps-open{position:absolute;right:0;bottom:0;display:flex;align-items:center;justify-content:center;width:44px;height:44px;"
    "border:1px solid var(--line);border-radius:50%;background:var(--paper);color:var(--muted);cursor:zoom-in}"
    ".ps-open[hidden]{display:none}"
    ".ps figcaption{font-size:14px;line-height:1.45;color:var(--navy);margin-top:6px}"
    ".ps-credit{display:block;font-size:12px;color:var(--muted);margin-top:4px}"
    "dialog.ps-large{width:min(92vw,720px);max-height:92vh;padding:16px;border:1px solid var(--line);border-radius:14px;"
    "background:var(--paper);color:var(--navy)}"
    "dialog.ps-large::backdrop{background:#0D1626B3}"
    ".ps-big{display:block;width:min(100%,70vh);aspect-ratio:1;margin:0 auto 12px;touch-action:none;cursor:grab}"
    ".ps-close{min-height:44px;min-width:88px;padding:0 18px;border:1px solid var(--line);border-radius:999px;"
    "background:var(--paper);color:var(--navy);font-weight:650}"
    ".ps-small{display:inline-block;width:32px;height:32px;vertical-align:middle;margin-right:6px}"
    ".ps-small svg{display:block;width:100%;height:100%}"
    "@media print{.ps canvas,.ps-open{display:none!important}.ps .ps-still{display:block!important}}"
)

JS = (
    '(function(){var figs=document.querySelectorAll("figure.ps"),SUB=3,FOG=[' + ",".join(str(f / 100) for f in FOG) + '];'
    'function calm(){return !window.matchMedia||matchMedia("(prefers-reduced-motion: reduce)").matches}'
    # A colour from the page's own variables (color-mix included), as [r,g,b].
    'function ink(el,v){el.style.color="var("+v+")";var c=getComputedStyle(el).color,m=c.match(/-?[\\d.]+/g)||[0,0,0];'
    'return c.indexOf("color(")===0?[m[0]*255,m[1]*255,m[2]*255]:[+m[0],+m[1],+m[2]]}'
    "function mix(a,b,k){return[a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k]}"
    'function css(c){return"rgb("+(c[0]|0)+","+(c[1]|0)+","+(c[2]|0)+")"}'
    "for(var f=0;f<figs.length;f++)(function(fig){"
    'var live=fig.querySelector("canvas.ps-live"),big=fig.querySelector("canvas.ps-big"),box=fig.querySelector("dialog.ps-large"),'
    'open=fig.querySelector(".ps-open"),raw=(fig.getAttribute("data-xyz")||"").split(","),rmax=+fig.getAttribute("data-r")||1;'
    "if(!live||!live.getContext||raw.length<6)return;"
    # The points: steps of tenths of an Å, back to places.
    "var P=[],x=0,y=0,z=0;for(var i=0;i+2<raw.length;i+=3){x+=+raw[i];y+=+raw[i+1];z+=+raw[i+2];P.push([x/10,y/10,z/10])}"
    # A smooth line through them (Catmull-Rom), SUB pieces per link, each knowing how far along the chain it is.
    "var Q=[],T=[],n=P.length;for(i=0;i<n-1;i++){var a=P[i>0?i-1:0],b=P[i],c=P[i+1],d=P[i+2<n?i+2:n-1];"
    "for(var s=0;s<SUB;s++){var t=s/SUB,t2=t*t,t3=t2*t,q=[];for(var k=0;k<3;k++)q.push(.5*(2*b[k]+(c[k]-a[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t2+(3*b[k]-a[k]-3*c[k]+d[k])*t3));"
    "Q.push(q);T.push((i+t)/(n-1))}}Q.push(P[n-1]);T.push(1);"
    "var m=Q.length,R=[1,0,0,0,1,0,0,0,1],sx=new Float32Array(m),sy=new Float32Array(m),sz=new Float32Array(m),"
    "order=[],head,tail,paper,cols=[],turned=false,raf=0,stop=false,dirty=0,probe=document.createElement(\"i\");"
    'probe.style.display="none";fig.appendChild(probe);for(i=0;i<m-1;i++)order.push(i);'
    'function colours(){head=ink(probe,"--ps-head");tail=ink(probe,"--ps-tail");paper=ink(probe,"--paper");cols=[];'
    # 24 colour steps along the chain times 16 depth steps, made once per colour change.
    "for(var a=0;a<24;a++){var row=[],base=mix(head,tail,a/23);for(var b=0;b<16;b++){var k=FOG[0]+(1-FOG[0])*b/15;row.push(css(mix(paper,base,k)))}cols.push(row)}}"
    "function turn(ax,ang){var c=Math.cos(ang),s=Math.sin(ang),M=ax?[1,0,0,0,c,-s,0,s,c]:[c,0,s,0,1,0,-s,0,c],N=[];"
    "for(var r=0;r<3;r++)for(var k=0;k<3;k++)N.push(M[r*3]*R[k]+M[r*3+1]*R[3+k]+M[r*3+2]*R[6+k]);R=N}"
    "function draw(cv){var w=cv.clientWidth,h=cv.clientHeight,d=window.devicePixelRatio||1;if(!w||!h)return;"
    "if(cv.width!==Math.round(w*d)||cv.height!==Math.round(h*d)){cv.width=Math.round(w*d);cv.height=Math.round(h*d)}"
    'var g=cv.getContext("2d"),sc=Math.min(w,h)/2*' + f"{1 - 2 * EDGE}" + "/rmax,cx=w/2,cy=h/2,tube=Math.min(" + f"{TUBE}" + "*sc,Math.min(w,h)/" + f"{MAX_TUBE}" + ");"
    "g.setTransform(d,0,0,d,0,0);g.clearRect(0,0,w,h);g.lineJoin=\"round\";"
    "for(var i=0;i<m;i++){var p=Q[i];sx[i]=cx+(R[0]*p[0]+R[1]*p[1]+R[2]*p[2])*sc;sy[i]=cy-(R[3]*p[0]+R[4]*p[1]+R[5]*p[2])*sc;sz[i]=R[6]*p[0]+R[7]*p[1]+R[8]*p[2]}"
    "order.sort(function(a,b){return sz[a]+sz[a+1]-sz[b]-sz[b+1]});"
    "var edge=css(paper),grow=Math.max(2,tube*.55);"
    # Far to near: each piece edged in paper, then coloured, wider and stronger the nearer it is. A piece's
    # edge would notch the joints with its neighbours along the chain (several pieces fit inside one edge),
    # so the neighbours already drawn, NEAR_JOINTS each way, are coloured again on top (nearly the same depth).
    "var done=new Uint8Array(m),W=new Float32Array(m),C=[];"
    "for(var j=0;j<order.length;j++){var e=order[j],k=Math.max(0,Math.min(1,((sz[e]+sz[e+1])/2+rmax)/(2*rmax)));"
    "W[e]=tube*(.72+.42*k);C[e]=cols[Math.round(T[e]*23)][Math.round(k*15)];"
    'g.lineCap="butt";line(e,edge,W[e]+grow);g.lineCap="round";line(e,C[e],W[e]);done[e]=1;'
    "for(var v=1;v<=" + f"{NEAR_JOINTS}" + ";v++){if(e-v>=0&&done[e-v])line(e-v,C[e-v],W[e-v]);if(e+v<m-1&&done[e+v])line(e+v,C[e+v],W[e+v])}}"
    "function line(e,c,lw){g.beginPath();g.moveTo(sx[e],sy[e]);g.lineTo(sx[e+1],sy[e+1]);g.strokeStyle=c;g.lineWidth=lw;g.stroke()}}"
    "function all(){dirty=0;draw(live);if(box.open)draw(big)}"
    "function later(){if(!dirty)dirty=requestAnimationFrame(all)}"
    # The slow turn: once round, on open, only once, never with reduced motion. A touch stops it.
    "function spin(){if(turned||calm())return;turned=true;var t0=0,last=0;"
    "function step(ts){if(stop)return;if(!t0)t0=ts;var k=Math.min(1,(ts-t0)/9000),e=k<.5?2*k*k:1-Math.pow(2-2*k,2)/2,a=e*2*Math.PI;"
    "turn(0,a-last);last=a;all();if(k<1)raf=requestAnimationFrame(step)}raf=requestAnimationFrame(step)}"
    "function halt(){stop=true;cancelAnimationFrame(raf)}"
    # Drag to turn (sideways turns about the up-down line, up-down about the across line); arrow keys too.
    "function drag(cv){var on=false,px=0,py=0;"
    'cv.addEventListener("pointerdown",function(ev){halt();on=true;px=ev.clientX;py=ev.clientY;cv.style.cursor="grabbing";'
    "if(cv.setPointerCapture)cv.setPointerCapture(ev.pointerId)});"
    'cv.addEventListener("pointermove",function(ev){if(!on)return;var dx=ev.clientX-px,dy=ev.clientY-py;px=ev.clientX;py=ev.clientY;'
    "turn(0,dx*.012);turn(1,dy*.012);later()});"
    'function end(){on=false;cv.style.cursor=""}cv.addEventListener("pointerup",end);cv.addEventListener("pointercancel",end);'
    'cv.addEventListener("keydown",function(ev){var a={ArrowLeft:[0,-.2],ArrowRight:[0,.2],ArrowUp:[1,-.2],ArrowDown:[1,.2]}[ev.key];'
    "if(!a)return;ev.preventDefault();halt();turn(a[0],a[1]);later()})}"
    'colours();fig.classList.add("ps-on");live.hidden=false;drag(live);all();'
    # SCI3g crops the header canvas to the drawing. Watch the crop box when it is there:
    # the clipped canvas itself can sit under the old half-visible start line, and the turn never begins.
    "if(window.IntersectionObserver){var io=new IntersectionObserver(function(es){if(es[0].isIntersecting){io.disconnect();spin()}},{threshold:.5});io.observe(fig.querySelector(\".ps-crop\")||live)}else spin();"
    # Night view: web/index.html's sun/moon switch sets data-mode on <html>; the phone's own setting can change too.
    'if(window.MutationObserver)new MutationObserver(function(){colours();later()}).observe(document.documentElement,{attributes:true,attributeFilter:["data-mode"]});'
    'if(window.matchMedia){var mq=matchMedia("(prefers-color-scheme: dark)");if(mq.addEventListener)mq.addEventListener("change",function(){colours();later()})}'
    'window.addEventListener("resize",later);'
    # The large view, as for molecules: no new address, Escape or Close, at the angle the page shows.
    "if(open&&box&&big&&box.showModal){open.hidden=false;drag(big);"
    'open.addEventListener("click",function(){halt();box.showModal();draw(big)});'
    'box.querySelector(".ps-close").addEventListener("click",function(){box.close()});'
    'box.addEventListener("click",function(e){if(e.target===box)box.close()});'
    'box.addEventListener("close",function(){draw(live);open.focus()})}'
    "})(figs[f])})();"
)
