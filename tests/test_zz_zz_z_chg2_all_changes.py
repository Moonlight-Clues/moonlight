"""Ticket CHG2. All changes opens a readable page. The Atom feeds stay.

The page uses the box's own words: "All changes", the two sentences under the
title, and the lines. No new sentence. The head still points feed readers at
the raw feed. A missing page is the same 404. Taps are 44 px and the page
does not scroll sideways from 320 to 1440 px.

No network. The build file and the corrections list are handed in.
"""

import html
import json
import pathlib
import re
import shutil
import socket
import subprocess
import tempfile
import threading
import time

import pytest
from fastapi.testclient import TestClient

import chg2_restore

from moonlight import api, disease_page, medicine_page, what_changed

SENTENCE = what_changed.SENTENCE
CAUTION = what_changed.CAUTION
STYLE = what_changed.ALL_CHANGES_STYLE
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")

DOC = {
    "from_release": "26.09",
    "to_release": "26.12",
    "copy_built": "2026-12-07T18:00:00Z",
    "diseases": {
        "MONDO_0000001": {
            "slug": "example-disease",
            "name": "Example disease",
            "listed": True,
            "added_approved": ["Aspirin"],
            "removed_approved": ["Warfarin"],
            "added_trials": ["Ibuprofen"],
            "removed_trials": ["Metformin"],
        }
    },
    "medicines": {
        "CHEMBL1": {
            "slug": "aspirin",
            "name": "Aspirin",
            "listed": True,
            "added_approved": ["Example disease"],
            "removed_approved": ["Old disease"],
            "added_trials": ["Trial disease"],
            "removed_trials": ["Dropped disease"],
        }
    },
}


def _disease_row(**over):
    row = {
        "id": "MONDO_0000001",
        "slug": "example-disease",
        "name": "Example disease",
        "level": "listed",
        "release": "26.12",
        "approved_main": 0,
        "approved_red": 0,
        "approved_no_regulator": 0,
        "approved_narrower": 0,
        "approved_wider": 0,
        "trials_tab": 0,
        "proteins_total": 0,
        "proteins": [],
        "corrections": 0,
        "clues_main": 0,
        "facts": {
            "disease": {"id": "MONDO_0000001", "name": "Example disease"},
            "about_disease": {},
            "left_out": {"not_approved": 0, "unclear_link": 0},
        },
    }
    row.update(over)
    return row


def _use(monkeypatch, document, corrections):
    monkeypatch.setattr(what_changed, "load_document", lambda: document)
    monkeypatch.setattr(what_changed, "load_corrections", lambda: corrections)
    monkeypatch.setattr(what_changed, "medicine_label", lambda medicine_id: "Aspirin" if medicine_id == "CHEMBL1" else "")
    what_changed.forget()


def _main(page):
    return re.search(r"<main\b[^>]*>(.*)</main>", page, re.S).group(1)


def _main_lines(page):
    text = re.sub(r"<[^>]+>", "\n", _main(page))
    return [line.strip() for line in html.unescape(text).splitlines() if line.strip()]


def _style(page):
    return re.search(r"<style>(.*?)</style>", page, re.S).group(1)


class _Pages:
    def __init__(self, row):
        self.row = row
        self.record = {"release": "26.12", "copy_built": "", "trials_checked": ""}

    def by_slug(self, slug):
        return self.row if self.row and self.row["slug"] == slug else None

    def listed_ids(self, ids):
        if self.row and self.row.get("level") == "listed" and self.row["id"] in ids:
            return {self.row["id"]}
        return set()

    def slug_of(self, disease_id):
        return self.row["slug"] if self.row and self.row["id"] == disease_id else ""

    def names_of(self, ids):
        if self.row and self.row["id"] in ids:
            return {self.row["id"]: self.row["name"]}
        return {}


class _Meds:
    def __init__(self, row):
        self.row = row

    def by_slug(self, slug):
        return self.row if self.row and self.row["slug"] == slug else None

    def form_ids(self, medicine_id):
        return [medicine_id]


# ---------------------------------------------------------------- the link

def test_all_changes_opens_the_page_and_the_feed_link_stays(monkeypatch):
    _use(monkeypatch, DOC, [])
    page = disease_page.render(_disease_row(), {"release": "26.12"})
    assert ('<a href="/disease/example-disease/changes" '
            f'style="{STYLE}">All changes</a>') in page
    assert ('<link rel="alternate" type="application/atom+xml" title="What changed" '
            'href="/disease/example-disease/changes.xml">') in page
    medicine = medicine_page.render(medicine_page.row_for_tests(
        id="CHEMBL1", slug="aspirin", name="Aspirin"), {"release": "26.12"})
    assert ('<a href="/medicine/aspirin/changes" '
            f'style="{STYLE}">All changes</a>') in medicine
    assert 'href="/medicine/aspirin/changes.xml"' in medicine


def test_the_pin_undo_points_all_changes_back_at_the_feed(monkeypatch):
    _use(monkeypatch, DOC, [])
    page = disease_page.render(_disease_row(), {"release": "26.12"})
    restored = chg2_restore.restore(page)
    assert ('<a href="/disease/example-disease/changes.xml" '
            f'style="{STYLE}">All changes</a>') in restored
    # The head link still ends in .xml. The readable-page address is gone.
    without_feed = restored.replace('href="/disease/example-disease/changes.xml"', "")
    assert 'href="/disease/example-disease/changes"' not in without_feed
    assert chg2_restore.restore(restored) == restored
    assert chg2_restore.restore("<p>Nothing here</p>") == "<p>Nothing here</p>"


def test_the_page_shows_every_line_and_no_other_words(monkeypatch):
    _use(monkeypatch, DOC, [
        {"id": "C-050", "medicine_id": "CHEMBL1", "disease_id": "MONDO_0000001", "date": "2026-12-06", "note": "Newer."},
        {"id": "C-049", "medicine_id": "CHEMBL1", "disease_id": "MONDO_0000001", "date": "2026-12-05", "note": "Older."},
    ])
    row = _disease_row()
    # The box keeps five. The page shows the line the box left out.
    boxed = disease_page.render(row, {"release": "26.12"})
    assert "Older." not in boxed
    page = what_changed.disease_changes_html(row, release="26.12")
    lines = [line.text for line in what_changed.disease_lines(row)]
    assert any(line.endswith("Older.") for line in lines)
    assert _main_lines(page) == ["All changes", "Example disease", SENTENCE, CAUTION, *lines]
    assert f'<p class="about-text">{SENTENCE}</p>' in page
    assert f'<p class="about-text">{CAUTION}</p>' in page
    assert '<a class="report-link" href="/corrections">6 Dec 2026 · Changed by hand: Aspirin. Newer.</a>' in page
    assert "changes.xml" not in _main(page)
    assert '<link rel="canonical" href="https://moonlightclues.com/disease/example-disease/changes">' in page
    assert ('<link rel="alternate" type="application/atom+xml" title="What changed" '
            'href="/disease/example-disease/changes.xml">') in page
    assert SAFETY in page
    assert _style(page) == _style(disease_page.not_found_page())
    assert STYLE not in _main(page)
    assert _main(page).count('class="report-link"') == _main(page).count("<a ")


def test_names_are_escaped_on_the_page(monkeypatch):
    document = json.loads(json.dumps(DOC))
    document["diseases"]["MONDO_0000001"]["added_approved"] = ["A & B <C>"]
    _use(monkeypatch, document, [])
    row = _disease_row()
    row["facts"]["disease"]["name"] = "A & B <Name>"
    page = what_changed.disease_changes_html(row, release="26.12")
    assert "A &amp; B &lt;C&gt;" in page
    assert "A &amp; B &lt;Name&gt;" in page
    assert "A & B <C>" not in page
    assert "A & B <Name>" not in page
    assert _main_lines(page)[1] == "A & B <Name>"


def test_an_empty_page_uses_the_two_sentences_and_invents_nothing(monkeypatch):
    _use(monkeypatch, what_changed.empty_document(), [])
    page = what_changed.disease_changes_html(_disease_row(), release="26.12")
    assert _main_lines(page) == ["All changes", "Example disease", SENTENCE, CAUTION]
    assert "changes.xml" not in _main(page)


def test_the_feeds_stay_atom_and_the_page_matches_them(monkeypatch):
    _use(monkeypatch, DOC, [])
    monkeypatch.setattr(api, "_pages", _Pages(_disease_row()))
    site = TestClient(api.app, follow_redirects=False)
    feed = site.get("/disease/example-disease/changes.xml")
    assert feed.status_code == 200
    assert feed.headers["content-type"].startswith("application/atom+xml")
    assert "X-Robots-Tag" not in feed.headers
    page = site.get("/disease/example-disease/changes")
    assert page.status_code == 200
    assert page.headers["content-type"].startswith("text/html")
    assert "X-Robots-Tag" not in page.headers
    titles = re.findall(r"<title>(.*?)</title>", feed.text)
    # The feed's own title is "What changed". Each entry title is a line.
    assert titles[0] == "What changed"
    assert _main_lines(page.text) == ["All changes", "Example disease", SENTENCE, CAUTION, *titles[1:]]
    whole_feed = site.get("/changes.xml")
    whole = site.get("/changes")
    assert whole_feed.headers["content-type"].startswith("application/atom+xml")
    assert whole.status_code == 200
    assert whole.headers["content-type"].startswith("text/html")
    feed_lines = re.findall(r"<title>(.*?)</title>", whole_feed.text)[1:]
    assert _main_lines(whole.text) == ["All changes", SENTENCE, CAUTION, *[html.unescape(line) for line in feed_lines]]
    assert "changes.xml" not in _main(whole.text)


def test_a_missing_page_is_the_same_404(monkeypatch):
    _use(monkeypatch, DOC, [])
    monkeypatch.setattr(api, "_pages", _Pages(_disease_row()))
    site = TestClient(api.app, follow_redirects=False)
    missing = site.get("/disease/not-a-page/changes")
    feed = site.get("/disease/not-a-page/changes.xml")
    assert missing.status_code == 404 and feed.status_code == 404
    assert missing.headers["content-type"].startswith("text/html")
    assert missing.text == feed.text
    assert missing.headers.get("x-robots-tag") == "noindex"


def test_an_unlisted_page_is_noindex(monkeypatch):
    _use(monkeypatch, DOC, [])
    row = _disease_row(level="unlisted")
    monkeypatch.setattr(api, "_pages", _Pages(row))
    answer = TestClient(api.app, follow_redirects=False).get("/disease/example-disease/changes")
    assert answer.status_code == 200
    assert answer.headers.get("x-robots-tag") == "noindex"
    assert '<meta name="robots" content="noindex">' in answer.text


def test_the_site_page_skips_an_unlisted_page_and_links_each_line(monkeypatch):
    _use(monkeypatch, what_changed.empty_document(), [])
    diseases = {}
    for number in range(3):
        diseases[f"MONDO_{number:04d}"] = {
            "slug": f"d-{number:04d}", "name": f"Disease {number}", "listed": True,
            "added_trials": [f"M{number:03d}"],
        }
    diseases["MONDO_SECRET"] = {
        "slug": "secret", "name": "Secret", "listed": False, "added_trials": ["Secretmed"],
    }
    document = {
        "from_release": "26.09", "to_release": "26.12", "copy_built": "2026-12-07T18:00:00Z",
        "diseases": diseases, "medicines": {},
    }
    lines = what_changed.site_lines(document=document, corrections=[], disease_of=lambda _i: None,
                                    medicine_of=lambda _i: None)
    page = what_changed.site_changes_html(lines, release="26.12")
    assert _main_lines(page) == ["All changes", SENTENCE, CAUTION, *[line.text for line in lines]]
    assert "Secretmed" not in page
    assert '<a class="report-link" href="/disease/d-0000">' in page
    assert page.count("<a ") >= 3


def test_a_medicine_page_is_served_and_off_with_the_medicine_pages(monkeypatch):
    _use(monkeypatch, DOC, [])
    row = medicine_page.row_for_tests(id="CHEMBL1", slug="aspirin", name="Aspirin", diseases={
        "approved": [{"disease_id": "MONDO_0000001", "disease_slug": "example-disease",
                      "disease_name": "Example disease"}]})
    monkeypatch.setenv("MEDICINE_PAGES_ENABLED", "1")
    monkeypatch.setattr(api, "_medicines", _Meds(row))
    site = TestClient(api.app, follow_redirects=False)
    page = site.get("/medicine/aspirin/changes")
    assert page.status_code == 200
    assert page.headers["content-type"].startswith("text/html")
    assert "X-Robots-Tag" not in page.headers
    assert _main_lines(page.text)[0:4] == ["All changes", "Aspirin", SENTENCE, CAUTION]
    assert "changes.xml" not in _main(page.text)
    feed = site.get("/medicine/aspirin/changes.xml")
    assert feed.status_code == 200
    assert feed.headers["content-type"].startswith("application/atom+xml")
    missing = site.get("/medicine/not-a-medicine/changes")
    assert missing.status_code == 404
    monkeypatch.delenv("MEDICINE_PAGES_ENABLED")
    off = TestClient(api.app, follow_redirects=False).get("/medicine/aspirin/changes")
    assert off.status_code == 404


def test_the_home_page_header_and_footer_do_not_link_here():
    root = pathlib.Path(__file__).resolve().parent.parent
    for rel in ("web/index.html", "moonlight/home_page.py", "moonlight/site_chrome.py", "moonlight/medicine_page.py"):
        text = (root / rel).read_text(encoding="utf-8")
        assert "All changes" not in text
        if rel != "moonlight/medicine_page.py":
            assert "changes.xml" not in text


# ---------------------------------------------------------------- 320 to 1440

_LAYOUT = r"""
const { chromium } = require("playwright");
const [base, pathsJson] = process.argv.slice(2);
const paths = JSON.parse(pathsJson);
const WIDTHS = [320, 360, 390, 768, 1024, 1280, 1440];
async function launch() {
  try { return await chromium.launch(); }
  catch (err) { return await chromium.launch({ channel: "chrome" }); }
}
(async () => {
  const browser = await launch();
  const out = {};
  for (const path of paths) {
    out[path] = {};
    for (const scheme of ["light", "dark"]) {
      for (const width of WIDTHS) {
        const context = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme });
        const page = await context.newPage();
        const errors = [];
        page.on("pageerror", (e) => errors.push(String(e)));
        await page.route("**/*", (route) => route.request().url().startsWith(base) ? route.continue() : route.abort());
        await page.goto(base + path, { waitUntil: "load" });
        const seen = await page.evaluate(() => {
          const taps = [];
          for (const el of document.querySelectorAll("a, button")) {
            const s = getComputedStyle(el);
            if (s.display === "none" || s.visibility === "hidden") continue;
            const r = el.getBoundingClientRect();
            if (r.width === 0 && r.height === 0) continue;
            taps.push({ h: r.height, t: (el.textContent || "").trim().slice(0, 48) });
          }
          return {
            sideways: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            smallest: taps.reduce((m, t) => Math.min(m, t.h), Infinity),
            short: taps.filter((t) => t.h < 44).slice(0, 6),
            h1: document.querySelector("h1") ? document.querySelector("h1").textContent : "",
          };
        });
        seen.errors = errors;
        out[path][scheme + "-" + width] = seen;
        await context.close();
      }
    }
  }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


@pytest.fixture(scope="module")
def browser_seen():
    """The disease page and the site page, day and night, at 320 to 1440 px.
    One long word is in a line, so a wrap that fails shows up as sideways scroll."""
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    import uvicorn
    long_name = "Verylongmedicinenamethatmustwrapinsideanarrowcolumn" * 2
    document = json.loads(json.dumps(DOC))
    document["diseases"]["MONDO_0000001"]["added_trials"] = [long_name, "Ibuprofen"]
    corrections = [{
        "id": "C-050", "medicine_id": "CHEMBL1", "disease_id": "MONDO_0000001",
        "date": "2026-12-06", "note": "Newer.",
    }]
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(what_changed, "load_document", lambda: document)
        mp.setattr(what_changed, "load_corrections", lambda: corrections)
        mp.setattr(what_changed, "medicine_label", lambda medicine_id: "Aspirin" if medicine_id == "CHEMBL1" else "")
        what_changed.forget()
        mp.setattr(api, "_pages", _Pages(_disease_row()))
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(api.app, host="127.0.0.1", port=port, log_level="error",
                                               lifespan="off"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        while not server.started:
            time.sleep(0.05)
        try:
            paths = ["/disease/example-disease/changes", "/changes"]
            with tempfile.TemporaryDirectory() as folder:
                script = pathlib.Path(folder) / "layout.js"
                script.write_text(_LAYOUT, encoding="utf-8")
                run = subprocess.run([node, str(script), f"http://127.0.0.1:{port}", json.dumps(paths)],
                                     capture_output=True, text=True, timeout=180)
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            what_changed.forget()
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_no_sideways_scroll_and_44px_taps_from_320_to_1440(browser_seen):
    for path, by_view in browser_seen.items():
        assert set(by_view) == {f"{scheme}-{width}" for scheme in ("light", "dark")
                                for width in (320, 360, 390, 768, 1024, 1280, 1440)}
        for key, seen in by_view.items():
            assert seen["errors"] == [], (path, key, seen["errors"])
            assert seen["h1"] == "All changes", (path, key)
            assert seen["sideways"] <= 0, (path, key, seen["sideways"])
            assert seen["smallest"] >= 44, (path, key, seen["short"], seen["smallest"])
