"""Ticket HF1. Every Python package is pinned to the exact versions of the last good build.

requirements.txt and constraints.txt hold only "name==version" lines (comments
and blank lines aside); the Dockerfile and tests.yml both install with
"-r requirements.txt -c constraints.txt". Reads files only; no network.
"""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PIN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*==[0-9][A-Za-z0-9.!+_-]*$")


def _lines(name):
    out = []
    for raw in (ROOT / name).read_text().splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def _names(name):
    return {line.split("==")[0].lower().replace("_", "-") for line in _lines(name)}


def test_every_line_is_pinned_with_double_equals():
    for name in ("requirements.txt", "constraints.txt"):
        lines = _lines(name)
        assert lines, name
        for line in lines:
            assert PIN.match(line), f"{name}: not pinned with ==: {line!r}"


def test_the_six_packages_are_in_the_constraints_with_the_same_version():
    req = _lines("requirements.txt")
    assert len(req) == 9  # ticket SHAPE1: pillow added (was 8; ticket AG3: mcp added, was 7)
    assert set(req) <= set(_lines("constraints.txt"))


def test_constraints_hold_all_39_packages_once():
    lines = _lines("constraints.txt")
    assert len(lines) == 54  # ticket SHAPE1: pillow added (was 53; ticket AG3: mcp and its 12 packages, was 40)
    assert len(_names("constraints.txt")) == 54
    assert "opentelemetry-api" in _names("constraints.txt")


def test_dockerfile_installs_with_the_constraints_file():
    text = (ROOT / "Dockerfile").read_text()
    assert "pip install --no-cache-dir -r requirements.txt -c constraints.txt" in text
    assert re.search(r"^COPY requirements\.txt constraints\.txt ", text, re.M)
    assert "!constraints.txt" in (ROOT / ".dockerignore").read_text().splitlines()


def test_tests_yml_installs_with_the_constraints_file():
    text = (ROOT / ".github/workflows/tests.yml").read_text()
    assert "pip install -r requirements.txt -c constraints.txt" in text
    assert not re.search(r"pip install -r requirements\.txt\s*$", text, re.M)


def test_dockerfile_and_tests_yml_check_the_installed_set():
    for name in ("Dockerfile", ".github/workflows/tests.yml"):
        text = (ROOT / name).read_text()
        assert "pip check" in text, name
        assert "pip freeze" in text, name
        assert "constraints.txt" in text.split("pip freeze", 1)[1], name
        assert "exit 1" in text, name
