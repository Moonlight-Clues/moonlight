"""Ticket 3.56. Approval-year fixes from the year check (ticket 3.45).

Decided by Kashish on 1 Dec (spoken; sheet Part 4 to be signed).
Reads the real moonlight/approval_years.json only. No network.

Each year and record number is from year_check.csv (branch
ticket-3-45-year-check). The source link is the Drugs@FDA page of that record.
"""

import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TABLE = json.loads((ROOT / "moonlight" / "approval_years.json").read_text(encoding="utf-8"))
APPL = "https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo="

CHANGED = [  # (id, name, new year, record)
    ("CHEMBL262777", "vancomycin", 1964, "060180"),
    ("CHEMBL267345", "amphotericin B", 1964, "060570"),
    ("CHEMBL3989751", "neomycin", 1964, "060304"),
    ("CHEMBL29", "penicillin G", 1947, "060074"),
]
ADDED = [
    ("CHEMBL660", "amantadine", 1968, "016023"),
    ("CHEMBL1200558", "bacitracin", 1948, "060734"),
    ("CHEMBL428880", "cromolyn", 1982, "018596"),
    ("CHEMBL2110563", "cyanocobalamin", 1949, "007012"),
    ("CHEMBL689", "mannitol", 1964, "013684"),
    ("CHEMBL372795", "streptomycin", 1946, "060076"),
]


@pytest.mark.parametrize("medicine_id, name, year, record", CHANGED + ADDED)
def test_the_ten_years(medicine_id, name, year, record):
    assert TABLE[medicine_id] == {"year": year, "region": "US", "source": APPL + record}


def test_the_table_grew_by_six_only():
    assert len(TABLE) == 2028


# "Or earlier" rows: unchanged (the file's later year stays; two have no year).
OR_EARLIER = {
    "CHEMBL1043": (2005, "021794"),     # dapsone
    "CHEMBL405": (2016, "204326"),      # amphetamine
    "CHEMBL612": (1976, "017078"),      # dextroamphetamine
    "CHEMBL2103737": (2006, "022041"),  # hydroxocobalamin
}


@pytest.mark.parametrize("medicine_id", sorted(OR_EARLIER))
def test_or_earlier_rows_unchanged(medicine_id):
    year, record = OR_EARLIER[medicine_id]
    assert TABLE[medicine_id] == {"year": year, "region": "US", "source": APPL + record}


@pytest.mark.parametrize("medicine_id", ["CHEMBL1201213", "CHEMBL1364"])  # isoetharine, pyridoxine
def test_or_earlier_rows_without_a_year_stay_without(medicine_id):
    assert medicine_id not in TABLE


FORMAL = {  # the 23 formal-year rows, as on main before this ticket
    "CHEMBL196": 2017, "CHEMBL87493": 2020, "CHEMBL1201506": 2017, "CHEMBL582": 2019,
    "CHEMBL545": 2018, "CHEMBL243712": 2020, "CHEMBL25": 1965, "CHEMBL1200370": 2022,
    "CHEMBL113": 1999, "CHEMBL1200668": 2000, "CHEMBL485": 2009, "CHEMBL107": 2009,
    "CHEMBL1509": 2019, "CHEMBL4802224": 2013, "CHEMBL4297955": 1995, "CHEMBL1457": 2013,
    "CHEMBL1624": 2000, "CHEMBL656": 1998, "CHEMBL1215": 2012, "CHEMBL1201479": 1999,
    "CHEMBL1201794": 2016, "CHEMBL468": 1998, "CHEMBL1200928": 1986,
}


def test_the_23_formal_year_rows_unchanged():
    assert len(FORMAL) == 23
    assert {k: TABLE[k]["year"] for k in FORMAL} == FORMAL
    assert all(TABLE[k]["region"] == ("EU" if k == "CHEMBL4297955" else "US") for k in FORMAL)


COMBINATION_ONLY = [  # avibactam, biotin, cilastatin, clavulanic acid, foslevodopa,
    "CHEMBL1689063", "CHEMBL857", "CHEMBL766", "CHEMBL777", "CHEMBL4594379",
    "CHEMBL148", "CHEMBL256087", "CHEMBL404", "CHEMBL3317857", "CHEMBL1198857",
]  # imipenem, menthol, tazobactam, vaborbactam, vilanterol


def test_the_10_combination_only_medicines_stay_without_a_year():
    assert len(COMBINATION_ONLY) == 10
    for medicine_id in COMBINATION_ONLY:
        assert medicine_id not in TABLE
