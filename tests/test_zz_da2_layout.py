"""Ticket DA2 (MAIN 12). Layout fixes from the DA1 visual audit. No new public words.

Each fault is a CSS or HTML check of the page module. The homepage, the header and the footer
are not touched. DA1-12 (protein shape frame) is left alone.
"""

import pathlib
import re
import sys

from moonlight import add_page, disease_page, medicine_page, trials_page, what_changed

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import da2_restore  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOME = (ROOT / "web" / "index.html").read_text(encoding="utf-8")


def test_da1_01_trials_country_label_has_a_5px_gap_above_it():
    assert ".t-chips{margin-bottom:5px}" in trials_page.CSS
    assert trials_page.DA2_CSS in trials_page.CSS


def test_da1_02_add_address_does_not_break_inside_a_word():
    url = "https://mcp.moonlightclues.com/mcp"
    html = add_page._breakable_address(url)
    assert "<wbr>" in html
    assert "com<" in html or html.endswith("mcp")
    assert "c<wbr>om" not in html
    assert re.sub(r"<[^>]+>", "", html) == url
    assert "overflow-wrap:break-word" in add_page.EXTRA_CSS
    assert "word-break:normal" in add_page.EXTRA_CSS


def test_da1_03_add_column_matches_the_header_at_1024():
    assert '@media(min-width:1024px){body[data-page="add"] main.wrap{max-width:760px}}' in add_page.EXTRA_CSS
    assert "@media(min-width:1024px){.site-header .wrap,.safety-inner,.site-footer .wrap{max-width:760px}}" in HOME


def test_da1_04_changes_entries_have_at_least_8px_between_them():
    assert "margin:0 0 8px" in what_changed.DA2_CSS
    assert "body[data-page=changes]" in what_changed.DA2_CSS
    assert what_changed.DA2_CSS in disease_page.DA2_CSS


def test_da1_05_medicine_last_crumb_ellipsis_at_760():
    assert "text-overflow:ellipsis" in medicine_page.DA2_CSS
    assert 'body[data-kind="medicine"] .crumbs' in medicine_page.DA2_CSS
    assert medicine_page.DA2_CSS in medicine_page.MED_CSS


def test_da1_06_and_07_tap_targets_are_44px_by_padding_not_bigger_text():
    assert "min-height:44px" in disease_page.DA2_LINK_CSS
    assert "min-width:44px" in disease_page.DA2_LINK_CSS
    assert "margin:-8px 0" in disease_page.DA2_LINK_CSS
    assert "font-size" not in disease_page.DA2_LINK_CSS
    assert "min-height:44px" in disease_page.DA2_PROTEIN_LINK_CSS
    assert "font-size" not in disease_page.DA2_PROTEIN_LINK_CSS
    assert "min-height:44px" in medicine_page.DA2_CSS
    assert "#first-year a{min-width:44px" in medicine_page.DA2_CSS
    assert disease_page.DA2_LINK_CSS in disease_page.LINK_CSS
    assert disease_page.DA2_PROTEIN_LINK_CSS in disease_page.PROTEIN_LINK_CSS


def test_da1_08_pathway_arrow_stays_with_the_word_after_it():
    html = disease_page._path(
        {"medicine": "Irinotecan", "proteins": [{"symbol": "TOP1"}]},
        "Pancreatic ductal adenocarcinoma",
    )
    assert html.count("path-keep") == 2
    assert re.search(
        r'<span class="path-keep"><span class="path-arrow"[^>]*>→</span>'
        r'<span class="path-node protein-node">TOP1</span></span>',
        html,
    )
    assert re.search(
        r'<span class="path-keep"><span class="path-arrow"[^>]*>→</span>'
        r'<span class="path-node">Pancreatic ductal adenocarcinoma</span></span>',
        html,
    )
    assert ".path-keep{display:inline-flex" in disease_page.DA2_CSS
    assert "path-keep" in disease_page.DA2_SCRIPT


def test_da1_09_day_pathway_arrow_uses_the_existing_darker_teal():
    assert ".path-arrow{color:var(--teal-text)}" in disease_page.DA2_CSS
    assert ".path-arrow{color:var(--teal);" in HOME
    assert "--teal-text:#2F7778" in HOME
    assert "--teal:#429D9A" in HOME


def test_da1_10_direction_pills_drop_border_and_fill_and_keep_the_tooltip():
    assert ".direction{border:none;background:none;border-radius:0}" in disease_page.DA2_CSS
    assert 'title="The medicine turns this protein down"' in HOME
    assert 'title="The medicine turns this protein up"' in HOME


def test_da1_11_uniprot_id_sits_under_full_name_before_buttons_at_desktop_only():
    assert "@media(min-width:541px)" in disease_page.DA2_CSS
    assert "#uniprot-id{order:-2}" in disease_page.DA2_CSS
    assert "#page-actions{order:-1}" in disease_page.DA2_CSS
    assert ".prot-head{order:-3}" in disease_page.DA2_CSS
    assert 'body[data-kind="protein"]' in disease_page.DA2_CSS
    assert "@media(max-width:540px)" not in disease_page.DA2_CSS


def test_da1_12_protein_shape_frame_is_untouched():
    assert ".ps{" not in disease_page.DA2_CSS
    assert "protein_shape" not in disease_page.DA2_CSS


def test_homepage_header_and_footer_are_untouched():
    assert "Ticket DA2" not in HOME
    assert "path-keep" not in HOME
    assert ".path-arrow{color:var(--teal);" in HOME
    assert ".direction{display:inline-flex;align-items:center;gap:5px;border:1px solid #C8CFD6;background:var(--neutral-bg)" in HOME


def test_no_new_public_words_in_the_da2_blocks():
    blobs = (
        disease_page.DA2_CSS + disease_page.DA2_LINK_CSS + disease_page.DA2_PROTEIN_LINK_CSS
        + medicine_page.DA2_CSS + add_page.DA2_CSS
        + what_changed.DA2_CSS + trials_page.DA2_CSS
    )
    assert "UniProt" not in blobs
    assert "Country" not in blobs
    assert "Copy" not in blobs


def test_da2_restore_takes_the_layout_pieces_out():
    page = (
        "<style>" + disease_page.DA2_CSS + "</style>"
        '<span class="path-keep"><span class="path-arrow">→</span>'
        '<span class="path-node">TOP1</span></span>'
        + disease_page.DA2_SCRIPT
    )
    back = da2_restore.restore(page)
    assert disease_page.DA2_CSS not in back
    assert "path-keep" not in back
    assert disease_page.DA2_SCRIPT not in back
    assert '<span class="path-arrow">→</span><span class="path-node">TOP1</span>' in back
    assert da2_restore.restore(back) == back
    assert da2_restore.restore("<p>Nothing here</p>") == "<p>Nothing here</p>"
