"""Ticket AG3. Moonlight's MCP server: five read-only tools for AI assistants.

    moonlight_search(q)                     pages of diseases, medicines and proteins that match
    moonlight_get_disease(name_or_id)       the same answer as /disease/<slug>.json
    moonlight_get_medicine(name)            the same answer as /medicine/<slug>.json
    moonlight_get_protein(symbol)           the same answer as /protein/<slug>.json
    moonlight_list_corrections(disease=, medicine=)   the changes made by hand, as /corrections shows them

Like a second counter in the same library: it hands out the very same cards as the .json counter,
read from the same drawers (pages.sqlite, medicines.sqlite, proteins.sqlite, the hand lists), by
calling the same functions in this process. No HTTP hop, no Open Targets, no Gemini, no other host.

Every word it serves (instructions, titles, descriptions, error words, the six example prompts) is in
moonlight/mcp_words.json, all UNSIGNED (D2). The Open Targets release in the instructions is filled in
from the build (pages.sqlite's record) when the files are opened, never typed.

Each tool answers what its .json route answers. An error never stops at "not found": it says what went
wrong and how to fix the call, and a name with no match points to moonlight_search (D5). Every result
starts with the safety line, word for word, then "schema": "1", the version of its shape (bumped only when
a field is renamed, removed or changes meaning). The .json routes do not carry schema.

Each tool call writes one counting line (ticket AG6, mcp_counts.counted): the tool, the country a front
door wrote, ok or error, and how long it took. Never the words asked. Over stdio the SDK points the
process's stdout at stderr while it serves, so a counting line can never land in the protocol stream.

Two ways to reach it, both stateless (no session is kept between calls):
    python -m moonlight.mcp_server                       stdio (AG5H)
    python -m moonlight.mcp_server --http [--port 8001]  Streamable HTTP at /mcp
    uvicorn moonlight.mcp_server:app                     the same, as an ASGI app (AG4's service)

FastMCP is called MCPServer in mcp 2 (the SDK renamed it, same API); that is the class used here.

Ticket AG3b (MAIN 9) made it fit for its service:
    - SWITCHES are the four switches the tools read; deploy/mcp-service.yaml sets each to "1".
    - The three get tools take section, detail and cursor, handed straight to the .json routes (D3), so a
      long answer cut at data_json.TOKEN_CAP is read to its end by following next_cursor.
    - moonlight_list_corrections is cut at the same cap, newest first, with a cursor; it and search say their
      tokens and token_method, counted on the answer as served (schema included).
    - An old disease id (moved_addresses.json, obsolete_ids.json) goes where /disease/<id> sends it
      (api._moved_redirect), and the answer says moved_from.
    - Search shares /search's code: the rows in Found.sections() order (LIST1b's diseases-first rule), goes_to
      from one_search.json_answer, and each row's tag (Process, Trait or Label for an unlisted entry).
    moonlight_list_corrections still builds its answer from corrections_page.rows(): there is no corrections
    .json. The disease, medicine and protein tools give AG1's answers, rows and all.

Ticket MCP5-C (Glama score):
    - The SDK advertised resources while listing none. Moonlight has no resource templates: a trial-by-id
      template would have no matching tool (moonlight_find_trials is by disease, not NCT id), and disease,
      medicine and protein templates would duplicate the get tools. The resource handlers are dropped so
      initialize does not claim them.
    - moonlight_get_status() returns this build's release, fingerprint, trials-register read date, page
      counts and which tools are switched off. No arguments. Its words are in mcp_words.json under
      "status_tool", UNSIGNED, and are not assembled the way the five are. TOOL_NAMES stays the five.

Ticket AG3d (paging honesty: the AG5H-r review saw assistants state part of a list as its total):
    - Every list says "shown N of TOTAL" beside next_cursor, and cut_short whenever its rows are not the whole
      list. The get tools have it from the .json routes (data_json.paging, the same answers); corrections says
      it with the same words; search says it for each kind in sections (search takes no cursor).
    - An in_trials row keeps its trial phase without detail=full too (data_json.TRIAL_BRIEF_KEYS).
    - The descriptions say to follow next_cursor before stating any total. Every new word is UNSIGNED, and on
      Kashish's sheet, docs/ag3d/SHEET_AG3D.md.

Ticket AG3e (smaller first answers):
    - The three get tools and moonlight_list_corrections take limit, the rows of each list in one answer: a whole
      number from 1 to MOST_ROWS (200), DEFAULT_ROWS (25) when left out; any other value answers bad_argument.
      TOKEN_CAP still cuts on top. next_cursor goes on from the last row shown, whatever the limit. Search keeps
      SEARCH_ROWS of each kind. The .json routes take no limit and keep their MAX_ROWS (api.disease_json and its
      two siblings are the routes' own code, with the row count as an argument).
    - Each description ends with one example call, and each get tool's names the codes of its "error" field.
      Every new word is UNSIGNED, and on Kashish's sheet, docs/ag3e/SHEET_AG3E.md.

Ticket MCP2 (the MCP service only; the website is unchanged):
    - GET and DELETE on /mcp and /mcp/ answer 405 with Allow: POST. /mcp/ is the same path as /mcp,
      not a redirect.
    - subscriptions/listen sends the acknowledgement, then the result, and the stream closes.
      mcp 2.3.0's MCPServer has no public hook for that handler, so it is registered on
      _lowlevel_server. A test fails if that hook is gone or a public one appears.
    - An empty input says "Nothing was given; {tool} needs {what}." Those words are UNSIGNED.

Ticket MCP2 (counts by section; the website's .json routes are unchanged):
    - moonlight_get_disease and moonlight_get_medicine with no section (and no cursor) answer the counts and the
      Approved list only. in_trials and new_clues come only when asked for by section, so the clues are not
      asked for either. A page with no tabs (a withdrawn medicine's short page) is answered as before.
    - A disease's counts hold new_clues_opposite_way, right after new_clues (new_clues stays the main list's
      number): the clues in the folded opposite-way box, read from pages.sqlite's clues_opposite. Its means line
      is the website's own heading over that box (engine.OPPOSITE_BOX_LABEL). new_clues + new_clues_opposite_way
      is tabs.new_clues.rows_total. No new words.

Ticket MCPTRIALS1 (a sixth tool, off unless MCP_TRIALS_TOOL_ENABLED is set when the server is built):
    moonlight_find_trials(disease, country=, page=)   the trials /trials lists for one disease, 50 an answer
    The same file, freshness rule, hide list and order as /trials (trials_page.index_for). The disease is found the way
    moonlight_get_disease finds it. Zero trials, and a disease with no match, are answers that say so. Its words are in
    mcp_words.json under "optional_*", UNSIGNED. Off, the five tools' answers and descriptions are byte for byte as before.

Ticket MCP5-A (Glama tool-definition score). The six descriptions and titles in mcp_words.json are rewritten,
ALL UNSIGNED. Each description is at most 100 words. Token-limit repeats, error-code lists, return-shape narration
and the citation detail moved into the output schema's field descriptions or the server instructions. The published
output schema is a description of the answer; the answer itself is still the dict the tool returns, validated as
dict[str, Any], so the bytes of a tool answer do not change. The safety line in every result is unchanged.

Ticket MCP5-B2a (one trial, off unless MCP_TRIAL_DETAIL_ENABLED is set when the server is built):
    moonlight_get_trial(nct_id, cursor=)   one trial from the pinned trials file (trials.py reads it)
    An NCT number the file does not hold answers with the existing no_match shape. Its words are under
    "trial_detail", UNSIGNED. Off, the tool is not listed, and moonlight_find_trials keeps the description
    main serves.

Ticket SHAPE2 (the protein's shape inside an AI chat, off unless MCP_SHAPE_VIEW_ENABLED is set when the server is
built, with DATA_JSON_ENABLED and PROTEIN_PAGES_ENABLED): an MCP Apps panel, moonlight/mcp_shape_view.py.
    - moonlight_get_protein's tools/list entry carries _meta.ui.resourceUri, and the panel is served as the one
      resource, ui://moonlight/shape3d.html (resources/list and resources/read are kept for it).
    - A protein with a pinned AlphaFold file gets the panel's two keys in the result's _meta (beside the SDK's
      serverInfo stamp, which every result carries on main too); any other protein gets neither key.
      The answer itself (content and structuredContent) and SCHEMA are unchanged.
    - Off, or if a pinned file's hash is wrong, nothing differs from main by a byte: no panel keys, no resource.

Ticket SHAPE1 (a still picture of the protein's shape, for assistants without MCP Apps, off unless
MCP_SHAPE_IMAGE_ENABLED is set when the server is built, with PROTEIN_PAGES_ENABLED and DATA_JSON_ENABLED):
    - moonlight_get_protein's answer for a protein with a pinned AlphaFold file gets, after the answer's own text,
      one image item (image/png, moonlight/mcp_shape_image.py) and one text line (UNSIGNED) with the credit and the
      protein page's address. The text and structuredContent are the answer the tool gives without the picture.
    - The answer, picture and line included, stays under TOKEN_CAP: the picture counts as
      mcp_shape_image.IMAGE_TOKENS. When it would pass, the rows of each list are cut further, as the cap does.
    - Off, every get_protein answer is main's, byte for byte. SCHEMA is unchanged.

Ticket SHAPE3 (the shape's own tool). SHAPE2's panel and SHAPE1's picture moved off moonlight_get_protein, which is
text only again (no ui:// link, no panel data, no image, whatever the switches), onto a tool of their own:
    moonlight_show_protein_shape(symbol)   one protein's AlphaFold shape, found the way get_protein finds it
    - Listed (and registered) only while MCP_SHAPE_VIEW_ENABLED or MCP_SHAPE_IMAGE_ENABLED is on when the server is
      built, with PROTEIN_PAGES_ENABLED and DATA_JSON_ENABLED (shape_tool_enabled). Its words are under "shape_tool"
      in mcp_words.json, UNSIGNED.
    - The answer: the safety line, schema, the protein's id, symbol, full name, UniProt id (the pinned model's) and
      page address, AlphaFold DB's credit and entry page, the release, build, sources with licences and tokens.
      With the panel on, the tool's tools/list entry carries _meta.ui.resourceUri and the result carries the panel's
      _meta (SHAPE2's, unchanged). With the picture on, the result's content gets SHAPE1's image and credit line.
    - A protein with no pinned shape answers no_shape with its page's address; a name with no page answers no_match
      or no_match_choices, as get_protein does.
    - With both shape switches off, tools/list and every answer are main's, byte for byte. moonlight_get_status
      names the tool under switched_off only while a shape switch is on and get_protein's own two are not.

Ticket MCPFIT1 (the limit on the text that is sent). An answer goes out indented by 2, about half as long again as the
compact form the .json routes send, and its size was taken on the compact form. Every size check and every "tokens" here
is now taken on received_text, the text the client gets; an answer over TOKEN_CAP is cut to fewer rows, with next_cursor,
as before. What is sent keeps its indentation and its words, and the .json routes still count their own compact text.

Ticket MCP10 (the paid tier named, off unless MCP_PAID_TIER_URL holds an https address; moonlight/mcp_paid_tier.py):
    - The instructions end with one passage more, and every result but an error ends with one field more, paid_tier.
      moonlight_get_status's says it is on and gives the plain address. Names, descriptions and arguments do not change.
    - The field counts in "tokens" and under TOKEN_CAP. An answer with no room for it goes without it, so the rows of
      an answer are the same with the switch on or off, and the safety line is never what gives way.
"""

import argparse
import contextlib
import dataclasses
import functools
import inspect
import json
import logging
import os
import pathlib
import sqlite3
import urllib.parse
import zlib
from typing import Annotated, Any, Callable, List, Optional, Tuple

import anyio
import pydantic_core
from fastapi import HTTPException
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.prompts.base import Prompt
from mcp.types import (
    ImageContent,
    SubscriptionFilter,
    SubscriptionsAcknowledgedNotification,
    SubscriptionsAcknowledgedNotificationParams,
    SubscriptionsListenRequestParams,
    SubscriptionsListenResult,
    TextContent,
    ToolAnnotations,
)
from pydantic import Field, WithJsonSchema

from moonlight import (api, claim_check, corrections_page, data_json, description_credits, disease_page,
                       expanded_access_mcp, mcp_counts, mcp_paid_tier, mcp_shape_image, mcp_shape_view, medicine_page,
                       one_search, ot_copy, protein_page, protein_science_mcp, protein_shape, trials, trials_page, version)
from moonlight.mcp_counts import counted  # ticket AG6: one counting line per call, never the words of it

SAFETY_LINE = data_json.SAFETY_LINE  # the safety band of every page, word for word
SCHEMA = "1"  # every answer's shape. Bump it when a field is renamed, removed or changes meaning.
SITE = data_json.SITE
NAME = "moonlight"
HTTP_PATH = "/mcp"
SEARCH_ROWS = 25  # rows of each kind after the whole matches (/search shows 3 and links the rest)
DEFAULT_ROWS = 25  # ticket AG3e: rows of each list in an answer when no limit is given
MOST_ROWS = data_json.MAX_ROWS  # the largest limit, the .json routes' own 200
TOKEN_CAP = data_json.TOKEN_CAP  # no answer passes it (D3)
# Ticket AG3b. The switches the tools read, each "1" on the MCP's service (deploy/mcp-service.yaml):
# the .json routes, the medicine pages, the one search and the protein pages.
SWITCHES = (data_json.SETTING, api.MEDICINE_PAGES_SETTING, api.ONE_SEARCH_SETTING, protein_shape.SETTING)
CANDIDATES = 5  # pages offered when a name matches no page, or more than one

# ---------------------------------------------------------------- the words
# All in mcp_words.json, UNSIGNED: Kashish signs them before the server goes live (D2).

WORDS_FILE = pathlib.Path(__file__).with_name("mcp_words.json")
WORDS = json.loads(WORDS_FILE.read_text(encoding="utf-8"))
TOOLS = {tool["name"]: tool for tool in WORDS["tools"]}  # in the file's order
TOOL_NAMES = tuple(TOOLS)  # moonlight_search, moonlight_get_disease, ... (AG4's mcp_service.TOOLS)
RESEARCH_ONLY = WORDS["research_only"]
CITE = WORDS["cite"]
# Ticket MCPTRIALS1. A sixth tool, moonlight_find_trials, behind its own switch, off by default. Its words are in the
# file's "optional_*" keys, so TOOLS and TOOL_NAMES stay the five of AG3, and nothing the five serve changes.
OPTIONAL_TOOLS = {tool["name"]: tool for tool in WORDS["optional_tools"]}
TRIALS_TOOL = "moonlight_find_trials"
# Ticket ADD2: the six example prompts are named by what they do, in the order of mcp_words.json's "prompts".
PROMPT_NAMES = ("disease_medicines", "trials_by_country", "medicine_uses", "protein_medicines", "hand_corrections", "search")
TRIALS_TOOL_SETTING = "MCP_TRIALS_TOOL_ENABLED"  # add_page.py and mcp_service.py read the same name
TRIALS_ROWS = 50  # most trials in one answer
# Ticket MCP5-B2a. One trial, behind its own switch, off by default. The words live under "trial_detail",
# not in "tools" or "optional_tools": the five tools, and the Add page's optional-tool list, stay as they are.
DETAIL_TOOL = "moonlight_get_trial"
DETAIL_SETTING = "MCP_TRIAL_DETAIL_ENABLED"
# Ticket MCP5-C. Always on; not in TOOLS / TOOL_NAMES, so the five and the Add page stay as they were.
STATUS_TOOL = "moonlight_get_status"
STATUS_WORDS = WORDS["status_tool"]
# Ticket SHAPE3. The protein shape's own tool: SHAPE2's panel and SHAPE1's picture, listed only while one of the two
# shape switches is on (with get_protein's own two). Its words are under "shape_tool", UNSIGNED.
SHAPE_TOOL = "moonlight_show_protein_shape"
SHAPE_WORDS = WORDS["shape_tool"]
# Ticket ADD3. The Add page's extra example prompts sit behind these names. SHAPE and CHECK1
# register tools with the same switches; listed_tool_names() grows when those tickets land.
SHAPE_VIEW_SETTING = "MCP_SHAPE_VIEW_ENABLED"
SHAPE_IMAGE_SETTING = "MCP_SHAPE_IMAGE_ENABLED"
CLAIM_CHECK_SETTING = "MCP_CLAIM_CHECK_ENABLED"
RESOURCE_METHODS = ("resources/list", "resources/templates/list", "resources/read",
                    "resources/subscribe", "resources/unsubscribe")


def description(tool: str) -> str:
    """Ticket MCP5-A. The short description tools/list serves, from the file's sentences. UNSIGNED.

    Ticket MCP5-B2a. moonlight_find_trials names moonlight_get_trial while MCP_TRIAL_DETAIL_ENABLED is on.
    With that switch off, the description is the file's sentences, the same words main serves.

    Ticket MCP5-D. While that switch is on, the sibling sentence sits before the safety line, not after it.

    Ticket CHECK1. While MCP_CLAIM_CHECK_ENABLED is on, moonlight_get_disease's argument sentence ends by naming
    moonlight_check_claim (its "breast cancer" example goes, to stay within MCP5-A's 100 words), so its last
    three sentences stay where MCP5-A keeps them. With the switch off, it is main's sentences.
    """
    if tool == STATUS_TOOL:
        return " ".join(STATUS_WORDS["description"])  # MCP5-C: its own short shape, not the five's assembler
    if tool == SHAPE_TOOL:
        return " ".join(SHAPE_WORDS["description"])  # ticket SHAPE3: its own sentences, UNSIGNED
    said = TOOLS.get(tool) or OPTIONAL_TOOLS[tool]
    parts = list(said["sentences"])
    if tool == TRIALS_TOOL and trial_detail_enabled():
        parts = parts[:-1] + [said["sibling"]] + [parts[-1]]
    if tool == "moonlight_get_disease" and claim_check.enabled():
        said = WORDS["claim_check"]
        parts = [said["sibling_sentence"] if part == said["sibling_replaces"] else part for part in parts]
    return " ".join(parts)


def output_properties(tool: str) -> dict:
    """Descriptions of answer fields, published on the output schema. Not part of any answer. UNSIGNED."""
    said = TOOLS.get(tool) or OPTIONAL_TOOLS[tool]
    props = dict(said.get("output") or {})
    if said.get("clues"):
        props["research"] = WORDS["clues"]
    if said.get("trials") and "counts" in props:
        props["counts"] = props["counts"] + " " + WORDS["trials"]
    return props


def definition_text(tool: str) -> str:
    """The description plus the output-schema field descriptions, where MCP5-A moved the long narration."""
    return description(tool) + " " + " ".join(output_properties(tool).values())


def _publish_output_schema(made: MCPServer, name: str) -> None:
    """Replace the published schema only. output_model stays dict[str, Any], so answers are not reshaped."""
    info = made._tool_manager.get_tool(name)
    properties = {key: {"description": text} for key, text in output_properties(name).items()}
    info.__dict__.pop("output_schema", None)
    info.fn_metadata.output_schema = {
        "additionalProperties": True,
        "properties": properties,
        "title": name + "DictOutput",
        "type": "object",
    }


def release() -> str:
    """The Open Targets release of the build the pages were drawn from, as the .json answers say it."""
    record = api._pages.record if api._pages is not None else {}
    found = (record.get("release") or "").strip()
    return data_json.RELEASE.format(release=found) if found else "Open Targets"


def instructions() -> str:
    return " ".join(WORDS["instructions"]).format(release=release()) + mcp_paid_tier.instructions()  # MCP10: "" when off


def refresh() -> None:
    """Put the build's release into the instructions the server hands out. Called once the files are open."""
    server._lowlevel_server.instructions = instructions()


DESCRIPTIONS = {tool: description(tool) for tool in TOOL_NAMES}
TOOL_NOTE = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True)


def _error(code: str, **fill) -> dict:
    """An answer that says what went wrong and how to fix the call (D5). Never a bare "not found"."""
    said = WORDS["errors"].get(code) or WORDS["optional_errors"][code]  # MCPTRIALS1: its two codes are optional
    return {"error": code, "message": said["message"].format(**fill), "how_to_fix": said["how_to_fix"].format(**fill)}


def _rows(limit: Any) -> Optional[int]:
    """Ticket AG3e. The rows a list may hold for this limit: a whole number from 1 to MOST_ROWS (a whole number
    sent as 7.0 too), or None for anything else (0, 201, "x", "25", true, null)."""
    if isinstance(limit, bool):
        return None
    if isinstance(limit, float) and limit.is_integer():
        limit = int(limit)
    return limit if isinstance(limit, int) and 1 <= limit <= MOST_ROWS else None


def _bad_limit(limit: Any, tool: str) -> dict:
    """bad_argument, in the limit's own words (mcp_words.json, errors.bad_limit)."""
    try:
        typed = json.dumps(limit, ensure_ascii=False)
    except (TypeError, ValueError):
        typed = repr(limit)
    return {**_error("bad_limit", typed=typed, tool=tool), "error": "bad_argument"}


# ---------------------------------------------------------------- the size of what is sent (ticket MCPFIT1)

def received_text(answer: dict) -> str:
    """The text a client receives for this answer: the safety line and schema first, then written as the SDK writes a
    tool's answer (mcp's func_metadata._convert_to_content: JSON indented by 2). A test holds the two equal."""
    return _as_sent(_paid_tier(_safe(answer)))


def _as_sent(answer: dict) -> str:
    return pydantic_core.to_json(answer, fallback=str, indent=2).decode()


def _measured(moved_from: Optional[str] = None):
    """While an answer is built, "tokens" and TOKEN_CAP are measured on received_text (data_json.sent_as), with what is
    put on the answer after its rows are cut: Orphanet's statement (DEF1) and moved_from (AG3b)."""
    def text_of(answer: dict) -> str:
        if moved_from:
            answer = {**answer, "moved_from": moved_from}
        return received_text(description_credits.attach(answer))
    return data_json.sent_as(text_of)


# ---------------------------------------------------------------- the answers

def _body(route: Callable[..., Any], slug: str, section: str = "", detail: str = "",
          cursor: str = "", rows: int = DEFAULT_ROWS, moved_from: Optional[str] = None,
          **more: Any) -> Tuple[int, Optional[dict]]:
    """A .json route's own answer and status, called in this process with the same arguments (AG3b), and
    rows a list (AG3e). (404, None) for its 404; (400, its refusal) for an argument it does not take.
    Ticket MCPFIT1: cut to TOKEN_CAP on the text this server sends, not on the route's compact body."""
    try:
        with _measured(moved_from):
            answer = route(slug, section, detail, cursor, rows, **more)
        return answer.status_code, json.loads(answer.body)  # AG1: its 404 and 400 are responses
    except HTTPException as refused:
        if refused.status_code != 404:
            raise
        return 404, None


def _names() -> Optional[one_search.Names]:
    """Every name the one search reads. The app's own when ONE_SEARCH_ENABLED built it; otherwise built
    here once, the same way, from the files the app opened. Only for finding a page by its name."""
    global _built
    if api._one_search is not None:
        return api._one_search
    if _built is None:
        known = api._addresses()
        _built = one_search.Names.build(api._pages, ot_copy.current(), api._medicines or api._protein_medicines,
                                        known[1] if known is not None else (), proteins=api._proteins)
    return _built


_built: Optional[one_search.Names] = None


def forget() -> None:
    """For tests: forget the names built here."""
    global _built
    _built = None


def _row(entry: one_search.Entry, also: Optional[str] = None) -> dict:
    row = {"kind": entry.kind, "id": entry.id, "name": entry.name, "url": SITE + entry.href, "listed": entry.listed}
    if also:
        row["also_called"] = also
    return row


def _by_name(kind: str, text: str) -> Tuple[Optional[str], List[dict]]:
    """(slug, []) when exactly one page of this kind has this whole name; otherwise (None, a few pages
    of this kind the search found, to choose from)."""
    names = _names()
    if names is None:
        return None, []
    found = names.search(text)
    whole = [hit.entry for hit in found.exact if hit.entry.kind == kind]
    if len(whole) == 1:
        return whole[0].slug, []
    near = whole or [hit.entry for hit in found.rows if hit.entry.kind == kind]
    return None, [_row(entry) for entry in near[:CANDIDATES]]


def _moved_disease(text: str) -> Optional[Tuple[str, Optional[str]]]:
    """Ticket AG3b. (the old id or address, the slug of the page it goes to, or None when it goes to the
    A to Z list) for an id or address in moved_addresses.json or obsolete_ids.json, as /disease/<id>
    sends it (api._moved_redirect, the same code); None for anything else."""
    if api._pages is None:
        return None
    old = text.replace(":", "_")  # EFO:0000384 is EFO_0000384; a slug never holds ":"
    redirect = api._moved_redirect(old)
    if redirect is None:
        return None
    where = redirect.headers["location"].split("?", 1)[0]
    prefix = "/disease/"
    return old, urllib.parse.unquote(where[len(prefix):]) if where.startswith(prefix) else None


def _disease_slug(text: str) -> Optional[str]:
    pages = api._pages
    if pages is None:
        return None
    if disease_page.SLUG.fullmatch(text) and pages.by_slug(text) is not None:
        return text
    if api._DISEASE_ID.fullmatch(text.replace(":", "_")):
        return pages.slug_of(text.replace(":", "_"))
    return None


def _medicine_slug(text: str) -> Optional[str]:
    medicines = api._medicines
    if medicines is None:
        return None
    if medicine_page.SLUG.fullmatch(text) and medicines.by_slug(text) is not None:
        return text
    if medicine_page.CHEMBL_ID.fullmatch(text):
        row = medicines.by_id(text.upper())
        if row is not None:
            return row["slug"]
    return medicines.moved(text)  # a form's id, or the slug of a form's name


def _protein_slug(text: str) -> Optional[str]:
    proteins = api._proteins
    if proteins is None:
        return None
    if protein_page.SLUG.fullmatch(text) and proteins.by_slug(text) is not None:
        return text
    return proteins.slug_of(text)  # an Open Targets id, or a symbol in other capitals


@dataclasses.dataclass(frozen=True)
class Kind:
    key: str  # "disease"
    tool: str  # "moonlight_get_disease"
    what: str  # "a disease name or id"
    example: str  # an example for the error words
    on: Callable[[], bool]  # the page's own switches, as its .json route reads them
    slug_of: Callable[[str], Optional[str]]
    route: Callable[..., Any]  # the .json route's own code, with the rows of each list (AG3e)


def _protein_full(slug: str, section: str = "", detail: str = "", cursor: str = "",
                  rows: int = DEFAULT_ROWS) -> Any:
    """The protein's .json answer with detail=full (ticket D3), so each clue keeps its medicines and whether
    each turns the protein up or down: every result shows the direction (a safety rule). A detail other
    than full is handed on, so the route refuses it in its own words."""
    return api.protein_json(slug, section, detail or data_json.FULL, cursor, rows)


def _kinds() -> dict:
    return {
        "disease": Kind("disease", "moonlight_get_disease", "a disease name or id", '"asthma" or "MONDO_0004979"',
                        data_json.enabled, _disease_slug, api.disease_json),
        "medicine": Kind("medicine", "moonlight_get_medicine", "a medicine name or ChEMBL id",
                         '"sildenafil" or "CHEMBL192"', lambda: data_json.enabled() and api._medicine_pages_on(),
                         _medicine_slug, api.medicine_json),
        "protein": Kind("protein", "moonlight_get_protein", "a gene symbol or Open Targets id",
                        '"PDE5A" or "ENSG00000138735"', lambda: data_json.enabled() and api._protein_pages_on(),
                        _protein_slug, _protein_full),
    }


def _page_answer(key: str, text: str, section: str = "", detail: str = "", cursor: str = "",
                 limit: Any = DEFAULT_ROWS) -> Tuple[dict, Optional[str]]:
    """(the answer, the page's slug when one was found). section, detail and cursor go to the route as given,
    with limit rows a list (AG3e)."""
    kind = _kinds()[key]
    text = (text or "").strip()[:one_search.QUERY_LONGEST]
    if not kind.on():
        return _error("switched_off", kind_title=key.capitalize(), site=SITE), None
    rows = _rows(limit)
    if rows is None:
        return _bad_limit(limit, kind.tool), None
    if not text:
        return _error("empty", what=kind.what, tool=kind.tool, example=kind.example), None
    moved = _moved_disease(text) if key == "disease" else None  # first, as /disease/<id> does
    slug = moved[1] if moved is not None else kind.slug_of(text)
    if moved is not None and slug is None:
        return {**_error("moved_no_page", typed=text), "moved_from": moved[0]}, None
    candidates: List[dict] = []
    if slug is None:
        slug, candidates = _by_name(key, text)
    more = {"box_count": True} if key == "disease" else {}  # ticket MCP2: the folded box's own count
    more["moved_from"] = moved[0] if moved is not None else None  # ticket MCPFIT1: counted before the rows are cut
    status, answer = 404, None
    if slug:
        # Ticket MCP2. No section is the counts and the Approved list; in_trials and new_clues by section. A page
        # with no tabs (a withdrawn medicine's short page) refuses "approved", and is then asked as it was.
        small = key in ("disease", "medicine") and not section and not cursor
        status, answer = _body(kind.route, slug, "approved" if small else section or "", detail or "",
                               cursor or "", rows, **more)
        if small and status == 400:
            status, answer = _body(kind.route, slug, "", detail or "", "", rows, **more)
    if status == 400 and answer is not None:  # an argument the route does not take: its own words
        return _error("bad_argument", words=answer["error"], tool=kind.tool), None
    if status != 200:
        answer = None
    if answer is not None and moved is not None:  # the page it moved to, saying where from (AG3b)
        rest = {k: v for k, v in answer.items() if k != "safety"}
        with _measured():
            answer = data_json.with_tokens({"safety": answer["safety"], "moved_from": moved[0], **rest})
    if answer is None:
        if candidates:
            return {**_error("no_match_choices", kind=key, typed=text, tool=kind.tool), "matches": candidates}, None
        return _error("no_match", kind=key, typed=text, tool=kind.tool), None
    return answer, slug


def _ea_section_asked(key: str, section: str) -> bool:
    """Ticket EA3. The expanded access section (expanded_access_mcp.SECTION) asked of a disease or a medicine, while
    EXPANDED_ACCESS_ENABLED is on. Off, the word is handed to the route like any other section, which refuses it in
    its own words, as before."""
    return key in ("disease", "medicine") and section == expanded_access_mcp.SECTION and expanded_access_mcp.enabled()


def _ea_section_answer(key: str, text: str, detail: str = "", cursor: str = "", limit: Any = DEFAULT_ROWS) -> dict:
    """Ticket EA3. The page's head as _page_answer gives it (its errors, its moved_from, as before), then the expanded
    access section (expanded_access_mcp). _page_answer itself is main's, unchanged."""
    kind = _kinds()[key]
    head, slug = _page_answer(key, text, "", "", "", limit)
    if slug is None:
        return head
    if (detail or "") not in ("", data_json.FULL):
        return _error("bad_argument", words=data_json.BAD_DETAIL, tool=kind.tool)
    if cursor and not cursor.isdigit():
        return _error("bad_argument", words=data_json.BAD_CURSOR, tool=kind.tool)
    with _measured(head.get("moved_from")):
        answer = expanded_access_mcp.answer(head, key, int(cursor) if cursor else 0, _rows(limit))
    if "moved_from" in head:
        rest = {k: v for k, v in answer.items() if k not in ("safety", "tokens", "token_method")}
        with _measured():
            answer = data_json.with_tokens({"safety": answer["safety"], "moved_from": head["moved_from"], **rest})
    return answer


def disease_answer(name_or_id: str, section: str = "", detail: str = "", cursor: str = "",
                   limit: Any = DEFAULT_ROWS) -> dict:
    # Ticket DEF1. With DESCRIPTION_CREDITS_ENABLED off, attach returns this dict unchanged.
    return description_credits.attach(_page_answer("disease", name_or_id, section, detail, cursor, limit)[0])


def medicine_answer(name: str, section: str = "", detail: str = "", cursor: str = "",
                    limit: Any = DEFAULT_ROWS) -> dict:
    return _page_answer("medicine", name, section, detail, cursor, limit)[0]


def protein_answer(symbol: str, section: str = "", detail: str = "", cursor: str = "",
                   limit: Any = DEFAULT_ROWS) -> dict:
    """AG1's answer carries the protein page's New clues box itself (tabs.new_clues: one row per disease,
    A to Z, the medicines inside A to Z, each with whether it turns the protein up or down).

    Ticket SCI1f. section "science", only when asked for by name and only while SCIENTIST_VIEW_ENABLED is
    on: the protein's science row and the two L14 source lines, or "science": null when the page has no row.
    Off, or any other section, this is the page answer, byte for byte."""
    if section == protein_science_mcp.SECTION and protein_science_mcp.enabled():
        return _science_section_answer(symbol, detail, cursor, limit)
    return _page_answer("protein", symbol, section, detail, cursor, limit)[0]


def _science_section_answer(symbol: str, detail: str = "", cursor: str = "",
                            limit: Any = DEFAULT_ROWS) -> dict:
    """The page's head as _page_answer gives it (its errors, as before), then the science section.
    _page_answer itself is unchanged."""
    head, slug = _page_answer("protein", symbol, "", "", "", limit)
    if slug is None:
        return head
    if (detail or "") not in ("", data_json.FULL):
        return _error("bad_argument", words=data_json.BAD_DETAIL, tool="moonlight_get_protein")
    if cursor and not str(cursor).isdigit():
        return _error("bad_argument", words=data_json.BAD_CURSOR, tool="moonlight_get_protein")
    with _measured():
        return protein_science_mcp.answer(head, slug)


def _sized(answer: dict) -> dict:
    """The answer as the tool serves it (safety, schema, the rest), with its own token count (D3), counted on the
    text the client receives (ticket MCPFIT1)."""
    with _measured():
        return data_json.with_tokens(_safe(answer))


def _search_row(hit: one_search.Hit, exact: bool) -> dict:
    """A search row: AG3's fields, then the tag /search shows on it (Process, Trait or Label for an unlisted
    entry of not_diseases.json, LIST1) and whether it matched whole."""
    return {**_row(hit.entry, hit.also), "tag": hit.entry.shown_tag, "exact": exact}


def search_answer(q: str) -> dict:
    """/search's answer, from /search's own code: the same one_search.Names under the same switch
    (ONE_SEARCH_ENABLED), the rows in Found.sections() order (LIST1b: the diseases may come before the
    whole-name matches), up to SEARCH_ROWS of each kind, and goes_to from one_search.json_answer (AG2b).
    No "Did you mean" (that asks Gemini). Cut to fewer rows of each kind if it would pass TOKEN_CAP."""
    text = (q or "").strip()[:one_search.QUERY_LONGEST]
    names = api._one_search if api._one_search_on() else None
    if names is None:
        return _error("search_off")
    if not text:
        return _error("empty", what="the words to look for", tool="moonlight_search", example='"asthma"')
    found = names.search(text)
    shared = one_search.json_answer(names, text, found=found)
    limit = SEARCH_ROWS
    while True:
        rows: List[dict] = []
        more = {}
        sections = {}
        for kind, hits in found.sections():
            if kind is None:
                rows += [_search_row(hit, True) for hit in hits]
                continue
            rows += [_search_row(hit, False) for hit in hits[:limit]]
            if len(hits) > limit:
                more[kind.key] = len(hits) - limit
            sections[kind.key] = _search_section(kind.key, min(limit, len(hits)), len(hits))
        answer = {"query": shared["query"], "url": SITE + one_search.path(text),
                  "goes_to": SITE + shared["goes_to"] if shared["goes_to"] else None, "results": rows,
                  "more": more, "sections": sections,
                  "sources": [dict(data_json.OPEN_TARGETS), dict(data_json.HGNC)]}
        if not rows:
            answer["note"] = WORDS["notes"]["no_results"]
        answer = _sized(answer)
        if answer["tokens"] <= TOKEN_CAP or limit == 0:
            return answer
        limit = max(0, min(limit - 1, int(limit * TOKEN_CAP / answer["tokens"] * 0.9)))


def _search_section(kind: str, shown: int, total: int) -> dict:
    """Ticket AG3d. One kind's rows in a search answer: rows_total, "shown N of TOTAL" (data_json.SHOWN), and a
    cut-short line when more pages of the kind match than are listed. Search takes no cursor: the rest are on
    the search page (the answer's url), or found with more words."""
    out = {"rows_total": total, "shown": data_json.SHOWN.format(shown=shown, total=total)}
    if shown < total:
        out["cut_short"] = WORDS["reading_on"]["cut_short_search"].format(shown=shown, total=total, kind=kind)
    return out


def _named(text: str) -> str:
    """A name or id, as the corrections' rows name it (names.json maps ids to names), folded."""
    names = corrections_page._read("names") or {}
    return (names.get(text.upper()) or names.get(text.replace(":", "_")) or text).strip().casefold()


def corrections_answer(disease: str = "", medicine: str = "", cursor: str = "", limit: Any = DEFAULT_ROWS) -> dict:
    """corrections_page.rows(), the rows /corrections draws, newest first. A disease keeps that disease's
    rows; a medicine keeps that medicine's rows, the "All pages" ones too (they apply on every disease
    page). Ticket AG3b: rows from cursor on, under TOKEN_CAP, with rows_total and next_cursor; ticket AG3e: at
    most limit of them (DEFAULT_ROWS when not given)."""
    disease, medicine, cursor = (disease or "").strip(), (medicine or "").strip(), (cursor or "").strip()
    rows_wanted = _rows(limit)
    if rows_wanted is None:
        return _bad_limit(limit, "moonlight_list_corrections")
    if disease and medicine:
        return _error("both_filters")
    if cursor and not cursor.isdigit():
        return _error("bad_cursor", typed=cursor)
    rows = corrections_page.rows()
    if disease:
        rows = [row for row in rows if row.disease.casefold() == _named(disease)]
    elif medicine:
        rows = [row for row in rows if row.medicine.casefold() == _named(medicine)]
    every = [{"date": row.date, "disease": row.disease, "medicine": row.medicine, "note": " ".join(row.lines),
              "correction_id": row.correction_id, "report": row.report, "source": row.source} for row in rows]
    start = int(cursor) if cursor else 0
    limit = rows_wanted
    while True:
        part = every[start:start + limit]
        after = start + len(part)
        told = data_json.paging(len(part), start, len(every),
                                WORDS["reading_on"]["again_corrections"].format(cursor=after))  # AG3d
        answer = {"kind": "corrections", "url": SITE + "/corrections", "rows_total": len(every), **told,
                  "cursor": str(start), "rows": part, "next_cursor": str(after) if after < len(every) else None,
                  "sources": [dict(data_json.OPEN_TARGETS), *(dict(s) for s in data_json.REGULATORS)]}
        if (disease or medicine) and not every:
            answer["note"] = WORDS["notes"]["no_corrections"].format(typed=disease or medicine)
        answer = _sized(answer)
        if answer["tokens"] <= TOKEN_CAP or limit == 1:
            break
        limit = max(1, min(limit - 1, int(limit * TOKEN_CAP / answer["tokens"] * 0.9)))
    if answer["tokens"] > TOKEN_CAP:
        raise RuntimeError(f"one correction passes {TOKEN_CAP} tokens")
    return answer


def trials_tool_enabled() -> bool:
    """Ticket MCPTRIALS1. True only when MCP_TRIALS_TOOL_ENABLED is 1, true, on or yes (as the site's other switches)."""
    return os.environ.get(TRIALS_TOOL_SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def trial_detail_enabled() -> bool:
    """Ticket MCP5-B2a. True when MCP_TRIAL_DETAIL_ENABLED is 1, true, on or yes (as the site's other switches)."""
    return os.environ.get(DETAIL_SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def shape_tool_enabled() -> bool:
    """Ticket SHAPE3. The shape tool is on while MCP_SHAPE_VIEW_ENABLED or MCP_SHAPE_IMAGE_ENABLED is, each with
    PROTEIN_PAGES_ENABLED and DATA_JSON_ENABLED (each module's enabled() reads all three). A panel whose pinned files
    do not match pin.json is never served (SHAPE2), so with the picture off the tool is then not listed either."""
    return mcp_shape_image.enabled() or _shape_panel() is not None


def _shape_switch_set() -> bool:
    """Ticket SHAPE3. One of the two shape switches is set, whatever get_protein's own two say."""
    return any(os.environ.get(name, "").strip().lower() in ("1", "true", "on", "yes")
               for name in (mcp_shape_view.SETTING, mcp_shape_image.SETTING))


def shape_answer(symbol: str) -> Tuple[dict, Optional[dict]]:
    """Ticket SHAPE3. (moonlight_show_protein_shape's answer, the protein found: its slug and Open Targets id, or
    None when the answer is an error). The protein is found as moonlight_get_protein finds it (its slug, then the
    one search's names), and its page's own .json answer gives the id, names, address, release and build."""
    kind = _kinds()["protein"]
    text = (symbol or "").strip()[:one_search.QUERY_LONGEST]
    if not kind.on():
        return _error("switched_off", kind_title="Protein", site=SITE), None
    if not text:
        return _error("empty", what=kind.what, tool=SHAPE_TOOL, example=SHAPE_WORDS["example"]), None
    slug = kind.slug_of(text)
    candidates: List[dict] = []
    if slug is None:
        slug, candidates = _by_name("protein", text)
    status, page = _body(kind.route, slug, rows=1) if slug else (404, None)
    if status != 200 or page is None:
        if candidates:
            return {**_error("no_match_choices", kind="protein", typed=text, tool=SHAPE_TOOL),
                    "matches": candidates}, None
        return _error("no_match", kind="protein", typed=text, tool=SHAPE_TOOL), None
    acc = mcp_shape_image.accession(page["id"])
    if acc is None:
        said = SHAPE_WORDS["errors"]["no_shape"]
        return {"error": "no_shape", "message": said["message"].format(symbol=page["name"]),
                "how_to_fix": said["how_to_fix"].format(symbol=page["name"], url=page["url"]),
                "url": page["url"]}, None
    answer = {
        "kind": "protein_shape",
        "id": page["id"],
        "symbol": page["name"],
        "full_name": page.get("full_name"),
        "uniprot_id": acc,
        "url": page["url"],
        "alphafold": {"entry": mcp_shape_view.ENTRY.format(acc=acc), "credit": mcp_shape_view.WORDS["credit"]},
        "release": page.get("release"),
        "release_read_on": page.get("release_read_on"),
        "build": page.get("build"),
        "sources": [dict(data_json.OPEN_TARGETS), dict(data_json.HGNC), dict(SHAPE_WORDS["source"])],
    }
    return _sized(answer), {"slug": slug, "id": page["id"]}


def listed_tool_names() -> Tuple[str, ...]:
    """The tools tools/list advertises for the current switches, in that order. Ticket ADD3.

    Shared with add_page.py so the Add page heading and list cannot drift. No hand count.
    CHECK1 appends moonlight_check_claim while its switch is on; SHAPE registers no tool
    here, so its switches only gate the Add page's extra example prompts.
    """
    names: List[str] = list(TOOL_NAMES)
    names.append(STATUS_TOOL)
    if trials_tool_enabled():
        names.append(TRIALS_TOOL)
    if trial_detail_enabled():
        names.append(DETAIL_TOOL)
    if claim_check.enabled():  # CHECK1: registered last, after the trial tools
        names.append(claim_check.TOOL)
    if shape_tool_enabled():  # ticket SHAPE3
        names.append(SHAPE_TOOL)
    return tuple(names)


def tool_record(name: str) -> dict:
    """The mcp_words.json object for one tool. Ticket ADD3."""
    if name in TOOLS:
        return TOOLS[name]
    if name in OPTIONAL_TOOLS:
        return OPTIONAL_TOOLS[name]
    if name == STATUS_TOOL:
        return STATUS_WORDS
    detail = WORDS.get("trial_detail") or {}
    if detail.get("name") == name:
        return detail
    found = _named_in_words(WORDS, name)
    if found is not None:
        return found
    raise KeyError(name)


def _named_in_words(node: Any, name: str) -> Optional[dict]:
    """A later ticket's tool object in the file (SHAPE, CHECK1), found by its name."""
    if isinstance(node, dict):
        if node.get("name") == name and ("title" in node or "line" in node):
            return node
        for value in node.values():
            found = _named_in_words(value, name)
            if found is not None:
                return found
    elif isinstance(node, list):
        for item in node:
            found = _named_in_words(item, name)
            if found is not None:
                return found
    return None


def tool_line(name: str) -> str:
    """The Add-page sentence for a tool: the file's line, or its title when it has no line.

    Ticket ADD3: no new descriptions. New tools are named from mcp_words.json titles.
    MAIN 12 review: a title with no end punctuation gets a full stop here, not in the file
    (the title is also the MCP tool title Glama reads).
    """
    said = tool_record(name)
    if said.get("line"):
        return said["line"]
    title = said["title"]
    if title and title[-1] not in ".?!":
        return title + "."
    return title


def _page_number(page: Any) -> Optional[int]:
    """The page asked for: a whole number from 1 (7.0 too), or None for anything else (0, "x", true, null)."""
    if isinstance(page, bool):
        return None
    if isinstance(page, float) and page.is_integer():
        page = int(page)
    return page if isinstance(page, int) and page >= 1 else None


def _trial_disease(text: str) -> Tuple[Optional[Tuple[str, str]], Optional[str], Optional[dict]]:
    """((disease id, shown name), moved_from, None) for the disease these words find, the way moonlight_get_disease
    finds it (a retired id goes where /disease/<id> goes; an id, an address or a whole name; a name that matches
    several pages is not guessed). (None, None, an error answer) when there is no single listed page."""
    tool = TRIALS_TOOL
    moved = _moved_disease(text)
    slug = moved[1] if moved is not None else _disease_slug(text)
    if moved is not None and slug is None:
        return None, None, {**_error("moved_no_page", typed=text), "moved_from": moved[0]}
    candidates: List[dict] = []
    if slug is None:
        slug, candidates = _by_name("disease", text)
    row = api._pages.by_slug(slug) if slug and api._pages is not None else None
    if row is None or row["level"] != disease_page.LISTED:  # /trials lists only diseases with a listed page
        if candidates:
            return None, None, {**_error("no_match_choices", kind="disease", typed=text, tool=tool), "matches": candidates}
        return None, None, _error("no_match", kind="disease", typed=text, tool=tool)
    return (row["id"], disease_page.display_name(row["id"], row["name"])), (moved[0] if moved else None), None


def trials_answer(disease: str, country: str = "", page: Any = 1) -> dict:
    """Ticket MCPTRIALS1. /trials' own data for one disease (trials_page.index_for: the same file, the same freshness
    rule, the same TR3b hide list, the same order), at most TRIALS_ROWS trials a page, with a page to read on.
    Nothing is asked of the network and nothing is written."""
    disease, country = (disease or "").strip()[:one_search.QUERY_LONGEST], (country or "").strip()
    number = _page_number(page)
    if number is None:
        try:
            typed = json.dumps(page, ensure_ascii=False)
        except (TypeError, ValueError):
            typed = repr(page)
        return _error("bad_page", typed=typed, tool=TRIALS_TOOL)
    if not disease:
        return _error("empty", what="a disease name or id", tool=TRIALS_TOOL, example='"multiple sclerosis" or "MONDO_0005301"')
    found, moved_from, refused = _trial_disease(disease)
    if refused is not None:
        return refused
    disease_id, name = found
    index = trials_page.index_for(api._trials, api._today(), api.RECRUITING_USE_BY_DAYS, api._HIDDEN_TRIALS)
    if index is None:
        return _error("trials_unavailable", site=SITE)
    said = WORDS["optional_notes"]
    day = disease_page.day_words(index.checked)
    chosen = ""
    if country:
        chosen = next((known for known in sorted(index.known_countries) if known.casefold() == country.casefold()), "")
    scope = [] if country and not chosen else [row for row in index.of(disease_id) if not chosen or chosen in row.countries]
    recruiting, invited, _, _ = trials_page.counted(scope)
    start = (number - 1) * TRIALS_ROWS
    shown = scope[start:start + TRIALS_ROWS]
    slug = api._listed_for_trials()[disease_id][0]  # ticket TRIALS1e: the address is made from the disease page's slug
    where = SITE + trials_page._href(slug, chosen)
    told = data_json.paging(len(shown), start, len(scope),
                            WORDS["optional_reading_on"]["again_trials"].format(page=number + 1))

    def trial(at: int, row: "trials_page.Row", cut: Optional[int]) -> dict:
        names = sorted(row.countries)
        out = {"nct_id": row.nct, "title": row.title,
               "phase": trials_page.phase_words(row.phases) or trials_page.NO_PHASE,
               "start_year": row.year,
               "status": "enrolling by invitation" if row.invited else "recruiting",
               "countries": names if cut is None else names[:cut]}
        if cut is not None and len(names) > cut:
            out["countries_total"] = len(names)
        out["url"] = row.url
        out["moonlight_url"] = SITE + trials_page._href(slug, chosen, at // trials_page.PAGE_SIZE + 1)
        return out

    cut = None
    while True:
        answer = {"kind": "trials", "disease": {"id": disease_id, "name": name,
                                                "url": SITE + "/disease/" + (api._pages.slug_of(disease_id) or "")},
                  **({"moved_from": moved_from} if moved_from else {}),
                  "country": chosen, "url": where, "count": len(scope), "recruiting": recruiting,
                  "by_invitation": invited, "checked_on": index.checked, "page": number, **told,
                  "trials": [trial(start + at, row, cut) for at, row in enumerate(shown)],
                  "page_after": number + 1 if start + len(shown) < len(scope) else None,
                  "sources": [dict(data_json.CLINICAL_TRIALS)]}
        if not scope:
            if country and not chosen:
                answer["note"] = said["unknown_country"].format(typed=country)
            elif chosen:
                answer["note"] = said["no_trials_in_country"].format(name=name, country=chosen, date=day)
            else:
                answer["note"] = said["no_trials"].format(name=name, date=day)
        answer["caution"] = said["caution"]
        answer = _sized(answer)
        if answer["tokens"] <= TOKEN_CAP or cut == 0:
            return answer
        cut = 10 if cut is None else 0  # a trial in very many countries: name the first ten, then none, and say how many


def tools_switched_off() -> List[str]:
    """Tool names that will refuse a call on this server right now, in TOOL_NAMES order, then find_trials, then get_trial,
    then check_claim (CHECK1: only while its own switch is on)."""
    off: List[str] = []
    names = api._one_search if api._one_search_on() else None
    if names is None:
        off.append("moonlight_search")
    for key in ("disease", "medicine", "protein"):
        kind = _kinds()[key]
        if not kind.on():
            off.append(kind.tool)
    if not trials_tool_enabled():
        off.append(TRIALS_TOOL)
    if not trial_detail_enabled():
        off.append(DETAIL_TOOL)
    if claim_check.enabled() and not claim_check.needs_on():  # CHECK1: named only while its own switch is on
        off.append(claim_check.TOOL)
    if _shape_switch_set() and not shape_tool_enabled():  # ticket SHAPE3: asked for, but get_protein's two are off
        off.append(SHAPE_TOOL)
    return off


def status_answer() -> dict:
    """Ticket MCP5-C. This build's release, fingerprint, trials-register read date, page counts, and
    which tools are switched off. No arguments. Read only."""
    register = api._trials.checked if api._trials is not None else None
    return _sized({
        "kind": "status",
        "release": release(),
        "build": version.FINGERPRINT,
        "register_read_on": register,
        "counts": {kind: n or 0 for kind, n in api.page_counts().items()},  # POLISH1: the /investors gate reads the same
        "switched_off": tools_switched_off(),
    })


def _trial_cursor(cursor: Any) -> Optional[int]:
    """Where the disease list starts: a whole number from 0, 0 when left out, None when it is not one."""
    if cursor is None:
        return 0
    if isinstance(cursor, bool):
        return None
    if isinstance(cursor, float) and cursor.is_integer():
        cursor = int(cursor)
    if isinstance(cursor, int):
        return cursor if cursor >= 0 else None
    if isinstance(cursor, str):
        text = cursor.strip()
        if not text:
            return 0
        return int(text) if text.isdigit() else None
    return None


def _cursor_text(cursor: Any) -> str:
    if isinstance(cursor, str):
        return cursor
    try:
        return json.dumps(cursor, ensure_ascii=False)
    except (TypeError, ValueError):
        return repr(cursor)


def _moonlight_diseases(ids: List[str]) -> List[dict]:
    """Linked diseases that have a Moonlight page, in the file's id order: name, id, page address."""
    pages = api._pages
    if pages is None:
        return []
    found = []
    for disease_id in ids:
        slug = pages.slug_of(disease_id)
        if not slug:
            continue
        row = pages.by_slug(slug)
        if row is None:
            continue
        found.append({"name": disease_page.display_name(row["id"], row["name"]), "id": row["id"],
                      "url": SITE + "/disease/" + slug})
    return found


def trial_answer(nct_id: str, cursor: Any = "") -> dict:
    """Ticket MCP5-B2a. One trial from the trials file (trials.Trials.read_one). An NCT number the file does
    not hold is the existing no_match shape. Nothing is asked of the network and nothing is written.
    The linked diseases are the part that can run long: next_cursor reads on through them, under TOKEN_CAP."""
    text = (nct_id or "").strip()
    if not text:
        return _error("empty", what="an NCT number", tool=DETAIL_TOOL, example='"NCT01234567"')
    file = api._trials
    if file is None:
        return _error("trials_unavailable", site=SITE)
    start = _trial_cursor(cursor)
    if start is None:
        return {"error": "bad_cursor",
                "message": WORDS["errors"]["bad_cursor"]["message"].format(typed=_cursor_text(cursor)),
                "how_to_fix": WORDS["trial_detail"]["bad_cursor_fix"].format(tool=DETAIL_TOOL)}
    try:
        found = file.read_one(text)
    except (sqlite3.Error, zlib.error, ValueError, TypeError):
        return _error("trials_unavailable", site=SITE)
    if found is None:
        return _error("no_match", kind="trial", typed=text, tool=DETAIL_TOOL)
    diseases = _moonlight_diseases(found["disease_ids"])
    if start > len(diseases):
        start = len(diseases)
    limit = max(0, len(diseases) - start)
    said = WORDS["trial_detail"]
    linked = expanded_access_mcp.linked_records(found["nct_id"]) if expanded_access_mcp.enabled() else []
    countries_all = found["countries"]
    country_cut = None
    while True:
        part = diseases[start:start + limit]
        after = start + len(part)
        names = countries_all if country_cut is None else countries_all[:country_cut]
        answer = {"nct_id": found["nct_id"], "title": found["title"], "overall_status": found["overall_status"],
                  "phases": found["phases"], "start_date": found["start_date"],
                  "completion_date": found["completion_date"], "countries": names,
                  "interventions": found["interventions"], "diseases": part,
                  "url": trials.study_url(found["nct_id"]), "checked_on": file.checked,
                  "who_can_join": said["who_can_join"],
                  "next_cursor": str(after) if after < len(diseases) else None}
        if country_cut is not None and len(countries_all) > len(names):
            answer["countries_total"] = len(countries_all)
        if after < len(diseases) or start:
            answer.update(data_json.paging(len(part), start, len(diseases), said["again"].format(cursor=after)))
        if linked:  # ticket EA3: only when a shown expanded access record names this trial; else as before
            answer[expanded_access_mcp.TRIAL_FIELD] = linked
        sized = _sized(answer)
        if sized["tokens"] <= TOKEN_CAP:
            return sized
        if limit > 1:
            limit = max(1, min(limit - 1, int(limit * TOKEN_CAP / max(sized["tokens"], 1) * 0.9)))
            continue
        if country_cut is None and len(countries_all) > 10:
            country_cut = 10
            continue
        if country_cut != 0 and countries_all:
            country_cut = 0
            continue
        return sized


def _safe(answer: dict) -> dict:
    """Every result: the safety line first, word for word (as AG1's answers keep it, D4), then the schema
    version, then the answer in its own order."""
    rest = {key: value for key, value in answer.items() if key != "safety"}
    return {"safety": SAFETY_LINE, "schema": SCHEMA, **rest}


def _paid_tier(answer: dict) -> dict:
    """Ticket MCP10. A finished answer with paid_tier as its last field while the switch is on: on any answer but an
    error, and only when it still fits under TOKEN_CAP. received_text counts it; each tool adds it as it answers."""
    out = {key: value for key, value in answer.items() if key != mcp_paid_tier.FIELD}
    paid = None if "error" in out else mcp_paid_tier.field(out.get("kind"))
    if paid is None:
        return answer
    more = {**out, mcp_paid_tier.FIELD: paid}
    return more if data_json.token_count(_as_sent(more)) <= TOKEN_CAP else out


def _add_paid_tier(made: MCPServer) -> None:
    """Ticket MCP10. Every tool's own answer goes through _paid_tier. The shape tool may hand back a converted
    result (a picture, a panel), and adds the field itself before converting."""
    def wrapped(inner):
        @functools.wraps(inner)  # AG6's @counted wrapper stays inside it
        def fn(**arguments):
            result = inner(**arguments)
            return _paid_tier(result) if isinstance(result, dict) else result
        return fn

    for tool in made._tool_manager.list_tools():
        tool.fn = wrapped(tool.fn)


# ---------------------------------------------------------------- the server

def _arg(key: str):
    return Field(description=WORDS["arguments"][key])


# Ticket AG3e. limit is listed as a whole number from 1 to MOST_ROWS, but any value reaches the tool, so a wrong one
# answers bad_argument with how_to_fix in Moonlight's words rather than the SDK's validation error.
LIMIT_SCHEMA = {"type": "integer", "minimum": 1, "maximum": MOST_ROWS, "default": DEFAULT_ROWS,
                "description": WORDS["arguments"]["limit"]}
Limit = Annotated[Any, WithJsonSchema(LIMIT_SCHEMA)]


_LISTEN_HOOK_GONE = (
    "mcp 2.3.0 kept subscriptions/listen on MCPServer._lowlevel_server.add_request_handler, "
    "and MCPServer has no public hook for that handler. The SDK changed or removed that hook. "
    "Update moonlight/mcp_server.py before this server can acknowledge subscriptions/listen."
)


def _public_listen_hook(made: MCPServer) -> str:
    """A public MCPServer hook for subscriptions/listen, or "" when mcp 2.3.0 has none.

    middleware and subscriptions= are not that hook: neither replaces the listen handler.
    """
    names = []
    if callable(getattr(made, "add_request_handler", None)):
        names.append("add_request_handler")
    if "on_subscriptions_listen" in inspect.signature(type(made).__init__).parameters:
        names.append("on_subscriptions_listen")
    return ", ".join(names)


async def _listen_once(ctx, params: SubscriptionsListenRequestParams) -> SubscriptionsListenResult:
    """Acknowledge subscriptions/listen and end it in the same turn.

    The stream must start with the acknowledged notification. Moonlight keeps no subscription,
    so the result follows at once and the stream closes. The requested filter is not kept.
    """
    del params
    meta = {"io.modelcontextprotocol/subscriptionId": ctx.request_id}
    await ctx.session.send_notification(
        SubscriptionsAcknowledgedNotification(
            params=SubscriptionsAcknowledgedNotificationParams(notifications=SubscriptionFilter(), _meta=meta)),
        related_request_id=ctx.request_id)
    return SubscriptionsListenResult(_meta=meta)


def _drop_resources(made: MCPServer, keep: Tuple[str, ...] = ()) -> None:
    """Ticket MCP5-C. The SDK registers resources/list even when none exist, so initialize
    advertises resources while listing none. Moonlight has no resources: drop the handlers.
    Ticket SHAPE2: while the shape panel is served, list, templates and read stay (keep)."""
    low = made._lowlevel_server
    for method in RESOURCE_METHODS:
        if method not in keep:
            low._request_handlers.pop(method, None)


def _shape_panel() -> Optional[str]:
    """Ticket SHAPE2. The panel's HTML when its switch (and get_protein's two) are on, else None. A pinned file
    whose hash is not pin.json's is never served: the server is then built with no panel at all."""
    if not mcp_shape_view.enabled():
        return None
    try:
        return mcp_shape_view.html_text()
    except mcp_shape_view.PinMismatch as wrong:
        logging.getLogger(__name__).error("SHAPE2 panel not served: %s", wrong)
        return None


def _add_shape_panel(made: MCPServer, panel: str) -> None:
    """Ticket SHAPE2. The panel as the server's one resource, with its CSP (AlphaFold DB only) on the listing and
    on what resources/read hands back."""
    view = mcp_shape_view
    made.resource(view.URI, name="moonlight_protein_shape", mime_type=view.MIME,
                  meta=view.RESOURCE_META)(lambda: panel)  # no title: no new words beyond the two panel lines


def _shape_result(made: MCPServer, answer: dict, found: Optional[dict], panel_on: bool, picture_on: bool):
    """Ticket SHAPE3. The shape tool's answer as the SDK would hand it back, with SHAPE2's panel _meta (panel_on) and
    SHAPE1's picture and credit line after the answer's text (picture_on), for a protein with a pinned shape; a
    picture that would take the answer past TOKEN_CAP is left out, as SHAPE1 left it out. The answer is converted
    by the tool's own converter, so its text and structuredContent are the answer's own."""
    if found is None:
        return answer
    meta = mcp_shape_view.result_meta(found["slug"]) if panel_on else None
    picture = mcp_shape_image.for_protein(found["id"]) if picture_on else None
    line = mcp_shape_image.credit(answer["url"]) if picture is not None else None
    if line is not None and answer.get("tokens", 0) + mcp_shape_image.IMAGE_TOKENS + data_json.token_count(line) \
            > TOKEN_CAP:
        picture = line = None  # as SHAPE1: a picture that would pass the cap is left out
    if meta is None and picture is None:
        return answer
    converted = made._tool_manager.get_tool(SHAPE_TOOL).fn_metadata.convert_result(answer)
    update: dict = {}
    if picture is not None:
        update["content"] = [*converted.content, ImageContent(data=picture, mime_type=mcp_shape_image.MIME),
                             TextContent(text=line)]
    if meta is not None:
        update["meta"] = meta
    return converted.model_copy(update=update)


def _register_listen(made: MCPServer) -> None:
    """Register _listen_once. mcp 2.3.0's MCPServer has no public hook for this, so the
    low-level server's public add_request_handler is reached through _lowlevel_server."""
    public = _public_listen_hook(made)
    if public:
        raise RuntimeError(
            "MCPServer now has a public hook for subscriptions/listen (" + public + "). "
            "Use it in _register_listen instead of _lowlevel_server.")
    low = getattr(made, "_lowlevel_server", None)
    add = getattr(low, "add_request_handler", None) if low is not None else None
    if not callable(add):
        raise RuntimeError(_LISTEN_HOOK_GONE)
    add("subscriptions/listen", SubscriptionsListenRequestParams, _listen_once)


def build() -> MCPServer:
    # The SDK calls logging.basicConfig here, which would add a stderr handler and an INFO level to the root
    # logger: every AG6 count line would then be written twice (stdout, then stderr), and the app's other
    # INFO logs would start showing. The root logger is put back exactly as it was.
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    try:
        made = MCPServer(name=NAME, title="Moonlight", instructions=instructions(), website_url=SITE)
    finally:
        root.handlers[:] = handlers
        root.setLevel(level)

    _register_listen(made)
    panel = _shape_panel()  # ticket SHAPE2: None unless its switch is on
    _drop_resources(made, keep=RESOURCE_METHODS[:3] if panel is not None else ())
    if panel is not None:
        _add_shape_panel(made, panel)

    # The function names are the tool names, and AG6's counting line names the tool by them.
    @counted
    def moonlight_search(q: Annotated[str, _arg("q")]) -> dict[str, Any]:
        return _safe(search_answer(q))

    # AG3b: section, detail and cursor go straight to the .json route; AG3e: limit, the rows of each list.
    # Ticket EA3: while EXPANDED_ACCESS_ENABLED is on, the disease and medicine tools' section words name
    # expanded_access_mcp.SECTION (signed by Shreshth 2026-12-15, in words.json); off, they are main's.
    page_section = (Field(description=WORDS["arguments"]["section"] + expanded_access_mcp.section_argument())
                    if expanded_access_mcp.enabled() else _arg("section"))

    @counted
    def moonlight_get_disease(name_or_id: Annotated[str, _arg("name_or_id")],
                              section: Annotated[str, page_section] = "",
                              detail: Annotated[str, _arg("detail")] = "",
                              cursor: Annotated[str, _arg("cursor")] = "",
                              limit: Limit = DEFAULT_ROWS) -> dict[str, Any]:
        if _ea_section_asked("disease", section):  # ticket EA3: only by name, only while its switch is on
            return _safe(description_credits.attach(_ea_section_answer("disease", name_or_id, detail, cursor, limit)))
        return _safe(disease_answer(name_or_id, section, detail, cursor, limit))

    @counted
    def moonlight_get_medicine(name: Annotated[str, _arg("name")],
                               section: Annotated[str, page_section] = "",
                               detail: Annotated[str, _arg("detail")] = "",
                               cursor: Annotated[str, _arg("cursor")] = "",
                               limit: Limit = DEFAULT_ROWS) -> dict[str, Any]:
        if _ea_section_asked("medicine", section):  # ticket EA3: only by name, only while its switch is on
            return _safe(_ea_section_answer("medicine", name, detail, cursor, limit))
        return _safe(medicine_answer(name, section, detail, cursor, limit))

    @counted
    def moonlight_get_protein(symbol: Annotated[str, _arg("symbol")],
                              section: Annotated[str, _arg("section")] = "",
                              detail: Annotated[str, _arg("detail")] = "",
                              cursor: Annotated[str, _arg("cursor")] = "",
                              limit: Limit = DEFAULT_ROWS) -> dict[str, Any]:
        return _safe(protein_answer(symbol, section, detail, cursor, limit))

    @counted
    def moonlight_list_corrections(disease: Annotated[str, _arg("disease")] = "",
                                   medicine: Annotated[str, _arg("medicine")] = "",
                                   cursor: Annotated[str, _arg("cursor")] = "",
                                   limit: Limit = DEFAULT_ROWS) -> dict[str, Any]:
        return _safe(corrections_answer(disease, medicine, cursor, limit))

    for tool in (moonlight_search, moonlight_get_disease, moonlight_get_medicine, moonlight_get_protein,
                 moonlight_list_corrections):
        name = tool.__name__
        made.add_tool(tool, title=TOOLS[name]["title"], description=description(name),  # CHECK1: as built
                      annotations=TOOL_NOTE, structured_output=True)
        _publish_output_schema(made, name)

    @counted
    def moonlight_get_status() -> dict[str, Any]:
        return _safe(status_answer())

    made.add_tool(moonlight_get_status, title=STATUS_WORDS["title"], description=description(STATUS_TOOL),
                  annotations=TOOL_NOTE, structured_output=True)
    if trials_tool_enabled():  # ticket MCPTRIALS1: a sixth tool, only while its switch is on when the server is built
        asked = WORDS["optional_arguments"]

        @counted
        def moonlight_find_trials(disease: Annotated[str, Field(description=asked["trials_disease"])],
                                  country: Annotated[str, Field(description=asked["trials_country"])] = "",
                                  page: Annotated[Any, WithJsonSchema(
                                      {"type": "integer", "minimum": 1, "default": 1,
                                       "description": asked["trials_page"]})] = 1) -> dict[str, Any]:
            return _safe(trials_answer(disease, country, page))

        made.add_tool(moonlight_find_trials, title=OPTIONAL_TOOLS[TRIALS_TOOL]["title"],
                      description=description(TRIALS_TOOL), annotations=TOOL_NOTE, structured_output=True)
        _publish_output_schema(made, TRIALS_TOOL)
    if trial_detail_enabled():  # ticket MCP5-B2a: one trial, registered when its switch is on
        asked = WORDS["trial_detail"]

        @counted
        def moonlight_get_trial(nct_id: Annotated[str, Field(description=asked["nct_id"])],
                                cursor: Annotated[str, Field(description=asked["cursor"])] = "") -> dict[str, Any]:
            return _safe(trial_answer(nct_id, cursor))

        made.add_tool(moonlight_get_trial, title=asked["title"], description=asked["description"],
                      annotations=TOOL_NOTE, structured_output=True)
    if claim_check.enabled():  # ticket CHECK1: one pair on one page, registered when its switch is on
        claim_check.register(made)
    picture_on = mcp_shape_image.enabled()  # ticket SHAPE3: read once, when the server is built, like the other switches
    if panel is not None or picture_on:  # ticket SHAPE3: the shape's own tool (shape_tool_enabled), after main's tools

        @counted
        def moonlight_show_protein_shape(symbol: Annotated[str, _arg("symbol")]) -> dict[str, Any]:
            answer, found = shape_answer(symbol)
            return _shape_result(made, _paid_tier(_safe(answer)), found, panel is not None, picture_on)

        made.add_tool(moonlight_show_protein_shape, title=SHAPE_WORDS["title"],
                      description=description(SHAPE_TOOL), annotations=TOOL_NOTE, structured_output=True,
                      meta=mcp_shape_view.TOOL_META if panel is not None else None)
    # The six example prompts (the Add page shows the same six), served as MCP prompts with no arguments,
    # word for word from the file, named by what each does (ticket ADD2), in the file's order.
    for name, text in zip(PROMPT_NAMES, WORDS["prompts"], strict=True):
        made.add_prompt(Prompt.from_function(lambda text=text: text, name=name, description=text))
    for tool in made._tool_manager.list_tools():  # ticket ANN1: annotations.title is the tool's own title, no new words
        tool.annotations = TOOL_NOTE.model_copy(update={"title": tool.title})
    _add_paid_tier(made)  # ticket MCP10: before the panels, which take the finished answer
    from moonlight.app import hook as app_hook  # ticket APP1: the MCP app's panels, only while MCP_APP_ENABLED is on
    app_hook.attach(made)
    return made


server = build()


@contextlib.asynccontextmanager
async def opened():
    """The files the app opens when it starts, opened here the same way (api's own start), and closed after."""
    forget()
    async with api._check_hand_lists(api.app):
        refresh()  # the build's release, now that pages.sqlite is open
        yield
    forget()


def http_app(host: str = "127.0.0.1"):
    """Streamable HTTP at /mcp, stateless, answering plain JSON (no event stream). The app's files are
    opened once when it starts. Ticket MCP2: GET and DELETE answer 405 with Allow: POST, and /mcp/ is
    the same path as /mcp."""
    app = server.streamable_http_app(streamable_http_path=HTTP_PATH, stateless_http=True, json_response=True,
                                     host=host)
    inner = app.router.lifespan_context

    @contextlib.asynccontextmanager
    async def lifespan(started):
        async with opened():
            async with inner(started):
                yield

    app.router.lifespan_context = lifespan
    return _with_country(_mcp_path(app))


def _mcp_path(app):
    """Ticket MCP2. GET and DELETE on /mcp and /mcp/ answer 405 with Allow: POST.
    A trailing slash is the same path, not a redirect. This sits outside Starlette, so it covers
    the legacy GET stream and the slash redirect as well as the modern path."""

    async def checked_app(scope, receive, send):
        if scope["type"] == "http" and scope["path"] in (HTTP_PATH, HTTP_PATH + "/"):
            scope = dict(scope, path=HTTP_PATH, raw_path=HTTP_PATH.encode())
            if scope["method"] in ("GET", "DELETE"):
                await send({"type": "http.response.start", "status": 405,
                            "headers": [(b"allow", b"POST"), (b"content-length", b"0")]})
                await send({"type": "http.response.body", "body": b""})
                return
        return await app(scope, receive, send)

    return checked_app


# Ticket MCPCOUNT1. A body is read for counting only when it is this size or smaller.
COUNT_BODY_LIMIT = 64 * 1024


def _initialize_names(body):
    """Ticket MCPCOUNT1. One entry per initialize call in a request body: the clientInfo.name text, or None.
    Nothing else of the body is read: no version, address, capabilities or arguments."""
    try:
        data = json.loads(body)
    except Exception:
        return []
    calls = data if isinstance(data, list) else [data]
    names = []
    for call in calls:
        if isinstance(call, dict) and call.get("method") == "initialize":
            params = call.get("params")
            info = params.get("clientInfo") if isinstance(params, dict) else None
            name = info.get("name") if isinstance(info, dict) else None
            names.append(name if isinstance(name, str) else None)
    return names


def _with_country(app):
    """Ticket AG6. Each HTTP call's country, as a front door already wrote it, for its counting line only
    (mcp_counts.from_request keeps the two-letter code and nothing else of the request).
    Ticket MCPCOUNT1: a POST holding an initialize call also writes one session line for it."""
    from types import SimpleNamespace

    from starlette.datastructures import Headers

    async def counted_app(scope, receive, send):
        if scope["type"] != "http":
            return await app(scope, receive, send)
        headers = Headers(scope=scope)
        with mcp_counts.from_request(headers):
            if scope["method"] != "POST" or scope["path"] not in (HTTP_PATH, HTTP_PATH + "/"):
                return await app(scope, receive, send)  # not the MCP path: not read, not counted
            try:
                declared = int(headers.get("content-length", ""))
            except ValueError:
                declared = None
            if declared is not None and declared > COUNT_BODY_LIMIT:
                return await app(scope, receive, send)  # too big: passes through unread, not counted
            messages, body, whole = [], b"", False
            while True:
                message = await receive()
                messages.append(message)
                if message["type"] != "http.request":
                    break
                body += message.get("body", b"")
                if not message.get("more_body", False):
                    whole = True
                    break
                if len(body) > COUNT_BODY_LIMIT:
                    break  # stop buffering; what was read is replayed, the rest streams on
            if whole and len(body) <= COUNT_BODY_LIMIT:
                for name in _initialize_names(body):
                    client = SimpleNamespace(clientInfo=SimpleNamespace(name=name))
                    source = SimpleNamespace(headers=headers, session=SimpleNamespace(client_params=client))
                    mcp_counts.session_opened(source, always_client=True)
            replay = iter(messages)

            async def receive_again():
                return next(replay, None) or await receive()

            return await app(scope, receive_again, send)

    return counted_app


# AG4's service imports moonlight.mcp_server:app (uvicorn moonlight.mcp_server:app). The host it is built
# for decides the SDK's DNS-rebinding guard: 127.0.0.1 (the default) accepts only local Host headers; set
# MCP_HTTP_HOST to the host the service listens on (0.0.0.0 behind Cloud Run) to serve other names.
HOST_SETTING = "MCP_HTTP_HOST"
app = http_app(os.environ.get(HOST_SETTING, "").strip() or "127.0.0.1")


async def _stdio() -> None:
    async with opened():
        await server.run_stdio_async()


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m moonlight.mcp_server", description=__doc__.splitlines()[0])
    parser.add_argument("--http", action="store_true", help="Streamable HTTP at /mcp (default: stdio)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args(argv)
    if args.http:
        import uvicorn
        uvicorn.run(http_app(args.host), host=args.host, port=args.port)
    else:
        anyio.run(_stdio)


if __name__ == "__main__":
    main()
