"""Ticket LIST1, MAIN 9's ruling (6 Dec): the line on an unlisted page.

An unlisted page on moonlight/not_diseases.json says, in place of W202:
"{Name} is a {kind} in the research data, not a disease, so Moonlight does not list it with the diseases."
Every other unlisted page keeps W202 unchanged. (UNSIGNED words, on Kashish's sheet.)

The pages are drawn by the app from P6's own small pages file (P4's build of the 26.09 proof cut, no
network); the two LIST1 rows are copies of P6's kept-but-unlisted row with a new id, address and name.
"""

import json
import sqlite3

import pytest

from moonlight import disease_page
from test_disease_page_p6 import KEPT, KEPT_SLUG, W202_START, built, get, pytestmark, site, text_of  # noqa: F401

ROWS = {"GO_0007613": ("memory", "memory"), "EFO_0009518": ("complication", "complication")}


@pytest.fixture(scope="module", autouse=True)
def list1_rows(built):
    lite = sqlite3.connect(built["pages"])
    lite.row_factory = sqlite3.Row
    base = dict(lite.execute("select * from page where id = ?", (KEPT,)).fetchone())
    for disease_id, (slug, name) in ROWS.items():
        facts = json.loads(base["facts"])
        facts["disease"] = {"id": disease_id, "name": name}
        row = dict(base, id=disease_id, slug=slug, name=name, facts=json.dumps(facts))
        lite.execute(f"insert into page ({','.join(row)}) values ({','.join('?' * len(row))})", list(row.values()))
    lite.commit()
    lite.close()


@pytest.mark.parametrize("slug, line", [
    ("memory", "Memory is a process in the research data, not a disease, so Moonlight does not list it with the diseases."),
    ("complication", "Complication is a label in the research data, not a disease, so Moonlight does not list it "
                     "with the diseases."),
])
def test_the_line_on_an_unlisted_process_or_label(site, slug, line):
    r, page = get(site, "/disease/" + slug)
    assert r.status_code == 200 and r.headers["x-robots-tag"] == "noindex"
    assert line in text_of(page)
    assert W202_START not in page


def test_an_ordinary_unlisted_disease_page_keeps_its_line(site):
    r, page = get(site, "/disease/" + KEPT_SLUG)
    assert W202_START + "pulmonary arterial hypertension associated with connective tissue disease, so this " \
        "page is not listed on search engines." in text_of(page)
    assert "in the research data, not a disease" not in page


def test_the_trait_word_is_lower_case():
    assert disease_page.unlisted_line("EFO_0004335", "short-term memory") == (
        "Short-term memory is a trait in the research data, not a disease, so Moonlight does not list it "
        "with the diseases.")


def test_the_line_uses_dn2s_display_name(monkeypatch):
    """MAIN 9: the line names the page with disease_page.display_name, so it never disagrees with DN2."""
    monkeypatch.setattr(disease_page, "_display_names", lambda: {"GO_0007613": "Memory (the brain process)"})
    assert disease_page.unlisted_line("GO_0007613", "memory") == (
        "Memory (the brain process) is a process in the research data, not a disease, so Moonlight does not "
        "list it with the diseases.")
    assert disease_page.unlisted_line("GO_0007613", "memory") == disease_page.W_LIST1.format(
        name=disease_page.display_name("GO_0007613", "memory"), kind="process")
