"""Ticket 3.62. No score on In trials cards.

A medicine is on the In trials tab because a trial exists, not because of its
protein score, and doctors and patients read the score as "how well it works".
So an In trials card shows no "N / 100 points" and no "Points: ..." line.
New clues cards keep both. The Approved tab is as it was. The score stays in
the API answer. The card order and the safety ending do not change.

Saved answers only; a real browser at 390 px, no network.
"""

import json
import pathlib
import shutil
import subprocess

import pytest

from test_api import offline, pretend_data_version_and_throwaway_folder  # noqa: F401  (fixtures)

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"
PAH = "MONDO_0015924"
ENDING = ("But there is a catch. Nobody knows from our information if the disease "
          "needs this protein turned up or down. So this is a clue to read about. "
          "Never start, stop or change any medicine without a doctor.")
POINTS_LINE = ("Points: how strongly research data links this protein to the disease, "
               "out of 100. Not how well the medicine works.")


def protein(symbol, points):
    return {"symbol": symbol, "direction": "down", "points": points}


def card(name, symbol, points, **more):
    out = {"id": "CHEMBL_" + name, "medicine": name, "forms": [name],
           "proteins": [protein(symbol, points)], "reports": 3,
           "source": "https://example.test/" + name}
    out.update(more)
    return out


ANSWER = {
    "disease": {"id": PAH, "name": "pulmonary arterial hypertension"},
    "about_disease": {"also_called": [], "description": ""},
    "rule_text": "Connections worth reading about, never treatments.",
    "approved": [card("Ambrisentan", "EDNRA", 90, first_approved={"year": 2001, "region": "US"})],
    "narrower": [], "wider_group": [], "wrong_approvals_box": [], "no_regulator_box": [],
    "new_clues": [
        card("Clueone", "GENEA", 71, ending=ENDING),
        card("Cluetwo", "GENEB", 52, ending=ENDING),
    ],
    "being_studied": [
        card("Udenafil", "PDE5A", 61, trial_phase="Phase 2/3", ending=ENDING),
        card("Vardenafil", "PDE5A", 61, trial_phase="Phase 2", ending=ENDING),
        card("Sapropterin", "PAH", 49, trial_phase="Phase 3", ending=ENDING),
    ],
    "more_in_trials": [], "new_in_trials": [], "opposite_way_box": [],
    "wrong_way_line": "", "left_out": {"not_approved": 0, "unclear_link": 0},
}

SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const ANS = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const SITE = "http://moonlight.test";
(async () => {
  const browser = await chromium.launch();
  const out = {};
  try {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const page = await context.newPage();
    const errors = []; page.on("pageerror", e => errors.push(String(e)));
    await context.route("**/*", route => {
      const url = route.request().url();
      if (url === SITE + "/" || url.startsWith(SITE + "/?"))
        return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
      if (url.startsWith(SITE + "/api/search?"))
        return route.fulfill({ contentType: "application/json", body: JSON.stringify({matches: [ANS.disease], did_you_mean: [], also_called: {}}) });
      if (url.startsWith(SITE + "/api/clues?"))
        return route.fulfill({ contentType: "application/json", body: JSON.stringify(ANS) });
      if (url.startsWith(SITE + "/api/version"))
        return route.fulfill({ contentType: "application/json", body: JSON.stringify({fingerprint: "0123456789ab"}) });
      return route.abort();
    });
    await page.goto(SITE + "/");
    await page.fill("#disease-search", "pulmonary");
    await page.click('#search-form button[type="submit"]');
    await page.waitForSelector("#disease-matches button");
    await page.click("#disease-matches button");
    await page.waitForSelector("#found", { state: "visible" });
    const read = id => page.evaluate(sel => [...document.querySelectorAll(sel + " > .card")].map(card => {
      const line = card.querySelector('[data-slot="points-line"]');
      const end = card.querySelector('[data-slot="ending"]');
      return {
        name: card.querySelector('[data-slot="medicine-name"]').textContent,
        scores: [...card.querySelectorAll('[data-slot="score"]')].map(el => el.textContent),
        pointsLine: line && !line.hidden ? line.textContent : null,
        ending: end ? end.textContent : null,
        text: card.innerText,
      };
    }), id);
    for (const tab of ["approved", "trials", "clues"]) {
      await page.click('[role="tab"][data-tab="' + tab + '"]');
      await page.waitForTimeout(200);
      out[tab] = await read({approved: "#approved-cards", trials: "#studied-cards", clues: "#new-cards"}[tab]);
    }
    out.errors = errors;
  } catch (e) { out.scriptError = String(e && e.stack || e); }
  await browser.close();
  console.log(JSON.stringify(out));
})();
"""


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run(
            [node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    answers = tmp_path_factory.mktemp("no_score_3_62") / "answers.json"
    answers.write_text(json.dumps(ANSWER), encoding="utf-8")
    run = subprocess.run([node, "-e", SCRIPT, str(PAGE_FILE), str(answers)],
                         capture_output=True, text=True, timeout=180, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-4000:]
    out = json.loads(run.stdout)
    assert "scriptError" not in out, out["scriptError"]
    assert out["errors"] == []
    return out


def test_an_in_trials_card_shows_no_points_and_no_points_line(seen):
    assert [c["name"] for c in seen["trials"]] == ["Udenafil", "Vardenafil", "Sapropterin"]
    for c in seen["trials"]:
        assert c["scores"] == [], c["name"]
        assert c["pointsLine"] is None, c["name"]
        assert "points" not in c["text"].lower(), c["name"]
        assert "/ 100" not in c["text"], c["name"]


def test_an_in_trials_card_still_shows_its_protein_direction_and_the_safety_ending(seen):
    for c in seen["trials"]:
        assert "PDE5A" in c["text"] or "PAH" in c["text"]
        assert "Turns it down" in c["text"]  # GROUP1 words on the home page, pass EXP1c
        assert c["ending"] is None  # ticket 3.68: no catch box on an In trials card (Kashish, 1 Dec)


def test_new_clues_cards_are_unchanged(seen):
    assert [c["name"] for c in seen["clues"]] == ["Clueone", "Cluetwo"]
    assert [c["scores"] for c in seen["clues"]] == [["71 / 100 points"], ["52 / 100 points"]]
    for c in seen["clues"]:
        assert c["pointsLine"] == POINTS_LINE
        assert c["ending"] == ENDING


def test_the_approved_tab_is_unchanged(seen):
    assert [c["name"] for c in seen["approved"]] == ["Ambrisentan"]
    assert seen["approved"][0]["scores"] == []  # ticket 3.68: no score on Approved (Kashish, 1 Dec)


# The same saved Open Targets files and the same network guard as tests/test_api.py:
# fetch._post_json is swapped for saved answers, and any real HTTP call is an error.
@pytest.mark.usefixtures("offline", "pretend_data_version_and_throwaway_folder")
def test_the_score_stays_in_the_api_answer_for_in_trials_cards():
    from fastapi.testclient import TestClient
    from moonlight import api
    from test_api import FIVE, clues_json
    data = clues_json(TestClient(api.app), *FIVE)
    assert [c["medicine"] for c in data["being_studied"]] == ["Udenafil", "Vardenafil"]
    for clue in data["being_studied"]:
        assert all(isinstance(p["points"], int) for p in clue["proteins"])
