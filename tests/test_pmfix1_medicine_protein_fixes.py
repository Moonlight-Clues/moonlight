"""Ticket PMFIX1 (MAIN 14). Medicine and protein page fixes from AUDIT-PM1. No new words.

No network: made-up rows drawn by the page code itself. The browser checks (widths, night, fonts) are
in the ticket's report, not here.
"""

import re

from moonlight import disease_index, disease_page, medicine_page, protein_page, shape3d

RECORD = {"release": "26.12", "copy_built": "2026-12-10", "trials_checked": "2026-12-14"}


def _card(name="Chronic myeloid leukemia", disease_id="EFO_0000339", slug="chronic-myeloid-leukemia", **card):
    return {"disease_id": disease_id, "disease_name": name, "disease_slug": slug,
            "card": {"source": None, **card}}


def _medicine(**extra):
    return medicine_page.row_for_tests(
        name="Imatinib", slug="imatinib",
        diseases={"approved": [_card()], "trials": []},
        extra={"boxed_warning_source": "https://dailymed.nlm.nih.gov/dailymed/x", **extra})


def _page(row, **given):
    return medicine_page.render(row, RECORD, **given)


# ----------------------------------------------------------------- R04

def test_r04_the_boxed_warning_sits_under_the_name_and_summary_above_chemical_codes(monkeypatch):
    # R2-MEDICINE: Chemical codes moved below the tabs (a closed fold), and the warning stays directly under the
    # name and summary, now above Print, Share and New search.
    monkeypatch.setattr(medicine_page, "chem_fold", lambda row: '<section id="chem-codes">codes</section>')
    page = _page(_medicine())
    head_end = page.index('id="first-line"')
    warning = page.index('id="boxed-warning"')
    actions = page.index('class="page-actions top-actions"')
    tabs = page.index('id="tabs"')
    codes = page.index('id="chem-codes"')
    assert head_end < warning < actions < tabs < codes
    # Directly under the name and summary block: the summary closes and the note follows, nothing between.
    assert re.search(r'id="medicine-summary">.*?</div><p class="proof-note" id="boxed-warning"', page, re.S)
    assert page.count('id="boxed-warning"') == 1


def test_r04_no_warning_source_no_note():
    page = _page(_medicine(boxed_warning_source=None))
    assert 'id="boxed-warning"' not in page


# ----------------------------------------------------------------- R01

def test_r01_long_card_titles_wrap_inside_the_card():
    css = medicine_page.PMFIX1_CSS
    rule = re.search(r'\.card h3\[data-slot="disease-name"\],[^{]*\{([^}]*)\}', css)
    assert rule and "overflow-wrap:anywhere" in rule.group(1) and "min-width:0" in rule.group(1)
    assert '.card h3[data-slot="disease-name"] a{overflow-wrap:anywhere}' in css  # DA2's 44 px min width stays


# ----------------------------------------------------------------- R06

def test_r06_a_page_with_only_a_wider_group_opens_on_approved():
    wide = _card(name="Lung disorder", disease_id="EFO_0003818", slug="lung-disorder")
    row = medicine_page.row_for_tests(
        name="Doxa", slug="doxa", diseases={"approved": [wide], "trials": []},
        extra={"wide_groups": ["EFO_0003818"]})
    numbers = medicine_page.numbers_of(row)
    assert numbers["approved"] == 0 and numbers["wide"] == 1 and numbers["trials"] == 0
    page = _page(row)
    assert re.search(r'class="tab tile[^"]* on" id="tab-approved"', page)  # R2-MEDICINE: the tiles are the tabs
    assert 'id="panel-approved" aria-labelledby="tab-approved">' in page  # not hidden


def test_r06_zero_tiles_stay_visible_but_muted():
    row = medicine_page.row_for_tests(name="Doxa", slug="doxa", diseases={"approved": [], "trials": []})
    page = _page(row)
    # R2-MEDICINE: the tiles are the tabs (Approved, In trials, New clues), each with its count.
    tiles = re.findall(r'<a class="(tab tile[^"]*)"[^>]*><span class="tab-count" data-part="count">(\d+)</span>', page)
    assert len(tiles) == 3
    for cls, n in tiles:
        assert ("zero" in cls.split()) == (n == "0")
    assert ".tile.zero .num{color:var(--muted)}" in medicine_page.PMFIX1_CSS
    assert "a.tab.tile.zero .tab-count{color:var(--muted)}" in medicine_page.R2_MEDICINE_CSS


def _stub_pages(rows):
    class Pages:
        record = {}

        def _all(self, sql, args):
            return [{"id": i, "slug": s, "name": n} for i, s, n in rows if i in args]

        def by_slug(self, slug):
            return {"slug": slug, "level": "listed"} if slug != "no-page" else None
    return Pages()


def _protein(diseases=(), medicines=()):
    return {"id": "ENSG00000197386", "slug": "htt", "symbol": "HTT", "name": "huntingtin", "sentence": None,
            "level": "listed", "diseases": list(diseases), "medicines": list(medicines), "has_clues": False,
            "uniprot_id": None}


def test_r06_a_protein_with_no_medicine_opens_on_its_diseases(monkeypatch):
    monkeypatch.setattr(disease_page, "serves_noindex", lambda row: False)
    pages = _stub_pages([("MONDO_0007739", "huntington-disease", "Huntington disease")])
    page = protein_page.render(_protein(diseases=[("MONDO_0007739", 1, False)]), RECORD,
                               medicines=None, pages=pages)
    # Ticket R2-PROTEIN: the tiles are the tabs and the page opens on the first with content, the Diseases tab.
    assert re.search(r'<a class="tile ptab on" id="tab-diseases"', page)
    assert re.search(r'<section class="panel" id="medicines"[^>]* hidden>', page)
    assert 'class="ix-skip" href="#diseases"' in page


def test_r06_a_protein_with_medicines_keeps_its_order():
    page = protein_page.render(_protein(), RECORD, medicines=None, pages=None)
    # Both empty: the order is as it was, and the page opens on the first tab (R2-PROTEIN).
    assert page.index('id="medicines"') < page.index('id="diseases"')
    assert re.search(r'<a class="tile ptab zero on" id="tab-medicines"', page)


# ----------------------------------------------------------------- PF1

def test_pf1_a_disease_with_no_page_shares_one_line_plain_and_unlinked(monkeypatch):
    monkeypatch.setattr(disease_page, "serves_noindex", lambda row: False)
    pages = _stub_pages([])
    row = protein_page._disease_row({"id": "X_1", "slug": "no-page", "name": "Rare thing"}, pages)
    assert "<a " not in row
    assert re.fullmatch(r'<li class="trow" data-disease="X_1"><span class="plain"><svg.*</svg><span>Rare thing'
                        r'</span></span></li>', row)
    linked = protein_page._disease_row({"id": "X_2", "slug": "has-page", "name": "Has page"}, pages)
    assert '<a href="/disease/has-page">' in linked
    assert "#diseases .trow>.plain{display:inline-flex" in protein_page.PROTEIN_CSS
    assert "font-weight:400" in protein_page.PROTEIN_CSS.split("#diseases .trow>.plain{", 1)[1].split("}", 1)[0]


# ----------------------------------------------------------------- PF5, R23

def test_pf5_show_more_continues_inline_comma_separated_in_one_block():
    entries = [{"disease_id": f"D_{i}", "disease_name": f"Disease {i}", "disease_slug": f"d-{i}"} for i in range(9)]
    text = protein_page._disease_list(entries)  # R2-PROTEIN: plain text, no links
    assert text.count("<details") == 1 and "<a " not in text
    rest = text.split("<details", 1)[1]
    assert re.match(r' class="mfor-rest"><summary>[^<]+</summary><span class="mfor-more">, Disease 6', rest)
    css = protein_page.PROTEIN_CSS
    assert ".mrow details.mfor-rest{display:inline}" in css
    assert "min-height:44px" in css.split(".mrow details.mfor-rest>summary{", 1)[1].split("}", 1)[0]


def test_pf5_the_approved_line_is_not_a_paragraph_so_the_details_stays_inside_it():
    medicine = medicine_page.row_for_tests(
        name="Trastuzumab", slug="trastuzumab",
        diseases={"approved": [_card(name=f"Disease {i}", disease_id=f"D_{i}", slug=f"d-{i}") for i in range(9)],
                  "trials": []})
    row = protein_page._medicine_row({"row": medicine, "direction": "down"}, None, None)
    assert '<div class="mfor" data-part="approved">' in row
    assert '<p class="mfor"' not in row


# ----------------------------------------------------------------- R26

def test_r26_opened_rows_join_the_list_above_with_no_seam():
    css = medicine_page.MED_CSS + medicine_page.PMFIX1_CSS
    assert "details.show-rest[open]:has(>.trows,>.mrows,>.plist){margin-top:0}" in css
    assert ("details.show-rest[open]>.trows,details.show-rest[open]>.mrows,details.show-rest[open]>.plist"
            "{margin-top:0;border-top:0;") in css
    assert "details.show-rest[open]>.trows,details.show-rest[open]>.plist{margin-top:-5px}" in css  # overridden
    assert css.index("margin-top:-5px}") < css.index("details.show-rest[open]:has(")


# ----------------------------------------------------------------- R11, R15

def test_r11_the_warning_link_is_a_44px_box():
    rule = medicine_page.PMFIX1_CSS.split("#found>#boxed-warning.proof-note a{", 1)[1].split("}", 1)[0]
    assert "min-height:44px" in rule and "display:inline-flex" in rule


def test_r15_view_in_3d_is_44px_at_every_width():
    assert "@media(min-width:541px){.s3d-open{padding:7px 2px}}" in shape3d.CSS
    assert "@media(max-width:540px){.s3d-open{padding:7px 2px}}" in shape3d.CSS


# ----------------------------------------------------------------- R16

def test_r16_proteins_in_the_breadcrumb_links_to_the_index():
    crumbs = protein_page._crumbs("ERBB2")
    assert '<a href="/proteins">Proteins</a>' in crumbs


# ----------------------------------------------------------------- R29

def test_r29_medicine_and_protein_pages_have_the_index_skip_link_first():
    page = _page(_medicine())
    body = page.split('<body data-page="disease" data-kind="medicine">\n', 1)[1]
    assert body.startswith(f'<a class="ix-skip" href="#tabs">{disease_index.X14}</a>\n')
    assert 'id="tabs"' in page
    protein = protein_page.render(_protein(), RECORD, medicines=None, pages=None)
    body = protein.split('<body data-page="disease" data-kind="protein">\n', 1)[1]
    assert body.startswith(f'<a class="ix-skip" href="#medicines">{disease_index.X14}</a>\n')
    assert ".ix-skip:focus{top:8px}" in medicine_page.PMFIX1_CSS
    assert "@media print{.ix-skip{display:none!important}}" in medicine_page.PMFIX1_CSS
    # Both pages carry it; the guide, which shares MED_CSS, does not.
    assert medicine_page.PMFIX1_CSS in page and medicine_page.PMFIX1_CSS in protein
    assert "PMFIX1" not in medicine_page.MED_CSS


def test_r29_a_short_page_has_no_skip_link():
    row = medicine_page.row_for_tests(page=medicine_page.SHORT)
    assert 'class="ix-skip"' not in medicine_page.render(row, RECORD)
