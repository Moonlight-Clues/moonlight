"""Ticket SR1. Search puts the right page first (DA8). Code only.

Shreshth approved, 4 Dec. No new words; nothing on any page changes except
the order of results.

1. Home search order: an exact match of the typed words to a disease's name
   or exact synonym first; then listed pages before unlisted; a measurement
   entry never first; a subtype never above its plain parent when both match.
2. /diseases/search also matches every exact synonym in our Open Targets
   copy, not only the "Also called" names shown. Results still show each
   page's own name.
3. "Did you mean": when the list holds an exact match, the chip goes below
   the list.
4. DA8's 100 terms (fixtures/search_da8.csv), each with the page it should
   find, on both surfaces. MS and sugar stay wrong until 26.12.

Saved files only, no network (fixtures/search_da8/make.py says how they
were made):
- opentargets_search.json: Open Targets' live search answers, data 26.09.
  Open Targets is replaced at fetch._post_json; Gemini ("did you mean") is
  replaced at translate.did_you_mean.
- copy_cut.json: each hit's direct parents in the 26.09 copy, whether its
  page is listed, and whether the copy files it under "measurement".
- tests/fixtures/index_ix1/pages_26_09.json.xz (IX1's cut of pages.sqlite)
  and index_exact.json.xz (every exact synonym the copy holds for each
  listed page) make the index.

Ticket OLD1 (MAIN 9's ruling, 6 Dec 2026): /api/search answers from Moonlight's own files, not Open
Targets, so the home part now checks only the disease that opens first for each word, against the one SR1
put first (fixtures/search_da8/sr1_first_today.csv, made from the two saved files above by
make_sr1_first.py there). The index part is unchanged.

"The page it should find" for a term is DA8's right_page id, plus any page
DA8 marked right on a surface (right_home / right_index = Y): for
"depression" and "colon cancer" DA8 judged two related pages both right.
"""

import csv
import json
import lzma
import pathlib
import re
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_index, fetch

ROOT = pathlib.Path(__file__).resolve().parent.parent
DA8 = ROOT / "fixtures" / "search_da8.csv"
SAVED = ROOT / "fixtures" / "search_da8"
PAGES = ROOT / "tests" / "fixtures" / "index_ix1" / "pages_26_09.json.xz"

UNTIL_26_12 = "Expected to stay wrong until 26.12 (SR1: MS and sugar)."
# MAIN 8, 4 Dec (Q2 a): every other term SR1's rules cannot reach is a named,
# strict expected failure, so the test tells us the day one starts passing.
NO_EXACT = "no page has these words as its name or an exact synonym"
NOT_IN_HITS = "and Open Targets' 10 hits do not hold the page, so reordering cannot reach it"
HOME_OUT_OF_REACH = {
    "MS": UNTIL_26_12,
    "sugar": UNTIL_26_12,
    "pancreatic cancer": "pancreatic neoplasm and malignant pancreatic neoplasm both have 'pancreatic cancer' as an "
                         "exact name, and the first is the second's parent: rule 4 puts the parent first (MAIN 8, Q3)",
    "heart and blood vessel disease": f"{NO_EXACT}, {NOT_IN_HITS}",
    "fatty liver disease with inflammation (MASH)": "Open Targets finds nothing for these words, even with the "
                                                    "' syndrome' and ' disease' retries: there is no list to order",
    "protein in the urine": f"{NO_EXACT}, {NOT_IN_HITS}",
    "gum disease": f"{NO_EXACT}, {NOT_IN_HITS}",
    "uterine fibroids": f"{NO_EXACT} (the copy has 'uterine fibroid'), {NOT_IN_HITS}",
    "tumor (any kind)": f"{NO_EXACT}, {NOT_IN_HITS}",
    "COVID": "COVID-19 is in the hits but is not an exact match, and long COVID-19 is not its subtype: "
             "Open Targets' own order stays",
    "BP": f"{NO_EXACT}, {NOT_IN_HITS}",
    "sinus infection": f"{NO_EXACT}, {NOT_IN_HITS}",
}
NOT_LISTED = "the page is not listed, so it is not in the index"
NOT_FOUND = "no listed page's name holds these words and none has them as an exact synonym"
INDEX_OUT_OF_REACH = {
    "MS": UNTIL_26_12,
    "sugar": UNTIL_26_12,
    "heart and blood vessel disease": NOT_FOUND,
    "immune thrombocytopenia (ITP)": NOT_FOUND + " ('ITP' alone is one)",
    "fatty liver disease with inflammation (MASH)": NOT_FOUND + " ('MASH' alone is one)",
    "high cholesterol": NOT_FOUND + " ('High cholesterol' is only a broad synonym)",
    "protein in the urine": NOT_FOUND,
    "gum disease": NOT_FOUND,
    "tooth decay": NOT_FOUND,
    "acid reflux (GERD)": NOT_FOUND + " ('acid reflux' and 'GERD' alone are)",
    "enlarged prostate (BPH)": NOT_FOUND + " ('BPH' alone is one)",
    "uterine fibroids": NOT_FOUND + " (the copy has 'uterine fibroid')",
    "tumor (any kind)": NOT_FOUND + " ('tumor' alone is one)",
    "UTI": NOT_LISTED + " (bacterial urinary tract infection), and 'uti' sits inside other names, like 'autism'",
    "thyroid": NOT_LISTED + " (thyroid gland disorder); names that start with 'thyroid' come first",
    "BP": NOT_FOUND,
    "Crohn's": "Crohn disease's name does not hold \"Crohn's\" and \"Crohn's\" alone is not its exact synonym; "
               "Crohn's colitis starts with it (the index has no parent rule: SR1 item 1 is home only)",
    "ear infection": NOT_LISTED,
    "sinus infection": NOT_FOUND,
    "gallstones": NOT_LISTED,
}


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


ROWS = list(csv.DictReader(DA8.open(encoding="utf-8")))
ADDRESSES = _load(ROOT / "moonlight" / "addresses.json")
# OT2: the saved pages and DA8's rows are 26.09's, so the slugs they hold are 26.09's addresses.
# Give back the ones 26.12 moved (moved_addresses.json), and its one new measurement.
_MOVED = _load(ROOT / "moonlight" / "moved_addresses.json")
ID_OF_SLUG = {slug: disease_id for disease_id, slug in ADDRESSES["slugs"].items()}
ID_OF_SLUG.update({entry["slug"]: disease_id for disease_id, entry in _MOVED["retired"].items()})
ID_OF_SLUG.update(_MOVED["renamed"])
MEASUREMENTS_26_09 = set(ADDRESSES["measurements"]) - {
    disease_id for disease_id, entry in _MOVED["retired"].items() if entry["why"].startswith("a measurement")}


def _id_of(url):
    return ID_OF_SLUG.get(url.rsplit("/disease/", 1)[-1]) if url else None


def accepted(row):
    """The ids DA8 counts as the right page for this term."""
    found = set()
    if row["right_page"].split(" ")[0].count("_") == 1:
        found.add(row["right_page"].split(" ")[0])
    if row["right_home"] == "Y" and row["home_first_id"]:
        found.add(row["home_first_id"])
    if row["right_index"] == "Y" and _id_of(row["index_first_url"]):
        found.add(_id_of(row["index_first_url"]))
    return found


# --------------------------------------------------------------- home: /api/search
#
# Ticket OLD1 (MAIN 9's ruling, 6 Dec 2026). /api/search no longer asks Open Targets: it answers from
# Moonlight's own files, the same engine as /search. So the home tests check one thing per everyday word:
# the disease that opens first. It must be the disease SR1 put first on the old route, frozen in
# fixtures/search_da8/sr1_first_today.csv (make_sr1_first.py there ran the old route's code on SR1's own
# saved Open Targets answers, above; it gives the same file on main before OLD1). Full result lists are
# not compared. The engine reads the old box's names as api.py builds them (_old_box_names below).
#
# Every word whose first disease OLD1 changes is a named, strict expected failure below, with the old and
# the new first disease: it goes to MAIN 9 before merge, so no expectation is changed to hide it.

SR1_FIRST = {row["term"]: row for row in csv.DictReader((SAVED / "sr1_first_today.csv").open(encoding="utf-8"))}
CUT_FILE = ROOT / "fixtures" / "one_search" / "names_cut.json.xz"


def _row_on_26_09(row, pages):
    """An everyday-words row as it opened on 26.09: a row whose page is a 26.12 successor that the 26.09
    pages lack goes to the 26.09 id 26.12 moved there (moved_addresses.json)."""
    import dataclasses
    if row.kind != "disease" or row.page_id in pages:
        return row
    old = [disease_id for disease_id, entry in _MOVED["retired"].items()
           if entry["to"] == row.page_id and disease_id in pages]
    return dataclasses.replace(row, page_id=old[0]) if len(old) == 1 else row


def _old_box_names():
    """The old box's names as api.py builds them (one_search.Names.build): HP-3's saved cut of the real
    files, diseases only, with the short-form hand list and HP-7's everyday-words rows. HP-3's cut was
    made before HP-7, so the pages HP-7's disease rows open are added from IX1's cut of the same 26.09
    pages file (id, slug, level, name, "Also called"), with addresses.json's measurements."""
    from moonlight import abbreviations, disease_page, everyday_words
    from moonlight.one_search import Entry, Names
    data = json.loads(lzma.decompress(CUT_FILE.read_bytes()))
    entries = [Entry(e[0], e[1], e[2], e[3], listed=bool(e[4]), parents=tuple(e[5]), measurement=bool(e[6]))
               for e in data["entries"] if e[0] == "disease"]
    other = {(k, i): names for k, i, names in data["other_names"]}
    rows = everyday_words.rows(proteins_on=False)
    pages = {page[0]: page for page in json.loads(lzma.decompress(PAGES.read_bytes()))["pages"]}
    # Ticket OT2: four rows open 26.12 pages (moved_addresses.json); on these 26.09 lists they open the
    # 26.09 page 26.12 moved, as they did then.
    rows = [_row_on_26_09(row, pages) for row in rows]
    measurements = set(ADDRESSES["measurements"])
    have = {entry.id for entry in entries}
    for row in rows:
        if row.kind == "disease" and row.page_id not in have and row.page_id in pages:
            disease_id, slug, level, name, also = pages[row.page_id]
            entries.append(Entry("disease", disease_id, slug, disease_page.capital(name),
                                 listed=level == "listed" and disease_id not in measurements,
                                 measurement=disease_id in measurements))
            if also:
                other[("disease", disease_id)] = also
            have.add(disease_id)
    names = Names(entries, other_names=other,
                  hidden_names={(k, i): names for k, i, names in data["hidden_names"]},
                  short_forms={a.abbreviation: ("disease", a.disease_id) for a in abbreviations.by_hand().values()},
                  everyday=rows)
    assert not [row for row in names.missing_everyday() if row.kind == "disease"]  # every row has its page
    return names


OLD_BOX_NAMES = _old_box_names()


def _changed(old, new, why):
    return f"OLD1 changes the first disease: SR1 opened {old or 'nothing'}, now {new or 'nothing'} ({why})"


# High cholesterol, tooth decay and Crohn's open SR1's disease through HP-7's signed everyday-words rows, so
# they pass. UTI opens the page HP-7's signed row chooses, the same page /search opens (MAIN 9, 6 Dec).
FIRST_CHANGED = {
    # SR1 opened DA8's right page, OLD1 opens HP-7's chosen page (1)
    "UTI": _changed("MONDO_0005247", "MONDO_0100338", "right before; now HP-7's signed row, as /search opens it"),
    # OLD1 opens DA8's right page, SR1 did not (8)
    "pancreatic cancer": _changed("MONDO_0021040", "MONDO_0009831", "right now, by HP-7's row"),
    "heart and blood vessel disease": _changed("MONDO_0024644", "MONDO_0004995", "right now, by HP-7's row"),
    "fatty liver disease with inflammation (MASH)": _changed("", "MONDO_0007027", "right now"),
    "protein in the urine": _changed("MONDO_0009563", "HP_0000093", "right now, by HP-7's row"),
    "uterine fibroids": _changed("", "MONDO_0007886", "right now, by HP-7's row"),
    "tumor (any kind)": _changed("HP_0003330", "MONDO_0005070", "right now"),
    "COVID": _changed("MONDO_0100233", "MONDO_0100096", "right now"),
    "sinus infection": _changed("HP_0002788", "MONDO_0005961", "right now, by HP-7's row"),
    # wrong before and wrong now (4)
    "gum disease": _changed("MONDO_0005002", "MONDO_0002635", "wrong both times; HP-7's row is not DA8's page"),
    "BP": _changed("MONDO_0010811", "", "wrong both times"),
    "MS": _changed("MONDO_0006861", "EFO_0803536", "wrong both times; SR1: until 26.12"),
    "sugar": _changed("EFO_0003917", "EFO_0010158", "wrong both times; SR1: until 26.12"),
}


@pytest.fixture(scope="module")
def client():
    return TestClient(api.app)


@pytest.fixture(autouse=True)
def _fresh():
    api.forget_visitors()
    fetch.forget_searches()
    yield
    api.forget_visitors()
    fetch.forget_searches()


def _refuse(*_args, **_kwargs):
    raise AssertionError("the old box asks Open Targets and Gemini nothing (OLD1)")


def first_now(client, words):
    """The disease the old box opens first now ("" for none). Open Targets and Gemini would fail."""
    api.forget_visitors()  # many searches in one test: the cost guard is not what is tested here
    with patch.object(api, "_old_search", OLD_BOX_NAMES), \
            patch("moonlight.fetch._post_json", side_effect=_refuse), \
            patch("moonlight.translate._gemini_request", side_effect=_refuse):
        response = client.get("/api/search", params={"q": words})
    assert response.status_code == 200, response.text
    matches = response.json()["matches"]
    return matches[0]["id"] if matches else ""


# MAIN 9 (6 Dec): SR1's two rule-4 tests are restored word for word, run against the own-file search.
# home_ids is now the old box's whole list from Moonlight's own files (first_now's search).
CUT = _load(SAVED / "copy_cut.json")
NOT_LISTED_AT_ALL = ("OLD1: the own-file search lists only pages whose name or other name holds the words. "
                     "Inflammatory bowel disease (MONDO_0005265) holds no \"Crohn's\", so for \"Crohn's\" it is not "
                     "in the list at all and has no place to stay in (Open Targets' 10 hits held it)")


def home_ids(client, words):
    api.forget_visitors()
    with patch.object(api, "_old_search", OLD_BOX_NAMES), \
            patch("moonlight.fetch._post_json", side_effect=_refuse), \
            patch("moonlight.translate._gemini_request", side_effect=_refuse):
        response = client.get("/api/search", params={"q": words})
    assert response.status_code == 200, response.text
    return [match["id"] for match in response.json()["matches"]]


def test_4_a_subtype_is_never_above_its_plain_parent_when_both_match(client):
    ids = home_ids(client, "Crohn's")
    assert "MONDO_0005011" in CUT["MONDO_0005532"]["parents"]  # Crohn's colitis is under Crohn disease
    assert ids.index("MONDO_0005011") < ids.index("MONDO_0005532")
    ids = home_ids(client, "thyroid")
    assert ids.index("MONDO_0003240") < ids.index("MONDO_0015074")  # thyroid gland disorder, thyroid tumor


@pytest.mark.xfail(reason=NOT_LISTED_AT_ALL, raises=ValueError, strict=True)
def test_4_a_parent_that_does_not_hold_the_words_stays_where_it_was(client):
    # Inflammatory bowel disease is Crohn disease's parent, but holds no "Crohn's".
    ids = home_ids(client, "Crohn's")
    assert ids[0] == "MONDO_0005011"
    assert ids.index("MONDO_0005265") > ids.index("MONDO_0005011")


# ------------------------------------------------------------- the index: /diseases/search

def _index():
    data = json.loads(lzma.decompress(PAGES.read_bytes()))
    exact = json.loads(lzma.decompress((SAVED / "index_exact.json.xz").read_bytes()))["exact"]
    measurements = MEASUREMENTS_26_09
    rows = [(i, slug, name, also) for i, slug, level, name, also in data["pages"]
            if level == "listed" and i not in measurements]
    return disease_index.Index(disease_index.rows_for_file(rows, exact))


INDEX = _index()


def index_hits(words):
    return [(ID_OF_SLUG[row["slug"]], via) for row, via in INDEX.search(words)]


def test_in_the_26_09_copy_every_exact_synonym_is_already_shown():
    # Why the index scores 80 before and after (MAIN 8, Q1 a): no listed page
    # holds an exact synonym its "Also called" line does not show.
    assert not any(row.get("exact") for row in INDEX.rows)


def test_the_index_finds_a_page_by_an_exact_synonym_that_is_not_shown():
    rows = disease_index.rows_for_file([("MONDO_1", "crohn-disease", "Crohn disease", ["Crohn's disease"])],
                                       {"MONDO_1": ["Crohn disease", "Crohn's disease", "CROHNS DIS"]})
    assert rows[0]["exact"] == ["CROHNS DIS"]  # only the one not shown is kept
    index = disease_index.Index(rows)
    assert [(row["slug"], via) for row, via in index.search("crohns dis")] == [("crohn-disease", None)]


def test_a_hidden_synonym_result_shows_the_pages_own_name_and_no_also_called_line():
    index = disease_index.Index([{"slug": "crohn-disease", "name": "Crohn disease", "also_called": [],
                                  "exact": ["CROHNS DIS"]}])
    page = disease_index.search_page(index, "crohns dis")
    first = re.search(r'<li><a class="ix-hit" href="/disease/([a-z0-9-]+)">(.*?)</a></li>', page)
    assert first.group(1) == "crohn-disease"
    assert first.group(2) == "<span>Crohn disease</span>"


def test_shown_also_called_names_still_come_before_hidden_synonyms():
    rows = [{"slug": "shown", "name": "Alpha", "also_called": ["thing"], "exact": ["thing"]},
            {"slug": "hidden", "name": "Beta", "also_called": [], "exact": ["thing"]},
            {"slug": "named", "name": "Thing", "also_called": [], "exact": []}]
    index = disease_index.Index(rows)
    assert [(r["slug"], via) for r, via in index.search("thing")] == [
        ("named", None), ("shown", "thing"), ("hidden", None)]


# ---------------------------------------------------------- the "did you mean" chip

def page_script(client):
    return re.search(r"(?s)<!-- night:end -->.*?<script>(.*?)</script>", client.get("/").text).group(1)


def test_the_chip_goes_below_the_list_when_the_list_holds_an_exact_match(client):
    script = page_script(client)
    search = script[script.index("async function search("):]
    assert "matches.after(didYouMean)" in search
    assert "matches.before(didYouMean)" in search
    exact = search[search.index("const exact"):search.index("matches.after(didYouMean)")]
    assert "alsoCalled[match.id]" in exact and "plainWords(match.name) === plainWords(text)" in exact


# ------------------------------------------------------------------ DA8: 100 terms

def _cases(out_of_reach):
    cases = []
    for row in ROWS:
        reason = out_of_reach.get(row["term"])
        marks = [pytest.mark.xfail(reason=reason, strict=True)] if reason else []
        cases.append(pytest.param(row, id=row["term"], marks=marks))
    return cases


def test_da8_has_100_terms_each_with_the_page_it_should_find():
    assert len(ROWS) == 100
    assert len({row["term"] for row in ROWS}) == 100
    assert [row["term"] for row in ROWS if not accepted(row)] == ["MS"]
    assert set(HOME_OUT_OF_REACH) | set(INDEX_OUT_OF_REACH) <= {row["term"] for row in ROWS}
    assert set(FIRST_CHANGED) <= {row["term"] for row in ROWS}
    assert [row["term"] for row in ROWS] == list(SR1_FIRST)


def test_sr1s_frozen_first_diseases_are_the_88_right_it_scored():
    """The file the home test compares with is SR1's own result: right for 88 words, wrong exactly for
    the 12 SR1 named (HOME_OUT_OF_REACH)."""
    wrong = {row["term"] for row in ROWS if SR1_FIRST[row["term"]]["first_id"] not in accepted(row)}
    assert wrong == set(HOME_OUT_OF_REACH)
    assert 100 - len(wrong) == 88


def test_after_old1_87_words_open_the_same_disease_and_the_index_still_gets_80(client):
    same = sum(1 for row in ROWS if first_now(client, row["term"]) == SR1_FIRST[row["term"]]["first_id"])
    index_right = sum(1 for row in ROWS if (index_hits(row["term"]) or [(None,)])[0][0] in accepted(row))
    assert (same, index_right) == (87, 80)
    assert (len(FIRST_CHANGED), len(INDEX_OUT_OF_REACH)) == (13, 20)


@pytest.mark.parametrize("row", _cases(FIRST_CHANGED))
def test_da8_home_opens_the_disease_sr1_puts_first(client, row):
    assert first_now(client, row["term"]) == SR1_FIRST[row["term"]]["first_id"], row["term"]


@pytest.mark.parametrize("row", _cases(INDEX_OUT_OF_REACH))
def test_da8_index_puts_the_right_page_first(row):
    hits = index_hits(row["term"])
    assert hits and hits[0][0] in accepted(row), (row["term"], hits[:3])
