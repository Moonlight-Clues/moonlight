"""Ticket LIVE1 (MAIN 13). Runs the OLD suite again with the live set, for MAIN's list. Never loaded by default.

    PYTHONPATH=tests python -m pytest tests/test_*.py -p live1_plugin

It changes no test. For the whole run it does two things, before any test file is imported:

1. Every live switch is on: each on/off switch either live service sets (deploy/service.yaml and
   deploy/mcp-service.yaml, live1_site.switches), with its live value, plus DOCTOR_VIEW_ENABLED, HOME_V3_ENABLED
   and DOCTOR_ALERTS_ENABLED. A switch on only one service (DATA_JSON_ENABLED and MCP_CLIENT_NAMES_ENABLED on the
   MCP's) is on for every test, as many tests draw the site and call the MCP in one process.
   Values that are not switches (CANONICAL_HOST, PROXIES_IN_FRONT, MCP_HTTP_HOST, MOONLIGHT_FIRESTORE_CACHE) are
   left as each test sets them: a canonical host would send every test request to moonlightclues.com.
2. Every real hand list is loaded: each test carries every conftest marker that puts a list back
   (live1_site.HAND_LIST_MARKS), so conftest blanks or trims none.

LIVE1_ONLY=<names> (comma-separated switch or marker names) turns on only those, to find which one a failure
needs: LIVE1_ONLY=HOME_V3_ENABLED, or LIVE1_ONLY=corr5.

A test that sets a switch itself (monkeypatch.setenv or delenv) still gets what it set; the live value comes back
after it. A test that fails here and passes without this plugin is one MAIN's list (docs/LIVE1_OLD_TESTS.md) sorts.
"""

import os

import live1_site

ONLY = {name.strip() for name in os.environ.get("LIVE1_ONLY", "").split(",") if name.strip()}
LIVE_SWITCHES = {**live1_site.switches(live1_site.mcp()), **live1_site.switches(live1_site.website())}
if ONLY:
    LIVE_SWITCHES = {name: value for name, value in LIVE_SWITCHES.items() if name in ONLY}
MARKS = [mark for mark in live1_site.HAND_LIST_MARKS if not ONLY or mark.name in ONLY]
os.environ.update(LIVE_SWITCHES)  # at import, before conftest and the app are imported (-p plugins load first)


def pytest_report_header(config):
    return f"LIVE1: {len(LIVE_SWITCHES)} live switches on, {len(MARKS)} hand list markers on every test"


def pytest_collection_modifyitems(session, config, items):
    for item in items:
        for mark in MARKS:
            item.add_marker(mark)
