"""Ticket FIX2: AUDIT-V2 re-check, the last two faults. In a real browser (node's Playwright; skipped where it is not
installed), nothing reaching the network.

1. V1. On paper a protein page's "Wide groups of diseases linked to it ({n})" box prints its rows under its heading,
   whether the fold was open or closed on screen, with scripts on and off. The main list still prints its first rows
   and "Showing k of n."; the screen is unchanged (the box closed, its rows hidden, no count).
2. V21, V26. A treatment-name link in an expanded access box row (.eab-med a) has a tap area at least 44 px tall (a
   pseudo-element, as /corrections "Source record"), at 390, day and night, on a disease page's box and a medicine
   page's box. Its look does not change: same text size, same line height, same row height as with the rule taken
   away, and the area does not reach a link in the row before or after it. A disease link in the same row keeps its
   own taps.

Screenshots go to FIX2_SHOTS when that is set.
"""

import json
import os
import re
import shutil
import subprocess

import pytest

from moonlight import disease_page, expanded_access as ea, expanded_access_box as box, medicine_page, protein_page
from moonlight import protein_science, protein_shape

import test_r2protein_protein_page as r2
from test_fixr_audit_v2 import _OPEN, _browser
from tests import test_expanded_access_box_ea2 as ea2

pytestmark = ea2.pytestmark
built = ea2.built
SHOTS = os.environ.get("FIX2_SHOTS", "")
DUCHENNE, PAH = "MONDO_0010679", ea2.PAH
VAMOROLONE, TREPROSTINIL = "NCT03863119", "NCT06939647"
WIDE = [(f"EFO_90{n:02d}", f"wide-group-{n}", f"Wide group {chr(65 + n)}") for n in range(6)]


# ---------------------------------------------------------------- 1. V1, the Wide groups box on paper

def _wide_page(mp):
    """ERBB2's 23 diseases (10 shown, then "Show more") and 6 wide groups, as the server draws the page."""
    mp.delenv(protein_shape.SETTING, raising=False)
    mp.delenv(protein_science.SETTING, raising=False)
    diseases = r2.DISEASES + WIDE
    row = r2._row(medicines=[(m["id"], r2.DIRECTIONS[m["id"]]) for m in r2.ERBB2_MEDICINES], diseases=diseases)
    row["diseases"] = [(d, n, n >= len(r2.DISEASES)) for n, (d, _s, _name) in enumerate(diseases)]
    return protein_page.render(row, r2.RECORD, medicines=r2._Medicines(r2.ERBB2_MEDICINES), pages=r2._Pages(diseases),
                               medicine_links={m["id"]: m["slug"] for m in r2.ERBB2_MEDICINES}, clue_count=0,
                               tab="diseases")


@pytest.fixture(scope="module")
def paper(tmp_path_factory):
    if not (shutil.which("pdftotext")):
        pytest.skip("needs pdftotext to read the printed pages")
    folder = tmp_path_factory.mktemp("fix2-print")
    with pytest.MonkeyPatch.context() as mp:
        page = _wide_page(mp)
    assert page.count('id="wide-box"') == 1 and page.count('id="wide-rows"') == 1
    return _browser(folder, {"protein/erbb2": page}, r"""
      const shots = process.env.FIX2_SHOTS || '', out = {};
      const shown = el => el.getClientRects().length > 0 && el.checkVisibility();
      const read = tab => tab.evaluate(() => {
        const shown = el => el.getClientRects().length > 0 && el.checkVisibility();
        const sum = document.querySelector('#wide-box>summary');
        return { heading: sum && shown(sum) ? sum.innerText.replace(/\s+/g, ' ').trim() : null,
                 wideRows: [...document.querySelectorAll('#wide-rows .trow')].filter(shown).map(li => li.innerText.trim()),
                 mainRows: [...document.querySelectorAll('#disease-rows .trow')].filter(shown).length,
                 rest: [...document.querySelectorAll('#diseases-rest .trow')].filter(shown).length,
                 showing: [...document.querySelectorAll('.showing-print')].filter(shown)
                   .map(el => el.innerText.replace(/\s+/g, ' ').trim()),
                 order: (() => { const s = document.querySelector('.showing-print'), b = document.getElementById('wide-box');
                   return s && b ? !!(s.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING) : null; })() };
      });
      for (const scripts of [true, false]) for (const fold of ['closed', 'open']) {
        const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, javaScriptEnabled: scripts });
        const tab = await context.newPage();
        await tab.route('**/*', route => {
          const url = new URL(route.request().url());
          if (url.host !== 'fixr.test') return route.abort();
          const page = pages[url.pathname.slice(1)];
          return page ? route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: fs.readFileSync(page, 'utf-8') })
                      : route.fulfill({ status: 404, body: '' });
        });
        await tab.goto('http://fixr.test/protein/erbb2', { waitUntil: 'load' });
        if (fold === 'open') await tab.click('#wide-box>summary');
        const key = (scripts ? 'on' : 'off') + '-' + fold;
        out[key] = { screen: await read(tab) };
        await tab.emulateMedia({ media: 'print' });
        out[key].paper = await read(tab);
        const pdf = process.argv[2] ? null : null;
        const file = require('path').join(require('os').tmpdir(), 'fix2-' + process.pid + '-' + key + '.pdf');
        await tab.pdf({ path: file, format: 'A4', printBackground: true });
        out[key].pdf = file;
        if (shots && key === 'on-closed') {
          await tab.pdf({ path: shots + '/protein-erbb2-print.pdf', format: 'A4', printBackground: true });
          await tab.screenshot({ path: shots + '/protein-erbb2-print.png', fullPage: true });
        }
        await context.close();
      }
      return out;
    """)


def _pdf_text(path):
    return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout


def test_v1_the_screen_is_unchanged(paper):
    closed = paper["on-closed"]["screen"]
    assert closed["wideRows"] == [] and closed["mainRows"] == 10 and closed["rest"] == 0
    assert closed["showing"] == []
    assert paper["on-open"]["screen"]["wideRows"] == [name for _i, _s, name in WIDE]


@pytest.mark.parametrize("key", ["on-closed", "on-open", "off-closed", "off-open"])
def test_v1_on_paper_the_wide_groups_box_prints_its_rows_under_its_heading(paper, key):
    seen = paper[key]["paper"]
    assert seen["mainRows"] == 10 and seen["rest"] == 0, key
    assert seen["showing"] == ["Showing 10 of 23."], key
    assert seen["heading"] == f"{protein_page.P4} (6)", key
    assert seen["wideRows"] == [name for _i, _s, name in WIDE], key
    assert seen["order"] is True, key
    # On the paper itself: the Showing line, then the heading with its count, then the 6 rows, in that order.
    # (pdftotext reads a disease row's name one letter at a time; joined without spaces, the letters are the name.)
    flat = re.sub(r"\s+", "", _pdf_text(paper[key]["pdf"]))
    at = [flat.index("Showing10of23."), flat.index(re.sub(r"\s+", "", f"{protein_page.P4} (6)"))]
    at += [flat.index(re.sub(r"\s+", "", name), at[1]) for _i, _s, name in WIDE]
    assert at == sorted(at), (key, at)


# ---------------------------------------------------------------- 2. V21, V26, the treatment link's tap area

def _boxes(built, tmp_path):
    """A real disease page (PAH, from the proof site) with Duchenne's box and with PAH's box, and a medicine page with
    a box whose treatment names link. On a medicine's own page no treatment name links (EA2), so its box here is drawn
    as for another medicine's page: the rows are the same records."""
    from fastapi.testclient import TestClient
    from moonlight import api, fetch, ot_copy, trials, trials_page, version
    cut, pages = built
    data = ea.current()
    listed = {d: (d.lower().replace("_", "-"), f"Name of {d}") for e in data.entries for d in e.disease_ids}
    meds = {m: m.lower() for e in data.entries for m in e.medicine_ids}
    with pytest.MonkeyPatch.context() as mp:
        file = tmp_path / "trials.sqlite"
        ea2.helper.write_trials(file)
        mp.setenv(ot_copy.FILE_ENV, str(cut))
        ot_copy.forget()
        mp.setattr(fetch, "_send", ea2.med3_site.P4.refuse_http)
        mp.setattr(version, "FINGERPRINT", "abcdef012345")
        mp.setattr(api, "_trials", trials.Trials.open(file))
        mp.setattr(api, "_pages", disease_page.Pages.open(pages))
        mp.setenv(trials_page.SETTING, "1")
        mp.setattr(api, "_today", lambda: __import__("datetime").date(2026, 12, 8))
        mp.delenv(ea.SETTING, raising=False)
        trials_page.forget()
        client = TestClient(api.app, follow_redirects=False)
        busy = client.get("/disease/pulmonary-arterial-hypertension?tab=trials").text
        trials_page.forget()
        ot_copy.forget()
        api.forget_answers()
    medicine = medicine_page.render(medicine_page.row_for_tests(id="CHEMBLX", slug="x", name="X"), ea2.MED_RECORD)
    duchenne = box.with_disease_box(busy, data, DUCHENNE, "Duchenne muscular dystrophy", listed, meds)
    pah = box.with_disease_box(busy, data, PAH, "Pulmonary arterial hypertension", listed, meds)
    rows = [e for e in data.entries if e.nct in (VAMOROLONE, TREPROSTINIL)]
    rows += [e for e in data.entries if len(e.medicine_ids) == 1 and e not in rows][:3]
    drawn = box.box(rows, box.Here("medicine", ("CHEMBLX",), "X", listed, meds), data.pin_date)
    assert medicine.count(box._medicine_tabs) == 1
    on_medicine = box._with_css_and_script(medicine.replace(box._medicine_tabs, drawn + box._medicine_tabs), True)
    return {"disease/duchenne": duchenne, "disease/pah": pah, "medicine/x": on_medicine}


# The rule taken away, to compare with: the link and its pseudo-element as they were on main.
_AWAY = ".eab-med a,.eab-med a::after,.eab-dis a,.eab-nct{position:static!important;z-index:auto!important}" \
        ".eab-med a::after{content:none!important}"


@pytest.fixture(scope="module")
def taps(built, tmp_path_factory):
    folder = tmp_path_factory.mktemp("fix2-taps")
    return _browser(folder, _boxes(built, folder), _OPEN + r"""
      const shots = process.env.FIX2_SHOTS || '', out = {};
      const AWAY = %AWAY%;
      for (const name of ['disease/duchenne', 'disease/pah', 'medicine/x']) for (const scheme of ['light', 'dark']) {
        const { tab } = await open(390, name, { scheme });
        await tab.evaluate(() => document.querySelectorAll('details').forEach(d => { d.open = true; }));
        const measure = () => tab.evaluate(() => {
          const rows = [...document.querySelectorAll('.eab-row')];
          const links = rows.map(r => [...r.querySelectorAll('a')]);
          const heights = rows.map(r => Math.round(r.getBoundingClientRect().height * 100) / 100);
          const meds = [];
          rows.forEach((r, i) => r.querySelectorAll('.eab-med a').forEach(a => {
            a.scrollIntoView({ block: 'center', behavior: 'instant' });
            const box = a.getBoundingClientRect(), x = box.left + Math.min(box.width / 2, 12), y = box.top + box.height / 2;
            const reach = dir => { let d = 0; while (d < 60) { const hit = document.elementFromPoint(x, y + dir * (d + 1));
              if (!hit || !a.contains(hit)) break; d += 1; } return d; };
            const up = reach(-1), down = reach(1), top = y - up, bottom = y + down;
            // The area reaches no link in the row before or after; and every other link in this row and those two
            // rows still takes a tap on its middle (a disease link under the name in the same row included).
            const near = [].concat(links[i - 1] || [], links[i] || [], links[i + 1] || []).filter(o => o !== a);
            const across = [].concat(links[i - 1] || [], links[i + 1] || []);   // the rows before and after
            const reached = across.filter(o => [...o.getClientRects()].some(b =>
              b.bottom > top && b.top < bottom + 1 && b.right > box.left && b.left < box.right)).map(o => o.textContent.trim());
            const own = near.filter(o => { const b = o.getClientRects()[0];
              const hit = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); return !(hit && o.contains(hit)); })
              .map(o => o.textContent.trim());
            // A link straight under the name (a medicine page's disease line): it sits above the area and keeps its tap.
            const below = document.elementFromPoint(x, box.bottom + 6), under = below && below.closest('a');
            const style = getComputedStyle(a), area = parseFloat(getComputedStyle(a, '::after').height);
            meds.push({ name: a.textContent.trim(), row: i, tap: up + down + 1, fontSize: style.fontSize,
                        lineHeight: getComputedStyle(a.parentElement).lineHeight, linkHeight: box.height,
                        reached, notOwn: own, area, under: under && under !== a ? under.textContent.trim() : null });
          }));
          return { heights, meds };
        });
        const now = await measure();
        if (shots && scheme === 'light' && name !== 'medicine/x') {
          const row = await tab.$(name === 'disease/pah' ? '[data-eab-nct="NCT06939647"]' : '[data-eab-nct="NCT03863119"]');
          await row.scrollIntoViewIfNeeded();
          await tab.screenshot({ path: shots + '/' + name.replace('/', '-') + '-box-row-390.png', clip: await row.boundingBox().then(b => ({ x: 0, y: b.y - 20, width: 390, height: b.height + 40 })) });
        }
        await tab.addStyleTag({ content: AWAY });
        const before = await measure();
        out[name + '@' + scheme] = { now, before };
      }
      return out;
    """.replace("%AWAY%", json.dumps(_AWAY)))


def test_v21_the_cases_are_there(taps):
    names = {k: [m["name"] for m in v["now"]["meds"]] for k, v in taps.items()}
    for scheme in ("light", "dark"):
        assert "Vamorolone" in names[f"disease/duchenne@{scheme}"]
        assert "Treprostinil Palmitil" in names[f"disease/pah@{scheme}"]
        assert names[f"medicine/x@{scheme}"], "the medicine page's box has a treatment link"


def test_v21_every_treatment_link_has_a_44_px_tap_area_at_390_day_and_night(taps):
    for where, seen in taps.items():
        for m in seen["now"]["meds"]:
            assert (m["area"] or 0) >= 44, (where, m["name"], m["area"])    # the area drawn
            if m["under"] is None:                                          # and every px of it takes the tap
                assert m["tap"] >= 44, (where, m["name"], m["tap"])
    for scheme in ("light", "dark"):                                        # the ticket's examples: no link under them
        for where, name in (("disease/duchenne", "Vamorolone"), ("disease/pah", "Treprostinil Palmitil")):
            m = next(m for m in taps[f"{where}@{scheme}"]["now"]["meds"] if m["name"] == name)
            assert m["under"] is None and m["tap"] >= 44, (where, scheme, m)


def test_v21_the_look_does_not_change(taps):
    for where, seen in taps.items():
        now, before = seen["now"], seen["before"]
        assert now["heights"] == before["heights"], where                          # the row's height is main's
        for a, b in zip(now["meds"], before["meds"]):
            assert a["fontSize"] == b["fontSize"] == "15.5px", (where, a["name"])  # the same text size
            assert a["lineHeight"] == b["lineHeight"], (where, a["name"])          # the same line height
            assert a["linkHeight"] == b["linkHeight"], (where, a["name"])
        assert len(now["meds"]) == len(before["meds"])


def test_v21_the_area_reaches_no_other_link_and_each_keeps_its_own_tap(taps):
    for where, seen in taps.items():
        for m in seen["now"]["meds"]:
            assert m["reached"] == [], (where, m["name"], m["reached"])
            assert m["notOwn"] == [], (where, m["name"], m["notOwn"])
