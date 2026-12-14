"""Ticket SEO2b (superseded for disease descriptions by SEO4).

Listed disease meta descriptions are now one SEO4 explore sentence. og:description matches meta description.
No network.
"""

import re

from moonlight import disease_page

import title3_restore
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
    url = f"https://moonlightclues.com/disease/{slug}"
    head = disease_page._head("Example | Moonlight", description, url, "index", share=True)
    meta = _META.findall(head)
    og = _OG.findall(head)
    assert meta == og == [disease_page.esc(description)]
    assert head.count('<meta name="description"') == 1
    assert head.count('<meta property="og:description"') == 1


def test_the_ipex_row_gets_the_trials_only_sentence(monkeypatch):
    title3_restore.off(monkeypatch)
    row = _row(id="MONDO_0010580",
               name="immune dysregulation-polyendocrinopathy-enteropathy-X-linked syndrome",
               slug="immune-dysregulation-polyendocrinopathy-enteropathy-x-linked-syndrome",
               approved_wider=1, trials_tab=3)
    shown = disease_page.display_name(row["id"], row["name"])
    title, description = title_and_description(row)
    assert title.endswith(f" | {disease_page.BRAND}")
    assert description == disease_page.SEO4_T.format(name=disease_page._mid_sentence(shown, row["name"]))
    assert len(description) < LIMIT
    _both_tags(description, row["slug"])


def test_the_evans_row_gets_the_override_trials_sentence(monkeypatch):
  # Evans has a TITLE3 override; description still follows SEO4.
    row = _row(id="MONDO_0016030", name="Evans syndrome", slug="evans-syndrome",
               approved_wider=1, trials_tab=2)
    title, description = title_and_description(row)
    assert description == disease_page.SEO4_T.format(name="Evans syndrome")
    _both_tags(description, row["slug"])


def test_a_page_with_no_approvals_or_trials_gets_the_none_sentence():
    row = _row(id="MONDO_0005148", name="gout", slug="gout", approved_wider=2, trials_tab=0)
    shown = disease_page.display_name(row["id"], row["name"])
    _, description = title_and_description(row)
    assert description == disease_page.SEO4_NONE.format(name=disease_page._mid_sentence(shown, row["name"]))


def test_a_long_name_trials_only_title_is_shortened(monkeypatch):
    title3_restore.off(monkeypatch)
    row = _row(id="MONDO_0007964", name="melanoma, cutaneous malignant, susceptibility to, 2",
               slug="melanoma-cutaneous-malignant-susceptibility-to-2", trials_tab=1)
    shown = disease_page.display_name(row["id"], row["name"])
    title, description = title_and_description(row)
    assert title == shown
    assert description == disease_page.SEO4_T.format(name=disease_page._mid_sentence(shown, row["name"]))
    _both_tags(description, row["slug"])
