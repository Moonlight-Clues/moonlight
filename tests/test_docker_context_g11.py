"""Ticket G11. Every file the Dockerfile COPYs must reach the build.

.dockerignore leaves everything out and lets a few things back in. When
the Dockerfile COPYs something .dockerignore still leaves out, the image
build fails on that COPY (this happened with scripts/build_pages.py).

This test reads the Dockerfile's COPY sources and .dockerignore and applies
Docker's own rules (no outside library):
  - patterns are read top to bottom, blank lines and # lines skipped;
  - "!" puts a path back in; the LAST pattern that matches decides;
  - "*" and "?" do not cross a "/", "**" does;
  - a pattern that matches a folder also covers everything inside it;
  - a leading "/" and a trailing "/" are dropped (the pattern is cleaned).
"""
import glob
import os
import posixpath
import re
import shlex

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _pattern_to_regex(pattern):
    """One cleaned .dockerignore pattern -> regex (same rules as Docker)."""
    out = ["^"]
    i = 0
    while i < len(pattern):
        c = pattern[i]
        if c == "*":
            if pattern[i:i + 2] == "**":
                i += 2
                while pattern[i:i + 1] == "*":
                    i += 1
                if pattern[i:i + 1] == "/":
                    i += 1
                    out.append("(.*/)?")  # "**/" also matches nothing
                else:
                    out.append(".*")
                continue
            out.append("[^/]*")
        elif c == "?":
            out.append("[^/]")
        elif c == "[":
            j = pattern.find("]", i + 2)
            if j == -1:
                out.append(re.escape(c))
            else:
                body = pattern[i + 1:j]
                if body.startswith("!") or body.startswith("^"):
                    body = "^" + body[1:]
                out.append("[" + body.replace("\\", "\\\\") + "]")
                i = j
        elif c == "\\" and i + 1 < len(pattern):
            i += 1
            out.append(re.escape(pattern[i]))
        else:
            out.append(re.escape(c))
        i += 1
    out.append("$")
    return re.compile("".join(out))


def load_rules(path):
    rules = []  # (negated, regex), in file order
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            negated = line.startswith("!")
            if negated:
                line = line[1:].strip()
            line = posixpath.normpath(line.lstrip("/"))
            rules.append((negated, _pattern_to_regex(line)))
    return rules


def is_included(rules, rel_path):
    """True if Docker sends rel_path (posix, relative to the root) to the build."""
    parts = rel_path.split("/")
    # a pattern matching the path or any parent folder of it counts as a match
    candidates = ["/".join(parts[:n]) for n in range(1, len(parts) + 1)]
    excluded = False
    for negated, rx in rules:
        if any(rx.match(c) for c in candidates):
            excluded = not negated
    return not excluded


def copy_sources(dockerfile):
    """Local COPY/ADD sources (skips COPY --from=<stage>)."""
    with open(dockerfile, encoding="utf-8") as f:
        text = f.read()
    text = re.sub(r"\\\s*\n", " ", text)  # join continuation lines
    sources = []
    for line in text.splitlines():
        line = line.strip()
        if not re.match(r"(?i)^(COPY|ADD)\s", line):
            continue
        words = shlex.split(line, comments=False)[1:]
        flags = [w for w in words if w.startswith("--")]
        if any(w.startswith("--from") for w in flags):
            continue
        args = [w for w in words if not w.startswith("--")]
        sources += args[:-1]  # the last word is the destination
    return sources


def _expand(source):
    hits = sorted(glob.glob(os.path.join(ROOT, source)))
    return [os.path.relpath(h, ROOT).replace(os.sep, "/") for h in hits]


def _files_under(rel):
    full = os.path.join(ROOT, rel)
    if os.path.isfile(full):
        return [rel]
    found = []
    for base, _dirs, names in os.walk(full):
        for n in names:
            found.append(os.path.relpath(os.path.join(base, n), ROOT).replace(os.sep, "/"))
    return found


def test_the_matcher_follows_dockers_rules():
    rules = [
        (False, _pattern_to_regex("*")),
        (True, _pattern_to_regex("web")),
        (True, _pattern_to_regex("keep/this.py")),
        (False, _pattern_to_regex("**/__pycache__")),
    ]
    assert is_included(rules, "web/index.html")
    assert is_included(rules, "keep/this.py")
    assert not is_included(rules, "keep/other.py")
    assert not is_included(rules, "tests/test_x.py")
    assert not is_included(rules, "web/a/__pycache__/x.pyc")


def test_dockerfile_has_copy_sources():
    sources = copy_sources(os.path.join(ROOT, "Dockerfile"))
    assert "requirements.txt" in sources
    assert "scripts/build_pages.py" in sources


def test_every_copy_source_is_in_the_build_context():
    rules = load_rules(os.path.join(ROOT, ".dockerignore"))
    problems = []
    for source in copy_sources(os.path.join(ROOT, "Dockerfile")):
        paths = _expand(source)
        if not paths:
            problems.append(f"{source}: not found in the repo")
            continue
        for rel in paths:
            files = _files_under(rel)
            if not files or not any(is_included(rules, f) for f in files):
                problems.append(f"{source}: left out by .dockerignore")
    assert not problems, "Dockerfile COPY would fail:\n  " + "\n  ".join(problems)


def test_build_steps_are_let_in_and_the_rest_of_scripts_stays_out():
    rules = load_rules(os.path.join(ROOT, ".dockerignore"))
    assert is_included(rules, "scripts/build_pages.py")
    assert is_included(rules, "scripts/build_sitemap.py")
    assert not is_included(rules, "scripts/warm.py")
    assert not is_included(rules, "tests/conftest.py")
