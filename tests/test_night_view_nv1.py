"""Ticket NV1. The night view and the sun/moon button (DW5, plus Kashish's button).

EXAMPLE (each line below is a test, run in a real browser, saved answers only):
- Dark phone: every visible text run on every page type is at least 4.5 to 1
  (3 to 1 for large text) with the site's own navy #101F31 and gold #E9B45B.
- Print is the same light page in both modes.
- A saved night choice: the very first paint is already dark.
- The choice is kept across pages; a tap that lands on the phone's own mode
  clears it, and the page follows the phone again.
- Scripts off: no button, the phone's setting applies.
- Storage blocked: the button still switches that page, the default stays the phone.
- The button is 44 x 44 at 360 and 390 px, on every page type.
- The day view is the old page, apart from the new tags, the button and its script.
"""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

import chrome  # ticket CHROME1: the header and footer, taken out of both sides of a comparison with an old recording
from moonlight import corrections_page, disease_index, disease_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "night_nv1" / "probe.js"
FIX = ROOT / "fixtures" / "night_nv1"
PAGE = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
ANSWER = ROOT / "fixtures" / "card_tidy_3_68" / "pah_clues_live.json"
G3 = (ROOT / "tests" / "test_contrast_g3.py").read_text(encoding="utf-8")

NAVY, GOLD = "#101F31", "#E9B45B"
PAH = "/?disease=MONDO_0015924"


def _measure_function() -> str:
    start = G3.index("function measureAll(screen)")
    return G3[start:G3.index("\n(async () =>", start)]


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    """Every page type, drawn by the real builders, saved as files."""
    d = tmp_path_factory.mktemp("night")
    index = disease_index.Index([
        {"slug": "type-2-diabetes", "name": "Type 2 diabetes mellitus", "also_called": ["T2D"]},
        {"slug": "tuberculosis", "name": "Tuberculosis", "also_called": []},
        {"slug": "gout", "name": "Gout", "also_called": []}])
    html = {
        "/": PAGE, "/?guide=1": PAGE, PAH: PAGE,
        "/diseases": disease_index.landing(index),
        "/diseases/t": disease_index.letter_page(index, "T"),
        "/diseases/search?q=gout": disease_index.search_page(index, "gout"),
        "/diseases/search": disease_index.search_page(index, "gout"),
        "/corrections": corrections_page.page_html(),
        "/disease/nothing": disease_page.not_found_page(),
        "/disease/maybe": disease_page.did_you_mean_page([("gout", "gout")]),
    }
    pages = {}
    for n, (key, text) in enumerate(html.items()):
        f = d / f"p{n}.html"
        f.write_text(text, encoding="utf-8")
        pages[key] = str(f)
    return {"html": html, "pages": pages, "dir": d}


KEYS = {"home": "/", "guide": "/?guide=1", "disease": PAH, "diseases": "/diseases", "letter": "/diseases/t",
        "search": "/diseases/search?q=gout", "corrections": "/corrections", "not-found": "/disease/nothing",
        "did-you-mean": "/disease/maybe"}


def probe(site, scenario, **extra):
    node = _node()
    cfg = {"scenario": scenario, "pages": site["pages"], "measure_pages": extra.pop("pages", KEYS),
           "answer": str(ANSWER), "measure": str(site["dir"] / "measure.js")}
    (site["dir"] / "measure.js").write_text(_measure_function(), encoding="utf-8")
    cfg_file = site["dir"] / f"{scenario}.json"
    cfg_file.write_text(json.dumps(cfg))
    run = subprocess.run([node, str(PROBE), str(cfg_file)], capture_output=True, text=True,
                         timeout=600, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def _rgb(hexcolour):
    return "rgb(%d, %d, %d)" % tuple(int(hexcolour[i:i + 2], 16) for i in (1, 3, 5))


# ---- the tags, the palette and the button are in every sheet ----

def _head(text):
    return text[:text.index("</head>")]


def test_every_page_type_has_the_new_tags_the_button_and_one_night_block(site):
    for key, text in site["html"].items():
        head = _head(text)
        assert '<meta name="color-scheme" content="light dark">' in head, key
        assert '<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0D1626">' in head, key
        assert head.count('<style id="night"') == 1, key
        assert "<script>" in head and "moonlight-theme" in head, key
        assert text.count('class="theme-btn"') == 1, key
        assert "Switch to night view" in text, key


def test_the_night_block_is_screen_only_and_uses_the_sites_own_navy_and_gold():
    block = re.search(r'<style id="night" media="([^"]+)">(.*?)</style>', PAGE, re.S)
    assert block.group(1) == "screen and (prefers-color-scheme: dark)"
    css = block.group(2).upper()
    assert NAVY in css and GOLD in css
    assert "#14213A" not in css and "#E8B65A" not in css
    assert "@MEDIA" not in css


def test_the_button_is_a_44_square_button_with_inline_icons_and_nothing_from_outside():
    btn = re.search(r'<button type="button" class="theme-btn".*?</button>', PAGE, re.S).group(0)
    assert 'aria-label="Switch to night view"' in btn and btn.count("<svg") == 2
    assert "http" not in btn and "url(" not in btn
    assert re.search(r"\.theme-btn\{[^}]*width:44px;height:44px", PAGE)
    head_script = re.search(r"<!-- night:start -->.*?<!-- night:end -->", PAGE, re.S).group(0)
    assert "fetch(" not in head_script and "XMLHttpRequest" not in head_script and "cookie" not in head_script
    assert 'Switch to day view' in head_script


# ---- the day view is the old page ----

def _strip_new_parts(text):
    text = text.replace('<meta name="color-scheme" content="light dark">\n<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0D1626">',
                        '<meta name="color-scheme" content="light">')
    text = re.sub(r"<!-- night:start -->.*?<!-- night:end -->\n", "", text, flags=re.S)
    text = re.sub(r'<button type="button" class="theme-btn".*?</button>', "", text, flags=re.S)
    text = re.sub(r"\.theme-btn\{display:none.*?@media print\{\.theme-btn\{display:none!important\}\}", "", text, flags=re.S)
    return text


def test_the_day_home_page_is_the_old_page_apart_from_tags_button_and_script():
    before = (FIX / "index_before.html").read_text(encoding="utf-8")
    # AF1/AF2: the recording stays as it was, with the trial row's changed rules made as it loads.
    before = before.replace(".study-row{display:block;min-height:44px;"+"padding:8px 0;text-decoration:none;color:inherit}",
                            ".study-row{display:block;min-height:44px;"+"padding:2px 0;text-decoration:none;color:inherit}  /* AF2: 2 px, so six rows keep to the card's growth limit; the row is still 44 px tall */")
    before = before.replace(".study-row .sr1{display:flex;justify-content:space-between;gap:8px;font-size:13px}",
                            ".study-row .sr1{display:flex;flex-direction:column;align-items:flex-start;gap:0;font-size:13px}  /* AF2: the phase label under the name, as on the medicine page (UI1) */")
    before = before.replace(".study-row .phase-t{font-size:12px;font-weight:700;color:var(--neutral);white-space:nowrap}",
                            ".study-row .phase-t{font-size:12px;font-weight:700;color:var(--neutral);white-space:nowrap}  /* AF2: its own line, left, one line at every width */")
    before = before.replace(".study-row .sr2{display:block;font-size:12px;color:var(--muted);line-height:1.5;margin-top:2px}",
                            ".study-row .sr2{display:block;font-size:12px;color:var(--muted);line-height:1.5;margin-top:0}")
    # PRT1 (MAIN 8, 6 Dec): the print sheet's wordmark, exactly three pieces: one CSS rule, the container in the
    # register, and two script lines (tests/test_wordmark_is_the_only_change_prt1.py proves they are the only change).
    foot_rule = ".register-sheet>tfoot{display:table-footer-group}\n"
    assert before.count(foot_rule) == 1
    before = before.replace(foot_rule, foot_rule + '.register-brand{margin:0 0 12px}.register-brand .wordmark{color:#000}\n')
    heading = '    <tbody><tr><td>\n      <h1 data-reg="disease"></h1>'
    assert before.count(heading) == 1
    before = before.replace(heading, '    <tbody><tr><td>\n      <div class="register-brand" data-reg="brand"></div>\n      <h1 data-reg="disease"></h1>')
    draw = "  function drawRegister(data) {\n"
    assert before.count(draw) == 1
    before = before.replace(draw, draw
        + "    // Ticket PRT1: the site header's own wordmark, copied (never typed again), above the disease name. No tagline (MAIN 8).\n"
        + '    const mark = document.querySelector(".site-header .wordmark"); if (mark) reg("brand").replaceChildren(mark.cloneNode(true));\n')
    # PRT3 (6 Dec): clean printing, exactly two pieces, one CSS block and the print handler
    # (tests/test_clean_print_is_the_only_change_prt3.py proves they are the only change).
    import test_clean_print_is_the_only_change_prt3 as prt3
    before = prt3.with_clean_print(before)
    # CHROME1: the header and footer, their CSS and the footer's script are the chrome, which tests/chrome.py checks
    # exactly (AG7b's Privacy link, SRCH1's box rules, FTR1's links group and FTR2's AI line are all in it). Both
    # sides are compared without it; the night view's own tags and script are still taken out by _strip_new_parts.
    assert chrome.without_chrome(_strip_new_parts(PAGE)) == chrome.without_chrome(before)


def test_the_day_corrections_page_is_the_old_page_apart_from_tags_button_and_script(site):
    now = site["html"]["/corrections"]
    # CL6: the night rules are index.html's own block (with its markers); _strip_new_parts removes it.
    now = re.sub(r'<script>\n\(function\(\)\{var d=document.*?</script>\n', "", now, flags=re.S)
    # CX1: the meta description is new (cleared under the sprint rule); set aside like the tags.
    now = re.sub(r'<meta name="description" content="[^"]*">\n', "", now, count=1)
    now = now.replace('<aside class="safety-band" data-nosnippet>', '<aside class="safety-band">')
    now = _strip_new_parts(now)
    # CHROME1: the header and footer and their CSS (AG7b, SRCH1, FTR1, FTR2 and any later change) are compared once, in
    # tests/test_chrome.py; here both sides are compared without them.
    now = chrome.without_chrome(now)
    # FOLD1 (MAIN 8): the hand list gains rows C-312 to C-377 after the recording was
    # made; the page shows each as a row. Those rows are set aside, nothing else.
    # CORR1 (MAIN 11): C-378 to C-386 are later rows, set aside the same way.
    # CORR6 (MAIN 13): C-425 (intrinsic factor on anaemia) is a later row too.
    # REMAP1 (MAIN 13, 13 Dec): C-430 and C-431 are the two samarium trial remaps.
    # DEUT2 (MAIN 13, 13 Dec): C-432 is deuruxolitinib phosphate's salt row.
    # OBS34 (MAIN 13, 13 Dec): C-433 is the Fowler syndrome trial drop, signed by Shreshth.
    # CORR8b (14 Dec): C-590 is imiglucerase on thrombocytopenia (different disease red box).
    # CORR8c (MAIN 13, 14 Dec): C-581..C-589 are the nine signed disease-tree cuts.
    fold1 = "|".join([f"C-{n}" for n in range(312, 387)] + ["C-425", "C-430", "C-431", "C-432", "C-433", "C-590"]
                     + [f"C-{n}" for n in range(581, 590)])
    now, rows = re.subn(r'<tr class="row"><td class="ident"><span class="cid">Correction (?:%s)</span>.*?</tr>\n?'
                        % fold1, "", now, flags=re.S)
    assert rows == 90
    # Ticket CORR3: source_overrides.json (98) and card_notes.json are rows too, with no permanent id (an
    # empty first cell). Set aside, nothing else. LBL1 wrote 2 notes; COMBO1 appended 10; COMBO2 appended 5 (17).
    # CORR4a appended 3 source-override rows (valsartan/CHF, atorvastatin/MI, ezetimibe/familial
    # hypercholesterolemia) and edited benzoyl peroxide/acne in place, so 98 + 3 = 101; COMBO2 left
    # 17 notes and CORR4a removed salmeterol-on-COPD, so 101 + 16 = 117.
    # CORR4c appended 3 source-override rows (omeprazole/duodenal ulcer, omeprazole/gastric ulcer,
    # diphenhydramine/motion sickness), so 117 + 3 = 120.
    # CORR6 appended 7 source-override rows (iron dextran/anaemia, diphenhydramine on dizziness, nausea and
    # vomiting, ramipril/coronary artery disorder, aspirin/myalgia, loratadine/perennial allergic rhinitis),
    # so 120 + 7 = 127.
    # CORR8b appended 2 diagnostic card notes (mannitol and methacholine on asthma; signed Shreshth 2026-12-14), so 127 + 2 = 129.
    now, rows = re.subn(r'<tr class="row"><td class="ident"></td>.*?</tr>\n?', "", now, flags=re.S)
    assert rows == 129
    # CL6: the recording stays as it was (links in --teal, AA fail). The day sheet now links in
    # --teal-text; the same two changes are made to the recording as it is loaded.
    before = (FIX / "corrections_before.html").read_text(encoding="utf-8")
    before = before.replace(":root{--cream:#F5F0E8;--navy:#101F31;--teal:#429D9A;--gold",
                            ":root{--cream:#F5F0E8;--navy:#101F31;--teal:#429D9A;--teal-text:#2F7778;--gold", 1)
    before = before.replace("a{color:var(--teal);text-underline-offset:3px}",
                            "a{color:var(--teal-text);text-underline-offset:3px}", 1)
    # FOLD1 item 3: names.json writes "Human Coagulation Factor VIII" (the "Viii" slip)
    before = before.replace("Human Coagulation Factor Viii", "Human Coagulation Factor VIII")
    # CORRCSS1 (MAIN 13): Correction and Source columns keep whole words; Card takes the rest.
    corrcss1_old = ("table{width:100%;border-collapse:collapse;background:var(--paper);border:1px solid var(--line);border-radius:14px}\n"
                    "th,td{text-align:left;vertical-align:top;padding:10px 12px;border-bottom:1px solid var(--line);font-size:14px;overflow-wrap:anywhere}\n"
                    "th{font-size:12px;color:var(--muted);font-weight:700}\n"
                    "td.date{white-space:nowrap}")
    corrcss1_new = ("table{width:100%;table-layout:fixed;border-collapse:collapse;background:var(--paper);border:1px solid var(--line);border-radius:14px}\n"
                    "th,td{text-align:left;vertical-align:top;padding:10px 12px;border-bottom:1px solid var(--line);font-size:14px}\n"
                    "th{font-size:12px;color:var(--muted);font-weight:700}\n"
                    "th:first-child,td.ident{width:12em;overflow-wrap:normal;word-break:normal}\n"
                    "th:nth-child(2),td.date{width:7em}\n"
                    "th:nth-child(3),td.disease{width:9%}\n"
                    "th:nth-child(4),td.medicine{width:9%}\n"
                    "th:nth-child(5),td.shows{overflow-wrap:anywhere}\n"
                    "th:last-child,td.source{width:7.5em;white-space:nowrap;overflow-wrap:normal}\n"
                    "td.disease,td.medicine{overflow-wrap:anywhere}\n"
                    "td.date{white-space:nowrap}")
    assert corrcss1_old in before
    before = before.replace(corrcss1_old, corrcss1_new, 1)
    assert now == chrome.without_chrome(before)


# ---- in a real browser ----

@pytest.fixture(scope="module")
def contrast(site):
    return probe(site, "contrast", pages={k: v for k, v in KEYS.items()})


def test_the_dark_pages_really_are_dark_and_the_measurement_saw_every_page_type(contrast):
    for name in KEYS:
        if name != "disease":
            assert contrast["mode_" + name] != "rgb(245, 240, 232)", name
    seen = {}
    for r in contrast["runs"]:
        seen[r["screen"]] = seen.get(r["screen"], 0) + 1
    assert set(seen) >= {"home", "guide", "disease-approved", "disease-trials", "disease-clues", "diseases",
                         "letter", "search", "corrections", "not-found", "did-you-mean"}
    assert all(seen[s] > 3 for s in seen), seen
    assert contrast["mode_home"] == _rgb(NAVY)


@pytest.mark.parametrize("screen", ["home", "guide", "disease-approved", "disease-trials", "disease-clues",
                                    "diseases", "letter", "search", "corrections", "not-found", "did-you-mean"])
def test_dark_mode_every_visible_text_run_passes_wcag_aa(contrast, screen):
    failing = ["%s | %s.%s | %s on %s | %.2f needs %s%s" % (r["words"], r["tag"], r["cls"], r["text"], r["back"],
                                                        r["ratio"], r["needs"], " | IMAGE" if r["image"] else "")
               for r in contrast["runs"] if r["fails"] and r["screen"] == screen]
    assert not failing, "%d below the line:\n%s" % (len(failing), "\n".join(sorted(set(failing))))


def test_print_is_the_same_light_page_in_both_modes(site):
    out = probe(site, "print")
    for name, r in out.items():
        assert r["same"], (name, r["diff"])
        assert r["n"] > 5
        assert r["dark"] == r["light"], name
        assert "255, 255, 255" in r["light"] or "245, 240, 232" in r["light"], (name, r["light"])


def test_with_a_saved_night_choice_the_first_paint_is_already_dark(site):
    out = probe(site, "flash")
    for name, seen in out.items():
        assert seen.get("bodyInserted") == _rgb(NAVY), (name, seen)
        assert seen.get("firstPaint") in (None, _rgb(NAVY)), (name, seen)


def test_the_choice_is_kept_across_pages_and_a_tap_on_the_phones_own_mode_clears_it(site):
    out = probe(site, "keep")
    light = {k: v for k, v in out["light"]}
    assert light["start"]["attr"] == "light" and light["start"]["stored"] is None
    assert light["tap1"]["attr"] == "dark" and light["tap1"]["stored"] == "dark"
    assert light["tap1"]["bg"] == _rgb(NAVY) and light["tap1"]["label"] == "Switch to day view"
    assert light["corrections"]["attr"] == "dark" and light["diseases"]["attr"] == "dark"
    assert light["tap2"]["attr"] == "light" and light["tap2"]["stored"] is None   # cleared: same as the phone
    assert light["tap2"]["label"] == "Switch to night view"
    assert light["letter"]["attr"] == "light"
    assert light["phone changed"]["attr"] == "dark"                                # follows the phone again
    dark = {k: v for k, v in out["dark"]}
    assert dark["start"]["attr"] == "dark" and dark["start"]["label"] == "Switch to day view"
    assert dark["tap1"]["attr"] == "light" and dark["tap1"]["stored"] == "light"
    assert dark["corrections"]["attr"] == "light"
    assert dark["tap2"]["attr"] == "dark" and dark["tap2"]["stored"] is None
    assert dark["phone changed"]["attr"] == "light"


def test_scripts_off_there_is_no_button_and_the_phone_setting_applies(site):
    out = probe(site, "nojs")
    for phone, pages in out.items():
        for name, m in pages.items():
            assert m["btn"] is None or m["btn"]["shown"] is False, (phone, name)
            assert m["bg"] == (_rgb(NAVY) if phone == "dark" else m["bg"]), (phone, name)
            assert (m["bg"] == _rgb(NAVY)) == (phone == "dark"), (phone, name, m["bg"])


def test_storage_blocked_the_button_still_switches_that_page_and_the_default_stays_the_phone(site):
    out = probe(site, "blocked")
    for phone, log in out.items():
        log = {k: v for k, v in log}
        other = "dark" if phone == "light" else "light"
        assert log["start"]["attr"] == phone
        assert log["tap"]["attr"] == other and log["tap"]["bg"] == (_rgb(NAVY) if other == "dark" else log["start"]["bg"] if phone == "light" else log["tap"]["bg"])
        assert log["next page"]["attr"] == phone


def test_the_button_is_44_by_44_at_360_and_390_with_no_sideways_scroll(site):
    out = probe(site, "size")
    assert len(out) == 2 * 2 * len(KEYS)
    for key, m in out.items():
        assert m["shown"], key
        assert round(m["w"]) == 44 and round(m["h"]) == 44, (key, m)
        assert not m["over"], key
