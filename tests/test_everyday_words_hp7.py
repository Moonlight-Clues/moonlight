"""Ticket HP-7. The everyday-words list for the one search.

moonlight/everyday_words.json: typed words, kind, page id, source. The search
treats each row as an exact match (rule 1), and the page it names goes first.

No network and no built file. The schema and the rows' checks need only the
file; the search checks use a small hand-made set; the DA8 check uses the
saved cut in fixtures/one_search/ with the list added.
"""

import csv
import json
import lzma
import pathlib
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import api, everyday_words, one_search
from moonlight.disease_index import fold
from moonlight.one_search import Entry, Names

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "fixtures" / "one_search"
MS = "EFO_0803536"  # MAIN 8's two MS rows (MS1's report, PR 295), as made-up rows below
FILE_MS = "MONDO_0005301"  # OT2: the file's two MS rows, re-pointed at 26.12 as their review said
GUM = "MONDO_0002635"  # NB-10's row: periodontal disorder


def good(**changes):
    row = {"typed": "gum disease", "kind": "disease", "page_id": GUM, "source": "MedlinePlus Gum Disease"}
    row.update(changes)
    return row


def read_as(rows):
    with patch.object(everyday_words, "_read", return_value=rows):
        return everyday_words.rows(proteins_on=True)


# ------------------------------------------------------------------ the schema

def test_the_file_is_read_and_has_the_three_rows_given_so_far():
    found = {row.typed: row for row in everyday_words.rows()}
    assert {t: (r.kind, r.page_id) for t, r in found.items() if t in ("multiple sclerosis", "MS", "gum disease")} == {
        "multiple sclerosis": ("disease", FILE_MS), "MS": ("disease", FILE_MS), "gum disease": ("disease", GUM)}
    assert all(row.source.strip() for row in found.values())


def test_a_good_row_is_read():
    row, = read_as([good()])
    assert (row.typed, row.kind, row.page_id) == ("gum disease", "disease", GUM)


@pytest.mark.parametrize("bad", [
    {"typed": "x"},  # a key short
    {**good(), "extra": "no"},  # a key too many
    good(typed=""), good(typed="  gum disease"), good(typed=3),
    good(kind="drug"), good(kind=""),
    good(page_id="periodontal"), good(page_id=""), good(page_id="MONDO_0002635 "),
    good(source=""), good(source="   "), good(source=None),
])
def test_a_row_not_written_as_the_header_says_is_refused(bad):
    with pytest.raises(ValueError):
        read_as([bad])


def test_the_file_must_be_a_list_and_a_word_is_never_written_twice():
    with pytest.raises(ValueError):
        read_as({"typed": "x"})
    with pytest.raises(ValueError):
        read_as([good(), good(typed="Gum  Disease")])  # the same word once folded


def test_the_same_page_may_have_many_words():
    assert len(read_as([good(), good(typed="periodontal disease")])) == 2


def test_protein_rows_are_used_only_when_protein_pages_are_on():
    rows = [good(), good(typed="HER2", kind="protein", page_id="ENSG00000141736")]
    with patch.object(everyday_words, "_read", return_value=rows):
        assert [r.typed for r in everyday_words.rows(proteins_on=False)] == ["gum disease"]
        assert [r.typed for r in everyday_words.rows(proteins_on=True)] == ["gum disease", "HER2"]


def test_protein_rows_follow_the_protein_switch_by_default(monkeypatch):
    rows = [good(), good(typed="HER2", kind="protein", page_id="ENSG00000141736")]
    with patch.object(everyday_words, "_read", return_value=rows):
        monkeypatch.delenv("PROTEIN_PAGES_ENABLED", raising=False)
        assert [r.typed for r in everyday_words.rows()] == ["gum disease"]
        monkeypatch.setenv("PROTEIN_PAGES_ENABLED", "1")
        assert [r.typed for r in everyday_words.rows()] == ["gum disease", "HER2"]


# ----------------------------------------------------------------- the search

def names_with(*extra_rows, entries=(), with_ms=False):
    base = [
        Entry("disease", GUM, "periodontal-disorder", "Periodontal disorder"),
        *([Entry("disease", "MONDO_0005301", "multiple-sclerosis", "Multiple sclerosis")] if with_ms else []),
        Entry("disease", MS, "multiple-sclerosis-symptom-measurement", "Multiple sclerosis symptom measurement",
              listed=False, measurement=True),
        Entry("disease", "MONDO_0001134", "mitral-stenosis", "Mitral stenosis"),
        Entry("medicine", "CHEMBL112", "acetaminophen", "Acetaminophen"),
        Entry("medicine", "CHEMBL9", "gumzol", "Gumzol"),
    ]
    return Names(base + list(entries), hidden_names={("disease", "MONDO_0001134"): ["MS"]},
                 everyday=[everyday_words.Row(**row) for row in extra_rows])


def test_a_row_is_an_exact_match_and_goes_straight_to_its_page_when_alone():
    found = names_with(good()).search("gum disease")
    assert [h.entry.id for h in found.exact] == [GUM]
    assert found.only is not None and found.only.id == GUM


def test_a_page_that_only_holds_the_words_is_listed_below_and_there_is_no_jump():
    names = names_with(good(), entries=[Entry("medicine", "CHEMBL8", "gdm", "Gum disease medicine")])
    found = names.search("gum disease")
    assert found.first.entry.id == GUM and found.only is None
    assert [h.entry.id for kind, hits in found.groups for h in hits] == ["CHEMBL8"]


def test_the_typed_word_is_found_however_it_is_written():
    names = names_with(good())
    for typed in ("Gum Disease", "  gum   disease ", "GUM DISEASE"):
        assert names.search(typed).first.entry.id == GUM


def test_a_row_goes_first_even_when_other_pages_match_whole():
    rows = [good(typed="MS", page_id=MS, source="MS1")]
    found = names_with(*rows).search("MS")
    assert found.first.entry.id == MS  # not Mitral stenosis, whose hidden name is "MS"
    assert "MONDO_0001134" in [h.entry.id for h in found.exact]  # rule 5: no meaning is hidden
    assert found.only is None  # two meanings: no jump


def test_a_row_may_name_a_measurement_page_and_it_is_still_first_and_alone_goes_straight():
    found = names_with(good(typed="multiple sclerosis", page_id=MS, source="MS1")).search("multiple sclerosis")
    assert found.first.entry.id == MS
    assert found.only is not None and found.only.id == MS and found.first.everyday


def test_a_row_never_outranks_a_page_whose_own_name_is_what_was_typed():
    """MAIN 8, 5 Dec. In 26.12 MONDO_0005301 "Multiple sclerosis" returns: it comes first, the row second."""
    names = names_with(good(typed="multiple sclerosis", page_id=MS, source="MS1"), with_ms=True)
    found = names.search("multiple sclerosis")
    assert [h.entry.id for h in found.exact] == ["MONDO_0005301", MS]
    assert [h.everyday for h in found.exact] == [False, True]
    assert found.only is None


def test_stroke_the_page_with_that_name_comes_first_and_the_row_follows():
    entries = [Entry("disease", "MONDO_0005098", "stroke-disorder", "Stroke disorder"),
               Entry("disease", "MONDO_5", "stroke", "Stroke")]
    row = dict(typed="stroke", kind="disease", page_id="MONDO_0005098", source="x")
    found = names_with(row, entries=entries).search("stroke")
    assert [h.entry.id for h in found.exact] == ["MONDO_5", "MONDO_0005098"]
    # with no page of that name the row's page is first, as before
    assert names_with(row, entries=entries[:1]).search("stroke").first.entry.id == "MONDO_0005098"


def test_a_row_for_a_page_that_is_also_the_own_name_match_is_just_that_page():
    entries = [Entry("disease", "MONDO_5", "stroke", "Stroke")]
    found = names_with(dict(typed="stroke", kind="disease", page_id="MONDO_5", source="x"), entries=entries).search("stroke")
    assert [h.entry.id for h in found.exact] == ["MONDO_5"] and found.only is not None


def test_a_short_form_or_other_name_is_not_an_own_name_so_the_row_still_goes_first():
    found = names_with(good(typed="MS", page_id=MS, source="x")).search("MS")
    assert found.first.entry.id == MS  # Mitral stenosis holds "MS" only as a hidden other name


def test_a_medicine_row_goes_first_whatever_the_kinds_order():
    """A disease page that only has the word as another name does not outrank the medicine row
    (changed 5 Dec to follow MAIN 8's rule: a page whose OWN name is the word would come first)."""
    names = Names([Entry("medicine", "CHEMBL112", "acetaminophen", "Acetaminophen"),
                   Entry("disease", "MONDO_9", "response-to-paracetamol", "Paracetamol response")],
                  other_names={("disease", "MONDO_9"): ["paracetamol"]},
                  everyday=[everyday_words.Row("paracetamol", "medicine", "CHEMBL112", "x")])
    assert names.search("paracetamol").first.entry.id == "CHEMBL112"


def test_a_row_whose_page_is_not_there_is_ignored_not_an_error():
    names = names_with(good(typed="nothing", page_id="MONDO_0000000"))
    assert names.search("nothing").rows == []


def test_a_short_word_matches_whole_only():
    names = names_with(good(typed="MS", page_id=MS, source="x"))
    assert names.search("M").rows == [] and names.search("MSX").rows == []


def test_the_search_page_opens_the_row_first_and_a_lone_row_is_a_303(monkeypatch):
    monkeypatch.setenv(api.ONE_SEARCH_SETTING, "1")
    one_search.forget_everything()
    api.forget_visitors()
    with patch.object(api, "_one_search", names_with(good())):
        client = TestClient(api.app, follow_redirects=False)
        answer = client.get("/search", params={"q": "gum disease"})
    assert answer.status_code == 303
    assert answer.headers["location"] == "/disease/periodontal-disorder"


# -------------------------------------------------------- DA8 stays at 86 or better

def test_da8_stays_at_86_or_better_with_the_list_added():
    data = json.loads(lzma.decompress((SAVED / "names_cut.json.xz").read_bytes()))
    entries = [Entry(e[0], e[1], e[2], e[3], listed=bool(e[4]), parents=tuple(e[5]), measurement=bool(e[6]))
               for e in data["entries"]]
    names = Names(entries,
                  other_names={(k, i): n for k, i, n in data["other_names"]},
                  hidden_names={(k, i): n for k, i, n in data["hidden_names"]},
                  ids={extra: (k, i) for extra, k, i in data["ids"]},
                  short_forms={s: (k, i) for s, k, i in data["short_forms"]},
                  everyday=everyday_words.rows(proteins_on=True))
    rows = list(csv.DictReader((SAVED / "da8_first_rows.csv").open(encoding="utf-8")))
    assert len(rows) == 100
    right = 0
    for row in rows:
        first = names.search(row["term"]).first
        right += (first.entry.id if first else "") in set(filter(None, row["accepted_ids"].split(" ")))
    assert right >= 86


# ------------------------------------------- MAIN 8's named words, on the real file

FILE_ROWS = {fold(r.typed): r for r in everyday_words.rows(proteins_on=True)}


@pytest.mark.parametrize("typed,kind,page_id", [
    ("paracetamol", "medicine", "CHEMBL112"),
    ("salbutamol", "medicine", "CHEMBL714"),
    ("gum disease", "disease", GUM),
    ("MS", "disease", FILE_MS),
    ("multiple sclerosis", "disease", FILE_MS),
    ("stroke", "disease", "MONDO_0005098"),
    ("heart attack", "disease", "MONDO_0005068"),
])
def test_the_named_words_are_in_the_file_and_open_their_page_first(typed, kind, page_id):
    row = FILE_ROWS[fold(typed)]
    assert (row.kind, row.page_id) == (kind, page_id)
    # another page that only holds the typed word as an other name never outranks the row
    names = Names([Entry(kind, page_id, "x", "Some page"), Entry("disease", "MONDO_9", "m", "Other page")],
                  other_names={("disease", "MONDO_9"): [typed]},
                  everyday=everyday_words.rows(proteins_on=True))
    assert names.search(typed).first.entry.id == page_id


def test_former_bans_are_flagged_in_their_source_and_the_held_out_are_not_shipped():
    flagged = [r for r in FILE_ROWS.values() if "FORMER BAN" in r.source]
    assert {r.typed for r in flagged} >= {"Amoxycillin", "Frusemide", "Lignocaine", "Phenobarbitone"}
    assert all(r.kind == "medicine" for r in flagged)
    for held in ("Beclomethasone", "Cefalexin", "Colaspase", "Zuberitamab", "Fluocinolone"):
        assert fold(held) not in FILE_ROWS
    # NB-8's held-out words (two Ensembl genes, or clashing with NB-4's medicines) are not shipped
    assert fold("CD123") not in FILE_ROWS
    for word in ("eptacog alfa", "interferon gamma"):  # the medicine row (NB-4) stays; no protein row
        assert FILE_ROWS[fold(word)].kind == "medicine"


# ----------------------------------------------- review_at_release (MAIN 8, 5 Dec)

def test_the_two_ms_rows_were_re_pointed_at_26_12_as_their_review_said():
    # OT2: the review MAIN 8 wrote ("re-point this row to MONDO_0005301" at 26.12) is done.
    for typed in ("MS", "multiple sclerosis"):
        row = FILE_ROWS[fold(typed)]
        assert (row.page_id, row.review_at_release) == (FILE_MS, "")
    assert [r.typed for r in FILE_ROWS.values() if r.review_at_release] == []


def test_a_review_has_both_fields_a_release_and_a_one_line_reason():
    both = dict(review_at_release="26.12", review_reason="Looks again when 26.12 is built.")
    assert read_as([good(**both)])[0].review_at_release == "26.12"
    for bad in ({"review_at_release": "26.12"}, {"review_reason": "why"},
                {**both, "review_at_release": "next year"}, {**both, "review_reason": " "},
                {**both, "review_reason": "two\nlines"}, {**both, "review_at_release": 2612}):
        with pytest.raises(ValueError):
            read_as([good(**bad)])


# ----------------------------- every row's page must be in the build (MAIN 8, 5 Dec)

def test_missing_everyday_names_the_rows_whose_page_is_not_there():
    names = names_with(good(), good(typed="gone", page_id="MONDO_0000000"),
                       good(typed="no med", kind="medicine", page_id="CHEMBL0"),
                       good(typed="HER2", kind="protein", page_id="ENSG00000141736"))
    assert [r.typed for r in names.missing_everyday()] == ["gone", "no med"]  # protein rows are not read yet
    assert names_with(good()).missing_everyday() == []


BUILT_PAGES = ROOT / "moonlight" / "pages.sqlite"
BUILT_MEDICINES = ROOT / "moonlight" / "medicines.sqlite"


@pytest.mark.skipif(not (BUILT_PAGES.is_file() and BUILT_MEDICINES.is_file()),
                    reason="needs the build files (pages.sqlite, medicines.sqlite) as the Dockerfile makes them")
def test_every_row_points_at_a_page_that_is_in_the_build():
    """Fails when a release change leaves a row pointing nowhere. The search would ignore such a row."""
    from moonlight import disease_page, medicine_page
    pages, medicines = disease_page.Pages.open(BUILT_PAGES), medicine_page.Medicines.open(BUILT_MEDICINES)
    assert pages is not None and medicines is not None
    built = Names.build(pages, None, medicines)
    assert built is not None
    assert [(r.typed, r.kind, r.page_id) for r in everyday_words.rows(proteins_on=False)
            if (r.kind, r.page_id) in {(m.kind, m.page_id) for m in built.missing_everyday()}] == []
    assert built.missing_everyday() == []


def test_heart_attack_opens_myocardial_infarction_first_on_the_saved_cut():
    """MAIN 8's named word, on DA8's saved cut of the real pages (it holds MONDO_0005068)."""
    data = json.loads(lzma.decompress((SAVED / "names_cut.json.xz").read_bytes()))
    entries = [Entry(e[0], e[1], e[2], e[3], listed=bool(e[4]), parents=tuple(e[5]), measurement=bool(e[6]))
               for e in data["entries"]]
    names = Names(entries, other_names={(k, i): n for k, i, n in data["other_names"]},
                  hidden_names={(k, i): n for k, i, n in data["hidden_names"]},
                  everyday=everyday_words.rows(proteins_on=True))
    first = names.search("heart attack").first
    assert (first.entry.id, first.entry.name) == ("MONDO_0005068", "Myocardial infarction") and first.everyday


def test_depression_is_left_out_until_main_picks_a_page_and_high_cholesterol_has_both_sources():
    assert fold("depression") not in FILE_ROWS
    row = FILE_ROWS[fold("high cholesterol")]
    assert row.page_id == "HP_0003124" and "NHS" in row.source and "MedlinePlus" in row.source


# ------------------------------------------------ HER2 (NB-8's protein names)

def test_her2_opens_the_erbb2_protein_page_first_when_protein_pages_are_on():
    row = FILE_ROWS[fold("HER2")]
    assert (row.kind, row.page_id) == ("protein", "ENSG00000141736")
    entries = [Entry("protein", "ENSG00000141736", "erbb2", "ERBB2"),
               Entry("disease", "MONDO_9", "m", "Some disease")]
    on = Names(entries, other_names={("disease", "MONDO_9"): ["HER2"]},
               everyday=everyday_words.rows(proteins_on=True))
    assert on.search("HER2").first.entry.id == "ENSG00000141736"


def test_her2_row_is_not_used_when_protein_pages_are_off():
    assert fold("HER2") not in {fold(r.typed) for r in everyday_words.rows(proteins_on=False)}


# ------------------------------- the image-build check (scripts/check_everyday_words.py)

def _built(tmp_path, pages=(), medicines=(), proteins=()):
    import sqlite3
    for name, table, ids, extra in (("pages", "page(id text, slug text)", pages, True),
                                    ("medicines", "medicine(id text, page text)", medicines, True),
                                    ("proteins", "protein(id text)", proteins, False)):
        con = sqlite3.connect(tmp_path / f"{name}.sqlite")
        con.execute(f"create table {table}")
        for i in ids:
            if name == "pages":
                con.execute("insert into page values (?, 'x')", (i,))
            elif name == "medicines":
                con.execute("insert into medicine values (?, 'full')", (i,))
            else:
                con.execute("insert into protein values (?)", (i,))
        con.commit()
        con.close()
    return ["--pages", str(tmp_path / "pages.sqlite"), "--medicines", str(tmp_path / "medicines.sqlite"),
            "--proteins", str(tmp_path / "proteins.sqlite")]


def _words(tmp_path, *rows):
    path = tmp_path / "w.json"
    path.write_text(json.dumps(list(rows)))
    return ["--words", str(path)]


def _row(typed, kind, page_id):
    return {"typed": typed, "kind": kind, "page_id": page_id, "source": "t"}


def _script():
    import importlib.util
    spec = importlib.util.spec_from_file_location("check_everyday_words", ROOT / "scripts" / "check_everyday_words.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_build_check_passes_when_every_row_has_its_page(tmp_path, capsys):
    args = _words(tmp_path, _row("a", "disease", "D1"), _row("b", "medicine", "M1"), _row("c", "protein", "P1")) \
        + _built(tmp_path, pages=["D1"], medicines=["M1"], proteins=["P1"])
    assert _script().main(args) == 0


def test_build_check_fails_and_names_each_missing_row(tmp_path, capsys):
    args = _words(tmp_path, _row("a", "disease", "D1"), _row("b", "medicine", "M9"), _row("c", "protein", "P9"),
                  _row("d", "protein", "D1")) + _built(tmp_path, pages=["D1"], medicines=["M1"], proteins=["P1"])
    assert _script().main(args) == 1
    err = capsys.readouterr().err
    assert "3 row(s)" in err and "M9" in err and "P9" in err and "'d': protein D1" in err


def test_build_check_reads_the_real_file_shape(tmp_path):
    rows = json.loads((ROOT / "moonlight" / "everyday_words.json").read_text(encoding="utf-8"))
    args = ["--words", str(ROOT / "moonlight" / "everyday_words.json")] + _built(tmp_path)
    assert _script().main(args) == 1  # empty build: every row missing, and it still reads all of them
    assert len(rows) == 4752  # SAFE7B (MAIN 17): the Octocrilene row is out; CHEMBL1201147 has no page after SAFE7. OT2 (MAIN 9): the Tocophersolan row is out; 26.12 has no CHEMBL2108106


# --------------- HER2 end to end: Names.build + /search, protein pages on and off (MAIN 8, 5 Dec)

class _NoPages:
    """A pages file with no diseases: enough for Names.build to read the protein file."""
    def _all(self, sql, args=()):
        return []


def _protein_file(tmp_path):
    import importlib.util
    import sqlite3
    spec = importlib.util.spec_from_file_location("build_proteins", ROOT / "scripts" / "build_proteins.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    path = tmp_path / "proteins.sqlite"
    con = sqlite3.connect(path)
    con.executescript(module.SCHEMA)
    con.execute("insert into protein values ('ENSG00000141736', 'erbb2', 'ERBB2', 'Receptor tyrosine-protein kinase erbB-2', null, 'listed')")
    con.commit()
    con.close()
    from moonlight import protein_page
    return protein_page.Proteins.open(path)


def _search(monkeypatch, names, typed):
    from unittest.mock import patch
    from fastapi.testclient import TestClient
    from moonlight import api
    monkeypatch.setenv(api.ONE_SEARCH_SETTING, "1")
    with patch.object(api, "_one_search", names):
        return TestClient(api.app).get("/search", params={"q": typed}, follow_redirects=False)


def test_her2_with_protein_pages_on_goes_to_protein_erbb2(tmp_path, monkeypatch):
    names = Names.build(_NoPages(), None, None, proteins=_protein_file(tmp_path))
    assert names.search("HER2").first.entry.href == "/protein/erbb2"
    assert "HER2" not in [r.typed for r in names.missing_everyday()]  # its page is there now
    reply = _search(monkeypatch, names, "HER2")
    assert reply.status_code == 303 and reply.headers["location"] == "/protein/erbb2"


def test_her2_with_protein_pages_off_shows_no_protein_row(tmp_path, monkeypatch):
    names = Names.build(_NoPages(), None, None)  # protein pages off: no protein file is read
    assert not any(e.kind == "protein" for e in names.entries)
    assert names.search("HER2").first is None
    assert not any(h.entry.kind == "protein" for h in names.search("HER2").exact)
    reply = _search(monkeypatch, names, "HER2")
    assert reply.status_code == 200 and "/protein/" not in reply.text
