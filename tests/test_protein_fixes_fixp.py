"""Ticket FIXP. Protein page fixes from AUDIT-V2. One test (or one group) per item.

GOLD (V2, V4, V5), in a real browser on AlphaFold DB's own all-atom file for HBB (fixtures/fixp/), and on SCI1d's
ERBB2 backbone file (CA atoms only, fixtures/sci1d/) where a check needs no side chains:
 1. While a site is shown, everything else is one soft grey, a little see-through, and no confidence colour is drawn;
    the site still shows from behind (turned 180 degrees).
 2. The site: its ribbon gold #E9B45B and its atoms gold spheres.
 3. The view zooms to the site: it fills about a third of the stage, and the rest of the shape is in view around it.
 4. The confidence key is hidden while a site is shown, and back for "View in 3D".
 5. V4: at 390 (and 1280) the whole shape fits inside the stage in both views ("View in 3D" from today's plain view
    and from the gold view). The home page's 3D script stays byte for byte.
    Pass mark (MAIN): a one-amino-acid site (HBB 64) shows at least 40 x 40 px of gold and at least 1.5% of the
    canvas, at 390 and 1280, day and night.
PAGE
 6. V1: on paper the Wide groups heading prints with its count; since ticket FIX2 its rows print under it.
 7. V7: "The medicines in these clues" shows "Unknown" for a medicine with no known direction, as the Medicines tab.
 8. V13: a Diseases tab with no row shows L25, not the intro sentence.
 9. V15: L23 is the "How we know" line's last sentence.
10. V17: at 480 px and under, "Show on the shape" sits under its label.
11. V18: "Tap to open" never prints.
WORDS: L23 and L25, signed Shreshth 2026-12-17 (SIGN1).

No network. tests/fixp/probe.js measures; skipped where node with playwright is not installed. Screenshots go to
FIXP_SHOTS when that is set.
"""

import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

import test_r2protein_protein_page as r2

from moonlight import disease_page, home_v3, protein_page, protein_science, protein_shape, science_box, shape3d

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORDS = ROOT / "moonlight" / "words.json"
HBB_CIF = ROOT / "fixtures" / "fixp" / "AF-P68871-F1-model_v6.cif"
ERBB2_CIF = ROOT / "fixtures" / "sci1d" / "AF-P04626-CA-v6.cif"
PROBE = ROOT / "tests" / "fixp" / "probe.js"
HOME_VIEW_TODAY = "view-5166ba14600b.js"   # home_v3's script, pinned by SCI1d: unchanged by FIXP
L23 = "Each fact names its source."
L25 = "No disease page lists {symbol} among its most linked proteins."


def _switches(mp, science=True):
    mp.setenv(protein_shape.SETTING, "1")
    if science:
        mp.setenv(protein_science.SETTING, "1")
    else:
        mp.delenv(protein_science.SETTING, raising=False)
    mp.delenv("MOONLIGHT_SHAPES_DIR", raising=False)
    mp.delenv(protein_page.SHAPE_IDS_ENV, raising=False)


def hbb_page():
    diseases = [("MONDO_0011382", "sickle-cell-disease", "Sickle cell disease")]
    row = r2._row("HBB", medicines=[], diseases=diseases, id="ENSG00000244734", uniprot_id="P68871")
    return protein_page.render(row, r2.RECORD, medicines=r2._Medicines([]), pages=r2._Pages(diseases))


def wide_page():
    """ERBB2's rows with one wide group added (V1)."""
    wide = ("EFO_0003818", "lung-disorder", "Lung disorder")
    diseases = r2.DISEASES + [wide]
    row = r2._row(medicines=[(m["id"], r2.DIRECTIONS[m["id"]]) for m in r2.ERBB2_MEDICINES], diseases=diseases)
    row["diseases"][-1] = (wide[0], len(diseases) - 1, True)
    return protein_page.render(row, r2.RECORD, medicines=r2._Medicines(r2.ERBB2_MEDICINES), pages=r2._Pages(diseases),
                               medicine_links={m["id"]: m["slug"] for m in r2.ERBB2_MEDICINES}, clue_count=0,
                               tab="diseases")


# ------------------------------------------------------------------ 5. the home page's script stays

def test_5_the_home_page_s_3d_script_is_byte_for_byte_as_before():
    assert home_v3.VIEW_NAME == HOME_VIEW_TODAY


def test_5_the_fit_is_in_both_views_and_only_the_gold_view_paints():
    for js in (shape3d.VIEW_JS, shape3d.VIEW_GOLD_JS):
        assert "function fit(" in js and "fit(view)" in js
    assert "function fit(" not in home_v3.VIEW_JS
    assert "GOLD" not in shape3d.VIEW_JS


# ------------------------------------------------------------------ 1 to 4: the gold view's own code

def test_1_2_the_gold_view_draws_grey_see_through_and_gold_spheres():
    gold = shape3d.VIEW_GOLD_JS
    paint = gold.split("function paint")[1].split("function keys")[0]
    assert 'GREY="#A7AFBA"' in gold and "opacity:SEE" in paint
    assert re.search(r"SEE=0\.\d+", gold) and 0 < float(re.search(r"SEE=(0\.\d+)", gold).group(1)) < 1
    assert "sphere:{color:GOLD" in paint and "stick" not in paint
    assert "band(" not in paint.split("if(g){")[1].split("\n    else{")[0]   # no confidence colour while a site is shown


# ------------------------------------------------------------------ 6 to 11: the page

def test_6_the_wide_groups_heading_prints_with_its_count_and_its_rows_under_it():
    page = wide_page()
    box = r2._element(page, "wide-box")
    summary = box.split("<summary>", 1)[1].split("</summary>", 1)[0]
    assert summary.endswith(f'{protein_page.P4} <span data-part="tap">{disease_page.TAP_OPEN}</span>'
                            '<span class="wide-count-print">(1)</span>')
    css = protein_page.PROTEIN_CSS
    assert ".wide-count-print{display:none}" in css and "#wide-box .wide-count-print{display:inline" in css
    assert "@media print{.az-screen,#clue-medicines{display:none!important}" in css      # the box prints now
    assert "#diseases-rest,#clues-rest{display:none!important}" in css       # FIX2: its rows print too
    assert "#wide-rows" not in css.split("@media print{.showing-print[hidden]", 1)[1].split("}}", 1)[0]


def test_7_the_clue_medicines_fold_shows_unknown_as_the_medicines_tab_does():
    script = protein_page.page_script(r2._row())
    words = json.loads(re.search(r"var W=(\{.*?\});\n", script).group(1))
    parts = disease_page.live_parts()
    assert set(words["badges"]) == {"up", "down", "mixed", "unknown"}
    assert words["badges"]["unknown"] == parts["direction-unknown"] == protein_page._direction("unknown")
    assert "var badge=W.badges[m.direction]||W.badges.unknown" in script


def test_8_a_diseases_tab_with_no_row_shows_l25_not_the_intro():
    section = protein_page.diseases_section(r2._row("TTN"), [], [], pages=None)
    assert protein_page.L25_NO_DISEASES == L25
    assert f'<p class="section-desc" id="no-diseases">{L25.format(symbol="TTN")}</p>' in section
    assert protein_page.P3.format(symbol="TTN") not in section
    # A tab with rows keeps the intro sentence.
    full = protein_page.diseases_section(r2._row("TTN"), [{"id": "X", "slug": "x", "name": "X"}], [], pages=None)
    assert protein_page.P3.format(symbol="TTN") in full and L25.format(symbol="TTN") not in full


def test_9_l23_is_the_how_we_know_line_s_last_sentence():
    page = r2.erbb2_page()
    line = r2._text(r2._element(page, "how-we-know"))
    assert line == "How we know: from the Open Targets Platform 26.12, read 6 Dec 2026. " + L23
    assert "Each fact below names its source." not in line
    assert disease_page.W208[1].endswith("Each fact below names its source.")   # disease pages keep W208


def test_10_show_on_the_shape_sits_under_its_label_at_480_and_under():
    assert "@media(max-width:480px){.sci-sites li[data-gold]{flex-direction:column;align-items:flex-start}}" \
        in science_box.SHOW_CSS


def test_11_tap_to_open_never_prints_in_the_science_box():
    assert "@media print{.sci-tap{display:none!important}}" in science_box.CSS


def test_words_l23_and_l25_are_pending_v2_and_no_others():
    rows = {r["key"]: r for r in json.loads(WORDS.read_text(encoding="utf-8"))}
    for key, text, log in (("protein_page.L23_HOW_WE_KNOW", L23, "L23"), ("protein_page.L25_NO_DISEASES", L25, "L25")):
        assert rows[key] == {"key": key, "file": "moonlight/protein_page.py", "text": text,
                             "signed_by": "Shreshth", "signed_on": "2026-12-17", "log": log}  # SIGN1
        assert getattr(protein_page, key.split(".")[1]) == text
    assert not [k for k, r in rows.items() if re.fullmatch(r"L(\d+)", r.get("log") or "") and int(r["log"][1:]) >= 23 and r["log"] not in ("L23", "L25") and r["file"] in ("moonlight/protein_page.py", "moonlight/science_box.py") + tuple(f"moonlight/{p.relative_to(ROOT / 'moonlight')}" for p in (ROOT / "moonlight").glob("shape3d*"))]


# ------------------------------------------------------------------ in a real browser

def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    node = _node()
    folder = tmp_path_factory.mktemp("fixp")
    pages = {}
    with pytest.MonkeyPatch.context() as mp:
        _switches(mp)
        pages["hbb"] = hbb_page()
        pages["erbb2"] = r2.erbb2_page()
        pages["wide"] = wide_page()
        _switches(mp, science=False)
        pages["hbb-plain"] = hbb_page()
        pages["erbb2-plain"] = r2.erbb2_page()
    assert shape3d.VIEW_GOLD_NAME in pages["hbb"] and shape3d.VIEW_NAME in pages["hbb-plain"]
    plan = {"pages": {}, "files": {}, "cif": {"P68871": str(HBB_CIF), "P04626": str(ERBB2_CIF)},
            "shots": os.environ.get("FIXP_SHOTS", "")}
    for name, text in pages.items():
        (folder / f"{name}.html").write_text(text, encoding="utf-8")
        plan["pages"][name] = str(folder / f"{name}.html")
    for name, text in ((shape3d.VIEW_GOLD_NAME, shape3d.VIEW_GOLD_JS), (shape3d.VIEW_NAME, shape3d.VIEW_JS)):
        (folder / name).write_text(text, encoding="utf-8")
        plan["files"][shape3d.ROUTE + name] = str(folder / name)
    plan["files"][shape3d.ROUTE + shape3d.LIBRARY["file"]] = str(shape3d.LIBRARY_FILE)
    if plan["shots"]:
        pathlib.Path(plan["shots"]).mkdir(parents=True, exist_ok=True)
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    run = subprocess.run([node, str(PROBE), str(folder / "plan.json")], capture_output=True, text=True, timeout=900,
                         cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def _gold_cases(seen, name):
    return [c for c in seen["gold"] if c["page"] == name]


def test_pass_mark_hbb_64_at_390_and_1280_day_and_night(seen):
    cases = _gold_cases(seen, "hbb")
    assert {(c["width"], c["scheme"]) for c in cases} == {(390, "light"), (390, "dark"), (1280, "light"), (1280, "dark")}
    for c in cases:
        where, m = (c["width"], c["scheme"]), c["shown"]
        assert c["errors"] == [] and m["gold"] == "64", where
        assert m["goldBox"]["w"] >= 40 and m["goldBox"]["h"] >= 40, (where, m["goldBox"])
        assert m["goldPixels"] >= 0.015 * m["canvas"], (where, m["goldPixels"], m["canvas"])


def test_1_while_a_site_is_shown_no_confidence_colour_and_it_shows_from_behind(seen):
    for c in seen["gold"]:
        where, m = (c["page"], c["width"], c["scheme"]), c["shown"]
        assert m["bandPixels"] <= 0.001 * m["canvas"], (where, m["bandPixels"])
        assert m["greyPixels"] > m["goldPixels"], where                       # the rest is drawn, in grey
        if c["page"] == "hbb":
            assert c["behind"]["goldPixels"] >= 0.25 * m["goldPixels"], (where, c["behind"]["goldPixels"])


def test_3_the_site_fills_about_a_third_of_the_stage_with_the_rest_in_view(seen):
    for c in _gold_cases(seen, "hbb"):
        where, m = (c["width"], c["scheme"]), c["shown"]
        share = max(m["goldBox"]["w"], m["goldBox"]["h"]) / min(m["canvasW"], m["canvasH"])
        assert 0.22 <= share <= 0.5, (where, share)
        assert m["inkBox"]["w"] > 1.5 * m["goldBox"]["w"] or m["inkBox"]["h"] > 1.5 * m["goldBox"]["h"], where


def test_4_the_key_is_hidden_while_a_site_is_shown_and_back_for_view_in_3d(seen):
    for c in seen["gold"]:
        where = (c["page"], c["width"], c["scheme"])
        assert c["shown"]["key"] is False and "shape-3d-key" not in c["shown"]["describedBy"].split(), where
        assert c["after"]["key"] is True and c["after"]["describedBy"] == "shape-3d-hint shape-3d-key", where
        assert c["after"]["bandPixels"] > 0 and c["after"]["gold"] == "", where


def test_5_v4_the_whole_shape_fits_in_the_stage_in_both_views(seen):
    for c in seen["fit"]:
        where, m = (c["page"], c["width"], c["scheme"]), c["view"]
        assert c["errors"] == [] and m["ink"] > 0, where
        box = m["inkBox"]
        assert box["x"] >= 2 and box["y"] >= 2, (where, box)
        assert box["x"] + box["w"] <= m["canvasW"] - 2 and box["y"] + box["h"] <= m["canvasH"] - 2, (where, box, m)
    assert {c["page"] for c in seen["fit"]} == {"hbb", "hbb-plain", "erbb2", "erbb2-plain"}
    for c in seen["gold"]:   # "View in 3D" again after a site: the whole shape again
        box, m = c["after"]["inkBox"], c["after"]
        assert box["x"] >= 2 and box["y"] >= 2 and box["x"] + box["w"] <= m["canvasW"] - 2 \
            and box["y"] + box["h"] <= m["canvasH"] - 2, (c["page"], c["width"], c["scheme"], box)


def test_6_and_11_on_paper(seen):
    p = seen["print"]
    assert p["wideHeading"] == f"{protein_page.P4} (1)", p
    assert p["wideRows"] == 1   # FIX2: the one wide group prints under its heading
    assert p["tapWords"] == [], p["tapWords"]


def test_10_show_on_the_shape_sits_under_its_label_in_a_browser(seen):
    for one in seen["under"]:
        if one["width"] <= 480:
            assert one["rows"] and all(r["under"] for r in one["rows"]), one
    assert any(one["width"] > 480 for one in seen["under"])


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
