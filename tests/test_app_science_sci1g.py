"""Ticket SCI1g. The science panel in chat: moonlight_get_protein with section "science" (SCI1f) gets an MCP app panel.

Needs both MCP_APP_ENABLED and SCIENTIST_VIEW_ENABLED. With either off, tools/list and every answer are as they are
on main (here: as with the science panel left out of the panel list, which is what main has). No network: the small
site is a two-protein-and-one-more proteins.sqlite built in a temp folder, the science rows are the committed ones.

1. either switch off: the tools/list entry and the get_protein answers are as on main
2. both on: ERBB2 with section "science" has the panel's address and data; the text answer is SCI1f's, byte for byte
3. both on: IFNA1 (science null) and ERBB2 with no section get no panel _meta
4. resources/list has science-1.html; resources/read gives text/html;profile=mcp-app; csp is {}
5. every link in the panel goes to one of science_box.ALLOWED_HOSTS
6. a real browser at 320 and 390, ERBB2 with every fold open: no sideways scroll, every tap target 44px or more
"""

import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys

import anyio
import pytest
from mcp import Client

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from moonlight import (api, data_json, mcp_server, protein_page, protein_science, protein_science_mcp,  # noqa: E402
                       protein_shape, science_box)

APP = "MCP_APP_ENABLED"
ERBB2, HTT, TP53, IFNA1 = "ENSG00000141736", "ENSG00000197386", "ENSG00000141510", "ENSG00000197919"
URI = "ui://moonlight/app/science-1.html"
KEY = "moonlight/app"
TOOL = "moonlight_get_protein"
MIME = "text/html;profile=mcp-app"


def exact(model) -> str:
    """A result as the wire carries it: by alias (so _meta), nothing unset, keys sorted."""
    return json.dumps(model.model_dump(mode="json", by_alias=True, exclude_none=True), sort_keys=True)


def _proteins(path):
    con = sqlite3.connect(path)
    con.executescript(
        """
        create table build(key text primary key, value text not null);
        create table protein(
            id text primary key, slug text unique not null, symbol text not null,
            name text not null, sentence text, level text not null);
        create table protein_disease(
            protein_id text not null, disease_id text not null, rank integer not null,
            wide integer not null, primary key (protein_id, disease_id));
        create table protein_medicine(
            protein_id text not null, medicine_id text not null, direction text,
            primary key (protein_id, medicine_id));
        create table protein_clue(
            protein_id text not null, disease_id text not null, medicines text not null,
            primary key (protein_id, disease_id));
        """)
    con.executemany("insert into build values (?, ?)", [("release", "26.12"), ("copy_built", "2026-12-01")])
    con.executemany("insert into protein values (?, ?, ?, ?, ?, ?)",
                    [(ERBB2, "erbb2", "ERBB2", "receptor tyrosine-protein kinase erbB-2", None, "listed"),
                     (HTT, "htt", "HTT", "huntingtin", None, "listed"),
                     (TP53, "tp53", "TP53", "cellular tumor antigen p53", None, "unlisted"),
                     (IFNA1, "ifna1", "IFNA1", "interferon alpha-1/13", None, "unlisted")])
    con.commit()
    con.close()
    return protein_page.Proteins.open(path)


def _refuse_network(*args, **kwargs):
    raise AssertionError("SCI1g: no outside call")


@pytest.fixture
def site(tmp_path, monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", _refuse_network)
    monkeypatch.setattr(socket, "create_connection", _refuse_network)
    monkeypatch.setenv(data_json.SETTING, "1")
    monkeypatch.setenv(protein_shape.SETTING, "1")
    for name in (APP, protein_science.SETTING):
        monkeypatch.delenv(name, raising=False)
    opened = _proteins(tmp_path / "proteins.sqlite")
    monkeypatch.setattr(api, "_proteins", opened)
    monkeypatch.setattr(api, "_protein_medicines", None)
    monkeypatch.setattr(api, "_pages", None)
    monkeypatch.setattr(api, "_medicines", None)
    protein_science._document.cache_clear()
    protein_science._ids_by_slug.cache_clear()
    yield monkeypatch
    mcp_server.forget()
    api.forget_answers()
    protein_science._document.cache_clear()
    protein_science._ids_by_slug.cache_clear()
    monkeypatch.undo()
    mcp_server.refresh()


def science_left_out(monkeypatch):
    """Main's panel list: every panel but this ticket's."""
    from moonlight.app import panels
    every = panels.all_panels
    monkeypatch.setattr(panels, "all_panels", lambda: [p for p in every() if p.name != "moonlight_app_science"])


def built(monkeypatch, app, science, on_main=False):
    """mcp_server.build() with the switches as asked. on_main: the science panel left out, as on main."""
    for name, on in ((APP, app), (protein_science.SETTING, science)):
        if on:
            monkeypatch.setenv(name, "1")
        else:
            monkeypatch.delenv(name, raising=False)
    if on_main:
        science_left_out(monkeypatch)
    return mcp_server.build()


CALLS = (("ERBB2", {"section": "science"}), ("ERBB2", {}), ("HTT", {"section": "science"}), ("HTT", {}),
         ("TP53", {"section": "science"}), ("IFNA1", {"section": "science"}), ("IFNA1", {}),
         ("ERBB2", {"section": "medicines"}), ("zzqx", {"section": "science"}))


def seen(made, calls=CALLS, uris=()):
    """tools/list, resources/list, resources/read of uris and each call, as the wire carries them."""
    async def go():
        async with Client(made) as client:
            out = {"tools": [json.loads(exact(t)) for t in (await client.list_tools()).tools]}
            try:  # with no panel served the server has no resources at all (MCP5-C)
                out["resources"] = json.loads(exact(await client.list_resources()))
            except Exception as err:
                out["resources"] = ["error", type(err).__name__]
            out["read"] = {uri: json.loads(exact(await client.read_resource(uri))) for uri in uris}
            out["calls"] = {}
            for symbol, extra in calls:
                got = await client.call_tool(TOOL, {"symbol": symbol, **extra})
                out["calls"][f"{symbol} {extra}"] = json.loads(exact(got))
            return out
    return anyio.run(go)


def entry(out):
    return next(t for t in out["tools"] if t["name"] == TOOL)


# ---------------------------------------------------------------- 1. either switch off: as on main
@pytest.mark.parametrize("app,science", [(False, False), (False, True), (True, False)])
def test_either_switch_off_is_byte_for_byte_main(site, app, science):
    here = seen(built(site, app, science))
    mcp_server.forget()
    api.forget_answers()
    main = seen(built(site, app, science, on_main=True))
    assert json.dumps(here, sort_keys=True) == json.dumps(main, sort_keys=True)
    assert "ui" not in (entry(here).get("_meta") or {})
    assert "ui/resourceUri" not in (entry(here).get("_meta") or {})
    assert URI not in json.dumps(here["resources"])
    for got in here["calls"].values():
        assert "ui" not in (got.get("_meta") or {}) and KEY not in (got.get("_meta") or {})


def test_the_science_panel_is_not_attached_while_science_is_off(site):
    here = seen(built(site, True, False), uris=[])
    assert "science" not in json.dumps(here["resources"])
    assert URI not in json.dumps(here["tools"])


# ---------------------------------------------------------------- 2 and 3. both on
def test_both_on_erbb2_science_has_the_panel_and_the_text_is_sci1f(site):
    on = seen(built(site, True, True))
    mcp_server.forget()
    api.forget_answers()
    main = seen(built(site, True, True, on_main=True))
    meta = entry(on)["_meta"]
    assert meta["ui"]["resourceUri"] == URI and meta["ui/resourceUri"] == URI
    assert meta["openai/outputTemplate"] == URI
    got = on["calls"]["ERBB2 {'section': 'science'}"]
    assert got["_meta"]["ui"] == {"resourceUri": URI}
    data = got["_meta"][KEY]
    assert data["page"].endswith("/protein/erbb2")
    panel = data["panel"]
    row = protein_science.row_for_slug("erbb2")
    assert [r["value"] for r in panel["ids"] if r["label"] == protein_science_label("uniprot")] == [row["uniprot_id"]]
    assert panel["title"] == science_box.TITLE and panel["line"] == science_box.LINE
    assert len(panel["structures"]["items"]) == len(row["structures"]) <= 5
    # the text answer is SCI1f's, byte for byte: content and structuredContent are the same as without the panel
    old = main["calls"]["ERBB2 {'section': 'science'}"]
    assert got["content"] == old["content"] and got["structuredContent"] == old["structuredContent"]
    assert "ui" not in old["_meta"] and KEY not in old["_meta"]
    assert json.loads(got["content"][0]["text"])["science"]["row"] == row


def test_both_on_no_panel_for_null_science_or_other_calls(site):
    on = seen(built(site, True, True))
    mcp_server.forget()
    api.forget_answers()
    main = seen(built(site, True, True, on_main=True))
    for label in ("IFNA1 {'section': 'science'}", "ERBB2 {}", "IFNA1 {}",
                  "ERBB2 {'section': 'medicines'}", "zzqx {'section': 'science'}"):
        assert on["calls"][label] == main["calls"][label], label
        assert "ui" not in (on["calls"][label].get("_meta") or {}), label
        assert KEY not in (on["calls"][label].get("_meta") or {}), label
    assert json.loads(on["calls"]["IFNA1 {'section': 'science'}"]["content"][0]["text"])["science"] is None


# ---------------------------------------------------------------- 4. the resource
def test_resources_list_and_read(site):
    out = seen(built(site, True, True), calls=(), uris=[URI])
    listed = [r for r in out["resources"]["resources"] if r["uri"] == URI]
    assert len(listed) == 1 and listed[0]["name"] == "moonlight_app_science"
    assert listed[0]["mimeType"] == MIME
    read = out["read"][URI]["contents"][0]
    assert read["mimeType"] == MIME and read["text"].startswith("<!DOCTYPE html>")
    assert read["_meta"]["ui"]["csp"] == {}  # the panel fetches nothing


def test_the_address_is_on_aliases_ever_and_the_words_file_is_empty():
    from moonlight.app import aliases, frame
    from moonlight.app.panels import science
    assert aliases.EVER["moonlight_get_protein"] == (aliases.APP + "science-1.html",)
    assert science.PANEL.uri == URI and science.PANEL.tool == TOOL and science.PANEL.csp == {}
    assert science.PANEL.name == "moonlight_app_science"
    file = json.load(open(os.path.join(ROOT, "moonlight", "app", "words", "science.json"), encoding="utf-8"))
    assert file["words"] == [] and file["ticket"] == "SCI1g"
    assert frame.load_words("science.json") == {}


def test_no_new_words_json_row():
    rows = json.load(open(os.path.join(ROOT, "moonlight", "words.json"), encoding="utf-8"))
    assert not [r for r in rows if "science.py" in r["file"] or "app/words/science" in r["key"]]


# ---------------------------------------------------------------- the data, drawn from the imported words
def protein_science_label(which):
    from moonlight.protein_page import P10
    return {"uniprot": P10}[which]


def data_for(slug):
    from moonlight.app.panels import science
    row = protein_science.row_for_slug(slug)
    symbol = slug.upper()
    answer = {"kind": "protein", "name": symbol, "url": science.PAGE + slug,
              "science": {"row": row, "sources": []}}
    return science.data(answer)


def test_the_data_uses_the_imported_words(monkeypatch):
    monkeypatch.setenv(protein_science.SETTING, "1")
    d = data_for("erbb2")
    assert d["title"] == science_box.TITLE and d["line"] == science_box.LINE
    assert d["ids_heading"] == science_box.IDS_HEADING
    assert d["structures"]["heading"] == science_box.STRUCTURES_HEADING
    assert d["sites"]["heading"] == science_box.SITES_HEADING
    labels = [r["label"] for r in d["ids"]]
    assert labels == [science_box.ENSEMBL_ID, protein_science_label("uniprot"), science_box.HGNC_ID,
                      science_box.ALPHAFOLD_ID]
    assert [s["text"] for s in d["sizes"]] == [science_box.LENGTH.format(n="1,255"),
                                               science_box.MASS.format(n="137,910")]
    assert d["sources"] == [{"line": line["line"], "url": line["url"]}
                            for line in protein_science_mcp.source_lines("P04626")]
    assert d["structures"]["all"]["text"].startswith("All ")
    assert d["structures"]["all"]["url"] == science_box.UNIPROT_STRUCTURES.format(id="P04626")
    ranks = [i["id"] for i in d["structures"]["items"]]
    row = protein_science.row_for_slug("erbb2")
    assert ranks == [s["pdb_id"] for s in sorted(row["structures"], key=lambda s: s["rank"])][:5]
    assert [i["text"] for i in d["sites"]["items"]] == [
        science_box._place(s) + (science_box.DOT + (science_box.ACTIVE if s["kind"] == "active" else s["ligand"])
                                 if (s["kind"] == "active" or s.get("ligand")) else "")
        for s in science_box.shown_sites(row)]


def test_the_empty_lines_are_scienceboxs_own(monkeypatch):
    from moonlight.app.panels import science
    monkeypatch.setenv(protein_science.SETTING, "1")
    row = dict(protein_science.row_for_slug("erbb2"), structures=[], structures_total=0, sites=[])
    d = science.data({"kind": "protein", "name": "ERBB2", "url": science.PAGE + "erbb2",
                      "science": {"row": row, "sources": []}})
    assert d["structures"]["empty"] == science_box.NO_STRUCTURE.format(symbol="ERBB2") and not d["structures"]["items"]
    assert d["sites"]["empty"] == science_box.NO_SITE.format(symbol="ERBB2") and not d["sites"]["items"]


@pytest.mark.parametrize("answer", [
    {"kind": "protein", "name": "HTT", "url": "https://moonlightclues.com/protein/htt", "science": None},
    {"kind": "protein", "name": "ERBB2", "url": "https://moonlightclues.com/protein/erbb2"},
    {"error": "no_match"}, "text", None, {"science": {"row": None, "sources": []}}])
def test_no_data_unless_science_is_there(answer):
    from moonlight.app.panels import science
    assert science.data(answer) is None


# ---------------------------------------------------------------- 5. links
def urls(value):
    if isinstance(value, dict):
        for k, v in value.items():
            if k == "url" and isinstance(v, str) and v:
                yield v
            else:
                yield from urls(v)
    elif isinstance(value, list):
        for v in value:
            yield from urls(v)


def test_every_link_goes_to_an_allowed_host(monkeypatch):
    from urllib.parse import urlparse
    monkeypatch.setenv(protein_science.SETTING, "1")
    doc = protein_science._document()["proteins"]
    slug_of = {pid: slug for slug, pid in protein_science._ids_by_slug().items()}
    checked = 0
    for pid in doc:
        if pid not in slug_of:
            continue
        found = list(urls(data_for(slug_of[pid])))
        assert found, slug_of[pid]
        for url in found:
            parts = urlparse(url)
            assert parts.scheme == "https" and parts.hostname in science_box.ALLOWED_HOSTS, (slug_of[pid], url)
            checked += 1
    assert checked > 100


def test_a_link_off_the_list_is_dropped(monkeypatch):
    from moonlight.app.panels import science
    monkeypatch.setenv(protein_science.SETTING, "1")
    monkeypatch.setattr(science_box, "UNIPROT_ENTRY", "https://evil.example/{id}")
    d = data_for("erbb2")
    assert all(not r["url"] for r in d["ids"] if r["label"] == protein_science_label("uniprot"))
    assert "evil.example" not in json.dumps(d)
    assert science.HOSTS == list(science_box.ALLOWED_HOSTS)


# ---------------------------------------------------------------- 6. a real browser
def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    found = "require('fs').accessSync(require('playwright').chromium.executablePath())"
    if subprocess.run([node, "-e", found], capture_output=True).returncode:
        pytest.skip("needs playwright's chromium installed (CI installs it)")
    return node


PROBE = r"""
const {chromium}=require("playwright");
const fs=require("fs");
const plan=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const panel=fs.readFileSync(plan.panel,"utf8");
const HOST=`<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0}
iframe{display:block;border:0;width:100vw;height:3000px}</style></head><body><iframe id="f" src="/panel.html"></iframe>
<script>
const run=JSON.parse(decodeURIComponent(location.hash.slice(1)));
window.opened=[];
const f=document.getElementById("f");
const send=(m)=>f.contentWindow.postMessage(Object.assign({jsonrpc:"2.0"},m),"*");
addEventListener("message",(e)=>{const m=e.data;if(!m||m.jsonrpc!=="2.0"||e.source!==f.contentWindow)return;
  if(m.method==="ui/initialize")send({id:m.id,result:{protocolVersion:"2026-01-26",hostInfo:{name:"probe",version:"1"},
    hostCapabilities:run.caps||{},hostContext:run.ctx||{}}});
  else if(m.method==="ui/notifications/initialized")send({method:"ui/notifications/tool-result",params:run.result});
  else if(m.method==="ui/open-link"){window.opened.push(m.params.url);send({id:m.id,result:{}})}
  else if(m.id!==undefined)send({id:m.id,result:{}})});
</script></body></html>`;
const LOOK=()=>{
  const q=(s)=>document.querySelector(s),all=(s)=>[...document.querySelectorAll(s)];
  const vis=(el)=>{const r=el.getBoundingClientRect();return r.width>0&&r.height>0};
  const taps=all("#mf a, #mf button, #mf summary").filter(vis);
  return {shown:!q("#mf-body").hidden,
    folds:all("details.sci-fold").map((d)=>({id:d.id,open:d.open})),
    scrollWidth:document.documentElement.scrollWidth,clientWidth:document.documentElement.clientWidth,
    bodyScrollWidth:document.body.scrollWidth,
    taps:taps.length,
    small:taps.filter((e)=>e.getBoundingClientRect().height<43.5).map((e)=>e.outerHTML.slice(0,90)),
    outside:taps.filter((e)=>{const r=e.getBoundingClientRect();return r.right>document.documentElement.clientWidth+0.5||r.left<-0.5}).map((e)=>e.outerHTML.slice(0,90)),
    hrefs:all("#mf a").filter((a)=>a.id!=="mf-page").map((a)=>a.getAttribute("data-url")||a.href),
    text:document.body.innerText}};
(async()=>{
  const browser=await chromium.launch();const out=[];
  for(const run of plan.runs){
    const ctx=await browser.newContext({viewport:{width:run.width,height:900},colorScheme:run.mode});
    const page=await ctx.newPage();
    await page.route("**/*",(r)=>{const u=r.request().url();
      if(u.startsWith("http://app.test/panel.html"))return r.fulfill({contentType:"text/html",body:panel});
      if(u.startsWith("http://app.test/"))return r.fulfill({contentType:"text/html",body:HOST});
      return r.abort()});
    await page.goto("http://app.test/host.html#"+encodeURIComponent(JSON.stringify(run)));
    const frame=page.frames().find((fr)=>fr.url().endsWith("/panel.html"));
    let closed,open;
    try{await frame.waitForSelector("#mf-body:not([hidden])",{timeout:8000});await page.waitForTimeout(250);
      closed=await frame.evaluate(LOOK);
      await frame.evaluate(()=>document.querySelectorAll("details.sci-fold").forEach((d)=>{d.open=true}));
      await page.waitForTimeout(150);open=await frame.evaluate(LOOK);
      const link=await frame.$("#sci-structures-body a");
      if(link){await link.click();await page.waitForTimeout(150);open.opened=await page.evaluate(()=>window.opened)}}
    catch(e){closed=closed||{timedOut:true};open=open||{timedOut:true}}
    out.push({width:run.width,mode:run.mode,closed:closed,open:open});await ctx.close()}
  await browser.close();process.stdout.write(JSON.stringify(out));
})().catch((e)=>{console.error(e&&e.stack||e);process.exit(1)});
"""


@pytest.fixture
def probe(site, tmp_path):
    node = _node()
    made = built(site, True, True)

    async def go():
        async with Client(made) as client:
            return json.loads(exact(await client.call_tool(TOOL, {"symbol": "ERBB2", "section": "science"})))
    result = anyio.run(go)
    from moonlight.app import frame
    from moonlight.app.panels import science
    (tmp_path / "panel.html").write_text(frame.html_text(science.PANEL), encoding="utf-8")
    runs = [{"width": w, "mode": m, "caps": {"openLinks": {}}, "ctx": {"theme": m}, "result": result}
            for w in (320, 390) for m in ("light", "dark")]
    (tmp_path / "plan.json").write_text(json.dumps({"panel": str(tmp_path / "panel.html"), "runs": runs}),
                                        encoding="utf-8")
    (tmp_path / "probe.js").write_text(PROBE, encoding="utf-8")
    done = subprocess.run([node, str(tmp_path / "probe.js"), str(tmp_path / "plan.json")], capture_output=True,
                          text=True, cwd=ROOT, timeout=240)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_browser_closed_until_tapped_then_every_fold_open(probe):
    assert {(r["width"], r["mode"]) for r in probe} == {(w, m) for w in (320, 390) for m in ("light", "dark")}
    for run in probe:
        assert run["closed"].get("shown") and not run["closed"].get("timedOut"), run
        assert [f["open"] for f in run["closed"]["folds"]] == [False, False, False]
        assert [f["open"] for f in run["open"]["folds"]] == [True, True, True]
        text = run["open"]["text"]
        for word in (science_box.TITLE, science_box.LINE, science_box.IDS_HEADING, science_box.STRUCTURES_HEADING,
                     science_box.SITES_HEADING, protein_science_mcp.SOURCE_UNIPROT, protein_science_mcp.SOURCE_PDB):
            assert word in text, (run["width"], word)


def test_browser_no_sideways_scroll_and_every_tap_is_44px(probe):
    for run in probe:
        for state in ("closed", "open"):
            got = run[state]
            where = (run["width"], run["mode"], state)
            assert got["scrollWidth"] <= got["clientWidth"] and got["bodyScrollWidth"] <= got["clientWidth"], where
            assert got["taps"] >= 3 and not got["small"], (where, got["small"])
            assert not got["outside"], (where, got["outside"])
    assert max(r["open"]["taps"] for r in probe) > 10  # the links are really there when open


def test_browser_links_only_to_allowed_hosts_and_open_through_the_host(probe):
    from urllib.parse import urlparse
    for run in probe:
        hrefs = [h for h in run["open"]["hrefs"] if h]
        assert hrefs
        for href in hrefs:
            assert urlparse(href).hostname in science_box.ALLOWED_HOSTS, href
        assert len(run["open"]["opened"]) == 1  # one tap, one open-link to the host
        assert urlparse(run["open"]["opened"][0]).hostname in science_box.ALLOWED_HOSTS
