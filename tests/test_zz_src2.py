"""Ticket SRC2. Tidy the Sources list everywhere it appears.

The one Sources list is drawn in three places that must stay the same: /guide
(guide_page.SOURCES), /add (reads guide_page.SOURCES) and every MCP answer's
sources (data_json: OPEN_TARGETS, HGNC, the three regulators and the rest).

EXAMPLE (each line below is a test; saved files only, no network):
- HGNC's licence "CC0." is "CC0 1.0." in all three places.
- The row "FDA, EMA, PMDA" is three rows, FDA, EMA, PMDA, in that order, in
  the same place in the list; in data_json the one source is the same three,
  in the disease, medicine and protein answers and in the corrections answer.
- The three places match each other exactly.
- On /guide and /add, "CC BY 4.0", "CC BY-SA 3.0", "CC0 1.0" and
  "Public Data License 1.0" never break across a line: no-break spaces and a
  non-breaking hyphen (U+2011), as characters, put in by one shared helper.
  The MCP text keeps plain spaces.
- SRC1's Orphanet and NCI Thesaurus rows keep their words and their place.
- Apart from the Sources list, /guide and /add are byte-identical to main:
  drawn with main's rows (and no helper), every page is the page main drew,
  pinned by its SHA-256. No test here compares against main with git.
- MCP answers change only in their sources (and the token count that
  measures them). No other key moved.
"""

import copy
import hashlib
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

from moonlight import add_page, api, data_json, description_credits, guide_page, mcp_server, medicine_page

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import src2_restore  # noqa: E402  (main's MCP sources)
from test_data_json_data1 import built, get_json, medicine_slugs, site  # noqa: E402,F401  (fixtures)

ROOT = pathlib.Path(__file__).resolve().parent.parent
NBSP, NBH = " ", "‑"

# main's Sources rows, as SRC1 left them (13db66c6). Used only to draw main's page again.
MAIN_SOURCES = (
    ("Open Targets", "Diseases, medicines, proteins, links", "CC0 1.0."),
    ("ClinicalTrials.gov", "Trials and recruiting status",
     'Terms: <a href="https://clinicaltrials.gov/about-site/terms-conditions">ClinicalTrials.gov terms and conditions</a>.'),
    ("ChEMBL", "Molecule structures for drawings", "Drawn by Moonlight from ChEMBL data (CC BY-SA 3.0)."),
    ("UniProt", "What each protein does", "Written by UniProt, read through Open Targets. CC BY 4.0."),
    ("HGNC", "Protein symbols and names", "CC0."),
    ("AlphaFold", "Predicted protein shapes",
     "Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight."),
    ("FDA, EMA, PMDA", "Approvals and boxed warnings",
     "FDA (openFDA): CC0 1.0. FDA labels, read on DailyMed: Source: National Library of Medicine. "
     "EMA: Source: European Medicines Agency. PMDA: Public Data License 1.0. Source: Pharmaceuticals and "
     "Medical Devices Agency (PMDA) website, linked on each card."),
)
MAIN_REGULATORS, MAIN_HGNC = src2_restore.MAIN_REGULATORS, src2_restore.MAIN_HGNC

THE_THREE = (
    ("FDA", "Approvals and boxed warnings, United States",
     "openFDA: CC0 1.0. Labels read on DailyMed. Source: National Library of Medicine."),
    ("EMA", "Approvals, European Union", "Source: European Medicines Agency."),
    ("PMDA", "Approvals, Japan",
     "Public Data License 1.0. Source: Pharmaceuticals and Medical Devices Agency (PMDA) website, "
     "linked on each card."),
)
NAMES = ("Open Targets", "ClinicalTrials.gov", "ChEMBL", "UniProt", "HGNC", "AlphaFold",
         "Reactome", "gnomAD",  # SRC4 (MAIN 18, 26 Dec 2026)
         "FDA", "EMA", "PMDA")
LICENCES = ("CC BY 4.0", "CC BY-SA 3.0", "CC0 1.0", "Public Data License 1.0")

# SHA-256 of main's pages (13db66c6), drawn by guide_page.render(medicines_on, proteins_on) with the
# credits switch off or on, and add_page.render(fingerprint="fp", paper_url="https://example.invalid/p",
# release="26.12", proteins_on). Keyed (credits, medicines, proteins). Taken under pytest, where conftest's
# approval_years.load() is {} (ticket 3.22), so the medicine example shows no first-approved year.
# Ticket FTR3 (23 Dec 2026): all ten re-recorded for the footer alone (Dataset, no Paper link, and its CSS); with main's footer
# pieces put back, each page's sha256 was the one pinned before.
# Ticket GUIDE1 (MAIN 17, 26 Dec 2026): the eight guide pins re-recorded for its new lines, order and folds;
# tests/test_zz_guide1.py holds every line the guide had before.
MAIN_GUIDE = {  # GROUP1 (15 Dec 2026): the medicines-on pins follow the medicine page's new protein box CSS.
    # EA4 (Kashish, 15 Dec 2026): every pin follows the guide card's badge, "Down" -> "Turns it down" (GROUP1's words,
    # signed Shreshth 15 Dec), read from web/index.html's "How to read a card" picture.
    (False, False, False): "f5d9045a349774861e00d76ad25b4ca9d754fe11fadfb88450819c6001920e27",
    (False, False, True): "e4dad0bd3b625af4febbe10f99a4d32f358ad68e90214e33ee72357fe2d7f7e5",
    (False, True, False): "e5a9b9ef6f7001bad9a4b71d6dba97710a19ca7943affcb78e36361e575bf126",
    (False, True, True): "40c22e167b26c133634f50ea43a4e364163be33113b70813eb44bec0d3fa2275",
    (True, False, False): "5f6df5c91fb9dd0d3c4e3095c6348548eee88927fbf7b726094f44697dd709c9",
    (True, False, True): "482ff744a591df8e1794ad2f76026a1fae700d10144d6e8d461c18c8a4264836",
    (True, True, False): "33e59827f0236095cb72ca60346f6612813218cbd07e34c2b17dce7cc149dd54",
    (True, True, True): "a26a40c4ece323be03af8af35966de70b1b53bbf4aad678677f13cb93d510f72",
}
MAIN_ADD = {  # keyed proteins_on; the credits switch never changes /add (SRC1)
    False: "dc73907621c4d991420c5e9635d4fe6c6a38193d9b09d56029397bfd1ba8d5cb",
    True: "fa918ecda4419c9dac8908f213d7ea104f57de261987aa06e2e96b5445aacae4",
}
COMBOS = sorted(MAIN_GUIDE)


def _credits(monkeypatch, on: bool):
    if on:
        monkeypatch.setenv(description_credits.SETTING, "1")
    else:
        monkeypatch.delenv(description_credits.SETTING, raising=False)


def _guide(monkeypatch, credits, medicines, proteins):
    _credits(monkeypatch, credits)
    return guide_page.render(medicines_on=medicines, proteins_on=proteins)


def _add(monkeypatch, credits, proteins):
    _credits(monkeypatch, credits)
    return add_page.render(fingerprint="fp", paper_url="https://example.invalid/p", release="26.12",
                           proteins_on=proteins)


def _as_main(monkeypatch):
    """Draw with main's rows and without the helper."""
    monkeypatch.setattr(guide_page, "SOURCES", MAIN_SOURCES)
    monkeypatch.setattr(guide_page, "unbroken", lambda text: text)


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def plain(fragment):
    """A Sources credit as MCP text: a link is its words, then its address in brackets."""
    fragment = re.sub(r'<a href="([^"]+)">([^<]*)</a>', r"\2 (\1)", fragment)
    return html.unescape(re.sub(r"<[^>]+>", "", fragment))


def rows_of(page, ul_class, what_class):
    ul = re.search(rf'<ul class="{ul_class}">(.*?)</ul>', page, re.S).group(1)
    return re.findall(rf'<li><b>(.*?)</b> <span class="{what_class}">(.*?)</span><small>(.*?)</small></li>', ul)


def sources_ul(page, ul_class):
    return re.search(rf'<ul class="{ul_class}">.*?</ul>', page, re.S).group(0)


# ------------------------------------------------------------------ the rows

def test_hgnc_is_cc0_1_0_in_all_three_places(monkeypatch):
    guide = dict((name, credit) for name, _what, credit in guide_page.SOURCES)
    assert guide["HGNC"] == "CC0 1.0."
    assert data_json.HGNC["licence"] == "CC0 1.0."
    assert dict((n, c) for n, _w, c in rows_of(_add(monkeypatch, False, True), "add-sources", "add-what"))[
        "HGNC"] == f"CC0{NBSP}1.0."
    assert dict((n, c) for n, _w, c in rows_of(_guide(monkeypatch, False, True, True), "gp-sources", "gp-what"))[
        "HGNC"] == f"CC0{NBSP}1.0."


def test_the_regulators_are_three_rows_in_the_old_place():
    assert tuple(name for name, _w, _c in guide_page.SOURCES) == NAMES
    assert guide_page.SOURCES[-3:] == THE_THREE
    assert guide_page.SOURCES[:-5] == tuple(  # SRC4 (MAIN 18, 26 Dec 2026): its two rows sit between AlphaFold and the regulators
        row if row[0] != "HGNC" else ("HGNC", "Protein symbols and names", "CC0 1.0.") for row in MAIN_SOURCES[:-1])
    assert guide_page.PROTEIN_ONLY_SOURCES == ("HGNC", "AlphaFold", "Reactome", "gnomAD")


def test_data_json_has_the_three_regulators_wherever_the_one_was():
    assert data_json.REGULATORS == (data_json.FDA, data_json.EMA, data_json.PMDA)
    assert [s["name"] for s in data_json.SOURCES["disease"]] == ["Open Targets", "ClinicalTrials.gov",
                                                                 "FDA", "EMA", "PMDA"]
    assert [s["name"] for s in data_json.SOURCES["medicine"]] == ["Open Targets", "ClinicalTrials.gov",
                                                                  "FDA", "EMA", "PMDA"]
    assert [s["name"] for s in data_json.SOURCES["protein"]] == ["Open Targets", "HGNC", "FDA", "EMA", "PMDA"]
    for kind in ("disease", "medicine", "protein"):
        answer = data_json._answer(kind, "id", "name", "/x", True, "26.12", {})
        assert answer["sources"] == [dict(s) for s in data_json.SOURCES[kind]]
    source = (ROOT / "moonlight" / "mcp_server.py").read_text(encoding="utf-8")
    assert "dict(data_json.REGULATORS)" not in source
    assert "*(dict(s) for s in data_json.REGULATORS)" in source


def test_the_three_places_match_each_other_exactly(monkeypatch):
    # /guide and /add draw the same rows, character for character (credits off: SRC1's rows are /guide only).
    for proteins in (False, True):
        guide = rows_of(_guide(monkeypatch, False, True, proteins), "gp-sources", "gp-what")
        add = rows_of(_add(monkeypatch, False, proteins), "add-sources", "add-what")
        # GUIDE1 (MAIN 17, 26 Dec 2026): /guide's FDA row alone ends in one more sentence; /add keeps its words.
        more = " Approval years also read from the FDA Purple Book."
        assert [c.endswith(more) for n, _w, c in guide if n == "FDA"] == [True]
        guide = [(n, w, c.removesuffix(more)) for n, w, c in guide]
        assert guide == add
        assert [n for n, _w, _c in guide] == [n for n in NAMES
                                             if proteins or n not in guide_page.PROTEIN_ONLY_SOURCES]
    # Every MCP source is a guide row: the same name, the guide's licence as plain text with plain spaces,
    # and for the three regulators the guide's descriptor, then ", read by hand", as the one source had.
    guide = {name: (what, credit) for name, what, credit in guide_page.SOURCES}
    seen = set()
    for kind, sources in data_json.SOURCES.items():
        for source in sources:
            assert set(source) == {"name", "used_for", "licence"}
            what, credit = guide[source["name"]]
            assert source["licence"] == plain(credit), source["name"]
            seen.add(source["name"])
    for source in data_json.REGULATORS:
        assert source["used_for"] == guide[source["name"]][0] + ", read by hand"
    assert data_json.OPEN_TARGETS["used_for"] == guide["Open Targets"][0]
    assert data_json.HGNC["used_for"] == guide["HGNC"][0]
    assert seen == {"Open Targets", "ClinicalTrials.gov", "HGNC", "FDA", "EMA", "PMDA"}


# ------------------------------------------------------------------ the helper

def test_one_helper_holds_licence_names_together_on_guide_and_add(monkeypatch):
    assert guide_page.LICENCE_NAMES == ("CC BY-SA 3.0", "CC BY 4.0", "CC0 1.0", "Public Data License 1.0")
    assert guide_page.unbroken("a CC BY-SA 3.0, CC BY 4.0, CC0 1.0 and Public Data License 1.0 b") == (
        f"a CC{NBSP}BY{NBH}SA{NBSP}3.0, CC{NBSP}BY{NBSP}4.0, CC0{NBSP}1.0 and "
        f"Public{NBSP}Data{NBSP}License{NBSP}1.0 b")
    add_source = (ROOT / "moonlight" / "add_page.py").read_text(encoding="utf-8")
    assert "guide_page.source_row(" in add_source and "unbroken" not in add_source
    pages = [(_guide(monkeypatch, c, m, p), "gp-sources") for c, m, p in COMBOS]
    pages += [(_add(monkeypatch, c, p), "add-sources") for c in (False, True) for p in (False, True)]
    for page, ul_class in pages:
        ul = sources_ul(page, ul_class)
        for name in LICENCES:
            assert name not in ul, name  # never with a plain space or a plain hyphen
        assert ul.count(f"CC0{NBSP}1.0") >= 1
        assert f"Public{NBSP}Data{NBSP}License{NBSP}1.0" in ul
        assert f"CC{NBSP}BY{NBH}SA{NBSP}3.0" in ul
        assert "&nbsp;" not in ul and "&#" not in ul and "&amp;" not in ul
        # Outside the Sources list, no no-break space or non-breaking hyphen was added.
        rest = page.replace(ul, "")
        assert NBH not in rest
    # The link in ClinicalTrials.gov's row is untouched.
    page = _guide(monkeypatch, False, True, True)
    assert ('<a href="https://clinicaltrials.gov/about-site/terms-conditions">ClinicalTrials.gov terms and '
            'conditions</a>') in sources_ul(page, "gp-sources")


def test_the_mcp_text_keeps_plain_spaces():
    text = json.dumps([data_json.SOURCES, data_json.REGULATORS, data_json.CLINICAL_TRIALS], ensure_ascii=False)
    assert NBSP not in text and NBH not in text
    for name in ("CC0 1.0", "Public Data License 1.0"):
        assert name in text


def test_src1_rows_keep_their_words_and_place(monkeypatch):
    for proteins in (False, True):
        rows = rows_of(_guide(monkeypatch, True, True, proteins), "gp-sources", "gp-what")
        names = [n for n, _w, _c in rows]
        assert names[:3] == ["Open Targets", "Orphanet", "NCI Thesaurus"]
        drawn = {n: (w, c) for n, w, c in rows}
        assert drawn["Orphanet"] == ("Rare disease descriptions", guide_page.unbroken(description_credits.ORPHANET_LINE))
        assert drawn["NCI Thesaurus"] == ("Disease descriptions", guide_page.unbroken(description_credits.NCIT_LINE))
        # Their words are SRC1's: only CC BY 4.0's spaces are held together.
        assert drawn["Orphanet"][1].replace(NBSP, " ") == description_credits.ORPHANET_LINE
        assert drawn["NCI Thesaurus"][1].replace(NBSP, " ") == description_credits.NCIT_LINE
    assert guide_page.DESCRIPTION_SOURCES == (
        ("Orphanet", "Rare disease descriptions", description_credits.ORPHANET_LINE),
        ("NCI Thesaurus", "Disease descriptions", description_credits.NCIT_LINE),
    )


# ------------------------------------------------------------------ nothing else moved

@pytest.mark.parametrize("combo", COMBOS)
def test_guide_outside_sources_is_byte_identical_to_main(monkeypatch, combo):
    credits, medicines, proteins = combo
    now = _guide(monkeypatch, credits, medicines, proteins)
    _as_main(monkeypatch)
    main = _guide(monkeypatch, credits, medicines, proteins)
    assert sha(main) == MAIN_GUIDE[combo]
    assert now.replace(sources_ul(now, "gp-sources"), sources_ul(main, "gp-sources"), 1) == main


@pytest.mark.parametrize("proteins", [False, True])
@pytest.mark.parametrize("credits", [False, True])
def test_add_outside_sources_is_byte_identical_to_main(monkeypatch, credits, proteins):
    now = _add(monkeypatch, credits, proteins)
    _as_main(monkeypatch)
    main = _add(monkeypatch, credits, proteins)
    assert sha(main) == MAIN_ADD[proteins]
    assert now.replace(sources_ul(now, "add-sources"), sources_ul(main, "add-sources"), 1) == main


def _main_sources(monkeypatch):
    monkeypatch.setattr(data_json, "HGNC", MAIN_HGNC)
    monkeypatch.setattr(data_json, "REGULATORS", (MAIN_REGULATORS,))
    monkeypatch.setattr(data_json, "SOURCES", src2_restore.main_source_lists())


def _same_but_sources(now: dict, main: dict, counted=data_json.with_tokens):
    assert set(now) == set(main)
    for key in now:
        if key in ("sources", "tokens"):
            continue
        assert now[key] == main[key], key
    # The token count is the answer measuring itself: it moves only by what the sources moved.
    assert now["tokens"] == counted(copy.deepcopy({k: v for k, v in now.items() if k != "tokens"}))[
        "tokens"]


def test_mcp_answers_change_only_in_their_sources(site, built, monkeypatch):
    medicine = next(s for s, p in medicine_slugs(built) if p == medicine_page.FULL)
    paths = ("/disease/rheumatoid-arthritis.json", f"/medicine/{medicine}.json", "/protein/nr3c1.json")
    now = {path: get_json(site, path)[1] for path in paths}
    tools = {"disease": mcp_server.disease_answer("rheumatoid arthritis"),
             "protein": mcp_server.protein_answer("NR3C1")}
    _main_sources(monkeypatch)
    api.forget_answers()
    main = {path: get_json(site, path)[1] for path in paths}
    main_tools = {"disease": mcp_server.disease_answer("rheumatoid arthritis"),
                  "protein": mcp_server.protein_answer("NR3C1")}
    for path in paths:
        assert now[path]["sources"] != main[path]["sources"]
        assert [s["name"] for s in now[path]["sources"]][-3:] == ["FDA", "EMA", "PMDA"]
        assert [s["name"] for s in main[path]["sources"]][-1] == "FDA, EMA, PMDA"
        _same_but_sources(now[path], main[path])
    for kind in tools:
        assert "sources" in tools[kind], kind
        _same_but_sources(tools[kind], main_tools[kind], mcp_server._sized)  # MCPFIT1: counted as received


def test_the_corrections_answer_changes_only_in_its_sources(monkeypatch):
    now = mcp_server.corrections_answer()
    monkeypatch.setattr(data_json, "REGULATORS", (MAIN_REGULATORS,))
    main = mcp_server.corrections_answer()
    assert [s["name"] for s in now["sources"]] == ["Open Targets", "FDA", "EMA", "PMDA"]
    assert [s["name"] for s in main["sources"]] == ["Open Targets", "FDA, EMA, PMDA"]
    _same_but_sources(now, main, mcp_server._sized)  # MCPFIT1: counted as received


# ------------------------------------------------------------------ in a real browser

def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


PROBE = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const [file, ulClass, width] = [process.argv[2], process.argv[3], Number(process.argv[4])];
(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width, height: 900 } });
  await context.route("**/*", route => {
    const u = new URL(route.request().url());
    if (u.pathname === "/page") {
      return route.fulfill({ contentType: "text/html; charset=utf-8", body: fs.readFileSync(file) });
    }
    return route.abort();
  });
  const page = await context.newPage();
  await page.goto("http://moonlight.test/page");
  const seen = await page.evaluate(([ulClass]) => {
    document.querySelectorAll(".gp-fold").forEach(d => { d.open = true; });  // GUIDE1: the guide's Sources is a closed fold
    const ul = document.querySelector("ul." + ulClass);
    const rows = [...ul.querySelectorAll(":scope > li")];
    const cs = el => getComputedStyle(el);
    // Every licence name: the lines it sits on (one top per line box).
    const broken = [];
    const names = ["CC BY 4.0", "CC BY-SA 3.0", "CC0 1.0", "Public Data License 1.0"];
    for (const small of ul.querySelectorAll("small")) {
      const walker = document.createTreeWalker(small, NodeFilter.SHOW_TEXT);
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        const text = node.data.replace(/ /g, " ").replace(/‑/g, "-");
        for (const name of names) {
          let at = text.indexOf(name);
          while (at >= 0) {
            const range = document.createRange();
            range.setStart(node, at);
            range.setEnd(node, at + name.length);
            const tops = new Set([...range.getClientRects()].map(r => Math.round(r.top)));
            if (tops.size !== 1) broken.push(name);
            at = text.indexOf(name, at + 1);
          }
        }
      }
    }
    return {
      names: rows.map(li => li.querySelector("b").textContent),
      text: ul.innerText,
      ulBorderTop: cs(ul).borderTopWidth,
      liBorderTop: rows.map(li => cs(li).borderTopWidth),
      liBorderBottom: rows.map(li => cs(li).borderBottomWidth),
      links: ul.querySelectorAll("a").length,
      broken,
    };
  }, [ulClass]);
  await browser.close();
  process.stdout.write(JSON.stringify(seen));
})();
"""


@pytest.mark.parametrize("width", [320, 390, 1440])
@pytest.mark.parametrize("which", ["guide", "add"])
def test_the_rendered_sources_in_a_browser(monkeypatch, tmp_path, which, width):
    node = _node()
    if which == "guide":
        page, ul_class = _guide(monkeypatch, True, True, True), "gp-sources"
        wanted = ["Open Targets", "Orphanet", "NCI Thesaurus"] + list(NAMES[1:])
    else:
        page, ul_class = _add(monkeypatch, True, True), "add-sources"
        wanted = list(NAMES)
    file = tmp_path / "page.html"
    file.write_text(page, encoding="utf-8")
    probe = tmp_path / "probe.js"
    probe.write_text(PROBE, encoding="utf-8")
    run = subprocess.run([node, str(probe), str(file), ul_class, str(width)], capture_output=True, text=True,
                         timeout=120, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    seen = json.loads(run.stdout)
    assert seen["names"] == wanted
    assert seen["broken"] == []
    assert seen["links"] == 1  # ClinicalTrials.gov's terms, as before: no new link
    assert seen["ulBorderTop"] == "1px"
    assert set(seen["liBorderTop"]) == {"0px"}
    assert set(seen["liBorderBottom"]) == {"1px"}
    text = seen["text"]
    for code in ("&nbsp;", "&#", "&amp;", "&copy;", "\\u00a0", "\\u2011"):
        assert code not in text
    if which == "guide":
        assert "© INSERM 1999." in text.replace(NBSP, " ")
    for name in LICENCES:
        assert name in text.replace(NBSP, " ").replace(NBH, "-")
