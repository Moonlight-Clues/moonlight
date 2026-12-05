"""Ticket FLAKE1. Two version tests failed only in a full run (assert '26.09' is None):
tests/test_search_basics_3_50.py::test_api_version_release_is_null_when_not_known_and_asks_nobody and
tests/test_version_3_21.py::test_the_route_answers_with_the_values_set_at_import.

Cause: tests/test_fold1.py::test_enoxaparin_stays_in_trials_for_dic_and_is_no_new_clue starts the
page build's app with P4.start_app(copy). That writes os.environ["MOONLIGHT_OT_FILE"] itself, and the
test has no MonkeyPatch to undo it. The variable kept naming that test's cut.sqlite, so the next
file that asked for Moonlight's Open Targets copy opened it, and /api/version said release "26.09"
even when nothing was remembered.

conftest.py now puts the variable (and the opened copy) back before and after every test FILE.
This test runs the leaking test, then the two version tests, in a child pytest, which is what a
full run does. It failed before the conftest change and passes after it.
"""

import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

THE_LEAKING_TEST = ("tests/test_fold1.py::"
                    "test_enoxaparin_stays_in_trials_for_dic_and_is_no_new_clue")
THE_TWO_VERSION_TESTS = (
    "tests/test_search_basics_3_50.py::test_api_version_release_is_null_when_not_known_and_asks_nobody",
    "tests/test_version_3_21.py::test_the_route_answers_with_the_values_set_at_import",
)


def test_the_leaking_test_then_the_two_version_tests_all_pass():
    env = {key: value for key, value in os.environ.items() if key != "MOONLIGHT_OT_FILE"}
    ran = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-p", "no:randomly", "-q",
         THE_LEAKING_TEST, *THE_TWO_VERSION_TESTS],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
    assert ran.returncode == 0, ran.stdout[-3000:] + ran.stderr[-1000:]
    assert "3 passed" in ran.stdout, ran.stdout[-1000:]
