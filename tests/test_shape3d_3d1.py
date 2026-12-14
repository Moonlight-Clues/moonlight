"""Ticket 3D1. The protein's shape in 3D, loaded only when the visitor taps.

No network. The small test site MED3's tests build (tests/med3/helper.py), with NR3C1's real AlphaFold drawing
(moonlight/protein_shapes/P04150.csv.gz); BMPR2, TP53 and INS have no drawing.

1. Nothing changes until the tap. tests/3d1/protein_pages_before.json holds the SHA-256 of the four pages drawn
   on main before 3D1 (tests/3d1/make_before.py). Each page drawn now, with 3D1's three pieces taken out (the
   button block, its CSS, its small script), must hash to exactly that. The pieces themselves ask for nothing:
   no address in them is loaded before the tap. In a real browser (node with playwright), the old page and the
   new page make exactly the same requests and the same layout shift, and print to the same picture.
2. On the tap (browser, network stubbed): Moonlight's view script and its pinned 3Dmol.js, then AlphaFold DB's
   .cif, and only the .cif (MAIN 9, 3D1 ruling); the shape is really drawn, its helices are the file's own helix
   records (insulin), and the view opens with the cartoon in AlphaFold's four colours, the key
   and the credit; Escape closes it and gives focus back to the button. If anything fails: one plain line, no
   view, and the drawing exactly as it was.
3. No button without a model. Print shows the still drawing only.
4. The build's AlphaFold check (scripts/check_alphafold.py), on AlphaFold DB's saved answers (fixtures/3d1/).
"""

import copy
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

import chrome  # ticket CHROME1: the pins hash each page without its header and footer
import chg2_restore  # ticket CHG2: All changes opens the page, undone first (tests/chg2_restore.py)
import da2_restore  # ticket DA2: layout CSS/HTML, undone first (tests/da2_restore.py)
import first1_restore  # ticket FIRST1 (tests/first1_restore.py)
import ui3_restore  # ticket UI3: the newest change, undone first (tests/ui3_restore.py)
import test_protein_pages_pp2 as pp2
from test_protein_pages_pp2 import built  # noqa: F401  (fixture)

from moonlight import protein_page, protein_shape, shape3d

pytestmark = pp2.pytestmark
ROOT = pp2.ROOT
HERE = ROOT / "tests" / "3d1"
FIXTURES = ROOT / "fixtures" / "3d1"
PINS = json.loads((HERE / "protein_pages_before.json").read_text(encoding="utf-8"))
NR3C1_ACC = "P04150"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BEFORE = _load("make_before_3d1", HERE / "make_before.py")
CHECK = _load("check_alphafold", ROOT / "scripts" / "check_alphafold.py")


def pieces(acc=NR3C1_ACC, symbol="NR3C1"):
    """3D1's three pieces, exactly as a page carries them."""
    return (shape3d.block_html(acc, symbol), shape3d.CSS, f"<script>{shape3d.JS}</script>\n")


def without_3d(page):
    """The page with 3D1's pieces taken out: as it was drawn before 3D1."""
    for piece in pieces():
        assert page.count(piece) == 1
        page = page.replace(piece, "", 1)
    return page


@pytest.fixture(scope="module")
def pages(built, tmp_path_factory):  # noqa: F811
    folder = tmp_path_factory.mktemp("3d1")
    with pytest.MonkeyPatch.context() as mp:
        drawn = BEFORE.draw(built, mp, folder)
        client = pp2._client(built, mp)
        files = {name: client.get(shape3d.ROUTE + name) for name in
                 (shape3d.VIEW_NAME, shape3d.LIBRARY["file"], *shape3d.LIBRARY["licence_files"], "view.js", "pin.json")}
        mp.delenv(protein_shape.SETTING)
        files["off"] = client.get(shape3d.ROUTE + shape3d.VIEW_NAME)
    return {"pages": drawn, "files": files, "folder": folder}


# ---- 1. nothing changes until the tap ---------------------------------------------------------

def test_the_pins_are_the_four_pages_drawn_before_3d1():
    assert sorted(PINS) == sorted(BEFORE.PAGES) and len(PINS) == 4


def test_taking_out_the_three_pieces_gives_back_every_page_as_it_was(pages):
    found = {}
    for address in PINS:
        page = da2_restore.restore(chg2_restore.restore(first1_restore.restore(ui3_restore.restore(pages["pages"][address]))))  # ticket UI3 first, then FIRST1: its one CSS rule
        if address == "/protein/nr3c1":
            found[address] = chrome.sha(without_3d(page))
        else:
            found[address] = chrome.sha(page)
    if os.environ.get("WRITE_3D1_PINS") == "1":
        (HERE / "protein_pages_before.json").write_text(
            json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for address, wanted in PINS.items():
        page = da2_restore.restore(chg2_restore.restore(first1_restore.restore(ui3_restore.restore(pages["pages"][address]))))
        if address == "/protein/nr3c1":
            assert chrome.sha(page) != wanted              # the button is there ...
            assert found[address] == wanted  # ... and it is the only change
        else:
            assert "s3d" not in page and "shape3d" not in page
            assert found[address] == wanted, address     # no drawing: byte for byte as before (chrome aside)


def test_the_button_sits_under_the_drawing(pages):
    page = pages["pages"]["/protein/nr3c1"]
    assert page.index("</figure>") < page.index('id="shape-3d"') < page.index('id="uniprot"')
    assert page.index("</figure>") + len("</figure>") == page.index('<div class="s3d"')


def test_the_pieces_ask_for_nothing_before_the_tap():
    block, css, script = pieces()
    for piece in (block, css, script):
        low = piece.lower()
        if piece is script:   # the script sets .src, but only inside the click handler (checked below)
            low = low.replace('s.src=b.getattribute("data-view")', "")
        for loader in ("src=", "href=", "url(", "@import", "<link", "<img", "<iframe", "srcset", "preload", "prefetch",
                       "preconnect", "fetch(", "xmlhttprequest", "<object", "<embed", "<video", "<audio"):
            assert loader not in low, loader
    # The only outside address is AlphaFold DB's, as a plain attribute the view script reads on the tap.
    assert re.findall(r"https?://[^\"' ]+", block) == [shape3d.model_base(NR3C1_ACC)]
    assert "http" not in css and "http" not in script
    # The small script does nothing until the click: the view script is asked for inside the click handler only.
    js = shape3d.JS
    assert js.index('addEventListener("click"') < js.index('createElement("script")') < js.index("s.src=")
    assert js.count("createElement") == 1 and "setTimeout" not in js and "requestIdleCallback" not in js


def test_the_pieces_are_small():
    sizes = shape3d.sizes(NR3C1_ACC, "NR3C1")
    assert sizes["page"] < 3000 and sizes["page_gzip"] < 1400


# ---- the library, served from Moonlight ---------------------------------------------------------

def test_the_library_is_pinned_and_unchanged():
    raw = shape3d.LIBRARY_FILE.read_bytes()
    assert shape3d.LIBRARY["version"] == "2.5.5" and shape3d.LIBRARY["file"] == "3Dmol-2.5.5-min.js"
    assert len(raw) == shape3d.LIBRARY["bytes"]
    assert hashlib.sha256(raw).hexdigest() == shape3d.LIBRARY["sha256"]
    assert b"3dmol v2.5.5" in (shape3d.FOLDER / "3Dmol-2.5.5-min.js.LICENSE.txt").read_bytes()


def test_the_bsd_licence_file_is_in_the_repo():
    text = (shape3d.FOLDER / "LICENSE-3Dmol.txt").read_text(encoding="utf-8")
    assert "BSD-3-Clause" in text and "University of Pittsburgh" in text
    assert "Redistributions of source code must retain the above copyright" in text
    assert shape3d.LIBRARY["licence"] == "BSD-3-Clause"


def test_moonlight_serves_the_library_and_the_view_script_and_nothing_else(pages):
    files = pages["files"]
    lib = files[shape3d.LIBRARY["file"]]
    assert lib.status_code == 200 and lib.content == shape3d.LIBRARY_FILE.read_bytes()
    assert lib.headers["content-type"].startswith("text/javascript")
    assert "immutable" in lib.headers["cache-control"]
    view = files[shape3d.VIEW_NAME]
    assert view.status_code == 200 and view.text == shape3d.VIEW_JS
    for name in shape3d.LIBRARY["licence_files"]:
        assert files[name].status_code == 200
    assert files["view.js"].status_code == 404 and files["pin.json"].status_code == 404   # the template, the pin: not served
    assert files["off"].status_code == 404                                                # behind the protein switch


def test_the_view_script_loads_the_library_from_moonlight_never_a_cdn():
    js = shape3d.VIEW_JS
    assert '"/shape3d/3Dmol-2.5.5-min.js"' in js
    assert "http" not in js   # the only outside address is AlphaFold DB's, read from the button
    assert shape3d.VIEW_NAME == f"view-{hashlib.sha256(js.encode()).hexdigest()[:12]}.js"


# ---- the AlphaFold file, the view ----------------------------------------------------------------

def test_the_model_address_is_alphafold_db_v6_for_the_protein_s_uniprot_id():
    assert shape3d.ALPHAFOLD["version"] == 6
    assert shape3d.model_base("P05067") == "https://alphafold.ebi.ac.uk/files/AF-P05067-F1-model_v6"
    assert 'data-model="https://alphafold.ebi.ac.uk/files/AF-P04150-F1-model_v6"' in shape3d.block_html("P04150", "NR3C1")
    js = shape3d.VIEW_JS
    assert 'get(base+".cif")' in js
    # MAIN 9, 3D1 ruling: the .cif only, and no code to repair 3Dmol.js's .bcif reading.
    assert '.bcif"' not in js and '"bcif"' not in js and "arrayBuffer" not in js and "OPER" not in js


def test_the_four_standard_bands_and_their_colours():
    assert [(b["key"], b["above"], b["colour"]) for b in shape3d.BANDS] == [
        ("very_high", 90, "#0053D6"), ("confident", 70, "#65CBF3"), ("low", 50, "#FFDB13"), ("very_low", None, "#FF7D45")]
    assert "cartoon:{colorfunc:function(atom){return band(atom.b)}}" in shape3d.VIEW_JS


def test_escape_closes_the_view_and_focus_goes_back():
    js = shape3d.VIEW_JS
    assert 'make("dialog","s3d-view")' in js and ".showModal()" in js   # a modal dialog: Escape closes it
    assert 'addEventListener("close",function(){button.focus()})' in js
    assert 'aria-haspopup="dialog"' in shape3d.block_html("P04150", "NR3C1")


def test_the_button_has_a_clear_label_and_says_what_the_tap_does():
    block = shape3d.block_html("P04150", "NR3C1")
    assert '<button type="button" class="s3d-open" id="shape-3d-open"' in block
    # The words are the button's own label, so the accessible name says what the tap does.
    assert f'{shape3d.WORDS["button"]["text"]}</span></button>' in block
    assert 'aria-describedby="shape-3d-note"' in block
    assert f'<p class="s3d-note" id="shape-3d-note">{shape3d.WORDS["note"]["text"]}</p>' in block
    assert '<p class="s3d-msg" role="status"></p>' in block
    # Ticket 3D1b: a small rotate icon before the words, in the drawing's line style, hidden from the name.
    icon = block[block.index("<svg"):block.index("</svg>")]
    assert 'aria-hidden="true"' in icon and 'focusable="false"' in icon
    assert 'fill="none"' in icon and 'stroke="currentColor"' in icon and 'stroke-width="2"' in icon
    assert block.index("<svg") < block.index(shape3d.WORDS["button"]["text"])


def test_the_words_are_the_ticket_s_and_all_unsigned():
    data = json.loads(shape3d.WORDS_FILE.read_text(encoding="utf-8"))
    # Ticket HOME3 (MAIN 13, 13 Dec 2026): Shreshth signed every one of them, as the home page shows them all.
    assert data["ticket"] == "3D1" and all(w["signed"] is True for w in data["words"])
    words = {w["key"]: w["text"] for w in data["words"]}
    assert words["button"] == "View in 3D"
    assert words["note"] == "Loads from AlphaFold DB (EMBL-EBI)."
    assert {"very_high", "confident", "low", "very_low"} <= set(words)
    # The credit line is the drawing's own, unchanged.
    assert json.loads(shape3d.VIEW_JS.split("var W=", 1)[1].split(",LIB=", 1)[0])["credit"] == protein_shape.WORDS["credit"]["text"]


def test_the_phone_rule_adds_padding_and_not_a_border():
    """Ticket 3D1b. The 44 px tap area on a phone is padding. The 1 px teal line stays on the face."""
    css = shape3d.CSS
    start = css.index("@media(max-width:540px){")
    phone = css[start:css.index("}", start) + 1]
    assert "padding:" in phone and "border" not in phone
    assert "border:1px solid var(--teal)" in css
    assert "background:transparent" in css and "font-weight:400" in css and "color:var(--teal-text)" in css


# ---- 3. no button without a model; print -----------------------------------------------------------

def test_no_model_no_button():
    assert shape3d.block_html(None, "X") == "" and shape3d.block_html("not an id", "X") == ""
    for symbol, row_id in (("TP53", "ENSG00000141510"), ("INS", "ENSG00000254647"), ("NO MODEL", "ENSG00000053747")):
        assert row_id not in protein_page.shape_ids()
        assert protein_page.shape_figure({"id": row_id, "symbol": symbol}) == ""


# Ticket OT2: these changed with 26.12's protein list. NB-14's file (26.09) gave 18 listed proteins with no
# AlphaFold model; on Open Targets 26.12 there are 998 listed proteins, 970 with a model, and these 28 without.
NO_MODEL_26_12 = (
    ("ENSG00000162551", "ALPL"), ("ENSG00000084674", "APOB"), ("ENSG00000163359", "COL6A3"),
    ("ENSG00000114270", "COL7A1"), ("ENSG00000211452", "DIO1"), ("ENSG00000198947", "DMD"),
    ("ENSG00000106123", "EPHB6"), ("ENSG00000141012", "GALNS"), ("ENSG00000127415", "IDUA"),
    ("ENSG00000211896", "IGHG1"), ("ENSG00000211893", "IGHG2"), ("ENSG00000211897", "IGHG3"),
    ("ENSG00000184611", "KCNH7"), ("ENSG00000118058", "KMT2A"), ("ENSG00000101680", "LAMA1"),
    ("ENSG00000196569", "LAMA2"), ("ENSG00000053747", "LAMA3"), ("ENSG00000130702", "LAMA5"),
    ("ENSG00000107798", "LIPA"), ("ENSG00000104774", "MAN2B1"), ("ENSG00000257335", "MGAM"),
    ("ENSG00000181143", "MUC16"), ("ENSG00000196218", "RYR1"), ("ENSG00000198838", "RYR3"),
    ("ENSG00000166311", "SMPD1"), ("ENSG00000166340", "TPP1"), ("ENSG00000198431", "TXNRD1"),
    ("ENSG00000110799", "VWF"),
)


def test_the_28_listed_proteins_without_an_alphafold_model_get_no_button():
    ids = protein_page.shape_ids()
    assert len(NO_MODEL_26_12) == 28 and len(ids) == 970
    for row_id, symbol in NO_MODEL_26_12:
        assert row_id not in ids
        assert protein_page.shape_figure({"id": row_id, "symbol": symbol}) == ""


def test_print_hides_the_button_and_the_view():
    assert "@media print{.s3d,dialog.s3d-view{display:none!important}}" in shape3d.CSS
    assert "@media print{dialog.s3d-view{display:none!important}}" in shape3d.VIEW_CSS
    # PV-1's own print rule still shows the still drawing.
    assert ".ps .ps-still{display:block!important}" in protein_shape.CSS


# ---- 4. the build's AlphaFold check ----------------------------------------------------------------

def _saved(changes=None, head=200):
    answers = {}
    for acc in shape3d.ALPHAFOLD["sample"]:
        data = json.loads((FIXTURES / f"prediction_{acc}.json").read_text(encoding="utf-8"))
        if changes:
            data = copy.deepcopy(data)
            for entry in data:
                if entry["entryId"] == f"AF-{acc}-F1":
                    entry.update(changes(acc))
        answers[shape3d.ALPHAFOLD["api"].format(acc=acc)] = data

    def get(url, method="GET"):
        if method == "HEAD":
            return (head(url) if callable(head) else head), None
        return (200, answers[url]) if url in answers else (404, None)
    return get


def test_the_saved_answers_pass(monkeypatch):
    monkeypatch.setattr(CHECK, "_get", _saved())
    assert CHECK.check(shape3d.PIN, shape3d.FOLDER, log=lambda line: None) == []
    assert CHECK.main([]) == 0


def test_the_saved_answers_use_the_field_names_the_check_reads():
    for acc in shape3d.ALPHAFOLD["sample"]:
        entry = next(e for e in json.loads((FIXTURES / f"prediction_{acc}.json").read_text()) if e["entryId"] == f"AF-{acc}-F1")
        assert entry["latestVersion"] == 6
        assert entry["cifUrl"] == shape3d.model_base(acc) + ".cif"


def test_alphafold_moving_past_v6_fails_the_build_loudly(monkeypatch, capsys):
    monkeypatch.setattr(CHECK, "_get", _saved(lambda acc: {"latestVersion": 7, "allVersions": [1, 2, 3, 4, 5, 6, 7]}))
    assert CHECK.main([]) == 1
    err = capsys.readouterr().err
    assert "FAILED" in err and "MOVED PAST v6" in err and "its latest version is v7" in err


def test_a_moved_file_address_fails_the_build(monkeypatch, capsys):
    monkeypatch.setattr(CHECK, "_get", _saved(lambda acc: {"cifUrl": f"https://alphafold.ebi.ac.uk/files/new/AF-{acc}-F1.cif"}))
    assert CHECK.main([]) == 1
    assert "cifUrl is" in capsys.readouterr().err


def test_a_file_that_does_not_answer_fails_the_build(monkeypatch, capsys):
    monkeypatch.setattr(CHECK, "_get", _saved(head=lambda url: 404 if url.endswith(".cif") else 200))
    assert CHECK.main([]) == 1
    assert "-model_v6.cif answered 404" in capsys.readouterr().err


def test_no_canonical_model_fails_the_build(monkeypatch):
    get = _saved()
    monkeypatch.setattr(CHECK, "_get", lambda url, method="GET": (200, []) if method == "GET" else get(url, method))
    problems = CHECK.check(shape3d.PIN, shape3d.FOLDER, log=lambda line: None)
    assert len(problems) == len(shape3d.ALPHAFOLD["sample"]) and "no canonical model" in problems[0]


def test_a_changed_library_file_fails_the_build(monkeypatch, tmp_path):
    monkeypatch.setattr(CHECK, "_get", _saved())
    for name in shape3d.LIBRARY["licence_files"]:
        shutil.copy(shape3d.FOLDER / name, tmp_path / name)
    (tmp_path / shape3d.LIBRARY["file"]).write_bytes(shape3d.LIBRARY_FILE.read_bytes() + b"\n")
    problems = CHECK.check(shape3d.PIN, tmp_path, log=lambda line: None)
    assert any("sha256 differs" in p for p in problems) and any("bytes, pinned" in p for p in problems)


def test_the_image_build_runs_the_check():
    docker = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "RUN python scripts/check_alphafold.py\n" in docker
    assert "!scripts/check_alphafold.py" in (ROOT / ".dockerignore").read_text(encoding="utf-8")


# ---- 1 and 2 in a real browser -----------------------------------------------------------------------

@pytest.fixture(scope="module")
def seen(pages):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    folder = pages["folder"]
    new = pages["pages"]["/protein/nr3c1"]
    (folder / "new.html").write_text(new, encoding="utf-8")
    (folder / "old.html").write_text(without_3d(new), encoding="utf-8")
    view = folder / shape3d.VIEW_NAME
    view.write_text(shape3d.VIEW_JS, encoding="utf-8")
    plan = {"files": {shape3d.ROUTE + shape3d.VIEW_NAME: str(view),
                      shape3d.ROUTE + shape3d.LIBRARY["file"]: str(shape3d.LIBRARY_FILE)},
            "model": {"cif": str(FIXTURES / "AF-P01308-F1-model_v6.cif")},
            "items": []}
    for name, html, extra in (("old", "old.html", {"print": True}), ("new", "new.html", {"print": True}),
                              ("tap", "new.html", {"tap": True, "stub": "ok", "escape": True, "keys": True}),
                              ("all-fail", "new.html", {"tap": True, "stub": "all-fail"}),
                              ("lib-fails", "new.html", {"tap": True, "stub": "lib-fails"}),
                              ("night", "new.html", {"tap": True, "stub": "ok", "mode": "dark"}),
                              ("size-day", "new.html", {"measure": True, "width": 390, "height": 844}),
                              ("size-night", "new.html", {"measure": True, "width": 390, "height": 844, "mode": "dark"}),
                              ("phone", "new.html", {"tap": True, "stub": "ok", "phone": True, "width": 390, "height": 844})):
        plan["items"].append({"name": name, "html": str(folder / html), "width": 1280, "height": 900,
                              "mode": "light", "stub": "ok", **extra})
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    done = subprocess.run([node, str(HERE / "probe.js"), str(folder / "plan.json")], capture_output=True, text=True,
                          timeout=240)
    assert done.returncode == 0, done.stderr
    return {r["name"]: r for r in json.loads(done.stdout)}


def _urls(result, moment):
    return [r["url"] for r in result["requests"] if r["moment"] == moment]


def test_before_the_tap_the_browser_asks_for_exactly_what_it_asked_for_before(seen):
    # The same requests, each as many times (the font and the counting script load side by side, so their
    # order is not fixed from one run to the next).
    assert sorted(_urls(seen["new"], "before")) == sorted(_urls(seen["old"], "before"))
    assert not [u for u in _urls(seen["new"], "before") if "alphafold" in u or "/shape3d/" in u]
    assert seen["new"]["before"]["cls"] == seen["old"]["before"]["cls"]
    assert seen["new"]["errors"] == [] and seen["old"]["errors"] == []
    assert seen["new"]["before"]["button"]["visible"] and seen["new"]["before"]["noteVisible"]
    assert seen["old"]["before"]["button"] is None


def test_print_is_unchanged(seen):
    assert seen["new"]["printState"]["printHidden"]
    assert seen["new"]["printText"] == seen["old"]["printText"]
    assert seen["new"]["printHash"] == seen["old"]["printHash"]   # the very same picture on paper
    assert seen["new"]["printState"]["still"]                       # the still drawing prints


def test_the_tap_loads_moonlight_s_files_then_the_cif_and_opens_the_view(seen):
    tap = seen["tap"]
    after = _urls(tap, "after")
    # First the view script, then the library and the .cif side by side. Never a .bcif (MAIN 9, 3D1 ruling).
    assert after[0] == "http://moonlight.test" + shape3d.ROUTE + shape3d.VIEW_NAME
    assert sorted(after[1:]) == sorted(["http://moonlight.test" + shape3d.ROUTE + shape3d.LIBRARY["file"],
                                        shape3d.model_base(NR3C1_ACC) + ".cif"])
    state = tap["after"]
    assert tap["errors"] == []
    assert state["dialog"]["open"] and state["dialog"]["label"] == "NR3C1's predicted shape in 3D"
    # MAIN 9 (3D1b): focus starts on Close, not on the picture. Arrow keys still work once Tab reaches it.
    assert state["stage"]["canvas"] and state["active"] == "shape-3d-close" and state["stage"]["atoms"] > 800
    assert state["stage"]["inked"] > 5000   # the shape is really drawn on the canvas, not only read
    bands = [int(n) for n in state["stage"]["bands"].split(",")]
    assert sum(bands) == state["stage"]["atoms"] and len(bands) == 4
    assert [k["text"] for k in state["dialog"]["key"]] == [shape3d.WORDS[b["key"]]["text"] for b in shape3d.BANDS]
    assert [k["colour"] for k in state["dialog"]["key"]] == ["rgb(0, 83, 214)", "rgb(101, 203, 243)", "rgb(255, 219, 19)",
                                                             "rgb(255, 125, 69)"]
    assert state["dialog"]["credit"] == protein_shape.WORDS["credit"]["text"]
    assert state["msg"] == "" and not state["spinner"]
    assert tap["busySeen"]["msg"] == shape3d.WORDS["loading"]["text"] and tap["busySeen"]["spinner"]
    assert not tap["afterEscape"]["dialog"]["open"] and tap["afterEscape"]["active"] == "shape-3d-open"


def _helix_records(path):
    """Residue numbers inside the file's right-handed helix records (_struct_conf, conf_type_id HELX_RH_...)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("_struct_conf."))
    cols = []
    while lines[start + len(cols)].startswith("_struct_conf."):
        cols.append(lines[start + len(cols)][len("_struct_conf."):].strip())
    found = set()
    for line in lines[start + len(cols):]:
        if line.startswith("#"):
            break
        row = dict(zip(cols, line.split()))
        if row["conf_type_id"].startswith("HELX_RH_"):
            found |= set(range(int(row["beg_auth_seq_id"]), int(row["end_auth_seq_id"]) + 1))
    return found


def test_insulin_s_helices_as_drawn_match_the_helix_records_in_its_cif(seen):
    # MAIN 9: the cartoon's helices are the file's own records, not 3Dmol.js's guess.
    wanted = _helix_records(FIXTURES / "AF-P01308-F1-model_v6.cif")
    assert wanted == set(range(2, 18)) | set(range(36, 43)) | set(range(103, 107))   # the file, read by hand
    drawn = {int(n) for n in seen["tap"]["after"]["stage"]["helices"].split(",") if n}
    assert drawn == wanted


def test_no_bcif_is_ever_asked_for(seen):
    for result in seen.values():
        assert not [r for r in result["requests"] if r["url"].endswith(".bcif")]


@pytest.mark.parametrize("name", ["all-fail", "lib-fails"])
def test_if_anything_fails_one_plain_line_and_the_drawing_is_kept(seen, name):
    result = seen[name]
    assert result["after"]["msg"] == shape3d.WORDS["error"]["text"]
    assert result["after"]["dialog"] is None and not result["after"]["spinner"]
    assert result["after"]["figure"] == result["before"]["figure"] and result["after"]["still"]
    assert result["after"]["active"] == "shape-3d-open" and result["errors"] == []


def test_night_view_opens_too(seen):
    assert seen["night"]["after"]["dialog"]["open"] and seen["night"]["errors"] == []


def test_at_390_the_button_is_about_two_thirds_tall_and_the_tap_area_is_44(seen):
    """Ticket 3D1b. At a phone width the outlined face is about two-thirds of the old 44 px pill,
    and the tap area is 44 px of padding, not of border. Day and night use the page's teal variables."""
    for name in ("size-day", "size-night"):
        m = seen[name]["measure"]
        face, button = m["face"], m["button"]
        assert 27 <= face["h"] <= 33, (name, face["h"], "about two-thirds of 44")
        assert button["h"] >= 44, (name, button["h"])
        assert button["border"] == 0, "the tap area is not made of border"
        assert face["border"] == 1
        assert abs((button["pad"] + face["h"]) - button["h"]) <= 1.5, (name, button, face)
        assert button["bg"][-1] == 0 and face["bg"][-1] == 0, "no fill"
        assert face["borderColor"] == m["teal"] and face["color"] == m["tealText"]
        assert face["weight"] == "400" and button["weight"] == "400"
        assert m["name"] == "View in 3D", "the accessible name still says what the tap does"
        assert m["note"] == shape3d.WORDS["note"]["text"]
        icon = m["icon"]
        assert icon["hidden"] == "true" and icon["focusable"] == "false"
        assert icon["fill"] == "none" and icon["stroke"] == "currentColor" and icon["before"]
        assert seen[name]["errors"] == []


def test_at_390x844_the_dialog_fits_whole_and_the_canvas_shrinks(seen):
    """Ticket 3D1b, MAIN 9. On a phone the open 3D dialog fits in the screen: the credit line is not
    clipped and Close is on screen without scrolling. The canvas gets shorter. The words do not."""
    fit = seen["phone"]["fit"]
    assert fit["viewport"] == {"w": 390, "h": 844}
    dialog = fit["dialog"]
    assert dialog["scroll"] <= dialog["client"] + 1, "the dialog itself does not scroll"
    assert dialog["top"] >= -1 and dialog["bottom"] <= fit["viewport"]["h"] + 1
    assert fit["credit"]["inside"] and fit["credit"]["height"] >= 12
    assert fit["credit"]["text"] == protein_shape.WORDS["credit"]["text"]
    assert fit["credit"]["scroll"] <= fit["credit"]["client"] + 2
    shut = fit["shut"]
    assert shut["inside"] and shut["height"] >= 44, shut
    assert shut["text"] == protein_shape.WORDS["close"]["text"]
    assert 0 <= shut["top"] and shut["bottom"] <= fit["viewport"]["h"]
    for word in fit["words"]:
        assert word["inside"], word
        assert word["flexShrink"] == "0", word
        assert word["scroll"] <= word["client"] + 2, word
    stage = fit["stage"]
    assert float(stage["flexShrink"]) >= 1
    assert 80 <= stage["height"] < stage["cap"] - 8, (stage["height"], stage["cap"])
    assert seen["phone"]["errors"] == []


def test_at_390x844_focus_stays_in_the_dialog(seen):
    """Ticket 3D1b, MAIN 9. Focus starts on Close. Tab and Shift-Tab stay inside the dialog.
    Escape or Close puts focus back on the View in 3D button."""
    phone = seen["phone"]
    trap = phone["trap"]
    assert trap["start"]["id"] == "shape-3d-close" and trap["start"]["inside"]
    steps = trap["tab"] + trap["shift"]
    assert steps and all(step["inside"] for step in steps)
    assert {step["id"] for step in steps} <= {"shape-3d-close", "shape-3d-stage"}
    assert "shape-3d-stage" in {step["id"] for step in trap["tab"]}
    assert "shape-3d-close" in {step["id"] for step in trap["tab"]}
    assert "shape-3d-close" in {step["id"] for step in trap["shift"]}
    escaped = trap["afterEscape"]
    assert escaped["dialog"] is None or not escaped["dialog"]["open"]
    assert escaped["active"] == "shape-3d-open"
    assert "View in 3D" in escaped["button"]["text"]
    assert trap["reopen"]["id"] == "shape-3d-close" and trap["reopen"]["inside"]
    closed = trap["afterClose"]
    assert closed["dialog"] is None or not closed["dialog"]["open"]
    assert closed["active"] == "shape-3d-open"
    assert "View in 3D" in closed["button"]["text"]
    assert phone["errors"] == []
