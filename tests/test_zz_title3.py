"""Ticket TITLE3. TITLE2's Option W words, shipped for 20 disease pages.

TITLE4 adds 30 more pages to the same file; this file still checks TITLE3's 20.

moonlight/title_overrides.json holds each page's title and search description as templates keyed by disease id.
The page's own row fills the numbers ({n} approved, {t} in trials) at build time; no count is written in the
file. title_and_description uses an entry only when the id has one. Every other page's words are byte for byte
what they were. The words are UNSIGNED: Kashish signs before they go live. No network.
"""

import csv
import html
import json
import pathlib
import re

import pytest

from moonlight import disease_page
import title3_restore

ROOT = pathlib.Path(__file__).resolve().parent.parent
DRAFT = ROOT / "docs" / "reports" / "seo_titles_top20_draft.csv"
FILE = ROOT / "moonlight" / "title_overrides.json"
BEFORE = pathlib.Path(__file__).resolve().parent / "title3" / "words_before_title3.json"
LIMIT_TITLE, LIMIT_DESCRIPTION = 60, 155
FORBIDDEN = ("free", "only", "broadest", "clue", "wider")


def _row(disease_id="MONDO_0000001", name="Example disease", **changes):
    row = {"id": disease_id, "name": name, "level": disease_page.LISTED, "approved_main": 0,
           "approved_red": 0, "approved_no_regulator": 0, "approved_narrower": 0, "approved_wider": 0,
           "trials_tab": 0, "slug": "example"}
    row.update(changes)
    return row


def _draft():
    with DRAFT.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _numbers(description):
    """(approved, in trials) as the draft's own description states them."""
    approved = re.search(r"^([\d,]+) medicines? approved for", description)
    trials = re.search(r"([\d,]+) (?:medicines? )?in trials", description)
    return (int(approved.group(1).replace(",", "")) if approved else 0,
            int(trials.group(1).replace(",", "")) if trials else 0)


OVERRIDES = json.loads(FILE.read_text(encoding="utf-8"))
BY_PAGE = {entry["page"]: (disease_id, entry) for disease_id, entry in OVERRIDES.items()}


def test_the_20_drafted_pages_still_have_overrides():
    """TITLE3's 20 pages stay in the file; TITLE4 may add more after them."""
    draft = _draft()
    pages = [row["page"].rstrip("§‡") for row in draft]
    assert len(draft) == 20
    assert all(page in BY_PAGE for page in pages)


@pytest.mark.parametrize("draft_row", _draft(), ids=lambda row: row["page"])
def test_each_of_the_20_pages_shows_its_override(draft_row):
    """The row carries the numbers the draft states; the words that come out are the draft's, byte for byte."""
    disease_id, entry = BY_PAGE[draft_row["page"].rstrip("§‡")]
    approved, trials = _numbers(draft_row["W description"])
    # The stored name is the one the draft description names (IPEX's description names IPEX instead, so its row
    # keeps the long stored name); the page's shown name, in the title, is that name with a capital first letter.
    if entry["title"].startswith("IPEX"):
        name = "Immune dysregulation-polyendocrinopathy-enteropathy-X-linked syndrome"
    else:
        name = re.search(r" (?:approved )?for (.+?)(?: and [\d,]+ in trials)?, per Open Targets",
                         draft_row["W description"]).group(1)
    title, description = disease_page.title_and_description(
        _row(disease_id, name, approved_main=approved, trials_tab=trials))
    assert (title, description) == (draft_row["W title"], draft_row["W description"]), name
    assert len(title) <= LIMIT_TITLE and len(description) < LIMIT_DESCRIPTION
    assert "Not medical advice" in description


@pytest.mark.parametrize("disease_id,entry", sorted(OVERRIDES.items()))
def test_an_override_is_plain_text_with_no_count_written_in(disease_id, entry):
    for key in ("title", "description"):
        text = entry[key]
        assert html.unescape(text) == text, "no HTML entity"
        assert not any(char in text for char in '&<>"\\') and text == text.strip()
        assert not re.search(r"\d", text), "a count comes from the row, never from the file"
        for word in FORBIDDEN:
            assert word not in text.lower(), (disease_id, key, word)
    assert entry["description"].endswith("Not medical advice.")
    assert set(entry) == {"page", "title", "description", "needs"}


def test_the_numbers_are_filled_from_the_row_not_the_file():
    disease_id, entry = BY_PAGE["alzheimer-disease"]
    one = disease_page.title_and_description(_row(disease_id, "Alzheimer disease", approved_main=1, trials_tab=1))
    many = disease_page.title_and_description(_row(disease_id, "Alzheimer disease", approved_main=2, trials_tab=1234))
    assert one[1] == ("1 medicine approved for Alzheimer disease and 1 in trials, per Open Targets and "
                      "ClinicalTrials.gov. Not medical advice.")
    assert many[1] == ("2 medicines approved for Alzheimer disease and 1,234 in trials, per Open Targets and "
                       "ClinicalTrials.gov. Not medical advice.")
    assert one[0] == many[0] == "Alzheimer disease: approved medicines and trials | Moonlight"


def test_ipex_uses_the_short_name_in_title_and_description():
    disease_id, _entry = BY_PAGE["immune-dysregulation-polyendocrinopathy-enteropathy-x-linked-syndrome"]
    name = "Immune dysregulation-polyendocrinopathy-enteropathy-X-linked syndrome"
    title, description = disease_page.title_and_description(_row(disease_id, name, trials_tab=3))
    assert title == "IPEX: medicines in trials | Moonlight"
    assert description == "3 medicines in trials for IPEX, per Open Targets and ClinicalTrials.gov. Not medical advice."


def test_the_four_over_length_descriptions_now_fit():
    for page, name in (("hyper-ige-recurrent-infection-syndrome-1-autosomal-dominant",
                        "Hyper-IgE recurrent infection syndrome 1, autosomal dominant"),
                       ("dysplastic-nevus",
                        "Melanoma, cutaneous malignant, susceptibility to, 2"),
                       ("immune-dysregulation-polyendocrinopathy-enteropathy-x-linked-syndrome", "IPEX"),
                       ("allergic-bronchopulmonary-aspergillosis", "Allergic bronchopulmonary aspergillosis")):
        disease_id, _entry = BY_PAGE[page]
        _title, description = disease_page.title_and_description(_row(disease_id, name, trials_tab=4))
        assert len(description) < LIMIT_DESCRIPTION, page


def test_a_page_with_no_entry_keeps_its_words_byte_for_byte(monkeypatch):
    rows = [
        _row("MONDO_0005148", "type 2 diabetes mellitus", approved_main=9, trials_tab=40, approved_wider=2),
        _row("MONDO_0004979", "asthma", approved_main=1, trials_tab=3),
        _row("MONDO_0005301", "multiple sclerosis", approved_main=0, trials_tab=7, approved_wider=1),
        _row("MONDO_0007739", "Huntington disease", approved_main=0, trials_tab=0),
        _row("MONDO_0000002", "red box disease", approved_main=0, trials_tab=2, approved_red=1),
        _row("MONDO_0000003", "unlisted disease", level="unlisted"),
        _row("MONDO_0000004", "x" * 17, approved_main=1),
    ]
    with_file = [disease_page.title_and_description(row) for row in rows]
    title3_restore.off(monkeypatch)
    assert disease_page.title_overrides() == {}
    assert [disease_page.title_and_description(row) for row in rows] == with_file
    assert with_file[1] == ("Asthma: approved medicines and trials | Moonlight",
                            "1 medicine approved for asthma and 3 in trials, according to Open Targets and "
                            "ClinicalTrials.gov. Not medical advice.")


def test_the_words_before_title3_are_saved_for_320_other_rows_and_still_hold():
    """tests/title3/words_before_title3.json: the words of 320 rows (listed and unlisted, with and without
    approved medicines, trials and a wider group) of the 26.12 build that no override touches, written once by
    disease_page.py as it was before TITLE3. Any change to a page without an entry breaks this."""
    saved = json.loads(BEFORE.read_text(encoding="utf-8"))
    assert len(saved) >= 300
    for key, (title, description) in saved.items():
        disease_id, level, name, main, trials, red, no_regulator, wider = json.loads(key)
        row = _row(disease_id, name, level=level, approved_main=main, trials_tab=trials, approved_red=red,
                   approved_no_regulator=no_regulator, approved_wider=wider)
        assert disease_page.title_and_description(row) == (title, description), key


def test_an_override_id_on_an_unlisted_page_gets_the_standard_words():
    disease_id, _entry = BY_PAGE["evans-syndrome"]
    title, description = disease_page.title_and_description(
        _row(disease_id, "Evans syndrome", level="unlisted", trials_tab=2))
    assert title == "Evans syndrome | Moonlight" and description is None


def test_when_a_list_the_words_rely_on_is_empty_the_standard_words_stand():
    disease_id, _entry = BY_PAGE["alzheimer-disease"]
    title, description = disease_page.title_and_description(
        _row(disease_id, "Alzheimer disease", approved_main=0, trials_tab=5))
    assert title == "Alzheimer disease: medicines in trials | Moonlight"
    assert description.startswith("5 medicines in trials for Alzheimer disease.")
    assert "per Open Targets" not in description


def test_filled_in_words_over_the_limits_fall_back_to_the_standard_words(monkeypatch):
    disease_id, _entry = BY_PAGE["evans-syndrome"]
    long_name = "Evans syndrome " + "very long " * 4
    standard = disease_page.title_and_description(_row(disease_id, long_name, trials_tab=2))
    assert "per Open Targets" not in standard[1]
    title3_restore.off(monkeypatch)
    assert disease_page.title_and_description(_row(disease_id, long_name, trials_tab=2)) == standard


def test_a_bad_overrides_file_is_refused_whole(monkeypatch):
    good = json.loads(FILE.read_text(encoding="utf-8"))
    first = next(iter(good))

    def read_with(change):
        bad = json.loads(json.dumps(good))
        change(bad[first])
        monkeypatch.setattr(disease_page, "_read_title_overrides", lambda: bad)
        return disease_page.title_overrides

    for change in (lambda e: e.update(title="A &amp; B | {name}"), lambda e: e.update(description="No advice line {t}"),
                   lambda e: e.update(needs=[]), lambda e: e.update(needs=["clues"]),
                   lambda e: e.update(title="{count} {name}"), lambda e: e.pop("page"),
                   lambda e: e.update(description="<b>{t}</b> Not medical advice.")):
        with pytest.raises(ValueError):
            read_with(change)()


def test_the_words_reach_the_page_head_escaped_once():
    disease_id, _entry = BY_PAGE["evans-syndrome"]
    title, description = disease_page.title_and_description(_row(disease_id, "Evans syndrome", trials_tab=2))
    head = disease_page._head(title, description, "https://moonlightclues.com/disease/evans-syndrome", "index")
    assert f"<title>{html.escape(title)}</title>" in head
    assert f'<meta name="description" content="{html.escape(description)}">' in head
    assert f'<meta property="og:title" content="{html.escape(title)}">' in head
    assert f'<meta property="og:description" content="{html.escape(description)}">' in head


def test_title3_restore_off_gives_standard_words_and_restore_refuses_a_page_still_carrying_them(monkeypatch):
    disease_id, _entry = BY_PAGE["evans-syndrome"]
    row = _row(disease_id, "Evans syndrome", trials_tab=2)
    new = disease_page.title_and_description(row)
    page = f'<meta name="description" content="{html.escape(new[1])}">'
    with pytest.raises(AssertionError):
        title3_restore.restore(page)
    title3_restore.off(monkeypatch)
    old = disease_page.title_and_description(row)
    assert old != new and old[0] == "Evans syndrome: medicines in trials | Moonlight"
    assert old[1].startswith("2 medicines in trials for Evans syndrome.")
    assert title3_restore.restore(f'<meta name="description" content="{html.escape(old[1])}">')
