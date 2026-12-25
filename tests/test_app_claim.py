"""Ticket APP3 (layout: ticket APP9). The claim panel (moonlight/app/panels/claim.py) for moonlight_check_claim.

The panel reads only fields the claim answer already has; no new data field. The frame takes the panel's own
"page" (the disease page's address) because the claim answer has no top-level url. No network, no server:
answers are built by hand in the shape claim_check.answer() returns (checked in test_zz_check1_claim.py).
APP9: a mark, a headline and one small line per standing; Medicine, Disease and Sources rows; a hand check only when
one exists. Every standing's mark and headline in both hosts: test_app_hosts_app7.py.
"""

import json
import pathlib
import shutil
import subprocess
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from moonlight import claim_check, data_json  # noqa: E402

SITE = data_json.SITE
DISEASE = {"id": "MONDO_1", "name": "Acute myeloid leukemia", "url": SITE + "/disease/acute-myeloid-leukemia"}
MEDICINE = {"id": "CHEMBL1336", "name": "Sorafenib", "url": SITE + "/medicine/sorafenib"}
NO_CHECK = "No hand check on record for this pair."
SOURCES = [{"name": "Open Targets", "used_for": "Diseases, medicines, proteins, links", "licence": "CC0 1.0."}]


def mods():
    from moonlight.app import frame
    from moonlight.app.panels import claim
    return frame, claim


def answer(standing, **extra):
    base = {"safety": data_json.SAFETY_LINE, "kind": "claim_check", "medicine": MEDICINE, "disease": DISEASE,
            "standing": {"value": standing, "means": claim_check.means(standing)},
            "evidence": {"page": DISEASE["url"], "box": None, "links": []},
            "hand_checks": [], "hand_checks_note": NO_CHECK, "release": "Open Targets 26.12",
            "release_read_on": "2026-12-06", "build": "0", "sources": SOURCES}
    base.update(extra)
    return base


def with_evidence(standing):
    return answer(standing, evidence={
        "page": DISEASE["url"] + "?tab=trials", "box": "main", "phase": "Phase 3",
        "links": ["https://clinicaltrials.gov/study/NCT07264010", "https://example.org/label.pdf"],
        "trials": [{"nct_id": "NCT07264010", "url": "https://clinicaltrials.gov/study/NCT07264010"},
                   {"nct_id": "NCT01371981", "url": "https://clinicaltrials.gov/study/NCT01371981"}]})


CHECKED = {"list": "withdrawals", "id": "C-12", "date": "2026-11-23", "link": "https://example.org/w",
           "quote": "A label quote."}


def handed(a):
    """What the frame hands the panel (frame.result_data's shape)."""
    frame, claim = mods()
    return frame.result_data(a, claim.data(a))


HEADLINES = {"approved": "Approved", "approved_narrower": "Approved for a narrower disease",
             "approved_wider_group": "Approved for a wider group", "in_trials": "In trials", "new_clue": "New clue",
             "looks_like_a_mistake": "Looks like a mistake", "no_regulator_record": "No regulator record",
             "left_out": "Left out of this page", "not_on_page": "Not on this page", "no_match": "No match",
             "supports_the_treatment": "Not a treatment for this disease."}  # SAFE8
SMALL = {"approved": "in at least one country", "approved_narrower": "", "approved_wider_group": "",
         "in_trials": "", "new_clue": "approved for another disease, no recorded link to this one",
         "looks_like_a_mistake": "in the database; the official label is for a different disease",
         "no_regulator_record": "the database lists it as approved", "left_out": "",
         "not_on_page": "no tab or box lists this medicine",
         "no_match": "Moonlight could not find that medicine or disease",
         "supports_the_treatment": "Supports the treatment. It is not the treatment."}  # SAFE8


def test_the_panel_is_found_and_is_the_claim_tool_s():
    frame, claim = mods()
    from moonlight.app import panels
    assert "claim" in panels.names()
    assert claim.PANEL.tool == claim_check.TOOL == "moonlight_check_claim"
    assert claim.PANEL.uri == "ui://moonlight/app/claim-4.html" and claim.PANEL.csp == {}
    assert "const PANEL=" in claim.PANEL.script
    text = frame.html_text(claim.PANEL)
    assert data_json.SAFETY_LINE not in text and "https://cdn" not in text  # APP9: no safety line in the panel


def test_the_words_file_is_signed_and_the_headlines_reuse_the_disease_page_s():
    """APP9: the new headlines and small lines signed by Shreshth on 15 Dec 2026; the four the disease page has a
    title for reuse that title; the rows' labels are signed site words."""
    from moonlight import disease_page, medicine_page
    from moonlight.app import frame
    data = json.loads((ROOT / "moonlight/app/words/claim.json").read_text(encoding="utf-8"))
    assert data["ticket"] == "APP3" and data["signed"] is True
    assert data["words"] and all(w["signed"] is True for w in data["words"])
    _frame, claim = mods()
    assert claim.HEADLINES == HEADLINES
    assert claim.HEADLINES["approved"] == disease_page.TAB_NAMES["approved"]
    assert claim.HEADLINES["in_trials"] == disease_page.TAB_NAMES["trials"]
    assert claim.HEADLINES["approved_narrower"] == disease_page.NARROWER_TITLE
    assert claim.HEADLINES["approved_wider_group"] == disease_page.WIDER_TITLE
    assert {k: claim.SMALL.get(k, "") for k in SMALL if k != "in_trials"} == {k: v for k, v in SMALL.items()
                                                                              if k != "in_trials"}
    assert (medicine_page.W47, disease_page.W106, frame.WORDS["sources"]) == ("Medicine", "Disease", "Sources")
    for gone in ("medicine", "disease", "phase", "source_links", "no_source_links", "follow_up"):
        assert gone not in claim.WORDS  # APP9: words no longer shown are gone
    assert set(claim.HEADLINES) == set(claim_check.STANDINGS) | {"no_match"}


@pytest.mark.parametrize("standing", claim_check.STANDINGS)
def test_every_standing_has_panel_data_with_its_headline_and_small_line(standing):
    _frame, claim = mods()
    got = claim.data(answer(standing))
    assert got["standing"] == standing and got["headline"] == HEADLINES[standing]
    assert got["small"] == SMALL[standing]
    assert got["medicine"] == {"name": "Sorafenib", "url": MEDICINE["url"]}
    assert got["disease"] == {"name": DISEASE["name"], "url": DISEASE["url"]}
    assert got["open_page"] == DISEASE["url"]
    assert got["links"] == [] and got["checks"] == []
    assert standing in claim.MARK_SHAPES


def test_evidence_links_named_by_short_name_phase_and_hand_checks_come_from_the_answer_alone():
    _frame, claim = mods()
    got = claim.data(with_evidence("in_trials") | {"hand_checks": [CHECKED], "hand_checks_note": None})
    assert got["open_page"] == DISEASE["url"] + "?tab=trials"
    assert got["small"] == "Phase 3"  # in trials: the answer's phase
    assert got["links"] == [  # a trial link once, in answer order; a trial by its number, else the link's host
        {"name": "NCT07264010", "url": "https://clinicaltrials.gov/study/NCT07264010"},
        {"name": "example.org", "url": "https://example.org/label.pdf"},
        {"name": "NCT01371981", "url": "https://clinicaltrials.gov/study/NCT01371981"}]
    assert got["checks"] == [dict(CHECKED, link_name="example.org")]


def test_signed_short_names_for_the_regulators():
    _frame, claim = mods()
    named = claim.named_links(["https://www.accessdata.fda.gov/a", "https://www.fda.gov/b",
                               "https://dailymed.nlm.nih.gov/c", "https://www.ema.europa.eu/d",
                               "https://www.pmda.go.jp/e", "https://notfda.gov.example/f"])
    assert [n["name"] for n in named] == ["FDA", "FDA 2", "DailyMed", "EMA", "PMDA", "notfda.gov.example"]
    assert (data_json.FDA["name"], data_json.EMA["name"], data_json.PMDA["name"]) == ("FDA", "EMA", "PMDA")


def test_a_medicine_with_no_page_has_no_link_and_hostile_links_are_dropped():
    _frame, claim = mods()
    a = answer("left_out", medicine={"id": "CHEMBL9", "name": None, "url": None})
    a["evidence"]["links"] = ["javascript:alert(1)", "http://insecure.example/x", 5, "https://ok.example/x"]
    got = claim.data(a)
    assert got["medicine"] == {"name": "CHEMBL9", "url": None}  # the id stands in for a missing name
    assert got["links"] == [{"name": "ok.example", "url": "https://ok.example/x"}]


def test_no_match_shows_its_mark_headline_and_small_line_and_other_answers_have_no_panel():
    _frame, claim = mods()
    said = {"error": "no_match", "message": 'No medicine page in Moonlight matches "zzz".', "how_to_fix": "Search."}
    got = claim.data(said)
    assert got == {"open_page": SITE + "/", "standing": "no_match", "headline": "No match",
                   "small": "Moonlight could not find that medicine or disease"}
    assert claim.data({**said, "error": "no_match_choices"})["standing"] == "no_match"
    for other in ({"error": "check_off", "message": "m", "how_to_fix": "h"}, {"kind": "disease"}, None, "x", {}):
        assert claim.data(other) is None


def test_every_mark_is_inline_svg_and_named_by_its_headline():
    _frame, claim = mods()
    assert 'setAttribute("aria-label",head)' in claim.PANEL.script and 'setAttribute("role","img")' in claim.PANEL.script
    for standing, shape in claim.MARK_SHAPES.items():
        assert "<script" not in shape and "href" not in shape and "on" not in shape.split('"')[0]
        assert shape.startswith(("<circle", "<path")), standing


# ---------------------------------------------------------------- in a real browser
PROBE = r"""
const {chromium}=require("playwright");const fs=require("fs");
const plan=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const panel=fs.readFileSync(plan.panel,"utf8");
const HOST=`<!DOCTYPE html><html><body><iframe id="f" src="/panel.html" style="border:0;width:100vw;height:2000px"></iframe>
<script>
const run=JSON.parse(decodeURIComponent(location.hash.slice(1)));
const f=document.getElementById("f");window.__opened=[];
const send=(m)=>f.contentWindow.postMessage(Object.assign({jsonrpc:"2.0"},m),"*");
addEventListener("message",(e)=>{const m=e.data;if(!m||m.jsonrpc!=="2.0"||e.source!==f.contentWindow)return;
  if(m.method==="ui/initialize")send({id:m.id,result:{protocolVersion:"2026-01-26",hostInfo:{name:"p",version:"1"},
    hostCapabilities:{openLinks:{}},hostContext:{theme:"light"}}});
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
    await page.waitForTimeout(200);
    const m=await frame.evaluate(()=>{
      const vis=(el)=>{const r=el.getBoundingClientRect();return r.width>0&&r.height>0};
      const d=document.documentElement;
      return {text:document.getElementById("mf-body").innerText,scrollW:d.scrollWidth,clientW:d.clientWidth,
        height:Math.ceil(document.getElementById("mf").getBoundingClientRect().height),
        links:[...document.querySelectorAll("#mf-body a")].filter(vis).map((a)=>({text:a.textContent,href:a.getAttribute("href"),h:a.getBoundingClientRect().height})),
        buttons:[...document.querySelectorAll("#mf-body button")].filter(vis).map((b)=>({text:b.textContent,h:b.getBoundingClientRect().height}))}});
    if(await frame.$("#mf-body .cl-more")){await frame.click("#mf-body .cl-more");await page.waitForTimeout(80);
      m.more=await frame.evaluate(()=>[...document.querySelectorAll("#cl-links .cl-a")].map((a)=>a.textContent))}
    if(m.links.length){await frame.click("#mf-body a:visible");await page.waitForTimeout(100)}
    m.opened=await page.evaluate(()=>window.__opened);m.outside=outside;m.name=run.name;m.width=run.width;
    out.push(m);await ctx.close()}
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
def browsed(tmp_path_factory):
    node = _node()
    frame, claim = mods()
    folder = tmp_path_factory.mktemp("app3")
    (folder / "panel.html").write_text(frame.html_text(claim.PANEL), encoding="utf-8")
    cases = {st: answer(st) for st in claim_check.STANDINGS}
    cases["trials_full"] = with_evidence("in_trials") | {"hand_checks": [CHECKED], "hand_checks_note": None}
    many = with_evidence("in_trials")
    many["evidence"]["links"] = [f"https://clinicaltrials.gov/study/NCT0000000{i}" for i in range(1, 6)]
    cases["many_links"] = many
    runs = []
    for name, a in cases.items():
        runs.append({"name": name, "width": 390, "result": {"content": [], "_meta": {frame.DATA_KEY: handed(a)}}})
    runs.append({**runs[list(cases).index("trials_full")], "name": "narrow", "width": 320})
    (folder / "plan.json").write_text(json.dumps({"panel": str(folder / "panel.html"), "runs": runs}))
    (folder / "probe.js").write_text(PROBE)
    done = subprocess.run([node, str(folder / "probe.js"), str(folder / "plan.json")], capture_output=True,
                          text=True, cwd=str(ROOT), timeout=200)
    assert done.returncode == 0, done.stderr
    return {r["name"]: r for r in json.loads(done.stdout)}


def test_browser_every_standing_shows_its_headline_and_no_hand_check_when_there_is_none(browsed):
    for standing in claim_check.STANDINGS:
        run = browsed[standing]
        assert run["text"].startswith(HEADLINES[standing]), (standing, run["text"])
        assert "Medicine\tSorafenib" in run["text"] or "Medicine\nSorafenib" in run["text"] or \
            "Medicine Sorafenib" in run["text"].replace("\n", " ").replace("\t", " ")
        assert run["height"] <= first_view_limit(), (standing, run["height"])  # the frame's first view
        assert NO_CHECK not in run["text"] and "Hand check" not in run["text"]  # a hand check only when one exists
        assert "Sources" not in run["text"].replace("See the full page", "")  # no links: no Sources row
        assert run["scrollW"] <= run["clientW"] and run["outside"] == []


def test_browser_evidence_hand_checks_and_taps(browsed):
    run = browsed["trials_full"]
    assert run["text"].startswith("In trials\nPhase 3")
    assert "NCT07264010" in run["text"] and "NCT01371981" in run["text"] and "example.org" in run["text"]
    assert "Hand check" in run["text"]
    assert "A label quote." in run["text"] and "C-12" in run["text"]
    assert "Read by hand on 23 November 2026 \u00b7 C-12" in " ".join(run["text"].split())  # APP10: date written out, then the id
    assert "Withdrawal" not in run["text"]  # no list name
    assert not any(l["text"].strip() == "C-12" for l in run["links"])  # the id is plain text until anchors exist
    assert all(link["h"] >= 44 for link in run["links"] if link["href"])
    assert run["opened"] and run["opened"][0].startswith("https://")  # a tap asks the host, never navigates
    assert browsed["narrow"]["scrollW"] <= browsed["narrow"]["clientW"]


def test_browser_past_three_links_the_rest_fold_behind_more_links(browsed):
    run = browsed["many_links"]
    # five links and the answer's two trial records: three shown, four folded
    assert [b["text"] for b in run["buttons"]] == ["More links (4)"] and run["buttons"][0]["h"] >= 44
    assert run["more"] == ["NCT00000001", "NCT00000002", "NCT00000003", "NCT00000004", "NCT00000005",
                           "NCT07264010", "NCT01371981"]


# ---------------------------------------------------------------- the real frame, on a real answer
sys.path.insert(0, str(HERE / "med3"))
import test_mcp_server_ag3 as ag3  # noqa: E402  (its small site)
from test_app_frame_app1 import first_view_limit  # noqa: E402
from test_zz_check1_claim import call, on, site  # noqa: E402,F401  (call and on: helpers; site: the fixture)

built = ag3.built


def test_the_real_frame_hands_back_the_panels_data_for_a_real_claim_answer(site, monkeypatch):
    """frame.result_data on moonlight_check_claim's own answer (no top-level url): the panel's open_page is the
    page, and the panel's data comes back whole, as the answer's own fields."""
    from moonlight import api
    frame, claim = mods()
    on(monkeypatch)
    slug = api._pages._all("select slug from page where slug is not null order by slug", ())[0]["slug"]
    page = claim_check.page_answer(api._pages.by_slug(slug))
    shown = next(one for tab in ("approved", "in_trials", "new_clues")
                 for one in (page["tabs"][tab] or {}).get("rows") or [] if api._medicines.by_id(one.get("id")))
    got = call([(claim_check.TOOL, {"medicine": shown["id"], "disease": page["id"]})])[0]
    assert got["kind"] == "claim_check" and "url" not in got
    panel = claim.data(got)
    out = frame.result_data(got, panel)
    assert out is not None
    assert out["page"] == panel["open_page"] and out["page"].startswith(data_json.SITE + "/disease/" + slug)
    assert out["panel"]["standing"] == got["standing"]["value"]
    assert out["panel"]["headline"] == claim.HEADLINES[got["standing"]["value"]]
    assert out["panel"]["medicine"]["name"] == got["medicine"]["name"]
    assert "open_page" not in out["panel"] and set(out) == {"page", "panel"}  # APP7 B7, APP9: no release, sources
    # an answer that has a url (the protein tool) still gives its url, and a panel's own "page" key is left alone
    assert frame.result_data({"url": data_json.SITE + "/protein/x"}, {"page": "p"})["panel"] == {"page": "p"}
    assert frame.result_data(got, {**panel, "open_page": "https://evil.example/x"}) is None
