"""Ticket 3.69. Kashish's signed sheet of 2 Dec, items 3 and 4 (the page).

Item 3 (row 5.9): the guide's example card loses its grey direction line, and key E
reads "How strong the link is (New clues only)". The live New clues card keeps its line.
Item 4 (row 2.9): a small heading "A trial row" sits directly above the trial-row picture.
Row 2.8: the line "Each row is one trial on ClinicalTrials.gov. Tap it to open the trial." stays.
"""

import re

import pytest
from fastapi.testclient import TestClient

from moonlight import api

from test_api import guide_of, plain

DIRECTION_LINE = "The data does not say which direction this disease needs."
TRIAL_ROW_LINE = "Each row is one trial on ClinicalTrials.gov. Tap it to open the trial."


@pytest.fixture(scope="module")
def page():
    return TestClient(api.app).get("/").text


@pytest.fixture(scope="module")
def guide(page):
    return guide_of(page)


def example_card(guide):
    return guide[guide.index('<article class="card"'):guide.index("</article>")]


def test_the_guide_example_card_has_no_grey_direction_line(guide):
    card = example_card(guide)
    assert 'class="direction-note"' not in card
    assert DIRECTION_LINE not in plain(card)
    assert DIRECTION_LINE not in plain(guide)


def test_the_live_new_clues_card_still_has_its_direction_line(page, guide):
    outside = page.replace(guide, "")
    assert outside.count('<p class="direction-note">%s</p>' % DIRECTION_LINE) == 1


def test_key_e_says_new_clues_only_and_the_other_letters_are_unchanged(guide):
    key = guide[guide.index('<ul class="key">'):]
    key = key[:key.index("</ul>")]
    items = re.findall(r'<li><span class="k" aria-hidden="true">([A-J])</span><span>([^<]+)</span></li>', key)
    # Ticket D2-D: the count moved to the card's foot, so the letters after A moved up one.
    assert dict(items)["D"] == "How strong the link is (New clues only)"
    assert [letter for letter, _ in items] == list("ABCDEFGHIJ")
    assert dict(items)["C"] == "Up, down or unknown"
    assert dict(items)["G"] == "The catch, on every clue"


def test_the_card_still_shows_its_points_and_the_catch(guide):
    words = plain(example_card(guide))
    assert "79 / 100 points" in words and "Turns it down" in words  # GROUP1's words, EA4


def test_a_trial_row_heading_sits_directly_above_the_trial_row_picture(guide):
    heading = '<h3 class="guide-part-title" id="guide-trial-row-title">A trial row</h3>'
    assert guide.count(heading) == 1
    after = guide[guide.index(heading) + len(heading):]
    assert re.match(r"\s*(<!--.*?-->\s*)?<div class=\"guide-trial\">", after, re.S)


def test_the_heading_is_styled_like_the_other_small_guide_heading(page, guide):
    assert guide.count('class="guide-part-title"') == 2
    assert ".guide h3{font-size:16px;font-weight:700" in page


def test_the_trial_row_line_stays_word_for_word_once(guide):
    assert guide.count('<p class="guide-trial-line">%s</p>' % TRIAL_ROW_LINE) == 1
    row = guide.index('<div class="guide-trial">')
    assert guide.index(TRIAL_ROW_LINE) > row


def test_the_guides_h1_and_h2_list_is_unchanged(guide):
    headings = re.findall(r"(?s)<h[12][^>]*>(.*?)</h[12]>", guide)
    assert "A trial row" not in [plain(h) for h in headings]
