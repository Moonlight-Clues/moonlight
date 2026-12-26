"""Ticket CLUE9 (MAIN 17, 24 Dec 2026). Wrong-way New clues on Brugada syndrome and X-linked agammaglobulinemia.

Safety fix under the V2.0 freeze, ordered in MAIN 17. Hand list and tests only. No network.
A pair is kept only when a source states what the disease as named is, and the medicine is named
on its own label or on a published Brugada drugs-to-avoid list. Parent and child pages are added
only when the same medicine is a New clue there and the same source names that disease.

  A. Brugada syndrome MONDO_0015263: thirteen SCN5A-down New clues. MedlinePlus Genetics says
     SCN5A mutations reduce the flow of sodium ions into cells. Each medicine is named on
     BrugadaDrugs.org's avoid or preferably-avoid list, or its own label warns on Brugada.
  B. Bruton-type agammaglobulinemia MONDO_0010421 (X-linked): eight BTK-down New clues.
     MedlinePlus Genetics says the absence of functional BTK protein blocks B cell development.

Left shown: the parent agammaglobulinemia page (Orphanet says that name is a group of disorders);
numbered Brugada pages; quinidine (the PMC review says it is used to prevent arrhythmias in BrS);
and every other SCN5A-down New clue that no opened label or avoid list names.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
BRUGADA, XLA = "MONDO_0015263", "MONDO_0010421"
AGAMMA = "MONDO_0015977"
SRC_BRUGADA = "https://medlineplus.gov/genetics/condition/brugada-syndrome/"
SRC_XLA = "https://medlineplus.gov/genetics/condition/x-linked-agammaglobulinemia/"
# Page order of the New clues kept. (medicine id, disease id, source)
BRUGADA_MEDS = (
    "CHEMBL2111112",  # vernakalant, preferably-avoid list
    "CHEMBL79",       # lidocaine, preferably-avoid list
    "CHEMBL741",      # lamotrigine, preferably-avoid list and US label
    "CHEMBL58323",    # lacosamide, US label
    "CHEMBL1068",     # oxcarbazepine, avoid list
    "CHEMBL108",      # carbamazepine, preferably-avoid list
    "CHEMBL16",       # phenytoin, preferably-avoid list
    "CHEMBL631",      # propafenone, avoid list and US label
    "CHEMBL640",      # procainamide, avoid list
    "CHEMBL652",      # flecainide, avoid list and UK label
    "CHEMBL517",      # disopyramide, preferably-avoid list
    "CHEMBL569",      # procaine, avoid list
    "CHEMBL370805",   # cocaine, avoid list
)
XLA_MEDS = (
    "CHEMBL1873475",  # ibrutinib
    "CHEMBL3936761",  # zanubrutinib
    "CHEMBL3707348",  # acalabrutinib
    "CHEMBL4650485",  # pirtobrutinib
    "CHEMBL4085457",  # ritlecitinib
    "CHEMBL3702854",  # rilzabrutinib
    "CHEMBL4071161",  # tirabrutinib
    "CHEMBL4650323",  # tolebrutinib
)
PAIRS = (
    [(m, BRUGADA, SRC_BRUGADA) for m in BRUGADA_MEDS]
    + [(m, XLA, SRC_XLA) for m in XLA_MEDS]
)
# Rows already on the list for these medicines, before this ticket.
OLDER = {
    ("CHEMBL631", "MONDO_0100053"),  # propafenone, anaphylaxis, 22 Nov
    ("CHEMBL4085457", "MONDO_0019088"),  # ritlecitinib, PTLD, CLUE15
    ("CHEMBL4085457", "MONDO_0007964"),  # ritlecitinib, melanoma susceptibility 2, CLUE15
}
# Parent pages the source does not name as BTK loss, numbered Brugada pages, quinidine, and
# SCN5A-down New clues that no opened label or avoid list names.
STAY = [
    (AGAMMA, "CHEMBL1873475"),  # ibrutinib, agammaglobulinemia
    ("MONDO_0016462", "CHEMBL1873475"),  # ibrutinib, isolated agammaglobulinemia
    ("MONDO_0001902", "CHEMBL1873475"),  # ibrutinib, congenital agammaglobulinemia
    ("MONDO_0016463", "CHEMBL1873475"),  # ibrutinib, syndromic agammaglobulinemia
    ("MONDO_0011001", "CHEMBL652"),  # flecainide, Brugada syndrome 1
    (BRUGADA, "CHEMBL1294"),  # quinidine
]


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 21 and len({p[:2] for p in PAIRS}) == 21
    got = [r for r in rows() if (r["medicine_id"], r["disease_id"]) in {p[:2] for p in PAIRS}]
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in got] == PAIRS
    assert all(set(r) == {"medicine_id", "disease_id", "date", "source"} and r["date"] == "2026-12-24" for r in got)
    # CLUE10 holds the total now, as CLUE9 held it after CLUE8.


def test_the_engine_reads_each_pair():
    assert {p[:2] for p in PAIRS} <= engine.left_out_by_hand()


def test_none_of_these_medicines_is_left_out_on_any_other_disease_by_this_ticket():
    pairs = engine.left_out_by_hand()
    named = {p[:2] for p in PAIRS}
    medicines = {p[0] for p in PAIRS}
    extra = [(m, d) for m, d in pairs if m in medicines and (m, d) not in named and (m, d) not in OLDER]
    assert extra == []


def test_the_groups_this_ticket_did_not_add_stay_shown():
    pairs = engine.left_out_by_hand()
    assert not [pair for pair in STAY if (pair[1], pair[0]) in pairs]
    # CLUE20 left dronedarone, ranolazine and mexiletine out on Brugada syndrome.
    assert all((m, BRUGADA) in {(r["medicine_id"], r["disease_id"]) for r in rows()} for m in ("CHEMBL184412", "CHEMBL1404", "CHEMBL558"))
