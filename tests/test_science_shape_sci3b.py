"""Ticket SCI3b. All binding sites on the shape at once.

"Show on the shape" opens the 3D view with every listed amino acid lit in gold. Closing it returns the reader
to where they were. The gold view exposes window.Moonlight3D.showAll for SCI3a's "Show on the shape ->" link.

Today's one-site Moonlight3D(button, {from, to, ...}) stays, so the current page's buttons still work until
SCI3a replaces them. The plain view ("View in 3D" on a page with no sites) is byte for byte as before.

No network. ERBB2's saved backbone is fixtures/sci1d/; KRAS's is made in the test from the pinned shape file,
the same way SCI1d made ERBB2's.
"""

import hashlib
import json
import os
import pathlib
import shutil
import subprocess

import pytest

import test_r2protein_protein_page as r2

from moonlight import home_v3, protein_page, protein_science, protein_shape, science_box, shape3d

pytestmark = pytest.mark.timeout(480)
ROOT = pathlib.Path(__file__).resolve().parent.parent
ERBB2_CIF = ROOT / "fixtures" / "sci1d" / "AF-P04626-CA-v6.cif"
PROBE = ROOT / "tests" / "sci3b" / "probe.js"
VIEW_JS_TODAY = "e2be1215ecc3d34533963eb302fe6c53cdb482c7f9b90b377cf3ad9a77cee7c5"
HOME_VIEW_TODAY = "view-5166ba14600b.js"

ERBB2_GOLD = "726,727,728,729,730,731,732,733,734,753,845"
KRAS_GOLD = "13,14,15,16,17,18,28,29,30,57,116,117,119,145,146,147"


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _switches(mp):
    mp.setenv(protein_science.SETTING, "1")
    mp.setenv(protein_shape.SETTING, "1")
    mp.delenv("MOONLIGHT_SHAPES_DIR", raising=False)
    mp.delenv(protein_page.SHAPE_IDS_ENV, raising=False)


def _residues(row):
    found = set()
    for site in science_box.shown_sites(row):
        start, end = site["start"], site.get("end") or site["start"]
        found.update(range(start, end + 1))
    return ",".join(str(n) for n in sorted(found))


def kras_page():
    diseases = [("MONDO_0005105", "melanoma", "Melanoma")]
    row = r2._row("KRAS", medicines=[], diseases=diseases, id="ENSG00000133703", uniprot_id="P01116",
                  sentence="Ras protein.")
    return protein_page.render(row, r2.RECORD, medicines=r2._Medicines([]), pages=r2._Pages(diseases))


def _ca_cif(acc):
    """A CA backbone .cif from the pinned shape, as tests/sci1d/make_cif.py writes ERBB2's."""
    rows = protein_shape.load(acc)
    columns = ("group_PDB", "id", "type_symbol", "label_atom_id", "label_alt_id", "label_comp_id", "label_asym_id",
               "label_entity_id", "label_seq_id", "pdbx_PDB_ins_code", "Cartn_x", "Cartn_y", "Cartn_z", "occupancy",
               "B_iso_or_equiv", "pdbx_formal_charge", "auth_seq_id", "auth_comp_id", "auth_asym_id", "auth_atom_id",
               "pdbx_PDB_model_num")
    lines = [f"data_AF-{acc}-CA", "#", f"_entry.id AF-{acc}-CA", "#", "loop_"]
    lines += [f"_atom_site.{c}" for c in columns]
    n = 0
    for k, (residue, x, y, z, plddt) in enumerate(rows):
        n += 1
        lines.append(f"ATOM {n} C CA . UNK A 1 {residue} ? {x:.3f} {y:.3f} {z:.3f} 1.00 {plddt:.2f} ? "
                     f"{residue} UNK A CA 1")
        before, after = rows[max(k - 1, 0)], rows[min(k + 1, len(rows) - 1)]
        bend = [2 * c - b - a for c, b, a in zip((x, y, z), before[1:4], after[1:4])]
        size = sum(v * v for v in bend) ** 0.5 or 1.0
        ox, oy, oz = (c + 1.24 * v / size for c, v in zip((x, y, z), bend))
        n += 1
        lines.append(f"ATOM {n} O O . UNK A 1 {residue} ? {ox:.3f} {oy:.3f} {oz:.3f} 1.00 {plddt:.2f} ? "
                     f"{residue} UNK A O 1")
    return "\n".join(lines + ["#", ""])


# ------------------------------------------------------------------ the scripts

def test_the_plain_view_and_the_home_card_stay_byte_for_byte():
    assert _sha(shape3d.VIEW_JS) == VIEW_JS_TODAY
    assert home_v3.VIEW_NAME == HOME_VIEW_TODAY
    assert "showAll" not in shape3d.VIEW_JS
    assert "GOLD" not in home_v3.VIEW_JS


def test_the_gold_view_exposes_show_all_and_still_takes_one_site():
    gold = shape3d.VIEW_GOLD_JS
    assert "showAll" in gold
    assert "data-show-all-sites" in gold
    assert "data-gold" in gold
    assert "pageYOffset" in gold or "scrollY" in gold
    # SCI1d's one-site call is still read, so today's page keeps working until SCI3a.
    assert "opts.from" in gold
    assert shape3d.VIEW_GOLD_NAME == f"view-{_sha(gold)[:12]}.js"
    assert "http" not in gold


def test_erbb2_and_kras_listed_residues_are_the_ones_the_ticket_names():
    assert _residues(protein_science.row_for_slug("erbb2")) == ERBB2_GOLD
    assert _residues(protein_science.row_for_slug("kras")) == KRAS_GOLD


# ------------------------------------------------------------------ in a real browser

def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    node = _node()
    folder = tmp_path_factory.mktemp("sci3b")
    with pytest.MonkeyPatch.context() as mp:
        _switches(mp)
        pages = {"erbb2": r2.erbb2_page(), "kras": kras_page()}
    for slug, html in pages.items():
        assert 'id="shape-3d-open"' in html and "data-gold=" in html, slug
        (folder / f"{slug}.html").write_text(html, encoding="utf-8")
    kras_cif = folder / "AF-P01116-CA-v6.cif"
    kras_cif.write_text(_ca_cif("P01116"), encoding="utf-8")
    files = {}
    for name, text in ((shape3d.VIEW_GOLD_NAME, shape3d.VIEW_GOLD_JS), (shape3d.VIEW_NAME, shape3d.VIEW_JS)):
        (folder / name).write_text(text, encoding="utf-8")
        files[shape3d.ROUTE + name] = str(folder / name)
    files[shape3d.ROUTE + shape3d.LIBRARY["file"]] = str(shape3d.LIBRARY_FILE)
    shots = os.environ.get("SCI3B_SHOTS", "")
    if shots:
        pathlib.Path(shots).mkdir(parents=True, exist_ok=True)
    plan = {"pages": {slug: str(folder / f"{slug}.html") for slug in pages}, "files": files, "shots": shots,
            "cif": {"erbb2": str(ERBB2_CIF), "kras": str(kras_cif)}}
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    env = os.environ.copy()
    run = subprocess.run([node, str(PROBE), str(folder / "plan.json")], capture_output=True, text=True, timeout=480,
                         cwd=str(ROOT), env=env)
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def test_show_all_lights_every_listed_amino_acid_on_erbb2_and_kras(seen):
    for slug, gold in (("erbb2", ERBB2_GOLD), ("kras", KRAS_GOLD)):
        one = seen[slug]
        assert one["errors"] == [], (slug, one["errors"])
        assert one["before"]["showAll"] == "function", slug
        shown = one["shown"]
        assert shown["open"] and shown["gold"] == gold, (slug, shown["gold"])
        assert shown["goldInk"] > 200, (slug, shown["goldInk"])
        assert shown["atoms"] > 0


def test_close_returns_the_reader_to_where_they_were(seen):
    for slug in ("erbb2", "kras"):
        one = seen[slug]
        closed, before = one["closed"], one["before"]
        assert not closed["open"] and closed["gold"] == ""
        assert closed["activeId"] == "sci3b-show-all", (slug, closed["activeId"])
        assert abs(closed["scrollY"] - before["scrollY"]) <= 2, (slug, before["scrollY"], closed["scrollY"])
        assert abs(closed["scrollX"] - before["scrollX"]) <= 2


def test_the_phone_night_view_lights_every_erbb2_site(seen):
    phone = seen["erbb2Phone"]
    assert phone["errors"] == []
    assert phone["open"] and phone["gold"] == ERBB2_GOLD
    assert phone["goldInk"] > 80


def test_view_in_3d_still_opens_with_no_gold(seen):
    plain = seen["plain"]
    assert plain["errors"] == []
    assert plain["open"] and plain["gold"] in (None, "")
    assert plain["caption"] is None
    assert plain["describedBy"] == "shape-3d-hint shape-3d-key"


def test_one_site_at_a_time_still_works_until_sci3a_takes_the_buttons(seen):
    one = seen["oneSite"]
    assert one["errors"] == []
    assert one["open"] and one["gold"] == "845"
    assert one["caption"] == "Amino acid 845 in gold."
