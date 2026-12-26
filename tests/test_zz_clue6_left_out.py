"""Ticket CLUE6 (MAIN 17, 23 Dec 2026). Sixteen wrong-way or known-risk New clues are left out by hand.

Safety fix under the V2.0 freeze, ordered in MAIN 17. Hand list and tests only. No network.

  A. Familial long QT syndrome MONDO_0019171: dofetilide, ibutilide, amifampridine. Each medicine's
     own label warns against long QT or prolongs the QT interval.
  B. Chronic primary adrenal insufficiency MONDO_0015129: aminoglutethimide and trilostane. The
     Endocrine Society guideline says PAI is the adrenal cortex failing to make enough steroids.
  C. Complete androgen insensitivity MONDO_0021023: darolutamide and flutamide. The case report
     says the androgen receptor is completely broken.
  D. Congenital afibrinogenemia MONDO_0008737: fibrinolysin. MedlinePlus Genetics says fibrinogen
     is completely absent.
  E. Hemophilia MONDO_0018660 and hemophilia A MONDO_0010602: caplacizumab. The Cablivi label says
     bleeding risk is increased in hemophilia. Hemophilia A also leaves out drotrecogin: GeneReviews
     says hemophilia A is factor VIII deficiency, and the Xigris label says APC inhibits factor VIIIa.
  F. Hypoplasminogenemia MONDO_0009009: aminocaproic acid and tranexamic acid. MedlinePlus Genetics
     says too little plasmin leaves fibrin that cannot be broken down.
  G. Leukocyte adhesion deficiency 1 MONDO_0007293: lifitegrast. MedlinePlus Genetics says leukocytes
     lack the beta-2 integrins; the Xiidra label says lifitegrast blocks LFA-1.
  H. Von Willebrand disease Orphanet_903 and von Willebrand disease 1 MONDO_0008668: caplacizumab.
     GeneReviews says VWD is a quantitative or qualitative VWF deficiency; Cablivi lowers VWF.

Left out of this ticket: dalfampridine and guanidine on long QT (labels have no long QT warning);
cardiac glycosides on alternating hemiplegia; calcimimetics on autosomal dominant hypocalcemia;
levoketoconazole and trilostane on congenital adrenal hyperplasia; fibrinolysin on congenital
fibrinogen deficiency; cenegermin on differentiated thyroid carcinoma; pegvisomant and veligrotug
on growth hormone insensitivity; drotrecogin on hemophilia and hemophilia B; dasatinib on MODY;
vaprisols on nephrogenic diabetes insipidus; mequinol and monobenzone on oculocutaneous albinism;
carbonic anhydrase inhibitors and denosumab on osteopetrosis; pentoxifylline on retinitis
pigmentosa; nine immune blockers on severe combined immunodeficiency.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
LQTS, PAI, CAIS, AFIB = "MONDO_0019171", "MONDO_0015129", "MONDO_0021023", "MONDO_0008737"
HEMO, HA, HB = "MONDO_0018660", "MONDO_0010602", "MONDO_0010604"
PLAS, LAD1, VWD, VWD1 = "MONDO_0009009", "MONDO_0007293", "Orphanet_903", "MONDO_0008668"
AHC, ADH, CAH, FIB = "MONDO_0016241", "MONDO_0018543", "MONDO_0018479", "MONDO_0018060"
DTC, GHI, MODY, NDI = "MONDO_0015447", "MONDO_0015892", "MONDO_0018911", "MONDO_0016383"
OCA, OSTEO, RP, SCID = "MONDO_0018910", "MONDO_0017198", "MONDO_0019200", "MONDO_0015974"
SRC_DOFETILIDE = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=02438044-d6a3-49e9-a1ac-3aad21ef2c8c"
SRC_IBUTILIDE = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2428969a-7431-4e94-9503-ad5c680e2ea4"
SRC_AMIFAMPRIDINE = "https://www.ema.europa.eu/en/documents/product-information/firdapse-epar-product-information_en.pdf"
SRC_PAI = "https://pmc.ncbi.nlm.nih.gov/articles/PMC4880116/"
SRC_CAIS = "https://pmc.ncbi.nlm.nih.gov/articles/PMC12188037/"
SRC_AFIB = "https://medlineplus.gov/genetics/condition/congenital-afibrinogenemia/"
SRC_CAPLACIZUMAB = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2348f06e-8004-4040-832e-e9e86a39f905"
SRC_HA = "https://www.ncbi.nlm.nih.gov/books/NBK1404/"
SRC_PLAS = "https://medlineplus.gov/genetics/condition/congenital-plasminogen-deficiency/"
SRC_LAD1 = "https://medlineplus.gov/genetics/condition/leukocyte-adhesion-deficiency-type-1/"
SRC_VWD = "https://www.ncbi.nlm.nih.gov/books/NBK7014/"
# (medicine id, disease id, source)
PAIRS = [
    ("CHEMBL473", LQTS, SRC_DOFETILIDE),
    ("CHEMBL533", LQTS, SRC_IBUTILIDE),
    ("CHEMBL354077", LQTS, SRC_AMIFAMPRIDINE),
    ("CHEMBL488", PAI, SRC_PAI),
    ("CHEMBL1200907", PAI, SRC_PAI),
    ("CHEMBL4297185", CAIS, SRC_CAIS),
    ("CHEMBL806", CAIS, SRC_CAIS),
    ("CHEMBL1201505", AFIB, SRC_AFIB),
    ("CHEMBL2109624", HEMO, SRC_CAPLACIZUMAB),
    ("CHEMBL2109624", HA, SRC_CAPLACIZUMAB),
    ("CHEMBL2109065", HA, SRC_HA),
    ("CHEMBL1046", PLAS, SRC_PLAS),
    ("CHEMBL877", PLAS, SRC_PLAS),
    ("CHEMBL2048028", LAD1, SRC_LAD1),
    ("CHEMBL2109624", VWD, SRC_VWD),
    ("CHEMBL2109624", VWD1, SRC_VWD),
]
# Rows already on the list for these medicines, before this ticket.
OLDER = {
    ("CHEMBL2109624", "MONDO_0015629"),  # caplacizumab, TTP / VWD type 2B, CLUE1
    ("CHEMBL2109065", "MONDO_0018660"),  # drotrecogin, hemophilia, CLUE7
    ("CHEMBL2109065", "MONDO_0010604"),  # drotrecogin, hemophilia B, CLUE7
    ("CHEMBL1201505", "HP_0011900"),  # fibrinolysin, hypofibrinogenemia, CLUE8
    ("CHEMBL2109624", "MONDO_0002243"),  # caplacizumab, hemorrhagic disease, CLUE10
    ("CHEMBL2109624", "MONDO_0024574"),  # caplacizumab, VWD hereditary or acquired, CLUE10
    ("CHEMBL2109065", "MONDO_0002243"),  # drotrecogin, hemorrhagic disease, CLUE10
    ("CHEMBL354077", "MONDO_0020074"),  # amifampridine, progressive myoclonus epilepsy, CLUE18
}
# Still shown: labels have no long QT warning, or the group was not added.
LQTS_STAY = ("CHEMBL284348", "CHEMBL821")  # dalfampridine, guanidine
STAY = [
    (AHC, "CHEMBL1751"),  # digoxin
    (CAH, "CHEMBL295698"),  # levoketoconazole
    (CAH, "CHEMBL1200907"),  # trilostane
    (FIB, "CHEMBL1201505"),  # fibrinolysin
    (DTC, "CHEMBL4297852"),  # cenegermin
    (MODY, "CHEMBL1421"),  # dasatinib
    (OCA, "CHEMBL544"),  # mequinol
    (OCA, "CHEMBL1388"),  # monobenzone
    (OSTEO, "CHEMBL20"),  # acetazolamide
    (RP, "CHEMBL628"),  # pentoxifylline
    (SCID, "CHEMBL1580"),  # pentostatin
]


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_sixteen_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 16 and len({p[:2] for p in PAIRS}) == 16
    got = [r for r in rows() if (r["medicine_id"], r["disease_id"]) in {p[:2] for p in PAIRS}]
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in got] == PAIRS
    assert all(set(r) == {"medicine_id", "disease_id", "date", "source"} and r["date"] == "2026-12-23" for r in got)
    # CLUE7 holds the total now, as CLUE6 held it after CLUE5.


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
    assert not [m for m in LQTS_STAY if (m, LQTS) in pairs]
    assert not [pair for pair in STAY if (pair[1], pair[0]) in pairs]
