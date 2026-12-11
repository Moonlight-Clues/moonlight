"""Ticket PROT3. Raise the UniProt first-sentence limit from 200 to 300 characters.

Shreshth, MAIN 12. protein.LIMIT is 300. Cleaning and the "In UniProt's words"
label stay as they are. TAFAZZIN (ENSG00000102125, /protein/tafazzin) is the
worked example: its first sentence is 273 characters, so the page now shows it.
A 301-character sentence is still dropped.

No network. The TAFAZZIN target is fixtures/prot1/tafazzin_target.json (PROT1).
"""

from fastapi.testclient import TestClient

from moonlight import api, protein, protein_page
from moonlight.disease_page import esc
from test_zz_prot1_uniprot import TAFAZZIN, _file, _open, _tafazzin_db, _target

TAFAZZIN_SENTENCE = (
    "Acyltransferase required to remodel newly synthesized phospholipid cardiolipin "
    "(1',3'-bis-[1,2-diacyl-sn-glycero-3-phospho]-glycerol or CL), a key component of "
    "the mitochondrial inner membrane, with tissue specific acyl chains necessary for "
    "adequate mitochondrial function.")


def test_the_limit_is_300_characters():
    assert protein.LIMIT == 300


def test_tafazzin_s_first_sentence_is_273_characters_and_is_kept():
    texts = _target()["functionDescriptions"]
    assert protein.sentence(texts) == TAFAZZIN_SENTENCE
    assert len(TAFAZZIN_SENTENCE) == 273
    assert 200 < len(TAFAZZIN_SENTENCE) <= protein.LIMIT


def test_the_tafazzin_page_shows_its_sentence(tmp_path, monkeypatch):
    path = _tafazzin_db(tmp_path, _file()["ids"][TAFAZZIN])
    _open(monkeypatch, path)
    page = TestClient(api.app).get("/protein/tafazzin").text
    assert (
        f'<p class="uniprot" id="uniprot"><span class="lab">{protein_page.W91}</span> '
        f"{esc(TAFAZZIN_SENTENCE)}</p>"
    ) in page
    assert protein_page.UNIPROT_CREDIT in page
    assert protein_page.W91 == "In UniProt's words:"
    assert "<h1 id=\"protein-title\">TAFAZZIN</h1>" in page
    assert "For learning and research exploration, not medical advice." in page


def test_a_300_character_sentence_is_shown_whole():
    whole = "A" + "b" * 298 + "."
    assert len(whole) == protein.LIMIT == 300
    assert protein.sentence([whole]) == whole


def test_a_301_character_sentence_is_still_dropped():
    whole = "A" + "b" * 299 + "."
    assert len(whole) == protein.LIMIT + 1 == 301
    assert protein.sentence([whole]) is None
    assert protein.sentence([whole + " A short second sentence."]) is None
