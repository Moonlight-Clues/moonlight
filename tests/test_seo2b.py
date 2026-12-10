"""Ticket SEO2b. On a disease page, a search description over 155 characters drops the
wider-group clause SEO2 added (" {w} approved for a wider group."). Nothing else
changes. If it is still over 155, that shorter sentence stays. No new words.
og:description keeps the same words as the meta description.

The IPEX row is 217 characters today and the Evans row is 162. A short description
keeps the clause. A long description that never had the clause stays as it is.

No network.
"""

import re

from moonlight import disease_page

import title3_restore  # ticket TITLE3: the newest change, undone first (tests/title3_restore.py)
from moonlight.disease_page import LISTED, title_and_description

LIMIT = 155
_META = re.compile(r'<meta name="description" content="([^"]*)">')
_OG = re.compile(r'<meta property="og:description" content="([^"]*)">')


def _row(**changes):
    row = {"id": "MONDO_0000001", "name": "example disease", "level": LISTED, "approved_main": 0,
           "approved_red": 0, "approved_no_regulator": 0, "approved_narrower": 0, "approved_wider": 0,
           "trials_tab": 0, "slug": "example-disease"}
    row.update(changes)
    return row


def _both_tags(description, slug):
    """The head writes the meta description and og:description from the same words."""
    url = f"https://moonlightclues.com/disease/{slug}"
    head = disease_page._head("Example | Moonlight", description, url, "index", share=True)
    meta = _META.findall(head)
    og = _OG.findall(head)
    assert meta == og == [disease_page.esc(description)]
    assert head.count('<meta name="description"') == 1
    assert head.count('<meta property="og:description"') == 1


def _title(name):
    shown = disease_page.capital(name)
    return disease_page.W205.format(name=shown) + " | Moonlight"


# The rows' own names and counts, as the live pages use them. The "before" sentence is
# what SEO2 writes. The clause is the only piece this ticket takes out.
IPEX_NAME = "immune dysregulation-polyendocrinopathy-enteropathy-X-linked syndrome"
IPEX = _row(id="MONDO_0010580", name=IPEX_NAME,
            slug="immune-dysregulation-polyendocrinopathy-enteropathy-x-linked-syndrome",
            approved_wider=1, trials_tab=3)
IPEX_BEFORE = (
    "3 medicines in trials for immune dysregulation-polyendocrinopathy-enteropathy-X-linked syndrome. "
    "No medicine is listed as approved for this exact name in Open Targets. "
    "1 approved for a wider group. Not medical advice.")
IPEX_CLAUSE = " 1 approved for a wider group."

EVANS_NAME = "Evans syndrome"
EVANS = _row(id="MONDO_0016030", name=EVANS_NAME, slug="evans-syndrome",
             approved_wider=1, trials_tab=2)
EVANS_BEFORE = (
    "2 medicines in trials for Evans syndrome. "
    "No medicine is listed as approved for this exact name in Open Targets. "
    "1 approved for a wider group. Not medical advice.")
EVANS_CLAUSE = " 1 approved for a wider group."

SHORT_NAME = "gout"
SHORT = _row(id="MONDO_0005148", name=SHORT_NAME, slug="gout", approved_wider=2, trials_tab=0)
SHORT_TEXT = (
    "No medicine is listed as approved for gout in Open Targets. "
    "2 approved for a wider group. Not medical advice.")

# The page dysplastic-nevus now points at. No wider-group clause, and already over 155.
NEVUS_NAME = "melanoma, cutaneous malignant, susceptibility to, 2"
NEVUS = _row(id="MONDO_0007964", name=NEVUS_NAME,
             slug="melanoma-cutaneous-malignant-susceptibility-to-2",
             approved_wider=0, trials_tab=1)
NEVUS_TEXT = (
    "1 medicine in trials for melanoma, cutaneous malignant, susceptibility to, 2. "
    "No medicine is listed as approved for this exact name in Open Targets. "
    "Not medical advice.")


def test_the_ipex_row_drops_the_wider_group_clause(monkeypatch):
    title3_restore.off(monkeypatch)  # ticket TITLE3: these are the standard words, as before
    assert len(IPEX_BEFORE) == 217
    title, description = title_and_description(IPEX)
    assert title == _title(IPEX_NAME)
    assert description == IPEX_BEFORE.replace(IPEX_CLAUSE, "", 1)
    assert "approved for a wider group" not in description
    assert description.startswith(IPEX_BEFORE[:IPEX_BEFORE.index(IPEX_CLAUSE)])
    assert description.endswith(" Not medical advice.")
    assert len(description) == 187
    assert len(description) > LIMIT  # still over 155: nothing else is dropped
    _both_tags(description, IPEX["slug"])


def test_the_evans_row_drops_the_wider_group_clause(monkeypatch):
    title3_restore.off(monkeypatch)  # ticket TITLE3: these are the standard words, as before
    assert len(EVANS_BEFORE) == 162
    title, description = title_and_description(EVANS)
    assert title == _title(EVANS_NAME)
    assert description == EVANS_BEFORE.replace(EVANS_CLAUSE, "", 1)
    assert "approved for a wider group" not in description
    assert len(description) == 132
    assert len(description) <= LIMIT
    _both_tags(description, EVANS["slug"])


def test_a_short_description_keeps_its_wider_group_clause():
    assert len(SHORT_TEXT) == 109
    assert len(SHORT_TEXT) <= LIMIT
    title, description = title_and_description(SHORT)
    assert title == _title(SHORT_NAME)
    assert description == SHORT_TEXT
    assert "2 approved for a wider group." in description
    _both_tags(description, SHORT["slug"])


def test_a_long_description_without_the_clause_stays_unchanged(monkeypatch):
    title3_restore.off(monkeypatch)  # ticket TITLE3: these are the standard words, as before
    assert len(NEVUS_TEXT) == 168
    assert len(NEVUS_TEXT) > LIMIT
    assert "approved for a wider group" not in NEVUS_TEXT
    title, description = title_and_description(NEVUS)
    # TITLE1: the name is 51 characters, so ": medicines in trials | Moonlight" does not fit.
    # The title is the whole name. It ends in "susceptibility to, 2", not a cut word.
    shown = disease_page.capital(NEVUS_NAME)
    assert shown == "Melanoma, cutaneous malignant, susceptibility to, 2"
    assert len(shown) == 51 and len(_title(NEVUS_NAME)) == 84
    assert title == shown and _title(NEVUS_NAME).startswith(title)
    assert description == NEVUS_TEXT
    _both_tags(description, NEVUS["slug"])
