"""Ticket TITLE4. TITLE3's Option W words for ranks 21 to 50 of the 28-day Search Console Pages export.

Ranks 1 to 20 stay TITLE3's 20 pages in docs/reports/seo_titles_top20_draft.csv. Ranks 21 to 50 are
the next 30 listed, indexable disease pages of gsc_28d_Pages_title3.csv (highest impressions first,
file order on ties), after dropping MERRF, Kallmann and every other unlisted/noindex page. The words
are UNSIGNED: Kashish signs before they go live. No network.
"""

import html
import json
import pathlib
import re

import pytest

from moonlight import disease_page
import title3_restore

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "moonlight" / "title_overrides.json"
DRAFT = ROOT / "docs" / "reports" / "seo_titles_top20_draft.csv"
BEFORE = pathlib.Path(__file__).resolve().parent / "title3" / "words_before_title3.json"
LIMIT_TITLE, LIMIT_DESCRIPTION = 60, 155
FORBIDDEN = ("free", "only", "broadest", "clue", "wider")

# Rank, slug, disease id, stored name, approved_main, trials_tab, filled title, filled description.
# Counts are the live page's own numbers on 10 Dec 2026; the file holds no digits.
PAGES = (
    (21, "variegate-porphyria", "MONDO_0008297", "variegate porphyria", 0, 1,
     "Variegate porphyria: medicines in clinical trials",
     "Explore medicines in clinical trials for variegate porphyria."),
    (22, "prinzmetal-angina", "MONDO_0006021", "Prinzmetal angina", 1, 2,
     "Prinzmetal angina: approved medicines and clinical trials",
     "Explore medicines approved for Prinzmetal angina, and medicines in clinical trials."),
    (23, "nephropathic-cystinosis", "MONDO_0100151", "nephropathic cystinosis", 1, 1,
     "Nephropathic cystinosis: approved medicines",
     "Explore medicines approved for nephropathic cystinosis, and medicines in clinical trials."),
    (24, "thyrotoxicosis", "MONDO_0010138", "thyrotoxicosis", 1, 0,
     "Thyrotoxicosis: approved medicines | Moonlight",
     "Explore the medicines approved for thyrotoxicosis."),
    (25, "filarial-elephantiasis", "MONDO_0005761", "filarial elephantiasis", 0, 4,
     "Filarial elephantiasis: medicines in clinical trials",
     "Explore medicines in clinical trials for filarial elephantiasis."),
    (26, "steroid-resistant-nephrotic-syndrome", "MONDO_0044765", "steroid-resistant nephrotic syndrome", 0, 1,
     "Steroid-resistant nephrotic syndrome | Moonlight",
     "Explore medicines in clinical trials for steroid-resistant nephrotic syndrome."),
    (27, "idiopathic-pulmonary-fibrosis", "EFO_0000768", "idiopathic pulmonary fibrosis", 4, 85,
     "Idiopathic pulmonary fibrosis: approved medicines",
     "Explore medicines approved for idiopathic pulmonary fibrosis, and medicines in clinical trials."),
    (28, "parkinson-disease", "MONDO_0005180", "Parkinson disease", 21, 165,
     "Parkinson disease: approved medicines and clinical trials",
     "Explore medicines approved for Parkinson disease, and medicines in clinical trials."),
    (29, "lymphocytic-colitis", "MONDO_0000704", "lymphocytic colitis", 0, 2,
     "Lymphocytic colitis: medicines in clinical trials",
     "Explore medicines in clinical trials for lymphocytic colitis."),
    (30, "complex-partial-epilepsy", "MONDO_0006710", "complex partial epilepsy", 2, 0,
     "Complex partial epilepsy: approved medicines | Moonlight",
     "Explore the medicines approved for complex partial epilepsy."),
    (31, "breast-tumor-luminal-a-or-b", "MONDO_0004990", "breast tumor luminal A or B", 0, 7,
     "Breast tumor luminal A or B: medicines in clinical trials",
     "Explore medicines in clinical trials for breast tumor luminal A or B."),
    (32, "glanzmann-thrombasthenia-1", "MONDO_0031332", "Glanzmann thrombasthenia 1", 1, 0,
     "Glanzmann thrombasthenia 1: approved medicines | Moonlight",
     "Explore the medicines approved for Glanzmann thrombasthenia 1."),
    (33, "hypereosinophilic-syndrome", "MONDO_0015691", "hypereosinophilic syndrome", 3, 7,
     "Hypereosinophilic syndrome: approved medicines",
     "Explore medicines approved for hypereosinophilic syndrome, and medicines in clinical trials."),
    (34, "disseminated-superficial-actinic-porokeratosis", "MONDO_0019212",
     "disseminated superficial actinic porokeratosis", 0, 2,
     "Disseminated superficial actinic porokeratosis | Moonlight",
     "Explore medicines in clinical trials for disseminated superficial actinic porokeratosis."),
    (35, "spinocerebellar-ataxia-type-6", "MONDO_0008457", "spinocerebellar ataxia type 6", 0, 1,
     "Spinocerebellar ataxia type 6: medicines in clinical trials",
     "Explore medicines in clinical trials for spinocerebellar ataxia type 6."),
    (36, "anaplastic-astrocytoma", "MONDO_0016684", "anaplastic astrocytoma", 1, 42,
     "Anaplastic astrocytoma: approved medicines",
     "Explore medicines approved for anaplastic astrocytoma, and medicines in clinical trials."),
    (37, "retinal-disorder", "MONDO_0005283", "retinal disorder", 0, 5,
     "Retinal disorder: medicines in clinical trials | Moonlight",
     "Explore medicines in clinical trials for retinal disorder."),
    (38, "factor-vii-deficiency", "MONDO_0002244", "factor VII deficiency", 1, 1,
     "Factor VII deficiency: approved medicines",
     "Explore medicines approved for factor VII deficiency, and medicines in clinical trials."),
    (39, "lymphangioma", "MONDO_0002013", "lymphangioma", 1, 0,
     "Lymphangioma: approved medicines | Moonlight",
     "Explore the medicines approved for lymphangioma."),
    (40, "histoplasmosis", "MONDO_0018312", "histoplasmosis", 1, 3,
     "Histoplasmosis: approved medicines and clinical trials",
     "Explore medicines approved for histoplasmosis, and medicines in clinical trials."),
    (41, "infectious-mononucleosis", "MONDO_0005810", "infectious mononucleosis", 0, 2,
     "Infectious mononucleosis: medicines in clinical trials",
     "Explore medicines in clinical trials for infectious mononucleosis."),
    (42, "osteogenesis-imperfecta", "MONDO_0019019", "osteogenesis imperfecta", 0, 8,
     "Osteogenesis imperfecta: medicines in clinical trials",
     "Explore medicines in clinical trials for osteogenesis imperfecta."),
    (43, "inflammatory-bowel-disease", "MONDO_0005265", "inflammatory bowel disease", 1, 35,
     "Inflammatory bowel disease: approved medicines",
     "Explore medicines approved for inflammatory bowel disease, and medicines in clinical trials."),
    (44, "renal-tubular-acidosis", "MONDO_0001909", "renal tubular acidosis", 2, 0,
     "Renal tubular acidosis: approved medicines | Moonlight",
     "Explore the medicines approved for renal tubular acidosis."),
    (45, "complete-androgen-insensitivity-syndrome", "MONDO_0021023",
     "complete androgen insensitivity syndrome", 0, 2,
     "Complete androgen insensitivity syndrome | Moonlight",
     "Explore medicines in clinical trials for complete androgen insensitivity syndrome."),
    (46, "pneumococcal-meningitis", "MONDO_0006913", "pneumococcal meningitis", 0, 1,
     "Pneumococcal meningitis: medicines in clinical trials",
     "Explore medicines in clinical trials for pneumococcal meningitis."),
    (47, "silicosis", "MONDO_0005960", "silicosis", 0, 2,
     "Silicosis: medicines in clinical trials | Moonlight",
     "Explore medicines in clinical trials for silicosis."),
    (48, "acute-intermittent-porphyria", "MONDO_0008294", "acute intermittent porphyria", 1, 1,
     "Acute intermittent porphyria: approved medicines",
     "Explore medicines approved for acute intermittent porphyria, and medicines in clinical trials."),
    (49, "junctional-epidermolysis-bullosa", "MONDO_0017612", "junctional epidermolysis bullosa", 0, 3,
     "Junctional epidermolysis bullosa | Moonlight",
     "Explore medicines in clinical trials for junctional epidermolysis bullosa."),
    (50, "nut-midline-carcinoma", "MONDO_0005563", "nut midline carcinoma", 0, 8,
     "Nut midline carcinoma: medicines in clinical trials",
     "Explore medicines in clinical trials for nut midline carcinoma."),
)

TITLE3_PAGES = (
    "evans-syndrome", "barth-syndrome", "melas-syndrome",
    "immune-dysregulation-polyendocrinopathy-enteropathy-x-linked-syndrome", "alzheimer-disease",
    "lymphoproliferative-syndrome", "x-linked-dominant-hypophosphatemic-rickets",
    "hyper-ige-recurrent-infection-syndrome-1-autosomal-dominant", "narcolepsy", "dysplastic-nevus",
    "alveolar-rhabdomyosarcoma", "antisynthetase-syndrome", "canavan-disease", "cystinosis",
    "motion-sickness", "choriocarcinoma", "gestational-trophoblastic-neoplasm", "acute-hepatic-porphyria",
    "oculocutaneous-albinism", "allergic-bronchopulmonary-aspergillosis",
)
DROPPED_UNLISTED = ("semantic-dementia", "cowden-disease", "gender-identity-disorder")


def _row(disease_id="MONDO_0000001", name="Example disease", **changes):
    row = {"id": disease_id, "name": name, "level": disease_page.LISTED, "approved_main": 0,
           "approved_red": 0, "approved_no_regulator": 0, "approved_narrower": 0, "approved_wider": 0,
           "trials_tab": 0, "slug": "example"}
    row.update(changes)
    return row


OVERRIDES = json.loads(FILE.read_text(encoding="utf-8"))
BY_PAGE = {entry["page"]: (disease_id, entry) for disease_id, entry in OVERRIDES.items()}
TITLE3_LOCK = ROOT / "tests" / "title4" / "title3_entries.json"


def test_there_are_exactly_50_overrides_the_20_title3_pages_and_the_30_new_ones():
    new_pages = [row[1] for row in PAGES]
    assert len(OVERRIDES) == 50
    assert sorted(entry["page"] for entry in OVERRIDES.values()) == sorted((*TITLE3_PAGES, *new_pages))
    assert all(page in BY_PAGE for page in TITLE3_PAGES)
    assert all(page not in BY_PAGE for page in DROPPED_UNLISTED)


def test_the_20_title3_entries_are_byte_for_byte_unchanged():
    locked = json.loads(TITLE3_LOCK.read_text(encoding="utf-8"))
    assert len(locked) == 20
    for disease_id, entry in locked.items():
        assert OVERRIDES[disease_id] == entry


@pytest.mark.parametrize("row", PAGES, ids=lambda row: row[1])
def test_each_of_the_30_pages_shows_its_override(row):
    rank, page, disease_id, name, approved, trials, title, description = row
    found_id, entry = BY_PAGE[page]
    assert found_id == disease_id
    got = disease_page.title_and_description(
        _row(disease_id, name, approved_main=approved, trials_tab=trials))
    assert got == (title, description)
    assert len(got[0]) <= LIMIT_TITLE and len(got[1]) < LIMIT_DESCRIPTION
    shown = disease_page.display_name(disease_id, name)
    assert shown in got[0] and disease_page._mid_sentence(shown, name) in got[1]
    assert got[1].startswith("Explore ")
    assert rank >= 21


@pytest.mark.parametrize("disease_id,entry",
                         [(i, e) for i, e in sorted(OVERRIDES.items()) if e["page"] not in TITLE3_PAGES])
def test_a_new_override_is_plain_text_with_no_count_written_in(disease_id, entry):
    for key in ("title", "description"):
        text = entry[key]
        assert html.unescape(text) == text
        assert not any(char in text for char in '&<>"\\') and text == text.strip()
        assert not re.search(r"\d", text), "a count comes from the row, never from the file"
        for word in FORBIDDEN:
            assert word not in text.lower(), (disease_id, key, word)
    assert entry["description"].startswith("Explore ")
    assert set(entry) == {"page", "title", "description", "needs"}
    assert DRAFT.read_text(encoding="utf-8")  # TITLE3's draft is still there, unread as a source of new words


def test_override_descriptions_ignore_row_counts():
    disease_id, _entry = BY_PAGE["parkinson-disease"]
    one = disease_page.title_and_description(_row(disease_id, "Parkinson disease", approved_main=1, trials_tab=1))
    many = disease_page.title_and_description(_row(disease_id, "Parkinson disease", approved_main=21, trials_tab=1234))
    explore = disease_page.SEO4_A_T.format(name="Parkinson disease")
    assert one[1] == many[1] == explore
    assert one[0] == many[0] == "Parkinson disease: approved medicines and clinical trials"


def test_an_override_id_on_an_unlisted_page_gets_the_standard_words():
    disease_id, _entry = BY_PAGE["variegate-porphyria"]
    title, description = disease_page.title_and_description(
        _row(disease_id, "variegate porphyria", level="unlisted", trials_tab=1))
    assert title == "Variegate porphyria | Moonlight" and description is None


def test_when_a_list_the_words_rely_on_is_empty_the_standard_words_stand():
    disease_id, _entry = BY_PAGE["parkinson-disease"]
    title, description = disease_page.title_and_description(
        _row(disease_id, "Parkinson disease", approved_main=0, trials_tab=5))
    assert title == "Parkinson disease: medicines in clinical trials | Moonlight"
    assert description == disease_page.SEO4_T.format(name="Parkinson disease")


def test_prinzmetal_is_no_longer_in_the_words_before_title3_lock():
    """TITLE4 gives Prinzmetal angina an override, so TITLE3's untouched-row lock cannot hold it."""
    saved = json.loads(BEFORE.read_text(encoding="utf-8"))
    assert all(json.loads(key)[0] != "MONDO_0006021" for key in saved)
    assert "MONDO_0006021" in OVERRIDES


def test_title3_restore_off_still_turns_title4_words_off(monkeypatch):
    disease_id, _entry = BY_PAGE["immune-dysregulation-polyendocrinopathy-enteropathy-x-linked-syndrome"]
    row = _row(disease_id, "Immune dysregulation-polyendocrinopathy-enteropathy-X-linked syndrome", trials_tab=3)
    new = disease_page.title_and_description(row)
    title3_restore.off(monkeypatch)
    old = disease_page.title_and_description(row)
    assert old != new
    assert new[0].startswith("IPEX:")
    assert "IPEX" not in old[0]
