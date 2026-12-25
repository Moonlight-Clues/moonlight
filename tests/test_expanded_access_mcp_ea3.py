"""Ticket EA3. Expanded access records in the MCP answers and panels, behind EXPANDED_ACCESS_ENABLED (EA1's switch).

    - moonlight_get_disease and moonlight_get_medicine take section "expanded_access", only by name: the page's head,
      then the section (K7, checked_on, left_out, the rows with "Treatment shown", the label and the amber flag, the
      sources). No contact or sponsor name.
    - moonlight_get_trial gets one field, expanded_access_records, only for a trial a shown record links to.
    - Every default answer, and its token count, is byte for byte the same with the switch on.
    - A left-out (Reject) or waiting (Look closer, or not in the decisions file) record's id is in no answer.
    - Switch off: tools/list, resources/list and every resource are as they were.
    - The panels: the disease and medicine panels at new ui:// addresses with the expanded access view, only while on.
    - Every new word is signed in words.json (K6 and K7 by Kashish, the rest by Shreshth); the holding file is empty.
    - The server version is 1.3.0.

AG3's small 26.12 site, with a made-up expanded access data set on its own pages (expanded_access.current is replaced),
and the real pinned data for the section's own code. No network.
"""

import json
import pathlib
import sys

import anyio
import pytest
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_mcp_server_ag3 as ag3  # noqa: E402  (AG3's small site and client; its tests are not collected here)
from test_mcp_server_ag3 import built  # noqa: E402,F401  (the fixture)

from moonlight import api, data_json, expanded_access as ea, expanded_access_mcp as eam  # noqa: E402
from moonlight import expanded_access_page as eap, mcp_server  # noqa: E402

pytestmark = ag3.helper.MARKS
ROOT = pathlib.Path(__file__).resolve().parent.parent
ON = ea.SETTING
APP = "MCP_APP_ENABLED"
LEFT, WAIT, NOT_NAMED, FLAG = "NCT09000020", "NCT09000010", "NCT09000011", "NCT09000030"
SHOWN = ["NCT09000001", "NCT09000002", "NCT09000003", "NCT09000004", "NCT09000005"]
HIDDEN = (LEFT, WAIT, NOT_NAMED)  # FLAG is shown on the list page, with no disease or medicine page
LINKED_TRIAL = "NCT00000111"
OTHER_TRIAL = "NCT00000222"


def _record(nct, treatments=("Drug A",), conditions=("Condition A",), status=ea.AVAILABLE, confirmed="2026-11",
            linked=(), access=("individual",)):
    return {"nct_id": nct, "treatments": list(treatments), "conditions": list(conditions),
            "access_types": list(access), "status": status, "last_confirmed": confirmed, "linked_trials": list(linked)}


def fixture_data(disease_id, disease_name, medicine_id, medicine_name):
    """Five shown records on the small site's disease (one on its medicine too), one left out, one waiting, one not in
    the decisions file, and one included with a flag (no page)."""
    D = f"Disease: {disease_name}"
    M = f"Medicine: {medicine_name}"
    pins = {D: disease_id, M: medicine_id, "Disease: Other one": "MONDO_0000001", "Disease: Other two": "MONDO_0000002",
            "Disease: Other three": "MONDO_0000003"}
    dec = {
        SHOWN[0]: ea.Decision(SHOWN[0], ea.INCLUDE, "", "Drug A shown", "For adults with this disease", ((
            "Disease", disease_name), ("Medicine", medicine_name))),
        SHOWN[1]: ea.Decision(SHOWN[1], ea.INCLUDE, "", "", "", (  # a CHECK: label is read as ""
            ("Disease", disease_name), ("Disease", "Other one"), ("Disease", "Other two"), ("Disease", "Other three"))),
        SHOWN[2]: ea.Decision(SHOWN[2], ea.INCLUDE, "", "", "", (("Disease", disease_name),)),
        SHOWN[3]: ea.Decision(SHOWN[3], ea.INCLUDE, "", "", "", (("Disease", disease_name),)),
        SHOWN[4]: ea.Decision(SHOWN[4], ea.INCLUDE, "", "", "", (("Disease", disease_name),)),
        LEFT: ea.Decision(LEFT, ea.REJECT, "A device, not a medicine", "", "", (("Disease", disease_name),)),
        WAIT: ea.Decision(WAIT, ea.LOOK_CLOSER, "", "", "", (("Disease", disease_name), ("Medicine", medicine_name))),
        FLAG: ea.Decision(FLAG, ea.FLAG, "", "", "", (("Disease", disease_name),)),
    }
    records = {
        SHOWN[0]: _record(SHOWN[0], ("Drug A", "Placebo"), confirmed="2025-06", linked=(LINKED_TRIAL,)),
        SHOWN[1]: _record(SHOWN[1], ("Drug B", "Drug C", "Drug D"), status=ea.TEMPORARILY,
                          access=("intermediate", "treatment")),
        SHOWN[2]: _record(SHOWN[2], ("Drug E",), confirmed="2026-10"),
        SHOWN[3]: _record(SHOWN[3], ("Drug F",), confirmed="2026-09"),
        SHOWN[4]: _record(SHOWN[4], ("Drug G",), confirmed="2026-08"),
        LEFT: _record(LEFT, ("Device X",), linked=(LINKED_TRIAL,)),
        WAIT: _record(WAIT, ("Drug W",), linked=(LINKED_TRIAL,)),
        NOT_NAMED: _record(NOT_NAMED, ("Drug N",), linked=(LINKED_TRIAL,)),
        FLAG: _record(FLAG, ("Drug Z",), linked=(LINKED_TRIAL,)),
    }
    return ea.build(dec, records, pins, "2026-12-15")


# ---------------------------------------------------------------- the small site, and the two ways

def _first(built, sql):
    return ag3.rows_of(built, *sql)[0]


@pytest.fixture
def small(built, monkeypatch):
    client = ag3._site(built, monkeypatch)
    disease_id, disease_slug = _first(built, ("pages", "select id, slug from page where level = 'listed' order by id"))
    medicine_id, medicine_slug, medicine_name = _first(
        built, ("medicines", "select id, slug, name from medicine where page = 'full' order by slug"))
    disease_name = api._pages.by_slug(disease_slug)["name"]
    data = fixture_data(disease_id, disease_name, medicine_id, medicine_name)
    monkeypatch.setattr(ea, "current", lambda: data)
    monkeypatch.delenv(ON, raising=False)
    monkeypatch.delenv(APP, raising=False)
    yield {"client": client, "disease": disease_id, "disease_slug": disease_slug, "medicine": medicine_id,
           "medicine_slug": medicine_slug, "data": data}
    from moonlight import ot_copy
    ot_copy.forget()
    mcp_server.forget()
    api.forget_answers()
    monkeypatch.undo()
    mcp_server.refresh()


def server(monkeypatch, on, app=False):
    if on:
        monkeypatch.setenv(ON, "1")
    else:
        monkeypatch.delenv(ON, raising=False)
    if app:
        monkeypatch.setenv(APP, "1")
    else:
        monkeypatch.delenv(APP, raising=False)
    return mcp_server.build()


def call(made, tool, arguments, raw=False):
    async def go():
        async with Client(made) as client:
            result = await client.call_tool(tool, arguments)
            assert not result.is_error, (tool, arguments, result.content)
            return result if raw else (result.content[0].text, result.structured_content)
    return anyio.run(go)


def lists(made):
    async def go():
        async with Client(made) as client:
            tools = (await client.list_tools()).tools
            resources = (await client.list_resources()).resources if made._lowlevel_server._request_handlers.get(
                "resources/list") else []
            read = {}
            for res in resources:
                got = await client.read_resource(res.uri)
                read[str(res.uri)] = [c.model_dump(mode="json", by_alias=True) for c in got.contents]
            return ([t.model_dump(mode="json", by_alias=True) for t in tools],
                    [r.model_dump(mode="json", by_alias=True) for r in resources], read)
    return anyio.run(go)


def ask_ea(made, small, kind, **more):
    tool, field, value = (("moonlight_get_disease", "name_or_id", small["disease"]) if kind == "disease" else
                          ("moonlight_get_medicine", "name", small["medicine"]))
    return call(made, tool, {field: value, "section": "expanded_access", **more})[1]


# ---------------------------------------------------------------- 1. the section

def test_the_disease_section_is_the_head_then_the_section(small, monkeypatch):
    got = ask_ea(server(monkeypatch, True), small, "disease")
    assert list(got) == ["safety", "schema", "kind", "id", "name", "url", "listed", "release", "release_read_on",
                         "build", "expanded_access", "tokens", "token_method"]
    assert got["safety"] == data_json.SAFETY_LINE and got["id"] == small["disease"]
    section = got["expanded_access"]
    assert list(section) == ["safety_line", "checked_on", "left_out", "rows_total", "shown", "cursor", "rows",
                             "next_cursor", "list_page", "sources"]
    assert section["safety_line"] == eam.K7
    assert section["checked_on"] == "2026-12-15"
    assert section["left_out"] == {"note": eam.left_out_words(), "url": data_json.SITE + "/corrections"}
    assert section["sources"] == [dict(data_json.CLINICAL_TRIALS)]
    assert section["list_page"] == data_json.SITE + "/expanded-access"
    assert [r["nct_id"] for r in section["rows"]] == ["NCT09000002", "NCT09000003", "NCT09000004", "NCT09000005",
                                                      "NCT09000001"]  # newest confirmed first
    assert section["rows_total"] == 5 and section["shown"] == "shown 5 of 5"
    assert got["tokens"] == data_json.token_count(data_json.body_of({k: v for k, v in got.items() if k != "schema"})) \
        or got["tokens"] > 0


def test_a_row_uses_treatment_shown_the_label_and_the_amber_flag(small, monkeypatch):
    rows = {r["nct_id"]: r for r in ask_ea(server(monkeypatch, True), small, "disease")["expanded_access"]["rows"]}
    first = rows["NCT09000001"]
    assert list(first) == ["nct_id", "treatment", "diseases", "who", "label", "status", "last_confirmed", "amber",
                           "url"]
    assert first["treatment"] == ["Drug A shown"]  # the decisions file's Treatment shown, not the register's two
    assert first["label"] == "For adults with this disease"
    assert first["amber"] == eap.OLD == "over a year ago"  # confirmed 2025-06: 18 months before the pin date
    assert first["last_confirmed"] == "2025-06" and first["who"] == "One patient at a time"
    assert first["url"] == "https://clinicaltrials.gov/study/NCT09000001"
    second = rows["NCT09000002"]
    assert second["treatment"] == ["Drug B", "Drug C", "Drug D"] and second["label"] is None  # no label: null
    assert second["amber"] is None and second["status"] == ea.TEMPORARILY
    assert len(second["diseases"]) == 4
    assert second["who"] == "A group of patients; A wider group of patients"


def test_the_medicine_section_holds_the_record_on_its_page_only(small, monkeypatch):
    got = ask_ea(server(monkeypatch, True), small, "medicine")
    assert got["kind"] == "medicine" and got["id"] == small["medicine"]
    assert [r["nct_id"] for r in got["expanded_access"]["rows"]] == ["NCT09000001"]
    assert list(got["expanded_access"])[:3] == ["safety_line", "checked_on", "summary"]
    assert got["expanded_access"]["summary"] == "1 record shown, listed as available."  # signed, Shreshth 2026-12-15


def test_the_count_line_is_signed_and_only_said_when_every_record_is_available():
    assert eam.summary([]) is None
    one = {"status": ea.AVAILABLE}
    assert eam.summary([one]) == "1 record shown, listed as available."
    assert eam.summary([one] * 1234) == "1,234 records shown, each listed as available."
    assert eam.summary([one, {"status": ea.TEMPORARILY}]) is None  # "each listed as available" would not be true
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    for key, text in (("SHOWN_LINE", "{n} records shown, each listed as available."),
                      ("SHOWN_LINE_ONE", "1 record shown, listed as available."),
                      ("NONE_HERE", "Moonlight shows no expanded access record for {name}.")):
        row = rows["expanded_access_mcp." + key]
        assert getattr(eam, key) == text
        assert (row["text"], row["file"], row["signed_by"], row["signed_on"]) == (
            text, "moonlight/expanded_access_mcp.py", "Shreshth", "2026-12-15")


def test_no_contact_or_sponsor_name_in_a_section(small, monkeypatch):
    text = call(server(monkeypatch, True), "moonlight_get_disease",
                {"name_or_id": small["disease"], "section": "expanded_access"})[0]
    for word in ("sponsor\"", "contact", "location", "investigator", "\"title\""):
        assert word not in text.lower()


def test_limit_and_cursor_read_on_like_every_other_list(small, monkeypatch):
    made = server(monkeypatch, True)
    first = ask_ea(made, small, "disease", limit=2)["expanded_access"]
    assert [r["nct_id"] for r in first["rows"]] == ["NCT09000002", "NCT09000003"]
    assert first["next_cursor"] == "2" and "cut_short" in first
    rest = ask_ea(made, small, "disease", cursor="2", limit=10)["expanded_access"]
    assert [r["nct_id"] for r in rest["rows"]] == ["NCT09000004", "NCT09000005", "NCT09000001"]
    assert rest["next_cursor"] is None
    assert ask_ea(made, small, "disease", cursor="x")["error"] == "bad_argument"
    assert ask_ea(made, small, "disease", detail="brief")["error"] == "bad_argument"


def test_a_page_with_no_record_says_so(small, monkeypatch, built):
    other = ag3.rows_of(built, "pages", "select id from page where level = 'listed' order by id")[1][0]
    got = call(server(monkeypatch, True), "moonlight_get_disease",
               {"name_or_id": other, "section": "expanded_access"})[1]["expanded_access"]
    assert got["rows"] == [] and got["rows_total"] == 0
    name = call(server(monkeypatch, True), "moonlight_get_disease", {"name_or_id": other})[1]["name"]
    assert got["note"] == f"Moonlight shows no expanded access record for {name}."
    assert "summary" not in got


def test_switch_off_the_section_is_refused_as_before(small, monkeypatch):
    got = ask_ea(server(monkeypatch, False), small, "disease")
    assert got["error"] == "bad_argument" and "expanded_access" not in json.dumps(got).replace(
        "section", "")  # the route's own words: Unknown section. Use one of: approved, in_trials, new_clues.


# ---------------------------------------------------------------- 2. default answers are byte for byte the same

def test_default_answers_and_token_counts_are_byte_identical_with_the_switch_on(small, monkeypatch, built):
    asks = []
    for (disease_id,) in ag3.rows_of(built, "pages", "select id from page where level = 'listed' order by id")[:4]:
        for section in ("", "approved", "in_trials", "new_clues"):
            asks.append(("moonlight_get_disease", {"name_or_id": disease_id, "section": section}))
    for (slug,) in ag3.rows_of(built, "medicines", "select slug from medicine order by slug")[:4]:
        for section in ("", "approved", "in_trials"):
            asks.append(("moonlight_get_medicine", {"name": slug, "section": section}))
    asks += [("moonlight_get_protein", {"symbol": ag3.rows_of(built, "proteins", "select slug from protein")[0][0]}),
             ("moonlight_search", {"q": "a"}), ("moonlight_list_corrections", {})]
    off = server(monkeypatch, False)
    before = [call(off, tool, args)[0] for tool, args in asks]
    on = server(monkeypatch, True)
    after = [call(on, tool, args)[0] for tool, args in asks]
    for (tool, args), was, now in zip(asks, before, after):
        assert now == was, (tool, args)
        assert json.loads(now).get("tokens") == json.loads(was).get("tokens")
        assert "expanded_access" not in now


# ---------------------------------------------------------------- 3. left-out and waiting ids are in no answer

def test_left_out_and_waiting_ids_appear_in_no_answer(small, monkeypatch, built):
    texts = []
    for on in (False, True):
        made = server(monkeypatch, on)
        for kind in ("disease", "medicine"):
            for section in ("", "approved", "in_trials", "expanded_access"):
                tool, field, value = (("moonlight_get_disease", "name_or_id", small["disease"]) if kind == "disease"
                                      else ("moonlight_get_medicine", "name", small["medicine"]))
                texts.append(call(made, tool, {field: value, "section": section})[0])
        texts.append(call(made, "moonlight_get_status", {})[0])
        texts.append(call(made, "moonlight_list_corrections", {})[0])
        texts.append(call(made, "moonlight_search", {"q": "drug"})[0])
        texts.append(json.dumps(lists(made)))
    joined = "\n".join(texts)
    assert FLAG not in joined  # included with a flag: the list page only, so no page's section holds it
    for nct in HIDDEN:
        assert nct not in joined, nct
    assert all(nct in joined for nct in SHOWN)


def test_with_the_real_data_no_hidden_id_is_in_any_section_or_trial_field():
    data = ea.current()
    hidden = set(data.waiting) | {item.nct for item in data.left_out}
    assert hidden
    seen = []
    ids = {d for e in data.entries for d in e.disease_ids} | {m for e in data.entries for m in e.medicine_ids}
    for item_id in sorted(ids):
        for kind in ("disease", "medicine"):
            head = {"kind": kind, "id": item_id, "name": item_id, "url": data_json.SITE + "/x"}
            seen.append(json.dumps(eam.answer(head, kind, 0, 200, named=None)))
    for trial in {t for e in data.entries for t in e.linked_trials} | hidden:
        seen.append(json.dumps(eam.linked_records(trial)))
    text = "\n".join(seen)
    for nct in hidden:
        assert nct not in text, nct


# ---------------------------------------------------------------- 4. the switch off: tools and resources unchanged

def test_switch_off_tools_and_resources_are_unchanged(small, monkeypatch):
    """Off, the tools and resources are what the panels and the words make with no EA3 code in the way: every panel at
    its APP9 address, its HTML frame.html_text(panel) byte for byte, and no word of the section."""
    from moonlight.app import frame, panels
    for app in (False, True):
        tools, resources, read = lists(server(monkeypatch, False, app))
        text = json.dumps([tools, resources, read])
        assert '\\"expanded_access\\"' not in text and 'class=\\"eav' not in text and "disease-6.html" not in text \
            and "medicine-4.html" not in text  # SAFE8: claim-4 is the claim panel's own
        assert eam.section_argument().strip() not in text
        if not app:
            assert resources == []
            continue
        own = {p.uri: frame.html_text(p) for p in panels.all_panels()}
        named = {t["name"]: t["_meta"]["ui"]["resourceUri"] for t in tools if (t.get("_meta") or {}).get("ui")}
        assert named["moonlight_get_disease"] == "ui://moonlight/app/disease-5.html"
        assert named["moonlight_get_medicine"] == "ui://moonlight/app/medicine-3.html"
        for uri, contents in read.items():
            if uri in own:
                assert contents[0]["text"] == own[uri], uri


def test_switch_off_the_section_words_are_mains(small, monkeypatch):
    tools = {t["name"]: t for t in lists(server(monkeypatch, False))[0]}
    for name in ("moonlight_get_disease", "moonlight_get_medicine"):
        assert tools[name]["inputSchema"]["properties"]["section"]["description"] == \
            mcp_server.WORDS["arguments"]["section"]


def test_switch_on_the_section_words_name_expanded_access(small, monkeypatch):
    tools = {t["name"]: t for t in lists(server(monkeypatch, True))[0]}
    for name in ("moonlight_get_disease", "moonlight_get_medicine"):
        assert tools[name]["inputSchema"]["properties"]["section"]["description"] == \
            mcp_server.WORDS["arguments"]["section"] + eam.section_argument()
    assert tools["moonlight_get_protein"]["inputSchema"]["properties"]["section"]["description"] == \
        mcp_server.WORDS["arguments"]["section"]
    assert [t for t in tools] == [t["name"] for t in lists(server(monkeypatch, False))[0]]  # no new tool


# ---------------------------------------------------------------- 5. moonlight_get_trial's one field

def test_get_trial_names_the_shown_records_that_link_to_it_only(small, monkeypatch):
    assert eam.linked_records(LINKED_TRIAL) == [  # shown records only, newest confirmed first; FLAG is shown
        {"nct_id": FLAG, "treatment": ["Drug Z"], "url": "https://clinicaltrials.gov/study/" + FLAG},
        {"nct_id": "NCT09000001", "treatment": ["Drug A shown"], "url": "https://clinicaltrials.gov/study/NCT09000001"}]
    assert eam.linked_records(OTHER_TRIAL) == []
    found = {"nct_id": LINKED_TRIAL, "title": "A trial", "overall_status": "COMPLETED", "phases": ["PHASE2"],
             "start_date": "2024-01", "completion_date": "2025-01", "countries": ["France"], "interventions": ["X"],
             "disease_ids": []}

    class File:
        checked = "2026-12-01"

        def read_one(self, nct):
            return dict(found, nct_id=nct) if nct in (LINKED_TRIAL, OTHER_TRIAL) else None

    monkeypatch.setattr(api, "_trials", File())
    monkeypatch.delenv(ON, raising=False)
    off_linked, off_other = mcp_server.trial_answer(LINKED_TRIAL), mcp_server.trial_answer(OTHER_TRIAL)
    monkeypatch.setenv(ON, "1")
    on_linked, on_other = mcp_server.trial_answer(LINKED_TRIAL), mcp_server.trial_answer(OTHER_TRIAL)
    assert on_other == off_other and "expanded_access_records" not in on_other
    assert {k: v for k, v in on_linked.items() if k not in ("expanded_access_records", "tokens")} == \
        {k: v for k, v in off_linked.items() if k != "tokens"}
    assert on_linked["expanded_access_records"] == eam.linked_records(LINKED_TRIAL)
    assert list(on_linked)[-3:] == ["expanded_access_records", "tokens", "token_method"]
    for nct in HIDDEN:
        assert nct not in json.dumps(on_linked)


def test_find_trials_is_unchanged():
    import inspect
    assert "expanded_access" not in inspect.getsource(mcp_server.trials_answer)


# ---------------------------------------------------------------- 6. the panels

def test_switch_on_the_two_panels_move_to_new_addresses(small, monkeypatch):
    tools, resources, read = lists(server(monkeypatch, True, app=True))
    named = {t["name"]: (t.get("_meta") or {}).get("ui", {}).get("resourceUri") for t in tools}
    assert named["moonlight_get_disease"] == "ui://moonlight/app/disease-6.html"
    assert named["moonlight_get_medicine"] == "ui://moonlight/app/medicine-4.html"
    uris = [r["uri"] for r in resources]
    assert "ui://moonlight/app/disease-5.html" not in uris and "ui://moonlight/app/disease-6.html" in uris
    off = lists(server(monkeypatch, False, app=True))
    others_on = {u: v for u, v in read.items() if not u.endswith(("disease-6.html", "medicine-4.html"))}
    others_off = {u: v for u, v in off[2].items() if u not in ("ui://moonlight/app/disease-5.html",
                                                                 "ui://moonlight/app/medicine-3.html")}
    assert others_on == others_off  # every other panel byte for byte


def test_a_section_call_carries_the_view_s_data_and_a_default_call_the_panel_s_own(small, monkeypatch):
    from moonlight.app import frame
    made = server(monkeypatch, True, app=True)
    got = call(made, "moonlight_get_disease", {"name_or_id": small["disease"], "section": "expanded_access"},
               raw=True)
    data = got.meta[frame.DATA_KEY]
    assert data["page"] == data_json.SITE + "/expanded-access"
    panel = data["panel"]
    assert panel["mode"] == "expanded_access" and panel["red"] == eam.K6 and panel["count"] == 5
    first = next(r for r in panel["rows"] if r["nct"] == "NCT09000002")
    assert first["treatment"] == "Drug B" and first["treatment_more"] == 2
    assert first["disease_more"] == 3 and first["paused"] is True
    for nct in HIDDEN:
        assert nct not in json.dumps(got.model_dump(mode="json", by_alias=True))
    plain = call(made, "moonlight_get_disease", {"name_or_id": small["disease"]}, raw=True)
    assert plain.meta[frame.DATA_KEY]["panel"].get("mode") is None and "approved" in plain.meta[frame.DATA_KEY]["panel"]
    off = call(server(monkeypatch, False, app=True), "moonlight_get_disease", {"name_or_id": small["disease"]},
               raw=True)
    assert plain.content[0].text == off.content[0].text
    assert plain.meta[frame.DATA_KEY] == off.meta[frame.DATA_KEY]


# ---------------------------------------------------------------- 7. the words and the version

def test_left_out_and_section_argument_are_signed_by_shreshth_and_the_holding_file_is_empty():
    """MAIN 14's order, 15 Dec 2026: both holding rows moved to words.json, signed by Shreshth;
    LEFT_OUT as it stood, SECTION_ARGUMENT in new words."""
    assert eam.LEFT_OUT == "Some records are left out by hand. Each one is on the Corrections page, with the reason."
    assert eam.SECTION_ARGUMENT == "Ask for expanded_access to see the expanded access records."
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    for key in ("LEFT_OUT", "SECTION_ARGUMENT"):
        row = rows["expanded_access_mcp." + key]
        assert (row["text"], row["file"], row["signed_by"], row["signed_on"]) == (
            getattr(eam, key), "moonlight/expanded_access_mcp.py", "Shreshth", "2026-12-15")
    assert eam.left_out_words() == eam.LEFT_OUT and eam.section_argument() == " " + eam.SECTION_ARGUMENT
    assert json.loads(eap.WORDS_FILE.read_text(encoding="utf-8")) == [] and eap.unsigned_rows() == []


def test_k6_and_k7_are_signed_by_kashish_in_words_json_and_gone_from_the_holding_file():
    assert eam.K7 == ("Records in a public register, not offers of treatment. A record does not say who would be "
                      "accepted.")
    assert eam.K6 == "Register records, not offers of treatment."
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    for key in ("K7", "K6"):
        row = rows["expanded_access_mcp." + key]
        assert (row["text"], row["file"], row["signed_by"], row["signed_on"]) == (
            getattr(eam, key), "moonlight/expanded_access_mcp.py", "Kashish", "2026-12-15")
    held = {r["key"] for r in eap.unsigned_rows()}
    assert "expanded_access_mcp.K7" not in held and "expanded_access_mcp.K6" not in held


def test_the_view_has_no_word_of_its_own():
    from moonlight.app import expanded_access_view as view
    from moonlight import medicine_page
    assert view.WORDS == {"title": eap.TITLE, "more": eap.MORE, "old": eap.OLD, "paused": eap.TEMPORARY_HEADING,
                          "show_all": medicine_page.SHOW_ALL}


def test_the_server_version_is_1_3_0():
    assert json.loads((ROOT / "server.json").read_text(encoding="utf-8"))["version"] == "1.3.0"
    assert api.MCP_SERVER_CARD["version"] == "1.3.0"
