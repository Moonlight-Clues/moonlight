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
MCP_SERVICE_SHA256 = "09a65125e61647d6923ba61966dc1237cc6f3b804ef8279256a6f58f864c57a1"


def test_mcp_service_yaml_is_pinned():
    assert hashlib.sha256(MCP_YAML.read_bytes()).hexdigest() == MCP_SERVICE_SHA256