"""Ticket CL2 (AUD1 1.1, 1.2, 1.4). Deploys tell the truth.

scripts/check_deploy.py now also:
- asks /disease/pulmonary-arterial-hypertension (200 and the full safety line)
  and /diseases (200);
- checks that /api/version's release equals moonlight/ot_pin.json's release;
- after the page checks, reads /api/version again and fails if the build changed.
And it has a report-only mode for .github/workflows/live-vs-main.yml: does the
live build equal main's, and if not, has main's last push been more than 45
minutes ago?

Saved answers: fixtures/check_deploy_3_67/ and fixtures/check_deploy_cl2/ (the
latter saved from the live site on 4 Dec 2026). No test touches the network.
"""

import datetime
import importlib.util
import json
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "check_deploy.py"
OLD = ROOT / "fixtures" / "check_deploy_3_67"
NEW = ROOT / "fixtures" / "check_deploy_cl2"
SITE = "https://example.test"
FP = "0123456789ab"
OTHER = "ffffffffffff"
RELEASE = json.loads((ROOT / "moonlight" / "ot_pin.json").read_text(encoding="utf-8"))["release"]
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")

spec = importlib.util.spec_from_file_location("check_deploy_cl2", SCRIPT)
cd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cd)


def text(folder, name):
    return (folder / name).read_text(encoding="utf-8")


def version_body(fingerprint=FP, release=RELEASE):
    body = {"fingerprint": fingerprint, "revision": "r1", "paper_url": "x"}
    if release is not ...:
        body["release"] = release
    return json.dumps(body)


class FakeSite:
    def __init__(self, versions, overrides=None):
        self.now = 0.0
        self.requests = []
        self.versions = list(versions)
        self.overrides = overrides or {}

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds

    def get(self, url, timeout=30):
        self.requests.append((self.now, url))
        base = url[len(SITE):].split("?")[0]
        if base in self.overrides:
            answer = self.overrides[base]
            if isinstance(answer, Exception):
                raise answer
            return answer
        if base == "/api/version":
            body = self.versions.pop(0) if len(self.versions) > 1 else self.versions[0]
            if body is None:
                raise OSError("connection refused")
            return 200, body
        pages = {"/": (OLD, "home.html"), "/robots.txt": (OLD, "robots.txt"),
                 "/api/search": (OLD, "search_dcmp.json"), "/api/clues": (OLD, "clues_pah.json"),
                 "/corrections": (OLD, "corrections.html"),
                 "/disease/pulmonary-arterial-hypertension": (NEW, "disease_pah.html"),
                 "/diseases": (NEW, "diseases.html")}
        if base in pages:
            return 200, text(*pages[base])
        raise AssertionError("unexpected " + url)


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("a test tried to use the network")
    monkeypatch.setattr(cd.requests, "get", refuse)


@pytest.fixture
def run(monkeypatch):
    def go(site, **kw):
        monkeypatch.setattr(cd, "http_get", site.get)
        monkeypatch.setattr(cd, "_clock", site.clock)
        monkeypatch.setattr(cd, "_sleep", site.sleep)
        return cd.check_deploy(SITE, FP, **kw)
    return go


ALL_CHECKS = ["home page", "robots.txt", "DCMP search", "PAH clues", "corrections page",
              "PAH disease page", "disease index", "data release", "build unchanged"]


def failing(result):
    return [name for name, ok, _ in result.checks if not ok]


def test_the_saved_live_pages_hold_what_is_checked():
    assert SAFETY in text(NEW, "disease_pah.html")
    version = json.loads(text(NEW, "version.json"))
    assert {"fingerprint", "revision", "release"} <= set(version)  # the real field names
    assert cd.SAFETY_LINE == SAFETY


def test_all_nine_checks_pass_and_the_version_is_read_again_last(run):
    site = FakeSite([version_body()])
    result = run(site)
    assert result.ok, result.summary
    assert [name for name, _, _ in result.checks] == ALL_CHECKS
    paths = [url[len(SITE):].split("?")[0] for _, url in site.requests]
    assert paths == ["/api/version", "/", "/robots.txt", "/api/search", "/api/clues", "/corrections",
                     "/disease/pulmonary-arterial-hypertension", "/diseases", "/api/version"]
    assert result.summary.startswith("PASS") and "9 checks" in result.summary


def test_the_second_version_read_is_a_fresh_address(run):
    site = FakeSite([version_body()])
    run(site)
    reads = [u for _, u in site.requests if "/api/version" in u]
    assert len(reads) == 2 and reads[0] != reads[1]


def test_a_build_that_changes_during_the_checks_fails(run):
    site = FakeSite([version_body(), version_body(OTHER)])
    result = run(site)
    assert not result.ok
    assert failing(result) == ["build unchanged"]
    why = dict((n, w) for n, _, w in result.checks)["build unchanged"]
    assert FP in why and OTHER in why
    assert result.summary.startswith("FAIL") and "build unchanged" in result.summary


def test_no_answer_on_the_second_read_fails_too(run):
    site = FakeSite([version_body(), None])
    result = run(site)
    assert failing(result) == ["build unchanged"]


def test_the_rate_limit_holds_for_all_eleven_requests(run):
    site = FakeSite([version_body(OTHER), version_body()])
    run(site)
    times = [t for t, _ in site.requests]
    assert len(times) == 2 + 7 + 1
    assert all(b - a >= 10 for a, b in zip(times, times[1:]))


@pytest.mark.parametrize("path, answer, name", [
    ("/disease/pulmonary-arterial-hypertension", (404, "not found"), "PAH disease page"),
    ("/disease/pulmonary-arterial-hypertension", (500, "boom"), "PAH disease page"),
    # only the first words of the line: not enough
    ("/disease/pulmonary-arterial-hypertension",
     (200, "<html>For learning and research exploration, not medical advice.</html>"), "PAH disease page"),
    ("/disease/pulmonary-arterial-hypertension", OSError("reset"), "PAH disease page"),
    ("/diseases", (500, "boom"), "disease index"),
    ("/diseases", (404, "nope"), "disease index"),
])
def test_each_new_page_fails_on_its_own(run, path, answer, name):
    site = FakeSite([version_body()], overrides={path: answer})
    result = run(site)
    assert failing(result) == [name]
    assert len(result.checks) == 9


def test_a_redirect_is_not_a_200(run):
    # http_get follows redirects like requests does; a 301 seen here means it did not land.
    site = FakeSite([version_body()], overrides={"/diseases": (301, "")})
    assert failing(run(site)) == ["disease index"]


@pytest.mark.parametrize("release", ["25.12", None, ...])
def test_a_release_that_is_not_the_pin_fails(run, release):
    site = FakeSite([version_body(release=release)])
    result = run(site)
    assert failing(result) == ["data release"]
    why = dict((n, w) for n, _, w in result.checks)["data release"]
    assert RELEASE in why


def test_the_expected_release_is_read_from_ot_pin():
    assert cd.expected_release() == RELEASE


# ---- live vs main (report only) ----

PUSHED = datetime.datetime(2026, 12, 4, 9, 18, 16, tzinfo=datetime.timezone.utc)


def minutes_after(minutes):
    return PUSHED + datetime.timedelta(minutes=minutes)


@pytest.fixture
def compare(monkeypatch):
    def go(site, minutes):
        monkeypatch.setattr(cd, "http_get", site.get)
        monkeypatch.setattr(cd, "_clock", site.clock)
        monkeypatch.setattr(cd, "_sleep", site.sleep)
        return cd.live_vs_main(SITE, FP, PUSHED, minutes_after(minutes))
    return go


def test_live_equals_main_passes(compare):
    site = FakeSite([version_body()])
    result = compare(site, 300)
    assert result.ok and result.summary.startswith("PASS") and FP in result.summary
    assert [u[len(SITE):].split("?")[0] for _, u in site.requests] == ["/api/version"]


@pytest.mark.parametrize("minutes", [0, 30, 45])
def test_a_difference_within_45_minutes_of_the_push_is_still_a_pass(compare, minutes):
    result = compare(FakeSite([version_body(OTHER)]), minutes)
    assert result.ok
    assert OTHER in result.summary and FP in result.summary
    assert "deploy" in result.summary.lower()


@pytest.mark.parametrize("minutes", [46, 600])
def test_a_difference_more_than_45_minutes_after_the_push_fails(compare, minutes):
    result = compare(FakeSite([version_body(OTHER)]), minutes)
    assert not result.ok
    assert result.summary.startswith("FAIL")
    assert OTHER in result.summary and FP in result.summary and "%d minutes" % minutes in result.summary


def test_no_answer_counts_as_not_matching(compare):
    assert compare(FakeSite([None]), 10).ok
    late = compare(FakeSite([None]), 90)
    assert not late.ok and "no answer" in late.summary


def test_main_runs_live_vs_main_and_sets_the_exit_code(monkeypatch, capsys, tmp_path):
    for fingerprint, code in [(FP, 0), (OTHER, 1)]:
        site = FakeSite([version_body(fingerprint)])
        monkeypatch.setattr(cd, "http_get", site.get)
        monkeypatch.setattr(cd, "_clock", site.clock)
        monkeypatch.setattr(cd, "_sleep", site.sleep)
        monkeypatch.setattr(cd, "_utc_now", lambda: minutes_after(120))
        summary = tmp_path / ("s%d.md" % code)
        env = {"SITE_URL": SITE, "GITHUB_STEP_SUMMARY": str(summary)}
        assert cd.main(["--live-vs-main", "--pushed-at", "2026-12-04T09:18:16Z",
                        "--expected", FP], env) == code
        last = capsys.readouterr().out.strip().splitlines()[-1]
        assert last.startswith("PASS" if code == 0 else "FAIL")
        assert last in summary.read_text()


def test_live_vs_main_needs_a_readable_push_time(capsys):
    assert cd.main(["--live-vs-main", "--pushed-at", "yesterday", "--expected", FP],
                   {"SITE_URL": SITE}) == 2
    assert cd.main(["--live-vs-main", "--expected", FP], {"SITE_URL": SITE}) == 2


# ---- the workflow and the trigger note ----

WORKFLOW = ROOT / ".github" / "workflows" / "live-vs-main.yml"


def test_the_workflow_runs_hourly_and_on_demand_and_only_reads():
    text_ = WORKFLOW.read_text(encoding="utf-8")
    assert re.search(r"schedule:\s*\n\s*-\s*cron:\s*\"\d+ \* \* \* \*\"", text_)
    assert "workflow_dispatch:" in text_
    assert re.search(r"permissions:\s*\n\s*contents:\s*read\s*\n", text_)
    assert "ref: main" in text_
    assert "scripts/check_deploy.py --live-vs-main" in text_
    assert "vars.SITE_URL" in text_ and "moonlightclues.com" not in text_
    assert "activity?ref=refs/heads/main" in text_  # the time of main's last push or merge
    for word in ("gcloud", "deploy-cloudrun", "docker push", "contents: write"):
        assert word not in text_


def test_the_trigger_note_lists_the_exact_console_changes():
    note = (ROOT / "docs" / "CLOUD_BUILD_TRIGGER.md").read_text(encoding="utf-8")
    for glob in ("**/*.md", "docs/**", "tests/**", "fixtures/**"):
        assert "`%s`" % glob in note
    assert "$COMMIT_SHA" in note and "git ls-remote" in note
    assert "Shreshth" in note
