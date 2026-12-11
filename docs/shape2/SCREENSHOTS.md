# SHAPE2: how to take the panel's screenshots

The ticket asks for screenshots of the panel in an MCP Apps host, before and after the tap, at phone and desktop
width. They are not in the PR: the machine that built it could not download a browser (the browser download host
refused the connection), so no host could be opened there. These steps take them on any computer with Python,
Node 20+ and Chrome. Nothing here changes a switch on any deployed service: the server runs on your own computer.

## 1. Run Moonlight's MCP server locally, with the panel on

From the repository, on main (since ticket SHAPE3 the panel is on `moonlight_show_protein_shape`), with the same
data files you use to run the site locally (pages.sqlite, medicines.sqlite, proteins.sqlite, the Open Targets copy):

```
DATA_JSON_ENABLED=1 PROTEIN_PAGES_ENABLED=1 MCP_SHAPE_VIEW_ENABLED=1 \
  python -m moonlight.mcp_server --http --port 8001
```

The server is then at `http://127.0.0.1:8001/mcp`. A quick check that the panel is served:

```
curl -s http://127.0.0.1:8001/mcp -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"resources/list","params":{}}'
```

It lists one resource, `ui://moonlight/shape3d.html`. With the switch off it answers "Method not found", as main.

## 2. Open it in a host

Either host works; use one.

**ext-apps basic-host** (the reference host from the MCP Apps project):

```
git clone https://github.com/modelcontextprotocol/ext-apps
cd ext-apps && git checkout v2.0.4 && npm install
cd examples/basic-host
SERVERS='["http://127.0.0.1:8001/mcp"]' npm start
```

Open the address it prints (check examples/basic-host/README.md at that tag if the variable name differs), pick
`moonlight_show_protein_shape`, and call it with `{"symbol": "APP"}`.

**MCPJam inspector**:

```
npx @mcpjam/inspector@latest
```

Add a server with the address `http://127.0.0.1:8001/mcp` (Streamable HTTP), open Tools, pick
`moonlight_show_protein_shape` and run it with symbol `APP`. The panel shows under the result.

## 3. The four pictures

In Chrome's DevTools, device toolbar: phone at 390 x 844, desktop at 1280 x 900.

| File | Width | When |
| --- | --- | --- |
| `panel_phone_before.png` | 390 | after the call, before any tap |
| `panel_phone_after.png` | 390 | after tapping View in 3D, once the model has drawn |
| `panel_desktop_before.png` | 1280 | after the call, before any tap |
| `panel_desktop_after.png` | 1280 | after tapping View in 3D, once the model has drawn |

Before the tap, DevTools' Network panel should show no request to alphafold.ebi.ac.uk. After the tap it shows one
request, for `AF-P05067-F1-model_v6.cif` (never a .bcif).

A protein with no pinned shape (any symbol not in protein_shape_ids.json) shows no panel: the call's text answer
is the same as with the switch off.

Save the pictures in this folder (docs/shape2/) and add them to the PR.
