"""Ticket EADATA1. Five fixes from the DQ2 second read (Harper, 16 Dec 2026; Kashish and Sidha's yes on record).

EXAMPLE (each a test below; no network):
- NCT04474990 (tradipitant) and NCT07119775 (tideglusib) are Reject, "Written for one patient, not open to others",
  with no Treatment shown, no Label and no page: on no disease page, no medicine page, not on /expanded-access, in no
  MCP section and in no moonlight_get_trial expanded_access_records.
- Both are on /corrections with that reason and no names, as the other rejects are.
- NCT07136454 (rugonersen), NCT07582874 (avexitide) and NCT06362590 (ladiratuzumab vedotin) carry the label
  "For people who took part in an earlier study." on /expanded-access, in their page boxes and in the MCP section;
  their decision and pages are unchanged.
- Counts: 161 shown, 19 rejects, 20 rows with the earlier-study label.
- The decisions file is v7, and the code and CLAUDE.md name v7.
"""

import csv
import json
import pathlib
import re

import pytest

from moonlight import corrections_page, data_json, disease_page  # noqa: E402
from moonlight import expanded_access as ea, expanded_access_box as eab  # noqa: E402
from moonlight import expanded_access_mcp as eam, expanded_access_page as eap  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent

ONE_PATIENT = "Written for one patient, not open to others"
EARLIER = "For people who took part in an earlier study."
NOTE = "DQ2 second read, Harper 16 Dec 2026"
REJECTED = {"NCT04474990": "39", "NCT07119775": "55"}
LABELLED = {"NCT07136454": ("56", "Include", "Disease: Angelman syndrome"),
            "NCT07582874": ("151", "Include", "Disease: Hypoglycemia"),
            "NCT06362590": ("113", "Include with flag", "None (list page, Other)")}
# the pages the two rejected records named in v6
OLD_PAGES = {"NCT04474990": ("MONDO_0006769", "CHEMBL3544984"), "NCT07119775": ("MONDO_0016107", None)}


def _rows():
    with open(ea.DECISIONS_FILE, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


ROWS = _rows()
BY_RECORD = {r["Record"]: r for r in ROWS}


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv(ea.SETTING, "1")
    yield
    monkeypatch.delenv(ea.SETTING, raising=False)


# ---------------------------------------------------------------- the file

def test_the_two_rows_are_reject_with_the_signed_reason_and_cleared_like_the_other_rejects():
    for nct, number in REJECTED.items():
        row = BY_RECORD[nct]
        assert row["#"] == number
        assert row["Final decision"] == ea.REJECT and row["Reason"] == ONE_PATIENT
        assert (row["Treatment shown"], row["Label"], row["Pages to show"]) == ("", "", "None (list page, Other)")
        assert row["Team note"] == NOTE


def test_the_three_rows_get_the_label_and_keep_their_decision_and_pages():
    for nct, (number, decision, pages) in LABELLED.items():
        row = BY_RECORD[nct]
        assert row["#"] == number
        assert row["Label"] == EARLIER
        assert (row["Final decision"], row["Pages to show"]) == (decision, pages)
        assert row["Team note"] == NOTE


def test_the_columns_are_unchanged():
    assert list(ROWS[0]) == ["#", "Record", "Title", "Final decision", "Reason", "Treatment shown", "Label",
                             "Pages to show", "Last confirmed", "Changed by MAIN 14", "Team note"]


def test_counts_161_shown_19_rejects_20_earlier_study_labels():
    data = ea.current()
    assert len(data.entries) == 161
    assert sum(r["Final decision"] == ea.REJECT for r in ROWS) == 19
    assert len(data.left_out) == 19
    assert sum(r["Label"] == EARLIER for r in ROWS) == 20
    assert sum(e.label == EARLIER for e in data.entries) == 20


def test_the_version_named_is_v7():
    assert "v7" in (ROOT / "moonlight" / "expanded_access.py").read_text(encoding="utf-8")
    assert "expanded_access_decisions.csv (v7)" in (ROOT / "CLAUDE.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------- 1. the two rejects are shown nowhere

def test_the_two_rejects_are_left_out_and_shown_nowhere(on):
    data = ea.current()
    assert not set(REJECTED) & data.shown_ids()
    assert all(ea.state_of(nct, data) == "left out" for nct in REJECTED)
    site = eap.Site({}, {}, [], {}, {"fingerprint": "", "paper_url": "", "release": "26.12"}, False)
    page = eap.page(data, site)
    for nct in REJECTED:
        assert nct not in page


def test_the_two_rejects_are_in_no_page_box(on):
    data = ea.current()
    for nct, (disease_id, medicine_id) in OLD_PAGES.items():
        here = eab.Here("disease", (disease_id,), "x", {}, {})
        assert nct not in eab.box(eab.for_disease(data, disease_id), here, data.pin_date)
        assert nct not in {e.nct for e in eab.for_disease(data, disease_id)}
        if medicine_id:
            assert nct not in {e.nct for e in eab.for_medicine(data, [medicine_id])}


def test_the_two_rejects_are_in_no_mcp_section_and_no_trial_field(on):
    data = ea.current()
    seen = []
    ids = {d for e in data.entries for d in e.disease_ids} | {m for e in data.entries for m in e.medicine_ids}
    ids |= {i for pair in OLD_PAGES.values() for i in pair if i}
    for item_id in sorted(ids):
        for kind in ("disease", "medicine"):
            head = {"kind": kind, "id": item_id, "name": item_id, "url": data_json.SITE + "/x"}
            seen.append(json.dumps(eam.answer(head, kind, 0, 200, named=None)))
    linked = {t for e in data.entries for t in e.linked_trials}
    pin_date, records = ea.read_records()
    for nct in REJECTED:
        linked |= set(records[nct]["linked_trials"]) | {nct}
    for trial in linked:
        seen.append(json.dumps(eam.linked_records(trial)))
    text = "\n".join(seen)
    for nct in REJECTED:
        assert nct not in text, nct


# ---------------------------------------------------------------- 2. /corrections

def test_both_are_on_corrections_with_the_reason_and_no_names(on):
    page = corrections_page.page_html()
    for nct in REJECTED:
        row = re.search(r'<tr class="row">((?:(?!</tr>).)*' + nct + r'.*?)</tr>', page, re.S)
        assert row, nct
        text = row.group(1)
        assert disease_page.esc(ONE_PATIENT) in text
        assert not any(name in text for name in ("Sidha", "Kashish", "Shreshth", "Harper"))
        assert f"https://clinicaltrials.gov/study/{nct}" in text


# ---------------------------------------------------------------- 3. the label shows

def test_the_three_show_the_label_on_the_list_page(on):
    data = ea.current()
    by = {e.nct: e for e in data.entries}
    site = eap.Site({}, {}, [], {}, {"fingerprint": "", "paper_url": "", "release": "26.12"}, False)
    page = eap.page(data, site)
    for nct in LABELLED:
        assert by[nct].label == EARLIER
        assert EARLIER in eap.row(by[nct], site)
        assert nct in page


def test_the_two_with_a_page_show_the_label_in_their_box(on):
    data = ea.current()
    pins = ea.read_pins()
    for nct, (_, _, pages) in LABELLED.items():
        if pages.startswith("None"):
            assert not {e.nct: e for e in data.entries}[nct].disease_ids  # flagged: the list page only
            continue
        disease_id = pins[pages]
        here = eab.Here("disease", (disease_id,), "x", {}, {})
        entries = eab.for_disease(data, disease_id)
        assert nct in {e.nct for e in entries}
        drawn = eab.box(entries, here, data.pin_date)
        row = re.search(r'<li class="eab-row" data-eab-nct="' + nct + r'">.*?</li>', drawn, re.S)
        assert row and f'<span class="eab-roll">{disease_page.esc(EARLIER)}</span>' in row.group(0)


def test_the_three_carry_the_label_in_the_mcp_section(on):
    data = ea.current()
    by = {e.nct: e for e in data.entries}
    for nct in LABELLED:
        assert eam.row(by[nct], named=None)["label"] == EARLIER
    pins = ea.read_pins()
    for nct, (_, _, pages) in LABELLED.items():
        if pages.startswith("None"):
            continue
        disease_id = pins[pages]
        head = {"kind": "disease", "id": disease_id, "name": "x", "url": data_json.SITE + "/x"}
        rows = eam.answer(head, "disease", 0, 200, named=None)["expanded_access"]["rows"]
        assert [r["label"] for r in rows if r["nct_id"] == nct] == [EARLIER]
