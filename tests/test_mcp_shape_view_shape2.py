"""Ticket SHAPE2. The protein's shape inside an AI chat: an MCP Apps panel, behind MCP_SHAPE_VIEW_ENABLED (off by
default). Ticket SHAPE3 moved the panel from moonlight_get_protein to moonlight_show_protein_shape; the two tests
that read the panel now call that tool, and get_protein is main's bytes with the switch on too.

No network: the small site MED3's, PP-2's and AG3's tests build (tests/med3/helper.py), with every outside request
refused, and mcp's in-process Client (no socket, no HTTP).

Switch off, the server must be main's, byte for byte. tests/shape2/off_before.json holds what main's server
answered (tools/list, the capabilities, resources/list, and every get_protein answer of the small site, as
sha256 of the exact JSON), for three cases: get_protein's switches on, DATA_JSON_ENABLED off, and
PROTEIN_PAGES_ENABLED off. It was written on main fee0e762, and again on 3df28512 and 6c77b140 (the same bytes),
by copying this file into a checkout of main and running there:
    SHAPE2_RECORD_OFF=1 python -m pytest tests/test_mcp_shape_view_shape2.py -k switch_off_is_main
This branch only compares with it and never writes it.
"""

import functools
import hashlib
import json
import os
import pathlib
import re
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
GOLDEN = HERE / "shape2" / "off_before.json"
SETTING = "MCP_SHAPE_VIEW_ENABLED"  # written out: main has no such name, and the recorder runs there too
RECORDING = os.environ.get("SHAPE2_RECORD_OFF") == "1"
NOT_A_PROTEIN = "NOT-A-PROTEIN-SHAPE2"
# Each case: (DATA_JSON_ENABLED on, PROTEIN_PAGES_ENABLED on).
CASES = {"both_on": (True, True), "data_json_off": (False, True), "protein_pages_off": (True, False)}


def view():
    from moonlight import mcp_shape_view  # not on main: imported here so the recorder runs there
    return mcp_shape_view


# ---------------------------------------------------------------- the site
@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("shape2")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, cut_xz=helper.CUT_26_12, clue_links=links)
    medicines = folder / "medicines.sqlite"
    proteins = folder / "proteins.sqlite"
    MP2 = helper.load_script("build_medicines")
    PP1 = helper.load_script("build_proteins")
    MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
              facts=MP2.DEFAULT_FACTS, addresses=MP2.DEFAULT_ADDRESSES)
    PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "folder": folder}


def proteins_of(built):
    """(id, slug, symbol) of every protein the small site holds, by slug."""
    db = sqlite3.connect(built["proteins"])
    rows = db.execute("select id, slug, symbol from protein order by slug").fetchall()
    db.close()
    return rows


@functools.lru_cache(maxsize=None)
def real_accession():
    """The first accession, A to Z, of the real ids file whose AlphaFold file is in moonlight/protein_shapes/."""
    ids = protein_page.shape_ids(protein_page.SHAPE_IDS_FILE)
    return next(acc for acc in sorted(set(ids.values())) if protein_shape.load(acc) is not None)


def serve(built, monkeypatch, shape=None, data_on=True, pages_on=True, ids=None):
    """The small site, its switches as asked, and the shape ids file: ids maps Open Targets id -> accession
    (None: the site's usual missing file, so no protein has a shape)."""
    import test_mcp_server_ag3 as ag3
    client = ag3._site(built, monkeypatch, data_on=data_on)
    if not pages_on:
        monkeypatch.delenv(protein_shape.SETTING, raising=False)
    if shape is None:
        monkeypatch.delenv(SETTING, raising=False)
    else:
        monkeypatch.setenv(SETTING, shape)
    if ids is not None:
        path = built["folder"] / "shape_ids_shape2.json"
        path.write_text(json.dumps({"ids": ids}), encoding="utf-8")
        monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(path))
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


def every_name(built):
    """Every protein of the site, as its symbol and as its slug, and one name that is no protein."""
    names = []
    for _id, slug, symbol in proteins_of(built):
        names += [symbol, slug]
    return names + [NOT_A_PROTEIN]


def some_names(built):
    """A few of them, for the checks that run many times: the first three proteins and the no-protein name."""
    return every_name(built)[:6] + [NOT_A_PROTEIN]


def snapshot(made, built, names=None):
    """What a client sees of this server: tools/list, capabilities, resources/list, and get_protein for names
    (every_name unless given)."""
    names = names or every_name(built)

    async def go():
        async with Client(made) as client:
            tools = [json.loads(exact(t)) for t in (await client.list_tools()).tools]
            caps = json.loads(exact(client.server_capabilities))
            try:
                listed = ("ok", json.loads(exact(await client.list_resources())))
            except Exception as err:  # main: resources/list is not a method (MCP5-C)
                listed = ("error", type(err).__name__, str(err))
            answers = {}
            for name in names:
                answers[name] = sha(exact(await client.call_tool("moonlight_get_protein", {"symbol": name})))
            return {"tools": tools, "capabilities": caps, "resources_list": list(listed), "get_protein": answers}
    return anyio.run(go)


def golden(case=None, names=None):
    saved = json.loads(GOLDEN.read_text(encoding="utf-8"))
    if case is None:
        return saved
    out = dict(saved[case])
    if names is not None:
        out["get_protein"] = {name: out["get_protein"][name] for name in names}
    return out


# The SDK stamps every result of the 2026 protocol with _meta["io.modelcontextprotocol/serverInfo"], on main too.
# The panel adds two keys beside it, and only for a protein with a pinned shape.
PANEL_KEYS = ("ui", "moonlight/shape")


# ---------------------------------------------------------------- switch off: main's server, byte for byte
@pytest.mark.parametrize("case", sorted(CASES))
def test_switch_off_is_main_byte_for_byte(built, clean, case):
    data_on, pages_on = CASES[case]
    serve(built, clean, data_on=data_on, pages_on=pages_on)
    seen = snapshot(mcp_server.build(), built)
    if RECORDING:
        saved = golden() if GOLDEN.exists() else {}
        saved[case] = seen
        GOLDEN.parent.mkdir(exist_ok=True)
        GOLDEN.write_text(json.dumps(saved, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        return
    assert seen == golden()[case]


def test_the_golden_file_covers_the_site_and_main_had_no_resources():
    saved = golden()
    assert sorted(saved) == sorted(CASES)
    for case in saved.values():
        assert case["resources_list"][0] == "error"
        assert "resources" not in case["capabilities"]
        assert len(case["get_protein"]) >= 3


@pytest.mark.parametrize("value", ["", "0", "false", "off", "no", "2", "enabled"])
def test_any_other_value_is_off(built, clean, value):
    serve(built, clean, shape=value,
          ids={pid: real_accession() for pid, _slug, _symbol in proteins_of(built)})
    assert not view().enabled()
    names = some_names(built)
    assert snapshot(mcp_server.build(), built, names) == golden("both_on", names)


@pytest.mark.parametrize("case", ["data_json_off", "protein_pages_off"])
def test_switch_on_does_nothing_without_get_protein_s_two_switches(built, clean, case):
    data_on, pages_on = CASES[case]
    acc = real_accession()
    serve(built, clean, shape="1", data_on=data_on, pages_on=pages_on,
          ids={pid: acc for pid, _slug, _symbol in proteins_of(built)})
    assert not view().enabled()
    names = some_names(built)
    assert snapshot(mcp_server.build(), built, names) == golden(case, names)


# ---------------------------------------------------------------- switch on
@pytest.fixture
def on(built, clean):
    """Switch on, and the first protein of the site given a real pinned shape; the others have none."""
    first = proteins_of(built)[0]
    acc = real_accession()
    serve(built, clean, shape="1", ids={first[0]: acc})
    return {"made": mcp_server.build(), "protein": first, "acc": acc}


@pytest.mark.parametrize("value", ["1", "true", "on", "yes", " TRUE ", "Yes"])
def test_the_switch_reads_like_the_others(built, clean, value):
    serve(built, clean, shape=value)
    assert view().enabled()


def test_the_switch_name_is_the_ticket_s():
    assert view().SETTING == SETTING


def listed(made):
    async def go():
        async with Client(made) as client:
            return (await client.list_tools()).tools, client.server_capabilities, \
                (await client.list_resources()).resources
    return anyio.run(go)


def read(made, uri):
    async def go():
        async with Client(made) as client:
            return await client.read_resource(uri)
    return anyio.run(go)


def call(made, name, tool="moonlight_get_protein"):
    async def go():
        async with Client(made) as client:
            return await client.call_tool(tool, {"symbol": name})
    return anyio.run(go)


def test_the_shape_tool_names_the_panel_and_nothing_else_in_tools_list_changes(on):
    """Ticket SHAPE3 moved the panel from moonlight_get_protein to moonlight_show_protein_shape: main's tools are
    main's bytes, get_protein included, and the shape tool comes last with the panel's link."""
    v = view()
    tools, caps, _resources = listed(on["made"])
    before = {t["name"]: t for t in golden()["both_on"]["tools"]}
    assert [t.name for t in tools] == list(before) + [v.TOOL]
    for tool in tools:
        seen = json.loads(exact(tool))
        if tool.name == v.TOOL:
            assert seen["_meta"] == {"ui": {"resourceUri": v.URI}, "ui/resourceUri": v.URI}
            continue
        assert seen == before[tool.name], tool.name
    assert v.TOOL == "moonlight_show_protein_shape"
    assert v.URI == "ui://moonlight/shape3d.html"


def test_the_one_resource_is_the_panel_with_its_mime_type_and_csp(on):
    v = view()
    _tools, caps, resources = listed(on["made"])
    assert caps.resources is not None
    assert [r.uri for r in resources] == [v.URI]
    assert resources[0].mime_type == "text/html;profile=mcp-app"
    assert resources[0].meta == {"ui": {"csp": {"connectDomains": ["https://alphafold.ebi.ac.uk"]},
                                        "prefersBorder": True}}
    got = read(on["made"], v.URI)
    assert len(got.contents) == 1
    content = got.contents[0]
    assert content.mime_type == "text/html;profile=mcp-app"
    assert content.text == v.html_text()
    assert content.meta == resources[0].meta


def test_the_csp_names_alphafold_db_and_no_other_origin(on):
    v = view()
    csp = v.RESOURCE_META["ui"]["csp"]
    assert csp == {"connectDomains": ["https://alphafold.ebi.ac.uk"]}  # no resourceDomains, frameDomains, baseUri
    text = v.html_text()
    assert "<meta http-equiv" not in text.lower()  # the host's CSP is the only one


def test_the_pinned_files_match_pin_json():
    from moonlight import shape3d
    for entry in (shape3d.LIBRARY, shape3d.PIN["mcp_apps_bridge"]):
        data = (shape3d.FOLDER / entry["file"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry["sha256"], entry["file"]
        assert len(data) == entry["bytes"], entry["file"]
    assert shape3d.LIBRARY["sha256"] == "f7cc78921ae72e7623e89cdd111434f58c2efddd2ffda1cd212644b406fb8016"


def test_the_html_holds_the_library_and_the_client_verbatim_and_their_licences():
    from moonlight import shape3d
    v = view()
    text = v.html_text()
    library = (shape3d.FOLDER / shape3d.LIBRARY["file"]).read_text(encoding="utf-8")
    assert f"<script>{library}</script>" in text
    client = (shape3d.FOLDER / shape3d.PIN["mcp_apps_bridge"]["file"]).read_text(encoding="utf-8")
    head, _, tail = client.rpartition("export{")
    assert head in text and "export{" + tail not in text  # the client's own text; only its export clause goes
    assert f"<script>{shape3d.VIEW_JS}</script>" in text  # 3D1's view, the same as the site's
    for name in ("LICENSE-3Dmol.txt", "3Dmol-2.5.5-min.js.LICENSE.txt", "LICENSE-ext-apps.txt", "LICENSE-zod.txt"):
        notice = (shape3d.FOLDER / name).read_text(encoding="utf-8")
        assert f"<!-- {name}\n{notice}\n-->" in text, name


def test_a_changed_pinned_file_means_no_panel_at_all(built, clean, monkeypatch):
    from moonlight import shape3d
    for key in ("library", "mcp_apps_bridge"):
        wrong = dict(shape3d.PIN[key], sha256="0" * 64)
        if key == "library":
            monkeypatch.setattr(shape3d, "LIBRARY", wrong)
        else:
            monkeypatch.setitem(shape3d.PIN, key, wrong)
        with pytest.raises(view().PinMismatch):
            view().html_text()
        serve(built, clean, shape="1",
              ids={pid: real_accession() for pid, _slug, _symbol in proteins_of(built)})
        names = some_names(built)
        assert snapshot(mcp_server.build(), built, names) == golden("both_on", names)
        monkeypatch.undo()


def test_no_cdn_and_no_address_loaded_before_the_tap():
    """A static scan: nothing in the panel's own markup, style or script loads an address, and the only call into
    3D1's view (which fetches the .cif) is inside the button's click handler."""
    from moonlight import shape3d
    v = view()
    text = v.html_text()
    library = (shape3d.FOLDER / shape3d.LIBRARY["file"]).read_text(encoding="utf-8")
    bridge = v._bridge_module((shape3d.FOLDER / shape3d.PIN["mcp_apps_bridge"]["file"]).read_text(encoding="utf-8"))
    ours = text.replace(library, "").replace(shape3d.VIEW_JS, "").replace(bridge, "")
    ours = re.sub(r"<!-- [^\n]+\n.*?\n-->\n", "", ours, flags=re.S)  # the licence notices
    assert re.findall(r"<script\b[^>]*>", ours) == ["<script>", "<script>", '<script type="module">']
    assert not re.search(r"(?i)\b(src|href|srcset|poster|data|action)\s*=", v.body_html())
    assert not re.search(r"(?i)<(link|img|iframe|object|embed|video|audio|source|base|form)\b", ours)
    assert not re.search(r"(?i)url\(|@import", v.CSS)
    panel = v.panel_js()
    assert not re.search(r"\bfetch\s*\(|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts|\.src\s*=|"
                         r"new\s+Image|\bimport\s*\(", panel)
    # Moonlight3D, the one way to AlphaFold DB, is called once: inside the button's click handler.
    calls = [m.start() for m in re.finditer(r"Moonlight3D\(", panel)]
    assert len(calls) == 1
    handler = panel.index('button.addEventListener("click"')
    assert handler < calls[0] < panel.index("new MutationObserver")
    # Links only get an address from the tool result, and open on a click (openLink), never by themselves.
    assert panel.count("window.open(") == 1 and "a.addEventListener(\"click\"" in panel
    # The words that name outside places are the two panel lines only; no other origin is written anywhere.
    origins = set(re.findall(r"https?://[A-Za-z0-9.-]+", ours))
    assert origins <= {"https://alphafold.ebi.ac.uk", data_json.SITE, "http://www.w3.org"}, origins


def test_the_view_script_asks_for_the_cif_never_bcif():
    from moonlight import shape3d
    js = shape3d.VIEW_JS
    assert '.bcif"' not in js and '"bcif"' not in js and "arrayBuffer" not in js  # as 3D1's own test
    assert 'get(base+".cif")' in js
    assert view().panel_js().count("alphafold.ebi.ac.uk/files/") == 1


def test_a_protein_with_a_pinned_shape_gets_the_panel_s_data_and_get_protein_stays_main_s(on, built):
    """Ticket SHAPE3: the panel's data comes with moonlight_show_protein_shape; get_protein is main's bytes."""
    v = view()
    pid, slug, symbol = on["protein"]
    result = call(on["made"], symbol, v.TOOL)
    assert not result.is_error
    meta = result.meta
    assert v.DATA_KEY == PANEL_KEYS[1]
    assert set(meta) == {"ui", v.DATA_KEY, "io.modelcontextprotocol/serverInfo"}
    assert meta["ui"] == {"resourceUri": v.URI}
    data = meta[v.DATA_KEY]
    acc = on["acc"]
    assert data["uniprot"] == acc and data["symbol"] == symbol
    assert data["page"] == f"{data_json.SITE}/protein/{slug}"
    assert data["model"] == f"https://alphafold.ebi.ac.uk/files/AF-{acc}-F1-model_v6"
    assert data["entry"] == f"https://alphafold.ebi.ac.uk/entry/{acc}"
    assert data["still_svg"].startswith("<svg") and "<script" not in data["still_svg"]
    got = call(on["made"], symbol)
    assert not set(got.meta or {}) & set(PANEL_KEYS)
    assert sha(exact(got)) == golden()["both_on"]["get_protein"][symbol]


def test_a_protein_outside_the_ids_list_gets_no_panel_and_the_same_bytes(on, built):
    others = [row for row in proteins_of(built) if row != on["protein"]]
    assert others
    for _pid, slug, symbol in others:
        for name in (symbol, slug):
            result = call(on["made"], name)
            assert not set(result.meta or {}) & set(PANEL_KEYS), name
            assert sha(exact(result)) == golden()["both_on"]["get_protein"][name], name
    result = call(on["made"], NOT_A_PROTEIN)
    assert not set(result.meta or {}) & set(PANEL_KEYS)
    assert sha(exact(result)) == golden()["both_on"]["get_protein"][NOT_A_PROTEIN]


def test_an_id_whose_file_is_missing_gets_no_panel(built, clean):
    first = proteins_of(built)[0]
    serve(built, clean, shape="1", ids={first[0]: "A0A000NOFILE"})
    result = call(mcp_server.build(), first[2])
    assert not set(result.meta or {}) & set(PANEL_KEYS)
    assert sha(exact(result)) == golden()["both_on"]["get_protein"][first[2]]


def test_the_panel_draws_the_protein_page_s_own_still_drawing(on):
    v = view()
    data = v.panel_data(on["protein"][1])
    rows = protein_shape.load(on["acc"])
    title = protein_shape.WORDS["title"]["text"].format(symbol=on["protein"][2])
    assert data["still_svg"] == protein_shape.still_svg(protein_shape.orient(rows), protein_shape.PAGE_BOX, title)


def test_every_listed_id_has_its_file_and_the_count_difference_is_three_shared_accessions():
    """The ticket expected 2 ids without a file (970 ids, 968 files). There are none: 970 ids name 967 distinct
    accessions (three accessions are named by two ids each), and protein_shapes/ holds those 967 files and
    CREDIT.txt. Ticket SHAPEPIN1 (MAIN 14) adds TP53 (P04637): 971 ids, 968 distinct accessions, 968 files."""
    ids = json.loads((ROOT / "moonlight" / "protein_shape_ids.json").read_text(encoding="utf-8"))["ids"]
    # Ticket SCI3f: 11,986 ids, 11,960 distinct accessions, 11,960 files.
    assert len(ids) == 11986
    shared = {acc: sorted(i for i, a in ids.items() if a == acc) for acc in set(ids.values())
              if list(ids.values()).count(acc) > 1}
    assert sorted(shared) == ["O15266", "P0DN86", "P26951", "P51809", "P62805", "P62807", "P69905",
                              "P84243", "Q02325", "Q16637", "Q92843", "Q9BQ83", "Q9H3K6"]
    assert len(set(ids.values())) == 11960
    folder = ROOT / "moonlight" / "protein_shapes"
    files = sorted(p.name for p in folder.glob("*.csv.gz"))
    # Git holds the 968 committed files and CREDIT.txt. The archive adds the rest at image build.
    assert len(files) == 968 and len(list(folder.iterdir())) == 969
    assert [name for name in files if protein_shape.load(name[:-len(".csv.gz")]) is None] == []


def test_the_two_new_lines_are_signed_and_on_the_panel():
    v = view()
    words = json.loads((ROOT / "moonlight" / "mcp_shape_words.json").read_text(encoding="utf-8"))
    assert [(w["key"], w["text"], w["signed"]) for w in words["words"]] == [
        ("loads", "The 3D model loads from AlphaFold DB (EMBL-EBI) when you tap.", True),
        ("credit", "AlphaFold DB, CC BY 4.0", True)]
    body = v.body_html()
    for w in words["words"]:
        assert w["text"] in body
    assert not re.search(r"(?i)\b(only|broadest|free)\b", " ".join(w["text"] for w in words["words"]))


def test_the_website_does_not_change_with_the_switch(built, clean):
    """Homepage, header and footer (and a protein page) are the same bytes with the switch on as off."""
    rows = proteins_of(built)
    acc = real_accession()
    ids = {rows[0][0]: acc}
    paths = ["/", f"/protein/{rows[0][1]}", "/proteins"]
    client = serve(built, clean, ids=ids)
    off = [(r.status_code, r.content) for r in (client.get(p) for p in paths)]
    clean.setenv(SETTING, "1")
    on = [(r.status_code, r.content) for r in (client.get(p) for p in paths)]
    assert off == on
    assert off[0][0] == 200


def test_the_website_never_imports_the_panel():
    for name in ("api.py", "home_page.py", "site_chrome.py", "protein_page.py"):
        assert "mcp_shape_view" not in (ROOT / "moonlight" / name).read_text(encoding="utf-8"), name
