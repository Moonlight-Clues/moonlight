"""Ticket 3.47. A hand list of abbreviations for the search (W34).

Desk row 116: typing "DCMP" found nothing. Open Targets holds "DCM", not
"DCMP", for dilated cardiomyopathy, and a search for "DCMP" returns only
measurement entries, which the search hides.

Saved files only, no network. The answers in fixtures/abbreviations_3_47/
were read from the live Open Targets API (data 26.09) with the search's own
query. Open Targets is replaced at fetch._post_json, Gemini at
translate._gemini_request. Any real HTTP call is an error.
"""

import json
import pathlib
import re
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import abbreviations, api, fetch, translate

import old1_pages  # ticket OLD1

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "fixtures" / "abbreviations_3_47"

DCM_ID = "MONDO_0005021"
DCM_NAME = "dilated cardiomyopathy"
W34 = "DCMP is a short name for dilated cardiomyopathy."


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))



EMPTY_ANSWER = {"data": {"search": {"total": 0, "hits": []}}}


def is_retry_of_empty(text, saved_for):
    """Ticket 3.60. True for the two retry searches (" syndrome", " disease"
    added) of a text whose own saved search holds zero hits. Nothing else."""
    for ending in (" syndrome", " disease"):
        if text.endswith(ending):
            own = saved_for(text[: -len(ending)])
            if own.exists() and not load(own)["data"]["search"]["hits"]:
                return True
    return False


def fake_post_json(body):
    """Stands in for fetch._post_json: the saved answer for this question."""
    assert set(body) == {"query", "variables"}
    variables = body["variables"]
    if "diseaseId" in variables:
        assert variables["diseaseId"] == DCM_ID
        return load(SAVED / "disease_mondo_0005021.response.json")
    saved = SAVED / f"search_{variables['text'].strip().lower()}.response.json"
    if is_retry_of_empty(variables["text"],
                         lambda own: SAVED / f"search_{own.strip().lower()}.response.json"):
        return EMPTY_ANSWER
    assert saved.exists(), f"no saved search for {variables['text']!r}"
    return load(saved)


def gemini_says_nothing(method, path, body=None, timeout=None):
    if method == "GET":
        return 200, {"models": [{"name": "models/gemini-3.5-flash",
                                 "supportedGenerationMethods": ["generateContent"]}]}
    return 200, {"candidates": [{"content": {"parts": [{"text": "[]"}]}}]}


@pytest.fixture(autouse=True)
def offline(tmp_path, monkeypatch):
    monkeypatch.setenv("MOONLIGHT_CACHE_DIR", str(tmp_path))
    translate.forget_everything()
    api.forget_visitors()
    with patch("moonlight.fetch._post_json", side_effect=fake_post_json), \
            patch("requests.request", side_effect=AssertionError("network used")), \
            patch("requests.post", side_effect=AssertionError("network used")), \
            patch("requests.get", side_effect=AssertionError("network used")), \
            patch("requests.sessions.Session.request",
                  side_effect=AssertionError("network used")):
        yield
    translate.forget_everything()


@pytest.fixture
def client():
    return TestClient(api.app)


def search_json(client, words):
    with patch("moonlight.translate._gemini_request", side_effect=gemini_says_nothing), \
            old1_pages.old_box():  # ticket OLD1: the old box reads a saved pages file
        response = client.get("/api/search", params={"q": words})
    assert response.status_code == 200
    return response.json()


def without_the_list():
    """Today's search: the same code with the abbreviation list empty."""
    return patch("moonlight.abbreviations.by_hand", return_value={})


# ---- the list ----

def test_the_list_loads_with_one_entry_dcmp():
    entries = abbreviations.by_hand()
    assert "DCMP" in entries  # ticket 3.65: found by its own key; the list is not counted
    assert entries["DCMP"].disease_id == DCM_ID
    assert entries["DCMP"].source == "Feedback desk row 116"


def test_every_id_in_the_list_has_the_disease_id_format():
    for entry in abbreviations.by_hand().values():
        assert re.fullmatch(r"[A-Za-z]+_\d+", entry.disease_id)


def test_every_entry_has_a_source_note_and_a_capital_abbreviation():
    raw = load(ROOT / "moonlight" / "abbreviations.json")
    for row in raw:
        assert set(row) == {"abbreviation", "disease_id", "source"}
        assert row["source"].strip()
        assert row["abbreviation"] == row["abbreviation"].strip().upper()


@pytest.mark.parametrize("bad", [
    [{"abbreviation": "DCMP", "disease_id": "not an id", "source": "x"}],
    [{"abbreviation": "DCMP", "disease_id": DCM_ID, "source": ""}],
    [{"abbreviation": "dcmp", "disease_id": DCM_ID, "source": "x"}],
    [{"abbreviation": "DCMP", "disease_id": DCM_ID}],
    [{"abbreviation": "DCMP", "disease_id": DCM_ID, "source": "x", "extra": 1}],
    [{"abbreviation": "DCMP", "disease_id": DCM_ID, "source": "x"},
     {"abbreviation": "DCMP", "disease_id": DCM_ID, "source": "y"}],
    {"DCMP": DCM_ID},
])
def test_a_badly_written_list_is_refused(bad):
    with patch("moonlight.abbreviations._read", return_value=bad):
        with pytest.raises(ValueError):
            abbreviations.by_hand()


# ---- the search ----

@pytest.mark.parametrize("typed", ["DCMP", "dcmp", " DCMP "])
def test_dcmp_finds_dilated_cardiomyopathy_first(typed):
    found = fetch.search_matches(typed)
    assert found[0].disease.id == DCM_ID
    assert found[0].disease.name == DCM_NAME
    assert [m.disease.id for m in found].count(DCM_ID) == 1


@pytest.mark.parametrize("typed", ["DCMP", "dcmp", " DCMP "])
def test_dcmp_api_has_w34_under_the_result(client, typed):
    data = search_json(client, typed)
    assert data["matches"][0] == {"id": DCM_ID, "name": DCM_NAME}
    assert data["short_names"] == {DCM_ID: W34}


def test_the_measurement_filter_still_hides_the_measurements_for_dcmp():
    ids = [m.disease.id for m in fetch.search_matches("DCMP")]
    assert ids == [DCM_ID]


def test_the_line_is_built_from_the_list_so_a_new_entry_gets_the_same_line(client):
    new = [{"abbreviation": "DCMP", "disease_id": DCM_ID, "source": "x"}]
    with patch("moonlight.abbreviations._read", return_value=new):
        assert search_json(client, "dcmp")["short_names"] == {DCM_ID: W34}


def test_dcm_behaves_exactly_as_today(client):
    mine = search_json(client, "DCM")
    with without_the_list():
        today = search_json(client, "DCM")
    assert mine == today
    assert "short_names" not in mine
    assert fetch.search_matches("DCM") == _today("DCM")


def test_an_unknown_text_behaves_exactly_as_today(client):
    mine = search_json(client, "XQZP")
    with without_the_list():
        today = search_json(client, "XQZP")
    assert mine == today
    assert mine["matches"] == [] and "short_names" not in mine
    assert fetch.search_matches("XQZP") == _today("XQZP") == []


def _today(text):
    with without_the_list():
        return fetch.search_matches(text)
