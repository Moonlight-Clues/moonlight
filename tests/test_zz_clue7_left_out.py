"""Ticket CLUE7 (MAIN 17, 23 Dec 2026). Ten wrong-way New clues CLUE6 left shown are left out by hand.

Safety fix under the V2.0 freeze, ordered in MAIN 17. Hand list and tests only. No network.
A pair is wrong-way when the medicine's action is wrong for the disease as named, whichever gene
causes it. The source must state what the disease as named is, or the medicine's own label must warn.

  A. Autosomal dominant hypocalcemia MONDO_0018543: cinacalcet, etelcalcetide, evocalcet.
     MedlinePlus Genetics says both types are overactivity of the calcium-sensing pathway with
     low calcium. Sensipar is contraindicated when serum calcium is below the normal range;
     Parsabiv and Orkedia warn on hypocalcemia.
  B. Nephrogenic diabetes insipidus MONDO_0016383: conivaptan and mozavaptan. The PMC review
     says nephrogenic DI develops when kidney collecting-duct cells do not respond to ADH.
     Vaprisol is a V2 antagonist; Physuline is a V2-receptor antagonist.
  C. Osteopetrosis MONDO_0017198: denosumab only. MedlinePlus Genetics says without functional
     osteoclasts old bone is not broken down. The Prolia label says denosumab decreases bone
     resorption. Carbonic anhydrase inhibitors stay shown.
  D. Growth hormone insensitivity MONDO_0015892: pegvisomant and veligrotug. The review says
     GHI is GH-receptor defects causing IGF-I deficiency, and IGF1R defects disrupt IGF-I actions.
     Somavert blocks GH receptors; Lumvoa inhibits IGF-1R signaling.
  E. Hemophilia MONDO_0018660 and hemophilia B MONDO_0010604: drotrecogin. The Xigris label
     says Xigris increases the risk of bleeding and warns on known bleeding diathesis.
     Hemophilia A MONDO_0010602 already holds this pair from CLUE6.

Left out of this ticket: every other pair on CLUE6's not-added list, including the carbonic
anhydrase inhibitors on osteopetrosis.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
ADH, NDI, OSTEO, GHI = "MONDO_0018543", "MONDO_0016383", "MONDO_0017198", "MONDO_0015892"
HEMO, HA, HB = "MONDO_0018660", "MONDO_0010602", "MONDO_0010604"
SRC_ADH = "https://medlineplus.gov/genetics/condition/autosomal-dominant-hypocalcemia/"
SRC_NDI = "https://pmc.ncbi.nlm.nih.gov/articles/PMC11750692/"
SRC_OSTEO = "https://medlineplus.gov/genetics/condition/osteopetrosis/"
SRC_GHI = "https://pmc.ncbi.nlm.nih.gov/articles/PMC7979432/"
SRC_XIGRIS = "https://www.accessdata.fda.gov/drugsatfda_docs/label/2005/125029s065lbl.pdf"
# (medicine id, disease id, source)
PAIRS = [
    ("CHEMBL1201284", ADH, SRC_ADH),
    ("CHEMBL3545184", ADH, SRC_ADH),
    ("CHEMBL4297621", ADH, SRC_ADH),
    ("CHEMBL1755", NDI, SRC_NDI),
    ("CHEMBL420762", NDI, SRC_NDI),
    ("CHEMBL1237023", OSTEO, SRC_OSTEO),
    ("CHEMBL1201515", GHI, SRC_GHI),
    ("CHEMBL2109357", GHI, SRC_GHI),
    ("CHEMBL2109065", HEMO, SRC_XIGRIS),
    ("CHEMBL2109065", HB, SRC_XIGRIS),
]
# Rows already on the list for these medicines, before this ticket.
OLDER = {
    ("CHEMBL1201515", "MONDO_0009877"),  # pegvisomant, CLUE2
    ("CHEMBL2109065", HA),  # drotrecogin, CLUE6
    ("CHEMBL2109065", "MONDO_0002243"),  # drotrecogin, hemorrhagic disease, CLUE10
}
# Carbonic anhydrase inhibitors stay on osteopetrosis. Other CLUE6 not-added pairs stay too.
CA_STAY = ("CHEMBL20", "CHEMBL220491", "CHEMBL17", "CHEMBL218490", "CHEMBL18", "CHEMBL220492")
STAY = [
    ("MONDO_0016241", "CHEMBL1751"),  # digoxin, alternating hemiplegia
    ("MONDO_0018479", "CHEMBL295698"),  # levoketoconazole, CAH
    ("MONDO_0018479", "CHEMBL1200907"),  # trilostane, CAH
    ("MONDO_0018060", "CHEMBL1201505"),  # fibrinolysin, fibrinogen deficiency
    ("MONDO_0015447", "CHEMBL4297852"),  # cenegermin, DTC
    ("MONDO_0018911", "CHEMBL1421"),  # dasatinib, MODY
    ("MONDO_0018910", "CHEMBL544"),  # mequinol, OCA
    ("MONDO_0018910", "CHEMBL1388"),  # monobenzone, OCA
    ("MONDO_0019200", "CHEMBL628"),  # pentoxifylline, RP
    ("MONDO_0015974", "CHEMBL1580"),  # pentostatin, SCID
    ("MONDO_0019171", "CHEMBL284348"),  # dalfampridine, long QT
    ("MONDO_0019171", "CHEMBL821"),  # guanidine, long QT
]


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_ten_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 10 and len({p[:2] for p in PAIRS}) == 10
    got = [r for r in rows() if (r["medicine_id"], r["disease_id"]) in {p[:2] for p in PAIRS}]
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in got] == PAIRS
    assert all(set(r) == {"medicine_id", "disease_id", "date", "source"} and r["date"] == "2026-12-23" for r in got)
    # CLUE8 holds the total now, as CLUE7 held it after CLUE6.


def test_the_engine_reads_each_pair():
    assert {p[:2] for p in PAIRS} <= engine.left_out_by_hand()


def test_none_of_these_medicines_is_left_out_on_any_other_disease_by_this_ticket():
    pairs = engine.left_out_by_hand()
    named = {p[:2] for p in PAIRS}
    medicines = {p[0] for p in PAIRS}
    extra = [(m, d) for m, d in pairs if m in medicines and (m, d) not in named and (m, d) not in OLDER]
    assert extra == []
    assert ("CHEMBL2109065", HA) in pairs  # CLUE6's hemophilia A row stays; this ticket does not add it again


def test_the_groups_this_ticket_did_not_add_stay_shown():
    pairs = engine.left_out_by_hand()
    assert not [m for m in CA_STAY if (m, OSTEO) in pairs]
    assert not [pair for pair in STAY if (pair[1], pair[0]) in pairs]
