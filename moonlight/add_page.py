"""Tickets AG7 and AG7b (MAIN 9, D10). The Add page at /add: how to add Moonlight to an AI assistant.

Moved from /agents. Behind AGENTS_PAGE_ENABLED, off. Off, /add and /agents are the plain 404 of an address the
site never had. On, /agents answers 302 to /add and /add is drawn here.

Top to bottom: the heading and one sentence; the address with a copy button and the registry name; six folded
setup steps, one open at a time (one shared name on the <details>, so the browser closes the others); the tools
the MCP lists for the current switches (ticket ADD3: heading and list from mcp_server.listed_tool_names, no
hand count) and the example prompts (the six in moonlight/mcp_words.json, plus one SHAPE prompt and one CHECK
prompt while those switches are on); what Moonlight does not do; what we count, with the privacy link;
the sources with the release and the independence sentence; how to cite; how to report a mistake; the safety
line in full. Ticket MCP10: while MCP_PAID_TIER_URL is set on this site, one line on the paid tier under the tool list.

The page loads nothing from outside. Its one outside address is the site's own Umami counter (DECISIONS, 16
Nov), the same tag every page has. Umami counts a tap on each copy button by the button's name, with no words:
the page's own before-send lets exactly the seven names in COPY_EVENTS through and throws everything else away,
by handing the site's own moonlightVisit everything but the name. web/index.html is not touched.

server.json (repo root) is the MCP registry file: one remote, streamable-http, under the DNS namespace
com.moonlightclues/moonlight. Publishing it to the registry is done by Shreshth or Kashish after Kashish signs the
words below, never by a bot. Nothing in this repository publishes it. A bot does not change DNS. The runbook
(docs/REGISTRY_PUBLISH.md) names the TXT record a person adds and the exact publish command.

Every sentence marked UNSIGNED is new. Kashish signs them before the switch goes on.
"""

import json
import os
import pathlib
import re

from moonlight import disease_page, guide_page, mcp_paid_tier, privacy_page, site_chrome
from moonlight.disease_page import BRAND, SITE, TRIANGLE_SVG, esc

SETTING = "AGENTS_PAGE_ENABLED"
PATH = "/add"
OLD_PATH = "/agents"
ROOT = pathlib.Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "server.json"
WORDS_FILE = pathlib.Path(__file__).resolve().parent / "mcp_words.json"
PRIVACY_PATH = "/privacy"
CITATION_URL = "https://github.com/Moonlight-Clues/moonlight/blob/main/CITATION.cff"
CONTACT = "hello@moonlightclues.com"
REGISTRY_NAME = "com.moonlightclues/moonlight"
# Kept so a stand-in address is still told apart from the real one.
PLACEHOLDER = "https://example.invalid/mcp"
# The names that are not words (everything else in capitals below is a new sentence, and is UNSIGNED).
NOT_WORDS = ("SETTING", "PATH", "OLD_PATH", "ROOT", "REGISTRY", "WORDS_FILE", "PRIVACY_PATH", "CITATION_URL",
             "CONTACT", "REGISTRY_NAME", "PLACEHOLDER", "NOT_WORDS", "EXTRA_CSS", "SCRIPT", "TRIANGLE_SVG",
             "BRAND", "SITE", "COPY_EVENTS", "STEPS_WORDS", "TOOLS", "PROMPTS", "SAFETY", "STEP_NAME",
             "TRIALS_TOOL_SETTING", "TRIALS_TOOL", "DA2_CSS",
             "SHAPE_VIEW_SETTING", "SHAPE_IMAGE_SETTING", "CLAIM_CHECK_SETTING", "_SCRIPT", "SERVED_TOOLS")

# ---------------------------------------------------------------- the words
# Every line in this block is UNSIGNED. New words. Kashish signs them first.
TITLE = "Add Moonlight to your AI assistant"  # UNSIGNED
HEADING = "Add Moonlight to your AI assistant."  # UNSIGNED
DESCRIPTION = "How to add Moonlight to an AI assistant: the address, the setup steps, the tools and six example prompts."  # UNSIGNED
INTRO = "Once it is added, your assistant can read Moonlight's pages on diseases, medicines and proteins."  # UNSIGNED
ADDRESS_HEADING = "Address"  # UNSIGNED
ADDRESS_NOTE = "This address is a placeholder. A person writes the real address here before people are sent to this page."  # UNSIGNED
REGISTRY_LABEL = "Registry name"  # UNSIGNED
LISTING = "This is the one real listing of Moonlight in the MCP registry. A listing under any other name is not ours."  # UNSIGNED
COPY_WORD = "Copy"  # UNSIGNED
COPIED_WORD = "Copied"  # UNSIGNED
COPY_ADDRESS_LABEL = "Copy the address"  # UNSIGNED
COPY_PROMPT_LABEL = "Copy this prompt"  # UNSIGNED
SETUP_HEADING = "Set up"  # UNSIGNED
SETUP_NOTE = "Pick your assistant."  # UNSIGNED
STEP_NAME = "add-setup"
STEPS_WORDS = {
    "Claude": ("steps", "Customize, then Connectors, then Add, then Custom, then Web. Name: Moonlight."),  # UNSIGNED
    "Claude Code": ("code", "Run this in a terminal."),  # UNSIGNED
    "ChatGPT": ("steps", "Plugins, then the plus, then Add custom MCP server. Name: Moonlight."),  # UNSIGNED
    "VS Code": ("code", "Save this as .vscode/mcp.json in your project."),  # UNSIGNED
    "Cursor": ("code", "Paste this into .cursor/mcp.json."),  # UNSIGNED
    "Any other assistant": ("steps", "Look for the option to add a remote MCP server of the kind called streamable HTTP. Name it Moonlight."),  # UNSIGNED
}
TOOLS_HEADING = "The five tools"  # UNSIGNED
TOOLS_HEADING_SIX = "The six tools"  # UNSIGNED (ticket MCPTRIALS1: only while MCP_TRIALS_TOOL_ENABLED is on)
TOOLS_HEADING_SEVEN = "The seven tools"  # UNSIGNED (ticket ADD3: from the live count, no hand number)
TOOLS_HEADING_EIGHT = "The eight tools"  # UNSIGNED (ticket ADD3)
TOOLS_HEADING_NINE = "The nine tools"  # UNSIGNED (ticket ADD3)
TOOLS_HEADING_TEN = "The ten tools"  # UNSIGNED (ticket ADD3)
TOOLS_HEADING_ELEVEN = "The eleven tools"  # UNSIGNED (ticket ADD3)
TOOLS_HEADING_TWELVE = "The twelve tools"  # UNSIGNED (ticket ADD3)
TRIALS_TOOL_SETTING = "MCP_TRIALS_TOOL_ENABLED"  # the same name as mcp_server.TRIALS_TOOL_SETTING (a test holds them equal)
SHAPE_VIEW_SETTING = "MCP_SHAPE_VIEW_ENABLED"  # the same name as mcp_server.SHAPE_VIEW_SETTING (a test holds them equal)
SHAPE_IMAGE_SETTING = "MCP_SHAPE_IMAGE_ENABLED"  # the same name as mcp_server.SHAPE_IMAGE_SETTING (a test holds them equal)
CLAIM_CHECK_SETTING = "MCP_CLAIM_CHECK_ENABLED"  # the same name as mcp_server.CLAIM_CHECK_SETTING (a test holds them equal)
SHAPE_PROMPT = "Show me the shape of the PDE5A protein."  # UNSIGNED (ticket ADD3: only while MCP_SHAPE_VIEW_ENABLED or MCP_SHAPE_IMAGE_ENABLED is on)
CLAIM_PROMPT = "Is atomoxetine approved for Alzheimer disease? Check it with Moonlight."  # UNSIGNED (ticket ADD3: only while MCP_CLAIM_CHECK_ENABLED is on)
PROMPTS_HEADING = "Example prompts"  # UNSIGNED
NOT_HEADING = "What Moonlight does not do"  # UNSIGNED
NOT_LINES = (
    "It does not say whether a medicine will help or harm you.",  # UNSIGNED
    "It does not say which medicine is best, or what is approved in your country.",  # UNSIGNED
    "It does not give treatment advice, and it does not take the place of your doctor.",  # UNSIGNED
    "It does not keep what you asked.",  # UNSIGNED
)
COUNT_HEADING = "What we count"  # UNSIGNED
COUNT_LINE = privacy_page.AGENT_RECORDS + " " + privacy_page.AGENT_NOT_STORED  # UNSIGNED (ADD1: /privacy's own words, so they cannot drift)
COUNT_COPY = "On this page, a tap on a copy button is counted by the button's name, with no words."  # UNSIGNED
PRIVACY_LINK = "Privacy"  # UNSIGNED
SOURCES_HEADING = "Sources"  # UNSIGNED
SOURCES_LEAD = "Moonlight's facts come from these sources."  # UNSIGNED
INDEPENDENCE = "Moonlight is an independent project. It is not affiliated with or endorsed by the sources it uses."  # UNSIGNED
CITE_HEADING = "How to cite"  # UNSIGNED
CITE_LINES = (
    "To cite Moonlight, use the citation details kept with the open-source code.",  # UNSIGNED
    "Name the page you read, the date you read it and the Open Targets release shown above.",  # UNSIGNED
)
CITE_LINK = "CITATION.cff"  # UNSIGNED
MISTAKE_HEADING = "Report a mistake"  # UNSIGNED
MISTAKE_LINES = (
    "Found a mistake? Tell us the page, what is wrong and a source if you have one.",  # UNSIGNED
    "Please send no personal health information.",  # UNSIGNED
)
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")  # the line every page carries (signed)


def _words() -> dict:
    return json.loads(WORDS_FILE.read_text(encoding="utf-8"))


_FILE = _words()
# One line for each tool and the example prompts: AG3's file (a stub with the same keys until AG3 merges).
TOOLS = tuple((tool["name"], tool["line"]) for tool in _FILE["tools"])
PROMPTS = tuple(_FILE["prompts"])
TRIALS_TOOL = tuple((tool["name"], tool["line"]) for tool in _FILE["optional_tools"])  # ticket MCPTRIALS1


SERVED_TOOLS = tuple(json.loads((pathlib.Path(__file__).resolve().parent / "mcp_service_tools.json")
                                .read_text(encoding="utf-8"))["tools"])  # ticket ADD4


def _on(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "on", "yes")


def tools() -> tuple:
    """The tools the page lists: the ones the MCP service serves (ticket ADD4), from mcp_service_tools.json, not
    the website's own switches. Each line is mcp_server.tool_line's."""
    from moonlight import mcp_server
    return tuple((name, mcp_server.tool_line(name)) for name in SERVED_TOOLS)


def tools_heading_text(count: int) -> str:
    """'The N tools' from the live count. Ticket ADD3: no hand number."""
    return {
        5: TOOLS_HEADING,
        6: TOOLS_HEADING_SIX,
        7: TOOLS_HEADING_SEVEN,
        8: TOOLS_HEADING_EIGHT,
        9: TOOLS_HEADING_NINE,
        10: TOOLS_HEADING_TEN,
        11: TOOLS_HEADING_ELEVEN,
        12: TOOLS_HEADING_TWELVE,
    }[count]


def shown_prompts() -> tuple:
    """The six in the file, plus ADD3's SHAPE and CHECK prompts while those switches are on."""
    extra = []
    if _on(SHAPE_VIEW_SETTING) or _on(SHAPE_IMAGE_SETTING):
        extra.append(SHAPE_PROMPT)
    if _on(CLAIM_CHECK_SETTING):
        extra.append(CLAIM_PROMPT)
    return PROMPTS + tuple(extra)


def copy_events(prompt_count: int) -> list:
    return ["copy-address"] + [f"copy-prompt-{number}" for number in range(1, prompt_count + 1)]


COPY_EVENTS = copy_events(len(PROMPTS))

EXTRA_CSS = """
.add-block{margin:0 0 28px;max-width:68ch}
.add-note{color:var(--muted);margin:0 0 12px}
.add-row{display:flex;flex-wrap:wrap;align-items:center;gap:10px}
.add-address,.add-code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13px;line-height:1.45;background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin:8px 0 0;overflow-wrap:anywhere;white-space:pre-wrap}
.add-address{font-size:15px;margin:0;flex:1 1 260px}
.add-name{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;overflow-wrap:anywhere}
.add-copy{min-width:44px;min-height:44px}
.add-step p{margin:0 0 10px}
.add-tools,.add-prompts,.add-not{margin:0;padding-left:1.25em}
.add-tools li,.add-not li{margin:0 0 12px;padding-left:4px}
.add-prompts{list-style:none;padding-left:0}
.add-prompts li{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;margin:0 0 12px}
.add-prompts .add-prompt{flex:1 1 260px}
.add-sources{list-style:none;margin:0 0 14px;padding:0;border-top:1px solid var(--line)}
.add-sources li{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px;padding:10px 0;border-bottom:1px solid var(--line);font-size:14px}
.add-sources b{font-weight:700;color:var(--navy)}
.add-sources .add-what{color:var(--muted)}
.add-sources small{flex-basis:100%;font-size:12px;line-height:1.45;color:var(--muted)}
.add-sources small a{color:var(--teal-text)}
/* ADD1: links keep a 44 px tap area as padding cancelled by a negative margin, so a line adds no space. */
.add-block a{display:inline;min-height:0;padding:16px 0;margin:-16px 0}
.add-block p.add-link{margin-top:-6px}
.add-safety{font-weight:700}
"""

# Ticket DA2 / DA1-02 and DA1-03. Break the address at punctuation; at 1024 px line the column up with the header.
DA2_CSS = (
    ".add-address{overflow-wrap:break-word;word-break:normal}"
    "@media(min-width:1024px){body[data-page=\"add\"] main.wrap{max-width:760px}}"
)
EXTRA_CSS += DA2_CSS

# Copying, and counting the copy. No call leaves the page: the browser's own clipboard, then the site's Umami
# tag, which asks its before-send (moonlightVisit, wrapped here) what it may send.
_SCRIPT = """<script>
(function () {
  var COPY_EVENTS = %s;
  var COPY = %s, COPIED = %s;
  var visit = window.moonlightVisit;
  /* Umami's before-send. The site's own function drops every named event. A copy button's own name is let
     through, with nothing attached to it; the rest goes the site's way, so only what it lets through is sent. */
  window.moonlightVisit = function (type, payload) {
    if (type === "event" && payload && !payload.data && COPY_EVENTS.indexOf(payload.name) !== -1) {
      var bare = {}, key;
      for (key in payload) if (key !== "name") bare[key] = payload[key];
      var note = visit(type, bare);
      if (!note) return false;
      note.name = payload.name;
      return note;
    }
    return visit(type, payload);
  };
  document.addEventListener("click", function (event) {
    var button = event.target.closest ? event.target.closest("button[data-copy]") : null;
    if (!button) return;
    var text = button.getAttribute("data-copy");
    function done() {
      button.textContent = COPIED;
      setTimeout(function () { button.textContent = COPY; }, 2000);
    }
    function fallback() {
      var box = document.createElement("textarea");
      box.value = text;
      box.setAttribute("readonly", "");
      box.style.cssText = "position:fixed;opacity:0";
      document.body.appendChild(box);
      box.select();
      try { if (document.execCommand("copy")) done(); } catch (problem) { /* nothing to copy with */ }
      document.body.removeChild(box);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, fallback);
    else fallback();
  });
})();
</script>
"""


def _script(events: list) -> str:
    return _SCRIPT % (json.dumps(events), json.dumps(COPY_WORD), json.dumps(COPIED_WORD))


SCRIPT = _script(COPY_EVENTS)


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def address() -> str:
    """The one remote address in server.json."""
    document = json.loads(REGISTRY.read_text(encoding="utf-8"))
    return document["remotes"][0]["url"]


def _breakable_address(url: str) -> str:
    """The address with breaks only after punctuation, so a word such as com stays whole (DA2 / DA1-02)."""
    pieces, buf = [], []
    for ch in url:
        buf.append(ch)
        if ch in ".:/":
            pieces.append(esc("".join(buf)) + "<wbr>")
            buf = []
    if buf:
        pieces.append(esc("".join(buf)))
    return "".join(pieces)


def is_placeholder() -> bool:
    return address() == PLACEHOLDER


def _copy_button(text: str, event: str, label: str) -> str:
    return (f'<button type="button" class="ghost-btn add-copy" data-copy="{esc(text)}" '
            f'data-umami-event="{event}" aria-label="{esc(label)}" aria-live="polite">{esc(COPY_WORD)}</button>')


def _code(client: str, url: str) -> str:
    """The block to paste, for the clients that take one."""
    if client == "Claude Code":
        return f"claude mcp add --transport http moonlight {url}"
    if client == "VS Code":
        return json.dumps({"servers": {"moonlight": {"type": "http", "url": url}}}, indent=2)
    return json.dumps({"mcpServers": {"moonlight": {"url": url}}}, indent=2)  # Cursor


def _step(client: str, url: str) -> str:
    kind, text = STEPS_WORDS[client]
    body = _code(client, url) if kind == "code" else url
    return (f'<details class="wider-box add-step" name="{STEP_NAME}"><summary>{TRIANGLE_SVG}{esc(client)}</summary>'
            f'<p>{esc(text)}</p><pre class="add-code">{esc(body)}</pre></details>')


def _sources(proteins_on: bool, release: str) -> str:
    rows = "".join(guide_page.source_row(name, what, credit, "add-what")
                   for name, what, credit in guide_page.SOURCES
                   if proteins_on or name not in guide_page.PROTEIN_ONLY_SOURCES)
    line = f'<p class="add-note">{esc(site_chrome.RELEASE_LINE.format(release=release))}</p>' if release else ""
    return (f'<section class="add-block"><h2>{esc(SOURCES_HEADING)}</h2>\n<p class="add-note">{esc(SOURCES_LEAD)}</p>\n'
            f'<ul class="add-sources">{rows}</ul>\n{line}<p>{esc(INDEPENDENCE)}</p></section>\n')


def render(fingerprint: str = "", paper_url: str = "", release: str = "", proteins_on: bool = False) -> str:
    """The whole /add page. The address is whatever server.json holds."""
    url = address()
    robots = "noindex" if url == PLACEHOLDER else "index"
    note = f'<p class="add-note">{esc(ADDRESS_NOTE)}</p>\n' if url == PLACEHOLDER else ""
    steps = "\n".join(_step(client, url) for client in STEPS_WORDS)
    listed = tools()
    tools_heading = tools_heading_text(len(listed))
    shown = shown_prompts()
    events = copy_events(len(shown))
    tools_html = "".join(f"<li><b>{esc(name)}.</b> {esc(line)}</li>" for name, line in listed)
    prompts = "".join(
        f'<li><span class="add-prompt">{esc(line)}</span>{_copy_button(line, events[number], COPY_PROMPT_LABEL)}</li>'
        for number, line in enumerate(shown, 1))
    nots = "".join(f"<li>{esc(line)}</li>" for line in NOT_LINES)
    cite = "".join(f"<p>{esc(line)}</p>" for line in CITE_LINES)
    mistake = "".join(f"<p>{esc(line)}</p>" for line in MISTAKE_LINES)
    main = (
        f'<div class="intro"><h1>{esc(HEADING)}</h1><p>{esc(INTRO)}</p></div>\n'
        f'<section class="add-block"><h2>{esc(ADDRESS_HEADING)}</h2>\n{note}'
        f'<div class="add-row"><p class="add-address" id="agent-address">{_breakable_address(url)}</p>'
        f'{_copy_button(url, events[0], COPY_ADDRESS_LABEL)}</div>\n'
        f'<p class="add-note">{esc(REGISTRY_LABEL)}: <code class="add-name">{esc(REGISTRY_NAME)}</code></p>\n'
        f'<p class="add-note">{esc(LISTING)}</p></section>\n'
        f'<section class="add-block"><h2>{esc(SETUP_HEADING)}</h2>\n<p class="add-note">{esc(SETUP_NOTE)}</p>\n{steps}</section>\n'
        f'<section class="add-block"><h2>{esc(tools_heading)}</h2>\n<ul class="add-tools">{tools_html}</ul>{mcp_paid_tier.add_page_line()}</section>\n'
        f'<section class="add-block"><h2>{esc(PROMPTS_HEADING)}</h2>\n<ol class="add-prompts">{prompts}</ol></section>\n'
        f'<section class="add-block"><h2>{esc(NOT_HEADING)}</h2>\n<ul class="add-not">{nots}</ul></section>\n'
        f'<section class="add-block"><h2>{esc(COUNT_HEADING)}</h2>\n<p>{esc(COUNT_LINE)}</p>\n'
        f'<p>{esc(COUNT_COPY)}</p>\n<p class="add-link"><a href="{PRIVACY_PATH}">{esc(PRIVACY_LINK)}</a></p></section>\n'
        f'{_sources(proteins_on, release)}'
        f'<section class="add-block"><h2>{esc(CITE_HEADING)}</h2>\n{cite}\n'
        f'<p class="add-link"><a href="{CITATION_URL}">{esc(CITE_LINK)}</a></p></section>\n'
        f'<section class="add-block"><h2>{esc(MISTAKE_HEADING)}</h2>\n{mistake}\n'
        f'<p class="add-link"><a href="mailto:{CONTACT}">{CONTACT}</a></p></section>\n'
        f'<p class="add-safety">{esc(SAFETY)}</p>\n'
    )
    head = disease_page._head(f"{TITLE} | {BRAND}", DESCRIPTION, f"{SITE}{PATH}", robots, extra_css=EXTRA_CSS)
    footer = disease_page._footer(fingerprint, paper_url, release)
    tail = disease_page._umami_only()
    found = re.findall(r"<script defer[^>]*data-before-send=[^>]*></script>", tail)  # the site's one counter tag
    if len(found) != 1:
        raise RuntimeError("the page's Umami tag is not where the Add page expects it")
    tail = tail.replace(found[0], _script(events) + found[0], 1)
    return disease_page._shell(head, main, footer, ' data-page="add"', tail)
