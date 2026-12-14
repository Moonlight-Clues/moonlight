"""Ticket TRIALS1. The trials page, version 1: /trials, behind TRIALS_PAGE_ENABLED.

A small trials file, pages file and Open Targets copy are made in tests/trials1/helper.py in the real files'
shapes. Every expected number is worked out here from that file with plain SQL and JSON, not read from the page.
No network. The cases are the ticket's: multiple sclerosis in South Korea (the empty pair), a trial with no
phase, a list past 500 rows, a retired id, and the setting off.
"""

import html
import json
import pathlib
import re
import sqlite3
import sys
import zlib

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "trials1"))
import trials1_helper as helper  # noqa: E402  (tests/trials1/trials1_helper.py)

import chrome  # noqa: E402  (tests/chrome.py)
from moonlight import api, disease_page, home_page, one_search, trials, trials_page, version  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
ON = "TRIALS_PAGE_ENABLED"
HOME_V2 = "HOME_V2_ENABLED"
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
TODAY = __import__("datetime").date(2026, 12, 9)
FIXED_FINGERPRINT = "abcdef012345"
MS, BREAST, PAH, PAIN, EMPTY = helper.MS, helper.BREAST, helper.PAH, helper.PAIN, helper.EMPTY


# ---------------------------------------------------------------- the expected numbers, from the file itself
def _file_rows(path):
    """{nct: (status, countries, diseases, title, phases, start)} read straight from the file."""
    con = sqlite3.connect(path)
    zdict = con.execute("select zdict from meta").fetchone()[0]
    found = {}
    for nct, start, blob, countries in con.execute("select nct_id, start_date, study, countries from studies"):
        opened = zlib.decompressobj(zdict=zdict)
        study = json.loads(opened.decompress(blob) + opened.flush())["protocolSection"]
        found[nct] = {"status": study["statusModule"]["overallStatus"], "countries": json.loads(countries),
                      "title": study["identificationModule"]["briefTitle"], "start": start,
                      "phases": study["designModule"]["phases"], "diseases": set()}
    for disease, nct in con.execute("select disease_id, nct_id from study_diseases"):
        found[nct]["diseases"].add(disease)
    return found


@pytest.fixture
def made(tmp_path):
    file, pages = tmp_path / "trials.sqlite", tmp_path / "pages.sqlite"
    helper.write_trials(file)
    helper.write_pages(pages)
    return file, pages, _file_rows(file)


@pytest.fixture
def site(made, monkeypatch):
    file, pages, rows = made
    monkeypatch.setattr(version, "FINGERPRINT", FIXED_FINGERPRINT)
    monkeypatch.setattr(api, "_trials", trials.Trials.open(file))
    opened = disease_page.Pages.open(pages)
    monkeypatch.setattr(api, "_pages", opened)
    monkeypatch.setattr(api, "_old_search", one_search.Names.build(opened, None, None, ()))
    monkeypatch.setattr(api, "_today", lambda: TODAY)
    monkeypatch.delenv(HOME_V2, raising=False)
    monkeypatch.setenv(ON, "1")
    trials_page.forget()
    yield TestClient(api.app, follow_redirects=False), rows
    trials_page.forget()


def addr(disease, country="", page=1):
    """TRIALS1e: a disease's readable trials address, from the pages file's own slug and the country's name."""
    slug = helper.DISEASES[disease][0]
    out = "/trials/" + slug + ("/" + re.sub(r"[^a-z0-9]+", "-", country.lower()).strip("-") if country else "")
    return out + (f"?page={page}" if page > 1 else "")


def text_of(page):
    """The words of a page, tags out."""
    body = re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", body)).split())


def main_of(page):
    return re.search(r"<main\b.*?</main>", page, re.S).group(0)


def recruiting_of(rows, disease=None, country=None):
    return [n for n, r in rows.items() if r["status"] == "RECRUITING"
            and (disease is None or disease in r["diseases"]) and (country is None or country in r["countries"])]


def num(n):
    return f"{n:,}"


# ---------------------------------------------------------------- the setting
def test_setting_off_is_a_plain_404(site, monkeypatch):
    client, _ = site
    monkeypatch.delenv(ON)
    for address in ("/trials", addr(MS), addr(MS, "France"), "/trials?q=ms"):
        assert client.get(address).status_code == 404, address


def test_setting_off_changes_nothing_on_other_pages(site, monkeypatch):
    client, _ = site
    monkeypatch.delenv(ON)
    today_home = client.get("/").text
    assert "/trials" not in today_home and "Clinical trials ·" not in today_home
    assert today_home == chrome_free_home(monkeypatch)
    monkeypatch.setenv(HOME_V2, "1")
    assert "/trials" not in client.get("/").text


def chrome_free_home(monkeypatch):
    """The home page the way api.page draws it with every switch off, asked a second time with the same switches."""
    return TestClient(api.app, follow_redirects=False).get("/").text


def test_setting_off_the_home_page_is_the_file(site, monkeypatch):
    client, _ = site
    monkeypatch.delenv(ON)
    from moonlight import site_chrome
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    home = client.get("/").text
    assert "Clinical trials" not in home.split("<body", 1)[1].split("Or browse", 1)[0]
    assert home.count("id=\"home\"") == page.count("id=\"home\"")


def test_the_fingerprint_does_not_depend_on_the_setting(site, monkeypatch):
    """The build fingerprint hashes the files; the setting is read from the environment and is in no file."""
    client, _ = site
    monkeypatch.setattr(version, "FINGERPRINT", version.fingerprint())
    on = client.get("/trials").text
    monkeypatch.delenv(ON)
    assert version.fingerprint() == version.FINGERPRINT
    off = client.get("/api/version").json()["fingerprint"]
    assert off == version.FINGERPRINT
    assert f"Build {version.FINGERPRINT}" in on


def test_a_stale_file_is_no_page(site, monkeypatch):
    """Like the disease page's panel: a file checked more than 14 days ago is not shown as 'recruiting'."""
    client, _ = site
    monkeypatch.setattr(api, "_today", lambda: TODAY.replace(day=25))
    assert client.get("/trials").status_code == 404
    monkeypatch.setattr(api, "_trials", None)
    monkeypatch.setattr(api, "_today", lambda: TODAY)
    assert client.get("/trials").status_code == 404


# ---------------------------------------------------------------- the landing page
def test_landing_figures_are_computed_from_the_file(site):
    client, rows = site
    answer = client.get("/trials")
    assert answer.status_code == 200
    page = answer.text
    words = text_of(main_of(page))
    every = recruiting_of(rows)
    countries = {c for n in every for c in rows[n]["countries"]}
    us = len(recruiting_of(rows, country="United States"))
    assert f"{num(len(every))} clinical trials recruiting, across {len(countries)} countries." in words
    assert f"{num(us)} of them in the United States. Checked on 7 December 2026." in words
    assert "Which clinical trials are recruiting for your disease?" in words
    assert "Search a disease. See the trials recruiting, and where." in words
    assert "<h1" in page and page.count("<h1") == 1


def test_landing_has_the_steps_the_promise_and_the_gold_band(site):
    client, _ = site
    words = text_of(main_of(client.get("/trials").text))
    for line in ("Search your disease.", "See the trials recruiting.", "One tap to sites and contacts.",
                 "0 sponsored listings.", "No trial pays to be listed here or to be shown higher.",
                 "Search your disease. See who is recruiting."):
        assert line in words, line
    page = client.get("/trials").text
    assert re.search(r'<a [^>]*href="#trials-q"[^>]*>\s*Search trials', page)
    assert SAFETY in page


def test_landing_chips_are_the_top_diseases_with_counts(site):
    client, rows = site
    page = client.get("/trials").text
    chips = re.findall(
        r'<a class="t-chip" href="([^"]+)"(?: rel="nofollow")?><b>([^<]+)</b> <span class="t-n">([^<]+)</span></a>',
        page)
    counts = {d: len(recruiting_of(rows, d)) for d in helper.DISEASES
              if recruiting_of(rows, d) and d not in trials_page.CHIP_BROAD_GROUPS}  # TRIALS1b: Shreshth's choice, 10 Dec
    order = sorted(counts, key=lambda d: (-counts[d], d))
    assert [c[0] for c in chips] == [addr(d) for d in order]
    assert [c[1] for c in chips] == [disease_page.capital(helper.DISEASES[d][1]) for d in order]
    assert [c[2] for c in chips] == [num(counts[d]) for d in order]
    assert EMPTY not in "".join(c[0] for c in chips)  # a disease with no recruiting trial has no chip


def test_landing_country_list_is_all_countries_then_by_count(site):
    client, rows = site
    page = client.get("/trials").text
    options = re.findall(r'<option value="([^"]*)"[^>]*>([^<]*)</option>', page)
    every = recruiting_of(rows)
    counts = {}
    for n in every:
        for c in set(rows[n]["countries"]):
            counts[c] = counts.get(c, 0) + 1
    order = sorted(counts, key=lambda c: (-counts[c], c))
    assert options[0] == ("", f"All countries ({num(len(every))})")
    assert [(v, t) for v, t in options[1:]] == [(c, f"{c} ({num(counts[c])})") for c in order]
    assert 'name="country"' in page and 'class="t-select"' in page


def test_landing_works_with_scripts_off(site):
    """The box is a plain GET form to /trials; nothing the page needs comes from a script."""
    client, _ = site
    page = client.get("/trials").text
    form = re.search(r'<form[^>]*id="trials-form"[^>]*>', page).group(0)
    assert 'method="get"' in form and 'action="/trials"' in form
    assert re.search(r'<input[^>]*id="trials-q"[^>]*name="q"', page)
    assert "<button" in page and 'type="submit"' in page
    assert "fetch(" not in re.sub(r"<script.*?</script>", "", page, flags=re.S)


# ---------------------------------------------------------------- the disease box
def test_a_typed_name_lists_the_diseases_to_pick_with_their_counts(site):
    client, rows = site
    page = client.get("/trials?q=multiple+sclerosis").text
    row = re.search(r'<a class="t-match" href="([^"]+)"(?: rel="nofollow")?><span class="t-name">([^<]+)</span>'
                    r'<span class="t-n">([^<]+)</span></a>', page)
    assert row.group(1) == addr(MS)
    assert row.group(2) == "Multiple sclerosis"
    assert row.group(3) == f"{len(recruiting_of(rows, MS))} recruiting"


def test_matches_are_limited_to_diseases_with_a_recruiting_trial_and_most_first(site):
    client, rows = site
    assert 'class="t-match"' not in client.get("/trials?q=rare+thing").text  # a page, but no recruiting trial
    said = text_of(main_of(client.get("/trials?q=rare+thing").text))
    assert "No disease with a recruiting trial matches" in said
    page = client.get("/trials?q=pain").text
    found = re.findall(r'<span class="t-name">([^<]+)</span><span class="t-n">([\d,]+) recruiting</span>', page)
    assert [name for name, _ in found] == ["Pain", "Chronic pain"]  # most recruiting trials first
    assert [int(n) for _, n in found] == [len(recruiting_of(rows, PAIN)), len(recruiting_of(rows, helper.CHRONIC))]
    assert found[0][1] != found[1][1]


def test_the_picked_disease_is_in_the_box_with_a_clear_button(site):
    client, _ = site
    page = client.get(addr(MS)).text
    assert re.search(r'<span class="t-picked"[^>]*>Multiple sclerosis</span>', page)
    clear = re.search(r'<a class="t-clear" href="([^"]+)"[^>]*aria-label="Clear the disease"', page)
    assert clear and clear.group(1) == "/trials"
    page = client.get(addr(MS, "France")).text
    assert re.search(r'<a class="t-clear" href="/trials\?country=France"', page)


# ---------------------------------------------------------------- one disease
def test_one_disease_panel_and_list(site):
    client, rows = site
    page = client.get(addr(MS)).text
    words = text_of(main_of(page))
    every = recruiting_of(rows, MS)
    countries = {c for n in every for c in rows[n]["countries"]}
    assert re.search(r'<span class="r-number[^"]*"[^>]*>5</span>', page) and len(every) == 5
    assert (f"{len(every)} trials are recruiting in {len(countries)} countries. 1 more is by invitation only. "
            "Checked on 7 December 2026.") in words
    assert "Not every trial is listed. This is not advice to join one." in words
    shown = re.findall(r'<span class="t-nct">(NCT\d{8})</span>', page)
    in_list = {n for n, r in rows.items() if MS in r["diseases"] and r["status"] in ("RECRUITING", "ENROLLING_BY_INVITATION")}
    assert set(shown) == in_list and len(shown) == 6
    assert shown[-1] == [n for n in in_list if rows[n]["status"] == "ENROLLING_BY_INVITATION"][0]  # invitation last
    nots = [n for n, r in rows.items() if MS in r["diseases"] and r["status"] in ("NOT_YET_RECRUITING", "COMPLETED")]
    assert not any(n in page for n in nots)  # a trial that has not started recruiting is left out


def test_a_row_has_everything_the_ticket_asks(site):
    client, rows = site
    page = client.get(addr(MS)).text
    four = helper.nct(104)
    block = re.search(r'<li class="t-row">(?:(?!</li>).)*?%s.*?</li>' % four, page, re.S).group(0)
    words = text_of(block)
    assert "Phase 3 · Started 2026" in words
    assert "MS trial four" in words
    assert "Recruiting in Canada, France, Germany and 2 more" in words
    assert "Checked on 7 December 2026" in words
    assert "Sites and contacts on ClinicalTrials.gov" in words
    assert f'href="https://clinicaltrials.gov/study/{four}#contacts-and-locations"' in block
    assert re.search(r'<a class="t-chip t-disease" href="/disease/multiple-sclerosis[^"]*"[^>]*><span>Disease</span>'
                     r'<b>Multiple sclerosis</b>', block)
    assert "Medicine" not in words  # no Open Targets report names this trial: no medicine chip
    three = text_of(re.search(r'<li class="t-row">(?:(?!</li>).)*?%s.*?</li>' % helper.nct(103), page, re.S).group(0))
    assert "Phase 1/2 · Started 2026" in three


def test_a_trial_with_no_phase_says_so(site):
    client, _ = site
    page = client.get(addr(PAH)).text
    block = re.search(r'<li class="t-row">(?:(?!</li>).)*?%s.*?</li>' % helper.nct(109), page, re.S).group(0)
    words = text_of(block)
    assert "Phase not given" in words
    assert "Started" not in words  # no start date: no year is made up
    assert "NA" not in words.split()


def test_a_disease_with_no_recruiting_trial_has_a_page_that_says_so(site):
    client, _ = site
    answer = client.get(addr(EMPTY))
    assert answer.status_code == 200
    words = text_of(main_of(answer.text))
    assert "No trials are recruiting for Rare thing. Checked on 7 December 2026." in words
    assert '<li class="t-row">' not in answer.text


# ---------------------------------------------------------------- country
def test_country_list_for_a_disease_is_that_diseases_counts(site):
    client, rows = site
    page = client.get(addr(MS)).text
    options = re.findall(r'<option value="([^"]*)"[^>]*>([^<]*)</option>', page)
    every = recruiting_of(rows, MS)
    counts = {}
    for n in every:
        for c in set(rows[n]["countries"]):
            counts[c] = counts.get(c, 0) + 1
    order = sorted(counts, key=lambda c: (-counts[c], c))
    assert options[0] == ("", f"All countries ({len(every)})")
    assert options[1:] == [(c, f"{c} ({counts[c]})") for c in order]
    assert "South Korea" not in [v for v, _ in options]


def test_disease_and_country_filter_the_list_and_the_count(site):
    client, rows = site
    page = client.get(addr(MS, "France")).text
    words = text_of(main_of(page))
    expect = recruiting_of(rows, MS, "France")
    assert len(expect) == 3
    assert re.search(r'<span class="r-number[^"]*"[^>]*>3</span>', page)
    assert "3 trials are recruiting in France. Checked on 7 December 2026." in words
    assert set(re.findall(r'<span class="t-nct">(NCT\d{8})</span>', page)) == set(expect)
    assert re.search(r'<option value="France" data-href="/trials/multiple-sclerosis/france" selected', page)
    assert "Recruiting in France, Canada, Germany and 2 more" in words  # the chosen country first


# ---------------------------------------------------------------- the empty pair
def test_multiple_sclerosis_in_south_korea_is_an_empty_state_not_an_error(site):
    client, rows = site
    answer = client.get(addr(MS, "South Korea"))
    assert answer.status_code == 200
    page = answer.text
    words = text_of(main_of(page))
    others = len(recruiting_of(rows, MS))
    assert re.search(r'<span class="r-number[^"]*"[^>]*>0</span>', page)
    assert f"No trials are recruiting in South Korea. {others} are recruiting in other countries. Checked on 7 December 2026." in words
    assert re.search(rf'<a class="t-btn t-main" href="/trials/multiple-sclerosis">See all countries \({others}\)</a>', page)
    assert re.search(r'<a class="t-btn" href="#trials-country">Choose another country</a>', page)
    assert re.search(r'<a class="t-btn" href="/disease/multiple-sclerosis[^"]*">Open the disease page</a>', page)
    link = re.search(r'<a class="t-link" href="([^"]+)"[^>]*>Search this disease on ClinicalTrials.gov', page)
    assert link and link.group(1).startswith("https://clinicaltrials.gov/search?cond=Multiple%20sclerosis&amp;term=")
    assert "A trial that has not started recruiting is left out." in words
    assert '<li class="t-row">' not in page
    assert "South Korea (0)" in page  # the chosen country stays in the box


def test_an_unknown_country_in_the_old_address_goes_to_the_disease_list_without_it(site):
    client, _ = site
    answer = client.get(f"/trials?disease={MS}&country=Narnia")
    assert answer.status_code in (301, 302) and answer.headers["location"] == addr(MS)


# ---------------------------------------------------------------- long lists
def test_a_list_past_500_rows_is_in_pages_with_next_and_previous(site):
    client, rows = site
    every = recruiting_of(rows, BREAST)
    assert len(every) == helper.BREAST_RECRUITING == 1205
    one = client.get(addr(BREAST)).text
    assert len(re.findall(r'<li class="t-row">', one)) == 500
    assert re.search(rf'<a class="t-page" rel="next" href="{re.escape(addr(BREAST))}\?page=2">Next', one)
    assert 'rel="prev"' not in one
    two = client.get(addr(BREAST, page=2)).text
    assert len(re.findall(r'<li class="t-row">', two)) == 500
    assert 'rel="prev"' in two and 'rel="next"' in two
    three = client.get(addr(BREAST, page=3)).text
    assert len(re.findall(r'<li class="t-row">', three)) == 205
    assert 'rel="next"' not in three
    seen = []
    for page in (one, two, three):
        seen += re.findall(r'<span class="t-nct">(NCT\d{8})</span>', page)
    assert len(seen) == len(set(seen)) == 1205 and set(seen) == set(every)
    assert "Showing 1 to 500 of 1,205" in text_of(main_of(one))
    assert client.get(addr(BREAST, page=4)).status_code == 404
    assert client.get(addr(BREAST) + "?page=0").status_code in (301, 302, 404)


def test_the_order_is_newest_start_first_and_the_same_every_time(site):
    client, rows = site
    one = re.findall(r'<span class="t-nct">(NCT\d{8})</span>', client.get(addr(BREAST)).text)
    again = re.findall(r'<span class="t-nct">(NCT\d{8})</span>', client.get(addr(BREAST)).text)
    assert one == again
    years = [int((rows[n]["start"] or "0")[:4]) for n in one]
    assert years == sorted(years, reverse=True)


# ---------------------------------------------------------------- old and unknown ids
def test_a_retired_id_follows_the_moved_rules(site, monkeypatch):
    client, _ = site
    monkeypatch.setattr(api, "_moves", lambda: ({"MONDO_0000777": MS}, {}))
    answer = client.get("/trials?disease=MONDO_0000777&country=France")
    assert answer.status_code in (301, 302)
    assert answer.headers["location"] == addr(MS, "France")
    monkeypatch.setattr(api, "_moves", lambda: ({"MONDO_0000777": None}, {}))
    assert client.get("/trials?disease=MONDO_0000777").headers["location"] == "/trials"


def test_unknown_and_badly_made_ids_go_to_the_trials_landing(site):
    client, _ = site
    for bad in ("MONDO_0099999", "not an id", "../etc", "<script>"):
        answer = client.get("/trials", params={"disease": bad})
        assert answer.status_code in (301, 302), bad
        assert answer.headers["location"] == "/trials", bad


def test_a_disease_with_trials_but_no_page_is_not_an_address(site):
    client, _ = site
    assert client.get(f"/trials?disease={helper.NOPAGE}").headers["location"] == "/trials"


# ---------------------------------------------------------------- the counts equal the file's
def test_every_count_on_the_page_equals_the_file(site):
    client, rows = site
    for disease in (MS, PAH, PAIN, BREAST):
        page = client.get(addr(disease)).text
        number = int(re.search(r'<span class="r-number[^"]*"[^>]*>([\d,]+)</span>', page).group(1).replace(",", ""))
        assert number == len(recruiting_of(rows, disease))
        for value, count in re.findall(r'<option value="([^"]+)"[^>]*>[^<(]*\(([\d,]+)\)</option>', page):
            assert int(count.replace(",", "")) == len(recruiting_of(rows, disease, value)), (disease, value)


# ---------------------------------------------------------------- links in and back
def test_the_disease_pages_panel_links_to_the_trials_page():
    recruiting = {"checked": "2026-12-07", "total": 1, "by_invitation_total": 0,
                  "countries": [{"name": "France", "count": 1, "by_invitation_count": 0}],
                  "trials": [{"nct_id": "NCT00000001", "title": "T", "phases": [], "countries": ["France"],
                              "url": "https://clinicaltrials.gov/study/NCT00000001#contacts-and-locations",
                              "status": "RECRUITING"}]}
    off = disease_page.recruiting_panel(recruiting, True)
    on = disease_page.recruiting_panel(recruiting, True, trials_href=addr(MS))
    assert "See these on the trials page →" not in off
    assert re.search(
        r'<a class="r-trials" href="/trials/multiple-sclerosis"[^>]*rel="nofollow"[^>]*>'
        r'See these on the trials page →</a>', on)
    assert on.index("recruiting-caution") < on.index("See these on the trials page") < on.index('id="recruiting-list"')


def test_a_back_link_returns_to_the_same_filters(site):
    client, _ = site
    listed = {BREAST: ("breast-cancer", "Breast cancer"), MS: ("multiple-sclerosis", "Multiple sclerosis")}
    page = client.get(addr(BREAST, "China")).text
    link = re.search(r'<a class="t-chip t-disease" href="(/disease/breast-cancer[^"]*)"', page).group(1)
    assert "from=trials" in link
    got = trials_page.with_back_link("<main class=\"wrap main\">\n<h1>x</h1>", dict(
        __import__("urllib.parse", fromlist=["x"]).parse_qsl(html.unescape(link).split("?", 1)[1])), listed)
    assert "← Back to your trials list" in got
    assert 'href="/trials/breast-cancer/china"' in got


def test_the_back_link_is_made_only_from_checked_parts():
    listed = {MS: ("multiple-sclerosis", "Multiple sclerosis")}
    page = '<main class="wrap main">\n<h1>x</h1>'
    for query in ({}, {"from": "elsewhere", "td": MS}, {"from": "trials", "td": "x y"},
                  {"from": "trials", "td": MS, "tp": "-3"}, {"from": "trials", "td": MS, "tc": "A" * 90}):
        assert trials_page.with_back_link(page, query, listed) == page, query
    assert trials_page.with_back_link(page, {"from": "trials", "td": BREAST}, listed) == page  # not a listed disease
    ok = trials_page.with_back_link(page, {"from": "trials", "td": MS, "tc": "South Korea", "tp": "2"}, listed)
    assert 'href="/trials/multiple-sclerosis/south-korea?page=2"' in ok
    assert "← Back to your trials list" in ok


def test_the_disease_route_passes_the_link_and_the_back_link_only_with_the_setting(site, monkeypatch):
    """api.disease hands the page its trials address and puts the back link in; off, neither (the page is the same
    bytes). The page itself is replaced by a small one: the small pages file holds no disease facts."""
    client, _ = site
    seen = []

    def small(row, record, **more):
        seen.append(more.get("trials_href"))
        return '<html><body><main class="wrap main">\n<h1>x</h1></main></body></html>'

    monkeypatch.setattr(disease_page, "render", small)
    address = f"/disease/multiple-sclerosis?from=trials&td={MS}&tc=France"
    on = client.get(address).text
    assert "← Back to your trials list" in on and 'href="/trials/multiple-sclerosis/france"' in on
    assert seen[-1] == "/trials/multiple-sclerosis"
    monkeypatch.delenv(ON)
    off = client.get(address).text
    assert "← Back to your trials list" not in off and seen[-1] == ""
    assert client.get("/disease/multiple-sclerosis").text == off  # the same page, with or without the parameters


# ---------------------------------------------------------------- the home page card
def test_home_card_is_the_fourth_row_and_computed(site, monkeypatch):
    client, rows = site
    monkeypatch.setenv(HOME_V2, "1")
    monkeypatch.setattr(api, "_home_rows", lambda: home_page.rows(10, 20, 30))
    home = client.get("/").text
    count = len(recruiting_of(rows))
    row = re.search(r'<li><a class="home-row" href="/trials"><span><b>Clinical trials</b> '
                    r'<span class="home-count">([^<]*)</span></span></a></li>', home)
    assert row, "no card"
    assert html.unescape(row.group(1)) == f"· {num(count)} recruiting · by disease and country"
    rows_html = re.search(r'<ul class="home-rows">(.*?)</ul>', home, re.S).group(1)
    assert rows_html.rstrip().endswith("</li>") and rows_html.count("<li>") >= 1
    assert rows_html.index("/trials") > rows_html.index('href="/diseases"')  # under the lists, last
    monkeypatch.delenv(ON)
    assert "/trials" not in client.get("/").text  # the same setting: never shown unless /trials is live


def test_home_card_never_shows_when_the_page_is_not_live(site, monkeypatch):
    client, _ = site
    monkeypatch.setenv(HOME_V2, "1")
    monkeypatch.setattr(api, "_trials", None)  # no file: /trials would be a 404, so no card
    assert "/trials" not in client.get("/").text


def test_home_page_row_function_leaves_the_other_rows_alone():
    base = home_page.rows(10, 20, 30)
    assert home_page.trials_row(27104) == ("Clinical trials", 27104, "/trials")
    plain = home_page.section(base, proteins=True)
    withit = home_page.section(base, proteins=True, trials=27104)
    assert withit.replace(
        '<li><a class="home-row" href="/trials"><span><b>Clinical trials</b> '
        '<span class="home-count">· 27,104 recruiting · by disease and country</span></span></a></li>', "") == plain


# ---------------------------------------------------------------- the words
def test_none_of_the_forbidden_words_is_on_any_page(site):
    client, _ = site
    for address in ("/trials", addr(MS), addr(MS, "South Korea"),
                    "/trials?q=multiple", addr(PAH)):
        words = text_of(main_of(client.get(address).text))
        # Words the ticket and the disease pages already have: "by invitation only", "Not every trial is listed."
        scrub = (words.replace("by invitation only", "").replace("By invitation only", "")
                 .replace("Not every trial is listed.", ""))
        for banned in ("free", "only", "every", "broadest", "right now"):
            assert not re.search(r"\b%s\b" % banned, scrub, re.I), (address, banned)
        for banned in ("endorse", "approved by", "partner", "Dr.", "error rate", "accuracy"):
            assert banned.lower() not in words.lower(), (address, banned)


def test_every_page_carries_the_safety_line_and_the_shared_chrome(site):
    client, _ = site
    for address in ("/trials", addr(MS), addr(MS, "South Korea")):
        page = client.get(address).text
        assert SAFETY in page
        chrome.check(page)  # the one header and the one footer, as on every page
        assert page.count("<footer") == 1 and page.count("<header") == 1


def test_a_list_page_says_a_trial_is_not_a_prediction(site):
    client, _ = site
    words = text_of(main_of(client.get(addr(MS)).text))
    assert ("A trial is not a prediction that a medicine works. Whether you can join is for the trial team to "
            "decide.") in words


# ---------------------------------------------------------------- the medicine chip
def test_a_medicine_chip_only_where_an_open_targets_report_names_the_trial(site, monkeypatch):
    client, _ = site
    four = helper.nct(104)
    monkeypatch.setattr(api, "_trial_medicines", lambda ncts: {four: [("Ocrelizumab", "ocrelizumab")]})
    page = client.get(addr(MS)).text
    block = re.search(r'<li class="t-row">(?:(?!</li>).)*?%s.*?</li>' % four, page, re.S).group(0)
    assert re.search(r'<a class="t-chip t-medicine" href="/medicine/ocrelizumab[^"]*"[^>]*><span>Medicine</span>'
                     r'<b>Ocrelizumab</b>', block)
    other = re.search(r'<li class="t-row">(?:(?!</li>).)*?%s.*?</li>' % helper.nct(101), page, re.S).group(0)
    assert "t-medicine" not in other


def test_an_invitation_only_row_uses_the_accepted_sentence():
    """TRIALS1: the row's own line is the accepted wording, the same as the disease pages (R6, W20)."""
    assert trials_page.INVITE_ROW == "By invitation only. Your doctor can ask the trial team."


# ---------------------------------------------------------------- TRIALS1b
def test_chips_leave_out_broad_groups_and_the_next_diseases_fill(site):
    client, rows = site
    page = client.get("/trials").text
    by_slug = {helper.DISEASES[d][0]: d for d in helper.DISEASES}
    shown = [by_slug[x] for x in re.findall(r'<a class="t-chip" href="/trials/([^"/]+)"', page)]
    assert helper.PAIN in recruiting_ids(rows) and helper.PAIN not in shown   # Pain has trials, no chip
    assert shown and not set(shown) & trials_page.CHIP_BROAD_GROUPS
    assert {"MONDO_0004992", "HP_0012531", "MONDO_0045024", "MONDO_0004995"} <= trials_page.CHIP_BROAD_GROUPS
    assert len(trials_page.CHIP_BROAD_GROUPS) == 28   # Open Targets' 26 top-level groups, Cancer and Pain


def recruiting_ids(rows):
    return {d for r in rows.values() if r["status"] == "RECRUITING" for d in r["diseases"]}


def test_the_broad_group_is_skipped_but_ten_chips_still_fill(site):
    index = trials_page.Index("2026-12-07", [], 0, 0, {}, frozenset(), {}, {f"D_{n}": 50 - n for n in range(15)} | {
        "MONDO_0004992": 999, "HP_0012531": 998})
    chosen = trials_page.Site(diseases={d: (d.lower(), d) for d in index.disease_recruiting})
    got = [d for d, _ in trials_page.top_diseases(index, chosen)]
    assert got == [f"D_{n}" for n in range(10)]


def test_the_landing_has_no_empty_circle_beside_the_count_at_any_moon(site, monkeypatch):
    import datetime
    client, rows = site
    for day in (9, 10, 17, 24):   # new, a thin crescent, waxing, full
        monkeypatch.setattr(api, "_now_utc", lambda day=day: datetime.datetime(2026, 12, day, 12, tzinfo=datetime.timezone.utc))
        main = main_of(client.get("/trials").text)
        assert "home-moon" not in main and "t-moon" not in main and "<circle" not in main.split('class="t-big"')[1].split("</div>")[0]


def test_no_empty_space_under_the_gold_band_on_desktop(site):
    client, rows = site
    page = client.get("/trials").text
    assert 'body[data-page="trials"] .main:has(.t-band){padding-bottom:0}' in page


# ---------------------------------------------------------------- TRIALS1c
OTHER_ADDRESSES = ("/trial", "/findyourtrial", "/clinicaltrials", "/clinicaltrial")


def test_the_short_addresses_answer_301_to_trials_in_any_case_with_or_without_a_slash(site):
    client, rows = site
    for path in OTHER_ADDRESSES:
        for shown in (path, path + "/", path.upper(), path.title(), path.swapcase() + "/"):
            answer = client.get(shown)
            assert answer.status_code == 301 and answer.headers["location"] == "/trials", shown


def test_the_short_addresses_keep_the_filters(site):
    client, rows = site
    assert client.get("/clinicaltrials?disease=" + helper.MS).headers["location"] == "/trials?disease=" + helper.MS
    assert client.get("/Trial/?disease=" + helper.MS + "&country=Spain").headers["location"] == \
        "/trials?disease=" + helper.MS + "&country=Spain"


def test_the_short_addresses_are_404_with_the_setting_off_like_trials(site, monkeypatch):
    client, rows = site
    monkeypatch.delenv(ON)
    assert client.get("/trials").status_code == 404
    for shown in OTHER_ADDRESSES + ("/CLINICALTRIAL/", "/FindYourTrial"):
        assert client.get(shown).status_code == 404, shown


def test_no_short_address_is_in_the_sitemap(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_sitemap
    files = build_sitemap.make(["breast-cancer"], index=["/diseases", "/diseases/b"])
    text = " ".join(files.values())
    assert not any(path + "<" in text or path + "/<" in text for path in OTHER_ADDRESSES)


# ---------------------------------------------------------------- TRIALS1d
CANON = "https://moonlightclues.com/trials"
TITLE_1D = "Clinical trials recruiting by disease and country | Moonlight"
DESC_1D = ("Search a disease. See the trials recruiting, and where. Narrow them by country. "
           "A trial is not a prediction that a medicine works.")


def head_of(page):
    return re.search(r"<head>.*?</head>", page, re.S).group(0)


def test_the_plain_landing_is_indexed_with_its_title_description_and_canonical(site):
    client, rows = site
    answer = client.get("/trials")
    head = head_of(answer.text)
    assert '<meta name="robots" content="index">' in head
    assert "x-robots-tag" not in answer.headers
    assert f"<title>{TITLE_1D}</title>" in head
    assert f'<meta name="description" content="{DESC_1D}">' in head
    assert len(DESC_1D) < 155 and len(DESC_1D) == 130
    assert f'<link rel="canonical" href="{CANON}">' in head
    assert "ld+json" not in answer.text   # no new structured data


def test_every_filtered_or_paged_address_stays_noindex_with_the_landing_canonical(site):
    client, rows = site
    for address in ("/trials?q=cancer", "/trials?country=United+States", f"/trials?disease={helper.MS}",
                    f"/trials?disease={helper.BREAST}&page=2", f"/trials?disease={helper.MS}&country=South+Korea",
                    "/trials?page=1", "/trials?utm_source=x"):
        answer = client.get(address)
        if answer.status_code != 200:   # a redirect to the plain page is fine; it is not an indexed copy
            assert answer.status_code in (301, 302), address
            continue
        head = head_of(answer.text)
        assert '<meta name="robots" content="noindex">' in head, address
        assert answer.headers["x-robots-tag"] == "noindex", address
        assert f'<link rel="canonical" href="{CANON}">' in head, address
        assert "ld+json" not in answer.text


@pytest.fixture
def sitemap_dir(tmp_path, monkeypatch, made):
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_sitemap
    build_sitemap.build(made[1], tmp_path, with_index=False)
    monkeypatch.setenv("SITEMAP_DIR", str(tmp_path))
    monkeypatch.setenv("SITEMAP_ENABLED", "1")
    return tmp_path


def test_only_trials_is_in_the_sitemap(site, sitemap_dir):
    client, rows = site
    index = client.get("/sitemap.xml").text
    assert "<loc>https://moonlightclues.com/sitemap-trials.xml</loc>" in index
    part = client.get("/sitemap-trials.xml")
    assert part.status_code == 200 and part.headers["content-type"].startswith("application/xml")
    assert re.findall(r"<loc>([^<]+)</loc>", part.text) == [CANON]
    everything = index + part.text + client.get("/sitemap-1.xml").text
    for path in OTHER_ADDRESSES:
        assert f"moonlightclues.com{path}<" not in everything
    assert "?" not in "".join(re.findall(r"<loc>([^<]+)</loc>", part.text))


def test_the_trials_sitemap_follows_both_switches(site, sitemap_dir, monkeypatch):
    client, rows = site
    monkeypatch.delenv("SITEMAP_ENABLED")
    assert client.get("/sitemap-trials.xml").status_code == 404
    monkeypatch.setenv("SITEMAP_ENABLED", "1")
    monkeypatch.delenv(ON)
    assert client.get("/sitemap-trials.xml").status_code == 404
    assert "sitemap-trials" not in client.get("/sitemap.xml").text


def test_the_new_trials_words_are_the_ones_shown():
    assert trials_page.LANDING_TITLE + " | Moonlight" == TITLE_1D
    assert trials_page.DESCRIPTION == DESC_1D


# ---------------------------------------------------------------- TRIALS1e: readable addresses
def test_a_disease_list_is_at_its_pages_slug_and_with_a_country_at_the_country_slug(site):
    client, rows = site
    assert addr(MS) == "/trials/multiple-sclerosis"
    assert addr(MS, "United States") == "/trials/multiple-sclerosis/united-states"
    assert client.get("/trials/multiple-sclerosis").status_code == 200
    answer = client.get("/trials/multiple-sclerosis/united-states")
    assert answer.status_code == 200
    expect = recruiting_of(rows, MS, "United States")
    assert set(re.findall(r'<span class="t-nct">(NCT\d{8})</span>', answer.text)) == set(expect)
    assert trials_page.country_slug("South Korea") == "south-korea"
    assert trials_page.country_slug("Côte d'Ivoire") == "cote-d-ivoire"


def test_paging_stays_a_query_part(site):
    client, _ = site
    one = client.get(addr(BREAST)).text
    assert f'rel="next" href="{addr(BREAST, page=2)}"' in one and addr(BREAST, page=2) == "/trials/breast-cancer?page=2"
    assert client.get("/trials/breast-cancer?page=3").status_code == 200
    assert client.get("/trials/breast-cancer?page=4").status_code == 404
    assert client.get("/trials/breast-cancer/china?page=0").headers["location"] == "/trials/breast-cancer/china"


def test_the_old_addresses_answer_301_to_the_new_form(site):
    client, _ = site
    for old, new in ((f"/trials?disease={MS}", "/trials/multiple-sclerosis"),
                     (f"/trials?disease={MS}&country=United+States", "/trials/multiple-sclerosis/united-states"),
                     (f"/trials?disease={MS}&country=South+Korea", "/trials/multiple-sclerosis/south-korea"),
                     (f"/trials?disease={BREAST}&page=2", "/trials/breast-cancer?page=2"),
                     (f"/trials?disease={BREAST}&country=China&page=1", "/trials/breast-cancer/china")):
        answer = client.get(old)
        assert answer.status_code == 301 and answer.headers["location"] == new, old
        assert client.get(new).status_code == 200, new


def test_moved_and_retired_ids_follow_the_moved_rules_to_the_new_form(site, monkeypatch):
    client, _ = site
    monkeypatch.setattr(api, "_moves", lambda: ({"MONDO_0000777": MS, "MONDO_0000778": None}, {"old-ms": MS}))
    answer = client.get("/trials?disease=MONDO_0000777&country=France")
    assert answer.status_code in (301, 302) and answer.headers["location"] == "/trials/multiple-sclerosis/france"
    assert client.get("/trials?disease=MONDO_0000778").headers["location"] == "/trials"
    renamed = client.get("/trials/old-ms/france")
    assert renamed.status_code in (301, 302) and renamed.headers["location"] == "/trials/multiple-sclerosis/france"


def test_an_unknown_slug_or_country_goes_to_trials(site):
    client, _ = site
    for address in ("/trials/no-such-disease", "/trials/no-such-disease/france", "/trials/multiple-sclerosis/narnia",
                    "/trials/%3Cscript%3E", f"/trials/{helper.DISEASES[helper.NOPAGE][0]}" if helper.NOPAGE in helper.DISEASES
                    else "/trials/no-page"):
        answer = client.get(address)
        assert answer.status_code in (301, 302) and answer.headers["location"] == "/trials", address
    assert client.get("/trials/multiple-sclerosis/France").headers["location"] == "/trials"   # slugs are lower case


def test_no_link_the_page_makes_uses_the_old_disease_form(site):
    client, _ = site
    for address in ("/trials", "/trials?q=multiple", addr(MS), addr(MS, "France"), addr(MS, "South Korea"),
                    addr(BREAST), addr(BREAST, page=2), addr(EMPTY)):
        page = client.get(address).text
        assert "disease=" not in re.sub(r"<script.*?</script>", "", page, flags=re.S).replace(
            'name="disease"', ""), address
        assert "/trials?disease" not in page, address
    chosen = client.get(addr(MS, "France")).text
    assert re.search(r'<option value="Germany" data-href="/trials/multiple-sclerosis/germany">', chosen)
    assert re.search(r'<option value="" data-href="/trials/multiple-sclerosis">All countries', chosen)
    assert 'location.href=h' in chosen   # the picker goes straight to the new address; without scripts the form's 301 does


def test_new_addresses_are_noindex_with_the_landing_canonical_and_out_of_the_sitemap(site):
    client, _ = site
    for address in (addr(MS), addr(MS, "France"), addr(BREAST, page=2)):
        answer = client.get(address)
        head = head_of(answer.text)
        assert '<meta name="robots" content="noindex">' in head, address
        assert answer.headers["x-robots-tag"] == "noindex", address
        assert f'<link rel="canonical" href="{CANON}">' in head, address
    assert '<meta name="robots" content="index' in head_of(client.get("/trials").text)
    assert "/trials/" not in client.get("/sitemap-trials.xml").text if client.get("/sitemap-trials.xml").status_code == 200 else True
    assert "/trials/" not in trials_page.sitemap_text()


def test_the_new_addresses_follow_the_setting_and_the_short_addresses_still_lead_to_trials(site, monkeypatch):
    client, _ = site
    for shown in ("/trial", "/findyourtrial", "/clinicaltrials", "/clinicaltrial"):
        answer = client.get(shown)
        assert answer.status_code == 301 and answer.headers["location"] == "/trials", shown
    monkeypatch.delenv(ON)
    for address in (addr(MS), addr(MS, "France"), "/trials/nothing", f"/trials?disease={MS}"):
        assert client.get(address).status_code == 404, address
