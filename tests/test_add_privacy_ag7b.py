"""Ticket AG7b (MAIN 9, D9, D10, D11, D13). The Add page at /add, the privacy page at /privacy, the README and the
registry check. Saved files only; nothing here touches the network.

EXAMPLE (each line below is a test):
- /privacy is live with no switch. It says what the agent service records (calls counted by tool and country,
  whether each call worked; no question text, no addresses, no accounts), the website's Umami counting in one
  line, and hello@moonlightclues.com. It is linked from the site footer on every page and from the Add page.
- /add is the old /agents page moved. Behind AGENTS_PAGE_ENABLED (off: 404). On, /agents answers 302 to /add.
- The Add page top to bottom: the heading and one sentence; the address with a copy button and the registry name;
  six folded setup steps, one open at a time; the five tools and six example prompts read from
  moonlight/mcp_words.json; what Moonlight does not do; what we count (with the privacy link); the sources with
  the release and the independence sentence; how to cite; how to report a mistake; the safety line in full.
- The page loads nothing from outside (the site's one Umami counter excepted), has the night view and shows no
  other organisation's logo. Umami counts a click on each copy button by its name, never text.
- Neither new page says "only", "broadest", "free", "official" or "partner".
- The README's sources list is the site's; it has an MCP section and a privacy line.
- A CI step runs mcp-publisher validate on server.json. Nothing publishes.
"""

import html as html_
import json
import pathlib
import re

import pytest
from fastapi.testclient import TestClient

import chrome  # ticket CHROME1 (tests/chrome.py)
from moonlight import add_page, alerts_privacy, api, guide_page, privacy_page, site_chrome

ROOT = pathlib.Path(__file__).resolve().parents[1]
ON = "AGENTS_PAGE_ENABLED"
ADDRESS = "https://mcp.moonlightclues.com/mcp"
NAME = "com.moonlightclues/moonlight"
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
BANNED = ("only", "broadest", "free", "official", "partner")
# Signed by Shreshth; a limit, not a claim (MAIN 13, 14 Dec)
ONLY_EXCEPTION = alerts_privacy.LINE
CONTACT = "hello@moonlightclues.com"
CLIENTS = ["Claude", "Claude Code", "ChatGPT", "VS Code", "Cursor", "Any other assistant"]


def _client():
    return TestClient(api.app, follow_redirects=False)


def _plain(text):
    # DA2: <wbr> is a break hint in the address, not a word; drop it before tags become spaces.
    text = re.sub(r"<wbr\s*/?>", "", text, flags=re.I)
    return re.sub(r"\s+", " ", html_.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def _main(page):
    return page[page.index("<main"):page.index("</main>")]


def _add(monkeypatch):
    monkeypatch.setenv(ON, "1")
    answer = _client().get("/add")
    assert answer.status_code == 200
    return answer.text


def _banned(text):
    if ONLY_EXCEPTION in text:
        text = text.replace(ONLY_EXCEPTION, " ")
    for word in BANNED:
        assert not re.search(rf"\b{re.escape(word)}\b", text, re.I), word


# ------------------------------------------------------------------- D9 /privacy

def test_privacy_is_live_with_no_switch(monkeypatch):
    monkeypatch.delenv(ON, raising=False)
    answer = _client().get("/privacy")
    assert answer.status_code == 200
    page = answer.text
    assert page.count("<h1") == 1
    assert '<link rel="canonical" href="https://moonlightclues.com/privacy">' in page
    assert 'name="robots" content="index"' in page
    assert _plain(page).count(SAFETY) == 1
    assert "<!-- night:start -->" in page


def test_privacy_says_what_the_agent_service_records_and_what_it_does_not():
    words = _plain(_main(privacy_page.render()))
    for sentence in (privacy_page.AGENT_HEADING, privacy_page.AGENT_RECORDS, privacy_page.AGENT_NOT_STORED):
        assert sentence in words
    text = privacy_page.AGENT_RECORDS + " " + privacy_page.AGENT_NOT_STORED
    # MAIN 9 (HOME1): the sentence names every item mcp_counts.py writes: tool, country, status, duration_ms, day.
    for must in ("tool", "country", "whether it worked", "how long it took", "the day",
                 "never record the words asked", "your address", "any account"):
        assert must in text, must
    # Ticket COUNT2: session_opened() is wired in (MCPCOUNT1), and the sentence now says a session is counted once.
    assert "opens a session" in text


def test_the_mcp_sentence_names_result_duration_and_day_as_the_counting_line_writes_them(monkeypatch):
    words = _plain(_main(privacy_page.render()))
    for named in ("whether it worked", "how long it took", "and the day"):  # result, duration, day
        assert named in words, named
    import json
    from moonlight import mcp_counts
    lines = []
    monkeypatch.setattr(mcp_counts._log, "info", lambda fmt, line: lines.append(json.loads(line)))  # one line, as written
    mcp_counts._write("moonlight_search", "FR", "ok", 5, "2026-12-08")
    assert set(lines[0]) == {"kind", "tool", "country", "status", "duration_ms", "day"}


def test_privacy_has_the_umami_line_as_it_is_today_and_the_contact():
    words = _plain(_main(privacy_page.render()))
    assert privacy_page.UMAMI_LINE in words
    # DECISIONS 4 Dec: what Umami really receives, and what it never does.
    for must in ("Umami", "no cookies", "screen size", "language", "country", "never"):
        assert must in privacy_page.UMAMI_LINE, must
    assert CONTACT in words
    assert f'href="mailto:{CONTACT}"' in privacy_page.render()
    assert privacy_page.UMAMI_LINE.count(".") == 1  # one line, one sentence


def test_every_privacy_sentence_is_signed_and_clean():
    # Ticket PRIV2: Shreshth signed all of them on 2026-12-12 (Kashish's sheets are retired).
    source = (ROOT / "moonlight" / "privacy_page.py").read_text(encoding="utf-8")
    shown = [privacy_page.TITLE, privacy_page.DESCRIPTION, privacy_page.AGENT_HEADING,
             privacy_page.AGENT_NOT_STORED, privacy_page.RETENTION_LINE, privacy_page.SITE_HEADING,
             privacy_page.UMAMI_LINE, privacy_page.ADD_PAGE_LINE, privacy_page.CONTACT_HEADING,
             privacy_page.CONTACT_LINE]
    for line in shown:
        hits = [row for row in source.splitlines() if line in row]
        assert hits and all(row.rstrip().endswith("# signed Shreshth 2026-12-12") for row in hits), line
    assert "UNSIGNED" not in source
    _banned(_plain(_main(privacy_page.render())) + " " + privacy_page.DESCRIPTION)


def test_the_ten_privacy_lines_are_pinned_word_for_word():
    assert privacy_page.TITLE == "Privacy and terms"  # TERMS1, signed Shreshth 2026-12-12
    assert privacy_page.DESCRIPTION == "What Moonlight counts when you visit the site, and what its agent service records."
    assert privacy_page.AGENT_HEADING == "What the agent service records"
    assert privacy_page.AGENT_NOT_STORED == "We never record the words asked, your address or any account."
    assert privacy_page.RETENTION_LINE == ("Each line the agent service writes is deleted after 30 days. "
                                           "Umami keeps its visit counts under its own privacy policy.")
    assert privacy_page.SITE_HEADING == "What the website counts"
    assert privacy_page.UMAMI_LINE == (
        "The website counts visits with Umami, which sets no cookies: it receives the site's name, your screen size "
        "and language, the name of the site you came from and the first part of the page address, and it works out "
        "your country from your IP address, but it never receives the disease or anything you type.")
    assert privacy_page.ADD_PAGE_LINE == "On the Add page, a tap on a copy button is counted by the button's name, with no words."
    assert privacy_page.CONTACT_HEADING == "Contact"
    assert privacy_page.CONTACT_LINE == "Questions about this page, or something you want removed or corrected:"


def test_the_retention_sentence_follows_the_not_stored_line_and_links_the_umami_policy():
    page = privacy_page.render()
    main = _main(page)
    words = re.sub(r"\s+", " ", html_.unescape(re.sub(r"</?a\b[^>]*>", "", main)))  # drop the link tags, keep the words
    words = re.sub(r"<[^>]+>", " ", words)
    assert words.index(privacy_page.AGENT_NOT_STORED) < words.index(privacy_page.RETENTION_LINE)
    assert words.count(privacy_page.RETENTION_LINE) == 1
    assert main.count('<a href="https://umami.is/privacy">privacy policy</a>') == 1
    assert "https://umami.is/privacy" not in main.replace('<a href="https://umami.is/privacy">', "")


# CHROME1: "the footer links Privacy on every kind of page" is in tests/test_chrome.py, with every other check of the
# header and footer (test_the_small_pages_carry_the_pieces_and_privacy_is_linked_from_every_kind_of_page).


def test_the_add_page_links_privacy(monkeypatch):
    assert 'href="/privacy"' in _main(_add(monkeypatch))


def test_privacy_does_not_link_an_add_page_that_is_off(monkeypatch):
    monkeypatch.delenv(ON, raising=False)
    assert 'href="/add"' not in _client().get("/privacy").text


# --------------------------------------------------------------------- D10 /add

def test_off_add_and_agents_are_404(monkeypatch):
    monkeypatch.delenv(ON, raising=False)
    client = _client()
    assert client.get("/add").status_code == 404
    assert client.get("/agents").status_code == 404
    assert 'href="/add"' not in client.get("/").text


def test_on_agents_redirects_302_to_add(monkeypatch):
    monkeypatch.setenv(ON, "1")
    answer = _client().get("/agents")
    assert answer.status_code == 302
    assert answer.headers["location"] == "/add"


def test_the_add_page_top_to_bottom(monkeypatch):
    page = _add(monkeypatch)
    main = _main(page)
    words = _plain(main)
    assert page.count("<h1") == 1
    assert "<h1>Add Moonlight to your AI assistant.</h1>" in main
    assert '<link rel="canonical" href="https://moonlightclues.com/add">' in page
    order = [add_page.INTRO, ADDRESS, NAME, "Set up", add_page.tools_heading_text(len(add_page.tools())),
             "Example prompts",
             add_page.NOT_HEADING, add_page.COUNT_HEADING, add_page.SOURCES_HEADING,
             add_page.INDEPENDENCE, add_page.CITE_HEADING, add_page.MISTAKE_HEADING, SAFETY]
    at = [words.index(item) for item in order]
    assert at == sorted(at), dict(zip(order, at))
    assert words.endswith(SAFETY)


def test_the_address_has_a_copy_button_and_the_registry_name_is_the_one_real_listing(monkeypatch):
    main = _main(_add(monkeypatch))
    address = re.search(r'<p class="add-address" id="agent-address">(.*?)</p>', main, re.S)
    assert address and _plain(address.group(1)) == ADDRESS
    button = re.search(r'<button[^>]*data-copy="' + re.escape(ADDRESS) + r'"[^>]*>', main)
    assert button and 'data-umami-event="copy-address"' in button.group(0)
    assert f'<code class="add-name">{NAME}</code>' in main
    assert add_page.LISTING in _plain(main)
    assert 'href="' + ADDRESS not in main  # text to copy, not a link


def test_six_folded_steps_one_open_at_a_time(monkeypatch):
    main = _main(_add(monkeypatch))
    steps = re.findall(r"<details\b([^>]*)>\s*<summary>(.*?)</summary>", main, re.S)
    assert [_plain(summary) for _, summary in steps] == CLIENTS
    assert all('name="add-setup"' in attrs for attrs, _ in steps)  # one name: the browser keeps one open
    assert all(" open" not in attrs for attrs, _ in steps)
    body = main[main.index("Set up"):main.index(add_page.tools_heading_text(len(add_page.tools())))]
    assert body.count(ADDRESS) >= 5
    assert "claude mcp add --transport http moonlight " + ADDRESS in _plain(body)
    body = html_.unescape(body)
    assert '"mcpServers"' in body and '"servers"' in body  # Cursor's file, VS Code's file


def test_tools_and_prompts_are_read_from_mcp_words_json(monkeypatch):
    words_file = json.loads((ROOT / "moonlight" / "mcp_words.json").read_text(encoding="utf-8"))
    assert [t["name"] for t in words_file["tools"]] == ["moonlight_search", "moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein", "moonlight_list_corrections"]
    assert len(words_file["prompts"]) == 6
    words = _plain(_main(_add(monkeypatch)))
    for tool in words_file["tools"]:
        assert f"{tool['name']}. {tool['line']}" in words
    main = _main(_add(monkeypatch))
    for number, prompt in enumerate(words_file["prompts"], 1):
        assert prompt in words
        button = re.search(r'<button[^>]*data-umami-event="copy-prompt-%d"[^>]*>' % number, main)
        assert button and 'data-copy="' in button.group(0)
    assert add_page.TOOLS == tuple((t["name"], t["line"]) for t in words_file["tools"])
    assert add_page.PROMPTS == tuple(words_file["prompts"])


def test_sources_are_the_sites_with_the_release_and_the_independence_sentence(monkeypatch):
    monkeypatch.setenv(ON, "1")
    page = add_page.render(release="26.09", proteins_on=True)
    words = _plain(_main(page))
    for name, what, _ in guide_page.SOURCES:
        assert name in words and what in words, name
    assert site_chrome.RELEASE_LINE.format(release="26.09") in words
    assert add_page.INDEPENDENCE in words


def test_cite_report_and_not_do_are_there(monkeypatch):
    words = _plain(_main(_add(monkeypatch)))
    assert CONTACT in words
    for line in (add_page.NOT_LINES + add_page.CITE_LINES + add_page.MISTAKE_LINES + (add_page.COUNT_LINE,)):
        assert line in words, line


def test_every_new_add_sentence_is_unsigned_and_clean(monkeypatch):
    source = (ROOT / "moonlight" / "add_page.py").read_text(encoding="utf-8")
    names = [name for name, value in vars(add_page).items()
             if name.isupper() and isinstance(value, str) and name not in add_page.NOT_WORDS]
    assert len(names) > 20
    for name in names:
        rows = [row for row in source.splitlines() if row.startswith(name + " = ")]
        assert len(rows) == 1 and "UNSIGNED" in rows[0], name
    shown = [line for name in ("NOT_LINES", "CITE_LINES", "MISTAKE_LINES") for line in getattr(add_page, name)]
    shown += [text for _, text in add_page.STEPS_WORDS.values()]
    for line in shown:
        hits = [row for row in source.splitlines() if line in row]
        assert hits and all("UNSIGNED" in row for row in hits), line
    _banned(_plain(_main(_add(monkeypatch))) + " " + add_page.DESCRIPTION)


def test_the_add_page_has_the_night_view_and_no_logo(monkeypatch):
    page = _add(monkeypatch)
    assert "<!-- night:start -->" in page and "<!-- night:end -->" in page
    assert chrome.HEADER_PIECES["theme"] in chrome.header_of(page)  # CHROME1: the header's sun/moon button
    for tag in ("<img", "<picture", "<svg", "<object", "<embed", "<canvas", "background-image", "image-set"):
        assert tag not in _main(page).replace(add_page.TRIANGLE_SVG, ""), tag


def test_the_add_page_loads_nothing_from_outside(monkeypatch):
    """Every address the browser would fetch is on the site itself, except the site's one Umami counter
    (DECISIONS, 16 Nov; the same tag every page has)."""
    page = _add(monkeypatch)
    loads = re.findall(r'<(?:script|img|iframe|source|video|audio|embed|object|input)\b[^>]*?\b(?:src|data)="([^"]+)"', page)
    loads += re.findall(r'<link\b(?=[^>]*\brel="(?:stylesheet|preload|prefetch|preconnect|dns-prefetch|icon|modulepreload)")[^>]*\bhref="([^"]+)"', page)
    loads += re.findall(r"url\(\s*['\"]?([^)'\"]+)", page)
    loads += re.findall(r"@import\s+(?:url\()?['\"]?([^'\")\s;]+)", page)
    assert loads, "the page loads its font at least"
    outside = [u for u in loads if re.match(r"(?:https?:)?//", u) and not u.startswith("https://moonlightclues.com/")]
    assert outside == ["https://cloud.umami.is/script.js"], outside
    assert 'src="https://cloud.umami.is/script.js"' in page
    assert len(re.findall(r"<script\b[^>]*\bsrc=", page)) == 1
    own = re.findall(r"<script>(.*?)</script>", page, re.S)
    assert not any(re.search(r"\b(fetch|XMLHttpRequest|sendBeacon|WebSocket|EventSource|import\()", s)
                   for s in own if "data-copy" in s or "clipboard" in s)


def test_umami_counts_each_copy_button_by_name_never_text(monkeypatch):
    page = _add(monkeypatch)
    names = re.findall(r'data-umami-event="([^"]+)"', page)
    assert names == ["copy-address"] + [f"copy-prompt-{n}" for n in range(1, 7)]
    assert not re.search(r"data-umami-event-", page)  # no data attached to an event
    buttons = re.findall(r"<button\b[^>]*data-copy=[^>]*>", page)
    assert len(buttons) == len(names) == 7
    assert all("data-umami-event=" in b for b in buttons)
    # The page's own before-send lets exactly these names through, with nothing attached, and throws the rest away.
    assert "moonlightAdd" in page or "moonlightVisit" in page
    allowed = re.search(r"var COPY_EVENTS = (\[.*?\]);", page, re.S)
    assert allowed and json.loads(allowed.group(1)) == names


def test_other_pages_are_untouched_by_the_copy_counting():
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    assert "data-umami-event" not in page and "COPY_EVENTS" not in page


# ---------------------------------------------------------- D11 README, D13 CI

def test_readme_sources_match_the_site_and_has_mcp_and_privacy():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "## Data" in text
    data = text[text.index("## Data"):]
    for name, what, _ in guide_page.SOURCES:
        assert f"**{name}**" in data and what in data, name
    assert "## Connect an AI assistant (MCP)" in text
    mcp = text[text.index("## Connect an AI assistant (MCP)"):]
    for needle in (ADDRESS, NAME, "search", "disease", "medicine", "protein", "corrections", "/add"):
        assert needle in mcp, needle
    assert "/privacy" in text
    assert CONTACT in text
    assert "mcp-publisher publish" not in text


def test_a_ci_step_runs_mcp_publisher_validate_and_nothing_publishes():
    ci = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    assert "mcp-publisher validate" in ci
    assert "mcp-publisher publish" not in ci and "mcp-publisher login" not in ci
    for path in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        text = path.read_text(encoding="utf-8")
        assert "mcp-publisher publish" not in text, path.name
        assert "mcp-publisher login" not in text, path.name


def test_the_runbook_has_the_dns_proof_and_the_exact_publish_command():
    text = (ROOT / "docs" / "REGISTRY_PUBLISH.md").read_text(encoding="utf-8")
    assert "docs/REGISTRY_PUBLISH.md" in (ROOT / "docs" / "ROLLBACK.md").read_text(encoding="utf-8")
    assert "mcp-publisher login dns --domain moonlightclues.com --private-key" in text
    assert "mcp-publisher validate" in text
    assert "mcp-publisher publish" in text
    assert "A bot never runs" in text
    assert "dig +short TXT moonlightclues.com" in text


def test_the_sources_words_are_the_ones_main_9_gave(monkeypatch):
    """MAIN 9 on PR 342: no one-source line above the tools; the lead and the independence sentence as given."""
    assert add_page.SOURCES_LEAD == "Moonlight's facts come from these sources."
    assert add_page.INDEPENDENCE == ("Moonlight is an independent project. "
                                     "It is not affiliated with or endorsed by the sources it uses.")
    assert not hasattr(add_page, "DATA_SOURCE")
    words = _plain(_main(_add(monkeypatch)))
    assert "Data source" not in words
    assert "and nothing else" not in words
