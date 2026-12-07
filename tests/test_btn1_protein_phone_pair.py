"""Ticket BTN1. On the protein page, Print and New search match the medicine page.

The medicine page's top pair (disease_page.top_actions) carries the top-actions class, and the one
shared rule in disease_page.NEW_CSS styles it: on a phone (540 px and below) two small underlined
text links on the crumb line's own right side; from 541 px up, boxed buttons. The protein page's
pair showed the boxed buttons at every width. BTN1's ruling: the protein page copies the medicine
page's 540 px phone rule, so both show underlined links on phones and boxed buttons on desktop.
Disease pages are untouched. No wording change. Screen only (printing is out of scope).

No pin covers this pair (med3 pins are disease pages only; no protein page has a pin), so nothing
is re-pinned. The proof below shows the change reaches the protein page alone.

EXAMPLE (each line below is a test; saved answers only, no network):
- The protein page's top pair carries the same top-actions class as the medicine page's pair.
- The 540 px phone rule on the protein page is the medicine page's own rule, byte for byte.
- The protein page no longer keeps its own always-on boxed rules for the pair.
- At 340 px and below the protein crumbs take the same 44 px room a medicine page's do.
- The pair keeps its place under the title, its ids, its words and its one New search link.
- Disease pages keep their own top-actions markup and the shared phone rule; nothing else changes.
"""

import re

import pytest

from test_protein_pages_pp2 import NR3C1, _client, built, element, full_medicine_pages_on, helper  # noqa: F401

from moonlight import api, disease_page, ot_copy, protein_page

pytestmark = helper.MARKS

# The shared phone rule's own block, found the way AF3's test finds it in disease_page.NEW_CSS.
PHONE = re.compile(r"@media\(max-width:540px\)\{\s*\.page-actions\.top-actions\{.*?\n\}", re.S)
# The protein page used to style the pair with this selector at every width.
OWN = "#found>.page-actions.top"
# Room under the crumbs when the pair wraps at 340 px (medicine pages already have the med-head form).
WRAP = "@media(max-width:340px){body:has(.top-actions .ghost-btn):has(.prot-head) .crumbs{margin-bottom:44px}}"


@pytest.fixture
def site(built, monkeypatch):  # noqa: F811  (PP-2's own fixture, with its teardown)
    yield _client(built, monkeypatch)
    ot_copy.forget()
    api.forget_answers()


def test_the_pair_carries_the_medicine_pages_top_actions_class(site):
    pair = element(site.get("/protein/nr3c1").text, "page-actions")
    assert 'class="page-actions top-actions"' in pair
    # the class the medicine page's top pair already carries
    assert 'class="page-actions top-actions"' in disease_page.top_actions()


def test_the_phone_rule_on_the_protein_page_is_the_medicine_pages_own_rule(site, built):
    slug = next(iter(full_medicine_pages_on(built, NR3C1).values()))["slug"]
    medicine = site.get(f"/medicine/{slug}").text
    rule = PHONE.search(medicine)
    assert rule, "the medicine page no longer serves the 540 px phone rule"
    # underlined links on a phone, not boxes
    assert "text-decoration:underline" in rule.group(0) and "border:0" in rule.group(0)
    protein = site.get("/protein/nr3c1").text
    assert PHONE.findall(protein) == [rule.group(0)]  # the one rule, byte for byte, and no second one
    assert rule.group(0) in disease_page.NEW_CSS  # the rule's own home, not a copy


def test_the_pages_own_always_on_boxed_rules_for_the_pair_are_gone():
    css = protein_page.PROTEIN_CSS
    assert OWN not in css, "the protein page still draws the pair with its own always-on boxed rules"
    assert WRAP in css  # at 340 px the protein crumbs keep the room the medicine page's label gets


def test_the_pair_keeps_its_place_ids_and_words(site):
    page = site.get("/protein/nr3c1").text
    title, actions = page.index('id="protein-title"'), page.index('id="page-actions"')
    assert title < actions < page.index('id="uniprot"')  # still under the title, before UniProt's sentence
    pair = element(page, "page-actions")
    assert f'id="print-page" hidden>{protein_page.PRINT}</button>' in pair  # shown by the script
    assert f'<a class="ghost-btn new-search" href="/">{protein_page.NEW_SEARCH}</a>' in pair
    assert page.count('class="ghost-btn new-search"') == 1  # no second pair, no wording change


def test_disease_pages_are_untouched(site):
    page = site.get("/disease/cushing-syndrome").text
    assert 'class="page-actions top-actions"' in page
    assert PHONE.search(page)
    assert OWN not in page  # the protein page's old selector never lands on a disease page
    assert WRAP not in page  # the protein-only wrap room stays off disease pages
