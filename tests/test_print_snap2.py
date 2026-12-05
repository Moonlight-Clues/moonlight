"""Ticket SNAP2. Printout fixes from DA10.

1. Overflow: printed links and long words wrap, so nothing widens the sheet past the page. The cystic
   fibrosis printout's sheet is no wider than the page, and every link prints in full.
2. Country: each Recruiting now row on paper names its country (or countries), as the panel knows it,
   and the list's top line says it covers all countries, in the panel's own words ("Country",
   "All countries (N)").
3. No bare phase line under an In trials medicine whose card shows trial rows (the screen card has no
   such line; Baclofen for fragile X).
4. Approved on paper follows the screen: newest approval first, with the first-approved year line, and
   the screen's own order words.
5. The New clues count on paper is the tab's count (49, not 50, for PAH).
6. "NEW CLUES" is never alone at a page foot: it prints on the same page as its first row.

The diseases, all from the frozen test files (no network): pulmonary arterial hypertension, cystic
fibrosis and fragile X syndrome. The pages file is built and the site served as in
test_print_trials_snap1.py.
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

READ = p6.ROOT / "tests" / "snap2_print" / "read.js"
PAH, FRAGILE_X = p6.PAH, p6.FRAGILE_X
CF = "MONDO_0009061"
SLUGS = {PAH: p6.SLUGS[PAH], FRAGILE_X: p6.SLUGS[FRAGILE_X], CF: "cystic-fibrosis"}
PAGES = {"pah": PAH, "cf": CF, "fragile_x": FRAGILE_X}
SWEEP = 18  # prints of PAH with "NEW CLUES" pushed down 60 px further each time: more than one A4 page

pytestmark = g16.pytestmark


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("snap2")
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
    return {"cut": cut, "pages": out, "folder": folder}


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
        ot_copy.forget()
        api.forget_answers()
    return out


@pytest.fixture(scope="module")
def seen(built):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    if not shutil.which("pdftotext"):
        pytest.skip("needs pdftotext to read the printed pages")
    pages = [{"key": name, "url": f"/?disease={disease_id}", "sweep": SWEEP if name == "pah" else 0}
             for name, disease_id in PAGES.items()]
    pdfs = built["folder"] / "pdf"
    pdfs.mkdir(exist_ok=True)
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
            run = subprocess.run([node, str(READ), f"http://127.0.0.1:{port}", json.dumps(pages), str(pdfs)],
                                 capture_output=True, text=True, timeout=900)
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            ot_copy.forget()
            api.forget_answers()
    assert run.returncode == 0, run.stderr[-3000:]
    out = json.loads(run.stdout)
    for key, one in out.items():
        one["pdf"] = pdf_pages(pdfs / f"{key}.pdf")
    return out


def pdf_pages(path):
    """The printed text, one string per page."""
    text = subprocess.run(["pdftotext", "-raw", str(path), "-"], capture_output=True, text=True, check=True).stdout
    return text.split("\f")


def countries_words(countries):
    """The panel's country words for a row (countriesWords with no country chosen), for checking only."""
    names = sorted(countries or [])
    if len(names) > 3:
        return ", ".join(names[:3]) + f" and {len(names) - 3} more"
    return names[0] if len(names) < 2 else ", ".join(names[:-1]) + " and " + names[-1]


def test_the_answers_are_the_ones_the_ticket_names(answers):
    assert answers["pah"]["recruiting"]["trials"] and answers["cf"]["recruiting"]["trials"]
    assert any(card["medicine"] == "Baclofen" and card.get("trial_phase") and card.get("studies")
               for card in answers["fragile_x"]["being_studied"])


@pytest.mark.parametrize("key", list(PAGES))
def test_the_page_draws_and_prints_without_an_error(seen, key):
    assert seen[key]["errors"] == []


# ---- 1. nothing widens the sheet past the page ----

@pytest.mark.parametrize("key", ["cf", "pah"])
def test_the_printed_sheet_is_no_wider_than_the_page(seen, key):
    paper = seen[key]["paper"]
    assert paper["page"] == 718
    assert paper["docWidth"] <= paper["page"], paper
    assert paper["sheet"] <= paper["page"] and paper["right"] <= paper["page"] + 0.5, paper


@pytest.mark.parametrize("key", ["cf", "pah"])
def test_every_link_prints_in_full(seen, key):
    paper = seen[key]["paper"]
    assert paper["links"]
    for link in paper["links"]:
        assert link["scroll"] <= link["client"] and link["right"] <= paper["page"] + 0.5, link
    printed = re.sub(r"\s+", "", "".join(seen[key]["pdf"]))
    for link in paper["links"]:
        assert link["text"] in printed, link["text"]


# ---- 2. each Recruiting now row names its countries; the top line says all countries ----

@pytest.mark.parametrize("name", ["pah", "cf", "fragile_x"])
def test_each_recruiting_row_names_its_countries(seen, answers, name):
    rows, trials = seen[name]["register"]["recruiting"], answers[name]["recruiting"]["trials"]
    assert len(rows) == len(trials)
    for row, trial in zip(rows, trials):
        if trial.get("countries"):
            assert countries_words(trial["countries"]) in row[2], (trial["nct_id"], row)


@pytest.mark.parametrize("name", ["pah", "cf", "fragile_x"])
def test_the_recruiting_list_says_it_covers_all_countries(seen, answers, name):
    screen, printed = seen[name]["screen"], seen[name]["register"]
    assert screen["countryLabel"] == "Country"
    assert screen["allCountries"] == f"All countries ({answers[name]['recruiting']['total']})"
    assert printed["recruitingCountry"] == screen["countryLabel"] + ": " + screen["allCountries"]


# ---- 3. no bare phase line over the trial rows ----

def test_baclofen_for_fragile_x_has_no_bare_phase_line(seen, answers):
    card = [card for card in answers["fragile_x"]["being_studied"] if card["medicine"] == "Baclofen"][0]
    row = [row for row in seen["fragile_x"]["register"]["trials"] if row["cells"][0][0] == "Baclofen"][0]
    assert card["trial_phase"] not in row["notes"]


@pytest.mark.parametrize("name", ["pah", "cf", "fragile_x"])
def test_no_in_trials_medicine_with_trial_rows_prints_a_bare_phase_line(seen, answers, name):
    printed = seen[name]["register"]
    cards = answers[name]["being_studied"]
    for row, card in zip(printed["trials"], cards):
        if card.get("studies") and card.get("trial_phase"):
            assert card["trial_phase"] not in row["notes"], card["medicine"]


# ---- 4. Approved follows the screen: newest first, year line, the screen's order words ----

@pytest.mark.parametrize("name", ["pah", "cf"])
def test_approved_on_paper_is_in_the_screens_order_with_its_year_lines(seen, name):
    screen, printed = seen[name]["screen"], seen[name]["register"]
    assert any(card["year"] for card in screen["approved"])  # the years are on, so the screen is newest first
    assert [row["cells"][0][0] for row in printed["approved"]] == [card["name"] for card in screen["approved"]]
    for row, card in zip(printed["approved"], screen["approved"]):
        if card["year"]:
            assert row["notes"][0] == card["year"], card["name"]
            assert card["year"].startswith("First approved: ")
        else:
            assert not any(note.startswith("First approved: ") for note in row["notes"])


@pytest.mark.parametrize("name", ["pah", "cf"])
def test_approved_on_paper_uses_the_screens_order_words(seen, name):
    screen, printed = seen[name]["screen"], seen[name]["register"]
    assert printed["approvedTop"] == screen["tabWords"]
    assert screen["orderNote"] == "Newest approvals are listed first. Newer does not mean better."
    assert printed["approvedOrder"] == screen["orderNote"]


# ---- 5. the New clues count is the tab's ----

def test_pah_new_clues_count_is_the_tabs_49(seen, answers):
    assert seen["pah"]["screen"]["cluesTab"] == "(49)"
    assert len(answers["pah"]["new_clues"]) == 50
    assert seen["pah"]["register"]["cluesCount"] == (
        "Showing the first 10 of 49 new clues. Being first on the list does not mean best.")


@pytest.mark.parametrize("name", list(PAGES))
def test_new_clues_count_matches_the_tab(seen, name):
    tab = int(seen[name]["screen"]["cluesTab"].strip("()"))
    count = seen[name]["register"]["cluesCount"]
    if tab:
        assert re.search(rf" of {tab} new clues?\.", count), count


# ---- 6. "NEW CLUES" is never alone at a page foot ----

def _heading_page_holds_first_row(pages, first):
    at = [place for place, text in enumerate(pages) if re.search(r"^\s*NEW CLUES\s*$", text, re.M)]
    assert len(at) == 1, at
    text = pages[at[0]]
    return first in text[re.search(r"^\s*NEW CLUES\s*$", text, re.M).end():]


@pytest.mark.parametrize("key", list(PAGES))
def test_new_clues_heading_prints_with_its_table(seen, key):
    first = seen[key]["register"]["clueNames"]
    if first:
        assert _heading_page_holds_first_row(seen[key]["pdf"], first[0])


def test_new_clues_heading_never_sits_alone_at_a_page_foot(seen):
    first = seen["pah"]["register"]["clueNames"][0]
    assert len(seen["pah"]["sweep"]) == SWEEP
    alone = [file for file in seen["pah"]["sweep"] if not _heading_page_holds_first_row(pdf_pages(file), first)]
    assert alone == []
