"""Ticket FIRST1. Undo FIRST1 on a drawn disease page, so older "taking X out gives the old hash" proofs still hold.

FIRST1 (Kashish, 9 Dec) changed three things on a disease page:
  1. a listed page with 0 on its main Approved list and 1 or more in trials (and nothing in the red or the
     no-regulator box) opens on In trials when its address names no tab, and its script keeps that tab;
  2. those pages carry one line above the tabs (id="first-tab-line");
  3. every disease page's CSS carries one rule, #first-tab-line{...}.

A page opened with no tab and one opened with ?tab=trials are now the same bytes, so the undo of 1 and 2 cannot
be read from the page text alone. off(monkeypatch) is that undo: while a page is drawn, the opening tab is
Approved again and there is no line (disease_page.first_tab and first_tab_line, the only two places FIRST1
decides them; tests/test_zz_first1_first_tab.py checks what they do). restore(page) takes rule 3 out.

It is the newest change's undo, so it is applied first, before the undo of any older change (LBL1's, then the rest).
"""

from moonlight import disease_page

CSS_RULE = "\n#first-tab-line{margin:16px 0 0}/* FIRST1: 16 px above the line, no box; the tabs keep their 16 px below it */"


def off(monkeypatch) -> None:
    """Draw pages as before FIRST1: Approved first, no line, the script unchanged."""
    monkeypatch.setattr(disease_page, "first_tab", lambda row: disease_page.FIRST_TAB)
    monkeypatch.setattr(disease_page, "first_tab_line", lambda row: "")


def restore(page: str) -> str:
    """The page without FIRST1's one CSS rule. A page drawn without disease_page's CSS is returned as it is."""
    assert page.count(CSS_RULE) <= 1
    assert 'id="first-tab-line"' not in page, "draw the page with first1_restore.off(monkeypatch) first"
    return page.replace(CSS_RULE, "")
