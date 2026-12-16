"""Ticket EA1. Expanded access: the pinned data, the decisions file, /expanded-access, the trials line, /corrections.

EXAMPLE (the ticket's checks, each a test below; no network):
- With EXPANDED_ACCESS_ENABLED off, every page and answer is byte for byte today's: /expanded-access is the plain
  404, /trials and /corrections have nothing new, the MCP corrections answer is untouched.
- With it on: 161 records (decisions file v7); no Reject or Look closer id on any page, in any count or in any answer; each Reject on
  /corrections with its reason and 15 Dec 2026, and no names (ticket EAW1); a record not in the decisions file is
  waiting; no sponsor or contact name in the data.
- With it on, the app does not start while moonlight/expanded_access_words.json holds any row (Kashish, 15 Dec 2026):
  no unsigned word can go live.
The browser checks (widths, light and dark, two fonts) are in test_expanded_access_browser_ea1.py.
"""

import csv
import gzip
import hashlib
import json
import pathlib
import re
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "trials1"))
import build_trials  # noqa: E402
import test_words_words1 as words1  # noqa: E402
import trials1_helper as helper  # noqa: E402

from moonlight import api, corrections_page, disease_page, mcp_server, one_search, trials, trials_page  # noqa: E402
from moonlight import expanded_access as ea, expanded_access_page as eap, expanded_access_pins as pins  # noqa: E402
from moonlight import departments as dep, version  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "fixtures" / "expanded_access_ea1"


def _decisions_rows():
    with open(ea.DECISIONS_FILE, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


ROWS = _decisions_rows()
BY_DECISION = {d: {r["Record"] for r in ROWS if r["Final decision"] == d} for d in ea.DECISIONS}
NOT_SHOWN = BY_DECISION[ea.REJECT] | BY_DECISION[ea.LOOK_CLOSER]


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv(ea.SETTING, "1")
    yield
    monkeypatch.delenv(ea.SETTING, raising=False)


def _site(data, listed=None, placed=None, medicines=None, trials_on=False):
    return eap.Site(listed or {}, placed or {}, [(d.slug, d.name) for d in dep.departments()], medicines or {},
                    {"fingerprint": "", "paper_url": "", "release": "26.12"}, trials_on)


def _listed_site(data):
    """Every decided disease page listed, each placed in one department by turns, some in two."""
    slugs = [d.slug for d in dep.departments()]
    ids = sorted({d for e in data.entries for d in e.disease_ids})
    listed = {d: (d.lower().replace("_", "-"), f"name of {d}") for d in ids}
    placed = {d: (slugs[n % 16],) if n % 3 else (slugs[n % 16], slugs[(n + 5) % 16]) for n, d in enumerate(ids)}
    meds = {m: m.lower() for e in data.entries for m in e.medicine_ids}
    return _site(data, listed, placed, meds, trials_on=True)


# ---------------------------------------------------------------- the decisions file decides

def test_the_decisions_file_is_the_v7_file_with_its_180_rows():
    """Expanded_access_decisions_v5.csv, byte for byte (Kashish, 15 Dec 2026: v5 replaces v4), with ticket EADATA1's
    five rows (v7, Harper 16 Dec 2026, Kashish and Sidha's yes on record)."""
    assert hashlib.sha256(ea.DECISIONS_FILE.read_bytes()).hexdigest() == (
        "a5550a1ac44bd50d1381d1fec7a2e9360cb991cc32b0cfc6bb6b57aa410f0ac0")
    assert len(ROWS) == 180
    assert {k: len(v) for k, v in BY_DECISION.items()} == {
        "Include": 144, "Include with flag": 17, "Look closer": 0, "Reject": 19}
    assert len({r["Record"] for r in ROWS}) == 180


def test_161_records_are_shown_and_they_are_exactly_the_included_ones():
    data = ea.current()
    assert len(data.entries) == 161
    assert data.shown_ids() == BY_DECISION[ea.INCLUDE] | BY_DECISION[ea.FLAG]
    assert not data.shown_ids() & NOT_SHOWN


def test_every_shown_record_is_available_or_paused_and_confirmed_within_24_months_of_the_pin_date():
    data = ea.current()
    assert data.pin_date == "2026-12-15"
    for entry in data.entries:
        assert entry.status in ("AVAILABLE", "TEMPORARILY_NOT_AVAILABLE")
        assert 0 <= entry.months <= 24


def test_17_rows_get_the_amber_note_those_confirmed_more_than_12_months_ago():
    data = ea.current()
    assert sum(e.amber for e in data.entries) == 17
    assert all(e.amber == (e.months > 12) for e in data.entries)


def test_the_shown_records_name_157_disease_pages_and_61_medicine_pages():
    data = ea.current()
    assert len({d for e in data.entries for d in e.disease_ids}) == 157
    assert len({m for e in data.entries for m in e.medicine_ids}) == 61


def test_include_with_flag_has_no_page():
    data = ea.current()
    flagged = [e for e in data.entries if e.flagged]
    assert {e.nct for e in flagged} == BY_DECISION[ea.FLAG]
    assert all(not e.disease_ids and not e.medicine_ids for e in flagged)


def _record(nct, status="AVAILABLE", month="2026-11", treatments=("drug x.",), conditions=("thing",)):
    return {"nct_id": nct, "treatments": list(treatments), "conditions": list(conditions), "access_types": [],
            "status": status, "last_confirmed": month, "linked_trials": []}


def _decision(nct, decision=ea.INCLUDE, pages=(), shown="", label=""):
    return ea.Decision(nct, decision, "a reason", shown, label, tuple(pages))


def test_a_flag_record_with_pages_in_the_file_still_gets_none():
    data = ea.build({"NCT00000001": _decision("NCT00000001", ea.FLAG, [("Disease", "Thing")])},
                    {"NCT00000001": _record("NCT00000001")}, {"Disease: Thing": "MONDO_1"}, "2026-12-15")
    assert data.entries[0].disease_ids == ()


def test_a_record_not_in_the_file_is_waiting_and_shown_nowhere():
    records = {"NCT00000001": _record("NCT00000001"), "NCT00000002": _record("NCT00000002")}
    data = ea.build({"NCT00000001": _decision("NCT00000001")}, records, {}, "2026-12-15")
    assert data.shown_ids() == {"NCT00000001"}
    assert "NCT00000002" in data.waiting
    assert ea.state_of("NCT00000002", data) == "waiting"


def test_the_real_current_records_the_file_does_not_name_are_waiting():
    pin_date, records = ea.read_records()
    decided = {r["Record"] for r in ROWS}
    current = {n for n, r in records.items() if r["status"] in ea.SHOWN_STATUSES and r["last_confirmed"]
               and ea.months_before(pin_date, r["last_confirmed"]) <= 24}
    undecided = current - decided
    assert len(undecided) == 24
    data = ea.current()
    assert undecided <= set(data.waiting)
    assert BY_DECISION[ea.LOOK_CLOSER] <= set(data.waiting)
    assert set(data.waiting) == undecided  # v5: no decided record waits; only the 24 the file does not name
    assert len(data.left_out) == 19
    assert all(ea.state_of(n, data) == "left out" for n in BY_DECISION[ea.REJECT])


@pytest.mark.parametrize("status,month,shown", [
    ("AVAILABLE", "2024-12", True), ("AVAILABLE", "2024-11", False),
    ("TEMPORARILY_NOT_AVAILABLE", "2026-12", True), ("NO_LONGER_AVAILABLE", "2026-12", False),
    ("APPROVED_FOR_MARKETING", "2026-12", False)])
def test_only_available_or_paused_records_confirmed_within_24_months(status, month, shown):
    data = ea.build({"NCT00000001": _decision("NCT00000001")},
                    {"NCT00000001": _record("NCT00000001", status, month)}, {}, "2026-12-15")
    assert bool(data.entries) is shown


@pytest.mark.parametrize("month,amber", [("2025-12", False), ("2025-11", True), ("2024-12", True)])
def test_amber_after_12_months(month, amber):
    data = ea.build({"NCT00000001": _decision("NCT00000001")},
                    {"NCT00000001": _record("NCT00000001", month=month)}, {}, "2026-12-15")
    assert data.entries[0].amber is amber


def test_treatment_shown_replaces_the_register_list_and_a_check_label_shows_nothing():
    text = ("#,Record,Title,Final decision,Reason,Treatment shown,Label,Pages to show,Last confirmed,"
            "Changed by MAIN 14,Team note\r\n"
            "1,NCT00000001,t,Include,r,Migalastat,For people who took part in an earlier study.,"
            "\"None (list page, Other)\",2026-11,,\r\n"
            "2,NCT00000002,t,Include,r,,CHECK: someone reads it,Disease: Thing,2026-11,,\r\n")
    decisions = ea.parse_decisions(text)
    records = {"NCT00000001": _record("NCT00000001", treatments=("Migalastat HCl 150 mg", "Migalastat HCl 20 mg")),
               "NCT00000002": _record("NCT00000002", treatments=("a", "b"))}
    data = ea.build(decisions, records, {"Disease: Thing": "MONDO_1"}, "2026-12-15")
    first, second = sorted(data.entries, key=lambda e: e.nct)
    assert first.treatments == ("Migalastat",)
    assert first.label == "For people who took part in an earlier study."
    assert second.label == "" and second.treatments == ("A", "B") and second.disease_ids == ("MONDO_1",)


@pytest.mark.parametrize("raw,shown", [
    ("dichloroacetate.", "Dichloroacetate"), ('"An intermediate protocol."', "An intermediate protocol"),
    ("“quoted” name", "Quoted name"), ("x'y", "Xy"), ("already Fine", "Already Fine"), ("a. b.", "A. b")])
def test_names_get_a_capital_and_lose_a_trailing_full_stop_and_quote_marks(raw, shown):
    assert ea.clean_name(raw) == shown


def test_a_bad_decision_or_a_page_name_with_no_pin_stops_the_app():
    head = ("#,Record,Title,Final decision,Reason,Treatment shown,Label,Pages to show,Last confirmed,"
            "Changed by MAIN 14,Team note\r\n")
    with pytest.raises(ea.DecisionsError):
        ea.parse_decisions(head + "1,NCT00000001,t,Maybe,r,,,,2026-11,,\r\n")
    with pytest.raises(ea.DecisionsError):
        ea.parse_decisions(head + "1,NCT00000001,t,Include,r,,,Protein: X,2026-11,,\r\n")
    with pytest.raises(ea.DecisionsError):
        ea.build({"NCT00000001": _decision("NCT00000001", pages=[("Disease", "Unpinned")])},
                 {"NCT00000001": _record("NCT00000001")}, {}, "2026-12-15")


# ---------------------------------------------------------------- the pinned names -> ids

def test_every_page_name_in_the_decisions_file_is_pinned_once_or_listed_unmatched_and_nothing_else():
    named = {f"{k}: {n}" for d in ea.read_decisions().values() for k, n in d.pages}
    pinned = ea.read_pins()
    unmatched = ea.read_unmatched()
    # v5: Open Targets 26.12 has no disease named Monkeypox (nor mpox, in any synonym): reported, nothing guessed
    assert unmatched == {"Disease: Monkeypox": "no id"}
    assert set(pinned) | set(unmatched) == named and not set(pinned) & set(unmatched)
    assert len(named) == 223 and len(pinned) == 222
    for key, ident in pinned.items():
        if key.startswith("Disease: "):
            assert re.fullmatch(r"[A-Za-z]+_[0-9A-Za-z]+", ident), key
        else:
            assert re.fullmatch(r"CHEMBL\d+", ident), key


def test_the_pin_tool_matches_names_exactly_and_refuses_none_or_two():
    rows = {"Disease": [("MONDO_1", "Fabry disease"), ("MONDO_2", "Twin"), ("MONDO_3", "twin")],
            "Medicine": [("CHEMBL1", "MIGALASTAT")]}
    assert pins.resolve([("Disease", "Fabry Disease"), ("Medicine", "Migalastat")], rows) == {
        "Disease: Fabry Disease": "MONDO_1", "Medicine: Migalastat": "CHEMBL1"}
    with pytest.raises(ValueError, match="Twin"):
        pins.resolve([("Disease", "Twin")], rows)
    with pytest.raises(ValueError, match="Nothing"):
        pins.resolve([("Disease", "Nothing")], rows)
    assert pins.resolve_some([("Disease", "Fabry disease"), ("Disease", "Twin"), ("Disease", "Nothing")], rows) == (
        {"Disease: Fabry disease": "MONDO_1"}, {"Disease: Nothing": "no id", "Disease: Twin": "MONDO_2, MONDO_3"})


def test_an_unmatched_name_gets_no_page_and_the_record_keeps_its_other_pages():
    decision = _decision("NCT00000001", pages=[("Disease", "Thing"), ("Disease", "Nothing")])
    data = ea.build({"NCT00000001": decision}, {"NCT00000001": _record("NCT00000001")},
                    {"Disease: Thing": "MONDO_1"}, "2026-12-15", unmatched=["Disease: Nothing"])
    assert data.entries[0].disease_ids == ("MONDO_1",)
    with pytest.raises(ea.DecisionsError, match="Nothing"):
        ea.build({"NCT00000001": decision}, {"NCT00000001": _record("NCT00000001")},
                 {"Disease: Thing": "MONDO_1"}, "2026-12-15")
    tecovirimat = {e.nct: e for e in ea.current().entries}["NCT02080767"]
    assert tecovirimat.disease_names == ("Smallpox",) and tecovirimat.medicine_ids


# ---------------------------------------------------------------- the pinned register file

def test_the_pinned_file_keeps_only_the_named_fields_and_no_names_of_people_or_sponsors():
    data = json.loads(ea.RECORDS_FILE.read_text(encoding="utf-8"))
    assert data["read_date"] == "2026-12-15" and data["counts"]["records"] == len(data["records"]) == 1082
    for record in data["records"]:
        assert tuple(record) == ea.RECORD_KEYS
    text = ea.RECORDS_FILE.read_text(encoding="utf-8")
    for word in ("sponsor\"", "Sponsor\"", "contact", "officials", "locations", "facility", "briefTitle", "email",
                 "phone"):
        assert word not in text.split('"records"')[1], word


SPONSOR_WORDS = FIXTURES / "sponsor_words.json"
COMMON_WORDS = ("inc", "ltd", "llc", "the", "of", "and", "therapeutics", "pharma", "biosciences", "foundation")


def _words(text):
    """The words of a name: runs of letters and digits, casefolded, each with two or more letters."""
    return {w for w in (part.casefold() for part in re.findall(r"[^\W_]+", text)) if sum(c.isalpha() for c in w) >= 2}


def _name_words(text):
    """The words of a treatment name that can count as a sponsor word: as _words, but a word directly followed by
    digits, with or without a hyphen (ITM-11, DBV712), or by a hyphen and a single letter (Orca-T), is part of a
    product code and does not count (Kashish, 15 Dec 2026)."""
    return {m.group(0).casefold() for m in re.finditer(r"[^\W_]+", text)
            if sum(c.isalpha() for c in m.group(0)) >= 2 and not re.match(PRODUCT_CODE, text[m.end():])}


PRODUCT_CODE = r"-?\d|-[^\W\d_](?![^\W_])"


def _hash(word):
    return hashlib.sha256(word.encode("utf-8")).hexdigest()


def test_no_shown_treatment_name_holds_a_word_of_its_records_sponsor_name():
    """MAIN 14: no shown treatment name may contain any word of two or more letters from its record's sponsor name,
    other than common words. The sponsor words are kept as hashes only (fixtures/expanded_access_ea1)."""
    sponsors = json.loads(SPONSOR_WORDS.read_text(encoding="utf-8"))["records"]
    assert set(sponsors) == {r["Record"] for r in ROWS}
    common = {_hash(w) for w in COMMON_WORDS}
    found = []
    for entry in ea.current().entries:
        theirs = set(sponsors[entry.nct]) - common
        for name in entry.treatments:
            if {_hash(w) for w in _name_words(name)} & theirs:
                found.append(f"{entry.nct}: {name}")
    assert not found, found


def test_the_sponsor_word_check_catches_a_sponsor_word_and_lets_common_words_through():
    common = {_hash(w) for w in COMMON_WORDS}
    theirs = {_hash(w) for w in _words("Hope Biosciences, Inc.")} - common
    assert {_hash(w) for w in _words("HB-adMSCs - Hope Biosciences stem cells")} & theirs
    assert not {_hash(w) for w in _words("Adipose derived stem cells (Biosciences Inc)")} & theirs
    assert _words("ITM-11 and 5 mg, 2 x") == {"itm", "and", "mg"}
    # a sponsor word directly followed by digits is part of a product code and does not count
    assert _name_words("ITM-11") == set() and _name_words("ITM11 by ITM") == {"itm11", "by", "itm"}
    assert _name_words("Orca-T") == set() and _name_words("ITM -11") == {"itm"}
    assert _name_words("Orca-Tx") == {"orca", "tx"} and _name_words("Orca T") == {"orca"}


def test_the_build_keeps_no_sponsor_contact_person_or_location_name():
    study = json.loads((FIXTURES / "study_with_people.json").read_text(encoding="utf-8"))
    record = build_trials.expanded_access_record(study)
    assert tuple(record) == build_trials.EXPANDED_ACCESS_KEYS
    flat = json.dumps(record)
    for name in ("Acme Pharma", "Jane Example", "Pat Official", "Springfield", "Example Hospital",
                 "jane@example.org", "A Title Naming Acme"):
        assert name not in flat, name
    assert record == {"nct_id": "NCT09999999", "treatments": ["Drug X", "Placebo"], "conditions": ["Thing"],
                      "access_types": ["individual", "treatment"], "status": "AVAILABLE",
                      "last_confirmed": "2026-11", "linked_trials": []}


def test_the_build_asks_the_register_for_no_name_field():
    for field in build_trials.EXPANDED_ACCESS_FIELDS + build_trials.EXPANDED_ACCESS_LINK_FIELDS:
        assert not re.search(r"sponsor|contact|official|location|title|responsible", field, re.I), field


def test_the_build_links_trials_and_writes_the_same_file_twice(tmp_path):
    study = json.loads((FIXTURES / "study_with_people.json").read_text(encoding="utf-8"))
    linking = [{"protocolSection": {"identificationModule": {"nctId": "NCT01111111"},
                                    "statusModule": {"expandedAccessInfo": {"hasExpandedAccess": True,
                                                                            "nctId": "NCT09999999"}}}},
               {"protocolSection": {"identificationModule": {"nctId": "NCT00000222"},
                                    "statusModule": {"expandedAccessInfo": {"hasExpandedAccess": True,
                                                                            "nctId": "NCT09999999"}}}}]
    interventional = {"protocolSection": {"identificationModule": {"nctId": "NCT01111111"},
                                          "designModule": {"studyType": "INTERVENTIONAL"}}}
    content = build_trials.expanded_access_file([study, interventional], linking, {"apiVersion": "2"}, "2026-12-15")
    assert [r["nct_id"] for r in content["records"]] == ["NCT09999999"]
    assert content["records"][0]["linked_trials"] == ["NCT00000222", "NCT01111111"]
    one, two = tmp_path / "a.json", tmp_path / "b.json"
    build_trials.write_expanded_access(one, content)
    build_trials.write_expanded_access(two, content)
    assert one.read_bytes() == two.read_bytes()
    assert json.loads(one.read_text(encoding="utf-8")) == content


def test_offline_the_build_reads_only_its_saved_pages(tmp_path):
    study = json.loads((FIXTURES / "study_with_people.json").read_text(encoding="utf-8"))
    calls = []

    class Fake:
        def json(self, url):
            calls.append(url)
            if "version" in url:
                return {"apiVersion": "2.0.5", "dataTimestamp": "2026-12-14T10:00:04"}
            if "EXPANDED_ACCESS" in url:
                return {"studies": [study]}
            return {"studies": []}

    out = tmp_path / "ea.json"
    build_trials.build_expanded_access(tmp_path / "cache", False, Fake(), out, "2026-12-15")
    first = out.read_bytes()
    assert len(calls) == 3
    build_trials.build_expanded_access(tmp_path / "cache", True, Fake(), out, "2026-12-15")
    assert out.read_bytes() == first and len(calls) == 3
    with pytest.raises(FileNotFoundError):
        build_trials.build_expanded_access(tmp_path / "empty", True, Fake(), out, "2026-12-15")


def test_the_trials_file_still_leaves_expanded_access_out():
    study = json.loads((FIXTURES / "study_with_people.json").read_text(encoding="utf-8"))
    rows, counts = build_trials.sort_rows(["NCT09999999"], [study])
    assert rows == [] and counts["dropped_expanded_access"] == 1


# ---------------------------------------------------------------- the list page

def test_the_page_draws_every_shown_record_and_no_other(on):
    data = ea.current()
    page = eap.page(data, _listed_site(data))
    found = set(re.findall(r'href="https://clinicaltrials.gov/study/(NCT\d{8})"', page))
    assert found == data.shown_ids() and len(found) == 161
    for nct in NOT_SHOWN | set(data.waiting):
        assert nct not in page, nct


def test_counts_are_the_shown_records_only(on):
    data = ea.current()
    page = eap.page(data, _site(data))
    assert '<div class="ea-number" data-ea-big>161</div>' in page  # EA7b: the filter counts it
    assert "records shown here, each listed as available." in page
    # with no department known, every record is under Other: one section of 161
    # EA7b (MAIN 14): the count sits in the fold's bar
    assert re.search(r'<h2 id="other-h">Other</h2><span class="ea-cnt"><b data-ea-n>161</b>', page)


def test_sections_chips_and_counts_agree(on):
    data = ea.current()
    site = _listed_site(data)
    page = eap.page(data, site)
    groups = eap.sections(data, site)
    for slug, name, entries in groups:
        assert f'<a class="ea-chip" href="#{slug}"><b>{name}</b> <span>{len(entries)}</span></a>' in page
        assert f'<section class="ea-sec" id="{slug}"' in page
    other = [e for e in data.entries if not eap.departments_of(e, site)]
    assert {e.nct for e in other} == {e.nct for e in data.entries if not e.disease_ids}


def test_a_row_has_its_five_parts_and_the_rollover_and_amber_lines(on):
    data = ea.current()
    by = {e.nct: e for e in data.entries}
    site = _listed_site(data)
    roll = eap.row(by["NCT06173024"], site)
    assert "For people who took part in an earlier study." in roll and "Confirmed December 2026" in roll
    old = eap.row(by["NCT06048081"], site)
    assert "Confirmed September 2025 <span class=\"ea-am\">over a year ago</span>" in old
    assert re.search(r"\.ea-am\{[^}]*white-space:nowrap", eap.CSS)
    assert '<a href="/medicine/chembl' in old
    none = eap.row(by["NCT02632994"], site)  # v6 names its treatment; the register says nothing of who it covers
    assert "Study drugs from earlier trials" in none and "Not given in the record" in none
    many = ea.build({"NCT00000001": _decision("NCT00000001")},
                    {"NCT00000001": _record("NCT00000001", treatments=("a1", "b2", "c3", "d4"))}, {}, "2026-12-15")
    assert "and 2 more" in eap.row(many.entries[0], site)  # no record in v6 has more than two treatments
    held = eap.row(by["NCT05959239"], site)  # a CHECK: label shows nothing
    assert "ea-roll" not in held and "CHECK" not in held


def test_every_row_is_in_the_page_with_scripts_off_and_the_filter_is_not_drawn_without_them(on):
    data = ea.current()
    page = eap.page(data, _site(data))
    assert page.count('class="ea-row"') == 161
    assert '<div class="ea-filter" id="ea-filter" hidden role="search">' in page
    assert 'f.hidden=false' in eap.SCRIPT


def test_the_page_carries_the_safety_line_and_is_indexable(on):  # ticket EA5: was noindex
    data = ea.current()
    page = eap.page(data, _site(data))
    assert "For learning and research exploration, not medical advice." in page
    assert '<meta name="robots" content="index">' in page and "noindex" not in page


# ---------------------------------------------------------------- /corrections

def test_each_reject_is_on_corrections_with_its_reason_and_the_date_and_no_names(on):
    page = corrections_page.page_html()
    reasons = {r["Record"]: r["Reason"] for r in ROWS if r["Final decision"] == ea.REJECT}
    for nct, reason in reasons.items():
        row = re.search(r'<tr class="row">((?:(?!</tr>).)*' + nct + r'.*?)</tr>', page, re.S)
        assert row, nct
        text = row.group(1)
        assert "15 Dec 2026" in text
        assert not any(name in text for name in ("Sidha", "Kashish", "Shreshth"))  # ticket EAW1: no names
        assert disease_page.esc(reason) in text
        assert f"https://clinicaltrials.gov/study/{nct}" in text
    for nct in BY_DECISION[ea.LOOK_CLOSER]:
        assert nct not in page


def test_off_corrections_is_byte_for_byte_and_on_adds_only_the_19_rows(monkeypatch):
    monkeypatch.delenv(ea.SETTING, raising=False)
    off = corrections_page.page_html()
    assert "xpanded access" not in off
    monkeypatch.setenv(ea.SETTING, "1")
    on_page = corrections_page.page_html()
    rows = re.findall(r'<tr class="row">(?:(?!</tr>).)*Expanded access record.*?</tr>\n', on_page, re.S)
    assert len(rows) == 19
    stripped = on_page
    for row in rows:
        stripped = stripped.replace(row, "", 1)
    assert stripped == off


def test_the_mcp_corrections_answer_holds_no_expanded_access_record(on):
    rows = corrections_page.rows()
    text = json.dumps([r.__dict__ for r in rows])
    for nct in NOT_SHOWN | ea.current().shown_ids():
        assert nct not in text
    assert "corrections_page.rows()" in (ROOT / "moonlight" / "mcp_server.py").read_text(encoding="utf-8")


def test_no_answer_reads_the_expanded_access_data():
    # Ticket EA3 (Kashish's order, 15 Dec 2026) puts the records in two MCP answers, behind this switch: mcp_server.py
    # reads them only through moonlight/expanded_access_mcp.py (tested in test_expanded_access_mcp_ea3.py).
    for name in ("mcp_server", "data_json", "claim_check", "mcp_service"):
        source = (ROOT / "moonlight" / f"{name}.py").read_text(encoding="utf-8")
        if name == "mcp_server":
            source = source.replace("expanded_access_mcp", "")
        assert "expanded_access" not in source, name


# ---------------------------------------------------------------- the words gate

def _word_constants():
    """Every public word constant of expanded_access_page, found the way WORDS1 finds them."""
    import ast
    found = {}
    source = (ROOT / "moonlight" / "expanded_access_page.py").read_text(encoding="utf-8")
    for node in ast.parse(source).body:
        names = [t.id for t in node.targets if isinstance(t, ast.Name)] if isinstance(node, ast.Assign) else []
        for n in names:
            if not re.fullmatch(r"_?[A-Z][A-Z0-9_]*", n) or words1.SKIP_NAME.search(n):
                continue
            for ptr, text in words1._flat("", getattr(eap, n)):
                if words1._is_word(text):
                    found[f"expanded_access_page.{n}{ptr}"] = text
    return found


NOT_LINES = ("These are records in a public register. They are not offers of treatment.",
             "A record says a company or hospital may provide a treatment outside a trial. It does not say who would be "
             "accepted.",
             "Moonlight cannot tell you whether a record is still open.",
             "Only a doctor can ask for it for their patient.")


def test_every_word_is_signed_in_words_json_and_the_holding_file_is_empty():
    """Ticket EAW1: the page's words signed by Shreshth 2026-12-15, and its four "What this does not mean" lines
    signed by Kashish 2026-12-15, are all in words.json; expanded_access_words.json holds no row."""
    assert json.loads(eap.WORDS_FILE.read_text(encoding="utf-8")) == [] and eap.unsigned_rows() == []
    assert eap.NOT_LINES == NOT_LINES
    signed = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))
              if r["key"].startswith("expanded_access_page.")}
    assert {k: r["text"] for k, r in signed.items()} == _word_constants()
    lines = {f"expanded_access_page.NOT_LINES/{n}" for n in range(4)}
    assert lines <= set(signed)
    for key, r in signed.items():
        assert (r["signed_by"], r["signed_on"]) == (("Kashish" if key in lines else "Shreshth"), "2026-12-15"), key
    assert "expanded_access_page.DECIDED_BY" not in signed and not hasattr(eap, "DECIDED_BY")


def test_with_the_switch_on_the_app_does_not_start_while_any_word_is_unsigned(on, monkeypatch, tmp_path):
    held = tmp_path / "expanded_access_words.json"
    held.write_text(json.dumps([{"key": "expanded_access_page.X", "file": "moonlight/expanded_access_page.py",
                                 "text": "A word not signed yet", "signed_by": "UNSIGNED", "signed_on": ""}]))
    monkeypatch.setattr(eap, "WORDS_FILE", held)
    assert eap.unsigned_rows()
    with pytest.raises(RuntimeError, match="unsigned"):
        eap.check_words()
    with pytest.raises(RuntimeError, match="unsigned"):
        with TestClient(api.app):
            pass


def test_with_the_switch_off_the_unsigned_words_stop_nothing(monkeypatch):
    monkeypatch.delenv(ea.SETTING, raising=False)
    calls = []
    monkeypatch.setattr(eap, "check_words", lambda: calls.append(1))
    with TestClient(api.app) as client:
        assert client.get("/expanded-access").status_code == 404
    assert calls == []


def test_an_empty_words_file_lets_the_switch_on(on, monkeypatch, tmp_path):
    empty = tmp_path / "words.json"
    empty.write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(eap, "WORDS_FILE", empty)
    eap.check_words()  # no error


# ---------------------------------------------------------------- the routes

@pytest.fixture
def site(tmp_path, monkeypatch):
    file, pages = tmp_path / "trials.sqlite", tmp_path / "pages.sqlite"
    helper.write_trials(file)
    helper.write_pages(pages)
    monkeypatch.setattr(version, "FINGERPRINT", "abcdef012345")
    monkeypatch.setattr(api, "_trials", trials.Trials.open(file))
    opened = disease_page.Pages.open(pages)
    monkeypatch.setattr(api, "_pages", opened)
    monkeypatch.setattr(api, "_old_search", one_search.Names.build(opened, None, None, ()))
    monkeypatch.delenv("HOME_V2_ENABLED", raising=False)
    monkeypatch.delenv(dep.SETTING, raising=False)
    monkeypatch.setenv(trials_page.SETTING, "1")
    monkeypatch.setattr(api, "_today", lambda: __import__("datetime").date(2026, 12, 8))
    trials_page.forget()
    yield TestClient(api.app, follow_redirects=False)
    trials_page.forget()


def test_off_the_address_is_the_plain_404_of_an_address_the_site_never_had(site, monkeypatch):
    monkeypatch.delenv(ea.SETTING, raising=False)
    never = site.get("/never-had-this-address")
    answer = site.get("/expanded-access")
    assert answer.status_code == 404 == never.status_code
    assert answer.content == never.content


def test_off_trials_is_byte_for_byte_and_on_adds_only_the_one_line(site, monkeypatch):
    monkeypatch.delenv(ea.SETTING, raising=False)
    off = site.get("/trials").text
    assert "expanded-access" not in off and "xpanded access" not in off
    monkeypatch.setenv(ea.SETTING, "1")
    monkeypatch.setattr(eap, "unsigned_rows", lambda: [])  # as once Shreshth has signed
    on_page = site.get("/trials").text
    assert on_page.count(eap.trials_line()) == 1
    assert on_page.replace(eap.trials_line(), "") == off
    assert eap.trials_line() + '<section class="t-band">' in on_page
    assert "expanded-access" not in site.get("/trials/multiple-sclerosis").text


def test_on_the_route_draws_the_page_and_no_hidden_id(site, monkeypatch):
    monkeypatch.setenv(ea.SETTING, "1")
    monkeypatch.setattr(eap, "unsigned_rows", lambda: [])  # as once Shreshth has signed
    answer = site.get("/expanded-access")
    assert answer.status_code == 200 and "X-Robots-Tag" not in answer.headers  # ticket EA5
    assert answer.text.count('class="ea-row"') == 161
    for nct in NOT_SHOWN | set(ea.current().waiting):
        assert nct not in answer.text
    assert '<a href="/trials">' in answer.text  # the gold band, since /trials is live here


def test_on_the_route_refuses_while_words_are_unsigned(site, monkeypatch):
    monkeypatch.setenv(ea.SETTING, "1")
    monkeypatch.setattr(eap, "unsigned_rows", lambda: [{"key": "expanded_access_page.X", "text": "A word"}])
    with pytest.raises(RuntimeError, match="unsigned"):
        site.get("/expanded-access")


def test_the_homepage_and_web_index_are_untouched():
    index = (ROOT / "web" / "index.html").read_text(encoding="utf-8").lower()
    assert "expanded-access" not in index and "expanded access" not in index
    assert "expanded_access" not in (ROOT / "moonlight" / "home_page.py").read_text(encoding="utf-8")
    # home_v3.py draws the Expanded access card since pass EXP1c (Kashish, 15 Dec 2026), only with the switch on:
    # tests/test_home_expanded_access_exp1c.py.


def test_the_route_itself_does_no_sitemap_work():  # ticket EA5: the sitemap part is its own route
    source = (ROOT / "moonlight" / "api.py").read_text(encoding="utf-8")
    assert "sitemap" not in source[source.index("def expanded_access_route"):][:600]


# ---------------------------------------------------------------- the five signed reasons

def test_the_five_leave_out_reasons_are_signed_by_shreshth_in_words_json():
    from moonlight import corrections_page
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    assert corrections_page.EXPANDED_ACCESS_REASONS == (
        "Reads as a study, not an offer of access", "A device, not a medicine",
        "Written for one patient, not open to others", "The record names two different diseases",
        "Left out on a person's reading")
    for n, text in enumerate(corrections_page.EXPANDED_ACCESS_REASONS):
        row = rows[f"corrections_page.EXPANDED_ACCESS_REASONS/{n}"]
        assert (row["text"], row["signed_by"], row["signed_on"]) == (text, "Shreshth", "2026-12-15")
    unsigned = {r["text"] for r in eap.unsigned_rows()}
    assert not unsigned & set(corrections_page.EXPANDED_ACCESS_REASONS)


def _left_out_data(reason):
    nct = "NCT09999998"
    decision = ea.Decision(nct, ea.REJECT, reason, "", "", ())
    return ea.build({nct: decision}, {nct: _record(nct)}, {}, "2026-12-15")


def test_a_left_out_reason_that_is_not_one_of_the_five_stops_the_app():
    eap.check_reasons(_left_out_data("A device, not a medicine"))
    with pytest.raises(RuntimeError, match="NCT09999998"):
        eap.check_reasons(_left_out_data("A device"))
    with pytest.raises(RuntimeError):
        eap.corrections_rows(_left_out_data("Reads like a regular study, not expanded access"))


# ---------------------------------------------------------------- ticket EA5: indexed, canonical, in the sitemap

def _sitemap_dir(tmp_path, monkeypatch):
    (tmp_path / "sitemap.xml").write_text('<?xml version="1.0"?><sitemapindex xmlns="x"></sitemapindex>')
    monkeypatch.setenv("SITEMAP_ENABLED", "on")
    monkeypatch.setenv("SITEMAP_DIR", str(tmp_path))


def _locs(xml):
    return re.findall(r"<loc>([^<]*)</loc>", xml)


def test_ea5_the_page_names_its_canonical_address_and_asks_to_be_indexed(site, monkeypatch):
    monkeypatch.setenv(ea.SETTING, "1")
    monkeypatch.setattr(eap, "unsigned_rows", lambda: [])
    answer = site.get("/expanded-access")
    assert answer.status_code == 200
    assert answer.text.count('<link rel="canonical" href="https://moonlightclues.com/expanded-access">') == 1
    assert '<meta name="robots" content="index">' in answer.text and "noindex" not in answer.text
    assert "X-Robots-Tag" not in answer.headers
    assert eap.CANONICAL == "https://moonlightclues.com/expanded-access"


def test_ea5_off_the_address_stays_the_plain_404_and_no_sitemap_part(site, monkeypatch, tmp_path):
    monkeypatch.delenv(ea.SETTING, raising=False)
    _sitemap_dir(tmp_path, monkeypatch)
    assert site.get("/expanded-access").status_code == 404
    assert site.get("/sitemap-expanded-access.xml").status_code == 404
    assert "expanded-access" not in site.get("/sitemap.xml").text


def test_ea5_on_the_part_lists_only_expanded_access_and_the_index_names_it(site, monkeypatch, tmp_path):
    monkeypatch.setenv(ea.SETTING, "1")
    _sitemap_dir(tmp_path, monkeypatch)
    part = site.get("/sitemap-expanded-access.xml")
    assert part.status_code == 200 and part.headers["content-type"].startswith("application/xml")
    assert _locs(part.text) == ["https://moonlightclues.com/expanded-access"]
    index = site.get("/sitemap.xml").text
    assert _locs(index).count("https://moonlightclues.com/sitemap-expanded-access.xml") == 1


def test_ea5_the_part_needs_the_sitemap_switch_too(site, monkeypatch, tmp_path):
    monkeypatch.setenv(ea.SETTING, "1")
    _sitemap_dir(tmp_path, monkeypatch)
    monkeypatch.delenv("SITEMAP_ENABLED")
    assert site.get("/sitemap-expanded-access.xml").status_code == 404


def test_ea5_the_ea4_addresses_are_in_no_sitemap(site, monkeypatch, tmp_path):
    """/expandedaccess and /expanded-access/<department> are real 301s while on, and are in no sitemap file."""
    monkeypatch.setenv(ea.SETTING, "1")
    monkeypatch.setattr(eap, "unsigned_rows", lambda: [])
    _sitemap_dir(tmp_path, monkeypatch)
    data = ea.current()
    drawn = [slug for slug, _, _ in eap.sections(data, api._ea_site(data))]
    assert drawn  # there is at least one department section to name
    assert site.get("/expandedaccess").status_code == 301
    for slug in drawn:
        assert site.get(f"/expanded-access/{slug}").status_code == 301
    texts = [eap.sitemap_text(), site.get("/sitemap-expanded-access.xml").text, site.get("/sitemap.xml").text]
    for text in texts:
        for loc in _locs(text):
            assert "/expandedaccess" not in loc and "/expanded-access/" not in loc, loc
        for slug in drawn:
            assert f"expanded-access/{slug}" not in text
    assert [loc for loc in _locs(texts[1])] == ["https://moonlightclues.com/expanded-access"]


def test_ea5_the_part_text_holds_one_address_only():
    assert _locs(eap.sitemap_text()) == ["https://moonlightclues.com/expanded-access"]


def test_ea5_both_deploy_files_turn_the_switch_on_and_say_who():
    for name in ("service.yaml", "mcp-service.yaml"):
        text = (ROOT / "deploy" / name).read_text(encoding="utf-8")
        assert re.search(r'- name: EXPANDED_ACCESS_ENABLED\n\s+value: "1"', text), name
        assert "turned on live by Sidha, 15 Dec 2026" in text, name
