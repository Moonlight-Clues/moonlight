"""Ticket 3.6. Two things every test starts with.

1. The finished /api/clues answers kept in memory (api._answers) are
   emptied before and after each test. Many old tests ask for the same
   disease with different pretend proteins; without this one test's page
   would be handed to the next.
2. The Firestore part of the cache is switched off
   (MOONLIGHT_FIRESTORE_CACHE=0), so no test can reach the real Firestore
   by accident. The tests of that part switch it on with a fake store.

No line of any old test was changed for this.

Ticket 3.22. A third thing: moonlight.approval_years.load returns {} for every
test, so no card carries first_approved and every old test sees the site
exactly as before (A to Z, no year line). A test that needs the years opts out
with @pytest.mark.approval_years (or pytestmark for a whole file) and then
reads the list through approval_years.load as the app does.

Ticket 2.63. A fourth thing: the hand list of wider labels
(moonlight/wider_labels.json) is empty for every test unless it is marked
@pytest.mark.wider_labels. See the setup hook below.

Ticket LBL1. The same for the hand list of card notes (moonlight/card_notes.json):
empty unless the test is marked @pytest.mark.card_notes.

Ticket R7b. A fifth thing: moonlight/trials.sqlite is no longer in git. Every
test reads the frozen 30 Nov file, tests/fixtures/trials_2026-11-30.sqlite,
through MOONLIGHT_TRIALS_FILE, set here before the app is imported (the path
is read once, when moonlight.trials is imported).

Ticket CL3. A seventh thing: fetch's remembered data version (and which Open
Targets API answered) is forgotten before and after every test, so a test that
sets it (the put-back helper of test_broad_groups did) cannot leak into the next.

Ticket P3. A sixth thing: no Open Targets copy for any test unless it asks for
one (see NO_OT_COPY below).

Ticket FLAKE1. A ninth thing: MOONLIGHT_OT_FILE and the opened copy (ot_copy) are put back
before and after every test FILE, with the page state of CL3b. scripts/build_pages.py's
start_app writes os.environ itself, so a test that called it without a MonkeyPatch
(test_fold1's enoxaparin test) left the variable naming its own cut.sqlite, and two version
tests later saw release "26.09" in a full run.
"""

import os
import pathlib
import sys

FROZEN_TRIALS_FILE = pathlib.Path(__file__).resolve().parent / "fixtures" / "trials_2026-11-30.sqlite"
os.environ["MOONLIGHT_TRIALS_FILE"] = str(FROZEN_TRIALS_FILE)

# Ticket P3. A sixth thing: moonlight/moonlight_ot.sqlite (Moonlight's own Open
# Targets copy) is not in git, and a checkout that fetched it must not change
# what the old tests see. Every test starts with NO copy: MOONLIGHT_OT_FILE
# names a file that is never there, so every question goes live through the
# replaced _post_json / _send, exactly as before. The P3 tests point it at a
# small copy built from fixtures/ot_copy_p2/small_26_09.json.
NO_OT_COPY = pathlib.Path(__file__).resolve().parent / "fixtures" / "no_ot_copy_here.sqlite"
os.environ["MOONLIGHT_OT_FILE"] = str(NO_OT_COPY)

# Ticket P6. The same for moonlight/pages.sqlite (built in the image, not in
# git): every test starts with none, so a checkout that built one sees the
# old tests exactly as before. The P6 tests open their own.
NO_PAGES_FILE = pathlib.Path(__file__).resolve().parent / "fixtures" / "no_pages_file_here.sqlite"
os.environ["MOONLIGHT_PAGES_FILE"] = str(NO_PAGES_FILE)

import pytest  # noqa: E402

from moonlight import api, approval_years, cache, fetch, ot_copy  # noqa: E402


@pytest.fixture(autouse=True)
def _speed_set_up(monkeypatch):
    monkeypatch.setenv("MOONLIGHT_FIRESTORE_CACHE", "0")
    cache.forget_firestore_trouble()
    api.forget_answers()
    fetch.forget_version()  # ticket CL3: no test sees the data version another test left behind
    yield
    api.forget_answers()
    cache.forget_firestore_trouble()
    fetch.forget_version()


# Ticket CL3b. An eighth thing: what the app's start-up (the lifespan in api.py) sets is
# put back before and after every test FILE. A test that starts the real app (test_umami's
# browser fixture) leaves api._search (the disease-search file), api._pages, api._index and
# api._corrections_page set, because the shutdown only closes api._trials. The next file then
# saw a search file and asked Open Targets live (test_broad_groups, MONDO_0009061).
# Module scope, and before the file's own module fixtures, so a fixture that sets one of them
# on purpose is not undone.
_APP_START_UP_STATE = ("_trials", "_search", "_pages", "_index", "_corrections_page")


def _app_start_up_state_off():
    for name in _APP_START_UP_STATE:
        setattr(api, name, None)
    # Ticket FLAKE1. The same for Moonlight's Open Targets copy: the file it is read from
    # (start_app sets os.environ directly) and the copy that was opened from it.
    os.environ["MOONLIGHT_OT_FILE"] = str(NO_OT_COPY)
    ot_copy.forget()


@pytest.fixture(autouse=True, scope="module")
def _app_start_up_state_reset():
    _app_start_up_state_off()
    yield
    _app_start_up_state_off()


def pytest_configure(config):
    # Both markers are registered here, once (a second pytest_configure in this
    # file would silently replace this one).
    config.addinivalue_line(
        "markers", "approval_years: read the real approval_years.json (ticket 3.22); "
        "without it approval_years.load returns {}")
    config.addinivalue_line(
        "markers", "salt_parents: use the real moonlight/salt_parents.json "
                   "(ticket 3.23). Without it the list is empty.")
    config.addinivalue_line(
        "markers", "wider_labels: use the real moonlight/wider_labels.json "
                   "(ticket 2.63). Without it the list is empty.")
    config.addinivalue_line(
        "markers", "pmda_summaries: use the real moonlight/pmda_summaries.json "
                   "(ticket 2.68). Without it the list is empty.")
    config.addinivalue_line(
        "markers", "card_notes: use the real moonlight/card_notes.json "
                   "(ticket LBL1). Without it the list is empty.")
    config.addinivalue_line(
        "markers", "label_lines: use the real moonlight/label_lines.json "
                   "(ticket SAFE8). Without it the list is empty.")
    config.addinivalue_line(
        "markers", "corr5: use CORR5's rows of moonlight/corrections.json and the real "
                   "moonlight/source_unlinks.json (ticket CORR5). Without it they are set aside.")
    config.addinivalue_line(
        "markers", "corr8: use CORR8a's rows of moonlight/corrections.json (ticket CORR8a). "
                   "Without it they are set aside.")
    config.addinivalue_line(
        "markers", "deut2: use DEUT2's four deuterated forms and their salt row (ticket DEUT2). "
                   "Without it they are set aside.")
    config.addinivalue_line(
        "markers", "corr8c: apply the signed rows of moonlight/tree_cuts.json (ticket CORR8c). "
                   "Without it the nine cuts are set aside, so pages pinned before them stay as pinned.")


_real_load = approval_years.load
_years_on = False  # True only while a test marked approval_years runs


@pytest.fixture(autouse=True, scope="session")
def _approval_years_off_by_default():
    """Session-wide, so module-scoped fixtures of old tests build their pages with no
    years too (a per-test fixture would run after them)."""
    mine = pytest.MonkeyPatch()
    mine.setattr(approval_years, "load", lambda: _real_load() if _years_on else {})
    yield
    mine.undo()


@pytest.fixture(autouse=True)
def _approval_years_on_when_marked(request):
    global _years_on
    _years_on = request.node.get_closest_marker("approval_years") is not None
    yield
    _years_on = False


# Ticket 3.23. The hand list of salt parents (moonlight/salt_parents.json) is
# EMPTY for every test, so every older test still sees the pages as they were
# before the list existed ("back to before"). A test that needs the real list
# opts in with @pytest.mark.salt_parents (or pytestmark = pytest.mark.salt_parents
# for a whole file). This marker is only for this list; it is not the marker of
# any other ticket.
#
# Why hooks and not a plain autouse fixture: many older tests build their page
# in a module-scoped fixture, and a function-scoped autouse fixture runs AFTER
# those. The setup hook below runs before any fixture of the test is built, so
# it covers them too. It does the job of one autouse fixture, switched by the
# marker.
_salt_parents_patch = []


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    from unittest.mock import patch

    from moonlight import fetch

    _salt_parents_stop()
    # MOONLIGHT_SALT_PARENTS=on leaves the real list on for a whole run. Only
    # test_salt_parents_pins_3_23.py sets it, for a child pytest run.
    if not item.get_closest_marker("salt_parents") \
            and os.environ.get("MOONLIGHT_SALT_PARENTS") != "on":
        started = patch.object(fetch, "_salt_parents", return_value={})
        started.start()
        _salt_parents_patch.append(started)
    # Ticket 2.63 (W1). The same switch for the hand list of wider labels
    # (moonlight/wider_labels.json): EMPTY for every test, so every older
    # test sees the cards as they were before the list existed. A test that
    # needs the real list opts in with @pytest.mark.wider_labels. Its own
    # marker, separate from every other ticket's. Undone with the salt patch.
    if not item.get_closest_marker("wider_labels"):
        from moonlight import engine

        started = patch.object(engine, "_read_wider_labels", return_value=[])
        started.start()
        _salt_parents_patch.append(started)
    # Ticket 2.68. The same for the PMDA English summaries
    # (moonlight/pmda_summaries.json): EMPTY for every test, so every older
    # test still sees each Japan card with JAPAN_LINE, as before the list
    # existed. A test that needs the real list opts in with
    # @pytest.mark.pmda_summaries.
    if not item.get_closest_marker("pmda_summaries"):
        from moonlight import engine
        started = patch.object(engine, "_read_pmda_summaries", return_value=[])
        started.start()
        _salt_parents_patch.append(started)
    # Ticket LBL1. The same for the hand-written card notes
    # (moonlight/card_notes.json): EMPTY for every test, so every older test
    # sees the cards as they were before the list existed. A test that needs
    # the real list opts in with @pytest.mark.card_notes.
    if not item.get_closest_marker("card_notes"):
        from moonlight import engine
        started = patch.object(engine, "_read_card_notes", return_value=[])
        started.start()
        _salt_parents_patch.append(started)
    # Ticket SAFE8. The same for the hand-written label lines
    # (moonlight/label_lines.json): EMPTY for every test, so every older test
    # sees the cards as they were before the list existed. A test that needs
    # the real list opts in with @pytest.mark.label_lines.
    if not item.get_closest_marker("label_lines"):
        from moonlight import engine
        started = patch.object(engine, "_read_label_lines", return_value=[])
        started.start()
        _salt_parents_patch.append(started)
    # Ticket CORR5 (MAIN 13) and CORR8a (MAIN 13). CORR5's rows and source_unlinks.json,
    # and CORR8a's rows, are set aside unless a test opts in with @pytest.mark.corr5 or
    # @pytest.mark.corr8 (tests/corr5_restore.py, tests/corr8_restore.py).
    if not item.get_closest_marker("corr5") or not item.get_closest_marker("corr8"):
        from moonlight import engine, what_changed
        from corr5_restore import without_corr5
        from corr8_restore import without_corr8

        def _corrections_filtered(_real=engine._read_corrections):
            rows = _real()
            if not item.get_closest_marker("corr5"):
                rows = without_corr5(rows)
            # corr5-marked tests read the full post-CORR5 list, including CORR8a (as for CORR7).
            if not item.get_closest_marker("corr8") and not item.get_closest_marker("corr5"):
                rows = without_corr8(rows)
            return rows

        started = patch.object(engine, "_read_corrections", _corrections_filtered)
        started.start()
        _salt_parents_patch.append(started)
    if not item.get_closest_marker("corr5"):
        from moonlight import engine
        started = patch.object(engine, "_read_source_unlinks", return_value=[])
        started.start()
        _salt_parents_patch.append(started)
    if not item.get_closest_marker("corr5") or not item.get_closest_marker("corr8"):
        from moonlight import corrections_page, data_json, what_changed
        from corr5_restore import SET_ASIDE
        from corr8_restore import CORR8_IDS

        def _aside_ids():
            aside = set()
            if not item.get_closest_marker("corr5"):
                aside |= SET_ASIDE
            if not item.get_closest_marker("corr8") and not item.get_closest_marker("corr5"):
                aside |= CORR8_IDS
            return aside

        _real_read = corrections_page._read

        def _corrections_page_read(name, _real=_real_read):
            if name != "corrections":
                return _real(name)
            rows = _real(name)
            aside = _aside_ids()
            return [row for row in rows if row.get("id") not in aside]

        started = patch.object(corrections_page, "_read", _corrections_page_read)
        started.start()
        _salt_parents_patch.append(started)

        def _hand_lists_filtered(_real=data_json._hand_lists):
            pairs, everywhere, salts = _real()
            aside = _aside_ids()
            kept = {pair: [e for e in held if e.get("id") not in aside] for pair, held in pairs.items()}
            return {pair: held for pair, held in kept.items() if held}, everywhere, salts

        started = patch.object(data_json, "_hand_lists", _hand_lists_filtered)
        started.start()
        _salt_parents_patch.append(started)
        _real_changes = what_changed.load_corrections

        def _changes_corrections():
            rows = _real_changes()
            if not item.get_closest_marker("corr5"):
                rows = without_corr5(rows)
            if not item.get_closest_marker("corr8") and not item.get_closest_marker("corr5"):
                rows = without_corr8(rows)
            return rows

        started = patch.object(what_changed, "load_corrections", _changes_corrections)
        started.start()
        _salt_parents_patch.append(started)
        for module in [m for m in list(sys.modules.values())
                       if str(getattr(m, "__file__", "") or "").endswith(os.path.join("scripts", "build_pages.py"))
                       and hasattr(m, "_read_list")]:
            _real_list = module._read_list

            def _build_pages_read(name, _real=_real_list, _item=item):
                if name != "corrections":
                    return _real(name)
                rows = _real(name)
                if not _item.get_closest_marker("corr5"):
                    rows = without_corr5(rows)
                if not _item.get_closest_marker("corr8") and not _item.get_closest_marker("corr5"):
                    rows = without_corr8(rows)
                return rows

            started = patch.object(module, "_read_list", _build_pages_read)
            started.start()
            _salt_parents_patch.append(started)

    # Ticket CORR8c (MAIN 13). The nine signed disease-tree cuts are set aside for every test, so every
    # older test still sees the pages as they were before the cuts (rheumatoid arthritis is one of the
    # 18 proof diseases). A test that needs the cuts opts in with @pytest.mark.corr8c. There is no
    # environment switch: a signed row is in force wherever this patch is not applied.
    if not item.get_closest_marker("corr8c"):
        fetch.forget_tree_cuts()
        started = patch.object(fetch, "_read_tree_cuts", return_value=[])
        started.start()
        _salt_parents_patch.append(started)

    # Ticket DEUT2 (MAIN 13). The same for DEUT2's rows: the four approved deuterated forms on
    # moonlight/deuterated_forms.json and deuruxolitinib phosphate's salt row (C-432) are set aside for
    # every test, so every older test sees the pages as they were before them (tests/deut2_back.py).
    # A test that needs them opts in with @pytest.mark.deut2.
    if not item.get_closest_marker("deut2"):
        from deut2_back import deut2_patches
        for started in deut2_patches():
            started.start()
            _salt_parents_patch.append(started)


def _salt_parents_stop():
    while _salt_parents_patch:
        _salt_parents_patch.pop().stop()


@pytest.hookimpl(trylast=True)
def pytest_runtest_teardown(item, nextitem):
    # A module-scoped fixture is torn down inside the last test's teardown;
    # the list goes back after that, so nothing else sees the patch.
    _salt_parents_stop()
    from moonlight import fetch
    fetch.forget_tree_cuts()  # a cached cut list must not leak into the next test


@pytest.fixture
def no_hidden_trials(tmp_path, monkeypatch):
    """Ticket TR3b. An empty trials hide list, read through the app's own
    reader. Not autouse: only the four older tests that pin the real trials
    file as it was before TR3b ask for it. tests/test_trials_hidden_tr3b.py
    pins the real list."""
    empty = tmp_path / "trials_hidden.json"
    empty.write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(api, "_HIDDEN_TRIALS", api.read_hidden_trials(empty))
