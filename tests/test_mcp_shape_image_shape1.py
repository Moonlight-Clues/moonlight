"""Ticket SHAPE1. A still picture of the protein's shape in an MCP answer, for assistants without MCP Apps, behind
MCP_SHAPE_IMAGE_ENABLED (off by default), with PROTEIN_PAGES_ENABLED and DATA_JSON_ENABLED. Ticket SHAPE3 moved the
picture from moonlight_get_protein to moonlight_show_protein_shape; the tests that read the picture now call that
tool, and get_protein is main's answer with the switch on too.

No network: the small site MED3's, PP-2's and AG3's tests build (tests/med3/helper.py), with every outside request
refused, mcp's in-process Client (no socket, no HTTP), and one-protein proteins.sqlite files written by the build's
own writer (as PROT1's tests do) for TAFAZZIN and PDE5A, read with the real protein_shape_ids.json.

TAFAZZIN (ENSG00000102125, Q16635) has no pinned shape: protein_shape_ids.json does not name it and protein_shapes/
holds no Q16635 file (PROT1's test_the_pinned_file_names_q16635_and_the_shape_list_does_not pins that). So
TAFAZZIN is the protein that gets no picture, and PDE5A (ENSG00000138735, O76074, the tools' own example) is the
one that gets one.

Switch off, the server must be main's, byte for byte. tests/shape1/off_before.json holds what main's server answered
(tools/list, and get_protein for every protein of the small site, by symbol and by slug, and for TAFAZZIN, PDE5A and
a name that is no protein, as sha256 of the exact JSON), for three cases: get_protein's switches on, DATA_JSON_ENABLED
off, and PROTEIN_PAGES_ENABLED off. It was written on main (6c77b140) by copying this file into a checkout of main and
running there:
    SHAPE1_RECORD_OFF=1 python -m pytest tests/test_mcp_shape_image_shape1.py -k switch_off_is_main
This branch only compares with it and never writes it.
"""

import base64
import hashlib
import io
import json
import os
import pathlib
import sqlite3
import sys

import anyio
import pytest
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, data_json, mcp_server, protein_page, protein_shape  # noqa: E402

pytestmark = helper.MARKS

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
GOLDEN = HERE / "shape1" / "off_before.json"
SETTING = "MCP_SHAPE_IMAGE_ENABLED"  # written out: main has no such name, and the recorder runs there too
RECORDING = os.environ.get("SHAPE1_RECORD_OFF") == "1"
NOT_A_PROTEIN = "NOT-A-PROTEIN-SHAPE1"
TOOL = "moonlight_get_protein"
SHAPE_TOOL = "moonlight_show_protein_shape"  # ticket SHAPE3: the picture is this tool's now
# Each case: (DATA_JSON_ENABLED on, PROTEIN_PAGES_ENABLED on).
CASES = {"both_on": (True, True), "data_json_off": (False, True), "protein_pages_off": (True, False)}
TAFAZZIN = ("ENSG00000102125", "tafazzin", "TAFAZZIN", "Q16635")
PDE5A = ("ENSG00000138735", "pde5a", "PDE5A", "O76074")
# Ticket SCI3f: TAFAZZIN gains a shape. NBPF14's model is partial, so it stays the protein with no picture.
# Its two golden keys are recorded beside TAFAZZIN and PDE5A. Every earlier golden entry stays as it was.
NBPF14 = ("ENSG00000270629", "nbpf14", "NBPF14", "Q5TI25")
ONE_ROW = (TAFAZZIN, PDE5A, NBPF14)
CREDIT = "Shape: AlphaFold DB model, CC BY 4.0. Turn it in 3D: https://moonlightclues.com/protein/pde5a."
PNG_HEAD = b"\x89PNG\r\n\x1a\n"


def image():
    from moonlight import mcp_shape_image  # not on main: imported here so the recorder runs there
    return mcp_shape_image


# ---------------------------------------------------------------- the site
@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("shape1")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, cut_xz=helper.CUT_26_12, clue_links=links)
    medicines = folder / "medicines.sqlite"
    proteins = folder / "proteins.sqlite"
    MP2 = helper.load_script("build_medicines")
    PP1 = helper.load_script("build_proteins")
    MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
              facts=MP2.DEFAULT_FACTS, addresses=MP2.DEFAULT_ADDRESSES)
    PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    one = {}
    for pid, slug, symbol, acc in ONE_ROW:  # one-protein files, as PROT1's _tafazzin_db
        path = folder / f"one_{slug}.sqlite"
        PP1.write_rows(path, {pid: {"id": pid, "slug": slug, "symbol": symbol, "name": symbol,
                                    "sentence": "", "level": "listed", "uniprot_id": acc,
                                    "diseases": [], "medicines": [], "clues": []}},
                       {"release": "26.12", "copy_built": "2026-12-06T23:31:57Z"})
        one[symbol] = path
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "folder": folder, "one": one}


def proteins_of(path):
    """(id, slug, symbol) of every protein a proteins.sqlite holds, by slug."""
    db = sqlite3.connect(path)
    rows = db.execute("select id, slug, symbol from protein order by slug").fetchall()
    db.close()
    return rows


def serve(built, monkeypatch, shape=None, data_on=True, pages_on=True, proteins=None):
    """The small site with the real protein_shape_ids.json, its switches as asked; proteins: another
    proteins.sqlite to read instead of the site's."""
    import test_mcp_server_ag3 as ag3
    client = ag3._site(built, monkeypatch, data_on=data_on)
    monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(protein_page.SHAPE_IDS_FILE))
    if proteins is not None:
        monkeypatch.setattr(api, "_proteins", protein_page.Proteins.open(proteins))
    if not pages_on:
        monkeypatch.delenv(protein_shape.SETTING, raising=False)
    if shape is None:
        monkeypatch.delenv(SETTING, raising=False)
    else:
        monkeypatch.setenv(SETTING, shape)
    return client


@pytest.fixture
def clean(monkeypatch):
    import src2_restore  # SRC2: pins drawn with main's sources
    with src2_restore.main_sources():
        yield monkeypatch
    import test_mcp_server_ag3 as ag3
    ag3.ot_copy.forget()
    mcp_server.forget()
    api.forget_answers()
    monkeypatch.undo()
    mcp_server.refresh()


def exact(model) -> str:
    """A result as the wire carries it: by alias (so _meta), nothing unset, keys sorted."""
    return json.dumps(model.model_dump(mode="json", by_alias=True, exclude_none=True), sort_keys=True)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def site_names(built):
    names = []
    for _id, slug, symbol in proteins_of(built["proteins"]):
        names += [symbol, slug]
    return names + [NOT_A_PROTEIN]


def calls(made, names, args=None, tool=TOOL):
    async def go():
        async with Client(made) as client:
            return {name: await client.call_tool(tool, {"symbol": name, **(args or {})}) for name in names}
    return anyio.run(go)


def tools(made):
    async def go():
        async with Client(made) as client:
            return [json.loads(exact(t)) for t in (await client.list_tools()).tools]
    return anyio.run(go)


def snapshot(built, monkeypatch, case, shape=None, names=None):
    """tools/list, and get_protein's exact answers (sha256) for the site's proteins and for each one-row file."""
    data_on, pages_on = CASES[case]
    serve(built, monkeypatch, shape=shape, data_on=data_on, pages_on=pages_on)
    made = mcp_server.build()
    seen = {"tools": tools(made),
            "get_protein": {n: sha(exact(r)) for n, r in calls(made, names or site_names(built)).items()}}
    for symbol, path in built["one"].items():
        serve(built, monkeypatch, shape=shape, data_on=data_on, pages_on=pages_on, proteins=path)
        made = mcp_server.build()
        for args, key in (({}, symbol), ({"detail": "full"}, symbol + "?detail=full")):
            seen["get_protein"][key] = sha(exact(calls(made, [symbol], args)[symbol]))
    return seen


def golden(case=None):
    saved = json.loads(GOLDEN.read_text(encoding="utf-8"))
    return saved if case is None else saved[case]


def without(seen, names):
    return {**seen, "get_protein": {k: v for k, v in seen["get_protein"].items() if k in names}}


# ---------------------------------------------------------------- switch off: main's server, byte for byte
@pytest.mark.parametrize("case", sorted(CASES))
def test_switch_off_is_main_byte_for_byte(built, clean, case):
    seen = snapshot(built, clean, case)
    if RECORDING:
        saved = golden() if GOLDEN.exists() else {}
        saved[case] = seen
        GOLDEN.parent.mkdir(exist_ok=True)
        GOLDEN.write_text(json.dumps(saved, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        return
    assert seen == golden(case)


def test_the_golden_file_covers_the_site_and_both_one_row_proteins():
    saved = golden()
    assert sorted(saved) == sorted(CASES)
    for case in saved.values():
        assert len(case["get_protein"]) >= 7
        for key in ("TAFAZZIN", "PDE5A", "NBPF14", "TAFAZZIN?detail=full", "PDE5A?detail=full",
                    "NBPF14?detail=full", NOT_A_PROTEIN):
            assert key in case["get_protein"]


@pytest.mark.parametrize("value", ["", "0", "false", "off", "no", "2", "enabled"])
def test_any_other_value_is_off(built, clean, value):
    assert snapshot(built, clean, "both_on", shape=value) == golden("both_on")
    assert not image().enabled()


@pytest.mark.parametrize("case", ["data_json_off", "protein_pages_off"])
def test_switch_on_does_nothing_without_get_protein_s_two_switches(built, clean, case):
    assert snapshot(built, clean, case, shape="1") == golden(case)
    assert not image().enabled()


# ---------------------------------------------------------------- the switch
@pytest.mark.parametrize("value", ["1", "true", "on", "yes", " TRUE ", "Yes"])
def test_the_switch_reads_like_the_others(built, clean, value):
    serve(built, clean, shape=value)
    assert image().enabled()


def test_the_switch_name_is_the_ticket_s_and_the_website_never_reads_it():
    assert image().SETTING == SETTING
    readers = sorted(p.name for p in (ROOT / "moonlight").glob("*.py") if SETTING in p.read_text(encoding="utf-8"))
    assert readers == ["add_page.py", "mcp_server.py", "mcp_shape_image.py"]  # ADD3 (merged): the Add page's prompt
    assert SETTING not in (ROOT / "moonlight" / "api.py").read_text(encoding="utf-8")
    # TOOLS1: both services carry it, so /add lists 10 tools.
    assert SETTING in (ROOT / "deploy" / "service.yaml").read_text(encoding="utf-8")


def test_main_s_tools_and_schema_do_not_change_with_the_switch_on(built, clean):
    """Ticket SHAPE3: the switch adds moonlight_show_protein_shape last; main's tools stay main's bytes."""
    serve(built, clean, shape="1")
    seen = tools(mcp_server.build())
    assert seen[:-1] == golden("both_on")["tools"]
    assert seen[-1]["name"] == SHAPE_TOOL and "_meta" not in seen[-1]  # the panel's link only with SHAPE2's switch
    assert mcp_server.SCHEMA == "1"


# ---------------------------------------------------------------- switch on
def on_call(built, monkeypatch, symbol, args=None):
    serve(built, monkeypatch, shape="1", proteins=built["one"][symbol])
    return calls(mcp_server.build(), [symbol], args)[symbol]


def shape_call(built, monkeypatch, symbol):
    """Ticket SHAPE3: moonlight_show_protein_shape, the switch on, on symbol's one-protein file."""
    serve(built, monkeypatch, shape="1", proteins=built["one"][symbol])
    return calls(mcp_server.build(), [symbol], tool=SHAPE_TOOL)[symbol]


def off_call(built, monkeypatch, symbol, args=None):
    serve(built, monkeypatch, proteins=built["one"][symbol])
    return calls(mcp_server.build(), [symbol], args)[symbol]


def picture_of(result) -> bytes:
    images = [c for c in result.content if c.type == "image"]
    assert len(images) == 1
    assert images[0].mime_type == "image/png"
    return base64.b64decode(images[0].data, validate=True)


def test_pde5a_gets_one_png_within_limits_and_the_credit_line(built, clean):
    """Ticket SHAPE3: the picture comes with moonlight_show_protein_shape; get_protein is main's answer, text only."""
    assert exact(on_call(built, clean, "PDE5A")) == exact(off_call(built, clean, "PDE5A"))
    on = shape_call(built, clean, "PDE5A")
    # The answer's own text first; then the picture; then the credit line.
    assert [c.type for c in on.content] == ["text", "image", "text"]
    assert json.loads(on.content[0].text) == on.structured_content
    assert on.content[2].text == CREDIT
    data = picture_of(on)
    assert data.startswith(PNG_HEAD) and len(data) <= 100 * 1024
    from PIL import Image
    with Image.open(io.BytesIO(data)) as pic:
        assert pic.format == "PNG" and pic.size == (600, 600)
        pic.load()
        assert pic.convert("RGB").getpixel((0, 0)) == (255, 255, 255)  # white background


def test_the_picture_is_the_same_bytes_every_time(built, clean):
    first = picture_of(shape_call(built, clean, "PDE5A"))
    second = picture_of(shape_call(built, clean, "PDE5A"))
    assert first == second == image().png("O76074")
    for chunk in (b"tEXt", b"iTXt", b"zTXt", b"tIME", b"eXIf"):  # no time, name or other metadata
        assert chunk not in first


def test_tafazzin_has_no_pinned_shape_and_gets_no_picture(built, clean):
    assert NBPF14[0] not in protein_page.shape_ids()
    assert protein_shape.load(NBPF14[3]) is None
    on = on_call(built, clean, "NBPF14")
    off = off_call(built, clean, "NBPF14")
    assert exact(on) == exact(off)
    assert [c.type for c in on.content] == ["text"]


def test_with_shape2_s_panel_on_too_one_answer_carries_the_picture_and_the_panel_keys(built, clean):
    """SHAPE1 merged with SHAPE2 (PR 443): both switches on, PDE5A's answer is SHAPE2's (same text, structured
    content and _meta) with SHAPE1's picture and credit line after the text. TAFAZZIN gets neither. Ticket SHAPE3:
    the one answer is moonlight_show_protein_shape's now."""
    from moonlight import mcp_shape_view

    def both(symbol, picture):
        serve(built, clean, shape="1" if picture else None, proteins=built["one"][symbol])
        clean.setenv(mcp_shape_view.SETTING, "1")
        return calls(mcp_server.build(), [symbol], tool=SHAPE_TOOL)[symbol]

    panel_only, together = both("PDE5A", False), both("PDE5A", True)
    assert panel_only.meta and mcp_shape_view.DATA_KEY in panel_only.meta
    assert together.meta == panel_only.meta
    assert [c.type for c in together.content] == ["text", "image", "text"]
    assert together.content[0].text == panel_only.content[0].text
    assert together.structured_content == panel_only.structured_content
    assert together.content[2].text == CREDIT
    assert picture_of(together) == image().png("O76074")
    assert exact(both("NBPF14", True)) == exact(both("NBPF14", False))


def test_a_pinned_id_whose_file_is_missing_gets_no_picture(built, clean, tmp_path):
    ids = tmp_path / "ids.json"
    ids.write_text(json.dumps({"ids": {PDE5A[0]: "Q99999"}}), encoding="utf-8")
    serve(built, clean, shape="1", proteins=built["one"]["PDE5A"])
    clean.setenv(protein_page.SHAPE_IDS_ENV, str(ids))
    result = calls(mcp_server.build(), ["PDE5A"])["PDE5A"]
    assert [c.type for c in result.content] == ["text"]


def test_no_match_and_errors_get_no_picture(built, clean):
    serve(built, clean, shape="1", proteins=built["one"]["PDE5A"])
    made = mcp_server.build()
    for name, args in ((NOT_A_PROTEIN, {}), ("", {}), ("PDE5A", {"limit": 0}), ("PDE5A", {"section": "nope"})):
        async def go():
            async with Client(made) as client:
                return await client.call_tool(TOOL, {"symbol": name, **args})
        result = anyio.run(go)
        assert [c.type for c in result.content] == ["text"], (name, args)
        assert "error" in json.loads(result.content[0].text)


def test_the_site_s_proteins_with_a_pinned_shape_get_a_picture_and_the_rest_do_not(built, clean):
    serve(built, clean, shape="1")
    made = mcp_server.build()
    ids = protein_page.shape_ids()
    rows = proteins_of(built["proteins"])
    results = calls(made, [symbol for _id, _slug, symbol in rows], tool=SHAPE_TOOL)  # ticket SHAPE3
    pinned = 0
    for pid, slug, symbol in rows:
        kinds = [c.type for c in results[symbol].content]
        if pid in ids and protein_shape.load(ids[pid]) is not None:
            pinned += 1
            assert kinds == ["text", "image", "text"], symbol
            assert results[symbol].content[2].text == image().credit(f"https://moonlightclues.com/protein/{slug}")
        else:
            assert kinds == ["text"], symbol
            assert json.loads(results[symbol].content[0].text)["error"] == "no_shape", symbol
    assert pinned >= 1


# ---------------------------------------------------------------- the token cap
def test_the_answer_with_the_picture_stays_under_the_cap(built, clean):
    """Ticket SHAPE3: moonlight_show_protein_shape's answer has no rows, so it is short; with the picture and the
    credit line it stays under the cap."""
    result = shape_call(built, clean, "PDE5A")
    answer = json.loads(result.content[0].text)
    total = answer["tokens"] + image().IMAGE_TOKENS + data_json.token_count(result.content[2].text)
    assert total <= data_json.TOKEN_CAP == 20000


def test_a_cap_the_picture_does_not_fit_under_leaves_the_picture_out(built, clean):
    """Ticket SHAPE3: the shape tool's answer has no rows to cut, so a picture that would pass the cap is left
    out, as SHAPE1 left it out, and the cap is never passed by it."""
    whole = shape_call(built, clean, "PDE5A")
    answer = json.loads(whole.content[0].text)
    extra = image().IMAGE_TOKENS + data_json.token_count(whole.content[2].text)
    clean.setattr(mcp_server, "TOKEN_CAP", answer["tokens"] + extra)  # just fits
    assert [c.type for c in calls(mcp_server.build(), ["PDE5A"], tool=SHAPE_TOOL)["PDE5A"].content] == \
        ["text", "image", "text"]
    clean.setattr(mcp_server, "TOKEN_CAP", answer["tokens"] + extra - 1)  # one token short of fitting
    tight = calls(mcp_server.build(), ["PDE5A"], tool=SHAPE_TOOL)["PDE5A"]
    assert [c.type for c in tight.content] == ["text"]
    assert json.loads(tight.content[0].text) == answer


def test_image_tokens_are_the_largest_known_count_for_600_by_600():
    claude = 600 * 600 / 750
    openai_high = 85 + 170 * 4  # 600 x 600 is scaled to 768 x 768: four 512 tiles
    gemini = 258
    assert image().IMAGE_TOKENS == max(claude, openai_high, gemini) == 765


# ---------------------------------------------------------------- every shape
def test_every_shape_file_gives_a_600_by_600_png_of_at_most_100_kb():
    from PIL import Image
    accs = sorted(p.name[:-len(".csv.gz")] for p in protein_shape.shapes_dir().glob("*.csv.gz"))
    assert len(accs) >= 900
    biggest = 0
    for acc in accs:
        data = image().png(acc)
        assert data is not None, acc
        assert len(data) <= 100 * 1024, (acc, len(data))
        biggest = max(biggest, len(data))
        with Image.open(io.BytesIO(data)) as pic:
            assert pic.format == "PNG" and pic.size == (600, 600), acc
    assert biggest > 0


def test_the_picture_is_the_page_s_still():
    """Same backbone, same turn, same pieces: the PNG reads protein_shape's own load, orient and still_plan."""
    src = (ROOT / "moonlight" / "mcp_shape_image.py").read_text(encoding="utf-8")
    for name in ("protein_shape.load(", "protein_shape.orient(", "protein_shape.still_plan("):
        assert name in src
    # Day colours from the page's CSS (web/index.html :root) and protein_shape.CSS's gold share by day.
    css = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    for key, value in image().DAY.items():
        assert f"--{key}:{value}" in css, key
    assert "var(--ps-gold-share,50%)" in protein_shape.CSS and image().GOLD_SHARE == 50
    assert image().colour(0, protein_shape.LAYERS - 1) == (0x2F, 0x77, 0x78)  # the head, nearest layer: teal


def test_the_credit_line_is_unsigned_and_in_its_words_file():
    words = json.loads((ROOT / "moonlight" / "mcp_shape_image_words.json").read_text(encoding="utf-8"))
    assert words["credit"]["signed"] is False
    assert words["credit"]["text"] == "Shape: AlphaFold DB model, CC BY 4.0. Turn it in 3D: {url}."


def test_pillow_is_pinned_and_is_the_one_new_package():
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8").split()
    con = (ROOT / "constraints.txt").read_text(encoding="utf-8")
    assert "pillow==13.0.0" in req and "\npillow==13.0.0\n" in con


def test_claude_md_names_the_new_module_and_its_switch():
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "mcp_shape_image.py" in text and SETTING in text
