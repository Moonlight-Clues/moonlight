"""Ticket SEO2. Search descriptions, the protein opening sentence, and share-card tags.

1. A listed disease page with nothing on the main Approved list names the disease.
   Trials of 1 or more lead. No trials keeps the old sentence but names the disease.
   The red box and the no-regulator box stay on W209. Titles do not change.
2. A listed protein page gets a meta description from the counts the page itself lists.
3. A listed protein page with no opening sentence gets one after the full name, so the
   title block stays the symbol then the full name. The sentence uses the disease page's
   lede class (muted under-name). Medicine pages get no new sentence.
4. Disease, medicine and protein pages gain og:url, og:type and og:site_name where
   those tags were missing. og:title and og:description were already written when
   the page had a title and a description. No og:image. No tracking parameter.

Every new public sentence is UNSIGNED. No network.
"""

import html
import json
import re
import sqlite3

import pytest

import chrome
import chg1_pages  # ticket CHG1: the What changed box and feed link, undone first of all
import corr3_restore  # ticket CORR3: the newest change, undone first
import title3_restore  # ticket TITLE3: the newest change, undone first (tests/title3_restore.py)
import title1_restore  # ticket TITLE1: the newest change, undone first
import corr2a_restore  # ticket CORR2a: put back the old Source record links
import first1_restore  # ticket FIRST1: the newest change, undone first
import ui3_restore  # ticket UI3: the newest change, undone first (tests/ui3_restore.py)
import chg2_restore  # ticket CHG2: All changes opens the page, undone first (tests/chg2_restore.py)
import da2_restore  # ticket DA2: layout CSS/HTML, undone first (tests/da2_restore.py)
import lbl1_restore  # ticket LBL1: the newest change, undone first
import old1_pages
import test_share_share1 as share1  # SHARE1 sits on these pages; its pieces come out before an older pin
import test_ot2_pinned_pages_26_12 as ot2
import test_shape3d_3d1 as shape3d_test
from test_medicine_pages_med3 import built, site_off  # noqa: F401  (the 18 proof disease pages)

from moonlight import disease_index, disease_page, medicine_page, protein_page
from moonlight.disease_page import LISTED, num, title_and_description

pytestmark = shape3d_test.pytestmark
HERE = __import__("pathlib").Path(__file__).resolve().parent

# The three share-card lines SEO2 adds, each on its own line, after the canonical link.
_OG_LINES = (
    re.compile(r'\n<meta property="og:url" content="https://moonlightclues.com/[^"]*">'),
    re.compile(r'\n<meta property="og:type" content="website">'),
    re.compile(r'\n<meta property="og:site_name" content="Moonlight">'),
)
_LEDE = re.compile(r'<p class="muted under-name" id="protein-lede">.*?</p>')
# The one new style line: the same top margin as "In UniProt's words".
_LEDE_CSS = ('\n/* SEO2: the opening sentence gets the same space above as "In UniProt\'s words". */'
             '\n#protein-lede{margin:10px 0 0}')
_DESC = re.compile(r'<meta (?:name="description"|property="og:description") content="([^"]*)">\n')
# SEO2b drops the wider-group clause from a long description. The tile on the page still
# shows the count, so the old sentence can be put back.
_WIDER_TILE = re.compile(
    r'<span class="num">(\d{1,3}(?:,\d{3})*)</span><span class="lab">approved for a wider group</span>')
_TRIALS = re.compile(
    r"^(?P<head>1 medicine|(?P<num>\d{1,3}(?:,\d{3})*) medicines) in trials for .*\. "
    r"No medicine is listed as approved for this exact name in Open Targets\."
    r"(?: (?P<w>\d{1,3}(?:,\d{3})*) approved for a wider group\.)? "
    r"Not medical advice\.$")
_NONE = re.compile(
    r"^No medicine is listed as approved for (?!this exact name\b).* in Open Targets\."
    r"(?: (?P<w>\d{1,3}(?:,\d{3})*) approved for a wider group\.)? "
    r"Not medical advice\.$")


def old_empty_main_description(text: str, wider_from_page=None):
    """SEO2's empty-main description put back into the words the page used before this ticket.
    None when the text is not one of those sentences.

    SEO2b leaves the wider-group clause out of a description over 155 characters. The page's
    tile still shows that count: wider_from_page puts it back into the old sentence."""
    found = _TRIALS.fullmatch(text)
    if found:
        trials = "1" if found.group("head").startswith("1 medicine") else found.group("num")
        wider_n = found.group("w") or wider_from_page
        wider = f" {wider_n} approved for a wider group," if wider_n else ""
        return ("No medicine is listed as approved for this exact name in Open Targets."
                + wider + f" {trials} in trials. Not medical advice.")
    found = _NONE.fullmatch(text)
    if found:
        wider_n = found.group("w") or wider_from_page
        wider = f" {wider_n} approved for a wider group," if wider_n else ""
        return ("No medicine is listed as approved for this exact name in Open Targets."
                + wider + " 0 in trials. Not medical advice.")
    return None


def _is_protein_meta(text: str) -> bool:
    return (text.endswith(", according to Open Targets. Not medical advice.")
            and "): linked to " in text)


def without_seo2(page: str) -> str:
    """The page with SEO2's pieces taken out, so an older pin can be checked again.

    Taken out: the three share-card lines, a protein opening sentence, its one style
    line, a protein meta description (those pages had none), and an empty-main disease
    description put back to the words from before this ticket. og:title stays. A
    description the ticket did not change stays, including og:description.

    SEO2b drops the wider-group clause from a long description. The page's tile still
    shows the count, and that count is put back into the old sentence."""
    for pattern in _OG_LINES:
        page, n = pattern.subn("", page, count=1)
        assert n == 1, pattern.pattern
    page, ledes = _LEDE.subn("", page, count=1)
    assert ledes <= 1
    assert page.count(_LEDE_CSS) <= 1
    page = page.replace(_LEDE_CSS, "", 1)

    wider_tile = _WIDER_TILE.search(page)
    wider_from_page = wider_tile.group(1) if wider_tile else None

    def repl(match):
        raw = html.unescape(match.group(1))
        if _is_protein_meta(raw):
            return ""
        old = old_empty_main_description(raw, wider_from_page)
        if old is None:
            return match.group(0)
        return match.group(0).replace(match.group(1), disease_page.esc(old), 1)

    return _DESC.sub(repl, page)


def restore_wider_clause(page: str) -> str:
    """Put SEO2b's dropped wider-group clause back, using the count on the page's tile.

    A short description still has the clause, and a sentence that never had it stays as
    it is. Only an empty-main description that ends on the advice and no longer names
    the wider group gets the clause, in the same place SEO2 wrote it. That is the page
    SHARE1 pinned, before SEO2b."""
    tile = _WIDER_TILE.search(page)
    if not tile:
        return page
    clause = f" {tile.group(1)} approved for a wider group."
    advice = " Not medical advice."

    def repl(match):
        raw = html.unescape(match.group(1))
        if "approved for a wider group." in raw or not raw.endswith(advice):
            return match.group(0)
        if "No medicine is listed as approved for" not in raw:
            return match.group(0)
        restored = raw[: -len(advice)] + clause + advice
        return match.group(0).replace(match.group(1), disease_page.esc(restored), 1)

    return _DESC.sub(repl, page)


def _row(**changes):
    row = {"id": "MONDO_0000001", "name": "example disease", "level": LISTED, "approved_main": 0,
           "approved_red": 0, "approved_no_regulator": 0, "approved_narrower": 0, "approved_wider": 0,
           "trials_tab": 0, "slug": "example-disease"}
    row.update(changes)
    return row


def _expected_empty(name, trials, wider):
    """The ticket's words, built from the row's own numbers.

    SEO2b: over 155 characters, the wider-group clause is left out. The rest stays."""
    wider_words = f" {num(wider)} approved for a wider group." if wider else ""
    advice = " Not medical advice."
    if trials >= 1:
        opening = ("1 medicine in trials for {name}." if trials == 1
                   else "{t} medicines in trials for {name}.").format(name=name, t=num(trials))
        text = (opening + " No medicine is listed as approved for this exact name in Open Targets."
                + wider_words + advice)
    else:
        text = f"No medicine is listed as approved for {name} in Open Targets." + wider_words + advice
    if len(text) > 155 and wider_words and text.endswith(wider_words + advice):
        text = text[:-(len(wider_words) + len(advice))] + advice
    return text


def _title(row):
    shown = disease_page.display_name(row["id"], row["name"])
    if row["level"] != LISTED:
        return f"{shown} | Moonlight"
    stem = disease_page.W137 if row["approved_main"] >= 1 else disease_page.W205
    return stem.format(name=shown) + " | Moonlight"


# ---------------------------------------------------------------- 1. disease descriptions

@pytest.mark.parametrize("trials", [0, 1, 2, 57, 1000])
@pytest.mark.parametrize("wider", [0, 1, 13])
@pytest.mark.parametrize("narrower", [0, 4])
def test_an_empty_main_list_names_the_disease_from_the_row(trials, wider, narrower):
    name = "example disease"
    row = _row(trials_tab=trials, approved_wider=wider, approved_narrower=narrower)
    title, description = title_and_description(row)
    assert title == _title(row)  # titles do not change
    assert description == _expected_empty(name, trials, wider)
    assert name in description
    assert " 0 in trials" not in description
    assert not description.startswith("0 ")
    if trials == 0:
        assert description.startswith(f"No medicine is listed as approved for {name} in Open Targets.")
    elif trials == 1:
        assert description.startswith("1 medicine in trials for example disease.")
        assert " medicines " not in description


@pytest.mark.parametrize("red,no_regulator", [(1, 0), (0, 1), (2, 3)])
@pytest.mark.parametrize("trials", [0, 1, 57])
@pytest.mark.parametrize("wider", [0, 4])
def test_red_and_no_regulator_pages_keep_today_words(red, no_regulator, trials, wider):
    name = "example disease"
    row = _row(approved_red=red, approved_no_regulator=no_regulator, trials_tab=trials, approved_wider=wider)
    title, description = title_and_description(row)
    assert title == _title(row)
    if trials < 1:
        assert description is None
    elif trials == 1:
        assert description == disease_page.W209_ONE.format(name=name)
    else:
        assert description == disease_page.W209.format(name=name, t=num(trials))
    if description:
        assert "No medicine is listed as approved" not in description
        assert name in description


@pytest.mark.parametrize("main,trials", [(1, 0), (1, 4), (2, 79), (11, 79)])
def test_a_main_approval_keeps_its_description_and_its_title(main, trials):
    name = "example disease"
    row = _row(approved_main=main, trials_tab=trials, approved_red=1, approved_wider=3)
    title, description = title_and_description(row)
    assert title == _title(row)
    if main == 1:
        assert description == disease_page.W204.format(name=name, t=num(trials))
    else:
        assert description == disease_page.W138.format(n=num(main), name=name, t=num(trials))
    assert name in description


def test_a_kept_but_unlisted_disease_page_still_has_no_description():
    for boxes in ({}, {"approved_no_regulator": 3}, {"approved_red": 1}, {"approved_main": 2}):
        title, description = title_and_description(_row(level="unlisted", **boxes))
        assert description is None
        assert title == "Example disease | Moonlight"


def test_every_listed_description_contains_the_disease_name():
    name = "example & disease"
    for main in (0, 1, 2):
        for red in (0, 1):
            for no_regulator in (0, 1):
                for wider in (0, 2):
                    for trials in (0, 1, 8):
                        row = _row(name=name, approved_main=main, approved_red=red,
                                   approved_no_regulator=no_regulator, approved_wider=wider,
                                   trials_tab=trials)
                        description = title_and_description(row)[1]
                        if description is None:
                            assert main == 0 and trials == 0 and (red or no_regulator)
                            continue
                        assert name in description


def test_no_two_listed_pages_share_a_meta_description(monkeypatch):
    """MAIN 10. A listed page is the one search engines may index. The old empty-main
    sentence never named the disease, so two listed pages with the same counts shared
    one description. On the site that is antisynthetase syndrome with melanoma,
    cutaneous malignant, susceptibility to, 2 (each 1 in trials, no wider group) and
    Canavan disease with oculocutaneous albinism (each 2 in trials, no wider group).
    A listed protein page is in the same set. So is every listed page in the small
    saved pages file. An unlisted page has no description, so it is not in the set."""
    title3_restore.off(monkeypatch)  # ticket TITLE3: this test is about the standard words of those pages
    # id, database name, the row's own counts. The four names are Open Targets' names
    # for those pages; the counts are the ones their descriptions use today.
    diseases = [
        ("MONDO_0019344", "antisynthetase syndrome", 0, 0, 0, 0, 1),
        ("MONDO_0007964", "melanoma, cutaneous malignant, susceptibility to, 2", 0, 0, 0, 0, 1),
        ("MONDO_0010079", "Canavan disease", 0, 0, 0, 0, 2),
        ("MONDO_0018910", "oculocutaneous albinism", 0, 0, 0, 0, 2),
    ]
    # Same numbers, different subjects, for the other listed shapes too.
    diseases += [
        ("MONDO_0000001", "alpha disease", 0, 0, 0, 0, 0),
        ("MONDO_0000002", "beta disease", 0, 0, 0, 0, 0),
        ("MONDO_0000003", "gamma disease", 3, 0, 0, 1, 4),
        ("MONDO_0000004", "delta disease", 3, 0, 0, 1, 4),
        ("MONDO_0000005", "epsilon disease", 1, 0, 0, 0, 4),
        ("MONDO_0000006", "zeta disease", 1, 0, 0, 0, 4),
        ("MONDO_0000007", "eta disease", 0, 2, 0, 0, 5),
        ("MONDO_0000008", "theta disease", 0, 0, 2, 0, 5),
        ("MONDO_0000009", "iota disease", 0, 1, 0, 0, 0),  # red, no trials: no description
        ("MONDO_0000010", "kappa disease", 0, 0, 1, 0, 0),
    ]
    by_description = {}
    old_empty = {}
    for disease_id, name, main, red, no_regulator, wider, trials in diseases:
        row = _row(id=disease_id, name=name, slug=name, approved_main=main, approved_red=red,
                   approved_no_regulator=no_regulator, approved_wider=wider, trials_tab=trials)
        assert row["level"] == LISTED
        description = title_and_description(row)[1]
        if description is None:
            assert main == 0 and trials == 0 and (red or no_regulator)
            continue
        assert name in description, description
        assert description not in by_description, (name, by_description[description], description)
        by_description[description] = f"disease:{name}"
        if main == 0 and red == 0 and no_regulator == 0:
            old_empty.setdefault(old_empty_main_description(description), []).append(name)
    # The small saved pages file: every listed page in it, and none of the unlisted ones.
    saved = sqlite3.connect(f"{old1_pages.PAGES_FILE.resolve().as_uri()}?mode=ro", uri=True)
    saved.row_factory = sqlite3.Row
    for row in saved.execute("select * from page"):
        description = title_and_description(dict(row))[1]
        if row["level"] != LISTED:
            assert description is None, row["slug"]
            continue
        if description is None:
            continue
        assert row["name"] in description, row["slug"]
        assert description not in by_description, (row["slug"], by_description[description])
        by_description[description] = f"disease:{row['slug']}"
    saved.close()
    # The old sentence, which does not name the disease, is one sentence for each pair.
    assert old_empty["No medicine is listed as approved for this exact name in Open Targets. "
                     "1 in trials. Not medical advice."] == [
        "antisynthetase syndrome",
        "melanoma, cutaneous malignant, susceptibility to, 2"]
    assert old_empty["No medicine is listed as approved for this exact name in Open Targets. "
                     "2 in trials. Not medical advice."] == [
        "Canavan disease", "oculocutaneous albinism"]

    proteins = [
        ("NR3C1", "nuclear receptor subfamily 3 group C member 1", 5, 41),
        ("TP53", "tumor protein p53", 5, 41),
        ("INS", "insulin", 1, 1),
        ("BMPR2", "bone morphogenetic protein receptor type 2", 1, 1),
        ("MADEUP", "made up protein name", 0, 0),
        ("OTHER", "another protein name", 0, 0),
    ]
    for symbol, full, diseases_n, medicines in proteins:
        description = protein_page.description_of(
            _protein(symbol=symbol, name=full, level="listed"), diseases_n, medicines)
        assert description and symbol in description and full in description
        assert description not in by_description, (symbol, by_description[description])
        by_description[description] = f"protein:{symbol}"
    # Unlisted pages stay out of the set: they are not indexable and have no description.
    assert title_and_description(_row(level="unlisted", name="antisynthetase syndrome", trials_tab=1))[1] is None
    assert protein_page.description_of(_protein(level="unlisted", symbol="NR3C1"), 5, 41) is None
    assert len(by_description) == len(set(by_description))


def test_the_new_disease_sentences_do_not_use_the_barred_words():
    text = " ".join((disease_page.W203_TRIALS, disease_page.W203_TRIALS_ONE, disease_page.W203_NAMED,
                     disease_page.W203_WIDER_STOP, disease_page.W203_ADVICE))
    for word in ("free", "only", "broadest"):
        assert word not in text.lower()


# ---------------------------------------------------------------- 2 and 3. protein description and lede

def _protein(**changes):
    row = {"id": "ENSG00000000001", "slug": "madeup", "symbol": "MADEUP",
           "name": "made up protein name", "level": "listed", "sentence": "A sentence from UniProt.",
           "diseases": [], "medicines": []}
    row.update(changes)
    return row


def _disease_words(d):
    return "1 disease" if d == 1 else f"{num(d)} diseases"


def _expected_meta(row, d, m):
    symbol, full = row["symbol"], row["name"]
    linked = _disease_words(d)
    if m == 0:
        return (f"{symbol} ({full}): linked to {linked}, according to Open Targets. "
                "Not medical advice.")
    meds = "1 medicine that acts on it" if m == 1 else f"{num(m)} medicines that act on it"
    return (f"{symbol} ({full}): linked to {linked}, with {meds}, according to Open Targets. "
            "Not medical advice.")


def _expected_lede(row, d, m, release):
    """The on-page sentence. The full name stays on the line above and in the meta description."""
    symbol = row["symbol"]
    linked = _disease_words(d)
    if m == 0:
        return f"{symbol} is a human protein. In Open Targets {release} it is linked to {linked}."
    meds = "1 medicine acts on it" if m == 1 else f"{num(m)} medicines act on it"
    return (f"{symbol} is a human protein. In Open Targets {release} "
            f"it is linked to {linked}, and {meds}.")


@pytest.mark.parametrize("d", [0, 1, 2, 1000])
@pytest.mark.parametrize("m", [0, 1, 2, 41])
def test_a_listed_protein_description_and_lede_follow_the_counts(d, m):
    row = _protein()
    release = "26.12"
    description = protein_page.description_of(row, d, m)
    lede = protein_page.lede_of(row, d, m, release)
    assert description == _expected_meta(row, d, m)
    assert lede == _expected_lede(row, d, m, release)
    assert row["symbol"] in description and row["name"] in description
    assert row["symbol"] in lede and f"({row['name']})" not in lede and row["name"] not in lede
    for word in ("free", "only", "broadest"):
        assert word not in protein_page.description_of(row, d, m).lower()
        assert word not in protein_page.lede_of(row, d, m, release).lower()


def test_an_unlisted_protein_and_a_protein_with_no_full_name_stay_without_new_sentences():
    assert protein_page.description_of(_protein(level="unlisted"), 3, 2) is None
    assert protein_page.lede_of(_protein(level="unlisted"), 3, 2, "26.12") is None
    assert protein_page.description_of(_protein(name=""), 3, 2) is None
    assert protein_page.lede_of(_protein(name="  "), 3, 2, "26.12") is None
    assert protein_page.title_of(_protein(level="unlisted")) == "MADEUP | Moonlight"


def test_the_lede_follows_the_full_name_and_an_unlisted_page_has_none():
    record = {"release": "26.09", "copy_built": "2026-12-01"}
    listed = protein_page.render(_protein(), record, medicines=None, pages=None)
    lede = _expected_lede(_protein(), 0, 0, "26.09")
    assert f'<p class="muted under-name" id="protein-lede">{disease_page.esc(lede)}</p>' in listed
    title_at = listed.index('id="protein-title"')
    lede_at = listed.index('id="protein-lede"')
    name_at = listed.index('id="full-name"')
    assert title_at < name_at < lede_at < listed.index('id="uniprot"')
    # The same space above as "In UniProt's words" (.uniprot's margin).
    assert ".uniprot{font-size:15px;line-height:1.55;margin:10px 0 0}" in listed
    assert "#protein-lede{margin:10px 0 0}" in listed
    assert 'property="og:description"' in listed
    assert f'<meta name="description" content="{disease_page.esc(_expected_meta(_protein(), 0, 0))}">' in listed
    unlisted = protein_page.render(_protein(level="unlisted"), record, medicines=None, pages=None)
    assert 'id="protein-lede"' not in unlisted
    assert "is a human protein" not in unlisted
    assert '<meta name="description"' not in unlisted
    assert "<title>MADEUP | Moonlight</title>" in unlisted


def test_a_medicine_head_has_no_new_sentence():
    head = medicine_page._head("Sildenafil | Moonlight", "Sildenafil is approved for one disease.",
                               "https://moonlightclues.com/medicine/sildenafil", "index")
    assert "is a human protein" not in head
    assert "protein-lede" not in head


# ---------------------------------------------------------------- 4. share-card tags

def _share(head, url, description):
    assert head.count('<meta property="og:title"') == 1
    assert head.count('<meta property="og:description"') == (1 if description else 0)
    assert head.count('<meta property="og:url"') == 1
    assert head.count('<meta property="og:type"') == 1
    assert head.count('<meta property="og:site_name"') == 1
    assert f'<meta property="og:url" content="{url}">' in head
    assert '<meta property="og:type" content="website">' in head
    assert '<meta property="og:site_name" content="Moonlight">' in head
    assert "og:image" not in head
    assert "utm_" not in head and "?" not in url
    # the canonical link is the same address, with no tracking parameter
    assert f'<link rel="canonical" href="{url}">' in head


def test_disease_medicine_and_protein_pages_gain_the_missing_share_tags():
    url = "https://moonlightclues.com/disease/example-disease"
    description = "1 medicine in trials for example disease. Not medical advice."
    disease = disease_page._head("Example | Moonlight", description, url, "index", share=True)
    _share(disease, url, description)
    assert f'<meta property="og:title" content="Example | Moonlight">' in disease
    assert f'<meta property="og:description" content="{description}">' in disease
    medicine = medicine_page._head("Sildenafil | Moonlight", None,
                                   "https://moonlightclues.com/medicine/sildenafil", "noindex")
    _share(medicine, "https://moonlightclues.com/medicine/sildenafil", None)
    protein = protein_page.render(_protein(), {"release": "26.09"}, medicines=None, pages=None)
    _share(protein, "https://moonlightclues.com/protein/madeup", _expected_meta(_protein(), 0, 0))


def test_pages_that_are_not_disease_medicine_or_protein_do_not_gain_the_new_tags():
    plain = disease_page._head("Diseases | Moonlight", "An index.", "https://moonlightclues.com/diseases", "index")
    assert 'property="og:url"' not in plain
    assert 'property="og:type"' not in plain
    assert 'property="og:site_name"' not in plain
    assert 'property="og:title"' in plain  # already there, before this ticket
    index = disease_index.Index([{"slug": "gout", "name": "Gout", "also_called": []}])
    landing = disease_index.landing(index)
    assert 'property="og:url"' not in landing and "og:image" not in landing


def test_the_home_page_file_is_not_given_new_share_tags():
    from pathlib import Path
    text = Path(__file__).resolve().parent.parent.joinpath("web", "index.html").read_text(encoding="utf-8")
    assert 'property="og:url"' not in text
    assert 'property="og:type"' not in text
    assert 'property="og:site_name"' not in text
    assert text.count('<meta property="og:title"') == 1


# ---------------------------------------------------------------- putting the old pins back

def test_without_seo2_puts_an_empty_main_description_back():
    name = 'example & "disease"'
    # Over 155, so SEO2b has dropped the wider-group clause. The tile still has the count.
    new = _expected_empty(name, 1000, 3)
    assert "approved for a wider group" not in new
    old = old_empty_main_description(new, "3")
    assert old == ("No medicine is listed as approved for this exact name in Open Targets. "
                   "3 approved for a wider group, 1,000 in trials. Not medical advice.")
    # A short sentence keeps the clause, and that clause alone puts the old words back.
    short = _expected_empty("gout", 1, 2)
    assert "2 approved for a wider group." in short and len(short) <= 155
    assert old_empty_main_description(short) == (
        "No medicine is listed as approved for this exact name in Open Targets. "
        "2 approved for a wider group, 1 in trials. Not medical advice.")
    none = _expected_empty(name, 0, 0)
    assert old_empty_main_description(none) == (
        "No medicine is listed as approved for this exact name in Open Targets. "
        "0 in trials. Not medical advice.")
    # W209 is not an empty-main sentence and must not be rewritten.
    w209 = disease_page.W209.format(name=name, t="57")
    assert old_empty_main_description(w209, "3") is None
    snippet = (
        f'<meta name="description" content="{disease_page.esc(new)}">\n'
        f'<meta property="og:description" content="{disease_page.esc(new)}">\n'
        '<link rel="canonical" href="https://moonlightclues.com/disease/example-disease">\n'
        '<meta property="og:url" content="https://moonlightclues.com/disease/example-disease">\n'
        '<meta property="og:type" content="website">\n'
        '<meta property="og:site_name" content="Moonlight">\n'
        '<span class="num">3</span><span class="lab">approved for a wider group</span>')
    back = without_seo2(snippet)
    assert disease_page.esc(old) in back
    assert "og:url" not in back and "og:type" not in back and "og:site_name" not in back
    assert new not in html.unescape(back)
    # SEO2b: putting the clause back is the page SHARE1 pinned. A short one already has it.
    restored = html.unescape(restore_wider_clause(snippet))
    assert restored.count("3 approved for a wider group.") == 2
    short_page = snippet.replace(disease_page.esc(new), disease_page.esc(short))
    assert restore_wider_clause(short_page) == short_page


def test_without_seo2_drops_a_protein_description_and_lede_and_keeps_the_title_tag():
    page = protein_page.render(_protein(), {"release": "26.09", "copy_built": ""}, medicines=None, pages=None)
    back = without_seo2(page)
    assert "protein-lede" not in back
    assert "is a human protein" not in back
    assert ".uniprot{font-size:15px;line-height:1.55;margin:10px 0 0}\n.uniprot .lab" in back
    assert '<meta name="description"' not in back
    assert 'property="og:description"' not in back
    assert 'property="og:url"' not in back
    assert '<meta property="og:title"' in back
    assert '<link rel="canonical" href="https://moonlightclues.com/protein/madeup">' in back


# ---------------------------------------------------------------- the saved page pins

def test_taking_out_seo2_gives_back_the_old_hash_of_every_disease_page(site_off, no_hidden_trials, monkeypatch):
    """tests/med3/disease_pages_before_seo2.json is disease_pages_before.json from before this ticket,
    hashed the way tests/chrome.py hashes a page (header and footer taken out)."""
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    old = json.loads((HERE / "med3" / "disease_pages_before_seo2.json").read_text(encoding="utf-8"))
    assert len(old) == 72
    for address, wanted in old.items():
        page = site_off.get(address)
        assert page.status_code == 200
        assert chrome.sha(without_seo2(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(page.text)))))))))))) == wanted, address


def test_taking_out_seo2_gives_back_ot2s_26_12_pins(monkeypatch, no_hidden_trials, tmp_path_factory):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    old = json.loads((HERE / "ot2" / "disease_pages_26_12_before_seo2.json").read_text(encoding="utf-8"))
    built_26 = ot2.helper.build_pages(tmp_path_factory.mktemp("seo2_ot2"), cut_xz=ot2.helper.CUT_26_12)
    sha = chrome.sha
    monkeypatch.setattr(chrome, "sha", lambda text: sha(without_seo2(share1.without_share(da2_restore.restore(chg2_restore.restore(lbl1_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(chg1_pages.without_what_changed(title1_restore.restore(text)))))))))))))
    found = ot2.draw(built_26, monkeypatch)
    assert found == old and len(found) == 72


@pytest.fixture(scope="module")
def seo2_protein_pages(tmp_path_factory):
    """The four protein pages 3D1 pins, drawn the way that test draws them.

    This file's `built` fixture is the medicine-site build, which has no proteins
    database, so the proof builds the protein site itself (same steps as
    test_protein_pages_pp2.built).
    """
    import test_protein_pages_pp2 as pp2

    folder = tmp_path_factory.mktemp("seo2-proteins")
    links = folder / "clue_links.jsonl"
    cut, pages = pp2.helper.build_pages(folder, clue_links=links)
    medicines = folder / "medicines.sqlite"
    pp2.MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
                  facts=pp2.FACTS_26_09, addresses=pp2.MP2.DEFAULT_ADDRESSES)
    proteins = folder / "proteins.sqlite"
    pp2.PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    site = {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "folder": folder}
    with pytest.MonkeyPatch.context() as mp:
        return shape3d_test.BEFORE.draw(site, mp, folder)


def test_taking_out_seo2_gives_back_the_old_protein_page_hashes(seo2_protein_pages):
    old = json.loads((HERE / "3d1" / "protein_pages_before_seo2.json").read_text(encoding="utf-8"))
    assert len(old) == 4
    for address, wanted in old.items():
        page = without_seo2(share1.without_share(da2_restore.restore(chg2_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(seo2_protein_pages[address])))))))  # UI3 first, then FIRST1: its CSS rule
        if address == "/protein/nr3c1":
            page = shape3d_test.without_3d(page)
        assert chrome.sha(page) == wanted, address
