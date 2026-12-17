"""Ticket FIXR: the rest of AUDIT-V2's fixes. One test per item (V8 to V28; V31 is reported, see below).

Medicine page
 1. V8  doxapram: an empty main Approved list draws no intro sentence; the folds follow; the tile counts the folds'
        rows (ticket COUNT1, 17 Dec 2026; it was 0).
 2. V9  imatinib: a group of one protein is that protein's plain row, never "1 proteins that work as one".
 3. V11 on paper all three tabs print: Approved and In trials their default rows, New clues its rows when they were
        loaded, otherwise its heading only.
 4. V14 migalastat: In trials with 0 rows says L24 "No trials are listed for {name}." in place of its intro.
 5. V20 the New clues panel keeps its height while its rows load.
 6. V21 the "BCR" link is at least 44 px wide (a plain row and inside an open group).
Expanded access
 7. V18 "Tap to open" on the box never prints.
 8. V19 /expanded-access: "By department" hides when the filter leaves no chip.
Other pages
 9. V22 /corrections at 1001 px and wider: a row with no C-number shows a muted dash in its Correction cell.
10. V23 /search with no result: "Proteins, A to Z" (protein_page.PX1) while protein pages are on.
11. V24 a disease page's breadcrumb is the heading's display name.
12. V25 a trial card says "Starts {year}" (L26) when its start year is after the register's read year, or it is
        Not yet recruiting.
13. V26 44 px taps: "Source record" on /corrections cards (320 and 390), the footer links (same look), "Terms".
Chat
14. V27 the claim check tries the fixed list of US spellings on a miss, and nothing beyond it (the list here; imatinib
        and chronic myeloid leukaemia on the small site in test_fixr_claim_v27.py).
Words: L24 and L26 are words.json rows, signed Shreshth 2026-12-17 (SIGN1).

The browser checks use node's Playwright (skipped where it is not installed); nothing reaches the network.
"""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

from moonlight import (corrections_page, disease_page, expanded_access_box, medicine_page, one_search,
                       privacy_page, protein_page, trials_page)

from test_medicine_pages_med3 import RECORD, _entry, _row, element, strip_inert, text_of

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORDS = ROOT / "moonlight" / "words.json"


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def _browser(tmp_path, pages, body):
    """Run `body` (the inside of an async function given `browser` and `pages`, a name -> file path map) in Chromium;
    what it returns comes back as JSON. Pages are served at http://fixr.test/<name> with every other request refused,
    except what `body` routes itself."""
    node = _node()
    files = {}
    for name, text in pages.items():
        path = tmp_path / (name.replace("/", "_") + ".html")
        path.write_text(text, encoding="utf-8")
        files[name] = str(path)
    script = ("const { chromium } = require('playwright'); const fs = require('fs');\n"
              "(async () => { const browser = await chromium.launch(); const pages = JSON.parse(process.argv[1]);\n"
              "const out = await (async () => {" + body + "})();\n"
              "console.log(JSON.stringify(out)); await browser.close(); })()"
              ".catch(e => { console.error(e); process.exit(1); });")
    run = subprocess.run([node, "-e", script, json.dumps(files)], capture_output=True, text=True, timeout=300,
                         cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


# A tab of Chromium at a width with every request to http://fixr.test answered from the pages and the clue rows.
_OPEN = r"""
async function open(width, name, opts) {
  opts = opts || {};
  const context = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: opts.scheme || 'light' });
  const tab = await context.newPage();
  let release = null; const held = new Promise(r => { release = r; });
  await tab.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.host !== 'fixr.test') return route.abort();
    if (url.pathname === '/api/medicine-clues') {
      if (opts.hold) await held;
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(opts.clues) });
    }
    const page = pages[url.pathname.slice(1)];
    if (!page) return route.fulfill({ status: 404, body: '' });
    return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: fs.readFileSync(page, 'utf-8') });
  });
  await tab.goto('http://fixr.test/' + name, { waitUntil: 'load' });
  return { tab, release };
}
"""


def _medicine(**extra):
    """A made-up medicine with an Approved list, an In trials list, two proteins (one a link) and New clues."""
    approved = [_entry("MONDO_0000001", "d-one", "Disease one"), _entry("MONDO_0000002", "d-two", "Disease two")]
    trials = [_entry("MONDO_0000003", "d-three", "Disease three", trial_phase="Phase 2", study_total=3)]
    row = _row(approved=approved, trials=trials, **extra)
    row["clues"] = [{"disease_id": "MONDO_0000009", "disease_slug": "d-nine", "disease_name": "clue disease nine",
                     "disease_level": "listed", "proteins": [{"symbol": "BCR", "direction": "down"}]}]
    return row


def _clues(row):
    return medicine_page.clues_answer(row)


# ---------------------------------------------------------------- 1. V8

def test_v8_an_empty_main_approved_list_draws_no_intro_and_the_folds_follow():
    doxapram = _row(approved=[_entry("MONDO_0005087", "respiratory-system-disorder", "Respiratory system disorder")],
                    wide=["MONDO_0005087"],
                    trials=[_entry("MONDO_0002258", "apnea", "Apnea", trial_phase="Phase 3", study_total=1)])
    page = medicine_page.render(doxapram, RECORD)
    panel = element(page, "panel-approved")
    assert medicine_page.W56 not in panel and 'class="tab-words"' not in panel
    # The folds follow directly: after the doctor line comes the empty main list and the first fold, nothing else.
    after = panel.split(f'<p class="doctor-line">{medicine_page.DOCTOR_LINE}</p>', 1)[1]
    assert re.match(r'<div class="cards" id="approved-cards"></div><details class="wider-box" id="wider-box">', after)
    assert text_of(element(page, "tab-approved")) == "1 Approved"  # COUNT1: the wider-group row (was "0 Approved")
    # A main list with a row keeps its intro.
    assert medicine_page.W56 in element(medicine_page.render(_medicine(), RECORD), "panel-approved")


# ---------------------------------------------------------------- 2. V9

def test_v9_a_group_of_one_protein_is_its_plain_row():
    bcr = {"id": "ENSG00000186716", "symbol": "BCR", "direction": "down", "piece_of_machine": True, "machine": "m1"}
    abl = {"id": "ENSG00000097007", "symbol": "ABL1", "direction": "down"}
    row = _row(approved=[_entry("MONDO_0011996", "cml", "Chronic myeloid leukemia")], proteins=[abl, bcr])
    row["extra"]["protein_names"] = {bcr["id"]: "BCR activator of RhoGEF and GTPase"}
    section = element(medicine_page.render(row, RECORD), "proteins")
    assert "1 proteins" not in section and "Show the 1" not in section and 'data-kind="group"' not in section
    rows = re.findall(r'<div class="prow" data-kind="one"><p class="pname"><b>(\w+)</b>', section)
    assert rows == ["ABL1", "BCR"]
    assert "BCR activator of RhoGEF and GTPase" in section
    # Two pieces stay one group.
    two = _row(proteins=[dict(bcr), dict(bcr, id="ENSG2", symbol="ABL1")])
    assert "2 proteins that work as one" in medicine_page.proteins_section(two)


# ---------------------------------------------------------------- 3. V11

def test_v11_on_paper_every_tab_prints_and_new_clues_only_when_loaded(tmp_path):
    row = _medicine()
    page = medicine_page.render(row, RECORD)
    seen = _browser(tmp_path, {"medicine/x": page}, _OPEN + r"""
      const read = tab => tab.evaluate(() => {
        const shown = el => !!el && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
        return ['approved', 'trials', 'clues'].map(name => {
          const panel = document.getElementById('panel-' + name);
          const head = panel.querySelector('h2');
          return { name, shown: shown(panel), head: head && shown(head) ? head.innerText.trim() : null,
                   rows: [...panel.querySelectorAll('.card, li.trow')].filter(shown).length,
                   text: panel.innerText.trim() };
        });
      });
      const clues = %s;
      let { tab } = await open(390, 'medicine/x', { clues });
      await tab.emulateMedia({ media: 'print' });
      const unloaded = await read(tab);
      await tab.emulateMedia({ media: 'screen' });
      await tab.click('#tab-clues'); await tab.waitForSelector('#clue-rows li');
      await tab.click('#tab-approved');
      await tab.emulateMedia({ media: 'print' });
      const loaded = await read(tab);
      return { unloaded, loaded };
    """ % json.dumps(_clues(row)))
    for state in ("unloaded", "loaded"):
        by = {p["name"]: p for p in seen[state]}
        assert all(p["shown"] for p in seen[state]), seen[state]
        assert [by[n]["head"] for n in ("approved", "trials", "clues")] == ["Approved", "In trials", "New clues"]
        assert by["approved"]["rows"] == 2 and by["trials"]["rows"] == 1
    assert seen["unloaded"][2]["rows"] == 0 and seen["unloaded"][2]["text"] == "New clues"
    assert seen["loaded"][2]["rows"] == 1


# ---------------------------------------------------------------- 4. V14

def test_v14_no_trials_says_l24_in_place_of_the_intro():
    migalastat = _row(approved=[_entry("MONDO_0010526", "fabry-disease", "Fabry disease")])
    migalastat.update(name="Migalastat")
    panel = element(medicine_page.render(migalastat, RECORD), "panel-trials")
    assert medicine_page.NO_TRIALS == "No trials are listed for {name}."
    assert '<p class="tab-words">No trials are listed for Migalastat.</p>' in panel
    assert medicine_page.M7 not in panel and medicine_page.TRIALS_LIVE_LINE not in panel
    # With rows, the intro stays.
    with_rows = element(medicine_page.render(_medicine(), RECORD), "panel-trials")
    assert medicine_page.M7 in with_rows and "No trials are listed" not in with_rows


# ---------------------------------------------------------------- 5. V20

def test_v20_the_new_clues_panel_keeps_its_height_while_rows_load(tmp_path):
    row = _medicine()
    page = medicine_page.render(row, RECORD)
    seen = _browser(tmp_path, {"medicine/x": page}, _OPEN + r"""
      const clues = %s;
      const { tab, release } = await open(390, 'medicine/x', { clues, hold: true });
      const before = await tab.evaluate(() => document.getElementById('panel-approved').getBoundingClientRect().height);
      await tab.click('#tab-clues');
      await tab.waitForTimeout(150);
      const loading = await tab.evaluate(() => document.getElementById('panel-clues').getBoundingClientRect().height);
      release();
      await tab.waitForSelector('#clue-rows li');
      const after = await tab.evaluate(() => ({ min: document.getElementById('panel-clues').style.minHeight,
                                                busy: document.getElementById('panel-clues').getAttribute('aria-busy') }));
      return { before, loading, after };
    """ % json.dumps(_clues(row)))
    assert seen["before"] > 100
    assert seen["loading"] >= seen["before"] - 1, seen
    assert seen["after"] == {"min": "", "busy": None}, seen


# ---------------------------------------------------------------- 6. V21

def test_v21_the_bcr_link_is_44_px_wide_in_a_row_and_in_an_open_group(tmp_path):
    bcr = {"id": "ENSG00000186716", "symbol": "BCR", "direction": "down", "piece_of_machine": True, "machine": "m1"}
    group = [dict(bcr, machine="m2"), {"id": "ENSG00000097007", "symbol": "ABL1", "direction": "down",
                                       "piece_of_machine": True, "machine": "m2"}]
    links = {bcr["id"]: "bcr", "ENSG00000097007": "abl1"}
    page = medicine_page.render(_row(approved=[_entry("MONDO_0011996", "cml", "CML")], proteins=[bcr]), RECORD,
                                protein_links=links)
    grouped = medicine_page.render(_row(approved=[_entry("MONDO_0011996", "cml", "CML")], proteins=group), RECORD,
                                   protein_links=links)
    seen = _browser(tmp_path, {"one": page, "group": grouped}, _OPEN + r"""
      const out = {};
      for (const name of ['one', 'group']) for (const width of [320, 390, 1280]) {
        const { tab } = await open(width, name, { clues: { rows: [], ending: '', one_protein: null } });
        await tab.evaluate(() => document.querySelectorAll('details.machine').forEach(d => d.open = true));
        out[name + '@' + width] = await tab.evaluate(() => [...document.querySelectorAll('#proteins a[href="/protein/bcr"]')]
          .map(a => { const r = a.getBoundingClientRect(); return { w: r.width, h: r.height }; }));
      }
      return out;
    """)
    for where, boxes in seen.items():
        assert len(boxes) == 1, where
        assert boxes[0]["w"] >= 44 and boxes[0]["h"] >= 44, (where, boxes)


# ---------------------------------------------------------------- 7. V18

def test_v18_tap_to_open_on_the_expanded_access_box_never_prints(tmp_path):
    from moonlight import expanded_access as ea
    data = ea.current()
    here = expanded_access_box.Here("disease", ("MONDO_X",), "X", {}, {})
    box = expanded_access_box.box(list(data.entries[:3]), here, data.pin_date)
    page = f'<!doctype html><html><head><style>{expanded_access_box.CSS}</style></head><body>{box}</body></html>'
    seen = _browser(tmp_path, {"box": page}, _OPEN + r"""
      const out = {};
      for (const width of [390, 1280]) {
        const { tab } = await open(width, 'box', {});
        const read = () => tab.evaluate(() => [...document.querySelectorAll('.eab-tap')]
          .filter(el => el.getClientRects().length > 0).map(el => el.textContent));
        out['screen@' + width] = await read();
        await tab.emulateMedia({ media: 'print' });
        out['paper@' + width] = await read();
        await tab.evaluate(() => { document.getElementById('expanded-access').open = true; });
        out['paper-open@' + width] = await read();
      }
      return out;
    """)
    assert seen["screen@1280"] == [disease_page.TAP_OPEN]  # the screen is as it was
    for key, shown in seen.items():
        if key.startswith("paper"):
            assert shown == [], (key, shown)


# ---------------------------------------------------------------- 8. V19

def test_v19_by_department_hides_when_the_filter_leaves_no_chip(tmp_path):
    from moonlight import expanded_access as ea
    from moonlight import expanded_access_page as eap
    from tests.test_expanded_access_ea1 import _listed_site
    data = ea.current()
    page = eap.page(data, _listed_site(data))
    seen = _browser(tmp_path, {"ea": page}, _OPEN + r"""
      const { tab } = await open(390, 'ea', {});
      const by = () => tab.evaluate(() => { const el = document.getElementById('ea-by');
        return { label: el.getClientRects().length > 0, chips: [...document.querySelectorAll('[data-ea-chip]')].filter(li => !li.hidden).length }; });
      const first = await by();
      await tab.fill('#ea-q', 'zzqqxxnothing'); const none = await by();
      await tab.fill('#ea-q', 'duchenne'); const some = await by();
      await tab.fill('#ea-q', ''); const back = await by();
      return { first, none, some, back };
    """)
    assert seen["first"]["label"] and seen["first"]["chips"] > 0
    assert seen["none"] == {"label": False, "chips": 0}, seen
    assert seen["some"]["label"] and seen["some"]["chips"] > 0, seen
    assert seen["back"] == seen["first"]


# ---------------------------------------------------------------- 9. V22 and 13 (/corrections)

def _corrections(monkeypatch):
    from moonlight import expanded_access as ea
    monkeypatch.setenv(ea.SETTING, "1")  # EA1's rows are rows with no C-number
    page = corrections_page.page_html()
    assert '<td class="ident"></td>' in page
    return page


def test_v22_a_row_with_no_c_number_shows_a_muted_dash_on_the_wide_table(tmp_path, monkeypatch):
    page = _corrections(monkeypatch)
    seen = _browser(tmp_path, {"corrections": page}, _OPEN + r"""
      const out = {};
      for (const width of [390, 1000, 1001, 1440]) {
        const { tab } = await open(width, 'corrections', {});
        out[width] = await tab.evaluate(() => {
          const cell = [...document.querySelectorAll('td.ident')].find(td => !td.textContent.trim());
          const dash = getComputedStyle(cell, '::before');
          const muted = getComputedStyle(document.documentElement).getPropertyValue('--muted').trim();
          const probe = document.createElement('span'); probe.style.color = muted; document.body.append(probe);
          return { shown: cell.getClientRects().length > 0, content: dash.content, color: dash.color,
                   muted: getComputedStyle(probe).color, text: cell.textContent };
        });
      }
      return out;
    """)
    for width in ("1001", "1440"):
        got = seen[width]
        assert got["shown"] and got["content"].startswith('"–"') and got["color"] == got["muted"], (width, got)
        assert got["text"] == ""  # the dash is drawn, not written: no word in the page
    for width in ("390", "1000"):  # the cards: an empty first cell stays hidden
        assert not seen[width]["shown"], (width, seen[width])


def test_v26_source_record_on_the_corrections_cards_is_a_44_px_tap(tmp_path, monkeypatch):
    page = _corrections(monkeypatch)
    seen = _browser(tmp_path, {"corrections": page}, _OPEN + r"""
      const out = {};
      for (const width of [320, 390]) {
        const { tab } = await open(width, 'corrections', {});
        // The tap area: how far up and down from the link's middle a tap still lands on the link, and its width.
        out[width] = await tab.evaluate(() => [...document.querySelectorAll('td.source a')].slice(0, 20).map(a => {
          a.scrollIntoView({ block: 'center' }); const r = a.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
          const reach = dir => { let d = 0; while (d < 40) { const hit = document.elementFromPoint(x, y + dir * (d + 1));
            if (!hit || !a.contains(hit)) break; d += 1; } return d; };
          return [r.width, reach(-1) + reach(1) + 1]; }));
      }
      return out;
    """)
    for width, boxes in seen.items():
        assert boxes and all(w >= 44 and h >= 44 for w, h in boxes), (width, boxes[:3])


# ---------------------------------------------------------------- 10. V23

def test_v23_no_result_offers_proteins_a_to_z_while_protein_pages_are_on(monkeypatch):
    names = one_search.Names([one_search.Entry("disease", "MONDO_1", "asthma", "Asthma"),
                              one_search.Entry("medicine", "CHEMBL1", "aspirin", "Aspirin"),
                              one_search.Entry("protein", "ENSG1", "abl1", "ABL1")])
    monkeypatch.setenv("PROTEIN_PAGES_ENABLED", "1")
    page = one_search.answer_page(names, "zzqqxx")
    ways = element(page, "list")
    assert re.findall(r'<a href="([^"]*)">([^<]*)</a>', ways) == [
        ("/diseases", "Diseases, A to Z"), ("/medicines", medicine_page.M14), ("/proteins", protein_page.PX1)]
    monkeypatch.delenv("PROTEIN_PAGES_ENABLED")
    off = one_search.answer_page(one_search.Names(names.entries if hasattr(names, "entries") else [
        one_search.Entry("disease", "MONDO_1", "asthma", "Asthma"),
        one_search.Entry("medicine", "CHEMBL1", "aspirin", "Aspirin")]), "zzqqxx")
    assert "/proteins" not in element(off, "list") and protein_page.PX1 not in off


# ---------------------------------------------------------------- 11. V24

from test_disease_page_p6 import built, site  # noqa: E402,F401  (fixtures: the small built site)


def test_v24_the_breadcrumb_is_the_headings_display_name(site):  # noqa: F811
    for slug in ("rheumatoid-arthritis", "pulmonary-arterial-hypertension"):
        page = site.get(f"/disease/{slug}").text
        heading = text_of(element(page, "disease-title"))
        crumb = re.search(r'<span aria-current="page">([^<]*)</span>', element(page, "breadcrumb")).group(1)
        assert crumb == heading, (slug, crumb, heading)
    assert heading == "Pulmonary arterial hypertension"  # "Asthma" on the live page, as AUDIT-V2 found it


# ---------------------------------------------------------------- 12. V25

def _trial(year):
    return trials_page.Row("NCT00000001", "A trial", ("PHASE2",), year, ("France",), False,
                           "https://clinicaltrials.gov/study/NCT00000001", ("MONDO_1",))


def test_v25_starts_on_the_trials_page_when_the_start_year_is_after_the_read_year():
    assert trials_page.STARTS == "Starts {year}"
    assert trials_page.phase_and_year(_trial(2027), "2026-12-14") == "Phase 2 · Starts 2027"
    assert trials_page.phase_and_year(_trial(2026), "2026-12-14") == "Phase 2 · Started 2026"
    assert trials_page.phase_and_year(_trial(2019), "2026-12-14") == "Phase 2 · Started 2019"
    assert trials_page.phase_and_year(_trial(None), "2026-12-14") == "Phase 2"


def test_v25_starts_on_a_disease_pages_trial_card():
    def row(status, year, checked="2026-12-14"):
        card = {"studies": [{"nct_id": "NCT00000002", "status": status, "phases": ["PHASE3"], "start_year": year,
                             "url": "https://clinicaltrials.gov/study/NCT00000002"}], "trials_checked": checked}
        return text_of(re.search(r'<span class="phase-t">(.*?)</span>', disease_page._studies_holder(card, False)).group(1))
    assert row("Recruiting", 2027) == "Phase 3 · Starts 2027"
    assert row("Not yet recruiting", 2026) == "Phase 3 · Starts 2026"
    assert row("Not yet recruiting", 2025) == "Phase 3 · Starts 2025"
    assert row("Recruiting", 2026) == "Phase 3 · Started 2026"
    assert row("Finished", 2012) == "Phase 3 · Started 2012"
    assert row("Recruiting", 2027, checked=None) == "Phase 3 · Started 2027"  # no read date: only the status says


# ---------------------------------------------------------------- 13. V26 (footer and /privacy)

def test_v26_footer_links_are_44_px_tall_with_the_same_look_and_terms_is_44_px_wide(tmp_path):
    pages = {"privacy": privacy_page.render("0123456789ab", "https://doi.org/10.5281/x", "26.12"),
             "medicine": medicine_page.render(_medicine(), RECORD, fingerprint="0123456789ab",
                                              paper_url="https://doi.org/10.5281/x"),
             "corrections": corrections_page.page_html("0123456789ab", "https://doi.org/10.5281/x", "26.12")}
    # Every other page already has web/index.html's 44 px footer rule; /corrections carries only the footer's own CSS.
    assert corrections_page.FOOTER_TAP_CSS in pages["corrections"]
    for name, text in list(pages.items()):
        pages[name + "-before"] = text.replace(corrections_page.FOOTER_TAP_CSS, "")
    seen = _browser(tmp_path, pages, _OPEN + r"""
      const out = {};
      for (const name of ['privacy', 'medicine', 'corrections']) for (const width of [320, 390, 1280]) {
        const look = async which => { const { tab } = await open(width, which, { clues: { rows: [], ending: '', one_protein: null } });
          return tab.evaluate(() => ({
            links: [...document.querySelectorAll('.site-footer a')].map(a => { const r = a.getBoundingClientRect();
              return { text: a.textContent, w: r.width, h: r.height }; }),
            footer: document.querySelector('.site-footer').getBoundingClientRect().height,
            words: [...document.querySelectorAll('.site-footer a')].map(a => { const r = document.createRange();
              r.selectNodeContents(a); const b = r.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top)]; }),
            terms: (() => { const a = document.querySelector('.pv-contents a[href="#terms"]');
              if (!a) return null; const r = a.getBoundingClientRect(); return { w: r.width, h: r.height }; })() })); };
        out[name + '@' + width] = { now: await look(name), before: await look(name + '-before') };
      }
      return out;
    """)
    for where, got in seen.items():
        assert got["now"]["links"], where
        for link in got["now"]["links"]:
            assert link["h"] >= 44, (where, link)
        assert got["now"]["footer"] == got["before"]["footer"], where  # same look: the footer is no taller
        assert got["now"]["words"] == got["before"]["words"], where  # and every word sits where it sat
        if where.startswith("privacy"):
            assert got["now"]["terms"]["w"] >= 44 and got["now"]["terms"]["h"] >= 44, (where, got["now"]["terms"])


# ---------------------------------------------------------------- 14. V27

def test_v27_the_spelling_list_is_the_tickets_eleven_and_nothing_else():
    from moonlight import claim_check
    assert claim_check.us_spellings() == [
        ["aemia", "emia"], ["haem", "hem"], ["oedema", "edema"], ["oesophag", "esophag"], ["tumour", "tumor"],
        ["paediatric", "pediatric"], ["diarrhoea", "diarrhea"], ["coeliac", "celiac"], ["foetal", "fetal"],
        ["anaesth", "anesth"], ["gynaecolog", "gynecolog"]]
    assert claim_check.us_spelling("Chronic myeloid leukaemia") == "Chronic myeloid leukemia"
    assert claim_check.us_spelling("Haemolytic anaemia and oedema") == "Hemolytic anemia and edema"
    assert claim_check.us_spelling("Oesophageal tumour") == "Esophageal tumor"
    assert claim_check.us_spelling("leucaemia") == "leucemia"  # only the list's own parts change
    assert claim_check.us_spelling("chronic myeloid leukemia") == "chronic myeloid leukemia"


# ---------------------------------------------------------------- the words

def test_l24_and_l26_are_pending_v2_rows_and_no_other_word_is_new():
    rows = {r["key"]: r for r in json.loads(WORDS.read_text(encoding="utf-8"))}
    for key, text, log in (("medicine_page.NO_TRIALS", "No trials are listed for {name}.", "L24"),
                           ("trials_page.STARTS", "Starts {year}", "L26")):
        assert rows[key] == {"key": key, "file": "moonlight/" + key.split(".")[0] + ".py", "text": text,
                             "signed_by": "Shreshth", "signed_on": "2026-12-17", "log": log}  # SIGN1
    logs = [r.get("log") for r in rows.values() if r.get("signed_on") == "2026-12-17" and r.get("log") in ("L24", "L26")]
    assert sorted(logs) == ["L24", "L26"]
