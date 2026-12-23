"""Ticket 3.50. Search basics, step 1 (waiting for Kashish's signature on W35).

1. GET /robots.txt allows everything except /api/.
2. The server's / route writes <link rel="canonical">: /?disease=<id> only
   (no tab, no order), or / with no disease or a malformed id.
3. A disease page's footer shows "Data: Open Targets release <number>". The
   number comes from /api/version (Kashish chose that over /api/clues, which
   sends no release). Nothing is written when it is missing. HP-1 (MAIN 8): the home
   page's footer shows it too, as every page's footer does.
4. The footer has a "Dataset" link after "Privacy" (ticket FTR3: it was "Paper"). Its address comes from
   /api/version as data_url; the page script sets it as a property.

Saved answers only: the browser never reaches the network.
"""

import json
import pathlib
import shutil
import subprocess
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

import chrome

from moonlight import api, version

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"
PAPER_URL = "https://doi.org/10.5281/zenodo.24549100"
CANONICAL = '<link rel="canonical" href="%s">'


def client():
    return TestClient(api.app)


def home(query=""):
    """The served page, with Open Targets never asked."""
    with patch.object(api, "fetch_disease", return_value=None):
        response = client().get("/" + query)
    assert response.status_code == 200
    return response.text


# ----------------------------------------------------------------- robots.txt

def test_robots_txt_text_and_type():
    response = client().get("/robots.txt")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text == (
        "User-agent: ClaudeBot\nDisallow: /\n\nUser-agent: GPTBot\nDisallow: /\n\nUser-agent: meta-externalagent\nDisallow: /\n\nUser-agent: CCBot\nDisallow: /\n\nUser-agent: Google-Extended\nDisallow: /\n\nUser-agent: Applebot-Extended\nDisallow: /\n\nUser-agent: Reflectionbot\nDisallow: /\n\nUser-agent: DataForSeoBot\nDisallow: /\n\nUser-agent: MJ12bot\nDisallow: /\n\n"  # BOT1
        "User-agent: *\nDisallow: /api/\n")
    assert "sitemap" not in response.text.lower()


# ----------------------------------------------------------------- canonical

def test_canonical_of_a_disease_drops_tab_and_order():
    page = home("?disease=MONDO_0015924&tab=intrials&order=az")
    assert page.count('rel="canonical"') == 1
    assert CANONICAL % "http://testserver/?disease=MONDO_0015924" in page


def test_every_tab_of_one_disease_has_the_same_canonical():
    first = home("?disease=EFO_0000270")
    second = home("?disease=EFO_0000270&tab=approved")
    third = home("?order=az&disease=EFO_0000270&utm_source=x")
    for page in (first, second, third):
        assert CANONICAL % "http://testserver/?disease=EFO_0000270" in page


def test_home_canonical():
    assert CANONICAL % "http://testserver/" in home()
    assert home("?guide=1").count('rel="canonical"') == 1
    assert CANONICAL % "http://testserver/" in home("?guide=1")
    assert CANONICAL % "http://testserver/" in home("?disease=")


@pytest.mark.parametrize("bad", ["x\"><script>alert(1)</script>", "a<b", "a'b", "MONDO 1", "../x",
                                 "MONDO_1&x=2", "nounderscore", "A_" + "1" * 80])
def test_a_malformed_id_writes_the_home_canonical_and_cannot_break_the_tag(bad):
    with patch.object(api, "fetch_disease", return_value=None):
        page = client().get("/", params={"disease": bad}).text
    assert page.count('rel="canonical"') == 1
    assert CANONICAL % "http://testserver/" in page
    assert bad not in page
    assert "<script>alert(1)" not in page


def test_canonical_uses_the_requests_own_scheme_and_host():
    with patch.object(api, "fetch_disease", return_value=None):
        page = client().get("/?disease=MONDO_1", headers={"host": "moonlightclues.com",
                                                          "x-forwarded-proto": "https"}).text
    assert CANONICAL % "https://moonlightclues.com/?disease=MONDO_1" in page
    with patch.object(api, "fetch_disease", return_value=None):
        page = client().get("/", headers={"host": "www.example.org:8080"}).text
    assert CANONICAL % "http://www.example.org:8080/" in page


def test_canonical_host_setting_wins_over_the_requests_host_and_scheme(monkeypatch):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    with patch.object(api, "fetch_disease", return_value=None):
        other = client().get("/?disease=MONDO_1&tab=intrials", headers={
            "host": "moonlight-1038733794937.asia-south1.run.app", "x-forwarded-proto": "http"}).text
        plain = client().get("/").text  # testserver, http
        bad_id = client().get("/", params={"disease": "x<y"}, headers={"host": "evil.example"}).text
    assert CANONICAL % "https://moonlightclues.com/?disease=MONDO_1" in other
    assert CANONICAL % "https://moonlightclues.com/" in plain
    assert CANONICAL % "https://moonlightclues.com/" in bad_id
    for page in (other, plain, bad_id):
        assert page.count('rel="canonical"') == 1
        assert "evil.example" not in page and "run.app" not in page.split("</head>")[0]


@pytest.mark.parametrize("value", ["", "   ", 'a"><b', "x y", "https://x.com", "a/b"])
def test_canonical_host_unset_or_not_a_host_keeps_todays_behaviour(monkeypatch, value):
    monkeypatch.setenv("CANONICAL_HOST", value)
    with patch.object(api, "fetch_disease", return_value=None):
        page = client().get("/?disease=MONDO_1", headers={"host": "moonlightclues.com",
                                                          "x-forwarded-proto": "https"}).text
    assert CANONICAL % "https://moonlightclues.com/?disease=MONDO_1" in page
    assert 'a"><b' not in page.split("</head>")[0]


def test_without_the_setting_the_request_decides(monkeypatch):
    monkeypatch.delenv("CANONICAL_HOST", raising=False)
    with patch.object(api, "fetch_disease", return_value=None):
        page = client().get("/", headers={"host": "www.example.org"}).text
    assert CANONICAL % "http://www.example.org/" in page


def test_a_strange_host_cannot_break_the_tag():
    with patch.object(api, "fetch_disease", return_value=None):
        page = client().get("/", headers={"host": 'a"><b'}).text
    assert page.count('rel="canonical"') == 1
    assert 'a"><b' not in page and 'a&quot;' not in page


def test_og_title_is_unchanged_by_the_canonical():
    class Named:
        name = "pulmonary arterial hypertension"

    with patch.object(api, "fetch_disease", return_value=Named()):
        page = client().get("/?disease=MONDO_0015924").text
    assert '<meta property="og:title" content="pulmonary arterial hypertension · Moonlight">' in page
    assert "<title>Moonlight</title>" in page


# ----------------------------------------------------------------- /api/version

def test_api_version_carries_paper_url_and_release():
    assert version.PAPER_URL == PAPER_URL
    with patch.object(api, "remembered_version", return_value="26.09"):
        body = client().get("/api/version").json()
    assert body["paper_url"] == PAPER_URL
    assert body["release"] == "26.09"
    assert body["fingerprint"] == version.FINGERPRINT
    assert body["data_url"] == version.DATA_URL
    assert set(body) == {"fingerprint", "revision", "paper_url", "data_url", "release"}


def test_api_version_release_is_null_when_not_known_and_asks_nobody():
    with patch.object(api, "remembered_version", return_value=None), \
            patch.object(api, "data_version", side_effect=AssertionError("must not ask")):
        assert client().get("/api/version").json()["release"] is None


def test_the_paper_address_is_the_one_in_the_readme():
    assert PAPER_URL.replace("https://", "") in (ROOT / "README.md").read_text(encoding="utf-8")


# ----------------------------------------------------------------- the page text

def test_index_html_has_no_http_and_no_target_attribute():
    page = PAGE_FILE.read_text(encoding="utf-8")
    # Ticket HUMAN1: the home file carries the AI line with /add; runtime drops it when /add is off.
    mcp = f'<a href="{chrome.MCP_URL}">MCP Server</a>'
    assert page.count(mcp) == 1
    assert "http" not in page.replace("https://cloud.umami.is/script.js", "")
    assert "target=" not in page
    assert "data_url" in page and "paper_url" not in page  # ticket FTR3: it reads the address from /api/version
    assert 'rel="canonical" href="/"' in page  # the server fills this in


# ----------------------------------------------------------------- in a real browser

def answer(disease_id):
    return {
        "disease": {"id": disease_id, "name": "pah"},
        "about_disease": {"also_called": [], "description": ""},
        "rule_text": "Connections worth reading about, never treatments.",
        "approved": [], "narrower": [], "wider_group": [], "wrong_approvals_box": [], "no_regulator_box": [],
        "new_clues": [], "being_studied": [],
        "more_in_trials": [], "new_in_trials": [], "opposite_way_box": [], "wrong_way_line": "",
        "left_out": {"not_approved": 0, "unclear_link": 0},
        "recruiting": None,
    }


BROWSER_SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[2], "utf-8");
const INPUT = JSON.parse(fs.readFileSync(process.argv[3], "utf-8"));
const SITE = "http://moonlight.test";
const DATA = INPUT.data;

async function scene(browser, path, versionReply) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", problem => errors.push(String(problem)));
  await context.route("**/*", route => {
    const url = route.request().url();
    if (url === SITE + "/" || url.startsWith(SITE + "/?"))
      return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
    if (url === SITE + "/api/version")
      return versionReply === "fail" ? route.fulfill({ status: 500, body: "boom" })
        : route.fulfill({ contentType: "application/json", body: JSON.stringify(versionReply) });
    if (url.startsWith(SITE + "/api/clues?"))
      return route.fulfill({ contentType: "application/json", body: JSON.stringify(INPUT.answer) });
    if (url.startsWith("https://doi.org")) return route.fulfill({ contentType: "text/html", body: "<!doctype html><title>Dataset</title>" });
    return route.abort();
  });
  await page.goto(SITE + path);
  await page.waitForTimeout(700);
  const out = await page.evaluate(() => {
    const note = document.querySelector(".footer-note");
    const release = document.getElementById("release-line");
    const links = [...note.querySelectorAll("a")];
    const data = links.find(a => a.textContent === "Dataset");
    const shown = el => Boolean(el) && el.getClientRects().length > 0;
    return {
      releaseText: shown(release) ? release.textContent : null,
      releaseInDomText: release ? release.textContent : null,
      noteText: note.textContent,
      linkWords: links.map(a => a.textContent),
      dataHref: data ? data.getAttribute("href") : null,
      dataTarget: data ? data.getAttribute("target") : null,
      dataRel: data ? data.getAttribute("rel") : null,
      dataAfterPrivacy: data ? links.findIndex(a => a.textContent === "Privacy") + 1 === links.indexOf(data) : false,
      resultsShown: shown(document.getElementById("results")),
      overflowX: document.documentElement.scrollWidth > window.innerWidth,
      footerRight: Math.max(...[...document.querySelectorAll(".site-footer *")].map(e => e.getBoundingClientRect().right)),
      innerWidth: window.innerWidth,
    };
  });
  out.errors = errors;
  await context.close();
  return out;
}

(async () => {
  const browser = await chromium.launch();
  const full = { fingerprint: "abc123def456", revision: "local", paper_url: INPUT.paper, data_url: DATA, release: "26.09" };
  const result = {
    disease: await scene(browser, "/?disease=MONDO_0000001&tab=intrials&order=az", full),
    diseaseNoRelease: await scene(browser, "/?disease=MONDO_0000001", { ...full, release: null }),
    diseaseNoKey: await scene(browser, "/?disease=MONDO_0000001", { fingerprint: "abc123def456", revision: "local" }),
    diseaseFail: await scene(browser, "/?disease=MONDO_0000001", "fail"),
    home: await scene(browser, "/", full),
  };
  await browser.close();
  console.log(JSON.stringify(result));
})().catch(problem => { console.error(problem); process.exit(1); });
"""


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    folder = tmp_path_factory.mktemp("search_basics_3_50")
    script, saved = folder / "run.js", folder / "input.json"
    script.write_text(BROWSER_SCRIPT, encoding="utf-8")
    saved.write_text(json.dumps({"answer": answer("MONDO_0000001"), "paper": PAPER_URL, "data": version.DATA_URL}), encoding="utf-8")
    run = subprocess.run([node, str(script), str(PAGE_FILE), str(saved)], capture_output=True, text=True,
                         timeout=240)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout.strip().splitlines()[-1])


def test_no_page_errors(seen):
    for name, one in seen.items():
        assert one["errors"] == [], name


def test_w35_shows_on_a_disease_page(seen):
    assert seen["disease"]["resultsShown"] is True
    assert seen["disease"]["releaseText"] == "Data: Open Targets release 26.09"


@pytest.mark.parametrize("name", ["diseaseNoRelease", "diseaseNoKey", "diseaseFail"])
def test_w35_is_absent_when_the_release_is_missing(seen, name):
    assert seen[name]["resultsShown"] is True
    assert seen[name]["releaseText"] is None
    assert not (seen[name]["releaseInDomText"] or "").strip()


def test_the_home_page_shows_nothing_new(seen):
    # HP-1 (MAIN 8): the footer's data line is the same on every page, the home page included, so the
    # release now shows there too. The note line itself still names no release.
    assert seen["home"]["resultsShown"] is False
    assert seen["home"]["releaseText"] == "Data: Open Targets release 26.09"
    assert "release" not in seen["home"]["noteText"].lower()


def test_the_dataset_link_comes_from_api_version_and_follows_privacy(seen):
    one = seen["disease"]
    assert one["dataHref"] == version.DATA_URL
    assert one["linkWords"][-2:] == ["Privacy", "Dataset"]  # FTR3: Dataset alone, no Paper
    assert one["dataAfterPrivacy"] is True
    assert one["dataTarget"] == "_blank"
    assert one["dataRel"] == "noopener noreferrer"
    assert seen["home"]["dataHref"] == version.DATA_URL
    assert "Paper" not in one["linkWords"] + seen["home"]["linkWords"]


def test_no_dataset_link_when_version_has_no_address(seen):
    for name in ("diseaseNoKey", "diseaseFail"):
        assert seen[name]["dataHref"] is None
        assert "Dataset" not in seen[name]["linkWords"]
        assert seen[name]["noteText"].rstrip().endswith("Privacy")


@pytest.mark.parametrize("name", ["disease", "diseaseNoRelease", "home"])
def test_footer_at_390px_has_no_sideways_scroll(seen, name):
    assert seen[name]["innerWidth"] == 390
    assert seen[name]["overflowX"] is False
    assert seen[name]["footerRight"] <= 390 + 0.5
