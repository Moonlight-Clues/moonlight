"""Ticket AG7. Discovery for the agent connection, prepared and switched off.

The page at /add (moved from /agents by AG7b) is absent (404) unless AGENTS_PAGE_ENABLED is on. On, it
shows the safety line, the address and six example prompts.
server.json is the MCP registry file (a remote server). Tests validate it
against the registry schema saved in fixtures (no network: CI blocks the
outside network). Nothing here publishes the file.
"""

import hashlib
import html
import json
import pathlib
import re
import urllib.parse

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_page

ROOT = pathlib.Path(__file__).resolve().parents[1]
SERVER = ROOT / "server.json"
SCHEMA = ROOT / "fixtures" / "mcp_registry" / "server.schema.json"
PAGE = ROOT / "moonlight" / "add_page.py"
# The schema file fetched 6 Dec 2026 from the registry's current schema URL.
# Last-Modified on that response: 30 Nov 2026.
SCHEMA_URL = "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
SCHEMA_SHA256 = "3fba09590c99f61735d234822279f4223fab9e300c0a81e81c91ab62a4114de0"
ON = "AGENTS_PAGE_ENABLED"
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
# The stand-in the page still knows, so a wrong address can be told apart.
PLACEHOLDER = "https://example.invalid/mcp"
# MAIN 9: the address that replaces the stand-in. The listing is still not published.
ADDRESS = "https://mcp.moonlightclues.com/mcp"
NAMESPACE = "com.moonlightclues/moonlight"
BANNED = ("only", "broadest", "free", "endorse", "endorsement", "partner", "official", "approved by")


def _client():
    return TestClient(api.app, follow_redirects=False)


def _plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def _type_ok(value, types):
    checks = {
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
        "string": lambda v: isinstance(v, str),
        "boolean": lambda v: isinstance(v, bool),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: (isinstance(v, (int, float)) and not isinstance(v, bool)),
        "null": lambda v: v is None,
    }
    return any(checks[name](value) for name in types)


def _pointer(root, ref):
    if not ref.startswith("#/"):
        raise ValueError(ref)
    node = root
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        node = node[part]
    return node


def _is_uri(value):
    parts = urllib.parse.urlparse(value)
    return bool(parts.scheme) and bool(parts.netloc) and " " not in value


def _validate(instance, schema):
    """Draft-07 check for the keywords this registry schema uses. No network."""
    errors = []

    def check(inst, sch, path):
        if not isinstance(sch, dict):
            errors.append(f"{path}: schema is not an object")
            return
        if "$ref" in sch:
            # Draft-07: a $ref replaces the schema it sits in.
            check(inst, _pointer(schema, sch["$ref"]), path)
            return
        if "allOf" in sch:
            for sub in sch["allOf"]:
                check(inst, sub, path)
        if "anyOf" in sch:
            best = None
            ok = False
            for sub in sch["anyOf"]:
                before = len(errors)
                check(inst, sub, path)
                added = errors[before:]
                del errors[before:]
                if not added:
                    ok = True
                    break
                if best is None or len(added) < len(best):
                    best = added
            if not ok:
                errors.extend(best or [f"{path}: anyOf"])
        if "not" in sch:
            before = len(errors)
            check(inst, sch["not"], path)
            matched = len(errors) == before
            del errors[before:]
            if matched:
                errors.append(f"{path}: matched not")
        if "const" in sch and inst != sch["const"]:
            errors.append(f"{path}: const")
        if "enum" in sch and inst not in sch["enum"]:
            errors.append(f"{path}: {inst!r} not in {sch['enum']}")
        types = sch.get("type")
        if isinstance(types, str):
            types = [types]
        if types and not _type_ok(inst, types):
            errors.append(f"{path}: type {types}")
        if isinstance(inst, str):
            if "minLength" in sch and len(inst) < sch["minLength"]:
                errors.append(f"{path}: minLength")
            if "maxLength" in sch and len(inst) > sch["maxLength"]:
                errors.append(f"{path}: maxLength {len(inst)}")
            if "pattern" in sch and re.search(sch["pattern"], inst) is None:
                errors.append(f"{path}: pattern")
            if sch.get("format") == "uri" and not _is_uri(inst):
                errors.append(f"{path}: uri")
        if isinstance(inst, dict):
            props = sch.get("properties") or {}
            for key in sch.get("required") or []:
                if key not in inst:
                    errors.append(f"{path}: missing {key}")
            for key, sub in props.items():
                if key in inst:
                    check(inst[key], sub, f"{path}.{key}")
            extra = sch.get("additionalProperties", True)
            if extra is not True:
                for key, value in inst.items():
                    if key not in props:
                        if extra is False:
                            errors.append(f"{path}: extra {key}")
                        else:
                            check(value, extra, f"{path}.{key}")
        if isinstance(inst, list) and isinstance(sch.get("items"), dict):
            for i, item in enumerate(inst):
                check(item, sch["items"], f"{path}[{i}]")

    check(instance, schema, "$")
    return errors


def _schema():
    assert SCHEMA.is_file()
    raw = SCHEMA.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SCHEMA_SHA256
    schema = json.loads(raw)
    assert schema["$id"] == SCHEMA_URL
    return schema


def _server():
    return json.loads(SERVER.read_text(encoding="utf-8"))


def _banned(text):
    for word in BANNED:
        assert not re.search(rf"\b{re.escape(word)}\b", text, re.I), word


# ---------------------------------------------------------------- the switch
# AG7b (MAIN 9, D10): the page moved from /agents to /add. /agents answers 302 to /add when the switch is on.
# The page's own tests (six steps, tools and prompts read from mcp_words.json, no outside load) are in
# tests/test_add_privacy_ag7b.py.

def test_off_add_is_404_and_home_does_not_link_to_it(monkeypatch):
    monkeypatch.delenv(ON, raising=False)
    client = _client()
    assert client.get("/add").status_code == 404
    assert client.get("/agents").status_code == 404
    home = client.get("/")
    assert home.status_code == 200
    assert 'href="/add"' not in home.text and 'href="/agents"' not in home.text
    llms = client.get("/llms.txt").text
    assert "/add" not in llms and "/agents" not in llms
    # The address line for llms.txt is a separate branch, not this pull request.
    assert "mcp.moonlightclues.com" not in llms


@pytest.mark.parametrize("value", ["0", "false", "no", "off", "yes please"])
def test_other_values_stay_off(monkeypatch, value):
    monkeypatch.setenv(ON, value)
    assert _client().get("/add").status_code == 404
    assert _client().get("/agents").status_code == 404


@pytest.mark.parametrize("value", ["1", "true", "on", "yes", " ON "])
def test_on_values_render_the_page(monkeypatch, value):
    monkeypatch.setenv(ON, value)
    assert _client().get("/add").status_code == 200
    assert _client().get("/agents").status_code == 302


def test_on_renders_the_safety_line_and_the_address(monkeypatch):
    monkeypatch.setenv(ON, "1")
    from moonlight import add_page

    answer = _client().get("/add")
    assert answer.status_code == 200
    page = answer.text
    # The band every page has, and the line in full at the foot of the page (D10).
    assert _plain(page).count(SAFETY) == 2
    assert answer.headers["Cache-Control"] == disease_page.CACHE_CONTROL
    assert '<header class="site-header">' in page and '<footer class="site-footer">' in page
    assert '<link rel="canonical" href="https://moonlightclues.com/add">' in page
    assert page.count("<h1") == 1
    assert "<title>Add Moonlight to your AI assistant | Moonlight</title>" in page
    assert 'name="robots" content="index"' in page
    assert answer.headers.get("x-robots-tag") in (None, "")
    main = page[page.index("<main"):page.index("</main>")]
    words = _plain(main)
    assert words.count(SAFETY) == 1
    assert add_page.address() == ADDRESS
    assert ADDRESS in words
    assert add_page.ADDRESS_NOTE not in words
    assert 'href="' + ADDRESS not in page  # the address is text to copy, not a link
    prompts = re.findall(r'<ol class="add-prompts"[^>]*>(.*?)</ol>', main, re.S)
    assert len(prompts) == 1 and len(add_page.PROMPTS) == 6
    names = [name for name, _ in add_page.TOOLS]
    assert names == ["moonlight_search", "moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein", "moonlight_list_corrections"]
    for name, line in add_page.TOOLS:
        assert f"{name}. {line}" in words  # one line each: the name, then its sentence
    _banned(words + " " + add_page.DESCRIPTION)
    home = _client().get("/").text
    assert home.count('href="/add"') == 1  # ticket HUMAN1: the footer MCP line only while /add is on
    assert 'class="footer-note footer-ai"' in home


def test_a_placeholder_address_gets_the_note_and_noindex(monkeypatch):
    """The placeholder sentence is for the stand-in address. A real address drops it."""
    from moonlight import add_page

    monkeypatch.setattr(add_page, "address", lambda: PLACEHOLDER)
    page = add_page.render()
    assert add_page.ADDRESS_NOTE in page
    assert 'name="robots" content="noindex"' in page
    monkeypatch.setattr(add_page, "address", lambda: "https://moonlightclues.com/mcp")
    page = add_page.render()
    assert add_page.ADDRESS_NOTE not in page
    assert 'name="robots" content="index"' in page
    assert "https://moonlightclues.com/mcp" in page
    assert SAFETY in page


def test_publishing_is_not_this_code():
    source = PAGE.read_text(encoding="utf-8")
    assert "never by a bot" in source
    assert "Shreshth" in source and "Kashish" in source
    assert "mcp-publisher publish" not in source and "mcp-publisher login" not in source


def test_the_switch_ships_off_and_no_workflow_publishes():
    docker = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "AGENTS_PAGE_ENABLED" not in docker
    for path in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        text = path.read_text(encoding="utf-8")
        assert "AGENTS_PAGE_ENABLED" not in text
        # AG7b (D13): CI may run mcp-publisher validate. It never logs in and never publishes.
        assert "mcp-publisher publish" not in text, path.name
        assert "mcp-publisher login" not in text, path.name
        assert "registry.modelcontextprotocol.io" not in text, path.name


# --------------------------------------------------------------- server.json

def test_server_json_is_one_remote_at_the_moonlight_address():
    document = _server()
    assert document["$schema"] == SCHEMA_URL
    assert document["name"] == NAMESPACE  # DNS-verified namespace, not the GitHub one
    assert document["version"] == "1.3.0"  # ticket EA3, Kashish 15 Dec 2026 (was 1.2.0, ticket APP8, MAIN 14, 14 Dec 2026; was 1.1.0, ADD5: Shreshth signed, 12 Dec 2026; was 1.0.0, MAIN 9); publishing is still a person's step
    assert "packages" not in document
    assert [remote["type"] for remote in document["remotes"]] == ["streamable-http"]
    assert document["remotes"][0]["url"] == ADDRESS
    _banned(document["description"] + " " + document.get("title", ""))
    assert len(document["description"]) <= 100


def test_the_runbook_names_the_apex_txt_record_and_a_bot_does_not_add_it():
    text = (ROOT / "docs" / "ROLLBACK.md").read_text(encoding="utf-8")
    # The registry reads a TXT record on the apex. A selector name is the wrong record.
    assert 'moonlightclues.com. IN TXT "v=MCPv1; k=ed25519; p=' in text
    assert "_mcp.moonlightclues.com. IN TXT" not in text
    assert "_mcp-registry.moonlightclues.com. IN TXT" not in text
    assert "Shreshth" in text and "Sidha" in text
    assert "A bot does not add this record" in text
    assert "A bot does not change DNS" in text


def test_server_json_validates_against_the_mcp_registry_schema():
    errors = _validate(_server(), _schema())
    assert errors == [], errors


def test_the_validator_rejects_what_the_schema_rejects():
    schema = _schema()
    too_long = _server()
    too_long["description"] = "x" * 101
    assert _validate(too_long, schema)
    bad_url = _server()
    bad_url["remotes"][0]["url"] = "not-a-url"
    assert _validate(bad_url, schema)
    missing = _server()
    del missing["name"]
    assert _validate(missing, schema)
    not_remote = _server()
    not_remote["remotes"][0]["type"] = "stdio"  # stdio is a local package transport, not a remote
    assert _validate(not_remote, schema)
