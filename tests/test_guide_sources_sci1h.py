"""Ticket SCI1h. The guide's Sources list gains two rows, drawn only while SCIENTIST_VIEW_ENABLED is on.

EXAMPLE (each line below is a test; no network):
- On: Sources shows "UniProt  Protein ids, sizes and binding sites  CC BY 4.0." and
  "Protein Data Bank  Lab-measured protein structures  CC0 1.0.", right after UniProt's own row.
- Off (unset, empty or 0): /guide is byte for byte as before: the two rows are the only difference.
- SOURCES itself (read by /add, llms.txt and the MCP) does not change.
- Words: each new row's words are in words.json, signed by Shreshth (SIGN1, 2026-12-17), logs L18 and L19.
"""
import json
import pathlib

import pytest

from moonlight import guide_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
UNIPROT_ROW = ('<li><b>UniProt</b> <span class="gp-what">Protein ids, sizes and binding sites</span>'
               f'<small>{guide_page.unbroken("Source: UniProt. CC BY 4.0. Ensembl id from Open Targets.")}</small></li>')  # GUIDE1 (MAIN 17, 26 Dec 2026)
PDB_ROW = ('<li><b>Protein Data Bank</b> <span class="gp-what">Lab-measured protein structures</span>'
           f'<small>{guide_page.unbroken("Source: Protein Data Bank, as listed by UniProt. CC0 1.0.")}</small></li>')  # GUIDE1 (MAIN 17, 26 Dec 2026)
KEPT_UNIPROT = guide_page.source_row(*guide_page.SOURCES[3], "gp-what")


def _render(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("SCIENTIST_VIEW_ENABLED", raising=False)
    else:
        monkeypatch.setenv("SCIENTIST_VIEW_ENABLED", value)
    return guide_page.render(medicines_on=True, proteins_on=True)


def test_on_the_two_rows_follow_uniprots_own_row(monkeypatch):
    page = _render(monkeypatch, "1")
    assert KEPT_UNIPROT + UNIPROT_ROW + PDB_ROW in page
    assert page.count(UNIPROT_ROW) == 1 and page.count(PDB_ROW) == 1


@pytest.mark.parametrize("value", [None, "", "0", "off"])
def test_off_the_guide_is_as_before(monkeypatch, value):
    off = _render(monkeypatch, value)
    assert UNIPROT_ROW not in off and PDB_ROW not in off and "Protein Data Bank" not in off
    on = _render(monkeypatch, "1")
    assert on.replace(UNIPROT_ROW + PDB_ROW, "", 1) == off


def test_off_without_proteins_too(monkeypatch):
    monkeypatch.delenv("SCIENTIST_VIEW_ENABLED", raising=False)
    off = guide_page.render(medicines_on=False, proteins_on=False)
    monkeypatch.setenv("SCIENTIST_VIEW_ENABLED", "1")
    on = guide_page.render(medicines_on=False, proteins_on=False)
    assert on.replace(UNIPROT_ROW + PDB_ROW, "", 1) == off and on != off


def test_sources_and_llms_do_not_change(monkeypatch):
    monkeypatch.setenv("SCIENTIST_VIEW_ENABLED", "1")
    assert len(guide_page.SOURCES) == 9
    assert "Protein Data Bank" not in guide_page.llms_sources_block()
    assert "binding sites" not in guide_page.llms_sources_block()


def test_the_words_are_pending_v2_with_logs_l18_and_l19():
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    want = {"guide_page.SCIENTIST_SOURCES/0/0": ("UniProt", "L18"),
            "guide_page.SCIENTIST_SOURCES/0/1": ("Protein ids, sizes and binding sites", "L18"),
            "guide_page.SCIENTIST_SOURCES/1/0": ("Protein Data Bank", "L19"),
            "guide_page.SCIENTIST_SOURCES/1/1": ("Lab-measured protein structures", "L19")}
    credits = {"guide_page.SCIENTIST_SOURCES/0/2", "guide_page.SCIENTIST_SOURCES/1/2"}  # GUIDE1 (MAIN 17, 26 Dec 2026)
    for key, (text, log) in want.items():
        r = rows[key]
        assert (r["text"], r["signed_by"], r["log"], r["file"]) == (text, "Shreshth", log, "moonlight/guide_page.py")
    assert not any(k.startswith("guide_page.SCIENTIST_SOURCES") and k not in want and k not in credits for k in rows)
