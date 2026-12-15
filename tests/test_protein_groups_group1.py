"""Ticket GROUP1. "Proteins that work as one": the medicine page's "Proteins it acts on" box, after
proteins-mock-2 (phone) and proteins-mock-desktop (desktop and tablet). Words signed by Shreshth 2026-12-15.

EXAMPLE (each line below is a test; saved answers only, no network):
- A group row: its heading, the direction once when every protein in it has the same one, then the button.
  Open, one row per protein, symbol and full name on one line. Directions that differ: none on the group,
  each protein's under its full name. A protein alone: name on the left, direction at the right edge.
- Scripts off, the list is still a <details>, and its button says "Show the {n} proteins" closed, "Show fewer" open.
- In Chromium at 320, 390, 768 and 1280 px, light and dark, in the fallback font and in a wide one:
  at 390 no heading wraps to leave one word alone; at 320 nothing overflows (a group with mixed directions and
  long names); the open list is one column at every width (Kashish, 15 Dec 2026: the page's column is 760 px at
  1280, too narrow for two); at 1280 no lidocaine protein name wraps, and a very long name (metformin's) may wrap
  with its symbol on its first line; the button is at least 44 px tall; a group row spans the whole box.
Set GROUP1_SHOTS to a folder to save a picture of each box drawn.
"""

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

from moonlight import medicine_page

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_medicine_pages_med3 as med3  # noqa: E402  (its _row and RECORD builders)

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "group1" / "probe.js"
DATA = json.loads((ROOT / "tests" / "group1" / "proteins.json").read_text(encoding="utf-8"))
WIDTHS = (320, 390, 768, 1280)


def _page(name):
    proteins = DATA[name]
    names = {p["id"]: p["name"] for p in proteins if p.get("name")}
    return medicine_page.render(med3._row(proteins=proteins, protein_names=names), med3.RECORD)


def _section(page):
    return re.search(r'(?s)<section class="section" id="proteins".*?</section>', page).group(0)


def _text(fragment):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment)).strip()


# ------------------------------------------------------------------ the HTML

def test_a_group_with_one_direction_shows_it_once_and_the_new_words():
    section = _section(_page("metformin"))
    group = re.search(r'(?s)<div class="prow" data-kind="group">.*?</details></div>', section).group(0)
    head = group[:group.index("<details")]
    assert _text(head) == "50 proteins that work as one Turns it down"
    assert group.count("Turns it down") == 1                      # once, on the group, not on each protein
    assert len(re.findall(r"<li>", group)) == 50
    one = re.search(r'(?s)<div class="prow" data-kind="one">.*?</div>', section).group(0)
    assert "GPD2" in one and "glycerol-3-phosphate dehydrogenase 2" in one and "Turns it down" in one
    assert "<svg class=\"g\"" not in section                       # no hexagon in this box


def test_a_group_with_mixed_directions_puts_each_under_its_full_name():
    section = _section(_page("mixed"))
    group = re.search(r'(?s)<div class="prow" data-kind="group">.*?</details></div>', section).group(0)
    head = group[:group.index("<details")]
    assert "class=\"pdir\"" not in head
    items = re.findall(r"(?s)<li>(.*?)</li>", group)
    assert [_text(i) for i in items][0].startswith("GABRA1 gamma-aminobutyric acid type A receptor subunit alpha1")
    assert "Turns it up" in items[0] and "Turns it down" in items[1] and "Unknown" in items[2]


def test_scripts_off_the_list_is_a_details_and_the_button_words_switch_with_css():
    group = _section(_page("lidocaine"))
    summary = re.search(r"(?s)<summary>(.*?)</summary>", group).group(1)
    assert "<details class=\"machine\"><summary>" in group
    assert "Show the 10 proteins" in summary and "Show fewer" in summary
    css = medicine_page.MED_CSS
    assert "details.machine[open] .shut,details.machine:not([open]) .opened{display:none}" in css


def test_no_machine_is_left_in_the_public_words():
    for name in ("metformin", "lidocaine", "mixed"):
        page = _page(name)
        page = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", page)
        page = re.sub(r'class="[^"]*"', "", page)
        assert "machine" not in _text(page).lower()


# ------------------------------------------------------------------ the browser

def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    node = _node()
    folder = tmp_path_factory.mktemp("group1")
    shots = os.environ.get("GROUP1_SHOTS")
    plan = []
    for name in ("metformin", "lidocaine", "mixed"):
        (folder / f"{name}.html").write_text(_page(name), encoding="utf-8")
        for w in WIDTHS:
            for mode in ("light", "dark"):
                for wide in (False, True):
                    for opened in (False, True):
                        shot = (str(pathlib.Path(shots) / f"{name}-{w}-{mode}-{'wide' if wide else 'plain'}-"
                                f"{'open' if opened else 'closed'}.png") if shots else None)
                        plan.append({"file": str(folder / f"{name}.html"), "name": name, "width": w, "mode": mode,
                                     "wide": wide, "open": opened, "shot": shot})
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    done = subprocess.run([node, str(PROBE), str(folder / "plan.json")], capture_output=True, text=True,
                          cwd=str(ROOT), timeout=280)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def _where(p):
    return f'{p["name"]} at {p["width"]} {p["mode"]} {"wide" if p["wide"] else "plain"} {"open" if p["open"] else "closed"}'


def test_at_390_no_heading_leaves_one_word_alone(probe):
    for p in (p for p in probe if p["width"] == 390):
        for h in p["headings"]:
            assert h["count"] == 1 or len(h["lastLine"]) > 1, (_where(p), h)


def test_at_320_nothing_overflows(probe):
    for p in (p for p in probe if p["width"] == 320):
        assert not p["overflow"] and not p["outside"], (_where(p), p["outside"])


def test_at_1280_the_open_list_is_one_column_spanning_the_box_and_no_lidocaine_name_wraps(probe):
    # Kashish, 15 Dec 2026: one column at every width (the page's column is 760 px at 1280, too narrow for two).
    for p in (p for p in probe if p["width"] == 1280 and p["open"]):
        for g in p["groups"]:
            assert abs(g["rowBox"]["w"] - p["sectionBox"]["w"]) < 3, _where(p)
            for i in g["items"]:
                assert i["li"]["r"] - i["li"]["l"] > g["rowBox"]["w"] - 60, (_where(p), i["symbol"])  # the whole row
                if i["nameLines"]:  # one protein in metformin's group has no symbol and no name: its id alone
                    assert abs(i["sym"]["t"] - i["full"]["t"]) < 4, (_where(p), i["symbol"])  # the name's first line
                if p["name"] == "lidocaine":
                    assert i["nameLines"] == 1, (_where(p), i["symbol"])


def test_the_open_list_is_one_column_at_every_width(probe):
    for p in (p for p in probe if p["open"]):
        for g in p["groups"]:
            assert len({round(i["li"]["l"]) for i in g["items"]}) == 1, _where(p)
            tops = [i["li"]["t"] for i in g["items"]]
            assert tops == sorted(tops), _where(p)


def test_a_group_row_spans_the_box_at_every_width(probe):
    for p in probe:
        for g in p["groups"]:
            for one in p["ones"]:
                assert abs(g["rowBox"]["w"] - one["row"]["w"]) < 1, _where(p)
            assert g["summary"]["l"] - g["rowBox"]["l"] < 40, _where(p)


def test_the_button_is_44_px_tall_and_its_words_follow_open_and_closed(probe):
    for p in probe:
        for g in p["groups"]:
            assert g["summary"]["h"] >= 44, _where(p)
            n = len(g["items"])
            assert g["summaryText"].startswith("Show fewer" if p["open"] else f"Show the {n} proteins"), _where(p)


def test_the_direction_is_on_the_group_or_on_each_protein_never_both(probe):
    for p in probe:
        for g in p["groups"]:
            if p["name"] == "mixed":
                assert g["groupDir"] is None
                if p["open"]:
                    assert [i["dir"] for i in g["items"]] == ["Turns it up", "Turns it down", "Unknown"], _where(p)
            else:
                assert g["groupDir"] == "Turns it down" and all(i["dir"] is None for i in g["items"])


def test_a_protein_alone_has_its_direction_at_the_right_edge(probe):
    for p in probe:
        for one in p["ones"]:
            assert one["dir"]["r"] >= one["row"]["r"] - 21, _where(p)       # the row's 20 px padding
            assert one["dir"]["t"] - one["row"]["t"] < 24, _where(p)        # beside the symbol, not under it
