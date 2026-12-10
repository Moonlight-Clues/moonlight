"""Ticket LLM1: one plain llms.txt at the site root. No network."""

import re

from fastapi.testclient import TestClient

from moonlight import api

SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")


def _get():
    return TestClient(api.app, follow_redirects=False).get("/llms.txt")


def test_serves_200_as_plain_text():
    r = _get()
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/plain")


def test_parts_come_in_the_ticket_order():
    t = _get().text
    marks = ["# Moonlight", "## Addresses", "## Sitemaps", "## Sources", "## How to cite", "## Safety line"]
    places = [t.index(m) for m in marks]
    assert places == sorted(places)


# UNSIGNED (MAIN 9, ticket AG7). Kashish signs this line before the listing is published.
AGENT_ADDRESS = "https://mcp.moonlightclues.com/mcp"
AGENT_LINE = f"- {AGENT_ADDRESS}  the agent connection"


def test_the_agent_address_is_named():
    assert AGENT_LINE in _get().text


def test_three_address_patterns_and_sitemaps():
    t = _get().text
    for s in ("/disease/", "/medicine/", "/protein/", "/sitemap.xml", "/sitemap-medicines.xml",
              "/sitemap-proteins.xml"):
        assert s in t


def test_seven_sources_each_with_a_licence_line():
    t = _get().text
    part = t.split("## Sources")[1].split("## How to cite")[0]
    rows = [l for l in part.splitlines() if l.startswith("- ")]
    assert len(rows) == 7
    names = ("Open Targets", "ClinicalTrials.gov", "ChEMBL", "UniProt", "AlphaFold DB", "HGNC", "FDA, EMA, PMDA")
    for row, name in zip(rows, names):
        assert row.startswith(f"- {name}:")
    for lic in ("CC0 1.0", "CC BY-SA 3.0", "CC BY 4.0", "Public Data License 1.0"):
        assert lic in part


def test_citation_names_release_v1_5_0():
    t = _get().text
    assert "1.5.0" in t and "2026-12-06" in t and "CITATION.cff" in t


def test_safety_line_is_verbatim():
    assert SAFETY in _get().text


def test_wording_rules():
    t = _get().text
    for word in ("only", "free", "broadest", "endorse", "partner", "approved by", "official"):
        assert not re.search(rf"\b{word}\b", t, re.I), word
    assert not re.search(r"\b(Dr|Doctor)\.? [A-Z]", t)
    assert not re.search(r"\bage[ds]?\b|\byears? old\b|<img|logo", t, re.I)


# Ticket OT2 (MAIN 9): LLM1's figures were typed in (3,273 / 3,388 / 1,025) and went stale on 26.12.
# llms.txt now reads them from the same lists as the home page's A to Z rows, so they cannot drift.

def _counts(text, pattern):
    return [int(n.replace(",", "")) for n in re.findall(pattern, text)]


def test_llms_txt_and_the_home_page_give_the_same_three_numbers(monkeypatch):
    for name in ("HOME_V2_ENABLED", "MEDICINE_PAGES_ENABLED", "PROTEIN_PAGES_ENABLED"):
        monkeypatch.setenv(name, "1")
    class Index(list):
        release = "26.12"
    monkeypatch.setattr(api, "_index", Index(range(3201)))
    monkeypatch.setattr(api, "_medicine_index", list(range(3377)))
    monkeypatch.setattr(api, "_protein_index", list(range(998)))
    client = TestClient(api.app, follow_redirects=False)
    home = _counts(client.get("/").text, r'class="home-count">· ([\d,]+) pages?')
    llms = _counts(client.get("/llms.txt").text, r"([\d,]+) (?:disease|medicine|protein) pages?")
    assert home == [3201, 3377, 998]
    assert llms == home
    assert "Open Targets release 26.12." in client.get("/llms.txt").text  # the release the footers name


def test_with_no_pages_llms_txt_names_the_release_of_the_pin():
    import json, pathlib
    pin = json.loads((pathlib.Path(api.__file__).parent / "ot_pin.json").read_text(encoding="utf-8"))
    assert f"Open Targets release {pin['release']}." in _get().text
