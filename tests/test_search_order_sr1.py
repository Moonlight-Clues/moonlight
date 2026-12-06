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
ANSWERS = _load(SAVED / "opentargets_search.json")["answers"]
CUT = _load(SAVED / "copy_cut.json")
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

def _open_targets(body):
    text = body["variables"]["text"]
    if text not in ANSWERS:
        raise AssertionError(f"no saved Open Targets answer for {text!r}")
    return ANSWERS[text]


def _facts(ids):
    """Stands in for api._search_facts: the copy and pages.sqlite, cut down."""
    return {i: api.SearchFacts(listed=CUT[i]["listed"], parents=tuple(CUT[i]["parents"]),
                               measurement=CUT[i]["measurement"]) for i in ids if i in CUT}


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


def home(client, words, guesses=()):
    with patch("moonlight.fetch._post_json", side_effect=_open_targets), \
            patch("moonlight.translate.did_you_mean", return_value=list(guesses)), \
            patch("moonlight.api._search_facts", side_effect=_facts), \
            patch("moonlight.abbreviations.entry_for", return_value=None):
        response = client.get("/api/search", params={"q": words})
    assert response.status_code == 200, response.text
    return response.json()


def home_ids(client, words):
    api.forget_visitors()  # many searches in one test: the cost guard is not what is tested here
    return [match["id"] for match in home(client, words)["matches"]]


# The rules, one example each, from DA8's own saved searches.

def test_1_an_exact_match_is_first_even_when_open_targets_ranks_it_lower(client):
    # "lupus" is the exact synonym of lupus erythematosus and of systemic
    # lupus erythematosus; both are exact, so both lead, parent first.
    ids = home_ids(client, "lupus")
    assert ids[:2] == ["MONDO_0004670", "MONDO_0007915"]


def test_2_an_exact_unlisted_page_still_comes_before_listed_pages_that_are_not_exact(client):
    assert CUT["MONDO_0005346"]["listed"] is False  # gallstones: a page, not listed
    assert home_ids(client, "gallstones")[0] == "MONDO_0005346"


def test_2_listed_pages_come_before_unlisted_ones(client):
    ids = home_ids(client, "sinus infection")
    listed = [CUT[i]["listed"] for i in ids]
    assert listed == sorted(listed, reverse=True)


def test_3_a_measurement_entry_is_never_first(client):
    ids = home_ids(client, "MS")
    assert CUT["EFO_0803536"]["measurement"] is True
    assert "EFO_0803536" in ids  # still in the list: it is the exact match
    assert not CUT[ids[0]]["measurement"]


def test_4_a_subtype_is_never_above_its_plain_parent_when_both_match(client):
    ids = home_ids(client, "Crohn's")
    assert "MONDO_0005011" in CUT["MONDO_0005532"]["parents"]  # Crohn's colitis is under Crohn disease
    assert ids.index("MONDO_0005011") < ids.index("MONDO_0005532")
    ids = home_ids(client, "thyroid")
    assert ids.index("MONDO_0003240") < ids.index("MONDO_0015074")  # thyroid gland disorder, thyroid tumor


def test_4_a_parent_that_does_not_hold_the_words_stays_where_it_was(client):
    # Inflammatory bowel disease is Crohn disease's parent, but holds no "Crohn's".
    ids = home_ids(client, "Crohn's")
    assert ids[0] == "MONDO_0005011"
    assert ids.index("MONDO_0005265") > ids.index("MONDO_0005011")


def test_4_an_exact_match_stays_above_a_parent_that_is_not_exact(client):
    ids = home_ids(client, "type 2 diabetes")
    assert ids[0] == "MONDO_0005148"


def test_only_the_order_changes_never_the_set_of_matches(client):
    for row in ROWS:
        api.forget_visitors()  # 100 searches: past the 60 a minute one visitor may make
        with patch("moonlight.fetch._post_json", side_effect=_open_targets), \
                patch("moonlight.abbreviations.entry_for", return_value=None):
            before = [d.id for d in fetch.search_diseases(row["term"])]
        fetch.forget_searches()
        after = home_ids(client, row["term"])
        assert sorted(after) == sorted(before), row["term"]


def test_without_the_copy_or_the_pages_file_the_order_is_as_before(client):
    with patch("moonlight.fetch._post_json", side_effect=_open_targets), \
            patch("moonlight.abbreviations.entry_for", return_value=None):
        before = [d.id for d in fetch.search_diseases("Crohn's")]
    fetch.forget_searches()
    with patch("moonlight.fetch._post_json", side_effect=_open_targets), \
            patch("moonlight.translate.did_you_mean", return_value=[]), \
            patch("moonlight.abbreviations.entry_for", return_value=None), \
            patch("moonlight.ot_copy.current", return_value=None), \
            patch.object(api, "_pages", None):
        after = [m["id"] for m in client.get("/api/search", params={"q": "Crohn's"}).json()["matches"]]
    assert after == before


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


def test_after_sr1_home_gets_88_right_and_the_index_80(client):
    # Before SR1 (DA8, and this file run on main): home 86, index 80.
    assert score(client) == (88, 80)
    assert (len(HOME_OUT_OF_REACH), len(INDEX_OUT_OF_REACH)) == (12, 20)


@pytest.mark.parametrize("row", _cases(HOME_OUT_OF_REACH))
def test_da8_home_puts_the_right_page_first(client, row):
    ids = home_ids(client, row["term"])
    assert ids and ids[0] in accepted(row), (row["term"], ids[:3])


@pytest.mark.parametrize("row", _cases(INDEX_OUT_OF_REACH))
def test_da8_index_puts_the_right_page_first(row):
    hits = index_hits(row["term"])
    assert hits and hits[0][0] in accepted(row), (row["term"], hits[:3])


def score(client):
    """(home right, index right) out of 100. For the report."""
    home_right = sum(1 for row in ROWS if (home_ids(client, row["term"]) or [None])[0] in accepted(row))
    index_right = sum(1 for row in ROWS if (index_hits(row["term"]) or [(None,)])[0][0] in accepted(row))
    return home_right, index_right
