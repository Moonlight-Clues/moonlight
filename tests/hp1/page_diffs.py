"""Ticket HP-1. Sort every changed line of every saved page into the HP-1 change it belongs to.

    python tests/hp1/page_diffs.py <main folder> <branch folder>

The folders are tests/hp1/dump_pages.py's, drawn by main and by HP-1. Every changed line must be one of
the kinds below, and with the header, the footer and HP-2's lines set aside, every page must keep its
visible words exactly. Anything else is printed and the script exits with 1. Prints one line per kind with
the number of pages it touches.
"""

import collections
import difflib
import html
import pathlib
import re
import sys

KINDS = (
    ("header", lambda line: '<div class="brandline">' in line or '<p class="tagline">' in line
     or line.strip() in ('<header class="site-header"><div class="wrap">', "</div></header>")),
    ("footer", lambda line: line.strip().startswith(('<div class="footer-row">', '<div class="footer-note">',
                                                     '<div class="build-line"', '<div class="trials-checked-line"',
                                                     '<footer class="site-footer">', "</div></footer>", "<p>Found something",
                                                     "<p>Moonlight · "))),
    ("hp2-links", lambda line: "Browse medicines, A to Z" in line or "Browse diseases, A to Z" in line
     or "How to use Moonlight." in line),
)


HP2 = re.compile(r'<p class="ix-search">(<a href="/(medicines|diseases)">Browse [^<]*</a>|New here\? <a [^>]*>How to use Moonlight\.</a>)</p>')


def _without_chrome(text):
    text = re.sub(r"(?s)<header class=\"site-header\">.*?</header>", " ", text)
    text = re.sub(r"(?s)<footer class=\"site-footer\">.*?</footer>", " ", text)
    text = HP2.sub(" ", text)
    return text


def visible_words(text):
    text = _without_chrome(text)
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
    styled_b, styled_a = style_lines(b), style_lines(a)
    kinds, odd = set(), []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, b, a, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace" and [HP2.sub("", line) for line in a[j1:j2]] == b[i1:i2]:
            kinds.add("hp2-links")  # the landing's one long line, with HP-2's links added
            continue
        for side, rows, styled in ((b, range(i1, i2), styled_b), (a, range(j1, j2), styled_a)):
            for n in rows:
                line = side[n]
                if n in styled and not line.lstrip().startswith("<style"):
                    kinds.add("css")
                    continue
                for name, test in KINDS:
                    if test(line):
                        kinds.add(name)
                        break
                else:
                    odd.append(line[:200])
    return kinds, odd


def main(before_dir, after_dir):
    before_dir, after_dir = pathlib.Path(before_dir), pathlib.Path(after_dir)
    bad, counts, same = 0, collections.Counter(), 0
    for path in sorted(before_dir.glob("*.html")):
        before, after = path.read_text(encoding="utf-8"), (after_dir / path.name).read_text(encoding="utf-8")
        if before == after:
            same += 1
            continue
        kinds, odd = kinds_of(before, after)
        if visible_words(before) != visible_words(after):
            odd.append("VISIBLE WORDS OUTSIDE THE HEADER AND FOOTER CHANGED")
        counts.update(kinds)
        if odd:
            bad += 1
            print(f"{path.name}:")
            for line in odd[:12]:
                print("   ", line)
    pages = len(list(before_dir.glob("*.html")))
    print(f"{pages} pages, {same} unchanged; changed lines by kind (pages): " +
          ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    print("every changed line is one of these kinds" if not bad else f"{bad} pages have other changes")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
