"""Ticket SCI1b (MAIN 14). The science data in the repo, its reader and its address.

moonlight/protein_science.json.gz is SCI1a's build, run once and committed; its sha256 and size are the
"committed" entry of moonlight/protein_science_pin.json. moonlight/protein_science.py reads it, and
/api/protein-science/<slug> answers a protein's row as JSON behind SCIENTIST_VIEW_ENABLED (off).

EXAMPLE: switch off, /api/protein-science/hbb is the plain 404. Switch on, it is HBB's row from the file
(ENSG00000244734, P68871, 147 amino acids). An unknown slug, or a protein with no row, is the plain 404.
No network: every outside connection is refused while these tests run.
"""

import gzip
import hashlib
import importlib.util
import json
import pathlib
import socket

import pytest
from fastapi.testclient import TestClient

from moonlight import api, protein_science

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "moonlight" / "protein_science.json.gz"
PIN = ROOT / "moonlight" / "protein_science_pin.json"
HBB = "ENSG00000244734"
PLAIN_404 = {"detail": "Not Found"}


def _builder():
    spec = importlib.util.spec_from_file_location("build_protein_science_sci1b",
                                                  ROOT / "scripts" / "build_protein_science.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _file_document() -> dict:
    return json.loads(gzip.decompress(DATA.read_bytes()).decode("utf-8"))


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("SCI1b: no outside call")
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


# ------------------------------------------------------------- 1. the switch

@pytest.mark.parametrize("value", [None, "", "0", "off", "no"])
def test_switch_off_is_the_plain_404(client, monkeypatch, value):
    if value is None:
        monkeypatch.delenv(protein_science.SETTING, raising=False)
    else:
        monkeypatch.setenv(protein_science.SETTING, value)
    answer = client.get("/api/protein-science/hbb")
    assert answer.status_code == 404
    assert answer.json() == PLAIN_404


def test_switch_off_does_not_read_the_file(client, monkeypatch):
    monkeypatch.delenv(protein_science.SETTING, raising=False)
    monkeypatch.setattr(protein_science, "read", lambda *a, **k: pytest.fail("read while off"))
    assert client.get("/api/protein-science/hbb").status_code == 404


# ------------------------------------------------------------- 2. HBB's answer is its row in the file

def test_hbb_answer_equals_its_row_in_the_file(client, on):
    answer = client.get("/api/protein-science/hbb")
    assert answer.status_code == 200
    assert answer.headers["content-type"].startswith("application/json")
    assert answer.headers["x-robots-tag"] == "noindex"
    row = _file_document()["proteins"][HBB]
    assert answer.json() == row
    assert row["protein_id"] == HBB and row["uniprot_id"] == "P68871"
    assert row["length"] == 147 and row["hgnc_id"] == "HGNC:4827" and row["alphafold_id"] == "P68871"
    assert [s["rank"] for s in row["structures"]] == list(range(1, len(row["structures"]) + 1))
    assert 1 <= len(row["structures"]) <= 5 <= row["structures_total"]
    assert [s["n"] for s in row["sites"]] == list(range(1, len(row["sites"]) + 1))


@pytest.mark.parametrize("slug", ["no-such-protein", "HBB", "hbb.json", HBB, "tp53", "ttn"])
def test_unknown_slug_or_no_row_is_the_plain_404(client, on, slug):
    answer = client.get(f"/api/protein-science/{slug}")
    assert answer.status_code == 404
    assert answer.json() == PLAIN_404


def test_tp53_and_ttn_have_a_slug_but_no_row():
    """Unlisted on 26.12 (SCI1a): they have a protein address, and no row in the file."""
    proteins = _file_document()["proteins"]
    slugs = json.loads((ROOT / "moonlight" / "protein_addresses.json").read_text(encoding="utf-8"))["slugs"]
    for protein_id, slug in (("ENSG00000141510", "tp53"), ("ENSG00000155657", "ttn")):
        assert slugs[protein_id] == slug and protein_id not in proteins


def test_every_row_has_a_slug():
    slugs = json.loads((ROOT / "moonlight" / "protein_addresses.json").read_text(encoding="utf-8"))["slugs"]
    assert set(_file_document()["proteins"]) <= set(slugs)


# ------------------------------------------------------------- 3. the file and its pin

def test_the_file_hash_matches_the_pin():
    pin = json.loads(PIN.read_text(encoding="utf-8"))
    committed = pin["committed"]
    data = DATA.read_bytes()
    assert committed["ticket"] == "SCI1b" and committed["path"] == "moonlight/protein_science.json.gz"
    assert hashlib.sha256(data).hexdigest() == committed["sha256"]
    assert len(data) == committed["bytes"]


def test_the_file_is_sci1a_build_of_the_pinned_uniprot_release():
    pin = json.loads(PIN.read_text(encoding="utf-8"))
    record = _file_document()["build"]
    assert record["ticket"] == "SCI1a"
    assert record["uniprot_release"] == pin["release"] == "2026_04"
    assert record["uniprot_sha256"] == pin["sha256"]
    assert record["open_targets_release"] == pin["open_targets_release"] == "26.12"
    assert int(record["rows"]) == len(_file_document()["proteins"])


def test_the_file_bytes_are_what_export_writes():
    """The same document always gives the same JSON, so the committed file's contents can be made again exactly.
    The unpacked JSON is compared, not the gzip bytes: those can differ between zlib builds."""
    assert gzip.decompress(_builder().json_bytes(_file_document())) == gzip.decompress(DATA.read_bytes())


def test_a_file_that_is_not_the_pinned_one_is_refused(tmp_path):
    other = tmp_path / "protein_science.json.gz"
    other.write_bytes(gzip.compress(b'{"build": {}, "proteins": {}}', mtime=0))
    with pytest.raises(protein_science.ProteinScienceError):
        protein_science.read(other)
    with pytest.raises(protein_science.ProteinScienceError):
        protein_science.read(tmp_path / "missing.json.gz")


def test_export_writes_the_file_and_its_pin(tmp_path):
    """SCI1a's own fixture build, exported: the pin's committed entry names the bytes written."""
    builder = _builder()
    sqlite_path = tmp_path / "science.sqlite"
    document = _file_document()
    builder.write(sqlite_path, {}, document["build"])
    pin_path = tmp_path / "pin.json"
    pin_path.write_text(PIN.read_text(encoding="utf-8"), encoding="utf-8")
    out = tmp_path / "protein_science.json.gz"
    committed = builder.export(sqlite_path, out, pin_path)
    data = out.read_bytes()
    assert committed == json.loads(pin_path.read_text(encoding="utf-8"))["committed"]
    assert committed["sha256"] == hashlib.sha256(data).hexdigest() and committed["bytes"] == len(data)
    assert json.loads(gzip.decompress(data)) == {"build": document["build"], "proteins": {}}
    assert protein_science.read(out, committed) == {"build": document["build"], "proteins": {}}


# ------------------------------------------------------------- 4. no outside call

def test_the_reader_makes_no_outside_call():
    text = (ROOT / "moonlight" / "protein_science.py").read_text(encoding="utf-8")
    for word in ("requests", "urllib", "http", "socket"):
        assert f"import {word}" not in text and f"from {word}" not in text


def test_the_image_does_not_download_uniprot():
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "build_protein_science" not in dockerfile
    assert "ftp.ebi.ac.uk/pub/databases/uniprot" not in dockerfile and "uniprot_sprot" not in dockerfile
