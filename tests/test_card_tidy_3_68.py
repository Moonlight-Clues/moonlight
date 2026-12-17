"""Ticket 3.68. Tidy the cards on all three tabs.

The score reads as a rating of the medicine, and the same warning showed twice
on a card.

EXAMPLE. Pulmonary arterial hypertension, from a saved live answer, at 390 px:
  Approved: Sotatercept shows INHBA with its Down badge, and no score, no
    "Points: ..." line and no line about which direction the disease needs.
  In trials: Udenafil shows its 2 trial rows, and no direction line, no catch
    box and no phase pill.
  New clues: Dibotermin Alfa keeps "85 / 100 points", the points line and the
    catch box. The grey direction line is gone: the catch box says the same.

Also decided with the ticket (Kashish, 1 Dec 2026):
  - The cards inside the opposite-way box do not change.
  - The phase pill rule also holds for the folded-box trial cards.
  - The printed page's Approved tables have no "Points / 100" column. The
    New clues table keeps it.
The API answer, the card order and the top banner do not change.

Saved answer only (fixtures/card_tidy_3_68). A real browser, no network.
"""

import copy
import json
import pathlib
import shutil
import subprocess

import pytest

import served_steps

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"
ANSWER_FILE = ROOT / "fixtures" / "card_tidy_3_68" / "pah_clues_live.json"
ANSWER = json.loads(ANSWER_FILE.read_text(encoding="utf-8"))

SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
POINTS_LINE = ("Points: how strongly research data links this protein to the disease, "
               "out of 100. Not how well the medicine works.")
DIRECTION_LINE = "The data does not say which direction this disease needs."
DOCTOR = "Never start, stop or change any medicine without a doctor."

BROWSER = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const ANSWER = fs.readFileSync(process.argv[2], "utf-8");
const SITE = "http://moonlight.test";

function readCards(rootId) {
  const shown = el => !!el && !el.hidden;
  return [...document.getElementById(rootId).querySelectorAll(":scope > .card")].map(card => {
    const one = sel => card.querySelector(sel);
    const ending = one('[data-slot="ending"]');
    const points = one('[data-slot="points-line"]');
    const phase = one('[data-slot="phase"]');
    return {
      name: one('[data-slot="medicine-name"]').textContent,
      proteins: [...card.querySelectorAll('[data-slot="protein"]')].map(row => ({
        symbol: row.querySelector(".protein-id").textContent,
        badge: (row.querySelector('[data-slot="direction"]') || {}).textContent || null,
        score: (row.querySelector('[data-slot="score"]') || {}).textContent || null,
      })),
      scores: [...card.querySelectorAll('[data-slot="score"]')].map(el => el.textContent),
      pointsLine: shown(points) ? points.textContent : null,
      directionLine: card.querySelector(".direction-note") ? card.querySelector(".direction-note").textContent : null,
      ending: shown(ending) ? ending.textContent : null,
      phase: shown(phase) ? phase.textContent : null,
      trialRows: card.querySelectorAll('[data-slot="studies"] li').length,
    };
  });
}

function readRegister() {
  const table = el => ({
    head: [...el.tHead.rows[0].cells].map(cell => cell.textContent),
    rows: [...el.querySelectorAll('tr[data-row="medicine"]')].map(row => [...row.cells].map(c => c.textContent)),
    spans: [...el.querySelectorAll('tr[data-row="note"] td, tr[data-row="protein-note"] td')].map(c => c.colSpan),
  });
  return {
    approved: table(document.getElementById("register-approved")),
    approvedBoxes: [...document.querySelectorAll('[data-reg="approved-boxes"] table')].map(table),
    clues: table(document.getElementById("register-clues")),
  };
}

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  await context.addInitScript(() => { window.print = () => {}; });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", problem => errors.push(String(problem)));
  await context.route("**/*", route => {
    const url = route.request().url();
    if (url === SITE + "/" || url.startsWith(SITE + "/?"))
      return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
    if (url.startsWith(SITE + "/api/clues?"))
      return route.fulfill({ contentType: "application/json", body: ANSWER });
    return route.abort();
  });
  await page.goto(SITE + "/?disease=MONDO_0015924");
  await page.waitForSelector("#found", { state: "visible" });
  const out = { errors };
  out.banner = await page.evaluate(() => document.querySelector('[data-slot="safety-line"] span').textContent);
  for (const list of ["more-trials-cards", "new-trials-cards"])  // ticket HOME4: the cards past 10 too
    await page.evaluate(list => {  // ticket HOME4: every "Show {k} more" (r2_style's script moves the cards in)
      for (let s; (s = document.querySelector('details.r2-more[data-list="' + list + '"] > summary'));) s.click();
    }, list);
  for (const id of ["approved-cards", "wider-cards", "narrower-cards", "no-regulator-cards", "wrong-cards",
                    "studied-cards", "more-trials-cards", "new-trials-cards", "new-cards", "opposite-cards"])
    out[id] = await page.evaluate(readCards, id);
  await page.click("#tab-trials");
  await page.waitForSelector("#panel-trials", { state: "visible" });
  await page.click("#tab-clues");
  await page.waitForSelector("#panel-clues", { state: "visible" });
  out.wide = await page.evaluate(() => document.documentElement.scrollWidth);
  await page.evaluate(() => document.getElementById("print-page").click());
  out.register = await page.evaluate(readRegister);
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(problem => { console.error(problem); process.exit(1); });
"""


def _open(answer, folder):
    node = shutil.which("node")
    if not node or subprocess.run(
            [node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    path = folder / "answer.json"
    path.write_text(json.dumps(answer), encoding="utf-8")
    run = subprocess.run([node, "-e", BROWSER, str(served_steps.page_file(path.parent)), str(path)],
                         capture_output=True, text=True, timeout=180, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    out = json.loads(run.stdout)
    assert out["errors"] == []
    return out


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    return _open(ANSWER, tmp_path_factory.mktemp("t368"))


@pytest.fixture(scope="module")
def seen_other_ending(tmp_path_factory):
    """The same answer, but Dibotermin Alfa's catch box says only the doctor sentence."""
    answer = copy.deepcopy(ANSWER)
    (clue,) = [c for c in answer["new_clues"] if c["medicine"] == "Dibotermin Alfa"]
    clue["ending"] = DOCTOR
    return _open(answer, tmp_path_factory.mktemp("t368b"))


def named(cards, name):
    found = [card for card in cards if card["name"] == name]
    assert len(found) == 1, name
    return found[0]


# ---- the saved answer holds the example ----

def test_the_saved_answer_holds_the_example():
    (sotatercept,) = [c for c in ANSWER["approved"] if c["medicine"] == "Sotatercept"]
    assert [(p["symbol"], p["direction"], p["points"]) for p in sotatercept["proteins"]] == [("INHBA", "down", 59)]
    (udenafil,) = [c for c in ANSWER["being_studied"] if c["medicine"] == "Udenafil"]
    assert len(udenafil["studies"]) == 2 and udenafil["trial_phase"] == "Phase 2/3"
    (dibotermin,) = [c for c in ANSWER["new_clues"] if c["medicine"] == "Dibotermin Alfa"]
    assert [(p["symbol"], p["points"]) for p in dibotermin["proteins"]] == [("BMPR2", 85)]
    # The score stays in the API answer, on every tab.
    assert all("points" in p for c in ANSWER["approved"] for p in c["proteins"])


# ---- Approved ----

def test_sotatercept_shows_inhba_down_and_no_score(seen):
    card = named(seen["approved-cards"], "Sotatercept")
    assert card["proteins"] == [{"symbol": "INHBA", "badge": "Turns it down", "score": None}]  # GROUP1 words, pass EXP1c
    assert card["pointsLine"] is None
    assert card["directionLine"] is None
    assert card["ending"] is None


def test_no_approved_card_shows_a_score_the_points_line_or_the_direction_line(seen):
    cards = [card for box in ("approved-cards", "wider-cards", "narrower-cards", "no-regulator-cards", "wrong-cards")
             for card in seen[box]]
    assert len(cards) == len(ANSWER["approved"]) + len(ANSWER["wider_group"])
    for card in cards:
        assert card["scores"] == [], card["name"]
        assert card["pointsLine"] is None, card["name"]
        assert card["directionLine"] is None, card["name"]
    # The Up / Down badge stays on every protein row.
    assert all(p["badge"] for card in cards for p in card["proteins"])


# ---- In trials ----

def test_udenafil_shows_its_rows_and_no_direction_line_catch_box_or_phase_pill(seen):
    card = named(seen["studied-cards"], "Udenafil")
    assert card["trialRows"] == 2
    assert card["directionLine"] is None
    assert card["ending"] is None
    assert card["phase"] is None
    assert card["proteins"] == [{"symbol": "PDE5A", "badge": "Turns it down", "score": None}]


def test_no_in_trials_card_shows_the_direction_line_or_the_catch_box(seen):
    cards = seen["studied-cards"] + seen["more-trials-cards"] + seen["new-trials-cards"]
    assert len(cards) == (len(ANSWER["being_studied"]) + len(ANSWER["more_in_trials"])
                          + len(ANSWER["new_in_trials"]))
    for card in cards:
        assert card["directionLine"] is None, card["name"]
        assert card["ending"] is None, card["name"]
        assert card["scores"] == [], card["name"]


def test_the_phase_pill_shows_only_on_a_trial_card_with_no_trial_rows(seen):
    by_name = {c["medicine"]: c for key in ("being_studied", "more_in_trials", "new_in_trials") for c in ANSWER[key]}
    cards = seen["studied-cards"] + seen["more-trials-cards"] + seen["new-trials-cards"]
    with_rows = [card for card in cards if card["trialRows"]]
    without_rows = [card for card in cards if not card["trialRows"]]
    assert with_rows and without_rows  # the saved answer has both kinds, in the folded boxes too
    assert any(card["trialRows"] for card in seen["more-trials-cards"])
    assert any(not card["trialRows"] for card in seen["more-trials-cards"])
    for card in with_rows:
        assert card["phase"] is None, card["name"]
    for card in without_rows:
        assert card["phase"] == by_name[card["name"]]["trial_phase"], card["name"]


# ---- New clues ----

def test_dibotermin_alfa_keeps_score_points_line_and_catch_box_and_loses_the_grey_line(seen):
    card = named(seen["new-cards"], "Dibotermin Alfa")
    assert card["proteins"] == [{"symbol": "BMPR2", "badge": "Turns it up", "score": "85 / 100 points"}]
    assert card["pointsLine"] == POINTS_LINE
    assert card["ending"].startswith("But there is a catch. Nobody knows from our information")
    assert card["directionLine"] is None


def test_every_new_clue_above_the_box_keeps_its_catch_box_and_loses_the_repeated_line(seen):
    above = [c for c in ANSWER["new_clues"] if c["id"] not in ANSWER["opposite_way_box"]]
    assert [card["name"] for card in seen["new-cards"]] == [c["medicine"] for c in above]  # order unchanged
    for card, clue in zip(seen["new-cards"], above):
        assert card["ending"] == clue["ending"]
        assert card["directionLine"] is None, card["name"]
        assert len(card["scores"]) == len(clue["proteins"])
        assert card["pointsLine"] == POINTS_LINE


def test_a_catch_box_that_does_not_say_it_keeps_the_grey_line(seen_other_ending):
    card = named(seen_other_ending["new-cards"], "Dibotermin Alfa")
    assert card["ending"] == DOCTOR
    assert card["directionLine"] == DIRECTION_LINE


def test_the_opposite_way_box_cards_do_not_change(seen):
    (card,) = seen["opposite-cards"]
    assert card["name"] == "Methylene Blue Cation"
    assert card["directionLine"] == DIRECTION_LINE
    assert card["pointsLine"] == POINTS_LINE
    assert card["ending"].startswith("But there is a catch.")
    assert card["scores"]


# ---- what stays ----

def test_the_banner_and_the_trials_order_stay(seen):
    assert seen["banner"] == SAFETY
    assert [card["name"] for card in seen["studied-cards"]] == [c["medicine"] for c in ANSWER["being_studied"]]


def test_no_sideways_scroll_at_390(seen):
    assert seen["wide"] <= 390


# ---- the printed page ----

def test_the_printed_approved_tables_have_no_points_column(seen):
    register = seen["register"]
    for table in [register["approved"]] + register["approvedBoxes"]:
        assert table["head"] == ["Medicine", "Protein", "Turns it", "Source"]
        assert all(len(row) == 4 for row in table["rows"])
        assert all(span == 4 for span in table["spans"])
    assert register["approvedBoxes"]  # the wider-group box is printed too
    rows = {row[0]: row for row in register["approved"]["rows"]}
    assert rows["Sotatercept"][1:3] == ["INHBA", "down"]


def test_the_printed_clues_table_keeps_points(seen):
    clues = seen["register"]["clues"]
    assert clues["head"] == ["Medicine", "Protein", "Turns it", "Points / 100", "Source"]
    assert all(len(row) == 5 for row in clues["rows"])
    assert {row[0]: row for row in clues["rows"]}["Dibotermin Alfa"][3] == "85"
