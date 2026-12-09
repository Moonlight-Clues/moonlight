"""Ticket FIRST1. Disease pages only.

1. A listed disease page with 0 medicines on its own Approved list and 1 or more in trials opens on the
   In trials tab. ?tab=approved still shows Approved. Pages with 1 or more approved, or 0 in trials: no change.
2. Above the tabs on those pages, one line, UNSIGNED:
   "No medicine is listed as approved for this exact name in Open Targets. {t} medicines are in trials for it."
   With t = 1: "... 1 medicine is in trials for it."
3. Works without scripts. The canonical address stays the clean one. The sitemap, .json routes and MCP answers
   do not change.

One choice made here, for Kashish to check: a page whose main Approved list is empty but whose red box or
no-regulator box holds a card keeps Approved first and gets no line. The database lists those cards as
approved for this disease, so "No medicine is listed as approved" would be untrue there (D-1, ticket D2-I).

The pages are the 18 proof pages tests/test_medicine_pages_med3.py builds (P4's own build, no network):
heritable PAH (0 approved, 1 in trials), fragile X syndrome (0 approved, 28 in trials) and asthma
(42 approved).
"""

import re

import pytest

from test_medicine_pages_med3 import built, site_off  # noqa: F401  (the 18 proof disease pages)
from test_medicine_pages_med3 import element, opening_tag, strip_inert, text_of
import test_medicine_pages_med3 as med3

from moonlight import disease_page

pytestmark = med3.pytestmark

FRAGILE_X, HPAH, ASTHMA = "fragile-x-syndrome", "heritable-pulmonary-arterial-hypertension", "asthma"
LINE_28 = ("No medicine is listed as approved for this exact name in Open Targets. "
           "28 medicines are in trials for it.")
LINE_1 = ("No medicine is listed as approved for this exact name in Open Targets. "
          "1 medicine is in trials for it.")
SCRIPT_APPROVED = "currentTab = named || FIRST_TAB;"
SCRIPT_TRIALS = 'currentTab = named || "trials";'


def _row(built, slug):
    return disease_page.Pages.open(built["pages"]).by_slug(slug)


def _open_panel(page):
    shown = [name for name in disease_page.TABS if "hidden" not in opening_tag(page, f"panel-{name}")]
    assert len(shown) == 1, shown
    return shown[0]


def _on_tab(page):
    on = [name for name in disease_page.TABS if 'aria-current="true"' in opening_tag(page, f"tab-{name}")]
    assert len(on) == 1, on
    assert ' on"' in opening_tag(page, f"tab-{on[0]}")
    return on[0]


# ------------------------------------------------------------------ item 1 and 2: the page that opens on In trials

def test_the_rows_are_the_cases_the_ticket_names(built):
    fx, hp, asthma = _row(built, FRAGILE_X), _row(built, HPAH), _row(built, ASTHMA)
    assert (fx["level"], fx["approved_main"], fx["trials_tab"]) == ("listed", 0, 28)
    assert (hp["level"], hp["approved_main"], hp["trials_tab"]) == ("listed", 0, 1)
    assert asthma["approved_main"] >= 1 and asthma["trials_tab"] >= 1
    assert disease_page.first_tab(fx) == disease_page.first_tab(hp) == "trials"
    assert disease_page.first_tab(asthma) == "approved"


def test_zero_approved_and_28_in_trials_opens_on_in_trials_with_the_line_above_the_tabs(site_off):
    r = site_off.get(f"/disease/{FRAGILE_X}")
    assert r.status_code == 200
    page = r.text
    assert _open_panel(page) == "trials" and _on_tab(page) == "trials"
    assert text_of(element(page, "first-tab-line")) == LINE_28
    assert opening_tag(page, "first-tab-line") == '<p class="wrong-way-line" id="first-tab-line">'
    # One line, above the tabs: after the tiles and the "On this page" rail, right before the tab bar.
    assert page.count('id="first-tab-line"') == 1
    assert page.index('id="tiles"') < page.index('id="first-tab-line"') < page.index('id="tabs"')
    assert re.search(r'id="first-tab-line">[^<]*</p>\s*<nav class="tabs"', page)
    # The page's script keeps the tab the server drew.
    assert SCRIPT_TRIALS in page and SCRIPT_APPROVED not in page


def test_one_in_trials_says_1_medicine_is(site_off):
    page = site_off.get(f"/disease/{HPAH}").text
    assert _open_panel(page) == "trials" and _on_tab(page) == "trials"
    assert text_of(element(page, "first-tab-line")) == LINE_1
    assert "1 medicines" not in text_of(element(page, "first-tab-line"))


def test_tab_approved_still_shows_approved_and_the_line_stays(site_off):
    page = site_off.get(f"/disease/{FRAGILE_X}?tab=approved").text
    assert _open_panel(page) == "approved" and _on_tab(page) == "approved"
    assert text_of(element(page, "first-tab-line")) == LINE_28
    # The script: a named tab wins over the opening tab, so ?tab=approved stays on Approved.
    assert "const named = TABS.includes(linked.get(\"tab\")) ? linked.get(\"tab\") : null;" in page


def test_tab_trials_is_the_same_page_as_no_tab(site_off):
    assert site_off.get(f"/disease/{FRAGILE_X}?tab=trials").text == site_off.get(f"/disease/{FRAGILE_X}").text


def test_works_without_scripts_the_open_panel_and_the_tab_links_are_in_the_html(site_off):
    page = strip_inert(site_off.get(f"/disease/{FRAGILE_X}").text)
    assert "hidden" not in opening_tag(page, "panel-trials")
    assert "hidden" in opening_tag(page, "panel-approved")
    assert 'href="?tab=approved#tabs"' in opening_tag(page, "tab-approved")
    assert LINE_28 in text_of(page)


def test_the_canonical_address_stays_the_clean_one(site_off):
    for address in (f"/disease/{FRAGILE_X}", f"/disease/{FRAGILE_X}?tab=approved"):
        page = site_off.get(address).text
        assert f'<link rel="canonical" href="https://moonlightclues.com/disease/{FRAGILE_X}">' in page
        assert "?tab=" not in re.search(r'<link rel="canonical"[^>]*>', page).group(0)


# ------------------------------------------------------------------ no change elsewhere

def test_one_or_more_approved_opens_on_approved_with_no_line(site_off):
    page = site_off.get(f"/disease/{ASTHMA}").text
    assert _open_panel(page) == "approved" and _on_tab(page) == "approved"
    assert 'id="first-tab-line"' not in page
    assert SCRIPT_APPROVED in page and SCRIPT_TRIALS not in page
    # No tab and ?tab=approved are the same page, as before.
    assert page == site_off.get(f"/disease/{ASTHMA}?tab=approved").text


def test_every_proof_page_with_approved_medicines_is_unchanged_by_the_ticket(built, site_off):
    pages = disease_page.Pages.open(built["pages"])
    slugs = [r["slug"] for r in pages._all("select slug from page")]
    checked = 0
    for slug in slugs:
        row = pages.by_slug(slug)
        if row["approved_main"] == 0:
            continue
        page = site_off.get(f"/disease/{slug}").text
        assert 'id="first-tab-line"' not in page, slug
        assert _open_panel(page) == "approved", slug
        checked += 1
    assert checked >= 10


def _with(row, **changes):
    return {**row, **changes}


@pytest.mark.parametrize("change", [{"approved_red": 1}, {"approved_no_regulator": 2}])
def test_a_card_in_the_red_or_no_regulator_box_keeps_approved_first_and_no_line(built, change):
    row = _with(_row(built, FRAGILE_X), **change)
    assert not disease_page.opens_on_trials(row)
    assert disease_page.first_tab(row) == "approved" and disease_page.first_tab_line(row) == ""


def test_zero_in_trials_or_an_unlisted_page_does_not_change(built):
    row = _row(built, FRAGILE_X)
    assert disease_page.first_tab(_with(row, trials_tab=0)) == "approved"
    assert disease_page.first_tab_line(_with(row, trials_tab=0)) == ""
    assert disease_page.first_tab(_with(row, level="unlisted")) == "approved"
    assert disease_page.first_tab_line(_with(row, level="unlisted")) == ""


def test_the_line_uses_the_rows_own_count_with_thousands():
    row = {"level": "listed", "approved_main": 0, "trials_tab": 1234, "approved_red": 0,
           "approved_no_regulator": 0}
    assert disease_page.first_tab_line(row) == (
        '<p class="wrong-way-line" id="first-tab-line">No medicine is listed as approved for this exact name in '
        'Open Targets. 1,234 medicines are in trials for it.</p>')


def test_the_script_swap_fails_loudly_if_the_live_page_moves():
    with pytest.raises(ValueError):
        disease_page._script_opening_on("no such line here", "trials")
    assert disease_page._script_opening_on("anything", "approved") == "anything"


def test_the_words_are_marked_unsigned():
    source = disease_page.__file__
    text = open(source, encoding="utf-8").read()
    assert re.search(r'^W_FIRST1 = \([^)]*\)  # UNSIGNED$', text, re.M)
    assert re.search(r'^W_FIRST1_ONE = \([^)]*\)  # UNSIGNED$', text, re.M)


def test_the_words_are_the_tickets_word_for_word():
    assert disease_page.W_FIRST1 == ("No medicine is listed as approved for this exact name in Open Targets. "
                                     "{t} medicines are in trials for it.")
    assert disease_page.W_FIRST1_ONE == ("No medicine is listed as approved for this exact name in Open Targets. "
                                         "1 medicine is in trials for it.")


def test_the_line_has_its_one_style_rule_16_px_above_and_no_box():
    assert "#first-tab-line{margin:16px 0 0}" in disease_page.NEW_CSS
    rule = re.search(r"#first-tab-line\{([^}]*)\}", disease_page.NEW_CSS).group(1)
    assert rule == "margin:16px 0 0"  # no border, no background, no padding
    assert disease_page.NEW_CSS.count("#first-tab-line") == 1


# ------------------------------------------------------------------ item 4: in a real browser

LAYOUT = med3.helper.ROOT / "tests" / "first1" / "layout.js"


@pytest.fixture(scope="module")
def browser_seen(built):
    """The three pages, and fragile X with ?tab=approved, opened by tests/first1/layout.js at 320 to 1440 px,
    day and night. The server is P6's own app on the proof pages; every outside request is refused."""
    import json
    import shutil
    import socket
    import subprocess
    import threading
    import time

    import uvicorn

    from moonlight import api, fetch, ot_copy, trials, version

    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv(ot_copy.FILE_ENV, str(built["cut"]))
        ot_copy.forget()
        mp.setattr(fetch, "_send", med3.P4.refuse_http)
        mp.setattr(api, "_pages", disease_page.Pages.open(built["pages"]))
        mp.setattr(api, "_trials", trials.Trials.open())
        mp.setattr(api, "_today", lambda: med3.TODAY)
        mp.setattr(version, "FINGERPRINT", med3.helper.FIXED_FINGERPRINT)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(api.app, host="127.0.0.1", port=port, log_level="error",
                                               lifespan="off"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        while not server.started:
            time.sleep(0.05)
        try:
            paths = [f"/disease/{FRAGILE_X}", f"/disease/{HPAH}", f"/disease/{ASTHMA}",
                     f"/disease/{FRAGILE_X}?tab=approved"]
            run = subprocess.run([node, str(LAYOUT), f"http://127.0.0.1:{port}", json.dumps(paths)],
                                 capture_output=True, text=True, timeout=900)
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            ot_copy.forget()
            api.forget_answers()
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_in_a_browser_the_script_keeps_the_tab_the_server_drew(browser_seen):
    expect = {f"/disease/{FRAGILE_X}": ("trials", LINE_28), f"/disease/{HPAH}": ("trials", LINE_1),
              f"/disease/{ASTHMA}": ("approved", None), f"/disease/{FRAGILE_X}?tab=approved": ("approved", LINE_28)}
    for path, (tab, line) in expect.items():
        for key, seen in browser_seen[path].items():
            assert seen["errors"] == [], (path, key)
            assert seen["shown"] == [tab] and seen["selected"] == [tab], (path, key)
            assert seen["line"] == line, (path, key)
            # Opening a page does not write a ?tab= into its address.
            assert seen["address"] == path, (path, key)


def test_in_a_browser_the_line_sits_above_the_tabs_no_sideways_scroll_and_44px_taps(browser_seen):
    for path, by_view in browser_seen.items():
        for key, seen in by_view.items():
            assert seen["sideways"] <= 0, (path, key)
            assert seen["smallestTap"] >= 44, (path, key, seen["smallestTap"])
            if seen["line"] is not None:
                assert seen["lineVisible"] and seen["lineAboveTabs"] and seen["lineInside"], (path, key)
                assert seen["tilesToLine"] == 16 and seen["lineToTabs"] == 16, (path, key, seen)


def test_in_a_browser_night_view_is_on_for_the_night_runs(browser_seen):
    for path, by_view in browser_seen.items():
        for key, seen in by_view.items():
            assert seen["mode"] == ("dark" if key.startswith("dark") else "light"), (path, key)
