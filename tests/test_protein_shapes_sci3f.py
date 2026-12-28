"""Ticket SCI3f step 2. A still for every science protein whose canonical AlphaFold DB
model covers the whole UniProt 2026_04 sequence. The 968 committed backbone files stay
in git and byte for byte. The other backbones are one pinned archive, unpacked at image
build. DPM1 gains a shape, from the small fixture. NBPF14 (Q5TI25) is a partial model
and stays without one.

No network. protein_shapes_fetch.http_download is replaced. The real
protein_shape_ids.json, the committed protein_shapes/ folder, and protein_science.json.gz.
The two pages are drawn from one-protein proteins.sqlite files written by the build's own writer.
"""

import hashlib
import io
import json
import pathlib
import sys
import tarfile
from unittest.mock import patch

from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402

from moonlight import api, protein_page, protein_science, protein_shape, protein_shapes_fetch, science_box, shape3d  # noqa: E402

ROOT = helper.ROOT
PP1 = helper.load_script("build_proteins")
IDS = ROOT / "moonlight" / "protein_shape_ids.json"
SHAPES = ROOT / "moonlight" / "protein_shapes"
HASHES = ROOT / "tests" / "fixtures" / "sci3f" / "original_968.sha256"
DPM1_FILE = ROOT / "tests" / "fixtures" / "sci3f" / "O60762.csv.gz"
PIN = ROOT / "moonlight" / "protein_shapes_v6.pin.json"
AF_PIN = ROOT / "moonlight" / "shape3d" / "pin.json"

# The GitHub pre-release shapes-v6-1 holds these values.
RELEASE_PIN = {
    "sha256": "9c0897515ae5ba2562ee77cec26f22274dee71cfbd7444196dcda052da7466e4",
    "bytes": 100280320,
    "files": 10992,
    "source": "AlphaFold DB v6 canonical models AF-{accession}-F1, CC BY 4.0. Backbone CSV gzip, same format as moonlight/protein_shapes/.",
    "licence": "CC-BY-4.0",
    "date": "2026-12-28",
}

DPM1 = {"id": "ENSG00000000419", "slug": "dpm1", "symbol": "DPM1", "name": "DPM1",
        "uniprot_id": "O60762"}
NBPF14 = {"id": "ENSG00000270629", "slug": "nbpf14", "symbol": "NBPF14", "name": "NBPF14",
          "uniprot_id": "Q5TI25"}
SAMPLE = ["P05067", "P04150", "P00533", "P35354", "Q13873", "O14561"]


def _ids():
    return json.loads(IDS.read_text(encoding="utf-8"))["ids"]


def _db(tmp_path, row):
    path = tmp_path / f"{row['slug']}.sqlite"
    PP1.write_rows(path, {row["id"]: {
        "id": row["id"], "slug": row["slug"], "symbol": row["symbol"], "name": row["name"],
        "sentence": "", "level": "listed", "uniprot_id": row["uniprot_id"],
        "diseases": [], "medicines": [], "clues": [],
    }}, {"release": "26.12", "copy_built": "2026-12-06T23:31:57Z"})
    return path


def _open(monkeypatch, path):
    monkeypatch.setenv(protein_shape.SETTING, "1")
    monkeypatch.setenv(protein_science.SETTING, "1")
    monkeypatch.setenv(protein_page.FILE_ENV, str(path))
    monkeypatch.delenv(protein_page.SHAPE_IDS_ENV, raising=False)
    monkeypatch.setattr(api, "_proteins", protein_page.Proteins.open(path))
    monkeypatch.setattr(api, "_protein_medicines", None)
    monkeypatch.setattr(api, "_pages", None)


def _tar_bytes(name, body):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        info = tarfile.TarInfo(name=name)
        info.size = len(body)
        info.mtime = 0
        info.uid = 0
        info.gid = 0
        info.uname = ""
        info.gname = ""
        info.mode = 0o644
        tar.addfile(info, io.BytesIO(body))
    return buf.getvalue()


def _pin(tmp_path, body, **changes):
    found = {"sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body), "files": 1,
             "source": RELEASE_PIN["source"], "licence": "CC-BY-4.0", "date": "2026-12-28"}
    found.update(changes)
    path = tmp_path / "pin.json"
    path.write_text(json.dumps(found), encoding="utf-8")
    return path


def _serve(body):
    def fake(url, out, max_bytes):
        assert url == protein_shapes_fetch.URL
        if len(body) > max_bytes:
            raise protein_shapes_fetch.FetchError(f"more than {max_bytes} bytes")
        out.write(body)
    return fake


def test_the_committed_pin_equals_the_release_pin():
    assert json.loads(PIN.read_text(encoding="utf-8")) == RELEASE_PIN
    assert protein_shapes_fetch.read_pin(PIN) == RELEASE_PIN
    assert protein_shapes_fetch.URL == (
        "https://storage.googleapis.com/moonlight-clues-data/shapes/protein_shapes_v6.tar")


def test_the_original_968_files_are_byte_identical():
    lines = [line for line in HASHES.read_text(encoding="utf-8").splitlines() if line]
    assert len(lines) == 968
    same = 0
    for line in lines:
        digest, name = line.split("  ", 1)
        path = SHAPES / name
        assert path.is_file(), name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, name
        same += 1
    assert same == 968
    assert len(list(SHAPES.glob("*.csv.gz"))) == 968


def test_counts_are_pinned():
    ids = _ids()
    files = sorted(p.name for p in SHAPES.glob("*.csv.gz"))
    assert len(ids) == 11986
    assert len(set(ids.values())) == 11960
    assert len(files) == 968
    assert RELEASE_PIN["files"] == 10992
    assert 968 + RELEASE_PIN["files"] == 11960
    credit = (SHAPES / "CREDIT.txt").read_text(encoding="utf-8")
    assert "This folder holds 968 files" in credit
    assert "11,960 files" in credit
    assert "CC-BY-4.0" in credit and "DeepMind" in credit


def test_dpm1_gains_a_shape_and_nbpf14_stays_without(tmp_path, monkeypatch):
    ids = _ids()
    assert ids[DPM1["id"]] == "O60762"
    assert not (SHAPES / "O60762.csv.gz").exists()
    shapes = tmp_path / "shapes"
    shapes.mkdir()
    (shapes / "O60762.csv.gz").write_bytes(DPM1_FILE.read_bytes())
    monkeypatch.setenv("MOONLIGHT_SHAPES_DIR", str(shapes))
    rows = protein_shape.load("O60762")
    science = protein_science.row_for_slug("dpm1")
    assert rows is not None and science is not None
    assert len(rows) == science["length"] == 260
    assert science["sites"]

    assert NBPF14["id"] not in ids
    assert protein_shape.load("Q5TI25") is None
    assert not (SHAPES / "Q5TI25.csv.gz").exists()
    partial = protein_science.row_for_slug("nbpf14")
    assert partial is not None and partial["uniprot_id"] == "Q5TI25" and partial["length"] == 2988

    _open(monkeypatch, _db(tmp_path, DPM1))
    page = TestClient(api.app).get("/protein/dpm1?box=science").text
    assert '<figure class="ps"' in page
    assert "View in 3D" in page
    assert 'id="shape-3d-open"' in page
    assert "Show on the shape" in page
    assert 'id="sci-show-shape"' in page
    assert science_box.can_show(science, 260)

    monkeypatch.delenv("MOONLIGHT_SHAPES_DIR", raising=False)
    _open(monkeypatch, _db(tmp_path, NBPF14))
    left = TestClient(api.app).get("/protein/nbpf14?box=science").text
    assert "<figure" not in left
    assert "View in 3D" not in left
    assert "Show on the shape" not in left
    assert 'id="shape-3d-open"' not in left
    assert 'id="sci-show-shape"' not in left
    assert 'class="prot-hero no-shape"' in left
    assert protein_page.shape_figure({"id": NBPF14["id"], "symbol": "NBPF14"}) == ""
    assert shape3d.block_html(None, "NBPF14") == ""


def test_a_wrong_sha256_unpacks_nothing(tmp_path):
    body = _tar_bytes("O60762.csv.gz", DPM1_FILE.read_bytes())
    out = tmp_path / "shapes"
    out.mkdir()
    kept = out / "P04150.csv.gz"
    kept.write_bytes(b"kept")
    with patch.object(protein_shapes_fetch, "http_download", side_effect=_serve(body)):
        code = protein_shapes_fetch.main(["--pin", str(_pin(tmp_path, body, sha256="0" * 64)),
                                          "--out", str(out)])
    assert code != 0
    assert sorted(p.name for p in out.iterdir()) == ["P04150.csv.gz"]
    assert kept.read_bytes() == b"kept"


def test_a_right_pin_unpacks_beside_the_committed_file(tmp_path):
    body = _tar_bytes("O60762.csv.gz", DPM1_FILE.read_bytes())
    out = tmp_path / "shapes"
    out.mkdir()
    kept = out / "P04150.csv.gz"
    kept.write_bytes(b"kept")
    with patch.object(protein_shapes_fetch, "http_download", side_effect=_serve(body)):
        code = protein_shapes_fetch.main(["--pin", str(_pin(tmp_path, body)), "--out", str(out)])
    assert code == 0
    assert (out / "O60762.csv.gz").read_bytes() == DPM1_FILE.read_bytes()
    assert kept.read_bytes() == b"kept"


def test_an_archive_member_that_is_already_there_leaves_the_committed_file(tmp_path):
    body = _tar_bytes("P04150.csv.gz", b"from the archive")
    out = tmp_path / "shapes"
    out.mkdir()
    kept = out / "P04150.csv.gz"
    kept.write_bytes(b"committed")
    with patch.object(protein_shapes_fetch, "http_download", side_effect=_serve(body)):
        code = protein_shapes_fetch.main(["--pin", str(_pin(tmp_path, body)), "--out", str(out)])
    assert code == 0
    assert kept.read_bytes() == b"committed"
    assert sorted(p.name for p in out.iterdir()) == ["P04150.csv.gz"]


def test_the_daily_alphafold_check_still_samples_six_accessions():
    pin = json.loads(AF_PIN.read_text(encoding="utf-8"))
    assert pin["alphafold"]["sample"] == SAMPLE
    assert len(pin["alphafold"]["sample"]) == 6
