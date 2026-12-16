"""Ticket EA7a. Expanded access rows with gaps: a record whose register lists no condition.

EXAMPLE (MAIN 14, 15 Dec 2026):
- Seven shown records list no condition in the register and have no decided disease page, so all seven are under
  Other. Olpasiran, NCT07079267, is one of them.
- Their disease slot reads "Not given in the record" (the signed word expanded_access_page.WHO_NONE, reused), in the
  same muted style as the "who it covers" line, on the list page, in the disease and medicine page boxes and in the
  MCP answer and panel. No empty disease line anywhere.
- A record with a condition or a decided page is drawn as before.
No network: the pinned records file and made-up entries only.
"""

import dataclasses
import re

from moonlight import departments as dep
from moonlight import expanded_access as ea, expanded_access_box as box, expanded_access_mcp as mcp
from moonlight import expanded_access_page as eap

OLPASIRAN = "NCT07079267"
IBERDOMIDE = "NCT07434960"   # one of the seven, and it has a medicine page (CHEMBL3989927), so a medicine box shows it
SEVEN = {"NCT07968792", "NCT07895264", "NCT06362590", "NCT07647627", IBERDOMIDE, "NCT06994117", OLPASIRAN}


def _entry(nct):
    return next(e for e in ea.current().entries if e.nct == nct)


def _site():
    return eap.Site({}, {}, [(d.slug, d.name) for d in dep.departments()], {}, {})


def _with_condition(entry):
    return dataclasses.replace(entry, conditions=("Lipoprotein(a)",))


def test_seven_shown_records_list_no_condition_and_no_page_and_olpasiran_is_one():
    gaps = {e.nct for e in ea.current().entries if not e.conditions and not e.disease_ids}
    assert gaps == SEVEN


def test_all_seven_are_under_other_on_the_list_page():
    site = _site()
    for nct in SEVEN:
        assert eap.departments_of(_entry(nct), site) == ()


def test_the_word_is_the_signed_who_none():
    assert eap.WHO_NONE == "Not given in the record"


def test_list_page_row_says_not_given_in_the_muted_style():
    html = eap.row(_entry(OLPASIRAN), _site())
    cell = re.search(r'<div class="ea-dis">(.*?)</div>', html).group(1)
    # EA7b (MAIN 14): the value sits under its "Disease" caption on phones
    assert cell == '<span class="ea-cap">Disease</span><span class="ea-gap">Not given in the record</span>'
    assert ".ea-gap{" in eap.CSS
    gap = re.search(r"\.ea-gap\{([^}]*)\}", eap.CSS).group(1)
    assert "color:var(--muted)" in gap and "font-size:12.5px" in gap


def test_no_list_page_row_has_an_empty_disease_cell():
    site = _site()
    for entry in ea.current().entries:
        assert '<div class="ea-dis"></div>' not in eap.row(entry, site)


def test_a_record_with_a_condition_is_drawn_as_before():
    html = eap.row(_with_condition(_entry(OLPASIRAN)), _site())
    # EA7b (MAIN 14): under its caption, and muted as a disease with no page
    assert ('<div class="ea-dis"><span class="ea-cap">Disease</span><span class="ea-nolink">Lipoprotein(a)</span>'
            '</div>') in html
    assert "ea-gap" not in html


def test_the_box_row_says_not_given_in_the_muted_style():
    here = box.Here("medicine", ["CHEMBL3989927"], "Iberdomide", {}, {})
    html = box.row(_entry(IBERDOMIDE), here)
    assert '<div class="eab-dis"><span class="eab-gap">Not given in the record</span></div>' in html
    gap = re.search(r"\.eab-gap\{([^}]*)\}", box.CSS).group(1)
    assert "color:var(--muted)" in gap and "font-size:12.5px" in gap


def test_the_iberdomide_medicine_box_shows_it():
    assert IBERDOMIDE in [e.nct for e in box.for_medicine(ea.current(), ["CHEMBL3989927"])]


def test_no_box_row_has_an_empty_disease_cell():
    here = box.Here("disease", [], "", {}, {})
    for entry in ea.current().entries:
        assert '<div class="eab-dis"></div>' not in box.row(entry, here)


def test_the_mcp_row_says_not_given_and_names_no_disease():
    row = mcp.row(_entry(IBERDOMIDE), named=None)
    assert row["diseases"] == []
    assert row["diseases_note"] == "Not given in the record"


def test_an_mcp_row_with_a_disease_has_no_note():
    row = mcp.row(_with_condition(_entry(IBERDOMIDE)), named=None)
    assert row["diseases"] == ["Lipoprotein(a)"]
    assert "diseases_note" not in row


def test_the_panel_row_says_not_given_and_marks_it_muted():
    gap, = mcp.panel_rows([_entry(IBERDOMIDE)], named=None)
    assert gap["disease"] == "Not given in the record" and gap["disease_none"] is True
    full, = mcp.panel_rows([_with_condition(_entry(IBERDOMIDE))], named=None)
    assert full["disease"] == "Lipoprotein(a)" and full["disease_none"] is False


def test_the_panel_view_draws_a_none_disease_muted():
    from moonlight.app import expanded_access_view as view
    assert "disease_none" in view.SCRIPT
    gap = re.search(r"\.eav-gap\{([^}]*)\}", view.CSS).group(1)
    assert "color:var(--muted)" in gap and "font-size:12.5px" in gap
