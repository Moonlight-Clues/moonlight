# Saved answers for the agent review tests (tickets AG5H, D12, AG5H-r)

No test here touches the network or calls a paid API.

- `tools_list.response.json`: the JSON-RPC `tools/list` answer of Moonlight's own MCP server
  (`moonlight.mcp_server`), saved in-process with the `mcp` client on 8 Dec 2026 from main at ad6d5722. Its tool descriptions were saved again the same way by ticket AG3d (the sentences on reading a list to its end).
  The five real tools with their real arguments (q; name_or_id, name, symbol with section, detail and
  cursor; disease, medicine, cursor). `tests/test_agent_review_ag5h.py` checks it still equals what the
  server lists, so it cannot drift.
- `stub_answers/`: what the dry run's stub server answers. Shaped like the real tools' answers (the safety
  line first, schema, url, tabs with rows_total, cursor and next_cursor), but the medicine names are made
  up; each file says so in `_stub`.
- `tool_use.response.json`, `end_turn.response.json`: Claude Messages API replies in the documented shape
  (a `tool_use` turn, then an `end_turn`). Written from the API's field names, not a live capture.
