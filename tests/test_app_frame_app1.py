"""Ticket APP1. The MCP app's shared frame (moonlight/app/), behind MCP_APP_ENABLED (off by default).

Behaviour only, no pinned bytes:
    - switch off: tools/list, resources and every answer (with MCP_SHAPE_VIEW_ENABLED's panel on or off) are what the
      server gives with the hook taken out;
    - switch on: the protein panel moves onto the frame (its own ui:// resource, AlphaFold-only CSP), the shape
      tool names it, its result carries the panel's data, and the text answer is unchanged, byte for byte;
    - ticket APP9: no band, wordmark, "Full page", safety line, footer Sources or "Ask a follow-up" in the panel (the
      tool's text answer still starts with the safety line, unchanged); one footer line after a thin rule: "See the
      full page" left (the panel's own page) and "Not medical advice." right, 12px muted;
    - in a real browser (Playwright, a small host page that speaks the MCP Apps protocol) at 320, 390 and 768 px,
      light and dark: no sideways scroll, the first view at most 460 px tall at 390, every link at least 44 px tall,
      links open only through the host, and no follow-up is sent even where the host accepts messages.

No network: the small site of tests/med3/helper.py with every outside request refused, mcp's in-process Client,
and a browser that answers every request itself.
"""

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

import anyio
import pytest
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import data_json, mcp_server, mcp_shape_image, mcp_shape_view  # noqa: E402
from test_mcp_shape_view_shape2 import built, clean, exact, proteins_of, real_accession, serve  # noqa: E402,F401

pytestmark = helper.MARKS

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
SETTING = "MCP_APP_ENABLED"
WIDTHS = (320, 390, 768)
SERVER_INFO = "io.modelcontextprotocol/serverInfo"


def first_view_limit():
    """Ticket APP6: the first view at 390 wide is at most frame.FIRST_VIEW (460) px, here and in CI alike."""
    from moonlight.app import frame
    return frame.FIRST_VIEW


def app_modules():
    from moonlight import app
    from moonlight.app import frame, hook, panels
    from moonlight.app.panels import protein
    return app, frame, hook, panels, protein


# ---------------------------------------------------------------- the server, as a client sees it
def seen(made, symbols, uris=()):
    """tools/list, capabilities, resources/list, resources/read of uris, and every tool call that bears on a
    panel, each as the wire carries it."""
    async def go():
        async with Client(made) as client:
            out = {"tools": [json.loads(exact(t)) for t in (await client.list_tools()).tools],
                   "capabilities": json.loads(exact(client.server_capabilities))}
            try:
                out["resources"] = json.loads(exact(await client.list_resources()))
            except Exception as err:
                out["resources"] = ["error", type(err).__name__]
            out["read"] = {uri: json.loads(exact(await client.read_resource(uri))) for uri in uris}
            names = {t["name"] for t in out["tools"]}
            calls = {}
            for symbol in symbols:
                calls["get " + symbol] = json.loads(exact(await client.call_tool("moonlight_get_protein",
                                                                                 {"symbol": symbol})))
                if mcp_shape_view.TOOL in names:
                    calls["shape " + symbol] = json.loads(exact(await client.call_tool(
                        mcp_shape_view.TOOL, {"symbol": symbol})))
            out["calls"] = calls
            return out
    return anyio.run(go)


def site(built, clean, app_on, shape=None, picture=False, first_only=True):
    """The small site with the first protein given a real pinned shape (all of them unless first_only). Only the
    protein panel is attached: each later panel (APP4's disease panel, ...) is tested in its own file."""
    _app, _frame, _hook, panels, protein = app_modules()
    clean.setattr(panels, "all_panels", lambda: [protein.PANEL])
    rows = proteins_of(built)
    acc = real_accession()
    ids = {rows[0][0]: acc} if first_only else {pid: acc for pid, _s, _y in rows}
    serve(built, clean, shape=shape, ids=ids)
    if picture:
        clean.setenv(mcp_shape_image.SETTING, "1")
    else:
        clean.delenv(mcp_shape_image.SETTING, raising=False)
    if app_on:
        clean.setenv(SETTING, app_on)
    else:
        clean.delenv(SETTING, raising=False)
    return rows


def symbols_of(rows):
    return [rows[0][2], rows[1][2], "NOT-A-PROTEIN-APP1"]


# ---------------------------------------------------------------- the switch
def test_the_switch_name_and_values(monkeypatch):
    app, *_ = app_modules()
    assert app.SETTING == SETTING
    for value in ("1", "true", "on", "yes", " TRUE ", "Yes"):
        monkeypatch.setenv(SETTING, value)
        assert app.enabled()
    for value in ("", "0", "false", "off", "no", "2", "enabled"):
        monkeypatch.setenv(SETTING, value)
        assert not app.enabled()
    monkeypatch.delenv(SETTING)
    assert not app.enabled()


@pytest.mark.parametrize("shape", [None, "1"])
def test_switch_off_the_server_is_as_without_the_hook(built, clean, shape):
    rows = site(built, clean, app_on=None, shape=shape)
    uris = (mcp_shape_view.URI,) if shape else ()
    off = seen(mcp_server.build(), symbols_of(rows), uris)
    _app, _frame, hook, _panels, protein = app_modules()
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(hook, "attach", lambda made: None)
        before = seen(mcp_server.build(), symbols_of(rows), uris)
    assert off == before
    text = json.dumps(off)
    assert protein.URI not in text and "moonlight/app" not in text


def test_switch_off_with_the_picture_only_is_as_without_the_hook(built, clean):
    rows = site(built, clean, app_on=None, picture=True)
    off = seen(mcp_server.build(), symbols_of(rows))
    _app, _frame, hook, _panels, _protein = app_modules()
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(hook, "attach", lambda made: None)
        assert seen(mcp_server.build(), symbols_of(rows)) == off


def test_the_hook_is_one_call_at_the_end_of_build():
    source = (ROOT / "moonlight" / "mcp_server.py").read_text(encoding="utf-8")
    assert source.count("app_hook.attach(made)") == 1
    body = source[source.index("def build() -> MCPServer:"):]
    body = body[:body.index("\n    return made\n") + len("\n    return made\n")]
    assert body.rstrip().endswith("app_hook.attach(made)\n    return made")


# ---------------------------------------------------------------- switch on
@pytest.mark.parametrize("shape,picture", [("1", False), (None, True), ("1", True)])
def test_switch_on_the_shape_tool_names_the_frame_and_its_text_is_unchanged(built, clean, shape, picture):
    _app, frame, _hook, _panels, protein = app_modules()
    rows = site(built, clean, app_on=None, shape=shape, picture=picture)
    symbols = symbols_of(rows)
    off = seen(mcp_server.build(), symbols)
    clean.setenv(SETTING, "1")
    on = seen(mcp_server.build(), symbols, (protein.URI,))

    # tools/list: only the shape tool's _meta changes, to the frame's panel
    assert [t["name"] for t in on["tools"]] == [t["name"] for t in off["tools"]]
    for before, after in zip(off["tools"], on["tools"]):
        if after["name"] != protein.TOOL:
            assert after == before
            continue
        assert after["_meta"]["ui"]["resourceUri"] == protein.URI
        assert after["_meta"]["ui/resourceUri"] == protein.URI
        assert after["_meta"]["openai/outputTemplate"] == protein.URI  # ticket APP7 A1
        assert {k: v for k, v in after.items() if k != "_meta"} == {k: v for k, v in before.items() if k != "_meta"}

    # the panel is a resource, with the frame's mime type and AlphaFold DB only
    listed = {r["uri"]: r for r in on["resources"]["resources"]}
    assert protein.URI in listed
    assert listed[protein.URI]["mimeType"] == "text/html;profile=mcp-app"
    assert listed[protein.URI]["_meta"]["ui"]["csp"] == {"connectDomains": ["https://alphafold.ebi.ac.uk"]}
    if shape:
        assert mcp_shape_view.URI in listed  # SHAPE2's resource is still served as it was
    read = on["read"][protein.URI]["contents"][0]
    assert read["mimeType"] == "text/html;profile=mcp-app" and read["text"] == frame.html_text(protein.PANEL)

    # every answer: content and structuredContent byte for byte as before; only _meta may differ
    for key, after in on["calls"].items():
        before = off["calls"][key]
        assert {k: v for k, v in after.items() if k != "_meta"} == {k: v for k, v in before.items() if k != "_meta"}, key
        if key == "shape " + rows[1][2]:  # a protein with no pinned shape: its no_shape message (ticket APP7 C1)
            answer = after["structuredContent"]
            assert answer["error"] == "no_shape"
            assert after["_meta"][frame.DATA_KEY] == {
                "page": answer["url"],
                "panel": {"mode": "no_shape", "symbol": rows[1][2], "message": answer["message"]}}
        elif key.startswith("get ") or key != "shape " + rows[0][2]:
            assert after == before, key  # get_protein, no protein: all as before
    meta = on["calls"]["shape " + rows[0][2]]["_meta"]
    assert meta["ui"] == {"resourceUri": protein.URI}
    data = meta[frame.DATA_KEY]
    answer = on["calls"]["shape " + rows[0][2]]["structuredContent"]
    assert set(data) == {"page", "panel"}  # APP7 B7: no release; APP9: no sources and no follow-up
    assert data["page"] == answer["url"]
    assert data["panel"]["symbol"] == rows[0][2] and data["panel"]["uniprot"] == real_accession()


def test_switch_on_with_no_shape_tool_adds_nothing(built, clean):
    rows = site(built, clean, app_on=None)
    off = seen(mcp_server.build(), symbols_of(rows))
    clean.setenv(SETTING, "1")
    assert seen(mcp_server.build(), symbols_of(rows)) == off


def test_a_panel_that_cannot_be_built_leaves_its_tool_as_it_was(built, clean):
    _app, frame, _hook, _panels, _protein = app_modules()
    rows = site(built, clean, app_on=None, shape="1")
    off = seen(mcp_server.build(), symbols_of(rows), (mcp_shape_view.URI,))
    clean.setenv(SETTING, "1")

    def broken(panel):
        raise frame.NotServed("a pinned file changed")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(frame, "html_text", broken)
        assert seen(mcp_server.build(), symbols_of(rows), (mcp_shape_view.URI,)) == off


# ---------------------------------------------------------------- the frame's HTML
def page():
    _app, frame, _hook, _panels, protein = app_modules()
    return frame.html_text(protein.PANEL)


def test_the_removed_parts_are_absent_and_the_footer_is_one_line():
    """Ticket APP9: no band, wordmark, Full page, safety line, footer Sources or Ask a follow-up, and none of their
    code; the footer is See the full page and Not medical advice. The tools' own safety line is unchanged."""
    _app, frame, _hook, panels, _protein = app_modules()
    assert mcp_server.SAFETY_LINE == data_json.SAFETY_LINE
    assert not hasattr(frame, "SAFETY_LINE") and not hasattr(frame, "HEADER")
    assert set(frame.WORDS) == {"sources", "full_page", "not_advice"}
    assert (frame.WORDS["full_page"], frame.WORDS["not_advice"]) == ("See the full page", "Not medical advice.")
    assert "band" not in frame.LIGHT and "band" not in frame.DARK
    for panel in panels.all_panels():
        text = frame.html_text(panel)
        assert data_json.SAFETY_LINE not in text and "<title>" not in text
        for gone in ("mf-band", "mf-head", "mf-mark", "mf-full", "mf-safety", "mf-src", "mf-ask",
                     "Ask a follow-up", ">Full page<", ">Moonlight<"):
            assert gone not in text, (panel.name, gone)
        own = frame.frame_js() + frame.FRAME_START + panel.script  # the frame's and the panel's own code
        for gone in ("follow", "sendFollowUpMessage", "sendMessage", "sources("):
            assert gone not in own, (panel.name, gone)
        foot = text[text.index('<footer class="mf-foot"'):text.index("</footer>")]
        assert foot == ('<footer class="mf-foot" id="mf-foot" hidden><a class="mf-page" id="mf-page" hidden>'
                        'See the full page</a><span class="mf-nma">Not medical advice.</span>')
        assert "follow_up" not in panel.script
    assert "max(10px,var(--safe-b,0px))" in frame.CSS  # the bottom padding


def test_one_self_contained_file_no_cdn():
    text = page()
    assert not re.search(r"(?i)<script[^>]*\ssrc=", text)
    assert not re.search(r"(?i)<link\b", text)
    style = text[text.index("<style>"):text.index("</style>")]
    assert not re.search(r"(?i)@import|url\(", style)
    assert "<meta http-equiv" not in text.lower()


def test_the_pinned_client_and_library_are_inline_verbatim_with_their_licences():
    from moonlight import shape3d
    text = page()
    for entry in (shape3d.LIBRARY, shape3d.PIN["mcp_apps_bridge"]):
        assert entry["file"]
        for name in entry["licence_files"]:
            assert f"<!-- {name}\n" in text
    assert mcp_shape_view._pinned(shape3d.LIBRARY) in text
    assert shape3d.VIEW_JS in text
    assert "const MoonlightApps={App:" in text


def test_a_changed_pinned_file_means_the_panel_is_not_served(monkeypatch):
    _app, frame, _hook, _panels, protein = app_modules()
    from moonlight import shape3d
    monkeypatch.setitem(shape3d.LIBRARY, "sha256", "0" * 64)
    with pytest.raises(frame.NotServed):
        frame.html_text(protein.PANEL)


def test_panels_are_found_by_scanning_the_folder():
    _app, frame, _hook, panels, protein = app_modules()
    files = sorted(p.stem for p in (ROOT / "moonlight" / "app" / "panels").glob("*.py") if p.stem != "__init__")
    assert panels.names() == files and "protein" in files
    found = panels.all_panels()
    assert [p.uri for p in found] == [__import__(f"moonlight.app.panels.{n}", fromlist=["PANEL"]).PANEL.uri
                                      for n in files]
    for panel in found:
        assert isinstance(panel, frame.Panel)
        assert panel.uri.startswith("ui://moonlight/") and panel.tool and callable(panel.data)
        assert (ROOT / "moonlight" / "app" / "words" / panel.words).exists()
        assert "const PANEL=" in panel.script
    assert protein.PANEL.tool == mcp_shape_view.TOOL
    assert protein.PANEL.csp == {"connectDomains": ["https://alphafold.ebi.ac.uk"]}


def test_every_words_file_is_signed_and_in_words1():
    """Ticket APP6 and APP9: every app word signed by Shreshth (14 Dec 2026, or 15 Dec 2026 for APP9's), each file in
    WORDS1's JSONS and each word a row of moonlight/words.json."""
    folder = ROOT / "moonlight" / "app" / "words"
    files = sorted(folder.glob("*.json"))
    assert {"frame.json", "protein.json"} <= {f.name for f in files}
    words1 = (HERE / "test_words_words1.py").read_text(encoding="utf-8")
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["signed"] is True
        if path.name in ("frame.json", "protein.json"):
            assert data["ticket"] == "APP1"
        assert all(w["signed"] is True for w in data["words"])
        assert f'"app/words/{path.name}"' in words1
        for i, w in enumerate(data["words"]):
            row = rows[f"app/words/{path.name}/words/{i}/text"]
            assert row["text"] == w["text"] and row["signed_by"] == "Shreshth"
            assert row["signed_on"] in ("2026-12-14", "2026-12-15")
    assert '"drawing_words.json"' not in words1  # its other words stay out of WORDS1


def test_the_footer_has_no_release_line():
    """Ticket APP7 B7: the release line and its data field are gone."""
    _app, frame, *_ = app_modules()
    assert "release" not in frame.WORDS
    text = page()
    assert "mf-rel" not in text and "d.release" not in text
    answer = {"url": data_json.SITE + "/protein/x", "release": "Open Targets 26.12", "sources": []}
    assert "release" not in frame.result_data(answer, {"a": 1})


def test_the_frame_s_words_are_on_the_page():
    _app, frame, *_ = app_modules()
    text = page()
    for key in ("full_page", "not_advice"):
        assert frame.WORDS[key] in text


def test_an_error_answer_has_no_panel_data_but_no_shape_has_its_message():
    """Ticket APP7 C1: a protein with no pinned shape shows the answer's own no_shape message and its page."""
    _app, frame, _hook, _panels, protein = app_modules()
    assert protein.data({"error": "no_match"}) is None
    page_url = data_json.SITE + "/protein/tp53"
    said = {"error": "no_shape", "message": "Moonlight has no 3D shape pinned for TP53.", "how_to_fix": "x",
            "url": page_url}
    assert protein.data(said) == {"mode": "no_shape", "symbol": "TP53", "message": said["message"],
                                  "open_page": page_url}
    assert frame.result_data(said, protein.data(said))["page"] == page_url
    assert protein.data(dict(said, url="https://example.com/protein/tp53")) is None
    assert protein.data(dict(said, message="")) is None
    assert protein.data({"kind": "protein_shape", "url": "https://example.com/protein/x"}) is None
    assert frame.result_data({"url": "https://example.com/x"}, {"a": 1}) is None
    assert frame.result_data({"url": data_json.SITE + "/protein/x"}, None) is None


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
const f=document.getElementById("f");window.__opened=[];window.__messages=[];window.__sizes=[];
const send=(m)=>f.contentWindow.postMessage(Object.assign({jsonrpc:"2.0"},m),"*");
addEventListener("message",(e)=>{const m=e.data;if(!m||m.jsonrpc!=="2.0"||e.source!==f.contentWindow)return;
  if(m.method==="ui/initialize")send({id:m.id,result:{protocolVersion:"2026-01-26",hostInfo:{name:"probe",version:"1"},
    hostCapabilities:run.caps,hostContext:run.ctx}});
  else if(m.method==="ui/notifications/initialized")send({method:"ui/notifications/tool-result",params:run.result});
  else if(m.method==="ui/open-link"){window.__opened.push(m.params.url);send({id:m.id,result:{}})}
  else if(m.method==="ui/message"){window.__messages.push(m.params);send({id:m.id,result:{}})}
  else if(m.method==="ui/notifications/size-changed")window.__sizes.push(m.params);
  else if(m.id!==undefined)send({id:m.id,result:{}})});
</script></body></html>`;
(async()=>{
  const browser=await chromium.launch();const out=[];
  for(const run of plan.runs){
    const ctx=await browser.newContext({viewport:{width:run.width,height:900},colorScheme:run.scheme});
    const page=await ctx.newPage();
    const outside=[];
    await page.route("**/*",(r)=>{const u=r.request().url();
      if(u.startsWith("http://app.test/panel.html"))return r.fulfill({contentType:"text/html",body:panel});
      if(u.startsWith("http://app.test/"))return r.fulfill({contentType:"text/html",body:HOST});
      outside.push(u);return r.abort()});
    await page.goto("http://app.test/host.html#"+encodeURIComponent(JSON.stringify(run)));
    const frame=page.frames().find((fr)=>fr.url().endsWith("/panel.html"));
    await frame.waitForSelector(run.expectShown?"#mf-body:not([hidden])":"#mf",{state:"attached",timeout:20000});
    await page.waitForTimeout(300);
    const m=await frame.evaluate(()=>{
      const box=(el)=>{const r=el.getBoundingClientRect();return {t:r.top,b:r.bottom,h:r.height,w:r.width,l:r.left}};
      const vis=(el)=>{const r=el.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(el).visibility!=="hidden"};
      const d=document.documentElement,foot=document.getElementById("mf-foot"),nma=document.querySelector(".mf-nma");
      const pg=document.getElementById("mf-page"),st=(el)=>{const c=getComputedStyle(el);
        return {fontSize:c.fontSize,color:c.color,fontWeight:c.fontWeight}};
      return {theme:d.dataset.theme,bg:getComputedStyle(document.body).backgroundColor,
        scrollW:d.scrollWidth,clientW:d.clientWidth,height:Math.ceil(document.getElementById("mf").getBoundingClientRect().height),
        shown:!document.getElementById("mf-body").hidden,footShown:vis(foot),
        foot:box(foot),footBorder:getComputedStyle(foot).borderTopWidth+" "+getComputedStyle(foot).borderTopStyle,
        footPadB:getComputedStyle(foot).paddingBottom,page:vis(pg)?{...box(pg),text:pg.textContent,...st(pg)}:null,
        nma:vis(nma)?{...box(nma),text:nma.textContent,...st(nma)}:null,
        text:document.body.innerText,buttons:[...document.querySelectorAll("button")].filter(vis).map((b)=>b.textContent),
        links:[...document.querySelectorAll("a")].filter(vis).map((a)=>({id:a.id,cls:a.className,href:a.getAttribute("href"),...box(a)}))}});
    m.scrollWOpen=m.scrollW;
    // a tap on See the full page asks the host and never navigates the panel
    if(m.shown){await frame.click("#mf-page");await page.waitForTimeout(100)}
    m.frameUrl=frame.url();
    m.opened=await page.evaluate(()=>window.__opened);m.messages=await page.evaluate(()=>window.__messages);
    m.sizes=await page.evaluate(()=>window.__sizes);m.outside=outside;
    out.push(Object.assign({width:run.width,mode:run.mode,name:run.name},m));
    await ctx.close()}
  await browser.close();process.stdout.write(JSON.stringify(out));
})().catch((e)=>{console.error(e&&e.stack||e);process.exit(1)});
"""


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    found = "require('fs').accessSync(require('playwright').chromium.executablePath())"
    if subprocess.run([node, "-e", found], capture_output=True).returncode:
        pytest.skip("needs playwright's chromium installed (CI installs it)")
    return node


@pytest.fixture(scope="module")
def probe(built, tmp_path_factory):
    node = _node()
    folder = tmp_path_factory.mktemp("app1")
    with pytest.MonkeyPatch.context() as mp:
        rows = site(built, mp, app_on="1", shape="1")
        try:
            _app, frame, _hook, _panels, protein = app_modules()
            made = mcp_server.build()

            async def go():
                async with Client(made) as client:
                    got = await client.call_tool(protein.TOOL, {"symbol": rows[0][2]})
                    return json.loads(exact(got))
            result = anyio.run(go)
            html_text = frame.html_text(protein.PANEL)
        finally:
            import test_mcp_server_ag3 as ag3
            ag3.ot_copy.forget()
            mcp_server.forget()
            from moonlight import api
            api.forget_answers()
    mcp_server.refresh()
    (folder / "panel.html").write_text(html_text, encoding="utf-8")
    runs = []
    for width in WIDTHS:
        for mode in ("light", "dark"):
            runs.append({"name": "host", "width": width, "mode": mode, "scheme": "light" if mode == "dark" else "dark",
                         "caps": {"openLinks": {}}, "ctx": {"theme": mode}, "result": result, "expectShown": True})
    for mode in ("light", "dark"):  # no theme from the host: the device's own setting
        runs.append({"name": "device", "width": 390, "mode": mode, "scheme": mode, "caps": {"openLinks": {}},
                     "ctx": {}, "result": result, "expectShown": True})
    runs.append({"name": "message", "width": 390, "mode": "light", "scheme": "light",
                 "caps": {"openLinks": {}, "message": {}}, "ctx": {"theme": "light"}, "result": result,
                 "expectShown": True})
    error = {"content": [{"type": "text", "text": "{}"}], "isError": False}
    runs.append({"name": "nodata", "width": 390, "mode": "light", "scheme": "light", "caps": {}, "ctx": {},
                 "result": error, "expectShown": False})
    plan = folder / "plan.json"
    plan.write_text(json.dumps({"panel": str(folder / "panel.html"), "runs": runs}), encoding="utf-8")
    script = folder / "probe.js"
    script.write_text(PROBE, encoding="utf-8")
    env = dict(os.environ)
    done = subprocess.run([node, str(script), str(plan)], capture_output=True, text=True, cwd=str(ROOT),
                          timeout=280, env=env)
    assert done.returncode == 0, done.stderr
    return {"runs": json.loads(done.stdout), "result": result}


def _runs(probe, name=None):
    return [r for r in probe["runs"] if name is None or r["name"] == name]


MUTED = {"light": "rgb(86, 104, 119)", "dark": "rgb(167, 179, 193)"}
LINK = {"light": "rgb(47, 119, 120)", "dark": "rgb(121, 199, 194)"}
PAPER = {"light": "rgb(255, 255, 255)", "dark": "rgb(31, 31, 30)"}  # ticket APP7 B2: the host gives no surface


def test_browser_theme_from_the_host_else_the_device(probe):
    for run in _runs(probe, "host") + _runs(probe, "device"):
        assert run["theme"] == run["mode"], (run["name"], run["width"], run["mode"])
        assert run["bg"] == PAPER[run["mode"]]


def test_browser_no_band_no_safety_line_and_one_footer_line(probe):
    """Ticket APP9: the panel starts with its body; the footer is one line after a thin rule: See the full page at
    the left (a link), Not medical advice. at the right, 12px muted; bottom padding 10px with no safe area."""
    for run in _runs(probe):
        if not run["shown"]:
            continue
        where = (run["name"], run["width"], run["mode"])
        assert mcp_server.SAFETY_LINE not in run["text"] and "Moonlight\n" not in run["text"], where
        assert run["buttons"] == ["View in 3D"], where  # no Ask a follow-up
        assert run["footShown"] and run["footBorder"] == "1px solid" and run["footPadB"] == "10px", where
        page, nma = run["page"], run["nma"]
        assert page["text"] == "See the full page" and page["color"] == LINK[run["mode"]], where
        assert nma["text"] == "Not medical advice." and nma["fontSize"] == "12px" and nma["color"] == MUTED[run["mode"]]
        assert page["l"] < nma["l"] and nma["l"] + nma["w"] <= run["clientW"] - 15, where  # left and right
        assert abs((page["t"] + page["h"] / 2) - (nma["t"] + nma["h"] / 2)) < 2, where  # one line
        assert page["h"] >= 44, where


def test_browser_no_sideways_scroll(probe):
    for run in _runs(probe):
        assert run["scrollW"] <= run["clientW"], (run["name"], run["width"], run["mode"])


def test_browser_first_view_at_most_460_at_390(probe):
    at_390 = [r for r in _runs(probe) if r["width"] == 390 and r["shown"]]
    assert at_390
    for run in at_390:
        assert run["height"] <= first_view_limit(), (run["name"], run["mode"], run["height"])


def test_browser_every_link_is_a_44px_tap(probe):
    for run in _runs(probe):
        for link in run["links"]:
            assert link["h"] >= 44, (run["name"], run["width"], run["mode"], link)


def test_browser_links_open_only_through_the_host(probe):
    for run in _runs(probe, "host"):
        assert run["opened"] == [probe["result"]["structuredContent"]["url"]]  # See the full page: the protein's page
        assert run["frameUrl"].endswith("/panel.html")
        assert run["outside"] == []  # nothing loaded from anywhere before a tap on View in 3D


def test_browser_no_follow_up_even_where_the_host_accepts_messages(probe):
    for run in _runs(probe):
        assert run["messages"] == [], run["name"]
    (asked,) = _runs(probe, "message")
    assert asked["shown"] and "Ask a follow-up" not in asked["buttons"]


def test_browser_resize_notices_are_sent(probe):
    for run in _runs(probe, "host"):
        assert run["sizes"] and run["sizes"][-1]["height"] > 0


def test_browser_no_data_shows_nothing_but_the_empty_frame(probe):
    (run,) = _runs(probe, "nodata")
    assert run["shown"] is False and run["links"] == [] and not run["footShown"]
    assert run["text"].strip() == ""
