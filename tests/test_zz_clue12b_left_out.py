"""Ticket CLUE12B (MAIN 17, 24 Dec 2026). Six AR-down New clues left out on complete androgen insensitivity.

Safety fix under the V2.0 freeze. Hand list and tests only. No network.
MedlinePlus Genetics says complete androgen insensitivity syndrome occurs when the body does
not respond to androgens at all. Each of these six medicines reaches this page through AR
alone, turns AR down, and no current DailyMed label names this disease or uses the medicine
to diagnose it.

  Enzalutamide CHEMBL1082407, abiraterone CHEMBL254328, apalutamide CHEMBL3183409,
  bicalutamide CHEMBL409, clascoterone CHEMBL3590187, nilutamide CHEMBL1274,
  on complete androgen insensitivity syndrome MONDO_0021023.

Left shown: every other New clue on this page, these six medicines on every other disease
except abiraterone already left out on primary adrenal insufficiency by CLUE10, and the
partial and umbrella androgen insensitivity pages.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
CAIS = "MONDO_0021023"
SRC = "https://medlineplus.gov/genetics/condition/androgen-insensitivity-syndrome/"
# Page order of the New clues kept. (medicine id, disease id, source)
PAIRS = [
    ("CHEMBL1082407", CAIS, SRC),  # enzalutamide
    ("CHEMBL254328", CAIS, SRC),   # abiraterone
    ("CHEMBL3183409", CAIS, SRC),  # apalutamide
    ("CHEMBL409", CAIS, SRC),      # bicalutamide
    ("CHEMBL3590187", CAIS, SRC),  # clascoterone
    ("CHEMBL1274", CAIS, SRC),     # nilutamide
]
# Rows already on the list for these medicines, before this ticket.
OLDER = {
    ("CHEMBL254328", "MONDO_0015128"),  # abiraterone, primary adrenal insufficiency, CLUE10
}
# Other New clues on this page, and this ticket adds none of them.
STAY = [
    (CAIS, "CHEMBL135"),     # estradiol
    (CAIS, "CHEMBL2108427"), # menotropins
    (CAIS, "CHEMBL12"),      # diazepam
]
# Partial and umbrella pages are not this ticket.
OTHER_AIS = ("MONDO_0010720", "MONDO_0019154")


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 6 and len({p[:2] for p in PAIRS}) == 6
    got = [r for r in rows() if (r["medicine_id"], r["disease_id"]) in {p[:2] for p in PAIRS}]
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in got] == PAIRS
    assert all(set(r) == {"medicine_id", "disease_id", "date", "source"} and r["date"] == "2026-12-24" for r in got)
    assert len(rows()) == 73 + 50 + 14 + 14 + 43 + 16 + 10 + 23 + 21 + 22 + 1 + 6  # the newest ticket holds the total


def test_the_engine_reads_each_pair():
    assert {p[:2] for p in PAIRS} <= engine.left_out_by_hand()


def test_none_of_these_medicines_is_left_out_on_any_other_disease_by_this_ticket():
    pairs = engine.left_out_by_hand()
    named = {p[:2] for p in PAIRS}
    medicines = {p[0] for p in PAIRS}
    extra = [(m, d) for m, d in pairs if m in medicines and (m, d) not in named and (m, d) not in OLDER]
    assert extra == []
    assert not [(m, d) for m, d in pairs if m in medicines and d in OTHER_AIS]


def test_the_groups_this_ticket_did_not_add_stay_shown():
    pairs = engine.left_out_by_hand()
    assert not [pair for pair in STAY if (pair[1], pair[0]) in pairs]
