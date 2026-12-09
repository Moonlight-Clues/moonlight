"""Saved answers for ticket LBL1 (fixtures/lbl1/answers/).

Every Open Targets question /api/clues asks for three pages: bipolar disorder (MONDO_0004985), bipolar I
disorder (EFO_0009963) and bipolar II disorder (EFO_0009964). Saved live on 9 Dec 2026, as sent, by
calling /api/clues with fetch._post_json wrapped (the question and the answer, one file each).
answers/index.json says which file answers which question. Nothing in them was edited.
"""

import json
import pathlib
from unittest.mock import patch

from fastapi.testclient import TestClient

from moonlight import api, fetch

ROOT = pathlib.Path(__file__).resolve().parent.parent
ANSWERS = ROOT / "fixtures" / "lbl1" / "answers"

BIPOLAR, BIPOLAR_I, BIPOLAR_II = "MONDO_0004985", "EFO_0009963", "EFO_0009964"
FLUOXETINE, LITHIUM_CITRATE = "CHEMBL41", "CHEMBL1201170"
COMBINATION_LABEL = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2f6ceda3-3edc-4427-98a6-23e3c930c44d"

KINDS = {
    fetch.DISEASE_QUERY: "disease",
    fetch.FAMILY_QUERY: "family",
    fetch.TARGETS_QUERY: "targets",
    fetch.TARGET_DRUGS_QUERY: "target_drugs",
    fetch.DISEASE_DRUGS_QUERY: "disease_drugs",
    fetch.SOURCES_TEXT: "sources",
}


def _key(kind, variables):
    return kind + " " + json.dumps(variables, sort_keys=True)


_INDEX = {_key(entry["kind"], entry["variables"]): entry["file"]
          for entry in json.loads((ANSWERS / "index.json").read_text(encoding="utf-8"))}


def saved_post_json(body):
    """Stands in for fetch._post_json. A question with no saved answer is an error."""
    assert set(body) == {"query", "variables"}
    kind = KINDS.get(body["query"])
    assert kind is not None, "a question the saved answers never heard"
    key = _key(kind, body["variables"])
    assert key in _INDEX, f"no saved answer for {key}"
    return json.loads((ANSWERS / _INDEX[key]).read_text(encoding="utf-8"))


def no_network():
    return [patch(name, side_effect=AssertionError("network used")) for name in (
        "requests.request", "requests.post", "requests.get",
        "requests.sessions.Session.request")]


def page_answer(disease_id, extra=()):
    """What /api/clues sends, from the saved answers and the hand-written files as the test marks them."""
    api.forget_visitors()
    api.forget_answers()
    guards = no_network() + [patch.object(fetch, "_post_json", side_effect=saved_post_json)] + list(extra)
    for guard in guards:
        guard.start()
    try:
        response = TestClient(api.app).get("/api/clues", params={"disease_id": disease_id})
    finally:
        for guard in guards:
            guard.stop()
        api.forget_visitors()
        api.forget_answers()
    assert response.status_code == 200, response.text
    return response.json()
