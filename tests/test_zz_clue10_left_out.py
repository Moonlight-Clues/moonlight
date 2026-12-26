"""Ticket CLUE10 (MAIN 17, 24 Dec 2026). Wrong-way New clues on hemorrhagic disease and five named pages.

Safety fix under the V2.0 freeze, ordered in MAIN 17. Hand list and tests only. No network.
A pair is kept only when a source states what the disease as named is, and the medicine's own
label contraindicates or warns against that condition. Parent and child pages are added only
when the same medicine is a New clue there and the same source names that disease.

  A. Hemorrhagic disease MONDO_0002243: fifteen New clues that lower F2, F5, F8, F10, VWF,
     ITGA2B or ITGB3. MeSH Hemorrhagic Disorders says the disease is spontaneous or near
     spontaneous bleeding from a clotting defect. Each label contraindicates active bleeding,
     or warns on bleeding diathesis or coagulopathy.
  B. Von Willebrand disease (hereditary or acquired) MONDO_0024574: caplacizumab. MedlinePlus
     Genetics says VWD is a bleeding disorder from too little or poorly working VWF. Cablivi
     warns that bleeding risk is increased in underlying coagulopathies.
  C. Hypothyroidism MONDO_0005420: methimazole and carbimazole. MedlinePlus says the thyroid
     does not make enough hormone. Each label warns of hypothyroidism.
  D. Fibrodysplasia ossificans progressiva MONDO_0007606: dibotermin alfa and eptotermin alfa.
     MedlinePlus Genetics says too much ACVR1 activity causes overgrowth of bone. Each label
     says the medicine induces bone and warns of heterotopic or ectopic ossification.
  E. Primary adrenal insufficiency MONDO_0015128: abiraterone. The Endocrine Society guideline
     says PAI is the adrenal cortex failing to make enough steroids. Zytiga warns of
     adrenocortical insufficiency.
  F. Spinocerebellar ataxia type 6 MONDO_0008457: bepridil. MedlinePlus Genetics says the lack
     of normal calcium channels impairs cell communication. Vascor is a calcium channel blocker.

Left shown: coagulation protein disease and inherited blood coagulation disorder (MeSH says
those names cover hemorrhagic and thrombotic disorders); antithrombin alfa, fibrinolysin and
plain dabigatran on hemorrhagic disease; the four Addison medicines on primary PAI, pinned
shown by test_second_warning.py; phloroglucinol on SCA6; and every umbrella page.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
HEMO, VWD, HYPO, FOP = "MONDO_0002243", "MONDO_0024574", "MONDO_0005420", "MONDO_0007606"
PAI, SCA6 = "MONDO_0015128", "MONDO_0008457"
COAG, INHERITED = "MONDO_0002242", "MONDO_0021181"
SRC_HEMO = "https://meshb.nlm.nih.gov/record/ui?ui=D006474"
SRC_VWD = "https://medlineplus.gov/genetics/condition/von-willebrand-disease/"
SRC_HYPO = "https://medlineplus.gov/hypothyroidism.html"
SRC_FOP = "https://medlineplus.gov/genetics/condition/fibrodysplasia-ossificans-progressiva/"
SRC_PAI = "https://pmc.ncbi.nlm.nih.gov/articles/PMC4880116/"
SRC_SCA6 = "https://medlineplus.gov/genetics/condition/spinocerebellar-ataxia-type-6/"
# Page order of the New clues kept. (medicine id, disease id, source)
HEMO_MEDS = (
    "CHEMBL2109065",  # drotrecogin alfa (activated)
    "CHEMBL2109624",  # caplacizumab
    "CHEMBL916",      # tirofiban
    "CHEMBL1201584",  # abciximab
    "CHEMBL1174",     # eptifibatide
    "CHEMBL198362",   # rivaroxaban
    "CHEMBL231779",   # apixaban
    "CHEMBL1269025",  # edoxaban
    "CHEMBL512351",   # betrixaban
    "CHEMBL539697",   # dabigatran etexilate
    "CHEMBL1166",     # argatroban
    "CHEMBL5314348",  # bivalirudin
    "CHEMBL2108396",  # defibrotide
    "CHEMBL1201662",  # desirudin
    "CHEMBL1201666",  # lepirudin
)
PAIRS = (
    [(m, HEMO, SRC_HEMO) for m in HEMO_MEDS]
    + [("CHEMBL2109624", VWD, SRC_VWD),
       ("CHEMBL508102", HYPO, SRC_HYPO),
       ("CHEMBL1515", HYPO, SRC_HYPO),
       ("CHEMBL2109171", FOP, SRC_FOP),
       ("CHEMBL2108594", FOP, SRC_FOP),
       ("CHEMBL254328", PAI, SRC_PAI),
       ("CHEMBL1008", SCA6, SRC_SCA6)]
)
# Rows already on the list for these medicines, before this ticket.
OLDER = {
    ("CHEMBL198362", "MONDO_0010602"),  # rivaroxaban, hemophilia A, 24 Nov
    ("CHEMBL231779", "MONDO_0010602"),  # apixaban, hemophilia A, 24 Nov
    ("CHEMBL1269025", "MONDO_0010602"),  # edoxaban, hemophilia A, 24 Nov
    ("CHEMBL2109624", "MONDO_0015629"),  # caplacizumab, TTP / VWD type 2B, CLUE1
    ("CHEMBL1008", "MONDO_0007163"),  # bepridil, CLUE2
    ("CHEMBL1008", "MONDO_0018493"),  # bepridil, CLUE5
    ("CHEMBL508102", "MONDO_0018612"),  # carbimazole, CLUE5
    ("CHEMBL1515", "MONDO_0018612"),  # methimazole, CLUE5
    ("CHEMBL2109624", "MONDO_0018660"),  # caplacizumab, hemophilia, CLUE6
    ("CHEMBL2109624", "MONDO_0010602"),  # caplacizumab, hemophilia A, CLUE6
    ("CHEMBL2109065", "MONDO_0010602"),  # drotrecogin, hemophilia A, CLUE6
    ("CHEMBL2109624", "Orphanet_903"),  # caplacizumab, VWD, CLUE6
    ("CHEMBL2109624", "MONDO_0008668"),  # caplacizumab, VWD 1, CLUE6
    ("CHEMBL2109065", "MONDO_0018660"),  # drotrecogin, hemophilia, CLUE7
    ("CHEMBL2109065", "MONDO_0010604"),  # drotrecogin, hemophilia B, CLUE7
    ("CHEMBL231779", "MONDO_0002247"),  # apixaban, factor X deficiency, CLUE8
    ("CHEMBL512351", "MONDO_0002247"),  # betrixaban, factor X deficiency, CLUE8
    ("CHEMBL1269025", "MONDO_0002247"),  # edoxaban, factor X deficiency, CLUE8
    ("CHEMBL198362", "MONDO_0002247"),  # rivaroxaban, factor X deficiency, CLUE8
    ("CHEMBL1201584", "MONDO_0031332"),  # abciximab, Glanzmann 1, CLUE8
    ("CHEMBL1174", "MONDO_0031332"),  # eptifibatide, Glanzmann 1, CLUE8
    ("CHEMBL916", "MONDO_0031332"),  # tirofiban, Glanzmann 1, CLUE8
    ("CHEMBL231779", "MONDO_0009212"),  # apixaban, congenital factor X, CLUE8
    ("CHEMBL512351", "MONDO_0009212"),  # betrixaban, congenital factor X, CLUE8
    ("CHEMBL1269025", "MONDO_0009212"),  # edoxaban, congenital factor X, CLUE8
    ("CHEMBL198362", "MONDO_0009212"),  # rivaroxaban, congenital factor X, CLUE8
    ("CHEMBL231779", "MONDO_0021134"),  # apixaban, acquired factor X, CLUE8
    ("CHEMBL512351", "MONDO_0021134"),  # betrixaban, acquired factor X, CLUE8
    ("CHEMBL1269025", "MONDO_0021134"),  # edoxaban, acquired factor X, CLUE8
    ("CHEMBL198362", "MONDO_0021134"),  # rivaroxaban, acquired factor X, CLUE8
    ("CHEMBL1201584", "MONDO_0100326"),  # abciximab, Glanzmann, CLUE8
    ("CHEMBL1174", "MONDO_0100326"),  # eptifibatide, Glanzmann, CLUE8
    ("CHEMBL916", "MONDO_0100326"),  # tirofiban, Glanzmann, CLUE8
    ("CHEMBL254328", "MONDO_0021023"),  # abiraterone, complete androgen insensitivity, CLUE12B
}
# Mixed parent pages, medicines left shown, and the four PAI medicines the older test pins.
STAY = [
    (COAG, "CHEMBL231779"),  # apixaban, coagulation protein disease
    (COAG, "CHEMBL2109624"),  # caplacizumab, coagulation protein disease
    (COAG, "CHEMBL2109065"),  # drotrecogin, coagulation protein disease
    (INHERITED, "CHEMBL2109065"),  # drotrecogin, inherited blood coagulation disorder
    (INHERITED, "CHEMBL2109624"),  # caplacizumab, inherited blood coagulation disorder
    (HEMO, "CHEMBL1201554"),  # antithrombin alfa
    (HEMO, "CHEMBL1201505"),  # fibrinolysin
    (HEMO, "CHEMBL48361"),  # dabigatran
    (PAI, "CHEMBL295698"),  # levoketoconazole
    (PAI, "CHEMBL934"),  # metyrapone
    (PAI, "CHEMBL1670"),  # mitotane
    (PAI, "CHEMBL3099695"),  # osilodrostat
    (SCA6, "CHEMBL473159"),  # phloroglucinol
    ("MONDO_0000004", "CHEMBL254328"),  # abiraterone, adrenocortical insufficiency
    ("MONDO_0000334", "CHEMBL1515"),  # methimazole, multinodular goiter
]


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 22 and len({p[:2] for p in PAIRS}) == 22
    got = [r for r in rows() if (r["medicine_id"], r["disease_id"]) in {p[:2] for p in PAIRS}]
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in got] == PAIRS
    assert all(set(r) == {"medicine_id", "disease_id", "date", "source"} and r["date"] == "2026-12-24" for r in got)
    # CLUE11 holds the total now, as CLUE10 held it after CLUE9.


def test_the_engine_reads_each_pair():
    assert {p[:2] for p in PAIRS} <= engine.left_out_by_hand()


def test_none_of_these_medicines_is_left_out_on_any_other_disease_by_this_ticket():
    pairs = engine.left_out_by_hand()
    named = {p[:2] for p in PAIRS}
    medicines = {p[0] for p in PAIRS}
    extra = [(m, d) for m, d in pairs if m in medicines and (m, d) not in named and (m, d) not in OLDER]
    extra = [(m, d) for m, d in extra if (m, d) != ("CHEMBL1008", "MONDO_0015263")]  # CLUE20 left bepridil out on Brugada syndrome.
    assert extra == []


def test_the_groups_this_ticket_did_not_add_stay_shown():
    pairs = engine.left_out_by_hand()
    assert not [pair for pair in STAY if (pair[1], pair[0]) in pairs]
