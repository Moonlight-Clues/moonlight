"""Ticket APP7. Every panel in two kinds of host, the frame's design, and the panel fixes.

Behaviour only, no pins:
    - the tools name each panel at a new address (ui://moonlight/app/<name>-2.html) under ui.resourceUri and
      ChatGPT's "openai/outputTemplate" (A1, A2);
    - B2: every text colour of the frame's two palettes reads at 4.5:1 or more on the surfaces it may sit on;
    - in a real browser (Playwright), each panel in two stub hosts:
        (1) an MCP Apps host: the data in the tool result's _meta, size notices over 0;
        (2) a ChatGPT-like host: no _meta in the notice (or no notice at all), window.openai with
            toolResponseMetadata (itself, or its mcp_tool_result._meta, or set late with "openai:set_globals"),
            notifyIntrinsicHeight, sendFollowUpMessage and openExternal;
      each panel shows, its height is over 0 and never under 96, the follow-up sends, links open through the host,
      one console line; no sideways scroll at 320, 390 and 768; the first view at most frame.FIRST_VIEW at 390;
    - one test per panel fix (C1 to C5), and the frame's band, surface, links, buttons and footer (B1 to B7).

The panel data here is made up (each panel's own data shape), so the frame and the panels' scripts are tested on
their own; each panel's own file tests it on real answers. No network: the browser answers every request itself.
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


# ---------------------------------------------------------------- addresses (A1, A2)
def test_every_panel_has_a_new_address():
    _frame, _hook, panels = modules()
    found = {p.name: p.uri for p in panels.all_panels()}
    for name in ("claim", "disease", "medicine", "protein", "trials"):
        assert found["moonlight_app_" + name] == f"ui://moonlight/app/{name}-2.html"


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
    monkeypatch.setattr(hook, "_keep_resources", lambda made: None)
    monkeypatch.setattr(frame, "html_text", lambda panel: "<!DOCTYPE html>")
    made = Made()
    hook.attach(made)
    for panel in panels.all_panels():
        meta = made._tool_manager.tools[panel.tool].meta
        assert meta["ui"]["resourceUri"] == meta["ui/resourceUri"] == meta["openai/outputTemplate"] == panel.uri
        assert panel.uri in made.served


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
        assert contrast(palette["band-text"], palette["band"]) >= 4.5  # the band's own text
    # the colours the ticket names
    assert (frame.LIGHT["navy"], frame.DARK["navy"]) == ("#101F31", "#ECE7DD")
    assert (frame.LIGHT["muted"], frame.DARK["muted"]) == ("#566877", "#A7B3C1")
    assert (frame.LIGHT["teal-text"], frame.DARK["teal-text"]) == ("#2F7778", "#79C7C2")
    assert (frame.LIGHT["line"], frame.DARK["line"]) == ("#D5E0E2", "rgba(255,255,255,.14)")
    assert (frame.LIGHT["red"], frame.DARK["red"]) == ("#B3261E", "#FF8A80")
    assert (frame.LIGHT["band"], frame.DARK["band"]) == ("#101F31", "#13233A")
    assert frame.LIGHT["band-text"] == frame.DARK["band-text"] == "#F5F0E8"


def test_the_release_line_is_gone_from_every_panel():
    frame, _hook, panels = modules()
    for panel in panels.all_panels():
        text = frame.html_text(panel)
        assert "mf-rel" not in text and "release" not in frame.result_data(
            {"url": SITE + "/x", "release": "Open Targets 26.12"}, {"open_page": SITE + "/x"})


# ---------------------------------------------------------------- the panels' data (made up, each panel's shape)
def _trial(i):
    return {"nct_id": f"NCT{i:08d}", "title": f"A study of medicine {i} in adults with a long disease name that "
            "takes more than one line on a phone", "meta": "Phase 2 · Started 2021",
            "url": f"https://clinicaltrials.gov/study/NCT{i:08d}", "moonlight_url": SITE + "/trials/x",
            "countries": ["France"] if i % 3 == 0 else ["United States"]}


def _rows(n, prefix):
    return [{"name": f"{prefix} {i}", "url": SITE + f"/medicine/{prefix.lower()}-{i}", "box": "main",
             "sources": ["https://www.accessdata.fda.gov/x"]} for i in range(1, n + 1)]


SOURCES = [{"name": "Open Targets", "used_for": "Diseases, medicines, proteins, links",
            "url": "https://platform.opentargets.org/"}]


def cases():
    still = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><path d="M1 1L9 9"/></svg>'
    model = shape3d.model_base("").split("AF-")[0]
    disease_page = SITE + "/disease/barth-syndrome"
    out = {
        "protein": {"page": SITE + "/protein/tp53", "panel": {
            "symbol": "TP53", "name": "Cellular tumor antigen p53", "uniprot": "P04637", "still_svg": still,
            "page": SITE + "/protein/tp53", "model": model + "AF-P04637-F1-model_v4.cif",
            "entry": mcp_shape_view.ENTRY.format(acc="P04637")}},
        "no_shape": {"page": SITE + "/protein/tp53", "panel": {
            "mode": "no_shape", "message": "Moonlight has no 3D shape pinned for TP53."}},
        "disease": {"page": disease_page, "panel": {
            "open": "approved",
            "approved": {"main": 11, "years": False, "empty": False, "total": 14,
                         "rows": _rows(8, "Approved") + [dict(r, box="narrower") for r in _rows(2, "Narrower")],
                         "page": disease_page},
            "in_trials": {"count": 26, "studied": True, "total": 26, "rows": _rows(10, "Trial"),
                          "page": disease_page + "?tab=trials"},
            "new_clues": {"count": 3, "page": disease_page + "?tab=clues"}}},
        "medicine": {"page": SITE + "/medicine/metformin", "panel": {
            "name": "Metformin", "type": "Small molecule", "drawing": None,
            "tiles": [{"n": 12, "label": medicine_page.W52}, {"n": 40, "label": medicine_page.W53},
                      {"n": 3, "label": medicine_page.W54}],
            "warning": {"line": medicine_page.BOXED_WARNING_LINE, "url": "https://dailymed.nlm.nih.gov/x",
                        "link": "DailyMed"},
            "withdrawal": None,
            "approved": [{"name": f"Disease {i}", "url": SITE + f"/disease/d-{i}"} for i in range(1, 11)],
            "more": {"k": 10, "n": 12, "page": SITE + "/medicine/metformin?tab=approved#tabs"}}},
        "trials": {"page": SITE + "/trials/barth-syndrome", "panel": {
            "count_line": "26 trials are recruiting. Checked on 30 November 2026.",
            "trials": [_trial(i) for i in range(1, 27)], "caution": "Trials are not a prediction that a medicine "
            "works.", "note": "", "country": "",
            "scopes": [{"name": "", "n": 26, "line": "26 trials are recruiting. Checked on 30 November 2026.",
                        "page": SITE + "/trials/barth-syndrome"},
                       {"name": "United States", "n": 17, "line": "17 trials are recruiting.",
                        "page": SITE + "/trials/barth-syndrome?country=United+States"},
                       {"name": "France", "n": 9, "line": "9 trials are recruiting.",
                        "page": SITE + "/trials/barth-syndrome?country=France"}]}},
        "claim": {"page": disease_page, "panel": {
            "mode": "claim", "medicine": {"name": "Metformin", "url": SITE + "/medicine/metformin"},
            "disease": {"name": "Barth syndrome", "url": disease_page}, "standing": "in_trials",
            "label": "In trials", "means": "A trial is studying this medicine for this disease.",
            "phase": "Phase 2", "links": ["https://clinicaltrials.gov/study/NCT01371981"], "checks": [],
            "note": "No hand check on record for this pair."}},
    }
    for name, data in out.items():
        data.update({"sources": SOURCES, "follow_up": f"What does Moonlight show about {name}?"})
    return out


PANEL_OF = {"protein": "protein", "no_shape": "protein", "disease": "disease", "medicine": "medicine",
            "trials": "trials", "claim": "claim"}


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
  const text=(el)=>el?el.textContent:null;
  return {theme:d.dataset.theme,bg:getComputedStyle(document.body).backgroundColor,shown:shown,
    scrollW:d.scrollWidth,clientW:d.clientWidth,height:Math.ceil(q("#mf").getBoundingClientRect().height),
    mf:box(q("#mf")),band:box(q("#mf-band")),bandSt:st(q("#mf-band"),"backgroundColor"),head:box(q(".mf-head")),
    mark:st(q(".mf-mark"),"fontSize","fontWeight"),full:shown?box(q("#mf-full")):null,
    fullSt:st(q("#mf-full"),"fontSize","fontWeight"),
    safety:box(q("#mf-safety")),safetySt:st(q("#mf-safety"),"color","fontSize","fontWeight","lineHeight","paddingLeft","paddingBottom"),
    body:st(q("#mf-body"),"paddingTop","paddingLeft","paddingRight"),
    foot:q("#mf-foot").hidden?null:box(q("#mf-foot")),footSt:st(q("#mf-foot"),"borderTopWidth","paddingBottom"),
    src:q("#mf-src").hidden?null:box(q("#mf-src summary")),
    ask:q("#mf-ask").hidden?null:box(q("#mf-ask")),askSt:st(q("#mf-ask"),"borderTopWidth","borderTopColor","height"),
    link:st(q("#mf-src summary"),"color"),rel:!!q("#mf-rel"),
    links:all("a").filter(vis).map((a)=>({id:a.id,cls:a.className,text:a.textContent,deco:getComputedStyle(a).textDecorationLine,...box(a)})),
    rowLinks:all("#mf-body a.mf-row").filter(vis).map((a)=>({text:a.textContent,weight:getComputedStyle(a).fontWeight,color:getComputedStyle(a).color})),
    textButtons:all("#mf-body .mf-tb").filter(vis).map((b)=>({text:b.textContent,border:getComputedStyle(b).borderTopWidth,weight:getComputedStyle(b).fontWeight,...box(b)})),
    cut:all("#mf-body .mf-cut").filter(vis).map((p)=>[...p.children].map((c)=>c.textContent)),
    // C1
    none:q("#pp-none")&&!q("#pp-none").hidden?text(q("#pp-none")):null,
    // C2
    tabs:all(".dp-tab").map((t)=>({text:t.textContent,on:t.getAttribute("aria-selected"),...box(t),...st(t,"fontWeight","borderBottomWidth","borderBottomColor")})),
    dpRows:all(".dp-panel:not([hidden]) .dp-row").length,
    boxes:all(".dp-panel:not([hidden]) .dp-box").map((b)=>b.textContent),
    // C3
    tiles:all(".md-tile").map((t)=>({...box(t),...st(t,"borderTopWidth","borderTopLeftRadius"),n:st(t.querySelector(".md-n"),"fontSize","fontWeight"),lab:st(t.querySelector(".md-lab"),"fontSize","color")})),
    warn:q("#md-warn")&&!q("#md-warn").hidden?{...st(q("#md-warn"),"borderLeftWidth","borderLeftColor","color","fontSize","fontWeight","lineHeight"),line:box(q("#md-warn-line")),link:box(q("#md-warn-link"))}:null,
    mdHead:q("#md-h")?{text:q("#md-h").textContent,...box(q("#md-h"))}:null,
    mdRows:all("#md-rows li").map((li)=>li.textContent),
    // C4
    trials:all("#tp-list li").map((li)=>({first:li.firstElementChild.className,title:st(li.querySelector(".tp-title"),"fontSize","fontWeight"),
      titleBox:box(li.querySelector(".tp-title span")),meta:li.querySelector(".tp-meta").textContent,metaSt:st(li.querySelector(".tp-meta"),"fontSize","color"),
      metaBox:box(li.querySelector(".tp-meta"))})),
    // C5
    pair:["cl-medicine","cl-disease"].map((id)=>q("#"+id)?{text:q("#"+id).textContent,...box(q("#"+id)),
      lab:st(q("#"+id+" .lab"),"fontSize","color"),val:st(q("#"+id+" .cl-val"),"fontSize","fontWeight","color")}:null),
    standing:q("#cl-label")?st(q("#cl-label"),"fontSize","fontWeight"):null,
    muted:st(document.body,"color"),
    parts:["mf-band","mf-foot",...all("#mf-body [id]").filter(vis).map((e)=>e.id)].map((id)=>id+":"+Math.round(q("#"+id).getBoundingClientRect().height)).join(" "),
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
    // Show all, where the panel has one: then the rows and the cut line
    const more={disease:".dp-panel:not([hidden]) .dp-all",medicine:"#md-all",trials:"#tp-more"}[run.panel];
    if(m.shown&&more&&await frame.$(more+":not([hidden])")){await frame.click(more);await page.waitForTimeout(120);
      m.opened=await frame.evaluate(LOOK)}
    if(m.shown&&run.panel==="disease"){await frame.click("#dp-tab-in_trials");await page.waitForTimeout(80);
      m.trialsTab=await frame.evaluate(LOOK)}
    if(m.shown){await frame.click("#mf-full");await page.waitForTimeout(80)}
    if(m.shown&&m.ask){await frame.click("#mf-ask");await page.waitForTimeout(80)}
    m.hostOpened=await page.evaluate(()=>window.__opened);m.messages=await page.evaluate(()=>window.__messages);
    m.sizes=await page.evaluate(()=>window.__sizes);
    m.heights=await frame.evaluate(()=>window.__heights||null);m.followups=await frame.evaluate(()=>window.__followups||null);
    m.external=await frame.evaluate(()=>window.__external||null);
    await page.waitForTimeout(run.host==="silent"?50:10);
    m.logs=logs;m.outside=outside;m.frameUrl=frame.url();
    out.push(Object.assign({case:run.case,panel:run.panel,host:run.host,variant:run.variant,width:run.width,mode:run.mode},m));
    await ctx.close()}
  await browser.close();process.stdout.write(JSON.stringify(out));
})().catch((e)=>{console.error(e&&e.stack||e);process.exit(1)});
"""


def _runs_for(case, data):
    panel = PANEL_OF[case]
    meta = {KEY: data}
    with_meta = {"content": [{"type": "text", "text": "{}"}], "structuredContent": {}, "_meta": meta}
    without = {"content": [{"type": "text", "text": "{}"}], "structuredContent": {}}
    runs = []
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
    folder = tmp_path_factory.mktemp("app7")
    files = {}
    for panel in panels.all_panels():
        name = panel.name.replace("moonlight_app_", "")
        path = folder / f"{name}.html"
        path.write_text(frame.html_text(panel), encoding="utf-8")
        files[name] = str(path)
    data = cases()
    runs = [run for case, one in data.items() for run in _runs_for(case, one)]
    claim = data["claim"]
    meta = {"content": [], "_meta": {KEY: claim}}
    for name, mode, surface in (("fits-dark", "dark", "#262624"), ("fits-light", "light", "#FAF9F5"),
                                ("too-light", "dark", "#FFFFFF"), ("too-dark", "light", "#303030")):
        runs.append({"case": "claim", "panel": "claim", "host": "mcp", "variant": name, "width": 390, "mode": mode,
                     "caps": {"openLinks": {}}, "result": meta,
                     "ctx": {"theme": mode, "styles": {"variables": {"--color-background-primary": surface}}}})
    plan = folder / "plan.json"
    plan.write_text(json.dumps({"panels": files, "runs": runs}), encoding="utf-8")
    script = folder / "probe.js"
    script.write_text(PROBE, encoding="utf-8")
    done = subprocess.run([node, str(script), str(plan)], capture_output=True, text=True, cwd=str(ROOT),
                          timeout=280, env=dict(os.environ))
    assert done.returncode == 0, done.stderr
    return {"runs": json.loads(done.stdout), "data": data}


def _runs(probe, case=None, host=None, variant=None):
    return [r for r in probe["runs"] if (case is None or r["case"] == case) and (host is None or r["host"] == host)
            and (variant is None or r["variant"] == variant)]


def _where(run):
    return (run["case"], run["host"], run["variant"], run["width"], run["mode"])


# --- the two hosts (A3 to A6)
def test_browser_every_panel_shows_in_the_mcp_apps_host_with_size_notices(probe):
    for run in _runs(probe, host="mcp", variant="meta"):
        assert run["shown"] and not run.get("timedOut"), _where(run)
        assert run["sizes"] and all(s["height"] > 0 for s in run["sizes"]), _where(run)
        assert run["messages"] == [{"role": "user", "content": [{"type": "text", "text": probe["data"][run["case"]][
            "follow_up"]}]}], _where(run)
        assert run["hostOpened"] and run["hostOpened"][0] == probe["data"][run["case"]]["page"], _where(run)
        assert run["frameUrl"].endswith("/panel.html") and run["outside"] == []


def test_browser_every_panel_shows_in_a_chatgpt_like_host(probe):
    for run in _runs(probe, host="bridge") + _runs(probe, host="silent"):
        data = probe["data"][run["case"]]
        assert run["shown"] and not run.get("timedOut"), _where(run)
        assert run["theme"] == run["mode"], _where(run)
        assert run["heights"] and min(run["heights"]) >= 96, (_where(run), run["heights"])
        assert any(abs(h - max(96, run["mf"]["h"])) <= 2 for h in run["heights"]), (_where(run), run["heights"])
        assert run["followups"] == [{"prompt": data["follow_up"]}], _where(run)
        assert run["messages"] == []
        assert run["external"] and run["external"][0] == data["page"], _where(run)  # Full page, via openExternal
        assert run["hostOpened"] == [] and run["outside"] == []


def test_browser_one_console_line_for_the_tester(probe):
    for run in probe["runs"]:
        assert len(run["logs"]) == 1, (_where(run), run["logs"])
        assert run["logs"][0].startswith("moonlight-app")


def test_browser_no_sideways_scroll_and_a_short_first_view(probe):
    from moonlight.app import frame
    wide, tall = [], []
    for run in probe["runs"]:
        for look in (run, run.get("opened"), run.get("trialsTab")):
            if look and look["scrollW"] > look["clientW"]:
                wide.append(_where(run))
        if run["width"] == 390 and run["height"] > frame.FIRST_VIEW:
            tall.append((_where(run), run["height"], run["parts"]))
    assert wide == [] and tall == [], (wide, tall)


def test_browser_a_tap_at_a_link_s_centre_opens_that_link_and_no_tap_box_crosses_another(probe):
    """MAIN 14 on PR 519: in every panel, both hosts, every width and theme, first view and opened."""
    bad = []
    for run in probe["runs"]:
        for part, look in (("first", run), ("opened", run.get("opened")), ("trials tab", run.get("trialsTab"))):
            if look and (look["taps"]["miss"] or look["taps"]["cross"]):
                bad.append((_where(run), part, look["taps"]))
    assert bad == [], bad


def test_browser_every_link_and_button_is_a_44px_tap(probe):
    for run in probe["runs"]:
        for look in (run, run.get("opened"), run.get("trialsTab")):
            if not look:
                continue
            for link in look["links"]:
                assert link["h"] >= 44, (_where(run), link)
            for button in look["textButtons"]:
                assert button["h"] >= 44, (_where(run), button)


# --- the frame's design (B1 to B7)
BAND = {"light": "rgb(16, 31, 49)", "dark": "rgb(19, 35, 58)"}
PAPER = {"light": "rgb(255, 255, 255)", "dark": "rgb(31, 31, 30)"}
LINK = {"light": "rgb(47, 119, 120)", "dark": "rgb(121, 199, 194)"}


def test_browser_b1_b3_one_band_full_width_with_the_safety_line_inside(probe):
    for run in _runs(probe, host="mcp", variant="meta"):
        assert abs(run["mf"]["w"] - run["clientW"]) < 1 and abs(run["band"]["w"] - run["clientW"]) < 1, _where(run)
        assert run["bandSt"]["backgroundColor"] == BAND[run["mode"]]
        assert run["head"]["h"] == 44 and run["mark"] == {"fontSize": "15px", "fontWeight": "700"}
        assert run["fullSt"] == {"fontSize": "13px", "fontWeight": "650"}
        assert run["full"]["r"] <= run["clientW"] and run["full"]["l"] > run["clientW"] / 2  # at the right
        assert run["safety"]["t"] >= run["head"]["b"] - 1 and run["safety"]["b"] <= run["band"]["b"] + 1
        assert run["safetySt"] == {"color": "rgb(245, 240, 232)", "fontSize": "12.5px", "fontWeight": "500",
                                   "lineHeight": "17.5px", "paddingLeft": "16px", "paddingBottom": "10px"}


def test_browser_b2_the_surface_is_the_host_s_only_when_it_fits(probe):
    got = {r["variant"]: r["bg"] for r in _runs(probe, case="claim", host="mcp") if r["width"] == 390}
    assert got["fits-dark"] == "rgb(38, 38, 36)" and got["fits-light"] == "rgb(250, 249, 245)"
    assert got["too-light"] == PAPER["dark"] and got["too-dark"] == PAPER["light"]
    for run in _runs(probe, host="mcp", variant="meta"):
        assert run["bg"] == PAPER[run["mode"]], _where(run)


def test_browser_b4_b5_body_padding_and_links_without_underline(probe):
    for run in _runs(probe, host="mcp", variant="meta"):
        assert run["body"] == {"paddingTop": "14px", "paddingLeft": "16px", "paddingRight": "16px"}
        for link in run["links"]:
            assert link["deco"] == "none", (_where(run), link)
        for row in run["rowLinks"]:
            assert row["weight"] == "600" or row["text"] == "Full page", (_where(run), row)
            assert row["color"] == LINK[run["mode"]], (_where(run), row)


def test_browser_b6_one_pill_and_text_buttons(probe):
    for run in _runs(probe, host="mcp", variant="meta"):
        assert run["ask"]["h"] == 44 and run["askSt"]["borderTopWidth"] == "1px"
        assert run["askSt"]["borderTopColor"] == LINK[run["mode"]]
        for button in run["textButtons"]:
            assert button["border"] == "0px" and button["weight"] == "650", (_where(run), button)


def test_browser_b7_footer_sources_left_ask_right_no_release(probe):
    for run in _runs(probe, host="mcp", variant="meta"):
        assert run["rel"] is False
        assert run["footSt"]["borderTopWidth"] == "1px"
        assert run["footSt"]["paddingBottom"] == "24px"  # the host's bottom safe area, over 10px
        assert run["src"]["l"] < run["clientW"] / 2 and abs(run["ask"]["r"] - (run["clientW"] - 16)) < 1, _where(run)
    for run in _runs(probe, host="bridge"):
        assert run["footSt"]["paddingBottom"] == "10px"


# --- the panel fixes (C1 to C5)
def test_browser_c1_a_protein_with_no_shape_shows_its_message_and_full_page(probe):
    for run in _runs(probe, case="no_shape"):
        assert run["none"] == "Moonlight has no 3D shape pinned for TP53.", _where(run)
        assert run["full"] and run["full"]["h"] >= 44
    for run in _runs(probe, case="protein"):
        assert run["none"] is None


def test_browser_c2_disease_tabs_and_show_all_the_open_tab_s_count(probe):
    for run in _runs(probe, case="disease"):
        tabs = run["tabs"]
        assert [t["h"] for t in tabs] == [44, 44, 44], _where(run)
        assert max(t["w"] for t in tabs) - min(t["w"] for t in tabs) < 1  # equal thirds
        on = [t for t in tabs if t["on"] == "true"]
        assert len(on) == 1 and on[0]["fontWeight"] == "650" and on[0]["borderBottomWidth"] == "2px"
        assert on[0]["borderBottomColor"] == LINK[run["mode"]]
        assert [b["text"] for b in run["textButtons"]] == ["Show all 11"], _where(run)
        # the cut line counts the open tab's own rows and count too (MAIN 14 on PR 519)
        # 8 of the tab's own 11 rows, then its folded box under its own title (2 rows); the cut line counts the
        # open tab's own rows and count (MAIN 14 on PR 519)
        assert run["opened"]["dpRows"] == 10 and run["opened"]["boxes"] == [disease_page.NARROWER_TITLE]
        assert run["opened"]["cut"] == [["Showing 8 of 11.", "Full page"]]
        assert [b["text"] for b in run["trialsTab"]["textButtons"]] == ["Show all 26"]


def test_browser_c3_medicine_tiles_warning_and_three_diseases_then_show_all(probe):
    for run in _runs(probe, case="medicine"):
        tiles = run["tiles"]
        assert len(tiles) == 3 and max(t["w"] for t in tiles) - min(t["w"] for t in tiles) < 1, _where(run)
        for t in tiles:
            assert t["borderTopWidth"] == "1px" and t["borderTopLeftRadius"] == "10px"
            assert t["n"] == {"fontSize": "20px", "fontWeight": "700"} and t["lab"]["fontSize"] == "12px"
        warn = run["warn"]
        assert warn["borderLeftWidth"] == "3px" and warn["fontSize"] == "14px" and warn["fontWeight"] == "650"
        assert warn["link"]["h"] >= 44  # DailyMed: a 44px tap by padding, on the warning's own line
        assert run["mdHead"]["text"] == medicine_page.W52 and run["mdHead"]["h"] > 0  # on a phone too
        assert run["mdRows"] == ["Disease 1", "Disease 2", "Disease 3"], _where(run)
        assert [b["text"] for b in run["textButtons"]] == ["Show all 12"]
        assert len(run["opened"]["mdRows"]) == 10 and run["opened"]["cut"] == [["Showing 10 of 12.", "Full page"]]


def test_browser_c4_trials_show_all_the_true_total_and_one_block_each(probe):
    for run in _runs(probe, case="trials"):
        assert [b["text"] for b in run["textButtons"]] == ["Show all 26"], _where(run)
        assert len(run["opened"]["trials"]) == 10
        assert run["opened"]["cut"] == [["Showing 10 of 26.", "Full page"]]
        for t in run["trials"] + run["opened"]["trials"]:
            assert t["first"].split()[0] == "mf-row"  # the title first
            assert t["title"] == {"fontSize": "15px", "fontWeight": "600"}
            assert t["titleBox"]["h"] <= 2 * 15 * 1.45 + 1  # two lines at most
            assert t["metaSt"]["fontSize"] == "13px" and t["metaBox"]["t"] >= t["titleBox"]["b"]
            assert t["meta"].startswith("NCT") and t["meta"].endswith("Phase 2 · Started 2021")  # " · " is drawn by CSS


def test_browser_c5_claim_pair_one_line_each_and_the_standing_headline(probe):
    for run in _runs(probe, case="claim", host="mcp", variant="meta"):
        medicine, disease = run["pair"]
        assert medicine["text"] == "Medicine: Metformin" and disease["text"] == "Disease: Barth syndrome"
        for one in (medicine, disease):
            assert 44 <= one["h"] <= 45, (_where(run), one)  # one line each, a 44px row, so its link is a whole tap
            assert one["lab"]["fontSize"] == "13px" and one["val"]["fontSize"] == "15px"
            assert one["val"]["fontWeight"] == "600" and one["val"]["color"] == LINK[run["mode"]]
        assert run["standing"] == {"fontSize": "16px", "fontWeight": "650"}
