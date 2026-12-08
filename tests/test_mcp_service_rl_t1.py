"""Ticket RL-T1. The MCP service's rate limiter with PROXIES_IN_FRONT=2. Tests only.

With two proxies in front on the public name, the real client is the second entry from the end of
X-Forwarded-For ("client, lb"). Entries written further left are the caller's own and can be fake.

EXAMPLE (from the ticket):
1. "X-Forwarded-For: client, lb" is limited by the client's address.
2. "X-Forwarded-For: fake, client, lb" is still limited by the client, so the spoof fails.
3. The 61st call in one minute gets 429.
4. Two different clients get separate limits.

No network: the wrapper app is called in memory over a stub inner app.
"""
import pytest
from fastapi.testclient import TestClient

from moonlight import mcp_service

PUBLIC = "mcp.moonlightclues.com"
CLIENT = "203.0.113.7"
OTHER = "198.51.100.9"
LB = "35.191.0.1"


async def _stub(scope, receive, send):
    if scope["type"] == "http":
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"application/json")]})
        await send({"type": "http.response.body", "body": b"{}"})


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(mcp_service, "PROXIES_IN_FRONT", 2)
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    mcp_service.forget_clients()
    yield TestClient(mcp_service.McpService(_stub), base_url=f"https://{PUBLIC}")
    mcp_service.forget_clients()


def _call(client, forwarded):
    return client.post("/mcp", json={}, headers={"x-forwarded-for": forwarded})


def _fill(client, forwarded, times=60):
    return [_call(client, forwarded).status_code for _ in range(times)]


def test_the_setting_reads_two():
    assert mcp_service._proxies_in_front("2") == 2


def test_client_then_lb_is_limited_by_the_clients_address(client):
    assert 429 not in _fill(client, f"{CLIENT}, {LB}")
    assert _call(client, f"{CLIENT}, {LB}").status_code == 429
    # The count belongs to the client's address, not to the load balancer's: the same client
    # arriving through a different load balancer is still over, and the lb alone is a new client.
    assert _call(client, f"{CLIENT}, 35.191.0.99").status_code == 429
    assert _call(client, f"{OTHER}, {LB}").status_code != 429


def test_a_fake_first_entry_does_not_dodge_the_client_count(client):
    assert 429 not in _fill(client, f"{CLIENT}, {LB}")
    for n in range(5):
        assert _call(client, f"10.0.0.{n}, {CLIENT}, {LB}").status_code == 429


def test_a_fake_first_entry_does_not_dodge_while_filling_the_count(client):
    # The spoofer changes the fake entry on every call; all 60 still count against the client.
    for n in range(60):
        assert _call(client, f"10.0.0.{n}, {CLIENT}, {LB}").status_code != 429
    assert _call(client, f"10.9.9.9, {CLIENT}, {LB}").status_code == 429
    assert _call(client, f"{CLIENT}, {LB}").status_code == 429


def test_a_fake_entry_naming_another_client_cannot_use_up_that_clients_count(client):
    for _ in range(60):
        _call(client, f"{OTHER}, {CLIENT}, {LB}")
    assert _call(client, f"{OTHER}, {CLIENT}, {LB}").status_code == 429
    assert _call(client, f"{OTHER}, {LB}").status_code != 429


def test_the_61st_call_in_one_minute_gets_429(client):
    answers = _fill(client, f"{CLIENT}, {LB}")
    assert answers == [200] * 60
    over = _call(client, f"{CLIENT}, {LB}")
    assert over.status_code == 429
    assert over.json() == {"error": mcp_service.TOO_MANY}
    assert over.headers["retry-after"] == "60"


def test_two_clients_have_separate_limits(client):
    _fill(client, f"{CLIENT}, {LB}")
    assert _call(client, f"{CLIENT}, {LB}").status_code == 429
    assert _fill(client, f"{OTHER}, {LB}") == [200] * 60
    assert _call(client, f"{OTHER}, {LB}").status_code == 429
    assert _call(client, f"203.0.113.50, {LB}").status_code == 200
