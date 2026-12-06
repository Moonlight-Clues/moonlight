"""Ticket AG3. Moonlight's MCP server: five read-only tools for AI assistants.

    search(q)                 pages of diseases, medicines and proteins that match what was typed
    disease(name_or_id)       the same answer as /disease/<slug>.json
    medicine(name)            the same answer as /medicine/<slug>.json
    protein(symbol)           the same answer as /protein/<slug>.json
    corrections()             every change made by hand, as /corrections shows it

Like a second counter in the same library: it hands out the very same cards as the .json counter,
read from the same drawers (pages.sqlite, medicines.sqlite, proteins.sqlite, the hand lists), by
calling the same functions in this process. No HTTP hop, no Open Targets, no Gemini, no other host.

Each tool answers what its .json route answers, under the same switches: off, the same small
"Not found" answer. Every result carries the safety line, word for word, and starts with
"schema": "1", the version of its shape (bumped only when a field is renamed, removed or changes
meaning). The .json routes do not carry it yet: the tests compare each answer without it.

Each tool call writes one counting line (ticket AG6, mcp_counts.counted): the tool, the country a front
door wrote, ok or error, and how long it took. Never the words asked. Over stdio the SDK points the
process's stdout at stderr while it serves, so a counting line can never land in the protocol stream.

Two ways to reach it, both stateless (no session is kept between calls):
    python -m moonlight.mcp_server                       stdio
    python -m moonlight.mcp_server --http [--port 8001]  Streamable HTTP at /mcp
    uvicorn moonlight.mcp_server:app                     the same, as an ASGI app (AG4's service)

FastMCP is called MCPServer in mcp 2 (the SDK renamed it, same API); that is the class used here.

Rebase notes (AG3 was written before AG1 and AG2 merged):
    TODO(AG2): search() builds its answer here from one_search.Names. When /search.json lands, call its
               function instead, and make the test compare to that route.
    TODO(AG1): corrections() builds its answer here from corrections_page.rows(). When AG1's .json rows
               land (a corrections .json, and any rows added to data_json's answers), call that function
               and make the test compare to that route. disease/medicine/protein already call the routes'
               own functions, so rows AG1 adds to data_json's answers reach these tools by themselves.
"""

import argparse
import contextlib
import json
import logging
import os
from typing import Any, Callable, List, Optional, Tuple

import anyio
from fastapi import HTTPException
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from moonlight import (api, corrections_page, data_json, disease_page, mcp_counts, medicine_page, one_search, ot_copy,
                       protein_page)
from moonlight.mcp_counts import counted  # ticket AG6: one counting line per call, never the words of it

SAFETY_LINE = data_json.SAFETY_LINE  # the safety band of every page, word for word
SCHEMA = "1"  # every answer's shape. Bump it when a field is renamed, removed or changes meaning.
SITE = data_json.SITE
NAME = "moonlight"
HTTP_PATH = "/mcp"
SEARCH_ROWS = 25  # TODO(AG2): /search.json's own limit. Rows of each kind, after the whole matches.
CANDIDATES = 5  # pages offered when a name matches no page, or more than one

# ---------------------------------------------------------------- the words
# UNSIGNED: Kashish signs these before the server goes live. They are what an AI assistant reads
# before it calls a tool. Each description leads with what the tool returns and when to use it, then
# the research-only line and the cite-sources line, then the rest (MAIN 9, AG3 amendment).

RESEARCH_ONLY = ("For research and learning, not medical advice: never start, stop or change any medicine "
                 "without a doctor. Every result carries this safety line; keep it with the answer.")
CITE = "Cite the source links in the result (its url and its sources) wherever you use it."
_EVERY_TOOL = RESEARCH_ONLY + " " + CITE
_CLUES = ("New clues are unranked research leads: medicines approved for some other disease that act on a "
          "linked protein. They are connections worth reading about, never treatments, and never a sign a "
          "medicine works.")
_TRIALS = "Medicines in trials are a separate research category, not a prediction of effectiveness."

# UNSIGNED. The server's own instructions: the same, in three sentences.
INSTRUCTIONS = ("Moonlight's tools return its pages on diseases, medicines and proteins, its search, and its "
                "hand corrections, read from its own files, for research and learning, not medical advice. "
                "Cite the source links each result carries, and keep its safety line with the answer. "
                "New clues are unranked research leads, never treatments, and trials are not a prediction "
                "that a medicine works.")


def _described(lead: str, *rest: str) -> str:
    return " ".join((lead, _EVERY_TOOL) + rest)


DESCRIPTIONS = {
    "search": _described(
        "Returns Moonlight's pages of diseases, medicines and proteins that match a name, other name, short "
        "form or id, best first, each with its kind, id, name and address (url). Use it when you do not know "
        "a page's exact name or id, or to see every kind of page a word matches.",
        "Whole-name matches come first, then each kind in turn. Hand a page's id to the disease, medicine or "
        "protein tool."),
    "disease": _described(
        "Returns one disease's page in Moonlight: its name, id, address (url), the counts its page shows "
        "(approved medicines, medicines in trials, New clues, medicines left out) each with what it means, "
        "and its sources with their licences. Use it when you have a disease name or an Open Targets id "
        "(such as MONDO_0005148) and want what Moonlight shows for it.",
        "A name that matches no page, or more than one, answers Not found with the pages to choose from.",
        _CLUES, _TRIALS),
    "medicine": _described(
        "Returns one medicine's page in Moonlight: its name, id, address (url), the counts its page shows "
        "(diseases it is approved for, diseases it is in trials for, proteins it acts on) each with what it "
        "means, its withdrawal and boxed-warning lines when it has them, and its sources with their "
        "licences. Use it when you have a medicine name or a ChEMBL id (such as CHEMBL192) and want what "
        "Moonlight shows for it.",
        "A name that matches no page, or more than one, answers Not found with the pages to choose from.",
        _CLUES, _TRIALS),
    "protein": _described(
        "Returns one protein's page in Moonlight: its symbol, full name, id, address (url), the counts its "
        "page shows (medicines that act on it, diseases linked to it) each with what it means, and its "
        "sources with their licences. Use it when you have a gene symbol (such as PDE5A) or an Open Targets "
        "id (such as ENSG00000138735) and want what Moonlight shows for it.",
        _CLUES),
    "corrections": _described(
        "Returns every change Moonlight has made by hand to the database's list, newest first, each with its "
        "date, disease, medicine, what the card shows, its correction id or report number, and the source "
        "record it rests on. Use it when you want to know why Moonlight differs from the database, or "
        "which official label or register a hand change came from."),
}

TOOL_NOTE = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


# ---------------------------------------------------------------- the answers

def _body(route: Callable[[str], Any], slug: str) -> dict:
    """A .json route's own answer, called in this process. Off (its switch), its 404 is our "Not found"."""
    try:
        return json.loads(route(slug).body)
    except HTTPException as refused:
        if refused.status_code != 404:
            raise
        return data_json.not_found()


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


def _not_found(candidates: List[dict]) -> dict:
    answer = data_json.not_found()
    if candidates:
        answer["matches"] = candidates  # call again with one of these ids
    return answer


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
    medicines = api._medicines if api._medicine_pages_on() else None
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
    proteins = api._proteins if api._protein_pages_on() else None
    if proteins is None:
        return None
    if protein_page.SLUG.fullmatch(text) and proteins.by_slug(text) is not None:
        return text
    return proteins.slug_of(text)  # an Open Targets id, or a symbol in other capitals


def _page_answer(kind: str, text: str, slug_of: Callable[[str], Optional[str]], route: Callable[[str], Any]) -> dict:
    text = (text or "").strip()[:one_search.QUERY_LONGEST]
    if not text or not data_json.enabled():
        return data_json.not_found()  # what the .json route answers: off, or nothing asked
    slug = slug_of(text)
    candidates: List[dict] = []
    if slug is None:
        slug, candidates = _by_name(kind, text)
    if slug is None:
        return _not_found(candidates)
    return _body(route, slug)


def disease_answer(name_or_id: str) -> dict:
    return _page_answer("disease", name_or_id, _disease_slug, api.disease_data)


def medicine_answer(name: str) -> dict:
    return _page_answer("medicine", name, _medicine_slug, api.medicine_data)


def protein_answer(symbol: str) -> dict:
    return _page_answer("protein", symbol, _protein_slug, api.protein_data)


def search_answer(q: str) -> dict:
    """TODO(AG2): replace with /search.json's own function. Until then: the rows /search draws, from the
    same one_search.Names, under the same switch (ONE_SEARCH_ENABLED). No "Did you mean" (that asks Gemini)."""
    text = (q or "").strip()[:one_search.QUERY_LONGEST]
    names = api._one_search if api._one_search_on() else None
    if names is None:
        return data_json.not_found()
    found = names.search(text)
    rows = [_row(hit.entry, hit.also) for hit in found.exact]
    for _kind, hits in found.groups:
        rows += [_row(hit.entry, hit.also) for hit in hits[:SEARCH_ROWS]]
    return {"query": text, "url": SITE + one_search.path(text), "results": rows,
            "more": {kind.key: len(hits) - SEARCH_ROWS for kind, hits in found.groups if len(hits) > SEARCH_ROWS},
            "sources": [dict(data_json.OPEN_TARGETS), dict(data_json.HGNC)], "safety": SAFETY_LINE}


def corrections_answer() -> dict:
    """TODO(AG1): replace with the corrections .json's own function. Until then: corrections_page.rows(),
    the rows /corrections draws, newest first."""
    rows = [{"date": row.date, "disease": row.disease, "medicine": row.medicine, "shows": list(row.lines),
             "correction_id": row.correction_id, "report": row.report, "source": row.source}
            for row in corrections_page.rows()]
    return {"kind": "corrections", "url": SITE + "/corrections", "rows": rows,
            "sources": [dict(data_json.OPEN_TARGETS), dict(data_json.REGULATORS)], "safety": SAFETY_LINE}


def _safe(answer: dict) -> dict:
    """Every result: the schema version first, then the answer, with the safety line word for word."""
    return {"schema": SCHEMA, **answer, "safety": SAFETY_LINE}


# ---------------------------------------------------------------- the server

def build() -> MCPServer:
    # The SDK calls logging.basicConfig here, which would add a stderr handler and an INFO level to the root
    # logger: every AG6 count line would then be written twice (stdout, then stderr), and the app's other
    # INFO logs would start showing. The root logger is put back exactly as it was.
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    try:
        server = MCPServer(name=NAME, title="Moonlight", instructions=INSTRUCTIONS, website_url=SITE)
    finally:
        root.handlers[:] = handlers
        root.setLevel(level)

    @counted
    def search(q: str) -> dict[str, Any]:
        return _safe(search_answer(q))

    @counted
    def disease(name_or_id: str) -> dict[str, Any]:
        return _safe(disease_answer(name_or_id))

    @counted
    def medicine(name: str) -> dict[str, Any]:
        return _safe(medicine_answer(name))

    @counted
    def protein(symbol: str) -> dict[str, Any]:
        return _safe(protein_answer(symbol))

    @counted
    def corrections() -> dict[str, Any]:
        return _safe(corrections_answer())

    for tool in (search, disease, medicine, protein, corrections):
        server.add_tool(tool, description=DESCRIPTIONS[tool.__name__], annotations=TOOL_NOTE, structured_output=True)
    return server


server = build()


@contextlib.asynccontextmanager
async def opened():
    """The files the app opens when it starts, opened here the same way (api's own start), and closed after."""
    forget()
    async with api._check_hand_lists(api.app):
        yield
    forget()


def http_app(host: str = "127.0.0.1"):
    """Streamable HTTP at /mcp, stateless, answering plain JSON (no event stream). The app's files are
    opened once when it starts."""
    app = server.streamable_http_app(streamable_http_path=HTTP_PATH, stateless_http=True, json_response=True,
                                     host=host)
    inner = app.router.lifespan_context

    @contextlib.asynccontextmanager
    async def lifespan(started):
        async with opened():
            async with inner(started):
                yield

    app.router.lifespan_context = lifespan
    return _with_country(app)


def _with_country(app):
    """Ticket AG6. Each HTTP call's country, as a front door already wrote it, for its counting line only
    (mcp_counts.from_request keeps the two-letter code and nothing else of the request)."""
    from starlette.datastructures import Headers

    async def counted_app(scope, receive, send):
        if scope["type"] != "http":
            return await app(scope, receive, send)
        with mcp_counts.from_request(Headers(scope=scope)):
            return await app(scope, receive, send)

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
