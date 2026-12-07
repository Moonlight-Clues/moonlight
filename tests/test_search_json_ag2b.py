"""Ticket AG2b. /search.json's goes_to follows /search.

Since MEDS1, /search opens a medicine by itself when it is the only exact match (Found.straight_to).
/search.json used the older rule 4 only (Found.only), so for a brand like "tylenol" the page
redirected and the JSON said null. One helper checks both for every case, so they cannot drift.

No network: small hand-made names. Behind SEARCH_JSON_ENABLED, off at merge.
"""

import socket
from unittest.mock import patch

import pytest
import requests
from fastapi.testclient import TestClient

from moonlight import api, one_search
from moonlight.one_search import Entry, Names

SETTING = "SEARCH_JSON_ENABLED"


def names() -> Names:
    return Names(
        [
            Entry("medicine", "CHEMBL112", "acetaminophen", "Acetaminophen"),
            Entry("medicine", "CHEMBL1", "atorvastatin", "Atorvastatin"),
            Entry("medicine", "CHEMBL2", "simvastatin", "Simvastatin"),
            Entry("disease", "D_TYL", "tylenol-poisoning", "Tylenol poisoning"),  # merely contains the brand
            Entry("medicine", "CHEMBL25", "aspirin", "Aspirin"),
            Entry("disease", "D_ASPIRIN", "aspirin-sensitivity", "Aspirin sensitivity"),
            Entry("medicine", "CHEMBL192", "sildenafil", "Sildenafil"),
            Entry("disease", "D_SIL", "sildenafil", "Sildenafil"),  # two exact matches: a medicine and a disease
            Entry("disease", "MONDO_0005301", "multiple-sclerosis", "Multiple sclerosis"),
            Entry("disease", "EFO_1", "body-height", "Body height", listed=False, measurement=True),
            Entry("disease", "GO_1", "sleep", "Sleep", listed=False, tag="Process"),
        ],
        hidden_names={("medicine", "CHEMBL112"): ["Tylenol"]},
        classes={"statins": ["CHEMBL1", "CHEMBL2"]},
    )


@pytest.fixture
def client(monkeypatch):
    def no(*args, **kwargs):
        raise AssertionError("a network call was made")
    monkeypatch.setenv(SETTING, "1")
    monkeypatch.setenv(api.ONE_SEARCH_SETTING, "1")
    api.forget_visitors()
    with patch.object(requests.sessions.Session, "request", no), patch.object(socket.socket, "connect", no), \
            patch.object(api, "_one_search", names()):
        yield TestClient(api.app, follow_redirects=False)


def both(client, q):
    """The one helper: what /search.json says goes_to is, and where /search really sends the visitor.
    /search gives the Location when it redirects, and None when it shows a page."""
    page = client.get("/search", params={"q": q})
    location = page.headers["location"] if page.status_code == 303 else None
    body = client.get("/search.json", params={"q": q}).json()
    assert body["goes_to"] == location
    return body["goes_to"], body


def test_a_brand_with_a_hidden_name_goes_to_the_medicine(client):
    goes_to, _ = both(client, "tylenol")
    assert goes_to == "/medicine/acetaminophen"


def test_a_class_word_goes_nowhere_and_lists_the_medicines(client):
    goes_to, body = both(client, "statins")
    assert goes_to is None
    listed = {row["id"] for g in body["groups"] for row in g["results"]} | {row["id"] for row in body["exact"]}
    assert {"CHEMBL1", "CHEMBL2"} <= listed


def test_a_medicines_own_name_goes_to_it_though_other_pages_contain_the_word(client):
    goes_to, body = both(client, "aspirin")
    assert goes_to == "/medicine/aspirin"
    assert any(row["id"] == "D_ASPIRIN" for g in body["groups"] for row in g["results"])  # the other page is still listed


def test_two_exact_matches_go_nowhere(client):
    goes_to, body = both(client, "sildenafil")
    assert len(body["exact"]) == 2
    assert goes_to is None


def test_a_disease_typed_whole_with_nothing_else_is_rule_4_as_before(client):
    goes_to, _ = both(client, "multiple sclerosis")
    assert goes_to == "/disease/multiple-sclerosis"


@pytest.mark.parametrize("q", ["body height", "sleep"])
def test_a_measurement_or_a_process_goes_nowhere(client, q):
    goes_to, _ = both(client, q)
    assert goes_to is None


def test_the_answer_keeps_its_other_parts(client):
    _, body = both(client, "tylenol")
    assert set(body) == {"query", "goes_to", "exact", "groups", "safety"}
    assert body["query"] == "tylenol" and [row["id"] for row in body["exact"]] == ["CHEMBL112"]
