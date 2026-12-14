"""Ticket HANDNOTE1 (MAIN 14). A hand note keeps its place on an Approved card after the redraw.

The server page draws a card's hand note (moonlight/card_notes.json, ticket LBL1) in the slot
data-slot="hand-note", last of the grey lines (disease_page.approved_card). With the script on, the page
script draws the Approved tab again from /api/clues, and its card template had no such slot, so the note
(the combination notes, the asthma diagnostic-test notes) was lost. This ticket adds the slot to the card
template and the lines in approvedCard() that fill it from the API's "hand_note". No new words: the note is
the API's text, never typed in the page.

Saved answers only (fixtures/lbl1/, see tests/lbl1_saved.py). No network.
"""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

from moonlight import disease_page, engine

pytestmark = pytest.mark.card_notes  # the real moonlight/card_notes.json (conftest.py empties it otherwise)

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"
PAGE = PAGE_FILE.read_text(encoding="utf-8")
TEMPLATE = PAGE[PAGE.index('<template id="card-template">'):]
TEMPLATE = TEMPLATE[:TEMPLATE.index("</template>")]
SLOT = '<p class="proof-note" data-slot="hand-note" hidden></p>'
LINE_SLOTS = ("label", "proof-note", "limit-note", "withdrawal-note", "wider-label-note", "hand-note", "warning")
BOXES = ("approved", "narrower", "wider_group")


def approved_card_script():
    start = PAGE.index("  function approvedCard(medicine, diseaseName) {")
    return PAGE[start:PAGE.index("\n  }\n", start)]


# ---- web/index.html, read as text ----

def test_the_template_has_one_hand_note_slot_in_the_grey_style():
    assert TEMPLATE.count('data-slot="hand-note"') == 1
    assert SLOT in TEMPLATE


def test_the_slot_is_last_of_the_grey_lines_and_above_the_warning_as_on_the_server_page():
    lines = [line.strip() for line in TEMPLATE.splitlines() if not line.strip().startswith("<!--")]
    wider = lines.index('<p class="proof-note" data-slot="wider-label-note" hidden></p>')
    assert lines[wider + 1] == SLOT
    assert lines[wider + 2].startswith('<p class="wrong-warning" data-slot="warning" hidden>')
    server = disease_page.approved_card(
        {"id": "X", "medicine": "Example", "proteins": [], "wider_label_note": "a", "hand_note": "b",
         "warning": "c"}, "a disease")
    assert server.index('data-slot="wider-label-note"') < server.index('data-slot="hand-note"') \
        < server.index('data-slot="warning"')


def test_approved_card_fills_the_slot_from_the_apis_words():
    script = approved_card_script()
    assert 'slot(el, "hand-note").textContent = medicine.hand_note;' in script
    assert 'slot(el, "hand-note").hidden = false;' in script
    assert "if (medicine.hand_note)" in script
    assert script.index('"wider-label-note"') < script.index('"hand-note"') < script.index("medicine.warning")


def test_the_page_types_none_of_the_notes_itself():
    notes = {one.note for one in engine.card_notes_by_hand()}
    assert notes
    for note in notes:
        assert note not in PAGE, note


def test_cards_that_drop_the_grey_lines_drop_the_hand_note_slot_too():
    box = PAGE[PAGE.index("  function trialBoxCard(medicine) {"):]
    box = box[:box.index("\n  }\n")]
    assert '"wider-label-note", "hand-note", "warning"' in box
    only = PAGE[PAGE.index("  function ctgovOnlyCard(item, line) {"):]
    only = only[:only.index("\n  }\n")]
    assert '"wider-label-note", "hand-note", "warning"' in only


# ---- the page, in a real browser: the redraw keeps the notes the server drew ----

BROWSER_SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const CASES = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const SLOTS = JSON.parse(process.argv[3]);
const SITE = "http://moonlight.test";

function read(slots) {
  const visible = el => !!el && el.getClientRects().length > 0;
  return [...document.querySelectorAll("#found .card")].filter(visible).map(card => ({
    name: card.querySelector('[data-slot="medicine-name"]').textContent,
    lines: [...card.querySelectorAll(slots.map(s => '[data-slot="' + s + '"]').join(","))]
      .filter(visible).map(el => [el.dataset.slot, el.textContent.trim(), el.className]),
  }));
}

async function oneCase(browser, spec) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", problem => errors.push(String(problem)));
  await context.route("**/*", route => {
    const url = route.request().url();
    if (url === SITE + "/" || url.startsWith(SITE + "/?"))
      return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
    if (url.startsWith(SITE + "/api/clues?"))
      return route.fulfill({ contentType: "application/json", body: JSON.stringify(spec.answer) });
    return route.abort();
  });
  await page.goto(SITE + "/?disease=" + spec.disease);
  await page.waitForSelector("#found", { state: "visible" });
  await page.waitForTimeout(300);
  const cards = [];
  for (const tab of await page.$$('[role="tab"]')) {
    await tab.click();
    await page.evaluate(() => document.querySelectorAll("#found details").forEach(d => d.open = true));
    cards.push(...await page.evaluate(read, SLOTS));
  }
  await context.close();
  return { errors, cards };
}

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const name of Object.keys(CASES)) out[name] = await oneCase(browser, CASES[name]);
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(problem => { console.error(problem); process.exit(1); });
"""


@pytest.fixture(scope="module")
def drawn(tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run(
            [node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    from lbl1_saved import BIPOLAR, BIPOLAR_II, page_answer
    answers = {one: page_answer(one) for one in (BIPOLAR, BIPOLAR_II)}
    cases = {one: {"disease": one, "answer": answer} for one, answer in answers.items()}
    path = tmp_path_factory.mktemp("handnote1") / "cases.json"
    path.write_text(json.dumps(cases), encoding="utf-8")
    run = subprocess.run([node, "-e", BROWSER_SCRIPT, str(PAGE_FILE), str(path), json.dumps(LINE_SLOTS)],
                         capture_output=True, text=True, timeout=300, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    out = json.loads(run.stdout)
    for one in cases:
        assert out[one]["errors"] == [], one
    return answers, out


def noted(answer):
    return [row for box in BOXES for row in answer.get(box, []) if row.get("hand_note")]


def test_browser_every_noted_card_shows_its_note_after_the_redraw(drawn):
    answers, out = drawn
    checked = 0
    for disease_id, answer in answers.items():
        for row in noted(answer):
            cards = [c for c in out[disease_id]["cards"] if c["name"] == row["medicine"]
                     and any(slot == "hand-note" for slot, _, _ in c["lines"])]
            assert cards, (disease_id, row["id"])
            for card in cards:
                notes = [(text, style) for slot, text, style in card["lines"] if slot == "hand-note"]
                assert notes == [(row["hand_note"], "proof-note")], (disease_id, row["id"])
                checked += 1
    assert checked >= 4  # fluoxetine and lithium citrate, on bipolar disorder and bipolar II


def test_browser_the_redrawn_lines_are_the_server_pages_lines_in_the_same_order(drawn):
    answers, out = drawn
    pattern = re.compile(r'data-slot="(' + "|".join(LINE_SLOTS) + r')"')
    for disease_id, answer in answers.items():
        for row in noted(answer):
            server = pattern.findall(disease_page.approved_card(row, "a disease"))
            assert server[-1] == "hand-note" or server[-2:] == ["hand-note", "warning"]
            shown = [[slot for slot, _, _ in c["lines"]] for c in out[disease_id]["cards"]
                     if c["name"] == row["medicine"] and any(s == "hand-note" for s, _, _ in c["lines"])]
            assert shown and all(one == server for one in shown), (disease_id, row["id"], server, shown)


def test_browser_no_card_without_a_note_shows_the_slot(drawn):
    answers, out = drawn
    for disease_id, answer in answers.items():
        names = {row["medicine"] for row in noted(answer)}
        for card in out[disease_id]["cards"]:
            if card["name"] not in names:
                assert not any(slot == "hand-note" for slot, _, _ in card["lines"]), (disease_id, card["name"])
