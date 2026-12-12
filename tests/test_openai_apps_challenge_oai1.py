"""Ticket OAI1: OpenAI Apps challenge at /.well-known/openai-apps-challenge. No network."""

import pytest
from fastapi.testclient import TestClient

from moonlight import api

PATH = api.OPENAI_APPS_CHALLENGE_PATH
SETTING = api.OPENAI_APPS_CHALLENGE_SETTING
EXAMPLE = "moonlight-oai1-fixture-challenge-not-a-live-token"


@pytest.fixture(scope="module")
def client():
    return TestClient(api.app)


def test_missing_or_empty_returns_404(client, monkeypatch):
    monkeypatch.delenv(SETTING, raising=False)
    assert client.get(PATH).status_code == 404
    monkeypatch.setenv(SETTING, "")
    assert client.get(PATH).status_code == 404
    monkeypatch.setenv(SETTING, "   ")
    assert client.get(PATH).status_code == 404


def test_set_returns_200_plain_text(client, monkeypatch):
    monkeypatch.setenv(SETTING, EXAMPLE)
    r = client.get(PATH, follow_redirects=False)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/plain")
    assert r.text == EXAMPLE
    assert "set-cookie" not in r.headers and len(r.cookies) == 0