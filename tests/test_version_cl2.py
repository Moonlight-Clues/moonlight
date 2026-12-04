"""Ticket CL2 (AUD1 1.3). The fingerprint covers everything the image is built from.

Besides moonlight/*.json and moonlight/*.py it now reads the Dockerfile,
.dockerignore, requirements.txt, the three build steps the Dockerfile runs
(scripts/build_pages.py, build_sitemap.py, build_disease_index.py), the
moonlight/*.sqlite files that ship in git, and everything under web/ (fonts
included). The three sqlite files the build downloads or writes
(trials.sqlite, moonlight_ot.sqlite, pages.sqlite) are not inputs: a checkout
does not have them, and their pins (moonlight/*_pin.json) already are.

The tests build small pretend checkouts in a temporary folder; the real
checkout is only read.
"""

import hashlib
import pathlib
import re
import shutil
import subprocess

import pytest

from moonlight import version

ROOT = pathlib.Path(__file__).resolve().parent.parent

NEW_INPUTS = {
    "Dockerfile": b"FROM python\n",
    ".dockerignore": b"*\n",
    "requirements.txt": b"requests\n",
    "scripts/build_pages.py": b"P = 1\n",
    "scripts/build_sitemap.py": b"S = 1\n",
    "scripts/build_disease_index.py": b"I = 1\n",
    "moonlight/disease_search.sqlite": b"SQLite format 3\x00 small\n",
    "web/fonts/space.woff2": b"wOF2 bytes\n",
    "web/fonts/OFL.txt": b"licence\n",
    "web/deep/er/page.css": b"a{}\n",
}

OLD_INPUTS = {
    "moonlight/a.py": b"A = 1\n",
    "moonlight/b.json": b'{"b": 1}\n',
    "moonlight/__init__.py": b"",
    "web/index.html": b"<html>page</html>\n",
}

NOT_INPUTS = {
    "tests/t.py": b"t\n",
    "docs/d.md": b"d\n",
    "fixtures/f.json": b"{}\n",
    "tickets/x.md": b"x\n",
    "README.md": b"r\n",
    "scripts/warm.py": b"w\n",
    "scripts/fingerprint.py": b"f\n",
    "moonlight/SOURCES.md": b"s\n",
    "moonlight/trials.sqlite": b"downloaded at build\n",
    "moonlight/moonlight_ot.sqlite": b"downloaded at build\n",
    "moonlight/pages.sqlite": b"built at build\n",
    "moonlight/pages.sqlite.part": b"half built\n",
    "moonlight/sitemap/sitemap.xml": b"<urlset/>\n",
    "moonlight/disease_index/diseases.json": b"[]\n",
    "web/__pycache__/x.cpython-313.pyc": b"cache\n",
    "web/.pytest_cache/v": b"cache\n",
    "moonlight/__pycache__/a.cpython-313.pyc": b"cache\n",
}


def _write(root, files):
    for name, body in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)


@pytest.fixture
def tree(tmp_path):
    _write(tmp_path, {**OLD_INPUTS, **NEW_INPUTS, **NOT_INPUTS})
    return tmp_path


def test_the_inputs_are_exactly_these(tree):
    assert version.served_files(tree) == sorted([*OLD_INPUTS, *NEW_INPUTS])


def test_the_hash_is_fed_the_agreed_way_over_every_input(tree):
    feed = hashlib.sha256()
    for rel in sorted([*OLD_INPUTS, *NEW_INPUTS]):
        feed.update(rel.encode() + b"\n" + (tree / rel).read_bytes() + b"\n")
    assert version.fingerprint(tree) == feed.hexdigest()[:12]


@pytest.mark.parametrize("rel", sorted(NEW_INPUTS))
def test_one_changed_byte_in_a_new_input_changes_it(tree, rel):
    before = version.fingerprint(tree)
    with open(tree / rel, "ab") as handle:
        handle.write(b" ")
    assert version.fingerprint(tree) != before


@pytest.mark.parametrize("rel", sorted(NOT_INPUTS))
def test_files_the_checkout_and_image_do_not_share_do_not_change_it(tree, rel):
    before = version.fingerprint(tree)
    with open(tree / rel, "ab") as handle:
        handle.write(b"changed")
    assert version.fingerprint(tree) == before


def test_a_new_file_anywhere_under_web_changes_it(tree):
    before = version.fingerprint(tree)
    _write(tree, {"web/fonts/another.woff2": b"new font\n"})
    assert version.fingerprint(tree) != before


def test_a_new_sqlite_in_moonlight_changes_it_unless_the_build_makes_it(tree):
    before = version.fingerprint(tree)
    _write(tree, {"moonlight/other.sqlite": b"new\n"})
    assert version.fingerprint(tree) != before


def test_the_build_made_sqlite_files_are_the_ones_git_ignores():
    ignored = {line.strip() for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()}
    sqlite_ignored = {name for name in ignored if re.fullmatch(r"moonlight/[^/*]+\.sqlite", name)}
    assert set(version.BUILT_IN_IMAGE) == sqlite_ignored
    assert sqlite_ignored  # trials, the OT copy and pages


def _git_files():
    if not shutil.which("git") or not (ROOT / ".git").exists():
        pytest.skip("needs a git checkout")
    out = subprocess.run(["git", "ls-files"], cwd=str(ROOT), capture_output=True, text=True, check=True)
    return set(out.stdout.splitlines())


def test_the_real_checkout_reads_every_tracked_input_and_nothing_untracked():
    tracked = _git_files()
    served = set(version.served_files(ROOT))
    assert served <= tracked  # a local download or cache never moves the fingerprint
    wanted = {rel for rel in tracked
              if rel in version.BUILD_FILES
              or rel.startswith("web/")
              or re.fullmatch(r"moonlight/[^/]+\.(json|py|sqlite)", rel)}
    assert served == wanted
    for rel in ["Dockerfile", ".dockerignore", "requirements.txt", "scripts/build_pages.py",
                "scripts/build_sitemap.py", "scripts/build_disease_index.py",
                "moonlight/disease_search.sqlite", "web/index.html",
                "web/fonts/space-grotesk-latin-wght-normal.woff2", "web/fonts/OFL.txt"]:
        assert rel in served, rel


# ---- the image holds every input, at the same path ----

def _dockerfile_copies():
    """(source, destination path under WORKDIR) for each COPY line."""
    pairs = []
    for line in (ROOT / "Dockerfile").read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if not parts or parts[0] != "COPY":
            continue
        *sources, dest = parts[1:]
        for src in sources:
            target = src.rstrip("/") if dest in (".", "./") else dest.rstrip("/")
            pairs.append((src.rstrip("/"), target))
    return pairs


def _dockerignore_keeps(rel):
    keep = False
    for line in (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        negate = line.startswith("!")
        pattern = line[1:] if negate else line
        if pattern == "*":
            matched = True
        else:
            bare = pattern.rstrip("/")
            matched = rel == bare or rel.startswith(bare + "/") or (
                bare.startswith("**/") and bare[3:].lstrip("*") and rel.endswith(bare[3:].lstrip("*")))
        if matched:
            keep = negate
    return keep


def test_every_input_reaches_the_image_at_the_same_path():
    copies = _dockerfile_copies()
    for rel in version.served_files(ROOT):
        assert _dockerignore_keeps(rel), rel + " is left out by .dockerignore"
        assert any(rel == dest or rel.startswith(dest + "/")
                   for src, dest in copies
                   if src == dest and (rel == src or rel.startswith(src + "/"))), \
            rel + " is not copied by the Dockerfile to the same place"


def test_the_two_build_files_are_copied_last_so_the_pip_layer_stays_cached():
    docker = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    copy_line = docker.index("COPY Dockerfile .dockerignore ./")
    assert copy_line > docker.index("RUN pip install")
    assert copy_line < docker.index("USER moonlight")
