"""Ticket LINK1. An internal link uses the destination's clean address, and never
a page the site marks noindex.

A same-page tab control (?tab=approved#tabs and the same for the other tabs) is
how the page opens that tab with scripts off. It is not a link to another page,
and this ticket leaves it. A cross-page href is one whose path starts with /.
"""

import re

import pytest

import test_medicine_pages_med3 as med3
from moonlight import disease_page, medicine_page, trials_page

built, site = med3.built, med3.site  # the 18-disease proof site, medicine pages on

pytestmark = med3.helper.MARKS

# Pages a reader opens. Fonts, the homepage and the header's guide query are not these.
_PAGE = re.compile(
    r"^/(?:disease|medicine|protein|diseases|medicines|proteins|corrections|privacy|guide|trials|search)(?:/|$)"
    r"|^/changes\.xml$|^/(?:disease|medicine)/[^/]+/changes\.xml$"
)
_HREF = re.compile(r'href="([^"]*)"')
_CROSS_TAB = re.compile(r'href="(/[^"]*\?[^"]*\btab=)')
_R_TRIALS = re.compile(r'<a class="r-trials" href="(/trials/[^"]+)"([^>]*)>', re.I)


def _entry(level, slug="asthma", name="asthma", disease_id="MONDO_0004979"):
    return {"disease_id": disease_id, "disease_slug": slug, "disease_name": name,
            "disease_level": level,
            "card": {"trial_phase": "Phase 2", "study_total": 3, "reports": 2,
                     "source": "https://example.org/" + slug}}


def _body(page: str) -> str:
    """The page without the shared header and footer (those are not this ticket)."""
    page = re.sub(r"(?is)<header\b.*?</header>", " ", page)
    page = re.sub(r"(?is)<footer\b.*?</footer>", " ", page)
    return page


def _anchor_has_nofollow(body: str, href: str) -> bool:
    quoted = re.escape(href)
    for tag in re.findall(rf"<a\b[^>]*\bhref=\"{quoted}\"[^>]*>", body, re.I):
        if re.search(r'\brel="[^"]*nofollow', tag, re.I):
            return True
    return False


def _noindex(response) -> bool:
    """A page the site serves and marks noindex. A missing address (the proof site has no disease
    index mounted, so /diseases/a is the small 404) is not one of those pages."""
    if response.status_code != 200:
        return False
    robots = response.headers.get("x-robots-tag", "")
    if "noindex" in robots.casefold():
        return True
    return 'content="noindex' in response.text.casefold()


def test_a_listed_disease_is_linked_at_its_clean_address():
    row = _entry("listed")
    trial = medicine_page._trial_row(row)
    card = medicine_page.disease_card(row)
    assert 'href="/disease/asthma"' in trial and "?tab=" not in trial
    assert 'href="/disease/asthma"' in card and "?tab=" not in card


def test_an_unlisted_disease_is_named_without_a_link():
    row = _entry("unlisted")
    trial = medicine_page._trial_row(row)
    card = medicine_page.disease_card(row)
    assert "Asthma" in trial and "Asthma" in card
    assert 'href="/disease/' not in trial and 'href="/disease/' not in card


def test_a_new_clue_for_an_unlisted_disease_keeps_the_name_and_drops_the_address():
    clues = [
        {"disease_id": "MONDO_1", "disease_slug": "asthma", "disease_name": "asthma",
         "disease_level": "listed", "proteins": [{"symbol": "IL6", "direction": "up"}]},
        {"disease_id": "MONDO_2", "disease_slug": "wide", "disease_name": "wide group",
         "disease_level": "unlisted", "proteins": [{"symbol": "IL6", "direction": "down"}]},
        {"disease_id": "MONDO_3", "disease_slug": "kept", "disease_name": "kept",
         "proteins": [{"symbol": "IL6", "direction": "unknown"}]},
    ]
    answer = medicine_page.clues_answer(medicine_page.row_for_tests(clues=clues))
    by_slug = {row["slug"]: row["disease"] for row in answer["rows"]}
    assert by_slug["asthma"] == "Asthma"
    assert by_slug["kept"] == "Kept"
    assert "" in by_slug and by_slug[""] == "Wide group"
    assert set(answer["rows"][0]) == {"disease", "slug", "proteins"}


def test_the_page_script_does_not_build_a_cross_page_tab_address():
    page = medicine_page.render(medicine_page.row_for_tests(), {"release": "26.09"})
    assert 'row.slug)+"?tab=' not in page
    assert 'href="?tab=approved#tabs"' in page  # the same-page tab control stays


def test_indexable_pages_use_clean_addresses_and_skip_noindex_pages(site, built):
    """Every disease page and every full medicine page of the proof site."""
    diseases = [slug for _i, slug in med3.helper.proof_slugs()]
    medicines = list(med3.page_slugs(built, "full").values())
    assert len(diseases) >= 18 and medicines
    pages = [f"/disease/{slug}" for slug in diseases] + [f"/medicine/{slug}" for slug in medicines]
    tab_hits = []
    noindex_hits = []
    checked = {}
    # Only pages a search engine may list. A noindex medicine page still names its own changes
    # feed, and that feed is noindex with it (ticket CHG1). This ticket does not take that link off.
    for address in pages:
        response = site.get(address)
        if _noindex(response):
            continue
        body = _body(response.text)
        for href in _HREF.findall(body):
            if _CROSS_TAB.search(f'href="{href}"'):
                tab_hits.append((address, href))
        for href in _HREF.findall(body):
            path = href.split("#", 1)[0]
            if not _PAGE.match(path.split("?", 1)[0]):
                continue
            if path not in checked:
                checked[path] = _noindex(site.get(path))
            if checked[path] and not _anchor_has_nofollow(body, href):
                noindex_hits.append((address, href))
    assert not tab_hits, f"{len(tab_hits)} cross-page ?tab= links, e.g. {tab_hits[:8]}"
    assert not noindex_hits, f"{len(noindex_hits)} links to a noindex page, e.g. {noindex_hits[:8]}"


def test_no_disease_page_links_a_noindex_trials_page(built, monkeypatch):
    monkeypatch.setenv(trials_page.SETTING, "1")
    trials_page.forget()
    client = med3._client(built, monkeypatch, on=True)
    for _disease_id, slug in med3.helper.proof_slugs():
        row = disease_page.Pages.open(built["pages"]).by_slug(slug)
        if disease_page.serves_noindex(row):
            continue
        page = client.get(f"/disease/{slug}").text
        for href, attrs in _R_TRIALS.findall(page):
            assert _noindex(client.get(href.split("?", 1)[0])), (slug, href)
            assert 'rel="nofollow"' in attrs or "nofollow" in attrs, (slug, href, attrs)


def test_a_noindex_medicine_is_not_among_the_links_a_disease_page_is_given(site, built):
    medicines = medicine_page.Medicines.open(built["medicines"])
    indexable = set(medicines.indexable_links().values())
    every_page = set(medicines.links().values())
    assert indexable < every_page or indexable == every_page
    # The proof build has medicines with a page that the site marks noindex (trials only, or withdrawn).
    assert every_page - indexable, "the proof site has no noindex medicine page to leave unlinked"
    for disease_id, slug in med3.helper.proof_slugs():
        page = site.get(f"/disease/{slug}").text
        linked = set(re.findall(r'href="/medicine/([^"#?]+)"', page))
        names = site.get(f"/api/medicine-links?disease_id={disease_id}").json()["names"]
        linked |= set(names.values())
        assert not linked - indexable, (slug, sorted(linked - indexable))
        row = disease_page.Pages.open(built["pages"]).by_slug(slug)
        if not disease_page.serves_noindex(row):
            assert _noindex(site.get(f"/disease/{slug}")) is False
