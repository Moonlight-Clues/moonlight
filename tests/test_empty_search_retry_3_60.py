"""Ticket 3.60. The empty-search retry.

"fragile X" gets zero hits from Open Targets, though "fragile X syndrome" and
"FXS" find the disease. Only when Open Targets returns zero hits for the typed
text, the search asks once more with " syndrome" added, and if that is also
zero, once more with " disease" added. The first non-empty retry goes through
the same filters as any answer. Any search with at least one hit is as before.

Saved files only, no network. The answers in fixtures/empty_search_retry_3_60/
were read from the live Open Targets API with the search's own query.
Open Targets is replaced at fetch._post_json. Any real HTTP call is an error.
"""

import json
import pathlib
from unittest.mock import patch

import pytest

from moonlight import fetch

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAVED = ROOT / "fixtures" / "empty_search_retry_3_60"

FRAGILE_X = ("MONDO_0010383", "fragile X syndrome")


class OpenTargets:
    """Stands in for fetch._post_json and writes down the words asked."""

    def __init__(self):
        self.asked = []

    def __call__(self, body):
        assert set(body) == {"query", "variables"}
        text = body["variables"]["text"]
        self.asked.append(text)
        saved = SAVED / f"search_{text.strip().lower().replace(' ', '_')}.response.json"
        assert saved.exists(), f"no saved search for {text!r}"
        return json.loads(saved.read_text(encoding="utf-8"))


@pytest.fixture
def ot(tmp_path, monkeypatch):
    monkeypatch.setenv("MOONLIGHT_CACHE_DIR", str(tmp_path))
    fake = OpenTargets()
    with patch("moonlight.fetch._post_json", side_effect=fake), \
            patch("requests.request", side_effect=AssertionError("network used")), \
            patch("requests.post", side_effect=AssertionError("network used")), \
            patch("requests.get", side_effect=AssertionError("network used")):
        yield fake


def ids(text):
    return [(m.disease.id, m.disease.name) for m in fetch.search_matches(text)]


@pytest.mark.parametrize("typed", ["fragile X", "Fragile x", "FRAGILE X", " fragile X "])
def test_fragile_x_finds_fragile_x_syndrome_first(ot, typed):
    assert ids(typed)[0] == FRAGILE_X


def test_fragile_x_asks_open_targets_twice_and_stops_at_the_first_answer(ot):
    fetch.search_matches("fragile X")
    assert ot.asked == ["fragile X", "fragile X syndrome"]


@pytest.mark.parametrize("typed", ["Down syndrome", "asthma", "FXS"])
def test_a_search_with_a_hit_asks_once_and_is_unchanged(ot, typed):
    found = fetch.search_matches(typed)
    assert ot.asked == [typed]
    assert found  # still the same answer as the one saved for this exact text
    raw = json.loads((SAVED / f"search_{typed.lower().replace(' ', '_')}.response.json")
                     .read_text(encoding="utf-8"))["data"]["search"]["hits"]
    assert len(raw) >= 1
    assert {m.disease.id for m in found} <= {hit["id"] for hit in raw}


def test_fxs_still_finds_fragile_x_syndrome(ot):
    assert ids("FXS") == [FRAGILE_X]


def test_nonsense_stays_empty_and_makes_at_most_three_calls(ot):
    assert fetch.search_matches("XQZP") == []
    assert ot.asked == ["XQZP", "XQZP syndrome", "XQZP disease"]
    assert len(ot.asked) <= 3


def test_a_hit_hidden_by_the_filters_does_not_start_a_retry(ot):
    # Zero hits is what Open Targets sent, not what the filters leave.
    only_a_measurement = {"data": {"search": {"total": 1, "hits": [
        {"id": "EFO_1", "entity": "disease", "name": "some number", "category": ["measurement"],
         "object": {"synonyms": []}}]}}}
    asked = []

    def post(body):
        asked.append(body["variables"]["text"])
        return only_a_measurement

    with patch("moonlight.fetch._post_json", side_effect=post):
        assert fetch.search_matches("some number thing") == []
    assert asked == ["some number thing"]


def test_the_retry_goes_through_the_same_filters(ot):
    answer = json.loads((SAVED / "search_fragile_x_syndrome.response.json")
                        .read_text(encoding="utf-8"))
    hit = answer["data"]["search"]["hits"][0]
    measurement = {"data": {"search": {"total": 2, "hits": [
        {**hit, "id": "EFO_9", "name": "a measurement", "category": ["measurement"]}, hit]}}}

    def post(body):
        return measurement if body["variables"]["text"] == "fragile X syndrome" \
            else {"data": {"search": {"total": 0, "hits": []}}}

    with patch("moonlight.fetch._post_json", side_effect=post):
        assert [m.disease.id for m in fetch.search_matches("fragile X")] == [FRAGILE_X[0]]
