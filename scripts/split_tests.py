"""Ticket CI1b. Split the test files into CI parts by their recorded run time.

    python3 scripts/split_tests.py plain <part> <parts>   # print one part of the plain files (all of them)
    python3 scripts/split_tests.py serial <part> <parts>  # that part's SERIAL files: run with no -n, first
    python3 scripts/split_tests.py parallel <part> <parts> # that part's other files: run with -n auto
    python3 scripts/split_tests.py browser                # print the files that open a real browser
    python3 scripts/split_tests.py record JUNIT.xml...    # rewrite scripts/test_times.json from junit files
    python3 scripts/split_tests.py check                  # fail unless plain parts + browser = every file once

Every tests/test_*.py file is in exactly one place: the browser job (a file whose text
mentions playwright, axe-core or chromium, or is on BROWSER_EXTRA) or one of the plain parts. Nothing is dropped.
A file on SERIAL holds one test that is too slow to share the CPUs (over 120 s alone in
test_times.json; under -n auto it hits the 300 s limit). A part runs its SERIAL files first in a
pytest call with no -n, then the rest with -n auto. A SERIAL file is still in exactly one part.
A part is filled greedily, longest recorded file first, into the lightest part so far; a
file with no recorded time counts as the median, so a new file still lands somewhere.
scripts/test_times.json is plain data: file name -> seconds, from a past run. It only
decides which job a file goes to, never whether it runs.
"""

import json
import pathlib
import statistics
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
TIMES = ROOT / "scripts" / "test_times.json"
SERIAL = [
    "tests/test_ot2_lost_protein_pages.py",  # one test, 213 s in the recorded run, about 245 s alone
    "tests/test_ot2b_obsolete_ids.py",  # one test, 155 s in the recorded run
]
# Files that never say "playwright" themselves but run browser tests in a child pytest, so they
# need the browser job's Playwright (tests/test_salt_parents_pins_3_23.py reruns 32 pinned tests,
# two of them browser tests, and skipped them in a part with no browser).
BROWSER_EXTRA = ["tests/test_salt_parents_pins_3_23.py"]
BROWSER_WORDS = ("playwright", "axe-core", "axe.min.js", "chromium")


def all_files():
    return sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "tests").glob("test_*.py"))


def is_browser(path):
    if path in BROWSER_EXTRA:
        return True
    text = (ROOT / path).read_text(encoding="utf-8", errors="replace").lower()
    return any(word in text for word in BROWSER_WORDS)


def browser_files():
    return [f for f in all_files() if is_browser(f)]


def plain_files():
    browser = set(browser_files())
    return [f for f in all_files() if f not in browser]


def load_times():
    return json.loads(TIMES.read_text(encoding="utf-8")) if TIMES.exists() else {}


def split(files, parts, times):
    known = [times[f] for f in files if f in times]
    fallback = statistics.median(known) if known else 1.0
    weight = {f: times.get(f, fallback) for f in files}
    bins = [[] for _ in range(parts)]
    load = [0.0] * parts
    for f in sorted(files, key=lambda f: (-weight[f], f)):
        i = min(range(parts), key=lambda k: (load[k], k))
        bins[i].append(f)
        load[i] += weight[f]
    return [sorted(b) for b in bins]


def record(junit_paths):
    seconds = {}
    for junit in junit_paths:
        for case in ET.parse(junit).getroot().iter("testcase"):
            name = case.get("classname", "").split(".")
            # classname is tests.test_x or tests.test_x.TestClass
            module = next((p for p in name if p.startswith("test_")), None)
            if module:
                key = f"tests/{module}.py"
                seconds[key] = seconds.get(key, 0.0) + float(case.get("time", 0))
    out = {k: round(v, 2) for k, v in sorted(seconds.items())}
    TIMES.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"recorded {len(out)} files, {sum(out.values()):.0f} s of test time")


def _part(kind, part, parts):
    mine = split(plain_files(), parts, load_times())[part - 1]
    return [f for f in mine if (f in SERIAL) == (kind == "serial")]


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd in ("plain", "serial", "parallel"):
        part, parts = int(argv[2]), int(argv[3])
        mine = split(plain_files(), parts, load_times())[part - 1]
        if cmd == "serial":
            mine = [f for f in mine if f in SERIAL]
        elif cmd == "parallel":
            mine = [f for f in mine if f not in SERIAL]
        if mine:  # an empty part prints nothing, so a workflow's `[ -s file ]` test is false
            print("\n".join(mine))
    elif cmd == "browser":
        print("\n".join(browser_files()))
    elif cmd == "record":
        record(argv[2:])
    elif cmd == "check":
        parts = int(argv[2]) if len(argv) > 2 else 4
        assert set(SERIAL) <= set(plain_files()), "a SERIAL file is missing or is a browser file"
        assert set(BROWSER_EXTRA) <= set(all_files()), "a BROWSER_EXTRA file is missing"
        placed = browser_files() + [
            f for n in range(1, parts + 1) for kind in ("serial", "parallel") for f in _part(kind, n, parts)]
        assert sorted(placed) == all_files(), "a test file is missing or in two places"
        print(f"{len(placed)} files: {len(browser_files())} browser, {len(placed) - len(browser_files())} plain in {parts} parts")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
