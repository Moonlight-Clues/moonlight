"""Ticket BTN1. On the protein page, the top Print / New search pair should match the medicine
page: underlined links on phones (540 px and below), boxed buttons from 541 px up. Disease pages
are untouched. Screen only.

The medicine page draws its top pair with the disease page's ``top_actions`` helper, so its
container carries the ``page-actions top-actions`` class. The disease page's CSS holds one phone
rule for ``.page-actions.top-actions`` (max-width:540px) that turns the pair into underlined text
links; above 540 px the same class keeps the bordered button look. The protein page used its own
``page-actions top`` class and its own all-widths CSS for it, so it never picked up the phone rule
and showed boxed buttons at every width. This ticket makes the protein page use the medicine
page's class and drops its own all-widths override, so the same phone rule reaches it.
"""

import re
import sys

import pytest

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402

from test_protein_pages_pp2 import _client, built, helper  # noqa: E402,F401

from moonlight import disease_page, medicine_page, protein_page  # noqa: E402

pytestmark = helper.MARKS


@pytest.fixture
def site(built, monkeypatch):
    yield _client(built, monkeypatch)
    from moonlight import api, ot_copy
    ot_copy.forget()
    api.forget_answers()


def _top_actions_block(page_text):
    """The first .page-actions element in the page (the top pair), whole."""
    start = re.search(r'<div\b[^>]*\bclass="page-actions[^"]*"[^>]*>', page_text)
    assert start, "no page-actions block"
    depth, pos = 0, start.start()
    for m in re.finditer(r"<(/?)div\b[^>]*>", page_text[pos:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return page_text[pos:pos + m.end()]
    raise AssertionError("unterminated page-actions block")


def test_the_protein_page_s_top_pair_uses_the_medicine_page_s_class(site):
    medicine = site.get("/medicine/binimetinib").text
    protein = site.get("/protein/nr3c1").text
    med_block = _top_actions_block(medicine)
    pro_block = _top_actions_block(protein)
    # The medicine page's top pair carries the shared class.
    assert 'class="page-actions top-actions"' in med_block
    # The protein page now carries the same class, so the disease page's phone rule reaches it.
    assert 'class="page-actions top-actions"' in pro_block


def test_the_protein_page_s_top_pair_keeps_the_same_words_and_ids(site):
    protein = site.get("/protein/nr3c1").text
    block = _top_actions_block(protein)
    assert 'id="page-actions"' in block
    assert f'id="print-page" hidden>{protein_page.PRINT}</button>' in block
    assert f'<a class="ghost-btn new-search" href="/">{protein_page.NEW_SEARCH}</a>' in block
    assert protein.count('class="ghost-btn new-search"') == 1


def test_the_protein_page_no_longer_overrides_the_pair_at_every_width():
    # The old all-widths rule for the protein page's own .page-actions.top class is gone.
    assert ".page-actions.top" not in protein_page.PROTEIN_CSS
    # The disease page's phone rule (underlined links at 540 px and below) still exists and
    # targets the shared class, so it now applies to the protein page too.
    rule = re.search(r"@media\(max-width:540px\)\{\s*\.page-actions\.top-actions\{.*?\n\}",
                     disease_page.NEW_CSS, re.S).group(0)
    assert "text-decoration:underline" in rule
    assert "border:0" in rule or "border:0;" in rule or "border:0 " in rule


def test_disease_pages_are_untouched(site):
    disease = site.get("/disease/pulmonary-arterial-hypertension").text
    block = _top_actions_block(disease)
    assert 'class="page-actions top-actions"' in block