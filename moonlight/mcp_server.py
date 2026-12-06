"""Ticket AG3. Moonlight's MCP server: five read-only tools for AI assistants.

    moonlight_search(q)                     pages of diseases, medicines and proteins that match
    moonlight_get_disease(name_or_id)       the same answer as /disease/<slug>.json
    moonlight_get_medicine(name)            the same answer as /medicine/<slug>.json
    moonlight_get_protein(symbol)           the same answer as /protein/<slug>.json, with its new clues
    moonlight_list_corrections(disease=, medicine=)   the changes made by hand, as /corrections shows them

Like a second counter in the same library: it hands out the very same cards as the .json counter,
read from the same drawers (pages.sqlite, medicines.sqlite, proteins.sqlite, the hand lists), by
calling the same functions in this process. No HTTP hop, no Open Targets, no Gemini, no other host.

Every word it serves (instructions, titles, descriptions, error words, the six example prompts) is in
moonlight/mcp_words.json, all UNSIGNED (D2). The Open Targets release in the instructions is filled in
from the build (pages.sqlite's record) when the files are opened, never typed.

Each tool answers what its .json route answers. An error never stops at "not found": it says what went
wrong and how to fix the call, and a name with no match points to moonlight_search (D5). Every result
carries the safety line, word for word, and starts with "schema": "1", the version of its shape (bumped
only when a field is renamed, removed or changes meaning). The .json routes do not carry it yet.

Each tool call writes one counting line (ticket AG6, mcp_counts.counted): the tool, the country a front
door wrote, ok or error, and how long it took. Never the words asked. Over stdio the SDK points the
process's stdout at stderr while it serves, so a counting line can never land in the protocol stream.

Two ways to reach it, both stateless (no session is kept between calls):
    python -m moonlight.mcp_server                       stdio (AG5H)
    python -m moonlight.mcp_server --http [--port 8001]  Streamable HTTP at /mcp
    uvicorn moonlight.mcp_server:app                     the same, as an ASGI app (AG4's service)

FastMCP is called MCPServer in mcp 2 (the SDK renamed it, same API); that is the class used here.

Rebase notes (AG3 was written before AG1 and AG2 merged):
    TODO(AG2): moonlight_search builds its answer here from one_search.Names. When /search.json lands,
               call its function instead, and make the test compare to that route.
    TODO(AG1): moonlight_list_corrections builds its answer from corrections_page.rows(), and
               moonlight_get_protein adds new_clues from /api/protein-clues' function. When AG1's rows
               land in the .json answers, use those, and name the rows in mcp_words.json.
"""

import argparse
import contextlib
import dataclasses
import json
import logging
import os
import pathlib
from typing import Annotated, Any, Callable, List, Optional, Tuple

import anyio
from fastapi import HTTPException
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.prompts.base import Prompt
from mcp.types import ToolAnnotations
from pydantic import Field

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
# All in mcp_words.json, UNSIGNED: Kashish signs them before the server goes live (D2).

WORDS_FILE = pathlib.Path(__file__).with_name("mcp_words.json")
WORDS = json.loads(WORDS_FILE.read_text(encoding="utf-8"))
TOOLS = {tool["name"]: tool for tool in WORDS["tools"]}  # in the file's order
TOOL_NAMES = tuple(TOOLS)  # moonlight_search, moonlight_get_disease, ... (AG4's mcp_service.TOOLS)
RESEARCH_ONLY = WORDS["research_only"]
CITE = WORDS["cite"]


def description(tool: str) -> str:
    """What the tool returns and when to use it, then the research-only and cite-sources lines, then the rest."""
    said = TOOLS[tool]
    parts = list(said["lead"]) + [RESEARCH_ONLY, CITE] + list(said.get("more", []))
    if said.get("clues"):
        parts.append(WORDS["clues"])
    if said.get("trials"):
        parts.append(WORDS["trials"])
    return " ".join(parts)


def release() -> str:
    """The Open Targets release of the build the pages were drawn from, as the .json answers say it."""
    record = api._pages.record if api._pages is not None else {}
    found = (record.get("release") or "").strip()
    return data_json.RELEASE.format(release=found) if found else "Open Targets"


def instructions() -> str:
    return " ".join(WORDS["instructions"]).format(release=release())


def refresh() -> None:
    """Put the build's release into the instructions the server hands out. Called once the files are open."""
    server._lowlevel_server.instructions = instructions()


DESCRIPTIONS = {tool: description(tool) for tool in TOOL_NAMES}
TOOL_NOTE = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True)


def _error(code: str, **fill) -> dict:
    """An answer that says what went wrong and how to fix the call (D5). Never a bare "not found"."""
    said = WORDS["errors"][code]
    return {"error": code, "message": said["message"].format(**fill), "how_to_fix": said["how_to_fix"].format(**fill)}


# ---------------------------------------------------------------- the answers

def _body(route: Callable[[str], Any], slug: str) -> Optional[dict]:
    """A .json route's own answer, called in this process. None for its 404."""
    try:
        return json.loads(route(slug).body)
    except HTTPException as refused:
        if refused.status_code != 404:
            raise
        return None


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
    route: Callable[[str], Any]


def _kinds() -> dict:
    return {
        "disease": Kind("disease", "moonlight_get_disease", "a disease name or id", '"asthma" or "MONDO_0004979"',
                        data_json.enabled, _disease_slug, api.disease_data),
        "medicine": Kind("medicine", "moonlight_get_medicine", "a medicine name or ChEMBL id",
                         '"sildenafil" or "CHEMBL192"', lambda: data_json.enabled() and api._medicine_pages_on(),
                         _medicine_slug, api.medicine_data),
        "protein": Kind("protein", "moonlight_get_protein", "a gene symbol or Open Targets id",
                        '"PDE5A" or "ENSG00000138735"', lambda: data_json.enabled() and api._protein_pages_on(),
                        _protein_slug, api.protein_data),
    }


def _page_answer(key: str, text: str) -> Tuple[dict, Optional[str]]:
    """(the answer, the page's slug when one was found)."""
    kind = _kinds()[key]
    text = (text or "").strip()[:one_search.QUERY_LONGEST]
    if not kind.on():
        return _error("switched_off", kind_title=key.capitalize(), site=SITE), None
    if not text:
        return _error("empty", what=kind.what, tool=kind.tool, example=kind.example), None
    slug = kind.slug_of(text)
    candidates: List[dict] = []
    if slug is None:
        slug, candidates = _by_name(key, text)
    answer = _body(kind.route, slug) if slug is not None else None
    if answer is None:
        if candidates:
            return {**_error("no_match_choices", kind=key, typed=text, tool=kind.tool), "matches": candidates}, None
        return _error("no_match", kind=key, typed=text, tool=kind.tool), None
    return answer, slug


def disease_answer(name_or_id: str) -> dict:
    return _page_answer("disease", name_or_id)[0]


def medicine_answer(name: str) -> dict:
    return _page_answer("medicine", name)[0]


def protein_clues(slug: str) -> List[dict]:
    """TODO(AG1): the protein page's New clues box, from /api/protein-clues' own function: one row per
    disease, A to Z, the medicines inside A to Z, each with whether it turns the protein up or down."""
    row = api._proteins.by_slug(slug) if api._proteins is not None else None
    if row is None:
        return []
    links = api._medicine_pages_on()
    found = protein_page.clues_answer(row, api._proteins, api._protein_medicines, api._pages, medicine_links=links)
    return [{"disease": clue["disease"], "url": f"{SITE}/disease/{clue['slug']}",
             "medicines": [{"name": m["name"], "url": f"{SITE}/medicine/{m['slug']}" if m["slug"] else None,
                            "direction": m["direction"]} for m in clue["medicines"]]}
            for clue in found["rows"]]


def protein_answer(symbol: str) -> dict:
    answer, slug = _page_answer("protein", symbol)
    if slug is not None:
        answer["new_clues"] = protein_clues(slug)
    return answer


def search_answer(q: str) -> dict:
    """TODO(AG2): replace with /search.json's own function. Until then: the rows /search draws, from the
    same one_search.Names, under the same switch (ONE_SEARCH_ENABLED). No "Did you mean" (that asks Gemini)."""
    text = (q or "").strip()[:one_search.QUERY_LONGEST]
    names = api._one_search if api._one_search_on() else None
    if names is None:
        return _error("search_off")
    if not text:
        return _error("empty", what="the words to look for", tool="moonlight_search", example='"asthma"')
    found = names.search(text)
    rows = [_row(hit.entry, hit.also) for hit in found.exact]
    for _kind, hits in found.groups:
        rows += [_row(hit.entry, hit.also) for hit in hits[:SEARCH_ROWS]]
    answer = {"query": text, "url": SITE + one_search.path(text), "results": rows,
              "more": {kind.key: len(hits) - SEARCH_ROWS for kind, hits in found.groups if len(hits) > SEARCH_ROWS},
              "sources": [dict(data_json.OPEN_TARGETS), dict(data_json.HGNC)]}
    if not rows:
        answer["note"] = WORDS["notes"]["no_results"]
    return answer


def _named(text: str) -> str:
    """A name or id, as the corrections' rows name it (names.json maps ids to names), folded."""
    names = corrections_page._read("names") or {}
    return (names.get(text.upper()) or names.get(text.replace(":", "_")) or text).strip().casefold()


def corrections_answer(disease: str = "", medicine: str = "") -> dict:
    """TODO(AG1): replace with the corrections .json's own function. Until then: corrections_page.rows(),
    the rows /corrections draws, newest first. A disease keeps that disease's rows; a medicine keeps that
    medicine's rows, the "All pages" ones too (they apply on every disease page)."""
    disease, medicine = (disease or "").strip(), (medicine or "").strip()
    if disease and medicine:
        return _error("both_filters")
    rows = corrections_page.rows()
    if disease:
        rows = [row for row in rows if row.disease.casefold() == _named(disease)]
    elif medicine:
        rows = [row for row in rows if row.medicine.casefold() == _named(medicine)]
    answer = {"kind": "corrections", "url": SITE + "/corrections",
              "rows": [{"date": row.date, "disease": row.disease, "medicine": row.medicine, "note": " ".join(row.lines),
                        "correction_id": row.correction_id, "report": row.report, "source": row.source}
                       for row in rows],
              "sources": [dict(data_json.OPEN_TARGETS), dict(data_json.REGULATORS)]}
    if (disease or medicine) and not rows:
        answer["note"] = WORDS["notes"]["no_corrections"].format(typed=disease or medicine)
    return answer


def _safe(answer: dict) -> dict:
    """Every result: the schema version first, then the answer, with the safety line word for word."""
    return {"schema": SCHEMA, **answer, "safety": SAFETY_LINE}


# ---------------------------------------------------------------- the server

def _arg(key: str):
    return Field(description=WORDS["arguments"][key])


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

    # The function names are the tool names, and AG6's counting line names the tool by them.
    @counted
    def moonlight_search(q: Annotated[str, _arg("q")]) -> dict[str, Any]:
        return _safe(search_answer(q))

    @counted
    def moonlight_get_disease(name_or_id: Annotated[str, _arg("name_or_id")]) -> dict[str, Any]:
        return _safe(disease_answer(name_or_id))

    @counted
    def moonlight_get_medicine(name: Annotated[str, _arg("name")]) -> dict[str, Any]:
        return _safe(medicine_answer(name))

    @counted
    def moonlight_get_protein(symbol: Annotated[str, _arg("symbol")]) -> dict[str, Any]:
        return _safe(protein_answer(symbol))

    @counted
    def moonlight_list_corrections(disease: Annotated[str, _arg("disease")] = "",
                                   medicine: Annotated[str, _arg("medicine")] = "") -> dict[str, Any]:
        return _safe(corrections_answer(disease, medicine))

    for tool in (moonlight_search, moonlight_get_disease, moonlight_get_medicine, moonlight_get_protein,
                 moonlight_list_corrections):
        name = tool.__name__
        made.add_tool(tool, title=TOOLS[name]["title"], description=DESCRIPTIONS[name],
                      annotations=TOOL_NOTE, structured_output=True)
    # The six example prompts (the Add page shows the same six), served as MCP prompts with no arguments,
    # word for word from the file: example_1 to example_6.
    for number, text in enumerate(WORDS["prompts"], 1):
        made.add_prompt(Prompt.from_function(lambda text=text: text, name=f"example_{number}", description=text))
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
