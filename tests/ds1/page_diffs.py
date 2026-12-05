"""Ticket DS1, item 12. Sort every changed line of every saved page into the DS1 change it belongs to.

    python tests/ds1/page_diffs.py <before folder> <after folder> <out.csv>

The two folders hold the same pages (one .html file per address), drawn by main and by DS1. Every changed
line must be one of the kinds below, and every page must keep its visible words exactly. Anything else is
printed and the script exits with 1. The CSV has one row per page: its name and the kinds it changed by.
"""

import csv
import difflib
import html
import pathlib
import re
import sys

KINDS = (
    ("css", lambda line: True),  # decided by where the line is (inside <style>), see below
    ("safety-landmark", lambda line: '<aside class="safety-band"><div class="safety" data-slot="safety-line"' in line
     or '<div class="safety" data-slot="safety-line"' in line),
    ("drawing-phone-size", lambda line: '<figure class="mol"' in line),
    ("drawing-script", lambda line: line.lstrip().startswith('<script>(function(){') and "figure.mol" in line),
    ("opening-tab", lambda line: 'class="tab' in line or 'id="panel-' in line),
)


def visible_words(text):
    for tag in ("script", "style", "template", "noscript", "title"):
        text = re.sub(rf"(?is)<{tag}\b.*?</{tag}>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", text))).strip()


def style_lines(lines):
    inside, found = False, set()
    for n, line in enumerate(lines):
        if "<style" in line:
            inside = True
        if inside:
            found.add(n)
        if "</style>" in line:
            inside = False
    return found


def kinds_of(before, after):
    b, a = before.splitlines(), after.splitlines()
    in_style_b, in_style_a = style_lines(b), style_lines(a)
    kinds, odd = set(), []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, b, a, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        for side, rows, styled in ((b, range(i1, i2), in_style_b), (a, range(j1, j2), in_style_a)):
            for n in rows:
                line = side[n]
                if n in styled and "<style" not in line:
                    kinds.add("css")
                    continue
                for name, test in KINDS[1:]:
                    if test(line):
                        kinds.add(name)
                        break
                else:
                    odd.append(line[:160])
    return kinds, odd


def main(before_dir, after_dir, out_csv):
    before_dir, after_dir = pathlib.Path(before_dir), pathlib.Path(after_dir)
    bad, rows, css_sets = 0, [], {}
    for path in sorted(before_dir.glob("*.html")):
        before, after = path.read_text(encoding="utf-8"), (after_dir / path.name).read_text(encoding="utf-8")
        kinds, odd = kinds_of(before, after)
        if visible_words(before) != visible_words(after):
            odd.append("VISIBLE WORDS CHANGED")
        # every page of one kind carries the very same new style
        kind = path.name.split("__", 1)[0]
        style = "".join(re.findall(r"(?s)<style>.*?</style>", after))
        css_sets.setdefault(kind, set()).add(style)
        if odd:
            bad += 1
            print(path.name, odd[:3])
        rows.append((path.name, " ".join(sorted(kinds))))
    for kind, styles in sorted(css_sets.items()):
        print(f"{kind}: {len(styles)} distinct new style block(s)")
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("page", "changed by"))
        writer.writerows(rows)
    counts = {}
    for _name, kinds in rows:
        counts[kinds] = counts.get(kinds, 0) + 1
    for kinds, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"{n:5d} pages: {kinds or '(no change)'}")
    print(f"{len(rows)} pages, {bad} with a line outside these kinds")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
