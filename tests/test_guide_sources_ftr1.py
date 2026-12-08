"""Ticket FTR1. The guide's Sources rows. Spacing only: no word changes.

EXAMPLE (each line below is a test; saved files only, no network):
- Guide, Sources: the space above and below the ClinicalTrials.gov row's "Terms:" line matches the ChEMBL licence line's,
  within 2 px, at every width (wrapping is not compared, MAIN 9). Its
  "Terms:" line is styled like the licence line under ChEMBL (same size, line height, colour), no extra margin.
CHROME1 (8 Dec): FTR1's footer checks (the links group in the markup and in a real browser, its screen-only CSS) are in
tests/test_chrome.py, with every other check of the header and footer; this file was tests/test_footer_links_ftr1.py.
Needs node with playwright for the browser checks (skipped without).
"""

import json
import pathlib
import shutil
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, version  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "ftr1" / "probe.js"
WIDTHS = [320, 390, 768, 1280]
pytestmark = helper.MARKS


@pytest.fixture
def pages(monkeypatch):
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    monkeypatch.setenv("GUIDE_PAGE_ENABLED", "1")
    api.forget_answers()
    client = TestClient(api.app, follow_redirects=False)
    found = {"guide": client.get("/guide").text}
    api.forget_answers()
    return found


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
