"""Ticket TITLE1. A page title over 60 characters loses boilerplate it already has.

The count is Unicode code points of the decoded <title> text, and the site
suffix " | Moonlight" counts. No new words. The name is never cut: if it
alone is still over 60, the title stays. og:title reuses that same string.
The homepage, the trials page and medicine_page.py are not shortened.
"""

import html

from moonlight import disease_page, medicine_page, one_search, protein_page, trials_page

import title1_restore

LIMIT = 60
PAH = "Pulmonary arterial hypertension"
HPAH = "Heritable pulmonary arterial hypertension"
KEPT = "Pulmonary arterial hypertension associated with connective tissue disease"


def _row(name, **changes):
    row = {"id": "MONDO_0000001", "name": name, "level": disease_page.LISTED, "approved_main": 1,
           "approved_red": 0, "approved_no_regulator": 0, "approved_narrower": 0, "approved_wider": 0,
           "trials_tab": 0, "slug": "example"}
    row.update(changes)
    return row


def _old(name, *, listed=True, approved=1):
    if not listed:
        return f"{name} | Moonlight"
    stem = disease_page.W137 if approved >= 1 else disease_page.W205
    return stem.format(name=name) + " | Moonlight"


def _subsequence(short, full):
    at = 0
    for char in full:
        if at < len(short) and short[at] == char:
            at += 1
    return at == len(short)


def test_an_approved_disease_title_drops_boilerplate_until_it_fits():
    old = _old(PAH)
    title, _description = disease_page.title_and_description(_row(PAH))
    assert old == "Pulmonary arterial hypertension: approved medicines and trials | Moonlight"
    assert len(old) == 74 and len(title) == 51 and len(title) <= LIMIT
    assert title == "Pulmonary arterial hypertension: approved medicines"
    assert _subsequence(title, old)


def test_a_trials_only_disease_title_keeps_the_name_and_the_site_suffix():
    old = _old(HPAH, approved=0)
    title, _description = disease_page.title_and_description(_row(HPAH, approved_main=0, trials_tab=1))
    assert len(old) == 74 and len(title) == 53 and len(title) <= LIMIT
    assert title == "Heritable pulmonary arterial hypertension | Moonlight"
    assert _subsequence(title, old)


def test_a_title_of_60_or_fewer_is_unchanged():
    asthma = _old("Asthma")
    assert len(asthma) == 49
    assert disease_page.title_and_description(_row("Asthma"))[0] == asthma
    exact = "X" * 17
    # 17 + ": approved medicines and trials | Moonlight" (43) = 60
    assert len(_old(exact)) == LIMIT
    assert disease_page.title_and_description(_row(exact))[0] == _old(exact)


def test_a_name_over_60_keeps_the_old_title():
    assert len(KEPT) == 73
    old = _old(KEPT, listed=False)
    assert len(old) == 85
    title, description = disease_page.title_and_description(
        _row(KEPT, level="unlisted", approved_main=0))
    assert title == old and description is None and len(title) > LIMIT


def test_og_title_reuses_the_document_title():
    title, _description = disease_page.title_and_description(_row(PAH))
    head = disease_page._head(title, None, "https://moonlightclues.com/disease/x", "index")
    assert f"<title>{html.escape(title)}</title>" in head
    assert f'<meta property="og:title" content="{html.escape(title)}">' in head


def test_a_long_listed_protein_title_drops_the_site_suffix():
    symbol = "LINC02210-CRHR1"
    old = protein_page.W135.format(symbol=symbol) + " | Moonlight"
    title = protein_page.title_of({"symbol": symbol, "level": protein_page.LISTED})
    assert len(old) == 66 and len(title) == 54 and len(title) <= LIMIT
    assert title == "LINC02210-CRHR1 protein: linked diseases and medicines"
    assert protein_page.title_of({"symbol": "NR3C1", "level": protein_page.LISTED}) == (
        "NR3C1 protein: linked diseases and medicines | Moonlight")


def test_a_protein_with_no_symbol_drops_the_site_suffix_from_its_gone_line():
    line = protein_page.W_OT2_GONE.format(release="26.12")
    old = f"{line} | Moonlight"
    page = protein_page.gone_page("", "", "26.12")
    assert len(old) == 70 and len(line) == 58
    assert f"<title>{html.escape(line)}</title>" in page
    assert f"<title>{html.escape(old)}</title>" not in page


def test_a_long_search_drops_boilerplate_and_a_query_over_60_stays():
    short = one_search.answer_page  # the title is built inside answer_page
    assert short  # the function is what draws /search

    def title_for(query, stem):
        return one_search.page_title(stem, query)

    kept = title_for("insulin", one_search.H14.format(q="insulin").rstrip("."))
    assert kept == "Pages matching “insulin” | Moonlight" and len(kept) == 36
    medium = "x" * 35
    dropped = title_for(medium, one_search.H14.format(q=medium).rstrip("."))
    assert dropped == f"Pages matching “{medium}”" and len(dropped) == 52
    longer = "x" * 44
    quoted = title_for(longer, one_search.H14.format(q=longer).rstrip("."))
    assert quoted == f"“{longer}” | Moonlight" and len(quoted) == 58
    too_long = "x" * 59
    full = f"Pages matching “{too_long}” | Moonlight"
    assert len(full) == 88
    assert title_for(too_long, one_search.H14.format(q=too_long).rstrip(".")) == full


def test_the_trials_landing_title_stays_over_60():
    head = trials_page._head(trials_page.LANDING_TITLE, "index", trials_page.DESCRIPTION)
    title = "Clinical trials recruiting by disease and country | Moonlight"
    assert len(title) == 61
    assert f"<title>{title}</title>" in head


def test_a_long_medicine_title_stays_because_medicine_pages_are_not_this_ticket():
    name = "Acetylsalicylic acid"
    row = medicine_page.row_for_tests(
        name=name,
        diseases={"approved": [{"disease_id": "MONDO_1", "disease_slug": "asthma", "disease_name": "asthma"}]})
    title, _description = medicine_page.title_and_description(row)
    assert title == "Acetylsalicylic acid: approvals, trials and proteins | Moonlight"
    assert len(title) > LIMIT


def test_putting_the_old_title_back_restores_a_pinned_disease_page():
    old = _old(PAH)
    new = "Pulmonary arterial hypertension: approved medicines"
    page = (
        f"<title>{html.escape(new)}</title>"
        f'<meta property="og:title" content="{html.escape(new)}">'
        f'<h1 id="disease-title">{html.escape(PAH)}</h1>'
        '<a class="tab on" id="tab-approved" data-tab="approved" href="?tab=approved#tabs">'
        '<span class="tab-name">Approved</span> '
        '<span class="tab-count" data-part="count">(11)</span></a>'
    )
    restored = title1_restore.restore(page)
    assert f"<title>{html.escape(old)}</title>" in restored
    assert f'<meta property="og:title" content="{html.escape(old)}">' in restored
    assert title1_restore.restore(restored) == restored


def test_the_homepage_title_strings_are_unchanged():
    from moonlight import home_page
    assert home_page.H13 == "Moonlight: look up a disease, a medicine or a protein"
    assert home_page.H13_NO_PROTEINS == "Moonlight: look up a disease or a medicine"
    assert len(home_page.H13) == 53 and len(home_page.H13_NO_PROTEINS) == 42
