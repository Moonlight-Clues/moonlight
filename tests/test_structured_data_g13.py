"""Ticket G13. JSON-LD (MedicalWebPage about a MedicalCondition) on /disease/<slug>,
behind STRUCTURED_DATA_ENABLED, off by default.

No network. The pages come from the same P6 build the disease-page tests use
(frozen 26.09 cut, frozen 30 Nov trials file).
"""

import json
import re

import pytest

from moonlight import api, disease_page
from test_disease_page_p6 import (HPAH, KEPT_SLUG, PAH, SLUGS, TODAY, built, get, site,  # noqa: F401
                                  strip_inert, text_of, element)
from test_disease_page_p6 import pytestmark  # noqa: F401  the same switches P6's pages need

BLOCK = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
SETTING = "STRUCTURED_DATA_ENABLED"
LISTED_SLUGS = ["pulmonary-arterial-hypertension", "rheumatoid-arthritis", "complement-3-glomerulopathy"]


def blocks(page):
    return BLOCK.findall(page)


def data_of(page):
    found = blocks(page)
    assert len(found) == 1
    return json.loads(found[0])


@pytest.fixture
def off(monkeypatch):
    monkeypatch.delenv(SETTING, raising=False)


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv(SETTING, "1")


# ------------------------------------------------------------ the shape

def test_the_shape_of_a_listed_page(site, on):
    r, page = get(site, "/disease/pulmonary-arterial-hypertension")
    assert r.status_code == 200
    canonical = "https://moonlightclues.com/disease/pulmonary-arterial-hypertension"
    data = data_of(page)
    assert data["@context"] == "https://schema.org"
    assert data["@type"] == "MedicalWebPage"
    assert data["url"] == canonical
    about = data["about"]
    assert about["@type"] == "MedicalCondition"
    assert about["name"] == "Pulmonary arterial hypertension" == text_of(element(page, "disease-title"))
    assert about["url"] == canonical
    assert about["alternateName"] and all(isinstance(n, str) and n for n in about["alternateName"])
    # Ticket SD1: the code is the disease's own id, prefix = coding system.
    disease_id = api._pages.by_slug("pulmonary-arterial-hypertension")["facts"]["disease"]["id"]
    assert about["code"] == {"@type": "MedicalCode", "codeValue": disease_id, "codingSystem": disease_id.split("_")[0]}
    # Only these keys, nowhere else.
    assert set(data) == {"@context", "@type", "url", "about"}
    assert set(about) == {"@type", "name", "url", "alternateName", "code"}


def test_alternate_names_are_the_also_called_list_on_the_page(site, on):
    r, page = get(site, "/disease/pulmonary-arterial-hypertension")
    names = data_of(page)["about"]["alternateName"]
    visible = text_of(element(page, "disease-also-called"))
    assert visible == "Also called: " + "; ".join(names)


def test_the_block_has_no_review_date_though_the_page_shows_one(site, on):
    # Ticket SD1 (Kashish, 4 Dec): lastReviewed is gone from the block.
    r, page = get(site, "/disease/rheumatoid-arthritis")
    assert "Trial details checked 30 November 2026." in text_of(element(page, "trials-checked-line"))
    assert "lastReviewed" not in data_of(page)
    assert "lastReviewed" not in blocks(page)[0]


def test_no_alternate_name_key_when_the_page_has_none_and_never_a_date(site, on, monkeypatch):
    base = api._pages.by_slug("pulmonary-arterial-hypertension")
    facts = json.loads(json.dumps(base["facts"]))
    facts["about_disease"]["also_called"] = []
    for key in ("being_studied", "more_in_trials", "new_in_trials"):
        facts[key] = []
    text = disease_page.structured_data(dict(base, facts=facts), "https://moonlightclues.com/x")
    data = json.loads(BLOCK.search(text).group(1))
    assert "alternateName" not in data["about"]
    assert "lastReviewed" not in data


def with_id(disease_id):
    base = api._pages.by_slug("pulmonary-arterial-hypertension")
    facts = json.loads(json.dumps(base["facts"]))
    facts["disease"]["id"] = disease_id
    text = disease_page.structured_data(dict(base, facts=facts), "https://moonlightclues.com/x")
    return json.loads(BLOCK.search(text).group(1))["about"]


def test_every_listed_page_has_the_code_of_its_own_id(site, on):
    for slug in LISTED_SLUGS:
        r, page = get(site, "/disease/" + slug)
        disease_id = api._pages.by_slug(slug)["facts"]["disease"]["id"]
        assert data_of(page)["about"]["code"] == {
            "@type": "MedicalCode", "codeValue": disease_id, "codingSystem": disease_id.split("_")[0]}


@pytest.mark.parametrize("disease_id,system", [("MONDO_0005301", "MONDO"), ("EFO_0000685", "EFO"),
                                               ("HP_0001297", "HP")])
def test_mondo_efo_and_hp_ids_get_a_code(site, disease_id, system):
    assert with_id(disease_id)["code"] == {"@type": "MedicalCode", "codeValue": disease_id, "codingSystem": system}


@pytest.mark.parametrize("disease_id", ["Orphanet_182090", "OTAR_0000018", "mondo_0005301", "MONDO0005301",
                                        "XMONDO_1", "MONDO", "", None, 5])
def test_any_other_id_gets_no_code_key(site, disease_id):
    assert "code" not in with_id(disease_id)


def test_the_block_holds_no_clue_no_points_no_medicine_and_no_claim(site, on):
    for slug in LISTED_SLUGS:
        r, page = get(site, "/disease/" + slug)
        block = blocks(page)[0].replace("https://moonlightclues.com", "")  # the site's own name has "clue" in it
        for word in ("clue", "score", "points", "treat", "cure", "therapy", "drug", "medicine", "trial",
                     "approved", "recommend", "effective", "Drug", "possibleTreatment"):
            assert word not in block, (slug, word)
        assert not re.search(r"\d+\.\d+", block), slug  # no score-like number


def test_nothing_in_the_block_that_the_page_does_not_say(site, on):
    r, page = get(site, "/disease/rheumatoid-arthritis")
    data = data_of(page)
    shown = text_of(strip_inert(page)) + " " + text_of(element(page, "trials-checked-line"))
    assert data["about"]["name"] in shown
    for name in data["about"].get("alternateName", []):
        assert name in shown
    # Ticket SD1: the code is a source fact the page does not print; it is the id the page is built from.
    assert data["about"]["code"]["codeValue"] == api._pages.by_slug("rheumatoid-arthritis")["facts"]["disease"]["id"]


def test_the_block_sits_in_the_head_and_text_cannot_end_it(site, on):
    r, page = get(site, "/disease/pulmonary-arterial-hypertension")
    head = page.split("</head>")[0]
    assert len(BLOCK.findall(head)) == 1
    block = BLOCK.search(page).group(1)
    assert "<" not in block and ">" not in block and "&" not in block
    hostile = dict(api._pages.by_slug("pulmonary-arterial-hypertension"))
    facts = json.loads(json.dumps(hostile["facts"]))
    facts["about_disease"]["also_called"] = ['</script><b>x</b> & "q"']
    text = disease_page.structured_data(dict(hostile, facts=facts), "https://moonlightclues.com/x")
    inner = BLOCK.search(text).group(1)
    assert "</script" not in inner and "<" not in inner
    assert json.loads(inner)["about"]["alternateName"] == ['</script><b>x</b> & "q"']


# ------------------------------------------------- kept-but-unlisted and others

def test_a_kept_but_unlisted_page_gets_nothing(site, on):
    r, page = get(site, "/disease/" + KEPT_SLUG)
    assert r.status_code == 200
    assert "ld+json" not in page and "schema.org" not in page


def test_the_other_answers_get_nothing(site, on):
    for url in ("/disease/not-a-real-disease-at-all", "/disease/pik3ca-related-overgrowth-spectrum",
                "/", "/corrections"):
        r, page = get(site, url)
        assert "ld+json" not in page, url


def test_every_tab_of_a_listed_page_has_the_one_block(site, on):
    for tab in ("approved", "trials", "clues"):
        r, page = get(site, f"/disease/pulmonary-arterial-hypertension?tab={tab}&order=az")
        assert len(blocks(page)) == 1, tab
        assert data_of(page)["url"].endswith("/disease/pulmonary-arterial-hypertension")


# ------------------------------------------------------------ the setting

def test_off_by_default_and_off_is_byte_identical(site, off):
    for slug in list(SLUGS.values()) + [KEPT_SLUG]:
        for query in ("", "?tab=trials", "?tab=approved&order=az"):
            url = f"/disease/{slug}{query}"
            r, page = get(site, url)
            assert r.status_code == 200
            row = api._pages.by_slug(slug)
            direct = disease_page.render(row, api._pages.record, tab=query_tab(query), order=query_order(query),
                                         recruiting=recruiting_for(row), fingerprint=api.version.FINGERPRINT,
                                         paper_url=api.version.PAPER_URL)
            assert page.encode() == direct.encode(), url
            assert "ld+json" not in page


def query_tab(query):
    found = re.search(r"tab=(\w+)", query)
    return found.group(1) if found else ""


def query_order(query):
    return "az" if "order=az" in query else ""


def recruiting_for(row):
    from moonlight import trials
    recruiting = api._recruiting(row["id"], api._trials)
    if recruiting is not None:
        recruiting = {**recruiting, "eu_register_url": trials.EU_REGISTER_URL}
    return recruiting


def test_turning_it_on_only_adds_the_one_block(site, monkeypatch):
    url = "/disease/pulmonary-arterial-hypertension"
    monkeypatch.delenv(SETTING, raising=False)
    plain = get(site, url)[1]
    monkeypatch.setenv(SETTING, "on")
    with_block = get(site, url)[1]
    assert with_block != plain
    block = BLOCK.search(with_block).group(0)
    assert with_block.replace(block + "\n", "", 1) == plain  # the one block, on its own line, and nothing else


@pytest.mark.parametrize("value", ["1", "true", "TRUE", "on", "Yes", " yes "])
def test_these_values_turn_it_on(site, monkeypatch, value):
    monkeypatch.setenv(SETTING, value)
    assert len(blocks(get(site, "/disease/rheumatoid-arthritis")[1])) == 1


@pytest.mark.parametrize("value", ["", "0", "false", "off", "no", "2", "enabled"])
def test_every_other_value_leaves_it_off(site, monkeypatch, value):
    monkeypatch.setenv(SETTING, value)
    assert blocks(get(site, "/disease/rheumatoid-arthritis")[1]) == []


def test_the_page_file_for_the_home_page_is_untouched(site, on):
    r, page = get(site, "/")
    assert "ld+json" not in page
