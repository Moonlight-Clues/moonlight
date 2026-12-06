"""Ticket BTN1: protein page Print / New search matches medicine page — underlined links at 540 px
and below, boxed buttons from 541 px. Screen only."""

import re

import pytest

from moonlight import disease_page, medicine_page, protein_page

from test_protein_pages_pp2 import built, helper, site  # noqa: F401

pytestmark = helper.MARKS


def test_protein_top_pair_uses_the_same_top_actions_class_as_medicine(site):
    protein = site.get("/protein/nr3c1").text
    medicine = site.get("/medicine/binimetinib").text
    assert 'class="page-actions top-actions"' in protein
    assert disease_page.top_actions(True) in medicine
    assert 'class="page-actions top"' not in protein


def test_protein_css_does_not_force_boxed_buttons_over_top_actions():
    """The old protein-only flex rules fought disease_page's 540 px phone rule."""
    assert "#found>.page-actions.top" not in protein_page.PROTEIN_CSS


def test_both_pages_carry_disease_pages_540_px_top_actions_rule(site):
    for response in (site.get("/protein/nr3c1"), site.get("/medicine/binimetinib")):
        assert response.status_code == 200
        html = response.text
        block = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
        rule = re.search(
            r"@media\(max-width:540px\)\{\s*\.page-actions\.top-actions\{.*?\n\}", block, re.S
        )
        assert rule and "text-decoration:underline" in rule.group(0)
        assert "border:0" in rule.group(0) and "background:none" in rule.group(0)