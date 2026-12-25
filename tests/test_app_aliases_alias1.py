"""Ticket ALIAS1. Hosts cache an MCP panel by its address, so every earlier panel address keeps working.

With MCP_APP_ENABLED on, resources/read of any address a panel ever had (found in git history, listed in
moonlight/app/aliases.py) gives the same body as the panel's current address: the current panel for that tool.
Only the newest address is in resources/list. An address that never existed still answers "Unknown resource".
With MCP_APP_ENABLED off, nothing changes: an old address is unknown, as before.

No network: the panels' HTML is built from the repo's own files; no tool is called.
"""

import anyio
import pytest
from mcp import Client

from moonlight import mcp_server

# Every ui:// address in git history (git log --all -p -G'ui://'), by the tool its panel belongs to.
EVER = {
    "moonlight_get_disease": ["ui://moonlight/app/disease.html", "ui://moonlight/app/disease-2.html",
                              "ui://moonlight/app/disease-3.html", "ui://moonlight/app/disease-4.html",
                              "ui://moonlight/app/disease-5.html", "ui://moonlight/app/disease-6.html"],  # SAFE8
    "moonlight_get_medicine": ["ui://moonlight/app/medicine.html", "ui://moonlight/app/medicine-2.html",
                               "ui://moonlight/app/medicine-3.html", "ui://moonlight/app/medicine-4.html"],
    "moonlight_show_protein_shape": ["ui://moonlight/shape3d.html", "ui://moonlight/app/protein.html",
                                     "ui://moonlight/app/protein-2.html", "ui://moonlight/app/protein-3.html"],
    "moonlight_check_claim": ["ui://moonlight/app/claim.html", "ui://moonlight/app/claim-2.html",
                              "ui://moonlight/app/claim-3.html", "ui://moonlight/app/claim-4.html"],  # SAFE8
    "moonlight_find_trials": ["ui://moonlight/app/trials.html", "ui://moonlight/app/trials-2.html",
                              "ui://moonlight/app/trials-3.html"],
    "moonlight_get_protein": ["ui://moonlight/app/science-1.html"],
}
NEVER = ["ui://moonlight/app/disease-1.html", "ui://moonlight/app/disease-7.html", "ui://moonlight/app/nope.html",
         "ui://moonlight/app/protein-4.html", "ui://moonlight/other.html"]
SWITCHES = ("MCP_APP_ENABLED", "MCP_CLAIM_CHECK_ENABLED", "MCP_TRIALS_TOOL_ENABLED", "MCP_SHAPE_IMAGE_ENABLED",
            "PROTEIN_PAGES_ENABLED", "DATA_JSON_ENABLED", "SCIENTIST_VIEW_ENABLED")


def build(monkeypatch, app=True, ea=False):
    for name in SWITCHES:
        monkeypatch.setenv(name, "1")
    if not app:
        monkeypatch.delenv("MCP_APP_ENABLED")
    monkeypatch.delenv("MCP_SHAPE_VIEW_ENABLED", raising=False)
    if ea:
        monkeypatch.setenv("EXPANDED_ACCESS_ENABLED", "1")
    else:
        monkeypatch.delenv("EXPANDED_ACCESS_ENABLED", raising=False)
    return mcp_server.build()


def seen(made, uris):
    """resources/list, then each address read: its contents as the wire carries them, less the address itself,
    or the error's message."""
    async def go():
        async with Client(made) as client:
            try:
                listed = [str(r.uri) for r in (await client.list_resources()).resources]
            except Exception as err:  # switch off with no resource served: no resources/list at all, as before
                listed = str(err)
            tools = {t.name: (t.meta or {}).get("ui", {}).get("resourceUri") for t in (await client.list_tools()).tools}
            read = {}
            for uri in uris:
                try:
                    got = await client.read_resource(uri)
                    read[uri] = [c.model_dump(mode="json", by_alias=True, exclude={"uri"}) for c in got.contents]
                except Exception as err:
                    read[uri] = str(err)
            return listed, tools, read
    return anyio.run(go)


def everything():
    return [uri for uris in EVER.values() for uri in uris] + NEVER


def test_the_alias_list_is_every_address_in_git_history():
    from moonlight.app import aliases
    assert {tool: list(uris) for tool, uris in aliases.EVER.items()} == EVER


@pytest.mark.parametrize("ea", [False, True])
def test_each_old_address_returns_the_same_body_as_the_current_one(monkeypatch, ea):
    listed, tools, read = seen(build(monkeypatch, ea=ea), everything())
    assert sorted(listed) == sorted(tools[tool] for tool in EVER)  # only the newest address is listed
    for tool, uris in EVER.items():
        current = tools[tool]
        assert current in uris
        body = read[current]
        assert isinstance(body, list) and body[0]["text"].startswith("<!DOCTYPE html>"), (tool, body)
        for uri in uris:
            assert read[uri] == body, (tool, uri)
    if ea:
        assert tools["moonlight_get_disease"].endswith("disease-6.html")  # SAFE8
    else:
        assert tools["moonlight_get_disease"].endswith("disease-5.html")  # SAFE8


@pytest.mark.parametrize("ea", [False, True])
def test_an_address_that_never_existed_is_still_unknown(monkeypatch, ea):
    _listed, _tools, read = seen(build(monkeypatch, ea=ea), NEVER)
    for uri in NEVER:
        assert read[uri] == f"Unknown resource: {uri}"


def test_the_read_answer_names_the_address_asked_for(monkeypatch):
    made = build(monkeypatch)

    async def go():
        async with Client(made) as client:
            return await client.read_resource("ui://moonlight/app/disease.html")
    got = anyio.run(go)
    assert [str(c.uri) for c in got.contents] == ["ui://moonlight/app/disease.html"]


def test_switch_off_an_old_address_is_unknown_as_before(monkeypatch):
    made = build(monkeypatch, app=False)
    _listed, _tools, read = seen(made, everything())
    for uri in everything():  # no resource served at all: no resources/read handler, as before ALIAS1
        assert read[uri] == "Method not found", uri


def test_a_real_resource_at_an_old_address_wins(monkeypatch):
    """SHAPE2's own panel is still served at shape3d.html while MCP_SHAPE_VIEW_ENABLED is on: never replaced."""
    from moonlight import mcp_shape_view
    from moonlight.app import aliases
    made = build(monkeypatch)
    made.resource(mcp_shape_view.URI, name="real", mime_type="text/plain")(lambda: "the real one")
    _listed, _tools, read = seen(made, [mcp_shape_view.URI])
    assert read[mcp_shape_view.URI][0]["text"] == "the real one"
    assert mcp_shape_view.URI in aliases.EVER["moonlight_show_protein_shape"]
