"""Ticket SCI3d step 2 (MAIN 18). The science file holds a row for every protein page UniProt can fill.

EXAMPLE: /api/protein-science/tp53 is 200 and TP53's row (P04637, 393 amino acids, four zinc sites).
IFNA1 has a protein page and no row: the API is the plain 404, and the page draws no For scientists box.
The committed file holds 12,207 rows. No network.
"""

import gzip
import json
import pathlib
import socket

import pytest
from fastapi.testclient import TestClient

from moonlight import api, protein_science, protein_shape, science_box

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "moonlight" / "protein_science.json.gz"
TP53 = "ENSG00000141510"
IFNA1 = "ENSG00000197919"
PLAIN_404 = {"detail": "Not Found"}


def _file_document() -> dict:
    return json.loads(gzip.decompress(DATA.read_bytes()).decode("utf-8"))


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("SCI3d: no outside call")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    protein_science._document.cache_clear()
    yield
    protein_science._document.cache_clear()


@pytest.fixture
def client():
    return TestClient(api.app)


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv(protein_science.SETTING, "1")


def test_tp53_is_present_with_the_reported_row(client, on):
    """P04637, 393 amino acids, four zinc binding sites, as SCI3d step 1 reported."""
    answer = client.get("/api/protein-science/tp53")
    assert answer.status_code == 200
    row = answer.json()
    assert row == _file_document()["proteins"][TP53]
    assert row["protein_id"] == TP53 and row["uniprot_id"] == "P04637"
    assert row["length"] == 393
    zinc = [s for s in row["sites"] if s.get("ligand") == "Zn(2+)"]
    assert len(zinc) == 4
    assert [s["start"] for s in zinc] == [176, 179, 238, 242]


def test_ifna1_has_a_page_and_no_row_so_the_api_is_404_and_the_page_has_no_box(client, on, monkeypatch):
    """IFNA1 shares P01562 with IFNA13, so the fill rule gives it no row."""
    slugs = json.loads((ROOT / "moonlight" / "protein_addresses.json").read_text(encoding="utf-8"))["slugs"]
    assert slugs[IFNA1] == "ifna1"
    assert IFNA1 not in _file_document()["proteins"]
    assert protein_science.row_for_slug("ifna1") is None
    answer = client.get("/api/protein-science/ifna1")
    assert answer.status_code == 404 and answer.json() == PLAIN_404
    assert science_box.html(protein_science.row_for_slug("ifna1"), "IFNA1") == ""
    monkeypatch.setenv(protein_shape.SETTING, "1")
    page = client.get("/protein/ifna1")
    if page.status_code == 200:
        assert 'id="for-scientists"' not in page.text and science_box.CSS not in page.text


def test_the_committed_file_holds_12207_rows():
    proteins = _file_document()["proteins"]
    assert len(proteins) == 12207
    assert int(_file_document()["build"]["rows"]) == 12207
