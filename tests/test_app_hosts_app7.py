"""Tickets APP7 and APP9. Every panel in two kinds of host, the frame's design, and each panel's APP9 layout.

Behaviour only, no pins:
    - the tools name each panel at a new address (ui://moonlight/app/<name>-3.html, ticket APP9) under
      ui.resourceUri and ChatGPT's "openai/outputTemplate" (APP7 A1, A2);
    - B2: every text colour of the frame's two palettes reads at 4.5:1 or more on the surfaces it may sit on, and the
      claim marks' colours at 3:1;
    - in a real browser (Playwright), each panel in two stub hosts:
        (1) an MCP Apps host: the data in the tool result's _meta, size notices over 0;
        (2) a ChatGPT-like host: no _meta in the notice (or no notice at all), window.openai with
            toolResponseMetadata (itself, or its mcp_tool_result._meta, or set late with "openai:set_globals"),
            notifyIntrinsicHeight and openExternal;
      at 320, 390 and 768 px wide, light and dark: each panel shows, its height is over 0 and never under 96, links
      open through the host, one console line, no sideways scroll, the first view at most frame.FIRST_VIEW at 390,
      every link and button a 44px tap and no tap box crossing another, in the first view and opened;
    - ticket APP9: the removed parts are absent (no band, wordmark, Full page, safety line, footer Sources or follow-up),
      the footer is one line, and each panel is laid out as app9-mock.html: the disease tabs never cut at 320, five
      rows then Show all then the cut line; the medicine's heading and three names; the trials' three trials, Show
      all, Show fewer and the cut line; the protein's three states; every claim standing's mark and headline.

The panel data here is each panel's own data shape (the claim panel's made by its own data() from claim answers), so
the frame and the panels' scripts are tested on their own; each panel's own file tests it on real answers. No
network: the browser answers every request itself.
"""

import json
import os
import pathlib
import subprocess

import pytest

from moonlight import data_json, disease_page, mcp_shape_view, medicine_page, shape3d
from test_app_frame_app1 import _node

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
SITE = data_json.SITE
KEY = "moonlight/app"
WIDTHS = (320, 390, 768)


def modules():
    from moonlight.app import frame, hook, panels
    return frame, hook, panels


# ---------------------------------------------------------------- addresses (A1, A2, APP9)
def test_every_panel_has_a_new_address():
    _frame, _hook, panels = modules()
    found = {p.name: p.uri for p in panels.all_panels()}
    number = {"claim": 4, "disease": 5}  # ticket SAFE8: one more box, so a new address
    for name in ("claim", "disease", "medicine", "protein", "trials"):
        assert found["moonlight_app_" + name] == f"ui://moonlight/app/{name}-{number.get(name, 3)}.html"


def test_attach_names_the_panel_for_chatgpt_too(monkeypatch):
    frame, hook, panels = modules()

    class Tool:
        def __init__(self, name):
            self.name, self.meta, self.is_async, self.fn = name, None, False, (lambda **k: {})

    class Manager:
        def __init__(self):
            self.tools = {p.tool: Tool(p.tool) for p in panels.all_panels()}

        def get_tool(self, name):
            return self.tools.get(name)

    class Made:
        def __init__(self):
            self._tool_manager = Manager()
            self.served = {}

        def resource(self, uri, **kwargs):
            return lambda fn: self.served.setdefault(uri, kwargs)

    monkeypatch.setenv("MCP_APP_ENABLED", "1")
    monkeypatch.setenv("SCIENTIST_VIEW_ENABLED", "1")  # ticket SCI1g: the science panel needs this switch too
    monkeypatch.setattr(hook, "_keep_resources", lambda made: None)
    monkeypatch.setattr(frame, "html_text", lambda panel: "<!DOCTYPE html>")
    made = Made()
    hook.attach(made)
    for panel in panels.all_panels():
        meta = made._tool_manager.tools[panel.tool].meta
        assert meta["ui"]["resourceUri"] == meta["ui/resourceUri"] == meta["openai/outputTemplate"] == panel.uri
        assert panel.uri in made.served


def test_the_science_panel_is_not_attached_while_scientist_view_is_off(monkeypatch):
    """Ticket SCI1g: with SCIENTIST_VIEW_ENABLED off, every other panel attaches but the science panel does not, and
    moonlight_get_protein has no _meta.ui."""
    frame, hook, panels = modules()

    class Tool:
        def __init__(self, name):
            self.name, self.meta, self.is_async, self.fn = name, None, False, (lambda **k: {})

    class Made:
        def __init__(self):
            tools = {p.tool: Tool(p.tool) for p in panels.all_panels()}
            self._tool_manager = type("M", (), {"get_tool": staticmethod(tools.get), "tools": tools})()
            self.served = {}

        def resource(self, uri, **kwargs):
            return lambda fn: self.served.setdefault(uri, kwargs)

    monkeypatch.setenv("MCP_APP_ENABLED", "1")
    monkeypatch.delenv("SCIENTIST_VIEW_ENABLED", raising=False)
    monkeypatch.setattr(hook, "_keep_resources", lambda made: None)
    monkeypatch.setattr(frame, "html_text", lambda panel: "<!DOCTYPE html>")
    made = Made()
    hook.attach(made)
    science = next(p for p in panels.all_panels() if p.name == "moonlight_app_science")
    assert science.uri not in made.served
    assert made._tool_manager.tools["moonlight_get_protein"].meta is None
    for panel in panels.all_panels():
        if panel is not science:
            assert panel.uri in made.served and made._tool_manager.tools[panel.tool].meta["ui"]["resourceUri"] == panel.uri


# ---------------------------------------------------------------- contrast (B2)
def _rgb(colour):
    colour = colour.strip()
    if colour.startswith("#"):
        return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5)), 1.0
    parts = colour[colour.index("(") + 1:colour.index(")")].split(",")
    return tuple(int(p) for p in parts[:3]), float(parts[3]) if len(parts) > 3 else 1.0


def _luminance(rgb):
    def one(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (one(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(text, ground):
    a, b = _luminance(_rgb(text)[0]), _luminance(_rgb(ground)[0])
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def test_every_text_colour_reads_at_4_5_to_1_on_every_surface():
    frame, _hook, _panels = modules()
    assert frame.SURFACES == {"light": ("#FFFFFF",), "dark": ("#1F1F1E", "#262624", "#212121")}
    assert frame.LIGHT["paper"] == "#FFFFFF" and frame.DARK["paper"] == "#1F1F1E"
    for theme, palette in (("light", frame.LIGHT), ("dark", frame.DARK)):
        for key in ("navy", "muted", "teal-text", "red"):  # text, muted, link, red
            for ground in frame.SURFACES[theme]:
                assert contrast(palette[key], ground) >= 4.5, (theme, key, ground, contrast(palette[key], ground))
        for key in ("mark-gold",):  # a claim mark: a graphic, 3:1 (WCAG 1.4.11)
            for ground in frame.SURFACES[theme]:
                assert contrast(palette[key], ground) >= 3, (theme, key, ground)
        assert contrast(palette["tick"], palette["teal-text"]) >= 3  # the solid mark's tick on its teal disc
    # the colours the ticket names (app9-mock.html)
    assert (frame.LIGHT["navy"], frame.DARK["navy"]) == ("#101F31", "#ECE7DD")
    assert (frame.LIGHT["muted"], frame.DARK["muted"]) == ("#566877", "#A7B3C1")
    assert (frame.LIGHT["teal-text"], frame.DARK["teal-text"]) == ("#2F7778", "#79C7C2")
    assert (frame.LIGHT["line"], frame.DARK["line"]) == ("#D5E0E2", "rgba(255,255,255,.14)")
    assert (frame.LIGHT["red"], frame.DARK["red"]) == ("#B3261E", "#FF8A80")
    assert (frame.LIGHT["mark-gold"], frame.DARK["mark-gold"]) == ("#B07A14", "#E9B45B")
    assert (frame.LIGHT["tick"], frame.DARK["tick"]) == ("#FFFFFF", "#10201F")
    assert "band" not in frame.LIGHT and "band-text" not in frame.DARK  # APP9: no band


def test_the_release_line_is_gone_from_every_panel():
    frame, _hook, panels = modules()
    for panel in panels.all_panels():
        text = frame.html_text(panel)
        assert "mf-rel" not in text and "release" not in frame.result_data(
            {"url": SITE + "/x", "release": "Open Targets 26.12"}, {"open_page": SITE + "/x"})


# ---------------------------------------------------------------- the panels' data (each panel's own shape)
PAH = SITE + "/disease/pulmonary-arterial-hypertension"
APPROVED = ["Sotatercept", "Selexipag", "Macitentan", "Riociguat", "Ambrisentan", "Iloprost", "Tadalafil",
            "Treprostinil", "Bosentan", "Sildenafil"]
MISTAKE_LINE = "This looks like a mistake in the database. The official label is for a different disease."


def _trial(i):
    return {"nct_id": f"NCT{i:08d}", "title": f"A study of medicine {i} in adults with a long disease name that "
            "takes more than one line on a phone", "meta": "Phase 2 · Started 2021",
            "url": f"https://clinicaltrials.gov/study/NCT{i:08d}", "moonlight_url": SITE + "/trials/x",
            "countries": ["France"] if i % 3 == 0 else ["United States"]}


def _rows(names, box="main", **extra):
    return [{"name": n, "url": SITE + "/medicine/" + n.lower().replace(" ", "-"), "box": box,
             "sources": ["https://www.accessdata.fda.gov/x"], **extra} for n in names]


def claim_answer(standing):
    """A claim answer of each standing, as claim_check.answer() shapes it (no_match: its error)."""
    if standing == "no_match":
        return {"error": "no_match", "message": "No match.", "how_to_fix": "Try moonlight_search."}
    links = {"approved": ["https://www.accessdata.fda.gov/x", "https://dailymed.nlm.nih.gov/y"],
             "looks_like_a_mistake": ["https://dailymed.nlm.nih.gov/z"]}.get(standing, [])
    trials = ([{"nct_id": n, "url": "https://clinicaltrials.gov/study/" + n} for n in ("NCT06992440", "NCT06554301")]
              if standing == "in_trials" else [])
    return {"kind": "claim_check",
            "medicine": {"id": "CHEMBL192", "name": "Sildenafil", "url": SITE + "/medicine/sildenafil"},
            "disease": {"id": "MONDO_0015924", "name": "Pulmonary arterial hypertension", "url": PAH},
            "standing": {"value": standing, "means": "x"},
            "evidence": {"page": PAH, "box": None, "links": links, "phase": "Phase 2" if trials else None,
                         "trials": trials} if trials else {"page": PAH, "box": None, "links": links},
            "hand_checks": [], "hand_checks_note": "No hand check on record for this pair."}


STANDINGS = ("approved", "approved_narrower", "approved_wider_group", "no_regulator_record", "looks_like_a_mistake",
             "in_trials", "new_clue", "left_out", "not_on_page", "no_match", "supports_the_treatment")  # SAFE8: the last
# Each standing's headline and small line (APP9), and its sources' names
EXPECT = {
    "approved": ("Approved", "in at least one country", ["FDA", "DailyMed"]),
    "approved_narrower": (disease_page.NARROWER_TITLE, "", []),
    "approved_wider_group": (disease_page.WIDER_TITLE, "", []),
    "in_trials": ("In trials", "Phase 2", ["NCT06992440", "NCT06554301"]),
    "new_clue": ("New clue", "approved for another disease, no recorded link to this one", []),
    "looks_like_a_mistake": ("Looks like a mistake", "in the database; the official label is for a different disease",
                             ["DailyMed"]),
    "no_regulator_record": ("No regulator record", "the database lists it as approved", []),
    "left_out": ("Left out of this page", "", []),
    "not_on_page": ("Not on this page", "no tab or box lists this medicine", []),
    "no_match": ("No match", "Moonlight could not find that medicine or disease", []),
    "supports_the_treatment": (disease_page.SUPPORTING_TITLE, "Supports the treatment. It is not the treatment.", []),
}


def cases():
    from moonlight.app import frame
    from moonlight.app.panels import claim
    still = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><path d="M1 1L9 9"/></svg>'
    model = shape3d.model_base("").split("AF-")[0]
    barth = SITE + "/disease/barth-syndrome"
    trials_main = _rows(["Vardenafil", "Udenafil", "Empagliflozin", "Imatinib", "Seralutinib", "Ralinepag",
                         "Mosliciguat", "Bardoxolone"], phase="Phase 3")
    out = {
        "protein": {"page": SITE + "/protein/tp53", "panel": {
            "symbol": "TP53", "name": "Cellular tumor antigen p53", "uniprot": "P04637", "still_svg": still,
            "page": SITE + "/protein/tp53", "model": model + "AF-P04637-F1-model_v4.cif",
            "entry": mcp_shape_view.ENTRY.format(acc="P04637")}},
        "no_shape": {"page": SITE + "/protein/dmd", "panel": {
            "mode": "no_shape", "symbol": "DMD", "message": "Moonlight has no 3D shape pinned for DMD."}},
        "disease": {"page": PAH, "panel": {
            "open": "approved",
            "approved": {"main": 11, "counted": ["main"], "empty": False, "total": 12,
                         "rows": _rows(APPROVED[:9]) + _rows(["Nitric oxide"], box="looks_like_a_mistake",
                                                             red=MISTAKE_LINE),
                         "page": PAH},
            "in_trials": {"count": 26, "counted": ["main", "more_in_trials", "new_in_trials", "ctgov_only"],
                          "total": 26, "rows": trials_main + _rows(["Bosentan", "Sildenafil"], box="more_in_trials"),
                          "page": PAH + "?tab=trials"},
            "new_clues": {"count": 36, "page": PAH + "?tab=clues"}}},
        "disease_empty": {"page": barth, "panel": {
            "open": "approved",
            "approved": {"main": 0, "counted": ["main"], "empty": True, "total": 1,
                         "rows": _rows(["Elamipretide"], box="wider_group"), "page": barth},
            "in_trials": {"count": 1, "counted": ["main"], "total": 1, "rows": _rows(["Bezafibrate"], phase="Phase 2"),
                          "page": barth + "?tab=trials"},
            "new_clues": {"count": 1, "page": barth + "?tab=clues"}}},
        "medicine": {"page": SITE + "/medicine/metformin", "panel": {
            "name": "Metformin", "type": "Small molecule", "drawing": None,
            "tiles": [{"n": 12, "label": medicine_page.W52}, {"n": 40, "label": medicine_page.W53},
                      {"n": 3, "label": medicine_page.W54}],
            "warning": {"line": medicine_page.BOXED_WARNING_LINE, "url": "https://dailymed.nlm.nih.gov/x",
                        "link": "DailyMed"},
            "withdrawal": None,
            "approved": [{"name": f"Disease {i}", "url": SITE + f"/disease/d-{i}"} for i in range(1, 11)],
            "more": {"n": 12}}},
        "trials": {"page": SITE + "/trials/barth-syndrome", "panel": {
            "count_line": "26 trials are recruiting. Checked on 30 November 2026.",
            "trials": [_trial(i) for i in range(1, 27)], "note": "", "country": "",
            "scopes": [{"name": "", "n": 26, "line": "26 trials are recruiting. Checked on 30 November 2026.",
                        "page": SITE + "/trials/barth-syndrome"},
                       {"name": "United States", "n": 17, "line": "17 trials are recruiting.",
                        "page": SITE + "/trials/barth-syndrome?country=United+States"},
                       {"name": "France", "n": 9, "line": "9 trials are recruiting.",
                        "page": SITE + "/trials/barth-syndrome?country=France"}]}},
        "trials_none": {"page": SITE + "/trials/pah?country=Iceland", "panel": {
            "count_line": "Checked on 7 December 2026.", "trials": [], "country": "Iceland", "scopes": [],
            "note": "No trials are recruiting for pulmonary arterial hypertension in Iceland."}},
    }
    for standing in STANDINGS:
        out["claim_" + standing] = frame.result_data({}, claim.data(claim_answer(standing)))
    return out


def panel_of(case):
    return "claim" if case.startswith("claim") else {"no_shape": "protein"}.get(case, case.split("_")[0])


FULL = ("protein", "no_shape", "disease", "disease_empty", "medicine", "trials", "trials_none", "claim_in_trials")


# ---------------------------------------------------------------- in a real browser
PROBE = r"""
const {chromium}=require("playwright");
const fs=require("fs");
const plan=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const panels={};for(const [k,v] of Object.entries(plan.panels))panels[k]=fs.readFileSync(v,"utf8");
// The MCP Apps host answers ui/initialize, sends the tool result, and keeps what the panel asks. The ChatGPT-like
// host may answer (bridge) or stay silent; its data is only in window.openai, set by the init script below.
const HOST=`<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0}
iframe{display:block;border:0;width:100vw;height:2000px}</style></head><body><iframe id="f" src="/panel.html"></iframe>
<script>
const run=JSON.parse(decodeURIComponent(location.hash.slice(1)));
const f=document.getElementById("f");window.__opened=[];window.__messages=[];window.__sizes=[];
const send=(m)=>f.contentWindow.postMessage(Object.assign({jsonrpc:"2.0"},m),"*");
addEventListener("message",(e)=>{const m=e.data;if(!m||m.jsonrpc!=="2.0"||e.source!==f.contentWindow)return;
  if(run.host==="silent")return;
  if(m.method==="ui/initialize")send({id:m.id,result:{protocolVersion:"2026-01-26",hostInfo:{name:"probe",version:"1"},
    hostCapabilities:run.caps,hostContext:run.ctx}});
  else if(m.method==="ui/notifications/initialized")send({method:"ui/notifications/tool-result",params:run.result});
  else if(m.method==="ui/open-link"){window.__opened.push(m.params.url);send({id:m.id,result:{}})}
  else if(m.method==="ui/message"){window.__messages.push(m.params);send({id:m.id,result:{}})}
  else if(m.method==="ui/notifications/size-changed")window.__sizes.push(m.params);
  else if(m.id!==undefined)send({id:m.id,result:{}})});
</script></body></html>`;
// window.openai in the panel's frame, as ChatGPT sets it: before the panel's own script runs.
const OPENAI=(run)=>`(()=>{if(!location.pathname.endsWith("/panel.html"))return;
  const run=${JSON.stringify({openai:run.openai||null,late:run.late||null})};if(!run.openai)return;
  window.__heights=[];window.__followups=[];window.__external=[];
  window.openai=Object.assign({},run.openai,{
    notifyIntrinsicHeight(h){window.__heights.push(h)},
    sendFollowUpMessage(a){window.__followups.push(a);return Promise.resolve()},
    openExternal(a){window.__external.push(a.href)}});
  if(run.late)setTimeout(()=>{window.openai.toolResponseMetadata=run.late;
    window.dispatchEvent(new CustomEvent("openai:set_globals",{detail:{globals:{toolResponseMetadata:run.late}}}))},400);
})();`;
const LOOK=()=>{
  const q=(s)=>document.querySelector(s),all=(s)=>[...document.querySelectorAll(s)];
  const box=(el)=>{if(!el)return null;const r=el.getBoundingClientRect();return {t:r.top,b:r.bottom,h:r.height,w:r.width,l:r.left,r:r.right}};
  const vis=(el)=>{const r=el.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(el).visibility!=="hidden"};
  const st=(el,...k)=>{if(!el)return null;const c=getComputedStyle(el),o={};for(const x of k)o[x]=c[x];return o};
  const d=document.documentElement,shown=!q("#mf-body").hidden;
  const text=(el)=>el&&vis(el)?el.textContent:null;
  return {theme:d.dataset.theme,bg:getComputedStyle(document.body).backgroundColor,shown:shown,
    scrollW:d.scrollWidth,clientW:d.clientWidth,height:Math.ceil(q("#mf").getBoundingClientRect().height),
    mf:box(q("#mf")),text:document.body.innerText,
    gone:["mf-band","mf-head","mf-safety","mf-full","mf-src","mf-ask","mf-rel"].filter((id)=>q("#"+id)),
    body:st(q("#mf-body"),"paddingTop","paddingLeft","paddingRight"),
    foot:q("#mf-foot").hidden?null:box(q("#mf-foot")),footSt:st(q("#mf-foot"),"borderTopWidth","borderTopStyle","paddingBottom"),
    page:q("#mf-page").hidden?null:{text:q("#mf-page").textContent,...box(q("#mf-page")),...st(q("#mf-page"),"fontSize","color")},
    nma:{text:q(".mf-nma").textContent,...box(q(".mf-nma")),...st(q(".mf-nma"),"fontSize","color")},
    links:all("a").filter(vis).map((a)=>({id:a.id,cls:a.className,text:a.textContent,deco:getComputedStyle(a).textDecorationLine,...box(a)})),
    buttons:all("#mf button, #mf select").filter(vis).map((b)=>({text:b.textContent.trim(),...box(b)})),
    textButtons:all("#mf-body .mf-tb").filter(vis).map((b)=>({text:b.textContent,border:getComputedStyle(b).borderTopWidth,weight:getComputedStyle(b).fontWeight,...box(b)})),
    cut:all("#mf-body .mf-cut").filter(vis).map((p)=>p.textContent),
    h1:all("#mf-body h1").filter(vis).map((h)=>({text:h.textContent,...box(h)})),
    // the disease panel
    tabs:all(".dp-tab").map((t)=>({text:t.textContent,on:t.getAttribute("aria-selected"),sw:t.scrollWidth,cw:t.clientWidth,
      ...box(t),...st(t,"fontSize","fontWeight","borderBottomWidth","borderBottomColor")})),
    tabBar:q("#dp-tabs")?{sw:q("#dp-tabs").scrollWidth,cw:q("#dp-tabs").clientWidth,...box(q("#dp-tabs")),
      // each tab brought fully into the bar by scrolling the bar alone (then the bar goes back)
      reach:all(".dp-tab").map((t)=>{const bar=q("#dp-tabs"),was=bar.scrollLeft;
        bar.scrollLeft=t.offsetLeft-bar.firstElementChild.offsetLeft;
        const b=bar.getBoundingClientRect(),r=t.getBoundingClientRect(),ok=r.left>=b.left-0.5&&r.right<=b.right+0.5;
        bar.scrollLeft=was;return ok})}:null,
    dpRows:all(".dp-panel:not([hidden]) .dp-row").map((r)=>r.querySelector(".dp-name").textContent),
    dpOrder:all(".dp-panel:not([hidden]) .dp-row .dp-name, .dp-panel:not([hidden]) .dp-box, .dp-panel:not([hidden]) .mf-cut").map((e)=>e.textContent),
    dpRed:all(".dp-panel:not([hidden]) .dp-red").map((e)=>({text:e.textContent,...st(e,"color")})),
    dpEmpty:text(q(".dp-panel:not([hidden]) .dp-empty")),
    dpCount:text(q(".dp-panel:not([hidden]) .dp-count")),dpWords:text(q(".dp-panel:not([hidden]) .dp-words")),
    dpToggles:all(".dp-panel:not([hidden]) .dp-more").map((b)=>b.textContent),
    // the medicine panel
    tiles:all(".md-tile").map((t)=>({...box(t),...st(t,"borderTopWidth","borderTopLeftRadius"),n:st(t.querySelector(".md-n"),"fontSize","fontWeight"),lab:st(t.querySelector(".md-lab"),"fontSize","color")})),
    warn:q("#md-warn")&&!q("#md-warn").hidden?{...st(q("#md-warn"),"borderLeftWidth","borderLeftColor","color","fontSize","fontWeight"),link:box(q("#md-warn-link"))}:null,
    mdHead:q("#md-h")&&vis(q("#md-h"))?{text:q("#md-h").textContent,...box(q("#md-h")),...st(q("#md-h"),"fontSize","fontWeight","color"),rule:getComputedStyle(q("#md-h").parentElement).borderTopWidth}:null,
    mdRows:all("#md-rows li").map((li)=>({text:li.textContent,l:li.firstElementChild.getBoundingClientRect().left})),
    // the trials panel
    tpCount:text(q("#tp-count")),tpSelect:q("#tp-country")&&vis(q("#tp-country"))?{text:q("#tp-country").selectedOptions[0].textContent,...box(q("#tp-country")),
      // the box's own width for its label, unsqueezed: a box narrower than that cuts its label
      need:(()=>{const c=q("#tp-country").cloneNode(true);c.value=q("#tp-country").value;c.removeAttribute("id");
        Object.assign(c.style,{position:"absolute",visibility:"hidden",flex:"none",width:"auto",maxWidth:"none"});
        q("#tp-pick").appendChild(c);const w=c.getBoundingClientRect().width;c.remove();return w})()}:null,
    tpMore:q("#tp-more")&&vis(q("#tp-more"))?box(q("#tp-more")):null,
    tpNote:text(q("#tp-note")),
    trials:all("#tp-list li").map((li)=>({first:li.firstElementChild.className,title:st(li.querySelector(".tp-title"),"fontSize","fontWeight"),
      titleBox:box(li.querySelector(".tp-title span")),meta:li.querySelector(".tp-meta").textContent,metaSt:st(li.querySelector(".tp-meta"),"fontSize"),
      metaBox:box(li.querySelector(".tp-meta"))})),
    // the protein panel
    pp:{none:text(q("#pp-none")),symbol:text(q("#pp-symbol"))||text(q("#pp-none-symbol")),full:text(q("#pp-full")),
      still:!!q("#pp-still svg")&&vis(q("#pp-still")),note:text(q("#shape-3d-note")),credit:text(q("#pp-entry")),
      button:q("#shape-3d-open")&&vis(q("#shape-3d-open"))?{text:q("#shape-3d-open").textContent,...box(q("#shape-3d-open")),
        face:st(q(".s3d-face"),"borderTopWidth","borderTopColor","fontSize")}:null},
    // the claim panel
    cl:q("#cl-head")?{head:q("#cl-head").textContent,headSt:st(q("#cl-head"),"fontSize","fontWeight","color"),
      small:q("#cl-small").textContent,mark:q(".cl-mark")?{label:q(".cl-mark").getAttribute("aria-label"),role:q(".cl-mark").getAttribute("role"),
        ...box(q(".cl-mark")),shapes:q(".cl-mark").children.length}:null,
      rows:all(".cl-kv").filter(vis).map((r)=>({lab:r.querySelector(".lab").textContent,vals:[...r.querySelectorAll(".cl-a")].map((a)=>a.textContent),
        tag:r.querySelector(".cl-a")?r.querySelector(".cl-a").tagName:null,...box(r)}))}:null,
    parts:["mf-foot",...all("#mf-body [id]").filter(vis).map((e)=>e.id)].map((id)=>id+":"+Math.round(q("#"+id).getBoundingClientRect().height)).join(" "),
    // MAIN 14 on PR 519: a tap at the centre of each link opens that link, and no tap box crosses into another's
    taps:(()=>{const els=all("#mf a, #mf button, #mf summary, #mf select").filter(vis),r=els.map((e)=>e.getBoundingClientRect());
      const name=(e)=>e.tagName.toLowerCase()+(e.id?"#"+e.id:"")+" "+e.textContent.trim().slice(0,30);
      const miss=[],cross=[];
      els.forEach((e,i)=>{if(e.tagName!=="A")return;const b=r[i],hit=document.elementFromPoint(b.left+b.width/2,b.top+b.height/2);
        if(!(hit&&e.contains(hit)))miss.push(name(e)+" -> "+(hit?name(hit):"nothing"))});
      for(let i=0;i<els.length;i++)for(let j=i+1;j<els.length;j++){
        if(els[i].contains(els[j])||els[j].contains(els[i]))continue;const a=r[i],b=r[j];
        const x=Math.min(a.right,b.right)-Math.max(a.left,b.left),y=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);
        if(x>0.5&&y>0.5)cross.push(name(els[i])+" x "+name(els[j]))}
      return {miss:miss,cross:cross}})()}};
(async()=>{
  const browser=await chromium.launch();const out=[];
  for(const run of plan.runs){
    const ctx=await browser.newContext({viewport:{width:run.width,height:900},colorScheme:run.scheme||"light"});
    await ctx.addInitScript(OPENAI(run));
    const page=await ctx.newPage();const outside=[],logs=[];
    page.on("console",(m)=>{if(m.text().startsWith("moonlight-app"))logs.push(m.text())});
    await page.route("**/*",(r)=>{const u=r.request().url();
      if(u.startsWith("http://app.test/panel.html"))return r.fulfill({contentType:"text/html",body:panels[run.panel]});
      if(u.startsWith("http://app.test/"))return r.fulfill({contentType:"text/html",body:HOST});
      outside.push(u);return r.abort()});
    await page.goto("http://app.test/host.html#"+encodeURIComponent(JSON.stringify(run)));
    const frame=page.frames().find((fr)=>fr.url().endsWith("/panel.html"));
    let m;
    try{await frame.waitForSelector("#mf-body:not([hidden])",{timeout:8000});await page.waitForTimeout(250);m=await frame.evaluate(LOOK)}
    catch(e){m=await frame.evaluate(LOOK);m.timedOut=true}
    if(m.shown&&run.panel==="disease"){
      if(await frame.$(".dp-panel:not([hidden]) .dp-more")){await frame.click(".dp-panel:not([hidden]) .dp-more");
        await page.waitForTimeout(80);m.toggled=await frame.evaluate(LOOK);await frame.click(".dp-panel:not([hidden]) .dp-more")}}
    // Show all, where the panel has one: then the rows and the cut line (and, for trials, Show fewer)
    const more={disease:".dp-panel:not([hidden]) .dp-all",medicine:"#md-all",trials:"#tp-more"}[run.panel];
    if(m.shown&&more&&await frame.$(more+":not([hidden])")){await frame.click(more);await page.waitForTimeout(120);
      m.opened=await frame.evaluate(LOOK)}
    if(m.shown&&run.panel==="disease"){await frame.click("#dp-tab-new_clues");await page.waitForTimeout(80);
      m.cluesTab=await frame.evaluate(LOOK);
      await frame.click("#dp-tab-in_trials");await page.waitForTimeout(80);m.trialsTab=await frame.evaluate(LOOK);
      if(await frame.$(".dp-panel:not([hidden]) .dp-all")){await frame.click(".dp-panel:not([hidden]) .dp-all");
        await page.waitForTimeout(80);m.trialsOpened=await frame.evaluate(LOOK)}}
    if(m.shown){await frame.click("#mf-page");await page.waitForTimeout(80)}
    m.hostOpened=await page.evaluate(()=>window.__opened);m.messages=await page.evaluate(()=>window.__messages);
    m.sizes=await page.evaluate(()=>window.__sizes);
    m.heights=await frame.evaluate(()=>window.__heights||null);m.followups=await frame.evaluate(()=>window.__followups||null);
    m.external=await frame.evaluate(()=>window.__external||null);
    await page.waitForTimeout(run.host==="silent"?50:10);
    m.logs=logs;m.outside=outside;m.frameUrl=frame.url();
    if(plan.shots&&run.host==="mcp"&&run.width===390){
      await page.setViewportSize({width:390,height:Math.max(200,m.height+2)});
      await page.screenshot({path:plan.shots+"/"+run.case+"-"+run.mode+".png",clip:{x:0,y:0,width:390,height:m.height}})}
    out.push(Object.assign({case:run.case,panel:run.panel,host:run.host,variant:run.variant,width:run.width,mode:run.mode},m));
    await ctx.close()}
  await browser.close();process.stdout.write(JSON.stringify(out));
})().catch((e)=>{console.error(e&&e.stack||e);process.exit(1)});
"""


def _runs_for(case, data):
    panel = panel_of(case)
    meta = {KEY: data}
    with_meta = {"content": [{"type": "text", "text": "{}"}], "structuredContent": {}, "_meta": meta}
    without = {"content": [{"type": "text", "text": "{}"}], "structuredContent": {}}
    runs = []
    if case not in FULL:  # every other claim standing: the MCP Apps host at 320 and 390, light and dark
        return [{"case": case, "panel": panel, "host": "mcp", "variant": "meta", "width": width, "mode": mode,
                 "caps": {"openLinks": {}, "message": {}}, "ctx": {"theme": mode}, "result": with_meta}
                for width in (320, 390) for mode in ("light", "dark")]
    for width in WIDTHS:  # (1) the MCP Apps host
        for mode in ("light", "dark"):
            runs.append({"case": case, "panel": panel, "host": "mcp", "variant": "meta", "width": width,
                         "mode": mode, "caps": {"openLinks": {}, "message": {}},
                         "ctx": {"theme": mode, "safeAreaInsets": {"top": 0, "right": 0, "bottom": 24, "left": 0}},
                         "result": with_meta})
    for mode in ("light", "dark"):  # (2) ChatGPT-like: the bridge answers, the notice has no _meta
        runs.append({"case": case, "panel": panel, "host": "bridge", "variant": "direct", "width": 390,
                     "mode": mode, "caps": {}, "ctx": {}, "result": without,
                     "openai": {"theme": mode, "toolResponseMetadata": meta}})
    runs.append({"case": case, "panel": panel, "host": "silent", "variant": "mcp_tool_result", "width": 390,
                 "mode": "light", "openai": {"theme": "light", "toolResponseMetadata": {"mcp_tool_result": {
                     "_meta": meta}}}})
    runs.append({"case": case, "panel": panel, "host": "silent", "variant": "late", "width": 390, "mode": "dark",
                 "openai": {"theme": "dark", "toolResponseMetadata": None}, "late": {"call_tool_result": {
                     "_meta": meta}}})
    return runs


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    node = _node()
    frame, _hook, panels = modules()
    folder = tmp_path_factory.mktemp("app9")
    files = {}
    for panel in panels.all_panels():
        name = panel.name.replace("moonlight_app_", "")
        path = folder / f"{name}.html"
        path.write_text(frame.html_text(panel), encoding="utf-8")
        files[name] = str(path)
    data = cases()
    runs = [run for case, one in data.items() for run in _runs_for(case, one)]
    meta = {"content": [], "_meta": {KEY: data["claim_in_trials"]}}
    for name, mode, surface in (("fits-dark", "dark", "#262624"), ("fits-light", "light", "#FAF9F5"),
                                ("too-light", "dark", "#FFFFFF"), ("too-dark", "light", "#303030")):
        runs.append({"case": "claim_in_trials", "panel": "claim", "host": "mcp", "variant": name, "width": 390,
                     "mode": mode, "caps": {"openLinks": {}}, "result": meta,
                     "ctx": {"theme": mode, "styles": {"variables": {"--color-background-primary": surface}}}})
    plan = folder / "plan.json"
    shots = os.environ.get("APP9_SHOTS")  # a folder: a screenshot of each panel at 390 (the MCP Apps host)
    plan.write_text(json.dumps({"panels": files, "runs": runs, "shots": shots}), encoding="utf-8")
    script = folder / "probe.js"
    script.write_text(PROBE, encoding="utf-8")
    done = subprocess.run([node, str(script), str(plan)], capture_output=True, text=True, cwd=str(ROOT),
                          timeout=600, env=dict(os.environ))
    assert done.returncode == 0, done.stderr
    return {"runs": json.loads(done.stdout), "data": data}


def _runs(probe, case=None, host=None, variant=None):
    return [r for r in probe["runs"] if (case is None or r["case"] == case) and (host is None or r["host"] == host)
            and (variant is None or r["variant"] == variant)]


def _where(run):
    return (run["case"], run["host"], run["variant"], run["width"], run["mode"])


def _looks(run):
    """The first view and every opened state of a run."""
    return [look for look in (run, run.get("toggled"), run.get("opened"), run.get("cluesTab"), run.get("trialsTab"),
                              run.get("trialsOpened")) if look]


# The page "See the full page" opens: the panel's own page; on the disease panel, the open tab's (the In trials tab
# is open when the probe taps it)
def _page(probe, run):
    page = probe["data"][run["case"]]["page"]
    return page + "?tab=trials" if run["panel"] == "disease" else page


# --- the two hosts (A3 to A6)
def test_browser_every_panel_shows_in_the_mcp_apps_host_with_size_notices(probe):
    for run in _runs(probe, host="mcp", variant="meta"):
        assert run["shown"] and not run.get("timedOut"), _where(run)
        assert run["sizes"] and all(s["height"] > 0 for s in run["sizes"]), _where(run)
        assert run["messages"] == [], _where(run)  # APP9: no follow-up, though this host takes messages
        assert run["hostOpened"] == [_page(probe, run)], _where(run)
        assert run["frameUrl"].endswith("/panel.html") and run["outside"] == []


def test_browser_every_panel_shows_in_a_chatgpt_like_host(probe):
    for run in _runs(probe, host="bridge") + _runs(probe, host="silent"):
        assert run["shown"] and not run.get("timedOut"), _where(run)
        assert run["theme"] == run["mode"], _where(run)
        assert run["heights"] and min(run["heights"]) >= 96, (_where(run), run["heights"])
        assert any(abs(h - max(96, run["mf"]["h"])) <= 2 for h in run["heights"]), (_where(run), run["heights"])
        assert run["followups"] == [] and run["messages"] == []  # APP9: no follow-up
        assert run["external"] == [_page(probe, run)], _where(run)  # See the full page, via openExternal
        assert run["hostOpened"] == [] and run["outside"] == []


def test_browser_one_console_line_for_the_tester(probe):
    for run in probe["runs"]:
        assert len(run["logs"]) == 1, (_where(run), run["logs"])
        assert run["logs"][0].startswith("moonlight-app")


def test_browser_no_sideways_scroll_and_a_short_first_view(probe):
    from moonlight.app import frame
    wide, tall = [], []
    for run in probe["runs"]:
        for look in _looks(run):
            if look["scrollW"] > look["clientW"]:
                wide.append(_where(run))
        if run["width"] == 390 and run["height"] > frame.FIRST_VIEW:
            tall.append((_where(run), run["height"], run["parts"]))
    assert wide == [] and tall == [], (wide, tall)


def test_browser_a_tap_at_a_link_s_centre_opens_that_link_and_no_tap_box_crosses_another(probe):
    """MAIN 14 on PR 519: in every panel, both hosts, every width and theme, first view and opened."""
    bad = []
    for run in probe["runs"]:
        for look in _looks(run):
            if look["taps"]["miss"] or look["taps"]["cross"]:
                bad.append((_where(run), look["taps"]))
    assert bad == [], bad


def test_browser_every_link_and_button_is_a_44px_tap(probe):
    short = []
    for run in probe["runs"]:
        for look in _looks(run):
            for one in look["links"] + look["buttons"]:
                if one["h"] < 44:
                    short.append((_where(run), one))
    assert short == [], short


# --- the frame (APP9)
PAPER = {"light": "rgb(255, 255, 255)", "dark": "rgb(31, 31, 30)"}
LINK = {"light": "rgb(47, 119, 120)", "dark": "rgb(121, 199, 194)"}
TEXT = {"light": "rgb(16, 31, 49)", "dark": "rgb(236, 231, 221)"}
MUTED = {"light": "rgb(86, 104, 119)", "dark": "rgb(167, 179, 193)"}
RED = {"light": "rgb(179, 38, 30)", "dark": "rgb(255, 138, 128)"}


def test_browser_the_removed_parts_are_absent(probe):
    """APP9: no band, wordmark, Full page, safety line, footer Sources, Ask a follow-up or release line."""
    from moonlight import mcp_server
    for run in probe["runs"]:
        for look in _looks(run):
            assert look["gone"] == [], _where(run)
            assert mcp_server.SAFETY_LINE not in look["text"] and "Ask a follow-up" not in look["text"], _where(run)
            assert "Full page" not in [b["text"] for b in look["links"]], _where(run)


def test_browser_b2_the_surface_is_the_host_s_only_when_it_fits(probe):
    got = {r["variant"]: r["bg"] for r in _runs(probe, case="claim_in_trials", host="mcp") if r["width"] == 390}
    assert got["fits-dark"] == "rgb(38, 38, 36)" and got["fits-light"] == "rgb(250, 249, 245)"
    assert got["too-light"] == PAPER["dark"] and got["too-dark"] == PAPER["light"]
    for run in _runs(probe, host="mcp", variant="meta"):
        assert run["bg"] == PAPER[run["mode"]], _where(run)


def test_browser_body_padding_and_links_without_underline(probe):
    for run in _runs(probe, host="mcp", variant="meta"):
        assert run["body"] == {"paddingTop": "4px", "paddingLeft": "16px", "paddingRight": "16px"}
        for link in run["links"]:
            assert link["deco"] == "none", (_where(run), link)
        for button in run["textButtons"]:
            assert button["border"] == "0px" and button["weight"] == "650", (_where(run), button)


def test_browser_the_footer_is_one_line_see_the_full_page_and_not_medical_advice(probe):
    for run in probe["runs"]:
        page, nma = run["page"], run["nma"]
        assert run["footSt"]["borderTopWidth"] == "1px" and run["footSt"]["borderTopStyle"] == "solid"
        assert page["text"] == "See the full page" and page["color"] == LINK[run["mode"]], _where(run)
        assert nma["text"] == "Not medical advice." and nma["fontSize"] == "12px", _where(run)
        assert nma["color"] == MUTED[run["mode"]], _where(run)
        assert page["l"] <= 17 and abs(nma["r"] - (run["clientW"] - 16)) < 1, _where(run)  # left and right
        assert abs((page["t"] + page["b"]) / 2 - (nma["t"] + nma["b"]) / 2) < 2, _where(run)  # one line
        assert page["t"] >= run["foot"]["t"]
    for run in _runs(probe, host="mcp", variant="meta"):
        if run["case"] in FULL:
            assert run["footSt"]["paddingBottom"] == "24px", _where(run)  # the host's bottom safe area, over 10px
    for run in _runs(probe, host="bridge"):
        assert run["footSt"]["paddingBottom"] == "10px"


# --- the disease panel (render 1)
def test_browser_disease_tabs_sized_to_their_labels_never_cut(probe):
    for run in _runs(probe, case="disease"):
        tabs, bar = run["tabs"], run["tabBar"]
        assert [t["text"] for t in tabs] == ["Approved (11)", "In trials (26)", "New clues (36)"], _where(run)
        states = (run, run.get("cluesTab") or run, run.get("trialsTab") or run)
        # the tabs fit whatever the font (PR 526 fix 2): 14px where they fit; where not, the gap steps down to 4px and
        # then the font to 12px. One size for all three tabs, kept when another tab is picked
        sizes = {t["fontSize"] for seen in states for t in seen["tabs"]}
        assert len(sizes) == 1, (_where(run), sizes)
        if run["width"] >= 390:
            assert sizes == {"14px"}, _where(run)
        else:
            assert sizes <= {"12px", "13px", "14px"}, (_where(run), sizes)
            # at 320, 20px to spare for wider fonts (CI's, a phone's): the fit stops above 12px only with 20px over,
            # as here in the sandbox (Inter, 13px); at the 12px floor (CI's DejaVu Sans) the three must still fit
            for seen in states:
                spare = seen["tabBar"]["cw"] - (seen["tabs"][-1]["r"] - seen["tabs"][0]["l"])
                assert spare >= (20 if sizes != {"12px"} else 0), (_where(run), spare, sizes)
        assert run["scrollW"] <= run["clientW"], _where(run)  # the page never scrolls sideways
        for t in tabs:
            assert t["sw"] <= t["cw"], (_where(run), t)  # no label cut
        # one line each, at every width, 320 included (PR 526 fix); past 12px the bar scrolls sideways inside itself
        # and every tab can be brought fully into view
        assert all(t["h"] == 44 for t in tabs), (_where(run), [t["h"] for t in tabs])
        assert all(bar["reach"]), _where(run)
        assert bar["r"] <= run["clientW"] - 15, _where(run)
        # all three whole and in view at every width, 320 too (PR 526): no sideways scroll in the bar, and every
        # tab's right edge inside it, whichever tab is picked
        for seen in states:
            assert seen["tabBar"]["sw"] <= seen["tabBar"]["cw"], (_where(run), seen["tabBar"])
            for t in seen["tabs"]:
                assert t["l"] >= seen["tabBar"]["l"] - 0.5 and t["r"] <= seen["tabBar"]["r"] + 0.5, (_where(run), t)
        if run["width"] >= 390:
            assert len({round(t["w"]) for t in tabs}) > 1, _where(run)  # as wide as their labels, not thirds
        on = [t for t in tabs if t["on"] == "true"]
        assert len(on) == 1 and on[0]["fontWeight"] == "650" and on[0]["borderBottomWidth"] == "2px"
        assert on[0]["borderBottomColor"] == LINK[run["mode"]]


def test_browser_disease_five_rows_then_show_all_then_ten_and_the_cut_line(probe):
    for run in _runs(probe, case="disease"):
        assert run["dpRows"] == APPROVED[:5], _where(run)
        assert [b["text"] for b in run["textButtons"]] == ["Show all 11"] and run["cut"] == []
        assert run["dpToggles"] == ["Sources"] * 5
        # a row's sources fold under its toggle: shown only once it is tapped
        assert "accessdata.fda.gov" not in [l["text"] for l in run["links"]]
        assert "accessdata.fda.gov" in [l["text"] for l in run["toggled"]["links"]]
        opened = run["opened"]
        assert opened["dpRows"] == APPROVED[:9] + ["Nitric oxide"] and opened["textButtons"] == []
        # the cut line counts the tab's own rows (9 of its 11), right after them; the folded box keeps its title
        assert opened["dpOrder"] == APPROVED[:9] + ["Showing 9 of 11.", disease_page.WRONG_TITLE, "Nitric oxide"]
        assert opened["dpRed"] == [{"text": MISTAKE_LINE, "color": RED[run["mode"]]}]
        # In trials: every box counts (main + more in trials), so 10 shown of 26
        assert run["trialsTab"]["dpRows"][:2] == ["Vardenafil", "Udenafil"] and len(run["trialsTab"]["dpRows"]) == 5
        assert [b["text"] for b in run["trialsTab"]["textButtons"]] == ["Show all 26"]
        assert run["trialsOpened"]["cut"] == ["Showing 10 of 26."]
        assert run["trialsOpened"]["dpOrder"][-4:] == [disease_page.MORE_TRIALS_TITLE, "Bosentan", "Sildenafil",
                                                        "Showing 10 of 26."]


def test_browser_disease_no_meaning_line_and_new_clues_count_and_its_line_only(probe):
    from moonlight.app.panels import disease
    for run in _runs(probe, case="disease"):
        for look in (run, run["trialsTab"]):
            assert look["dpWords"] is None, _where(run)  # no meaning line, no order note
            assert disease_page.APPROVED_WORDS not in look["text"] and disease_page.ORDER_NOTE not in look["text"]
        clues = run["cluesTab"]
        assert clues["dpCount"] == "36 new clues" and clues["dpRows"] == []
        assert clues["dpWords"] == disease.CLUES_LINE == "Approved for another disease, with no recorded link to this one."
        assert [l["text"] for l in clues["links"]] == ["See the full page"]


def test_browser_disease_with_nothing_approved_shows_the_empty_state_then_its_box(probe):
    for run in _runs(probe, case="disease_empty"):
        assert run["dpEmpty"] == disease_page.APPROVED_EMPTY, _where(run)
        assert run["dpOrder"] == [disease_page.WIDER_TITLE, "Elamipretide"]
        assert [t["text"] for t in run["tabs"]] == ["Approved (0)", "In trials (1)", "New clues (1)"]
        assert run["cluesTab"]["dpCount"] == "1 new clue"


# --- the medicine panel (render 2)
def test_browser_medicine_heading_three_names_then_show_all(probe):
    for run in _runs(probe, case="medicine"):
        tiles = run["tiles"]
        assert len(tiles) == 3 and max(t["w"] for t in tiles) - min(t["w"] for t in tiles) < 1, _where(run)
        for t in tiles:
            assert t["n"] == {"fontSize": "20px", "fontWeight": "700"} and t["lab"]["fontSize"] == "12px"
        warn = run["warn"]
        assert warn["borderLeftWidth"] == "3px" and warn["fontSize"] == "14px" and warn["fontWeight"] == "650"
        assert warn["color"] == RED[run["mode"]] and warn["link"]["h"] >= 44  # the red boxed-warning line, kept
        head = run["mdHead"]
        assert head["text"] == "Diseases it is approved for" and head["fontSize"] == "15px", _where(run)
        assert head["fontWeight"] == "650" and head["color"] == TEXT[run["mode"]] and head["rule"] == "1px"
        assert [r["text"] for r in run["mdRows"]] == ["Disease 1", "Disease 2", "Disease 3"], _where(run)
        title = run["h1"][0]
        assert title["text"] == "Metformin" and all(abs(r["l"] - title["l"]) < 1 for r in run["mdRows"])
        assert abs(head["l"] - title["l"]) < 1
        assert [b["text"] for b in run["textButtons"]] == ["Show all 12"] and run["cut"] == []
        assert len(run["opened"]["mdRows"]) == 10 and run["opened"]["cut"] == ["Showing 10 of 12."]


# --- the trials panel (render 3)
def test_browser_trials_three_first_show_all_ten_show_fewer_and_the_cut_line(probe):
    for run in _runs(probe, case="trials"):
        assert run["tpCount"] == "26 trials are recruiting. Checked on 30 November 2026.", _where(run)
        assert run["tpSelect"]["text"] == "All countries (26)" and run["tpSelect"]["h"] >= 44
        # the Country box shows its whole label, count included, at every width, 320 too (PR 526 fix)
        assert run["tpSelect"]["w"] >= run["tpSelect"]["need"] - 0.5, (_where(run), run["tpSelect"])
        more = run["tpMore"]
        if run["width"] < 360:  # Show all drops below the row there
            assert more["t"] >= run["tpSelect"]["b"] - 0.5, (_where(run), more)
        else:  # beside the box, on its row
            assert abs((more["t"] + more["b"]) - (run["tpSelect"]["t"] + run["tpSelect"]["b"])) <= 2, _where(run)
        assert len(run["trials"]) == 3 and run["cut"] == []
        assert [b["text"] for b in run["textButtons"]] == ["Show all 26"], _where(run)
        opened = run["opened"]
        assert len(opened["trials"]) == 10 and opened["cut"] == ["Showing 10 of 26."]
        assert [b["text"] for b in opened["textButtons"]] == ["Show fewer"]
        for t in run["trials"] + opened["trials"]:
            assert t["first"].split()[0] == "mf-row"  # the title first
            assert t["title"] == {"fontSize": "15px", "fontWeight": "600"}
            assert t["titleBox"]["h"] <= 2 * 15 * 1.45 + 1  # two lines at most
            assert t["metaSt"]["fontSize"] == "13px" and t["metaBox"]["t"] >= t["titleBox"]["b"]
            assert t["meta"].startswith("NCT") and t["meta"].endswith("Phase 2 · Started 2021")  # " · " is drawn by CSS
        assert "not a prediction" not in run["text"]  # no caution paragraph


def test_browser_trials_none_recruiting(probe):
    for run in _runs(probe, case="trials_none"):
        assert run["tpCount"] == "Checked on 7 December 2026.", _where(run)
        assert run["tpSelect"]["text"] == "Iceland (0)"
        assert run["tpSelect"]["w"] >= run["tpSelect"]["need"] - 0.5, (_where(run), run["tpSelect"])
        assert run["tpNote"] == "No trials are recruiting for pulmonary arterial hypertension in Iceland."
        assert run["trials"] == [] and run["textButtons"] == []


# --- the protein panel (render 4)
def test_browser_protein_shape_and_no_shape(probe):
    words = mcp_shape_view.WORDS
    for run in _runs(probe, case="protein"):
        pp = run["pp"]
        assert pp["symbol"] == "TP53" and pp["still"] and pp["none"] is None, _where(run)
        assert pp["note"] == words["loads"] and pp["credit"] == words["credit"]
        assert pp["button"]["text"].strip() == shape3d.WORDS["button"]["text"] and pp["button"]["h"] >= 44
        assert pp["button"]["face"]["borderTopWidth"] == "1px" and pp["button"]["face"]["fontSize"] == "14px"
        assert pp["button"]["face"]["borderTopColor"] == LINK[run["mode"]]
    for run in _runs(probe, case="no_shape"):
        pp = run["pp"]
        assert pp["symbol"] == "DMD" and pp["none"] == "Moonlight has no 3D shape pinned for DMD.", _where(run)
        assert pp["button"] is None and not pp["still"]


# --- the claim panel (render 5)
def test_browser_every_claim_standing_shows_its_mark_and_headline(probe):
    for standing in STANDINGS:
        runs = _runs(probe, case="claim_" + standing, variant="meta")
        assert runs, standing
        head, small, names = EXPECT[standing]
        for run in runs:
            cl = run["cl"]
            assert cl["head"] == head and cl["small"] == small, _where(run)
            assert cl["mark"] == {**cl["mark"], "label": head, "role": "img", "w": 44, "h": 44}, _where(run)
            assert cl["mark"]["shapes"] >= 1
            assert cl["headSt"]["fontSize"] == "24px" and cl["headSt"]["fontWeight"] == "700"
            red = standing in ("looks_like_a_mistake", "no_regulator_record")
            assert cl["headSt"]["color"] == (RED if red else TEXT)[run["mode"]], _where(run)
            rows = cl["rows"]
            if standing == "no_match":
                assert rows == [] and [l["text"] for l in run["links"]] == ["See the full page"]
                continue
            expected = [("Medicine", ["Sildenafil"]), ("Disease", ["Pulmonary arterial hypertension"])]
            if names:
                expected.append(("Sources", names))
            assert [(r["lab"], r["vals"]) for r in rows] == expected, _where(run)
            assert all(r["tag"] == "A" and r["h"] >= 44 for r in rows), _where(run)
            assert "Hand check" not in run["text"]  # shown only when one exists


def test_the_claim_marks_differ_as_the_mock_says():
    from moonlight.app.panels import claim
    marks = claim.MARK_SHAPES
    assert set(marks) == set(STANDINGS)
    assert marks["approved_narrower"] == marks["approved_wider_group"] != marks["approved"]
    assert marks["looks_like_a_mistake"] == marks["no_regulator_record"]
    assert marks["not_on_page"] == marks["no_match"]
    assert marks["supports_the_treatment"] == marks["left_out"]  # ticket SAFE8: the same grey bar
    distinct = {marks[s] for s in ("approved", "approved_narrower", "in_trials", "new_clue", "looks_like_a_mistake",
                                   "left_out", "not_on_page")}
    assert len(distinct) == 7
    assert "--teal-text" in marks["approved"] and "--tick" in marks["approved"]
    assert "--mark-gold" in marks["in_trials"] and "--mark-gold" in marks["new_clue"]
    assert "--red" in marks["looks_like_a_mistake"] and "stroke-dasharray" in marks["not_on_page"]
