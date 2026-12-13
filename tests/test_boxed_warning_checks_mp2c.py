"""Ticket MP2c. The medicine page's boxed-warning line follows moonlight/boxed_warning_checks.json.

Source: the file BW1/BW1b wrote (513 medicines: 501 "yes", 12 "no"). The line shows only for
"yes", with a link to the label that was checked. FOLD1 (MAIN 8): the checks of a medicine's
folded forms count for it; its own "yes" label first, else the first "yes" form by id. "No", and a medicine the file does not list,
show nothing. The file is not copied into medicine_facts.json. No network.
"""
import json
import pathlib
import sqlite3
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402

from moonlight import medicine_page, ot_copy  # noqa: E402
FACTS_26_09 = pathlib.Path(__file__).resolve().parent / "fixtures" / "medicine_facts_26_09.json"  # OT2: the facts of the 26.09 proof cut

pytestmark = helper.MARKS

ROOT = helper.ROOT
P4 = helper.P4
MP2 = helper.load_script("build_medicines")
CHECKS = ROOT / "moonlight" / "boxed_warning_checks.json"
BOXED = "The US label carries a boxed warning, its strongest safety warning."
RECORD = {"release": "26.09", "copy_built": "2026-11-20T00:00:00Z", "trials_checked": "2026-12-03"}
CHENODIOL = "CHEMBL240597"


def _checks():
    return json.loads(CHECKS.read_text(encoding="utf-8"))["medicines"]


def test_the_file_has_518_entries_each_with_a_result_and_a_source():
    """513 from BW1/BW1b, and DEUT2's five deuterated forms (four "yes", deucravacitinib "no")."""
    found = _checks()
    assert len(found) == 518
    for medicine_id, entry in found.items():
        assert entry.get("result") in ("yes", "no"), medicine_id
        assert entry.get("source"), medicine_id
        assert entry.get("setid"), medicine_id
        assert entry.get("label_version_date") and entry.get("date_checked"), medicine_id
    results = [e["result"] for e in found.values()]
    assert (results.count("yes"), results.count("no")) == (505, 13)


def test_chenodiol_is_no_until_a_hand_read():
    assert _checks()[CHENODIOL]["result"] == "no"


def test_the_checks_are_not_copied_into_the_facts_file():
    facts = json.loads(FACTS_26_09.read_text(encoding="utf-8"))["medicines"]
    assert not any("boxed_warning_checked" in entry for entry in facts.values())


def test_the_default_checks_file_is_the_one_in_the_repo():
    assert MP2.DEFAULT_CHECKS == CHECKS


def _tiny(tmp_path, ids):
    from test_medicine_pages_med3 import _tiny_copy
    return ot_copy.Copy(_tiny_copy(tmp_path / "c.sqlite", [(i, f"DRUG{n}", "APPROVAL", None, []) for n, i in enumerate(ids)]))


def _entry(result, setid="aaa-111"):
    return {"result": result, "setid": setid, "source": "spl_xml",
            "label_version_date": "2025-01-01", "date_checked": "2026-12-04"}


def test_rows_show_a_label_link_only_for_yes(tmp_path):
    ids = ["CHEMBL1", "CHEMBL2", "CHEMBL3"]
    checks = {"CHEMBL1": _entry("yes", "aaa-111"), "CHEMBL2": _entry("no", "bbb-222")}
    facts = {i: {"boxed_warning": True, "boxed_warning_sources": ["https://old.example/" + i]} for i in ids}
    rows = MP2.rows_for(MP2.invert([]), _tiny(tmp_path, ids), [], [], facts=facts, boxed_checks=checks)
    link = rows["CHEMBL1"]["extra"]["boxed_warning_source"]
    assert link == "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=aaa-111"
    assert rows["CHEMBL2"]["extra"]["boxed_warning_source"] is None   # "no": nothing
    assert rows["CHEMBL3"]["extra"]["boxed_warning_source"] is None   # not in the file: nothing


def test_the_line_renders_for_yes_with_its_link_and_not_otherwise():
    link = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=aaa-111"
    shown = medicine_page.render(medicine_page.row_for_tests(
        id="CHEMBL1", slug="x", name="X", forms=["X"], proteins=[], diseases={}, page="full",
        extra={"boxed_warning_source": link}), RECORD)
    assert BOXED in shown and f'href="{link}"' in shown
    hidden = medicine_page.render(medicine_page.row_for_tests(
        id="CHEMBL2", slug="y", name="Y", forms=["Y"], proteins=[], diseases={}, page="full",
        extra={"boxed_warning_source": None}), RECORD)
    assert BOXED not in hidden


@pytest.mark.deut2  # ticket DEUT2: its forms on, as the file now counts them
def test_the_whole_file_gives_495_lines_and_none_for_the_13(tmp_path):
    """FOLD1 (MAIN 8, 4 Dec): the line follows a medicine's folded forms. Before FOLD1 each of the
    501 "yes" ids was its own medicine: 501 lines. FOLD1 folds 11 of them into their medicine:
    9 of those medicines have their own "yes" and keep their own label; Enoxaparin (CHEMBL1201685)
    and Ziconotide (CHEMBL4594214) have no check of their own and take their salt's label.
    501 - 11 + 2 = 492 lines, and every "yes" is behind one of them. DEUT2 (13 Dec) adds four
    "yes": deutetrabenazine, deutivacaftor and deuruxolitinib are their own medicines, and
    deuruxolitinib phosphate folds into deuruxolitinib, which has its own "yes": 495 lines."""
    from moonlight import fetch
    ids = sorted(_checks())
    rows = MP2.rows_for(MP2.invert([]), _tiny(tmp_path, ids), [], [], boxed_checks=_checks())
    shown = {i for i, r in rows.items() if r["extra"]["boxed_warning_source"]}
    yes = {i for i, e in _checks().items() if e["result"] == "yes"}
    folded = {i: fetch._hand_top(i) for i in yes if i not in rows}
    assert len(folded) == 12 and all(top in rows for top in folded.values())
    assert shown == (yes - set(folded)) | set(folded.values()) and len(shown) == 495
    assert shown - yes == {"CHEMBL1201685", "CHEMBL4594214"}
    assert CHENODIOL not in shown
    assert not any(_checks().get(i, {}).get("result") == "no" for i in shown)
    for i in shown:
        own = _checks().get(i, {})
        expected = own["setid"] if own.get("result") == "yes" else \
            min((s for s, top in folded.items() if top == i), key=MP2._id_order)
        if own.get("result") != "yes":
            expected = _checks()[expected]["setid"]
        assert rows[i]["extra"]["boxed_warning_source"].endswith("setid=" + expected), i


def test_the_pages_stay_behind_the_switch():
    assert "MEDICINE_PAGES_ENABLED" in (ROOT / "moonlight" / "api.py").read_text(encoding="utf-8")
