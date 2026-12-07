"""Ticket MEDS1. Medicines found by the names people use.

The 200 names and the failures are PR 332 (docs/MED-NAMES_report.md on branch
reports/med-names). Spellings are other names. A word of six letters or fewer
matches a whole word. One exact medicine match opens that page; two exact
matches stay on the list. Brand names come from openFDA. Class words list the
medicines and never open one. Both lists are UNSIGNED.

No network. The brand draft and the class list are the files the build scripts
wrote. Gemini is not asked.
"""

import csv
import json
import lzma
import pathlib

import pytest
from fastapi.testclient import TestClient

from moonlight import api, brand_names, list_spellings, medicine_words, one_search
from moonlight.disease_index import fold
from moonlight.one_search import Entry, Names

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "fixtures" / "one_search"

# The 56 searches PR 332 scored right, that stayed on the list because the
# medicine was the exact match and some other page only contained the word.
# (query, the medicine page's slug)
EXACT_MEDICINES = [
    ("paracetamol", "acetaminophen"),
    ("ibuprofen", "ibuprofen"),
    ("morphine", "morphine"),
    ("codeine", "codeine"),
    ("ondansetron", "ondansetron"),
    ("diazepam", "diazepam"),
    ("lorazepam", "lorazepam"),
    ("sertraline", "sertraline"),
    ("citalopram", "citalopram"),
    ("escitalopram", "escitalopram"),
    ("carbamazepine", "carbamazepine"),
    ("phenytoin", "phenytoin"),
    ("lamotrigine", "lamotrigine"),
    ("olanzapine", "olanzapine"),
    ("quetiapine", "quetiapine"),
    ("risperidone", "risperidone"),
    ("haloperidol", "haloperidol"),
    ("amoxicillin", "amoxicillin"),
    ("ampicillin", "ampicillin"),
    ("erythromycin", "erythromycin"),
    ("nitrofurantoin", "nitrofurantoin"),
    ("vancomycin", "vancomycin"),
    ("terbinafine", "terbinafine"),
    ("permethrin", "permethrin"),
    ("chloroquine", "chloroquine"),
    ("rifampicin", "rifampin"),
    ("amlodipine", "amlodipine"),
    ("losartan", "losartan"),
    ("enalapril", "enalapril"),
    ("atenolol", "atenolol"),
    ("hydrochlorothiazide", "hydrochlorothiazide"),
    ("digoxin", "digoxin"),
    ("atorvastatin", "atorvastatin"),
    ("simvastatin", "simvastatin"),
    ("warfarin", "warfarin"),
    ("apixaban", "apixaban"),
    ("clopidogrel", "clopidogrel"),
    ("metformin", "metformin"),
    ("hydrocortisone", "hydrocortisone"),
    ("prednisolone", "prednisolone"),
    ("prednisone", "prednisone"),
    ("dexamethasone", "dexamethasone"),
    ("omeprazole", "omeprazole"),
    ("salbutamol", "albuterol"),
    ("loratadine", "loratadine"),
    ("cetirizine", "cetirizine"),
    ("epinephrine", "epinephrine"),
    ("allopurinol", "allopurinol"),
    ("methotrexate", "methotrexate"),
    ("folic acid", "folic-acid"),
    ("ascorbic acid", "ascorbic-acid"),
    ("ulipristal", "ulipristal"),
    ("acyclovir", "acyclovir"),
    ("beclomethasone", "beclomethasone"),
    ("aspirin", "aspirin"),
    ("cortisone", "cortisone"),
]

# WHO / US-UK spellings PR 332 recorded, and the page the other spelling opens.
SPELLINGS = {
    "acetylsalicylic acid": "aspirin",
    "cefalexin": "cephalexin",
    "beclometasone": "beclomethasone",
    "glyceryl trinitrate": "nitroglycerin",
    "sodium valproate": "valproic-acid",
    "paracetamol": "acetaminophen",
    "adrenaline": "epinephrine",
    "salbutamol": "albuterol",
    "aciclovir": "acyclovir",
    "ciclosporin": "cyclosporine",
    "chlortalidone": "chlorthalidone",
    "colecalciferol": "cholecalciferol",
    "indometacin": "indomethacin",
    "valaciclovir": "valacyclovir",
    "rifampicin": "rifampin",
    "mesalazine": "mesalamine",
}

CLASS_WORDS = (
    "the pill", "statins", "antibiotics", "blood thinner", "water pill", "painkiller",
    "antacid", "iron tablets", "birth control", "inhaler", "antidepressant",
    "blood pressure medicine", "steroid", "vitamin D", "vitamin C",
)


def _addresses():
    return json.loads((ROOT / "moonlight" / "medicine_addresses.json").read_text(encoding="utf-8"))["slugs"]


def _title(slug: str) -> str:
    small = {"of", "and", "the", "with"}
    return " ".join(word if word in small else word[:1].upper() + word[1:] for word in slug.split("-"))


def _saved_names() -> Names:
    data = json.loads(lzma.decompress((SAVED / "names_cut.json.xz").read_bytes()))
    entries = [Entry(row[0], row[1], row[2], row[3], listed=bool(row[4]), parents=tuple(row[5]),
                     measurement=bool(row[6])) for row in data["entries"]]
    return Names(entries,
                 other_names={(kind, page_id): names for kind, page_id, names in data["other_names"]},
                 hidden_names={(kind, page_id): names for kind, page_id, names in data["hidden_names"]},
                 ids={extra: (kind, page_id) for extra, kind, page_id in data["ids"]},
                 short_forms={short: (kind, page_id) for short, kind, page_id in data["short_forms"]})


# ----------------------------------------------------------------- spellings

def test_spellings_file_names_its_source_and_the_pairs_from_pr_332():
    data = json.loads((ROOT / "moonlight" / "list_spellings.json").read_text(encoding="utf-8"))
    assert "10.2471/B09474" in data["source"] and "PR 332" in data["source"]
    by_slug = {slug: medicine_id for medicine_id, slug in _addresses().items()}
    got = {fold(other): slug for other, _medicine_id, slug in list_spellings.pairs()}
    assert got == {fold(other): slug for other, slug in SPELLINGS.items()}
    for other, _medicine_id, slug in list_spellings.pairs():
        assert by_slug[slug] == _medicine_id


@pytest.mark.parametrize("other", list(SPELLINGS), ids=list(SPELLINGS))
def test_a_list_spelling_opens_the_other_spellings_page(other):
    """The spelling is an exact other name, so one disease that only contains the word does not keep us in the list."""
    slug = SPELLINGS[other]
    medicine_id = {page: medicine for medicine, page in _addresses().items()}[slug]
    names = Names(
        [Entry("medicine", medicine_id, slug, _title(slug)),
         Entry("disease", "MONDO_X", "x", f"{other} induced finding", listed=True)],
        hidden_names={("medicine", medicine_id): [other]})
    found = names.search(other)
    assert found.only is None  # the disease contains the words, so rule 4 stays on the list
    assert found.straight_to is not None and found.straight_to.slug == slug


# ---------------------------------------------------------------- short words

def test_a_short_word_does_not_match_the_middle_of_a_longer_word():
    names = Names([
        Entry("disease", "D1", "tachycardia-reciprocating", "Tachycardia, reciprocating"),
        Entry("medicine", "CHEMBL1", "ciprofloxacin", "Ciprofloxacin"),
        Entry("medicine", "CHEMBL2", "ciprofibrate", "Ciprofibrate"),
        Entry("disease", "D2", "vitamin-deficiency", "Vitamin deficiency"),
        Entry("disease", "D3", "vitamin-d-deficiency", "Vitamin D deficiency"),
        Entry("medicine", "CHEMBL3", "cipro", "Cipro"),
    ])
    cipro = names.search("Cipro")
    ids = [hit.entry.id for hit in cipro.rows]
    assert ids[0] == "CHEMBL3"  # the whole name comes first
    assert "D1" not in ids  # "reciprocating" holds cipro in the middle of a word; the other two start with it
    vitamin = names.search("vitamin D")
    assert [hit.entry.id for hit in vitamin.rows] == ["D3"]
    assert "deficiency" in vitamin.rows[0].entry.name.casefold() and "vitamin deficiency" not in [
        hit.entry.name.casefold() for hit in vitamin.rows]


def test_a_word_longer_than_six_letters_can_still_match_inside_a_name():
    names = Names([Entry("medicine", "CHEMBL192", "sildenafil", "Sildenafil")])
    assert [hit.entry.id for hit in names.search("sildenaf").rows] == ["CHEMBL192"]


def _every_name(names, query):
    found = names.search(query)
    rows = [hit.entry.name for hit in found.rows]
    return list(dict.fromkeys(rows + [hit.entry.name for _kind, hits in found.groups for hit in hits]))


@pytest.mark.parametrize("query, name", [
    ("ulcer", "Ulcerative colitis"),
    ("cyst", "Cystic fibrosis"),
    ("asthma", "Status asthmaticus"),
    ("acne", "Acneiform dermatitis"),
    ("hernia", "Lumbar disc herniation"),
])
def test_meds1b_a_short_word_may_start_a_word_and_run_on(query, name):
    names = Names([Entry("disease", "D1", "x", name), Entry("disease", "D2", "y", "Reciprocating tachycardia")])
    assert name in _every_name(names, query)


@pytest.mark.parametrize("query", ["cipro", "utis", "asthma"])
def test_meds1b_a_short_word_never_starts_in_the_middle_of_a_word(query):
    names = Names([Entry("disease", "D1", "t", "Tachycardia, Reciprocating"),
                   Entry("disease", "D2", "a", "Autism"), Entry("disease", "D3", "p", "Pseudoasthma")])
    assert _every_name(names, query) == []


def test_meds1b_a_word_under_four_letters_is_still_a_whole_word():
    names = Names([Entry("disease", "D2", "v", "Vitamin deficiency"), Entry("disease", "D3", "w", "Vitamin D deficiency")])
    assert _every_name(names, "vitamin d") == ["Vitamin D deficiency"]


# ---------------------------------------------------------------- one exact medicine

def test_there_are_56_exact_medicine_cases():
    assert len(EXACT_MEDICINES) == 56


@pytest.mark.parametrize("query,slug", EXACT_MEDICINES, ids=[query for query, _slug in EXACT_MEDICINES])
def test_one_exact_medicine_opens_its_page_even_when_a_disease_contains_the_word(query, slug):
    medicine_id = {page: medicine for medicine, page in _addresses().items()}[slug]
    page_name = _title(slug)
    hidden = {} if fold(page_name) == fold(query) else {("medicine", medicine_id): [query]}
    names = Names(
        [Entry("medicine", medicine_id, slug, page_name),
         Entry("disease", "MONDO_A", "starts", f"{query} induced asthma", listed=True),
         Entry("disease", "MONDO_B", "holds", f"Response to {query}")],
        hidden_names=hidden)
    found = names.search(query)
    assert found.only is None
    assert found.straight_to is not None and found.straight_to.id == medicine_id


def test_two_exact_matches_stay_on_the_list():
    names = Names([
        Entry("medicine", "CHEMBL25", "aspirin", "Aspirin"),
        Entry("disease", "MONDO_1", "aspirin-the-disease", "Aspirin"),
    ])
    found = names.search("aspirin")
    assert len(found.exact) == 2 and found.straight_to is None and found.only is None


def test_a_disease_search_with_only_diseases_keeps_rule_4():
    """One exact disease and another page that merely contains the word: stay on the list, as before."""
    names = Names([
        Entry("disease", "MONDO_1", "asthma", "Asthma"),
        Entry("disease", "MONDO_2", "allergic-asthma", "Allergic asthma"),
    ])
    found = names.search("asthma")
    assert found.straight_to is None and found.only is None
    assert found.first.entry.id == "MONDO_1"
    alone = Names([Entry("disease", "MONDO_1", "asthma", "Asthma")]).search("asthma")
    assert alone.only is not None and alone.straight_to.id == "MONDO_1"


def test_da8_first_rows_stay_and_only_thyroid_gains_a_medicine_door():
    """Disease words keep the same first row. The new door opens only when the
    single exact match is a medicine: on this cut, that is the word thyroid."""
    saved = _saved_names()
    rows = list(csv.DictReader((SAVED / "da8_first_rows.csv").open(encoding="utf-8")))
    assert len(rows) == 100
    changed = []
    for row in rows:
        found = saved.search(row["term"])
        first = found.first
        assert (first.entry.id if first else "") == row["first_id"]
        assert (first.entry.name if first else "") == row["first_name"]
        old = found.only.id if found.only else ""
        new = found.straight_to.id if found.straight_to else ""
        if old != new:
            changed.append((row["term"], old, new))
    assert changed == [("thyroid", "", "CHEMBL2108878")]


# ---------------------------------------------------------------- brands

def test_a_brand_shared_by_two_substances_is_left_out_and_a_single_one_is_kept():
    labels = [
        {"brand_name": ["ComboBrand"], "substance_name": ["AMOXICILLIN", "CLAVULANATE POTASSIUM"],
         "generic_name": ["AMOXICILLIN AND CLAVULANATE POTASSIUM"], "product_type": ["HUMAN PRESCRIPTION DRUG"]},
        {"brand_name": ["OneBrand"], "substance_name": ["METFORMIN HYDROCHLORIDE"],
         "generic_name": ["METFORMIN HYDROCHLORIDE"], "product_type": ["HUMAN PRESCRIPTION DRUG"]},
        {"brand_name": ["Metformin Hydrochloride"], "substance_name": ["METFORMIN HYDROCHLORIDE"],
         "generic_name": ["METFORMIN HYDROCHLORIDE"]},
    ]
    found = brand_names.decide(labels, {"metformin": "CHEMBL1", "amoxicillin": "CHEMBL2"})
    assert [(row["brand"], row["medicine_id"]) for row in found["brands"]] == [("OneBrand", "CHEMBL1")]
    left = {row["brand"]: row["reason"] for row in found["left_out"]}
    assert "more than one" in left["ComboBrand"]
    assert "CHEMBL2" in next(row["medicine_ids"] for row in found["left_out"] if row["brand"] == "ComboBrand")
    assert found["skipped_generic"][0]["brand"] == "Metformin Hydrochloride"


def test_brand_file_is_unsigned_openfda_and_search_finds_only_the_kept_ones():
    data = json.loads((ROOT / "moonlight" / "brand_names.json").read_text(encoding="utf-8"))
    assert data["unsigned"] is True
    assert "openfda" in data["source"].casefold() or "openFDA" in data["source"]
    assert "brand_name" in data["source"]
    assert "PR 332" in data["source"]
    kept = brand_names.pairs()
    left = {fold(row["brand"]) for row in brand_names.left_out()}
    assert kept and left
    assert {fold(brand) for brand, _medicine_id in kept}.isdisjoint(left)
    by_slug = _addresses()
    ids = set(by_slug)
    entries = []
    hidden = {}
    for brand, medicine_id in kept:
        assert medicine_id in ids
        slug = by_slug[medicine_id]
        entries.append(Entry("medicine", medicine_id, slug, _title(slug)))
        hidden.setdefault(("medicine", medicine_id), []).append(brand)
    names = Names(entries, hidden_names=hidden)
    for brand, medicine_id in kept:
        found = names.search(brand)
        assert found.straight_to is not None and found.straight_to.id == medicine_id
    for row in brand_names.left_out():
        assert names.search(row["brand"]).straight_to is None


def test_openfda_draft_waits_between_requests_and_sends_no_key():
    script = (ROOT / "scripts" / "build_brand_names.py").read_text(encoding="utf-8")
    assert "GAP = 0.55" in script
    assert "api_key" not in script
    assert "BRANDS_ASKED" in script and "PR 332" in script


# ---------------------------------------------------------------- class words

def test_a_class_word_lists_every_medicine_and_does_not_open_one():
    names = Names([
        Entry("medicine", "CHEMBL1", "aspirin", "Aspirin"),
        Entry("medicine", "CHEMBL2", "ibuprofen", "Ibuprofen"),
    ], classes={"painkiller": ["CHEMBL1", "CHEMBL2"], "aspirin": ["CHEMBL1", "CHEMBL2"]})
    many = names.search("painkiller")
    assert many.straight_to is None and many.class_word
    assert [hit.entry.id for hit in many.rows] == ["CHEMBL1", "CHEMBL2"]
    # "aspirin" is also the exact name of one medicine. A class word still does not open it.
    one = names.search("aspirin")
    assert one.class_word and len(one.exact) == 1 and one.only is None and one.straight_to is None
    assert {hit.entry.id for hit in one.rows} == {"CHEMBL1", "CHEMBL2"}


def test_one_medicine_in_a_class_is_still_a_results_page():
    names = Names([Entry("medicine", "CHEMBL1", "ascorbic-acid", "Ascorbic Acid")],
                  classes={"vitamin c": ["CHEMBL1"]})
    found = names.search("vitamin C")
    assert found.straight_to is None and found.only is None
    assert [hit.entry.name for hit in found.rows] == ["Ascorbic Acid"]
    page = one_search.answer_page(names, "vitamin C", found=found)
    assert "No page has the name" not in page and "Ascorbic Acid" in page


def test_class_file_is_unsigned_and_the_words_from_the_ticket_list_their_medicines():
    data = json.loads((ROOT / "moonlight" / "medicine_words.json").read_text(encoding="utf-8"))
    assert data["unsigned"] is True and "UNSIGNED" in data["note"]
    got = {fold(row["words"]): row for row in medicine_words.rows()}
    assert set(got) == {fold(words) for words in CLASS_WORDS}
    by_slug = _addresses()
    for words in CLASS_WORDS:
        row = got[fold(words)]
        assert "atcddd.fhi.no" in row["source"]
        assert len(row["medicines"]) >= 1
        for medicine in row["medicines"]:
            assert medicine["id"] in by_slug
    assert len(got[fold("statins")]["medicines"]) >= 2
    statins = got[fold("statins")]
    entries = [Entry("medicine", medicine["id"], by_slug[medicine["id"]], _title(by_slug[medicine["id"]]))
               for medicine in statins["medicines"]]
    names = Names(entries, classes={statins["words"]: [medicine["id"] for medicine in statins["medicines"]]})
    found = names.search("statins")
    assert found.straight_to is None
    assert {hit.entry.id for hit in found.rows} == {medicine["id"] for medicine in statins["medicines"]}


def test_an_atc_combination_adds_each_medicine_it_names():
    found = medicine_words.medicines_from_atc(
        [("G03AA07", "levonorgestrel and ethinylestradiol"), ("C10AA05", "atorvastatin")],
        {"levonorgestrel": "CHEMBL1", "ethinylestradiol": "CHEMBL2", "atorvastatin": "CHEMBL3"})
    assert {row["id"] for row in found} == {"CHEMBL1", "CHEMBL2", "CHEMBL3"}


# ---------------------------------------------------------------- insulin

def test_insulin_lists_the_forms_and_is_not_not_found():
    names = Names([
        Entry("disease", "D1", "insulin-resistance", "Insulin resistance"),
        Entry("disease", "D2", "insulin-secretion", "Insulin secretion"),
        Entry("medicine", "CHEMBL1201496", "insulin-aspart", "Insulin aspart"),
        Entry("medicine", "CHEMBL1201497", "insulin-glargine", "Insulin glargine"),
        Entry("medicine", "CHEMBL1201538", "insulin-lispro", "Insulin lispro"),
    ])
    found = names.search("insulin")
    assert found.straight_to is None
    assert {hit.entry.slug for hit in found.rows if hit.entry.kind == "medicine"} == {
        "insulin-aspart", "insulin-glargine", "insulin-lispro"}
    page = one_search.answer_page(names, "insulin", found=found)
    assert "No page has the name" not in page
    assert "Insulin glargine" in page and "Insulin aspart" in page and "Insulin lispro" in page


def test_insulin_http_is_a_results_page(monkeypatch):
    monkeypatch.setenv(api.ONE_SEARCH_SETTING, "1")
    names = Names([
        Entry("disease", "D1", "insulin-resistance", "Insulin resistance"),
        Entry("medicine", "CHEMBL1201497", "insulin-glargine", "Insulin glargine"),
        Entry("medicine", "CHEMBL1201538", "insulin-lispro", "Insulin lispro"),
    ])
    monkeypatch.setattr(api, "_one_search", names)
    answer = TestClient(api.app, follow_redirects=False).get("/search?q=insulin")
    assert answer.status_code == 200
    assert "No page has the name" not in answer.text
    assert 'href="/medicine/insulin-glargine"' in answer.text
    assert 'href="/medicine/insulin-lispro"' in answer.text


def test_the_new_words_are_not_behind_a_switch():
    text = "\n".join(path.read_text(encoding="utf-8") for path in (
        ROOT / "moonlight" / "one_search.py", ROOT / "moonlight" / "api.py",
        ROOT / "moonlight" / "brand_names.py", ROOT / "moonlight" / "medicine_words.py"))
    assert "BRAND_NAMES_ENABLED" not in text
    assert "MEDICINE_WORDS_ENABLED" not in text


def test_search_wires_spellings_brands_and_class_words():
    by_slug = {slug: medicine for medicine, slug in _addresses().items()}
    wired = one_search._other_names_on()
    assert ("cefalexin", by_slug["cephalexin"]) in wired
    assert {fold(brand) for brand, _medicine in brand_names.pairs()} <= {fold(name) for name, _medicine in wired}
    assert fold("statins") in medicine_words.classes_for_search()
