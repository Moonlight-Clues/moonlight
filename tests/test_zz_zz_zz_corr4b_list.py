"""Ticket CORR4b. The next 10 remaining CORR1 candidates, in the CSV's order.

Nine rows of correction_candidates.csv were already written by CORR1. These ten
are the next ones. None of them is a hand correction or a source swap, so the
hand lists stay as they are. No network. The file sorts last among zz so CI's
four-part split of the tests does not move.
"""

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIST = ROOT / "docs" / "reports" / "corr4_list.md"
HAND = ROOT / "moonlight"

# Medicine and disease ids for these ten cards, including the salt or form id
# where the page's own name could be read either way. None of them is written.
PAIRS = (
    ("CHEMBL1160819", "MONDO_0005010"),  # ammonia N-13, coronary artery disorder
    ("CHEMBL2110557", "MONDO_0005010"),  # rubidium chloride
    ("CHEMBL1200727", "MONDO_0005010"),  # rubidium chloride Rb-82
    ("CHEMBL6067977", "MONDO_0005010"),  # technetium Tc-99m sestamibi
    ("CHEMBL6069485", "MONDO_0005010"),  # technetium sestamibi
    ("CHEMBL1200535", "MONDO_0005010"),  # thallous chloride Tl-201
    ("CHEMBL4302512", "MONDO_0005010"),  # thallous chloride
    ("CHEMBL932", "MONDO_0005010"),  # dipyridamole injection
    ("CHEMBL679", "MONDO_0005041"),  # epinephrine, glaucoma
    ("CHEMBL647", "MONDO_0005041"),  # apraclonidine, glaucoma
    ("CHEMBL1201341", "MONDO_0005041"),  # echothiophate, glaucoma
    ("CHEMBL1534", "MONDO_0015486"),  # riboflavin, keratoconus
    ("CHEMBL1201794", "MONDO_0015486"),  # riboflavin 5'-phosphate, keratoconus
    ("CHEMBL4650462", "MONDO_0020753"),  # regdanvimab, COVID-19
)
DIAGNOSTIC_IDS = {medicine for medicine, _disease in PAIRS}
LISTS = (
    "corrections.json",
    "confirmed.json",
    "approvals.json",
    "source_overrides.json",
    "card_notes.json",
    "left_out.json",
    "limits.json",
    "withdrawals.json",
)


def _section():
    text = LIST.read_text(encoding="utf-8")
    start = text.index("## CORR4b")
    end = text.index("## Remaining", start)
    return text[start:end]


def _rows():
    found = []
    for line in _section().splitlines():
        if not line.startswith("| ") or line.startswith("| #") or line.startswith("|---"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        assert len(cells) == 6, cells
        found.append(cells)
    return found


def test_the_corr4b_section_holds_the_next_ten_rows():
    text = LIST.read_text(encoding="utf-8")
    assert "CORR4b" in text
    assert "at most 10 rows per PR" in text
    assert "correction_candidates.csv" in text
    assert "remaining CORR1 candidates" in text
    rows = _rows()
    assert len(rows) == 10
    assert [row[0] for row in rows] == [str(n) for n in range(1, 11)]
    medicines = [row[1] for row in rows]
    diseases = [row[2] for row in rows]
    assert medicines == [
        "Ammonia N-13",
        "Rubidium Rb-82",
        "Technetium Tc-99m sestamibi",
        "Thallous chloride Tl-201",
        "Dipyridamole",
        "Epinephrine",
        "Apraclonidine",
        "Echothiophate",
        "Riboflavin",
        "Regdanvimab",
    ]
    assert diseases == [
        "coronary artery disorder",
        "coronary artery disorder",
        "coronary artery disorder",
        "coronary artery disorder",
        "coronary artery disorder",
        "glaucoma",
        "glaucoma",
        "glaucoma",
        "keratoconus",
        "COVID-19",
    ]
    for row in rows:
        assert row[5] == "unchanged"
        words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", row[4])
        assert 1 <= len(words) <= 15, (row[1], len(words), row[4])
    section = _section()
    for setid in (
        "c857724f-b172-4844-ad42-6fa4c42b0405",
        "b3c0cc0c-2f4b-4e08-8a84-3cb77473c2e8",
        "07c893fc-cfba-1d98-0232-6448463afb87",
        "0da81fc0-a137-46d3-9378-d8053a82e61a",
        "02e40b4e-80bb-4456-9d16-6f8a2f7ec5f0",
        "3ed35d7d-616c-43cd-9776-705821afc1f0",
        "00f18845-ccde-8678-e063-6294a90a3374",
        "04ad82af-e7ba-4f40-a120-be9d33cf0c7b",
        "8afc8951-db76-4f27-8752-7c0d6aa47244",
        "f82cfe92-1a24-11e3-8ffd-0800200c9a66",
    ):
        assert setid in section
    assert "https://www.ema.europa.eu/en/medicines/human/EPAR/regkirona" in section


def test_these_ten_are_not_written_on_a_hand_list():
    held = set()
    for name in LISTS:
        rows = json.loads((HAND / name).read_text(encoding="utf-8"))
        for row in rows:
            held.add((row["medicine_id"], row["disease_id"]))
    assert not set(PAIRS) & held
    diagnostic = json.loads((HAND / "diagnostic.json").read_text(encoding="utf-8"))
    assert not DIAGNOSTIC_IDS & {row["medicine_id"] for row in diagnostic}
