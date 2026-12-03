"""Ticket G12. Links a search engine can follow.

Lighthouse's "Links are not crawlable" finding on
/disease/pulmonary-arterial-hypertension (SEO 92) came from 63 cards, each with
a hidden "Source record" anchor that had no address (the card template's
placeholder, kept when the card has no source link or the link is one of its own
trial rows). The card now drops that placeholder when it never gets an address.
Nothing a reader sees changes: the anchor was hidden.

Saved files only, no network. The answers are the ones tests/test_no_source_line.py
uses, which include cards with no source link in all eight places.
"""
import json
import shutil
import subprocess

import pytest

from test_no_source_line import PAGE_FILE, ROOT, answers, offline  # noqa: F401

BROWSER_SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const ANSWERS = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const SITE = "http://moonlight.test";

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const name of Object.keys(ANSWERS)) {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", problem => errors.push(String(problem)));
    await context.route("**/*", route => {
      const url = route.request().url();
      if (url === SITE + "/" || url.startsWith(SITE + "/?"))
        return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
      if (url.startsWith(SITE + "/api/clues?"))
        return route.fulfill({ contentType: "application/json", body: JSON.stringify(ANSWERS[name]) });
      if (url.startsWith(SITE + "/api/explain?"))
        return route.fulfill({ status: 404, contentType: "application/json", body: "{}" });
      return route.abort();
    });
    await page.goto(SITE + "/?disease=MONDO_TEST");
    await page.waitForSelector("#found", { state: "visible" });
    out[name] = await page.evaluate(() => {
      const anchors = [...document.querySelectorAll("a")];  // hidden ones too
      const bad = a => !a.hasAttribute("href") || /^\s*javascript:/i.test(a.getAttribute("href"))
        || a.getAttribute("role") === "button";
      return {
        errors: [],
        anchors: anchors.length,
        cards: document.querySelectorAll(".card").length,
        badAnchors: anchors.filter(bad).map(a => a.outerHTML.slice(0, 120)),
        sourceLinks: [...document.querySelectorAll('.card [data-slot="source"]')]
          .map(a => ({ href: a.getAttribute("href"), hidden: a.hidden })),
      };
    });
    out[name].errors = errors;
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(problem => { console.error(problem); process.exit(1); });
"""


@pytest.fixture(scope="module")
def looked(answers, tmp_path_factory):  # noqa: F811
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    answers_file = tmp_path_factory.mktemp("g12") / "answers.json"
    answers_file.write_text(json.dumps(answers), encoding="utf-8")
    run = subprocess.run([node, "-e", BROWSER_SCRIPT, str(PAGE_FILE), str(answers_file)],
                         capture_output=True, text=True, timeout=300, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


@pytest.mark.parametrize("name", ["asthma", "every_place"])
def test_no_card_keeps_an_anchor_without_an_address(looked, name):
    one = looked[name]
    assert one["errors"] == []
    assert one["cards"] > 100  # the page really drew its cards
    assert one["badAnchors"] == []


@pytest.mark.parametrize("name", ["asthma", "every_place"])
def test_a_source_link_that_is_shown_still_has_its_address(looked, name):
    links = looked[name]["sourceLinks"]
    assert links, "some card has a source link"
    assert all(link["href"] and not link["hidden"] for link in links)


def test_the_card_template_is_not_changed():
    """The words and the placeholder stay; the card removes it when unused."""
    page = PAGE_FILE.read_text(encoding="utf-8")
    assert '<a class="source-link" data-slot="source" hidden>Source record</a>' in page
    assert "dropUnlinkedSource" in page


# ---- the page the server draws (/disease/<slug>) ----
# The two fixtures are the ones tests/test_disease_page_p6.py builds from its saved cut.
import re  # noqa: E402

from test_disease_page_p6 import KEPT_SLUG, built, site, get, strip_inert  # noqa: E402,F401

pytestmark = [pytest.mark.salt_parents, pytest.mark.wider_labels, pytest.mark.pmda_summaries,
              pytest.mark.approval_years]


def _bad_anchors(page):
    tags = re.findall(r"(?is)<a\b[^>]*>", strip_inert(page))
    return [t for t in tags if not re.search(r'\shref="(?!\s*javascript:)[^"]', t)]


@pytest.mark.parametrize("slug", ["pulmonary-arterial-hypertension", KEPT_SLUG])
def test_the_server_page_has_no_anchor_without_an_address(site, slug):
    # The second page has no "All N trials" line, the case that used to draw an empty anchor.
    answer, page = get(site, "/disease/" + slug)
    assert answer.status_code == 200
    assert _bad_anchors(page) == []
