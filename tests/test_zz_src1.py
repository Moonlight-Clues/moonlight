"""Ticket SRC1. Orphanet and the NCI Thesaurus in the Guide's Sources.

Two new rows sit in /guide only, right after Open Targets, and only while
description_credits.enabled() is on. They are not added to SOURCES: /add and
every MCP answer read that tuple and must stay byte-identical to main.

EXAMPLE (each line below is a test; saved files only, no network):
- Switch off: /guide is byte-identical to main.
- Switch on: exactly two new rows, in the right place, with the approved
  credit lines; no other part of the page changes.
- /add and every MCP answer's sources stay byte-identical to main, even
  with the credits switch on.
- The two descriptors are UNSIGNED. The credit lines are imported, never
  retyped. http://www.orpha.net. stays plain text. The © sign is the
  character itself.
"""

import json
import pathlib
import re
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from moonlight import add_page, api, data_json, description_credits, guide_page, mcp_server, version

ROOT = pathlib.Path(__file__).resolve().parent.parent
GUIDE_SOURCE = (ROOT / "moonlight" / "guide_page.py").read_text(encoding="utf-8")
MAIN_SOURCE_NAMES = (
    "Open Targets",
    "ClinicalTrials.gov",
    "ChEMBL",
    "UniProt",
    "HGNC",
    "AlphaFold",
    "Reactome",  # SRC4 (MAIN 18, 26 Dec 2026)
    "gnomAD",
    "FDA",  # SRC2: the one "FDA, EMA, PMDA" row is one row per regulator
    "EMA",
    "PMDA",
)
# SRC2: a drawn credit holds its licence name together (guide_page.unbroken); the words are SRC1's.
OPEN_TARGETS_ROW = (
    '<li><b>Open Targets</b> <span class="gp-what">Diseases, medicines, proteins, links</span>'
    f"<small>{guide_page.unbroken('CC0 1.0.')}</small></li>"
)
ORPHANET_ROW = (
    '<li><b>Orphanet</b> <span class="gp-what">Rare disease descriptions</span>'
    f"<small>{guide_page.unbroken(description_credits.ORPHANET_LINE)}</small></li>"
)
NCIT_ROW = (
    '<li><b>NCI Thesaurus</b> <span class="gp-what">Disease descriptions</span>'
    f"<small>{guide_page.unbroken(description_credits.NCIT_LINE)}</small></li>"
)


def _credits(monkeypatch, on: bool):
    if on:
        monkeypatch.setenv(description_credits.SETTING, "1")
    else:
        monkeypatch.delenv(description_credits.SETTING, raising=False)


def _guide(monkeypatch, credits: bool, **drawn):
    _credits(monkeypatch, credits)
    return guide_page.render(medicines_on=True, proteins_on=True, **drawn)


def source_part(page: str) -> str:
    return re.search(r'<section id="sources".*?</section>', page, re.S).group(0)


def source_rows(page: str):
    return re.findall(
        r'<li><b>(.*?)</b> <span class="gp-what">(.*?)</span><small>(.*?)</small></li>',
        source_part(page),
    )


def _add(monkeypatch, credits: bool) -> str:
    _credits(monkeypatch, credits)
    return add_page.render(fingerprint="fixedfp", paper_url="https://example.invalid/paper",
                           release="26.12", proteins_on=True)


def _mcp_source_blobs():
    """Every MCP answer's sources, as JSON, including the three lists mcp_server writes by hand."""
    blobs = {"lists": json.dumps(data_json.SOURCES, sort_keys=True)}
    for kind in ("disease", "medicine", "protein"):
        answer = data_json._answer(kind, "id", "name", "/x", True, "26.12", {})
        blobs[kind] = json.dumps(answer["sources"])
    blobs["search"] = json.dumps([dict(data_json.OPEN_TARGETS), dict(data_json.HGNC)])
    blobs["corrections"] = json.dumps([dict(data_json.OPEN_TARGETS), *(dict(s) for s in data_json.REGULATORS)])
    blobs["trials"] = json.dumps([dict(data_json.CLINICAL_TRIALS)])
    return blobs


def test_sources_tuple_is_still_mains_seven_rows():
    assert tuple(name for name, _what, _credit in guide_page.SOURCES) == MAIN_SOURCE_NAMES
    assert "Orphanet" not in MAIN_SOURCE_NAMES
    assert "NCI Thesaurus" not in MAIN_SOURCE_NAMES
    assert guide_page.DESCRIPTION_SOURCES == (
        ("Orphanet", "Rare disease descriptions", description_credits.ORPHANET_LINE),
        ("NCI Thesaurus", "Disease descriptions", description_credits.NCIT_LINE),
    )


def test_the_two_descriptors_are_unsigned_and_the_credit_lines_are_imported():
    assert "Rare disease descriptions" in GUIDE_SOURCE
    assert "Disease descriptions" in GUIDE_SOURCE
    for needle in ('"Rare disease descriptions"', '"Disease descriptions"'):
        rows = [row for row in GUIDE_SOURCE.splitlines() if needle in row]
        assert len(rows) == 1 and "UNSIGNED" in rows[0], needle
    assert "description_credits.ORPHANET_LINE" in GUIDE_SOURCE
    assert "description_credits.NCIT_LINE" in GUIDE_SOURCE
    assert description_credits.ORPHANET_LINE not in GUIDE_SOURCE
    assert description_credits.NCIT_LINE not in GUIDE_SOURCE


def test_description_sources_is_not_read_by_add_or_data_json():
    assert "DESCRIPTION_SOURCES" not in (ROOT / "moonlight" / "add_page.py").read_text(encoding="utf-8")
    assert "DESCRIPTION_SOURCES" not in (ROOT / "moonlight" / "data_json.py").read_text(encoding="utf-8")
    assert "DESCRIPTION_SOURCES" not in (ROOT / "moonlight" / "mcp_server.py").read_text(encoding="utf-8")


def test_switch_off_guide_is_byte_identical_to_main(monkeypatch):
    page = _guide(monkeypatch, False)
    assert ORPHANET_ROW not in page
    assert NCIT_ROW not in page
    assert "Rare disease descriptions" not in page
    names = [name for name, _what, _credit in source_rows(page)]
    assert names == list(MAIN_SOURCE_NAMES)
    # GUIDE1 (MAIN 17, 26 Dec 2026): the list sits in a fold, and the FDA row's credit ends in one more sentence.
    assert ('<ul class="gp-sources">' + "".join(
        guide_page.source_row(name, what, credit + (" Approval years also read from the FDA Purple Book."
                                                    if name == "FDA" else ""), "gp-what")  # SRC2: the one shared row
        for name, what, credit in guide_page.SOURCES
    ) + "</ul>") in source_part(page)


def test_switch_on_adds_exactly_the_two_rows_after_open_targets(monkeypatch):
    off = _guide(monkeypatch, False)
    on = _guide(monkeypatch, True)
    assert off.count(OPEN_TARGETS_ROW) == 1
    assert on == off.replace(OPEN_TARGETS_ROW, OPEN_TARGETS_ROW + ORPHANET_ROW + NCIT_ROW, 1)
    names = [name for name, _what, _credit in source_rows(on)]
    assert names[:3] == ["Open Targets", "Orphanet", "NCI Thesaurus"]
    assert names[3:] == list(MAIN_SOURCE_NAMES[1:])
    rows = {name: (what, credit) for name, what, credit in source_rows(on)}
    assert rows["Orphanet"] == ("Rare disease descriptions", guide_page.unbroken(description_credits.ORPHANET_LINE))
    assert rows["NCI Thesaurus"] == ("Disease descriptions", guide_page.unbroken(description_credits.NCIT_LINE))


def test_switch_on_without_protein_pages_still_inserts_after_open_targets(monkeypatch):
    _credits(monkeypatch, False)
    off = guide_page.render()
    _credits(monkeypatch, True)
    on = guide_page.render()
    names_off = [name for name, _what, _credit in source_rows(off)]
    names_on = [name for name, _what, _credit in source_rows(on)]
    assert "HGNC" not in names_off and "AlphaFold" not in names_off
    assert names_on == ["Open Targets", "Orphanet", "NCI Thesaurus"] + names_off[1:]
    assert on == off.replace(OPEN_TARGETS_ROW, OPEN_TARGETS_ROW + ORPHANET_ROW + NCIT_ROW, 1)


def test_the_orphanet_credit_is_plain_text_and_the_copyright_sign_is_the_character(monkeypatch):
    page = _guide(monkeypatch, True)
    part = source_part(page)
    assert guide_page.unbroken(description_credits.ORPHANET_LINE) in part  # SRC2: CC BY 4.0 held together
    assert guide_page.unbroken(description_credits.NCIT_LINE) in part
    assert "©" in part
    assert "&copy;" not in part
    assert "&amp;copy;" not in part
    assert "http://www.orpha.net." in part
    orph = re.search(r"<li><b>Orphanet</b>.*?</li>", part).group(0)
    assert "<a " not in orph
    ncit = re.search(r"<li><b>NCI Thesaurus</b>.*?</li>", part).group(0)
    assert "<a " not in ncit
    assert ORPHANET_ROW in part and NCIT_ROW in part
    assert part.count("<ul class=\"gp-sources\">") == 1
    assert "</ul>" in part
    # The two new rows are siblings of Open Targets inside the one list, so they
    # pick up the same one-line borders. They are not wrapped in a second list.
    assert part.index(OPEN_TARGETS_ROW) < part.index(ORPHANET_ROW) < part.index(NCIT_ROW)


def test_add_page_stays_byte_identical_to_main_with_credits_on(monkeypatch):
    off = _add(monkeypatch, False)
    on = _add(monkeypatch, True)
    assert on == off
    assert description_credits.ORPHANET_LINE not in on
    assert description_credits.NCIT_LINE not in on
    assert "Rare disease descriptions" not in on
    assert "NCI Thesaurus" not in on
    assert "Orphanet" not in on


def test_mcp_sources_stay_byte_identical_to_main_with_credits_on(monkeypatch):
    _credits(monkeypatch, False)
    off = _mcp_source_blobs()
    _credits(monkeypatch, True)
    on = _mcp_source_blobs()
    assert on == off
    dumped = "\n".join(on.values())
    assert "Orphanet" not in dumped
    assert "NCI Thesaurus" not in dumped
    assert description_credits.ORPHANET_LINE not in dumped
    assert description_credits.NCIT_LINE not in dumped
    for kind in ("disease", "medicine", "protein"):
        assert json.loads(on[kind]) == [dict(s) for s in data_json.SOURCES[kind]]
    # The three lists mcp_server writes by hand stay the same objects too.
    assert mcp_server  # imported: a missing module would fail the file
    search = json.loads(on["search"])
    corrections = json.loads(on["corrections"])
    trials = json.loads(on["trials"])
    assert [s["name"] for s in search] == ["Open Targets", "HGNC"]
    assert [s["name"] for s in corrections] == ["Open Targets", "FDA", "EMA", "PMDA"]  # SRC2
    assert [s["name"] for s in trials] == ["ClinicalTrials.gov"]


def test_the_live_guide_route_matches_render_off_and_on(monkeypatch):
    monkeypatch.setattr(version, "FINGERPRINT", "fixedfp")
    monkeypatch.setenv(guide_page.SETTING, "1")
    api.forget_answers()
    _credits(monkeypatch, False)
    client = TestClient(api.app, follow_redirects=False)
    off = client.get("/guide").text
    _credits(monkeypatch, True)
    api.forget_answers()
    on = client.get("/guide").text
    assert "Rare disease descriptions" not in off
    assert on == off.replace(OPEN_TARGETS_ROW, OPEN_TARGETS_ROW + ORPHANET_ROW + NCIT_ROW, 1)


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def test_the_rendered_credit_text_and_the_row_borders(monkeypatch, tmp_path):
    """The © sign is the character a reader sees, the Orphanet address is not a
    link, and the new rows sit inside the existing list's one-line borders."""
    page = _guide(monkeypatch, True)
    html = tmp_path / "guide.html"
    html.write_text(page, encoding="utf-8")
    probe = tmp_path / "probe.js"
    probe.write_text(
        r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const file = process.argv[2];
(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 390, height: 900 } });
  await context.route("**/*", route => {
    const u = new URL(route.request().url());
    if (u.pathname === "/" || u.pathname === "/guide") {
      return route.fulfill({ contentType: "text/html; charset=utf-8", body: fs.readFileSync(file) });
    }
    return route.abort();
  });
  const page = await context.newPage();
  await page.goto("http://moonlight.test/guide");
  const seen = await page.evaluate(() => {
    const ul = document.querySelector("ul.gp-sources");
    const rows = [...ul.querySelectorAll(":scope > li")];
    const byName = Object.fromEntries(rows.map(li => [li.querySelector("b").textContent, li]));
    const orph = byName["Orphanet"], ncit = byName["NCI Thesaurus"];
    const cs = el => getComputedStyle(el);
    return {
      names: rows.map(li => li.querySelector("b").textContent),
      orphCredit: orph.querySelector("small").textContent,
      ncitCredit: ncit.querySelector("small").textContent,
      orphHasLink: !!orph.querySelector("a"),
      ncitHasLink: !!ncit.querySelector("a"),
      ulBorderTop: cs(ul).borderTopWidth,
      liBorderTop: rows.map(li => cs(li).borderTopWidth),
      liBorderBottom: rows.map(li => cs(li).borderBottomWidth),
      parentIsUl: orph.parentElement === ul && ncit.parentElement === ul,
    };
  });
  await browser.close();
  process.stdout.write(JSON.stringify(seen));
})();
""",
        encoding="utf-8",
    )
    run = subprocess.run([_node(), str(probe), str(html)], capture_output=True, text=True, timeout=120,
                         cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    seen = json.loads(run.stdout)
    assert seen["names"][:3] == ["Open Targets", "Orphanet", "NCI Thesaurus"]
    assert seen["orphCredit"] == guide_page.unbroken(description_credits.ORPHANET_LINE)  # SRC2
    assert seen["ncitCredit"] == guide_page.unbroken(description_credits.NCIT_LINE)
    assert "©" in seen["orphCredit"]
    assert "&copy;" not in seen["orphCredit"]
    assert seen["orphHasLink"] is False and seen["ncitHasLink"] is False
    assert seen["parentIsUl"] is True
    assert seen["ulBorderTop"] == "1px"
    assert set(seen["liBorderTop"]) == {"0px"}
    assert set(seen["liBorderBottom"]) == {"1px"}
