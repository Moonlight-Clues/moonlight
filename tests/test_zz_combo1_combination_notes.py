"""Ticket COMBO1. Combination-product card notes, using LBL1's own note list.

MAIN 11 scoped this to the roughly 20 disease pages that have Search Console
impressions. This checkout has no Search Console impression data, so the ticket
stops: list the combination_labels.csv candidates that could not be ranked, and
add no card notes. No new public sentence. No network.

LBL1's combination wording is already on one card: "This approval is for a
combination: olanzapine and fluoxetine." A note for any other pair would need
new words, so those rows stay out too. Exemestane, carboprost, and the other
CORR1 pairs are left out by name.
"""

import csv
import json
import pathlib
import subprocess

from test_zz_corr1_hand_corrections import CONFIRMED_ROWS, CORRECTION_ROWS, LEFT_OUT

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSV = ROOT / "docs" / "reports" / "combination_labels.csv"
NOTES = ROOT / "moonlight" / "card_notes.json"
COMBINATION = "This approval is for a combination: olanzapine and fluoxetine."
LITHIUM = "This label covers lithium carbonate and lithium citrate."
FLUOXETINE = "CHEMBL41"
LITHIUM_CITRATE = "CHEMBL1201170"
COMBINATION_LABEL = (
    "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
    "2f6ceda3-3edc-4427-98a6-23e3c930c44d"
)
LITHIUM_LABEL = (
    "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
    "1a04cc23-61fa-455b-9718-2cdcf54036e0"
)
HOME_PATHS = (
    "web/",
    "moonlight/home_page.py",
    "moonlight/site_chrome.py",
    "moonlight/guide_page.py",
    "moonlight/protein_page.py",
)


def _rows():
    with CSV.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _notes():
    return json.loads(NOTES.read_text(encoding="utf-8"))


def unranked_pages(rows=None):
    """Unique disease pages in combination_labels.csv, in file order of first seen."""
    found = {}
    for row in rows if rows is not None else _rows():
        found.setdefault(row["disease_id"], {
            "disease_id": row["disease_id"],
            "disease_name": row["disease_name"],
            "disease_page": row["disease_page"],
            "n": 0,
        })
        found[row["disease_id"]]["n"] += 1
    return list(found.values())


def test_the_repo_has_no_search_console_impression_data():
    names = {path.name.lower() for path in ROOT.rglob("*")
             if path.is_file() and ".git" not in path.parts}
    assert not any("searchconsole" in name or "search_console" in name for name in names)
    assert not any(name.endswith("impressions.csv") or name.endswith("impressions.tsv")
                   for name in names)
    for folder in ("docs", "fixtures", "moonlight"):
        for path in (ROOT / folder).rglob("*"):
            if not path.is_file() or path.suffix.lower() not in {".md", ".csv", ".json", ".txt", ".tsv"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert "Search Console" not in text, path


def test_combo1_adds_no_card_notes():
    assert _notes() == [
        {"medicine_id": FLUOXETINE, "disease_id": "*", "date": "2026-12-09",
         "source": COMBINATION_LABEL, "note": COMBINATION},
        {"medicine_id": LITHIUM_CITRATE, "disease_id": "*", "date": "2026-12-09",
         "source": LITHIUM_LABEL, "note": LITHIUM},
    ]


def test_corr1_rows_are_not_given_combination_notes():
    held = {(row["medicine_id"], row["disease_id"]) for row in _notes()}
    corr1 = LEFT_OUT + tuple((m, d) for _cid, m, d, _label in CORRECTION_ROWS + CONFIRMED_ROWS)
    assert not set(corr1) & held
    by_medicine = {row["medicine_id"] for row in _notes()}
    assert "CHEMBL1200374" not in by_medicine  # exemestane
    assert "CHEMBL1237122" not in by_medicine  # carboprost


def test_the_unranked_candidates_are_the_csv_disease_pages():
    rows = _rows()
    pages = unranked_pages(rows)
    assert len(rows) == 3760
    assert len(pages) == 822
    assert {row["disease_id"] for row in rows} == {page["disease_id"] for page in pages}
    assert all(page["disease_page"].startswith("https://moonlightclues.com/disease/") for page in pages)


def test_lbl1_combination_wording_is_the_only_combination_note():
    combo = [row for row in _notes() if row["note"].startswith("This approval is for a combination:")]
    assert combo == [{"medicine_id": FLUOXETINE, "disease_id": "*", "date": "2026-12-09",
                      "source": COMBINATION_LABEL, "note": COMBINATION}]


def test_the_home_page_header_and_footer_are_unchanged():
    diff = subprocess.run(
        ["git", "diff", "origin/main", "--", *HOME_PATHS],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    assert diff == ""
