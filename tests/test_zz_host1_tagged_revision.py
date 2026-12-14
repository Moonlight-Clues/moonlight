"""Ticket HOST1. moonlight-mcp answers on its Cloud Run tagged-revision addresses.

EXAMPLE: <tag>---moonlight-mcp-<hash>-el.a.run.app gets through (tag: lowercase letters, digits,
hyphens). Lookalikes still get 421. No network.
"""
import pytest
from fastapi.testclient import TestClient

from moonlight import mcp_service


async def _stub(scope, receive, send):
    if scope["type"] == "http":
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"application/json")]})
        await send({"type": "http.response.body", "body": b"{}"})


def _client(host):
    mcp_service.forget_clients()
    return TestClient(mcp_service.McpService(_stub), base_url=f"https://{host}")


@pytest.mark.parametrize("host", [
    "app7---moonlight-mcp-abc123xyz-el.a.run.app",
    "my-tag-2---moonlight-mcp-abc123xyz-el.a.run.app",
    "app7---moonlight-mcp-abc123xyz-el.a.run.app:443",
])
def test_a_tagged_revision_name_gets_through(host):
    assert _client(host).get("/version").status_code == 200
    assert _client(host).post("/mcp", json={}).status_code != 421


@pytest.mark.parametrize("host", [
    "moonlight-mcp.evil.com",
    "tag---other-svc-abc123xyz-el.a.run.app",
    "App7---moonlight-mcp-abc123xyz-el.a.run.app.evil.com",
    "app7---moonlight-mcp-abc123xyz-el.a.run.app.evil.com",
    "evil.com---moonlight-mcp-abc123xyz-el.a.run.app",
    "---moonlight-mcp-abc123xyz-el.a.run.app",
    "ap_p7---moonlight-mcp-abc123xyz-el.a.run.app",
])
def test_lookalikes_get_421(host):
    answer = _client(host).post("/mcp", json={})
    assert answer.status_code == 421
    assert answer.json() == {"error": mcp_service.WRONG_HOST}
