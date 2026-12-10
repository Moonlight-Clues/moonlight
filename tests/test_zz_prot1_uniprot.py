"""Ticket PROT1. Every protein page and MCP answer shows the protein's UniProt id.

The id is the Swiss-Prot accession Open Targets 26.12 names in target proteinIds
(source uniprot_swissprot), when it names exactly one. protein_shape_ids.json stays
the list of shape drawings. TAFAZZIN (ENSG00000102125, /protein/tafazzin) is the
worked example: the accession is Q16635, and Open Targets' function text is kept
out by the 200-character rule, so the page has no "In UniProt's words" line.

No network. The TAFAZZIN target is fixtures/prot1/tafazzin_target.json, saved from
Open Targets 26.12. The small site is MED3's, for the build wiring only.
"""

import json
import pathlib
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402

from moonlight import api, data_json, mcp_server, ot_copy, protein, protein_page, protein_shape  # noqa: E402

PP1 = helper.load_script("build_proteins")
MP2 = helper.load_script("build_medicines")
FACTS = pathlib.Path(__file__).resolve().parent / "fixtures" / "medicine_facts_26_09.json"

ROOT = helper.ROOT
TAFAZZIN = "ENSG00000102125"
NR3C1 = "ENSG00000113580"
FIXTURE = ROOT / "fixtures" / "prot1" / "tafazzin_target.json"
UNIPROT_FILE = ROOT / "moonlight" / "protein_uniprot.json"
SHAPE_FILE = ROOT / "moonlight" / "protein_shape_ids.json"


def _target():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _file():
    return json.loads(UNIPROT_FILE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("prot1")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, clue_links=links)
    medicines = folder / "medicines.sqlite"
    MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
              facts=FACTS, addresses=MP2.DEFAULT_ADDRESSES)
    proteins = folder / "proteins.sqlite"
    PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "folder": folder}


def _tafazzin_db(tmp_path, accession):
    """A proteins.sqlite with one TAFAZZIN row, written by the build's own writer."""
    path = tmp_path / "proteins.sqlite"
    rows = {TAFAZZIN: {
        "id": TAFAZZIN, "slug": "tafazzin", "symbol": "TAFAZZIN",
        "name": _target()["approvedName"], "sentence": protein.sentence(_target()["functionDescriptions"]),
        "level": "listed", "uniprot_id": accession,
        "diseases": [], "medicines": [], "clues": [],
    }}
    PP1.write_rows(path, rows, {"release": "26.12", "copy_built": "2026-12-06T23:31:57Z"})
    return path


def _open(monkeypatch, path):
    monkeypatch.setenv(protein_shape.SETTING, "1")
    monkeypatch.setenv(data_json.SETTING, "1")
    monkeypatch.setenv(protein_page.FILE_ENV, str(path))
    monkeypatch.delenv(api.MEDICINE_PAGES_SETTING, raising=False)
    monkeypatch.delenv(api.ONE_SEARCH_SETTING, raising=False)
    proteins = protein_page.Proteins.open(path)
    monkeypatch.setattr(api, "_proteins", proteins)
    monkeypatch.setattr(api, "_protein_medicines", None)
    monkeypatch.setattr(api, "_pages", None)
    return proteins


# ---------------------------------------------------------------- the accession rule

def test_one_swissprot_accession_is_kept_and_two_are_not_guessed():
    target = _target()
    assert target["id"] == TAFAZZIN and target["approvedSymbol"] == "TAFAZZIN"
    assert PP1.one_swissprot(target["proteinIds"]) == "Q16635"
    assert PP1.one_swissprot([{"id": "P11111", "source": "uniprot_swissprot"},
                              {"id": "Q22222", "source": "uniprot_swissprot"}]) is None
    assert PP1.one_swissprot([{"id": "A0A087WWD5", "source": "uniprot_trembl"}]) is None
    assert PP1.one_swissprot(None) is None


def test_the_pinned_file_names_q16635_and_the_shape_list_does_not():
    data = _file()
    assert data["ticket"] == "PROT1" and data["release"] == "26.12"
    assert data["ids"][TAFAZZIN] == "Q16635"
    assert PP1.one_swissprot(_target()["proteinIds"]) == data["ids"][TAFAZZIN]
    shapes = json.loads(SHAPE_FILE.read_text(encoding="utf-8"))["ids"]
    assert TAFAZZIN not in shapes
    # A shape file's accession is that protein's one Swiss-Prot id. Two Swiss-Prot
    # ids are not guessed, even when a shape file picked one of them.
    for ensembl, accession in shapes.items():
        if ensembl in data["ids"]:
            assert data["ids"][ensembl] == accession
        else:
            assert ensembl in data["more_than_one"] and accession in data["more_than_one"][ensembl]
    assert set(data["ids"]) & set(data["more_than_one"]) == set()


def test_open_targets_has_tafazzin_s_text_and_the_200_character_rule_drops_it():
    """The copy and the saved 26.12 answer hold the same text. The first sentence is
    longer than 200 characters, so protein.sentence returns None and no line is written."""
    texts = _target()["functionDescriptions"]
    assert texts and texts[0].startswith("Acyltransferase required to remodel")
    assert protein.sentence(texts) is None
    assert len(texts[0]) > protein.LIMIT


# ---------------------------------------------------------------- the page and the MCP answer

def test_the_tafazzin_page_shows_q16635_and_no_uniprot_sentence(tmp_path, monkeypatch):
    path = _tafazzin_db(tmp_path, _file()["ids"][TAFAZZIN])
    _open(monkeypatch, path)
    page = TestClient(api.app).get("/protein/tafazzin").text
    assert f'<p class="uniprot" id="uniprot-id"><span class="lab">{protein_page.P10}</span> Q16635</p>' in page
    assert protein_page.W91 not in page
    assert protein_page.UNIPROT_CREDIT not in page
    assert "For learning and research exploration, not medical advice." in page
    assert "<h1 id=\"protein-title\">TAFAZZIN</h1>" in page
    # The shape list is not where the id comes from: a different accession pinned there
    # does not replace Q16635, and it is not drawn (no file).
    monkeypatch.setattr(protein_page, "shape_ids", lambda path=None: {TAFAZZIN: "P99999"})
    row = protein_page.Proteins.open(path).by_slug("tafazzin")
    drawn = protein_page.render(row, {"release": "26.12"}, medicines=None, pages=None)
    assert "Q16635" in drawn and "P99999" not in drawn


def test_moonlight_get_protein_tafazzin_returns_uniprot_id_q16635(tmp_path, monkeypatch):
    path = _tafazzin_db(tmp_path, "Q16635")
    _open(monkeypatch, path)
    monkeypatch.setattr(protein_page, "shape_ids", lambda path=None: {})
    answer = mcp_server.protein_answer("TAFAZZIN")
    assert answer["uniprot_id"] == "Q16635"
    assert answer["id"] == TAFAZZIN and answer["name"] == "TAFAZZIN"
    assert answer["url"].endswith("/protein/tafazzin")


def test_a_build_without_the_file_stores_no_uniprot_id(built):
    lite = sqlite3.connect(built["proteins"])
    count = lite.execute("select count(*) from protein_uniprot").fetchone()[0]
    lite.close()
    assert count == 0
    row = protein_page.Proteins.open(built["proteins"]).by_id(NR3C1)
    assert row["uniprot_id"] is None


def test_the_build_stores_the_file_s_accession_and_refuses_another_release(built, tmp_path):
    release = ot_copy.Copy(built["cut"]).release
    path = tmp_path / "uniprot.json"
    path.write_text(json.dumps({
        "ticket": "PROT1", "release": release,
        "ids": {NR3C1: "P04150"},
        "more_than_one": {"ENSG00000110680": ["P01258", "P06881"]},
    }), encoding="utf-8")
    out = tmp_path / "proteins.sqlite"
    record = PP1.build(built["pages"], built["medicines"], built["cut"], out,
                       log=lambda line: None, uniprot=path)
    assert record["uniprot_ids"] == "1"
    row = protein_page.Proteins.open(out).by_id(NR3C1)
    assert row["uniprot_id"] == "P04150"
    other = protein_page.Proteins.open(out).by_slug("bmpr2")
    assert other is not None and other["uniprot_id"] is None
    wrong = tmp_path / "wrong.json"
    wrong.write_text(json.dumps({"ticket": "PROT1", "release": "00.00", "ids": {NR3C1: "P04150"}}),
                     encoding="utf-8")
    with pytest.raises(PP1.BuildError):
        PP1.build(built["pages"], built["medicines"], built["cut"], tmp_path / "no.sqlite",
                  log=lambda line: None, uniprot=wrong)
    assert not (tmp_path / "no.sqlite").exists()
