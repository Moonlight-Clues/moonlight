"""Ticket DS1 (MAIN 8, 5 Dec). DA14's top 10 for the medicine pages. No wording changes.

EXAMPLE (each line below is one or more tests; saved answers only, no network):
1.  At 390 and below the drawing sits in a row beside the title: 112 px when that molecule's bonds are at least 9 px
    at 112 px, otherwise 140 px (MAIN 8, Q1: two sizes, decided per drawing from DR1's stored numbers). The 9 px
    rule holds everywhere. Abemaciclib (bonds 13.8 px at 140) is 112 px; sildenafil (11.0 px at 140) stays 140 px.
2.  With no tab asked for, the page opens on In trials when Approved is 0, and on New clues when both are 0.
3.  Approved cards: the disease name 17 px, the card's padding 12 px top and bottom and 16 px at the sides, the foot
    6 px under what is above it.
4.  Changed by MAIN 8 (5 Dec): from 1024 px, a page with no side rail (medicine pages, /medicines, /diseases and
    their letter pages) gives its header, content and footer one left edge and one width, centred. A page with a
    rail keeps its grid; its header and footer span the grid's outer edges.
5.  At 768 and up the drawing is 200 px wide.
6.  The credit line is 12 px with line height 1.4, and one line at 768 and up.
7.  Night view, large view: every dot and key swatch is its hue mixed 50% with #E6DFD3, and the letters on the dots
    are #101F31. The day view is unchanged.
8.  Tap targets of at least 44 px, the text size unchanged: a card's title link, the Quick start chip, the search
    input, the Explore button, the first-approved year link (12 px text, .source-link's size).
9.  The boxed-warning sentence is 14 px. The box is otherwise UI1's (MAIN 8, Q2: frame and red bar kept). The
    warning colour has one name, --warn, set once by web/index.html and used by every page.
10. The "Protein medicine" badge has no border, fill or padding: 13 px, weight 400, the muted colour.
11. The safety line is inside a landmark, and it still sticks to the top.
12. No words change: the visible text of every page is what it was (test_ds1 and the re-recorded saved pages).
"""

import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

from moonlight import corrections_page, disease_index, drawings, medicine_page

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_medicine_pages_med3 as med3  # noqa: E402  (its _row, _entry and RECORD builders)
import chrome  # noqa: E402  (ticket CHROME1: tests/chrome.py)
import chg1_pages  # noqa: E402  (ticket CHG1: the What changed box, taken out to reach these words)
import meds2_restore  # noqa: E402  (ticket MEDS2: the newest change, undone first)

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "ds1" / "probe.js"
PAGE = ROOT / "web" / "index.html"
ABEMACICLIB, SILDENAFIL = "CHEMBL3301610", "CHEMBL192"
SOURCE = "https://dailymed.nlm.nih.gov/x"
NIGHT_BASE, NIGHT_LETTER = "#E6DFD3", "#101F31"


def _molecule(chembl_id, name, approved=1, trials=0, **extra):
    approved_rows = [med3._entry(f"MONDO_{n}", f"a{n}", f"approved disease {n}", warning="Red words.")
                     for n in range(approved)]
    trial_rows = [med3._entry(f"MONDO_{50 + n}", f"t{n}", f"trial disease {n}", trial_phase="Phase 2", study_total=3)
                  for n in range(trials)]
    row = med3._row(approved=approved_rows, trials=trial_rows, drug_type="Small molecule", has_smiles=True,
                    boxed_warning_source=SOURCE,
                    first_approved={"year": 2017, "region": "US", "source": "https://example.org/year"}, **extra)
    row["id"], row["name"], row["slug"] = chembl_id, name, name.lower()
    return row


def _protein():
    row = med3._row(approved=[med3._entry("MONDO_1", "a1", "approved disease 1")], drug_type="Antibody")
    row["id"], row["name"], row["slug"] = "CHEMBL1201577", "Eculizumab", "eculizumab"
    return row


def _visible_words(page):
    for tag in ("script", "style", "template", "noscript", "title"):
        page = re.sub(rf"(?is)<{tag}\b.*?</{tag}>", " ", page)
    return med3.text_of(page)


# ------------------------------------------------------------ in the HTML

def test_1_each_drawing_is_given_one_of_two_phone_sizes_from_its_own_bonds():
    assert drawings.PHONE_PX == 112 and drawings.SMALL_PX == 140 and drawings.MIN_BOND_PX == 9
    for chembl_id, wanted in ((ABEMACICLIB, 112), (SILDENAFIL, 140)):
        drawing = drawings.parse(drawings.load(chembl_id))
        assert drawings.phone_px(drawing) == wanted, chembl_id
        assert f'<figure class="mol" data-phone="{wanted}">' in drawings.drawing_html(chembl_id, "x")
    # every drawing: the size it gets on a phone keeps its usual bond at 9 px or longer
    for path in sorted(drawings.DIR.glob("CHEMBL*.svg")):
        drawing = drawings.parse(path.read_text(encoding="utf-8"))
        size = drawings.phone_px(drawing)
        assert size in (112, 140)
        assert drawings.bond_px(drawing) * size / drawings.SMALL_PX >= drawings.MIN_BOND_PX, path.name


def test_2_the_page_opens_on_in_trials_when_approved_is_0_then_on_new_clues():
    def opened(page):
        return re.search(r'<a class="tab[^"]* on" id="tab-(\w+)"', page).group(1)

    def shown(page):
        return [p for p in ("approved", "trials", "clues")
                if not re.search(rf'<section[^>]*id="panel-{p}"[^>]*\shidden>', page)]

    cases = (((1, 0), "approved"), ((1, 2), "approved"), ((0, 2), "trials"), ((0, 0), "clues"))
    for (approved, trials), wanted in cases:
        page = medicine_page.render(_molecule(SILDENAFIL, "Sildenafil", approved=approved, trials=trials), med3.RECORD)
        assert opened(page) == wanted and shown(page) == [wanted], (approved, trials)
    # a tab asked for is always the one opened
    page = medicine_page.render(_molecule(SILDENAFIL, "Sildenafil", approved=0, trials=2), med3.RECORD, tab="approved")
    assert opened(page) == "approved"


def test_9_the_warning_colour_has_one_name_set_once_by_the_live_page():
    css = PAGE.read_text(encoding="utf-8")
    day = css[css.index(":root{"):css.index("}", css.index(":root{"))]
    night_at = css.index('<style id="night"')
    night = css[css.index(":root{", night_at):css.index("}", css.index(":root{", night_at))]
    assert ":root{--warn:#D40000}" in css and "--warn" not in day, "its own block, outside the palette"
    assert "--warn:#F0675E" in night
    assert "#D40000" not in css.replace("--warn:#D40000", ""), "every other use of the red reads --warn"
    assert "#F0675E" not in css.replace("--warn:#F0675E", "")
    assert "--warn:" not in medicine_page.MED_CSS, "the medicine page uses the shared name, it does not set its own"
    assert "var(--warn)" in medicine_page.MED_CSS


def test_11_the_safety_line_sits_in_a_landmark_on_every_page_kind():
    pages = {"home": PAGE.read_text(encoding="utf-8"),
             "medicine": medicine_page.render(_molecule(SILDENAFIL, "Sildenafil"), med3.RECORD),
             "short": medicine_page.not_found_page()}
    for kind, page in pages.items():
        assert re.search(r'<aside class="safety-band"(?: data-nosnippet)?><div class="safety" data-slot="safety-line" role="note">', page), kind
        assert page.count('<div class="safety" data-slot="safety-line"') == 1, kind
    # /corrections draws its own band: the same landmark
    assert '<aside class="safety-band" data-nosnippet><div class="safety" role="note">' in corrections_page.page_html()


# CHROME1: where the recording's header words end and its footer words start (the recording never changes).
RECORDED_HEADER = "Moonlight Guide "
RECORDED_FOOTER = " Found something wrong or have any feedback?"


def _recorded_without_chrome(words):
    """The recording's words without its header and footer words (the chrome is checked in tests/test_chrome.py)."""
    assert words.startswith(RECORDED_HEADER) and words.count(RECORDED_FOOTER) == 1
    return words[len(RECORDED_HEADER):words.index(RECORDED_FOOTER)]


def test_12_no_words_change_on_a_medicine_page():
    """The visible words of the four test pages are exactly what MED3 and UI1 drew (saved before DS1).
    CHROME1: both sides without the header and footer (AG7b's Privacy link and FTR2's AI line were the chrome's);
    each page's chrome is checked to be tests/chrome.py's."""
    saved = json.loads((ROOT / "tests" / "ds1" / "words_before.json").read_text(encoding="utf-8"))
    for name, page in _pages().items():
        if name in saved:
            chrome.check(page)
            # UI2: the top pair says the same two button words once more; nothing else is new.
            # SHARE1: "Share" beside Print, on the top row and at the foot. UNSIGNED.
            # CHG1: the What changed box is a later change. Taking it out leaves these words.
            plain = chg1_pages.without_what_changed(meds2_restore.restore(page))  # MEDS2's first line, the newest, out first
            assert (_visible_words(chrome.without_chrome(plain)).replace(" Share", "", 2)
                    .replace(" Print this page New search", "", 1)
                    == _recorded_without_chrome(saved[name])), name


# ------------------------------------------------------------ in a real browser

def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def _pages():
    return {"small112": medicine_page.render(_molecule(ABEMACICLIB, "Abemaciclib"), med3.RECORD),
            "small140": medicine_page.render(_molecule(SILDENAFIL, "Sildenafil"), med3.RECORD),
            "protein": medicine_page.render(_protein(), med3.RECORD),
            "long": medicine_page.render(_molecule(ABEMACICLIB, "Abemaciclib hydrochloride monohydrate"), med3.RECORD)}


def _index_pages():
    rows = [{"slug": s, "name": s, "also_called": []} for s in ("asthma", "acne", "gout")]
    index = disease_index.Index(rows, "26.09")
    return {"diseases": disease_index.landing(index), "diseases_letter": disease_index.letter_page(index, "A"),
            "medicines": disease_index.landing(index, kind=medicine_page.INDEX_KIND)}


WIDTHS = (360, 390, 768, 1280)


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    node = _node()
    folder = tmp_path_factory.mktemp("ds1")
    plan = []
    for name, page in _pages().items():
        (folder / f"{name}.html").write_text(page, encoding="utf-8")
        plan += [{"file": str(folder / f"{name}.html"), "name": name, "width": w, "mode": m,
                  "large": name == "small140"} for w in WIDTHS for m in ("light", "dark")]
    for name, page in _index_pages().items():
        (folder / f"{name}.html").write_text(page, encoding="utf-8")
        plan += [{"file": str(folder / f"{name}.html"), "name": name, "width": w, "mode": "light"} for w in (1024, 1280, 1536)]
    plan += [{"file": str(folder / "small140.html"), "name": "edges", "width": w, "mode": "light"} for w in (1024, 1280, 1536)]
    home = PAGE.read_text(encoding="utf-8")
    (folder / "home.html").write_text(home, encoding="utf-8")
    plan += [{"file": str(folder / "home.html"), "name": "home", "width": w, "mode": "light"} for w in (360, 390, 1280)]
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    done = subprocess.run([node, str(PROBE), str(folder / "plan.json")], capture_output=True, text=True,
                          cwd=str(ROOT), timeout=400)
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout)


PAGES = ("small112", "small140", "protein", "long")


def _each(probe, name=None, widths=WIDTHS, mode=None):
    return [p for p in probe if (name is None and p["name"] in PAGES or p["name"] == name)
            and p["width"] in widths and (mode is None or p["mode"] == mode)]


def test_1_on_a_phone_the_drawing_sits_beside_the_title_at_its_own_size(probe):
    for name, wanted in (("small112", 112), ("small140", 140), ("long", 112)):
        for p in _each(probe, name, (360, 390)):
            d, t = p["drawing"], p["title"]
            assert round(d["w"]) == wanted, (name, p["width"], d["w"])
            assert d["l"] >= t["r"], (name, p["width"], "to the right of the title")
            assert d["t"] < t["b"], (name, p["width"], "in the same row as the title, not under it")
            assert not p["overflow"], (name, p["width"], "no sideways scroll")


def test_5_at_768_and_up_the_drawing_is_200_px(probe):
    for name in ("small112", "small140", "long"):
        for p in _each(probe, name, (768, 1280)):
            assert round(p["drawing"]["w"]) == 200, (name, p["width"])
            assert p["drawing"]["l"] >= p["title"]["r"]


def test_6_the_credit_line_is_12_px_line_height_1_4_and_one_line_from_768(probe):
    for p in _each(probe, "small140") + _each(probe, "small112"):
        c = p["credit"]
        assert c["fontSize"] == 12 and abs(c["lineHeight"] - 1.4) < 0.01, p["width"]
        if p["width"] >= 768:
            assert c["lines"] == 1, p["width"]
            assert c["box"]["r"] <= p["found"]["r"] + 0.5, "inside the page's column"


def test_3_approved_cards_are_tighter(probe):
    for p in _each(probe):
        c = p["card"]
        assert c["h3"] == "17px", (p["name"], p["width"])
        assert (c["padTop"], c["padRight"], c["padBottom"], c["padLeft"]) == ("12px", "16px", "12px", "16px"), p["width"]
        assert c["footMargin"] == "6px", p["width"]


def test_4_from_1024_a_page_with_no_rail_shares_one_left_edge_and_width_centred(probe):
    names = ("edges", "diseases", "diseases_letter", "medicines")
    seen = set()
    for name in names:
        for p in _each(probe, name, (1024, 1280, 1536)):
            seen.add((name, p["width"]))
            e = p["edges"]
            assert e["header"] == e["content"] == e["footer"], (name, p["width"], e)
            left, width = e["content"]
            assert abs(left + width / 2 - p["width"] / 2) <= 1, (name, p["width"], "centred")
    assert len(seen) == len(names) * 3


def test_7_night_large_view_dots_mix_50_with_cream_and_letters_are_navy(probe):
    def rgb(text):
        nums = [float(n) for n in re.findall(r"[\d.]+", text)[:3]]
        return [round(n * 255) if "color(" in text else round(n) for n in nums]

    def hexrgb(h):
        return [int(h[k:k + 2], 16) for k in (1, 3, 5)]

    day, night = drawings.site_colours(PAGE.read_text(encoding="utf-8"))
    base = hexrgb(NIGHT_BASE)
    want_night = set()
    for group in ("O", "N", "S"):  # sildenafil's three elements
        want_night.add(tuple(round((a + b) / 2) for a, b in zip(hexrgb(drawings.HUES[group]), base)))
    want_day = {tuple(drawings.palette(PAGE.read_text(encoding="utf-8"))["day"]["dots"][g]) for g in ("O", "N", "S")}
    for p in _each(probe, "small140", mode="dark"):
        large = p["large"]
        got = {tuple(rgb(f)) for f in large["fills"]}
        assert all(min(sum(abs(a - b) for a, b in zip(g, w)) for w in want_night) <= 3 for g in got), (got, want_night)
        assert {tuple(rgb(s)) for s in large["swatches"]} == got, "the key's swatches are the dots' colours"
        assert {tuple(rgb(f)) for f in large["onDot"]} == {tuple(hexrgb(NIGHT_LETTER))}
        # a letter beside a dot (the H of NH) sits on the dark paper, so it keeps the night text colour
        assert large["offDot"] and {tuple(rgb(f)) for f in large["offDot"]} == {tuple(hexrgb(night["--navy"]))}
    for p in _each(probe, "small140", mode="light"):
        large = p["large"]
        got = {tuple(rgb(f)) for f in large["fills"]}
        assert all(min(sum(abs(a - b) for a, b in zip(g, w)) for w in want_day) <= 3 for g in got), "day unchanged"
        assert {tuple(rgb(f)) for f in large["onDot"] + large["offDot"]} == {tuple(hexrgb(day["--navy"]))}


def test_8_tap_targets_are_44_px_and_the_text_keeps_its_size(probe):
    for p in _each(probe):
        assert p["card"]["link"]["h"] >= 44 and p["card"]["link"]["textSize"] == "17px", (p["name"], p["width"])
        if p["name"] != "protein":
            assert p["yearLink"]["h"] >= 44 and p["yearLink"]["textSize"] == "12px", (p["name"], p["width"])
    for p in _each(probe, "home", (360, 390, 1280)):
        h = p["home"]
        assert h["chip"]["h"] >= 44 and h["chip"]["textSize"] == "12px", p["width"]
        assert h["input"]["h"] >= 44 and h["input"]["textSize"] == "15px", p["width"]
        assert h["explore"]["h"] >= 44 and h["explore"]["textSize"] == "13px", p["width"]
        assert round(h["searchBox"]["h"]) == 60, "the search box keeps its height"


def test_9_the_boxed_sentence_is_14_px_and_the_box_is_ui1_s(probe):
    for p in _each(probe):
        if p["name"] == "protein":
            continue
        b = p["boxed"]
        assert b["sentence"] == "14px", p["width"]
        assert b["border"] == "2px" and b["bar"] == "5px", "UI1's frame and red bar are kept (MAIN 8, Q2)"
        want = "rgb(212, 0, 0)" if p["mode"] == "light" else "rgb(240, 103, 94)"
        assert b["barColor"] == want and p["warnVar"].upper() in ("#D40000", "#F0675E")
        if p.get("wrongWarning"):
            assert p["wrongWarning"]["border"] == want, "the red warning line and the box share the colour"


def test_10_the_protein_medicine_badge_is_plain_muted_text(probe):
    for p in _each(probe, "protein"):
        b = p["protein"]
        assert b["border"] == "0px" or b["borderStyle"] == "none", p["width"]
        assert b["bg"] in ("rgba(0, 0, 0, 0)", "transparent") and b["pad"] == "0px 0px", p["width"]
        assert b["fontSize"] == "13px" and b["weight"] == "400", p["width"]
        muted = [int(b["muted"][k:k + 2], 16) for k in (1, 3, 5)]
        assert b["color"] == "rgb({}, {}, {})".format(*muted), (p["mode"], b["color"], b["muted"])


def test_11_the_safety_line_is_in_a_landmark_and_still_sticks(probe):
    for p in _each(probe) + _each(probe, "home", (360, 390, 1280)):
        s = p["safety"]
        assert s["landmark"] == "aside", (p["name"], p["width"])
        assert s["position"] == "sticky", "the band sticks to the top, as before"
        assert s["words"] == ("For learning and research exploration, not medical advice. Never start, stop or change "
                              "any medicine without a doctor.")
