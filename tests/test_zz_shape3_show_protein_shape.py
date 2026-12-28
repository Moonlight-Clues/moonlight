"""Ticket SHAPE3. moonlight_show_protein_shape, the protein shape's own MCP tool. It carries SHAPE2's MCP Apps panel
(MCP_SHAPE_VIEW_ENABLED) and SHAPE1's still picture (MCP_SHAPE_IMAGE_ENABLED); moonlight_get_protein is text only
again: no ui:// link, no panel data, no picture, whatever the two switches say.

No network: the small site MED3's, PP-2's and AG3's tests build (tests/med3/helper.py), with every outside request
refused, mcp's in-process Client (no socket, no HTTP), and one-protein proteins.sqlite files written by the build's
own writer (as SHAPE1's tests do) for APP, PDE5A and TAFAZZIN, read with the real protein_shape_ids.json.
APP (ENSG00000142192, P05067) and PDE5A (ENSG00000138735, O76074) have a pinned shape; NBPF14 (ENSG00000270629)
has none, because its AlphaFold model is partial (ticket SCI3f).

Both shape switches off, the server must be main's, byte for byte. tests/shape3/off_before.json holds what main's
server answered (tools/list, and every tool's answer for the calls in CALLS, as sha256 of the exact JSON), for two
cases: today's switches (MCP_TRIALS_TOOL_ENABLED and MCP_TRIAL_DETAIL_ENABLED on) and those two off. It was written
on main by copying this file into a checkout of main and running there:
    SHAPE3_RECORD_OFF=1 python -m pytest tests/test_zz_shape3_show_protein_shape.py -k switches_off_is_main
This branch only compares with it and never writes it. SHAPE1's and SHAPE2's own golden files still cover
get_protein for every protein of the small site.
"""

import base64
import hashlib
import io
import json
import os
import pathlib
import re
import sys

import anyio
import pytest
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "trials1"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, data_json, fetch, mcp_server, protein_page, protein_shape, trials  # noqa: E402

pytestmark = helper.MARKS

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
GOLDEN = HERE / "shape3" / "off_before.json"
RECORDING = os.environ.get("SHAPE3_RECORD_OFF") == "1"
TOOL = "moonlight_show_protein_shape"  # written out: main has no such name, and the recorder runs there too
GET = "moonlight_get_protein"
VIEW = "MCP_SHAPE_VIEW_ENABLED"
IMAGE = "MCP_SHAPE_IMAGE_ENABLED"
TRIALS = "MCP_TRIALS_TOOL_ENABLED"
DETAIL = "MCP_TRIAL_DETAIL_ENABLED"
OTHERS = ("MCP_CLAIM_CHECK_ENABLED",)
# Every switch the site and the server read. serve() clears them all and sets the ones a case needs itself, so a
# machine's own settings (MAIN 12: a clean machine with none set) never decide what a test sees.
SWITCHES = ("AGENTS_PAGE_ENABLED", "CORRECTIONS_KEEP_TRIALS_ENABLED", "DATA_JSON_ENABLED",
            "DESCRIPTION_CREDITS_ENABLED", "GUIDE_PAGE_ENABLED", "HOME_SKY_ENABLED", "HOME_V2_ENABLED",
            "MCP_CLAIM_CHECK_ENABLED", "MCP_CLIENT_NAMES_ENABLED", VIEW, IMAGE, TRIALS, DETAIL,
            "MEDICINE_PAGES_ENABLED", "NARROWER_HAND_LIST_ENABLED", "ONE_SEARCH_ENABLED", "PROTEIN_PAGES_ENABLED",
            "SEARCH_JSON_ENABLED", "SITEMAP_ENABLED", "STRUCTURED_DATA_ENABLED", "TRIALS_FAMILY_FIX_ENABLED",
            "TRIALS_PAGE_ENABLED", "TRIALS_SYNONYMS_ENABLED")
SAFETY = "For research and learning, not medical advice."
NOT_A_PROTEIN = "NOT-A-PROTEIN-SHAPE3"
APP = ("ENSG00000142192", "app", "APP", "P05067", "Amyloid beta precursor protein")
PDE5A = ("ENSG00000138735", "pde5a", "PDE5A", "O76074", "Phosphodiesterase 5A")
TAFAZZIN = ("ENSG00000102125", "tafazzin", "TAFAZZIN", "Q16635", "Tafazzin")
NBPF14 = ("ENSG00000270629", "nbpf14", "NBPF14", "Q5TI25", "NBPF14")
ONE_ROW = (APP, PDE5A, TAFAZZIN, NBPF14)
PINNED = (APP, PDE5A)
PANEL_KEYS = ("ui", "moonlight/shape")
PNG_HEAD = b"\x89PNG\r\n\x1a\n"
# The calls whose answers must be main's bytes with both shape switches off: every tool main lists.
CALLS = (
    ("moonlight_search", {"q": "PDE5A"}),
    ("moonlight_search", {"q": NOT_A_PROTEIN}),
    ("moonlight_get_protein", {"symbol": "PDE5A"}),
    ("moonlight_get_protein", {"symbol": NOT_A_PROTEIN}),
    ("moonlight_get_disease", {"name_or_id": NOT_A_PROTEIN}),
    ("moonlight_get_medicine", {"name": NOT_A_PROTEIN}),
    ("moonlight_list_corrections", {}),
    ("moonlight_get_status", {}),
    ("moonlight_find_trials", {"disease": NOT_A_PROTEIN}),
    ("moonlight_get_trial", {"nct_id": "NCT00000000"}),
)
CASES = {"today": (TRIALS, DETAIL), "trials_off": ()}


# ---------------------------------------------------------------- the site
@pytest.fixture(scope="module")
def built(tmp_path_factory):
    import trials1_helper as trials_helper
    folder = tmp_path_factory.mktemp("shape3")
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
    for pid, slug, symbol, acc, name in ONE_ROW:  # one-protein files, as SHAPE1's
        path = folder / f"one_{slug}.sqlite"
        PP1.write_rows(path, {pid: {"id": pid, "slug": slug, "symbol": symbol, "name": name,
                                    "sentence": "", "level": "listed", "uniprot_id": acc,
                                    "diseases": [], "medicines": [], "clues": []}},
                       {"release": "26.12", "copy_built": "2026-12-06T23:31:57Z"})
        one[symbol] = path
    trials_file = folder / "trials.sqlite"
    trials_helper.write_trials(trials_file)
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "folder": folder,
            "one": one, "trials": trials_file}


def serve(built, monkeypatch, on=(), data_on=True, pages_on=True, proteins=None):
    """The small site with the real protein_shape_ids.json and the trials file; the switches in on set, every other
    switch in SWITCHES unset whatever the machine has set; proteins: another proteins.sqlite to read instead."""
    import test_mcp_server_ag3 as ag3
    for name in SWITCHES:  # none of the machine's own settings: _site and the case below set what is needed
        monkeypatch.delenv(name, raising=False)
    client = ag3._site(built, monkeypatch, data_on=data_on)
    monkeypatch.setattr(fetch, "_send", ag3.P4.refuse_http)  # no outside network, as the other pin tests (MAIN 12)
    monkeypatch.setattr(fetch, "_post_json", ag3.P4.refuse_http)
    monkeypatch.setattr(api, "_trials", trials.Trials.open(built["trials"]))
    monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(protein_page.SHAPE_IDS_FILE))
    if proteins is not None:
        monkeypatch.setattr(api, "_proteins", protein_page.Proteins.open(proteins))
    if not pages_on:
        monkeypatch.delenv(protein_shape.SETTING, raising=False)
    for name in (VIEW, IMAGE, TRIALS, DETAIL, *OTHERS):
        monkeypatch.delenv(name, raising=False)
    for name in on:
        monkeypatch.setenv(name, "1")
    mcp_server.refresh()
    return client


@pytest.fixture
def clean(monkeypatch):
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


def tools(made):
    async def go():
        async with Client(made) as client:
            return (await client.list_tools()).tools
    return anyio.run(go)


def call(made, name, arguments):
    async def go():
        async with Client(made) as client:
            return await client.call_tool(name, arguments)
    return anyio.run(go)


def one(built, monkeypatch, symbol, on, tool=TOOL, arguments=None):
    """One call of tool on the one-protein file of symbol, with the switches in on."""
    serve(built, monkeypatch, on=on, proteins=built["one"][symbol])
    return call(mcp_server.build(), tool, arguments or {"symbol": symbol})


def picture_of(result) -> bytes:
    images = [c for c in result.content if c.type == "image"]
    assert len(images) == 1
    assert images[0].mime_type == "image/png"
    return base64.b64decode(images[0].data, validate=True)


def snapshot(made):
    names = [t.name for t in tools(made)]
    seen = {"tools": [json.loads(exact(t)) for t in tools(made)], "answers": {}}
    for name, arguments in CALLS:
        if name in names:
            answer = call(made, name, arguments)
            # A real answer, never the SDK's refusal of the arguments (MAIN 12: its text names the pydantic version)
            assert not answer.is_error, (name, arguments)  # "isError" on the wire
            seen["answers"][f"{name} {json.dumps(arguments, sort_keys=True)}"] = sha(exact(answer))
    return seen


def golden(case=None):
    saved = json.loads(GOLDEN.read_text(encoding="utf-8"))
    return saved if case is None else saved[case]


# ---------------------------------------------------------------- both shape switches off: main, byte for byte
@pytest.mark.parametrize("case", sorted(CASES))
def test_both_shape_switches_off_is_main_byte_for_byte(built, clean, case):
    serve(built, clean, on=CASES[case])
    seen = snapshot(mcp_server.build())
    if RECORDING:
        saved = golden() if GOLDEN.exists() else {}
        saved[case] = seen
        GOLDEN.parent.mkdir(exist_ok=True)
        GOLDEN.write_text(json.dumps(saved, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        return
    assert [t["name"] for t in seen["tools"]] == [t["name"] for t in golden(case)["tools"]]  # the tools first
    assert sorted(seen["answers"]) == sorted(golden(case)["answers"])
    assert seen == golden(case)


def test_the_golden_file_covers_every_tool_main_lists():
    saved = golden()
    assert sorted(saved) == sorted(CASES)
    today = {t["name"] for t in saved["today"]["tools"]}
    assert TOOL not in today
    assert {name for name, _args in CALLS} == today
    assert len(saved["today"]["answers"]) == len(CALLS)


@pytest.mark.parametrize("value", ["", "0", "false", "off", "no", "2", "enabled"])
def test_any_other_value_is_off(built, clean, value):
    serve(built, clean, on=CASES["today"])
    clean.setenv(VIEW, value)
    clean.setenv(IMAGE, value)
    assert not mcp_server.shape_tool_enabled()
    assert snapshot(mcp_server.build()) == golden("today")


# ---------------------------------------------------------------- when it is listed
@pytest.mark.parametrize("on", [(VIEW,), (IMAGE,), (VIEW, IMAGE)])
def test_listed_last_while_a_shape_switch_and_get_protein_s_two_are_on(built, clean, on):
    serve(built, clean, on=CASES["today"] + on)
    made = mcp_server.build()
    names = [t.name for t in tools(made)]
    before = [t["name"] for t in golden("today")["tools"]]
    assert names == before + [TOOL]
    assert tuple(names) == mcp_server.listed_tool_names()
    assert TOOL not in mcp_server.status_answer()["switched_off"]


@pytest.mark.parametrize("on", [(VIEW,), (IMAGE,), (VIEW, IMAGE)])
@pytest.mark.parametrize("data_on, pages_on", [(False, True), (True, False)])
def test_not_listed_without_get_protein_s_two_switches_and_status_says_so(built, clean, on, data_on, pages_on):
    serve(built, clean, on=CASES["today"] + on, data_on=data_on, pages_on=pages_on)
    made = mcp_server.build()
    names = [t.name for t in tools(made)]
    assert TOOL not in names and TOOL not in mcp_server.listed_tool_names()
    assert TOOL in mcp_server.status_answer()["switched_off"]


def test_status_does_not_name_it_while_both_shape_switches_are_off(built, clean):
    serve(built, clean, on=CASES["today"], data_on=False)
    assert TOOL not in mcp_server.status_answer()["switched_off"]


def test_tools_list_entry_title_schema_and_panel_link(built, clean):
    from moonlight import mcp_shape_view
    for on, meta in (((VIEW,), {"ui": {"resourceUri": mcp_shape_view.URI},
                                "ui/resourceUri": mcp_shape_view.URI}),
                     ((IMAGE,), None)):
        serve(built, clean, on=on)
        tool = next(t for t in tools(mcp_server.build()) if t.name == TOOL)
        assert tool.title == "Show a protein's AlphaFold 3D shape"
        assert len(tool.title) > len(TOOL)
        assert list(tool.input_schema["properties"]) == ["symbol"]
        assert tool.input_schema.get("required") == ["symbol"]
        assert (tool.annotations.read_only_hint, tool.annotations.destructive_hint) == (True, False)
        assert tool.meta == meta
    assert mcp_shape_view.URI == "ui://moonlight/shape3d.html"


# ---------------------------------------------------------------- get_protein is text only
@pytest.mark.parametrize("protein", PINNED, ids=lambda p: p[2])
@pytest.mark.parametrize("on", [(VIEW,), (IMAGE,), (VIEW, IMAGE)])
def test_get_protein_carries_no_panel_and_no_picture(built, clean, protein, on):
    symbol = protein[2]
    off = one(built, clean, symbol, (), tool=GET)
    seen = one(built, clean, symbol, on, tool=GET)
    assert [c.type for c in seen.content] == ["text"]
    assert not set(seen.meta or {}) & set(PANEL_KEYS)
    assert exact(seen) == exact(off)
    serve(built, clean, on=on)
    get = next(t for t in tools(mcp_server.build()) if t.name == GET)
    assert get.meta is None


# ---------------------------------------------------------------- the new tool, for APP and PDE5A
@pytest.mark.parametrize("protein", PINNED, ids=lambda p: p[2])
def test_the_answer_is_the_envelope_and_the_protein_s_names_and_credit(built, clean, protein):
    pid, slug, symbol, acc, name = protein
    result = one(built, clean, symbol, (VIEW, IMAGE))
    assert not result.is_error
    answer = json.loads(result.content[0].text)
    assert answer == result.structured_content
    assert answer["safety"] == mcp_server.SAFETY_LINE and answer["schema"] == mcp_server.SCHEMA == "1"
    assert answer["kind"] == "protein_shape"
    assert (answer["id"], answer["symbol"], answer["full_name"], answer["uniprot_id"]) == (pid, symbol, name, acc)
    assert answer["url"] == f"{data_json.SITE}/protein/{slug}"
    assert answer["alphafold"] == {"entry": f"https://alphafold.ebi.ac.uk/entry/{acc}",
                                   "credit": "AlphaFold DB, CC BY 4.0"}
    assert answer["release"] and "Open Targets" in answer["release"]
    assert answer["build"] == helper.FIXED_FINGERPRINT
    assert [s["name"] for s in answer["sources"]] == ["Open Targets", "HGNC", "AlphaFold DB (EMBL-EBI)"]
    assert all(s["licence"] for s in answer["sources"])
    assert answer["sources"][2]["licence"] == "CC BY 4.0."
    assert isinstance(answer["tokens"], int) and 0 < answer["tokens"] < 2000


@pytest.mark.parametrize("protein", PINNED, ids=lambda p: p[2])
def test_view_on_gives_the_panel_s_data(built, clean, protein):
    from moonlight import mcp_shape_view
    pid, slug, symbol, acc, _name = protein
    result = one(built, clean, symbol, (VIEW,))
    assert set(result.meta) == {"ui", mcp_shape_view.DATA_KEY, "io.modelcontextprotocol/serverInfo"}
    assert result.meta["ui"] == {"resourceUri": mcp_shape_view.URI}
    data = result.meta[mcp_shape_view.DATA_KEY]
    assert data == mcp_shape_view.panel_data(slug)
    assert data["uniprot"] == acc and data["symbol"] == symbol
    assert data["model"] == f"https://alphafold.ebi.ac.uk/files/AF-{acc}-F1-model_v6"
    assert data["still_svg"].startswith("<svg") and "<script" not in data["still_svg"]
    assert [c.type for c in result.content] == ["text"]  # no picture with the picture's switch off


@pytest.mark.parametrize("protein", PINNED, ids=lambda p: p[2])
def test_image_on_gives_shape1_s_png_and_credit_line(built, clean, protein):
    from moonlight import mcp_shape_image
    _pid, slug, symbol, acc, _name = protein
    result = one(built, clean, symbol, (IMAGE,))
    assert [c.type for c in result.content] == ["text", "image", "text"]
    assert not set(result.meta or {}) & set(PANEL_KEYS)  # no panel with the panel's switch off
    data = picture_of(result)
    assert data == mcp_shape_image.png(acc)
    assert data.startswith(PNG_HEAD) and len(data) <= 100 * 1024
    from PIL import Image
    with Image.open(io.BytesIO(data)) as pic:
        assert pic.format == "PNG" and pic.size == (600, 600)
    assert result.content[2].text == mcp_shape_image.credit(f"{data_json.SITE}/protein/{slug}")


@pytest.mark.parametrize("protein", PINNED, ids=lambda p: p[2])
def test_both_on_give_the_panel_and_the_picture_and_the_same_answer(built, clean, protein):
    symbol = protein[2]
    view = one(built, clean, symbol, (VIEW,))
    image = one(built, clean, symbol, (IMAGE,))
    both = one(built, clean, symbol, (VIEW, IMAGE))
    assert both.meta == view.meta
    assert [c.model_dump() for c in both.content] == [c.model_dump() for c in image.content]
    assert both.structured_content == view.structured_content == image.structured_content


def test_the_site_s_proteins_get_a_shape_only_when_pinned(built, clean):
    serve(built, clean, on=(VIEW, IMAGE))
    made = mcp_server.build()
    ids = protein_page.shape_ids()
    import sqlite3
    db = sqlite3.connect(built["proteins"])
    rows = db.execute("select id, slug, symbol from protein order by slug").fetchall()
    db.close()
    for pid, slug, symbol in rows:
        result = call(made, TOOL, {"symbol": symbol})
        answer = json.loads(result.content[0].text)
        if pid in ids and protein_shape.load(ids[pid]) is not None:
            assert answer["uniprot_id"] == ids[pid], symbol
            assert [c.type for c in result.content] == ["text", "image", "text"], symbol
            assert set(PANEL_KEYS) <= set(result.meta), symbol
        else:
            assert answer["error"] == "no_shape", symbol
            assert [c.type for c in result.content] == ["text"], symbol
            assert not set(result.meta or {}) & set(PANEL_KEYS), symbol


# ---------------------------------------------------------------- errors
def test_a_protein_with_no_pinned_shape_answers_no_shape_with_its_page(built, clean):
    assert NBPF14[0] not in protein_page.shape_ids()
    result = one(built, clean, "NBPF14", (VIEW, IMAGE))
    answer = json.loads(result.content[0].text)
    url = f"{data_json.SITE}/protein/nbpf14"
    assert answer["error"] == "no_shape"
    assert answer["url"] == url
    assert answer["message"] == "Moonlight has no 3D shape pinned for NBPF14."
    assert url in answer["how_to_fix"] and GET in answer["how_to_fix"]
    assert answer["safety"] == mcp_server.SAFETY_LINE
    assert [c.type for c in result.content] == ["text"]
    assert not set(result.meta or {}) & set(PANEL_KEYS)


def test_a_pinned_id_whose_file_is_missing_answers_no_shape(built, clean, tmp_path):
    ids = tmp_path / "ids.json"
    ids.write_text(json.dumps({"ids": {PDE5A[0]: "Q99999"}}), encoding="utf-8")
    serve(built, clean, on=(VIEW, IMAGE), proteins=built["one"]["PDE5A"])
    clean.setenv(protein_page.SHAPE_IDS_ENV, str(ids))
    result = call(mcp_server.build(), TOOL, {"symbol": "PDE5A"})
    assert json.loads(result.content[0].text)["error"] == "no_shape"
    assert [c.type for c in result.content] == ["text"]


def test_an_unknown_name_answers_no_match_as_get_protein_does(built, clean):
    serve(built, clean, on=(VIEW, IMAGE))
    made = mcp_server.build()
    shape = json.loads(call(made, TOOL, {"symbol": NOT_A_PROTEIN}).content[0].text)
    get = json.loads(call(made, GET, {"symbol": NOT_A_PROTEIN}).content[0].text)
    assert shape["error"] == get["error"] and shape["error"] in ("no_match", "no_match_choices")
    assert shape.get("matches") == get.get("matches")
    assert TOOL in shape["how_to_fix"] and GET not in shape["how_to_fix"]
    assert shape["message"] == get["message"]


def test_a_name_with_close_pages_answers_no_match_with_choices(built, clean, monkeypatch):
    serve(built, clean, on=(VIEW, IMAGE))
    choices = [{"name": "PDE5A", "id": PDE5A[0]}, {"name": "APP", "id": APP[0]}]
    monkeypatch.setattr(mcp_server, "_by_name", lambda kind, text: (None, choices))
    answer = json.loads(call(mcp_server.build(), TOOL, {"symbol": "phospho"}).content[0].text)
    assert answer["error"] == "no_match_choices" and answer["matches"] == choices
    assert TOOL in answer["how_to_fix"]


def test_an_empty_name_says_what_to_send(built, clean):
    serve(built, clean, on=(VIEW, IMAGE))
    answer = json.loads(call(mcp_server.build(), TOOL, {"symbol": "  "}).content[0].text)
    assert answer["error"] == "empty"
    assert TOOL in answer["message"] and '"APP"' in answer["how_to_fix"]


# ---------------------------------------------------------------- the token cap
def test_a_picture_that_would_pass_the_cap_is_left_out(built, clean):
    from moonlight import mcp_shape_image
    whole = one(built, clean, "PDE5A", (IMAGE,))
    answer = json.loads(whole.content[0].text)
    extra = mcp_shape_image.IMAGE_TOKENS + data_json.token_count(whole.content[2].text)
    assert answer["tokens"] + extra <= data_json.TOKEN_CAP == 20000
    clean.setattr(mcp_server, "TOKEN_CAP", answer["tokens"] + extra - 1)
    tight = call(mcp_server.build(), TOOL, {"symbol": "PDE5A"})
    assert [c.type for c in tight.content] == ["text"]
    assert json.loads(tight.content[0].text) == answer


# ---------------------------------------------------------------- Glama style, words, Add page
def sentences(text):
    return [part for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part]


def test_the_description_is_mcp5a_s_shape_and_unsigned():
    said = mcp_server.description(TOOL)
    words = json.loads((ROOT / "moonlight" / "mcp_words.json").read_text(encoding="utf-8"))["shape_tool"]
    assert said == " ".join(words["description"])
    parts = sentences(said)
    assert len(said.split()) <= 100
    assert parts[0].startswith("Returns ")
    assert parts[1].startswith("Use it when ")
    assert parts[2].startswith("Do not use it ") and "use moonlight_get_protein" in parts[2]
    assert any(p.startswith(f"Example: {TOOL} with symbol ") for p in parts)
    assert "no_shape" in said and "no_match" in said and "changes nothing" in said
    assert parts[-1] == SAFETY
    assert words["signed"] is False and "UNSIGNED" in words["_about"] and "SHAPE3" in words["_about"]
    assert words["name"] == TOOL
    assert len(words["title"]) > len(TOOL) and 2 <= len(words["title"].split()) <= 6
    assert words["line"].endswith(".")


def test_the_add_page_lists_it_as_the_mcp_service_serves_it(built, clean):
    """ADD4: /add follows mcp_service_tools.json, so it lists the shape tool whatever this site's switches say."""
    from moonlight import add_page
    serve(built, clean, on=CASES["today"])
    assert TOOL not in mcp_server.listed_tool_names()
    assert TOOL in [name for name, _line in add_page.tools()]
    clean.setenv(VIEW, "1")
    assert TOOL in mcp_server.listed_tool_names()
    listed = dict(add_page.tools())
    assert listed[TOOL] == mcp_server.tool_line(TOOL) == "See a protein's 3D shape from AlphaFold DB, in the chat."
    page = add_page.render(fingerprint="abcdef012345")
    assert "<h2>The ten tools</h2>" in page and f"<b>{TOOL}.</b>" in page


def test_the_website_never_imports_the_shape_tool():
    for name in ("api.py", "home_page.py", "site_chrome.py", "protein_page.py"):
        assert TOOL not in (ROOT / "moonlight" / name).read_text(encoding="utf-8"), name


def test_claude_md_names_the_tool_where_it_lives():
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert TOOL in text and "SHAPE3" in text
