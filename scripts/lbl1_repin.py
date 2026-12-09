"""Ticket LBL1. Re-pin saved pages: only the two sentences LBL1 changed, nothing else.

    python scripts/lbl1_repin.py FILE...          rewrite the files
    python scripts/lbl1_repin.py --prove [--base REF] FILE...

A saved page holds Approved-tab cards as JSON, each with its words as strings. LBL1 changed two
sentences (both UNSIGNED, see moonlight/engine.py), and this script puts them in a saved page, as text:

  the wider-group sentence   "Not listed as approved for this exact disease. Approved for X, a wider group
                              the database puts this disease in."  (two or more names: "wider groups")
                           -> "Not listed as approved for this exact disease. The database lists it as approved
                              for X, a wider group that includes this disease. The label may name a narrower type."
  the withdrawal line        "The database records a withdrawal for this medicine in some country or region."
                           -> "The database records a withdrawal of this medicine in at least one country or
                              region. That does not mean it is withdrawn everywhere."

Nothing else in the file is touched: not the spacing, not a word of any other sentence. The hand notes
(moonlight/card_notes.json) are not written into a saved page: no saved page names those cards.

--prove checks every file against the version in git at REF (default HEAD): parsed as JSON, the new file
with the two new sentences put back to the old ones equals the old file; the bytes are what this script
makes of the old bytes; and no old sentence is left. It prints one line per file and exits 1 on any
difference.
"""

import argparse
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIRST = "Not listed as approved for this exact disease. "
OLD_WITHDRAWAL = "The database records a withdrawal for this medicine in some country or region."
NEW_WITHDRAWAL = ("The database records a withdrawal of this medicine in at least one country or region. "
                  "That does not mean it is withdrawn everywhere.")
# A group name holds no quote and no backslash (a JSON string would escape them).
OLD_WIDER = re.compile(re.escape(FIRST) + r"Approved for ([^\"\\]+?), (a wider group|wider groups) "
                       r"the database puts this disease in\.")
NEW_WIDER = re.compile(re.escape(FIRST) + r"The database lists it as approved for ([^\"\\]+?), "
                       r"(a wider group|wider groups) that (?:includes|include) this disease\. "
                       r"The label may name a narrower type\.")


def forward(text: str) -> str:
    text = OLD_WIDER.sub(lambda m: (
        f"{FIRST}The database lists it as approved for {m.group(1)}, {m.group(2)} that "
        f"{'includes' if m.group(2) == 'a wider group' else 'include'} this disease. "
        "The label may name a narrower type."), text)
    return text.replace(OLD_WITHDRAWAL, NEW_WITHDRAWAL)


def backward(text: str) -> str:
    text = NEW_WIDER.sub(lambda m: f"{FIRST}Approved for {m.group(1)}, {m.group(2)} the database puts this disease in.",
                         text)
    return text.replace(NEW_WITHDRAWAL, OLD_WITHDRAWAL)


def _git_old(path: pathlib.Path, ref: str) -> str:
    rel = path.resolve().relative_to(ROOT).as_posix()
    return subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")


def prove(path: pathlib.Path, ref: str) -> bool:
    old, new = _git_old(path, ref), path.read_text(encoding="utf-8")
    ok_bytes = new == forward(old)
    ok_json = json.loads(backward(new)) == json.loads(old) if path.suffix == ".json" else backward(new) == old
    ok_gone = not OLD_WIDER.search(new) and OLD_WITHDRAWAL not in new
    changed = len(OLD_WIDER.findall(old)) + old.count(OLD_WITHDRAWAL)
    print(("ok  " if ok_bytes and ok_json and ok_gone else "FAIL") +
          f" {path.relative_to(ROOT)}: {changed} sentences changed, JSON equal with them put back: {ok_json}, "
          f"bytes as expected: {ok_bytes}, no old sentence left: {ok_gone}")
    return ok_bytes and ok_json and ok_gone


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--prove", action="store_true")
    parser.add_argument("--base", default="HEAD")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()
    paths = [pathlib.Path(name).resolve() for name in args.files]
    if args.prove:
        results = [prove(path, args.base) for path in paths]
        return 0 if all(results) else 1
    for path in paths:
        path.write_text(forward(path.read_text(encoding="utf-8")), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
