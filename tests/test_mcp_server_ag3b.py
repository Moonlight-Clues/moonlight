"""Ticket AG3b (MAIN 9). The MCP server made fit for its service.

1. deploy/mcp-service.yaml turns on every switch the tools read (and the main site's switches do not change).
2. The three get tools take section, detail and cursor, passed straight to the .json routes; on the largest
   disease of the 26.12 cut, following next_cursor reaches the last row of each list.
3. moonlight_list_corrections is cut at the same token cap, with a cursor, newest first; it and search say
   their tokens and token_method.
4. An old disease id (moved_addresses.json, obsolete_ids.json) goes to its page, as /disease/<id> does, and
   the answer says which id it was moved from.
5. Search keeps /search's order (LIST1b), carries goes_to, and an unlisted process, trait or label its tag.
6. The descriptions name the rows of each tab, section, detail and cursor; every new word is UNSIGNED.

And one test that calls every tool over Streamable HTTP through mcp_service's front door, with the yaml's env.
The small 26.12 site of tests/med3/helper.py, as AG3's tests; no network.
"""

import contextlib
import json
import pathlib
import re
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_mcp_server_ag3 as ag3  # noqa: E402  (AG3's small site and client; its tests are not collected here)
from test_mcp_server_ag3 import built, site  # noqa: E402,F401  (the fixtures)

from moonlight import api, corrections_page, data_json, mcp_server, mcp_service, one_search, protein_shape  # noqa: E402

pytestmark = ag3.helper.MARKS

ROOT = pathlib.Path(__file__).resolve().parent.parent
MCP_YAML = ROOT / "deploy" / "mcp-service.yaml"
MAIN_YAML = ROOT / "deploy" / "service.yaml"
WORDS = ag3.WORDS
SAID = ag3.SAID
call, one, rows_of, route, at = ag3.call, ag3.one, ag3.rows_of, ag3.route, ag3.at


def ask(tool_name, **arguments):
    """One tool call with these arguments, its structured result without schema."""
    return call([(tool_name, arguments)])[0]
GETS = {"moonlight_get_disease": ("name_or_id", "disease"), "moonlight_get_medicine": ("name", "medicine"),
        "moonlight_get_protein": ("symbol", "protein")}


def yaml_env(path=MCP_YAML):
    """The env of a service file: name -> value, read from the file itself."""
    text = path.read_text(encoding="utf-8")
    return dict(re.findall(r'- name: ([A-Z0-9_]+)\n\s+value: "([^"]*)"', text))


# ------------------------------------------------------------------ 1. the service's switches

def test_the_tools_read_these_four_switches():
    assert mcp_server.SWITCHES == (data_json.SETTING, api.MEDICINE_PAGES_SETTING, api.ONE_SEARCH_SETTING,
                                   protein_shape.SETTING)
    assert protein_shape.SETTING == "PROTEIN_PAGES_ENABLED"


def test_the_mcp_service_sets_every_switch_the_tools_read():
    env = yaml_env()
    for switch in mcp_server.SWITCHES:
        assert env.get(switch) == "1", switch
    # the settings it had stay as they were
    assert env["MOONLIGHT_FIRESTORE_CACHE"] == "0" and env["PROXIES_IN_FRONT"] == "1"
    assert env["MCP_HTTP_HOST"] == "0.0.0.0"


def test_the_main_sites_switches_do_not_change():
    """deploy/service.yaml (the picture of the live site) is byte for byte AG4's pinned snapshot."""
    import hashlib
    import test_mcp_service_ag4 as ag4
    assert hashlib.sha256(MAIN_YAML.read_bytes()).hexdigest() == ag4.MAIN_SERVICE_SHA256


def _switch_site(built, monkeypatch, env):
    """AG3's small site with every switch off, then the given env."""
    client = ag3._site(built, monkeypatch, data_on=False, search_on=True)
    for switch in mcp_server.SWITCHES:
        monkeypatch.delenv(switch, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    return client


@pytest.fixture
def switch_site(built, monkeypatch):
    holder = {}
    yield lambda env: holder.setdefault("client", _switch_site(built, monkeypatch, env))
    ag3.ot_copy.forget()
    mcp_server.forget()
    api.forget_answers()
    monkeypatch.undo()
    mcp_server.refresh()


def _all_five(built):
    disease = rows_of(built, "pages", "select slug from page where slug is not null order by slug")[0][0]
    medicine = rows_of(built, "medicines", "select slug from medicine where page = 'full' order by slug")[0][0]
    protein = rows_of(built, "proteins", "select slug from protein order by slug")[0][0]
    return [("moonlight_search", {"q": "insulin"}), ("moonlight_get_disease", {"name_or_id": disease}),
            ("moonlight_get_medicine", {"name": medicine}), ("moonlight_get_protein", {"symbol": protein}),
            ("moonlight_list_corrections", {})]


def test_with_the_yamls_env_no_tool_is_switched_off_and_without_it_each_is(switch_site, built, monkeypatch):
    switch_site({})
    off = call(_all_five(built))
    assert [a.get("error") for a in off] == ["search_off", "switched_off", "switched_off", "switched_off", None]
    for switch in mcp_server.SWITCHES:  # each switch matters to some tool
        for other in mcp_server.SWITCHES:
            monkeypatch.setenv(other, "1")
        monkeypatch.delenv(switch)
        got = call(_all_five(built))
        assert any(a.get("error") in ("search_off", "switched_off") for a in got), switch
    for name, value in yaml_env().items():
        monkeypatch.setenv(name, value)
    on = call(_all_five(built))
    assert [a.get("error") for a in on] == [None] * 5


# ------------------------------------------------------------------ 2. paging

def largest_disease(site, built):
    """The disease of the cut with the most rows in its tabs."""
    best = None
    for (slug,) in rows_of(built, "pages", "select slug from page where slug is not null"):
        answer = site.get(f"/disease/{slug}.json").json()
        size = sum((tab or {}).get("rows_total") or 0 for tab in answer["tabs"].values())
        if best is None or size > best[0]:
            best = (size, slug)
    return best[1]


def follow(tool, argument, value, section, detail=""):
    """Every row of one tab, following next_cursor from the first answer to the last."""
    rows, answers, cursor = [], [], ""
    while True:
        answer = ask(tool, **{argument: value, "section": section, "detail": detail, "cursor": cursor,
                              "limit": ag3.ROUTE_ROWS})  # AG3e: the route's own 200, to compare with it
        assert "error" not in answer, answer
        assert answer["tokens"] <= data_json.TOKEN_CAP
        tab = answer["tabs"][section]
        assert tab["cursor"] == (cursor or "0")
        rows += tab["rows"]
        answers.append(answer)
        if tab["next_cursor"] is None:
            return rows, answers, tab["rows_total"]
        cursor = tab["next_cursor"]


def test_the_largest_disease_is_read_to_its_last_row_by_following_next_cursor(site, built):
    slug = largest_disease(site, built)
    # MCP2: with no section only the Approved list is there; each list is asked for by its section.
    first = {"tabs": {section: one("moonlight_get_disease", slug, section=section)["tabs"][section]
                      for section in ("approved", "in_trials", "new_clues")}}
    assert any(tab and tab["next_cursor"] for tab in first["tabs"].values()), slug  # it is cut
    for section, tab in first["tabs"].items():
        if tab is None:
            continue
        for detail in ("", "full"):
            rows, answers, total = follow("moonlight_get_disease", "name_or_id", slug, section, detail)
            assert len(rows) == total == tab["rows_total"], (section, detail)
            whole = [r["id"] for r in rows]
            assert len(set(map(json.dumps, rows))) == len(rows)  # no row twice
            # each answer is the route's own, for the same arguments
            cursor = ""
            for answer in answers:
                _status, want = route(site, f"/disease/{slug}.json?section={section}&detail={detail}&cursor={cursor}")
                assert ag3.same_as_route(answer, want)
                cursor = answer["tabs"][section]["next_cursor"]
            _status, last = route(site, f"/disease/{slug}.json?section={section}&detail={detail}"
                                        f"&cursor={total - 1}")
            assert last["tabs"][section]["rows"] == rows[-1:]  # the last row is reached
            assert whole[-1] == last["tabs"][section]["rows"][0]["id"]


def test_the_largest_disease_has_more_rows_than_one_answer_holds(site, built):
    slug = largest_disease(site, built)
    first = one("moonlight_get_disease", slug, section="in_trials")
    trials = first["tabs"]["in_trials"]
    assert len(trials["rows"]) < trials["rows_total"] and trials["next_cursor"] == str(len(trials["rows"]))


def test_medicine_and_protein_take_section_detail_and_cursor_as_their_routes(site, built):
    medicine = rows_of(built, "medicines", "select slug from medicine where page = 'full' order by slug")[0][0]
    protein = rows_of(built, "proteins", "select p.slug from protein p where exists (select 1 from protein_clue c "
                                         "where c.protein_id = p.id) order by p.slug")[0][0]
    for section in ("approved", "in_trials", "new_clues"):
        for detail in ("", "full"):
            got = ask("moonlight_get_medicine", name=medicine, section=section, detail=detail, cursor="0")
            _status, want = route(site, f"/medicine/{medicine}.json?section={section}&detail={detail}&cursor=0")
            assert ag3.same_as_route(got, want), (section, detail)
    for section in ("medicines", "diseases", "new_clues"):
        got = ask("moonlight_get_protein", symbol=protein, section=section, cursor="0")
        _status, want = route(site, f"/protein/{protein}.json?section={section}&detail=full&cursor=0")
        assert ag3.same_as_route(got, want), section  # a protein's rows always keep their direction (detail=full)


def test_a_bad_section_detail_or_cursor_answers_the_routes_words_and_how_to_fix(site, built):
    slug = rows_of(built, "pages", "select slug from page where slug is not null order by slug")[0][0]
    for arguments, words in (({"section": "nope"}, None), ({"detail": "short"}, data_json.BAD_DETAIL),
                             ({"cursor": "3"}, data_json.BAD_CURSOR),
                             ({"section": "approved", "cursor": "x"}, data_json.BAD_CURSOR)):
        got = ask("moonlight_get_disease", name_or_id=slug, **arguments)
        status, want = route(site, f"/disease/{slug}.json?" + "&".join(f"{k}={v}" for k, v in arguments.items()))
        assert status == 400
        ag3.assert_fixable(got)
        assert got["error"] == "bad_argument" and got["message"] == want["error"]
        if words:
            assert got["message"] == words
        assert "moonlight_get_disease" in got["how_to_fix"] and "next_cursor" in got["how_to_fix"]


# ------------------------------------------------------------------ 3. corrections: a cap and a cursor

def test_corrections_is_cut_at_the_token_cap_and_read_to_the_end_newest_first(site):
    every = corrections_page.rows()
    first = one("moonlight_list_corrections")
    assert first["rows_total"] == len(every)
    assert len(first["rows"]) < len(every)  # the whole list is over the cap (377 rows, about 38,000 tokens)
    rows, cursor, pages = [], "", 0
    while True:
        got = one("moonlight_list_corrections", cursor=cursor) if cursor else first
        raw = call([("moonlight_list_corrections", {"cursor": cursor} if cursor else {})], raw=True)[0]
        assert raw["tokens"] <= data_json.TOKEN_CAP
        assert raw["tokens"] == ag3.received_tokens(raw)  # its own count, itself included (MCPFIT1: as received)
        assert raw["token_method"] == data_json.TOKEN_METHOD
        assert got["cursor"] == (cursor or "0")
        rows += got["rows"]
        pages += 1
        if got["next_cursor"] is None:
            break
        cursor = got["next_cursor"]
    assert pages >= 2
    assert [(r["date"], r["medicine"], r["disease"], r["correction_id"]) for r in rows] == [
        (r.date, r.medicine, r.disease, r.correction_id) for r in every]  # newest first, as /corrections
    dates = [r["date"] for r in rows]
    assert dates == sorted(dates, reverse=True)


def test_corrections_cursor_keeps_the_filter_and_a_bad_cursor_says_how_to_fix(site):
    every = corrections_page.rows()
    medicine = every[0].medicine
    got = one("moonlight_list_corrections", medicine=medicine, cursor="0")
    assert got["rows"] and all(r["medicine"] == medicine for r in got["rows"])
    assert got["rows_total"] == sum(1 for r in every if r.medicine == medicine)
    for bad in ("x", "-1", "1.5"):
        got = one("moonlight_list_corrections", cursor=bad)
        ag3.assert_fixable(got)
        assert got["error"] == "bad_cursor" and "next_cursor" in got["how_to_fix"]
    past = one("moonlight_list_corrections", cursor=str(len(every) + 5))
    assert past["rows"] == [] and past["next_cursor"] is None


def test_search_says_its_tokens_and_token_method_and_stays_under_the_cap(site):
    for q in ("insulin", "arthritis", "disease", "zzqx"):
        raw = call([("moonlight_search", {"q": q})], raw=True)[0]
        assert raw["token_method"] == data_json.TOKEN_METHOD
        assert raw["tokens"] == ag3.received_tokens(raw) <= data_json.TOKEN_CAP  # MCPFIT1: as received


# ------------------------------------------------------------------ 4. old ids

def _old_ids_with_a_page():
    """Old ids of obsolete_ids.json whose page is in the small site (no successor of moved_addresses.json's
    retired ids has a page in it: those are checked below with a stand-in page)."""
    return [old for old, to in sorted(api._obsolete().items()) if api._pages.slug_of(to)][:3]


def test_an_old_id_goes_to_its_page_as_the_disease_address_does_and_says_where_from(site):
    assert _old_ids_with_a_page()
    for old in _old_ids_with_a_page():
        redirect = site.get(f"/disease/{old}")
        assert redirect.status_code in (301, 302)
        slug = redirect.headers["location"].split("/disease/", 1)[1].split("?")[0]
        _status, want = ag3.default_route(site, f"/disease/{slug}.json")
        for typed in (old, old.replace("_", ":")):
            got = one("moonlight_get_disease", typed, limit=ag3.ROUTE_ROWS)
            assert got["moved_from"] == old, typed
            assert list(got)[:2] == ["safety", "moved_from"]
            rest = ag3.plain({k: v for k, v in got.items() if k != "moved_from"})
            assert rest == ag3.plain(want)
            assert got["tokens"] == ag3.received_tokens(got) <= data_json.TOKEN_CAP  # MCPFIT1: as received


def test_a_retired_id_of_moved_addresses_is_followed_as_the_address_does(site, built, monkeypatch):
    ids, _slugs = api._moves()
    old, to = next((o, t) for o, t in sorted(ids.items()) if t)
    assert site.get(f"/disease/{old}").headers["location"] == "/diseases"  # its successor has no page here
    got = one("moonlight_get_disease", old)
    assert got["error"] == "moved_no_page" and got["moved_from"] == old
    slug = rows_of(built, "pages", "select slug from page where slug is not null order by slug")[0][0]
    real = api._pages.slug_of
    monkeypatch.setattr(api._pages, "slug_of", lambda i: slug if i == to else real(i))  # a cut that has it
    assert site.get(f"/disease/{old}").headers["location"] == f"/disease/{slug}"
    _status, want = ag3.default_route(site, f"/disease/{slug}.json")
    got = one("moonlight_get_disease", old, limit=ag3.ROUTE_ROWS)
    assert got["moved_from"] == old and got["id"] == want["id"]
    assert ag3.plain({k: v for k, v in got.items() if k != "moved_from"}) == ag3.plain(want)


def test_efo_0000384_is_followed_through_obsolete_ids(site):
    """EFO_0000384 (Crohn's disease) is in obsolete_ids.json, going to MONDO_0005011. That page is not in the
    small site, so here the answer says it moved and has no page; it never says no_match."""
    assert api._obsolete()["EFO_0000384"] == "MONDO_0005011"
    assert site.get("/disease/EFO_0000384").headers["location"] == "/diseases"  # as the address does here
    got = one("moonlight_get_disease", "EFO_0000384")
    ag3.assert_fixable(got)
    assert got["error"] == "moved_no_page" and got["moved_from"] == "EFO_0000384"
    assert "moonlight_search" in got["how_to_fix"]


def test_efo_0000384_answers_its_successors_page_when_the_cut_has_it(site, built, monkeypatch):
    """The same id on a cut that holds MONDO_0005011: stood in by a page of the small site."""
    slug = rows_of(built, "pages", "select slug from page where slug is not null order by slug")[0][0]
    pages = api._pages
    real = pages.slug_of
    monkeypatch.setattr(pages, "slug_of", lambda i: slug if i == "MONDO_0005011" else real(i))
    _status, want = route(site, f"/disease/{slug}.json")
    got = one("moonlight_get_disease", "EFO_0000384")
    assert got["moved_from"] == "EFO_0000384" and got["id"] == want["id"]


# ------------------------------------------------------------------ 5. search: /search's order, goes_to, tags

def page_order(site, q):
    """The rows of the /search page, in the order drawn, each group shown whole, with each row's tag."""
    first = site.get("/search", params={"q": q})
    if first.status_code != 200:
        return None
    order = []
    for part in first.text.split('<h2 class="os-group"')[1:]:
        key = re.match(r'(?: id="([a-z]+)")?>', part).group(1)
        text = site.get("/search", params={"q": q, "all": key}).text if key else first.text
        whole = [p for p in text.split('<h2 class="os-group"')[1:]
                 if re.match(r'(?: id="([a-z]+)")?>', p).group(1) == key][0]
        order += [(ag3.html.unescape(h), t) for h, t in
                  re.findall(r'<a class="os-row" href="([^"]+)".*?<span class="os-tag">([^<]+)</span>', whole)]
    return order


def _not_disease_entry():
    return next((e for e in api._one_search.entries if e.tag and not e.listed), None)


def test_search_keeps_the_search_pages_order_and_tags(site):
    queries = ["arthritis", "rheumatoid arthritis", "insulin", "PDE5A", "asthma", "diabetes", "zzqx", "disease",
               "cancer", "acid", "receptor", "syndrome", "kinase"]
    tagged = _not_disease_entry()
    if tagged is not None:
        queries.append(tagged.name)
    checked = 0
    for q in queries:
        got = one("moonlight_search", q)
        drawn = page_order(site, q)
        if drawn is None or got["more"]:  # opened by itself, or a group past SEARCH_ROWS (checked below)
            continue
        assert [(r["url"][len(data_json.SITE):], r["tag"]) for r in got["results"]] == drawn, q
        checked += 1
    assert checked >= 4
    got = one("moonlight_search", "acid")  # a group past SEARCH_ROWS: the first rows of it, in the page's order
    drawn = page_order(site, "acid")
    assert got["more"] and len(got["results"]) < len(drawn)
    mine = [(r["url"][len(data_json.SITE):], r["tag"]) for r in got["results"]]
    assert all(row in drawn for row in mine)
    assert [drawn.index(row) for row in mine] == sorted(drawn.index(row) for row in mine)


def test_search_follows_list1bs_diseases_first_rule(site, monkeypatch):
    """A lone process, trait or label matched whole comes after the diseases that hold the words, as on /search."""
    names = api._one_search
    found = None
    for entry in names.entries:
        if entry.tag and not entry.listed:
            found = names.search(entry.name)
            if found.diseases_first:
                q = entry.name
                break
    else:
        pytest.skip("no lone unlisted process, trait or label in the small site with a disease that holds its name")
    got = one("moonlight_search", q)
    sections = [hit.entry.href for _kind, hits in found.sections() for hit in hits[:mcp_server.SEARCH_ROWS]]
    assert [r["url"][len(data_json.SITE):] for r in got["results"]] == sections
    assert got["results"][0]["tag"] == "Disease" and not got["results"][0]["exact"]


def test_search_order_is_the_sections_order_even_when_diseases_come_first(site, monkeypatch):
    """Made by hand: a Found with diseases_first, through the tool, rows in sections() order."""
    names = api._one_search
    disease = next(e for e in names.entries if e.kind == "disease" and e.listed and not e.tag)
    label = one_search.Entry("disease", "XX_1", "a-label", "a label", listed=False, tag="Label")
    made = one_search.Found(exact=(one_search.Hit(label),), groups=((one_search.DISEASE, (one_search.Hit(disease),)),),
                            diseases_first=True)
    monkeypatch.setattr(type(names), "search", lambda self, text: made)
    got = one("moonlight_search", "a label")
    assert [(r["id"], r["tag"], r["exact"]) for r in got["results"]] == [(disease.id, "Disease", False),
                                                                          ("XX_1", "Label", True)]
    assert got["goes_to"] is None


def test_search_goes_to_is_the_search_json_answers(site, monkeypatch):
    monkeypatch.setenv(api.SEARCH_JSON_SETTING, "1")
    for q in ("rheumatoid arthritis", "insulin", "arthritis", "PDE5A"):
        got = one("moonlight_search", q)
        want = site.get("/search.json", params={"q": q}).json()
        assert got["goes_to"] == (data_json.SITE + want["goes_to"] if want["goes_to"] else None), q
        page = site.get("/search", params={"q": q})
        if page.status_code == 303:
            assert got["goes_to"] == data_json.SITE + page.headers["location"]


def test_the_todo_ag2_notes_are_gone():
    text = pathlib.Path(mcp_server.__file__).read_text(encoding="utf-8")
    assert "TODO(AG2)" not in text
    assert "TODO(AG2)" not in (ROOT / "tests" / "test_mcp_server_ag3.py").read_text(encoding="utf-8")


# ------------------------------------------------------------------ 6. descriptions

def test_the_get_descriptions_name_the_rows_section_detail_and_cursor():
    # Ticket MCP5-A. Row shape and the section/detail/cursor words live in the output schema field
    # descriptions. The search order and next_cursor stay in the short descriptions.
    for name in GETS:
        said = mcp_server.definition_text(name)
        assert "rows of each list" in said, name
        for argument in ("section", "detail", "cursor", "next_cursor"):
            assert re.search(rf"\b{argument}\b", said), (name, argument)
    assert "best first" not in mcp_server.description("moonlight_search")
    assert "in the order Moonlight's search page shows them" in mcp_server.description("moonlight_search")
    assert "next_cursor" in mcp_server.description("moonlight_list_corrections")


def test_every_new_field_named_is_in_a_real_answer(site):
    """AG3's fields test covers "fields"; the moved disease's field is named under "fields_moved"."""
    got = one("moonlight_get_disease", _old_ids_with_a_page()[0])
    for phrase, path in SAID["moonlight_get_disease"]["fields_moved"].items():
        # Ticket MCP5-A. moved_from is named on the output schema, and still present in the answer.
        assert phrase in mcp_server.definition_text("moonlight_get_disease")
        at(got, path)


def test_the_new_words_are_unsigned():
    assert WORDS["signed"] is False and "AG3b" in WORDS["_about"] and "UNSIGNED" in WORDS["_about"]
    for key in ("section", "detail", "cursor"):
        assert WORDS["arguments"][key]
    for key in ("bad_argument", "bad_cursor", "moved_no_page"):
        assert WORDS["errors"][key]["message"] and WORDS["errors"][key]["how_to_fix"]


# ------------------------------------------------------------------ every tool, over HTTP, through the front door

def test_every_tool_over_streamable_http_through_the_front_door_with_the_yamls_env(switch_site, built, monkeypatch):
    client = switch_site(yaml_env())
    for switch in mcp_server.SWITCHES:
        assert ag3.os.environ[switch] == "1"

    @contextlib.asynccontextmanager
    async def already_opened():  # the small site is in place: do not open the real files
        mcp_server.refresh()
        yield

    monkeypatch.setattr(mcp_server, "opened", already_opened)
    mcp_service.forget_clients()
    door = mcp_service.McpService(mcp_server.http_app(ag3.os.environ[mcp_service.INNER_HOST_SETTING]))
    start = {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}}
    slug = largest_disease(client, built)
    calls = _all_five(built) + [
        ("moonlight_get_disease", {"name_or_id": slug, "section": "in_trials", "cursor": "0"}),
        ("moonlight_list_corrections", {"cursor": "0"})]
    with TestClient(door, base_url=f"https://{mcp_service.PUBLIC_HOST}") as http:
        ag3.rpc(http, "initialize", start)
        listed = [t["name"] for t in ag3.rpc(http, "tools/list", {}, 2)["tools"]]
        assert listed == list(mcp_service.TOOLS) + ["moonlight_get_status"]
        got = []
        for number, (name, arguments) in enumerate(calls, 3):
            result = ag3.rpc(http, "tools/call", {"name": name, "arguments": arguments}, number)
            assert not result.get("isError"), (name, result)
            got.append(result["structuredContent"])
    assert {name for name, _a in calls} == set(mcp_service.TOOLS)
    for (name, arguments), answer in zip(calls, got):
        assert answer["safety"] == ag3.SAFETY and answer["schema"] == "1", name
        assert "error" not in answer, (name, answer)
        assert answer["tokens"] <= data_json.TOKEN_CAP, name
    assert call(calls) == [ag3.unversioned(a) for a in got]  # the same answers as in process
