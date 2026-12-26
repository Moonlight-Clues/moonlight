"""Ticket SCI1h. The guide's Sources list gains two rows, drawn only while SCIENTIST_VIEW_ENABLED is on.

EXAMPLE (each line below is a test; no network):
- On: Sources shows "UniProt  Protein ids, sizes and binding sites  CC BY 4.0." and
  "Protein Data Bank  Lab-measured protein structures  CC0 1.0.", right after UniProt's own row.
- Off (unset, empty or 0): /guide is byte for byte as before: the two rows are the only difference.
- SOURCES itself (read by /add, llms.txt and the MCP) does not change. (SRC4 later adds Reactome and gnomAD to it.)
- Words: each new row's words are in words.json, signed by Shreshth (SIGN1, 2026-12-17), logs L18 and L19.
"""
import json
import pathlib
import re

import pytest

from moonlight import add_page, guide_page, science_box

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
    assert len(guide_page.SOURCES) == 11  # SRC4 (MAIN 18, 26 Dec 2026): Reactome and gnomAD; 9 before
    assert "Protein Data Bank" not in guide_page.llms_sources_block()
    assert "binding sites" not in guide_page.llms_sources_block()


def test_every_source_the_science_box_names_has_a_row():
    """SRC4: each "Source:" line of the For scientists box names a source with a row in SOURCES, or in
    SCIENTIST_SOURCES (Protein Data Bank's place, by SCI1h: on /guide only)."""
    lines = {n: v for n, v in vars(science_box).items() if isinstance(v, str) and v.startswith("Source: ")}
    named = {n: re.match(r"Source: ([^,.]+)[,.]", v).group(1) for n, v in lines.items()}
    assert {"Reactome", "gnomAD", "UniProt", "Protein Data Bank"} <= set(named.values())
    listed = {name for name, _what, _credit in guide_page.SOURCES}
    guide_only = {name for name, _what, _credit in guide_page.SCIENTIST_SOURCES} - listed
    assert guide_only == {"Protein Data Bank"}
    assert not {n: s for n, s in named.items() if s not in listed | guide_only}


def test_reactome_and_gnomad_follow_alphafold_on_pages_with_proteins(monkeypatch):
    """SRC4 (MAIN 18; Shreshth's yes under the V2.0 freeze and signature on the words, 26 Dec 2026):
    the two rows, word for word, on /guide, /add and llms.txt; like AlphaFold's, only with proteins on."""
    rows = (("Reactome", "The pathways each protein takes part in",
             "Source: Reactome, read through Open Targets. CC0 1.0."),
            ("gnomAD", "How often a gene is found switched off in people",
             "Source: gnomAD, read through Open Targets. CC0 1.0."))
    names = [name for name, _what, _credit in guide_page.SOURCES]
    at = names.index("AlphaFold")
    assert guide_page.SOURCES[at + 1:at + 3] == rows
    for draw, what_class in ((guide_page.render, "gp-what"), (add_page.render, "add-what")):
        three = "".join(guide_page.source_row(*row, what_class) for row in guide_page.SOURCES[at:at + 3])
        assert draw(proteins_on=True).count(three) == 1
        off = draw(proteins_on=False)
        assert "Reactome" not in off and "gnomAD" not in off
    for name, what, credit in rows:
        assert f"- {name}: {what}. {credit}\n" in guide_page.llms_sources_block()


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
