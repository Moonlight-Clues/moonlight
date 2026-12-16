"""Ticket SCI1f (MAIN 14). moonlight_get_protein takes section "science", only when asked for by name.

Behind SCIENTIST_VIEW_ENABLED (off). On, the section is the protein's science row
(protein_science.row_for_slug) plus the two L14 source lines, with links. A protein with a page and
no row (TP53) answers an empty science section with the L15 line. Off, and with no section, the tool
answers byte for byte as it does today. No new words: L14 and L15 are the rows already in words.json.
No network.
"""

import json
import pathlib
import socket
import sqlite3

import pytest

from moonlight import api, data_json, mcp_server, protein_page, protein_science, protein_shape

ROOT = pathlib.Path(__file__).resolve().parent.parent
HBB, TP53 = "ENSG00000244734", "ENSG00000141510"
WORDS = ROOT / "moonlight" / "words.json"
SERVER = ROOT / "server.json"


def _proteins(path):
    con = sqlite3.connect(path)
    con.executescript(
        """
        create table build(key text primary key, value text not null);
        create table protein(
            id text primary key, slug text unique not null, symbol text not null,
            name text not null, sentence text, level text not null);
        create table protein_disease(
            protein_id text not null, disease_id text not null, rank integer not null,
            wide integer not null, primary key (protein_id, disease_id));
        create table protein_medicine(
            protein_id text not null, medicine_id text not null, direction text,
            primary key (protein_id, medicine_id));
        create table protein_clue(
            protein_id text not null, disease_id text not null, medicines text not null,
            primary key (protein_id, disease_id));
        """)
    con.executemany("insert into build values (?, ?)", [("release", "26.12"), ("copy_built", "2026-12-01")])
    con.executemany(
        "insert into protein values (?, ?, ?, ?, ?, ?)",
        [(HBB, "hbb", "HBB", "hemoglobin subunit beta", None, "listed"),
         (TP53, "tp53", "TP53", "cellular tumor antigen p53", None, "unlisted")])
    con.commit()
    con.close()
    return protein_page.Proteins.open(path)


def call(symbol, **args):
    """What moonlight_get_protein returns: protein_answer, then the safety line and schema."""
    return mcp_server._safe(mcp_server.protein_answer(
        symbol, args.get("section", ""), args.get("detail", ""), args.get("cursor", ""),
        args.get("limit", mcp_server.DEFAULT_ROWS)))


def _refuse_network(*args, **kwargs):
    raise AssertionError("SCI1f: no outside call")


@pytest.fixture
def pages(tmp_path, monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", _refuse_network)
    monkeypatch.setattr(socket, "create_connection", _refuse_network)
    monkeypatch.setenv(data_json.SETTING, "1")
    monkeypatch.setenv(protein_shape.SETTING, "1")
    monkeypatch.delenv(protein_science.SETTING, raising=False)
    opened = _proteins(tmp_path / "proteins.sqlite")
    monkeypatch.setattr(api, "_proteins", opened)
    monkeypatch.setattr(api, "_protein_medicines", None)
    monkeypatch.setattr(api, "_pages", None)
    monkeypatch.setattr(api, "_medicines", None)
    protein_science._document.cache_clear()
    protein_science._ids_by_slug.cache_clear()
    yield opened
    protein_science._document.cache_clear()
    protein_science._ids_by_slug.cache_clear()


def test_words_are_the_existing_l14_and_l15_rows():
    """Nothing new: two L14 rows (each a source line with a link) and one L15 row, already in words.json."""
    from moonlight import protein_science_mcp
    lines, empty = protein_science_mcp.source_lines(), protein_science_mcp.empty_line()
    assert len(lines) == 2
    assert [line["log"] for line in lines] == ["L14", "L14"]
    for line in lines:
        assert line["line"] and line["url"].startswith("http")
    assert empty["log"] == "L15" and empty["line"]


# ---------------------------------------------------------------- off: byte for byte as now

@pytest.mark.parametrize("symbol", ["HBB", "hbb", "TP53", "tp53", HBB, TP53])
@pytest.mark.parametrize("section", ["", "medicines", "diseases", "new_clues", "science"])
def test_switch_off_matches_the_page_answer(pages, symbol, section):
    got = call(symbol, section=section)
    old = mcp_server._safe(mcp_server._page_answer(
        "protein", symbol, section, "", "", mcp_server.DEFAULT_ROWS)[0])
    assert got == old
    assert json.dumps(got, ensure_ascii=False) == json.dumps(old, ensure_ascii=False)
    assert "science" not in got


def test_switch_off_does_not_read_the_science_file(pages, monkeypatch):
    monkeypatch.setattr(protein_science, "row_for_slug", lambda slug: pytest.fail("read while off"))
    assert "error" not in call("HBB")
    assert call("HBB", section="science")["error"] == "bad_argument"


# ---------------------------------------------------------------- on: no section is today's answer; science only by name

def test_no_section_is_the_same_answer_with_the_switch_on(pages, monkeypatch):
    before = {symbol: json.dumps(call(symbol), ensure_ascii=False) for symbol in ("HBB", "TP53", "hbb", "tp53")}
    monkeypatch.setenv(protein_science.SETTING, "1")
    for symbol, was in before.items():
        now = call(symbol)
        assert json.dumps(now, ensure_ascii=False) == was
        assert "science" not in now


def test_other_sections_stay_the_same_with_the_switch_on(pages, monkeypatch):
    monkeypatch.delenv(protein_science.SETTING, raising=False)
    before = {(symbol, section): call(symbol, section=section)
              for symbol in ("HBB", "TP53") for section in ("medicines", "diseases", "new_clues")}
    monkeypatch.setenv(protein_science.SETTING, "1")
    for (symbol, section), was in before.items():
        assert call(symbol, section=section) == was


def test_hbb_science_is_its_row_plus_the_two_l14_lines(pages, monkeypatch):
    from moonlight import protein_science_mcp
    monkeypatch.setenv(protein_science.SETTING, "1")
    got = call("HBB", section="science")
    assert got["safety"] == data_json.SAFETY_LINE and got["schema"] == mcp_server.SCHEMA
    assert got["kind"] == "protein" and got["id"] == HBB and got["name"] == "HBB"
    assert got["url"].endswith("/protein/hbb") and "tabs" not in got and "counts" not in got
    section = got["science"]
    assert section["row"] == protein_science.row_for_slug("hbb")
    assert section["row"]["uniprot_id"] == "P68871" and section["row"]["length"] == 147
    assert section["sources"] == [
        {"line": line["line"], "url": line["url"]} for line in protein_science_mcp.source_lines()]
    assert "line" not in section
    same = call("hbb", section="science")
    assert same["science"] == got["science"]
    by_id = call(HBB, section="science")
    assert by_id["science"]["row"] == section["row"]


def test_tp53_science_is_empty_with_the_l15_line(pages, monkeypatch):
    from moonlight import protein_science_mcp
    monkeypatch.setenv(protein_science.SETTING, "1")
    got = call("TP53", section="science")
    assert got["id"] == TP53 and got["name"] == "TP53" and got["url"].endswith("/protein/tp53")
    assert got["science"] == {"line": protein_science_mcp.empty_line()["line"]}
    assert protein_science.row_for_slug("tp53") is None
    dumped = json.dumps(got)
    assert "P04637" not in dumped and "structures" not in dumped


def test_an_unknown_symbol_is_still_no_match(pages, monkeypatch):
    monkeypatch.setenv(protein_science.SETTING, "1")
    off = call("zzqx", section="science")
    monkeypatch.delenv(protein_science.SETTING, raising=False)
    assert call("zzqx", section="science") == off
    assert off["error"] == "no_match"


def test_the_tool_schema_text_is_unchanged_so_server_json_stays():
    """SCI1f adds no sentence to the tool's schema. server.json stays 1.3.0; publishing stays Shreshth's."""
    said = mcp_server.description("moonlight_get_protein")
    assert "science" not in said and "section is medicines, diseases or new_clues" in said
    assert mcp_server.WORDS["arguments"]["section"] == (
        "Optional. One list of the page, by its name in tabs, such as in_trials. "
        "Give it with cursor to read on.")
    assert "science" not in mcp_server.WORDS["arguments"]["section"]
    card = json.loads(SERVER.read_text(encoding="utf-8"))
    assert card["version"] == "1.3.0" == api.MCP_SERVER_CARD["version"]
