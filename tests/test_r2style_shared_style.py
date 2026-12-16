"""Ticket R2-STYLE (MAIN 14). One shared style for the disease, medicine and protein pages.

1. One style each for disease rows, direction labels, fold buttons, section intros and notes, on all three pages
   (moonlight/r2_style.py's CSS, loaded last). What each page lists does not change.
2. One shared "Show {k} more" list: 10 rows at a time, the new rows joining the same list. It works with scripts
   off (nested <details>). It replaces "Show more" and "Show all {n}" on the lists. Word L2: "Pending V2.0".
3. Print, Share and New search appear once, under the summary.
4. The live header and the red boxed-warning style stay exactly as they are.

No network. Made-up rows drawn by the page code itself, and the small site PP-2's tests build (disease, medicine,
protein pages through the app). The browser checks (widths, night, fonts) are in the ticket's report.
"""

import hashlib
import json
import pathlib
import re

from moonlight import disease_page, medicine_page, protein_page, r2_style, site_chrome

import test_protein_pages_pp2 as pp2
from test_medicine_pages_med3 import RECORD, _entry, _row, element, text_of
from test_protein_pages_pp2 import built  # noqa: F401  (the small site: disease, medicine, protein)

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORDS = ROOT / "moonlight" / "words.json"
HOME = ROOT / "web" / "index.html"


def _summaries(fragment):
    return [text_of(s) for s in re.findall(r"(?s)<summary[^>]*>(.*?)</summary>", fragment)]


def _trial(n):
    return _entry(f"MONDO_9{n:03d}", f"t{n:03d}", f"trial disease {n:03d}", trial_phase="Phase 2", study_total=1)


# ------------------------------------------------------------------ 2. the step list

def test_the_step_list_shows_10_then_10_more_then_the_rest_all_with_scripts_off():
    rows = [f"<li>{n}</li>" for n in range(10, 35)]  # the 25 rows after the first 10
    html = r2_style.more_steps("x-rows", rows, "ul", "trows", rest_id="x-rest")
    assert _summaries(html) == ["Show 10 more", "Show 10 more", "Show 5 more"]
    assert html.startswith('<details class="r2-more" id="x-rest" data-list="x-rows">')
    assert html.count("<details") == 3 and "<script" not in html  # each step opens with scripts off
    # Each step holds its own rows, in order, inside the step before it.
    assert re.findall(r"<li>(\d+)</li>", html) == [str(n) for n in range(10, 35)]
    second = [m.start() for m in re.finditer("<summary", html)][1]
    assert html.index("<li>19</li>") < second < html.index("<li>20</li>")
    assert r2_style.more_steps("x-rows", [], "ul", "trows") == ""


def test_the_word_is_show_k_more_pending_v2_with_log_l2():
    assert r2_style.SHOW_K_MORE == "Show {k} more"
    assert r2_style.STEP == 10
    rows = {r["key"]: r for r in json.loads(WORDS.read_text(encoding="utf-8"))}
    row = rows["r2_style.SHOW_K_MORE"]
    assert row["text"] == "Show {k} more" and row["signed_by"] == "Pending V2.0" and row["log"] == "L2"
    assert row["file"] == "moonlight/r2_style.py" and row["signed_on"] >= "2026-12-15"
    # The two words it replaces on the lists are gone from them.
    assert "disease_page.W111" not in rows  # "Show more proteins"


def test_the_script_moves_the_new_rows_into_the_same_list_and_focuses_the_first():
    script = r2_style.script()
    assert "data-list" in script and "appendChild" in script and ".focus()" in script
    assert "fetch(" not in script and "http" not in script


def test_a_medicine_page_lists_step_by_10_in_trials_approved_and_proteins():
    trials = [_trial(n) for n in range(25)]
    approved = [_entry(f"MONDO_{n:04d}", f"a{n:03d}", f"approved disease {n:03d}") for n in range(13)]
    page = medicine_page.render(_row(approved=approved, trials=trials), RECORD)
    first = element(page, "trials-rows")
    assert first.count('<li class="trow"') == 10
    rest = element(page, "trials-rest")
    assert _summaries(rest) == ["Show 10 more", "Show 5 more"] and rest.count('<li class="trow"') == 15
    assert 'data-list="trials-rows"' in rest
    approved_rest = element(page, "approved-rest")
    assert _summaries(approved_rest) == ["Show 3 more"]
    assert element(page, "approved-cards").count('<article class="card"') == 10
    # Every row is still in the page: what it lists does not change.
    assert page.count('<li class="trow"') == 25 and page.count('<article class="card"') == 13
    body = page[page.index("<body"):]
    assert "Show all" not in body.split("<script", 1)[0]
    assert "showAll" not in medicine_page.page_script(_row())  # the New clues rows step too
    assert '"step": 10' in medicine_page.page_script(_row()) or '"step":10' in medicine_page.page_script(_row())


def test_a_protein_page_lists_step_by_10():
    row = {"id": "ENSG1", "symbol": "ABC1", "name": "a protein", "level": "listed"}
    main = [{"id": f"MONDO_{n:04d}", "slug": f"d{n:03d}", "name": f"disease {n:03d}", "rank": n} for n in range(23)]
    section = protein_page.diseases_section(row, main, [], pages=None)
    assert element(section, "disease-rows").count('<li class="trow"') == 10
    rest = element(section, "diseases-rest")
    assert _summaries(rest) == ["Show 10 more", "Show 3 more"]
    assert ">Show more<" not in section
    assert "showAll" not in protein_page.page_script(row)


def test_a_disease_page_shows_10_proteins_then_steps():
    proteins = [{"id": f"ENSG{n:011d}", "symbol": f"P{n}", "name": f"protein {n}"} for n in range(25)]
    section = disease_page._proteins({"proteins": proteins, "proteins_total": 1234})
    assert "Showing 10 of 1,234." in text_of(section)
    assert _summaries(section) == ["Show 10 more", "Show 5 more"]
    assert "Show more proteins" not in section and 'class="more-proteins"' not in section


def test_the_trial_boxes_and_recruiting_now_wait_for_the_frozen_page():
    """web/index.html draws a disease page's trial boxes and Recruiting now again, and it is frozen (GUARD1:
    only Shreshth's exact words unfreeze it). Until then those lists keep 20 and "Show all {n}", on the server
    as in the script, so the page does not change under the reader when the script runs."""
    cards = [f'<article class="card">{n}</article>' for n in range(23)]
    box = disease_page._trial_box("more-trials-box", "Title", cards, "more-trials-count")
    assert element(box, "more-trials-cards").count('<article class="card"') == 23
    assert '<button type="button" id="more-trials-show-all" class="show-all">Show all 23</button>' in box
    assert 'class="r2-more"' not in box
    import test_frozen_files
    digest = hashlib.sha256(HOME.read_bytes()).hexdigest()
    assert digest == test_frozen_files.FROZEN["web/index.html"]


# ------------------------------------------------------------------ 1. one style on three pages

def test_the_shared_css_is_loaded_last_on_all_three_pages(built, monkeypatch):
    client = pp2._client(built, monkeypatch)
    try:
        for address in ("/disease/pulmonary-arterial-hypertension", "/medicine/sildenafil", "/protein/nr3c1"):
            page = client.get(address).text
            style = page[page.index("<style>"):page.index("</style>")]
            assert style.count(r2_style.CSS) == 1, address
            assert style.rstrip().endswith(r2_style.CSS.rstrip()), address
            assert page.count(r2_style.script()) == 1, address
    finally:
        pp2.ot_copy.forget()
        pp2.api.forget_answers()


def test_one_rule_each_for_rows_directions_folds_intros_and_notes():
    css = r2_style.CSS
    for part in (".trow", ".mrow", ".crow",                                 # disease rows (and medicine rows)
                 ".direction",                                              # direction labels
                 "details.wider-box>summary", "details.machine>summary",    # fold buttons
                 ".r2-more-btn",                                            # the step button
                 ".tab-words", ".section-desc", ".doctor-line",             # section intros
                 ".how", ".ending"):                                        # notes
        assert part in css, part
    # Up, down and mixed are one pill; Unknown (no arrow) is plain words.
    assert ".direction:not(:has(svg))" in css


def test_the_header_and_the_red_boxed_warning_are_not_touched():
    css = r2_style.CSS
    for untouched in ("boxed-warning", "bw-", "site-header", "safety", "wordmark", "--warn"):
        assert untouched not in css, untouched
    # The boxed warning's own rules are where they were, byte for byte.
    assert ("#found>#boxed-warning.proof-note{line-height:normal;padding:6px 10px;border:2px solid var(--bw-border);"
            "border-left:5px solid var(--warn)}") in medicine_page.MED_CSS
    assert 'class="proof-note" id="boxed-warning"' in medicine_page.boxed_warning_html(
        _row(boxed_warning_source="https://dailymed.nlm.nih.gov/x"))
    assert "r2" not in site_chrome.__dict__.get("CSS", "")


# ------------------------------------------------------------------ 3. Print, Share, New search once

def _actions(page):
    return re.findall(r'<div class="page-actions\b[^"]*"[^>]*>', page)


def test_print_share_and_new_search_appear_once_under_the_summary(built, monkeypatch):
    client = pp2._client(built, monkeypatch)
    try:
        for address, summary_end, next_part in (
                ("/disease/pulmonary-arterial-hypertension", 'class="muted under-name"', 'id="tiles"'),
                ("/medicine/sildenafil", 'id="first-line"', 'id="tabs"'),  # R2-MEDICINE: the tiles are the tabs
                ("/protein/nr3c1", 'id="protein-lede"', 'id="how-we-know"')):
            page = client.get(address).text
            body = page[page.index("<body"):page.index('<footer')]
            assert len(_actions(body)) == 1, address
            for words in (disease_page.PRINT, disease_page.SHARE, disease_page.NEW_SEARCH):
                assert body.count(f">{words}<") == 1, (address, words)
            row = body.index('<div class="page-actions')
            assert body.index(summary_end) < row < body.index(next_part), address
    finally:
        pp2.ot_copy.forget()
        pp2.api.forget_answers()
