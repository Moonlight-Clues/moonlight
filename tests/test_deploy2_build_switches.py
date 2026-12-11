"""Ticket DEPLOY2. The disease pages are built inside the image, where Cloud
Run switches do not reach. The two switches that are on live are set as ARGs
before the page build, and TRIALS_FAMILY_FIX stays out. Reads only the
Dockerfile text; never touches the network.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD_LINE = "RUN python scripts/build_pages.py build"


def _lines():
    return [line.strip() for line in (ROOT / "Dockerfile").read_text(encoding="utf-8").splitlines()]


def _index(lines, text):
    hits = [n for n, line in enumerate(lines) if line.startswith(text)]
    assert len(hits) == 1, f"expected exactly one line starting {text!r}, found {len(hits)}"
    return hits[0]


def test_both_switches_are_set_before_the_page_build():
    lines = _lines()
    build = _index(lines, BUILD_LINE)
    for arg in ("ARG CORRECTIONS_KEEP_TRIALS_ENABLED=1", "ARG TRIALS_SYNONYMS_ENABLED=1"):
        assert _index(lines, arg) < build, f"{arg} must come before the page build"


def test_deploy3_args_come_before_the_page_build():
    # Ticket DEPLOY3: Shreshth approved these two; the DEPLOY2 "stays out" test is replaced.
    lines = _lines()
    build = _index(lines, BUILD_LINE)
    for arg in ("ARG NARROWER_HAND_LIST_ENABLED=1", "ARG TRIALS_FAMILY_FIX_ENABLED=1"):
        assert _index(lines, arg) < build, f"{arg} must come before the page build"


def test_description_credits_is_not_an_arg():
    # It is read when a page is shown, so a build ARG would do nothing.
    assert "DESCRIPTION_CREDITS" not in (ROOT / "Dockerfile").read_text(encoding="utf-8")
