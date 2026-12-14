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
    page = draft_row["page"].rstrip("§‡")
    disease_id, entry = BY_PAGE[page]
    approved, trials = _numbers(draft_row["W description"])
    wtitle = draft_row["W title"].replace(f" | {disease_page.BRAND}", "")
    if wtitle.startswith("IPEX:"):
        name = "Immune dysregulation-polyendocrinopathy-enteropathy-X-linked syndrome"
    elif ":" in wtitle:
        name = wtitle.split(":", 1)[0]
    else:
        name = wtitle
    if page == "dysplastic-nevus":
        name = "Melanoma, cutaneous malignant, susceptibility to, 2"
    row = _row(disease_id, name, approved_main=approved, trials_tab=trials, slug=page)
    title, description = disease_page.title_and_description(row)
    shown = disease_page.display_name(disease_id, name)
    assert len(title) <= LIMIT_TITLE and len(description) < LIMIT_DESCRIPTION
    assert description == disease_page.search_description(row, label=disease_page._override_description_label(entry, shown))
    words = disease_page.override_words(row, shown)
    if words is not None:
        assert (title, description) == words
    else:
        stem = disease_page.W137 if approved else disease_page.W205
        assert title == disease_page.shorten_title(stem.format(name=shown) + f" | {disease_page.BRAND}", shown)


@pytest.mark.parametrize("disease_id,entry", sorted(OVERRIDES.items()))
def test_an_override_is_plain_text_with_no_count_written_in(disease_id, entry):
    for key in ("title", "description"):
        text = entry[key]
        assert html.unescape(text) == text, "no HTML entity"
        assert not any(char in text for char in '&<>"\\') and text == text.strip()
        assert not re.search(r"\d", text), "a count comes from the row, never from the file"
        for word in FORBIDDEN:
            assert word not in text.lower(), (disease_id, key, word)
    assert entry["description"].startswith("Explore ")
    assert set(entry) == {"page", "title", "description", "needs"}


def test_override_descriptions_ignore_row_counts():
    disease_id, entry = BY_PAGE["alzheimer-disease"]
    one = disease_page.title_and_description(_row(disease_id, "Alzheimer disease", approved_main=1, trials_tab=1))
    many = disease_page.title_and_description(_row(disease_id, "Alzheimer disease", approved_main=2, trials_tab=1234))
    explore = disease_page.SEO4_A_T.format(name="Alzheimer disease")
    assert one[1] == many[1] == explore
    shortened = disease_page.shorten_title(entry["title"].format(name="Alzheimer disease"), "Alzheimer disease")
    assert one[0] == many[0] == shortened


def test_ipex_uses_the_short_name_in_title_and_description():
    disease_id, _entry = BY_PAGE["immune-dysregulation-polyendocrinopathy-enteropathy-x-linked-syndrome"]
    name = "Immune dysregulation-polyendocrinopathy-enteropathy-X-linked syndrome"
    title, description = disease_page.title_and_description(_row(disease_id, name, trials_tab=3))
    assert title == "IPEX: medicines in clinical trials | Moonlight"
    assert description == disease_page.SEO4_T.format(name="IPEX")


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
    assert with_file[1] == ("Asthma: approved medicines and clinical trials | Moonlight",
                            disease_page.SEO4_A_T.format(name="asthma"))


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
        # CASE1: the saved words keep their capital; only the name inside the description is lower case now.
        if description:
            shown = disease_page.display_name(disease_id, name)
            description = description.replace(shown, disease_page._mid_sentence(shown, name), 1)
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
    assert title == "Alzheimer disease: medicines in clinical trials | Moonlight"
    assert description == disease_page.SEO4_T.format(name="Alzheimer disease")


def test_filled_in_words_over_the_limits_fall_back_to_the_standard_words(monkeypatch):
    disease_id, _entry = BY_PAGE["evans-syndrome"]
    long_name = "Evans syndrome " + "very long " * 4
    standard = disease_page.title_and_description(_row(disease_id, long_name, trials_tab=2))
    assert standard[1].startswith("Explore ")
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

    for change in (lambda e: e.update(title="A &amp; B | {name}"),
                   lambda e: e.update(description="Not an explore sentence for {name}."),
                   lambda e: e.update(needs=[]), lambda e: e.update(needs=["clues"]),
                   lambda e: e.update(title="{count} {name}"), lambda e: e.pop("page"),
                   lambda e: e.update(description="<b>Explore</b> medicines for {name}.")):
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
    disease_id, _entry = BY_PAGE["immune-dysregulation-polyendocrinopathy-enteropathy-x-linked-syndrome"]
    row = _row(disease_id, "Immune dysregulation-polyendocrinopathy-enteropathy-X-linked syndrome", trials_tab=3)
    new = disease_page.title_and_description(row)
    page = (f'<title>{html.escape(new[0])}</title>'
            f'<meta name="description" content="{html.escape(new[1])}">')
    with pytest.raises(AssertionError):
        title3_restore.restore(page)
    title3_restore.off(monkeypatch)
    old = disease_page.title_and_description(row)
    assert old != new
    assert old[0].endswith(f" | {disease_page.BRAND}")
    assert "IPEX" not in old[0]
    assert old[1] == disease_page.SEO4_T.format(
        name=disease_page.display_name(disease_id, row["name"]))
    assert title3_restore.restore(f'<meta name="description" content="{html.escape(old[1])}">')
