"""Ticket APP2. The trials panel on the shared frame (moonlight/app/panels/trials.py), for moonlight_find_trials.

Made-up data only: the small trials file of tests/trials1 (multiple sclerosis: 5 recruiting and 1 by invitation,
breast cancer: 1,205, a disease with none), through mcp's in-process Client. Every expected number is worked out
here from the file (test_zz_mcptrials1_find_trials's own helpers), never read back from the panel. No network:
the real-browser check answers every request itself and refuses anything outside.

The cases: the panel's data is the answer's own (no new field); the count line and its checked date; the filter's
counts; the first 3 trials, "Show all" up to 10 (ticket APP9: no caution on the panel); the empty state from the answer; the taps (a trial number
goes to ClinicalTrials.gov, a title to Moonlight, both through the host); the switch off changes nothing; and the
text answer is byte for byte the tool's own with the switch on.
"""

import json
import pathlib
import shutil
import subprocess
import sys

import anyio
import pytest
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "trials1"))
import trials1_helper as helper  # noqa: E402

from moonlight import data_json, disease_page, mcp_server, medicine_page, trials_page  # noqa: E402
from test_app_frame_app1 import first_view_limit  # noqa: E402
from test_zz_mcptrials1_find_trials import (ON, TOOL, find, made, run, shown_of, site,  # noqa: E402,F401
                                              switch_on)

SETTING = "MCP_APP_ENABLED"
MS, BREAST, EMPTY = helper.MS, helper.BREAST, helper.EMPTY
DATE = "7 December 2026"  # the small trials file's checked date, as the website writes it


def modules():
    from moonlight.app import frame, panels
    from moonlight.app.panels import trials
    return frame, panels, trials


def app_on(monkeypatch):
    monkeypatch.setenv(SETTING, "1")
    return switch_on(monkeypatch)


def panel_data(answer):
    _frame, _panels, trials = modules()
    return trials.data(answer)


# ---------------------------------------------------------------- the data: the answer's own
def test_the_data_is_the_answers_own_trials_with_their_countries(site, monkeypatch):
    answer = find(switch_on(monkeypatch), "multiple sclerosis")
    data = panel_data(answer)
    assert [t["nct_id"] for t in data["trials"]] == [t["nct_id"] for t in answer["trials"]] and len(data["trials"]) == 6
    for mine, theirs in zip(data["trials"], answer["trials"]):
        assert set(mine) == {"nct_id", "title", "meta", "url", "moonlight_url", "countries"}
        assert mine["title"] == theirs["title"] and mine["countries"] == theirs["countries"]
        assert mine["url"] == theirs["url"] and mine["moonlight_url"] == theirs["moonlight_url"]
        assert mine["url"].startswith("https://clinicaltrials.gov/")
        assert mine["moonlight_url"].startswith(data_json.SITE + "/")
        assert mine["meta"].startswith(theirs["phase"])
        if theirs["start_year"]:
            assert mine["meta"].endswith(trials_page.STARTED.format(year=theirs["start_year"]))
    assert "caution" not in data and "follow_up" not in data  # ticket APP9: the caution stays in the text answer
    assert data["note"] == ""


def test_the_count_line_has_the_count_the_invitations_and_the_checked_date(site, monkeypatch):
    rows = site
    answer = find(switch_on(monkeypatch), "multiple sclerosis")
    recruiting = [n for n in shown_of(rows, MS) if "by invitation" not in rows[n]["title"]]
    assert answer["recruiting"] == len(recruiting) == 5
    assert panel_data(answer)["count_line"] == f"5 trials are recruiting. 1 more is by invitation only. Checked on {DATE}."
    one = dict(answer, recruiting=1, by_invitation=0)
    assert panel_data(one)["count_line"] == f"1 trial is recruiting. Checked on {DATE}."


def test_the_count_line_changes_when_a_country_is_picked(site, monkeypatch):
    """Ticket APP6: each country in the filter carries its own count line, worked out from the whole trials file
    (here from the file itself), so picking a country changes the line; All countries keeps the answer's own."""
    rows = site
    answer = find(switch_on(monkeypatch), "multiple sclerosis")
    data = panel_data(answer)
    scopes = {s["name"]: s for s in data["scopes"]}
    assert data["scopes"][0]["name"] == "" and scopes[""]["line"] == data["count_line"]
    assert scopes[""]["n"] == len(shown_of(rows, MS))
    countries = sorted({c for n in shown_of(rows, MS) for c in rows[n]["countries"]})
    assert sorted(k for k in scopes if k) == countries
    differs = 0
    for country in countries:
        there = shown_of(rows, MS, country)
        invited = [n for n in there if "by invitation" in rows[n]["title"]]
        recruiting = len(there) - len(invited)
        say = "1 trial is recruiting." if recruiting == 1 else f"{recruiting} trials are recruiting."
        more = ("" if not invited else "1 more is by invitation only. " if len(invited) == 1
                else f"{len(invited)} more are by invitation only. ")
        assert scopes[country]["n"] == len(there)
        assert scopes[country]["line"] == f"{say} {more}Checked on {DATE}.", country
        assert scopes[country]["page"].startswith(data_json.SITE + "/trials/")
        differs += scopes[country]["line"] != data["count_line"]
    assert differs  # at least one country's line is not the whole list's
    assert scopes["France"]["line"] != data["count_line"]


def test_the_empty_state_is_the_answers_own_note(site, monkeypatch):
    answer = find(switch_on(monkeypatch), EMPTY)
    assert answer["trials"] == [] and answer["note"].startswith("No trials are recruiting for ")
    data = panel_data(answer)
    assert data["trials"] == [] and data["note"] == answer["note"] and "caution" not in data
    assert data["count_line"] == f"Checked on {DATE}."  # ticket APP9: the checked date alone


def test_no_panel_data_for_an_error_or_an_answer_it_cannot_read(site, monkeypatch):
    assert panel_data({"error": "no_match"}) is None
    assert panel_data({"kind": "trials"}) is None
    answer = find(switch_on(monkeypatch), "multiple sclerosis")
    assert panel_data(dict(answer, checked_on="")) is None


def test_every_new_word_is_in_the_words_file_signed_and_the_rest_is_reused():
    """Ticket APP6: signed by Shreshth on 14 Dec 2026; "Country" and "Show all {n}" are the site's own now."""
    frame, _panels, trials = modules()
    path = pathlib.Path(__file__).resolve().parent.parent / "moonlight" / "app" / "words" / "trials.json"
    said = json.loads(path.read_text(encoding="utf-8"))
    assert said["signed"] is True and all(w["signed"] is True for w in said["words"])
    page = frame.html_text(trials.PANEL)
    for key in ("show_fewer", "country_option"):
        assert said["words"] and trials.WORDS[key] in page
    assert "country_label" not in trials.WORDS and "show_all" not in trials.WORDS
    assert f">{trials_page.COUNTRY_LABEL}</label>" in page and json.dumps(medicine_page.SHOW_ALL) in page
    assert trials_page.ALL_COUNTRIES in page and trials_page.STARTED not in page  # the year is worked out on the server


# ---------------------------------------------------------------- the hook
def test_the_switch_on_the_panel_is_served_and_the_text_answer_is_unchanged(site, monkeypatch):
    frame, _panels, trials = modules()
    off = run(switch_on(monkeypatch), [(TOOL, {"disease": "multiple sclerosis"})], raw=True)[0]
    monkeypatch.setenv(SETTING, "1")
    server = mcp_server.build()

    async def go():
        async with Client(server) as client:
            listed = {t.name: t for t in (await client.list_tools()).tools}
            read = await client.read_resource(trials.URI)
            got = await client.call_tool(TOOL, {"disease": "multiple sclerosis"})
            return listed, read, got
    listed, read, got = anyio.run(go)
    assert listed[TOOL].meta["ui"]["resourceUri"] == trials.URI
    assert read.contents[0].text == frame.html_text(trials.PANEL)
    assert got.content == off.content and got.structured_content == off.structured_content
    meta = got.meta[frame.DATA_KEY]
    assert meta["panel"]["trials"] and meta["page"] == got.structured_content["url"]
    assert set(meta) == {"page", "panel"}  # ticket APP9: no follow-up


def test_the_switch_off_nothing_is_added(site, monkeypatch):
    monkeypatch.delenv(SETTING, raising=False)
    got = run(switch_on(monkeypatch), [(TOOL, {"disease": "multiple sclerosis"})], raw=True)[0]
    assert not got.meta or "moonlight/app" not in got.meta


# ---------------------------------------------------------------- in a real browser
PROBE = r"""
const {chromium}=require("playwright");const fs=require("fs");
const plan=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const panel=fs.readFileSync(plan.panel,"utf8");
const HOST=`<!DOCTYPE html><html><body><iframe id="f" src="/panel.html" style="border:0;width:100vw;height:1600px"></iframe>
<script>
const run=JSON.parse(decodeURIComponent(location.hash.slice(1)));const f=document.getElementById("f");
window.__opened=[];
const send=(m)=>f.contentWindow.postMessage(Object.assign({jsonrpc:"2.0"},m),"*");
addEventListener("message",(e)=>{const m=e.data;if(!m||m.jsonrpc!=="2.0"||e.source!==f.contentWindow)return;
  if(m.method==="ui/initialize")send({id:m.id,result:{protocolVersion:"2026-01-26",hostInfo:{name:"probe",version:"1"},
    hostCapabilities:{openLinks:{}},hostContext:{theme:"light"}}});
  else if(m.method==="ui/notifications/initialized")send({method:"ui/notifications/tool-result",params:run.result});
  else if(m.method==="ui/open-link"){window.__opened.push(m.params.url);send({id:m.id,result:{}})}
  else if(m.id!==undefined)send({id:m.id,result:{}})});
</script></body></html>`;
(async()=>{
  const browser=await chromium.launch();const out=[];
  for(const run of plan.runs){
    const page=await(await browser.newContext({viewport:{width:run.width,height:900}})).newPage();const outside=[];
    await page.route("**/*",(r)=>{const u=r.request().url();
      if(u.startsWith("http://app.test/panel.html"))return r.fulfill({contentType:"text/html",body:panel});
      if(u.startsWith("http://app.test/"))return r.fulfill({contentType:"text/html",body:HOST});
      outside.push(u);return r.abort()});
    await page.goto("http://app.test/host.html#"+encodeURIComponent(JSON.stringify(run)));
    const f=page.frames().find((fr)=>fr.url().endsWith("/panel.html"));
    await f.waitForSelector("#mf-body:not([hidden])",{timeout:20000});
    const look=()=>f.evaluate(()=>({
      count:document.getElementById("tp-count").textContent,
      options:[...document.querySelectorAll("#tp-country option")].map((o)=>o.textContent),
      pickHidden:document.getElementById("tp-pick").hidden,
      ids:[...document.querySelectorAll(".tp-nct")].map((a)=>a.textContent),
      metas:[...document.querySelectorAll(".tp-meta span")].map((a)=>a.textContent),
      titles:[...document.querySelectorAll(".tp-title")].map((a)=>a.textContent),
      more:document.getElementById("tp-more").hidden?"":document.getElementById("tp-more").textContent,
      cut:[...document.querySelectorAll("#tp-cut .mf-cut")].map((e)=>e.textContent),
      note:document.getElementById("tp-note").hidden?"":document.getElementById("tp-note").textContent,
      caution:!!document.getElementById("tp-caution"),
      scrollW:document.documentElement.scrollWidth,clientW:document.documentElement.clientWidth,
      height:Math.ceil(document.getElementById("mf").getBoundingClientRect().height),
      taps:[...document.querySelectorAll("a,button,select")].filter((e)=>e.getBoundingClientRect().height>0&&!e.closest("details"))
        .map((e)=>({tag:e.tagName,cls:e.className,h:e.getBoundingClientRect().height}))}));
    const r={name:run.name,width:run.width,first:await look(),outside};
    if(run.steps){
      if(!await f.$("#tp-more:not([hidden])")){r.noMore=true}
      else{await f.click("#tp-more");await page.waitForTimeout(50);r.all=await look();
        await f.click("#tp-more");await page.waitForTimeout(50);r.again=await look()}
      if(run.country){await f.selectOption("#tp-country",run.country);await page.waitForTimeout(50);r.filtered=await look()}
      await f.click(".tp-nct");await page.waitForTimeout(80);await f.click(".tp-title");await page.waitForTimeout(80);
      r.opened=await page.evaluate(()=>window.__opened);r.frameUrl=f.url()}
    out.push(r)}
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


def browse(site, monkeypatch, tmp_path, runs):
    """Each run: a disease and a width (and whether to tap). The panel, opened with the real tool result."""
    node = _node()
    frame, _panels, trials = modules()
    server = app_on(monkeypatch)
    plans = []
    for run_ in runs:
        got = run(server, [(TOOL, {"disease": run_["disease"]})], raw=True)[0]
        result = {"content": [{"type": "text", "text": "{}"}], "structuredContent": got.structured_content,
                  "_meta": got.meta}
        plans.append({**run_, "result": result})
    (tmp_path / "panel.html").write_text(frame.html_text(trials.PANEL), encoding="utf-8")
    (tmp_path / "plan.json").write_text(json.dumps({"panel": str(tmp_path / "panel.html"), "runs": plans}),
                                        encoding="utf-8")
    (tmp_path / "probe.js").write_text(PROBE, encoding="utf-8")
    env = {**__import__("os").environ, "NODE_PATH": subprocess.run(
        ["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()}
    done = subprocess.run([node, str(tmp_path / "probe.js"), str(tmp_path / "plan.json")], capture_output=True,
                          text=True, env=env, timeout=240)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_in_a_browser_the_first_view_the_filter_show_all_and_the_taps(site, monkeypatch, tmp_path):
    rows = site
    ms = [rows[n] for n in shown_of(rows, MS)]
    france = [r for r in ms if "France" in r["countries"]]
    out = browse(site, monkeypatch, tmp_path, [
        {"name": "ms", "disease": "multiple sclerosis", "width": 390, "steps": True, "country": "France"},
        {"name": "ms320", "disease": "multiple sclerosis", "width": 320},
        {"name": "empty", "disease": EMPTY, "width": 390},
        {"name": "breast", "disease": "breast cancer", "width": 390, "steps": True}])
    one, narrow, empty, breast = out
    assert all(r["outside"] == [] for r in out)

    # the first view: the count line, the filter, the first 3 trials, Show all, no caution; at most 460 px at 390 wide
    first = one["first"]
    assert first["count"] == f"5 trials are recruiting. 1 more is by invitation only. Checked on {DATE}."
    assert len(first["ids"]) == 3 and len(first["titles"]) == 3 and first["more"] == "Show all 6"
    limit = first_view_limit()
    assert first["height"] <= limit and breast["first"]["height"] <= limit, (first["height"], breast["first"]["height"])
    assert first["options"][0] == f"All countries ({len(ms)})"
    by_country = {}
    for r in ms:
        for c in r["countries"]:
            by_country[c] = by_country.get(c, 0) + 1
    assert first["options"][1:] == [f"{c} ({n})" for c, n in sorted(by_country.items(), key=lambda kv: (-kv[1], kv[0]))]
    assert first["caution"] is False
    assert all(m.startswith("Phase") and "Started 2026" in m for m in first["metas"])
    assert all(t["h"] >= 44 for t in first["taps"])
    assert first["scrollW"] <= first["clientW"] and narrow["first"]["scrollW"] <= narrow["first"]["clientW"]

    # Show all opens the rest (6 here), Show fewer goes back to 3
    assert len(one["all"]["ids"]) == 6 and one["all"]["more"] == "Show fewer"
    assert len(one["again"]["ids"]) == 3 and one["again"]["more"] == "Show all 6"

    # the filter: France's own trials, and its own Show all
    assert len(one["filtered"]["ids"]) == min(3, len(france))
    # ticket APP6: picking a country changes the count line to that country's own
    france_line = panel_data(find(switch_on(monkeypatch), "multiple sclerosis"))["scopes"]
    france_line = next(s["line"] for s in france_line if s["name"] == "France")
    assert one["filtered"]["count"] == france_line != first["count"]
    france_n = next(s["n"] for s in panel_data(find(switch_on(monkeypatch), "multiple sclerosis"))["scopes"]
                    if s["name"] == "France")
    assert one["filtered"]["more"] == (f"Show all {france_n:,}" if france_n > 3 else "")  # APP7 C4: true total

    # taps open the right places, through the host, and the panel never navigates
    nct = one["first"]["ids"][0]
    assert one["opened"][0].startswith("https://clinicaltrials.gov/") and nct in one["opened"][0]
    assert one["opened"][1].startswith(data_json.SITE + "/")
    assert one["frameUrl"].endswith("/panel.html")

    # no trials: the checked date, the answer's note, no filter, no list, no caution
    assert empty["first"]["ids"] == [] and empty["first"]["pickHidden"] and empty["first"]["more"] == ""
    assert empty["first"]["note"].startswith("No trials are recruiting for ")
    assert empty["first"]["count"] == f"Checked on {DATE}." and empty["first"]["caution"] is False

    # 1,205 trials: only the answer's 50 are read; Show all names the true total (APP7 C4) and opens 10
    assert len(breast["first"]["ids"]) == 3 and breast["first"]["more"] == "Show all 1,205"
    assert len(breast["all"]["ids"]) == 10
    # past 10 of 1,205, "Showing 10 of 1,205." (protein_page.P9); the footer's See the full page goes further
    assert breast["first"]["cut"] == [] and breast["all"]["cut"] == ["Showing 10 of 1,205."]
    assert one["all"]["cut"] == []  # all 6 shown: nothing cut short
