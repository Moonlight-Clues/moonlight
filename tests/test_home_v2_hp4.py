"""Tickets HP-4 and HP-5. Home as design A (HP1 study, step 3 A and step 6), behind HOME_V2_ENABLED.

EXAMPLE (each line below is a test; saved files only, no network):
- Off: the home page is byte for byte today's page, and /diseases and /medicines keep their own boxes.
- On: the heading, the line under it, the box's label, its placeholder, the button, "Or browse, A to Z",
  the rows, the three trust lines and the page title are H1 to H13 as written, with H10 "Each card names
  its source." While PROTEIN_PAGES_ENABLED is off, H1, H2, H4, H9 and H13 leave out proteins.
- On: the box is a plain form that sends q to /search, and the page's script does not catch it.
- On: each row prints its count from the file it links to (3 diseases, 2 medicines here), and a list that is
  not there has no row.
- On: no Quick start chip, no "Browse diseases, A to Z" line, no "Explore" button; the safety line, "New here?
  How to use Moonlight." and the footer stay.
- HP-5, on: /diseases, /diseases/<letter>, /medicines and /medicines/<letter> have no search box of their own
  and no link to their own search.
"""

import pathlib
import re

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_index, home_page, medicine_page, protein_shape, site_chrome

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "web" / "index.html"
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")

DISEASES = disease_index.Index([
    {"slug": "asthma", "name": "Asthma", "also_called": []},
    {"slug": "acne", "name": "Acne", "also_called": []},
    {"slug": "gout", "name": "Gout", "also_called": []},
], "26.09")
MEDICINES = disease_index.Index([
    {"slug": "aspirin", "name": "Aspirin", "also_called": []},
    {"slug": "metformin", "name": "Metformin", "also_called": []},
], "26.09")


@pytest.fixture
def site(monkeypatch):
    """A client, with the two switches set as asked. Proteins off unless asked."""
    monkeypatch.setattr(api, "_index", DISEASES)
    monkeypatch.setattr(api, "_medicine_index", MEDICINES)
    monkeypatch.setenv(api.MEDICINE_PAGES_SETTING, "1")
    monkeypatch.delenv(protein_shape.SETTING, raising=False)

    def make(home_v2: bool, proteins: bool = False) -> TestClient:
        if home_v2:
            monkeypatch.setenv(api.HOME_V2_SETTING, "1")
        else:
            monkeypatch.delenv(api.HOME_V2_SETTING, raising=False)
        if proteins:
            monkeypatch.setenv(protein_shape.SETTING, "1")
        else:
            monkeypatch.delenv(protein_shape.SETTING, raising=False)
        api.forget_answers()
        return TestClient(api.app, follow_redirects=False)
    yield make
    api.forget_answers()


def _today(origin: str = "http://testserver") -> str:
    # HP-1 (MAIN 8): today's home carries the one header and the one footer, with the footer's facts.
    page = site_chrome.with_home_chrome(api._with_og_title(PAGE.read_text(encoding="utf-8"), api._og_title("")),
                                        **api._index_extras())
    return api._with_canonical(page, origin, "")


def _text(html: str) -> str:
    """The words a reader sees in a piece of HTML, spaces made single."""
    return " ".join(re.sub(r"<[^>]+>", " ", html).split()).replace(" .", ".")


def _home_section(page: str) -> str:
    start = page.index('<section id="home"')
    return page[start:page.index("</section>", start)]


# ------------------------------------------------------------------ off

def test_off_the_home_page_is_byte_for_byte_today(site, monkeypatch):
    monkeypatch.delenv(api.MEDICINE_PAGES_SETTING, raising=False)
    assert site(False).get("/").text == _today()


def test_off_with_medicine_pages_on_the_home_page_is_what_it_was(site):
    assert site(False).get("/").text == api._with_medicine_link(_today())


def test_off_the_index_pages_keep_their_own_boxes(site):
    client = site(False)
    for address in ("/diseases", "/diseases/a", "/medicines", "/medicines/a"):
        page = client.get(address).text
        assert 'class="ix-form"' in page, address
    assert disease_index.X7 in client.get("/diseases").text


# ------------------------------------------------------------------ on: the words

def test_on_the_words_are_h1_to_h13_without_proteins(site):
    page = site(True).get("/").text
    home = _home_section(page)
    assert '<p class="tagline">An open-source explorer of diseases and medicines, built from public research data.</p>' in page  # H1
    assert "<h1>Look up a disease or a medicine.</h1>" in home                                           # H2
    assert "<p>Type a name to begin. Research clues, not treatment recommendations.</p>" in home         # H3
    assert '<label for="disease-search" class="fine muted">Search diseases and medicines</label>' in home  # H4
    assert 'placeholder="Type a name"' in home                                                          # H5
    assert '<button class="btn" type="submit">Search</button>' in home                                  # H6
    assert ">Or browse, A to Z</h2>" in home                                                            # H8
    rows = re.findall(r'<li><a class="home-row" href="([^"]+)">(.*?)</a></li>', home)
    assert [(href, _text(words)) for href, words in rows] == [                                          # H9
        ("/diseases", "Diseases · 3 pages · A to Z"),
        ("/medicines", "Medicines · 2 pages · A to Z"),
    ]
    trust = [_text(line) for line in re.findall(r"<li>(.*?)</li>", home[home.index('class="home-trust"'):])]
    assert trust == [
        "Each card names its source.",                                                                  # H10
        "Every change made by hand is listed: Corrections.",                                            # H11
        "The code is open for anyone to read: GitHub.",                                                 # H12
    ]
    assert '<a href="/corrections">Corrections</a>' in home
    assert '<a href="https://github.com/Moonlight-Clues/moonlight">GitHub</a>' in home
    assert page.count("<title>Moonlight: look up a disease or a medicine</title>") == 1                 # H13
    assert "<title>Moonlight</title>" not in page
    assert "protein" not in _text(home).lower()
    assert "Protein" not in page.split("</header>")[0].split("<body>")[1]


def test_on_with_protein_pages_on_the_words_name_proteins(site):
    page = site(True, proteins=True).get("/").text
    home = _home_section(page)
    assert '<p class="tagline">An open-source explorer of diseases, medicines and proteins, built from public research data.</p>' in page
    assert "<h1>Look up a disease, a medicine or a protein.</h1>" in home
    assert ">Search diseases, medicines and proteins</label>" in home
    assert "<title>Moonlight: look up a disease, a medicine or a protein</title>" in page


def test_a_proteins_row_prints_its_count_when_there_is_a_list():
    rows = home_page.rows(diseases=3, medicines=None, proteins=5)
    assert rows == [("Diseases", 3, "/diseases"), ("Proteins", 5, "/proteins")]
    assert home_page.rows(diseases=1, medicines=None, proteins=None) == [("Diseases", 1, "/diseases")]
    assert "Diseases · 1 page · A to Z" in _text(home_page.section(home_page.rows(1, None, None), proteins=False))


def test_on_the_counts_come_from_the_files_and_a_missing_list_has_no_row(site, monkeypatch):
    big = disease_index.Index([{"slug": f"d{i}", "name": f"Disease {i}", "also_called": []} for i in range(3273)],
                              "26.09")
    monkeypatch.setattr(api, "_index", big)
    monkeypatch.setattr(api, "_medicine_index", None)
    home = _home_section(site(True).get("/").text)
    assert "Diseases · 3,273 pages · A to Z" in _text(home)
    assert 'href="/medicines"' not in home


def test_on_with_medicine_pages_off_there_is_no_medicines_row(site, monkeypatch):
    client = site(True)
    monkeypatch.delenv(api.MEDICINE_PAGES_SETTING, raising=False)
    home = _home_section(client.get("/").text)
    assert 'href="/medicines"' not in home and 'href="/diseases"' in home


# ------------------------------------------------------------------ on: the box

def test_on_the_box_sends_q_to_search(site):
    home = _home_section(site(True).get("/").text)
    form = re.search(r"<form [^>]*>", home).group(0)
    assert 'method="get"' in form and 'action="/search"' in form and "data-one-search" in form
    assert re.search(r'<input id="disease-search" name="q" type="search" maxlength="100"', home)


def test_on_the_pages_script_lets_the_box_go_to_search(site):
    page = site(True).get("/").text
    handler = page[page.index('byId("search-form").addEventListener("submit"'):]
    first_lines = handler.split("\n")[1:3]
    assert 'if (event.currentTarget.hasAttribute("data-one-search")) return;' in first_lines[0]
    assert "event.preventDefault();" in first_lines[1]


def test_on_what_leaves_and_what_stays(site):
    page = site(True).get("/").text
    home = _home_section(page)
    for gone in ("Quick start", "data-disease-id", "Browse diseases, A to Z", "Browse medicines, A to Z",
                 ">Explore<", "Explore open research", "Type a disease name", "Search by disease name"):
        assert gone not in home, gone
    assert page.count(SAFETY) >= 1
    assert '<p class="guide-line">New here? <a href="#guide" data-guide>How to use Moonlight.</a></p>' in home
    footer = lambda text: text[text.index('<footer class="site-footer"'):text.index("</footer>")]
    assert footer(page) == footer(_today())


def test_on_the_rest_of_the_page_is_untouched(site):
    """Only the title, the tagline, the home section, the small style block and the one script line change."""
    on, off = site(True).get("/").text, _today()
    assert on[on.index('<section id="results"'):on.index('byId("search-form")')] == \
        off[off.index('<section id="results"'):off.index('byId("search-form")')]


def test_every_link_on_the_new_home_is_44_px_tall(site):
    page = site(True).get("/").text
    css = page[page.index('<style id="home-v2">'):]
    assert ".home-row{" in css and "min-height:44px" in css.split(".home-row{")[1].split("}")[0]
    assert ".home-trust a{" in css and "min-height:44px" in css.split(".home-trust a{")[1].split("}")[0]
    assert "min-height:44px" in css.split("#home .guide-line a{")[1].split("}")[0]  # the kept guide line too


def test_if_the_page_file_changes_shape_v2_never_serves_half_a_page():
    assert home_page.render("<html>not the page</html>", [], proteins=False) == "<html>not the page</html>"


# ------------------------------------------------------------------ HP-5

def test_on_the_index_pages_keep_their_boxes_but_drop_the_link_to_their_own_search(site):
    """REFRESH1 (MAIN 14): the box is on every index page; the link to the list's own search goes."""
    client = site(True)
    for address in ("/diseases", "/diseases/a", "/medicines", "/medicines/a"):
        page = client.get(address).text
        assert 'class="ix-form"' in page, address
        assert 'href="/diseases/search"' not in page and 'href="/medicines/search"' not in page, address


def test_on_the_index_pages_are_otherwise_what_they_were(site):
    on = site(True).get("/diseases").text
    off = site(False).get("/diseases").text
    assert off == on  # REFRESH1: the box stays on
    # Its link "Or search every disease by name" goes home, to the one search, so it stays.
    assert f'<p class="ix-search"><a href="/">{disease_index.X7}</a></p>' in on


def test_the_index_search_page_still_answers_old_links(site):
    assert site(True).get("/diseases/search?q=gout").status_code == 200
