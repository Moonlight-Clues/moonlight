"""Ticket APP1. The Moonlight MCP app: one shared frame for every MCP Apps panel (off unless MCP_APP_ENABLED).

What it is:
    frame.py         builds one self-contained HTML file per panel (no CDN) from a Panel spec: a 44px header (the
                     wordmark and a "Full page" link), the safety line directly under it (baked into the HTML, the
                     same constant every tool answer starts with), the panel's body, and a footer ("Sources", the
                     release, and "Ask a follow-up" only where the host accepts messages). Light and dark palettes,
                     theme from the host (else prefers-color-scheme), links opened only through the host.
    panels/*.py      one file per panel, found by scanning the folder. Each gives a Panel: its tool's name, its
                     ui:// address, body, script, words file, CSP, and a function from the tool's answer to the
                     panel's data.
    words/*.json     the frame's and the panels' words, UNSIGNED ("signed": false).
    hook.py          attach(made), called once at the end of mcp_server.build(): with the switch on, for each panel
                     whose tool exists, the panel is served as a resource, the tool's tools/list entry names it
                     (_meta.ui.resourceUri), and the tool's result carries the panel's data in its _meta. The text
                     answer (content and structuredContent) is unchanged, byte for byte.

With the switch off, attach() does nothing: tools/list, resources and every answer (and MCP_SHAPE_VIEW_ENABLED's
panel) are exactly as they were. The switch is read when the server is built, like the other MCP switches. The
moonlight-mcp service only: the website does not import this package.
"""

import os

SETTING = "MCP_APP_ENABLED"


def enabled() -> bool:
    """True only when MCP_APP_ENABLED is 1, true, on or yes (as the other MCP switches read)."""
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")
