"""Ticket FTR1. The footer's links and the guide's Sources rows. Spacing only: no word changes.

EXAMPLE (each line below is a test; saved files only, no network):
- Footer, every page: "Sources · Corrections · Privacy · Paper" are one group (span.footer-links) on their own line
  under the "Moonlight · Research exploration only ..." sentence, at 320, 390, 768 and 1280 px, day and night. The
  four links share one line top. The gap around every "·" is the same (today there is a wider gap before "Paper").
- The group wraps only as one: it never breaks, so one or two links are never alone on a line.
- Guide, Sources: the space above and below the ClinicalTrials.gov row's "Terms:" line matches the ChEMBL licence line's,
  within 2 px, at every width (wrapping is not compared, MAIN 9). Its
  "Terms:" line is styled like the licence line under ChEMBL (same size, line height, colour), no extra margin.
- The words of the footer and of the Sources rows are unchanged; the new CSS is screen only (print stays).
Needs node with playwright for the browser checks (skipped without).
"""

import html
import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, guide_page, site_chrome, version  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "ftr1" / "probe.js"
WIDTHS = [320, 390, 768, 1280]
WORDS = "Sources · Corrections · Privacy · Paper & Dataset"  # FTR2 (Shreshth, 8 Dec): Paper is "Paper & Dataset", one group
pytestmark = helper.MARKS


@pytest.fixture
def pages(monkeypatch):
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    monkeypatch.setenv("GUIDE_PAGE_ENABLED", "1")
    api.forget_answers()
    client = TestClient(api.app, follow_redirects=False)
    found = {"home": client.get("/").text, "guide": client.get("/guide").text}
    api.forget_answers()
    return found


def _plain(html_text):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html_text)).strip())  # FTR2: "&amp;" reads "&"


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def _probe(pages, tmp_path, shots=None):
    files = {}
    for name, page in pages.items():
        f = tmp_path / f"{name}.html"
        f.write_text(page, encoding="utf-8")
        files[name] = str(f)
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"pages": files, "widths": WIDTHS, "shots": str(shots) if shots else None}))
    run = subprocess.run([_node(), str(PROBE), str(cfg)], capture_output=True, text=True, timeout=600, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


@pytest.fixture
def seen(pages, tmp_path):
    return _probe(pages, tmp_path)


def test_the_four_links_are_one_group_in_the_markup_with_the_same_words(pages):
    for name, page in pages.items():
        group = re.search(r'<span class="footer-links">(.*?)</span></div>', page, re.S)
        assert group, name
        assert _plain(group.group(1)) == WORDS, name
        assert group.group(1).count("<a ") == 5, name  # FTR2: Paper and Dataset are two links in one group
        note = re.search(r'<div class="footer-note">(.*?)</div>', page, re.S).group(1)
        assert _plain(note) == ("Moonlight · Research exploration only · Not clinical findings · Data from Open Targets, "
                                "ClinicalTrials.gov and other public sources: " + WORDS), name


def test_the_footer_css_is_screen_only_and_print_is_not_touched():
    css = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    block = re.search(r"/\* Ticket FTR1.*?\*/\n(@media screen\{.*?\})\n", css, re.S).group(1)
    assert block.startswith("@media screen{") and ".footer-links" in block
    assert "print" not in block
    assert "@media print{.footer" not in css  # no print rule for the footer was added or changed


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("name", ["home", "guide"])
def test_the_four_links_share_one_line_under_the_sentence_and_the_dots_gaps_are_equal(seen, name, width, mode):
    f = seen[name][str(width)][mode]["footer"]
    assert f["hasGroup"] and f["order"] == WORDS
    assert f["fits"]
    tops = {round(link["top"]) for link in f["links"]}
    assert len(f["links"]) == 4 and len(tops) == 1, f["links"]  # one line top
    assert f["sentenceBottom"] is not None and f["groupTop"] >= f["sentenceBottom"] - 1, f  # on its own line, below
    assert len(f["gaps"]) == 6
    assert max(f["gaps"]) - min(f["gaps"]) <= 0.5, f["gaps"]  # the same gap around every dot (Paper's was wider)
    assert f["groupWidth"] <= f["noteWidth"] + 0.5  # the group fits the note: it need not wrap at all


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_the_gaps_around_the_terms_line_match_the_chembl_licence_line(seen, width, mode):
    rows = seen["guide"][str(width)][mode]["sources"]
    ct, chembl = rows["ClinicalTrials.gov"], rows["ChEMBL"]
    # MAIN 9's ruling: compare the gaps around the licence line ("Terms:" against ChEMBL's), not how any text wraps.
    # It holds at every width, 320 px included, in day and night. The gaps are measured from the words' own boxes
    # (a 44 px tap area around a link is not part of them): the space from the line above to the first words, and
    # from the last words to the row's bottom rule.
    for key in ("gapAbove", "gapBelow"):
        assert abs(ct[key] - chembl[key]) <= 2, (key, ct, chembl)
    assert ct["smallMargin"] == chembl["smallMargin"] == "0px/0px"  # no extra paragraph margin
    assert ct["smallFont"] == chembl["smallFont"]  # styled like the licence line
