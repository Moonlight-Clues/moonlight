"""Ticket HP-3. One search at /search, behind ONE_SEARCH_ENABLED.

The seven rules of the HP1 study (step 2), SR1's order inside a group, the
words H14 to H19 as MAIN 8 cleared them on 5 Dec, and the switch.

No network and no built file: the names are a small hand-made set here, and
DA8's 100 names run against a saved cut of the real files
(fixtures/one_search/, make.py there says how it was made). Gemini is
replaced at one_search.suggest_names.
"""

import csv
import json
import lzma
import pathlib
import re
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_page, one_search, site_chrome
from moonlight.one_search import Entry, Names

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "fixtures" / "one_search"

SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")


def small_names() -> Names:
    """A hand-made set, small enough to read."""
    entries = [
        Entry("disease", "MONDO_0005148", "type-2-diabetes-mellitus", "Type 2 diabetes mellitus"),
        Entry("disease", "MONDO_0005015", "diabetes-mellitus", "Diabetes mellitus"),
        Entry("disease", "MONDO_0005147", "type-1-diabetes-mellitus", "Type 1 diabetes mellitus",
              parents=("MONDO_0005015",)),
        Entry("disease", "MONDO_0004335", "neonatal-diabetes", "Neonatal diabetes", listed=False),
        Entry("disease", "MONDO_0005406", "gestational-diabetes", "Gestational diabetes", parents=("MONDO_0005015",)),
        Entry("disease", "EFO_0004340", "diabetes-measurement", "Diabetes measurement", listed=False, measurement=True),
        Entry("disease", "MONDO_0005301", "multiple-sclerosis", "Multiple sclerosis"),
        Entry("disease", "MONDO_0001134", "mitral-stenosis", "Mitral stenosis"),
        Entry("disease", "MONDO_0005260", "autism", "Autism"),
        Entry("disease", "MONDO_0009061", "cystic-fibrosis", "Cystic fibrosis"),
        Entry("disease", "MONDO_0005021", "dilated-cardiomyopathy", "Dilated cardiomyopathy"),
        Entry("disease", "MONDO_0002146", "hypoinsulinemia", "Hypoinsulinemia", listed=False),
        Entry("disease", "MONDO_0000001", "insulin-resistance", "Insulin resistance"),
        Entry("disease", "MONDO_0000002", "insulinoma", "Insulinoma"),
        Entry("disease", "MONDO_0000003", "hyperinsulinism", "Hyperinsulinism"),
        Entry("disease", "MONDO_0000004", "insulin-autoimmune-syndrome", "Insulin autoimmune syndrome"),
        Entry("disease", "EFO_0000005", "insulin-measurement", "Insulin measurement", listed=False, measurement=True),
        Entry("medicine", "CHEMBL192", "sildenafil", "Sildenafil"),
        Entry("medicine", "CHEMBL25", "aspirin", "Aspirin"),
        Entry("medicine", "CHEMBL1201631", "insulin-glargine", "Insulin glargine"),
        Entry("medicine", "CHEMBL1201497", "insulin-lispro", "Insulin lispro"),
        Entry("medicine", "CHEMBL9", "autism-tablet", "Autism tablet"),  # made up: "autism" is a whole word here
    ]
    return Names(
        entries,
        other_names={("disease", "MONDO_0005148"): ["T2DM"], ("medicine", "CHEMBL192"): ["Sildenafil citrate"],
                     ("disease", "MONDO_0005301"): ["MS"]},
        hidden_names={("disease", "MONDO_0001134"): ["MS"], ("disease", "MONDO_0005148"): ["adult-onset diabetes"]},
        ids={"CHEMBL1737": ("medicine", "CHEMBL192")},
        short_forms={"DCMP": ("disease", "MONDO_0005021")})


def ids(hits):
    return [hit.entry.id for hit in hits]


def group(found, key):
    return next((list(hits) for kind, hits in found.groups if kind.key == key), [])


# ------------------------------------------------------------------ the rules

def test_rule_1_a_whole_name_goes_on_top_whatever_its_kind():
    found = small_names().search("autism")
    assert ids(found.exact) == ["MONDO_0005260"]
    assert ids(group(found, "medicine")) == ["CHEMBL9"]
    assert found.first.entry.id == "MONDO_0005260"


def test_rule_1_other_names_form_names_and_ids_are_whole_names():
    names = small_names()
    assert ids(names.search("t2dm").exact) == ["MONDO_0005148"]
    assert names.search("T2DM").exact[0].also == "T2DM"  # the page's own "Also called" name is shown
    hidden = names.search("Adult-onset diabetes").exact
    assert ids(hidden) == ["MONDO_0005148"] and hidden[0].also is None  # the copy's synonym: found, not shown
    assert ids(names.search("sildenafil citrate").exact) == ["CHEMBL192"]
    assert ids(names.search("CHEMBL192").exact) == ["CHEMBL192"]
    assert ids(names.search("chembl1737").exact) == ["CHEMBL192"]  # a form's id
    assert ids(names.search("MONDO_0009061").exact) == ["MONDO_0009061"]
    assert ids(names.search("mondo:0009061").exact) == ["MONDO_0009061"]


def test_the_short_form_hand_list_is_kept():
    found = small_names().search("dcmp")
    assert ids(found.exact) == ["MONDO_0005021"]


def test_rule_2_groups_are_always_diseases_then_medicines_and_an_empty_group_is_not_shown():
    names = small_names()
    assert [kind.key for kind, _ in names.search("insulin").groups] == ["disease", "medicine"]
    assert [kind.key for kind, _ in names.search("sildenaf").groups] == ["medicine"]
    assert [kind.key for kind, _ in names.search("sclerosis").groups] == ["disease"]


def test_rule_4_one_page_matched_whole_is_the_only_page():
    names = small_names()
    assert names.search("cystic fibrosis").only.id == "MONDO_0009061"
    assert names.search("Sildenafil").only.id == "CHEMBL192"
    assert names.search("autism").only is None  # Autismol holds it too
    assert names.search("cystic").only is None  # not whole
    assert names.search("ms").only is None  # two meanings


def test_rule_4_never_goes_straight_to_a_measurement():
    names = Names([Entry("disease", "EFO_4", "glucose", "Glucose", measurement=True, listed=False)])
    found = names.search("glucose")
    assert ids(found.exact) == ["EFO_4"] and found.only is None


def test_two_names_typed_together_are_each_looked_up_whole():
    """"acid reflux (GERD)": DA8 typed four names this way. Each name is looked up whole; a match
    goes under Exact match, after any match of all that was typed, and never straight to a page."""
    names = small_names()
    found = names.search("type 2 diabetes (T2DM)")
    assert ids(found.exact) == ["MONDO_0005148"] and found.exact[0].also == "T2DM"
    assert found.only is None and found.by_part
    found = names.search("cystic fibrosis (dcmp)")  # the name outside first, then the short form inside
    assert ids(found.exact) == ["MONDO_0009061", "MONDO_0005021"]
    assert not names.search("nothing (at all)").rows
    assert not names.search("(MS)").rows  # one name in brackets is not two names
    assert names.search("cystic fibrosis").by_part is False


def test_rule_5_a_short_form_with_two_meanings_shows_both():
    found = small_names().search("MS")
    assert sorted(ids(found.exact)) == ["MONDO_0001134", "MONDO_0005301"]
    assert not found.groups


def test_rule_6_under_four_letters_never_matches_the_inside_of_a_name():
    names = small_names()
    found = names.search("uti")  # three letters: whole names only, so not inside "autism"
    assert not found.rows
    # MEDS1: four letters still look inside a name, but a word of six or fewer must be a whole word.
    assert not names.search("utis").rows  # "utis" sits in the middle of "autism", so it does not match
    assert ids(group(names.search("cystic"), "disease")) == ["MONDO_0009061"]  # "cystic" is a whole word
    assert not names.search("ins").rows
    assert names.search("t 2").rows == []  # spaces are not letters


def test_sr1_order_inside_a_group():
    found = small_names().search("diabetes")
    # Starts with, before holds. Listed before unlisted. A measurement never first.
    assert ids(group(found, "disease")) == [
        "MONDO_0005015",  # "Diabetes mellitus": starts with it, listed
        "EFO_0004340",    # "Diabetes measurement": starts with it, unlisted, a measurement (never first)
        "MONDO_0005406",  # holds, listed, A to Z
        "MONDO_0005147",
        "MONDO_0005148",
        "MONDO_0004335",  # holds, unlisted
    ]


def test_sr1_a_measurement_is_never_first_and_a_parent_is_above_its_subtype():
    names = Names([
        Entry("disease", "EFO_1", "asthma-measurement", "Asthma measurement", measurement=True, listed=False),
        Entry("disease", "MONDO_2", "asthma-allergic", "Asthma, allergic", parents=("MONDO_3",)),
        Entry("disease", "MONDO_3", "asthma-of-childhood", "Asthma of childhood"),
        Entry("disease", "EFO_4", "glucose", "Glucose", measurement=True, listed=False),
        Entry("disease", "MONDO_5", "glucose-two", "Glucose intolerance"),
    ], hidden_names={("disease", "MONDO_5"): ["glucose"]})
    found = names.search("asthma")
    assert ids(group(found, "disease")) == ["MONDO_3", "MONDO_2", "EFO_1"]
    assert ids(names.search("glucose").exact) == ["MONDO_5", "EFO_4"]


def test_a_question_is_known():
    assert one_search.is_question("what helps a headache")
    assert one_search.is_question("is aspirin safe?")
    assert not one_search.is_question("what")
    assert not one_search.is_question("Whipple disease")
    assert not one_search.is_question("can")


# ------------------------------------------------------------------- the page

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv(api.ONE_SEARCH_SETTING, "1")
    one_search.forget_everything()
    api.forget_visitors()
    with patch.object(api, "_one_search", small_names()):
        yield TestClient(api.app, follow_redirects=False)


def text_of(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def test_switch_off_search_is_a_404_and_nothing_else_changes(monkeypatch):
    monkeypatch.delenv(api.ONE_SEARCH_SETTING, raising=False)
    with patch.object(api, "_one_search", small_names()):
        client = TestClient(api.app, follow_redirects=False)
        never = client.get("/an-address-the-site-never-had")
        for address in ("/search?q=insulin", "/search", "/search/did-you-mean?q=asprin"):
            off = client.get(address)
            assert off.status_code == 404
            assert off.content == never.content
            assert off.headers["content-type"] == never.headers["content-type"]
        assert "/search" not in client.get("/").text.replace("/diseases/search", "").replace("/api/search", "")


def test_switch_on_with_no_names_file_is_the_sites_not_found_page(monkeypatch):
    monkeypatch.setenv(api.ONE_SEARCH_SETTING, "1")
    with patch.object(api, "_one_search", None):
        answer = TestClient(api.app).get("/search?q=insulin")
    assert answer.status_code == 404


def test_answer_page_groups_rows_tags_and_words(client):
    answer = client.get("/search?q=insulin")
    assert answer.status_code == 200
    page = answer.text
    words = text_of(page)
    assert "Pages matching “insulin”." in words  # H14
    assert "Exact match" not in words  # nothing is named exactly "insulin" here
    assert words.index(">Diseases<".strip("<>")) < words.index("Medicines")
    assert re.findall(r'<h2 class="os-group"[^>]*>([^<]+)</h2>', page) == ["Diseases", "Medicines"]
    # Rule 3: three rows, then "All N diseases."
    first, second = page.split('<h2 class="os-group" id="medicines">')
    assert first.count('class="os-row"') == 3
    assert 'href="/search?q=insulin&amp;all=diseases#diseases">All 6 diseases.</a>' in first
    assert second.count('class="os-row"') == 2 and "All 2 medicines" not in second
    # Every row carries its kind.
    assert first.count('<span class="os-tag">Disease</span>') == 3
    assert second.count('<span class="os-tag">Medicine</span>') == 2
    assert 'href="/disease/insulin-autoimmune-syndrome"' in first and 'href="/medicine/insulin-glargine"' in second
    assert ">Protein<" not in page and ">Proteins<" not in page  # no protein rows yet


def test_all_n_shows_the_whole_group(client):
    page = client.get("/search?q=insulin&all=diseases").text
    first = page.split('<h2 class="os-group" id="medicines">')[0]
    assert first.count('class="os-row"') == 6
    assert "All 6 diseases." not in page


def test_exact_match_heading_and_also_called(client):
    page = client.get("/search?q=autism").text
    assert re.findall(r'<h2 class="os-group"[^>]*>([^<]+)</h2>', page) == ["Exact match", "Medicines"]
    page = client.get("/search?q=MS").text
    assert page.count('class="os-row"') == 2
    assert "also called MS" in text_of(page)


def test_rule_4_goes_straight_to_the_page_with_a_303(client):
    answer = client.get("/search?q=Cystic%20Fibrosis")
    assert answer.status_code == 303 and answer.headers["location"] == "/disease/cystic-fibrosis"
    assert answer.headers["x-robots-tag"] == "noindex"
    answer = client.get("/search?q=sildenafil+citrate")
    assert answer.status_code == 303 and answer.headers["location"] == "/medicine/sildenafil"
    assert client.get("/search?q=CHEMBL192").headers["location"] == "/medicine/sildenafil"
    assert client.get("/search?q=autism").status_code == 200  # another page holds the name
    assert client.get("/search?q=cystic+fibrosis+(CF)").status_code == 200  # two names typed: the page is shown


def test_nothing_found_page(client):
    answer = client.get("/search?q=asprin")
    assert answer.status_code == 200
    page, words = answer.text, text_of(answer.text)
    assert "No page has the name “asprin”." in words  # H18
    assert "Try another name" not in words and "No disease" not in words
    assert one_search.H19 not in words
    assert '<a href="/diseases">Diseases, A to Z</a>' in page and '<a href="/medicines">Medicines, A to Z</a>' in page
    assert 'New here? <a href="/?guide=1">How to use Moonlight.</a>' in page
    assert 'id="os-dym" data-ask="/search/did-you-mean?q=asprin" hidden' in page
    assert "Did you mean:" in page


def test_nothing_found_for_a_question_adds_h19_and_asks_gemini_nothing(client):
    with patch.object(one_search, "suggest_names", side_effect=AssertionError("Gemini was asked")):
        page = client.get("/search?q=what+helps+a+headache").text
        assert client.get("/search/did-you-mean?q=what+helps+a+headache").json() == {"did_you_mean": []}
    words = text_of(page)
    assert "No page has the name “what helps a headache”." in words
    assert "Moonlight looks up names. It does not answer questions." in words
    assert 'id="os-dym"' not in page


def test_the_page_never_waits_for_gemini(client):
    with patch.object(one_search, "suggest_names", side_effect=AssertionError("the page asked Gemini")):
        assert client.get("/search?q=asprin").status_code == 200
        assert client.get("/search?q=insulin").status_code == 200


def test_did_you_mean_offers_every_kind_and_only_pages_in_our_files(client):
    with patch.object(one_search, "suggest_names", return_value=["aspirin", "autism", "zorblax", "MS"]):
        answer = client.get("/search/did-you-mean?q=asprin")
    assert answer.status_code == 200 and answer.headers["x-robots-tag"] == "noindex"
    assert answer.json() == {"did_you_mean": [
        {"kind": "Medicine", "name": "Aspirin", "href": "/medicine/aspirin"},
        {"kind": "Disease", "name": "Autism", "href": "/disease/autism"},
        {"kind": "Disease", "name": "Multiple sclerosis", "href": "/disease/multiple-sclerosis"},  # both meanings
        {"kind": "Disease", "name": "Mitral stenosis", "href": "/disease/mitral-stenosis"},
    ]}


def test_did_you_mean_gives_up_at_todays_time_limit(client):
    import threading
    stuck = threading.Event()
    with patch.object(api, "DID_YOU_MEAN_SECONDS", 0.05), \
            patch.object(one_search, "suggest_names", side_effect=lambda text: stuck.wait(5) and []):
        answer = client.get("/search/did-you-mean?q=asprin")
    stuck.set()
    assert answer.status_code == 200 and answer.json() == {"did_you_mean": []}


def test_did_you_mean_counts_against_the_cost_guard_and_refuses_long_text(client):
    with patch.object(one_search, "suggest_names", return_value=[]), \
            patch.object(api, "_count_visit", side_effect=api.HTTPException(status_code=429, detail=api.TOO_MANY)):
        assert client.get("/search/did-you-mean?q=asprin").status_code == 429
    with patch.object(one_search, "suggest_names", side_effect=AssertionError("asked")):
        assert client.get("/search/did-you-mean?q=" + "a" * 101).status_code == 400


def test_gemini_is_asked_through_translates_one_function_and_remembered():
    one_search.forget_everything()
    answer = {"candidates": [{"content": {"parts": [{"text": '["aspirin"]'}]}}]}
    with patch("moonlight.translate._models_to_try", return_value=["a-model"]), \
            patch("moonlight.translate._gemini_request", return_value=(200, answer)) as asked:
        assert one_search.suggest_names("asprin") == ["aspirin"]
        assert one_search.suggest_names("Asprin ") == ["aspirin"]
    assert asked.call_count == 1
    assert '"asprin"' in asked.call_args.args[2]["contents"][0]["parts"][0]["text"]  # typed words go in as quoted data
    one_search.forget_everything()


def test_search_with_nothing_typed_goes_to_the_home_page(client):  # SRCH1: it was an empty page
    answer = client.get("/search", follow_redirects=False)
    assert answer.status_code == 302 and answer.headers["location"] == "/"


def test_safety_line_header_footer_and_noindex_on_every_answer_page(client):
    parts = disease_page.live_parts()
    for address in ("/search?q=insulin", "/search?q=asprin", "/search?q=MS", "/search?q=insulin&all=medicines"):
        answer = client.get(address)
        assert answer.status_code == 200, address
        page = answer.text
        assert SAFETY in text_of(page), address
        # HP-1 (MAIN 8): the header is every page's one header, drawn by site_chrome.py.
        banner = parts["safety"].replace(
            '<aside class="safety-band">', '<aside class="safety-band" data-nosnippet>', 1)
        assert site_chrome.header() in page and banner in page, address
        assert site_chrome.footer(**api._index_extras()) in page, address  # HP-1: the one footer
        assert '<meta name="robots" content="noindex">' in page, address
        assert answer.headers["x-robots-tag"] == "noindex", address
        assert 'rel="canonical"' not in page, address


def test_works_with_scripts_off(client):
    page = client.get("/search?q=insulin").text
    assert '<form class="ix-form" method="get" action="/search" role="search">' in page
    assert '<input id="ix-q" name="q" type="search" maxlength="100" value="insulin">' in page
    # Every row and "All N" is a plain link in the HTML.
    assert page.count('<a class="os-row" href="/') == 5  # three diseases, two medicines
    # A page with rows asks the side lane nothing: "Did you mean" is for the nothing-found page (rule 7).
    assert 'id="os-dym"' not in page and 'id="os-dym"' not in client.get("/search?q=autism").text


def test_typed_text_is_escaped(client):
    page = client.get("/search", params={"q": '<script>alert(1)</script>"x'}).text
    assert "<script>alert(1)" not in page
    assert "&lt;script&gt;alert(1)" in page


def test_search_is_in_no_sitemap_and_robots_is_unchanged(client, monkeypatch):
    monkeypatch.setenv("SITEMAP_ENABLED", "1")
    assert "/search" not in client.get("/robots.txt").text.replace("/diseases/search", "")
    for script in ("build_sitemap.py",):
        assert '"/search"' not in (ROOT / "scripts" / script).read_text(encoding="utf-8")


# -------------------------------------------- DA8's 100 names, on a saved cut

def _saved_names() -> Names:
    data = json.loads(lzma.decompress((SAVED / "names_cut.json.xz").read_bytes()))
    entries = [Entry(e[0], e[1], e[2], e[3], listed=bool(e[4]), parents=tuple(e[5]), measurement=bool(e[6]))
               for e in data["entries"]]
    return Names(entries,
                 other_names={(k, i): names for k, i, names in data["other_names"]},
                 hidden_names={(k, i): names for k, i, names in data["hidden_names"]},
                 ids={extra: (k, i) for extra, k, i in data["ids"]},
                 short_forms={short: (k, i) for short, k, i in data["short_forms"]})


DA8_ROWS = list(csv.DictReader((SAVED / "da8_first_rows.csv").open(encoding="utf-8"))) \
    if (SAVED / "da8_first_rows.csv").is_file() else []


@pytest.fixture(scope="module")
def saved_names():
    return _saved_names()


def test_da8_has_100_names():
    assert len(DA8_ROWS) == 100
    assert [row["term"] for row in DA8_ROWS] == [
        row["term"] for row in csv.DictReader((ROOT / "fixtures" / "search_da8.csv").open(encoding="utf-8"))]


@pytest.mark.parametrize("row", DA8_ROWS, ids=[row["term"] for row in DA8_ROWS])
def test_da8_first_row(row, saved_names):
    """The first row /search gives for each DA8 name is the row saved for it, and
    "right" in the file is true exactly when that row is a page DA8 accepts."""
    first = saved_names.search(row["term"]).first
    got = first.entry.id if first else ""
    assert got == row["first_id"]
    assert (first.entry.name if first else "") == row["first_name"]
    assert (first.entry.kind if first else "") == row["first_kind"]
    accepted = set(filter(None, row["accepted_ids"].split(" ")))
    assert row["right"] == ("Y" if got in accepted else "N")
    if row["right"] == "N":
        assert row["why_wrong"].strip(), "a name still wrong must say why"


def test_da8_count_of_right_first_rows():
    right = sum(1 for row in DA8_ROWS if row["right"] == "Y")
    assert right == int((SAVED / "da8_right_count.txt").read_text().strip())


# ------------------------------------- DA16's 40 names, on the same saved cut

DA16_ROWS = list(csv.DictReader((SAVED / "da16_first_rows.csv").open(encoding="utf-8"))) \
    if (SAVED / "da16_first_rows.csv").is_file() else []


def test_da16_has_30_medicines_and_10_proteins():
    assert [(row["term"], row["type"]) for row in DA16_ROWS] == [
        (row["term"], row["type"]) for row in csv.DictReader((SAVED / "da16_names.csv").open(encoding="utf-8"))]
    assert [row["type"] for row in DA16_ROWS].count("medicine") == 30
    assert [row["type"] for row in DA16_ROWS].count("protein") == 10


@pytest.mark.parametrize("row", DA16_ROWS, ids=[row["term"] for row in DA16_ROWS])
def test_da16_first_row(row, saved_names):
    """The first row /search gives for each DA16 name is the row saved for it. A medicine is
    right when that row is a medicine page found by its whole name. Proteins have no pages yet:
    what opens first is recorded and nothing is counted."""
    found = saved_names.search(row["term"])
    first = found.first
    assert (first.entry.id if first else "") == row["first_id"]
    assert (first.entry.name if first else "") == row["first_name"]
    assert (first.entry.kind if first else "") == row["first_kind"]
    if row["type"] == "medicine":
        assert row["right"] == ("Y" if found.exact and first.entry.kind == "medicine" else "N")
        if row["right"] == "N":
            assert row["why_wrong"].strip(), "a name still wrong must say why"
    else:
        assert row["right"] == "" and (first is None or first.entry.kind != "protein")


def test_da16_count_of_right_medicines():
    right = sum(1 for row in DA16_ROWS if row["right"] == "Y")
    assert right == int((SAVED / "da16_right_count.txt").read_text().strip()) == 27


def _anchors(html):
    """Every <a> in the HTML: (opening tag, inside), with scripts left out."""
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S)
    return re.findall(r"(<a\b[^>]*>)(.*?)</a>", html, flags=re.S)


def test_nothing_found_page_has_no_link_without_a_name(client):
    """AF2: axe link-name. No <a> without text or aria-label, scripts on or off.
    The page is the same HTML either way; the script only adds links that carry text."""
    for q in ("p53", "asprin"):
        page = client.get("/search?q=" + q).text
        links = _anchors(page)
        assert links
        for tag, inside in links:
            visible = re.sub(r"<svg\b.*?</svg>", "", re.sub(r"<[^>]+>", "", inside), flags=re.S).strip()
            assert visible or re.search(r'aria-label="[^"]+"', tag), tag
    script = one_search._SCRIPT
    assert "textContent = one.name" in script and "textContent = one.kind" in script


def test_did_you_mean_never_offers_a_page_with_no_name():
    names = Names([Entry("disease", "X_1", "blank-one", "  "), Entry("disease", "X_2", "tp53-thing", "TP53 thing")])
    with patch.object(one_search, "suggest_names", return_value=["  ", "TP53 thing"]):
        got = one_search.did_you_mean(names, "p53")
    assert [one_search_row["name"] for one_search_row in got] == ["TP53 thing"]
    assert "!one.name.trim()" in one_search._SCRIPT  # the script draws no link without its text
