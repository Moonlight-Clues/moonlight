"""Ticket WORDS2 (MAIN 9). Everyday words that open the right page: sugar, cholesterol,
blood pressure, BP and insulin. The rows are UNSIGNED (Kashish's sheet).

No network. The row checks read only moonlight/everyday_words.json. The checks on the
real pages need the build files and are skipped without them (as test_everyday_words_hp7.py).
"""

import json
import pathlib

import pytest

from moonlight import everyday_words
from moonlight.disease_index import fold
from moonlight.one_search import Entry, Names

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILT_PAGES, BUILT_MEDICINES = ROOT / "moonlight" / "pages.sqlite", ROOT / "moonlight" / "medicines.sqlite"

DIABETES, CHOLESTEROL, HYPERTENSION, INSULIN = "MONDO_0005015", "HP_0003124", "MONDO_0005044", "CHEMBL1201631"
WORDS = [  # typed, kind, page id, slug (26.12 build)
    ("sugar", "disease", DIABETES, "diabetes-mellitus"),
    ("cholesterol", "disease", CHOLESTEROL, "hypercholesterolemia"),
    ("high cholesterol", "disease", CHOLESTEROL, "hypercholesterolemia"),
    ("blood pressure", "disease", HYPERTENSION, "hypertensive-disorder"),
    ("high blood pressure", "disease", HYPERTENSION, "hypertensive-disorder"),
    ("BP", "disease", HYPERTENSION, "hypertensive-disorder"),
    ("insulin", "medicine", INSULIN, "insulin-human"),
]
ROWS = {fold(r.typed): r for r in everyday_words.rows(proteins_on=True)}


@pytest.mark.parametrize("typed,kind,page_id,slug", WORDS)
def test_each_word_is_a_row_for_its_page(typed, kind, page_id, slug):
    row = ROWS[fold(typed)]
    assert (row.kind, row.page_id) == (kind, page_id)


@pytest.mark.parametrize("typed", ["sugar", "cholesterol", "blood pressure", "BP", "insulin"])
def test_the_new_rows_are_marked_unsigned(typed):
    assert "UNSIGNED" in ROWS[fold(typed)].source


@pytest.mark.parametrize("typed,kind,page_id,slug", WORDS)
def test_the_first_result_is_the_target_page_even_when_other_pages_hold_the_word(typed, kind, page_id, slug):
    names = Names([Entry(kind, page_id, slug, "Target page"),
                   Entry("disease", "MONDO_9", "other", "Other page"),
                   Entry("medicine", "CHEMBL9", "other-medicine", "Other medicine")],
                  other_names={("disease", "MONDO_9"): [typed], ("medicine", "CHEMBL9"): [typed]},
                  everyday=everyday_words.rows(proteins_on=True))
    first = names.search(typed).first
    assert (first.entry.kind, first.entry.id) == (kind, page_id) and first.everyday


def test_bp_is_not_a_hand_list_abbreviation_so_it_is_not_doubled():
    hand = json.loads((ROOT / "moonlight" / "abbreviations.json").read_text(encoding="utf-8"))
    assert "bp" not in {fold(row["abbreviation"]) for row in hand}


# ---------------------------------------------------- on the real 26.12 build files

needs_build = pytest.mark.skipif(not (BUILT_PAGES.is_file() and BUILT_MEDICINES.is_file()),
                                 reason="needs the build files (pages.sqlite, medicines.sqlite)")


def real_names(rows=None):
    from moonlight import disease_page, medicine_page
    built = Names.build(disease_page.Pages.open(BUILT_PAGES), None, medicine_page.Medicines.open(BUILT_MEDICINES))
    if rows is not None:
        built.everyday = rows
    return built


@needs_build
def test_every_target_has_a_listed_page_with_its_slug_in_the_build():
    import sqlite3
    pages, meds = sqlite3.connect(f"file:{BUILT_PAGES}?mode=ro", uri=True), sqlite3.connect(f"file:{BUILT_MEDICINES}?mode=ro", uri=True)
    for typed, kind, page_id, slug in WORDS:
        if kind == "disease":
            assert pages.execute("select slug, level from page where id=?", (page_id,)).fetchone() == (slug, "listed")
        else:
            assert meds.execute("select slug, page from medicine where id=?", (page_id,)).fetchone() == (slug, "full")


@needs_build
@pytest.mark.parametrize("typed,kind,page_id,slug", WORDS)
def test_on_the_real_pages_the_first_result_is_the_target(typed, kind, page_id, slug):
    first = real_names().search(typed).first
    assert (first.entry.kind, first.entry.id) == (kind, page_id)


@needs_build
@pytest.mark.parametrize("word,first_id", [("diabetes", DIABETES), ("hypertension", HYPERTENSION), ("MS", "MONDO_0005301")])
def test_diabetes_hypertension_and_ms_are_unchanged(word, first_id):
    """Same first result, same result list, with the five new rows taken out and put in."""
    new = {fold(w) for w in ("sugar", "cholesterol", "blood pressure", "BP", "insulin")}
    without = [r for r in everyday_words.rows(proteins_on=True) if fold(r.typed) not in new]
    before = [(x.entry.id, bool(x.everyday)) for x in real_names(without).search(word).rows]
    after = [(x.entry.id, bool(x.everyday)) for x in real_names().search(word).rows]
    assert after == before and after[0][0] == first_id
