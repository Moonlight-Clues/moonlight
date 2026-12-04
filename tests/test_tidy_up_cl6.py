"""Ticket CL6. Tidy-up (AUD1 4.1-4.4, 4.8, 4.9, 6.8-6.12).

1. The unused imports, locals and constants AUD1 lists are gone.
2. build_pages: no approved_tab column or key, and the docstring says so.
3. /corrections: links use --teal-text (AA); the night rules are read from
   web/index.html, not copied.
4. WHO ATC links point straight at atcddd.fhi.no (same path and query).
5. /favicon.ico answers 204.
6. CLAUDE.md matches today: data and network, pipeline and modules, and the
   Approved order note.

No network.
"""

import ast
import re
import sqlite3
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from moonlight import api, corrections_page, fetch  # noqa: E402

import build_pages  # noqa: E402


def _tree(path):
    return ast.parse((ROOT / path).read_text(encoding="utf-8"))


def _imported(path):
    names = set()
    for node in ast.walk(_tree(path)):
        if isinstance(node, ast.Import):
            names.update((a.asname or a.name).split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.update(a.asname or a.name for a in node.names)
    return names


def _assigned_at_top(path):
    names = set()
    for node in _tree(path).body:
        if isinstance(node, ast.Assign):
            names.update(t.id for t in node.targets if isinstance(t, ast.Name))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.add(node.target.id)
    return names


# 1
@pytest.mark.parametrize("path, name", [
    ("moonlight/disease_page.py", "datetime"),
    ("scripts/build_pages.py", "contextlib"),
    ("scripts/build_sitemap.py", "shutil"),
    ("scripts/publish_trials.py", "Dict"),
])
def test_the_unused_imports_are_gone(path, name):
    assert name not in _imported(path)


@pytest.mark.parametrize("path, name", [
    ("moonlight/disease_page.py", "CLUE_WORDS"),
    ("moonlight/disease_page.py", "LOADING"),
    ("moonlight/disease_page.py", "EU_REGISTER_COUNTRIES"),
    ("moonlight/disease_index.py", "X13"),
    ("scripts/build_ot_copy.py", "DB_NAME"),
])
def test_the_dead_constants_are_gone(path, name):
    assert name not in _assigned_at_top(path)


def test_live_open_targets_has_no_unused_local():
    function = next(n for n in ast.walk(_tree("scripts/build_pages.py"))
                    if isinstance(n, ast.FunctionDef) and n.name == "live_open_targets")
    stored = {n.id for n in ast.walk(function) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    loaded = {n.id for n in ast.walk(function) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    assert stored <= loaded


def test_the_page_modules_still_import():
    import moonlight.disease_index, moonlight.disease_page  # noqa: F401
    import build_ot_copy, build_sitemap, publish_trials  # noqa: F401


# 2
def test_the_build_has_no_approved_tab():
    assert "approved_tab" not in (ROOT / "scripts" / "build_pages.py").read_text(encoding="utf-8")
    assert "approved_tab" not in build_pages.SCHEMA
    counts = build_pages.counts_of({"approved": [], "narrower": [], "wider_group": []})
    assert "approved_tab" not in counts
    assert "approved_main" in counts and "trials_tab" in counts


def test_the_schema_matches_the_insert():
    insert = re.search(r'"insert into page values \(([?,]+)\)"',
                       (ROOT / "scripts" / "build_pages.py").read_text(encoding="utf-8")).group(1)
    lite = sqlite3.connect(":memory:")
    lite.executescript(build_pages.SCHEMA)
    assert len(lite.execute("select * from page").description) == insert.count("?")


# 3
def test_corrections_links_use_teal_text():
    style = corrections_page._STYLE
    assert re.search(r"(^|\n)a\{color:var\(--teal-text\)", style)
    index = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    day = re.search(r"--teal-text:(#[0-9A-Fa-f]{6})", index).group(1)
    assert f"--teal-text:{day}" in style


def test_corrections_night_rules_are_index_htmls_own():
    index = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    block = re.search(r"<!-- night:start -->(.*?)<!-- night:end -->", index, re.S).group(1)
    page = corrections_page.page_html()
    assert block.strip() in page
    assert not hasattr(corrections_page, "_NIGHT")
    # no hand-copied night colours left in the module
    assert "#79C7C2" not in (ROOT / "moonlight" / "corrections_page.py").read_text(encoding="utf-8")


def test_corrections_night_sheet_is_the_one_element_with_that_id():
    page = corrections_page.page_html()
    assert page.count('id="night"') == 1


# 4
ATC_OLD = "https://www.whocc.no/atc_ddd_index/?code=L01EK02"
ATC_NEW = "https://atcddd.fhi.no/atc_ddd_index/?code=L01EK02"


def test_the_who_link_helper_keeps_path_and_query():
    assert fetch.straight_link(ATC_OLD) == ATC_NEW
    assert fetch.straight_link("https://www.whocc.no/atc_ddd_index/?code=A10BX08&showdescription=no") == \
        "https://atcddd.fhi.no/atc_ddd_index/?code=A10BX08&showdescription=no"
    assert fetch.straight_link("https://whocc.no/atc_ddd_index/?code=A10BX08") == \
        "https://atcddd.fhi.no/atc_ddd_index/?code=A10BX08"
    for other in ("https://clinicaltrials.gov/study/NCT00500656",
                  "https://ttd.idrblab.cn/data/drug/details/D0V9WF",
                  "https://www.whocc.no.evil.example/atc_ddd_index/?code=L01EK02",
                  "https://example.org/?next=https://www.whocc.no/atc_ddd_index/", "", None):
        assert fetch.straight_link(other) == other


def test_a_who_link_from_open_targets_reaches_the_card_straight():
    from moonlight.records import Disease
    answer = {"data": {"disease": {"drugAndClinicalCandidates": {"rows": [{
        "maxClinicalStage": "APPROVAL",
        "clinicalReports": [{"url": ATC_OLD, "source": "ATC", "clinicalStage": "APPROVAL"}],
        "drug": {"id": "CHEMBL_X", "name": "MADEUPINE", "maximumClinicalStage": "APPROVAL",
                 "drugWarnings": [], "parentMolecule": None, "childMolecules": []}}]}}}}
    with patch("moonlight.fetch._post_json", return_value=answer):
        listed = fetch.fetch_approved(Disease("MADE_UP", "d"))
    assert [list(entry.sources) for entry in listed] == [[ATC_NEW]]


def test_the_reader_of_report_links_uses_it():
    text = (ROOT / "moonlight" / "fetch.py").read_text(encoding="utf-8")
    assert text.count('url = straight_link(report["url"])') == 2
    assert 'url = report["url"]' not in text


# 5
def test_favicon_answers_204_with_no_body():
    answer = TestClient(api.app).get("/favicon.ico")
    assert answer.status_code == 204
    assert answer.content == b""


def test_favicon_is_not_in_the_api_list():
    assert "/favicon.ico" not in api.app.openapi()["paths"]


# 6
CLAUDE = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")


def test_claude_md_names_every_module():
    modules = sorted(p.stem for p in (ROOT / "moonlight").glob("*.py") if p.stem != "__init__")
    missing = [m for m in modules if f"{m}.py" not in CLAUDE]
    assert not missing, missing


def test_claude_md_names_the_hosts_and_the_built_register():
    for host in ("api.platform.opentargets.org", "ftp.ebi.ac.uk", "clinicaltrials.gov",
                 "storage.googleapis.com", "Firestore", "cloud.umami.is"):
        assert host in CLAUDE, host
    assert "approved, not built yet" not in CLAUDE
    assert "trials.sqlite" in CLAUDE and "pages.sqlite" in CLAUDE


def test_claude_md_approved_order_note():
    assert "Newest approval first, with A to Z as a choice (ticket 3.22)" in CLAUDE
    assert "in A to Z order. Never ranked" not in CLAUDE
    assert "Never ranked" in CLAUDE


def test_claude_md_keeps_the_safety_text_exactly():
    assert ("For learning and research exploration, not medical advice.\n  Never start, stop or change any "
            "medicine without a doctor.") in CLAUDE
