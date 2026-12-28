"""Ticket SCI2 (MAIN 17, v2, 26 Dec 2026). Pathways and gene-change counts in the "For scientists" box.

EXAMPLE: F9's box starts with Pathways: 14 of them, so only "Show all 14 pathways" shows, and inside it Reactome's
top-level headings, such as "Hemostasis (4)". Then, never in a fold, "2 seen in gnomAD, about 34 expected." and "Far
fewer than expected." CFTR and HBB read "About as many as expected, or more."
The committed file is moonlight/protein_pathways.json.gz (scripts/build_protein_pathways.py). No network.
In a real browser: no sideways scroll, 44 px taps, scripts off, and paper prints every pathway.
SCI2_SHOTS=<folder> keeps the pictures.
"""
import gzip
import hashlib
import html as htmllib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

import test_r2protein_protein_page as r2
from moonlight import protein_page, protein_pathways, protein_science, protein_shape, science_box as box
from moonlight.app.panels import science as panel

ROOT = pathlib.Path(__file__).resolve().parent.parent
OLD_LINE = "Ids, lab-measured structures and binding sites."
HEADING = "Changes that switch this gene off, counted"
OPENER = '<details class="sci sci-fold sci-paths-all">'


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv(protein_science.SETTING, "1")


def _facts(paths=0, seen=2, expected=34.0, upper=0.2, tops=3):
    return {"pathways": [[f"R-HSA-{n}", f"Pathway {n:03d}", f"Group {n % tops}"] for n in range(1, paths + 1)],
            "lof": None if seen is None else {"seen": seen, "expected": expected, "upper": upper}}


def _box(facts, slug="hbb"):
    return box.html(protein_science.row_for_slug(slug), slug.upper(), None, facts)


def _real(slug):
    row = protein_science.row_for_slug(slug)
    return box.html(row, slug.upper(), None, protein_pathways.facts_for(row["protein_id"]))


def _text(page):
    return htmllib.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page)))


def _part(page, ident):
    start = page.index(f'id="{ident}"')
    return page[start:page.index("</section>", start)]


def _line(page):
    return re.search(r"<small>(.*?)</small>", page).group(1)


# ------------------------------------------------------------------ 1. pathways

@pytest.mark.parametrize("n", [1, 3, 10])
def test_10_or_fewer_show_plainly(on, n):
    page = _box(_facts(n))
    part = _part(page, "sci-paths-h")
    assert part.count('href="https://reactome.org/content/detail/R-HSA-') == n
    assert "<details" not in part and "Show all" not in part
    assert "The chains of steps this protein takes part in, as mapped by Reactome." in part
    assert "Source: Reactome, read through Open Targets. CC0 1.0." in part


@pytest.mark.parametrize("n", [11, 224])
def test_more_than_10_only_the_opener_and_a_fold_per_top_heading(on, n):
    part = _part(_box(_facts(n)), "sci-paths-h")
    before, inside = part.split(OPENER)          # one opener, closed
    assert "reactome.org/content" not in before  # no name outside the opener
    assert f"<span>Show all {n} pathways</span>" in inside
    assert inside.count("href=") == n
    assert part.count("<details") == 4 and " open" not in "".join(re.findall(r"<details[^>]*>", part))
    counts = [int(x) for x in re.findall(r"Group \d \((\d+)\)", inside)]
    assert len(counts) == 3 and sum(counts) == n


def test_no_pathways_no_part(on):
    page = _box(_facts(0))
    assert "sci-paths-h" not in page and "Reactome" not in page and "reactome" not in page


def test_names_and_headings_are_a_to_z_and_escaped(on):
    facts = {"pathways": [["R-HSA-1", "b <x>", "T"], ["R-HSA-2", "A&B", "T"]], "lof": None}
    part = _part(_box(facts), "sci-paths-h")
    assert part.index("A&amp;B") < part.index("b &lt;x&gt;")


# ------------------------------------------------------------------ 2. gene-change counts

@pytest.mark.parametrize("upper,said", [
    (0.0, "Far fewer than expected."), (0.34999, "Far fewer than expected."),
    (0.35, "Fewer than expected."), (0.99999, "Fewer than expected."),
    (1.0, "About as many as expected, or more."), (11.757, "About as many as expected, or more.")])
def test_the_cut_offs_at_their_edges(on, upper, said):
    part = _part(_box(_facts(upper=upper)), "sci-lof-h")
    bands = [b for b in ("Far fewer than expected.", "Fewer than expected.", "About as many as expected, or more.")
             if f">{b}<" in part]
    assert bands == [said]


@pytest.mark.parametrize("seen,expected,said", [
    (2, 34.131, "2 seen in gnomAD, about 34 expected."), (1, 28.4, "1 seen in gnomAD, about 28 expected."),
    (0, 20.5, "0 seen in gnomAD, about 21 expected."), (1, 0.5, "1 seen in gnomAD, about 1 expected.")])
def test_the_sentence(on, seen, expected, said):
    part = _part(_box(_facts(seen=seen, expected=expected)), "sci-lof-h")
    assert _text(part).split(HEADING)[1].strip().startswith(said)


def test_the_whole_part_in_order(on):
    part = _text("<p " + _part(_box(_facts()), "sci-lof-h")).strip()
    assert part == " ".join([
        HEADING, "2 seen in gnomAD, about 34 expected.", "Far fewer than expected.",
        "Most people counted carry one switched-off copy and are usually well. Losing both copies can cause disease.",
        "These are counts of gene changes seen in a large study of people. They say nothing about any one person, "
        "or about a medicine.", "Source: gnomAD, read through Open Targets. CC0 1.0."])


@pytest.mark.parametrize("facts", [_facts(3, seen=None), _facts(3, seen=1, expected=0.4), _facts(3, expected=0.49999)])
def test_no_figures_or_expected_rounding_to_0_no_part(on, facts):
    page = _box(facts)
    assert "sci-lof-h" not in page and "gnomAD" not in page and "gene-change" not in page
    assert _line(page) == "Ids, lab-measured structures, binding sites and pathways."


# ------------------------------------------------------------------ 3. the box around them

def test_the_closed_line_is_built_from_what_the_page_has(on):
    assert _line(_box(_facts(3))) == "Ids, lab-measured structures, binding sites, pathways and gene-change counts."
    assert _line(_box(_facts(3, seen=None))) == "Ids, lab-measured structures, binding sites and pathways."
    assert _line(_box(_facts(0))) == "Ids, lab-measured structures, binding sites and gene-change counts."
    assert _line(_box(_facts(0, seen=None))) == OLD_LINE == box.LINE == box.closed_line(False, False)


@pytest.mark.parametrize("n", [3, 40])
def test_pathways_first_then_the_counts_never_in_a_fold_then_the_old_box_unchanged(on, n):
    old = box.html(protein_science.row_for_slug("hbb"), "HBB")
    page = _box(_facts(n))
    inside = '<div class="sci-in">'
    assert page.split(inside)[1].startswith('<section class="sci-part" aria-labelledby="sci-paths-h">')
    assert page.index("sci-paths-h") < page.index("sci-lof-h") < page.index("sci-ids-h")
    assert page.endswith(old.split(inside)[1])           # every part after them is byte for byte as before
    before = page[:page.index('aria-labelledby="sci-lof-h"')]
    assert before.count("<details") - before.count("</details>") == 1      # only the box itself is around it


def test_neither_part_is_byte_for_byte_as_before(on):
    for slug in ("hbb", "f9", "egfr"):
        old = box.html(protein_science.row_for_slug(slug), slug.upper())
        assert _box(None, slug) == _box(_facts(0, seen=None), slug) == old
        assert _box(_facts(0, seen=1, expected=0.3), slug) == old


def _page(monkeypatch, facts):
    monkeypatch.setattr(protein_page, "pathway_facts", lambda _row: facts)
    return r2.erbb2_page()


def test_a_whole_page_with_neither_part_is_as_before_and_one_with_a_part_has_its_css_once(on, monkeypatch):
    bare, empty = _page(monkeypatch, None), _page(monkeypatch, _facts(0, seen=None))
    assert bare == empty and box.PARTS_CSS not in bare
    full = _page(monkeypatch, _facts(12))
    style = full[full.index("<style>"):full.index("</style>")]
    assert full.count(box.PARTS_CSS) == 1
    assert style.index(box.CSS) < style.index(box.PARTS_CSS) < style.index(protein_page.r2_style.CSS)
    # Take the two parts, their line and their CSS out, and it is the page as it was.
    start, end = full.index('<section class="sci-part" aria-labelledby="sci-paths-h">'), full.index(
        '<section class="sci-part" aria-labelledby="sci-ids-h">')
    was = (full[:start] + full[end:]).replace(box.PARTS_CSS, "").replace(_line(full), OLD_LINE)
    assert was == bare


def test_the_switch_off_draws_neither(monkeypatch):
    monkeypatch.delenv(protein_science.SETTING, raising=False)
    page = r2.erbb2_page()
    assert "sci-paths-h" not in page and box.PARTS_CSS not in page and _box(_facts(3)) == ""


def test_a_protein_with_no_box_gets_none(on):
    assert box.html(None, "EPHB6", None, _facts(3)) == ""


def test_no_colour_and_no_word_of_good_or_bad():
    assert not re.search(r"#[0-9A-Fa-f]{3}|rgb|var\(--(?!line\b|muted\b)", box.PARTS_CSS)


# ------------------------------------------------------------------ 4. the MCP answers and the panel stay

def test_the_mcp_panel_keeps_today_s_line_and_hosts(on):
    row = protein_science.row_for_slug("f9")
    assert set(row) == {"protein_id", "uniprot_id", "hgnc_id", "alphafold_id", "length", "mass", "structures_total",
                        "structures", "sites"}
    drawn = panel.data({"name": "F9", "url": panel.PAGE + "f9", "science": {"row": row}})
    assert drawn["line"] == OLD_LINE
    assert "Reactome" not in json.dumps(drawn) and "gnomAD" not in json.dumps(drawn)
    assert panel.HOSTS == ["www.rcsb.org", "www.uniprot.org", "alphafold.ebi.ac.uk"]


# ------------------------------------------------------------------ 5. the committed file

def test_the_real_pages(on):
    f9, cftr, hbb = _real("f9"), _real("cftr"), _real("hbb")
    assert "Show all 14 pathways" in f9 and "<span>Hemostasis (4)</span>" in f9
    assert "2 seen in gnomAD, about 34 expected." in f9 and ">Far fewer than expected.<" in f9
    for page in (cftr, hbb):
        assert ">About as many as expected, or more.<" in page
    assert OPENER in cftr and OPENER not in hbb and _part(hbb, "sci-paths-h").count("href=") == 10
    assert "Show all 224 pathways" in _real("rps27a")


def test_every_page_with_the_box_and_how_many_gain_each_part():
    boxes = protein_science._document()["proteins"]
    pathways = protein_pathways._document()["proteins"]
    assert set(pathways) <= set(boxes) and len(pathways) == 994 and len(boxes) == 12207
    facts = [protein_pathways.facts_for(i) for i in pathways]
    assert sum(box.has_pathways(f) for f in facts) == 968
    assert sum(box.has_counts(f) for f in facts) == 938                 # 940 with figures, less S1PR4 and SSTR5
    assert sum(f["lof"] is not None for f in facts) == 940
    for slug in ("s1pr4", "sstr5"):
        assert not box.has_counts(protein_pathways.facts_for(protein_science.row_for_slug(slug)["protein_id"]))
    assert protein_pathways.facts_for("ENSG_none") is None


def test_the_file_is_the_pinned_one_and_no_other_is_read(tmp_path):
    pin = json.loads(protein_pathways.PIN.read_text(encoding="utf-8"))
    data = protein_pathways.DATA.read_bytes()
    assert (len(data), hashlib.sha256(data).hexdigest()) == (pin["committed"]["bytes"], pin["committed"]["sha256"])
    assert pin["release"] == "26.12" == protein_pathways._document()["build"]["release"]
    other = tmp_path / "x.gz"
    other.write_bytes(data + b" ")
    with pytest.raises(protein_science.ProteinScienceError):
        protein_pathways.read(other)


def _builder():
    spec = importlib.util.spec_from_file_location("build_protein_pathways_sci2",
                                                  ROOT / "scripts" / "build_protein_pathways.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_build_keeps_loss_of_function_only_and_leaves_out_half_figures(tmp_path):
    build = _builder()
    lof = {"constraintType": "lof", "obs": 2, "exp": 34.13100051879883, "oeUpper": 0.3499999940395355}
    rows = [("E1", [{"pathwayId": "R-HSA-2", "pathway": "B ", "topLevelTerm": "T"},
                    {"pathwayId": "R-HSA-1", "pathway": "A", "topLevelTerm": "T"}],
             [{"constraintType": "syn", "obs": 9, "exp": 9.0, "oeUpper": 9.0}, lof]),
            ("E2", None, [dict(lof, oeUpper=None)]), ("E3", [], None), ("E9", [], None)]
    document = build.document(rows, ["E1", "E2", "E3"], "26.12")
    assert document["proteins"] == {
        "E1": {"pathways": [["R-HSA-1", "A", "T"], ["R-HSA-2", "B", "T"]],
               "lof": {"seen": 2, "expected": 34.131, "upper": 0.35}},      # the file's 32-bit 0.35 is 0.35
        "E2": {"pathways": [], "lof": None}, "E3": {"pathways": [], "lof": None}}
    with pytest.raises(build.BuildError):
        build.document(rows, ["E1", "E4"], "26.12")                         # a protein the release does not hold
    pin = tmp_path / "pin.json"
    pin.write_text('{"release": "26.12"}', encoding="utf-8")
    build.write(document, tmp_path / "f.json.gz", pin)
    again = protein_pathways.read(tmp_path / "f.json.gz", json.loads(pin.read_text())["committed"])
    assert again == document == json.loads(gzip.decompress((tmp_path / "f.json.gz").read_bytes()))


# ------------------------------------------------------------------ 6. in a real browser

def _named(slug):
    """A page with this protein's own symbol; the box is the only part the pictures look at."""
    return protein_page.render(r2._row(slug.upper()), r2.RECORD, medicines=r2._Medicines([]), pages=r2._Pages([]))


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    folder = tmp_path_factory.mktemp("sci2")
    pages = {}
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv(protein_science.SETTING, "1")
        mp.setenv(protein_shape.SETTING, "1")
        for slug in ("f9", "cftr", "hbb", "rps27a"):
            row = protein_science.row_for_slug(slug)
            facts = protein_pathways.facts_for(row["protein_id"])
            mp.setattr(protein_page, "science_row", lambda _row, row=row: row)
            mp.setattr(protein_page, "pathway_facts", lambda _row, facts=facts: facts)
            (folder / f"{slug}.html").write_text(_named(slug), encoding="utf-8")
            pages[slug] = str(folder / f"{slug}.html")
    plan = {"pages": pages, "shots": os.environ.get("SCI2_SHOTS", "")}
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    run = subprocess.run([node, str(ROOT / "tests" / "sci2" / "probe.js"), str(folder / "plan.json")],
                         capture_output=True, text=True, timeout=280, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def test_no_sideways_scroll_and_taps_44_at_every_width(seen):
    assert len(seen["widths"]) == 24
    for one in seen["widths"]:
        for state in ("closed", "open"):
            m = one[state]
            assert m["scroll"] <= m["client"] and m["small"] == [], (one["slug"], one["width"], one["scheme"], state, m)


def test_the_opener_then_the_heading_folds_with_scripts_off(seen):
    assert seen["noScript"] == {"boxOpen": 0, "openerOpen": 0, "counts": 1, "all": 14}


def test_paper_prints_both_parts_in_full(seen):
    assert seen["print"]["f9"] == {"links": 14, "opener": 0, "taps": 0, "headings": 3, "counts": 1}
    assert seen["print"]["hbb"] == {"links": 10, "opener": 0, "taps": 0, "headings": 0, "counts": 1}
    assert seen["print"]["rps27a"]["links"] == 224
