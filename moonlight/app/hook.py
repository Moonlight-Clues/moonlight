"""Ticket APP1. The one hook in mcp_server.build(): attach(made), after the tools exist.

With MCP_APP_ENABLED on, for each panel (panels/*.py) whose tool the server has:
    1. the panel's HTML is served as a resource at its ui:// address, mime type text/html;profile=mcp-app, with its
       CSP in _meta.ui (resources/list, templates and read are kept for it, as SHAPE2 keeps them);
    2. the tool's tools/list entry carries _meta.ui.resourceUri (and the older flat "ui/resourceUri" key), and
       ChatGPT's "openai/outputTemplate" with the same address (ticket APP7 A1);
    3. the tool's result carries the panel's data in its _meta (frame.DATA_KEY, beside ui.resourceUri), only when
       the panel has something to show. The text answer (content and structuredContent) is the tool's own, byte for
       byte: the answer goes through the tool's own converter, and only _meta is added.
A panel that cannot be built (a pinned file changed) is left out: its tool is then exactly as it was.
Ticket EA3: while EXPANDED_ACCESS_ENABLED is on too, the disease and medicine panels are served at new addresses with
the expanded access view added (expanded_access_view.py); off, they are as they were.
Ticket ALIAS1: every earlier address of an attached panel (aliases.EVER) answers resources/read with the panel's
current body; only the current address is listed.
Ticket SCI1g: a panel may carry a gate (frame.Panel.gate); while it is false the panel is not attached at all, so its
tool's tools/list entry has no _meta.ui (the science panel, while SCIENTIST_VIEW_ENABLED is off).
With the switch off, nothing happens.
"""

import logging
from typing import Any, Optional

from mcp.types import CallToolResult, PaginatedRequestParams, ReadResourceRequestParams

from moonlight import app
from moonlight.app import aliases, expanded_access_view, frame, panels

OUTPUT_TEMPLATE = "openai/outputTemplate"


def _keep_resources(made) -> None:
    """MCP5-C drops the resource handlers when no resource is served; a panel needs list, templates and read."""
    low = made._lowlevel_server
    for method, params, handler in (
            ("resources/list", PaginatedRequestParams, made._handle_list_resources),
            ("resources/templates/list", PaginatedRequestParams, made._handle_list_resource_templates),
            ("resources/read", ReadResourceRequestParams, made._handle_read_resource)):
        if method not in low._request_handlers:
            low.add_request_handler(method, params, handler)


def _serve(text: str):
    return lambda: text


def with_panel(tool, panel: frame.Panel, result: Any) -> Any:
    """The tool's result with the panel's _meta added, or the result as it was (no data for the panel)."""
    converted: Optional[CallToolResult] = result if isinstance(result, CallToolResult) else None
    answer = converted.structured_content if converted is not None else result
    if not isinstance(answer, dict) or (converted is not None and converted.is_error):
        return result
    try:
        data = frame.result_data(answer, panel.data(answer))
    except Exception:  # a panel never breaks its tool's answer
        logging.getLogger(__name__).exception("APP1 panel %s: no data", panel.name)
        data = None
    if data is None:
        return result
    if converted is None:
        converted = tool.fn_metadata.convert_result(answer)
    meta = dict(converted.meta or {})
    meta["ui"] = {"resourceUri": panel.uri}
    meta[frame.DATA_KEY] = data
    return converted.model_copy(update={"meta": meta})


def _wrapped(tool, panel: frame.Panel):
    inner = tool.fn

    def fn(**arguments):
        return with_panel(tool, panel, inner(**arguments))

    fn.__name__ = getattr(inner, "__name__", tool.name)
    return fn


def attach(made) -> None:
    """Ticket APP1. Called once at the end of mcp_server.build(). Does nothing unless MCP_APP_ENABLED is on."""
    if not app.enabled():
        return
    manager = made._tool_manager
    served = {}
    for panel in panels.all_panels():
        if not panel.gate():  # ticket SCI1g: a panel with a second switch (the science panel) is left out while it is off
            continue
        if expanded_access_view.applies(panel):  # ticket EA3: a new address with the expanded access view; off, as was
            try:
                panel = expanded_access_view.wrap(panel)
            except frame.NotServed as wrong:
                logging.getLogger(__name__).error("EA3 view on %s not served: %s", panel.name, wrong)
                continue
        tool = manager.get_tool(panel.tool)
        if tool is None or tool.is_async:
            continue
        try:
            page = frame.html_text(panel)
        except frame.NotServed as wrong:
            logging.getLogger(__name__).error("APP1 panel %s not served: %s", panel.name, wrong)
            continue
        _keep_resources(made)
        made.resource(panel.uri, name=panel.name, mime_type=frame.MIME,
                      meta={"ui": {"csp": dict(panel.csp), "prefersBorder": True}})(_serve(page))
        meta = dict(tool.meta or {})
        meta["ui"] = {**(meta.get("ui") or {}), "resourceUri": panel.uri}
        meta["ui/resourceUri"] = panel.uri
        meta[OUTPUT_TEMPLATE] = panel.uri  # ticket APP7 A1: ChatGPT reads the panel's address from this key
        tool.meta = meta
        tool.fn = _wrapped(tool, panel)
        served[panel.tool] = panel.uri
    aliases.install(made, served)  # ticket ALIAS1: hosts cache a panel by its address, so old ones keep working
