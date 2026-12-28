"""Ticket SHAPEPIN1 (MAIN 14). TP53 (ENSG00000141510) gets its AlphaFold shape: P04637.csv.gz, copied unchanged from
branch data-pv1 at 2c70f33505fbca71af06bbc55a28bf09575d56fc (sha256 checked against that branch's SHA256SUMS), and
its id in protein_shape_ids.json.

Behaviour only, no network: the real protein_shape_ids.json and protein_shapes/ folder.
"""

import json
import pathlib
import re

from moonlight import api, mcp_shape_view, protein_page, protein_shape

ROOT = pathlib.Path(__file__).resolve().parent.parent
IDS = ROOT / "moonlight" / "protein_shape_ids.json"
SHAPES = ROOT / "moonlight" / "protein_shapes"
TP53 = {"id": "ENSG00000141510", "slug": "tp53", "symbol": "TP53", "name": "Tumor protein p53"}
TP53_ACC = "P04637"


def _pinned() -> dict:
    return json.loads(IDS.read_text(encoding="utf-8"))["ids"]


def test_tp53_is_pinned_to_its_file():
    assert _pinned()[TP53["id"]] == TP53_ACC
    rows = protein_shape.load(TP53_ACC)
    assert rows is not None and len(rows) == 393  # TP53 is 393 residues long


def test_pinned_count_matches_the_files_in_the_folder():
    files = {p.name[:-len(".csv.gz")] for p in SHAPES.glob("*.csv.gz")}
    accessions = set(_pinned().values())
    # Ticket SCI3f: the 968 committed files stay in git; the other pinned accessions arrive at image build.
    assert len(files) == 968 and files <= accessions
    line = re.search(r"^This folder holds ([0-9,]+) files named", (SHAPES / "CREDIT.txt").read_text(encoding="utf-8"),
                     re.M)
    assert line and int(line.group(1).replace(",", "")) == len(files)


def test_tp53_page_shows_a_shape(monkeypatch):
    monkeypatch.setenv("PROTEIN_PAGES_ENABLED", "1")
    monkeypatch.delenv("MOONLIGHT_SHAPE_IDS_FILE", raising=False)
    monkeypatch.delenv("MOONLIGHT_SHAPES_DIR", raising=False)
    figure = protein_page.shape_figure(TP53)
    assert '<figure class="ps"' in figure


class _OneProtein:
    def by_slug(self, slug):
        return dict(TP53) if slug == TP53["slug"] else None


def test_show_protein_shape_has_tp53s_panel(monkeypatch):
    monkeypatch.delenv("MOONLIGHT_SHAPE_IDS_FILE", raising=False)
    monkeypatch.delenv("MOONLIGHT_SHAPES_DIR", raising=False)
    monkeypatch.setattr(api, "_proteins", _OneProtein(), raising=False)
    data = mcp_shape_view.panel_data(TP53["slug"])
    assert data is not None
    assert data["uniprot"] == TP53_ACC and data["symbol"] == "TP53"
    assert data["still_svg"].startswith("<svg")


def test_the_script_keeps_extra_even_when_unlisted():
    import importlib.util
    spec = importlib.util.spec_from_file_location("pick_protein_shapes_shapepin1", ROOT / "scripts" / "pick_protein_shapes.py")
    pick = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pick)
    assert pick.EXTRA == {TP53["id"]: TP53_ACC}
    # One listed protein ("A"), TP53 not listed: the kept set still holds every EXTRA protein whose file is there.
    result = pick.pick(["A"], {"A": ["P00533"]}, {"P00533", TP53_ACC})
    assert result["ids"] == {"A": "P00533", TP53["id"]: TP53_ACC}
    assert set(pick.EXTRA.items()) <= set(result["ids"].items())
