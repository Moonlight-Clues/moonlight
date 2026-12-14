"""Ticket MCPCONC. deploy/mcp-service.yaml matches live moonlight-mcp concurrency.

EXAMPLE:
- containerConcurrency is 10 on live moonlight-mcp (the file had 80).
- The whole deploy file is pinned by sha256 so nothing else drifts unnoticed.

No network. Only deploy/mcp-service.yaml is read.
"""
import hashlib
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
MCP_YAML = ROOT / "deploy" / "mcp-service.yaml"

# sha256 of deploy/mcp-service.yaml after MCPCONC (containerConcurrency 10). Was 5b6ee2cc… with 80.
# Ticket APP8 added MCP_APP_ENABLED "1" and its header line; was 09a65125... after MCPCONC.
MCP_SERVICE_SHA256 = "d23f66a9683ae3c66c56dd0768216f865c612bdb6c44a975f02ed838b56af7f5"


def test_mcp_service_yaml_is_pinned():
    assert hashlib.sha256(MCP_YAML.read_bytes()).hexdigest() == MCP_SERVICE_SHA256