"""Ticket ADD4. /add lists the tools the MCP service serves, not the website's own switches.

EXAMPLE:
- With none of the MCP switches set (the website's own state), /add still says "The ten tools" and lists 10.
- Building the MCP server with exactly the switches in deploy/mcp-service.yaml serves the same 10 names,
  in the same order, as moonlight/mcp_service_tools.json (which /add reads).
- No new words; the home page is untouched.
"""
import pathlib
import re

import anyio
from mcp import Client

from moonlight import add_page, mcp_server

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _yaml_switches():
    text = (ROOT / "deploy" / "mcp-service.yaml").read_text(encoding="utf-8")
    return dict(re.findall(r'- name: (\w+)\s+value: "([^"]*)"', text))


def test_add_page_says_ten_with_no_switches_set(monkeypatch):
    for name in _yaml_switches():
        monkeypatch.delenv(name, raising=False)
    page = add_page.render(fingerprint="abcdef012345")
    assert "<h2>The ten tools</h2>" in page
    assert len(add_page.tools()) == 10
    assert page.count('<li><b>moonlight_') == 10


def test_pinned_list_equals_what_the_mcp_service_serves(monkeypatch):
    for name, value in _yaml_switches().items():
        monkeypatch.setenv(name, value)
    server = mcp_server.build()

    async def go():
        async with Client(server) as client:
            return tuple(t.name for t in (await client.list_tools()).tools)

    served = anyio.run(go)
    assert len(served) == 10
    assert add_page.SERVED_TOOLS == served == mcp_server.listed_tool_names()
