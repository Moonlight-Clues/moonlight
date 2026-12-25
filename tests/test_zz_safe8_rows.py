"""Ticket SAFE8 (MAIN 17, 25 Dec 2026). Two card lines for wrongly "Approved" cards.

Shreshth's written yes under the V2.0 freeze and the words, both given with the ticket:

  R, a retired use: "No longer on the label." The card stays on the main Approved list, in its place.
  S, a medicine given beside the treatment: "Supports the treatment. It is not the treatment." The card moves to a
  folded box under the main list, headed "Not a treatment for this disease.", and is not counted under Approved.

R is used only when the medicine has at least one current US, EU or Japanese label and none names the use (MAIN 17,
rulings v2, 25 Dec 2026). A label for a discontinued product is not a current label. Nine rows came out by that rule;
their numbers are not used again.
Ticket SAFE8B (MAIN 17, 25 Dec 2026) adds C-699: allopurinol on lymphoma, the leukemia row's line, box and label.

The rows are moonlight/label_lines.json, 30 rows from C-661 to C-699. Each label was opened on 25 Dec 2026. No network.
"""

import copy
import gzip
import json
import pathlib
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)
import test_medicine_pages_med3 as med3  # noqa: E402

from moonlight import (alerts_job, claim_check, corrections_page, data_json, disease_page, engine,  # noqa: E402
                       label_line_page, medicine_page, ot_copy)

pytestmark = [pytest.mark.label_lines, *helper.MARKS]

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOON = ROOT / "moonlight"
P4, MP2 = helper.P4, med3.MP2
R_LINE = "No longer on the label."
S_LINE = "Supports the treatment. It is not the treatment."
S_BOX = "Not a treatment for this disease."
CATARACT = "MONDO_0005129"
RECORD = {"release": "26.09", "copy_built": "2026-11-20T00:00:00Z", "trials_checked": "2026-12-03"}

RETIRED = {("CHEMBL419", "MONDO_0005113"), ("CHEMBL163", "MONDO_0005354"), ("CHEMBL163", "MONDO_0005231"),
           ("CHEMBL485", "HP_0003394"), ("CHEMBL1200558", "MONDO_0005249"),
           ("CHEMBL1201621", "EFO_0700081"), ("CHEMBL1201621", "MONDO_0015183")}
TAKEN_OUT = {663, 664, 666, 667, 669, 671, 673, 674, 675}  # numbers never used again
NO_ROW = {("CHEMBL36", "MONDO_0005136"), ("CHEMBL717", "MONDO_0005206"),  # a current EU label names the use
          # held: only an old or discontinued label names the use, or there is no current label anywhere
          ("CHEMBL118", "MONDO_0021055"), ("CHEMBL3039502", "MONDO_0018906"), ("CHEMBL19019", "HP_0012531"),
          ("CHEMBL1201255", "MONDO_0008315"), ("CHEMBL1201561", "MONDO_0005105"), ("CHEMBL41355", "HP_0001250"),
          ("CHEMBL2368925", "EFO_0004888"),
          ("CHEMBL1201836", "MONDO_0004948")}  # the last one is ofatumumab, CLL
SUPPORTING = {("CHEMBL1738", "MONDO_0007254"), ("CHEMBL1467", "MONDO_0004992"), ("CHEMBL1201568", "MONDO_0004992"),
              ("CHEMBL667", CATARACT), ("CHEMBL1077", CATARACT), ("CHEMBL139", CATARACT), ("CHEMBL469", CATARACT),
              ("CHEMBL1021", CATARACT), ("CHEMBL1006", "MONDO_0005627"), ("CHEMBL1098", "HP_0100790"),
              ("CHEMBL1467", "MONDO_0005059"), ("CHEMBL1467", "MONDO_0005062"),  # C-699, SAFE8B
              ("CHEMBL1201594", "MONDO_0005059"), ("CHEMBL18442", "MONDO_0005062"),
              ("CHEMBL18442", "HP_0006775"), ("CHEMBL3833384", "MONDO_0005070"), ("CHEMBL18442", "MONDO_0018908"),
              ("CHEMBL1679", "MONDO_0009807"), ("CHEMBL1908841", "MONDO_0009807"), ("CHEMBL1006", "MONDO_0008170"),
              ("CHEMBL5095030", "MONDO_0009693"), ("CHEMBL18442", "MONDO_0009693"), ("CHEMBL3894860", "MONDO_0008433")}


def _rows():
    return json.loads((MOON / "label_lines.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ the list

def test_the_rows_are_the_ones_whose_label_was_opened():
    rows = _rows()
    assert [r["id"] for r in rows[:30]] == [f"C-{n}" for n in range(661, 700) if n not in TAKEN_OUT]
    assert (len(RETIRED), len(SUPPORTING)) == (7, 23)
    assert not {r["id"] for r in rows} & {f"C-{n}" for n in TAKEN_OUT}
    assert {(r["medicine_id"], r["disease_id"]) for r in rows[:30] if r["kind"] == "retired"} == RETIRED
    assert {(r["medicine_id"], r["disease_id"]) for r in rows[:30] if r["kind"] == "supporting"} == SUPPORTING
    for r in rows:
        assert set(r) == {"id", "medicine_id", "disease_id", "date", "kind", "label"}  # a link, never label text


def test_the_cards_left_as_they_are_have_no_row():
    diseases = {r["disease_id"] for r in _rows()}
    names = json.loads((MOON / "names.json").read_text(encoding="utf-8"))
    assert not {names[d].lower() for d in diseases} & {"miosis", "mydriasis", "amnesia"}  # the six wait; midazolam
    pairs = {(r["medicine_id"], r["disease_id"]) for r in _rows()}
    assert not pairs & NO_ROW


def test_the_words_are_the_signed_ones_and_only_the_engine_holds_them():
    assert (engine.RETIRED_LINE, engine.SUPPORTING_LINE, engine.SUPPORTING_BOX_LABEL) == (R_LINE, S_LINE, S_BOX)
    assert disease_page.SUPPORTING_TITLE == medicine_page.SUPPORTING_TITLE == S_BOX
    assert data_json.SUPPORTING_COUNT == {"supports_the_treatment": S_LINE}


@pytest.mark.parametrize("change", [{"kind": "other"}, {"label": "http://x"}, {"label": ""}, {"date": "soon"},
                                    {"note": "extra"}])
def test_a_row_written_another_way_is_refused(monkeypatch, change):
    good = {"id": "C-900", "medicine_id": "A", "disease_id": "B", "date": "2026-12-25", "kind": "retired",
            "label": "https://example.org"}
    monkeypatch.setattr(engine, "_read_label_lines", lambda: [good])
    assert engine.label_lines_by_hand()[0].line == R_LINE
    monkeypatch.setattr(engine, "_read_label_lines", lambda: [{**good, **change}])
    with pytest.raises(ValueError):
        engine.label_lines_by_hand()


def test_a_pair_written_twice_or_also_in_the_red_box_is_refused(monkeypatch):
    good = _rows()[0]
    monkeypatch.setattr(engine, "_read_label_lines", lambda: [good, good])
    with pytest.raises(ValueError):
        engine.label_lines_by_hand()
    red = sorted(engine.corrections())[0]
    monkeypatch.setattr(engine, "_read_label_lines", lambda: [{**good, "medicine_id": red[0], "disease_id": red[1]}])
    with pytest.raises(ValueError):
        engine.label_lines_by_hand()


def test_corrections_page_lists_every_row_with_its_line_and_link():
    page = corrections_page.page_html()
    for r in _rows():
        assert r["label"].replace("&", "&amp;") in page, r["id"]
    assert page.count(R_LINE) >= len(RETIRED) and page.count(S_LINE) >= len(SUPPORTING)


# ------------------------------------------------------------------ the counts and the listing

def _facts(n=3, **boxes):
    return {"disease": {"id": CATARACT, "name": "cataract"},
            "approved": [{"id": f"M{i}", "medicine": f"M{i}"} for i in range(n)], **boxes}


def test_a_supporting_card_is_not_counted_under_approved():
    facts = _facts(supporting_box=["M0", "M1"])
    counts = P4.counts_of(facts)
    assert counts["approved_main"] == 1 and counts["approved_rows"] == 3
    assert [one.id for one in alerts_job.main_approved(facts)] == ["M2"]


def test_a_page_is_not_unlisted_because_its_cards_moved_to_the_box():
    """Check 1. A page whose every Approved card moved is still listed, so it stays in the sitemap and A to Z."""
    all_moved = P4.counts_of(_facts(supporting_box=["M0", "M1", "M2"]))
    assert all_moved["approved_main"] == 0 and all_moved["trials_tab"] == 0
    assert P4.level_of(CATARACT, all_moved, 3) == "listed"
    assert P4.level_of(CATARACT, P4.counts_of(_facts(0))) == "unlisted"


def test_a_page_with_only_the_box_does_not_claim_trials_in_its_title():
    """Hernia: its one Approved card moved to the box and it has no trials."""
    row = {"id": "HP_0100790", "name": "Hernia", "level": "listed", "approved_main": 0, "trials_tab": 0,
           "facts": {"supporting_box": ["CHEMBL1098"]}}
    assert disease_page.title_and_description(row) == ("Hernia | Moonlight",
                                                       disease_page.SEO4_NONE.format(name="Hernia"))
    assert disease_page.title_and_description({**row, "trials_tab": 2})[0].startswith(
        "Hernia: medicines in clinical trials")


# ------------------------------------------------------------------ the pages, from a real saved page

FIX = ROOT / "tests" / "fixtures" / "emp1" / "hypertensive_disorder_page.json.gz"


def _page_with(retired=1, supporting=2):
    """The real saved hypertensive disorder page, with its first main cards given the lines, as api._build_clues does."""
    saved = json.loads(gzip.decompress(FIX.read_bytes()))
    facts = copy.deepcopy(saved["facts"])
    off = set(facts.get("wrong_approvals_box") or []) | set(facts.get("no_regulator_box") or [])
    main = [c for c in facts["approved"] if c["id"] not in off]
    if supporting is None:
        supporting = len(main)
    for card in main[:retired]:
        card.update(label_note=R_LINE, label_note_url="https://example.org/old?a=1&b=2")
    beside = main[retired:retired + supporting]
    for card in beside:
        card.update(label_note=S_LINE, label_note_url="https://example.org/label")
    if beside:
        facts["supporting_box"] = [c["id"] for c in beside]
    row = {**saved, "facts": facts, "corrections": 0, "release": "26.09", "proteins": [], "proteins_total": 0,
           **P4.counts_of(facts)}
    row.setdefault("clues_main", 0)
    row["level"] = P4.level_of(row["id"], row, len(facts.get("supporting_box") or ()))
    return row, main[:retired], beside, main[retired + supporting:]


def _drawn(tmp_path, row):
    out = tmp_path / "pages.sqlite"
    P4.write_rows(out, [row], RECORD)
    pages = disease_page.Pages.open(out)
    stored = pages.by_slug(row["slug"])
    return stored, disease_page.render(stored, pages.record, tab="approved")


def test_the_disease_page_keeps_r_in_place_and_folds_s_under_the_main_list(tmp_path):
    row, retired, beside, rest = _page_with()
    stored, page = _drawn(tmp_path, row)
    main = med3.element(page, "approved-cards")
    box = med3.element(page, "supporting-box")
    assert retired[0]["medicine"] in main and R_LINE in main and S_LINE not in main
    assert 'href="https://example.org/old?a=1&amp;b=2">Source record</a>' in main
    assert med3.text_of(box).replace("( 2 )", "(2)").startswith(f"{S_BOX} (2) Tap to open") and " open" not in med3.opening_tag(page, "supporting-box")
    for card in beside:
        assert disease_page.esc(card["medicine"]) in box
    assert box.count(S_LINE) == 2 and 'href="https://example.org/label">Source record</a>' in box
    assert page.index('id="approved-cards"') < page.index('id="supporting-box"') < page.index('id="narrower-box"')
    assert stored["approved_main"] == len(retired) + len(rest)


def test_a_page_with_no_label_line_has_none_of_this(tmp_path):
    row, _, _, _ = _page_with(retired=0, supporting=0)
    _, page = _drawn(tmp_path, row)
    assert "supporting-box" not in page and label_line_page.CSS not in page and "medicine.label_note" not in page and disease_page.live_parts()["tail"] in page


def test_the_json_answer_gives_the_box_its_own_value_and_count():
    row, _, beside, rest = _page_with()
    answer = data_json.disease_answer(row)
    assert answer["counts"]["supports_the_treatment"] == {"n": 2, "means": S_LINE}
    assert answer["counts"]["approved"]["n"] == 1 + len(rest)
    rows = [r for r in answer["tabs"]["approved"]["rows"] if r["box"] == "supports_the_treatment"]
    assert [r["id"] for r in rows] == [c["id"] for c in beside]
    assert all(S_LINE in r["grey"] and "https://example.org/label" in r["sources"] for r in rows)
    first = answer["tabs"]["approved"]["rows"][0]
    assert first["box"] == "main"
    plain, *_ = _page_with(0, 0)
    assert "supports_the_treatment" not in data_json.disease_answer(plain)["counts"]
    assert claim_check.APPROVED_BOXES["supports_the_treatment"] in claim_check.STANDINGS
    assert claim_check.means("supports_the_treatment") == S_LINE


# ------------------------------------------------------------------ the medicine's own page

@pytest.fixture
def medicine_row(tmp_path):
    """A medicine whose only approved disease is a supporting one."""
    row, _, beside, _ = _page_with(retired=0, supporting=1)
    card = beside[0]
    copy_file = med3._tiny_copy(tmp_path / "copy.sqlite", [(card["id"], card["medicine"].upper(), "APPROVAL", None, [])])
    found = MP2.invert([(row["id"], row["slug"], row["name"], row["level"], row["facts"])])
    rows = MP2.rows_for(found, ot_copy.Copy(copy_file), [], [], addresses={card["id"]: "helper-medicine"})
    out = tmp_path / "medicines.sqlite"
    MP2.write_rows(out, {card["id"]: rows[card["id"]]}, RECORD)
    medicines = medicine_page.Medicines.open(out)
    return medicines, medicines.by_slug("helper-medicine"), row


def test_the_medicine_page_shows_the_disease_the_same_way_and_stays_listed(medicine_row):
    """Check 2. A medicine whose only disease moved to the box keeps its page, listed."""
    medicines, row, disease = medicine_row
    assert row["page"] == "full" and medicine_page.is_listed(row) and row["page_listed"] == 1
    assert [r["slug"] for r in medicine_page.listed_rows(medicines)] == ["helper-medicine"]
    assert medicine_page.numbers_of(row)["approved_tab"] == 0  # not counted under Approved
    page = medicine_page.render(row, medicines.record)
    box = med3.element(page, "supporting-box")
    assert med3.text_of(box).startswith(f"{S_BOX} (1)") and S_LINE in box
    assert f'href="/disease/{disease["slug"]}"' in box
    assert "Not listed as approved" not in med3.text_of(page)
    # A no-regulator disease beside it: "approved for 1 disease, but gives no regulator record" would leave this one out.
    both = {**row, "diseases": {**row["diseases"], "no_regulator": row["diseases"]["supporting"]}}
    assert medicine_page.group_of(both) == "B1" and "regulator record" not in medicine_page.first_line(both)
    assert medicine_page.title_and_description(both)[1] is None
    answer = data_json.medicine_answer(row, medicines.record)
    assert answer["counts"]["supports_the_treatment"] == {"n": 1, "means": S_LINE}
    assert [r["box"] for r in answer["tabs"]["approved"]["rows"]] == ["supports_the_treatment"]


# ------------------------------------------------------------------ the script's redraw, in a real browser

BROWSER = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8"), FACTS = fs.readFileSync(process.argv[2], "utf-8");
const SITE = "http://moonlight.test";
const read = () => {
  const names = id => [...document.querySelectorAll("#" + id + " .card")].map(c => [
    c.querySelector('[data-slot="medicine-name"]').textContent.trim(),
    [...c.querySelectorAll('[data-slot="label-note"]')].map(p => p.textContent + "|" + p.querySelector("a").href)]);
  const box = document.getElementById("supporting-box");
  return { main: names("approved-cards"), box: names("supporting-cards"), open: box.open, hidden: box.hidden,
           title: box.querySelector("summary").textContent.replace(/\s+/g, " ").trim(),
           tab: document.querySelector("#tab-approved .tab-count").textContent,
           dead: document.querySelectorAll("a:not([href])").length, wide: document.documentElement.scrollWidth };
};
(async () => {
  const browser = await chromium.launch(), out = {};
  for (const [name, js, width] of [["server", false, 390], ["script", true, 390], ["narrow", true, 320]]) {
    const context = await browser.newContext({ viewport: { width, height: 844 }, javaScriptEnabled: true });
    const page = await context.newPage(), errors = [];
    page.on("pageerror", e => errors.push(String(e)));
    await context.route("**/*", route => {
      const url = route.request().url();
      if (url === SITE + "/page") return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
      if (js && url.startsWith(SITE + "/api/clues?")) return route.fulfill({ contentType: "application/json", body: FACTS });
      return route.abort();
    });
    await page.goto(SITE + "/page");
    if (js) await page.waitForFunction(() => !document.getElementById("clues-drawn") || !document.getElementById("clues-drawn").hidden);
    out[name] = { ...await page.evaluate(read), errors };
    if (js) {
      await page.click("#supporting-box summary");
      // the words follow the fold's own toggle event, which the browser sends a moment after the tap
      await page.waitForFunction(() => document.querySelector("#supporting-box summary").textContent.includes("Tap to close"));
      out[name].tapped = await page.evaluate(() => document.querySelector("#supporting-box summary").textContent.replace(/\s+/g, " ").trim());
    }
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


def test_the_script_draws_what_the_server_drew(tmp_path):
    if not shutil.which("node"):
        pytest.skip("node is not here")
    row, retired, beside, _ = _page_with()
    _, page = _drawn(tmp_path, row)
    (tmp_path / "page.html").write_text(page, encoding="utf-8")
    facts = {**row["facts"], "new_clues": row["facts"].get("new_clues") or []}
    (tmp_path / "facts.json").write_text(json.dumps(facts), encoding="utf-8")
    run = subprocess.run(["node", "-e", BROWSER, str(tmp_path / "page.html"), str(tmp_path / "facts.json")],
                         capture_output=True, text=True, timeout=120, cwd=ROOT)
    if run.returncode and "Cannot find module" in run.stderr:
        pytest.skip("playwright is not here")
    assert run.returncode == 0, run.stderr[-2000:]
    seen = json.loads(run.stdout)
    server, script = seen["server"], seen["script"]
    assert not script["errors"]
    for key in ("main", "box", "title", "tab", "open", "hidden"):
        assert script[key] == server[key], key
    assert [name for name, _ in script["box"]] == [c["medicine"] for c in beside]
    assert script["title"] == f"{S_BOX} (2) Tap to open" and script["tapped"] == f"{S_BOX} (2) Tap to close"
    assert sum(bool(lines) for _, lines in script["main"]) == len(retired)
    assert seen["narrow"]["wide"] <= 320 and script["dead"] == server["dead"]


def test_every_place_the_script_changes_is_in_the_frozen_page_once():
    tail = disease_page.live_parts()["tail"]
    assert label_line_page.script_with_lines(tail) != tail
    with pytest.raises(ValueError):
        label_line_page.script_with_lines("")
    assert "supporting" not in (ROOT / "web" / "index.html").read_text(encoding="utf-8")
