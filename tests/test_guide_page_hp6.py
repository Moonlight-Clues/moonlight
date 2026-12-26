"""Ticket HP-6. The guide at its own address, /guide, behind GUIDE_PAGE_ENABLED.

The outline is step 4 of the HP1 study (MAIN 8, 5 Dec): one short part for each
kind of page, today's guide text kept where the outline keeps it, and H21
("How to read this page") on each kind of page, landing on its own part.
The protein part shows only with PROTEIN_PAGES_ENABLED on. /?guide=1 goes to
/guide when the switch is on. The safety line is word for word.

No network: the guide is drawn from web/index.html and Moonlight's own files.
The medicine pages come from the same small built site MED3's tests use.
"""

import pathlib
import re
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, disease_page, fetch, guide_page, medicine_page, ot_copy, trials, version  # noqa: E402

from test_api import guide_of, plain  # noqa: E402
import chrome  # noqa: E402  (ticket CHROME1: tests/chrome.py)
FACTS_26_09 = pathlib.Path(__file__).resolve().parent / "fixtures" / "medicine_facts_26_09.json"  # OT2: the facts of the 26.09 proof cut

ROOT = helper.ROOT
P4 = helper.P4
MP2 = helper.load_script("build_medicines")
ON = "GUIDE_PAGE_ENABLED"
MEDICINES_ON = "MEDICINE_PAGES_ENABLED"
PROTEINS_ON = "PROTEIN_PAGES_ENABLED"

SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
H21 = "How to read this page"
HOME = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
TODAY_GUIDE = guide_of(HOME)

pytestmark = helper.MARKS  # the real hand lists, as MED3's tests: Sildenafil's first-approved year is read


def _off(monkeypatch, *names):
    for name in names:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    _off(monkeypatch, ON, MEDICINES_ON, PROTEINS_ON)
    return TestClient(api.app, follow_redirects=False)


def parts(page):
    """The ids of the guide's parts, in page order."""
    return re.findall(r'<section id="([a-z-]+)" class="gp-part[^"]*"', page)


# ------------------------------------------------------------------ the switch

def test_off_guide_is_the_plain_404_and_home_is_the_file(client):
    assert client.get("/guide").status_code == 404
    home = client.get("/?guide=1")
    assert home.status_code == 200
    assert '<a href="#guide" data-guide>How to use Moonlight.</a>' in home.text
    assert "/guide" not in re.sub(r'href="#guide[^"]*"', "", home.text).replace("guide=1", "")


@pytest.mark.parametrize("value", ["1", "true", "on", "yes", " ON "])
def test_on_values(client, monkeypatch, value):
    monkeypatch.setenv(ON, value)
    assert client.get("/guide").status_code == 200


def test_on_old_guide_address_goes_to_the_guide(client, monkeypatch):
    monkeypatch.setenv(ON, "1")
    answer = client.get("/?guide=1")
    assert answer.status_code == 302  # not for good: the switch can go off again
    assert answer.headers["location"] == "/guide"
    assert client.get("/").status_code == 200  # home itself is not moved
    assert client.get("/?guide=0").status_code == 200


def test_on_home_links_go_to_the_guide_page(client, monkeypatch):
    monkeypatch.setenv(ON, "1")
    home = client.get("/").text
    # "New here? How to use Moonlight." is kept word for word; only where it goes changes.
    assert '<p class="guide-line">New here? <a href="/guide">How to use Moonlight.</a></p>' in home
    assert f'<p class="card-help"><a href="/guide#disease-page">{H21}</a></p>' in home
    assert 'href="#guide" data-guide' not in home and 'href="#guide-card" data-guide' not in home


# ------------------------------------------------------------------ the page

def test_the_page_has_the_frame_of_every_server_page(client, monkeypatch):
    monkeypatch.setenv(ON, "1")
    answer = client.get("/guide")
    page = answer.text
    assert plain(page).count(SAFETY) == 1  # the strip, word for word
    assert '<header class="site-header">' in page and '<footer class="site-footer">' in page
    assert '<link rel="canonical" href="https://moonlightclues.com/guide">' in page
    assert page.count("<h1") == 1
    assert "<title>How to use Moonlight | Moonlight</title>" in page
    assert answer.headers["Cache-Control"] == disease_page.CACHE_CONTROL
    assert "<script>" not in page.split("<!-- Counting visits with Umami.")[0].split("</head>")[1]  # no page script
    main = page[page.index("<main"):page.index("</main>")]
    assert "data-guide" not in main and "Back to search" not in main  # today's in-page buttons have no place here


def test_parts_in_the_outline_order_without_medicine_or_protein_pages():
    page = guide_page.render()
    assert parts(page) == ["idea", "finding", "tabs", "disease-page", "limits", "missing",
                           "typed", "what-changed", "corrections", "sources", "contact"]  # GUIDE1 (MAIN 17, 26 Dec 2026)


def test_parts_with_medicine_pages_on():
    page = guide_page.render(medicines_on=True)
    assert parts(page) == ["idea", "kinds", "finding", "tabs", "disease-page", "medicine-page", "limits",
                           "missing", "typed", "what-changed", "corrections", "sources", "contact"]  # GUIDE1 (MAIN 17, 26 Dec 2026)


def test_protein_part_only_with_protein_pages_on(client, monkeypatch):
    monkeypatch.setenv(ON, "1")
    assert "protein-page" not in client.get("/guide").text
    monkeypatch.setenv(PROTEINS_ON, "1")
    monkeypatch.setenv(MEDICINES_ON, "1")
    page = client.get("/guide").text
    assert parts(page) == ["idea", "kinds", "finding", "tabs", "disease-page", "medicine-page", "protein-page",
                           "limits", "missing", "typed", "what-changed", "corrections", "sources",
                           "contact"]  # GUIDE1 (MAIN 17, 26 Dec 2026)
    words = plain(page)
    assert "Up or down is not good or bad." in words
    assert "The picture is a computer prediction." in words


def test_each_part_has_one_heading_named_by_the_outline():
    page = guide_page.render(medicines_on=True, proteins_on=True)
    titles = re.findall(r'<section id="[a-z-]+" class="gp-part[^"]*"[^>]*>\s*'
                        r'(?:<details [^>]*><summary><i [^>]*></i>)?<h2[^>]*>(.*?)</h2>', page)  # GUIDE1 (MAIN 17, 26 Dec 2026): Sources is a fold
    assert [plain(t) for t in titles] == [
        "A medicine for one disease may act on a protein linked to another.",  # kept
        "Three kinds of page", "Finding a page",
        "The three tabs",  # kept
        "Reading a disease page", "Reading a medicine page", "Reading a protein page",
        "What Moonlight can and cannot tell you",  # kept
        "Why a name may be missing", "What Moonlight does with what you type", "What changed", "Changes made by hand",
        "Sources",  # GUIDE1 (MAIN 17, 26 Dec 2026)
        "Doctor, pharmacist or researcher?",  # kept
    ]


# ------------------------------------------------- today's words, where kept

def _kept_block(pattern):
    return re.search(pattern, TODAY_GUIDE, re.S).group(0)


@pytest.mark.parametrize("pattern", [
    r'<div class="eyebrow">How to use Moonlight</div>\s*<h1>How to read what Moonlight finds\.</h1>',
    r'<div class="chain">.*?</div>\s*</section>',  # part 1, the idea
    r'<div class="tab-notes">.*?</div>\s*</div>\s*</section>',  # part 4
    r'<p class="guide-sub">A real clue\. Match the gold letters\.</p>',  # part 5
    r'<ul class="key">.*?</ul>',
    r'<div class="guide-recruiting".*?</div>\s*</div>\s*</div>',
    r'<p class="guide-trial-line">Recruiting now.*?</p>',
    r'<div class="guide-trial">.*?</div>',
    r'<div class="pair">.*?</ul></div>\s*</div>',  # part 8
    r'<section class="idea strip".*?<p class="contact">.*?</p>',  # part 12
])
def test_kept_parts_are_todays_markup_word_for_word(pattern):
    block = _kept_block(pattern)
    page = guide_page.render(medicines_on=True, proteins_on=True)
    assert plain(block) in plain(page)


def test_every_kept_sentence_of_todays_guide_is_on_the_page_except_what_the_outline_takes_out():
    page = plain(guide_page.render())
    taken_out = {
        # "Three steps" leaves: it becomes two lines in part 3 (outline, "What leaves the guide").
        "Three steps", "Type a disease", "Not sure? Moonlight asks “Did you mean?”", "Pick the one you mean",
        "Open a tab", "Three lists of medicines.",
        # Part 9 replaces the one "Missing a medicine?" line.
        "Missing a medicine? It may be withdrawn somewhere, or not recorded yet.",
        # Only the guide inside the home file needs these: the page is its own address now.
        "Back to search", "Type a disease. See the medicines that act on its proteins.",
        # AF3 F: Sources is the one place that names data sources; Words is rewritten (G).
        "Where the facts come from", "Facts.", "Open Targets Platform, an open research database.", "Trials.",
        "ClinicalTrials.gov, the US public register of clinical studies.", "Words.",
        "What you type is sent to Gemini, so type no names or private details.", "Protein descriptions.",
        "Written by UniProt, read through Open Targets. CC BY 4.0.",
        "Recruiting now.",  # AF3 (MAIN 8): its row is not moved anywhere; the tab says it
        "Trials the registry lists as recruiting or by invitation only. Not every trial is listed, and this is "
        "not advice to join one.",
        "8 records in the database",  # GUIDE1 v2 (MAIN 17, 26 Dec 2026): the card has the live page's 5
        # Part 5's heading is the outline's; today's becomes the heading of the card inside it, kept.
    }
    sentences = [plain(s) for s in re.findall(r">([^<>]+)<", TODAY_GUIDE) if plain(s)]
    missing = [s for s in sentences if s not in page and s not in taken_out and len(s) > 1]
    assert missing == []


def test_the_card_still_names_why_the_gene_is_linked_without_a_script():
    page = guide_page.render()
    line = re.search(r'<p class="protein-evidence"[^>]*>(.*?)</p>', page).group(1)
    assert plain(line).startswith("Linked to this disease by: inherited gene changes, found together in "
                                  "research papers.")


def test_visits_and_reports_rows_are_todays_words():  # AF3 F: what is kept of "Where the facts come from"
    part = re.search(r'<section id="typed".*?</section>', guide_page.render(), re.S).group(0)
    for name in ("Visits", "Reports"):
        row = re.search(rf'<li><div><b>{name}\.</b>.*?</li>', TODAY_GUIDE, re.S).group(0)
        assert row in part


# ------------------------------------------------------------ Sources (MAIN 8)

def source_rows(page):
    part = re.search(r'<section id="sources".*?</section>', page, re.S).group(0)
    return re.findall(r'<li><b>(.*?)</b> <span class="gp-what">(.*?)</span><small>(.*?)</small></li>', part)


def source_text(credit):
    """SRC2: a Sources credit as a reader reads it. A licence name's no-break spaces and non-breaking
    hyphen (U+00A0, U+2011) are read as a space and a hyphen."""
    return plain(credit).replace("\u00a0", " ").replace("\u2011", "-")


def test_sources_rows_are_name_descriptor_and_small_type_with_main_8s_descriptors():
    rows = source_rows(guide_page.render(medicines_on=True, proteins_on=True))
    assert [(name, what) for name, what, _ in rows] == [
        ("Open Targets", "Diseases, medicines, proteins, links"),
        ("ClinicalTrials.gov", "Trials and recruiting status"),
        ("ChEMBL", "Molecule structures for drawings"),
        ("UniProt", "What each protein does"),
        ("HGNC", "Protein symbols and names"),
        ("AlphaFold", "Predicted protein shapes"),
        ("Reactome", "The pathways each protein takes part in"),  # SRC4 (MAIN 18, 26 Dec 2026)
        ("gnomAD", "How often a gene is found switched off in people"),
        ("FDA", "Approvals and boxed warnings, United States"),  # SRC2: one row per regulator
        ("EMA", "Approvals, European Union"),
        ("PMDA", "Approvals, Japan"),
    ]


def test_alphafold_and_hgnc_only_with_protein_pages_on():  # AF3: HGNC has its row, CC0 1.0 (SRC2)
    names = [name for name, _, _ in source_rows(guide_page.render())]
    assert "AlphaFold" not in names and "HGNC" not in names
    rows = {name: source_text(credit) for name, _, credit in source_rows(guide_page.render(proteins_on=True))}
    assert rows["HGNC"].rstrip(".") == "CC0 1.0"


def test_sources_credits_are_the_existing_credit_lines():
    rows = {name: source_text(credit) for name, _, credit in source_rows(guide_page.render(proteins_on=True))}
    assert rows["Open Targets"] == "CC0 1.0."
    assert drawings_credit() in rows["ChEMBL"]
    assert "Written by UniProt, read through Open Targets." in rows["UniProt"] and "CC BY 4.0" in rows["UniProt"]
    assert alphafold_credit() in rows["AlphaFold"]
    assert "Source: European Medicines Agency." in rows["EMA"]  # SRC2: one row per regulator
    assert "Public Data License 1.0" in rows["PMDA"]
    assert "Source: National Library of Medicine." in rows["FDA"]
    assert "licen" not in rows["ClinicalTrials.gov"].lower()  # not read yet: no licence is claimed


def test_sources_never_suggest_endorsement_and_carry_no_logo():
    part = re.search(r'<section id="sources".*?</section>', guide_page.render(proteins_on=True), re.S).group(0)
    words = plain(part).lower()
    for word in ("partner", "endorse", "approved by", "checked by", "verified", "with the support", "in collaboration"):
        assert word not in words
    assert "<img" not in part and "<svg" not in part


def drawings_credit():
    from moonlight import drawings
    return drawings.WORDS["credit"]["text"]


def alphafold_credit():
    import json
    words = json.loads((ROOT / "moonlight" / "protein_shape_words.json").read_text(encoding="utf-8"))["words"]
    return next(w["text"] for w in words if w["key"] == "credit")


def test_the_disease_part_names_the_three_folded_boxes_by_their_own_titles():
    words = plain(guide_page.render())
    for title in (disease_page.WIDER_TITLE, disease_page.NO_REGULATOR_TITLE, disease_page.WRONG_TITLE):
        assert title in words


def test_the_medicine_part_uses_the_signed_words_and_a_real_record():
    page = guide_page.render(medicines_on=True)
    part = re.search(r'<section id="medicine-page".*?</section>', page, re.S).group(0)
    words = plain(part)
    assert medicine_page.PROTEIN_MEDICINE in words  # signed, 4 Dec
    assert "First approved: 1998 (US)" in words  # Sildenafil's row in approval_years.json
    assert 'class="mol-svg"' in part  # DR1's drawing of Sildenafil, still
    assert "<button" not in part and "<a " not in part  # a still: nothing to tap


def test_no_new_part_is_longer_than_the_disease_part():
    page = guide_page.render(medicines_on=True, proteins_on=True)
    length = {name: len(plain(re.search(rf'<section id="{name}" class="gp-part[^"]*".*?</section>\s*(?=<section id|</div>)',
                                          page, re.S).group(0)))
              for name in ("kinds", "finding", "disease-page", "medicine-page", "protein-page", "missing",
                           "corrections")}
    assert all(length[name] <= length["disease-page"] for name in length)


def test_a_to_z_links_only_where_the_list_exists():
    off = guide_page.render()
    assert 'href="/diseases"' in off and 'href="/medicines"' not in off
    on = guide_page.render(medicines_on=True)
    assert 'href="/medicines"' in on
    assert 'href="/proteins"' not in on  # AF3: Proteins only when protein pages are on
    assert 'href="/proteins"' in guide_page.render(medicines_on=True, proteins_on=True)


def test_corrections_part_links_to_corrections():
    part = re.search(r'<section id="corrections".*?</section>', guide_page.render(), re.S).group(0)
    assert '<a href="/corrections">Corrections</a>' in part


# ------------------------------------------------------- H21 on each kind of page

@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("hp6")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, clue_links=links)
    out = folder / "medicines.sqlite"
    MP2.build(pages, cut, out, log=lambda line: None, clue_links=links,
              facts=FACTS_26_09, addresses=MP2.DEFAULT_ADDRESSES)
    return {"cut": cut, "pages": pages, "medicines": out}


@pytest.fixture
def site(built, monkeypatch):
    monkeypatch.setenv(ot_copy.FILE_ENV, str(built["cut"]))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", P4.refuse_http)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(built["pages"]))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    medicines = medicine_page.Medicines.open(built["medicines"])
    monkeypatch.setattr(api, "_medicines", medicines)
    monkeypatch.setattr(api, "_medicine_index", medicine_page.index_of(medicines))
    monkeypatch.setenv(MEDICINES_ON, "1")
    _off(monkeypatch, ON, PROTEINS_ON)
    yield TestClient(api.app, follow_redirects=False)
    ot_copy.forget()
    api.forget_answers()


def _a_medicine(built, page):
    medicines = medicine_page.Medicines.open(built["medicines"])
    return next(r["slug"] for r in medicines._all("select slug, page from medicine") if r["page"] == page)


def _with_old_guide_chrome(page):
    """HP-1 (MAIN 8): with GUIDE_PAGE_ENABLED on, the one header's "Guide" goes to /guide and the one footer's
    "Sources" to /guide#sources, on every page. CHROME1: the chrome is checked to be tests/chrome.py's with exactly
    those two addresses, then taken out (the "before" page is compared without its chrome too, see _chrome_off)."""
    facts = chrome.check(page)
    assert (facts["guide"], facts["sources"]) == ("/guide", "/guide#sources")
    return chrome.without_chrome(page)


def _chrome_off(page):
    """The page with the switch off: its chrome is tests/chrome.py's with today's guide addresses, then taken out."""
    facts = chrome.check(page)
    assert (facts["guide"], facts["sources"]) == ("/?guide=1", "/?guide=1")
    return chrome.without_chrome(page)


def test_disease_page_off_is_byte_for_byte_and_on_says_h21(site, monkeypatch):
    before = _chrome_off(site.get("/disease/pulmonary-arterial-hypertension").text)
    assert '<a href="/?guide=1">How to read a card</a>' in before
    monkeypatch.setenv(ON, "1")
    after = site.get("/disease/pulmonary-arterial-hypertension").text
    after = _with_old_guide_chrome(after)  # HP-1 (MAIN 8)
    assert after == before.replace('<a href="/?guide=1">How to read a card</a>',
                                   f'<a href="/guide#disease-page">{H21}</a>')


def test_medicine_page_off_is_byte_for_byte_and_on_has_h21(site, built, monkeypatch):
    slug = _a_medicine(built, medicine_page.FULL)
    before = site.get(f"/medicine/{slug}").text
    assert "/guide" not in before
    before = _chrome_off(before)
    monkeypatch.setenv(ON, "1")
    after = _with_old_guide_chrome(site.get(f"/medicine/{slug}").text)  # HP-1 (MAIN 8)
    link = f'<p class="card-help" id="card-help"><a href="/guide#medicine-page">{H21}</a></p>'
    assert after.count(link) == 1
    assert after.replace(link, "") == before
    # Under the tabs, as on a disease page.
    assert after.index('id="tabs"') < after.index(link) < after.index('id="panel-approved"')


def test_short_medicine_page_has_h21(site, built, monkeypatch):
    medicines = medicine_page.Medicines.open(built["medicines"])
    short = [r["slug"] for r in medicines._all("select slug, page from medicine") if r["page"] == medicine_page.SHORT]
    if not short:
        pytest.skip("the small built site has no short page")
    before = site.get(f"/medicine/{short[0]}").text
    monkeypatch.setenv(ON, "1")
    after = site.get(f"/medicine/{short[0]}").text
    assert after.count(f'href="/guide#medicine-page">{H21}</a>') == 1
    assert len(after) > len(before)


def test_the_short_page_on_a_drawn_short_page():
    """Not dependent on the small site: the short page's own markup gets the link once."""
    # R2-MEDICINE: the short page's one action row (Print, Share, New search) follows its withdrawal lines.
    page = ('<section id="results" class="results"><div id="found"><div id="withdrawn"><p>x</p></div>'
            '<div class="page-actions top-actions"><a class="ghost-btn new-search" href="/">New search</a></div>'
            '</div></section>')
    out = guide_page.with_medicine_link(page)
    assert out.count(H21) == 1 and out.index('<p>x</p>') < out.index(H21) < out.index('class="page-actions')


def test_the_protein_link_for_protein_pages_lands_on_its_part():
    assert guide_page.protein_link() == f'<p class="card-help" id="card-help"><a href="/guide#protein-page">{H21}</a></p>'


def test_a_page_the_link_cannot_be_placed_on_is_left_alone():
    assert guide_page.with_disease_link("<p>no link here</p>") == "<p>no link here</p>"
    assert guide_page.with_medicine_link("<p>no tabs here</p>") == "<p>no tabs here</p>"


# ------------------------------------------------------------------ AF3

def _part(page, key):
    return re.search(rf'<section id="{key}".*?</section>', page, re.S).group(0)


def test_af3_the_guide_never_says_a_red_warning_means_a_doctor():
    for page in (guide_page.render(), guide_page.render(medicines_on=True, proteins_on=True)):
        words = plain(_part(page, "corrections"))
        assert "A red warning on a card means the database's entry looks like a mistake. " \
               "A person has read the official label, or a doctor has told us." in words
        assert not re.search(r"red warning[^.]*means a doctor", words)


def test_af3_the_three_kinds_sentence_and_every_name_links_to_its_list():
    page = guide_page.render(medicines_on=True, proteins_on=True)
    part = _part(page, "kinds")
    assert "Moonlight has pages for diseases, medicines and proteins. They hold the same facts, seen from three ends." \
        in plain(part)
    assert "a page for each" not in plain(part)
    for name, href in (("Medicines", "/medicines"), ("Proteins", "/proteins"), ("Diseases", "/diseases")):
        assert f'<a href="{href}">{name}</a>' in part
    assert "<span>Proteins</span>" not in part


def test_af3_finding_a_page_has_one_group_of_links_with_no_dot_at_either_end():
    page = guide_page.render(medicines_on=True, proteins_on=True)
    group = re.search(r'<span class="gp-az">(.*?)</span></span>', _part(page, "finding"), re.S).group(0)
    assert len(re.findall(r'class="gp-az-item"', group)) == 3
    assert plain(group) == "Diseases · Medicines · Proteins"
    first, *rest = re.split(r'(?=<span class="gp-az-item">)', group)[1:]
    assert "·" not in first and all("·" in item for item in rest)  # the dot is inside each item after the first
    assert re.findall(r'<a href="([^"]*)">', group) == ["/diseases", "/medicines", "/proteins"]
    assert "white-space:nowrap" in guide_page.GP_CSS and ".gp-az-item{display:inline-flex" in guide_page.GP_CSS


def test_af3_finding_a_page_lists_only_the_pages_that_exist():
    assert plain(_part(guide_page.render(), "finding")).count("·") == 0
    only_two = plain(_part(guide_page.render(medicines_on=True), "finding"))
    assert "Diseases · Medicines" in only_two and "Proteins" not in only_two


def test_af3_c_the_tabs_sentence_names_disease_and_medicine_pages_only():
    part = plain(_part(guide_page.render(medicines_on=True, proteins_on=True), "tabs"))
    assert "They mean the same on disease and medicine pages." in part
    assert "every kind of page" not in part


def test_af3_d_the_protein_part_says_which_diseases_and_drops_how_found():
    part = plain(_part(guide_page.render(proteins_on=True), "protein-page"))
    assert "The diseases whose own pages list it among their most linked proteins." in part
    assert "how each link was found" not in part


def test_af3_e_each_source_row_names_its_licence_once_in_the_signed_words():
    rows = {name: source_text(credit) for name, _, credit in source_rows(guide_page.render(proteins_on=True))}
    assert rows["ChEMBL"] == "Drawn by Moonlight from ChEMBL data (CC BY-SA 3.0)."
    assert rows["AlphaFold"] == "Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight."
    assert rows["UniProt"] == "Written by UniProt, read through Open Targets. CC BY 4.0."
    assert rows["HGNC"].rstrip(".") == "CC0 1.0"  # SRC2
    assert list(rows) == ["Open Targets", "ClinicalTrials.gov", "ChEMBL", "UniProt", "HGNC", "AlphaFold",
                          "Reactome", "gnomAD",  # SRC4
                          "FDA", "EMA", "PMDA"]  # SRC2
    for name in ("ChEMBL", "AlphaFold", "UniProt"):
        licence = "CC BY-SA 3.0" if name == "ChEMBL" else "CC BY 4.0"
        assert rows[name].count(licence) == 1, name


def test_af3_f_the_facts_rows_are_gone_recruiting_now_moved_and_a_new_part_follows_sources():
    page = guide_page.render(medicines_on=True, proteins_on=True)
    words = plain(page)
    assert "Where the facts come from" not in words
    for gone in ("Facts.", "Trials.", "Protein descriptions."):
        assert f"<b>{gone}</b>" not in page
    assert "the US public register of clinical studies" not in words
    assert "Trials the registry lists as recruiting or by invitation only" not in words  # not moved: removed
    assert "<b>Recruiting now.</b>" not in page
    trials = re.search(r'id="guide-trials-title">On the In trials tab</h3>.*?</section>', page, re.S).group(0)
    assert "Recruiting now lists trials looking for people today, newest first." in plain(trials)  # the kept line stays
    typed = _part(page, "typed")
    assert plain(re.search(r"<h2[^>]*>(.*?)</h2>", typed).group(1)) == "What Moonlight does with what you type"
    assert re.findall(r"<b>(.*?)</b>", typed) == ["Words.", "Visits.", "Reports."]
    assert page.index('id="typed"') < page.index('id="corrections"') < page.index('id="sources"')  # GUIDE1 (MAIN 17, 26 Dec 2026)


def test_af3_g_the_words_row_says_what_is_sent_to_gemini_and_what_to_type():
    typed = plain(_part(guide_page.render(), "typed"))
    assert "What you type may be sent to Gemini and to Open Targets to find names. So type no names or private details." in typed


def test_af3_g_only_the_search_paths_send_typed_text_to_gemini():
    """The code behind the Words row: typed text reaches Gemini only through translate.did_you_mean
    (the home search, /api/search) and one_search.did_you_mean (/search/did-you-mean). Explanations
    are handed records, never typed words."""
    import pathlib
    found = set()
    for path in sorted((ROOT / "moonlight").glob("*.py")):
        if "_ask_gemini(" in path.read_text(encoding="utf-8") and path.name not in ("explain.py", "translate.py"):
            found.add(path.name)
    assert found == {"one_search.py"}
    assert 'text' not in re.search(r"def _prompt\(.*?\)", (ROOT / "moonlight" / "explain.py").read_text(),
                                   re.S).group(0)


def test_af3_h_the_red_warning_line():
    test_af3_the_guide_never_says_a_red_warning_means_a_doctor()


def _sentences(page):
    main = re.search(r'<div id="guide".*?\n  </div>', page, re.S).group(0)
    main = re.sub(r'<div class="gp-med"[^>]*role="img".*?</ul></div>', " ", main, flags=re.S)  # the still of a real page
    main = re.sub(r"<(script|style)\b.*?</\1>", " ", main, flags=re.S)
    found = []
    for chunk in re.split(r"<[^>]+>", main):
        for sentence in re.split(r"(?<=[.!?])\s+", plain(chunk)):
            if len(sentence.split()) >= 4:
                found.append(sentence.strip())
    return found


def test_af3_no_sentence_on_the_guide_appears_twice():
    from collections import Counter
    for page in (guide_page.render(), guide_page.render(medicines_on=True, proteins_on=True)):
        twice = [s for s, n in Counter(_sentences(page)).items() if n > 1]
        assert twice == []


def test_af3_the_old_facts_descriptor_appears_nowhere():
    for page in (guide_page.render(), guide_page.render(medicines_on=True, proteins_on=True)):
        assert "Open Targets Platform, an open research database." not in plain(page)


def test_af3_the_kinds_sentence_follows_the_pages_the_site_has():
    two = guide_page.render(medicines_on=True)
    assert "Moonlight has pages for diseases and medicines. They hold the same facts, seen from two ends." \
        in plain(_part(two, "kinds"))
    assert "Proteins" not in plain(_part(two, "kinds"))
    for page in (guide_page.render(), guide_page.render(proteins_on=True)):  # no medicine pages: one kind, no section
        assert 'id="kinds"' not in page and "Three kinds of page" not in page
