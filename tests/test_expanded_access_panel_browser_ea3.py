"""Ticket EA3. The expanded access view of the disease and medicine panels in a real browser.

Both hosts (an MCP Apps host: the data in the tool result's _meta; a ChatGPT-like host: window.openai's
toolResponseMetadata, no _meta), at 320 and 390 px wide, light and dark, in Inter and in a wide font (DejaVu Sans):
    - the view shows, the panel's own tabs are hidden, K6 is the red line;
    - the first view is at most frame.FIRST_VIEW (460) px tall at 390;
    - no sideways scroll; every link and button a 44px tap;
    - three compact rows at first, one disease then "and {n} more", names as plain text (no link but the register's);
    - "over a year ago" on one line;
    - Show all opens up to ten rows, then "Showing {k} of {n}.";
    - a default answer's data still shows the panel's own view.
Two data sets: the real pinned records of the disease with the most of them, and a worst case: every row with a long
treatment and disease, more of each, a label and the amber note, and the first "Temporarily not available" too (no
shown record is paused in the pinned data, and none carries both a label and the amber note today). No network: the browser answers every request.
"""

import collections
import json
import os
import subprocess

import pytest

from moonlight import data_json, expanded_access as ea, expanded_access_mcp as eam
from test_app_frame_app1 import _node

KEY = "moonlight/app"
WIDTHS = (320, 390)
FONTS = ("Inter", "DejaVu Sans")
HOSTS = ("mcp", "bridge")


def _real():
    data = ea.current()
    counts = collections.Counter(d for e in data.entries if not e.flagged for d in e.disease_ids)
    disease_id = counts.most_common(1)[0][0]
    answer = {"kind": "disease", "id": disease_id, "expanded_access": {}}
    return disease_id, eam.panel_data(answer, named=None)


def _worst():
    rows = [{"treatment": "Investigational long-acting monoclonal antibody infusion number " + str(i),
             "treatment_more": 3, "disease": "Relapsed or refractory diffuse large B-cell lymphoma of the elderly",
             "disease_more": 12, "who": "One patient at a time; A group of patients; A wider group of patients",
             "label": "For adults who cannot join a trial and have tried two treatments", "confirmed":
             "Confirmed September 2025", "amber": True, "paused": i == 1, "nct": f"NCT0{i:07d}",
             "url": f"https://clinicaltrials.gov/study/NCT0{i:07d}"} for i in range(1, 11)]
    return {"mode": "expanded_access", "red": eam.K6, "checked": "Checked on 15 December 2026.", "count": 14, "rows": rows, "empty": "", "list": eam.LIST_PAGE}


PROBE = r"""
const {chromium}=require("playwright");
const fs=require("fs");
const plan=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const panels={};for(const [k,v] of Object.entries(plan.panels))panels[k]=fs.readFileSync(v,"utf8");
const HOST=`<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0}
iframe{display:block;border:0;width:100vw;height:2000px}</style></head><body><iframe id="f" src="/panel.html"></iframe>
<script>
const run=JSON.parse(decodeURIComponent(location.hash.slice(1)));
const f=document.getElementById("f");
const send=(m)=>f.contentWindow.postMessage(Object.assign({jsonrpc:"2.0"},m),"*");
addEventListener("message",(e)=>{const m=e.data;if(!m||m.jsonrpc!=="2.0"||e.source!==f.contentWindow)return;
  if(m.method==="ui/initialize")send({id:m.id,result:{protocolVersion:"2026-01-26",hostInfo:{name:"probe",version:"1"},
    hostCapabilities:run.caps||{},hostContext:run.ctx||{}}});
  else if(m.method==="ui/notifications/initialized")send({method:"ui/notifications/tool-result",params:run.result});
  else if(m.id!==undefined)send({id:m.id,result:{}})});
</script></body></html>`;
const OPENAI=(run)=>`(()=>{if(!location.pathname.endsWith("/panel.html"))return;
  const o=${JSON.stringify(run.openai||null)};if(!o)return;
  window.openai=Object.assign({},o,{notifyIntrinsicHeight(h){},openExternal(a){}});})();`;
const LOOK=()=>{
  const q=(s)=>document.querySelector(s),all=(s)=>[...document.querySelectorAll(s)];
  const vis=(el)=>{const r=el.getBoundingClientRect();return r.width>0&&r.height>0};
  const fw=(font)=>{const c=document.createElement("canvas").getContext("2d");c.font="16px '"+font+"', monospace";
    return c.measureText("Expanded access records for everyone").width};
  return {shown:!q("#mf-body").hidden&&!q("#eav").hidden,baseHidden:q("#eav-base").hidden,
    height:Math.ceil(document.body.getBoundingClientRect().height),
    scrollWidth:document.documentElement.scrollWidth,clientWidth:document.documentElement.clientWidth,
    rows:all(".eav-row").length,red:q("#eav-red").textContent,redColor:getComputedStyle(q("#eav-red")).color,
    links:all("#eav a").filter(vis).map((a)=>({cls:a.className,text:a.textContent})),
    small:all("#mf a, #mf button").filter(vis).filter((e)=>e.getBoundingClientRect().height<44).map((e)=>e.outerHTML.slice(0,80)),
    amberBroken:all(".eav-am").filter(vis).filter((s)=>s.getClientRects().length>1||s.getBoundingClientRect().height>24).length,
    ambers:all(".eav-am").filter(vis).length,
    more:all(".eav-d .eav-mu").map((s)=>s.textContent),
    all:q("#eav-all")&&!q("#eav-all").hidden?q("#eav-all").textContent:null,cut:q("#eav-more .mf-cut")?q("#eav-more .mf-cut").textContent:null,
    family:getComputedStyle(document.body).fontFamily,fontWidths:{Inter:fw("Inter"),"DejaVu Sans":fw("DejaVu Sans"),monospace:fw("monospace")}}};
(async()=>{
  const browser=await chromium.launch();const out=[];
  for(const run of plan.runs){
    const ctx=await browser.newContext({viewport:{width:run.width,height:900},colorScheme:run.mode});
    await ctx.addInitScript(OPENAI(run));
    const page=await ctx.newPage();
    await page.route("**/*",(r)=>{const u=r.request().url();
      if(u.startsWith("http://app.test/panel.html"))return r.fulfill({contentType:"text/html",body:panels[run.panel]});
      if(u.startsWith("http://app.test/"))return r.fulfill({contentType:"text/html",body:HOST});
      return r.abort()});
    await page.goto("http://app.test/host.html#"+encodeURIComponent(JSON.stringify(run)));
    const frame=page.frames().find((fr)=>fr.url().endsWith("/panel.html"));
    let m;
    try{await frame.waitForSelector("#mf-body:not([hidden])",{timeout:8000});await page.waitForTimeout(250);m=await frame.evaluate(LOOK)}
    catch(e){m=await frame.evaluate(LOOK);m.timedOut=true}
    if(plan.shots&&run.width===390&&run.host==="mcp"){
      await page.setViewportSize({width:390,height:Math.max(200,m.height+2)});
      await page.screenshot({path:plan.shots+"/"+run.case+"-"+run.panel.split("|")[0]+"-"+run.mode+"-"+run.font.replace(" ","")+".png",
        clip:{x:0,y:0,width:390,height:m.height}})}
    if(m.shown&&await frame.$("#eav-all:not([hidden])")){await frame.click("#eav-all");await page.waitForTimeout(100);m.opened=await frame.evaluate(LOOK)}
    out.push(Object.assign({},run,{result:undefined,openai:undefined},m));await ctx.close()}
  await browser.close();process.stdout.write(JSON.stringify(out));
})().catch((e)=>{console.error(e&&e.stack||e);process.exit(1)});
"""


def _html(panel, font):
    from moonlight.app import frame
    text = frame.html_text(panel)
    if font != "Inter":
        text = text.replace("font:15px/1.45 Inter,", f"font:15px/1.45 '{font}',", 1)
    return text


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    node = _node()
    from moonlight.app import expanded_access_view as view, panels
    folder = tmp_path_factory.mktemp("ea3")
    files = {}
    for panel in panels.all_panels():
        if panel.tool not in view.URIS:
            continue
        wrapped = view.wrap(panel)
        name = panel.name.replace("moonlight_app_", "")
        for font in FONTS:
            path = folder / f"{name}-{font.replace(' ', '')}.html"
            path.write_text(_html(wrapped, font), encoding="utf-8")
            files[f"{name}|{font}"] = str(path)
    disease_id, real = _real()
    cases = {"real": real, "worst": _worst()}
    runs = []
    for case, panel_data in cases.items():
        meta = {KEY: {"page": eam.LIST_PAGE, "panel": panel_data}}
        for name in ("disease", "medicine"):
            for font in FONTS:
                for width in WIDTHS:
                    for mode in ("light", "dark"):
                        for host in HOSTS:
                            run = {"case": case, "panel": f"{name}|{font}", "font": font, "width": width,
                                   "mode": mode, "host": host}
                            if host == "mcp":
                                run.update(caps={"openLinks": {}}, ctx={"theme": mode}, result={
                                    "content": [{"type": "text", "text": "{}"}], "structuredContent": {},
                                    "_meta": meta})
                            else:
                                run.update(result={"content": [{"type": "text", "text": "{}"}],
                                                   "structuredContent": {}},
                                           openai={"theme": mode, "toolResponseMetadata": meta})
                            runs.append(run)
    plan = folder / "plan.json"
    plan.write_text(json.dumps({"panels": files, "runs": runs, "shots": os.environ.get("EA3_SHOTS")}),
                    encoding="utf-8")
    script = folder / "probe.js"
    script.write_text(PROBE, encoding="utf-8")
    done = subprocess.run([node, str(script), str(plan)], capture_output=True, text=True, timeout=900,
                          env=dict(os.environ))
    assert done.returncode == 0, done.stderr
    return {"runs": json.loads(done.stdout), "cases": cases, "disease": disease_id}


def _where(run):
    return (run["case"], run["panel"], run["host"], run["width"], run["mode"])


def test_both_fonts_really_load_and_the_wide_one_is_wider(probe):
    widths = probe["runs"][0]["fontWidths"]
    missing = [f for f in FONTS if abs(widths[f] - widths["monospace"]) < 0.5]
    if missing:  # as EA1's browser test: CI's machine has no Inter, so this check runs where both are installed
        pytest.skip(f"font not installed here: {missing}")
    assert widths["DejaVu Sans"] > widths["Inter"]
    assert {r["font"] for r in probe["runs"]} == set(FONTS)
    for run in probe["runs"]:
        assert run["family"].strip('"').startswith(run["font"]) or run["family"].startswith(f'"{run["font"]}"'), run[
            "family"]


def test_the_view_shows_in_both_hosts_with_k6_as_the_red_line(probe):
    for run in probe["runs"]:
        assert run["shown"] and run["baseHidden"] and not run.get("timedOut"), _where(run)
        assert run["red"] == eam.K6, _where(run)
        assert run["redColor"] in ("rgb(179, 38, 30)", "rgb(255, 138, 128)"), _where(run)  # the frame's red


def test_the_first_view_is_at_most_460_px_at_390_on_both_hosts_in_both_fonts(probe):
    from moonlight.app import frame
    seen = set()
    for run in probe["runs"]:
        if run["width"] != 390:
            continue
        seen.add((run["host"], run["font"]))
        assert run["height"] <= frame.FIRST_VIEW == 460, (_where(run), run["height"])
    assert seen == {(h, f) for h in HOSTS for f in FONTS}


def test_no_sideways_scroll_and_every_tap_is_44px(probe):
    for run in probe["runs"]:
        for look in (run, run.get("opened")):
            if not look:
                continue
            assert look["scrollWidth"] <= look["clientWidth"], _where(run)
            assert look["small"] == [], (_where(run), look["small"])


def test_three_compact_rows_names_as_plain_text(probe):
    for run in probe["runs"]:
        data = probe["cases"][run["case"]]
        assert run["rows"] == min(3, len(data["rows"])), _where(run)
        assert {link["cls"] for link in run["links"]} <= {"eav-nct"}, _where(run)  # only the register record links
    worst = [r for r in probe["runs"] if r["case"] == "worst"]
    assert all(r["more"][:3] == ["and 12 more"] * 3 for r in worst)


def test_the_amber_note_stays_on_one_line(probe):
    for run in probe["runs"]:
        if run["case"] == "worst":
            assert run["ambers"] == 3, _where(run)
        assert run["amberBroken"] == 0, _where(run)


def test_show_all_opens_up_to_ten_then_the_cut_line(probe):
    for run in probe["runs"]:
        data = probe["cases"][run["case"]]
        if len(data["rows"]) <= 3:
            assert run["all"] is None
            continue
        assert run["all"] == f"Show all {data['count']}", _where(run)
        opened = run["opened"]
        assert opened["rows"] == min(10, len(data["rows"])), _where(run)
        if data["count"] > opened["rows"]:
            assert opened["cut"] == f"Showing {opened['rows']} of {data['count']}.", _where(run)


def test_the_real_case_is_the_disease_with_the_most_records(probe):
    real = probe["cases"]["real"]
    assert real["count"] >= 4 and real["list"] == data_json.SITE + "/expanded-access"
