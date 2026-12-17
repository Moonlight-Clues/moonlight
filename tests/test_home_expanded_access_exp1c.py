"""Pass EXP1c (EXP1 canvas, "Home browse grid"). The home page's sixth "Or browse" card, Expanded access, behind
EXPANDED_ACCESS_ENABLED; and GROUP1's words in the home page's own search results.

EXAMPLE (each line below is a test; saved files only, no network):
- The card's two lines are "Expanded access" and "{n} records", signed by Shreshth 2026-12-15 in words.json (ticket
  EA4); the holding file moonlight/expanded_access_words.json is empty. {n} is the count of records /expanded-access
  shows, read from EA1's data (161 today).
- Switch on (with HOME_V3_ENABLED): six cards, Expanded access last, linking to /expanded-access. The five other
  cards' words and links are unchanged, and nothing else on the page changes but the card and its grid rules.
- Switch off: the home page changes nothing but GROUP1's words, with HOME3 on or off.
- GROUP1 (signed Shreshth 2026-12-15): web/index.html, the home page, says "Turns it up", "Turns it down" and
  "{names} work as one.", whatever the switches; the disease, medicine and protein pages read the same words from it.
  Its "How to read a card" picture of a live card, which /guide shows too, says "Turns it down" (Kashish, EA4).
- In a real browser (skipped without node and playwright), at 320, 359, 360, 390, 759, 760 and 1280 px, day and night:
  under 360 px the six cards are two even columns (ticket HOME4 took out EXP1c's full-width rule; with the switch off
  Clinical trials is full width as before); from 360 px the two share the bottom row; from 760 px the grid is 3 by 2. No
  sideways scroll, every card 44 px or more, every word 4.5 to 1.
"""

import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_home3 as home3  # noqa: E402  (its built site and its helpers)

from moonlight import api, disease_page, expanded_access, expanded_access_page, home_page, home_v3, ot_copy  # noqa: E402

pytestmark = home3.pytestmark
built = home3.built
ROOT = home3.ROOT
HERE = ROOT / "tests" / "exp1c"

TILE, TILE_LINE = "Expanded access", "{n} records"
SHOWN = 161  # EA1's data today: the records /expanded-access shows
FIVE = [("/diseases", "Diseases"), ("/medicines", "Medicines"), ("/proteins", "Proteins"),
        ("/departments", "Departments"), ("/trials", "Clinical trials")]
# home_v3.CSS before this pass was eb48d6375d58ee0103ad8c6e1cd92e7d4123a9193a06a168b2f011f7a9876c16. Ticket HOME4 moved it
# (items 1, 2 and 4: 14 px tile corners, Space Grotesk tile names, the scientists link's two rules).
CSS_TODAY = "1020e61763059a522b82b6de4e331247e681423530bd294d49d975d9e0ac25b3"

# GROUP1's words, and the words web/index.html said before them.
GROUP1 = (("Turns it up</span></template>", "Up</span></template>"),
          ("Turns it down</span></template>", "Down</span></template>"),
          ('listed(pieces) + " work as one."', 'listed(pieces) + " are pieces of one machine, counted once."'),
          # "How to read a card" (also /guide's picture): the badge says what the live card says.
          ('</svg>Turns it down</span><span class="k" aria-label="C">', '</svg>Down</span><span class="k" aria-label="C">'))


def _old_words(text: str) -> str:
    for new, old in GROUP1:
        assert text.count(new) == 1, new
        text = text.replace(new, old)
    return text


@pytest.fixture
def site(built, monkeypatch, tmp_path):
    make = home3._site(built, monkeypatch)

    def page(ea=False, old_index=False, **switches):
        if ea:
            monkeypatch.setenv(expanded_access.SETTING, "1")
        else:
            monkeypatch.delenv(expanded_access.SETTING, raising=False)
        if old_index:  # web/index.html as it was before GROUP1's words came to it
            old = tmp_path / "index.html"
            old.write_text(_old_words(home3.ROOT.joinpath("web", "index.html").read_text(encoding="utf-8")),
                           encoding="utf-8")
            monkeypatch.setattr(api, "PAGE", old)
        else:
            monkeypatch.setattr(api, "PAGE", ROOT / "web" / "index.html")
        return make(**switches).get("/").text
    yield page
    ot_copy.forget()
    api.forget_answers()


def _cards(page):
    return home3._cards(home3._home(page))


# ------------------------------------------------------------------ the words

def test_the_card_s_two_lines_are_signed_in_words_json_and_the_holding_file_is_empty():
    assert expanded_access_page.HOME_TILE == TILE and expanded_access_page.HOME_TILE_LINE == TILE_LINE
    words = {w["key"]: w for w in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    for key, text in (("HOME_TILE", TILE), ("HOME_TILE_LINE", TILE_LINE)):
        assert words["expanded_access_page." + key] == {
            "key": "expanded_access_page." + key, "file": "moonlight/expanded_access_page.py", "text": text,
            "signed_by": "Shreshth", "signed_on": "2026-12-15"}
    assert json.loads(expanded_access_page.WORDS_FILE.read_text(encoding="utf-8")) == []
    assert expanded_access_page.unsigned_rows() == []


def test_the_count_is_ea1_s_shown_records():
    assert len(expanded_access.current().entries) == SHOWN


def test_cards_put_expanded_access_last_with_its_count():
    assert home_v3.cards(trials=27104, expanded_access=SHOWN)[-1] == home_v3.Card(TILE, "161 records",
                                                                                   "/expanded-access")
    assert home_v3.cards(expanded_access=1234)[0].line == "1,234 records"
    assert all(card.name != TILE for card in home_v3.cards(diseases=3, trials=4))


# ------------------------------------------------------------------ switch on

def test_on_six_cards_the_five_unchanged_and_expanded_access_last(site):
    off, on = _cards(site()), _cards(site(ea=True))
    assert [(href, name) for href, name, _ in off] == FIVE
    assert on[:5] == off  # the five cards' words and links, unchanged
    assert on[5] == ("/expanded-access", TILE, f"{SHOWN} records")
    assert 'class="h3-br h3-n6"' in home3._home(site(ea=True))


def test_on_nothing_else_changes_but_the_card_and_its_grid_rules(site):
    off, on = site(), site(ea=True)
    card = f'<li><a href="/expanded-access"><b>{TILE}</b><span>{SHOWN} records</span></a></li>'
    assert on.count(card) == 1 and on.count(home_v3.SIX_CSS) == 1
    assert on.replace(card, "").replace(home_v3.SIX_CSS, "").replace("h3-br h3-n6", "h3-br h3-n5") == off


def test_on_the_grid_rules_are_the_canvas_s():
    css = home_v3.SIX_CSS
    # Ticket HOME4 (item 3) took out the rule that made the last two cards full width under 360 px.
    assert "@media (max-width:359.98px)" not in css and "nth-last-child" not in css
    assert "@media (min-width:760px){.h3-br.h3-n6{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}}" in css


def test_on_without_home3_there_is_no_card(site):
    assert TILE not in site(ea=True, v3=False, v2=True, sky=True)
    assert site(ea=True, v3=False) == site(v3=False)


# ------------------------------------------------------------------ switch off

@pytest.mark.parametrize("switches", [{}, {"v3": False}, {"v3": False, "v2": True, "sky": True},
                                      {"trials": False, "departments": False}])
def test_off_the_home_page_changes_nothing_but_group1_s_words(site, switches):
    now, before = site(**switches), site(old_index=True, **switches)
    assert _old_words(now) == before
    for word in ("expanded-access", "Expanded access", f"{SHOWN} records", "h3-n6", "nth-last-child"):
        assert word not in now


def test_off_home3_s_style_is_today_s():
    assert hashlib.sha256(home_v3.CSS.encode("utf-8")).hexdigest() == CSS_TODAY
    assert "h3-n6" not in home_v3.CSS


# ------------------------------------------------------------------ GROUP1 on the home page

@pytest.mark.parametrize("switches", [{}, {"v3": False}, {"v3": False, "v2": True, "sky": True}, {"ea": True}])
def test_the_home_page_s_search_results_say_group1_s_words(site, switches):
    page = site(**switches)
    up = re.search(r'<template id="direction-up">(.*?)</template>', page, re.S).group(1)
    down = re.search(r'<template id="direction-down">(.*?)</template>', page, re.S).group(1)
    assert up.endswith("</svg>Turns it up</span>") and down.endswith("</svg>Turns it down</span>")
    assert 'line.textContent = listed(pieces) + " work as one.";' in page
    assert "pieces of one machine" not in page


def test_the_words_are_group1_s_signed_ones():
    assert disease_page.TURNS == {"up": "Turns it up", "down": "Turns it down"}
    assert disease_page.MACHINE == " work as one."


def test_the_other_pages_stop_rather_than_show_the_old_words():
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    assert disease_page._turns_words(page) == page
    for new, old in GROUP1[:3]:  # the two badges and the note, which those pages read
        with pytest.raises(RuntimeError, match="GROUP1"):
            disease_page._turns_words(page.replace(new, old))


# ------------------------------------------------------------------ in a real browser (skipped without node + playwright)

WIDTHS = (320, 359, 360, 390, 759, 760, 1280)


@pytest.fixture(scope="module")
def drawn(built, tmp_path_factory):
    node = shutil.which("node")
    has = "process.exit(require('fs').existsSync(require('playwright').chromium.executablePath()) ? 0 : 1)"
    if not node or subprocess.run([node, "-e", has], capture_output=True).returncode:
        pytest.skip("needs node with playwright and its browser to open a real browser")
    folder = tmp_path_factory.mktemp("exp1c-browser")
    mp = pytest.MonkeyPatch()
    try:
        make = home3._site(built, mp)
        mp.delenv(expanded_access.SETTING, raising=False)
        off = make().get("/").text
        mp.setenv(expanded_access.SETTING, "1")
        on = make().get("/").text
    finally:
        mp.undo()
        ot_copy.forget()
        api.forget_answers()
    files = {"off": off, "on": on}
    for name, text in files.items():
        (folder / f"{name}.html").write_text(text, encoding="utf-8")
    shots = os.environ.get("EXP1C_SHOTS", "")
    if shots:
        pathlib.Path(shots).mkdir(parents=True, exist_ok=True)
    plan = {"shots": shots, "items": [{"name": f"{name}-{width}-{scheme}", "html": str(folder / f"{name}.html"),
                                       "width": width, "height": 900, "scheme": scheme, "js": True}
                                      for name in files for width in WIDTHS for scheme in ("light", "dark")]}
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    done = subprocess.run([node, str(HERE / "probe.js"), str(folder / "plan.json")], capture_output=True, text=True,
                          timeout=280)
    assert done.returncode == 0, done.stderr
    return {r["name"]: r for r in json.loads(done.stdout)}


def _on(drawn):
    return [r for name, r in drawn.items() if name.startswith("on-")]


def test_in_a_browser_six_cards_and_nothing_scrolls_sideways(drawn):
    for r in drawn.values():
        assert not r["sideways"], r["name"]
        assert len(r["cards"]) == (6 if r["name"].startswith("on-") else 5), r["name"]


def test_in_a_browser_every_card_is_a_44_px_target_and_every_word_4_5_to_1(drawn):
    for r in _on(drawn):
        for c in r["cards"]:
            assert c["linkW"] >= 44 and c["linkH"] >= 44, (r["name"], c["name"])
            assert min(c["ratios"]) >= 4.5, (r["name"], c["name"])


def test_in_a_browser_under_360_six_cards_in_two_even_columns_and_five_as_before(drawn):
    """Ticket HOME4 (item 3): under 360 px the six cards are one even grid of two columns, no card full width.
    With five (the switch off) Clinical trials is full width, as before."""
    for width in (320, 359):
        for scheme in ("light", "dark"):
            on, off = drawn[f"on-{width}-{scheme}"], drawn[f"off-{width}-{scheme}"]
            first, trials, ea = on["cards"][0], on["cards"][4], on["cards"][5]
            assert trials["name"] == "Clinical trials" and ea["name"] == TILE
            assert abs(trials["width"] - ea["width"]) < 1 and abs(first["width"] - ea["width"]) < 1, on["name"]
            assert abs(trials["top"] - ea["top"]) < 1 and ea["left"] > trials["left"], on["name"]
            assert len({round(c["top"]) for c in on["cards"]}) == 3, on["name"]  # three rows of two
            assert off["cards"][4]["width"] > off["cards"][0]["width"] * 1.8, off["name"]


def test_in_a_browser_from_360_expanded_access_beside_clinical_trials(drawn):
    for width in (360, 390, 759):
        for scheme in ("light", "dark"):
            r = drawn[f"on-{width}-{scheme}"]
            cards = r["cards"]
            assert len({round(c["top"]) for c in cards}) == 3, r["name"]  # three rows of two
            trials, ea = cards[4], cards[5]
            assert round(trials["top"]) == round(ea["top"]) and ea["left"] > trials["left"], r["name"]
            assert abs(trials["width"] - ea["width"]) < 1 and abs(cards[0]["width"] - ea["width"]) < 1, r["name"]


def test_in_a_browser_from_760_three_by_two(drawn):
    for width in (760, 1280):
        for scheme in ("light", "dark"):
            r = drawn[f"on-{width}-{scheme}"]
            tops = sorted({round(c["top"]) for c in r["cards"]})
            assert len(tops) == 2, r["name"]
            for row in tops:
                assert len([c for c in r["cards"] if round(c["top"]) == row]) == 3, r["name"]
            assert [c["name"] for c in r["cards"] if round(c["top"]) == tops[1]] == \
                   ["Departments", "Clinical trials", TILE], r["name"]
