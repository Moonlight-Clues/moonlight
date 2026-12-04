"""Ticket CL3b. One test file must not change what the next one sees.

test_umami's browser fixture starts the real app. The app's start-up (the
lifespan in api.py) opens the disease-search file (api._search), the pages
file, the disease index and builds the corrections page; its shutdown only
closes the trials file. Those four stayed set for every later test file, so
test_broad_groups' put-back page for MONDO_0009061 saw a search file, asked
Open Targets live for a medicine and failed ("a question the saved answers
never heard"). tests/conftest.py now puts them back before and after every
test file.

Saved answers only, no network.
"""

import pathlib
import subprocess
import sys

from moonlight import api

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_BEHIND = ("_trials", "_search", "_pages", "_index", "_corrections_page")


def test_running_test_umami_then_test_broad_groups_passes_in_that_order():
    run = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "tests/test_umami.py", "tests/test_broad_groups.py"],
        cwd=ROOT, capture_output=True, text=True, timeout=900)
    assert run.returncode == 0, run.stdout[-3000:]
    assert "passed" in run.stdout and "failed" not in run.stdout


def test_the_app_state_a_start_up_sets_is_empty_when_a_test_file_starts():
    assert {name: getattr(api, name) for name in LEFT_BEHIND} == {name: None for name in LEFT_BEHIND}
