"""Ticket AG7. Discovery for the agent connection, prepared and switched off.

The page at /agents is absent (404) unless AGENTS_PAGE_ENABLED is on. On, it
shows the safety line, the address placeholder and four example prompts.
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
PAGE = ROOT / "moonlight" / "agents_page.py"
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

def test_off_agents_is_404_and_home_does_not_link_to_it(monkeypatch):
    monkeypatch.delenv(ON, raising=False)
    client = _client()
    assert client.get("/agents").status_code == 404
    home = client.get("/")
    assert home.status_code == 200
    assert 'href="/agents"' not in home.text
    llms = client.get("/llms.txt").text
    assert "/agents" not in llms
    # The address line for llms.txt is a separate branch, not this pull request.
    assert "mcp.moonlightclues.com" not in llms


@pytest.mark.parametrize("value", ["0", "false", "no", "off", "yes please"])
def test_other_values_stay_off(monkeypatch, value):
    monkeypatch.setenv(ON, value)
    assert _client().get("/agents").status_code == 404


@pytest.mark.parametrize("value", ["1", "true", "on", "yes", " ON "])
def test_on_values_render_the_page(monkeypatch, value):
    monkeypatch.setenv(ON, value)
    assert _client().get("/agents").status_code == 200


def test_on_renders_the_safety_line_the_address_and_four_prompts(monkeypatch):
    monkeypatch.setenv(ON, "1")
    from moonlight import agents_page

    answer = _client().get("/agents")
    assert answer.status_code == 200
    page = answer.text
    assert _plain(page).count(SAFETY) == 1
    assert answer.headers["Cache-Control"] == disease_page.CACHE_CONTROL
    assert '<header class="site-header">' in page and '<footer class="site-footer">' in page
    assert '<link rel="canonical" href="https://moonlightclues.com/agents">' in page
    assert page.count("<h1") == 1
    assert "<title>Moonlight for agents | Moonlight</title>" in page
    assert 'name="robots" content="index"' in page
    assert answer.headers.get("x-robots-tag") in (None, "")
    main = page[page.index("<main"):page.index("</main>")]
    words = _plain(main)
    assert words.count(SAFETY) == 0  # the line is the band every page already has
    assert agents_page.address() == ADDRESS
    assert ADDRESS in words
    assert agents_page.ADDRESS_READY in words
    assert agents_page.ADDRESS_NOTE not in words
    assert 'href="' + ADDRESS not in page  # the address is text to copy, not a link
    prompts = re.findall(r'<ol class="agents-prompts"[^>]*>(.*?)</ol>', main, re.S)
    assert len(prompts) == 1
    items = re.findall(r"<li>(.*?)</li>", prompts[0], re.S)
    assert [_plain(item) for item in items] == list(agents_page.PROMPTS)
    assert len(agents_page.PROMPTS) == 4
    heads = re.findall(r"<h3>(.*?)</h3>", main)
    assert heads == ["Claude", "Claude Code", "Cursor", "ChatGPT"]
    blocks = re.findall(r'<pre class="agents-setup">(.*?)</pre>', main, re.S)
    assert len(blocks) == 4
    assert all(ADDRESS in _plain(block) for block in blocks)
    cursor = json.loads(html.unescape(_plain(blocks[2])))
    assert cursor["mcpServers"]["moonlight"]["url"] == ADDRESS
    assert "claude mcp add --transport http moonlight " + ADDRESS in _plain(blocks[1])
    names = [name for name, _ in agents_page.TOOLS]
    assert names == ["search", "disease", "medicine", "protein", "corrections"]
    for name, line in agents_page.TOOLS:
        assert f"{name}. {line}" in words  # one line each: the name, then its sentence
    assert agents_page.DATA_SOURCE in words
    for line in (agents_page.TITLE, agents_page.INTRO, agents_page.ADDRESS_HEADING,
                 agents_page.ADDRESS_READY, agents_page.PROMPTS_HEADING, agents_page.DATA_SOURCE,
                 *agents_page.PROMPTS, *(line for _, line in agents_page.TOOLS)):
        assert line in words
    _banned(words + " " + agents_page.DESCRIPTION)
    home = _client().get("/").text
    assert 'href="/agents"' not in home  # the switch does not add a link on other pages


def test_a_real_address_drops_the_placeholder_note(monkeypatch):
    """The placeholder sentence is for the stand-in address. A real address gets the other line."""
    from moonlight import agents_page

    monkeypatch.setattr(agents_page, "address", lambda: "https://moonlightclues.com/mcp")
    page = agents_page.render()
    assert agents_page.ADDRESS_READY in page
    assert agents_page.ADDRESS_NOTE not in page
    assert 'name="robots" content="index"' in page
    assert "https://moonlightclues.com/mcp" in page
    assert SAFETY in page


def test_new_words_are_marked_unsigned_and_publishing_is_not_this_code():
    source = PAGE.read_text(encoding="utf-8")
    from moonlight import agents_page

    shown = [agents_page.TITLE, agents_page.DESCRIPTION, agents_page.INTRO, agents_page.ADDRESS_HEADING,
             agents_page.ADDRESS_NOTE, agents_page.ADDRESS_READY, agents_page.PROMPTS_HEADING,
             agents_page.SETUP_HEADING, agents_page.TOOLS_HEADING, agents_page.DATA_SOURCE,
             *agents_page.PROMPTS, *(line for _, line in agents_page.TOOLS),
             *(text for _, text in agents_page.SETUPS)]
    for line in shown:
        hits = [row for row in source.splitlines() if line in row]
        assert hits and all("UNSIGNED" in row for row in hits), line
    assert "never by a bot" in source
    assert "Shreshth" in source and "Kashish" in source
    assert "mcp-publisher" not in source


def test_the_switch_ships_off_and_no_workflow_publishes():
    docker = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "AGENTS_PAGE_ENABLED" not in docker
    for path in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        text = path.read_text(encoding="utf-8")
        assert "AGENTS_PAGE_ENABLED" not in text
        assert "mcp-publisher" not in text
        assert "registry.modelcontextprotocol.io" not in text, path.name


# --------------------------------------------------------------- server.json

def test_server_json_is_one_remote_at_the_moonlight_address():
    document = _server()
    assert document["$schema"] == SCHEMA_URL
    assert document["name"] == NAMESPACE  # DNS-verified namespace, not the GitHub one
    assert document["version"] == "0.0.0"  # not a release; a person sets the real one when publishing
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
