"""Ticket PRV1b. PREVIEW_MODE writes nothing to Firestore: not a report, not a saved answer.

No network. Firestore is replaced by fakes (reports._get_client is patched).
"""
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from moonlight import api, cache, reports
from tests.test_report import GOOD, FakeClient
from tests.test_cache_firestore import KIND, VERSION, KEY, VALUE, doc_id, FakeClient as CacheFake

PREVIEW = "PREVIEW_MODE"


@pytest.fixture(autouse=True)
def _fresh():
    api.forget_visitors()
    yield
    api.forget_visitors()


def post_report(monkeypatch, value):
    if value is None:
        monkeypatch.delenv(PREVIEW, raising=False)
    else:
        monkeypatch.setenv(PREVIEW, value)
    fake = FakeClient()
    with patch.object(reports, "_get_client", return_value=fake), \
            patch.object(api, "data_version", return_value="26.09"):
        answer = TestClient(api.app).post("/api/report", json=GOOD)
    return answer, fake


@pytest.mark.parametrize("value", ["1", "true", "on", "yes", " On "])
def test_on_a_report_answers_ok_and_stores_nothing(monkeypatch, value):
    answer, fake = post_report(monkeypatch, value)
    assert answer.status_code == 200 and answer.json() == {"ok": True}
    assert fake.saved == []


@pytest.mark.parametrize("value", [None, "", "0", "off"])
def test_off_a_report_is_stored_as_before(monkeypatch, value):
    answer, fake = post_report(monkeypatch, value)
    assert answer.status_code == 200 and answer.json() == {"ok": True}
    assert len(fake.saved) == 1


@pytest.fixture
def store(tmp_path, monkeypatch):
    fake = CacheFake()
    monkeypatch.setenv("MOONLIGHT_FIRESTORE_CACHE", "1")
    monkeypatch.setenv("MOONLIGHT_CACHE_DIR", str(tmp_path / "disk"))
    cache.forget_memory()
    cache.forget_firestore_trouble()
    with patch.object(reports, "_get_client", return_value=fake):
        yield fake
    cache.forget_memory()


@pytest.mark.parametrize("value", ["1", "true", "on", "yes"])
def test_on_a_cache_write_skips_firestore_but_keeps_memory_and_disk(store, monkeypatch, value):
    monkeypatch.setenv(PREVIEW, value)
    cache.save(KIND, VERSION, KEY, VALUE)
    assert store.docs == {}
    assert cache.load(KIND, VERSION, KEY) == VALUE


@pytest.mark.parametrize("value", [None, "0", "off"])
def test_off_a_cache_write_goes_to_firestore_as_before(store, monkeypatch, value):
    if value is None:
        monkeypatch.delenv(PREVIEW, raising=False)
    else:
        monkeypatch.setenv(PREVIEW, value)
    cache.save(KIND, VERSION, KEY, VALUE)
    assert list(store.docs) == [doc_id()]
