"""Ticket CL3. Tests you can trust (AUD1 1.5, 3.1-3.5, 3b).

Each test here watches one of the seven changes. Saved files only, no network.
"""

import json
import pathlib
import re

import pytest

from moonlight import fetch

ROOT = pathlib.Path(__file__).resolve().parent.parent
TESTS = ROOT / "tests"
WORKFLOW = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")


def source(name):
    return (TESTS / name).read_text(encoding="utf-8")


# 1. tests.yml also runs on push to main
def test_1_the_suite_also_runs_on_push_to_main():
    on_block = WORKFLOW.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
    assert re.search(r"(?m)^  push:\n    branches: \[main\]$", on_block)
    assert "  pull_request:" in on_block and "  workflow_dispatch:" in on_block


def test_1_the_what_changed_step_still_works_on_a_push():
    # On a push HEAD is main itself (no merge commit), so the PR-only diff must not run there.
    assert re.search(r"GITHUB_EVENT_NAME\" = push", WORKFLOW)


# 2. the parallel tests wait for each other, they do not sleep
def test_2_the_parallel_tests_use_a_barrier_not_sleeps():
    text = source("test_engine.py")
    assert "threading.Barrier" in text and "timeout=5" in text
    assert "time.sleep" not in text


# 3. fetch's remembered version is reset for every test
def test_3_leak_part_one_a_test_leaves_a_version_behind():
    fetch._version = "99.99"
    fetch._version_read_at = fetch.time.monotonic()
    assert fetch.remembered_version() == "99.99"


def test_3_leak_part_two_the_next_test_does_not_see_it():
    assert fetch.remembered_version() is None


# 4. no test reads git history
def test_4_the_old_limits_come_from_a_saved_fixture():
    assert "subprocess" not in source("test_source_links_2_60.py")
    assert "git\", \"show\"" not in source("test_source_links_2_60.py")
    saved = ROOT / "fixtures" / "limits" / "limits_c5cb017.json"
    assert isinstance(json.loads(saved.read_text(encoding="utf-8")), list)


# 5. the workflow installs axe-core
def test_5_the_workflow_installs_axe_core():
    assert re.search(r"npm install -g [^\n]*axe-core", WORKFLOW)


def test_5_the_workflow_checks_axe_can_be_found():
    assert "require.resolve('axe-core/axe.min.js')" in WORKFLOW


# 6. the vonoprazan test asserts the new state, no skip
def test_6_the_japan_test_does_not_skip():
    assert "pytest.skip" not in source("test_first_approved_japan_2_69.py").split(
        "def test_vonoprazan_keeps_2023", 1)[-1].split("# ---- 5.", 1)[0]


# 7. every front-page fixture checks the status first
@pytest.mark.parametrize("name", ["test_design_pass.py", "test_guide_and_front_page.py", "test_umami.py",
                                  "test_condensed_guide.py", "test_small_words.py"])
def test_7_the_front_page_fixture_checks_status_200(name):
    text = source(name)
    for match in re.finditer(r'\n( *)return (?:TestClient\(api\.app\)|client)\.get\("/"\)\.text', text):
        raise AssertionError(f"{name}: returns the text without checking the status")
    assert "status_code == 200" in text
