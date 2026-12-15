"""Ticket APP5. The medicine panel on APP1's frame (moonlight/app/panels/medicine.py), for moonlight_get_medicine,
behind MCP_APP_ENABLED (off by default).

The ticket's example, as tests:
    - albuterol: name, type line "Small molecule", DR1's drawing with M11 as its title, three count tiles, the red
      boxed-warning line with the label link named DailyMed, and its approved diseases;
    - adalimumab: an antibody, so no drawing (and no gap where it would be), and its boxed warning;
    - abatacept: no drawing and no boxed warning;
    - the panel's data is in _meta only: the text answer is the tool's own, byte for byte;
    - in a real browser at 320, 390 and 768 px, light and dark: no sideways scroll, the first view at most 460 px
      tall at 390, every link at least 44 px tall, the label link opens only through the host.

No network: the small site of tests/med3/helper.py, mcp's in-process Client, and a browser that answers every
request itself.
"""

import json
import os
import pathlib
import subprocess
import sys

import anyio
import pytest
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, data_json, drawings, mcp_server, medicine_page  # noqa: E402
from test_mcp_shape_view_shape2 import built, clean, exact, serve  # noqa: E402,F401
from test_app_frame_app1 import _node, first_view_limit  # noqa: E402

pytestmark = helper.MARKS

SETTING = "MCP_APP_ENABLED"
TOOL = "moonlight_get_medicine"
URI = "ui://moonlight/app/medicine-3.html"
KEY = "moonlight/app"
WIDTHS = (320, 390, 768)
# Three medicines of the small site, one for each shape of the panel.
DRAWN = "albuterol"  # a small molecule with a drawing and a boxed warning
ANTIBODY = "adalimumab"  # no drawing (a protein medicine), a boxed warning
PLAIN = "abatacept"  # no drawing, no boxed warning
NAMES = (DRAWN, ANTIBODY, PLAIN, "not-a-medicine-app5")


def panel_module():
    from moonlight.app import frame
    from moonlight.app.panels import medicine
    return frame, medicine


def seen(made, names=NAMES, uris=()):
    async def go():
        async with Client(made) as client:
            out = {"tools": [json.loads(exact(t)) for t in (await client.list_tools()).tools]}
            try:
                out["resources"] = json.loads(exact(await client.list_resources()))
            except Exception as err:
                out["resources"] = ["error", type(err).__name__]
            out["read"] = {uri: json.loads(exact(await client.read_resource(uri))) for uri in uris}
            out["calls"] = {name: json.loads(exact(await client.call_tool(TOOL, {"name": name}))) for name in names}
            return out
    return anyio.run(go)


def site(built, clean, app_on):
    serve(built, clean)
    if app_on:
        clean.setenv(SETTING, "1")
    else:
        clean.delenv(SETTING, raising=False)


@pytest.fixture
def both(built, clean):
    """The server as a client sees it with the switch off, then on."""
    site(built, clean, app_on=False)
    off = seen(mcp_server.build())
    clean.setenv(SETTING, "1")
    on = seen(mcp_server.build(), uris=(URI,))
    return off, on


def without_meta(result):
    return {k: v for k, v in result.items() if k != "_meta"}


def row_of(slug):
    return api._medicines.by_slug(slug)


# ---------------------------------------------------------------- the switch
def test_switch_off_the_medicine_tool_is_as_without_the_hook(built, clean):
    from moonlight.app import hook
    site(built, clean, app_on=False)
    off = seen(mcp_server.build())
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(hook, "attach", lambda made: None)
        assert seen(mcp_server.build()) == off
    assert URI not in json.dumps(off) and KEY not in json.dumps(off)


# ---------------------------------------------------------------- switch on, as a client sees it
def test_switch_on_the_tool_names_the_panel_and_the_panel_is_served(both):
    frame, medicine = panel_module()
    off, on = both
    (before,) = [t for t in off["tools"] if t["name"] == TOOL]
    (after,) = [t for t in on["tools"] if t["name"] == TOOL]
    assert after["_meta"]["ui"]["resourceUri"] == URI and after["_meta"]["ui/resourceUri"] == URI
    assert without_meta(after) == without_meta(before)
    listed = {r["uri"]: r for r in on["resources"]["resources"]}
    assert listed[URI]["mimeType"] == "text/html;profile=mcp-app"
    assert listed[URI]["_meta"]["ui"]["csp"] == {}  # the panel reaches no origin
    read = on["read"][URI]["contents"][0]
    assert read["text"] == frame.html_text(medicine.PANEL)
    assert medicine.PANEL.tool == TOOL and medicine.PANEL.uri == URI


def test_switch_on_every_text_answer_is_unchanged_byte_for_byte(both):
    off, on = both
    for name in NAMES:
        assert without_meta(on["calls"][name]) == without_meta(off["calls"][name]), name
    assert "_meta" not in on["calls"]["not-a-medicine-app5"] or KEY not in on["calls"]["not-a-medicine-app5"]["_meta"]
    for name in (DRAWN, ANTIBODY, PLAIN):
        meta = on["calls"][name]["_meta"]
        assert meta["ui"] == {"resourceUri": URI}
        assert KEY in meta
        # the panel's data is in _meta only, never in what the model reads
        assert "drawing" not in json.dumps(on["calls"][name]["structuredContent"])


# ---------------------------------------------------------------- the ticket's example
def panel_data(on, name):
    return on["calls"][name]["_meta"][KEY]


def test_albuterol_name_type_drawing_tiles_warning_and_approved_diseases(both):
    frame, medicine = panel_module()
    _off, on = both
    answer = on["calls"][DRAWN]["structuredContent"]
    data = panel_data(on, DRAWN)
    shown = data["panel"]
    row = row_of(DRAWN)
    assert data["page"] == answer["url"] == data_json.SITE + "/medicine/" + DRAWN
    assert shown["name"] == answer["name"]
    assert shown["type"] == "Small molecule" == row["extra"]["drug_type"]
    # DR1's drawing, its title the alt words of drawing_words.json (M11)
    alt = drawings.WORDS["title"]["text"].format(name=answer["name"])
    assert alt == f"Drawing of the {answer['name']} molecule"
    assert shown["drawing"].startswith("<svg") and f"<title>{alt}</title>" in shown["drawing"]
    assert "data-mol" not in shown["drawing"] and "style=" not in shown["drawing"]
    # three tiles: the page's words, the answer's counts
    counts = answer["counts"]
    assert [t["n"] for t in shown["tiles"]] == [counts["approved"]["n"], counts["in_trials"]["n"],
                                                 counts["proteins"]["n"]]
    words = [(medicine_page.M1, medicine_page.W52), (medicine_page.M2, medicine_page.W53),
             (medicine_page.M3, medicine_page.W54)]
    assert [t["label"] for t in shown["tiles"]] == [one if t["n"] == 1 else many
                                                    for t, (one, many) in zip(shown["tiles"], words)]
    # the boxed warning: the answer's own line, the official label's link, named DailyMed
    assert answer["boxed_warning"] == medicine_page.BOXED_WARNING_LINE
    assert shown["warning"] == {"line": medicine_page.BOXED_WARNING_LINE,
                                "url": row["extra"]["boxed_warning_source"], "link": "DailyMed"}
    assert shown["warning"]["url"].startswith("https://dailymed.nlm.nih.gov/")
    # approved diseases: the answer's Approved rows in the main box, in the answer's order
    rows = [r for r in answer["tabs"]["approved"]["rows"] if r["box"] == "main"]
    assert rows and shown["approved"] == [{"name": r["name"], "url": r["url"]} for r in rows]
    assert set(data) == {"page", "panel"}  # ticket APP9: no follow-up


def test_an_antibody_has_no_drawing_and_keeps_its_warning(both):
    _off, on = both
    shown = panel_data(on, ANTIBODY)["panel"]
    assert shown["type"] == "Antibody"
    assert shown["drawing"] is None
    assert shown["warning"]["link"] == "DailyMed" and shown["warning"]["line"] == medicine_page.BOXED_WARNING_LINE
    assert len(shown["tiles"]) == 3


def test_a_medicine_with_no_warning_has_no_warning_line(both):
    _off, on = both
    answer = on["calls"][PLAIN]["structuredContent"]
    shown = panel_data(on, PLAIN)["panel"]
    assert answer["boxed_warning"] is None and shown["warning"] is None
    assert shown["drawing"] is None and shown["type"] == "Protein"


def test_no_match_and_errors_have_no_panel():
    _frame, medicine = panel_module()
    assert medicine.data({"error": "no_match"}) is None
    assert medicine.data({"kind": "medicine", "url": "https://example.com/medicine/x", "name": "x"}) is None
    assert medicine.data({"kind": "disease", "url": data_json.SITE + "/disease/x", "name": "x"}) is None


def test_unknown_type_shows_no_type_line():
    _frame, medicine = panel_module()
    for kind in ("Unknown", None, "", "  "):
        assert medicine.type_line({"extra": {"drug_type": kind}}) is None
    assert medicine.type_line({"extra": {"drug_type": "Oligonucleotide"}}) == "Oligonucleotide"


def test_a_label_link_that_is_not_dailymed_is_named_source_record():
    _frame, medicine = panel_module()
    line = medicine_page.BOXED_WARNING_LINE
    answer = {"boxed_warning": line}
    other = {"extra": {"boxed_warning_source": "https://www.accessdata.fda.gov/label.pdf"}}
    assert medicine.warning(answer, other)["link"] == medicine_page.SOURCE_RECORD
    # never a warning line without the link it points to
    assert medicine.warning(answer, {"extra": {"boxed_warning_source": None}}) is None
    assert medicine.warning({"boxed_warning": None}, other) is None


def test_a_list_cut_short_says_so_and_a_later_part_shows_no_list():
    _frame, medicine = panel_module()
    rows = [{"name": f"D{i}", "url": data_json.SITE + f"/disease/d{i}", "box": "main"} for i in range(3)]
    rows.append({"name": "Wide", "url": None, "box": "wider_group"})
    page = data_json.SITE + "/medicine/x"
    answer = {"url": page, "counts": {"approved": {"n": 5}}, "tabs": {"approved": {"cursor": "0", "rows": rows}}}
    shown, more = medicine.approved(answer)
    assert [r["name"] for r in shown] == ["D0", "D1", "D2"]
    # ticket APP9: the count the Show all button names; the footer's See the full page opens the page itself
    assert more == {"n": 5}
    assert medicine.approved(dict(answer, counts={"approved": {"n": 3}}))[1] is None  # not cut short: no line
    answer["tabs"]["approved"]["cursor"] = "25"
    assert medicine.approved(answer) == ([], None)


APPROVED_HEADING = "Diseases it is approved for"


def test_the_words_file_is_app5_s_and_signed():
    """Ticket APP9: the approved list's heading is "Diseases it is approved for", signed by Shreshth 15 Dec 2026;
    the long safety line stays in the tool's text answer, not on the panel."""
    frame, medicine = panel_module()
    data = json.loads((frame.WORDS_DIR / "medicine.json").read_text(encoding="utf-8"))
    assert data["ticket"] == "APP5" and data["signed"] is True
    assert all(w["signed"] is True for w in data["words"])
    assert [w["key"] for w in data["words"]] == ["label_link", "approved_heading"]
    assert medicine.WORDS["approved_heading"] == APPROVED_HEADING
    text = frame.html_text(medicine.PANEL)
    assert f'<h2 class="md-h" id="md-h">{APPROVED_HEADING}</h2>' in text  # a heading, never folded


# ---------------------------------------------------------------- in a real browser
PROBE = r"""
const {chromium}=require("playwright");
const fs=require("fs");
const plan=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const panel=fs.readFileSync(plan.panel,"utf8");
const HOST=`<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0}
iframe{display:block;border:0;width:100vw;height:2000px}</style></head><body><iframe id="f" src="/panel.html"></iframe>
<script>
const run=JSON.parse(decodeURIComponent(location.hash.slice(1)));
const f=document.getElementById("f");window.__opened=[];
const send=(m)=>f.contentWindow.postMessage(Object.assign({jsonrpc:"2.0"},m),"*");
addEventListener("message",(e)=>{const m=e.data;if(!m||m.jsonrpc!=="2.0"||e.source!==f.contentWindow)return;
  if(m.method==="ui/initialize")send({id:m.id,result:{protocolVersion:"2026-01-26",hostInfo:{name:"probe",version:"1"},
    hostCapabilities:{openLinks:{}},hostContext:{theme:run.mode}}});
  else if(m.method==="ui/notifications/initialized")send({method:"ui/notifications/tool-result",params:run.result});
  else if(m.method==="ui/open-link"){window.__opened.push(m.params.url);send({id:m.id,result:{}})}
  else if(m.id!==undefined)send({id:m.id,result:{}})});
</script></body></html>`;
(async()=>{
  const browser=await chromium.launch();const out=[];
  for(const run of plan.runs){
    const ctx=await browser.newContext({viewport:{width:run.width,height:900}});
    const page=await ctx.newPage();const outside=[];
    await page.route("**/*",(r)=>{const u=r.request().url();
      if(u.startsWith("http://app.test/panel.html"))return r.fulfill({contentType:"text/html",body:panel});
      if(u.startsWith("http://app.test/"))return r.fulfill({contentType:"text/html",body:HOST});
      outside.push(u);return r.abort()});
    await page.goto("http://app.test/host.html#"+encodeURIComponent(JSON.stringify(run)));
    const frame=page.frames().find((fr)=>fr.url().endsWith("/panel.html"));
    await frame.waitForSelector("#mf-body:not([hidden])",{timeout:20000});
    await page.waitForTimeout(300);
    const measure=()=>frame.evaluate(()=>{
      const box=(el)=>{const r=el.getBoundingClientRect();return {t:r.top,b:r.bottom,h:r.height,w:r.width,l:r.left,r:r.right}};
      const vis=(el)=>{const r=el.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(el).visibility!=="hidden"};
      const d=document.documentElement,q=(s)=>document.querySelector(s);
      const svg=q("#md-pic svg");
      return {theme:d.dataset.theme,scrollW:d.scrollWidth,clientW:d.clientWidth,
        height:Math.ceil(q("#mf").getBoundingClientRect().height),
        heading:q("#md-name").textContent,type:q("#md-type").hidden?null:q("#md-type").textContent,
        pic:!q("#md-pic").hidden,picBox:box(q("#md-pic")),alt:svg?svg.querySelector("title").textContent:null,
        idBox:box(q(".md-id")),topBox:box(q(".md-top")),
        tiles:[...document.querySelectorAll(".md-tile")].map((t)=>t.textContent),
        warn:!q("#md-warn").hidden,warnText:q("#md-warn").textContent,warnColor:getComputedStyle(q("#md-warn")).color,
        list:!q("#md-list").hidden,rows:[...document.querySelectorAll("#md-rows li")].map((li)=>li.textContent),
        links:[...document.querySelectorAll("a")].filter(vis).map((a)=>({id:a.id,text:a.textContent,...box(a)}))}});
    const m=await measure();
    m.allText=await frame.evaluate(()=>{const b=document.getElementById("md-all");return b.hidden?"":b.textContent});
    m.listHead=await frame.evaluate(()=>{const h=document.getElementById("md-h");const r=h.getBoundingClientRect();
      return {text:h.textContent,h:r.height,w:r.width}});
    if(m.list&&m.allText){await frame.click("#md-all");await page.waitForTimeout(100);
      const open=await measure();m.openLinks=open.links;m.scrollWOpen=open.scrollW;m.openRows=open.rows;
      m.openCut=await frame.evaluate(()=>[...document.querySelectorAll("#md-more .mf-cut")].map((e)=>e.textContent))}
    else{m.openLinks=m.links;m.scrollWOpen=m.scrollW}
    if(m.warn){await frame.click("#md-warn-link");await page.waitForTimeout(100)}
    m.frameUrl=frame.url();m.opened=await page.evaluate(()=>window.__opened);m.outside=outside;
    out.push(Object.assign({width:run.width,mode:run.mode,name:run.name},m));
    await ctx.close()}
  await browser.close();process.stdout.write(JSON.stringify(out));
})().catch((e)=>{console.error(e&&e.stack||e);process.exit(1)});
"""


@pytest.fixture(scope="module")
def probe(built, tmp_path_factory):
    node = _node()
    folder = tmp_path_factory.mktemp("app5")
    with pytest.MonkeyPatch.context() as mp:
        import src2_restore
        with src2_restore.main_sources():
            try:
                serve(built, mp)
                mp.setenv(SETTING, "1")
                frame, medicine = panel_module()
                found = seen(mcp_server.build(), names=(DRAWN, ANTIBODY, PLAIN))
                html_text = frame.html_text(medicine.PANEL)
            finally:
                import test_mcp_server_ag3 as ag3
                ag3.ot_copy.forget()
                mcp_server.forget()
                api.forget_answers()
    mcp_server.refresh()
    (folder / "panel.html").write_text(html_text, encoding="utf-8")
    runs = [{"name": name, "width": width, "mode": mode, "result": found["calls"][name]}
            for name in (DRAWN, ANTIBODY, PLAIN) for width in WIDTHS for mode in ("light", "dark")]
    plan = folder / "plan.json"
    plan.write_text(json.dumps({"panel": str(folder / "panel.html"), "runs": runs}), encoding="utf-8")
    script = folder / "probe.js"
    script.write_text(PROBE, encoding="utf-8")
    done = subprocess.run([node, str(script), str(plan)], capture_output=True, text=True,
                          cwd=str(pathlib.Path(__file__).resolve().parent.parent), timeout=280, env=dict(os.environ))
    assert done.returncode == 0, done.stderr
    return {"runs": json.loads(done.stdout), "calls": found["calls"]}


RED = {"light": "rgb(179, 38, 30)", "dark": "rgb(255, 138, 128)"}


def _runs(probe, name=None):
    return [r for r in probe["runs"] if name is None or r["name"] == name]


def test_browser_shows_the_name_type_tiles_and_list(probe):
    for run in _runs(probe):
        answer = probe["calls"][run["name"]]["structuredContent"]
        assert run["theme"] == run["mode"]
        assert run["heading"] == answer["name"]
        assert len(run["tiles"]) == 3
        assert run["list"] is True and run["rows"]


def test_browser_the_drawing_and_its_alt(probe):
    for run in _runs(probe, DRAWN):
        name = probe["calls"][DRAWN]["structuredContent"]["name"]
        assert run["type"] == "Small molecule"
        assert run["pic"] is True and run["alt"] == f"Drawing of the {name} molecule"


def test_browser_no_drawing_no_gap(probe):
    for run in _runs(probe, ANTIBODY) + _runs(probe, PLAIN):
        assert run["pic"] is False and run["alt"] is None
        assert abs(run["idBox"]["w"] - run["topBox"]["w"]) < 1, (run["name"], run["width"])


def test_browser_the_boxed_warning_is_red_with_its_dailymed_link(probe):
    for run in _runs(probe, DRAWN) + _runs(probe, ANTIBODY):
        assert run["warn"] is True
        assert run["warnText"] == medicine_page.BOXED_WARNING_LINE + " DailyMed"
        assert run["warnColor"] == RED[run["mode"]]
        url = probe["calls"][run["name"]]["_meta"][KEY]["panel"]["warning"]["url"]
        assert run["opened"] == [url] and run["frameUrl"].endswith("/panel.html")
    for run in _runs(probe, PLAIN):
        assert run["warn"] is False and run["opened"] == []


def test_browser_no_sideways_scroll(probe):
    for run in _runs(probe):
        assert run["scrollW"] <= run["clientW"], (run["name"], run["width"], run["mode"])
        assert run["scrollWOpen"] <= run["clientW"], (run["name"], run["width"], run["mode"])


def test_browser_first_view_at_most_460_at_390(probe):
    for run in [r for r in _runs(probe) if r["width"] == 390]:
        assert run["height"] <= first_view_limit(), (run["name"], run["mode"], run["height"])


def test_browser_every_link_is_a_44px_tap(probe):
    for run in _runs(probe):
        for link in run["links"] + run["openLinks"]:
            assert link["h"] >= 44, (run["name"], run["width"], run["mode"], link)


def test_browser_the_approved_list_is_a_heading_three_links_then_show_all(probe):
    """Ticket APP9: under "Diseases it is approved for" (a heading, never folded, on a phone too), up to 3 disease
    links, then "Show all {n}" (n the medicine's approved count), which opens up to 10, then the cut line."""
    for run in _runs(probe):
        meta = probe["calls"][run["name"]]["_meta"][KEY]["panel"]
        rows = [r["name"] for r in meta["approved"]]
        n = meta["more"]["n"] if meta["more"] else len(rows)
        assert run["listHead"]["text"] == APPROVED_HEADING and run["listHead"]["h"] > 0, (run["name"], run["width"])
        assert run["rows"] == rows[:3], (run["name"], run["width"])
        if n > 3:
            assert run["allText"] == f"Show all {n:,}"
            assert run["openRows"] == rows[:10]
            if n > len(run["openRows"]):
                assert run["openCut"] == [f"Showing {len(run['openRows'])} of {n:,}."]
        else:
            assert run["allText"] == ""


def test_browser_nothing_is_loaded_from_outside(probe):
    for run in _runs(probe):
        assert run["outside"] == []
