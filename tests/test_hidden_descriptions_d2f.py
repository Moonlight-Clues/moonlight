"""Ticket D2-F. Fragile X syndrome's Open Targets description is hidden by hand.

Kashish's decision 5 A (3 Dec 2026): Open Targets' description of fragile X
holds an outdated term inside the protein's former name. A hand list,
moonlight/hidden_descriptions.json, names the diseases whose description is
not shown. Nothing is rewritten. "Also called" and everything else stays.

No network. The real disease records come from the 26.09 proof cut
(tests/fixtures/pages_p4); the loader's refusals are tested on made-up rows.
"""

import datetime
import importlib.util
import json
import lzma
import pathlib
import re
import sqlite3
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_page, engine, fetch, ot_copy, trials

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures" / "pages_p4"
CUT = FIX / "proof_cut_26_09.sqlite.xz"
LIVE = FIX / "live_answers.json.gz"
LIST = ROOT / "moonlight" / "hidden_descriptions.json"

FRAGILE_X = "MONDO_0010383"
PAH = "MONDO_0015924"
SLUGS = {FRAGILE_X: "fragile-x-syndrome", PAH: "pulmonary-arterial-hypertension"}
SOURCE_LINE = "Source: Open Targets"
REASON = "outdated term in the source text"
TODAY = datetime.date(2026, 12, 3)


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P4 = _load("build_pages")

ENTRY = {"id": "HD-001", "disease_id": FRAGILE_X, "reason": REASON, "date": "2026-12-03"}


# ------------------------------------------------------------ the hand list

def read_real():
    return json.loads(LIST.read_text(encoding="utf-8"))


def test_the_real_list_holds_one_entry_for_fragile_x_with_its_reason_and_date():
    assert read_real() == [ENTRY]
    assert engine.hidden_description_ids() == {FRAGILE_X}


def ids_from(entries):
    with patch.object(engine, "_read_hidden_descriptions", return_value=entries):
        return engine.hidden_description_ids()


def test_an_entry_written_right_is_read():
    assert ids_from([ENTRY, {**ENTRY, "id": "HD-002", "disease_id": "MONDO_1"}]) == {FRAGILE_X, "MONDO_1"}
    assert ids_from([]) == set()


@pytest.mark.parametrize("broken", [
    {k: v for k, v in ENTRY.items() if k != "reason"},     # no reason
    {**ENTRY, "reason": ""},                                # an empty reason
    {**ENTRY, "reason": "   "},                             # a blank reason
    {k: v for k, v in ENTRY.items() if k != "date"},
    {k: v for k, v in ENTRY.items() if k != "id"},
    {k: v for k, v in ENTRY.items() if k != "disease_id"},
    {**ENTRY, "date": "3 Dec 2026"},                        # not a real ISO date
    {**ENTRY, "date": "2026-02-30"},
    {**ENTRY, "disease_id": ""},
    {**ENTRY, "extra": "a fifth thing"},
    {**ENTRY, "reason": 5},
    "MONDO_0010383",
])
def test_an_entry_not_written_exactly_right_stops_the_list(broken):
    with pytest.raises(ValueError):
        ids_from([broken])


def test_a_disease_or_an_id_written_twice_stops_the_list():
    with pytest.raises(ValueError):
        ids_from([ENTRY, {**ENTRY, "id": "HD-002"}])
    with pytest.raises(ValueError):
        ids_from([ENTRY, {**ENTRY, "disease_id": "MONDO_1"}])


def test_a_list_that_is_not_a_list_stops():
    with pytest.raises(ValueError):
        ids_from({"id": "HD-001"})


def test_the_app_checks_the_list_when_it_starts():
    broken = [{k: v for k, v in ENTRY.items() if k != "reason"}]
    with patch.object(engine, "_read_hidden_descriptions", return_value=broken):
        with pytest.raises(ValueError):
            with TestClient(api.app):
                pass


def test_the_list_follows_the_append_and_no_delete_rule_like_the_others():
    from hand_ids import IDENTITY, hand_list_entries
    snapshot = json.loads((ROOT / "fixtures" / "hand_lists_snapshot.json").read_text(encoding="utf-8"))
    assert IDENTITY["hidden_descriptions"] == ("id",)
    assert snapshot["hidden_descriptions"] == [{"id": "HD-001"}]
    assert [e["id"] for e in hand_list_entries("hidden_descriptions")] == ["HD-001"]


# ------------------------------------------------- the description is held back

def about(disease_id, description="A made-up description.", names=("also known as X",)):
    """What _about_json sends for a made-up disease record."""
    from moonlight.records import Disease
    return api._about_json(Disease(id=disease_id, name="a disease", description=description,
                                   also_called=tuple(names)))


def test_a_disease_on_the_list_sends_no_description_and_no_source_but_keeps_its_names():
    sent = about(FRAGILE_X)
    assert sent == {"description": "", "source": None, "also_called": ["also known as X"]}


def test_a_disease_not_on_the_list_is_sent_as_before():
    assert about(PAH) == {"description": "A made-up description.", "source": "Open Targets",
                          "also_called": ["also known as X"]}


# ---------------------- the real 26.09 records, through both render paths and pages.sqlite

@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("d2f")
    cut = folder / "proof_cut.sqlite"
    cut.write_bytes(lzma.decompress(CUT.read_bytes()))
    out = folder / "pages.sqlite"
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(fetch, "_post_json", fetch._post_json)
        mp.setattr(fetch, "_send", fetch._send)
        mp.setenv(ot_copy.FILE_ENV, str(cut))
        try:
            P4.build(cut, out, sorted(SLUGS.items()), workers=1, log=lambda line: None)
        finally:
            P4.stop_app()
            ot_copy.forget()
            api.forget_answers()
    return {"cut": cut, "pages": out}


def facts_in(pages, disease_id):
    lite = sqlite3.connect(pages)
    try:
        (facts,) = lite.execute("select facts from page where id = ?", (disease_id,)).fetchone()
    finally:
        lite.close()
    return json.loads(facts)


def test_the_open_targets_copy_does_hold_a_description_for_fragile_x(built):
    """The reason for the ticket is real: without the list, the page would show one."""
    lite = sqlite3.connect(built["cut"])
    (text,) = lite.execute("select description from disease where id = ?", (FRAGILE_X,)).fetchone()
    lite.close()
    assert text.strip()


def test_pages_sqlite_holds_no_description_for_fragile_x_but_keeps_its_names(built):
    about_fx = facts_in(built["pages"], FRAGILE_X)["about_disease"]
    assert about_fx["description"] == "" and about_fx["source"] is None
    assert about_fx["also_called"]  # "Also called" stays
    assert facts_in(built["pages"], FRAGILE_X)["disease"]["id"] == FRAGILE_X


def test_pages_sqlite_still_holds_pahs_description(built):
    about_pah = facts_in(built["pages"], PAH)["about_disease"]
    assert len(about_pah["description"]) > 100
    assert about_pah["source"] == "Open Targets"


@pytest.fixture
def site(built, monkeypatch):
    live = P4.saved_live(LIVE)

    def door(body):
        if body["query"] in P4.LIVE_ASKED or body["query"].startswith("query Drugs("):
            return live(body)
        raise AssertionError("asked live: " + body["query"][:60])

    monkeypatch.setenv(ot_copy.FILE_ENV, str(built["cut"]))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_post_json", door)
    monkeypatch.setattr(fetch, "_send", P4.refuse_http)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(built["pages"]))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(api, "_today", lambda: TODAY)
    monkeypatch.delenv(api.REDIRECT_SETTING, raising=False)
    yield TestClient(api.app, follow_redirects=False)
    ot_copy.forget()
    api.forget_answers()


def tag(page, element_id):
    return re.search(rf'<\w+\b[^>]*\bid="{element_id}"[^>]*>', page).group(0)


def visible_description_box(page):
    """True when the page would show a description box (not hidden)."""
    return " hidden" not in tag(page, "disease-about")


def test_the_server_page_of_fragile_x_has_no_description_block_and_no_source_line(site):
    r = site.get("/disease/fragile-x-syndrome")
    assert r.status_code == 200
    page = r.text
    assert not visible_description_box(page)
    assert re.search(r'id="disease-description"[^>]*>\s*</p>', page)  # empty
    assert 'class="about described"' not in page
    assert " hidden" not in tag(page, "disease-also-called")
    assert 'class="also-called">Also called: ' in page


def test_the_server_page_of_pah_keeps_its_description_and_source(site):
    page = site.get("/disease/pulmonary-arterial-hypertension").text
    assert visible_description_box(page)
    assert 'class="about described"' in page
    assert SOURCE_LINE in page


def test_an_old_pages_sqlite_row_that_still_holds_the_description_is_not_shown(built):
    """A file built before the list existed: the server page still holds it back."""
    pages = disease_page.Pages.open(built["pages"])
    lite = sqlite3.connect(built["pages"])
    lite.row_factory = sqlite3.Row
    row = dict(lite.execute("select * from page where id = ?", (FRAGILE_X,)).fetchone())
    lite.close()
    facts = json.loads(row["facts"])
    facts["about_disease"]["description"] = "A made-up old description."
    facts["about_disease"]["source"] = "Open Targets"
    page = disease_page.render({**row, "facts": facts, "proteins": json.loads(row["proteins"])}, pages.record)
    assert "A made-up old description." not in page
    assert not visible_description_box(page)
    assert 'class="also-called">Also called: ' in page


def test_the_live_api_of_fragile_x_sends_no_description(built, monkeypatch):
    """The browser's path (web/index.html reads /api/clues): same hand list."""
    monkeypatch.setattr(fetch, "_post_json", fetch._post_json)
    monkeypatch.setattr(fetch, "_send", fetch._send)
    monkeypatch.setenv(ot_copy.FILE_ENV, str(built["cut"]))
    try:
        P4.start_app(built["cut"])
        sent = api.clues(FRAGILE_X)["about_disease"]
        sent_pah = api.clues(PAH)["about_disease"]
    finally:
        P4.stop_app()
        ot_copy.forget()
        api.forget_answers()
    assert sent["description"] == "" and sent["source"] is None and sent["also_called"]
    assert sent_pah["description"] and sent_pah["source"] == "Open Targets"
