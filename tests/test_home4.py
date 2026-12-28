"""Ticket HOME4. The home page for V2.0 (canvas "HOME4", Design Desk, 17 Dec, build list 1 to 8, with MAIN's changes).

EXAMPLE (each line below is a test; saved files only, no network):
 a. Browse tiles: 14 px corners and the name in Space Grotesk (the page's fallback stack), 16 px, weight 650, at 390
    and 1280, day and night. At 320 the six tiles are one even grid of two columns, no tile full width, nothing
    scrolls sideways. With five tiles (expanded access off) Clinical trials stays full width under 360, as today.
 b. The ERBB2 card's "More for scientists" link (L34): there with its exact words and address while
    SCIENTIST_VIEW_ENABLED is on and ERBB2 has a science row; otherwise not there, and the home section is byte for
    byte as on main (tests/home4/home_section_main.html, drawn on main before this ticket).
 c. /protein/erbb2?box=science draws the For scientists <details> open, on the server. /protein/erbb2 is byte for byte
    as on main (its hash, drawn on main, with only the footer's new Dataset address in it), and so is
    /protein/ifna1?box=science (IFNA1 has no science row). Any other box value: the plain page. The canonical address
    never carries the parameter.
 d. "Starts {year}" and "Started {year}" by trials_page.starts_later's rule, the page script and the server agreeing.
 e. A trial box of 23: 10 shown, "Show 10 more", then "Show 3 more", then none; scripts off too. The script builds the
    same steps as the server, and Recruiting now steps the same way.
 f. The footer's Dataset link goes to the NLM dataset catalogue on five kinds of page, and /api/version says the same.
 g. (tests/test_home3.py) the home 3D script's pin does not move.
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
import test_home3 as home3  # noqa: E402
import test_app_science_sci1g as sci1g  # noqa: E402  (its tiny proteins.sqlite with ERBB2 and HTT)

from moonlight import (api, disease_page, expanded_access, home_v3, ot_copy,  # noqa: E402
                       protein_page, protein_science, protein_shape, r2_style, science_box, trials_page,
                       version)

pytestmark = home3.pytestmark
built = home3.built
ROOT = home3.ROOT
HERE = ROOT / "tests" / "home4"
PAGE_FILE = ROOT / "web" / "index.html"

LINK = '<a class="h3-sci" href="/protein/erbb2?box=science#for-scientists">More for scientists</a>'
DATA_URL = "https://doi.org/10.5281/zenodo.25391311"  # ticket FTR3: the V2.0 dataset (HOME4 had the NLM record)
OLD_DATA_URL = "https://doi.org/10.5281/zenodo.24960362"
DATASET_DOI = "10.5281/zenodo.24960362"
# /protein/erbb2, /protein/htt and /protein/ifna1 drawn on main (791907a, after FIX2) in SCI1g's tiny site, with the footer's Dataset address
# changed to DATA_URL (item 8) and nothing else: sha256 of the page.
# Ticket FTR3: re-recorded for the footer alone (Dataset, no Paper link, and its CSS); with main's footer pieces put back, each
# page's sha256 was the one pinned before.
# Ticket SCI3b: ERBB2 with a science row loads the gold 3D script, whose hashed name moved when view.js gained showAll.
# Putting main's gold name (view-8a602bcaa14f.js) back into this page restores the hash pinned before.
MAIN_PROTEIN = {
    ("erbb2", False): "12705034d2edea96357575d2a9d58ea0fbf5bbac35510824d3ec0c977db9d52e",
    ("erbb2", True): "3770782e8880f3ec88760fd4445b9826b765d61ea67c1b10b4260066f88812fe",
    ("htt", False): "704ac80321e4ec033825726c8f348d3bb2677ed74b05e5fd7ad9b9487a3b572f",
    ("htt", True): "1c7943828e74fa8b311cc690fa7590720d3376ece300b9097b613f8cda164b64",  # SCI3d: HTT now has a science row
    ("ifna1", False): "b2ca8bc1368d251abb0c48dff37d6577ccfecbed31751d59301255c590ffe481",
    ("ifna1", True): "b2ca8bc1368d251abb0c48dff37d6577ccfecbed31751d59301255c590ffe481",
}
CLOSED_BOX = '<details class="sci" id="for-scientists">'
OPEN_BOX = '<details class="sci" id="for-scientists" open>'


@pytest.fixture
def site(built, monkeypatch):
    make = home3._site(built, monkeypatch)

    def page(science=False, ea=False, **switches):
        for name, on in ((protein_science.SETTING, science), (expanded_access.SETTING, ea)):
            if on:
                monkeypatch.setenv(name, "1")
            else:
                monkeypatch.delenv(name, raising=False)
        return make(**switches)
    yield page
    ot_copy.forget()
    api.forget_answers()


# ------------------------------------------------------------------ a. the browse tiles (the style)

def test_a_tiles_have_14_px_corners_and_their_names_space_grotesk_16_px_650():
    css = home_v3.CSS
    tile = re.search(r"\n\.h3-br a\{([^}]*)\}", css).group(1)
    assert "border-radius:14px" in tile and "border-radius:12px" not in tile
    name = re.search(r"\n\.h3-br b\{([^}]*)\}", css).group(1)
    # The page's existing fallback stack, as the example cards' names already use it. No new font is loaded.
    assert 'font-family:"Space Grotesk",system-ui,-apple-system,"Segoe UI",sans-serif' in name
    assert "font-size:16px" in name and "font-weight:650" in name
    assert css.count("@font-face") == 0 and "fonts.googleapis" not in css


def test_a_under_360_no_tile_goes_full_width_with_six_and_five_stay_as_today():
    assert "nth-last-child" not in home_v3.SIX_CSS and "359.98" not in home_v3.SIX_CSS
    assert "@media (min-width:760px){.h3-br.h3-n6{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}}" \
        in home_v3.SIX_CSS
    # Five tiles: the odd last tile (Clinical trials) is full width, as today.
    assert ".h3-br li:last-child:nth-child(odd){grid-column:1/-1}" in home_v3.CSS


# ------------------------------------------------------------------ b. the scientists link

def test_b_the_word_is_signed_l34():
    assert home_v3.SCIENTISTS_LINK == "More for scientists"
    rows = [r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))
            if r["key"] == "home_v3.SCIENTISTS_LINK"]
    assert rows == [{"key": "home_v3.SCIENTISTS_LINK", "file": "moonlight/home_v3.py", "text": "More for scientists",
                     "signed_by": "Shreshth", "signed_on": "2026-12-17", "log": "L34"}]


def test_b_on_the_link_is_after_the_note_outside_the_3d_block(site):
    home = home3._home(site(science=True).get("/").text)
    assert home.count(LINK) == 1
    card = home[home.index('<div class="h3-card h3-pro">'):]
    note = card.index('<p class="s3d-note" id="home-3d-note">')
    block_end = card.index("</div>", note)  # the end of the 3D block (.h3-3d), which scripts off and paper hide
    assert note < block_end < card.index(LINK) < card.index("<noscript>")
    # SAFE7 C-649: aclidinium's page on the proof site. Asthma was its only card
    # there, so the home count is 456. On the live site aclidinium keeps its other
    # approvals, so its page stays.
    main = (HERE / "home_section_main.html").read_text(encoding="utf-8")
    assert home.replace(f'<p class="h3-sci-line">{LINK}</p>', "", 1) == main


def test_b_off_or_no_row_no_link_and_the_section_is_as_on_main(site, monkeypatch):
    # SAFE7 C-649: the same proof-site count, 456. See the comment above.
    main = (HERE / "home_section_main.html").read_text(encoding="utf-8")
    assert home3._home(site(science=False).get("/").text) == main
    monkeypatch.setattr(protein_science, "row_for_slug", lambda slug: None)
    assert home3._home(site(science=True).get("/").text) == main
    assert "More for scientists" not in main and "h3-sci" not in main


def test_b_the_link_is_14_px_link_teal_underlined_and_44_px_tall():
    rule = re.search(r"\n\.h3-sci-line a\{([^}]*)\}", home_v3.CSS).group(1)
    for part in ("font-size:14px", "color:var(--teal-text)", "text-decoration:underline", "min-height:44px"):
        assert part in rule, part


# ------------------------------------------------------------------ c. ?box=science on a protein page

@pytest.fixture
def proteins(tmp_path, monkeypatch):
    monkeypatch.setattr(version, "FINGERPRINT", "0123456789ab")
    monkeypatch.setattr(api, "_proteins", sci1g._proteins(tmp_path / "proteins.sqlite"))
    for name in ("_protein_medicines", "_pages", "_medicines"):
        monkeypatch.setattr(api, name, None)
    monkeypatch.setenv(protein_shape.SETTING, "1")
    protein_science._document.cache_clear()
    protein_science._ids_by_slug.cache_clear()

    def client(science):
        if science:
            monkeypatch.setenv(protein_science.SETTING, "1")
        else:
            monkeypatch.delenv(protein_science.SETTING, raising=False)
        api.forget_answers()
        return TestClient(api.app)
    yield client
    api.forget_answers()


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@pytest.mark.parametrize("science", [False, True])
def test_c_without_the_parameter_the_pages_are_as_on_main(proteins, science):
    client = proteins(science)
    for slug in ("erbb2", "htt", "ifna1"):
        page = client.get("/protein/" + slug).text
        assert OLD_DATA_URL not in page
        if (slug, science) == ("erbb2", True):  # ticket SCI2: its two parts, closed line and CSS out, the rest is main's page
            facts = protein_page.pathway_facts({"id": protein_science.row_for_slug(slug)["protein_id"], "slug": slug})
            for new, old in ((science_box.pathways_section(facts), ""), (science_box.counts_section(facts), ""),
                             (science_box.PARTS_CSS, ""), (science_box.closed_line(True, True), science_box.LINE)):
                assert new and page.count(new) == 1
                page = page.replace(new, old)
        assert _sha(page) == MAIN_PROTEIN[(slug, science)], slug


def test_c_box_science_opens_the_box_on_the_server(proteins):
    client = proteins(True)
    plain = client.get("/protein/erbb2").text
    opened = client.get("/protein/erbb2?box=science").text
    assert plain.count(CLOSED_BOX) == 1 and OPEN_BOX not in plain
    assert opened.count(OPEN_BOX) == 1 and CLOSED_BOX not in opened
    assert opened == plain.replace(CLOSED_BOX, OPEN_BOX, 1)  # the one change; the canonical address is the same
    assert '<link rel="canonical" href="https://moonlightclues.com/protein/erbb2">' in opened
    assert "box=" not in re.search(r'<link rel="canonical"[^>]*>', opened).group(0)


@pytest.mark.parametrize("value", ["", "Science", "sci", "science ", "open", "1"])
def test_c_any_other_value_is_the_plain_page(proteins, value):
    client = proteins(True)
    assert client.get("/protein/erbb2", params={"box": value}).text == client.get("/protein/erbb2").text


@pytest.mark.parametrize("science", [False, True])
def test_c_no_row_or_switch_off_ignores_it(proteins, science):
    client = proteins(science)
    for slug in ("ifna1", "erbb2"):
        if slug == "erbb2" and science:
            continue
        got = client.get(f"/protein/{slug}?box=science").text
        assert _sha(got) == MAIN_PROTEIN[(slug, science)], slug
        assert OPEN_BOX not in got


# ------------------------------------------------------------------ d. Starts and Started, script and server

def _script_functions(*names):
    text = PAGE_FILE.read_text(encoding="utf-8")
    out = []
    for name in names:
        found = re.search(r"\n  function " + name + r"\(.*?\n  \}\n", text, flags=re.S)
        assert found, name
        out.append(found.group(0))
    return "\n".join(out)


START_CASES = [
    (["PHASE3"], 2024, "2026-12-14", "Recruiting"), (["PHASE3"], 2026, "2026-12-14", "Recruiting"),
    (["PHASE2"], 2027, "2026-12-14", "Recruiting"), (["PHASE2", "PHASE3"], 2027, None, "Recruiting"),
    (["PHASE1"], 2025, "2026-12-14", "Not yet recruiting"), (["PHASE1"], 2025, None, "NOT_YET_RECRUITING"),
    (["EARLY_PHASE1"], 2028, "14 December 2026", "Recruiting"), ([], 2030, "2026-12-14", ""),
    (["NA"], None, "2026-12-14", "Not yet recruiting"), (["PHASE4"], 2026, "", "Completed"),
]


def test_d_the_script_says_starts_and_started_as_the_server_does():
    node = shutil.which("node")
    if not node:
        pytest.skip("needs node")
    source = _script_functions("studyPhaseWords", "startsLater", "phaseAndStarted")
    run = (source + "\nconst cases = " + json.dumps(START_CASES)
           + ";\nprocess.stdout.write(JSON.stringify(cases.map(c => phaseAndStarted(c[0], c[1], c[2], c[3]))));")
    done = subprocess.run([node, "-e", run], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    script = json.loads(done.stdout)
    server = [disease_page._phase_and_started(t, y, c, s) for t, y, c, s in START_CASES]
    assert script == server
    said = " | ".join(server)
    assert "Starts 2027" in said and "Starts 2025" in said and "Started 2024" in said
    assert "Started 2028" in said  # a read date not in the register's form: only the status says


def test_d_the_script_uses_the_l26_word_and_passes_the_read_date():
    text = PAGE_FILE.read_text(encoding="utf-8")
    assert trials_page.STARTS == "Starts {year}"
    assert '(startsLater(year, checked, status) ? "Starts " : "Started ") + year' in text
    assert "trials.map(trial => studyRow(trial, card.trials_checked))" in text
    assert "phaseAndStarted(item.phases, item.start_year, recruiting && recruiting.checked, item.status)" in text


# ------------------------------------------------------------------ e. trial boxes: 10, then Show {k} more

def _cards(n):
    return [f'<article class="card" data-slot="card"><h3>card {k:02d}</h3></article>' for k in range(n)]


def _summaries(fragment):
    return re.findall(r'<summary class="r2-more-btn">(.*?)</summary>', fragment)


def test_e_the_server_box_of_23_shows_10_then_10_then_3():
    box = disease_page._trial_box("more-trials-box", "Title", _cards(23), "more-trials-count")
    first = re.search(r'<div class="cards" id="more-trials-cards">(.*?)</div>', box).group(1)
    assert first.count("<article") == 10 and "card 09" in first and "card 10" not in first
    assert _summaries(box) == ["Show 10 more", "Show 3 more"]
    assert 'id="more-trials-rest" data-list="more-trials-cards"' in box
    assert "Show all" not in box and "show-all" not in box and " hidden" not in box
    assert re.findall(r"card (\d\d)", box) == [f"{k:02d}" for k in range(23)]  # every card, in order
    assert box.endswith("</details></details></details>")


def test_e_a_box_of_10_or_fewer_has_no_step():
    for n in (1, 10):
        box = disease_page._trial_box("new-trials-box", "Title", _cards(n), "new-trials-count")
        assert "r2-more" not in box and box.count("<article") == n


def test_e_the_script_steps_the_boxes_and_recruiting_now():
    text = PAGE_FILE.read_text(encoding="utf-8")
    script = text[text.index("<script>"):]
    assert "Show all" not in script.split("REGISTER_TRIALS")[0]  # the paper list keeps its own count (PRT)
    for list_id, rest in (("more-trials-cards", "more-trials-rest"), ("new-trials-cards", "new-trials-rest"),
                          ("ctgov-only-cards", "ctgov-only-rest"), ("recruiting-rows", "recruiting-rest")):
        assert f'moreSteps("{list_id}", ' in script and f'"{rest}")' in script, list_id
    assert "const STEP = 10;" in script and '"Show " + chunk.length + " more"' in script  # word L2


# ------------------------------------------------------------------ f. the footer's Dataset link

def test_f_the_address_is_the_v2_dataset_s_and_the_paper_is_unchanged():
    assert version.DATA_URL == DATA_URL
    assert version.PAPER_URL == "https://doi.org/10.5281/zenodo.24549100"
    # Nothing in the code reads the dataset's own DOI from DATA_URL: the footer and /api/version are its only readers.
    readers = sorted(str(p.relative_to(ROOT)) for p in [*(ROOT / "moonlight").rglob("*.py"), *(ROOT / "scripts").rglob("*.py")]
                     if "DATA_URL" in p.read_text(encoding="utf-8") and p.name != "version.py")
    assert readers == ["moonlight/api.py", "moonlight/site_chrome.py"]
    assert DATASET_DOI not in "".join(p.read_text(encoding="utf-8") for p in (ROOT / "moonlight").rglob("*.py"))


def test_f_five_kinds_of_page_and_api_version_agree(site):
    client = site(science=True, medicines=True)
    asthma = api._pages.slug_of("MONDO_0004979")
    medicine = re.search(r'href="(/medicine/[^"]+)"', home3._home(client.get("/").text)).group(1)
    link = f'<a id="data-link" href="{DATA_URL}" target="_blank" rel="noopener noreferrer">Dataset</a>'
    for address in ("/", f"/disease/{asthma}", medicine, "/protein/erbb2", "/diseases"):
        got = client.get(address)
        assert got.status_code == 200, address
        footer = got.text[got.text.index('<footer class="site-footer">'):]
        assert footer.count(link) == 1, address
        assert OLD_DATA_URL not in got.text, address
    assert client.get("/api/version").json()["data_url"] == DATA_URL


# ------------------------------------------------------------------ in a real browser (skipped without node + playwright)

@pytest.fixture(scope="module")
def drawn(built, tmp_path_factory):
    node = shutil.which("node")
    has = "process.exit(require('fs').existsSync(require('playwright').chromium.executablePath()) ? 0 : 1)"
    if not node or subprocess.run([node, "-e", has], capture_output=True).returncode:
        pytest.skip("needs node with playwright and its browser to open a real browser")
    folder = tmp_path_factory.mktemp("home4-browser")
    mp = pytest.MonkeyPatch()
    try:
        make = home3._site(built, mp)
        mp.setenv(protein_science.SETTING, "1")
        mp.setenv(expanded_access.SETTING, "1")
        six = make().get("/").text
        mp.delenv(expanded_access.SETTING, raising=False)
        five = make().get("/").text
        mp.setenv(protein_science.SETTING, "1")
        erbb2 = make().get("/protein/erbb2?box=science").text
    finally:
        mp.undo()
        ot_copy.forget()
        api.forget_answers()
    steps = ("<!doctype html><html><head><meta charset=utf-8><style>" + r2_style.CSS + "</style></head>"
             '<body data-page="disease"><main><div id="found"><section id="panel-trials">'
             + disease_page._trial_box("more-trials-box", "Title", _cards(23), "more-trials-count")
             + "</section></div></main>" + r2_style.script() + "</body></html>")
    files = {"six": six, "five": five, "erbb2": erbb2, "steps": steps}
    for name, text in files.items():
        (folder / f"{name}.html").write_text(text, encoding="utf-8")
    shots = os.environ.get("HOME4_SHOTS", "")
    if shots:
        pathlib.Path(shots).mkdir(parents=True, exist_ok=True)
    items = []
    for width in (320, 390, 1280):
        for scheme in ("light", "dark"):
            items.append({"name": f"six-{width}-{scheme}", "html": str(folder / "six.html"), "width": width,
                          "height": 844 if width == 390 else 900, "scheme": scheme, "js": True, "kind": "home",
                          "shot": bool(shots)})
            items.append({"name": f"five-{width}-{scheme}", "html": str(folder / "five.html"), "width": width,
                          "height": 900, "scheme": scheme, "js": True, "kind": "home"})
    items.append({"name": "six-320-light-nojs", "html": str(folder / "six.html"), "width": 320, "height": 900,
                  "scheme": "light", "js": False, "kind": "home"})
    for scheme in ("light", "dark"):
        items.append({"name": f"erbb2-390-{scheme}", "html": str(folder / "erbb2.html"), "width": 390, "height": 844,
                      "scheme": scheme, "js": True, "kind": "protein", "shot": bool(shots)})
    items.append({"name": "erbb2-390-nojs", "html": str(folder / "erbb2.html"), "width": 390, "height": 844,
                  "scheme": "light", "js": False, "kind": "protein"})
    for js in (True, False):
        items.append({"name": f"steps-{'js' if js else 'nojs'}", "html": str(folder / "steps.html"), "width": 390,
                      "height": 900, "scheme": "light", "js": js, "kind": "steps"})
    items.append({"name": "script-steps", "html": str(folder / "steps.html"), "width": 390, "height": 900,
                  "scheme": "light", "js": True, "kind": "script",
                  "source": _script_functions("moreSteps")})
    plan = {"shots": shots, "items": items}
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    done = subprocess.run([node, str(HERE / "probe.js"), str(folder / "plan.json")], capture_output=True, text=True,
                          timeout=280)
    assert done.returncode == 0, done.stderr
    return {r["name"]: r for r in json.loads(done.stdout)}


def test_a_in_a_browser_corners_and_names_at_390_and_1280_day_and_night(drawn):
    for width in (320, 390, 1280):
        for scheme in ("light", "dark"):
            for n in ("six", "five"):
                r = drawn[f"{n}-{width}-{scheme}"]
                assert not r["sideways"], r["name"]
                for t in r["tiles"]:
                    assert t["radius"] == "14px", (r["name"], t["name"])
                    assert t["family"].startswith('"Space Grotesk"'), (r["name"], t["name"])
                    assert t["size"] == "16px" and t["weight"] == "650", (r["name"], t["name"])
                    assert t["fontUsed"], (r["name"], t["name"])  # the page's own Space Grotesk, already loaded


def test_a_in_a_browser_at_320_six_tiles_in_two_even_columns(drawn):
    for name in ("six-320-light", "six-320-dark", "six-320-light-nojs"):
        tiles = drawn[name]["tiles"]
        assert len(tiles) == 6 and not drawn[name]["sideways"], name
        assert len({round(t["left"]) for t in tiles}) == 2, name
        assert len({round(t["width"]) for t in tiles}) == 1, name  # no tile full width
        assert len({round(t["top"]) for t in tiles}) == 3, name  # three rows of two
    for scheme in ("light", "dark"):
        tiles = drawn[f"five-320-{scheme}"]["tiles"]
        assert tiles[4]["width"] > tiles[0]["width"] * 1.8  # five: Clinical trials full width, as today


def test_b_in_a_browser_the_link_is_a_44_px_target_after_the_note_with_scripts_off_too(drawn):
    for width in (320, 390, 1280):
        for scheme in ("light", "dark"):
            link = drawn[f"six-{width}-{scheme}"]["sci"]
            assert link and link["text"] == "More for scientists"
            assert link["height"] >= 44 and link["size"] == "14px" and "underline" in link["decoration"]
            assert link["ratio"] >= 4.5, (width, scheme)
            assert link["top"] > link["noteBottom"]
    nojs = drawn["six-320-light-nojs"]["sci"]
    assert nojs and nojs["visible"] and nojs["height"] >= 44


def test_c_in_a_browser_the_box_is_open_with_scripts_on_and_off(drawn):
    for name in ("erbb2-390-light", "erbb2-390-dark", "erbb2-390-nojs"):
        assert drawn[name]["boxOpen"] is True, name
        assert drawn[name]["sideways"] is False, name


def test_e_in_a_browser_23_cards_step_10_10_3_scripts_on_and_off(drawn):
    for name in ("steps-js", "steps-nojs"):
        r = drawn[name]
        assert [s["shown"] for s in r["steps"]] == [10, 20, 23], name
        assert [s["button"] for s in r["steps"]] == ["Show 10 more", "Show 3 more", None], name
    focus = drawn["steps-js"]["focus"]
    assert focus == ["card 10", "card 20"]  # keyboard focus to the first new card
    assert drawn["steps-js"]["oneList"] is True  # the new rows joined the same list


def test_e_the_script_builds_the_server_s_steps(drawn):
    r = drawn["script-steps"]
    rows = [f'<li class="x">{k}</li>' for k in range(13)]
    assert r["html"] == r2_style.more_steps("more-trials-cards", rows, "ul", "r-rows", rest_id="more-trials-rest")
    assert r["empty"] is None
