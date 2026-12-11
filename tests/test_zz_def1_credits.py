"""Ticket DEF1. Credit the author of a disease description.

DESCRIPTION_CREDITS_ENABLED is off unless set. Off, the about block and an MCP
disease answer are the same bytes as before. On, Barth syndrome shows the
Orphanet line, Alzheimer disease shows the NCIt line, and an MCP answer for
Barth carries Orphanet's statement for an AI tool.
"""

import json
import pathlib

from moonlight import description_credits, disease_page, mcp_server

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "moonlight" / "description_credits.json"
BARTH = "MONDO_0010543"
ALZHEIMER = "MONDO_0004975"
OTHER = "MONDO_0005380"  # osteonecrosis: a credited definition, author other
BARTH_TEXT = ("Barth syndrome (BTHS) is an inborn error of phospholipid metabolism characterized by "
              "dilated cardiomyopathy (DCM), skeletal myopathy, neutropenia, growth delay and organic aciduria.")
ALZHEIMER_TEXT = ("A progressive, neurodegenerative disease characterized by loss of function and death of "
                  "nerve cells in several areas of the brain leading to loss of cognitive function such as "
                  "memory and language.")


def _as_main(description: str) -> str:
    """The about block main drew, from the same pieces, with no credit line."""
    also = '<p id="disease-also-called" class="also-called" hidden></p>'
    foot = (f'<div class="about-foot"><button id="about-more" class="about-more" type="button" '
            f'aria-expanded="false" aria-controls="disease-description disease-also-called" hidden>'
            f'{disease_page.SHOW_MORE}</button>'
            f'<p class="fine muted about-source">{disease_page.DESCRIPTION_SOURCE}</p></div>')
    text = (f'<div id="disease-about"><p id="disease-description" class="about-text">'
            f'{disease_page.esc(description)}</p>{foot}</div>')
    return (f'<div class="about described" id="about" data-slot="about-disease">{also}{text}</div>'
            f'{disease_page._ABOUT_FIT}')


def test_the_map_names_barth_and_alzheimer():
    data = json.loads(FILE.read_text(encoding="utf-8"))
    assert data["ot_release"] == "26.12"
    assert data["mondo"] == "2026-10-06"
    assert data["counts"] == {"orphanet": 3978, "ncit": 3624, "other": 4527}
    assert sum(data["counts"].values()) == len(data["authors"])
    assert data["authors"][BARTH] == "orphanet"
    assert data["authors"][ALZHEIMER] == "ncit"
    assert data["authors"][OTHER] == "other"
    assert set(data["authors"].values()) <= {"orphanet", "ncit", "other"}


def test_the_new_sentences_are_the_approved_ones_and_keep_the_banned_words_out():
    assert description_credits.ORPHANET_LINE == (
        "Description by Orphanet, a rare-disease database. "
        "© INSERM 1999. CC BY 4.0. http://www.orpha.net.")
    assert description_credits.NCIT_LINE == (
        "Description by the NCI Thesaurus. CC BY 4.0. National Cancer Institute.")
    assert description_credits.ORPHANET_AI == (
        "Based on Orphanet data; may not be a true reflection of it. Orphanet is not responsible for this answer.")
    for sentence in (description_credits.ORPHANET_LINE, description_credits.NCIT_LINE,
                     description_credits.ORPHANET_AI):
        lowered = sentence.lower()
        for word in ("free", "only", "broadest"):
            assert word not in lowered.split(), sentence
    assert "Source: Open Targets" == disease_page.DESCRIPTION_SOURCE


def test_switch_off_the_about_block_matches_main(monkeypatch):
    monkeypatch.delenv(description_credits.SETTING, raising=False)
    for disease_id, text in ((BARTH, BARTH_TEXT), (ALZHEIMER, ALZHEIMER_TEXT), (OTHER, "A bone disease.")):
        html = disease_page._about({"description": text}, disease_id)
        assert html == _as_main(text)
        assert "description-credit" not in html
        assert disease_page.DESCRIPTION_SOURCE in html


def test_switch_on_barth_shows_orphanet_and_alzheimer_shows_ncit(monkeypatch):
    monkeypatch.setenv(description_credits.SETTING, "1")
    barth = disease_page._about({"description": BARTH_TEXT}, BARTH)
    assert description_credits.ORPHANET_LINE in barth
    assert BARTH_TEXT in barth
    assert disease_page.DESCRIPTION_SOURCE in barth
    assert barth == _as_main(BARTH_TEXT).replace(
        "</p>" + '<div class="about-foot">',
        "</p>" + f'<p class="fine muted description-credit" style="margin:6px 0 0">'
        f'{description_credits.ORPHANET_LINE}</p><div class="about-foot">',
        1)
    alzheimer = disease_page._about({"description": ALZHEIMER_TEXT}, ALZHEIMER)
    assert description_credits.NCIT_LINE in alzheimer
    assert description_credits.ORPHANET_LINE not in alzheimer
    assert disease_page.DESCRIPTION_SOURCE in alzheimer
    other = disease_page._about({"description": "A bone disease."}, OTHER)
    assert other == _as_main("A bone disease.")
    blank = disease_page._about({"description": ""}, BARTH)
    assert "description-credit" not in blank


def test_switch_off_an_mcp_answer_is_the_same_dict(monkeypatch):
    monkeypatch.delenv(description_credits.SETTING, raising=False)
    sent = {"safety": "s", "kind": "disease", "id": BARTH, "name": "Barth syndrome"}
    monkeypatch.setattr(mcp_server, "_page_answer", lambda *args, **kwargs: (sent, "barth-syndrome"))
    assert mcp_server.disease_answer("Barth syndrome") is sent
    assert json.dumps(sent) == json.dumps(
        {"safety": "s", "kind": "disease", "id": BARTH, "name": "Barth syndrome"})


def test_switch_on_an_mcp_answer_for_barth_carries_the_statement(monkeypatch):
    monkeypatch.setenv(description_credits.SETTING, "1")
    sent = {"safety": "s", "kind": "disease", "id": BARTH, "name": "Barth syndrome"}
    monkeypatch.setattr(mcp_server, "_page_answer", lambda *args, **kwargs: (sent, "barth-syndrome"))
    got = mcp_server.disease_answer("Barth syndrome")
    assert got["orphanet_statement"] == description_credits.ORPHANET_AI
    assert got["id"] == BARTH and "orphanet_statement" not in sent
    alzheimer = {"safety": "s", "kind": "disease", "id": ALZHEIMER, "name": "Alzheimer disease"}
    monkeypatch.setattr(mcp_server, "_page_answer", lambda *args, **kwargs: (alzheimer, "alzheimer-disease"))
    assert "orphanet_statement" not in mcp_server.disease_answer("Alzheimer disease")
