"""Ticket P6. /disease/<slug>: the disease page, drawn on the server.

Contract: docs/reports/DISEASE_PAGE_REVIEW.md (D-1) section 10's P6 checklist and the
mockups in docs/disease_review/, with Kashish's decisions Q1 to Q4 all A.

No network. The pages file is built here by P4's own build
(scripts/build_pages.py) from tests/fixtures/pages_p4/proof_cut_26_09.sqlite.xz,
the cut of the published 26.09 copy P4's proof uses, with every hand list on
(the markers below). The trials file is the frozen 30 Nov one (conftest).
Two pages the cut does not hold are added by hand: a kept-but-unlisted page,
and the two ids of a clash pair.

Today's page (/?disease=<id>) asks live Open Targets three questions the copy
does not answer; here they are answered from P4's saved live answers
(tests/fixtures/pages_p4/live_answers.json.gz), as P4's proof does.
"""

import datetime
import html as html_lib
import importlib.util
import json
import lzma
import pathlib
import re
import shutil
import socket
import sqlite3
import subprocess
import threading
import time

import pytest
import uvicorn
from fastapi.testclient import TestClient

import chrome  # ticket CHROME1 (tests/chrome.py)
from moonlight import api, disease_page, fetch, ot_copy, trials

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures" / "pages_p4"
CUT = FIX / "proof_cut_26_09.sqlite.xz"
LIVE = FIX / "live_answers.json.gz"
COMPARE = ROOT / "tests" / "disease_page_p6" / "compare.js"

pytestmark = [pytest.mark.salt_parents, pytest.mark.wider_labels, pytest.mark.pmda_summaries,
              pytest.mark.approval_years]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P4 = _load("build_pages")

PAH, HPAH, RA, C3G, FRAGILE_X = "MONDO_0015924", "MONDO_0017148", "MONDO_0008383", "MONDO_0018013", "MONDO_0010383"
SLUGS = {PAH: "pulmonary-arterial-hypertension", HPAH: "heritable-pulmonary-arterial-hypertension",
         RA: "rheumatoid-arthritis", C3G: "complement-3-glomerulopathy", FRAGILE_X: "fragile-x-syndrome"}
KEPT = "EFO_0009196"  # D-1 mockup 3: kept but unlisted
KEPT_SLUG = "pulmonary-arterial-hypertension-associated-with-connective-tissue-disease"
CLASH = {"MONDO_1040002": ("pik3ca-related-overgrowth-spectrum-mondo", "PIK3CA-related overgrowth spectrum"),
         "EFO_0009146": ("pik3ca-related-overgrowth-spectrum-efo", "pik3ca related overgrowth spectrum")}
TODAY = datetime.date(2026, 12, 3)  # 3 days after the frozen trials file was checked

SAFETY = ("For learning and research exploration, not medical advice. Never start, stop or change any "
          "medicine without a doctor.")
W201 = "Moonlight has no page for this disease."
W202_START = "Moonlight has little of its own to say about "
W206 = ("New clues are worked out in your browser. Scripts are turned off here, so they cannot be shown.")


# ---------------------------------------------------------------- the file

def _restore_doors(mp):
    mp.setattr(fetch, "_post_json", fetch._post_json)
    mp.setattr(fetch, "_send", fetch._send)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """pages.sqlite for the five ticket diseases, plus the hand-added pages."""
    folder = tmp_path_factory.mktemp("p6")
    cut = folder / "proof_cut.sqlite"
    cut.write_bytes(lzma.decompress(CUT.read_bytes()))
    out = folder / "pages.sqlite"
    import conftest
    with pytest.MonkeyPatch.context() as mp:
        _restore_doors(mp)
        mp.setenv(ot_copy.FILE_ENV, str(cut))
        mp.setattr(conftest, "_years_on", True)
        try:
            P4.build(cut, out, sorted(SLUGS.items()), workers=1, log=lambda line: None)
        finally:
            P4.stop_app()
            ot_copy.forget()
            api.forget_answers()
    _add_hand_rows(out)
    return {"cut": cut, "pages": out}


def _add_hand_rows(out):
    """A kept-but-unlisted page shaped like mockup 3 (proteins, no medicine),
    and the clash pair. Each is a copy of heritable PAH's row with its
    medicines taken away, so every column is a real one."""
    lite = sqlite3.connect(out)
    lite.row_factory = sqlite3.Row
    base = dict(lite.execute("select * from page where id = ?", (HPAH,)).fetchone())
    facts = json.loads(base["facts"])
    for key in ("approved", "narrower", "wider_group", "being_studied", "more_in_trials", "new_in_trials",
                "wrong_approvals_box", "no_regulator_box", "ctgov_only", "trials_count_line",
                "trials_sources_line", "all_trials"):
        facts.pop(key, None)
    facts["approved"], facts["being_studied"] = [], []
    zero = {k: 0 for k in base if k.startswith("approved_")} | {"trials_tab": 0}
    proteins = json.loads(base["proteins"])[:5]

    def put(disease_id, slug, name, level):
        row = dict(base, **zero, id=disease_id, slug=slug, name=name, level=level, corrections=0,
                   proteins_total=len(proteins))
        f = json.loads(json.dumps(facts))
        f["disease"] = {"id": disease_id, "name": name}
        f["about_disease"] = {"description": "", "source": None, "also_called": []}
        row["facts"] = json.dumps(f)
        row["proteins"] = json.dumps(proteins)
        lite.execute(f"insert into page ({','.join(row)}) values ({','.join('?' * len(row))})", list(row.values()))

    put(KEPT, KEPT_SLUG, "pulmonary arterial hypertension associated with connective tissue disease", "unlisted")
    for disease_id, (slug, name) in CLASH.items():
        put(disease_id, slug, name, "unlisted")
    lite.commit()
    lite.close()


def _door_for_today(cut):
    """fetch's door while the site runs: the three questions the copy does not
    answer come from P4's saved live answers; any other is a mistake."""
    live = P4.saved_live(LIVE)

    def door(body):
        if body["query"] in P4.LIVE_ASKED or body["query"].startswith("query Drugs("):
            return live(body)
        raise AssertionError("asked live: " + body["query"][:60])
    return door


@pytest.fixture
def site(built, monkeypatch):
    monkeypatch.setenv(ot_copy.FILE_ENV, str(built["cut"]))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_post_json", _door_for_today(built["cut"]))
    monkeypatch.setattr(fetch, "_send", P4.refuse_http)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(built["pages"]))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(api, "_today", lambda: TODAY)
    monkeypatch.delenv(api.REDIRECT_SETTING, raising=False)
    yield TestClient(api.app, follow_redirects=False)
    ot_copy.forget()
    api.forget_answers()


def get(site, url):
    answer = site.get(url)
    return answer, answer.text


def strip_inert(page):
    """What a reader or a search engine reads: no <script>, no <template>, no <noscript>."""
    for tag in ("script", "template", "noscript", "style", "svg"):  # DS1b: svg = the aria-hidden triangle
        page = re.sub(rf"(?is)<{tag}\b.*?</{tag}>", " ", page)
    return page


def text_of(fragment):
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"(?s)<[^>]+>", " ", fragment))).strip()


def element(page, element_id):
    """The whole element with this id, by counting its own tag."""
    start = re.search(rf'<(\w+)\b[^>]*\bid="{re.escape(element_id)}"', page)
    assert start, element_id
    tag, depth, at = start.group(1), 0, start.start()
    for found in re.finditer(rf"(?i)<(/?){tag}\b[^>]*>", page[at:]):
        depth += -1 if found.group(1) else 1
        if depth == 0:
            return page[at:at + found.end()]
    raise AssertionError("unclosed " + element_id)


def opening_tag(page, element_id):
    return re.search(rf'<\w+\b[^>]*\bid="{re.escape(element_id)}"[^>]*>', page).group(0)


# ---------------------------------------------------------- 2. the route

def test_pah_is_drawn_on_the_server(site):
    r, page = get(site, "/disease/pulmonary-arterial-hypertension")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert page.count("<h1") == 1
    assert ">Pulmonary arterial hypertension</h1>" in page
    # Approved and In trials are in the server's HTML: cards, not a "please wait".
    approved, studied = element(page, "panel-approved"), element(page, "panel-trials")
    assert approved.count('<article class="card"') >= 11
    assert "Sotatercept" in approved and "Selexipag" in approved
    assert studied.count('<article class="card"') >= 20
    assert "Please wait" not in strip_inert(page)


def test_the_tab_numbers_are_todays(site):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension")
    assert text_of(element(page, "tab-approved")) == "Approved (11)"  # G16: the main list only
    assert text_of(element(page, "tab-trials")) == "In trials (79)"


def test_tabs_are_real_links_that_work_with_no_script(site):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension")
    links = re.findall(r'<a class="tab[^"]*" id="tab-(\w+)" data-tab="\w+" href="([^"]+)"', page)
    assert links == [("approved", "?tab=approved#tabs"), ("trials", "?tab=trials#tabs"), ("clues", "?tab=clues#tabs")]
    assert 'role="tab"' not in strip_inert(page)  # the script makes them tabs; with none they are links
    # No ?tab=: Approved is open, In trials is in the page but hidden.
    assert "hidden" not in opening_tag(page, "panel-approved")
    assert "hidden" in opening_tag(page, "panel-trials")
    assert 'aria-current="true"' in opening_tag(page, "tab-approved")
    # ?tab=trials: the other way round, read by the server.
    _, trials_page = get(site, "/disease/pulmonary-arterial-hypertension?tab=trials")
    assert "hidden" in opening_tag(trials_page, "panel-approved")
    assert "hidden" not in opening_tag(trials_page, "panel-trials")
    assert 'aria-current="true"' in opening_tag(trials_page, "tab-trials")
    # ?tab=clues: the empty clue panel opens; both fact panels stay in the page, hidden.
    _, clues_page = get(site, "/disease/pulmonary-arterial-hypertension?tab=clues")
    assert "hidden" not in opening_tag(clues_page, "panel-clues")
    assert "hidden" in opening_tag(clues_page, "panel-approved") and "hidden" in opening_tag(clues_page, "panel-trials")
    # Anything else: Approved, as on today's page.
    _, odd = get(site, "/disease/pulmonary-arterial-hypertension?tab=%3Cb%3E")
    assert "hidden" not in opening_tag(odd, "panel-approved")
    assert "tab=<b>" not in odd and "tab=&lt;b&gt;" not in odd and "%3Cb%3E" not in odd  # never written back


def test_order_az_rides_along_on_every_tab_link(site):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension?tab=trials&order=az")
    hrefs = re.findall(r'<a class="tab[^"]*" id="tab-\w+" data-tab="\w+" href="([^"]+)"', page)
    assert hrefs == ["?tab=approved&order=az#tabs", "?tab=trials&order=az#tabs", "?tab=clues&order=az#tabs"]


def _main_names(page):
    return re.findall(r'<h3 data-slot="medicine-name"[^>]*>([^<]+)</h3>', element(page, "approved-cards"))


def test_the_server_sorts_the_main_list_itself(site):
    _, newest = get(site, "/disease/pulmonary-arterial-hypertension")
    _, az = get(site, "/disease/pulmonary-arterial-hypertension?order=az")
    assert sorted(_main_names(newest)) == sorted(_main_names(az)) and len(_main_names(az)) == 11
    assert _main_names(az) == sorted(_main_names(az), key=str.casefold)
    assert _main_names(newest)[0] == "Sotatercept"  # first approved 2024, the newest
    assert _main_names(newest) != _main_names(az)
    # The switch and its words say which order is shown, as today.
    assert re.search(r'data-order="az" aria-pressed="true"', az)
    assert re.search(r'data-order="newest" aria-pressed="true"', newest)
    assert "hidden" in opening_tag(az, "order-note") and "hidden" not in opening_tag(newest, "order-note")
    assert "Listed A to Z." in text_of(element(az, "approved-list"))
    assert "Listed A to Z." not in text_of(element(newest, "approved-list"))


# ----------------------------------------------- 3. New clues: browser only (Q1 A)

def test_the_server_html_holds_no_clue_no_clue_count_and_no_points(site):
    answer = site.get("/api/clues", params={"disease_id": PAH}).json()
    clue_names = {c["medicine"] for c in answer["new_clues"]} | {f for c in answer["new_clues"] for f in c["forms"]}
    clue_names -= {c["medicine"] for k in ("approved", "being_studied", "narrower", "wider_group",
                                           "more_in_trials", "new_in_trials") for c in answer.get(k, [])}
    assert len(answer["new_clues"]) >= 40
    for url in ("/disease/pulmonary-arterial-hypertension", "/disease/pulmonary-arterial-hypertension?tab=clues"):
        _, page = get(site, url)
        for name in clue_names:  # not anywhere, scripts and templates included
            assert html_lib.escape(name) not in page and name not in page, name
        # Ticket D2-I (MAIN 7): the clue tab's number is in the server HTML, the main clues (above the folded
        # opposite-way box), and only the number: the browser writes the same one after it loads.
        # D2-B (decision 2 A, 3 Dec): the name sits in a name part with the star picture before it.
        boxed = set(answer.get("opposite_way_box") or [])
        main = len([c for c in answer["new_clues"] if c["id"] not in boxed])
        assert re.search(r'id="tab-clues"[^>]*><span class="tab-name"><svg class="star"[^>]*aria-hidden="true">'
                         r'<path [^>]*></path></svg>New clues</span> <span class="tab-count" data-part="count">'
                         rf'\({main}\)</span></a>', page)
        # No points: not one number of points anywhere, and no word "points" in what is read.
        assert not re.search(r"\d+\s*/\s*100 points", page)
        assert "points" not in strip_inert(page).lower()
        assert "score" not in strip_inert(page).lower()
        # The clue panel is empty and not to be quoted.
        panel = element(page, "panel-clues")
        assert "data-nosnippet" in opening_tag(page, "panel-clues")
        assert text_of(strip_inert(panel)) == ""
        assert W206 in panel  # what a reader with scripts off sees there
    # The title and the description never give a clue count either.
    head = page[:page.index("</head>")]
    assert str(len(answer["new_clues"])) not in re.findall(r"\d+", text_of(re.sub(r"(?is)<style.*?</style>", "", head)))


# ----------------------------------------------- 4. request time, not build time

def test_recruiting_now_is_worked_out_when_the_page_is_asked_for(site, monkeypatch):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension?tab=trials")
    panel = element(page, "recruiting-panel")
    assert "hidden" not in opening_tag(page, "recruiting-panel")
    expected = api._recruiting(PAH, api._trials, TODAY)
    us = next(c["count"] for c in expected["countries"] if c["name"] == "United States")
    assert re.search(rf'id="recruiting-number"[^>]*>{us}</span>', panel)
    assert "Checked on 30 November 2026." in text_of(panel)
    # The rows are drawn by the browser (D-1 row 16).
    assert "<li" not in element(page, "recruiting-rows")
    # The same page asked 15 days after the file was checked: no panel. Nothing was rebuilt.
    monkeypatch.setattr(api, "_today", lambda: datetime.date(2026, 12, 15))
    _, late = get(site, "/disease/pulmonary-arterial-hypertension?tab=trials")
    assert 'id="recruiting-panel"' not in late or "hidden" in opening_tag(late, "recruiting-panel")
    assert "Checked on" not in strip_inert(late)
    # The trial rows on the cards and "Trial details checked" stay, with their date.
    assert "Trial details checked 30 November 2026." in text_of(element(late, "trials-checked-line"))
    assert "NCT0" in element(late, "studied-cards")


def test_recruiting_now_shows_on_the_trials_tab_only(site):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension")
    assert "hidden" in opening_tag(page, "recruiting-panel")
    assert "hidden" not in opening_tag(page, "card-help")
    _, trials_page = get(site, "/disease/pulmonary-arterial-hypertension?tab=trials")
    assert "hidden" in opening_tag(trials_page, "card-help")  # ticket R4: no guide link under the panel


# ------------------------------------------------------------ 5. the head

def _head(page):
    return page[:page.index("</head>")]


def _meta(page, name):
    found = re.search(rf'<meta name="{name}" content="([^"]*)">', _head(page))
    return html_lib.unescape(found.group(1)) if found else None


def test_title_description_canonical_and_robots_of_a_listed_page(site):
    r, page = get(site, "/disease/pulmonary-arterial-hypertension?tab=trials&order=az")
    # TITLE1: the old title was 74 characters. The name and ": approved medicines" stay.
    assert "<title>Pulmonary arterial hypertension: approved medicines</title>" in page
    # TITLE5: a page with trials recruiting now gives its own numbers (L29, L31, L32, L33). The title still
    # stays: no TITLE5 candidate fits in 60 characters for this name.
    assert _meta(page, "description") == (
        "34 trials recruiting now for pulmonary arterial hypertension. Approved medicines: 11. "
        "Medicines in trials: 79. From Open Targets and ClinicalTrials.gov.")
    assert '<link rel="canonical" href="https://moonlightclues.com/disease/pulmonary-arterial-hypertension">' in page
    assert _meta(page, "robots") == "index"
    assert "x-robots-tag" not in r.headers


def test_a_page_with_no_main_approval_says_so_from_its_own_facts(site):
    _, page = get(site, "/disease/heritable-pulmonary-arterial-hypertension")
    # TITLE1: the old title was 74 characters. The name and the site suffix stay.
    assert "<title>Heritable pulmonary arterial hypertension | Moonlight</title>" in page
    # TITLE5: trials recruiting now, so the description gives the page's own numbers (L30, L32, L33). The
    # title stays: no TITLE5 candidate fits in 60 characters for this name.
    assert _meta(page, "description") == (
        "1 trial recruiting now for heritable pulmonary arterial hypertension. Medicines in trials: 1. "
        "From Open Targets and ClinicalTrials.gov.")
    assert '<meta property="og:url" content="https://moonlightclues.com/disease/heritable-pulmonary-arterial-hypertension">' in page
    assert '<meta property="og:type" content="website">' in page
    assert '<meta property="og:site_name" content="Moonlight">' in page
    assert "og:image" not in page


def test_c3g_and_ra_descriptions(site):
    _, c3g = get(site, "/disease/complement-3-glomerulopathy")
    # TITLE5: both pages have trials recruiting now, so each description gives the page's own numbers.
    assert _meta(c3g, "description") == (
        "6 trials recruiting now for complement 3 glomerulopathy. Approved medicines: 2. "
        "Medicines in trials: 7. From Open Targets and ClinicalTrials.gov.")
    _, ra = get(site, "/disease/rheumatoid-arthritis")
    # FOLD1 (MAIN 8): 51 -> 48 approved and 310 -> 308 in trials, salt and ester cards folded
    # TITLE5: its own numbers, as above (the 48 and 308 are FOLD1's)
    assert _meta(ra, "description") == (
        "80 trials recruiting now for rheumatoid arthritis. Approved medicines: 48. "
        "Medicines in trials: 308. From Open Targets and ClinicalTrials.gov.")


def test_a_kept_but_unlisted_page_is_noindex_with_no_description(site):
    r, page = get(site, "/disease/" + KEPT_SLUG)
    assert r.status_code == 200
    assert r.headers["x-robots-tag"] == "noindex"
    assert _meta(page, "robots") == "noindex"
    assert _meta(page, "description") is None
    assert 'property="og:description"' not in page
    # SEO2: the share-card tags that were missing. The description stays absent.
    assert f'<meta property="og:url" content="https://moonlightclues.com/disease/{KEPT_SLUG}">' in page
    assert '<meta property="og:type" content="website">' in page
    assert '<meta property="og:site_name" content="Moonlight">' in page
    assert "og:image" not in page
    assert ("<title>Pulmonary arterial hypertension associated with connective tissue disease | Moonlight"
            "</title>") in page
    assert f'<link rel="canonical" href="https://moonlightclues.com/disease/{KEPT_SLUG}">' in page
    assert W202_START + "pulmonary arterial hypertension associated with connective tissue disease, so this " \
        "page is not listed on search engines." in text_of(page)
    # The same page and tabs, with today's empty words.
    assert text_of(element(page, "tab-approved")) == "Approved (0)"
    assert "The database lists no approved medicine under this exact name." in text_of(element(page, "approved-empty"))
    assert "hidden" not in opening_tag(page, "approved-empty")
    assert "No medicine in this data is being studied for this disease." in text_of(element(page, "studied-note"))


def test_a_listed_page_never_says_noindex(site):
    for slug in SLUGS.values():
        r, page = get(site, "/disease/" + slug)
        assert "noindex" not in page and "x-robots-tag" not in r.headers, slug
        assert W202_START not in page


def test_the_release_line_comes_from_the_row(site, built):
    lite = sqlite3.connect(built["pages"])
    release = lite.execute("select release from page where id = ?", (PAH,)).fetchone()[0]
    lite.close()
    _, page = get(site, "/disease/pulmonary-arterial-hypertension")
    # CHROME1: the line's words are tests/chrome.py's; the footer is checked to be exactly its pieces for this release.
    assert chrome.check(page)["release"] == release == "26.09"
    assert text_of(element(page, "release-line")) == chrome.plain(chrome.FOOTER_PIECES["release"].replace("{release}", release))
    assert "hidden" not in opening_tag(page, "release-line")


def test_how_we_know_names_the_release_and_both_dates(site):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension")
    box = text_of(element(page, "how-we-know"))
    assert box.startswith("How we know: from the Open Targets Platform 26.09, read ")
    assert ", and ClinicalTrials.gov, checked 30 Nov 2026. Each fact below names its source." in box
    # Ticket CORR3: the count now includes source_overrides.json too: 1 in corrections.json + 1 source record link.
    assert "Hand corrections on this page: 2. Corrections" in box
    _, kept = get(site, "/disease/" + KEPT_SLUG)
    kept_box = text_of(element(kept, "how-we-know"))
    assert "ClinicalTrials.gov" not in kept_box  # W208: no trial fact on this page
    assert kept_box.endswith("Each fact below names its source. Hand corrections on this page: 0. Corrections")


def test_the_fact_tiles_use_the_main_list(site):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension")
    tiles = text_of(element(page, "tiles"))
    assert tiles.startswith("11 medicines approved for it 79 medicines in trials for it ")
    assert tiles.endswith("proteins linked to it")
    _, hpah = get(site, "/disease/heritable-pulmonary-arterial-hypertension")
    assert text_of(element(hpah, "tiles")).startswith(
        "0 medicines approved for it 13 approved for a wider group 1 medicine in trials for it")


def test_proteins_most_linked_show_no_points(site, built):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension")
    section = element(page, "proteins")
    lite = sqlite3.connect(built["pages"])
    proteins, total = lite.execute("select proteins, proteins_total from page where id = ?", (PAH,)).fetchone()
    lite.close()
    proteins = json.loads(proteins)
    assert text_of(section).startswith(f"Proteins most linked to it Strongest link first. Showing 10 of {total:,}. "
                                       "Source: Open Targets.")
    symbols = re.findall(r"<b>([^<]+)</b>", section)
    assert symbols == [p["symbol"] for p in proteins]
    assert re.search(r'<summary class="r2-more-btn">Show \d+ more', section)  # R2-STYLE: was "Show more proteins"
    assert "Linked to this disease by:" in section
    assert not re.search(r"\d+\s*/\s*100", section) and "points" not in section.lower()


# ------------------------------------------------------- 6. the visit counter

def test_the_visit_counter_is_told_only_disease(site):
    node = shutil.which("node")
    if not node:
        pytest.skip("needs node")
    _, page = get(site, "/disease/pulmonary-arterial-hypertension?tab=trials")
    script = re.search(r"(?s)<script>\s*(/\* Umami calls this.*?)</script>", page).group(1)
    run = f"""
      const location = {{hostname: "moonlightclues.com", pathname: process.argv[1]}};
      const document = {{referrer: ""}};
      const window = {{}};
      {script}
      const sent = window.moonlightVisit("event", {{website: "w", screen: "390x844", language: "en"}});
      process.stdout.write(JSON.stringify(sent));
    """
    for path, url in (("/disease/pulmonary-arterial-hypertension", "/disease"), ("/disease/x", "/disease"),
                      ("/", "/"), ("/corrections", "/corrections")):
        out = subprocess.run([node, "-e", run, path], capture_output=True, text=True, check=True)
        sent = json.loads(out.stdout)
        assert sent["url"] == url, path
        assert sent["title"] == "Moonlight"
        assert "pulmonary" not in out.stdout and "hypertension" not in out.stdout


# --------------------------------------------------------------- 7. edges

def test_an_unknown_slug_is_a_404_with_the_safety_line(site):
    r, page = get(site, "/disease/not-a-disease")
    assert r.status_code == 404
    assert r.headers["x-robots-tag"] == "noindex"
    assert _meta(page, "robots") == "noindex"
    assert W201 in text_of(page)
    assert SAFETY in text_of(page)
    assert '<a class="ghost-btn new-search" href="/">New search</a>' in page


def test_a_strange_slug_is_never_written_back(site):
    r, page = get(site, "/disease/%3Cscript%3Ealert(1)%3C%2Fscript%3E")
    assert r.status_code == 404
    assert "<script>alert" not in page


def test_the_bare_slug_of_a_clash_pair_says_did_you_mean(site):
    r, page = get(site, "/disease/pik3ca-related-overgrowth-spectrum")
    assert r.status_code == 200
    assert r.headers["x-robots-tag"] == "noindex"
    assert "Did you mean:" in text_of(page)
    links = re.findall(r'<a href="(/disease/[^"]+)">([^<]+)</a>', page)
    assert sorted(links) == sorted((f"/disease/{slug}", name[0].upper() + name[1:]) for slug, name in CLASH.values())
    assert SAFETY in text_of(page)
    # A half-made tail is not a clash.
    assert site.get("/disease/pik3ca-related-overgrowth").status_code == 404


def test_an_id_in_the_address_goes_to_its_page_and_a_measurement_goes_home(site):
    r = site.get("/disease/MONDO_0015924?tab=trials")
    assert r.status_code == 301 and r.headers["location"] == "/disease/pulmonary-arterial-hypertension?tab=trials"
    r = site.get("/disease/EFO_0004352")  # mortality, a measurement (Q4 A)
    assert r.status_code == 301 and r.headers["location"] == "/"


def test_names_and_the_breadcrumb_stay_plain_text(site):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension?tab=trials")
    read = strip_inert(page)
    assert not re.search(r"<h3[^>]*>\s*<a", read)  # medicine names
    assert not re.search(r'class="(protein-id|path-node[^"]*)"[^>]*>\s*<a', read)  # protein names
    assert "All about" not in read
    crumbs = element(page, "breadcrumb")
    assert '<a href="/">Moonlight</a>' in crumbs
    # D-1 note a: "Diseases" was plain text until a list page existed. Ticket IX1 builds it,
    # so it is now a link to the disease's letter page. The name itself stays plain text.
    assert '<a href="/diseases/p">Diseases</a>' in crumbs
    assert '<span aria-current="page">Pulmonary arterial hypertension</span>' in crumbs


def test_one_h1_and_no_id_used_twice(site):
    for url in ("/disease/pulmonary-arterial-hypertension", "/disease/" + KEPT_SLUG, "/disease/nope",
                "/disease/pik3ca-related-overgrowth-spectrum"):
        _, page = get(site, url)
        read = re.sub(r"(?is)<(script|template)\b.*?</\1>", " ", page)
        ids = re.findall(r'\bid="([^"]+)"', read)
        assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
        assert read.count("<h1") == 1, url


def test_the_safety_line_is_in_every_answer(site):
    for url in ("/disease/pulmonary-arterial-hypertension", "/disease/" + KEPT_SLUG, "/disease/nope",
                "/disease/pik3ca-related-overgrowth-spectrum"):
        assert SAFETY in text_of(strip_inert(site.get(url).text)), url


def test_an_hidden_approved_heading_for_screen_readers(site):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension")
    assert '<h2 class="sr-only">Approved</h2>' in element(page, "panel-approved")


def test_with_no_script_nothing_that_needs_one_is_drawn(site):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension?tab=trials")
    hidden = re.search(r"(?is)<noscript><style>(.*?)</style></noscript>", _head(page)).group(1)
    for selector in (".print-line", ".order-switch", ".r-controls", ".show-all"):
        assert selector in hidden, selector
    assert "Report</button>" not in strip_inert(page)
    assert "<li" not in element(page, "recruiting-rows")


# ------------------------------------------------- 9. the switch stays off

def test_old_links_keep_working_as_now_with_the_switch_off(site):
    r = site.get("/?disease=MONDO_0015924&tab=trials")
    assert r.status_code == 200 and "location" not in r.headers
    assert '<section id="home"' in r.text


def test_with_the_switch_on_an_id_with_no_row_keeps_todays_page(site, monkeypatch, tmp_path):
    path = tmp_path / "addresses.json"
    path.write_text(json.dumps({"slugs": {PAH: SLUGS[PAH], "MONDO_0000001": "no-row-here"},
                                "measurements": []}))
    monkeypatch.setattr(api, "ADDRESSES_FILE", path)
    monkeypatch.setattr(api, "_og_title", lambda disease_id: api._HOME_TITLE)
    api._addresses.cache_clear()
    monkeypatch.setenv(api.REDIRECT_SETTING, "1")
    try:
        assert site.get("/?disease=MONDO_0015924").headers["location"] == "/disease/" + SLUGS[PAH]
        r = site.get("/?disease=MONDO_0000001")
        assert r.status_code == 200 and '<section id="home"' in r.text
    finally:
        api._addresses.cache_clear()


# --------------------------------------------------- edge cache, Dockerfile

def test_each_tab_and_order_is_its_own_copy_for_the_edge_cache(site):
    bodies = {}
    for query in ("", "?tab=approved", "?tab=trials", "?tab=clues", "?order=az", "?tab=trials&order=az"):
        r = site.get("/disease/pulmonary-arterial-hypertension" + query)
        assert r.headers["cache-control"] == disease_page.CACHE_CONTROL
        assert "vary" not in r.headers or "cookie" not in r.headers["vary"].lower()
        bodies[query] = r.text
    assert bodies[""] == bodies["?tab=approved"]
    assert len({bodies[q] for q in ("", "?tab=trials", "?tab=clues", "?order=az")}) == 4


def test_the_dockerfile_builds_pages_after_the_copy_and_the_trials_file():
    lines = [line.strip() for line in (ROOT / "Dockerfile").read_text().splitlines()]
    at = {line: n for n, line in enumerate(lines)}
    trials_step = at["RUN python -m moonlight.trials_fetch"]
    copy_step = at["RUN python -m moonlight.ot_fetch"]
    pages_step = at["RUN python scripts/build_pages.py build --out moonlight/pages.sqlite"]
    assert at["COPY scripts/build_pages.py scripts/build_pages.py"] < pages_step
    assert trials_step < pages_step and copy_step < pages_step


def test_the_pages_file_is_read_only_and_missing_is_no_page(tmp_path):
    assert disease_page.Pages.open(tmp_path / "missing.sqlite") is None


# ------------------------------------------ 10. the same cards as today's page

def _free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="module")
def compared(built):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    import conftest
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(conftest, "_years_on", True)
        mp.setenv(ot_copy.FILE_ENV, str(built["cut"]))
        ot_copy.forget()
        mp.setattr(fetch, "_post_json", _door_for_today(built["cut"]))
        mp.setattr(fetch, "_send", P4.refuse_http)
        mp.setattr(api, "_pages", disease_page.Pages.open(built["pages"]))
        mp.setattr(api, "_trials", trials.Trials.open())
        mp.setattr(api, "_today", lambda: TODAY)
        mp.delenv(api.REDIRECT_SETTING, raising=False)
        port = _free_port()
        server = uvicorn.Server(uvicorn.Config(api.app, host="127.0.0.1", port=port, log_level="error",
                                               lifespan="off"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        while not server.started:
            time.sleep(0.05)
        try:
            diseases = [{"id": i, "slug": s} for i, s in SLUGS.items()]
            run = subprocess.run([node, str(COMPARE), f"http://127.0.0.1:{port}", json.dumps(diseases)],
                                 capture_output=True, text=True, timeout=900)
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            ot_copy.forget()
            api.forget_answers()
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def _fixr_starts(text, checked):
    """Today's words with ticket FIXR's L26 rule applied: "Started {year}" becomes "Starts {year}" when the
    status after it is Not yet recruiting or the year is after the trials checked year."""
    if not isinstance(text, str):
        return text
    found = re.findall(r"\b(20\d\d)\b", checked or "")
    read_year = int(found[-1]) if found else None

    def one(m):
        later = m.group(2) is not None or (read_year is not None and int(m.group(1)) > read_year)
        return ("Starts " if later else "Started ") + m.group(1) + (m.group(2) or "")
    return re.sub(r"Started (\d{4})( Not yet recruiting)?", one, text)


@pytest.mark.parametrize("disease_id", list(SLUGS))
@pytest.mark.parametrize("tab", ["approved", "trials"])
def test_the_server_page_shows_todays_cards_order_counts_and_words(compared, disease_id, tab):
    one = compared[disease_id][tab]
    today, server, hydrated = one["today"], one["server"], one["hydrated"]
    assert today["errors"] == [] and hydrated["errors"] == []
    for key in ("names", "text", "boxes", "recruiting", "title", "release", "trialsChecked", "leftOut"):
        # GROUP1 (signed Shreshth 2026-12-15): since pass EXP1c today's page (web/index.html) says the same
        # "Turns it down", "Turns it up" and "... work as one." as the server page, so they compare as they are.
        # Ticket FIXR (V25, L26): the server page says "Starts {year}" for a trial not yet recruiting or starting
        # after the register read year; today's page (web/index.html, frozen) still says "Started".
        assert server[key] == _fixr_starts(today[key], today["trialsChecked"]), key
        assert hydrated[key] == today[key], key
    assert server["counts"]["approved"] == today["counts"]["approved"]
    assert server["counts"]["trials"] == today["counts"]["trials"]
    # Ticket D2-I (MAIN 7): the server now says the New clues number too, the same one the browser writes.
    assert server["counts"]["clues"] == today["counts"]["clues"] != ""
    assert hydrated["counts"] == today["counts"]
    assert server["panelShown"] and not any(server["otherPanelShown"])


# ------------------------------------------------------------ ticket D2-A: CSS polish, in a real browser
#
# docs/reports/DISEASE_PAGE_POLISH.md fixes 1.1 to 1.5 and 1.7. Each check runs at 360 px and 390 px (the protein
# layout also at 1280 px). The pages are drawn by the server from the same built file as above; the
# cards the page script would draw (a card with three or four grey notes) are made from the page's own
# card template. Every request but the page and the font is refused.

D2A_WIDTHS = [360, 390]
D2A_FONT = ROOT / "web" / "fonts" / "space-grotesk-latin-wght-normal.woff2"
D2A_SHOW = {"pah": SLUGS[PAH], "hpah": SLUGS[HPAH], "fx": SLUGS[FRAGILE_X], "empty": KEPT_SLUG}

D2A_MEASURE = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const pages = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const FONT = fs.readFileSync(process.argv[3]);
const SITE = "http://moonlight.test";

async function open(browser, name, width, touch) {
  const options = { viewport: { width, height: 800 } };
  if (touch) Object.assign(options, { hasTouch: true, isMobile: true });
  const context = await browser.newContext(options);
  await context.route("**/*", route => {
    const url = route.request().url();
    if (url.endsWith(".woff2")) return route.fulfill({ contentType: "font/woff2", body: FONT });
    if (url === SITE + "/page") return route.fulfill({ contentType: "text/html; charset=utf-8", body: pages[name] });
    return route.abort();
  });
  const page = await context.newPage();
  await page.goto(SITE + "/page");
  await page.waitForTimeout(300);
  await page.evaluate("document.fonts.ready");
  return { page, context };
}

const READ = `(() => {
  const $$ = (s) => [...document.querySelectorAll(s)];
  const css = (el, p) => getComputedStyle(el)[p];
  const out = {};
  const num = $$(".tile .num")[0];
  out.tile = num && { variant: css(num, "fontVariantNumeric"), spacing: css(num, "letterSpacing"),
    family: css(num, "fontFamily"), size: css(num, "fontSize"), weight: css(num, "fontWeight"),
    text: $$(".tile .num").map(n => n.textContent.trim()) };
  const strong = $$(".count strong")[0];
  out.count = strong && { variant: css(strong, "fontVariantNumeric"), spacing: css(strong, "letterSpacing"),
    family: css(strong, "fontFamily"), size: css(strong, "fontSize"), weight: css(strong, "fontWeight"),
    align: css(strong.parentElement, "textAlign"), radius: css(strong.parentElement, "borderTopLeftRadius"),
    boxLeft: Math.round(strong.getBoundingClientRect().left - strong.parentElement.getBoundingClientRect().left) };
  const tile = $$(".tile")[0];
  out.tileBox = tile && { radius: css(tile, "borderTopLeftRadius"),
    padLeft: css(tile, "paddingLeft"), padTop: css(tile, "paddingTop"),
    numLeft: Math.round(num.getBoundingClientRect().left - tile.getBoundingClientRect().left) };
  const safety = document.querySelector(".safety");
  out.safety = safety && { h: Math.round(safety.getBoundingClientRect().height * 10) / 10,
    text: safety.innerText.replace(/\\s+/g, " ").trim(), position: css(safety, "position"),
    svgShown: [...safety.querySelectorAll("svg")].some(s => s.getBoundingClientRect().width > 0) };
  out.proteins = $$(".prow").map(row => {
    const b = row.querySelector(".pname b"), full = row.querySelector(".pname .full");
    if (!full) return { symbol: b.textContent, full: null };
    const bb = b.getBoundingClientRect(), fb = full.getBoundingClientRect();
    return { symbol: b.textContent, left: Math.round(fb.left - bb.left), below: Math.round(fb.top - bb.bottom) };
  });
  out.overflow = document.documentElement.scrollWidth > window.innerWidth;
  return out;
})()`;

const NOTES = ["proof-note", "limit-note", "withdrawal-note", "wider-label-note"];
// A card the page script would draw, made from the page's own template, with the notes in the given
// "on" state (an array of four booleans) and the "no path" line on or off.
const CARD = `(on, noPath) => {
  const found = document.getElementById("found");
  for (let n = found; n && n !== document.body; n = n.parentElement) { n.hidden = false; n.removeAttribute("hidden"); }
  const card = document.getElementById("card-template").content.firstElementChild.cloneNode(true);
  const names = ${JSON.stringify(NOTES)};
  names.forEach((name, i) => {
    const p = card.querySelector('[data-slot="' + name + '"]');
    p.textContent = "Grey note number " + (i + 1) + " on this card, long enough to need a second line on a phone.";
    p.hidden = !on[i];
  });
  const np = card.querySelector('[data-part="no-path"]');
  np.hidden = !noPath;
  card.querySelector('[data-slot="medicine-name"]').textContent = "Example medicine";
  found.append(card);
  const rect = (el) => { const b = el.getBoundingClientRect(); return { top: b.top, bottom: b.bottom }; };
  const shown = names.map((name, i) => on[i] ? card.querySelector('[data-slot="' + name + '"]') : null).filter(Boolean);
  const css = (el, p) => getComputedStyle(el)[p];
  return {
    gaps: shown.slice(1).map((el, i) => Math.round((rect(el).top - rect(shown[i]).bottom) * 10) / 10),
    firstMargin: shown.length ? css(shown[0], "marginTop") : null,
    outerRadii: shown.length ? [css(shown[0], "borderTopLeftRadius"), css(shown[shown.length - 1], "borderBottomLeftRadius")] : null,
    innerRadii: shown.slice(0, -1).map(el => css(el, "borderBottomLeftRadius")).concat(shown.slice(1).map(el => css(el, "borderTopLeftRadius"))),
    noPath: noPath ? { background: css(np, "backgroundColor"), border: css(np, "borderTopWidth"), size: css(np, "fontSize"),
      color: css(np, "color"), text: np.textContent.trim() } : null,
  };
}`;

(async () => {
  const browser = await chromium.launch();
  const result = {};
  for (const name of Object.keys(pages)) {
    if (name === "spa") continue;
    for (const width of [360, 390, 1280]) {
      const { page, context } = await open(browser, name, width, false);
      result[name + "@" + width] = await page.evaluate(READ);
      await context.close();
    }
    for (const width of [360, 390]) {  // a touch phone: tap the "proteins linked to it" tile, then read its edge
      const { page, context } = await open(browser, name, width, true);
      const tile = await page.$('a.tile[href="#proteins"]');
      if (tile) {
        await tile.tap();
        await page.waitForTimeout(100);
        result[name + "@" + width].tapped = await page.evaluate(`(() => {
          const t = document.querySelector('a.tile[href="#proteins"]');
          const s = getComputedStyle(t);
          return { hoverCapable: matchMedia("(hover:hover)").matches, border: s.borderTopColor,
                   line: getComputedStyle(document.documentElement).getPropertyValue("--line").trim() };
        })()`);
        // and a tap in progress answers: the page shows the mist colour while pressed
        result[name + "@" + width].pressed = await page.evaluate(`(() => {
          const rule = [...document.styleSheets].flatMap(s => [...s.cssRules]).some(r => r.selectorText === "a.tile:active");
          return rule;
        })()`);
      }
      await context.close();
    }
  }
  for (const width of [360, 390]) {
    const { page, context } = await open(browser, "spa", width, false);
    result["spa@" + width] = {
      three: await page.evaluate(`(${CARD})([true, true, true, false], true)`),
      four: await page.evaluate(`(${CARD})([true, true, true, true], true)`),
      gap: await page.evaluate(`(${CARD})([true, false, true, false], false)`),
      one: await page.evaluate(`(${CARD})([true, false, false, false], true)`),
      safety: await page.evaluate(READ),
    };
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(result));
})().catch(error => { console.error(error); process.exit(1); });
"""


@pytest.fixture(scope="module")
def polished(built, tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv(ot_copy.FILE_ENV, str(built["cut"]))
        ot_copy.forget()
        mp.setattr(fetch, "_post_json", _door_for_today(built["cut"]))
        mp.setattr(fetch, "_send", P4.refuse_http)
        mp.setattr(api, "_pages", disease_page.Pages.open(built["pages"]))
        mp.setattr(api, "_trials", trials.Trials.open())
        mp.setattr(api, "_today", lambda: TODAY)
        mp.delenv(api.REDIRECT_SETTING, raising=False)
        client = TestClient(api.app, follow_redirects=False)
        pages = {name: client.get("/disease/" + slug).text for name, slug in D2A_SHOW.items()}
        pages["spa"] = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        ot_copy.forget()
        api.forget_answers()
    folder = tmp_path_factory.mktemp("d2a")
    (folder / "pages.json").write_text(json.dumps(pages), encoding="utf-8")
    (folder / "measure.js").write_text(D2A_MEASURE, encoding="utf-8")
    run = subprocess.run([node, str(folder / "measure.js"), str(folder / "pages.json"), str(D2A_FONT)],
                         capture_output=True, text=True, timeout=600)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


@pytest.mark.parametrize("width", D2A_WIDTHS)
@pytest.mark.parametrize("name", list(D2A_SHOW))
def test_d2a_the_tile_number_keeps_the_font_but_not_tabular_digits(polished, name, width):
    tile = polished[f"{name}@{width}"]["tile"]
    assert tile["variant"] == "normal"  # fix 1.1: no wide "1" with a foot
    assert tile["spacing"] in ("0px", "normal")
    assert "Space Grotesk" in tile["family"] and tile["size"] == "24px" and tile["weight"] == "700"


@pytest.mark.parametrize("width", D2A_WIDTHS)
@pytest.mark.parametrize("name", ["pah", "hpah", "fx"])
def test_d2a_a_tapped_tile_does_not_keep_the_teal_edge_and_still_answers_a_press(polished, name, width):
    shown = polished[f"{name}@{width}"]
    assert shown["tapped"]["hoverCapable"] is False  # the emulated phone cannot hover
    assert shown["tapped"]["border"] != "rgb(95, 158, 155)" and shown["tapped"]["border"] == "rgb(213, 224, 226)"
    assert shown["pressed"] is True  # fix 1.2: a.tile:active is a real rule


def test_d2a_the_hover_rule_lives_inside_a_can_hover_query():
    css = disease_page.NEW_CSS
    assert re.search(r"@media\(hover:hover\)\{[^}]*a\.tile:hover\{border-color:var\(--teal\)\}", css)
    assert not re.search(r"(?m)^a\.tile:hover", css)
    assert "a.tile:active{background:var(--mist)}" in css


@pytest.mark.parametrize("width", D2A_WIDTHS)
def test_d2a_the_safety_line_is_two_lines_with_every_word_and_stays_pinned(polished, width):
    for name in list(D2A_SHOW) + ["spa"]:
        key = f"{name}@{width}"
        safety = polished[key]["safety"] if name != "spa" else polished[key]["safety"]["safety"]
        assert safety["h"] <= 52, f"{name} at {width}: the safety line is {safety['h']} px tall"
        assert safety["text"] == SAFETY
        assert safety["position"] == "sticky"


def test_d2a_the_shield_picture_gives_way_only_under_375_px(polished):
    assert polished["pah@360"]["safety"]["svgShown"] is False
    assert polished["pah@390"]["safety"]["svgShown"] is True


@pytest.mark.parametrize("width", [360, 390, 1280])
@pytest.mark.parametrize("name", ["pah", "hpah", "fx"])
def test_d2a_the_full_protein_name_sits_under_the_symbol_lined_up_with_it(polished, name, width):
    named = [p for p in polished[f"{name}@{width}"]["proteins"] if p.get("below") is not None]
    assert named, "the page should have protein rows with a full name"
    for p in named:
        assert p["left"] == 0, f"{p['symbol']}: the full name is {p['left']} px off the symbol's left edge"
        assert p["below"] >= 0, f"{p['symbol']}: the full name shares a line with the symbol"


@pytest.mark.parametrize("width", D2A_WIDTHS)
@pytest.mark.parametrize("name", list(D2A_SHOW))
def test_d2a_the_left_out_numbers_take_the_top_tiles_style(polished, name, width):
    shown = polished[f"{name}@{width}"]
    tile, count = shown["tile"], shown["count"]
    for key in ("variant", "spacing", "family", "size", "weight"):
        assert count[key] == tile[key], key
    assert count["align"] in ("left", "start")
    assert count["radius"] == shown["tileBox"]["radius"]
    assert count["boxLeft"] == shown["tileBox"]["numLeft"]


@pytest.mark.parametrize("width", D2A_WIDTHS)
def test_d2a_a_no_path_line_is_plain_muted_text_not_a_second_grey_box(polished, width):
    line = polished[f"spa@{width}"]["three"]["noPath"]
    assert line["background"] == "rgba(0, 0, 0, 0)" and line["border"] == "0px"
    assert line["size"] == "12px"
    assert line["text"].endswith("so no path is shown.")


@pytest.mark.parametrize("width", D2A_WIDTHS)
@pytest.mark.parametrize("which", ["three", "four", "gap"])
def test_d2a_neighbouring_grey_notes_on_a_card_join_into_one_box(polished, width, which):
    card = polished[f"spa@{width}"][which]
    assert card["gaps"], which
    assert all(g <= 0 for g in card["gaps"]), card["gaps"]  # no space between neighbours, including across a hidden one
    assert card["firstMargin"] == "12px"
    assert card["outerRadii"] == ["9px", "9px"]  # the outside corners stay round
    assert set(card["innerRadii"]) == {"0px"}  # the corners where notes meet are square


@pytest.mark.parametrize("width", D2A_WIDTHS)
def test_d2a_one_note_alone_is_still_a_full_rounded_box(polished, width):
    card = polished[f"spa@{width}"]["one"]
    assert card["gaps"] == [] and card["firstMargin"] == "12px"
    assert card["outerRadii"] == ["9px", "9px"]


# ------------------------------------------------------------ ticket D2-B: layout
#
# docs/reports/DISEASE_PAGE_POLISH.md fixes 2.1 to 2.6, with Kashish's decision 2 A (3 Dec): the New clues tab keeps
# its place as the third tab and is marked by a small star, a thin dividing line and navy when open. No
# new words and no count changes (G16 owns the counts). First the server's HTML, then a real browser at
# 360, 390 and 1280 px, opened the same way as D2-A's checks above.

D2B_LINE = disease_page.DISEASE_LINE


def _at(page, needle):
    at = page.find(needle)
    assert at >= 0, needle
    return at


@pytest.mark.parametrize("slug", [SLUGS[PAH], SLUGS[FRAGILE_X], KEPT_SLUG])
def test_d2b_the_top_blocks_come_name_line_description_tiles_tabs(site, slug):
    _, page = get(site, "/disease/" + slug)
    order = [_at(page, "<h1"), _at(page, D2B_LINE), _at(page, 'id="about"'), _at(page, 'id="tiles"'),
             _at(page, 'id="tabs"')]
    assert order == sorted(order), order


def test_d2b_an_unlisted_page_says_so_under_the_description_and_above_the_tiles(site):
    _, page = get(site, "/disease/" + KEPT_SLUG)
    assert _at(page, 'id="about"') < _at(page, 'class="unlisted"') < _at(page, 'id="tiles"')


@pytest.mark.parametrize("slug", [SLUGS[PAH], KEPT_SLUG])
def test_d2b_print_and_how_we_know_come_after_the_last_panel(site, slug):
    _, page = get(site, "/disease/" + slug)
    order = [_at(page, 'id="panel-clues"'), _at(page, 'id="proteins"'), _at(page, 'id="how-we-know"'),
             _at(page, 'data-slot="left-out"')]
    assert order == sorted(order), order
    # Ticket R2-STYLE (MAIN 14): Print, Share and New search appear once, under the summary. The foot row is gone.
    assert 'id="print-page"' not in page and page.count(NEW_SEARCH_LINK) == 1
    assert _at(page, 'id="print-page-top"') < _at(page, 'id="tiles"') < _at(page, 'id="panel-clues"')


NEW_SEARCH_LINK = 'class="ghost-btn new-search"'


def test_d2b_each_tab_reads_name_space_number_and_holds_a_name_part(site):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension")
    assert text_of(element(page, "tab-approved")) == "Approved (11)"  # G16: the main list only
    assert text_of(element(page, "tab-trials")) == "In trials (79)"
    assert re.fullmatch(r"New clues \(\d+\)", text_of(element(page, "tab-clues")))  # D2-I: the server says the number
    for one in ("approved", "trials", "clues"):
        tab = element(page, "tab-" + one)
        assert tab.count('<span class="tab-name">') == 1, one
        assert '<span class="tab-count" data-part="count">' in tab, one


def test_d2b_the_new_clues_tab_and_its_rail_link_carry_one_hidden_star_and_no_dashes(site):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension")
    clue = element(page, "tab-clues")
    assert clue.count("<svg") == 1 and re.search(r'<svg class="star"[^>]*aria-hidden="true"', clue)
    for one in ("approved", "trials"):
        assert "<svg" not in element(page, "tab-" + one), one
    rail = re.search(r'<a class="clue"[^>]*>.*?</a>', page).group(0)
    assert rail.count("<svg") == 1 and 'aria-hidden="true"' in rail
    assert "dashed" not in disease_page.NEW_CSS  # no dashed edge on the tab or the rail link


def test_d2b_show_more_and_the_source_share_one_row_in_the_markup(site):
    _, page = get(site, "/disease/pulmonary-arterial-hypertension")
    foot = re.search(r'<div class="about-foot">(.*?)</div>', element(page, "disease-about")).group(1)
    assert 'id="about-more"' in foot and "Source: Open Targets" in foot


def test_d2b_with_no_script_the_description_and_names_show_whole_and_print_is_hidden():
    css = disease_page.NOSCRIPT_CSS
    assert ".print-line" in css
    assert ".about .about-text,.about .also-called{display:block!important" in css


D2B_SHOW = {"pah": SLUGS[PAH], "hpah": SLUGS[HPAH], "fx": SLUGS[FRAGILE_X], "empty": KEPT_SLUG}
D2B_WIDTHS = [360, 390, 1280]
D2B_PHONES = [360, 390]
# Ticket FIRST1 (Kashish, 9 Dec): 0 approved and 1 or more in trials, so these two open on In trials.
D2B_OPENS_ON_TRIALS = {"hpah", "fx"}

D2B_MEASURE = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const pages = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const FONT = fs.readFileSync(process.argv[3]);
const SITE = "http://moonlight.test";

async function open(browser, name, width, script) {
  const context = await browser.newContext({ viewport: { width, height: 780 }, javaScriptEnabled: script });
  await context.route("**/*", route => {
    const url = route.request().url();
    if (url.endsWith(".woff2")) return route.fulfill({ contentType: "font/woff2", body: FONT });
    if (url.startsWith(SITE + "/page")) return route.fulfill({ contentType: "text/html; charset=utf-8", body: pages[name] });
    return route.abort();
  });
  const page = await context.newPage();
  await page.goto(SITE + "/page");
  await page.waitForTimeout(300);
  await page.evaluate("document.fonts.ready");
  await page.waitForTimeout(100);
  return { page, context };
}

const READ = `(() => {
  const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
  const css = (el, p) => getComputedStyle(el)[p];
  const box = (el) => { if (!el) return null; const b = el.getBoundingClientRect();
    return { top: Math.round((b.top + scrollY) * 10) / 10, bottom: Math.round((b.bottom + scrollY) * 10) / 10,
             left: Math.round(b.left), right: Math.round(b.right), h: Math.round(b.height * 10) / 10, w: Math.round(b.width) }; };
  const shown = (el) => !!el && el.getBoundingClientRect().height > 0 && css(el, "display") !== "none";
  const out = {};
  const line = [...$("#found").children].find(e => e.matches("p.muted"));
  out.blocks = { h1: box($("h1")), line: box(line), about: box($("#about")), unlisted: box($(".unlisted")),
    tiles: box($("#tiles")), firstTabLine: box($("#first-tab-line")), topActions: box($(".top-actions")), topPos: css($(".top-actions"), "position"), tabs: box($("#tabs")), how: box($("#how-we-know")), proteins: box($("#proteins")),
    leftOut: box($('[data-slot="left-out"]')), print: box($("#print-page-top")), newSearch: box($(".new-search")),
    lastPanel: Math.max(...["panel-approved", "panel-trials", "panel-clues"].map(id => box($("#" + id)).bottom)) };
  out.margins = { how: css($("#how-we-know"), "marginTop"), proteins: $("#proteins") && css($("#proteins"), "marginTop"),
    leftOut: css($('[data-slot="left-out"]'), "marginTop") };
  out.tabList = $$("#tabs .tab").map(t => {
    const n = t.querySelector(".tab-name");
    return { id: t.id, h: box(t).h, nameH: n ? Math.round(n.getBoundingClientRect().height * 10) / 10 : null,
      lineH: parseFloat(css(t, "lineHeight")), border: css(t, "borderTopStyle"), bg: css(t, "backgroundColor"),
      color: css(t, "color"), stars: t.querySelectorAll('svg[aria-hidden="true"]').length,
      starShown: [...t.querySelectorAll("svg")].filter(s => s.getBoundingClientRect().width > 0).length,
      text: t.textContent.replace(/\s+/g, " ").trim(), selected: t.getAttribute("aria-selected") };
  });
  const clue = $("#tab-clues");
  out.divider = clue ? getComputedStyle(clue, "::before").backgroundColor : null;
  out.dividerWidth = clue ? getComputedStyle(clue, "::before").width : null;
  const text = $("#disease-description"), names = $("#disease-also-called"), more = $("#about-more");
  out.fold = text && $("#disease-about") && !$("#disease-about").hidden ? {
    lines: Math.round(text.clientHeight / parseFloat(css(text, "lineHeight"))),
    whole: text.scrollHeight <= text.clientHeight + 1,
    moreShown: shown(more), namesShown: shown(names), namesHave: !!names.textContent.trim(),
    more: box(more), source: box($(".about-source")), expanded: more.getAttribute("aria-expanded") } : null;
  const crumb = $(".crumbs li:last-child");
  out.described = { aboutShown: shown($("#disease-about")), sourceShown: shown($(".about-source")),
    moreShown: shown($("#about-more")), namesShown: shown($("#disease-also-called")) };
  out.crumb = { w: crumb.getBoundingClientRect().width, text: crumb.textContent.trim() };
  out.printShown = shown($(".print-line"));
  out.proteinRows = $$("#proteins .plist")[0] ? [...$$("#proteins .plist")[0].querySelectorAll(".prow")].map(row => {
    const name = row.querySelector(".pname"), ev = row.querySelector(".protein-evidence");
    return { name: box(name), ev: box(ev) };
  }) : [];
  out.overflow = document.documentElement.scrollWidth > window.innerWidth;
  return out;
})()`;

const EMPTY = `(() => {
  const css = (el, p) => getComputedStyle(el)[p];
  const look = (boxEl, textEl) => ({ border: css(boxEl, "borderTopWidth") + " " + css(boxEl, "borderTopStyle") + " " + css(boxEl, "borderTopColor"),
    background: css(boxEl, "backgroundColor"), radius: css(boxEl, "borderTopLeftRadius"), padding: css(boxEl, "paddingTop") + " " + css(boxEl, "paddingLeft"),
    size: css(textEl, "fontSize"), weight: css(textEl, "fontWeight"), family: css(textEl, "fontFamily"), color: css(textEl, "color"),
    text: textEl.textContent.trim() });
  const a = document.getElementById("approved-empty"), s = document.getElementById("studied-note");
  return { approved: look(a, a.querySelector("h3")), trials: look(s, s) };
})()`;

(async () => {
  const browser = await chromium.launch();
  const result = {};
  for (const name of Object.keys(pages)) {
    for (const width of [360, 390, 1280]) {
      const { page, context } = await open(browser, name, width, true);
      const one = { first: await page.evaluate(READ) };
      if (one.first.fold && one.first.fold.moreShown) {
        await page.click("#about-more");
        await page.waitForTimeout(100);
        one.opened = await page.evaluate(READ);
      }
      await page.click("#tab-clues");
      await page.waitForTimeout(100);
      one.clues = await page.evaluate(READ);
      await page.click("#tab-trials");
      await page.waitForTimeout(100);
      if (name === "empty") one.empty = await page.evaluate(EMPTY);
      await context.close();
      const off = await open(browser, name, width, false);
      one.noScript = await off.page.evaluate(READ);
      await off.context.close();
      result[name + "@" + width] = one;
    }
  }
  await browser.close();
  console.log(JSON.stringify(result));
})().catch(error => { console.error(error); process.exit(1); });
"""


@pytest.fixture(scope="module")
def laid_out(built, tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv(ot_copy.FILE_ENV, str(built["cut"]))
        ot_copy.forget()
        mp.setattr(fetch, "_post_json", _door_for_today(built["cut"]))
        mp.setattr(fetch, "_send", P4.refuse_http)
        mp.setattr(api, "_pages", disease_page.Pages.open(built["pages"]))
        mp.setattr(api, "_trials", trials.Trials.open())
        mp.setattr(api, "_today", lambda: TODAY)
        mp.delenv(api.REDIRECT_SETTING, raising=False)
        client = TestClient(api.app, follow_redirects=False)
        pages = {name: client.get("/disease/" + slug).text for name, slug in D2B_SHOW.items()}
        ot_copy.forget()
        api.forget_answers()
    folder = tmp_path_factory.mktemp("d2b")
    (folder / "pages.json").write_text(json.dumps(pages), encoding="utf-8")
    (folder / "measure.js").write_text(D2B_MEASURE, encoding="utf-8")
    run = subprocess.run([node, str(folder / "measure.js"), str(folder / "pages.json"), str(D2A_FONT)],
                         capture_output=True, text=True, timeout=900)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


@pytest.mark.parametrize("width", D2B_PHONES)
def test_d2b_on_pah_the_tiles_start_above_564_px_and_the_whole_tab_bar_is_on_the_first_screen(laid_out, width):
    blocks = laid_out[f"pah@{width}"]["first"]["blocks"]
    # R2-STYLE (MAIN 15): the action row sits above the tiles; the tab bar check below is what keeps the tabs on the first screen. Approved by Kashish.
    assert blocks["tiles"]["top"] < 564, blocks["tiles"]
    assert blocks["tabs"]["bottom"] <= 780, blocks["tabs"]  # 360 x 780 and 390 x 780 screens


@pytest.mark.parametrize("width", D2B_WIDTHS)
@pytest.mark.parametrize("name", list(D2B_SHOW))
def test_d2b_on_screen_the_blocks_come_in_the_new_order(laid_out, name, width):
    b = laid_out[f"{name}@{width}"]["first"]["blocks"]
    assert b["h1"]["bottom"] <= b["line"]["top"] <= b["about"]["top"] <= b["tiles"]["top"] < b["tabs"]["top"]
    assert b["lastPanel"] <= b["how"]["top"] < b["leftOut"]["top"]
    assert b["print"]["bottom"] <= b["tiles"]["top"]  # R2-STYLE: Print once, under the summary
    if b["proteins"]:
        assert b["proteins"]["bottom"] <= b["how"]["top"]


@pytest.mark.parametrize("width", D2B_WIDTHS)
@pytest.mark.parametrize("name", list(D2B_SHOW))
def test_d2b_one_16_px_step_in_the_top_part_and_40_px_before_each_section(laid_out, name, width):
    shown = laid_out[f"{name}@{width}"]["first"]
    b = shown["blocks"]
    above = b["unlisted"] or b["about"]
    if not above["h"]:  # no description and no names: the line under the name is the block above
        above = b["line"]
    if b["topPos"] == "absolute":  # UI2: on a phone the pair is two links on the crumb line: no room of its own
        assert round(b["tiles"]["top"] - above["bottom"]) == 16, (above, b["tiles"])
    else:  # UI2: the bordered pair sits in this gap, so the 16 px step is kept on both sides of that row.
        assert round(b["topActions"]["top"] - above["bottom"]) == 16, (above, b["topActions"])
        assert round(b["tiles"]["top"] - b["topActions"]["bottom"]) == 16, (b["topActions"], b["tiles"])
    if b["firstTabLine"]:  # FIRST1 (Kashish, 9 Dec): 16 px from the tiles to the line, and from the line to the tabs
        assert round(b["firstTabLine"]["top"] - b["tiles"]["bottom"]) == 16, (b["tiles"], b["firstTabLine"])
        assert round(b["tabs"]["top"] - b["firstTabLine"]["bottom"]) == 16, (b["firstTabLine"], b["tabs"])
    else:
        assert round(b["tabs"]["top"] - b["tiles"]["bottom"]) == 16, (b["tiles"], b["tabs"])
    assert bool(b["firstTabLine"]) == (name in D2B_OPENS_ON_TRIALS), name
    for key, margin in shown["margins"].items():
        if margin is not None:
            assert margin == "40px", key


@pytest.mark.parametrize("width", D2B_WIDTHS)
@pytest.mark.parametrize("name", list(D2B_SHOW))
def test_d2b_the_three_tabs_stay_one_height_and_no_name_wraps(laid_out, name, width):
    for state in ("first", "clues"):
        tabs = laid_out[f"{name}@{width}"][state]["tabList"]
        assert [t["id"] for t in tabs] == ["tab-approved", "tab-trials", "tab-clues"]
        assert len({t["h"] for t in tabs}) == 1, tabs
        for t in tabs:
            assert t["nameH"] is not None and t["nameH"] < 1.5 * t["lineH"], t


@pytest.mark.parametrize("width", D2B_WIDTHS)
@pytest.mark.parametrize("name", list(D2B_SHOW))
def test_d2b_the_new_clues_tab_has_a_star_a_thin_line_no_dashes_and_turns_navy_when_open(laid_out, name, width):
    shown = laid_out[f"{name}@{width}"]
    shut = {t["id"]: t for t in shown["first"]["tabList"]}
    opened = {t["id"]: t for t in shown["clues"]["tabList"]}
    for tabs in (shut, opened):
        assert all(t["border"] != "dashed" for t in tabs.values())
        assert tabs["tab-clues"]["stars"] == 1 and tabs["tab-clues"]["starShown"] == 1
        assert tabs["tab-approved"]["stars"] == 0 and tabs["tab-trials"]["stars"] == 0
    assert shown["first"]["dividerWidth"] == "1px"  # the thin line beside New clues
    # FIRST1 (Kashish, 9 Dec): a page that opens on In trials has In trials open; the rest open on Approved.
    first = "tab-trials" if name in D2B_OPENS_ON_TRIALS else "tab-approved"
    assert shut[first]["bg"] == "rgb(40, 125, 124)"  # an open fact tab stays teal
    assert opened["tab-clues"]["selected"] == "true"
    assert opened["tab-clues"]["bg"] == "rgb(16, 31, 49)"  # navy when open
    assert opened["tab-clues"]["color"] == "rgb(255, 255, 255)"
    assert shut["tab-clues"]["bg"] != "rgb(16, 31, 49)"


@pytest.mark.parametrize("width", D2B_PHONES)
@pytest.mark.parametrize("name", ["pah", "hpah"])  # fragile X shows no description (D2-F): see below
def test_d2b_on_a_phone_the_description_folds_at_three_lines_with_show_more_beside_the_source(laid_out, name, width):
    shown = laid_out[f"{name}@{width}"]
    fold = shown["first"]["fold"]
    assert fold and fold["lines"] <= 3 and not fold["whole"], fold
    assert fold["moreShown"] and fold["expanded"] == "false"
    if fold["namesHave"]:
        assert fold["namesShown"] is False  # "Also called" waits behind "Show more"
    more, source = fold["more"], fold["source"]
    assert more["top"] < source["bottom"] and source["top"] < more["bottom"], (more, source)  # one row
    opened = shown["opened"]["fold"]
    assert opened["whole"] and opened["expanded"] == "true"
    if opened["namesHave"]:
        assert opened["namesShown"] is True


@pytest.mark.parametrize("width", D2B_PHONES)
def test_d2b_names_alone_behind_the_fold_still_get_a_show_more(laid_out, width):
    # Every phone page with names but a short description must still offer "Show more".
    for name in D2B_SHOW:
        fold = laid_out[f"{name}@{width}"]["first"]["fold"]
        if fold and fold["namesHave"]:
            assert fold["moreShown"], name


@pytest.mark.parametrize("width", D2B_WIDTHS)
@pytest.mark.parametrize("name", ["pah", "hpah"])  # fragile X shows no description (D2-F): see below
def test_d2b_with_no_script_the_description_shows_whole_and_print_is_not_drawn(laid_out, name, width):
    off = laid_out[f"{name}@{width}"]["noScript"]
    assert off["fold"]["whole"], off["fold"]
    if off["fold"]["namesHave"]:
        assert off["fold"]["namesShown"]
    assert off["printShown"] is False


@pytest.mark.parametrize("width", D2B_PHONES)
def test_d2b_on_a_phone_the_last_crumb_is_kept_for_screen_readers_only(laid_out, width):
    crumb = laid_out[f"pah@{width}"]["first"]["crumb"]
    assert crumb["w"] <= 1 and crumb["text"] == "Pulmonary arterial hypertension"
    assert laid_out["pah@1280"]["first"]["crumb"]["w"] > 1


@pytest.mark.parametrize("name", ["pah", "hpah", "fx"])
def test_d2b_on_a_wide_screen_proteins_sit_in_two_fixed_columns(laid_out, name):
    rows = [r for r in laid_out[f"{name}@1280"]["first"]["proteinRows"] if r["ev"]]
    assert rows, name
    for r in rows:
        assert abs(r["ev"]["top"] - r["name"]["top"]) <= 4, r  # side by side, not stacked
        assert r["ev"]["left"] >= r["name"]["right"], r
    assert len({r["ev"]["left"] for r in rows}) == 1  # one fixed column
    for width in D2B_PHONES:  # phones keep the stacked row
        for r in laid_out[f"{name}@{width}"]["first"]["proteinRows"]:
            if r["ev"]:
                assert r["ev"]["top"] >= r["name"]["bottom"] - 1, r


@pytest.mark.parametrize("width", D2B_WIDTHS)
def test_d2b_an_empty_in_trials_tab_looks_like_an_empty_approved_tab(laid_out, width):
    empty = laid_out[f"empty@{width}"]["empty"]
    assert empty["trials"]["text"] == "No medicine in this data is being studied for this disease."
    for key in ("border", "background", "radius", "padding", "size", "weight", "family", "color"):
        assert empty["trials"][key] == empty["approved"][key], key


@pytest.mark.parametrize("width", D2B_WIDTHS)
@pytest.mark.parametrize("name", list(D2B_SHOW))
def test_d2b_no_page_is_wider_than_its_screen(laid_out, name, width):
    for state in ("first", "clues", "noScript"):
        assert laid_out[f"{name}@{width}"][state]["overflow"] is False, state


@pytest.mark.parametrize("width", D2B_WIDTHS)
def test_d2b_fragile_x_keeps_its_description_hidden_in_the_new_layout(site, laid_out, width):
    # Ticket D2-F (Kashish's decision 5 A): fragile X shows no description and no source line. The new
    # order must not bring it back: not in the server's HTML, not on screen, with or without the script.
    _, page = get(site, "/disease/" + SLUGS[FRAGILE_X])
    assert "hidden" in opening_tag(page, "disease-about")
    assert element(page, "disease-description").count(">") == 2 and "</p>" in element(page, "disease-description")
    assert text_of(element(page, "disease-description")) == ""
    for state in ("first", "noScript"):
        shown = laid_out[f"fx@{width}"][state]
        assert shown["described"]["aboutShown"] is False, state
        assert shown["described"]["sourceShown"] is False, state
        assert shown["described"]["moreShown"] is False, state
        assert shown["described"]["namesShown"] is True, state  # its "Also called" names stay (D2-F)
        b = shown["blocks"]
        assert b["h1"]["bottom"] <= b["line"]["top"] < b["tiles"]["top"] < b["tabs"]["top"], state
