"""Ticket CLUE8 (MAIN 17, 24 Dec 2026). Wrong-way New clues on four bleeding and transmitter diseases.

Safety fix under the V2.0 freeze, ordered in MAIN 17. Hand list and tests only. No network.
A pair is wrong-way when the medicine's action is wrong for the disease as named. The source must
state what the disease as named is, or the medicine's own label must warn. Parent and child pages
are added only when the same medicine is a New clue there and the same source names that disease.

  A. Factor X deficiency MONDO_0002247: apixaban, betrixaban, edoxaban, rivaroxaban, antithrombin
     alfa. MedlinePlus Genetics says reduced quantity or function of coagulation factor X prevents
     blood from clotting normally. Each label contraindicates active pathological bleeding, or
     ATryn warns to monitor for bleeding.
  B. Glanzmann thrombasthenia 1 MONDO_0031332: abciximab, eptifibatide, tirofiban. MedlinePlus
     Genetics says ITGA2B or ITGB3 mutations leave a shortage of functional integrin alphaIIb/beta3.
     Each label contraindicates active bleeding or bleeding diathesis.
  C. Hypofibrinogenemia HP_0011900: fibrinolysin. MedlinePlus Genetics FGA page says
     hypofibrinogenemia is decreased levels of fibrinogen, the same test CLUE6 used on
     afibrinogenemia.
  D. GTP cyclohydrolase I deficiency MONDO_0100184: metyrosine. Orphanet says the deficiency
     causes malfunctioning tyrosine and tryptophan hydroxylases.

Parent and child pages added with the same source: congenital factor X deficiency MONDO_0009212
and acquired factor X deficiency MONDO_0021134 (MedlinePlus names both); Glanzmann thrombasthenia
MONDO_0100326 (MedlinePlus names Glanzmann thrombasthenia). Wider parents, dystonia 5, and
pages the source does not name stay shown.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
FX, FX_C, FX_A = "MONDO_0002247", "MONDO_0009212", "MONDO_0021134"
GT1, GT = "MONDO_0031332", "MONDO_0100326"
HYPO, GCH = "HP_0011900", "MONDO_0100184"
SRC_FX = "https://medlineplus.gov/genetics/condition/factor-x-deficiency/"
SRC_GT = "https://medlineplus.gov/genetics/condition/glanzmann-thrombasthenia/"
SRC_HYPO = "https://medlineplus.gov/genetics/gene/fga/"
SRC_GCH = "https://www.orpha.net/en/disease/detail/2102"
FX_MEDS = ("CHEMBL231779", "CHEMBL512351", "CHEMBL1269025", "CHEMBL198362", "CHEMBL1201554")
GT_MEDS = ("CHEMBL1201584", "CHEMBL1174", "CHEMBL916")
# (medicine id, disease id, source)
PAIRS = (
    [(m, FX, SRC_FX) for m in FX_MEDS]
    + [(m, GT1, SRC_GT) for m in GT_MEDS]
    + [("CHEMBL1201505", HYPO, SRC_HYPO),
       ("CHEMBL1200862", GCH, SRC_GCH)]
    + [(m, FX_C, SRC_FX) for m in FX_MEDS]
    + [(m, FX_A, SRC_FX) for m in FX_MEDS]
    + [(m, GT, SRC_GT) for m in GT_MEDS]
)
# Rows already on the list for these medicines, before this ticket.
OLDER = {
    ("CHEMBL198362", "MONDO_0010602"),  # rivaroxaban, hemophilia A, 24 Nov
    ("CHEMBL231779", "MONDO_0010602"),  # apixaban, hemophilia A, 24 Nov
    ("CHEMBL1269025", "MONDO_0010602"),  # edoxaban, hemophilia A, 24 Nov
    ("CHEMBL1201505", "MONDO_0008737"),  # fibrinolysin, afibrinogenemia, CLUE6
    ("CHEMBL198362", "MONDO_0002243"),  # rivaroxaban, hemorrhagic disease, CLUE10
    ("CHEMBL231779", "MONDO_0002243"),  # apixaban, hemorrhagic disease, CLUE10
    ("CHEMBL1269025", "MONDO_0002243"),  # edoxaban, hemorrhagic disease, CLUE10
    ("CHEMBL512351", "MONDO_0002243"),  # betrixaban, hemorrhagic disease, CLUE10
    ("CHEMBL1201584", "MONDO_0002243"),  # abciximab, hemorrhagic disease, CLUE10
    ("CHEMBL1174", "MONDO_0002243"),  # eptifibatide, hemorrhagic disease, CLUE10
    ("CHEMBL916", "MONDO_0002243"),  # tirofiban, hemorrhagic disease, CLUE10
}
# Parent pages the source does not name, siblings, and CLUE6's fibrinogen-deficiency stay.
STAY = [
    ("MONDO_0002242", "CHEMBL231779"),  # apixaban, coagulation protein disease
    ("MONDO_0031009", "CHEMBL916"),  # tirofiban, Glanzmann thrombasthenia 2
    ("HP_0001928", "CHEMBL1201505"),  # fibrinolysin, abnormality of coagulation
    ("MONDO_0018060", "CHEMBL1201505"),  # fibrinolysin, congenital fibrinogen deficiency
    ("MONDO_0015096", "CHEMBL1201505"),  # fibrinolysin, familial hypofibrinogenemia
    ("MONDO_0007495", "CHEMBL1200862"),  # metyrosine, dystonia 5
    ("MONDO_0045014", "CHEMBL1200862"),  # metyrosine, tetrahydrobiopterin metabolic process disease
]


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 23 and len({p[:2] for p in PAIRS}) == 23
    got = [r for r in rows() if (r["medicine_id"], r["disease_id"]) in {p[:2] for p in PAIRS}]
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in got] == PAIRS
    assert all(set(r) == {"medicine_id", "disease_id", "date", "source"} and r["date"] == "2026-12-24" for r in got)
    # CLUE9 holds the total now, as CLUE8 held it after CLUE7.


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
