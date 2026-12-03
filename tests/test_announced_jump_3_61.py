"""Ticket 3.61, Kashish's decision A (3 Dec 2026): a one-time announced jump.

The first trials file built with the register's condition names holds many
more studies than the last one, so the studies (2%) and recruiting (10%)
gates would stop it. Not a gate change: a run by hand of refresh trials can
announce the jump with two inputs, expected_studies and expected_recruiting.
When both are given, those two gates compare the new file with the announced
numbers (same 2% and 10%) instead of the previous file. Every other gate is
the same. The summary line and latest.json say "announced jump: ...".
A scheduled run never passes the inputs, so it behaves exactly as before.

No network and no gcloud.
"""

import importlib.util
import json
import pathlib
import re
import sqlite3
from unittest import mock

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO_FILE = ROOT / "tests" / "fixtures" / "trials_2026-11-30.sqlite"
WORKFLOW = ROOT / ".github" / "workflows" / "refresh-trials.yml"


def _load():
    spec = importlib.util.spec_from_file_location("publish_trials",
                                                  ROOT / "scripts" / "publish_trials.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pub = _load()

NEW = {"run_date": "2026-12-07", "studies": 173421, "recruiting": 25888, "by_invitation": 1399,
       "requested": 182847, "not_found": 0}
OLD = {"run_date": "2026-11-30", "studies": 161149, "recruiting": 14518, "by_invitation": 497}
JUMP = {"studies": 173421, "recruiting": 25888}


def _gates(new=None, expected=None, **more):
    args = dict(build_exit=0, size=10, opens=True, today="2026-12-07")
    args.update(more)
    return pub.gates({**NEW, **(new or {})}, dict(OLD), args["build_exit"], args["size"],
                     args["opens"], args["today"], "test", expected=expected)


def _failed(**kw):
    return [name for name, ok, _ in _gates(**kw) if not ok]


# ------------------------------------------------------------ the gates alone

def test_without_an_announced_jump_the_wider_file_fails_studies_and_recruiting():
    assert _failed() == ["studies", "recruiting"]
    assert _failed(expected=None) == ["studies", "recruiting"]


def test_a_matching_announced_jump_passes():
    assert _failed(expected=JUMP) == []


@pytest.mark.parametrize("expected, gate", [
    ({"studies": 160000, "recruiting": 25888}, "studies"),     # wrong studies number
    ({"studies": 173421, "recruiting": 14518}, "recruiting"),  # wrong recruiting number
])
def test_a_wrong_announced_number_fails_its_gate(expected, gate):
    assert _failed(expected=expected) == [gate]


def test_the_announced_numbers_use_the_same_limits():
    assert _failed(new={"studies": int(173421 * 1.02)}, expected=JUMP) == []
    assert _failed(new={"studies": int(173421 * 1.021) + 1}, expected=JUMP) == ["studies"]
    assert _failed(new={"recruiting": int(25888 * 0.9) + 1}, expected=JUMP) == []
    assert _failed(new={"recruiting": int(25888 * 0.89)}, expected=JUMP) == ["recruiting"]


def test_the_gate_text_says_the_jump_was_announced():
    found = {name: what for name, _, what in _gates(expected=JUMP)}
    assert "announced" in found["studies"] and "173421" in found["studies"]
    assert "announced" in found["recruiting"] and "25888" in found["recruiting"]


@pytest.mark.parametrize("change, gate", [
    ({"build_exit": 3}, "build"),
    ({"size": pub.build_trials.MAX_BYTES + 1}, "build"),
    ({"opens": False}, "opens"),
    ({"new": {"by_invitation": 0}}, "by_invitation"),
    ({"new": {"not_found": 1829}}, "not_found"),
    ({"today": "2026-12-08"}, "run_date"),
])
def test_every_other_gate_is_unchanged_by_an_announced_jump(change, gate):
    assert _failed(expected=JUMP, **change) == [gate]


def test_the_previous_gate_still_needs_the_previous_manifest():
    found = pub.gates(dict(NEW), None, 0, 10, True, "2026-12-07", "could not read", expected=JUMP)
    failed = [name for name, ok, _ in found if not ok]
    assert "previous" in failed


# ------------------------------------------------------------ check() and CLI

@pytest.fixture(scope="module")
def repo_run_date():
    con = sqlite3.connect(f"file:{REPO_FILE}?mode=ro", uri=True)
    try:
        return con.execute("SELECT run_date FROM meta").fetchone()[0]
    finally:
        con.close()


@pytest.fixture(scope="module")
def small_file(tmp_path_factory):
    """The repo file's meta row and its newest 3,000 studies, as in the R7a tests."""
    out = tmp_path_factory.mktemp("small") / "trials.sqlite"
    con = sqlite3.connect(out.resolve().as_uri(), uri=True)
    con.execute(f"ATTACH DATABASE '{REPO_FILE.resolve().as_uri()}?mode=ro' AS old")
    for table in ("meta", "studies", "study_diseases"):
        sql = con.execute("SELECT sql FROM old.sqlite_master WHERE name = ?", (table,)).fetchone()[0]
        con.execute(sql)
    con.execute("INSERT INTO meta SELECT * FROM old.meta")
    con.execute("INSERT INTO studies SELECT * FROM old.studies ORDER BY nct_id DESC LIMIT 3000")
    con.commit()
    con.execute("DETACH DATABASE old")
    con.close()
    return out


def _no_network(url):
    raise AssertionError(f"network used: {url}")


def test_check_with_a_matching_jump_passes_and_records_it(small_file, repo_run_date, tmp_path):
    own = pub.file_counts(small_file)
    latest = tmp_path / "latest.json"
    with mock.patch.object(pub, "http_get", _no_network):
        # The previous file (the whole repo file) has 161,149 studies; this one 3,000.
        passed, line, _ = pub.check(small_file, 0, repo_run_date, previous_file=REPO_FILE,
                                    latest_out=latest, log=lambda text: None,
                                    expected_studies=own["studies"],
                                    expected_recruiting=own["recruiting"])
    assert passed, line
    note = f"announced jump: expected_studies={own['studies']}, expected_recruiting={own['recruiting']}"
    assert note in line
    assert json.loads(latest.read_text())["announced_jump"] == note


def test_check_with_a_wrong_jump_fails_and_writes_no_latest(small_file, repo_run_date, tmp_path):
    own = pub.file_counts(small_file)
    latest = tmp_path / "latest.json"
    passed, line, found = pub.check(small_file, 0, repo_run_date, previous_file=REPO_FILE,
                                    latest_out=latest, log=lambda text: None,
                                    expected_studies=own["studies"] * 2,
                                    expected_recruiting=own["recruiting"])
    assert not passed
    assert [n for n, ok, _ in found if not ok] == ["studies"]
    assert "announced jump" in line
    assert not latest.exists()


def test_check_without_a_jump_is_as_before(small_file, repo_run_date, tmp_path):
    latest = tmp_path / "latest.json"
    passed, line, _ = pub.check(small_file, 0, repo_run_date, previous_file=small_file,
                                latest_out=latest, log=lambda text: None)
    assert passed
    assert "announced" not in line
    assert "announced_jump" not in json.loads(latest.read_text())


@pytest.mark.parametrize("studies, recruiting", [("", ""), (None, None)])
def test_cli_empty_inputs_are_no_jump(small_file, repo_run_date, tmp_path, studies, recruiting):
    args = ["check", "--file", str(small_file), "--build-exit", "0", "--today", repo_run_date,
            "--previous-file", str(REPO_FILE), "--summary-out", str(tmp_path / "s.txt")]
    if studies is not None:
        args += ["--expected-studies", studies, "--expected-recruiting", recruiting]
    # 3,000 studies against 161,149: without a jump the studies gate fails.
    assert pub.main(args) == 1
    assert "announced" not in (tmp_path / "s.txt").read_text()


def test_cli_both_numbers_announce_the_jump(small_file, repo_run_date, tmp_path):
    own = pub.file_counts(small_file)
    summary = tmp_path / "s.txt"
    assert pub.main(["check", "--file", str(small_file), "--build-exit", "0",
                     "--today", repo_run_date, "--previous-file", str(REPO_FILE),
                     "--expected-studies", str(own["studies"]),
                     "--expected-recruiting", str(own["recruiting"]),
                     "--summary-out", str(summary)]) == 0
    assert (f"announced jump: expected_studies={own['studies']}, "
            f"expected_recruiting={own['recruiting']}") in summary.read_text()


@pytest.mark.parametrize("pair", [("100", ""), ("", "100"), ("lots", "100"), ("100", "-1")])
def test_cli_one_number_or_a_bad_number_stops_before_any_gate(small_file, repo_run_date, pair):
    with pytest.raises(SystemExit) as stopped:
        pub.main(["check", "--file", str(small_file), "--build-exit", "0",
                  "--today", repo_run_date, "--previous-file", str(REPO_FILE),
                  "--expected-studies", pair[0], "--expected-recruiting", pair[1]])
    assert stopped.value.code == 2


# ------------------------------------------------------------------ workflow

def test_the_workflow_has_the_two_inputs_empty_by_default():
    text = WORKFLOW.read_text()
    for name in ("expected_studies", "expected_recruiting"):
        found = re.search(rf"\n      {name}:\n((?:        .*\n)+)", text)
        assert found, name
        assert 'default: ""' in found.group(1), name
        assert "type: string" in found.group(1), name


def test_a_scheduled_run_never_passes_the_inputs():
    text = WORKFLOW.read_text()
    assert ("EXPECTED_STUDIES: ${{ github.event_name == 'workflow_dispatch' "
            "&& inputs.expected_studies || '' }}") in text
    assert ("EXPECTED_RECRUITING: ${{ github.event_name == 'workflow_dispatch' "
            "&& inputs.expected_recruiting || '' }}") in text
    check = text[text.index("publish_trials.py check"):]
    check = check[:check.index("- name:")]
    assert '--expected-studies "$EXPECTED_STUDIES"' in check
    assert '--expected-recruiting "$EXPECTED_RECRUITING"' in check
