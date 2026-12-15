#!/usr/bin/env python3
"""Ticket HOST2. Pull the four MCP tool answers from mcp.moonlightclues.com into moonlight/directory/*.json.

    python3 scripts/fetch_directory_fixtures.py

Touches the network once per tool (four calls). Tests and CI use the committed JSON instead.
"""

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import mcp_check as mc  # noqa: E402

URL = "https://mcp.moonlightclues.com/mcp"
VERSION = "2025-06-18"
OUT = ROOT / "moonlight" / "directory"

CALLS = (
    ("disease-approved", "moonlight_get_disease",
     {"name_or_id": "pulmonary arterial hypertension", "section": "approved"}),
    ("claim-approved", "moonlight_check_claim",
     {"medicine": "sildenafil", "disease": "pulmonary arterial hypertension"}),
    ("trials", "moonlight_find_trials",
     {"disease": "pulmonary arterial hypertension"}),
    ("medicine-metformin", "moonlight_get_medicine", {"name": "metformin"}),
)


def rpc(url, method, params, req_id, session=None):
    extra = {"MCP-Protocol-Version": VERSION}
    if session:
        extra["Mcp-Session-Id"] = session
    fail, status, headers, body = mc._call(url, {
        "jsonrpc": "2.0", "id": req_id, "method": method, "params": params,
    }, extra)
    if fail:
        raise RuntimeError(fail)
    if status != 200:
        raise RuntimeError("POST answered %s" % status)
    msg = mc._response_message(headers, body, req_id)
    if msg.get("error"):
        raise RuntimeError(msg["error"])
    return msg["result"], mc._header(headers, "mcp-session-id") or session


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result, session = rpc(URL, "initialize", {
        "protocolVersion": VERSION, "capabilities": {},
        "clientInfo": {"name": "host2-fetch", "version": "1"},
    }, 1)
    mc._call(URL, {"jsonrpc": "2.0", "method": "notifications/initialized"},
             {"MCP-Protocol-Version": VERSION, "Mcp-Session-Id": session})
    req_id = 2
    for stem, tool, arguments in CALLS:
        answer, session = rpc(URL, "tools/call", {"name": tool, "arguments": arguments}, req_id, session)
        req_id += 1
        app = (answer.get("_meta") or {}).get("moonlight/app")
        if not app:
            raise SystemExit("%s: live answer has no moonlight/app panel _meta" % tool)
        path = OUT / ("%s.json" % stem)
        path.write_text(json.dumps(answer, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print("wrote", path.relative_to(ROOT))
    print("done")


if __name__ == "__main__":
    main()