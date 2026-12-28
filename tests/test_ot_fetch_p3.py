"""Ticket P3: moonlight/moonlight_ot.sqlite is not in git; builds fetch it.

python -m moonlight.ot_fetch downloads the file named in moonlight/ot_pin.json
(written from ot/<release>/manifest.json), checks its size, its sha256, that
it opens, and that the release inside it is the pinned one, and only then
moves it into place. The network is never used: ot_fetch.http_download is
replaced. The file "downloaded" is a small copy built from
fixtures/ot_copy_p2/small_26_09.json (tests/test_ot_copy_p3.py).
"""

import hashlib
import importlib.util
import json
import pathlib
import sqlite3
from unittest.mock import patch

import pytest

from moonlight import ot_copy, ot_fetch, trials_fetch

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _builder():
    spec = importlib.util.spec_from_file_location("p3_copy", ROOT / "tests" / "test_ot_copy_p3.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_small_copy


@pytest.fixture(scope="module")
def body(tmp_path_factory):
    path = _builder()(tmp_path_factory.mktemp("built") / "moonlight_ot.sqlite")
    return path.read_bytes()


def write_pin(tmp_path, body, **changes):
    found = {"bucket": "a-bucket", "path": "ot/26.09/moonlight_ot.sqlite",
             "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body), "release": "26.09"}
    found.update(changes)
    path = tmp_path / "ot_pin.json"
    path.write_text(json.dumps(found), encoding="utf-8")
    return path


def serves(body, urls=None):
    def fake(url, out, max_bytes):
        if urls is not None:
            urls.append(url)
        if len(body) > max_bytes:
            raise trials_fetch.FetchError(f"more than {max_bytes} bytes")
        out.write(body)
    return fake


def run(tmp_path, pin_path, body, urls=None, out=True):
    dest = tmp_path / "moonlight" / "moonlight_ot.sqlite"
    dest.parent.mkdir(exist_ok=True)
    args = ["--pin", str(pin_path)] + (["--out", str(dest)] if out else [])
    with patch.object(ot_fetch, "http_download", side_effect=serves(body, urls)):
        code = ot_fetch.main(args)
    return code, dest


def left_in(folder):
    return sorted(p.name for p in folder.iterdir())


def test_the_pinned_copy_is_fetched_checked_and_put_in_place(tmp_path, body):
    # EXAMPLE: the pin names ot/26.09/moonlight_ot.sqlite; the file sent has
    # that size and sha256, opens, and says release 26.09 inside: it is in place.
    urls = []
    code, dest = run(tmp_path, write_pin(tmp_path, body), body, urls)
    assert code == 0
    assert urls == ["https://storage.googleapis.com/a-bucket/ot/26.09/moonlight_ot.sqlite"]
    assert dest.read_bytes() == body and left_in(dest.parent) == ["moonlight_ot.sqlite"]
    assert ot_copy.Copy(dest).release == "26.09"


@pytest.mark.parametrize("change, said", [
    (lambda b: b[:-1], "bytes"),
    (lambda b: b[:100] + bytes([b[100] ^ 1]) + b[101:], "sha256"),
])
def test_a_wrong_size_or_fingerprint_fails_and_leaves_nothing(tmp_path, body, change, said, capsys):
    pin_path = write_pin(tmp_path, body)
    code, dest = run(tmp_path, pin_path, change(body))
    assert code == 1 and said in capsys.readouterr().err
    assert left_in(dest.parent) == []


def test_a_file_that_does_not_open_fails(tmp_path, capsys):
    junk = b"not a database at all " * 100
    code, dest = run(tmp_path, write_pin(tmp_path, junk), junk)
    assert code == 1 and "does not open" in capsys.readouterr().err
    assert left_in(dest.parent) == []


def test_a_different_release_inside_fails_and_keeps_the_old_copy(tmp_path, body, capsys):
    other = tmp_path / "other.sqlite"
    other.write_bytes(body)
    con = sqlite3.connect(other)
    con.execute("update meta set value = '26.06' where key = 'release'")
    con.commit()
    con.close()
    changed = other.read_bytes()
    pin_path = write_pin(tmp_path, changed)  # size and sha256 right, release wrong
    dest = tmp_path / "moonlight" / "moonlight_ot.sqlite"
    dest.parent.mkdir()
    dest.write_bytes(b"the old copy")
    code, _ = run(tmp_path, pin_path, changed)
    assert code == 1 and "release 26.06, the pin says 26.09" in capsys.readouterr().err
    assert dest.read_bytes() == b"the old copy" and left_in(dest.parent) == ["moonlight_ot.sqlite"]


@pytest.mark.parametrize("changes", [
    {"path": "ot/26.06/moonlight_ot.sqlite"}, {"release": "latest"}, {"sha256": "ABC"},
    {"bytes": 0}, {"bucket": "Bad Bucket"},
])
def test_a_wrong_pin_fails_before_any_download(tmp_path, body, changes):
    urls = []
    code, _ = run(tmp_path, write_pin(tmp_path, body, **changes), body, urls)
    assert code == 1 and urls == []


def test_moonlight_ot_file_names_where_it_goes(tmp_path, body, monkeypatch):
    dest = tmp_path / "elsewhere.sqlite"
    monkeypatch.setenv(ot_copy.FILE_ENV, str(dest))
    code, _ = run(tmp_path, write_pin(tmp_path, body), body, out=False)
    assert code == 0 and dest.read_bytes() == body


def test_the_pin_is_written_from_the_manifest_only_when_every_gate_passed(tmp_path):
    manifest = {"release": "26.09", "path": "ot/26.09/moonlight_ot.sqlite", "bytes": 123,
                "sha256": "a" * 64, "built": "2026-12-03T00:00:00Z", "commit": "abc",
                "gates": {"opens": {"passed": True, "read": ""}, "medicines": {"passed": True, "read": ""}}}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    out = tmp_path / "ot_pin.json"
    assert ot_fetch.main(["pin", "--manifest", str(tmp_path / "manifest.json"),
                          "--bucket", "a-bucket", "--out", str(out)]) == 0
    assert json.loads(out.read_text()) == {"bucket": "a-bucket", "path": "ot/26.09/moonlight_ot.sqlite",
                                           "sha256": "a" * 64, "bytes": 123, "release": "26.09"}
    manifest["gates"]["medicines"]["passed"] = False
    with pytest.raises(trials_fetch.FetchError, match="every gate"):
        ot_fetch.pin_from_manifest(manifest, "a-bucket")


def test_the_dockerfile_fetches_the_copy_after_the_trials_file():
    lines = [line.strip() for line in (ROOT / "Dockerfile").read_text().splitlines()]
    runs = [line for line in lines if line.startswith("RUN python -m moonlight.")]
    assert runs == ["RUN python -m moonlight.protein_shapes_fetch",
                    "RUN python -m moonlight.trials_fetch",
                    "RUN python -m moonlight.ot_fetch"]
    assert lines.index("RUN python -m moonlight.trials_fetch") < lines.index("RUN python -m moonlight.ot_fetch")
    assert lines.index("RUN python -m moonlight.ot_fetch") < lines.index("COPY web/ web/")


def test_the_copy_is_not_in_git():
    assert "moonlight/moonlight_ot.sqlite" in (ROOT / ".gitignore").read_text().splitlines()


def test_the_committed_pin_names_the_published_26_12_copy():  # ticket OT2: was 26.09's
    pin = ot_fetch.read_pin(ot_fetch.PIN_FILE)
    assert pin == {"bucket": "moonlight-clues-data", "path": "ot/26.12/moonlight_ot.sqlite",
                   "sha256": "b654ac4c238f35ba7476cac73a8939aa6ec9e1e1be12572fb73ed04551e33644",
                   "bytes": 175321088, "release": "26.12"}
