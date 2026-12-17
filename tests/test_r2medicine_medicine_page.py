"""Ticket R2-MEDICINE. The medicine page drawn to the REFRESH2 canvas (medicine boards), using r2_style.

1. The tiles are the tabs: Approved, In trials, New clues, each with its count (New clues too). The page opens on
   the first tab with content, by PMFIX1's rule (doxapram opens on Approved).
2. The red boxed warning keeps its live style and sits under the summary, above Print, Share and New search.
3. The molecule drawing is 88 px beside the name, its zoom on its corner; the credit "Drawn by Moonlight from ChEMBL
   data (CC BY-SA 3.0)" is one quiet line under the summary.
4. Approval cards: no "{n} records in the database" (L7); "Source record" stays. The withdrawal note shows once, on
   the card it is about.
5. New clues: when every clue goes through one protein, "Each clue below goes through {symbol}." once above the
   list (L4), and no per-row protein line; otherwise "through X" on each row.
6. Below the tabs: Proteins it acts on, then "Chemical codes" as a closed fold, then What changed as it is now.
7. The sources heading is "Sources" (L5). A withdrawn-only page (rofecoxib) uses the standard frame.

No network. Made-up rows drawn by the page code itself, and MED3's small built site.
The browser checks (320 and 1280, light and night, Inter and DejaVu Sans) are in the ticket's report.
"""

import json
import pathlib
import re

from moonlight import chem_block, drawings, explain, medicine_page

from test_medicine_pages_med3 import (RECORD, WITHDRAWAL, _entry, _row, built, cards_in, element,  # noqa: F401
                                      medicine_rows, site, strip_inert, text_of)

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORDS = ROOT / "moonlight" / "words.json"
METFORMIN = "CHEMBL1431"  # a real drawing file in moonlight/drawings/ and real codes in the facts files
BOXED_URL = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=x"
CREDIT = "Drawn by Moonlight from ChEMBL data (CC BY-SA 3.0)"


def _clue(n, *proteins):
    return {"disease_id": f"MONDO_8{n:03d}", "disease_slug": f"c{n:03d}", "disease_name": f"clue disease {n:03d}",
            "disease_level": "listed",
            "proteins": [{"symbol": s, "direction": d} for s, d in proteins]}


def _metformin(**extra):
    """Metformin as the board draws it: two approvals (one card with a withdrawal note), a boxed warning."""
    approved = [_entry("MONDO_0005015", "diabetes-mellitus", "Diabetes mellitus", reports=1780),
                _entry("MONDO_0005148", "type-2-diabetes-mellitus", "Type 2 diabetes mellitus", reports=3560,
                       withdrawal_note=WITHDRAWAL)]
    trials = [_entry("MONDO_0007254", "breast-cancer", "Breast cancer", trial_phase="Phase 3", study_total=24)]
    row = _row(approved=approved, trials=trials, drug_type="Small molecule", has_smiles=True,
               boxed_warning_source=BOXED_URL, database_withdrawal=True,
               first_approved={"year": 1995, "region": "US"}, **extra)
    row.update(id=METFORMIN, slug="metformin", name="Metformin", forms=["Metformin", "Metformin Hydrochloride"],
               proteins=[{"id": "ENSG00000115159", "symbol": "GPD2", "direction": "down"}],
               clues=[_clue(n, ("NDUFS4", "down")) for n in range(3)] + [_clue(3, ("MT-ND1", "down"))])
    return row


def _at(page, needle):
    found = page.find(needle)
    assert found >= 0, needle
    return found


# ------------------------------------------------------------------ 1. tiles are the tabs

def test_the_tiles_are_the_tabs_with_a_count_on_each_new_clues_too():
    page = medicine_page.render(_metformin(), RECORD)
    assert 'id="tiles"' not in page  # one row of tiles, and it is the tabs
    nav = element(page, "tabs")
    tiles = re.findall(r'(?s)<a class="tab tile[^"]*"[^>]*>.*?</a>', nav)
    assert [text_of(t) for t in tiles] == ["2 Approved", "1 In trials", "4 New clues"]
    assert [re.search(r'data-tab="(\w+)"', t).group(1) for t in tiles] == ["approved", "trials", "clues"]
    assert [re.search(r'href="([^"]+)"', t).group(1) for t in tiles] == [
        "?tab=approved#tabs", "?tab=trials#tabs", "?tab=clues#tabs"]
    assert 'aria-current="true"' in tiles[0] and " on" in re.search(r'class="([^"]+)"', tiles[0]).group(1)
    # The New clues count is the number of rows /api/medicine-clues gives: no clue is in the HTML.
    assert len(medicine_page.clues_answer(_metformin())["rows"]) == 4
    assert "clue disease" not in strip_inert(page)


def test_a_zero_tile_stays_muted_and_the_page_opens_on_the_first_tab_with_content():
    # PMFIX1's rule: doxapram has nothing on its main Approved list, but its folded boxes hold diseases.
    doxapram = _row(approved=[_entry("MONDO_0005087", "respiratory-system-disorder", "Respiratory system disorder")],
                    wide=["MONDO_0005087"],
                    trials=[_entry("MONDO_0002258", "apnea", "Apnea", trial_phase="Phase 3", study_total=1)])
    page = medicine_page.render(doxapram, RECORD)
    nav = element(page, "tabs")
    first = re.search(r'(?s)<a class="tab tile[^"]*"[^>]*id="tab-approved".*?</a>', nav).group(0)
    # Ticket COUNT1 (Harper, 17 Dec 2026): the tile counts the wider-group row, so it is 1 and no longer muted (was
    # " zero" and "0 Approved"). The page still opens on Approved.
    assert " zero" not in first and " on" in first and text_of(first) == "1 Approved"
    assert 'hidden' not in re.search(r'<section [^>]*id="panel-approved"[^>]*>', page).group(0)
    # Nothing in Approved or its boxes: In trials; nothing there either: New clues.
    trials_only = _row(trials=[_entry("MONDO_0002258", "apnea", "Apnea", trial_phase="Phase 2", study_total=1)])
    assert 'hidden' not in re.search(r'<section [^>]*id="panel-trials"[^>]*>', medicine_page.render(trials_only, RECORD)).group(0)
    clues_only = _row()
    clues_only["clues"] = [_clue(1, ("KCNK3", "down"))]
    assert re.search(r'<section [^>]*id="panel-clues"[^>]*>', medicine_page.render(clues_only, RECORD)).group(0).count("hidden") == 0


# ------------------------------------------------------------------ 2. the boxed warning

def test_the_warning_sits_between_the_summary_and_the_action_row_in_its_live_red_style():
    page = medicine_page.render(_metformin(), RECORD)
    found = strip_inert(element(page, "found"))
    summary = _at(found, 'id="first-year"')
    warning = _at(found, 'id="boxed-warning"')
    actions = _at(found, 'class="page-actions top-actions"')
    assert summary < warning < actions < _at(found, 'id="tabs"')
    # The live style: its own rule in the page's CSS is untouched, and the shared style never names it.
    assert "#found>#boxed-warning.proof-note{line-height:normal;padding:6px 10px;border:2px solid var(--bw-border);" \
           "border-left:5px solid var(--warn)}" in page
    assert "boxed-warning" not in medicine_page.R2_MEDICINE_CSS
    assert re.search(r'<p class="proof-note" id="boxed-warning" data-slot="boxed-warning">', page)


# ------------------------------------------------------------------ 3. the drawing and its credit

def test_the_drawing_is_88_px_beside_the_name_with_its_credit_once_under_the_summary():
    page = medicine_page.render(_metformin(), RECORD)
    head = element(page, "medicine-head")
    assert 'id="medicine-title"' in head and 'id="drawing"' in head  # beside the name
    assert 'class="mol-open"' in element(page, "drawing")  # the zoom, on its corner (CSS below)
    assert page.count(CREDIT) == 1 and 'class="mol-credit"' not in page
    credit = element(page, "drawing-credit")
    assert text_of(credit) == CREDIT
    found = strip_inert(element(page, "found"))
    assert _at(found, 'id="first-year"') < _at(found, 'id="drawing-credit"') < _at(found, 'id="boxed-warning"')
    css = medicine_page.R2_MEDICINE_CSS
    assert "width:88px" in css and "height:88px" in css
    # No drawing, no credit line: a protein medicine keeps its words beside the name.
    protein = _row(drug_type="Antibody", approved=[_entry("MONDO_1", "d1", "disease 1")])
    other = medicine_page.render(protein, RECORD)
    assert CREDIT not in other and 'id="drawing-credit"' not in other
    assert "Protein medicine" in element(other, "medicine-head")


# ------------------------------------------------------------------ 4. approval cards

def test_approval_cards_have_no_record_count_and_keep_source_record():
    page = medicine_page.render(_metformin(), RECORD)
    assert "records in the database" not in page and "record in the database" not in page
    cards = cards_in(element(page, "panel-approved"))
    assert len(cards) == 2 and all(">Source record</a>" in c for c in cards)


def test_metformin_and_every_page_of_the_built_site_have_no_records_in_the_database(site, built):
    pages = [r for r in medicine_rows(built) if r["page"]]
    assert pages
    for row in pages:
        page = site.get(f"/medicine/{row['slug']}").text
        assert "in the database</" not in page and "records in the database" not in page, row["slug"]
        assert "record in the database" not in page, row["slug"]
    metformin = medicine_page.render(_metformin(), RECORD)
    assert "records in the database" not in metformin


def test_the_withdrawal_note_shows_once_on_the_card_it_is_about():
    page = medicine_page.render(_metformin(), RECORD)
    assert strip_inert(page).count(WITHDRAWAL) == 1
    cards = cards_in(element(page, "panel-approved"))
    assert WITHDRAWAL not in cards[0] and WITHDRAWAL in cards[1]  # Type 2 diabetes mellitus's card
    assert 'id="withdrawal-line"' not in page
    # No card carries it: the medicine's own line stays, once, under the summary.
    row = _metformin()
    row["diseases"]["approved"][1]["card"].pop("withdrawal_note")
    page = medicine_page.render(row, RECORD)
    assert strip_inert(page).count(WITHDRAWAL) == 1 and 'id="withdrawal-line"' in page
    found = strip_inert(element(page, "found"))
    assert _at(found, 'id="boxed-warning"') < _at(found, 'id="withdrawal-line"') < _at(found, 'top-actions')


# ------------------------------------------------------------------ 5. New clues through one protein

def test_clues_through_one_protein_say_it_once_and_rows_drop_the_protein_line():
    row = _metformin()
    row["clues"] = [_clue(n, ("NDUFS4", "down")) for n in range(12)]
    answer = medicine_page.clues_answer(row)
    assert answer["one_protein"] == {"symbol": "NDUFS4", "direction": "down"}
    assert medicine_page.CLUES_ONE_PROTEIN == "Each clue below goes through {symbol}."
    script = medicine_page.page_script(row)
    assert "Each clue below goes through {symbol}." in script and "one_protein" in script
    # Two proteins anywhere: each row keeps its own "through X".
    for clues in ([_clue(1, ("NDUFS4", "down")), _clue(2, ("MT-ND1", "down"))],
                  [_clue(1, ("NDUFS4", "down"), ("MT-ND1", "down"))]):
        row["clues"] = clues
        assert medicine_page.clues_answer(row)["one_protein"] is None
    row["clues"] = []
    assert medicine_page.clues_answer(row)["one_protein"] is None
    assert medicine_page.clues_answer(_metformin())["ending"] in (explain.ENDING, explain.ENDING_MANY)


# ------------------------------------------------------------------ 6. below the tabs

def test_below_the_tabs_proteins_then_chemical_codes_closed_then_how_we_know_and_what_changed():
    page = medicine_page.render(_metformin(), RECORD)
    found = strip_inert(page)
    fold = element(page, "chem-fold")
    assert fold.startswith('<details class="wider-box" id="chem-fold"') and " open" not in fold.split(">", 1)[0]
    assert text_of(re.search(r"(?s)<summary>(.*?)</summary>", fold).group(1)).startswith("Chemical codes")
    smiles, key = chem_block.codes(METFORMIN)
    assert smiles in fold and key in fold and "From ChEMBL data (CC BY-SA 3.0)" in fold
    assert _at(found, 'id="panel-clues"') < _at(found, 'id="proteins"') < _at(found, 'id="chem-fold"') \
        < _at(found, 'id="how-we-know"')
    assert page.count('id="chem"') <= 1 and _at(found, 'id="tabs"') < _at(found, 'id="chem-fold"')
    # No drawing, no codes.
    assert 'id="chem-fold"' not in medicine_page.render(_row(approved=[_entry("MONDO_1", "d1", "d 1")]), RECORD)


# ------------------------------------------------------------------ 7. sources and the withdrawn-only page

def _rofecoxib():
    return medicine_page.row_for_tests(
        id="CHEMBL122", slug="rofecoxib", name="Rofecoxib", forms=["Rofecoxib"], page=medicine_page.SHORT,
        extra={"withdrawn_details": [{"regions": ["Worldwide"], "year": 2004,
                                      "sources": ["https://www.govinfo.gov/x", "https://apps.who.int/y"]}]})


def test_rofecoxib_draws_in_the_standard_frame():
    page = medicine_page.render(_rofecoxib(), RECORD)
    found = strip_inert(element(page, "found"))
    title = _at(found, 'id="medicine-title"')
    withdrawn = _at(found, "Withdrawn: Worldwide, 2004, according to the database.")
    actions = _at(found, 'class="page-actions top-actions"')
    sources = _at(found, 'id="sources"')
    assert title < withdrawn < actions < sources
    row = re.search(r'(?s)<div class="page-actions top-actions">.*?</div>', found).group(0)
    assert [text_of(b) for b in re.findall(r"(?s)<(?:button|a)\b[^>]*>(.*?)</(?:button|a)>", row)] == [
        "Print this page", "Share", "New search"]
    assert strip_inert(page).count("New search") == 1  # the action row, once
    section = element(page, "sources")
    assert text_of(re.search(r"(?s)<h2[^>]*>(.*?)</h2>", section).group(1)) == "Sources"
    assert [text_of(a) for a in re.findall(r"(?s)<a [^>]*>(.*?)</a>", section)] == ["govinfo.gov", "apps.who.int"]
    assert "Sources:" not in page
    # The same frame as a full page: the head block, the shared style, and a script that wires Print and Share.
    assert 'id="medicine-head"' in page and "R2-STYLE" in page and "window.print()" in page
    assert 'noindex' in page  # still kept but unlisted


def test_the_words_l4_and_l5_are_pending_v2_rows():
    assert medicine_page.W163 == "Sources"
    rows = {r["key"]: r for r in json.loads(WORDS.read_text(encoding="utf-8"))}
    for key, text, log in (("medicine_page.CLUES_ONE_PROTEIN", "Each clue below goes through {symbol}.", "L4"),
                           ("medicine_page.W163", "Sources", "L5")):
        assert rows[key]["text"] == text and rows[key]["signed_by"] == "Shreshth" and rows[key]["log"] == log  # SIGN1
        assert rows[key]["signed_on"] >= "2026-12-16"
    assert rows["r2_style.SHOW_K_MORE"]["log"] == "L2"
    assert drawings.WORDS["credit"]["text"] == CREDIT  # an old word, moved, not changed
