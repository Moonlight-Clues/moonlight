"""Ticket R7b: moonlight/trials.sqlite leaves git; builds fetch it.

python -m moonlight.trials_fetch downloads the file named in
moonlight/trials_pin.json, checks its size, its sha256 and that
moonlight.trials.Trials.open opens it, and only then moves it into place.
The network is never used: trials_fetch.http_download is replaced with
unittest.mock.patch. The file "downloaded" is the frozen 30 Nov test file.
"""

import ast
import hashlib
import json
import os
import pathlib
import subprocess
import sys
from unittest.mock import patch

import pytest

from moonlight import trials as trials_module
from moonlight import trials_fetch

ROOT = pathlib.Path(__file__).resolve().parent.parent
FROZEN = ROOT / "tests" / "fixtures" / "trials_2026-11-30.sqlite"
FROZEN_BYTES = FROZEN.read_bytes()
FROZEN_SHA = hashlib.sha256(FROZEN_BYTES).hexdigest()


def pin(tmp_path, **changes):
    found = {"bucket": "a-bucket", "path": "trials/2026-11-30/trials.sqlite",
             "sha256": FROZEN_SHA, "bytes": len(FROZEN_BYTES), "run_date": "2026-11-30"}
    found.update(changes)
    path = tmp_path / "trials_pin.json"
    path.write_text(json.dumps(found), encoding="utf-8")
    return path


def serves(body: bytes, urls=None):
    """A stand-in for http_download that writes body and notes the address."""
    def fake(url, out, max_bytes):
        if urls is not None:
            urls.append(url)
        if len(body) > max_bytes:
            raise trials_fetch.FetchError(f"more than {max_bytes} bytes")
        out.write(body)
    return fake


def run(tmp_path, pin_path, body=FROZEN_BYTES, urls=None):
    dest = tmp_path / "moonlight" / "trials.sqlite"
    dest.parent.mkdir(exist_ok=True)
    with patch.object(trials_fetch, "http_download", side_effect=serves(body, urls)):
        code = trials_fetch.main(["--pin", str(pin_path), "--out", str(dest)])
    return code, dest


def left_in(folder: pathlib.Path):
    return sorted(p.name for p in folder.iterdir())


# ---- the EXAMPLE ----

def test_example_a_wrong_sha256_exits_non_zero_and_leaves_no_file(tmp_path):
    code, dest = run(tmp_path, pin(tmp_path, sha256="0" * 64))
    assert code != 0
    assert not dest.exists()
    assert left_in(dest.parent) == []  # no partial file either


# ---- the good path ----

def test_a_right_pin_puts_the_exact_file_in_place_and_it_opens(tmp_path):
    urls = []
    code, dest = run(tmp_path, pin(tmp_path), urls=urls)
    assert code == 0
    assert urls == ["https://storage.googleapis.com/a-bucket/trials/2026-11-30/trials.sqlite"]
    assert dest.read_bytes() == FROZEN_BYTES
    assert left_in(dest.parent) == ["trials.sqlite"]
    opened = trials_module.Trials.open(dest)
    assert opened is not None and opened.checked == "2026-11-30"
    opened.close()


def test_a_second_good_fetch_replaces_the_old_file(tmp_path):
    dest = tmp_path / "moonlight" / "trials.sqlite"
    dest.parent.mkdir()
    dest.write_bytes(b"old")
    code, dest = run(tmp_path, pin(tmp_path))
    assert code == 0 and dest.read_bytes() == FROZEN_BYTES


# ---- every failure: non-zero, nothing new left behind ----

BAD_DOWNLOADS = {
    "wrong size": ({"bytes": len(FROZEN_BYTES) + 1}, lambda: FROZEN_BYTES),
    "cut short": ({}, lambda: FROZEN_BYTES[:-1]),
    "too long": ({}, lambda: FROZEN_BYTES + b"x"),
    "not a trials file": ({"sha256": hashlib.sha256(b"x" * 100).hexdigest(), "bytes": 100},
                          lambda: b"x" * 100),
    "another day's file": ({"run_date": "2026-12-07"}, lambda: FROZEN_BYTES),
}


@pytest.mark.parametrize("why", sorted(BAD_DOWNLOADS))
def test_a_bad_download_exits_non_zero_and_leaves_no_file(tmp_path, why):
    changes, body = BAD_DOWNLOADS[why]
    code, dest = run(tmp_path, pin(tmp_path, **changes), body=body())
    assert code != 0, why
    assert left_in(dest.parent) == [], why


def test_a_failed_download_keeps_an_old_file_as_it_was(tmp_path):
    dest = tmp_path / "moonlight" / "trials.sqlite"
    dest.parent.mkdir()
    dest.write_bytes(b"old")
    code, dest = run(tmp_path, pin(tmp_path, sha256="0" * 64))
    assert code != 0
    assert left_in(dest.parent) == ["trials.sqlite"] and dest.read_bytes() == b"old"


def test_a_network_error_exits_non_zero_and_leaves_no_file(tmp_path):
    dest = tmp_path / "moonlight" / "trials.sqlite"
    dest.parent.mkdir()

    def broken(url, out, max_bytes):
        out.write(FROZEN_BYTES[:1000])
        raise OSError("connection reset")

    with patch.object(trials_fetch, "http_download", side_effect=broken):
        code = trials_fetch.main(["--pin", str(pin(tmp_path)), "--out", str(dest)])
    assert code != 0 and left_in(dest.parent) == []


@pytest.mark.parametrize("changes", [
    {"bucket": ""}, {"bucket": "a/b"}, {"path": "../x"}, {"path": ""},
    {"sha256": "abc"}, {"bytes": 0}, {"bytes": "12"}, {"run_date": "30 Nov"},
])
def test_a_broken_pin_asks_nothing_and_exits_non_zero(tmp_path, changes):
    urls = []
    code, dest = run(tmp_path, pin(tmp_path, **changes), urls=urls)
    assert code != 0 and urls == [] and left_in(dest.parent) == []


def test_a_missing_pin_exits_non_zero(tmp_path):
    code, dest = run(tmp_path, tmp_path / "no_pin.json")
    assert code != 0 and left_in(dest.parent) == []


def test_the_real_download_function_stops_past_the_pinned_size(tmp_path):
    """http_download itself refuses to write more than it was told to expect,
    so a wrong or huge answer cannot fill the disk. Its network call is
    urllib.request.urlopen, replaced here."""
    import io

    class Answer(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.close()

    out = io.BytesIO()
    with patch.object(trials_fetch.urllib.request, "urlopen", return_value=Answer(b"y" * 5000)):
        with pytest.raises(trials_fetch.FetchError):
            trials_fetch.http_download("https://storage.googleapis.com/b/p", out, max_bytes=4000)
    assert len(out.getvalue()) <= 4000 + trials_fetch.CHUNK


# ---- the rules around it ----

def test_trials_fetch_uses_the_standard_library_only():
    tree = ast.parse((ROOT / "moonlight" / "trials_fetch.py").read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0])
    assert names - set(sys.stdlib_module_names) == {"moonlight"}


def test_the_dockerfile_fetches_after_copying_moonlight_and_before_user():
    lines = [line.strip() for line in (ROOT / "Dockerfile").read_text(encoding="utf-8").splitlines()]
    copy = lines.index("COPY moonlight/ moonlight/")
    fetch = lines.index("RUN python -m moonlight.trials_fetch")
    user = next(i for i, line in enumerate(lines) if line.startswith("USER "))
    assert copy < fetch < user


def test_the_served_file_is_ignored_by_git():
    assert "moonlight/trials.sqlite" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()


def test_every_test_reads_the_frozen_30_nov_file():
    assert trials_module.TRIALS_PATH == FROZEN
    opened = trials_module.Trials.open()
    assert opened is not None and opened.checked == "2026-11-30"
    opened.close()


@pytest.mark.parametrize("set_to, expected", [
    (None, str(ROOT / "moonlight" / "trials.sqlite")),
    ("/somewhere/else.sqlite", "/somewhere/else.sqlite"),
])
def test_trials_path_is_the_env_var_when_set_else_moonlight_trials_sqlite(set_to, expected):
    env = {k: v for k, v in os.environ.items() if k != "MOONLIGHT_TRIALS_FILE"}
    if set_to is not None:
        env["MOONLIGHT_TRIALS_FILE"] = set_to
    found = subprocess.run(
        [sys.executable, "-c", "from moonlight import trials; print(trials.TRIALS_PATH)"],
        cwd=ROOT, env=env, capture_output=True, text=True, check=True).stdout.strip()
    assert found == expected


def test_the_readme_says_how_to_get_the_file():
    assert "python -m moonlight.trials_fetch" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_the_real_pin_names_one_file_in_the_public_bucket():
    """moonlight/trials_pin.json, filled from the bucket's trials/latest.json
    (2 Dec 2026). It passes the same shape check the build uses."""
    path = ROOT / "moonlight" / "trials_pin.json"
    found = json.loads(path.read_text(encoding="utf-8"))
    assert set(found) == {"bucket", "path", "sha256", "bytes", "run_date"}
    assert found["bucket"] == "moonlight-clues-data"
    assert found["path"] == f"trials/{found['run_date']}/trials.sqlite"
    assert trials_fetch.read_pin(path) == found
    assert trials_fetch.url_for(found) == (
        "https://storage.googleapis.com/moonlight-clues-data/trials/"
        f"{found['run_date']}/trials.sqlite")
