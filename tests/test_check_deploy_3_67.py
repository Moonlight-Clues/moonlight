"""Ticket 3.67. scripts/check_deploy.py: check every deploy automatically.

The script is tested with saved answers (fixtures/check_deploy_3_67/) and a
fake clock. No test touches the network: http_get, the clock and the sleep
are all replaced, and a guard fails the test if a real request is attempted.
"""

import importlib.util
import json
import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "check_deploy.py"
SAVED = ROOT / "fixtures" / "check_deploy_3_67"
SITE = "https://example.test"
FP = "0123456789ab"
PAH = "MONDO_0015924"

spec = importlib.util.spec_from_file_location("check_deploy", SCRIPT)
cd = importlib.util.module_from_spec(spec)
sys.modules["check_deploy"] = cd
spec.loader.exec_module(cd)


def saved(name):
    return (SAVED / name).read_text(encoding="utf-8")


class FakeSite:
    """Answers by path from saved files; keeps the time of every request."""

    def __init__(self, version_answers, overrides=None):
        self.now = 0.0
        self.requests = []  # (time, url)
        self.versions = list(version_answers)
        self.overrides = overrides or {}

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds

    def get(self, url, timeout=30):
        self.requests.append((self.now, url))
        path = url[len(SITE):]
        base = path.split("?")[0]
        if base in self.overrides:
            return self.overrides[base]
        if base == "/api/version":
            body = self.versions.pop(0) if len(self.versions) > 1 else self.versions[0]
            if body is None:
                raise OSError("connection refused")
            return 200, body
        if base == "/":
            return 200, saved("home.html")
        if base == "/robots.txt":
            return 200, saved("robots.txt")
        if base == "/api/search":
            return 200, saved("search_dcmp.json")
        if base == "/api/clues":
            return 200, saved("clues_pah.json")
        if base == "/corrections":
            return 200, saved("corrections.html")
        # Ticket CL2 added these two pages (saved from the live site).
        if base == "/disease/pulmonary-arterial-hypertension":
            return 200, (ROOT / "fixtures" / "check_deploy_cl2" / "disease_pah.html").read_text(encoding="utf-8")
        if base == "/diseases":
            return 200, (ROOT / "fixtures" / "check_deploy_cl2" / "diseases.html").read_text(encoding="utf-8")
        raise AssertionError("unexpected " + url)


def version_body(fingerprint=FP):
    # Ticket CL2 checks release against moonlight/ot_pin.json.
    release = json.loads((ROOT / "moonlight" / "ot_pin.json").read_text(encoding="utf-8"))["release"]
    return json.dumps({"fingerprint": fingerprint, "revision": "r1", "release": release})


@pytest.fixture
def run(monkeypatch):
    def go(site, **kw):
        monkeypatch.setattr(cd, "http_get", site.get)
        monkeypatch.setattr(cd, "_clock", site.clock)
        monkeypatch.setattr(cd, "_sleep", site.sleep)
        return cd.check_deploy(SITE, FP, **kw)
    return go


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("a test tried to use the network")
    monkeypatch.setattr(cd.requests, "get", refuse)


def test_everything_matches_and_five_checks_pass(run):
    site = FakeSite([version_body()])
    result = run(site)
    assert result.ok
    assert [name for name, ok, _ in result.checks] == [
        "home page", "robots.txt", "DCMP search", "PAH clues", "corrections page",
        "PAH disease page", "disease index", "data release", "build unchanged"]  # CL2 added four
    assert all(ok for _, ok, _ in result.checks)
    assert result.summary.startswith("PASS")
    assert FP in result.summary and "\n" not in result.summary
    paths = [url[len(SITE):].split("?")[0] for _, url in site.requests]
    assert paths == ["/api/version", "/", "/robots.txt", "/api/search", "/api/clues", "/corrections",
                     "/disease/pulmonary-arterial-hypertension", "/diseases", "/api/version"]  # CL2


def test_waits_for_the_new_build_with_a_fresh_query_each_time(run):
    site = FakeSite([version_body("ffffffffffff"), None, version_body("ffffffffffff"), version_body()])
    result = run(site)
    assert result.ok
    version_urls = [u for _, u in site.requests if "/api/version" in u]
    assert len(version_urls) == 4 + 1  # +1: CL2's final re-read of /api/version after the checks
    assert len(set(version_urls)) == 4 + 1  # a different query every time (+1: CL2's final re-read)
    assert all(re.search(r"/api/version\?\w+=", u) for u in version_urls)


def test_never_more_than_one_request_every_10_seconds(run):
    site = FakeSite([version_body("ffffffffffff")] * 3 + [version_body()])
    run(site)
    times = [t for t, _ in site.requests]
    assert len(times) == 4 + 7 + 1  # CL2: two more pages, then /api/version again
    assert all(b - a >= 10 for a, b in zip(times, times[1:]))


def test_gives_up_after_15_minutes_and_runs_no_live_checks(run):
    site = FakeSite([version_body("ffffffffffff")])
    result = run(site)
    assert not result.ok and result.checks == []
    assert 15 * 60 <= site.now <= 15 * 60 + 10
    assert result.summary.startswith("FAIL")
    assert FP in result.summary and "ffffffffffff" in result.summary
    assert all("/api/version" in u for _, u in site.requests)  # nothing else was asked


def test_gives_up_when_the_site_never_answers(run):
    site = FakeSite([None])
    result = run(site)
    assert not result.ok and "no answer" in result.summary


@pytest.mark.parametrize("path, answer, failing", [
    ("/", (200, "<html>no safety line</html>"), "home page"),
    ("/", (500, "oops"), "home page"),
    ("/robots.txt", (404, "nope"), "robots.txt"),
    ("/robots.txt", (200, "User-agent: *\n"), "robots.txt"),
    ("/api/search", (200, '{"matches": []}'), "DCMP search"),
    ("/api/search", (200, "not json"), "DCMP search"),
    ("/api/clues", (200, json.dumps({"approved": [], "being_studied": [], "new_clues": [],
                                     "recruiting": None})), "PAH clues"),
    ("/api/clues", (200, json.dumps({"approved": [], "being_studied": [],
                                     "recruiting": {"total": 1}})), "PAH clues"),
    ("/api/clues", (502, "bad gateway"), "PAH clues"),
    ("/corrections", (200, "<html>empty</html>"), "corrections page"),
])
def test_each_bad_answer_fails_its_own_check_and_the_rest_still_run(run, path, answer, failing):
    site = FakeSite([version_body()], overrides={path: answer})
    result = run(site)
    assert not result.ok
    assert [name for name, ok, _ in result.checks if not ok] == [failing]
    assert len(result.checks) == 9  # CL2
    assert result.summary.startswith("FAIL") and failing in result.summary


def test_a_request_that_raises_fails_that_check_only(run):
    class Boom(FakeSite):
        def get(self, url, timeout=30):
            if "/robots.txt" in url:
                self.requests.append((self.now, url))
                raise OSError("reset")
            return super().get(url, timeout)
    result = run(Boom([version_body()]))
    assert [n for n, ok, _ in result.checks if not ok] == ["robots.txt"]


def test_the_saved_answers_are_real_shapes():
    clues = json.loads(saved("clues_pah.json"))
    assert {"approved", "being_studied", "new_clues"} <= set(clues)
    assert isinstance(clues["recruiting"], dict)


def test_main_reads_the_site_from_the_environment_and_sets_the_exit_code(monkeypatch, capsys, tmp_path):
    site = FakeSite([version_body()])
    monkeypatch.setattr(cd, "http_get", site.get)
    monkeypatch.setattr(cd, "_clock", site.clock)
    monkeypatch.setattr(cd, "_sleep", site.sleep)
    summary = tmp_path / "summary.md"
    env = {"SITE_URL": SITE + "/", "GITHUB_STEP_SUMMARY": str(summary)}
    assert cd.main(["--expected", FP], env) == 0
    out = capsys.readouterr().out
    assert out.strip().splitlines()[-1].startswith("PASS")
    assert FP in summary.read_text()
    assert all(u.startswith(SITE + "/") or u == SITE for _, u in site.requests)  # no double slash


def test_main_fails_clearly_with_no_site_address(capsys):
    assert cd.main(["--expected", FP], {}) == 2
    assert "SITE_URL" in capsys.readouterr().err


def test_main_exit_code_is_1_on_failure(monkeypatch, capsys):
    site = FakeSite([version_body("ffffffffffff")])
    monkeypatch.setattr(cd, "http_get", site.get)
    monkeypatch.setattr(cd, "_clock", site.clock)
    monkeypatch.setattr(cd, "_sleep", site.sleep)
    assert cd.main(["--expected", FP], {"SITE_URL": SITE}) == 1


def test_the_expected_fingerprint_is_the_checkouts_own():
    from moonlight import version
    assert cd.expected_fingerprint() == version.FINGERPRINT
    assert re.fullmatch(r"[0-9a-f]{12}", cd.expected_fingerprint())


def test_the_workflow_runs_on_push_to_main_and_reads_the_variable():
    text = (ROOT / ".github" / "workflows" / "check-deploy.yml").read_text(encoding="utf-8")
    assert re.search(r"on:\s*\n\s*push:\s*\n\s*branches:\s*\[main\]", text)
    assert "vars.SITE_URL" in text
    assert "scripts/check_deploy.py" in text
    assert "timeout-minutes" in text
    assert "moonlightclues.com" not in text  # the domain switch needs no code change


def test_the_workflow_waits_35_minutes_and_its_job_outlasts_the_wait_g10():
    text = (ROOT / ".github" / "workflows" / "check-deploy.yml").read_text(encoding="utf-8")
    assert "scripts/check_deploy.py --wait 2100" in text  # 35 minutes
    assert int(re.search(r"timeout-minutes:\s*(\d+)", text).group(1)) > 35
