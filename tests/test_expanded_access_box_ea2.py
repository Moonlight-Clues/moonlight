"""Ticket EA2. The expanded access box on disease and medicine pages, and the trial-card row (EXP1 canvas, EXP1c).

EXAMPLE (the ticket's checks, each a test below; no network):
- On a disease page the box sits directly under Recruiting now, closed; on a medicine page, above the tabs.
- It is drawn even when no trial is recruiting, and not drawn when the page has no record.
- The safety block comes first. Then compact rows: treatment, disease, who the record covers, last confirmed month,
  register link. Three rows, then "Show all {n}", a second fold that opens with scripts off.
- Cancer gets the wide-group line. "Temporarily not available ({n})" is its own heading (a fixture record: no real
  record is in that state on 15 Dec 2026).
- A row on a disease page leads with that page's disease; no name links to the page it is on; "Treatment shown"
  replaces the register's list; the rollover label and the amber words are the list page's.
- The trial card of a trial a drawn record links to gets "An expanded access record is linked to this trial", linking to
  the box; a record that is not drawn gives no row.
- Switch off: every page byte for byte. Left-out and waiting ids appear nowhere.
- Every new word is UNSIGNED in moonlight/expanded_access_words.json.
The browser checks (320, 390, 768, light and dark, Inter and a wide font) are in
test_expanded_access_box_browser_ea2.py.
"""

import ast
import dataclasses
import json
import pathlib
import re
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "trials1"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper as med3_site  # noqa: E402  (tests/med3/helper.py: real pages for the 18 proof diseases)
import test_words_words1 as words1  # noqa: E402
import trials1_helper as helper  # noqa: E402

from moonlight import api, disease_page, fetch, medicine_page, ot_copy, trials, trials_page, version  # noqa: E402
from moonlight import departments as dep  # noqa: E402
from moonlight import expanded_access as ea, expanded_access_box as box, expanded_access_page as eap  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
NSCLC, CANCER, MENINGIOMA, FABRY = "MONDO_0005233", "MONDO_0004992", "MONDO_0016642", "MONDO_0010526"
DUPILUMAB, ZOLBETUXIMAB = "CHEMBL2108675", "CHEMBL2109427"
MS, EMPTY = helper.MS, helper.EMPTY
PAH, EPILEPSY = helper.PAH, "MONDO_0005027"   # two of the 18 proof diseases, drawn as real pages
pytestmark = med3_site.MARKS  # the hand lists on, as the proof pages are built
MED_RECORD = {"release": "26.09", "copy_built": "2026-11-20T00:00:00Z", "trials_checked": "2026-12-03"}


def _not_shown():
    data = ea.current()
    return {item.nct for item in data.left_out} | set(data.waiting)


def _entry(nct, disease_ids=(), names=None, medicine_ids=(), status=ea.AVAILABLE, months=2, label="",
           linked=(), treatments=("Treatment X",), access=("individual",)):
    """A made-up shown record, in EA1's own Entry shape."""
    month = ea.month_index("2026-12") - months
    return ea.Entry(nct=nct, treatments=tuple(treatments), conditions=("Condition from the register",),
                    access_types=tuple(access), status=status, confirmed=f"{month // 12}-{month % 12 + 1:02d}",
                    months=months, label=label, disease_ids=tuple(disease_ids),
                    disease_names=tuple(names or [f"name {d}" for d in disease_ids]), medicine_ids=tuple(medicine_ids),
                    linked_trials=tuple(linked), flagged=False)


def _data(*entries):
    return ea.Data("2026-12-15", tuple(entries), ("NCT09999998",), ())


DEPARTMENTS = {d.slug: d.name for d in dep.departments()}   # as api.py hands them in


def _here(page_id, name, kind="disease", diseases=None, medicines=None):
    return box.Here(kind, (page_id,), name, diseases or {}, medicines or {}, DEPARTMENTS)


def _in(fragment, cls):
    return re.findall(rf'<li class="{cls}"', fragment)


def _base_disease_page():
    """A disease page's Recruiting now ending and tabs, enough for the box to find its place."""
    return ("<html><head></head><body><nav class=\"tabs\"></nav><section id=\"recruiting-panel\">"
            + box._recruiting_end + "<section id=\"panel-approved\"></section></body></html>")


# ---------------------------------------------------------------- which records a page draws

def test_a_disease_page_draws_the_records_whose_decided_pages_name_it_and_no_other():
    data = ea.current()
    drawn = box.for_disease(data, NSCLC)
    assert len(drawn) == 8
    assert all(NSCLC in e.disease_ids for e in drawn)
    assert [e.nct for e in drawn] == [e.nct for e in data.entries if NSCLC in e.disease_ids]  # newest first


def test_a_medicine_page_draws_the_records_naming_it_or_one_of_its_forms():
    data = ea.current()
    assert {e.nct for e in box.for_medicine(data, [DUPILUMAB])} == {"NCT04776694", "NCT06631677"}
    assert box.for_medicine(data, ["CHEMBL0000001"]) == []


def test_no_left_out_or_waiting_record_is_on_any_page_box_or_trial_row():
    data = ea.current()
    hidden = _not_shown()
    assert hidden
    diseases = {d for e in data.entries for d in e.disease_ids}
    listed = {d: (d.lower().replace("_", "-"), f"name of {d}") for d in diseases}
    for disease_id in diseases:
        drawn = box.box(box.for_disease(data, disease_id), _here(disease_id, "x", diseases=listed), data.pin_date)
        assert drawn and not any(nct in drawn for nct in hidden), disease_id
    for medicine_id in {m for e in data.entries for m in e.medicine_ids}:
        drawn = box.box(box.for_medicine(data, [medicine_id]), _here(medicine_id, "x", "medicine"), data.pin_date)
        assert drawn and not any(nct in drawn for nct in hidden), medicine_id
    shown_trials = {t for e in data.entries for t in e.linked_trials}
    rows = "".join(f'<li class="t-row"><div class="t-top"><span class="t-nct">{t}</span></div><div class="t-foot">'
                   f'</div></li>' for t in sorted(shown_trials | hidden))
    page = box.with_trial_rows("<html><head></head><body>" + rows + "</body></html>", data, "", listed)
    assert not any(nct in page.split("</head>")[1].replace(f'"t-nct">{nct}<', "") for nct in hidden)


# ---------------------------------------------------------------- the box

def test_no_record_no_box_and_the_page_is_unchanged():
    page = _base_disease_page()
    assert box.box([], _here(MS, "Multiple sclerosis"), "2026-12-15") == ""
    assert box.with_disease_box(page, _data(_entry("NCT00000101", [CANCER])), MS, "x", {}, {}) == page
    assert box.with_medicine_box(page, _data(_entry("NCT00000101", [CANCER])), ["CHEMBL1"], "x", {}, {}) == page


def test_the_box_is_closed_under_recruiting_now_with_the_safety_block_first():
    data = ea.current()
    page = box.with_disease_box(_base_disease_page(), data, NSCLC, "Non-small cell lung carcinoma", {}, {})
    drawn = page[page.index('<details class="eab"'):]
    assert page.index(box._recruiting_end) + len(box._recruiting_end) == page.index('<details class="eab"')
    assert re.match(r'<details class="eab" id="expanded-access"[^>]*>', drawn)  # no "open": closed
    inner = drawn[drawn.index('<div class="eab-in">') + len('<div class="eab-in">'):]
    assert inner.startswith(
        '<p class="eab-safe"><b>These are records in a public register. They are not offers of treatment.</b> '
        "A record says a company or hospital has told ClinicalTrials.gov that it may provide a treatment that is "
        "still being studied, outside a trial. It does not say who would be accepted. It may no longer be open. "
        "Only a doctor can ask for it for their patient.</p>")
    assert "8 records, not offers." in drawn
    assert page.count('<style id="eab-css">') == 1 and page.count(box.SCRIPT) == 1


def test_three_rows_then_show_all_as_a_second_fold_that_holds_every_other_row():
    data = ea.current()
    drawn = box.box(box.for_disease(data, NSCLC), _here(NSCLC, "Non-small cell lung carcinoma"), data.pin_date)
    first, rest = drawn.split('<details class="eab-all"', 1)
    assert len(_in(first, "eab-row")) == 3 and len(_in(rest, "eab-row")) == 5
    assert "Showing 3 of 8." in rest and "Show all 8" in rest and "Showing 8 of 8." not in rest  # EA7b
    assert '<summary class="eab-more">' in rest  # a <details>: it opens with scripts off


def test_a_box_of_three_or_fewer_has_no_second_fold():
    data = ea.current()
    for disease_id, n in ((MENINGIOMA, 1), (FABRY, 2)):
        drawn = box.box(box.for_disease(data, disease_id), _here(disease_id, "x"), data.pin_date)
        assert len(_in(drawn, "eab-row")) == n and "eab-all" not in drawn
    assert box.COUNT_ONE in box.box(box.for_disease(data, MENINGIOMA), _here(MENINGIOMA, "x"), data.pin_date)


def test_each_row_has_its_five_parts():
    data = ea.current()
    entry = box.for_disease(data, MENINGIOMA)[0]
    drawn = box.row(entry, _here(MENINGIOMA, "Meningioma"))
    assert re.fullmatch(r'<li class="eab-row" data-eab-nct="NCT\d{8}"><div class="eab-med">.*</div>'
                        r'<div class="eab-dis">.*</div><div class="eab-who">.*</div><div class="eab-date">'
                        r'Confirmed \w+ \d{4}.*</div><a class="eab-nct" href="https://clinicaltrials.gov/study/'
                        r'NCT\d{8}" rel="noopener" target="_blank">NCT\d{8} <span aria-hidden="true">↗</span></a></li>',
                        drawn)
    assert eap.WHO["individual"] in drawn


def test_the_temporarily_not_available_heading_from_a_fixture_record():
    """No real record is listed as temporarily not available on 15 Dec 2026, so this one is made up."""
    assert not any(not e.available for e in ea.current().entries)
    paused = _entry("NCT00000201", [MS], status=ea.TEMPORARILY)
    only = box.box([paused], _here(MS, "Multiple sclerosis"), "2026-12-15")
    assert box.COUNT_NONE in only
    assert '<h3 class="eab-temp-h">Temporarily not available (1)</h3>' in only
    assert only.index("eab-safe") < only.index("eab-temp-h")
    mixed = [_entry(f"NCT0000030{i}", [MS]) for i in range(2)] + [paused]
    drawn = box.box(mixed, _here(MS, "Multiple sclerosis"), "2026-12-15")
    assert "2 records, not offers." in drawn
    available, temporary = drawn.split('<div class="eab-temp">')
    assert len(_in(available, "eab-row")) == 2 and len(_in(temporary, "eab-row")) == 1 and "NCT00000201" in temporary


def test_temporarily_not_available_gets_its_own_three_rows_and_fold():
    paused = [_entry(f"NCT0000040{i}", [MS], status=ea.TEMPORARILY) for i in range(5)]
    drawn = box.box(paused, _here(MS, "Multiple sclerosis"), "2026-12-15")
    assert "Temporarily not available (5)" in drawn and "Show all 5" in drawn
    assert 'id="expanded-access-temporary-all"' in drawn


def test_the_wide_group_line_is_on_cancer_only():
    data = ea.current()
    cancer = box.box(box.for_disease(data, CANCER), _here(CANCER, "Cancer"), data.pin_date)
    # the signed words (Shreshth, 2026-12-15): {name} is the page's own name; MAIN 14: the second one in lower case
    line = ("Cancer is a wide group. Records written for one kind of cancer are on that disease&#x27;s page and in the "
            "list, under Oncology.")
    assert f'<p class="eab-wide">{line}</p>' in cancer
    assert cancer.index("eab-wide") > cancer.index("eab-row")  # after the rows, as on the board
    assert "eab-wide" not in box.box(box.for_disease(data, NSCLC), _here(NSCLC, "x"), data.pin_date)
    assert "eab-wide" not in box.box([_entry("NCT00000501", [CANCER], medicine_ids=["C1"])],
                                     _here("C1", "Cancer", "medicine"), data.pin_date)


def test_the_wide_line_keeps_the_first_name_as_it_is_and_lowers_the_second():
    # MAIN 14 (PR 531): "Records written for one kind of cancer...", the first {name} unchanged.
    here = _here(CANCER, "Cancer")
    drawn = box.wide_line(here)
    assert drawn.startswith('<p class="eab-wide">Cancer is a wide group. ')
    assert "one kind of cancer are on" in drawn and "one kind of Cancer" not in drawn
    assert drawn.count("Cancer") == 1 and drawn.count("cancer") == 1


def test_the_wide_list_names_real_departments_and_a_wrong_one_stops_the_app(monkeypatch):
    box.check(DEPARTMENTS)
    monkeypatch.setattr(box, "WIDE", {CANCER: "no-such-department"})
    with pytest.raises(RuntimeError, match="no-such-department"):
        box.check(DEPARTMENTS)


def test_a_disease_page_row_leads_with_the_page_disease_and_never_links_to_it():
    entry = _entry("NCT00000601", ["MONDO_A", MS, "MONDO_B"], ["A name", "multiple sclerosis", "B name"])
    listed = {"MONDO_A": ("a-name", "A name"), MS: ("multiple-sclerosis", "Multiple sclerosis"),
              "MONDO_B": ("b-name", "B name")}
    cell = box.disease_cell(entry, _here(MS, "Multiple sclerosis", diseases=listed))
    assert cell == ('<span class="eab-own">Multiple sclerosis</span>; <a href="/disease/a-name">A name</a> '  # EA7b
                    '<span class="eab-mu">and 1 more</span>')
    assert "/disease/multiple-sclerosis" not in box.box([entry], _here(MS, "Multiple sclerosis", diseases=listed),
                                                        "2026-12-15")


def test_a_medicine_page_never_links_a_treatment_to_itself():
    entry = _entry("NCT00000701", [MS], medicine_ids=[DUPILUMAB], treatments=["Dupilumab"])
    meds = {DUPILUMAB: "dupilumab"}
    on_disease = box.row(entry, _here(MS, "Multiple sclerosis", medicines=meds))
    assert '<a href="/medicine/dupilumab">Dupilumab</a>' in on_disease
    on_itself = box.row(entry, box.Here("medicine", (DUPILUMAB, "CHEMBL_SALT"), "Dupilumab", {}, meds))
    assert "/medicine/" not in on_itself and ">Dupilumab<" in on_itself


def test_treatment_shown_from_the_decisions_file_replaces_the_register_list():
    data = ea.current()
    entry = next(e for e in data.entries if e.nct == "NCT07238062")
    assert entry.treatments == ("HB-adMSCs (adipose-derived stem cells)",)
    drawn = box.box(box.for_disease(data, entry.disease_ids[0]), _here(entry.disease_ids[0], "x"), data.pin_date)
    assert "HB-adMSCs (adipose-derived stem cells)" in drawn


def test_the_rollover_label_and_the_amber_words_are_the_list_pages():
    data = ea.current()
    labelled = next(e for e in data.entries if e.label)
    assert f'<span class="eab-roll">{labelled.label}</span>' in box.row(labelled, _here("x", "x"))
    old = next(e for e in data.entries if e.amber)
    assert f'<span class="eab-am">{eap.OLD}</span>' in box.row(old, _here("x", "x"))
    fresh = next(e for e in data.entries if not e.amber)
    assert "eab-am" not in box.row(fresh, _here("x", "x"))


def test_the_source_line_and_the_list_page_link():
    data = ea.current()
    drawn = box.box(box.for_disease(data, MENINGIOMA), _here(MENINGIOMA, "x"), data.pin_date)
    assert ("Checked on 15 December 2026. A record not confirmed in two years is "
            "left out.") in drawn
    assert f'<a class="eab-idx" href="/expanded-access">The expanded access list <span aria-hidden="true">→</span></a>' in drawn


# ---------------------------------------------------------------- the trial-card row

def _trial_list(*ncts):
    rows = "".join(f'<li class="t-row"><div class="t-top"><span class="t-nct">{n}</span><span class="t-phase">'
                   f'Phase 2</span></div><div class="t-title">T</div><div class="t-foot"><a class="t-link" href="#">'
                   f'x</a></div></li>' for n in ncts)
    return f"<html><head></head><body><ol>{rows}</ol></body></html>"


def test_the_trial_card_row_is_only_on_a_trial_a_drawn_record_links_to():
    listed = {MS: ("multiple-sclerosis", "Multiple sclerosis")}
    data = _data(_entry("NCT00000801", [MS], linked=["NCT00000001"]),
                 _entry("NCT00000802", [MS], status=ea.TEMPORARILY, linked=["NCT00000002"]),
                 _entry("NCT00000803", [], linked=["NCT00000003"]))      # on no page: not drawn, no row
    page = box.with_trial_rows(_trial_list("NCT00000001", "NCT00000002", "NCT00000003", "NCT00000004"), data, MS,
                               listed)
    cards = re.findall(r'(?s)<li class="t-row">.*?</li>', page)
    assert box.trial_row("available", "/disease/multiple-sclerosis#expanded-access") in cards[0]
    assert "Listed as temporarily not available. A register record, not an offer." in cards[1] and "/disease/multiple-sclerosis#expanded-access" in cards[1]
    assert "t-ea" not in cards[2] and "t-ea" not in cards[3]
    assert cards[0].index("t-ea") < cards[0].index("t-foot")  # above the card's foot, as on the board
    assert page.count('<style id="eab-css">') == 1 and box.SCRIPT not in page


def test_a_trial_list_with_no_linked_trial_is_unchanged():
    page = _trial_list("NCT00000009")
    assert box.with_trial_rows(page, _data(_entry("NCT00000801", [MS], linked=["NCT00000001"])), MS,
                               {MS: ("multiple-sclerosis", "x")}) == page


def test_the_disease_box_carries_its_linked_trials_for_the_recruiting_rows():
    data = _data(_entry("NCT00000901", [MS], linked=["NCT00000001"]),
                 _entry("NCT00000902", [MS], status=ea.TEMPORARILY, linked=["NCT00000002", "NCT00000001"]))
    drawn = box.box(box.for_disease(data, MS), _here(MS, "x"), data.pin_date)
    trials_attr = re.search(r'data-eab-trials="([^"]*)"', drawn).group(1)
    assert json.loads(trials_attr.replace("&quot;", '"')) == {"NCT00000001": "available", "NCT00000002": "temporary"}


# ---------------------------------------------------------------- the routes

@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """pages.sqlite for MED3's 18 proof diseases, so real disease pages are drawn."""
    return med3_site.build_pages(tmp_path_factory.mktemp("ea2"))


@pytest.fixture
def site(built, tmp_path, monkeypatch):
    """Real disease pages (the proof diseases) and the /trials tests' trials file, in which pulmonary arterial
    hypertension has 3 recruiting trials and epilepsy none."""
    cut, pages = built
    file = tmp_path / "trials.sqlite"
    helper.write_trials(file)
    monkeypatch.setenv(ot_copy.FILE_ENV, str(cut))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", med3_site.P4.refuse_http)
    monkeypatch.setattr(version, "FINGERPRINT", "abcdef012345")
    monkeypatch.setattr(api, "_trials", trials.Trials.open(file))
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(pages))
    monkeypatch.delenv("HOME_V2_ENABLED", raising=False)
    monkeypatch.delenv(dep.SETTING, raising=False)
    monkeypatch.delenv(ea.SETTING, raising=False)
    monkeypatch.setenv(trials_page.SETTING, "1")
    monkeypatch.setattr(api, "_today", lambda: __import__("datetime").date(2026, 12, 8))
    trials_page.forget()
    yield TestClient(api.app, follow_redirects=False)
    trials_page.forget()
    ot_copy.forget()
    api.forget_answers()


PAH_TRIAL = "NCT00000110"   # "PAH phase 3" in the /trials tests' trials file, recruiting
SCENE = _data(_entry("NCT00000951", [PAH], ["pulmonary arterial hypertension"], linked=[PAH_TRIAL],
                     label="For people who took part in an earlier study."),
              _entry("NCT00000952", [EPILEPSY], ["epilepsy"]))


def _switch_on(monkeypatch, data=SCENE):
    monkeypatch.setenv(ea.SETTING, "1")
    monkeypatch.setattr(eap, "unsigned_rows", lambda: [])  # as once Shreshth has signed
    monkeypatch.setattr(ea, "current", lambda: data)


ADDRESSES = ("/disease/pulmonary-arterial-hypertension", "/disease/pulmonary-arterial-hypertension?tab=trials",
             "/disease/epilepsy", "/disease/breast-cancer", "/disease/crohn-disease", "/disease/schizophrenia?tab=approved",
             "/trials/pulmonary-arterial-hypertension", "/trials/breast-cancer", "/trials?country=Spain", "/trials")


def test_switch_off_every_page_is_byte_for_byte(site, monkeypatch):
    off = {a: site.get(a).content for a in ADDRESSES}
    monkeypatch.setattr(ea, "current", lambda: (_ for _ in ()).throw(AssertionError("read while off")))
    again = {a: site.get(a).content for a in ADDRESSES}
    assert off == again
    assert not any(b"expanded-access" in body or b'class="eab' in body or b"t-ea" in body for body in off.values())


class _Medicines:
    """medicines.sqlite's reader, as the medicine route uses it, for two made-up medicines."""
    record = MED_RECORD

    def __init__(self):
        self.rows = {"dupilumab": medicine_page.row_for_tests(id=DUPILUMAB, slug="dupilumab", name="Dupilumab"),
                     "plain": medicine_page.row_for_tests(id="CHEMBL1", slug="plain", name="Plain")}

    def by_slug(self, slug):
        return self.rows.get(slug)

    def form_ids(self, medicine_id):
        return [medicine_id]


@pytest.fixture
def medicines(site, monkeypatch):
    monkeypatch.setenv(api.MEDICINE_PAGES_SETTING, "1")
    monkeypatch.setattr(api, "_medicines", _Medicines())
    return site


def test_switch_off_a_medicine_page_is_byte_for_byte(medicines, monkeypatch):
    off = {a: medicines.get(a).content for a in ("/medicine/dupilumab", "/medicine/plain")}
    monkeypatch.setattr(ea, "current", lambda: (_ for _ in ()).throw(AssertionError("read while off")))
    assert {a: medicines.get(a).content for a in off} == off
    assert not any(b"expanded-access" in body for body in off.values())


def test_on_the_disease_page_gets_the_box_and_only_adds(site, monkeypatch):
    off = site.get("/disease/pulmonary-arterial-hypertension").text
    _switch_on(monkeypatch)
    on = site.get("/disease/pulmonary-arterial-hypertension").text
    drawn = on[on.index('<details class="eab"'):on.index("</details>", on.index('<div class="eab-in">')) + 10]
    assert "NCT00000951" in drawn and "NCT00000952" not in drawn
    assert on.replace(drawn, "").replace(f'<style id="eab-css">{box.CSS}</style>', "").replace(box.SCRIPT, "") == off
    assert on.index('id="recruiting-panel"') < on.index('id="expanded-access"') < on.index('id="panel-approved"')


def test_on_the_box_is_drawn_when_no_trial_is_recruiting(site, monkeypatch):
    _switch_on(monkeypatch)
    page = site.get("/disease/epilepsy").text
    assert 'id="recruiting-panel" aria-labelledby="recruiting-heading" hidden' in page
    assert 'id="expanded-access"' in page and "NCT00000952" in page


def test_on_a_page_with_no_record_is_unchanged(site, monkeypatch):
    off = site.get("/disease/breast-cancer").content
    _switch_on(monkeypatch)
    assert site.get("/disease/breast-cancer").content == off


def test_on_the_trial_list_gets_the_row_on_the_linked_card_only(site, monkeypatch):
    off = site.get("/trials/pulmonary-arterial-hypertension").text
    _switch_on(monkeypatch)
    on = site.get("/trials/pulmonary-arterial-hypertension").text
    row = box.trial_row("available", "/disease/pulmonary-arterial-hypertension#expanded-access")
    assert on.count(row) == 1
    card = re.search(r'(?s)<li class="t-row"><div class="t-top"><span class="t-nct">NCT00000110</span>.*?</li>',
                     on).group(0)
    assert row in card
    assert on.replace(row, "").replace(f'<style id="eab-css">{box.CSS}</style>', "") == off
    assert "t-ea" not in site.get("/trials/breast-cancer").text


def test_on_the_medicine_page_gets_the_box_above_the_tabs(medicines, monkeypatch):
    plain_off = medicines.get("/medicine/plain").content
    _switch_on(monkeypatch, ea.build(ea.read_decisions(), ea.read_records()[1], ea.read_pins(), "2026-12-15",
                                     ea.read_unmatched()))
    on = medicines.get("/medicine/dupilumab").text
    drawn = on[on.index('id="expanded-access"'):on.index(box._medicine_tabs)]
    assert drawn.count('class="eab-row"') == 2 and "/medicine/" not in drawn
    assert "NCT04776694" in drawn and "NCT06631677" in drawn
    assert medicines.get("/medicine/plain").content == plain_off   # no record: not drawn, unchanged


def test_on_with_unsigned_words_a_page_with_a_record_refuses(site, monkeypatch, tmp_path):
    held = tmp_path / "expanded_access_words.json"   # every word is signed today, so hold one unsigned row
    held.write_text(json.dumps([{"key": "expanded_access_box.X", "file": "moonlight/expanded_access_box.py",
                                 "text": "A word not signed yet", "signed_by": "UNSIGNED", "signed_on": ""}]))
    monkeypatch.setattr(eap, "WORDS_FILE", held)
    monkeypatch.setenv(ea.SETTING, "1")
    monkeypatch.setattr(ea, "current", lambda: SCENE)
    with pytest.raises(RuntimeError, match="unsigned"):
        site.get("/disease/pulmonary-arterial-hypertension")


# ---------------------------------------------------------------- the words

def _word_constants():
    found = {}
    source = (ROOT / "moonlight" / "expanded_access_box.py").read_text(encoding="utf-8")
    for node in ast.parse(source).body:
        names = [t.id for t in node.targets if isinstance(t, ast.Name)] if isinstance(node, ast.Assign) else []
        for n in names:
            if not re.fullmatch(r"_?[A-Z][A-Z0-9_]*", n) or words1.SKIP_NAME.search(n):
                continue
            for ptr, text in words1._flat("", getattr(box, n)):
                if words1._is_word(text):
                    found[f"expanded_access_box.{n}{ptr}"] = text
    return found


def test_the_box_module_holds_no_word_of_its_own_and_the_holding_file_is_empty():
    # Its words are expanded_access_box_words.py's (signed) and the list page's (signed); none is left unsigned.
    assert _word_constants() == {}
    assert json.loads(eap.WORDS_FILE.read_text(encoding="utf-8")) == []


def test_the_unsigned_words_are_not_in_words_json():
    rows = json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))
    assert not [r for r in rows if r["key"].startswith("expanded_access_box.")]


def test_the_signed_words_are_in_words_json_signed_by_shreshth_and_not_in_the_holding_file():
    from moonlight import expanded_access_box_words as signed
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    expected = {"COUNT_ONE": "1 record, not an offer.", "COUNT_MANY": "{n} records, not offers.",
                "COUNT_NONE": "None listed as available now.", "LIST_LINK": "The expanded access list",
                "WIDE_LINE": "{name} is a wide group. Records written for one kind of {name} are on that disease's "
                             "page and in the list, under {department}.",
                "TRIAL_ROW": "An expanded access record is linked to this trial",
                "TRIAL_UNDER": "{status}. A register record, not an offer.",
                "STATUS_AVAILABLE": "Listed as available", "STATUS_TEMPORARY": "Listed as temporarily not available"}
    for name, text in expected.items():
        assert getattr(signed, name) == text
        row = rows[f"expanded_access_box_words.{name}"]
        assert (row["text"], row["signed_by"], row["signed_on"]) == (text, "Shreshth", "2026-12-15")
    holding = {r["text"] for r in json.loads(eap.WORDS_FILE.read_text(encoding="utf-8"))}
    assert not holding & set(expected.values())


SAFETY = {"K1": "These are records in a public register. They are not offers of treatment.",
          "K2": "A record says a company or hospital has told ClinicalTrials.gov that it may provide a treatment that "
                "is still being studied, outside a trial.",
          "K3": "It does not say who would be accepted. It may no longer be open.",
          "K8": "Only a doctor can ask for it for their patient."}


def test_the_safety_lines_are_in_words_json_signed_by_kashish_and_not_in_the_holding_file():
    from moonlight import expanded_access_box_words as signed
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    for name, text in SAFETY.items():
        assert getattr(signed, name) == text
        row = rows[f"expanded_access_box_words.{name}"]
        assert (row["text"], row["signed_by"], row["signed_on"]) == (text, "Kashish", "2026-12-15")
    holding = json.loads(eap.WORDS_FILE.read_text(encoding="utf-8"))
    assert not [r for r in holding if r["file"] == "moonlight/expanded_access_box.py" and r["text"] in SAFETY.values()]


def test_the_list_page_lines_are_pr_530s_and_untouched():
    # PR 530 signs the list page's four "What this does not mean" lines (Kashish 2026-12-15); EA2 leaves them alone.
    assert not hasattr(__import__("moonlight.expanded_access_box_words").expanded_access_box_words, "K4")
    assert eap.NOT_LINES[0] == SAFETY["K1"] and eap.NOT_LINES[3] == SAFETY["K8"] and len(eap.NOT_LINES) == 4


def test_the_box_uses_the_list_pages_signed_title_heading_and_checked_line_and_holds_nothing_unsigned():
    assert json.loads(eap.WORDS_FILE.read_text(encoding="utf-8")) == [] and eap.unsigned_rows() == []
    signed = {r["key"]: r["signed_by"] for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    for key in ("TITLE", "TEMPORARY_HEADING", "CHECKED"):
        assert signed[f"expanded_access_page.{key}"] == "Shreshth"
    for name in ("BOX_TITLE", "TEMPORARY_HEADING", "SOURCE_LINE"):
        assert not hasattr(box, name)
