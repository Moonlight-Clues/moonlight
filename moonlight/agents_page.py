"""Ticket AG7. Discovery for the agent connection, prepared and switched off.

The MCP server (ticket AG3) is five tools: search, disease, medicine, protein
and corrections. It is being built apart from this page. This page holds the
address from server.json, copy-paste setup for four clients, one line for each
tool, four example prompts and the safety line every page already carries.
Off unless AGENTS_PAGE_ENABLED is 1, true, on or yes. Off, /agents is the
plain 404 of an address the site never had.

server.json (repo root) is the MCP registry file: one remote, streamable-http
(the registry's current remote transport). The namespace is the DNS one,
com.moonlightclues/moonlight. Publishing it to the registry is done by
Shreshth or Kashish after Kashish signs the words below, never by a bot.
Nothing in this repository publishes it. A bot does not change DNS. The
runbook (docs/ROLLBACK.md, section 5) names the TXT record a person adds.

Every sentence marked UNSIGNED is new. Kashish signs them before the switch
goes on.
"""

import json
import os
import pathlib

from moonlight import disease_page
from moonlight.disease_page import BRAND, SITE, esc

SETTING = "AGENTS_PAGE_ENABLED"
PATH = "/agents"
REGISTRY = pathlib.Path(__file__).resolve().parent.parent / "server.json"
# Kept so a stand-in address is still told apart from the real one.
PLACEHOLDER = "https://example.invalid/mcp"

# ---------------------------------------------------------------- the words
# Every line in this block is UNSIGNED. New words. Kashish signs them first.
TITLE = "Moonlight for agents"  # UNSIGNED
DESCRIPTION = "How to point an agent at Moonlight, with setup, the tools and four example prompts."  # UNSIGNED
INTRO = "An agent reads Moonlight at the address below."  # UNSIGNED
ADDRESS_HEADING = "Address"  # UNSIGNED
ADDRESS_NOTE = "This address is a placeholder. A person writes the real address here before people are sent to this page."  # UNSIGNED
ADDRESS_READY = "Point an agent at this address."  # UNSIGNED
SETUP_HEADING = "Setup"  # UNSIGNED
SETUPS = (
    ("Claude", "Customize, then Connectors, then Add, then Custom, then Web. Name: Moonlight."),  # UNSIGNED
    ("Claude Code", "claude mcp add --transport http moonlight"),  # UNSIGNED
    ("Cursor", "Paste this into .cursor/mcp.json."),  # UNSIGNED
    ("ChatGPT", "Plugins, then the plus, then Add custom MCP server. Name: Moonlight."),  # UNSIGNED
)
TOOLS_HEADING = "Tools"  # UNSIGNED
TOOLS = (
    ("search", "Find a disease, medicine or protein from the words you type."),  # UNSIGNED
    ("disease", "Read one disease page: the medicines, the trials and the proteins."),  # UNSIGNED
    ("medicine", "Read one medicine page: the diseases, the trials and the proteins."),  # UNSIGNED
    ("protein", "Read one protein page: the medicines and the diseases."),  # UNSIGNED
    ("corrections", "Read the hand-written changes, each with its source."),  # UNSIGNED
)
DATA_SOURCE = "Data source: Open Targets."  # UNSIGNED
PROMPTS_HEADING = "Example prompts"  # UNSIGNED
PROMPTS = (
    "Search Moonlight for fragile X syndrome.",  # UNSIGNED
    "Read the fragile X syndrome page and list the medicines, the trials and the proteins it shows.",  # UNSIGNED
    "Read the sildenafil page and list the diseases, the trials and the proteins it shows.",  # UNSIGNED
    "Read the FMR1 page and list the medicines and the diseases it shows.",  # UNSIGNED
)

EXTRA_CSS = """
.agents-block{margin:0 0 28px;max-width:68ch}
.agents-note{color:var(--muted);margin:0 0 12px}
.agents-address,.agents-setup{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13px;line-height:1.45;background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin:8px 0 0;overflow-wrap:anywhere;white-space:pre-wrap}
.agents-address{font-size:15px;margin:0}
.agents-setup{margin:0 0 18px}
.agents-tools,.agents-prompts{margin:0;padding-left:1.25em}
.agents-tools li,.agents-prompts li{margin:0 0 12px;padding-left:4px}
.agents-tools li:last-child,.agents-prompts li:last-child{margin-bottom:0}
h3{font-size:18px;line-height:1.3;margin:18px 0 8px}
"""


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def address() -> str:
    """The one remote address in server.json."""
    document = json.loads(REGISTRY.read_text(encoding="utf-8"))
    return document["remotes"][0]["url"]


def is_placeholder() -> bool:
    return address() == PLACEHOLDER


def _block(title: str, text: str, url: str) -> str:
    """One copy-paste block. The address is filled from server.json."""
    if title == "Claude Code":
        body = f"{text} {url}"
    elif title == "Cursor":
        body = json.dumps({"mcpServers": {"moonlight": {"url": url}}}, indent=2)
        return (f"<h3>{esc(title)}</h3>\n<p>{esc(text)}</p>\n"
                f'<pre class="agents-setup">{esc(body)}</pre>')
    else:
        body = f"{text}\n{url}"
    return f"<h3>{esc(title)}</h3>\n<pre class=\"agents-setup\">{esc(body)}</pre>"


def render(fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    """The whole /agents page. The address is whatever server.json holds."""
    url = address()
    placeholder = url == PLACEHOLDER
    note = ADDRESS_NOTE if placeholder else ADDRESS_READY
    robots = "noindex" if placeholder else "index"
    setups = "\n".join(_block(title, text, url) for title, text in SETUPS)
    tools = "".join(f"<li><b>{esc(name)}.</b> {esc(line)}</li>" for name, line in TOOLS)
    prompts = "".join(f"<li>{esc(line)}</li>" for line in PROMPTS)
    main = (
        f'<div class="intro"><h1>{esc(TITLE)}</h1><p>{esc(INTRO)}</p></div>\n'
        f'<section class="agents-block"><h2>{esc(ADDRESS_HEADING)}</h2>\n'
        f'<p class="agents-note">{esc(note)}</p>\n'
        f'<p class="agents-address" id="agent-address">{esc(url)}</p></section>\n'
        f'<section class="agents-block"><h2>{esc(SETUP_HEADING)}</h2>\n{setups}</section>\n'
        f'<section class="agents-block"><h2>{esc(TOOLS_HEADING)}</h2>\n'
        f'<ul class="agents-tools">{tools}</ul>\n'
        f'<p class="agents-note">{esc(DATA_SOURCE)}</p></section>\n'
        f'<section class="agents-block"><h2>{esc(PROMPTS_HEADING)}</h2>\n'
        f'<ol class="agents-prompts">{prompts}</ol></section>\n'
    )
    head = disease_page._head(f"{TITLE} | {BRAND}", DESCRIPTION, f"{SITE}{PATH}", robots, extra_css=EXTRA_CSS)
    footer = disease_page._footer(fingerprint, paper_url, release)
    return disease_page._shell(head, main, footer, ' data-page="agents"', disease_page._umami_only())
