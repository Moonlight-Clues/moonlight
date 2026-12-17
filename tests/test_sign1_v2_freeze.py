"""Ticket SIGN1 (17 Dec 2026): sign the V2.0 words, freeze the repo.

- No tracked text file says "age 9" or "9-year-old" (fixtures, data files and research/ skipped).
- CLAUDE.md holds the freeze paragraph word for word (line breaks may differ).
- The tests workflow runs with V2_FREEZE=1, so test_words_words2_freeze.py runs on every pull request.
- No words.json row is left "Pending V2.0".
No network.
"""
import json
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent

FREEZE = (
    "V2.0 is frozen from 17 Dec 2026. This repository is updated monthly with corrections from clinical "
    "and user feedback, and quarterly with new Open Targets data. Between updates only two things change: "
    "a safety fix (a warning, a withdrawal or a wrong approval), at any time, and the trials file's refresh, "
    "every week. Anything else needs Shreshth's written yes in the ticket."
)
AGE = re.compile(r"\bage 9\b|9-year-old", re.I)
DATA_SUFFIXES = {".json", ".jsonl", ".csv", ".tsv", ".xml", ".gz", ".sqlite", ".parquet"}
SKIP_DIRS = ("fixtures/", "research/", "tests/fixtures/")
THIS_FILE = "tests/test_sign1_v2_freeze.py"


def _flat(text):
    return " ".join(text.split())


def test_no_tracked_text_file_gives_an_age():
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True,
                           check=True).stdout.splitlines()
    found = []
    for name in files:
        if name == THIS_FILE or name.startswith(SKIP_DIRS) or pathlib.PurePath(name).suffix in DATA_SUFFIXES:
            continue
        path = ROOT / name
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if AGE.search(line):
                found.append(f"{name}:{n}: {line.strip()[:120]}")
    assert not found, "\n".join(found)


def test_claude_md_holds_the_freeze_paragraph():
    assert FREEZE in _flat((ROOT / "CLAUDE.md").read_text(encoding="utf-8"))


def test_the_tests_workflow_runs_with_v2_freeze_on():
    text = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    step = text[text.index("- name: Run the tests (outside network blocked)"):]
    step = step[:step.index("run: python3 -m pytest")]
    assert re.search(r'^\s+V2_FREEZE: "1"$', step, re.M), step


def test_no_word_is_left_pending_v2():
    rows = json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))
    assert not [r["key"] for r in rows if r.get("signed_by") == "Pending V2.0"]
