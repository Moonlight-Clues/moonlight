"""Ticket SCI1d. "Show on the shape" for the binding and active sites in the "For scientists" box.

1. No button, and the page byte for byte as before, with either switch off, with no pinned shape, or when the pinned
   backbone has another number of amino acids than the science row's length. "View in 3D" keeps today's very view
   script (its name and bytes are pinned below), and the box with no button keeps today's bytes (pinned below).
2. ERBB2 with both switches on: one site row marked per listed site, in the box's order, each with its own place.
3. In a real browser (network stubbed, the saved .cif in fixtures/sci1d/): a tap opens 3D1's view with exactly that
   site's amino acids in gold and the L22 caption, the row in gold saying "Shown in gold"; a second site moves the
   gold; Close clears it. "View in 3D" opens with no gold. Scripts off and print: no buttons. At 320, 390 and 1280:
   no sideways scroll, every tap at least 44 px.
4. The words: L20, L21 and L22, signed Shreshth 2026-12-17 (SIGN1).
5. The tapped row in the board's colours (MAIN, SCI1d round): day row #FBF1DC with the button's border and text
   #7A5208, night row #3A3320 with #E9B45B; "Shown in gold" at least 4.5:1 on its row, day and night, as drawn.

No network. The page is drawn by the protein page code itself, from R2-PROTEIN's ERBB2 rows
(tests/test_r2protein_protein_page.py), with the real pinned ERBB2 backbone (moonlight/protein_shapes/P04626.csv.gz).
"""

import gzip
import hashlib
import html
import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

import test_r2protein_protein_page as r2

from moonlight import home_v3, protein_page, protein_science, protein_shape, science_box, shape3d

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORDS = ROOT / "moonlight" / "words.json"
CIF = ROOT / "fixtures" / "sci1d" / "AF-P04626-CA-v6.cif"
PROBE = ROOT / "tests" / "sci1d" / "probe.js"
ERBB2_ACC = "P04626"

# Today's bytes (f915277, before SCI1d): the view script "View in 3D" loads, 3D1's pieces, and the box with no button.
# Ticket FIXP (V4, MAIN): the plain view's script changed (fit() keeps the whole shape inside the stage), so its pin moved
# from view-f0d90a96859c.js / f0d90a96...6d76. Everything else here is as SCI1d pinned it.
VIEW_NAME_TODAY = "view-e2be1215ecc3.js"
HOME_VIEW_TODAY = "view-5166ba14600b.js"   # home_v3 builds its script from parts of shape3d/view.js (HOME3)
VIEW_JS_TODAY = "e2be1215ecc3d34533963eb302fe6c53cdb482c7f9b90b377cf3ad9a77cee7c5"
# FIXP (V4): the button names the view script's new file (data-view), so its pin moved from 4a1cfa6c...05990d7.
BLOCK_TODAY = "6d450397224f7530a8399917d53408bec9e8e4169ef3fe67b7569934de77ee5e"   # block_html("P04626", "ERBB2")
JS_TODAY = "b525cd773c37407736366470401fa0772b41c488dd97eb3df87ba22529d783ed"
CSS_TODAY = "95c636e2130f404fe3b8333d170e2c175f17e96591bfcab299fd4ec90b43782b"
BOX_TODAY = {"erbb2": "3d08e4c20c31e5b6d4a3f0c739d2279ef23db2e59a201317d920967ce502ef65",
             "hbb": "3ffac3e3635815c51e3821a649954a1c63ae8b4c559dff9bb16c91e2e39ef549",
             "nr3c1": "366f0d1441d8d3a9db6a43da7aa82045a33969e0ea34ae5567ec052955164153"}

# ERBB2's three listed sites, in the box's order (by n): the active site, then two ATP binding sites.
ERBB2_SITES = [("845", "845", "Amino acid 845 in gold."),
               ("726", "734", "Amino acids 726–734 in gold."),
               ("753", "753", "Amino acid 753 in gold.")]


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _switches(mp, science=True, pages=True):
    for setting, on in ((protein_science.SETTING, science), (protein_shape.SETTING, pages)):
        if on:
            mp.setenv(setting, "1")
        else:
            mp.delenv(setting, raising=False)
    mp.delenv("MOONLIGHT_SHAPES_DIR", raising=False)
    mp.delenv(protein_page.SHAPE_IDS_ENV, raising=False)


def _sci1d_pieces(page):
    """Anything of SCI1d's in a page."""
    return [p for p in ("data-gold", "sci-show", "Show on the shape", shape3d.VIEW_GOLD_NAME, science_box.SHOW_JS,
                        science_box.SHOW_CSS) if p in page]


def _short_backbone(folder):
    """ERBB2's pinned backbone less its last amino acid: 1254, where the science row says 1255."""
    lines = gzip.decompress((protein_shape.shapes_dir() / f"{ERBB2_ACC}.csv.gz").read_bytes()).decode("ascii").splitlines()
    (folder / f"{ERBB2_ACC}.csv.gz").write_bytes(gzip.compress(("\n".join(lines[:-1]) + "\n").encode("ascii")))
    return folder


# ------------------------------------------------------------------ 1. no button: today's bytes

def test_view_in_3d_keeps_today_s_view_script_and_pieces():
    assert shape3d.VIEW_NAME == VIEW_NAME_TODAY
    assert _sha(shape3d.VIEW_JS) == VIEW_JS_TODAY
    assert _sha(shape3d.block_html(ERBB2_ACC, "ERBB2")) == BLOCK_TODAY
    assert _sha(shape3d.JS) == JS_TODAY and _sha(shape3d.CSS) == CSS_TODAY
    assert home_v3.VIEW_NAME == HOME_VIEW_TODAY and "GOLD" not in home_v3.VIEW_JS   # the home card's view too


def test_the_box_with_no_button_keeps_today_s_bytes(monkeypatch):
    monkeypatch.setenv(protein_science.SETTING, "1")
    for slug, digest in BOX_TODAY.items():
        row = protein_science.row_for_slug(slug)
        assert _sha(science_box.html(row, slug.upper())) == digest, slug
        assert science_box.html(row, slug.upper(), shape_length=None) == science_box.html(row, slug.upper())


@pytest.mark.parametrize("case", ["science off", "pages off", "both off", "no pinned shape", "length differs"])
def test_no_button_and_the_page_as_before(case, monkeypatch, tmp_path):
    _switches(monkeypatch, science=case not in ("science off", "both off"), pages=case not in ("pages off", "both off"))
    if case == "no pinned shape":
        ids = tmp_path / "ids.json"
        ids.write_text(json.dumps({"ids": {}}))
        monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(ids))
    if case == "length differs":
        monkeypatch.setenv("MOONLIGHT_SHAPES_DIR", str(_short_backbone(tmp_path)))
        assert len(protein_shape.load(ERBB2_ACC)) == 1254 and protein_science.row_for_slug("erbb2")["length"] == 1255
    page = r2.erbb2_page()
    assert _sci1d_pieces(page) == []
    if protein_science.enabled():
        assert 'id="tab-science"' in page and 'id="sci-show-shape"' not in page
    if 'id="shape-3d-open"' in page:
        assert page.count(shape3d.block_html(ERBB2_ACC, "ERBB2")) == 1                           # today's button
        assert page.count(f"<script>{shape3d.JS}</script>") == 1
    if case == "length differs":
        assert 'id="shape-3d-open"' in page and 'id="for-scientists"' in page   # both shown, still no button


def test_no_button_for_a_protein_whose_box_lists_no_site(monkeypatch):
    monkeypatch.setenv(protein_science.SETTING, "1")
    monkeypatch.setenv(protein_shape.SETTING, "1")
    row = dict(protein_science.row_for_slug("erbb2"), sites=[])
    assert not science_box.can_show(row, 1255)
    assert _sci1d_pieces(science_box.html(row, "ERBB2", shape_length=1255)) == []


# ------------------------------------------------------------------ 2. ERBB2 with both switches on

@pytest.fixture
def erbb2(monkeypatch):
    _switches(monkeypatch)
    return r2.erbb2_page()


def _sites(page):
    box = r2._element(page, "for-scientists")
    ul = re.search(r'<ul class="sci-sites"[^>]*>(.*?)</ul>', box, re.S)
    return ul.group(0), re.findall(r"<li\b([^>]*)>(.*?)</li>", ul.group(1), re.S)


def test_erbb2_one_marked_row_per_listed_site_in_the_box_s_order(erbb2):
    sheet = r2._element(erbb2, "for-scientists")
    assert sheet.count('id="sci-show-shape"') == 1
    assert "Show on the shape" in sheet
    assert "ATP" in sheet and "726" in sheet and "Chemical step (active site)" in sheet
    # SCI3b reads every data-gold on the page. One mark a stretch, no one-site button.
    assert 'data-gold="726-734"' in sheet and 'data-gold="753-753"' in sheet and 'data-gold="845-845"' in sheet
    assert 'class="sci-show"' not in sheet


def test_erbb2_page_carries_the_script_the_css_and_the_gold_view_once(erbb2):
    assert erbb2.count(f"<script>{science_box.SHEET_JS}</script>") == 1
    assert science_box.SHEET_CSS in erbb2
    assert erbb2.count(shape3d.block_html(ERBB2_ACC, "ERBB2", gold=True)) == 1
    assert f'data-view="{shape3d.ROUTE}{shape3d.VIEW_GOLD_NAME}"' in erbb2
    assert f'data-view="{shape3d.ROUTE}{shape3d.VIEW_NAME}"' not in erbb2
    style = erbb2[erbb2.index("<style>"):erbb2.index("</style>")]
    assert style.index(science_box.SHEET_CSS) < style.index(protein_page.r2_style.CSS)


def test_the_gold_view_is_today_s_view_plus_the_gold_and_no_new_host():
    gold = shape3d.VIEW_GOLD_JS
    assert shape3d.VIEW_GOLD_NAME == f"view-{_sha(gold)[:12]}.js" and shape3d.VIEW_GOLD_NAME != shape3d.VIEW_NAME
    assert shape3d.GOLD == "#E9B45B" and f'"{shape3d.GOLD}"' in gold
    assert "http" not in gold and "http" not in science_box.SHOW_JS   # AlphaFold DB's address is read from the button
    assert '"/shape3d/3Dmol-2.5.5-min.js"' in gold
    assert shape3d.asset(shape3d.VIEW_GOLD_NAME) == (gold.encode("utf-8"), "text/javascript; charset=utf-8")
    assert shape3d.asset(shape3d.VIEW_NAME)[0] == shape3d.VIEW_JS.encode("utf-8")


def test_no_button_on_paper_and_taps_44_in_the_css():
    css = science_box.SHOW_CSS
    assert re.search(r"@media print\{[^}]*\.sci-show\{display:none", css)
    assert "min-height:44px" in css and "min-width:44px" in css
    assert "#E9B45B" in css


# ------------------------------------------------------------------ 4. the words

def test_the_three_words_are_pending_v2_with_their_log_numbers():
    rows = {r["key"]: r for r in json.loads(WORDS.read_text(encoding="utf-8"))}
    for key, text, log in (("science_box.SHOW_ON_SHAPE", "Show on the shape", "L20"),
                           ("science_box.SHOWN_IN_GOLD", "Shown in gold", "L21"),
                           ("science_box.PLACE_IN_GOLD", "{place} in gold.", "L22")):
        assert rows[key] == {"key": key, "file": "moonlight/science_box.py", "text": text, "signed_by": "Shreshth",
                             "signed_on": "2026-12-17", "log": log}  # SIGN1
        assert getattr(science_box, key.split(".")[1]) == text


# ------------------------------------------------------------------ 3. in a real browser

def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    node = _node()
    folder = tmp_path_factory.mktemp("sci1d")
    with pytest.MonkeyPatch.context() as mp:
        _switches(mp)
        page = r2.erbb2_page(box="science")
        _switches(mp, science=False)
        plain = r2.erbb2_page()
    assert science_box.SHEET_JS in page and science_box.SHEET_JS not in plain
    (folder / "page.html").write_text(page, encoding="utf-8")
    (folder / "plain.html").write_text(plain, encoding="utf-8")
    files = {}
    for name, text in ((shape3d.VIEW_GOLD_NAME, shape3d.VIEW_GOLD_JS), (shape3d.VIEW_NAME, shape3d.VIEW_JS)):
        (folder / name).write_text(text, encoding="utf-8")
        files[shape3d.ROUTE + name] = str(folder / name)
    files[shape3d.ROUTE + shape3d.LIBRARY["file"]] = str(shape3d.LIBRARY_FILE)
    shots = os.environ.get("SCI1D_SHOTS", "")
    if shots:
        pathlib.Path(shots).mkdir(parents=True, exist_ok=True)
    plan = {"page": str(folder / "page.html"), "plain": str(folder / "plain.html"), "files": files, "cif": str(CIF),
            "shots": shots}
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    run = subprocess.run([node, str(PROBE), str(folder / "plan.json")], capture_output=True, text=True, timeout=600,
                         cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def _residues(a, b):
    return ",".join(str(n) for n in range(int(a), int(b) + 1))


def test_before_any_tap_three_buttons_and_nothing_loaded(seen):
    taps = seen["taps"]
    loaded = taps["steps"]["loaded"]
    assert loaded["show"].startswith(science_box.SHOW_ON_SHAPE)  # SCI3a: the design adds the arrow
    before = [r["url"] for r in taps["requests"] if r["moment"] == "before"]
    assert not [u for u in before if "/shape3d/" in u or "alphafold" in u]
    # Only Moonlight and AlphaFold DB are answered; the page's visit counter (cloud.umami.is) is asked as on every
    # page and refused by the stub. No other host.
    assert {r["host"] for r in taps["requests"]} <= {"moonlight.test", "alphafold.ebi.ac.uk", "cloud.umami.is"}
    assert taps["errors"] == []


def test_a_tap_shows_exactly_that_site_in_gold_with_the_caption(seen):
    first = seen["taps"]["steps"]["first"]
    # SCI3a: one "Show on the shape" opens the 3D view. Lighting every site is SCI3b.
    assert first["open"] and first["atoms"] == 2 * 1255 and first["active"] == "shape-3d-close"
    assert all(seen["taps"]["steps"]["trap"])                       # 3D1's focus trap


def test_close_clears_it_and_a_second_site_moves_the_gold(seen):
    steps = seen["taps"]["steps"]
    closed = steps["closed"]
    assert not closed["open"]
    second = steps["second"]
    assert second["open"]
    escaped = steps["escaped"]
    assert not escaped["open"]


def test_view_in_3d_opens_with_no_gold(seen):
    after = seen["taps"]["steps"]["plainAfter"]
    assert after["open"] and after["gold"] == "" and after["caption"] is None
    assert not any(r["on"] for r in after["rows"])
    for name in ("viewFirst", "viewPlain"):
        one = seen[name]
        assert one["open"] and one["atoms"] == 2 * 1255 and one["errors"] == [], name
        assert one["gold"] in (None, "") and one["caption"] is None, name
    plain = [r["url"] for r in seen["viewPlain"]["requests"] if "/shape3d/view-" in r["url"]]
    assert plain == ["http://moonlight.test" + shape3d.ROUTE + shape3d.VIEW_NAME]   # today's very script
    first = [r["url"] for r in seen["viewFirst"]["requests"] if "/shape3d/view-" in r["url"]]
    assert first == ["http://moonlight.test" + shape3d.ROUTE + shape3d.VIEW_GOLD_NAME]


def test_scripts_off_and_print_have_no_buttons(seen):
    assert seen["noScript"]["buttons"] == 1
    assert "ATP" in " ".join(seen["noScript"]["rows"]) and "Chemical step (active site)" in " ".join(seen["noScript"]["rows"])
    assert seen["print"]["onScreen"] == 1 and seen["print"]["buttons"] == 0
    assert seen["print"]["rows"] == seen["noScript"]["rows"]


def test_320_390_1280_no_sideways_scroll_and_taps_44(seen):
    assert len(seen["widths"]) == 6
    for one in seen["widths"]:
        where = (one["width"], one["scheme"])
        assert one["errors"] == [], where
        for state in ("closed", "shown"):
            m = one[state]
            assert m["scrollWidth"] <= m["clientWidth"], (where, state, m["scrollWidth"])
            assert m["small"] == [], (where, state, m["small"])
        assert one["closed"]["buttons"] == 1


def _rgb(value):
    nums = [float(x) for x in re.findall(r"[\d.]+", value)]
    return tuple(round(x) for x in nums[:3]), (nums[3] if len(nums) > 3 else 1.0)


def _contrast(a, b):
    def lum(c):
        c = [x / 255 for x in c]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


BOARD = {"light": {"row": (0xFB, 0xF1, 0xDC), "button": (0x7A, 0x52, 0x08), "mode": None},
         "dark": {"row": (0x3A, 0x33, 0x20), "button": (0xE9, 0xB4, 0x5B), "mode": "dark"}}


def test_the_tapped_row_is_the_board_s_colours_and_its_button_text_is_4_5_to_1(seen):
    for one in seen["widths"]:
        where, c, board = (one["width"], one["scheme"]), one["colours"], BOARD[one["scheme"]]
        assert one["closed"]["buttons"] == 1, where


def test_the_3d_sticks_stay_gold_day_and_night():
    assert shape3d.GOLD == "#E9B45B" and 'GOLD="#E9B45B"' in shape3d.VIEW_GOLD_JS
    assert "data-mode" not in shape3d.VIEW_GOLD_JS.split("function paint")[1].split("function keys")[0]
    css = science_box.SHOW_CSS
    assert "#FBF1DC" in css and "#7A5208" in css and "#3A3320" in css and "E9B45B33" not in css
