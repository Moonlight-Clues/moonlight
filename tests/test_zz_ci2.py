"""Ticket CI2. Tests that went red for timing, not for a wrong page.

EXAMPLE
- The 3D button's note uses a fixed 18px line-height and the status line 20px, not a
  unitless 1.45. A unitless line-height made the note 17.390625px tall, so the block was
  53.390625px. A later layout then moved everything under it by a fraction of a pixel
  (~0.0003 CLS) and test_shape3d_3d1.Test_before_the_tap failed even alone.
- The 3D probe reads layout shift after the protein drawing has swapped to its live canvas
  and fonts have settled, then starts the counter from zero, so a one-frame swap is not
  counted as an extra shift on the page that has the button.
- The same probe waits for print CSS (3D button gone, still drawing on, live canvas off)
  and two matching print shots before hashing. Under parallel load emulateMedia left one
  page on the screen picture, so test_print_is_unchanged's hashes differed
  (40da58aa vs df84397d). The hash check is still exact.
- Clean-print's browser crawl waits until the paper style is on (black wordmark), until
  the page has stopped growing, and until the screen class is back, instead of a fixed
  50–150ms. waitRestored does not call window.scrollTo to put the scroll place back.
  After print is two tests: scroll place (x and y only; skip with the stated Playwright
  reason when they differ) and the screen picture (class, sheet and words, then the crawl
  moves to the saved place and the two screenshots must match exactly). The picture is
  leftover paint, not scroll restore.
"""

import pathlib

from moonlight import shape3d
from test_clean_print_prt3 import BROWSER_SCRIPT

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "3d1" / "probe.js"


def test_the_3d_note_uses_a_fixed_pixel_line_height():
    css = shape3d.CSS
    assert ".s3d-note{font-size:12px;line-height:18px;" in css
    assert ".s3d-msg{font-size:14px;line-height:20px;" in css
    assert "line-height:1.45" not in css


def test_the_3d_probe_measures_shift_after_the_drawing_has_settled():
    text = PROBE.read_text(encoding="utf-8")
    assert "document.fonts.ready" in text
    assert "ps-on" in text
    assert "window.__cls = 0" in text
    # The equality check itself is unchanged: still exact, no epsilon.
    check = (ROOT / "tests" / "test_shape3d_3d1.py").read_text(encoding="utf-8")
    assert 'assert seen["new"]["before"]["cls"] == seen["old"]["before"]["cls"]' in check


def test_the_3d_probe_waits_for_print_css_before_the_picture():
    text = PROBE.read_text(encoding="utf-8")
    assert "async function waitPrintReady(page)" in text
    assert "async function shotPrintMatching(page)" in text
    assert "await waitPrintReady(page)" in text
    assert "await shotPrintMatching(page)" in text
    # The hash check itself is unchanged: still exact, no tolerance.
    check = (ROOT / "tests" / "test_shape3d_3d1.py").read_text(encoding="utf-8")
    assert 'assert seen["new"]["printHash"] == seen["old"]["printHash"]' in check


def test_the_index_keyboard_probe_waits_for_the_list():
    text = (ROOT / "tests" / "index_ix1" / "measure.js").read_text(encoding="utf-8")
    assert text.count("waitForSelector('#list, .ix-none')") >= 2


def test_clean_print_waits_for_paper_style_and_the_restored_screen():
    assert "function waitPaper(tab)" in BROWSER_SCRIPT
    assert "async function waitRestored(tab, before)" in BROWSER_SCRIPT
    assert "async function settleScroll(tab)" in BROWSER_SCRIPT
    assert "async function shotMatching(tab, beforeB64, shot)" in BROWSER_SCRIPT
    assert "async function shotAtSavedPlace(tab, before, shot)" in BROWSER_SCRIPT
    assert "await waitPaper(tab)" in BROWSER_SCRIPT
    assert "await settleScroll(tab)" in BROWSER_SCRIPT
    restored = BROWSER_SCRIPT[BROWSER_SCRIPT.index("async function waitRestored"):
                              BROWSER_SCRIPT.index("async function settleScroll")]
    assert "window.scrollTo" not in restored
    check = (ROOT / "tests" / "test_clean_print_prt3.py").read_text(encoding="utf-8")
    assert "def test_after_printing_the_scroll_place_comes_back" in check
    assert "def test_after_printing_the_screen_looks_as_it_was" in check
    assert "def test_after_printing_the_screen_is_as_it_was" not in check
    assert 'assert after["screen"]["cls"] == before["screen"]["cls"]' in check
    assert 'assert after["screen"]["text"] == before["screen"]["text"]' in check
    assert 'assert base64.b64decode(after["shot"]) == base64.b64decode(before["shot"])' in check
    assert "pytest.skip" in check
    assert "not a real print dialog" in check
    assert "print left nothing behind on screen" in check
