"""Ticket NV1-FIX. The Dockerfile's steps must run in an order that works.

A build step that runs Python reads files the image must already hold. In
Cloud Build c4dd1543 the page build read web/index.html before the Dockerfile
copied web/, so the image build failed. This test reads only the Dockerfile
text and .dockerignore (and the text of the scripts the Dockerfile runs). It
never touches the network.

  1. Every RUN line that runs python comes after COPY moonlight/ and COPY web/.
     (A "RUN python -m moonlight.x" step is the one exception for web/: it
     runs only moonlight's own download-and-check code, and is listed below.)
  2. Every folder .dockerignore lets in is copied before the first RUN python
     that runs a script which imports moonlight.
"""
import re
import shlex
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def dockerfile_steps():
    """[(line_number, instruction, rest)] with continuation lines joined."""
    steps = []
    pending = ""
    start = 0
    for number, raw in enumerate((ROOT / "Dockerfile").read_text().splitlines(), 1):
        line = raw.strip()
        if not pending and (not line or line.startswith("#")):
            continue
        if not pending:
            start = number
        if line.endswith("\\"):
            pending += line[:-1] + " "
            continue
        full = (pending + line).strip()
        pending = ""
        instruction, _, rest = full.partition(" ")
        steps.append((start, instruction.upper(), rest.strip()))
    return steps


def copy_sources(rest):
    words = [w for w in shlex.split(rest) if not w.startswith("--")]
    return words[:-1]


def run_python_steps():
    return [(n, rest) for n, ins, rest in dockerfile_steps()
            if ins == "RUN" and re.match(r"python3?\s", rest)]


def copy_line(source):
    """Line number of the first COPY that brings in `source`."""
    for n, ins, rest in dockerfile_steps():
        if ins == "COPY" and source in copy_sources(rest):
            return n
    return None


def imports_moonlight(rest):
    """True when this python step runs a script file that imports moonlight."""
    words = shlex.split(rest)
    script = words[1] if len(words) > 1 else ""
    if not script.endswith(".py"):
        return False
    path = ROOT / script
    text = path.read_text(encoding="utf-8")
    return bool(re.search(r"^\s*(from|import)\s+moonlight\b", text, re.M))


def allowed_folders():
    """Folders .dockerignore lets back in (the "!name/" lines)."""
    folders = []
    for raw in (ROOT / ".dockerignore").read_text().splitlines():
        line = raw.strip()
        if line.startswith("!") and line.endswith("/"):
            folders.append(line[1:])
    return folders


def test_the_dockerfile_has_what_the_checks_need():
    assert run_python_steps()
    assert copy_line("moonlight/")
    assert copy_line("web/")
    assert allowed_folders() == ["moonlight/", "web/"]
    assert any(imports_moonlight(rest) for _, rest in run_python_steps())


def test_every_python_step_comes_after_the_moonlight_copy():
    moonlight = copy_line("moonlight/")
    bad = [n for n, _ in run_python_steps() if n < moonlight]
    assert not bad, f"RUN python at line(s) {bad} comes before COPY moonlight/ (line {moonlight})"


def test_every_script_step_comes_after_the_web_copy():
    web = copy_line("web/")
    bad = [n for n, rest in run_python_steps()
           if rest.split()[1].endswith(".py") and n < web]
    assert not bad, f"RUN python script at line(s) {bad} comes before COPY web/ (line {web})"


def test_every_allowed_folder_is_copied_before_the_first_moonlight_script():
    first = min(n for n, rest in run_python_steps() if imports_moonlight(rest))
    late = {}
    for folder in allowed_folders():
        line = copy_line(folder)
        if line is None or line > first:
            late[folder] = line
    assert not late, (
        f"folders copied after the first RUN python that imports moonlight "
        f"(line {first}): {late}")


# Ticket DEPLOY1. build_pages.py records a fingerprint of every moonlight/*.json;
# build_medicines.py and build_proteins.py refuse to run if it changed. A step
# that writes into moonlight/ before them (CHG1 did) fails every deploy.
FINGERPRINT_CHECKERS = ("build_medicines.py", "build_proteins.py")


def test_no_step_writes_into_moonlight_before_the_last_fingerprint_check():
    steps = [(n, rest) for n, ins, rest in dockerfile_steps() if ins == "RUN"]
    checks = [n for n, rest in steps if any(c in rest for c in FINGERPRINT_CHECKERS)]
    assert len(checks) >= 2, "expected the build_medicines.py and build_proteins.py steps"
    last = max(checks)
    # Each chained command (&&) is judged alone: the checkers write the .sqlite
    # files the fingerprint ignores; only json files change it.
    bad = []
    for n, rest in steps:
        if n >= last:
            continue
        for part in rest.split("&&"):
            if any(c in part for c in FINGERPRINT_CHECKERS) or "build_pages.py" in part:
                continue
            outs = re.findall(r"--[\w-]*out\s+(\S+)", part)
            if any(o.startswith("moonlight/") and not o.endswith(".sqlite") for o in outs):
                bad.append((n, part.strip()))
    assert not bad, f"RUN step(s) write into moonlight/ before the last fingerprint check (line {last}): {bad}"


def test_the_guard_catches_the_old_order():
    old = "RUN python scripts/build_changes.py --changes-out moonlight/what_changed.json"
    outs = re.findall(r"--[\w-]*out\s+(\S+)", old)
    assert outs == ["moonlight/what_changed.json"]
