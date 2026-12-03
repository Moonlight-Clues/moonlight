"""Ticket G5. scripts/smoke_live.py: a read-only live smoke check.

Tested with saved answers (fixtures/smoke_live_g5/). http_get and the sleep
are replaced; a guard fails the test if a real request is attempted.
"""

import importlib.util
import json
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "fixtures" / "smoke_live_g5"
BASE = "https://example.test"

spec = importlib.util.spec_from_file_location("smoke_live", ROOT / "scripts" / "smoke_live.py")
sl = importlib.util.module_from_spec(spec)
sys.modules["smoke_live"] = sl
spec.loader.exec_module(sl)


def saved(name):
    return json.loads((SAVED / name).read_text(encoding="utf-8"))


class FakeSite:
    """Answers by path; records every (method-less) GET url."""

    def __init__(self, version=None, clues=None, status=None, errors=()):
        self.version = saved("version.json") if version is None else version
        self.clues = clues  # disease_id -> dict; default: PAH answer for all
        self.status = status or {}  # disease_id -> status code
        self.errors = set(errors)
        self.urls = []

    def get(self, url, timeout=0):
        self.urls.append(url)
        if url.endswith("/api/version"):
            return 200, json.dumps(self.version)
        disease_id = url.split("disease_id=")[1]
        if disease_id in self.errors:
            import requests
            raise requests.ConnectionError("down")
        code = self.status.get(disease_id, 200)
        if code != 200:
            return code, "{}"
        answer = (self.clues or {}).get(disease_id) or saved("clues_pah.json")
        if disease_id == "MONDO_0017148" and disease_id not in (self.clues or {}):
            # as live: nothing on the main list, the medicines in the wider-group box
            answer = {**answer, "approved": [], "wider_group": [{"id": "CHEMBL1", "name": "x"}]}
        if disease_id == "MONDO_0010383" and disease_id not in (self.clues or {}):
            # as live after D2-E: no approved medicine at all (hereditary disease is too broad)
            answer = {**answer, "approved": [], "wider_group": []}
        return 200, json.dumps(answer)


@pytest.fixture
def site(monkeypatch):
    fake = FakeSite()
    monkeypatch.setattr(sl, "http_get", fake.get)
    monkeypatch.setattr(sl, "_sleep", lambda seconds: None)
    return fake


def test_twelve_diseases_are_listed():
    labels = [label for label, _ in sl.DISEASES]
    assert labels == ["PAH", "rheumatoid arthritis", "C3 glomerulopathy", "fragile X",
                      "heritable PAH", "type 2 diabetes", "asthma", "epilepsy",
                      "Parkinson disease", "CML", "AML", "Cushing syndrome"]
    assert all(re.fullmatch(r"MONDO_\d{7}", disease_id) for _, disease_id in sl.DISEASES)
    assert len({disease_id for _, disease_id in sl.DISEASES}) == 12


def test_all_pass_prints_version_twelve_lines_and_summary(site):
    ok, lines = sl.smoke(BASE, pause=0)
    assert ok
    assert len(lines) == 14  # version + 12 diseases + summary
    assert lines[0].startswith("version: ok")
    assert "66827e45d38b" in lines[0] and "moonlight-00192-xbz" in lines[0] and "26.09" in lines[0]
    assert lines[-1].startswith("PASS")
    first = lines[1]
    assert first.startswith("PAH") and "release 26.09" in first
    assert "trials panel recruiting" in first and "countries 3" in first
    assert re.search(r"\d+\.\ds$", first)  # the time taken


def test_only_get_requests_to_the_base_address(site):
    sl.smoke(BASE + "/", pause=0)  # a trailing slash is tolerated
    assert len(site.urls) == 13
    assert all(url.startswith(BASE + "/api/") and "//api" not in url for url in site.urls)


WIDER_ROW = [{"id": "CHEMBL1", "name": "x"}]
FRAGILE_X, HERITABLE_PAH = "MONDO_0010383", "MONDO_0017148"


def _with(**changes):
    return {**saved("clues_pah.json"), **changes}


def test_wider_group_alone_counts_as_approved_filled(site):
    site.clues = {"MONDO_0005148": _with(approved=[], wider_group=WIDER_ROW)}
    ok, lines = sl.smoke(BASE, pause=0)
    assert ok and lines[-1].startswith("PASS")
    assert "wider group 1" in lines[6]


def test_main_list_alone_counts_as_approved_filled(site):
    ok, lines = sl.smoke(BASE, pause=0)  # the ten others: a main list, no wider-group box
    assert ok and "wider group 0" in lines[1]


def test_both_empty_fails(site):
    site.clues = {"MONDO_0005148": _with(approved=[], wider_group=[])}
    ok, lines = sl.smoke(BASE, pause=0)
    assert not ok and "Approved empty" in lines[6]


@pytest.mark.parametrize("disease_id,index", [(HERITABLE_PAH, 5)])
def test_expected_shape_main_gets_a_row_fails(site, disease_id, index):
    site.clues = {disease_id: _with(wider_group=WIDER_ROW)}  # main list now has a row
    ok, lines = sl.smoke(BASE, pause=0)
    assert not ok
    assert "FAIL" in lines[index] and "expected main list empty" in lines[index]


@pytest.mark.parametrize("disease_id,index", [(HERITABLE_PAH, 5)])
def test_expected_shape_wider_group_emptied_fails(site, disease_id, index):
    site.clues = {disease_id: _with(approved=[], wider_group=[])}
    ok, lines = sl.smoke(BASE, pause=0)
    assert not ok
    assert "FAIL" in lines[index] and "wider-group box empty" in lines[index]


@pytest.mark.parametrize("changes", [{"wider_group": WIDER_ROW}, {"approved": saved("clues_pah.json")["approved"]}])
def test_fragile_x_expects_no_approved_medicine(site, changes):
    site.clues = {FRAGILE_X: _with(**{"approved": [], "wider_group": [], **changes})}
    ok, lines = sl.smoke(BASE, pause=0)
    assert not ok
    assert "FAIL" in lines[4] and "expected Approved empty" in lines[4]


def test_fragile_x_with_no_approved_medicine_passes(site):
    ok, lines = sl.smoke(BASE, pause=0)
    assert ok and "ok" in lines[4] and "Approved 0 (wider group 0)" in lines[4]


def test_expected_shape_does_not_apply_to_other_diseases(site):
    site.clues = {"MONDO_0008383": _with(wider_group=WIDER_ROW)}  # main AND wider: fine
    ok, _ = sl.smoke(BASE, pause=0)
    assert ok


def test_empty_approved_fails(site):
    empty = {**saved("clues_pah.json"), "approved": []}
    site.clues = {"MONDO_0005148": empty}
    ok, lines = sl.smoke(BASE, pause=0)
    assert not ok
    assert "FAIL" in lines[6] and "Approved empty" in lines[6]
    assert lines[-1].startswith("FAIL") and "1 of 13" in lines[-1]


def test_empty_in_trials_fails(site):
    empty = {**saved("clues_pah.json"), "being_studied": []}
    site.clues = {"MONDO_0004979": empty}
    ok, lines = sl.smoke(BASE, pause=0)
    assert not ok and "In trials empty" in lines[7]


def test_missing_panel_is_shown_not_failed(site):
    site.clues = {"MONDO_0008383": {**saved("clues_pah.json"), "recruiting": None}}
    ok, lines = sl.smoke(BASE, pause=0)
    assert ok and "trials panel none" in lines[2]


def test_http_error_and_no_answer_fail(site):
    site.status = {"MONDO_0005027": 500}
    site.errors = {"MONDO_0011996"}
    ok, lines = sl.smoke(BASE, pause=0)
    assert not ok
    assert "FAIL HTTP 500" in lines[8]
    assert "FAIL no answer (ConnectionError)" in lines[10]
    assert "2 of 13" in lines[-1]


def test_version_missing_release_fails(monkeypatch, site):
    site.version = {"fingerprint": "abc", "revision": "r1", "release": None}
    ok, lines = sl.smoke(BASE, pause=0)
    assert not ok and lines[0].startswith("version: FAIL missing release")


def test_main_exit_codes(monkeypatch, site, capsys):
    monkeypatch.setattr(sys, "argv", ["smoke_live.py"])
    assert sl.main(["--base-url", BASE, "--pause", "0"]) == 0
    site.status = {"MONDO_0015924": 404}
    assert sl.main(["--base-url", BASE, "--pause", "0"]) == 1
    assert sl.main(["--base-url", " "]) == 2
    assert "PASS" in capsys.readouterr().out


def test_default_base_url_and_read_only_source():
    assert sl.DEFAULT_BASE_URL == "https://moonlightclues.com"
    source = (ROOT / "scripts" / "smoke_live.py").read_text(encoding="utf-8")
    assert not re.search(r"requests\.(post|put|patch|delete)|\.post\(|method=", source)
    assert source.count("requests.get(") == 1  # the network is touched in one place


def test_workflow_is_manual_read_only_and_has_base_url_input():
    text = (ROOT / ".github" / "workflows" / "smoke-live.yml").read_text(encoding="utf-8")
    assert re.search(r"^on:\n  workflow_dispatch:\n    inputs:\n      base_url:", text, re.M)
    assert not re.search(r"^  (push|pull_request|schedule):", text, re.M)
    assert re.search(r"^permissions:\n  contents: read\n", text, re.M)
    assert "inputs.base_url" in text and "scripts/smoke_live.py" in text
