"""Ticket MCP10. The paid tier, the Moonlight Direction Map, named at the MCP's four touchpoints.

OFF unless MCP_PAID_TIER_URL holds an https address: then nothing here gives anything, and every answer, the server's
instructions and the Add page are byte for byte as before. On:
    instructions   one added passage at the end of the server's instructions (words A)
    result         a last field, paid_tier, on every tool result but an error (words B; mcp_server._paid_tier places it)
    status         the same field on moonlight_get_status: on, the plain address, and words B
    add_page       one line under the Add page's tool list (words C). The Add page is drawn by the main site, so the
                   setting is needed on the service "moonlight" as well as on "moonlight-mcp".
The MCP stays open: no key, no charge, no tool removed or shortened. The words are mcp_words.json's "paid_tier",
UNSIGNED until Shreshth signs. The address is read from the setting alone: it is never typed into code or words.
"""

import html
import json
import os
import pathlib
import re
from typing import Union

SETTING = "MCP_PAID_TIER_URL"
FIELD = "paid_tier"
WORDS = json.loads(pathlib.Path(__file__).with_name("mcp_words.json").read_text(encoding="utf-8"))["paid_tier"]


def url() -> str:
    """The paid site's address with no slash at its end, or "" while the setting is not an https address."""
    found = os.environ.get(SETTING, "").strip().rstrip("/")
    return found if re.fullmatch(r"https://[A-Za-z0-9.-]+(:\d+)?(/[A-Za-z0-9._~/-]*)?", found) else ""


def _link(place: str) -> str:
    return f"{url()}/?utm_source=moonlight_mcp&utm_medium={place}"


def instructions() -> str:
    """Words A with a space before them, to go at the end of the server's instructions, or ""."""
    return " " + WORDS["instructions"].format(url=_link("instructions")) if url() else ""


def field(kind: str) -> Union[str, dict, None]:
    """What an answer of this kind carries under FIELD, or None."""
    if not url():
        return None
    if kind == "status":
        return {"switch": "on", "address": url(), "line": WORDS["result"].format(url=_link("status"))}
    return WORDS["result"].format(url=_link("result"))


def add_page_line() -> str:
    """The Add page's line, its address a link, or ""."""
    if not url():
        return ""
    href = html.escape(_link("add_page"))
    said = html.escape(WORDS["add_page"]).format(url=f'<a href="{href}" rel="noopener">{href}</a>')
    return f'\n<p style="overflow-wrap:anywhere">{said}</p>'
