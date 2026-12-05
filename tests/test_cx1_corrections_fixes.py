"""Ticket CX1. /corrections has the theme script once and a meta description;
/medicines landing has its meta description. No network."""
from moonlight import corrections_page, disease_index, medicine_page

CORRECTIONS = "Every change Moonlight has made by hand to its data, each with its reason and source."
MEDICINES = ("Medicines, A to Z, each with the diseases it is approved for, its trials and new clues, "
             "from public research data.")


def test_corrections_theme_script_once_and_description():
    page = corrections_page.page_html()
    assert page.count("var d=document.documentElement") == 1
    assert f'<meta name="description" content="{CORRECTIONS}">' in page


def test_medicines_landing_description():
    kind = medicine_page.INDEX_KIND
    assert kind.landing_description == MEDICINES
    assert kind.letter_description is None
