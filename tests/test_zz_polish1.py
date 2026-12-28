"""Ticket POLISH1 (MAIN 17, 26 Dec 2026). Three small fixes.

1. The public /investors gate's page counts are the ones moonlight_get_status answers (api.page_counts), and the big
   number is their sum. Counts that cannot be read: the section stays, with no number line.
2. A "For scientists" box with more than 10 binding sites shows the first 10; the rest fold behind "Show all {n} binding
   sites", inside the one list the "Show on the shape" script finds. 10 or fewer: byte for byte as before (pinned).
   In a real browser: a site past the tenth gets its button and marks the shape; paper prints every site; no sideways
   scroll. POLISH1_SHOTS=<folder> keeps the pictures.
3. README.md's Data section lists the Guide's 16 sources (INT6 and SRC4: 13 before), in its order and words.
No network.
"""
import hashlib
import html
import json
import os
import pathlib
import re
import shutil
import sqlite3
import subprocess

import pytest
from fastapi.testclient import TestClient

import test_r2protein_protein_page as r2
from moonlight import (api, description_credits, guide_page, investors, protein_page, protein_science,
                       protein_shape, science_box, shape3d)

ROOT = pathlib.Path(__file__).resolve().parent.parent
COUNTS = {"diseases": 4321, "medicines": 1234, "proteins": 56}


# ------------------------------------------------------------------ 1. the investors counts

class _Listed:
    def __init__(self, n):
        self.n, self.asked = n, 0

    def listed(self):
        self.asked += 1
        return [{}] * self.n


class _Pages:
    record = {"release": "26.12"}

    def __init__(self, n):
        self.n = n

    def _all(self, sql, args=()):
        if self.n is None:
            raise sqlite3.OperationalError("made up")
        return [{"n": self.n}]


@pytest.fixture
def files(monkeypatch):
    def put(diseases=4321, medicines=1234, proteins=56, pages=True):
        monkeypatch.setattr(api, "_pages", _Pages(diseases) if pages else None)
        monkeypatch.setattr(api, "_medicines", None if medicines is None else _Listed(medicines))
        monkeypatch.setattr(api, "_proteins", None if proteins is None else _Listed(proteins))
    monkeypatch.setenv(investors.SETTING, "1")
    return put


def _record(text):
    start = text.index('<section class="cell c-record">')
    return text[start:text.index("</section>", start)]


def _gate():
    r = TestClient(api.app).get(investors.PATH)
    assert r.status_code == 200
    return html.unescape(_record(r.text))


def test_the_gate_shows_made_up_counts_and_their_sum(files):
    files()
    said = _gate()
    assert "<b>5,611 pages:</b>" in said
    assert "<span>4,321 diseases · 1,234 medicines · 56 proteins.</span>" in said


def test_today_s_counts_read_as_the_ticket_says():
    said = html.unescape(_record(investors.gate_html(counts={"diseases": 3111, "medicines": 2818, "proteins": 998})))
    assert re.sub(r"<[^>]+>", " ", said).split() == (
        "The record 6,927 pages: 3,111 diseases · 2,818 medicines · 998 proteins.").split()


def test_the_gate_and_the_status_answer_read_the_same_counts(files):
    from moonlight import mcp_server
    files()
    assert mcp_server.status_answer()["counts"] == COUNTS == api.page_counts()


def test_the_status_answer_still_says_0_for_a_file_that_is_not_there(files):
    from moonlight import mcp_server
    files(medicines=None, proteins=None, pages=False)
    assert mcp_server.status_answer()["counts"] == {"diseases": 0, "medicines": 0, "proteins": 0}


@pytest.mark.parametrize("missing", [{"pages": False}, {"medicines": None}, {"proteins": None}, {"diseases": None},
                                     {"medicines": 0}])
def test_counts_that_cannot_be_read_leave_the_section_without_numbers(files, missing):
    files(**missing)
    said = _gate()
    assert investors.RECORD_LABEL in said
    assert not re.search(r"\d", said) and "pages:" not in said and "diseases" not in said


def test_every_gate_answer_carries_the_counts(files):
    files()
    client = TestClient(api.app)
    investors.LIMITER.clear()
    wrong = client.post(investors.PATH, data={"password": "made up"})
    investors.LIMITER.clear()
    other = client.post(investors.PATH, data={"password": "x"}, headers={"origin": "https://elsewhere.invalid"})
    pdf = client.get(investors.PATH + "/study.pdf")
    assert [wrong.status_code, other.status_code, pdf.status_code] == [401, 403, 401]
    for r in (wrong, other, pdf):
        assert "5,611 pages:" in _record(r.text)


def test_the_files_are_counted_once(files):
    files()
    for _ in range(3):
        _gate()
    assert api._medicines.asked == api._proteins.asked == 1
    api._medicines = _Listed(1235)  # another file opened: counted again (monkeypatch puts the real one back)
    assert "5,612 pages:" in _gate()


def test_no_number_in_that_section_is_typed_into_the_code():
    assert not re.search(r"\d", investors.RECORD_LABEL + investors.RECORD_BIG + investors.RECORD_REST)
    source = (ROOT / "moonlight" / "investors.py").read_text(encoding="utf-8")
    for old in ("6,931", "3,113", "2,820", "6,927", "3,111", "2,818"):
        assert old not in source, old
    # Ticket INV6: the Direction Map's size is 28,998, which holds the old protein count as a substring.
    assert not re.search(r"(?<![\d,])998(?![\d])", source)


# ------------------------------------------------------------------ 2. the fold

# 892 listed proteins with a row and 10 or fewer sites, each box with and without its buttons: main 707ba395's bytes.
# SCI3e: the hash stays on those listed boxes. The 994 listed ids are the fixture, not the pathways file.
UNCHANGED = (892, "89544b720772519752010833c715509ade46578347c107f0bb156902dbadf772")


def _on(mp):
    mp.setenv(protein_science.SETTING, "1")
    mp.setenv(protein_shape.SETTING, "1")
    mp.delenv("MOONLIGHT_SHAPES_DIR", raising=False)
    mp.delenv(protein_page.SHAPE_IDS_ENV, raising=False)


@pytest.fixture
def on(monkeypatch):
    _on(monkeypatch)


def _with_sites(n, slug="erbb2"):
    """ERBB2's row with n made-up binding sites, at amino acids 10, 20, 30 ..."""
    sites = [{"n": k, "kind": "binding", "start": k * 10, "end": k * 10, "ligand": "ATP"} for k in range(1, n + 1)]
    return dict(protein_science.row_for_slug(slug), sites=sites)


def _f9_page(row=None, slug="f9", symbol="F9"):
    row = row or protein_science.row_for_slug(slug)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(protein_page, "science_row", lambda _row: row)
        return r2.erbb2_page()


def test_10_sites_no_opener_11_sites_one(on):
    ten, eleven = (science_box.html(_with_sites(n), "ERBB2", 1255) for n in (10, 11))
    assert "Show all" not in ten and ten.count("<details") == 1 and ten.count("data-gold=") == 10
    assert eleven.count("Show all 11 binding sites") == 1 and eleven.count("<details") == 2
    assert eleven.count("data-gold=") == 11
    fold = eleven.index('<details class="sci sci-more">')   # closed: no "open"
    assert eleven[:fold].count("data-gold=") == 10
    assert eleven[fold:].count("data-gold=") == 1


@pytest.mark.parametrize("slug,n", [("f9", 38), ("ace", 17)])
def test_the_opener_s_number_is_the_number_of_sites(on, slug, n):
    row = protein_science.row_for_slug(slug)
    page = science_box.html(row, slug.upper(), row["length"])
    assert len(science_box.shown_sites(row)) == n == page.count("data-gold=")
    assert f"<span>Show all {n} binding sites</span>" in page


def test_10_or_fewer_is_byte_for_byte_as_before(on):
    rows, ids = protein_science._document()["proteins"], protein_science._ids_by_slug()
    listed = set(json.loads((ROOT / "tests/fixtures/sci3e/listed_protein_ids.json").read_text(encoding="utf-8"))["ids"])
    assert len(listed) == 994  # SCI3e: the 994 listed ids from the pathways file before it grew to every science row
    seen, many = hashlib.sha256(), 0
    for slug in sorted(ids):
        row = rows.get(ids[slug])
        if not row or ids[slug] not in listed or len(science_box.shown_sites(row)) > 10:
            continue
        many += 1
        for length in (None, row["length"]):
            seen.update(science_box.html(row, slug.upper(), length).encode("utf-8"))
    assert (many, seen.hexdigest()) == UNCHANGED


def test_the_fold_s_css_is_on_a_folded_page_only(on):
    short, long = r2.erbb2_page(), _f9_page(_with_sites(11))
    # SCI3a: the sheet groups a ligand's amino acids on one row, so the old site fold is not on the page.
    assert science_box.FOLD_CSS not in short and science_box.FOLD_CSS not in long
    assert science_box.SHEET_CSS in short and science_box.SHEET_CSS in long


def test_the_fold_adds_no_colour_and_no_type_size():
    assert not re.search(r"#[0-9A-Fa-f]{3}|rgb|font", science_box.FOLD_CSS)


def test_every_site_is_inside_the_one_list_the_script_finds(on):
    row = protein_science.row_for_slug("f9")
    page = science_box.html(row, "F9", row["length"])
    assert 'document.querySelector("ul.sci-sites[data-show]")' in science_box.SHOW_JS
    assert page.count("data-show=") == 1
    one = page[page.index('<ul class="sci-sites" data-show='):page.index("</section>", page.index("data-show="))]
    assert one.count("data-gold=") == 38


def test_the_new_word_is_signed():
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    assert rows["science_box.ALL_SITES"] == {
        "key": "science_box.ALL_SITES", "file": "moonlight/science_box.py", "text": "Show all {n} binding sites",
        "signed_by": "Shreshth", "signed_on": "2026-12-26"}
    assert science_box.ALL_SITES == "Show all {n} binding sites"


# ------------------------------------------------------------------ 2, in a real browser

@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    folder = tmp_path_factory.mktemp("polish1")
    with pytest.MonkeyPatch.context() as mp:
        _on(mp)
        # The view is stubbed with ERBB2's saved backbone, so the taps are on ERBB2's page with 38 made-up sites.
        row = _with_sites(38)
        with pytest.MonkeyPatch.context() as inner:
            inner.setattr(protein_page, "science_row", lambda _row: row)
            (folder / "taps.html").write_text(r2.erbb2_page(box="science"), encoding="utf-8")
    files = {}
    for name, text in ((shape3d.VIEW_GOLD_NAME, shape3d.VIEW_GOLD_JS), (shape3d.VIEW_NAME, shape3d.VIEW_JS)):
        (folder / name).write_text(text, encoding="utf-8")
        files[shape3d.ROUTE + name] = str(folder / name)
    files[shape3d.ROUTE + shape3d.LIBRARY["file"]] = str(shape3d.LIBRARY_FILE)
    plan = {"page": str(folder / "taps.html"), "files": files, "shots": os.environ.get("POLISH1_SHOTS", ""),
            "cif": str(ROOT / "fixtures" / "sci1d" / "AF-P04626-CA-v6.cif")}
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    run = subprocess.run([node, str(ROOT / "tests" / "polish1" / "probe.js"), str(folder / "plan.json")],
                         capture_output=True, text=True, timeout=280, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def test_a_site_past_the_tenth_gets_its_button_and_marks_the_shape(seen):
    tap = seen["tap"]
    assert tap["errors"] == []
    assert tap["buttons"] == 1 and tap["shownClosed"] == 1 and tap["shownOpen"] == 1
    assert tap["gold"] and "Show on the shape" in tap["caption"]
    assert tap["on"] == [0]
    assert tap["after"] == []


def test_paper_prints_every_site_and_no_opener(seen):
    assert seen["print"] == {"sites": 1, "opener": 0, "buttons": 0}


def test_scripts_off_the_fold_opens_and_shows_every_site(seen):
    assert seen["noScript"]["closed"] == seen["noScript"]["open"]


def test_no_sideways_scroll_and_taps_44_at_every_width(seen):
    assert len(seen["widths"]) == 6
    for one in seen["widths"]:
        for state in ("closed", "open"):
            m = one[state]
            assert m["scroll"] <= m["client"] and m["small"] == [], (one["width"], one["scheme"], state, m)


# ------------------------------------------------------------------ 3. the read-me

def test_the_read_me_lists_the_guide_s_16_sources_in_its_words(monkeypatch):
    monkeypatch.setenv(description_credits.SETTING, "1")
    monkeypatch.setenv(guide_page.SCIENTIST_SETTING, "1")
    monkeypatch.setenv("CLINGEN_DOSAGE_ENABLED", "1")  # INT6 (MAIN 18, 26 Dec 2026): ClinGen is the 14th
    drawn = re.findall(r'<li><b>(.*?)</b> <span class="gp-what">(.*?)</span><small>(.*?)</small></li>',
                       guide_page._sources(proteins_on=True))
    assert len(drawn) == 16  # INT6: ClinGen; SRC4 (MAIN 18, 26 Dec 2026): Reactome and gnomAD; 13 before
    wanted = []
    for name, what, credit in drawn:
        credit = re.sub(r'<a href="([^"]+)">([^<]*)</a>', r"[\2](\1)", html.unescape(credit))
        wanted.append(f"- **{name}**: {what}. " + credit.replace("\u00a0", " ").replace("\u2011", "-"))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    data = readme[readme.index("## Data"):readme.index("## Connect an AI assistant (MCP)")]
    # GUIDE1 (MAIN 17, 26 Dec 2026): the sources, then the guide's "Records we link to" list under them.
    sources, linked = ([line for line in part.splitlines() if line.startswith("- ")]
                       for part in data.split(f"**{guide_page.LINKED_TITLE}**"))
    assert sources == wanted
    assert linked == [f"- {name}" for name in guide_page.LINKED_SOURCES]
