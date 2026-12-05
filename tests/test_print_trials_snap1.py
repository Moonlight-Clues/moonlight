"""Ticket SNAP1. The printed page carries the In trials tab.

After the In trials sentence, the register (the plain page behind "Print this page") prints:
  a. "Recruiting now": every recruiting trial the panel lists, in the panel's order (the API's order,
     "All countries"), each with its NCT number, title, phase, status and the link written out. No cap.
  b. An In trials table: one row per medicine, in the page's order, with protein and direction, the
     highest phase, the trial rows the card shows and the source link written out.
  c. Each folded box the In trials tab shows, under its own title as the screen writes it.
Each list prints its first 20 medicines, then "Showing the first 20 of N medicines in trials."
(new words, unsigned, on Kashish's sheet). The trials-checked line and "Not every trial is listed."
stay. Black on white in day and night, the safety line top and bottom, New clues as it was.

The diseases, all from the frozen test files (no network):
- fragile X syndrome: no approved medicine, 4 in trials, 3 recruiting.
- pulmonary arterial hypertension: the list and both boxes (48 and 27, so both are cut at 20).
- Friedreich ataxia: a ClinicalTrials.gov-only box (PAH's saved data has none).
- a disease with 0 trials: no disease in the saved cut has 0 trials (every one with proteins has some),
  so this is heritable PAH's real answer with its trial parts taken out (being_studied empty; no boxes,
  no recruiting, no trial lines), handed to the page in place of the API's.
The pages file is built as test_tab_counts_g16.py builds it, and the site is served the same way.
"""

import json
import lzma
import re
import shutil
import subprocess
import threading
import time

import pytest
import uvicorn

import test_disease_page_p6 as p6
import test_tab_counts_g16 as g16
from moonlight import api, ot_copy

READ = p6.ROOT / "tests" / "snap1_print_trials" / "read.js"
FRAGILE_X, PAH, HPAH = p6.FRAGILE_X, p6.PAH, p6.HPAH
FRIEDREICH = "MONDO_0100339"
SLUGS = {**p6.SLUGS, FRIEDREICH: "friedreich-ataxia"}

SAFETY = p6.SAFETY
CAP = "Showing the first 20 of {n} medicines in trials."
INVITED = "By invitation only. Your doctor can ask the trial team."
NOT_EVERY = "Not every trial is listed."
DASH = "—"

pytestmark = g16.pytestmark


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("snap1")
    cut = folder / "proof_cut.sqlite"
    cut.write_bytes(lzma.decompress(p6.CUT.read_bytes()))
    out = folder / "pages.sqlite"
    import conftest
    with pytest.MonkeyPatch.context() as mp:
        p6._restore_doors(mp)
        mp.setenv(ot_copy.FILE_ENV, str(cut))
        mp.setattr(conftest, "_years_on", True)
        try:
            p6.P4.build(cut, out, sorted(SLUGS.items()), workers=1, log=lambda line: None)
        finally:
            p6.P4.stop_app()
            ot_copy.forget()
            api.forget_answers()
    return {"cut": cut, "pages": out}


PAGES = {"fragile_x": FRAGILE_X, "pah": PAH, "friedreich": FRIEDREICH, "none": HPAH}
TRIAL_PARTS = ("more_in_trials", "new_in_trials", "ctgov_only", "recruiting", "trials_count_line",
               "trials_sources_line", "all_trials")


def without_trials(answer):
    """The answer with every trial part taken out: 0 trials."""
    out = {key: value for key, value in answer.items() if key not in TRIAL_PARTS}
    out["being_studied"] = []
    out["recruiting"] = None
    return out


@pytest.fixture(scope="module")
def answers(built):
    import conftest
    out = {}
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(conftest, "_years_on", True)
        g16._serve(built, mp)
        site = g16.TestClient(api.app, follow_redirects=False)
        for name, disease_id in PAGES.items():
            answer = site.get("/api/clues", params={"disease_id": disease_id})
            assert answer.status_code == 200, name
            out[name] = answer.json()
        out["none"] = without_trials(out["none"])
        ot_copy.forget()
        api.forget_answers()
    return out


@pytest.fixture(scope="module")
def seen(built, answers):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    pages = [{"key": name, "url": f"/?disease={disease_id}", "night": False} for name, disease_id in PAGES.items()]
    pages[-1]["answer"] = answers["none"]  # handed to the page in place of the API's answer
    pages += [{"key": "pah night", "url": f"/?disease={PAH}", "night": True},
              {"key": "pah drawn", "url": "/disease/" + SLUGS[PAH], "night": False}]
    import conftest
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(conftest, "_years_on", True)
        g16._serve(built, mp)
        port = g16._free_port()
        server = uvicorn.Server(uvicorn.Config(api.app, host="127.0.0.1", port=port, log_level="error",
                                               lifespan="off"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        while not server.started:
            time.sleep(0.05)
        try:
            run = subprocess.run([node, str(READ), f"http://127.0.0.1:{port}", json.dumps(pages)],
                                 capture_output=True, text=True, timeout=900)
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            ot_copy.forget()
            api.forget_answers()
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def countries_words(countries):
    """The panel's country words for a row (countriesWords with no country chosen), for checking only."""
    names = sorted(countries or [])
    if len(names) > 3:
        return ", ".join(names[:3]) + f" and {len(names) - 3} more"
    return "".join(names) if len(names) < 2 else ", ".join(names[:-1]) + " and " + names[-1]


def phase_words(tokens, year):
    """The panel's own phase text (studyPhaseWords + phaseAndStarted), for checking only."""
    found = [re.match(r"^(EARLY_)?PHASE_?(\d)$", token) for token in tokens or []]
    found = [hit for hit in found if hit]
    if found and not any(hit.group(1) for hit in found):
        phase = "Phase " + "/".join(hit.group(2) for hit in found)
    else:
        phase = " / ".join(("Early " if hit.group(1) else "") + "Phase " + hit.group(2) for hit in found)
    return " · ".join(part for part in (phase, f"Started {year}" if isinstance(year, int) else "") if part)


# ---- the saved answers hold what the ticket speaks about ----

def test_the_answers_are_the_ones_the_ticket_names(answers):
    fx = answers["fragile_x"]
    assert fx["approved"] == [] and len(fx["being_studied"]) == 4
    pah = answers["pah"]
    assert pah["being_studied"] and len(pah["more_in_trials"]) > 20 and len(pah["new_in_trials"]) > 20
    assert answers["friedreich"]["ctgov_only"]["cards"]
    none = answers["none"]
    assert none["being_studied"] == [] and not none.get("more_in_trials") and not none.get("new_in_trials")
    assert not none.get("ctgov_only") and not (none.get("recruiting") or {}).get("total")


@pytest.mark.parametrize("key", list(PAGES) + ["pah night", "pah drawn"])
def test_the_page_draws_and_prints_without_an_error(seen, key):
    assert seen[key]["errors"] == []


# ---- a. Recruiting now ----

@pytest.mark.parametrize("name", ["fragile_x", "pah", "friedreich"])
def test_every_recruiting_trial_is_printed_in_the_panels_order(seen, answers, name):
    trials = answers[name]["recruiting"]["trials"]
    printed = seen[name]["register"]
    screen = seen[name]["screen"]
    assert printed["recruitingShown"]
    assert printed["recruitingHead"] == screen["recruitingHeading"] == "Recruiting now"
    assert printed["recruitingCaution"] == screen["recruitingCaution"]
    assert printed["recruitingFact"].startswith(
        ("1 trial is" if answers[name]["recruiting"]["total"] == 1 else "")) and "Checked on " in printed["recruitingFact"]
    assert len(printed["recruiting"]) == len(trials)  # no cap
    for row, trial in zip(printed["recruiting"], trials):
        nct, phase, rest = row
        assert nct == [trial["nct_id"]]
        assert phase == ([phase_words(trial["phases"], trial.get("start_year"))]
                         if phase_words(trial["phases"], trial.get("start_year")) else [DASH])
        status = INVITED if trial["status"] == "ENROLLING_BY_INVITATION" else "Recruiting now"
        # Ticket SNAP2 (MAIN 8, 5 Dec 2026) changed this line: the row also names its countries, in the
        # panel's words, before the address. Before SNAP2: title, status, address.
        where = countries_words(trial.get("countries"))
        assert rest == [part for part in (trial.get("title") or "", status, where, trial.get("url") or DASH) if part]


def test_pah_prints_more_recruiting_trials_than_the_panel_shows_at_first(seen, answers):
    assert len(seen["pah"]["register"]["recruiting"]) == len(answers["pah"]["recruiting"]["trials"]) > 20


def test_no_recruiting_part_without_recruiting_trials(seen):
    printed = seen["none"]["register"]
    assert not printed["recruitingShown"] and printed["recruiting"] == []


# ---- b. the In trials table ----

def _check_rows(printed_rows, screen_cards, answer_cards):
    assert [row["cells"][0][0] for row in printed_rows] == [card["name"] for card in screen_cards][:20]
    for row, on_screen, card in zip(printed_rows, screen_cards, answer_cards):
        assert on_screen["name"] == card.get("medicine", card.get("name"))
        medicine, proteins, directions, source = row["cells"]
        if card.get("proteins"):
            assert proteins == [protein["symbol"] for protein in card["proteins"]]
            assert directions == [protein["direction"] for protein in card["proteins"]]
        else:
            assert proteins == [DASH] and directions == [DASH]
        # The source link written out, or the card's own words in its place.
        if "medicine" not in card:
            assert source == [on_screen["onlyLine"]]
        elif card.get("source"):
            assert source == [card["source"]]
        else:
            assert source == [on_screen["noStudy"]]
        notes = row["notes"]
        # Ticket SNAP2 (MAIN 8, 5 Dec 2026) changed this check: no bare phase line over the trial rows (the
        # screen card has none). Only a card with no trial row shows its phase badge, and the paper prints it
        # first. Before SNAP2 every card with a phase printed it first.
        if card.get("trial_phase") and on_screen["rows"]:
            assert card["trial_phase"] not in notes
        elif card.get("trial_phase") and on_screen["phase"]:
            assert notes[0] == on_screen["phase"]
        for trial in on_screen["rows"]:  # every trial row the card shows, its number and its link
            line = " · ".join(part for part in (trial["nct"], trial["phase"], trial["line"]) if part)
            assert line in notes
            if trial["url"]:
                assert notes[notes.index(line) + 1] == trial["url"]
        if on_screen["all"]:
            assert on_screen["all"]["words"] in notes and on_screen["all"]["url"] in notes


@pytest.mark.parametrize("name", ["fragile_x", "pah", "friedreich"])
def test_the_in_trials_table_is_the_cards_in_the_pages_order(seen, answers, name):
    printed, screen = seen[name]["register"], seen[name]["screen"]
    assert printed["mainHead"] == ["Medicine", "Protein", "Turns it", "Source"]
    assert printed["listHead"] == "Already being studied for this disease"  # the tab's own heading
    assert len(printed["main"]) == min(20, len(answers[name]["being_studied"])) == len(screen["main"][:20])
    _check_rows(printed["main"], screen["main"], answers[name]["being_studied"])


def test_fragile_x_prints_its_four_medicines_and_their_trial_numbers(seen, answers):
    printed = seen["fragile_x"]["register"]
    assert len(printed["main"]) == 4
    names = [row["cells"][0][0] for row in printed["main"]]
    assert names == [card["medicine"] for card in answers["fragile_x"]["being_studied"]]
    text = " ".join(" ".join(row["notes"]) for row in printed["main"])
    for card in answers["fragile_x"]["being_studied"]:
        for trial in (card.get("studies") or [])[:3]:
            assert trial["nct_id"] in text


# ---- c. the folded boxes ----

def test_pah_prints_both_boxes_under_their_titles_cut_at_20(seen, answers):
    printed, screen = seen["pah"]["register"], seen["pah"]["screen"]
    assert [box["title"] for box in printed["boxes"]] == [box["title"] for box in screen["boxes"]]
    assert [box["id"] for box in screen["boxes"]] == ["more-trials-box", "new-trials-box"]
    for box_printed, box_screen, key in zip(printed["boxes"], screen["boxes"], ["more_in_trials", "new_in_trials"]):
        cards = answers["pah"][key]
        assert len(box_printed["rows"]) == 20
        assert box_printed["lines"] == [CAP.format(n=len(cards))]
        _check_rows(box_printed["rows"], box_screen["cards"], cards)


def test_friedreich_prints_the_clinicaltrials_gov_only_box(seen, answers):
    printed, screen = seen["friedreich"]["register"], seen["friedreich"]["screen"]
    only = answers["friedreich"]["ctgov_only"]
    box_screen = [box for box in screen["boxes"] if box["id"] == "ctgov-only-box"][0]
    box_printed = [box for box in printed["boxes"] if box["title"] == box_screen["title"]][0]
    assert only["note"] in box_printed["lines"]
    assert len(box_printed["rows"]) == min(20, len(only["cards"]))
    _check_rows(box_printed["rows"], box_screen["cards"], only["cards"])


def test_the_main_list_prints_no_cap_line_under_20(seen):
    for name in ("fragile_x", "pah", "friedreich"):
        assert seen[name]["register"]["count"] is None


# ---- a disease with 0 trials ----

def test_a_disease_with_no_trials_prints_the_sentence_and_the_screens_empty_words(seen):
    printed, screen = seen["none"]["register"], seen["none"]["screen"]
    assert printed["trials"].startswith("0 medicines. ")
    assert printed["main"] == [] and printed["boxes"] == [] and printed["listHead"] is None
    assert printed["studiedNote"] == screen["studiedNote"] == "No medicine in this data is being studied for this disease."


# ---- what stays ----

@pytest.mark.parametrize("key", list(PAGES) + ["pah night", "pah drawn"])
def test_the_safety_line_is_at_top_and_bottom(seen, key):
    printed = seen[key]["register"]
    assert printed["safety"] == printed["footerSafety"] == SAFETY


@pytest.mark.parametrize("name", ["fragile_x", "pah", "friedreich"])
def test_the_checked_line_and_not_every_trial_stay(seen, name):
    printed, screen = seen[name]["register"], seen[name]["screen"]
    assert NOT_EVERY in printed["trials"]
    assert screen["checked"] and printed["checked"] == screen["checked"]
    assert printed["finished"] == screen["finished"]


@pytest.mark.parametrize("key", ["pah", "pah night", "fragile_x"])
def test_black_on_white_in_day_and_night(seen, key):
    printed = seen[key]["register"]
    assert printed["colours"] == ["rgb(0, 0, 0)"]
    assert printed["background"] == "rgb(255, 255, 255)" and printed["bodyBackground"] == "rgb(255, 255, 255)"
    if key == "pah night":
        assert printed["mode"] == "dark"


def test_the_new_clues_table_is_as_it_was(seen, answers):
    printed = seen["pah"]["register"]
    assert printed["headings"] == ["APPROVED", "IN TRIALS", "NEW CLUES"]
    assert printed["clueHead"] == ["Medicine", "Protein", "Turns it", "Points / 100", "Source"]
    assert printed["clueRows"] == 10


def test_the_server_drawn_page_prints_the_same_in_trials_part(seen):
    today, drawn = seen["pah"]["register"], seen["pah drawn"]["register"]
    for part in ("recruiting", "main", "boxes", "trials", "checked"):
        assert drawn[part] == today[part], part


def test_the_new_words_are_marked_unsigned_in_the_page():
    page = (p6.ROOT / "web" / "index.html").read_text(encoding="utf-8")
    at = page.index('" medicines in trials."')
    assert "UNSIGNED" in page[max(0, at - 600):at]
