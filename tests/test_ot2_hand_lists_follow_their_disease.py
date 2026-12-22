"""Ticket OT2 (MAIN 9, 6 Dec: hand lists follow their disease, a safety ruling).

The hand-list files are not edited. When they are read, an entry keyed by a disease id 26.12 retired
applies to that id's successor too (moonlight/moved_addresses.json). It keeps its own id, which has
no page in 26.12 (the old address redirects), so a page drawn from 26.09 is unchanged. An entry
whose id is now a measurement, or was retired with no successor, gains no successor: it applies
nowhere in 26.12. This covers confirmed.json, corrections.json, trials_hidden.json and
trial_link_drops.json. No network.
"""

import importlib.util
import json
import pathlib

import pytest

from moonlight import api, engine, hand_list_moves

ROOT = pathlib.Path(__file__).resolve().parent.parent
HERE = ROOT / "moonlight"
TAFAMIDIS, OLD_HATTR, NEW_HATTR = "CHEMBL2103837", "EFO_0700065", "MONDO_0007100"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ------------------------------------------------------------------ the rule

def test_a_merged_id_also_applies_to_its_successor():
    assert hand_list_moves.successor_for_hand_lists(OLD_HATTR) == NEW_HATTR
    assert hand_list_moves.applies_to(OLD_HATTR) == (OLD_HATTR, NEW_HATTR)
    assert hand_list_moves.applies_to("HP_0002381") == ("HP_0002381", "MONDO_0000598")  # aphasia


def test_a_measurement_or_an_id_with_no_successor_gains_none():
    assert hand_list_moves.successor_for_hand_lists("EFO_0803536") is None   # now a measurement
    assert hand_list_moves.successor_for_hand_lists("HP_0007476") is None    # no successor
    assert hand_list_moves.applies_to("EFO_0803536") == ("EFO_0803536",)


def test_the_old_ids_have_no_page_in_26_12_so_their_entries_show_only_on_successors():
    addresses = json.loads((HERE / "addresses.json").read_text(encoding="utf-8"))
    for row in hand_list_moves.report():
        assert row["old_disease"] not in addresses["slugs"], row


def test_any_other_id_is_itself():
    assert hand_list_moves.applies_to("MONDO_0005301") == ("MONDO_0005301",)


def test_the_hand_list_files_are_not_edited():
    """The ruling: entries keep their old ids in the files; only reading moves them."""
    confirmed = json.loads((HERE / "confirmed.json").read_text(encoding="utf-8"))
    assert any(e.get("id") == "C-296" and e["disease_id"] == OLD_HATTR for e in confirmed)
    drops = json.loads((HERE / "trial_link_drops.json").read_text(encoding="utf-8"))
    assert any(e.get("id") == "L-479" and e["disease_id"] == "HP_0002381" for e in drops)


# ------------------------------------------------------------------ confirmed.json (C-296)

def test_c_296_tafamidis_is_confirmed_on_its_successor():
    labels = engine.confirmed_by_label()
    assert labels[(TAFAMIDIS, NEW_HATTR)] == labels[(TAFAMIDIS, OLD_HATTR)]
    assert labels[(TAFAMIDIS, NEW_HATTR)].startswith("https://dailymed")


def test_a_successor_s_own_entry_wins_over_a_moved_one(monkeypatch):
    own = {"medicine_id": "CHEMBL9", "disease_id": NEW_HATTR, "date": "2026-12-06", "label": "https://own"}
    old = {"medicine_id": "CHEMBL9", "disease_id": OLD_HATTR, "date": "2026-12-01", "label": "https://old"}
    monkeypatch.setattr(engine, "_read_confirmed", lambda: [old, own])
    assert engine.confirmed_by_label()[("CHEMBL9", NEW_HATTR)] == "https://own"


def test_c_296_marks_a_main_approved_tafamidis_card_on_the_successor_page_as_confirmed():
    card = engine.ApprovedMedicine(id=TAFAMIDIS, name="Tafamidis", forms=("Tafamidis",), clue=None,
                                   listed_sources=())
    marked = engine.confirm_by_label([card], NEW_HATTR)
    assert marked[0].confirmed_from_label and marked[0].confirmed_from_label.startswith("https://dailymed")


# ------------------------------------------------------------------ corrections.json (C-195)

def test_c_195_on_the_measurement_applies_nowhere(monkeypatch):
    # Ticket SAFE4 wrote its own row, C-616, for this very pair on the disease id. Leave it out here,
    # so the check is still that C-195 itself does not follow.
    rows = [row for row in engine._read_corrections() if row.get("id") != "C-616"]
    monkeypatch.setattr(engine, "_read_corrections", lambda: rows)
    notes = engine._corrections_with_notes()
    assert ("CHEMBL1447", "MONDO_0005301") not in notes  # a measurement's entry does not follow its address
    addresses = json.loads((HERE / "addresses.json").read_text(encoding="utf-8"))
    assert "EFO_0803536" in addresses["measurements"]  # and its own id has no page in 26.12


def test_a_correction_on_a_merged_id_follows_it(monkeypatch):
    entry = {"medicine_id": "CHEMBL9", "disease_id": OLD_HATTR, "date": "2026-12-06",
             "note": engine.CORRECTION_NOTES[0]}
    monkeypatch.setattr(engine, "_read_corrections", lambda: [entry])
    assert set(engine._corrections_with_notes()) == {("CHEMBL9", OLD_HATTR), ("CHEMBL9", NEW_HATTR)}


# ------------------------------------------------------------------ trials_hidden.json

def test_a_hidden_trial_on_a_merged_id_is_hidden_on_the_successor_page(tmp_path):
    hidden = tmp_path / "trials_hidden.json"
    hidden.write_text(json.dumps([
        {"disease_id": OLD_HATTR, "nct_id": "NCT00000001", "source": "test"},
        {"disease_id": "EFO_0803536", "nct_id": "NCT00000002", "source": "test"}]), encoding="utf-8")
    found = api.read_hidden_trials(hidden)
    assert "NCT00000001" in found[NEW_HATTR]
    assert "NCT00000001" in found[OLD_HATTR]
    assert [d for d, ncts in found.items() if "NCT00000002" in ncts] == ["EFO_0803536"]  # gains no successor


def test_the_real_hidden_list_puts_nothing_on_multiple_sclerosis():
    """The three entries on EFO_0803536 (now a measurement) do not follow its address to MS."""
    found = api.read_hidden_trials()
    assert not {"NCT05545384", "NCT06888973", "NCT07022197"} & set(found.get("MONDO_0005301", ()))


# ------------------------------------------------------------------ trial_link_drops.json

def test_every_link_drop_on_a_merged_id_drops_the_link_on_the_successor():
    t2 = _load("build_trials")
    drops = t2.drops_for_this_release(t2.read_link_drops())
    keys = {(d["disease_id"], d["nct_id"]) for d in drops}
    on_moved = {"L-206": ("MONDO_0004842", "NCT05413096"), "L-321": ("MONDO_0020076", "NCT00588666"),
                "L-453": ("MONDO_0005972", "NCT06699433"), "L-479": ("MONDO_0000598", "NCT06140940"),
                "L-554": ("MONDO_0006873", "NCT07125196"), "L-555": ("MONDO_0006873", "NCT07702916")}
    for entry_id, pair in on_moved.items():
        assert pair in keys, entry_id
    assert len(drops) == len(t2.read_link_drops()) + 6


# ------------------------------------------------------------------ the list for Kashish

def test_the_report_lists_every_entry_on_a_moved_id_and_whether_it_applies():
    rows = hand_list_moves.report()
    by_entry = {(r["list"], r["entry"]): r for r in rows}
    assert by_entry[("confirmed.json", "C-296")]["successor"] == NEW_HATTR
    assert by_entry[("confirmed.json", "C-296")]["applied"] is True
    assert by_entry[("corrections.json", "C-195")]["applied"] is False
    assert by_entry[("trial_link_drops.json", "L-479")]["successor"] == "MONDO_0000598"
    hidden = [r for r in rows if r["list"] == "trials_hidden.json"]
    assert len(hidden) == 3 and not any(r["applied"] for r in hidden)  # all three on EFO_0803536
    assert len(rows) == 1 + 1 + 3 + 6


def test_the_trials_build_finds_the_moves_when_run_as_a_script(tmp_path):
    """refresh-trials runs `python3 scripts/build_trials.py`, where the moonlight package is not on
    the path. The drops must still follow their disease there."""
    import subprocess
    import sys
    code = ("import importlib.util, sys\n"
            f"spec = importlib.util.spec_from_file_location('bt', {str(ROOT / 'scripts' / 'build_trials.py')!r})\n"
            "bt = importlib.util.module_from_spec(spec); spec.loader.exec_module(bt)\n"
            "drops = bt.drops_for_this_release(bt.read_link_drops())\n"
            "print(len(drops) - len(bt.read_link_drops()))\n")
    done = subprocess.run([sys.executable, "-I", "-c", code], cwd=tmp_path, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-400:]
    assert done.stdout.strip() == "6"


def test_the_workflow_s_exact_build_command_starts():
    """MAIN 9: the command refresh-trials.yml runs, as it runs it (from the repo root, nothing else on
    the path), gets past its imports. --help stops before any download."""
    import os
    import re
    import subprocess
    import sys
    workflow = (ROOT / ".github" / "workflows" / "refresh-trials.yml").read_text(encoding="utf-8")
    commands = re.findall(r"^\s*(python3 scripts/build_trials\.py)\b", workflow, re.M)
    assert commands == ["python3 scripts/build_trials.py"]
    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    done = subprocess.run([sys.executable, "scripts/build_trials.py", "--help"], cwd=ROOT, env=env,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-400:]
    assert "--ot-parquet" in done.stdout


# ------------------------------------------------------------------ C-296 on the real 26.12 page (DA's check 6.1)
# MAIN 9 (7 Dec): a confirmed entry keyed by a retired id puts its medicine on the successor's MAIN
# Approved list, its card as a confirmed card shows on live today: the label as its source record and
# its own first-approved link. In 26.12 the database files tafamidis' approval under the wider groups
# (amyloidosis, hereditary amyloidosis), so without the rule it sat in the wider-group box.
# tests/fixtures/ot2/hattr_cut_26_12.sqlite.xz: scripts/build_pages.py's cut of the 26.12 copy for
# MONDO_0007100 alone.

HATTR_CUT = ROOT / "tests" / "fixtures" / "ot2" / "hattr_cut_26_12.sqlite.xz"
DAILYMED = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1b4121ee-a733-4456-a917-be2603477839"
EMA = "https://www.ema.europa.eu/en/medicines/human/EPAR/vyndaqel"


def _draw_hattr(folder):
    """The 26.12 page for MONDO_0007100, built and drawn from the cut. No network."""
    import lzma
    import sys
    sys.path.insert(0, str(ROOT / "tests" / "med3"))
    import conftest
    import helper
    from fastapi.testclient import TestClient
    from moonlight import disease_page, fetch, ot_copy, trials
    cut, pages = folder / "cut.sqlite", folder / "pages.sqlite"
    cut.write_bytes(lzma.decompress(HATTR_CUT.read_bytes()))
    slug = json.loads((HERE / "addresses.json").read_text(encoding="utf-8"))["slugs"][NEW_HATTR]
    with pytest.MonkeyPatch.context() as mp:
        # The build swaps fetch's two calls for the copy's; these put them back after (as
        # helper.build_pages does), so a later test's fetch is its own again.
        mp.setattr(fetch, "_post_json", fetch._post_json)
        mp.setattr(fetch, "_send", fetch._send)
        mp.setenv(ot_copy.FILE_ENV, str(cut))
        mp.setattr(conftest, "_years_on", True)
        try:
            helper.P4.build(cut, pages, [(NEW_HATTR, slug)], workers=1, log=lambda line: None)
        finally:
            helper.P4.stop_app()
            ot_copy.forget()
            api.forget_answers()
        mp.setattr(fetch, "_send", helper.P4.refuse_http)
        mp.setattr(api, "_pages", disease_page.Pages.open(pages))
        mp.setattr(api, "_trials", trials.Trials.open())
        try:
            return TestClient(api.app, follow_redirects=False).get(f"/disease/{slug}").text
        finally:
            ot_copy.forget()
            api.forget_answers()


@pytest.fixture(scope="module")
def hattr_page(tmp_path_factory):
    return _draw_hattr(tmp_path_factory.mktemp("hattr"))


def _is_tafamidis(card):
    """A card whose name is Tafamidis, linked to its medicine page or not (MEDICINE_PAGES_ENABLED)."""
    import re
    return re.search(r'data-slot="medicine-name">(?:<a [^>]*>)?Tafamidis<', card) is not None


def _part(page, start, end):
    return page.split(start, 1)[1].split(end, 1)[0]


@pytest.mark.approval_years
def test_c_296_puts_tafamidis_on_the_successor_s_main_approved_list(hattr_page):
    main = _part(hattr_page, 'id="approved-cards"', 'id="approved-empty"')
    cards = [c for c in main.split("<article")[1:] if _is_tafamidis(c)]
    assert len(cards) == 1
    card = cards[0]
    assert f'href="{DAILYMED}"' in card  # C-296's label is its source record, as on live
    assert f'href="{EMA}"' in card  # its own first-approved link (2011, EU), as on live
    assert "Not listed as approved for this exact disease" not in card


@pytest.mark.approval_years
def test_c_296_tafamidis_is_not_in_the_wider_group_box(hattr_page):
    wider = _part(hattr_page, 'id="wider-cards"', "</details>")
    assert not [c for c in wider.split("<article")[1:] if _is_tafamidis(c)]
    assert "Tafamidis" in hattr_page  # the page holds it (on the main list)


# MAIN 9 addendum (7 Dec, 09:42): the lift is from ANY box, and only for confirmed entries.

def _small():
    from test_family import listed, made_up_path, parent
    from moonlight.filter import sort_paths
    return listed, made_up_path, parent, sort_paths


def test_a_confirmed_medicine_leaves_the_wider_box_for_the_main_list():
    listed, _, parent, sort_paths = _small()
    tabs = engine.sort_into_tabs(sort_paths([]), [], (), [parent(approved=[listed("TAF"), listed("OTHER")])],
                                 confirmed_moved={"ID_TAF"})
    assert [m.id for m in tabs.approved] == ["ID_TAF"] and tabs.approved[0].label is None
    assert [m.id for m in tabs.wider_group] == ["ID_OTHER"]  # not confirmed: it stays where it is


def test_a_wider_card_that_is_not_confirmed_stays_where_it_is():
    listed, _, parent, sort_paths = _small()
    neighbours = [parent(approved=[listed("TAF")])]
    before = engine.sort_into_tabs(sort_paths([]), [], (), neighbours)
    after = engine.sort_into_tabs(sort_paths([]), [], (), neighbours, confirmed_moved={"ID_SOMETHING_ELSE"})
    assert [m.id for m in after.wider_group] == [m.id for m in before.wider_group] == ["ID_TAF"]
    assert after.approved == before.approved == []


def test_a_confirmed_medicine_leaves_in_trials_for_the_main_list():
    _, made_up_path, _, sort_paths = _small()
    path = made_up_path("TAF", disease_stage="PHASE_3")
    before = engine.sort_into_tabs(sort_paths([path]), [])
    assert [c.medicine.name for c in before.being_studied] == ["TAF"]
    after = engine.sort_into_tabs(sort_paths([path]), [], confirmed_moved={"ID_TAF"})
    assert [m.id for m in after.approved] == ["ID_TAF"] and after.being_studied == []


def test_a_confirmed_medicine_leaves_new_clues_for_the_main_list():
    _, made_up_path, _, sort_paths = _small()
    path = made_up_path("TAF")
    assert [c.medicine.name for c in engine.sort_into_tabs(sort_paths([path]), []).new_clues] == ["TAF"]
    after = engine.sort_into_tabs(sort_paths([path]), [], confirmed_moved={"ID_TAF"})
    assert [m.id for m in after.approved] == ["ID_TAF"] and after.new_clues == []


@pytest.mark.approval_years
def test_the_real_26_12_page_without_c_296_keeps_tafamidis_in_the_wider_box(tmp_path, monkeypatch):
    # The same page, with C-296 taken out of confirmed.json: a wider card that is not confirmed stays.
    confirmed = [e for e in engine._read_confirmed() if e.get("id") != "C-296"]
    monkeypatch.setattr(engine, "_read_confirmed", lambda: confirmed)
    page = _draw_hattr(tmp_path)
    assert [c for c in _part(page, 'id="wider-cards"', "</details>").split("<article")[1:] if _is_tafamidis(c)]
    assert not [c for c in _part(page, 'id="approved-cards"', 'id="approved-empty"').split("<article")[1:]
                if _is_tafamidis(c)]


def test_a_confirmed_medicine_leaves_the_more_in_trials_box_for_the_main_list():
    from test_more_in_trials import on_list
    from moonlight.filter import sort_paths
    entries = [on_list("CHEMBL_TAF", "TAF", "PHASE_3"), on_list("CHEMBL_OTHER", "OTHER", "PHASE_3")]
    before = engine.sort_into_tabs(sort_paths([]), [], on_list=entries)
    assert [m.id for m in before.more_in_trials] == ["CHEMBL_OTHER", "CHEMBL_TAF"]
    after = engine.sort_into_tabs(sort_paths([]), [], on_list=entries, confirmed_moved={"CHEMBL_TAF"})
    assert [(m.id, m.name, m.listed_sources) for m in after.approved] == [
        ("CHEMBL_TAF", "TAF", ("https://example.org/CHEMBL_TAF",))]
    assert [m.id for m in after.more_in_trials] == ["CHEMBL_OTHER"]  # not confirmed: it stays


def test_a_confirmed_medicine_approved_for_nothing_is_not_lifted():
    from test_more_in_trials import on_list
    from moonlight.filter import sort_paths
    entries = [on_list("CHEMBL_TAF", "TAF", "PHASE_3", best="PHASE_3")]
    tabs = engine.sort_into_tabs(sort_paths([]), [], on_list=entries, confirmed_moved={"CHEMBL_TAF"})
    assert tabs.approved == []  # "Approved" means approved for at least one disease
