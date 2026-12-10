"""Ticket CORR4a. The CORR4 list starts with these five cards, marked CORR4a.

docs/reports/corr4_list.md holds the five cards first, then a note that the remaining
CORR1 candidates from correction_candidates.csv follow later, at most 10 rows per PR.
No network. The file sorts among zz so CI's four-part split of the tests does not move.
"""

import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIST = ROOT / "docs" / "reports" / "corr4_list.md"
HOME_PATHS = (
    "web/",
    "moonlight/home_page.py",
    "moonlight/site_chrome.py",
)


def test_the_corr4_list_holds_the_five_cards_marked_corr4a():
    text = LIST.read_text(encoding="utf-8")
    assert "CORR4a" in text
    for card in (
        "Valsartan",
        "congestive heart failure",
        "Atorvastatin",
        "myocardial infarction",
        "Benzoyl peroxide",
        "acne",
        "Ezetimibe",
        "familial hypercholesterolemia",
        "Salmeterol",
        "chronic obstructive pulmonary disease",
    ):
        assert card in text
    assert "at most 10 rows per PR" in text
    assert "correction_candidates.csv" in text
    assert "remaining CORR1 candidates" in text


def test_the_home_page_header_and_footer_are_unchanged():
    diff = subprocess.run(
        ["git", "diff", "origin/main", "--", *HOME_PATHS],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    assert diff == ""
