"""Ticket EA7a in a real browser: /expanded-access at 320 and 1280, light and night, with Olpasiran (NCT07079267),
a record whose register lists no condition, in view. Its disease slot reads "Not given in the record", under Other,
in the "who it covers" line's own colour and size, readable (4.5:1 or more), and the page does not scroll sideways.
tests/ea7a/probe.js measures it. Skipped where node with playwright is not installed (CI installs both).
Set EA7A_SHOTS to a folder to keep a screenshot of the row for each view.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from moonlight import expanded_access as ea
from moonlight import expanded_access_page as eap
from tests.test_expanded_access_ea1 import _listed_site

ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "ea7a" / "probe.js"
WIDTHS = [320, 1280]
SCHEMES = ["light", "dark"]
OLPASIRAN = "NCT07079267"


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


@pytest.fixture(scope="module")
def report(tmp_path_factory):
    node = _node()
    data = ea.current()
    folder = tmp_path_factory.mktemp("ea7a")
    page = folder / "expanded-access.html"
    page.write_text(eap.page(data, _listed_site(data)), encoding="utf-8")
    cfg = folder / "cfg.json"
    cfg.write_text(json.dumps({"widths": WIDTHS, "schemes": SCHEMES, "page": str(page), "nct": OLPASIRAN,
                               "shots": os.environ.get("EA7A_SHOTS") or None}))
    run = subprocess.run([node, str(PROBE), str(cfg)], capture_output=True, text=True, timeout=300, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_every_view_was_measured(report):
    assert {(v["width"], v["scheme"]) for v in report} == {(w, s) for w in WIDTHS for s in SCHEMES}


def test_olpasiran_says_not_given_under_other(report):
    for v in report:
        assert v["section"] == eap.OTHER_SLUG and v["gap"] and v["text"] == eap.WHO_NONE, v
        assert v["disHeight"] > 0, v


def test_it_is_in_the_who_lines_colour_and_size_and_readable(report):
    for v in report:
        assert v["gapColor"] == v["whoColor"] and v["gapSize"] == v["whoSize"], v
        assert v["contrast"] >= 4.5, v


def test_no_sideways_scroll(report):
    for v in report:
        assert v["inside"] and v["scrollWidth"] <= 0, v
