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
# Ticket EA5 added EXPANDED_ACCESS_ENABLED "1" and its header line; was d23f66a9... after APP8.
# Ticket SWREC1 added SCIENTIST_VIEW_ENABLED "1"; was 9ca0ff22... after EA5.
# Ticket SWREC2 set memory 2Gi, as live since 17 Dec 2026; was f7decc59... after SWREC1.
MCP_SERVICE_SHA256 = "b9d69f1908d71d09e9c1bae5091ccdf7ec68ab00deb21cc905da411dc6176853"


def test_mcp_service_yaml_is_pinned():
    assert hashlib.sha256(MCP_YAML.read_bytes()).hexdigest() == MCP_SERVICE_SHA256