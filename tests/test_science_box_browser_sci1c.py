"""Ticket SCI1c: the "For scientists" box in a real browser.

The box for HBB, EGFR, NR3C1 and the row with the most sites in the file is drawn inside the site's own page shell (disease_page._head with the box's CSS, header, safety
line, footer), then opened at 320 and 390 px wide, light and night, in Inter and in DejaVu Sans, with scripts on and
off. Closed and open: no sideways scroll, nothing outside the box, every link and the summary at least 44 px tall,
and the night page draws the box on the night paper. With scripts off the box opens by a tap and every row is there.

tests/sci1c/probe.js measures. Skipped where node with playwright is not installed. Screenshots go to SCI1C_SHOTS
when that is set.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from moonlight import disease_page, protein_science, science_box as box

ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "sci1c" / "probe.js"
WIDTHS = [320, 390]
SCHEMES = ["light", "dark"]
FONTS = ["Inter", "DejaVu Sans"]


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def _most_sites():
    rows = protein_science._document()["proteins"]
    ids = protein_science._ids_by_slug()
    slug_of = {protein_id: slug for slug, protein_id in ids.items()}
    best = max((pid for pid in rows if pid in slug_of), key=lambda pid: len(rows[pid]["sites"]))
    return slug_of[best]


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    node = _node()
    folder = tmp_path_factory.mktemp("sci1c")
    pages = []
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv(protein_science.SETTING, "1")
        for slug, symbol in [("hbb", "HBB"), ("egfr", "EGFR"), ("nr3c1", "NR3C1"), (_most_sites(), "LONGEST")]:
            inside = box.html(protein_science.row_for_slug(slug), symbol)
            assert inside
            head = disease_page._head(f"{symbol} test", None, None, "noindex", extra_css=box.CSS)
            page = disease_page._shell(head, f'<section class="results">{inside}</section>',
                                       disease_page._footer("abcdef012345", "", "26.12"))
            out = folder / f"{slug}.html"
            out.write_text(page, encoding="utf-8")
            pages.append({"name": slug, "file": str(out)})
    shots = os.environ.get("SCI1C_SHOTS", "")
    if shots:
        Path(shots).mkdir(parents=True, exist_ok=True)
    cfg = folder / "cfg.json"
    cfg.write_text(json.dumps({"widths": WIDTHS, "schemes": SCHEMES, "fonts": FONTS, "pages": pages, "shots": shots}))
    run = subprocess.run([node, str(PROBE), str(cfg)], capture_output=True, text=True, timeout=600, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_every_page_was_measured(result):
    assert len(result) == 4 * len(WIDTHS) * len(SCHEMES) * len(FONTS) * 2


def test_no_sideways_scroll_and_nothing_outside_the_box(result):
    bad = []
    for r in result:
        for state in ("closed", "opened"):
            m = r[state]
            if m["scrollWidth"] > m["clientWidth"] or m["off"]:
                bad.append((r["page"], r["width"], r["scheme"], r["font"], r["scripts"], state, m["scrollWidth"], m["off"][:3]))
    assert not bad, bad


def test_320_night_dejavu_sans(result):
    rows = [r for r in result if r["width"] == 320 and r["scheme"] == "dark" and r["font"] == "DejaVu Sans"]
    assert len(rows) == 8
    for r in rows:
        assert "DejaVu Sans" in r["opened"]["usedFont"]
        assert r["opened"]["scrollWidth"] <= 320
        assert r["opened"]["paper"] != "rgb(255, 255, 255)"    # the night paper, not the day one


def test_closed_then_opened_by_a_tap_with_scripts_off_too(result):
    for r in result:
        assert r["closed"]["open"] is False and r["closed"]["links"] == 0
        assert r["opened"]["open"] is True and r["opened"]["links"] >= 2 and r["opened"]["items"] >= 5


def test_taps_are_at_least_44_px(result):
    small = [(r["page"], r["width"], s) for r in result for s in r["opened"]["small"] + r["closed"]["small"]]
    assert not small, small
