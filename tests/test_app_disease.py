"""Ticket APP4 (layout: ticket APP9). The disease panel on the APP1 frame, for moonlight_get_disease (behind
MCP_APP_ENABLED).

Behaviour:
    - switch on: moonlight_get_disease names the panel (ui://moonlight/app/disease-5.html, no outside origin), and
      every answer's content and structuredContent are the same bytes as with the switch off; the panel's data is in
      _meta only;
    - the data is the same whatever section or limit the call asked for: the first 10 rows of Approved and of In
      trials, with their red and grey lines and sources, read from the tool's own route at detail=full, and the
      counts; New clues is its count only (no rows, so no live call); the section picks the open tab;
    - every word is the page's own (disease_page.py, web/index.html) but the two in words/disease.json, signed;
    - Barth syndrome (no approved medicine) gets the page's own empty state;
    - in a real browser (Playwright, a small host page that speaks the MCP Apps protocol) at 320, 390 and 768 px,
      light and dark: three tabs with the page's counts, 5 rows, "Show all {n}" shows up to 10 and then "Showing
      {k} of {n}." (APP9), no meaning line, the red mistake line in red, "1 new clue" in the singular, the footer's
      "See the full page" following the open tab, no sideways scroll, the first view at most 460 px tall at 390,
      every link at least 44 px tall and opened only through the host.

No network: the small site of tests/med3/helper.py with every outside request refused, mcp's in-process Client,
the TRIALSYN1 pages file for Barth syndrome, and a browser that answers every request itself.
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

from moonlight import api, data_json, disease_page, engine, mcp_server, medicine_page  # noqa: E402
from test_mcp_shape_view_shape2 import built, clean, exact, serve  # noqa: E402,F401
from test_app_frame_app1 import _node, first_view_limit  # noqa: E402

pytestmark = helper.MARKS

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
SETTING = "MCP_APP_ENABLED"
TOOL = "moonlight_get_disease"
WIDTHS = (320, 390, 768)
BARTH_PAGES = HERE / "fixtures" / "trialsyn1" / "two_pages.sqlite"
BIG = "acute-myeloid-leukemia"  # 18 approved (25 rows with its boxes), 431 in trials, 20 new clues
EMPTY_WITH_BOX = "heritable-pulmonary-arterial-hypertension"  # nothing approved, 13 rows for a wider group
ONE_CLUE = "cystic-fibrosis"  # exactly 1 new clue


def modules():
    from moonlight.app import frame, panels
    from moonlight.app.panels import disease
    return frame, panels, disease


def site(built, clean, on):
    serve(built, clean)
    if on:
        clean.setenv(SETTING, "1")
    else:
        clean.delenv(SETTING, raising=False)


# Each call: (name, arguments). The same disease asked every way the tool takes.
CALLS = [
    ("plain", {"name_or_id": BIG}),
    ("limit 1", {"name_or_id": BIG, "limit": 1}),
    ("limit 200", {"name_or_id": BIG, "limit": 200}),
    ("approved from 3", {"name_or_id": BIG, "section": "approved", "cursor": "3", "limit": 2}),
    ("in trials", {"name_or_id": BIG, "section": "in_trials", "limit": 1}),
    ("full", {"name_or_id": BIG, "detail": "full", "limit": 4}),
    ("by name", {"name_or_id": "Acute myeloid leukemia"}),
    ("empty", {"name_or_id": EMPTY_WITH_BOX}),
    ("one clue", {"name_or_id": ONE_CLUE}),
    ("no match", {"name_or_id": "NOT-A-DISEASE-APP4"}),
    ("bad limit", {"name_or_id": BIG, "limit": 0}),
]


def seen(made):
    async def go():
        async with Client(made) as client:
            tools = [json.loads(exact(t)) for t in (await client.list_tools()).tools]
            try:
                resources = json.loads(exact(await client.list_resources()))
            except Exception as err:
                resources = ["error", type(err).__name__]
            calls = {name: json.loads(exact(await client.call_tool(TOOL, args))) for name, args in CALLS}
            return {"tools": tools, "resources": resources, "calls": calls}
    return anyio.run(go)


def read(made, uri):
    async def go():
        async with Client(made) as client:
            return json.loads(exact(await client.read_resource(uri)))
    return anyio.run(go)


def text_part(result):
    return {k: v for k, v in result.items() if k != "_meta"}


# ---------------------------------------------------------------- the panel's file and words
def test_the_panel_is_found_by_scanning_and_reaches_nothing():
    frame, panels, disease = modules()
    assert "disease" in panels.names()
    assert disease.PANEL in panels.all_panels()
    assert disease.PANEL.tool == TOOL == disease.TOOL
    assert disease.PANEL.uri == "ui://moonlight/app/disease-5.html"
    assert disease.PANEL.csp == {}
    assert disease.PANEL.words == "disease.json"
    assert "const PANEL=" in disease.PANEL.script


def test_the_words_file_is_signed_and_in_words1():
    """Ticket APP6: signed by Shreshth on 14 Dec 2026; APP9: the link and follow-up words are gone."""
    data = json.loads((ROOT / "moonlight" / "app" / "words" / "disease.json").read_text(encoding="utf-8"))
    assert data["ticket"] == "APP4" and data["signed"] is True
    assert [w["key"] for w in data["words"]] == ["new_clues_one", "new_clues_many"]
    assert all(w["signed"] is True for w in data["words"])
    assert "app/words/disease.json" in (HERE / "test_words_words1.py").read_text(encoding="utf-8")


def test_the_page_s_own_words_are_reused_not_retyped():
    frame, _panels, disease = modules()
    w = disease.SCRIPT_WORDS
    assert w["tabs"] == {"approved": "Approved", "in_trials": "In trials", "new_clues": "New clues"}
    assert w["tabs"] == {k: disease_page.TAB_NAMES[p] for k, p in disease.TABS}
    assert w["approved_empty"] == disease_page.APPROVED_EMPTY  # Barth syndrome's empty state
    assert w["boxes"]["looks_like_a_mistake"] == disease_page.WRONG_TITLE
    assert w["sources"] == frame.WORDS["sources"] == "Sources"
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    lines = [part.split("</p>", 1)[0] for part in page.split('<p class="tab-words">')[1:]]
    assert any(line.startswith(w["clues"] + " ") for line in lines)  # the New clues tab's own line, its first
    # sentence only (APP9)
    assert w["clues"] == "Approved for another disease, with no recorded link to this one."
    assert w["clues_one"] == "1 new clue" and w["clues_many"] == "{n} new clues"
    assert w["show_all"] == medicine_page.SHOW_ALL == "Show all {n}"
    text = frame.html_text(disease.PANEL)
    for key in ("approved_empty", "clues"):
        assert json.dumps(w[key]) in text, key
    # APP9: no meaning line, no order note, no In trials words, no link to the clues, no safety line
    for gone in (disease_page.APPROVED_WORDS, disease_page.ORDER_NOTE, disease_page.TRIALS_WORDS,
                 disease_page.NOT_STUDIED, "Read them on the full page", data_json.SAFETY_LINE):
        assert json.dumps(gone)[1:-1] not in text, gone
    assert disease.FIRST == 5 and disease.ROWS == 10
    assert disease.COUNTED == {"approved": ["main"],
                               "in_trials": ["main", "more_in_trials", "new_in_trials", "ctgov_only"]}


def test_the_red_mistake_line_is_the_card_s_own_red_line():
    """The red line a row carries is the .json row's "red": the card's warning, as disease_page draws it in red
    (engine.WRONG_WARNING, a doctor's word, or its hand-list words). The panel draws it in red."""
    _frame, _panels, disease = modules()
    assert "red" in disease.ROW_KEYS and "grey" in disease.ROW_KEYS and "sources" in disease.ROW_KEYS
    assert ".dp-red{" in disease.CSS and "color:var(--red)" in disease.CSS.split(".dp-red{", 1)[1].split("}", 1)[0]


# ---------------------------------------------------------------- the server
def test_switch_on_names_the_panel_and_every_answer_s_text_is_unchanged(built, clean):
    frame, _panels, disease = modules()
    site(built, clean, on=False)
    off = seen(mcp_server.build())
    clean.setenv(SETTING, "1")
    made = mcp_server.build()
    on = seen(made)

    tool_on = next(t for t in on["tools"] if t["name"] == TOOL)
    tool_off = next(t for t in off["tools"] if t["name"] == TOOL)
    assert tool_on["_meta"]["ui"]["resourceUri"] == disease.URI and tool_on["_meta"]["ui/resourceUri"] == disease.URI
    assert {k: v for k, v in tool_on.items() if k != "_meta"} == {k: v for k, v in tool_off.items() if k != "_meta"}

    listed = {r["uri"]: r for r in on["resources"]["resources"]}
    assert listed[disease.URI]["mimeType"] == "text/html;profile=mcp-app"
    assert listed[disease.URI]["_meta"]["ui"]["csp"] == {}
    got = read(made, disease.URI)["contents"][0]
    assert got["text"] == frame.html_text(disease.PANEL)

    for name, _args in CALLS:
        assert text_part(on["calls"][name]) == text_part(off["calls"][name]), name  # byte for byte
        assert "_meta" not in off["calls"][name] or frame.DATA_KEY not in off["calls"][name]["_meta"]
    for name in ("no match", "bad limit"):
        assert on["calls"][name] == off["calls"][name], name  # no panel data on an error answer


def test_the_data_is_the_same_whatever_section_or_limit_only_the_open_tab_follows(built, clean):
    frame, _panels, disease = modules()
    site(built, clean, on=True)
    on = seen(mcp_server.build())
    panels_of = {name: on["calls"][name]["_meta"][frame.DATA_KEY]
                 for name in ("plain", "limit 1", "limit 200", "approved from 3", "in trials", "full", "by name")}
    first = panels_of["plain"]
    assert first["page"] == data_json.SITE + "/disease/" + BIG
    for name, got in panels_of.items():
        assert on["calls"][name]["_meta"]["ui"] == {"resourceUri": disease.URI}
        same = {k: v for k, v in got["panel"].items() if k != "open"}
        assert same == {k: v for k, v in first["panel"].items() if k != "open"}, name
        assert set(got) == {"page", "panel"}  # APP9: no sources, no follow-up
    assert panels_of["in trials"]["panel"]["open"] == "in_trials"
    for name in ("plain", "limit 1", "approved from 3", "full", "by name"):
        assert panels_of[name]["panel"]["open"] == "approved", name


def test_the_rows_are_the_route_s_own_first_10_with_red_and_grey_lines_and_sources(built, clean):
    _frame, _panels, disease = modules()
    site(built, clean, on=True)
    answer = mcp_server.disease_answer(BIG)
    got = disease.data(answer)
    for key, section in (("approved", "approved"), ("in_trials", "in_trials")):
        full = json.loads(api.disease_json(BIG, section, "full", "", 200, box_count=True).body)["tabs"][section]
        tab = got[key]
        assert tab["total"] == full["rows_total"] and tab["total"] > 10
        assert len(tab["rows"]) == 10
        for mine, theirs in zip(tab["rows"], full["rows"][:10]):
            assert mine["name"] == theirs["name"]
            assert mine.get("red") == theirs.get("red")
            assert mine.get("grey", []) == (theirs.get("grey") or [])
            assert mine.get("sources", []) == (theirs.get("sources") or [])
            assert mine["box"] == theirs["box"]
            assert mine.get("url") == theirs.get("url")
    counts = answer["counts"]
    assert got["approved"]["main"] == counts["approved"]["n"] == 18
    assert got["in_trials"]["count"] == counts["in_trials"]["n"]
    assert got["new_clues"] == {"count": counts["new_clues"]["n"],
                                "page": data_json.SITE + "/disease/" + BIG + "?tab=clues"}  # its count only
    assert got["approved"]["empty"] is False and got["approved"]["counted"] == ["main"]
    assert "years" not in got["approved"]  # APP9: no order note, so no years
    assert got["in_trials"]["page"] == data_json.SITE + "/disease/" + BIG + "?tab=trials"


def test_a_red_row_keeps_its_red_line(built, clean):
    """No disease of the small site has a red card, so one is given one: its red line reaches the panel as is."""
    _frame, _panels, disease = modules()
    site(built, clean, on=True)
    real = disease._tab

    def with_red(slug, section):
        tab = real(slug, section)
        if section == "approved":
            tab["tabs"]["approved"]["rows"][1]["red"] = engine.WRONG_WARNING
        return tab
    clean.setattr(disease, "_tab", with_red)
    got = disease.data(mcp_server.disease_answer(BIG))
    assert got["approved"]["rows"][1]["red"] == engine.WRONG_WARNING
    assert "red" not in got["approved"]["rows"][0]


def test_no_new_clue_is_ever_asked_for(built, clean):
    """The panel never asks for the New clues rows (a live Open Targets call on the page's /api/clues)."""
    _frame, _panels, disease = modules()
    site(built, clean, on=True)
    asked = []
    real = api.disease_json

    def spy(slug, section="", *rest, **more):
        asked.append(section)
        return real(slug, section, *rest, **more)
    clean.setattr(api, "disease_json", spy)
    assert disease.data({"kind": "disease", "url": data_json.SITE + "/disease/" + BIG}) is not None
    assert asked == ["approved", "in_trials"]


def test_an_error_answer_or_another_kind_has_no_panel_data(built, clean):
    _frame, _panels, disease = modules()
    site(built, clean, on=True)
    assert disease.data({"error": "no_match"}) is None
    assert disease.data({"kind": "medicine", "url": data_json.SITE + "/medicine/x"}) is None
    assert disease.data({"kind": "disease", "url": "https://example.com/disease/" + BIG}) is None
    assert disease.data({"kind": "disease", "url": data_json.SITE + "/disease/not-a-page-app4"}) is None


def test_barth_syndrome_gets_the_page_s_empty_state(monkeypatch):
    _frame, _panels, disease = modules()
    monkeypatch.setenv(data_json.SETTING, "1")
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(BARTH_PAGES))
    got = disease.data({"kind": "disease", "url": data_json.SITE + "/disease/barth-syndrome",
                        "name": "Barth syndrome"})
    assert got["approved"]["main"] == 0 and got["approved"]["empty"] is True
    assert [r["box"] for r in got["approved"]["rows"]] == ["wider_group"]  # under the page's own box title
    assert got["in_trials"]["count"] == 1
    assert "follow_up" not in got


# ---------------------------------------------------------------- in a real browser
PROBE = r"""
const {chromium}=require("playwright");
const fs=require("fs");
const plan=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const panel=fs.readFileSync(plan.panel,"utf8");
const HOST=`<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0}
iframe{display:block;border:0;width:100vw;height:2600px}</style></head><body><iframe id="f" src="/panel.html"></iframe>
<script>
const run=JSON.parse(decodeURIComponent(location.hash.slice(1)));
const f=document.getElementById("f");window.__opened=[];window.__messages=[];
const send=(m)=>f.contentWindow.postMessage(Object.assign({jsonrpc:"2.0"},m),"*");
addEventListener("message",(e)=>{const m=e.data;if(!m||m.jsonrpc!=="2.0"||e.source!==f.contentWindow)return;
  if(m.method==="ui/initialize")send({id:m.id,result:{protocolVersion:"2026-01-26",hostInfo:{name:"probe",version:"1"},
    hostCapabilities:{openLinks:{}},hostContext:{theme:run.mode}}});
  else if(m.method==="ui/notifications/initialized")send({method:"ui/notifications/tool-result",params:run.result});
  else if(m.method==="ui/open-link"){window.__opened.push(m.params.url);send({id:m.id,result:{}})}
  else if(m.id!==undefined)send({id:m.id,result:{}})});
</script></body></html>`;
async function look(frame){
  return frame.evaluate(()=>{
    const vis=(el)=>{const r=el.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(el).visibility!=="hidden"};
    const open=[...document.querySelectorAll(".dp-panel")].find((p)=>!p.hidden);
    const d=document.documentElement;
    return {theme:d.dataset.theme,scrollW:d.scrollWidth,clientW:d.clientWidth,
      height:Math.ceil(document.getElementById("mf").getBoundingClientRect().height),
      tabs:[...document.querySelectorAll(".dp-tab")].map((t)=>({text:t.textContent,on:t.getAttribute("aria-selected"),
        h:t.getBoundingClientRect().height})),
      open:open?open.id:null,
      rows:open?[...open.querySelectorAll(".dp-row")].map((r)=>r.querySelector(".dp-name").textContent):[],
      boxes:open?[...open.querySelectorAll(".dp-box")].map((b)=>b.textContent):[],
      words:open?[...open.querySelectorAll(".dp-words")].map((p)=>p.textContent):[],
      grey:open?[...open.querySelectorAll(".dp-grey")].filter(vis).map((p)=>p.textContent):[],
      srcLinks:open?[...open.querySelectorAll("a.dp-src")].filter(vis).map((a)=>({text:a.textContent,url:a.getAttribute("data-url")})):[],
      more:open?[...open.querySelectorAll(".dp-more")].map((b)=>({text:b.textContent,on:b.getAttribute("aria-expanded"),
        h:b.getBoundingClientRect().height})):[],
      empty:open?[...open.querySelectorAll(".dp-empty")].map((p)=>p.textContent):[],
      count:open&&open.querySelector(".dp-count")?open.querySelector(".dp-count").textContent:null,
      all:open&&open.querySelector(".dp-all")?{text:open.querySelector(".dp-all").textContent,
        h:open.querySelector(".dp-all").getBoundingClientRect().height}:null,
      rowLinks:open?[...open.querySelectorAll("a.mf-row")].map((a)=>({text:a.textContent,url:a.getAttribute("data-url")})):[],
      page:document.getElementById("mf-page").getAttribute("data-url"),
      cut:open?[...open.querySelectorAll(".mf-cut")].map((p)=>p.textContent):[],
      red:[...document.querySelectorAll(".dp-red")].filter(vis).map((p)=>({text:p.textContent,color:getComputedStyle(p).color})),
      links:[...document.querySelectorAll("a")].filter(vis).map((a)=>({id:a.id,cls:a.className,text:a.textContent,
        h:a.getBoundingClientRect().height}))}})}
(async()=>{
  const browser=await chromium.launch();const out=[];
  for(const run of plan.runs){
    const ctx=await browser.newContext({viewport:{width:run.width,height:900},colorScheme:run.mode});
    const page=await ctx.newPage();const outside=[];
    await page.route("**/*",(r)=>{const u=r.request().url();
      if(u.startsWith("http://app.test/panel.html"))return r.fulfill({contentType:"text/html",body:panel});
      if(u.startsWith("http://app.test/"))return r.fulfill({contentType:"text/html",body:HOST});
      outside.push(u);return r.abort()});
    await page.goto("http://app.test/host.html#"+encodeURIComponent(JSON.stringify(run)));
    const frame=page.frames().find((fr)=>fr.url().endsWith("/panel.html"));
    await frame.waitForSelector("#mf-body:not([hidden])",{timeout:20000});
    await page.waitForTimeout(300);
    const m={width:run.width,mode:run.mode,name:run.name,first:await look(frame)};
    const more=await frame.$(".dp-panel:not([hidden]) .dp-more");
    if(more){await more.click();await page.waitForTimeout(100);m.more=await look(frame)}
    if(m.first.all){await frame.click(".dp-panel:not([hidden]) .dp-all");await page.waitForTimeout(100);m.all=await look(frame)}
    const name=await frame.$(".dp-panel:not([hidden]) a.dp-name");
    if(name){await name.click();await page.waitForTimeout(100)}
    await frame.click("#dp-tab-in_trials");await page.waitForTimeout(100);m.trials=await look(frame);
    await frame.click("#dp-tab-new_clues");await page.waitForTimeout(100);m.clues=await look(frame);
    await frame.click("#mf-page");await page.waitForTimeout(100);
    await frame.focus("#dp-tab-new_clues");await page.keyboard.press("ArrowRight");await page.waitForTimeout(50);
    m.keys=await look(frame);
    m.opened=await page.evaluate(()=>window.__opened);m.frameUrl=frame.url();m.outside=outside;
    out.push(m);await ctx.close()}
  await browser.close();process.stdout.write(JSON.stringify(out));
})().catch((e)=>{console.error(e&&e.stack||e);process.exit(1)});
"""


def _result(built, mp, name_or_id, section=""):
    frame, _panels, _disease = modules()
    args = {"name_or_id": name_or_id}
    if section:
        args["section"] = section

    async def go():
        async with Client(mcp_server.build()) as client:
            return json.loads(exact(await client.call_tool(TOOL, args)))
    got = anyio.run(go)
    assert frame.DATA_KEY in got["_meta"]
    return got


def _barth_result():
    """Barth syndrome's result, as the tool gives it with the panel on: from the TRIALSYN1 pages file."""
    frame, _panels, disease = modules()
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv(data_json.SETTING, "1")
        mp.setattr(api, "_pages", disease_page.Pages.open(BARTH_PAGES))
        answer = json.loads(api.disease_json("barth-syndrome", "approved", "", "", 25, box_count=True).body)
        data = frame.result_data(answer, disease.data(answer))
    return {"content": [{"type": "text", "text": json.dumps(answer)}], "structuredContent": answer,
            "_meta": {"ui": {"resourceUri": disease.URI}, frame.DATA_KEY: data}}


@pytest.fixture(scope="module")
def probe(built, tmp_path_factory):
    node = _node()
    frame, _panels, disease = modules()
    folder = tmp_path_factory.mktemp("app4")
    with pytest.MonkeyPatch.context() as mp:
        serve(built, mp)
        mp.setenv(SETTING, "1")
        try:
            big = _result(built, mp, BIG)
            trials_first = _result(built, mp, BIG, "in_trials")
            empty = _result(built, mp, EMPTY_WITH_BOX)
            one = _result(built, mp, ONE_CLUE)
        finally:
            import test_mcp_server_ag3 as ag3
            ag3.ot_copy.forget()
            mcp_server.forget()
            api.forget_answers()
    mcp_server.refresh()
    barth = _barth_result()
    red = json.loads(json.dumps(big))
    red["_meta"][frame.DATA_KEY]["panel"]["approved"]["rows"][1]["red"] = engine.WRONG_WARNING
    (folder / "panel.html").write_text(frame.html_text(disease.PANEL), encoding="utf-8")
    runs = []
    for width in WIDTHS:
        for mode in ("light", "dark"):
            runs.append({"name": "big", "width": width, "mode": mode, "result": big})
    for mode in ("light", "dark"):
        runs.append({"name": "red", "width": 390, "mode": mode, "result": red})
        runs.append({"name": "barth", "width": 390, "mode": mode, "result": barth})
    runs.append({"name": "trials_first", "width": 390, "mode": "light", "result": trials_first})
    runs.append({"name": "empty", "width": 320, "mode": "light", "result": empty})
    runs.append({"name": "one", "width": 390, "mode": "light", "result": one})
    plan = folder / "plan.json"
    plan.write_text(json.dumps({"panel": str(folder / "panel.html"), "runs": runs}), encoding="utf-8")
    script = folder / "probe.js"
    script.write_text(PROBE, encoding="utf-8")
    done = subprocess.run([node, str(script), str(plan)], capture_output=True, text=True, cwd=str(ROOT),
                          timeout=280, env=dict(os.environ))
    assert done.returncode == 0, done.stderr
    return {"runs": json.loads(done.stdout), "big": big, "barth": barth, "one": one, "empty": empty}


def _runs(probe, name=None):
    return [r for r in probe["runs"] if name is None or r["name"] == name]


RED = {"light": "rgb(179, 38, 30)", "dark": "rgb(255, 138, 128)"}


def test_browser_three_tabs_with_the_page_s_counts_approved_open(probe):
    panel = probe["big"]["_meta"]["moonlight/app"]["panel"]
    for run in _runs(probe, "big"):
        tabs = run["first"]["tabs"]
        assert [t["text"] for t in tabs] == [f"Approved ({panel['approved']['main']})",
                                             f"In trials ({panel['in_trials']['count']})",
                                             f"New clues ({panel['new_clues']['count']})"]
        assert [t["on"] for t in tabs] == ["true", "false", "false"]
        assert all(t["h"] >= 44 for t in tabs)
        assert run["first"]["open"] == "dp-panel-approved"


def test_browser_five_rows_then_show_all_up_to_10_then_the_cut_line(probe):
    panel = probe["big"]["_meta"]["moonlight/app"]["panel"]
    names = [r["name"] for r in panel["approved"]["rows"]]
    for run in _runs(probe, "big"):
        first, opened = run["first"], run["all"]
        assert first["rows"] == names[:5] and first["cut"] == []  # APP9: five rows
        # the open tab's own count (18 approved), not the rows with its boxes (25)
        assert first["all"]["text"] == f"Show all {panel['approved']['main']}" and first["all"]["h"] >= 44
        assert opened["rows"] == names[:10] and opened["all"] is None
        k = sum(1 for r in panel["approved"]["rows"][:10] if r["box"] == "main")
        assert opened["cut"] == [f"Showing {k} of {panel['approved']['main']}."]  # k: the rows the count covers
        assert "Full page" not in [link["text"] for link in opened["links"]]
        assert run["trials"]["rows"] == [r["name"] for r in panel["in_trials"]["rows"][:5]]


def test_browser_no_meaning_line_and_no_order_note(probe):
    for run in _runs(probe, "big"):
        assert run["first"]["words"] == [] and run["all"]["words"] == [] and run["trials"]["words"] == []


def test_browser_see_the_full_page_follows_the_open_tab(probe):
    panel = probe["big"]["_meta"]["moonlight/app"]["panel"]
    for run in _runs(probe, "big"):
        assert run["first"]["page"] == panel["approved"]["page"]
        assert run["trials"]["page"] == panel["in_trials"]["page"]
        assert run["clues"]["page"] == panel["new_clues"]["page"]
        assert run["opened"][-1] == panel["new_clues"]["page"]  # tapped on the New clues tab


def test_browser_a_row_s_grey_lines_and_sources_fold_under_its_sources_toggle(probe):
    panel = probe["big"]["_meta"]["moonlight/app"]["panel"]
    first_row = panel["approved"]["rows"][0]
    for run in _runs(probe, "big"):
        assert run["first"]["srcLinks"] == [] and run["first"]["grey"] == []  # folded in the first view
        assert all(b["text"].startswith("Sources") and b["on"] == "false" and b["h"] >= 44
                   for b in run["first"]["more"])
        assert run["more"]["more"][0]["on"] == "true"
        assert [a["url"] for a in run["more"]["srcLinks"]] == first_row["sources"]
        assert [a["text"] for a in run["more"]["srcLinks"]] == ["accessdata.fda.gov", "ema.europa.eu"]
    empty = probe["empty"]["_meta"]["moonlight/app"]["panel"]["approved"]["rows"][0]
    (run,) = _runs(probe, "empty")
    assert run["more"]["grey"] == [empty["where"]] + empty["grey"]


def test_browser_new_clues_count_and_its_line_only(probe):
    panel = probe["big"]["_meta"]["moonlight/app"]["panel"]
    for run in _runs(probe, "big"):
        clues = run["clues"]
        assert clues["open"] == "dp-panel-new_clues" and clues["rows"] == []
        assert clues["count"] == f"{panel['new_clues']['count']} new clues"
        _frame, _panels, disease = modules()
        assert clues["words"] == [disease.CLUES_LINE]
        assert clues["rowLinks"] == [] and [link["text"] for link in clues["links"]] == ["See the full page"]


def test_browser_one_new_clue_in_the_singular(probe):
    (run,) = _runs(probe, "one")
    assert probe["one"]["_meta"]["moonlight/app"]["panel"]["new_clues"]["count"] == 1
    assert run["clues"]["count"] == "1 new clue"
    assert run["first"]["tabs"][2]["text"] == "New clues (1)"


def test_browser_the_red_mistake_line_is_red(probe):
    for run in _runs(probe, "red"):
        assert run["first"]["red"] == [{"text": engine.WRONG_WARNING, "color": RED[run["mode"]]}]
    for run in _runs(probe, "big"):
        assert run["first"]["red"] == []


def test_browser_barth_syndrome_shows_the_empty_state_then_its_box(probe):
    for run in _runs(probe, "barth"):
        first = run["first"]
        assert first["tabs"][0]["text"] == "Approved (0)"
        assert first["empty"] == [disease_page.APPROVED_EMPTY]
        assert first["words"] == []  # no meaning line (APP9)
        assert first["boxes"] == [disease_page.WIDER_TITLE] and first["rows"] == ["Nartograstim"]
        assert first["all"] is None
    (empty,) = _runs(probe, "empty")
    assert empty["first"]["empty"] == [disease_page.APPROVED_EMPTY]
    _frame, _panels, disease = modules()
    assert disease.FIRST == 5  # ticket APP9: the first view's row count
    assert empty["first"]["boxes"] == [disease_page.WIDER_TITLE] and len(empty["first"]["rows"]) == disease.FIRST


def test_browser_the_section_asked_for_opens_its_tab(probe):
    (run,) = _runs(probe, "trials_first")
    assert run["first"]["open"] == "dp-panel-in_trials"
    assert [t["on"] for t in run["first"]["tabs"]] == ["false", "true", "false"]


def test_browser_arrow_keys_move_between_tabs(probe):
    for run in _runs(probe, "big"):
        assert run["keys"]["open"] == "dp-panel-approved"  # right from New clues wraps to Approved


def test_browser_theme_no_sideways_scroll_and_44px_links(probe):
    for run in _runs(probe):
        for state in ("first", "more", "all", "trials", "clues"):
            seen_ = run.get(state)
            if not seen_:
                continue
            assert seen_["theme"] == run["mode"]
            assert seen_["scrollW"] <= seen_["clientW"], (run["name"], run["width"], run["mode"], state)
            for link in seen_["links"]:
                assert link["h"] >= 44, (run["name"], run["width"], run["mode"], state, link)


def test_browser_first_view_at_most_460_at_390(probe):
    at_390 = [r for r in _runs(probe) if r["width"] == 390 and r["name"] != "red"]  # a red line may add height
    assert at_390
    for run in at_390:
        assert run["first"]["height"] <= first_view_limit(), (run["name"], run["mode"], run["first"]["height"])


def test_browser_links_open_only_through_the_host(probe):
    panel = probe["big"]["_meta"]["moonlight/app"]["panel"]
    for run in _runs(probe, "big"):
        assert run["frameUrl"].endswith("/panel.html")
        assert run["outside"] == []
        assert run["opened"][0] == panel["approved"]["rows"][0]["url"]  # the first row's medicine page
