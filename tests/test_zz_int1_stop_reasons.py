"""Ticket INT1 (MAIN 17, 26 Dec 2026). Why a trial stopped, and its sponsor, on a disease page's trial rows.

Shreshth's written yes under the V2.0 freeze and the words were given with the ticket. No network: a real saved disease
page, and small trials files written by scripts/build_trials.py's own code.
"""

import copy
import gzip
import importlib.util
import json
import pathlib
import re
import shutil
import sqlite3
import subprocess
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import data_json, disease_page, medicine_page, trial_lines, trials  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
P4 = helper.P4
FIX = ROOT / "tests" / "fixtures" / "emp1" / "hypertensive_disorder_page.json.gz"
RECORD = {"release": "26.12", "copy_built": "2026-12-20T00:00:00Z", "trials_checked": "2026-12-22"}
PHRASES = {
    "Safety_Sideeffects": "Safety or side effects",
    "Negative": "The trial's results did not support continuing",
    "Insufficient_Enrollment": "Too few people joined",
    "Business_Administrative": "A business or sponsor decision",
    "Study_Design": "A problem with the study's design",
    "Logistics_Resources": "A lack of staff, supplies or sites",
    "Another_Study": "Replaced by another study",
    "Study_Staff_Moved": "The study team moved",
    "Covid19": "The Covid-19 pandemic",
    "Regulatory": "A regulator's decision",
}
UNCLEAR = ("Invalid_Reason", "Uncategorised", "No_Context")
SORTED_BY = "Sorted by Open Targets' program."
READ_MORE = "Read more in the register"
LONG = ("Federal State Budgetary Institution of Healthcare & Research, <National> Medical Centre named after "
        "A.B. Example, Ministry.")
STOPPED = "Stopped early"

spec = importlib.util.spec_from_file_location("build_trials_int1", ROOT / "scripts" / "build_trials.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


@pytest.fixture(autouse=True)
def _hand_list(monkeypatch):
    trial_lines.hidden.cache_clear()
    yield
    trial_lines.hidden.cache_clear()


def _hide(monkeypatch, rows):
    monkeypatch.setattr(trial_lines, "_read_hidden", lambda: rows)
    trial_lines.hidden.cache_clear()


# ------------------------------------------------------------------ the words

def test_each_group_gives_its_phrase():
    assert trial_lines.PHRASES == PHRASES
    for group, phrase in PHRASES.items():
        if group == "Negative":  # v3: signed and kept, not drawn until ticket INT1N
            continue
        assert trial_lines.reason_lines("NCT00000001", STOPPED, [group]) == ("Reason:", phrase)


@pytest.mark.parametrize("group", [*UNCLEAR, "A_Group_Open_Targets_Adds_Later"])
def test_an_unclear_group_gives_nothing(group):
    assert trial_lines.reason_lines("NCT00000001", STOPPED, [group]) == ()
    assert trial_lines.reason_lines("NCT00000001", STOPPED, [group, "Covid19"]) == ("Reason:", PHRASES["Covid19"])


def test_negative_is_not_drawn_until_int1n():
    """v3, MAIN 17's ruling. Alone it gives no reason; with another group only the other phrase shows."""
    assert trial_lines.reason_lines("NCT00000001", STOPPED, ["Negative"]) == ()
    assert trial_lines.reason_lines("NCT00000001", STOPPED, ["Covid19", "Negative"]) == ("Reason:", PHRASES["Covid19"])
    assert trial_lines.last_with_reason([{"nct_id": "NCT00000001"}], {"NCT00000001": ("Sponsor: A", ())}) is None


@pytest.mark.parametrize("nct", ["NCT03841448", "NCT01822756"])
def test_the_two_flagged_trials_show_no_reason(nct):
    """Their groups in Open Targets 26.12, with the real hand list; no row of it names Negative."""
    assert trial_lines.reason_lines(nct, STOPPED, ["Negative", "Safety_Sideeffects"]) == ()
    assert (nct, "Negative") not in trial_lines.hidden()


def test_one_two_and_three_reasons():
    three = ["Business_Administrative", "Insufficient_Enrollment", "Logistics_Resources"]
    said = [PHRASES[g] for g in three]
    assert trial_lines.reason_lines("NCT00000001", STOPPED, three[:1]) == ("Reason:", *said[:1])
    assert trial_lines.reason_lines("NCT00000001", STOPPED, three[:2]) == ("Reasons:", *said[:2])
    assert trial_lines.reason_lines("NCT00000001", STOPPED, three) == ("Reasons:", *said)


@pytest.mark.parametrize("status,shown", [("Stopped early", True), ("Paused", True), ("Withdrawn before starting", True),
                                          ("Recruiting", False), ("Not yet recruiting", False), ("Finished 2020", False),
                                          ("Running, not recruiting", False), ("Invitation only", False),
                                          ("Status unknown", False), (None, False)])
def test_only_a_stopped_paused_or_withdrawn_trial_shows_a_reason(status, shown):
    assert bool(trial_lines.reason_lines("NCT00000001", status, ["Study_Design"])) is shown


# ------------------------------------------------------------------ the hand list

ROW = {"nct_id": "NCT00000001", "group": "Safety_Sideeffects", "reason": "The register does not say so.", "date": "2026-12-26",
       "source": "https://clinicaltrials.gov/study/NCT00000001"}


def test_the_hand_list_in_the_repo_reads():
    """v2: MAIN 17's ruling, 78 trials: 46 whose words do not say safety or side effects, 32 that cannot be told."""
    rows = json.loads(trial_lines.HIDDEN_FILE.read_text(encoding="utf-8"))
    assert trial_lines.hidden() == {(row["nct_id"], row["group"]) for row in rows}
    ruled = [row for row in rows if row["date"] == "2026-12-26"]
    assert len({row["nct_id"] for row in ruled}) == len(ruled) == 78
    assert {row["group"] for row in ruled} == {"Safety_Sideeffects"}
    assert all(row["source"] == f"https://clinicaltrials.gov/study/{row['nct_id']}" for row in ruled)
    said = [row["reason"] for row in ruled]
    assert said.count("The register's words do not say safety or side effects.") == 46
    assert said.count("The register's words do not clearly say safety or side effects.") == 32


def test_no_row_hides_the_safety_reason_of_a_trial_whose_words_say_it():
    """The 278 trials read as "says safety or side effects" (INT1, part 1)."""
    says = json.loads((ROOT / "tests" / "fixtures" / "int1" / "says_safety.json").read_text(encoding="utf-8"))
    assert len(set(says)) == 278
    assert not {(nct, "Safety_Sideeffects") for nct in says} & trial_lines.hidden()


def test_a_row_hides_one_group_and_the_other_reasons_stay(monkeypatch):
    two = ["Business_Administrative", "Safety_Sideeffects"]
    _hide(monkeypatch, [ROW])
    assert trial_lines.reason_lines("NCT00000001", STOPPED, two) == ("Reason:", PHRASES["Business_Administrative"])
    _hide(monkeypatch, [ROW, {**ROW, "group": "Business_Administrative"}])  # a trial may have a row for each group
    assert trial_lines.reason_lines("NCT00000001", STOPPED, two) == ()


def test_a_trial_whose_only_group_is_hidden_shows_no_reason_and_no_closing_lines(monkeypatch):
    _hide(monkeypatch, [ROW])
    trial = {"nct_id": "NCT00000001"}
    lines = {"NCT00000001": ("Sponsor: A", trial_lines.reason_lines("NCT00000001", STOPPED, ["Safety_Sideeffects"]))}
    assert lines["NCT00000001"][1] == ()
    assert trial_lines.last_with_reason([trial], lines) is None
    shown = disease_page._TRIAL_LINES.set(lines)
    try:
        card = disease_page._studies_holder({"studies": [{**trial, "status": STOPPED}]}, False)
    finally:
        disease_page._TRIAL_LINES.reset(shown)
    assert "Sponsor: A" in card
    assert not any(words in card for words in ("Reason", SORTED_BY, "Sorted by", READ_MORE))


def test_a_hidden_trial_shows_no_reason(monkeypatch):
    _hide(monkeypatch, [ROW])
    assert trial_lines.reason_lines("NCT00000001", STOPPED, ["Safety_Sideeffects"]) == ()
    assert trial_lines.reason_lines("NCT00000002", STOPPED, ["Safety_Sideeffects"])


@pytest.mark.parametrize("change", [{"nct_id": "NCT1"}, {"source": "http://x"}, {"source": ""}, {"date": "soon"},
                                    {"reason": " "}, {"note": "extra"}, {"group": "Safety"}, {"group": ""}])
def test_a_row_written_another_way_is_refused(monkeypatch, change):
    _hide(monkeypatch, [{**ROW, **change}])
    with pytest.raises(ValueError):
        trial_lines.hidden()


def test_the_same_trial_and_group_written_twice_is_refused(monkeypatch):
    _hide(monkeypatch, [ROW, ROW])
    with pytest.raises(ValueError):
        trial_lines.hidden()


# ------------------------------------------------------------------ the trials file

def _study(nct, sponsor="Example University"):
    return {"protocolSection": {"identificationModule": {"nctId": nct, "briefTitle": "A trial"},
                                "statusModule": {"overallStatus": "TERMINATED"},
                                "designModule": {"studyType": "INTERVENTIONAL"},
                                "sponsorCollaboratorsModule": {"leadSponsor": {"name": sponsor}}}}


def _file(tmp_path, sponsors, groups):
    out = tmp_path / "trials.sqlite"
    builder.build(sorted(sponsors), {}, [_study(n, s) for n, s in sponsors.items()], {}, out, "2026-12-22",
                  stop_groups=groups)
    return out


def test_the_builder_keeps_the_groups_and_never_the_registers_words(tmp_path):
    words = "Sponsor pulled the plug, see protocol"
    report = {"id": "nct00000001", "source": "ClinicalTrials.gov", "diseases": [{"diseaseId": "X_1"}],
              "trialStopReasonCategories": ["Business_Administrative", "Negative"], "trialWhyStopped": words}
    rows = [report, {**report, "id": "nct00000002", "trialStopReasonCategories": None},
            {**report, "id": "x", "source": "EMA"}, {**report, "id": "nct00000009"}]
    groups = builder.stop_groups_from_reports(rows)
    assert groups == {n: ["Business_Administrative", "Negative"] for n in ("NCT00000001", "NCT00000009")}
    out = _file(tmp_path, {"NCT00000001": LONG, "NCT00000002": "B"}, groups)
    con = sqlite3.connect(out)
    assert con.execute("select * from stop_reasons").fetchall() == [
        ("NCT00000001", '["Business_Administrative","Negative"]')]  # one not in the file is left out
    con.close()
    assert words.encode() not in out.read_bytes()
    assert trials.Trials.open(out).sponsors_and_stop_groups(["NCT00000001", "NCT00000002", "NCT00000003"]) == {
        "NCT00000001": (LONG, ("Business_Administrative", "Negative")), "NCT00000002": ("B", ())}


def test_a_file_built_before_int1_gives_the_sponsor_and_no_reason(tmp_path):
    out = _file(tmp_path, {"NCT00000001": "A"}, {"NCT00000001": ["Negative"]})
    con = sqlite3.connect(out)
    con.execute("drop table stop_reasons")
    con.commit()
    con.close()
    assert trials.Trials.open(out).sponsors_and_stop_groups(["NCT00000001"]) == {"NCT00000001": ("A", ())}


# ------------------------------------------------------------------ the page

# Two trials of the Recruiting now panel, as api._recruiting gives them.
RECRUITING = {"checked": "2026-12-22", "total": 1, "countries": [{"name": "France", "count": 1, "by_invitation_count": 1}],
              "trials": [{"nct_id": nct, "title": "A trial", "phases": ["Phase 2"], "countries": ["France"],
                          "url": f"https://clinicaltrials.gov/study/{nct}#contacts-and-locations", "start_year": 2025,
                          "status": status}
                         for nct, status in (("NCT91000001", "RECRUITING"), ("NCT91000002", "ENROLLING_BY_INVITATION"))]}


def _page(tmp_path, monkeypatch, recruiting=None):
    """The saved page, its first card given three trials: stopped with two reasons, stopped with one (hidden trials and
    a running one sit on the next two cards), and a finished one last."""
    saved = json.loads(gzip.decompress(FIX.read_bytes()))
    facts = copy.deepcopy(saved["facts"])
    cards = facts["being_studied"]
    model = cards[0]["studies"][0]

    def trial(number, status):
        nct = f"NCT9000000{number}"
        return {**model, "nct_id": nct, "url": f"https://clinicaltrials.gov/study/{nct}", "status": status}

    cards[0]["studies"] = [trial(1, STOPPED), trial(2, "Withdrawn before starting"), trial(3, "Finished 2020")]
    cards[1]["studies"] = [trial(4, "Recruiting")]
    cards[2]["studies"] = [trial(5, "Paused")]
    row = {**saved, "facts": facts, "corrections": 0, "release": "26.12", "proteins": [], "proteins_total": 0,
           **P4.counts_of(facts)}
    row.setdefault("clues_main", 0)
    row["level"] = "listed"
    out = tmp_path / "pages.sqlite"
    P4.write_rows(out, [row], RECORD)
    stored = disease_page.Pages.open(out).by_slug(row["slug"])
    drawn = {t["nct_id"] for box in trial_lines.BOXES for c in facts[box] for t in (c.get("studies") or [])[:3]}
    sponsors = {nct: "Example University" for nct in drawn}
    sponsors["NCT90000001"] = LONG
    sponsors.update({"NCT91000001": LONG, "NCT91000002": "Example Hospital"})
    groups = {"NCT90000001": ["Insufficient_Enrollment", "Negative", "Study_Design"], "NCT90000002": ["Business_Administrative"],
              "NCT90000003": ["Study_Design"], "NCT90000004": ["Study_Design"], "NCT90000005": ["Safety_Sideeffects"]}
    _hide(monkeypatch, [{**ROW, "nct_id": "NCT90000005"}])
    lines = trial_lines.for_page(stored["facts"], trials.Trials.open(_file(tmp_path, sponsors, groups)), recruiting)
    return stored, lines, disease_page.render(stored, RECORD, tab="trials", recruiting=recruiting, lines=lines)


def _rows(page):
    """Each drawn trial row: its number and the text of each new line."""
    found = []
    for row in re.findall(r'<a class="study-row".*?</a>', page):
        found.append((re.search(r'class="nct">(NCT\d+)', row).group(1),
                      [disease_page.html.unescape(t) for t in re.findall(r'<span class="tl">(.*?)</span>', row)]))
    return found


FIRST_CARD = [
    ("NCT90000001", [f"Sponsor: {LONG}", "Reasons:", PHRASES["Insufficient_Enrollment"], PHRASES["Study_Design"]]),
    ("NCT90000002", ["Sponsor: Example University", "Reason:", PHRASES["Business_Administrative"], SORTED_BY, READ_MORE]),
    ("NCT90000003", ["Sponsor: Example University"]),
    ("NCT90000004", ["Sponsor: Example University"]),  # recruiting: no reason
    ("NCT90000005", ["Sponsor: Example University"]),  # hidden: no reason
]


def test_the_page_draws_the_sponsor_on_every_row_and_the_reasons_where_they_belong(tmp_path, monkeypatch):
    assert len(LONG) == 123
    stored, _, page = _page(tmp_path, monkeypatch)
    rows = _rows(page)
    assert rows[:5] == FIRST_CARD
    drawn = sum(len((c.get("studies") or [])[:3]) for box in trial_lines.BOXES for c in stored["facts"][box])
    assert len(rows) == drawn > 100
    assert all(sum(line.startswith("Sponsor: ") for line in lines) == 1 for _, lines in rows)


def test_a_page_with_no_line_is_byte_for_byte_what_it_was(tmp_path, monkeypatch):
    stored, _, page = _page(tmp_path, monkeypatch)
    plain = disease_page.render(stored, RECORD, tab="trials")
    assert plain == disease_page.render(stored, RECORD, tab="trials", lines={})
    assert "trial-lines" not in plain and 'class="tl"' not in plain and trial_lines.CSS not in plain
    assert disease_page.live_parts()["tail"].splitlines()[-1] in plain
    # And the new page is the old one plus the new parts, nothing else.
    back = re.sub(r'<span class="tl">.*?</span>', "", page).replace(trial_lines.CSS, "")
    back = re.sub(r'<script type="application/json" id="trial-lines">.*?</script>\n', "", back)
    for was, now in trial_lines._SCRIPT_CHANGES:
        back = back.replace(now, was)
    assert back == plain


def test_recruiting_now_has_its_sponsors_and_no_reason(tmp_path, monkeypatch):
    _, plain, _ = _page(tmp_path, monkeypatch)
    assert "NCT91000001" not in plain
    _, lines, page = _page(tmp_path, monkeypatch, RECRUITING)
    assert lines["NCT91000001"] == (f"Sponsor: {LONG}", ()) and lines["NCT91000002"] == ("Sponsor: Example Hospital", ())
    held = json.loads(re.search(r'id="trial-lines">(.*?)</script>', page).group(1))
    assert held["rows"]["NCT91000002"] == ["Sponsor: Example Hospital"]


def test_the_json_answer_does_not_change(tmp_path, monkeypatch):
    stored, _, _ = _page(tmp_path, monkeypatch)
    answer = json.dumps(data_json.disease_answer(stored))
    assert "Example University" not in answer and PHRASES["Study_Design"] not in answer
    assert "lead_sponsor" not in json.dumps(stored["facts"])


def test_medicine_pages_do_not_use_any_of_it():
    """Medicine pages are byte for byte unchanged: their code never reads the lines, and drawing a disease page's
    lines leaves nothing behind for the next page."""
    for name in ("medicine_page.py", "data_json.py", "mcp_server.py", "trials_page.py"):
        text = (ROOT / "moonlight" / name).read_text(encoding="utf-8")
        assert "trial_lines" not in text and "sponsors_and_stop_groups" not in text, name
    assert "study-row" not in pathlib.Path(medicine_page.__file__).read_text(encoding="utf-8")
    assert disease_page._TRIAL_LINES.get() == {}


def test_a_name_cannot_close_the_block():
    block = trial_lines.data_block({"NCT00000001": ("Sponsor: </script><b>", ())})
    assert block.count("</script>") == 1
    assert json.loads(block.split(">", 1)[1].rsplit("</script>", 1)[0])["rows"]["NCT00000001"] == ["Sponsor: </script><b>"]


# ------------------------------------------------------------------ in a real browser

BROWSER = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8"), FACTS = fs.readFileSync(process.argv[2], "utf-8");
const SITE = "http://moonlight.test";
const read = () => {
  const cards = [...document.querySelectorAll("#studied-cards .card")];
  const off = [], styles = new Set();
  for (const card of cards) {
    const edge = card.getBoundingClientRect();
    for (const line of card.querySelectorAll(".tl")) {
      const box = line.getBoundingClientRect();
      if (box.right > edge.right + 0.5 || box.left < edge.left - 0.5 || line.scrollWidth > line.clientWidth + 1) off.push(line.textContent);
      const own = getComputedStyle(line), phase = getComputedStyle(card.querySelector(".phase-t") || line);
      styles.add([own.color === phase.color, own.fontSize === phase.fontSize, own.fontWeight === phase.fontWeight].join());
    }
  }
  const joining = [...document.querySelectorAll("#recruiting-rows .r-row")];
  for (const row of joining) for (const line of row.querySelectorAll(".tl")) {
    const box = line.getBoundingClientRect(), edge = row.getBoundingClientRect();
    if (!box.width || box.right > edge.right + 0.5 || line.scrollWidth > line.clientWidth + 1) off.push(line.textContent);
    const own = getComputedStyle(line), phase = getComputedStyle(row.querySelector(".r-phase"));
    styles.add([own.color === phase.color, own.fontSize === phase.fontSize, own.fontWeight === phase.fontWeight].join());
  }
  return { joining: joining.map(r => [r.querySelector(".r-nct").textContent, [...r.querySelectorAll(".tl")].map(t => t.textContent)]),
           rows: [...document.querySelectorAll("#studied-cards .study-row")].slice(0, 5).map(r => [
             r.querySelector(".nct").textContent, [...r.querySelectorAll(".tl")].map(t => t.textContent)]),
           all: document.querySelectorAll(".study-row").length,
           sponsors: [...document.querySelectorAll(".study-row")].filter(r => r.textContent.includes("Sponsor: ")).length,
           off, styles: [...styles], wide: document.documentElement.scrollWidth, inner: innerWidth };
};
(async () => {
  const browser = await chromium.launch(), out = {};
  for (const js of [false, true]) for (const width of [320, 390, 1280]) for (const theme of ["light", "dark"]) {
    const context = await browser.newContext({ viewport: { width, height: 844 }, javaScriptEnabled: js, colorScheme: theme });
    const page = await context.newPage(), errors = [];
    page.on("pageerror", e => errors.push(String(e)));
    await context.route("**/*", route => {
      const url = route.request().url();
      if (url.startsWith(SITE + "/page")) return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
      if (js && url.startsWith(SITE + "/api/clues?")) return route.fulfill({ contentType: "application/json", body: FACTS });
      return route.abort();
    });
    await page.goto(SITE + "/page?tab=trials");
    if (js) await page.waitForFunction(() => !document.getElementById("clues-drawn") || !document.getElementById("clues-drawn").hidden);
    const one = out[[js ? "script" : "server", width, theme].join(" ")] = { ...await page.evaluate(read), errors };
    if (process.env.INT1_SHOTS) {
      const card = page.locator("#studied-cards .card").first();
      await card.screenshot({ path: process.env.INT1_SHOTS + "/" + [js ? "script" : "server", width, theme].join("-") + ".png" });
      await page.locator("#recruiting-panel").screenshot({ path: process.env.INT1_SHOTS + "/" + ["recruiting", js ? "script" : "server", width, theme].join("-") + ".png" });
    }
    if (js) one.print = await page.evaluate(() => (window.dispatchEvent(new Event("beforeprint")),
      ["register-trials", "register-recruiting"].map(id => document.getElementById(id).textContent).join(" ")));
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


def test_the_browser_shows_the_same_lines_and_nothing_runs_off_the_card(tmp_path, monkeypatch):
    if not shutil.which("node"):
        pytest.skip("node is not here")
    stored, _, page = _page(tmp_path, monkeypatch, RECRUITING)
    (tmp_path / "page.html").write_text(page, encoding="utf-8")
    facts = {**stored["facts"], "new_clues": [], "recruiting": RECRUITING}
    (tmp_path / "facts.json").write_text(json.dumps(facts), encoding="utf-8")
    run = subprocess.run(["node", "-e", BROWSER, str(tmp_path / "page.html"), str(tmp_path / "facts.json")],
                         capture_output=True, text=True, timeout=200, cwd=ROOT)
    if run.returncode and "Cannot find module" in run.stderr:
        pytest.skip("playwright is not here")
    assert run.returncode == 0, run.stderr[-2000:]
    seen = json.loads(run.stdout)
    assert len(seen) == 12
    for name, one in seen.items():
        assert not one["errors"], name
        assert [tuple(r) for r in one["rows"]] == FIRST_CARD, name
        assert one["sponsors"] == one["all"] > 0, name
        assert one["off"] == [] and one["wide"] <= one["inner"], name
        assert one["styles"] == ["true,true,true"], name
        if name.startswith("script"):  # Recruiting now's rows (only the script draws them), then the print view
            assert one["joining"] == [["NCT91000001", [f"Sponsor: {LONG}"]], ["NCT91000002", ["Sponsor: Example Hospital"]]], name
            assert "Sponsor: Example Hospital" in one["print"] and one["print"].count(f"Sponsor: {LONG}") == 2, name
            for _, lines in FIRST_CARD:
                for line in lines:
                    assert line in one["print"], (name, line)
