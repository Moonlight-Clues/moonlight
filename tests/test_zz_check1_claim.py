"""Ticket CHECK1. moonlight_check_claim: where one medicine and disease pair stands on Moonlight's own pages.

The standing always equals what moonlight_get_disease shows: 50 pairs across every standing are checked against
moonlight_get_disease's own answer, read whole (every list, detail "full", every page of rows), through the
same in-process MCP client. With MCP_CLAIM_CHECK_ENABLED off, tools/list and every answer are main's. The
answer never says the words the ticket bans. No network: the small site of MED3, PP-2 and DATA1
(tests/med3/helper.py); New clues are read from the pinned copy as the pages' own build reads them
(build_pages.answer_from_copy), every other outside request is refused.
"""

import json
import pathlib
import re
import sys

import anyio
import pytest
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)
import test_mcp_server_ag3 as ag3  # noqa: E402  (its small site and its refusals)
from moonlight import api, claim_check, data_json, engine, fetch, mcp_server  # noqa: E402

pytestmark = helper.MARKS
built = ag3.built

TOOL = "moonlight_check_claim"
SETTING = "MCP_CLAIM_CHECK_ENABLED"
NEEDS = ("DATA_JSON_ENABLED", "MEDICINE_PAGES_ENABLED", "ONE_SEARCH_ENABLED")
SAFETY_DESC = "For research and learning, not medical advice."
CLUES_IN_DESC = ("New clues are unranked research leads, never treatments; "
                 "a trial is not a sign a medicine works.")
STANDINGS = ("approved", "approved_narrower", "approved_wider_group", "no_regulator_record",
             "looks_like_a_mistake", "in_trials", "new_clue", "left_out", "not_on_page")
# How many of the 50 pairs each standing gets (left_out: the small site's one left-out pair).
WANTED = {"approved": 8, "approved_narrower": 5, "approved_wider_group": 6, "no_regulator_record": 6,
          "looks_like_a_mistake": 6, "in_trials": 8, "new_clue": 7, "left_out": 1, "not_on_page": 3}
APPROVED_BOX = {"main": "approved", "narrower": "approved_narrower", "wider_group": "approved_wider_group",
                "no_regulator_record": "no_regulator_record", "looks_like_a_mistake": "looks_like_a_mistake"}
BANNED = re.compile(r"(?i)\b(verified|safe|correct|confirmed true|recommended|free|only|broadest)\b")
# Fields that carry names, ids and links as their sources give them: not Moonlight's own sentences.
NAMED = {"name", "id", "url", "links", "link", "page", "nct_id", "matches", "list", "box", "value"}
FULL = 200


def on(monkeypatch):
    monkeypatch.setenv(SETTING, "1")
    mcp_server.server = mcp_server.build()


@pytest.fixture
def site(built, monkeypatch):
    """ag3's site, with New clues read from the pinned copy (as AG1's tests read them)."""
    ag3._site(built, monkeypatch)
    monkeypatch.setattr(fetch, "_post_json", ag3.P4.answer_from_copy)
    kept = mcp_server.server
    yield
    mcp_server.server = kept
    ag3.ot_copy.forget()
    mcp_server.forget()
    api.forget_answers()
    monkeypatch.undo()
    mcp_server.refresh()


def listed(server):
    async def go():
        async with Client(server) as client:
            return (await client.list_tools()).tools
    return anyio.run(go)


def call(calls):
    """Run (tool, arguments) calls through one in-process client; their structured results, in order."""
    async def go():
        out = []
        async with Client(mcp_server.server) as client:
            for name, arguments in calls:
                result = await client.call_tool(name, arguments)
                assert not result.is_error, (name, arguments, result.content)
                assert json.loads(result.content[0].text) == result.structured_content
                out.append(result.structured_content)
        return out
    return anyio.run(go)


def whole_list(disease_id, section):
    """Every row of one list of moonlight_get_disease's answer, detail "full", following next_cursor."""
    rows, cursor = [], ""
    while True:
        got = call([("moonlight_get_disease", {"name_or_id": disease_id, "section": section, "detail": "full",
                                               "cursor": cursor, "limit": FULL})])[0]
        tab = got["tabs"].get(section)
        if tab is None:
            return None
        rows += tab["rows"]
        cursor = tab.get("next_cursor")
        if not cursor:
            return rows
        cursor = str(cursor)


def shown_standing(disease_id, ids):
    """The standing the disease page shows for these medicine ids, read from moonlight_get_disease alone."""
    for one in whole_list(disease_id, "approved") or []:
        if one["id"] in ids:
            return APPROVED_BOX[one["box"]], one
    for one in whole_list(disease_id, "in_trials") or []:
        if one["id"] in ids:
            return "in_trials", one
    clues = whole_list(disease_id, "new_clues")
    for one in clues or []:
        if one["id"] in ids:
            return "new_clue", one
    if ids & engine.pushes_wrong_way(disease_id):
        return "left_out", None
    return ("not_on_page" if clues is not None else None), None


def fifty_pairs():
    """50 (medicine id, disease id) pairs across every standing, picked from the built page answers, spread
    over the diseases (one pair of a standing from each page in turn). Medicines with a medicine page, but for
    left_out: the small site's one left-out medicine has no page, so it is asked by its ChEMBL id."""
    pages, medicines = api._pages, api._medicines
    slugs = [row["slug"] for row in pages._all("select slug from page where slug is not null order by slug", ())]
    found = {standing: [] for standing in STANDINGS}
    shown_anywhere = {}
    page_ids = {}
    for slug in slugs:
        row = pages.by_slug(slug)
        answer = claim_check.page_answer(row)
        here = set()
        per = {standing: [] for standing in STANDINGS}
        for tab in ("approved", "in_trials", "new_clues"):
            for one in (answer["tabs"][tab] or {}).get("rows") or []:
                if not one.get("id") or medicines.by_id(one["id"]) is None:
                    continue
                here.add(one["id"])
                standing = APPROVED_BOX[one["box"]] if tab == "approved" else (
                    "in_trials" if tab == "in_trials" else "new_clue")
                per[standing].append(one["id"])
        for medicine_id in sorted(engine.pushes_wrong_way(row["id"])):  # asked by its ChEMBL id, page or not
            per["left_out"].append(medicine_id)
        shown_anywhere[row["id"]] = here
        page_ids[row["id"]] = per
    turn = 0
    while any(len(found[s]) < WANTED[s] for s in STANDINGS if s != "not_on_page") and turn < 50:
        for disease_id, per in page_ids.items():
            for standing in STANDINGS:
                if standing == "not_on_page" or len(found[standing]) >= WANTED[standing]:
                    continue
                if turn < len(per[standing]):
                    found[standing].append((per[standing][turn], disease_id))
        turn += 1
    # not_on_page: a medicine with a page that this disease's page lists nowhere.
    every = sorted({m for ids in shown_anywhere.values() for m in ids})
    for disease_id in sorted(shown_anywhere):
        for medicine_id in every:
            ids = set(medicines.form_ids(medicine_id))
            if ids & shown_anywhere[disease_id] or ids & engine.pushes_wrong_way(disease_id):
                continue
            found["not_on_page"].append((medicine_id, disease_id))
            break
        if len(found["not_on_page"]) >= WANTED["not_on_page"]:
            break
    return found


def own_sentences(value, key=None):
    """Every string of the answer that is Moonlight's own wording (not a name, id or link)."""
    if key in NAMED:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for k, v in value.items() for text in own_sentences(v, k)]
    if isinstance(value, list):
        return [text for v in value for text in own_sentences(v, key)]
    return []


# ------------------------------------------------------------------ the standing equals the page

def test_fifty_pairs_across_every_standing_equal_what_the_page_shows(site, monkeypatch):
    on(monkeypatch)
    pairs = fifty_pairs()
    assert {standing: len(found) for standing, found in pairs.items()} == WANTED
    assert sum(WANTED.values()) == 50
    checked = 0
    for standing, found in pairs.items():
        for medicine_id, disease_id in found:
            got = call([(TOOL, {"medicine": medicine_id, "disease": disease_id})])[0]
            ids = set(api._medicines.form_ids(medicine_id))
            shown, row = shown_standing(disease_id, ids)
            assert got["standing"]["value"] == shown == standing, (medicine_id, disease_id, got["standing"], shown)
            assert got["standing"]["means"] == claim_check.means(standing)
            assert got["medicine"]["id"] == medicine_id and got["disease"]["id"] == disease_id
            assert got["disease"]["url"] == data_json.SITE + "/disease/" + api._pages.by_slug(
                api._pages.slug_of(disease_id))["slug"]
            if api._medicines.by_id(medicine_id) is not None:
                assert got["medicine"]["url"].startswith(data_json.SITE + "/medicine/")
            else:
                assert standing == "left_out" and got["medicine"]["url"] is None
            if row is not None:
                assert got["evidence"]["links"] == row["sources"]
                assert got["evidence"]["box"] == row["box"]
            else:
                assert got["evidence"]["links"] == [] and got["evidence"]["box"] is None
            if standing == "in_trials":
                assert got["evidence"]["phase"] == row["phase"]
                assert got["evidence"]["page"].endswith("?tab=trials")
                for trial in got["evidence"]["trials"]:
                    assert re.fullmatch(r"NCT\d{8}", trial["nct_id"])
                    assert trial["url"] == "https://clinicaltrials.gov/study/" + trial["nct_id"]
            assert got["tokens"] <= data_json.TOKEN_CAP
            checked += 1
    assert checked == 50


def test_the_means_sentences_are_get_diseases_own_words():
    counts = data_json.DISEASE_COUNTS
    for standing in ("approved", "approved_narrower", "approved_wider_group", "no_regulator_record",
                     "looks_like_a_mistake", "in_trials"):
        assert claim_check.means(standing) == counts[standing]
    assert counts["new_clues"].startswith(claim_check.means("new_clue") + " ")
    said = mcp_server.WORDS["claim_check"]["means"]
    assert claim_check.means("left_out") == said["left_out"]
    assert claim_check.means("not_on_page") == said["not_on_page"]


# ------------------------------------------------------------------ the answer

def test_the_envelope_is_the_other_tools_envelope(site, monkeypatch):
    on(monkeypatch)
    got = call([(TOOL, {"medicine": "CHEMBL1512", "disease": "asthma"})])[0]
    assert list(got)[:2] == ["safety", "schema"]
    assert got["safety"] == mcp_server.SAFETY_LINE and got["schema"] == mcp_server.SCHEMA
    page = call([("moonlight_get_disease", {"name_or_id": "asthma"})])[0]
    for key in ("release", "release_read_on", "build", "sources", "token_method"):
        assert got[key] == page[key], key
    assert got["kind"] == "claim_check"
    assert got["disease"] == {"id": page["id"], "name": page["name"], "url": page["url"]}
    assert isinstance(got["tokens"], int) and got["tokens"] <= data_json.TOKEN_CAP
    assert got["standing"]["value"] == "looks_like_a_mistake"
    assert [(c["list"], c["id"]) for c in got["hand_checks"]] == [("corrections", "C-082")]
    check = got["hand_checks"][0]
    assert check["date"] and check["link"].startswith("https://")
    assert "hand_checks_note" not in got


def test_an_empty_hand_check_says_one_sentence(site, monkeypatch):
    on(monkeypatch)
    got = call([(TOOL, {"medicine": "CHEMBL521589", "disease": "asthma"})])[0]
    assert got["standing"]["value"] == "no_regulator_record"
    assert got["hand_checks"] == []
    assert got["hand_checks_note"] == "No hand check on record for this pair."


def test_a_label_quote_with_a_banned_word_is_held_back(site, monkeypatch):
    on(monkeypatch)
    got = call([(TOOL, {"medicine": "CHEMBL1263", "disease": "MONDO_0004979"})])[0]
    override = [c for c in got["hand_checks"] if c["list"] == "source_overrides"]
    assert override and override[0]["quote"] is None
    assert override[0]["quote_note"] == mcp_server.WORDS["claim_check"]["quote_left_out"]
    assert override[0]["link"].startswith("https://")


def test_the_left_out_pair(site, monkeypatch):
    on(monkeypatch)
    medicine_id = sorted(engine.pushes_wrong_way("MONDO_0004979"))[0]
    got = call([(TOOL, {"medicine": medicine_id, "disease": "asthma"})])[0]
    assert got["standing"] == {"value": "left_out", "means": claim_check.means("left_out")}
    assert "left_out" in [c["list"] for c in got["hand_checks"]]


def test_a_name_matching_none_or_several_answers_no_match(site, monkeypatch):
    on(monkeypatch)
    none, several, empty = call([(TOOL, {"medicine": "zzqx", "disease": "asthma"}),
                                 (TOOL, {"medicine": "CHEMBL1512", "disease": "leukemia"}),
                                 (TOOL, {"medicine": "", "disease": "asthma"})])
    assert none["error"] == "no_match" and TOOL in none["how_to_fix"]
    assert several["error"] in ("no_match_choices", "no_match")
    if several["error"] == "no_match_choices":
        assert several["matches"] and all(m["kind"] == "disease" for m in several["matches"])
    assert empty["error"] == "empty"
    for answer in (none, several, empty):
        assert answer["safety"] == mcp_server.SAFETY_LINE and answer["tokens"] <= data_json.TOKEN_CAP


def test_a_chembl_id_with_no_medicine_page_is_found_on_the_disease_page(site, monkeypatch):
    on(monkeypatch)
    row = api._pages.by_slug(api._pages.slug_of("MONDO_0004979"))
    shown = [one for one in claim_check.page_answer(row)["tabs"]["new_clues"]["rows"]
             if api._medicines.by_id(one["id"]) is None]
    assert shown
    got, elsewhere = call([(TOOL, {"medicine": shown[0]["id"], "disease": "asthma"}),
                           (TOOL, {"medicine": shown[0]["id"], "disease": "acute myeloid leukemia"})])
    assert got["medicine"] == {"id": shown[0]["id"], "name": shown[0]["name"], "url": shown[0]["url"]}
    assert got["standing"]["value"] == "new_clue"
    if elsewhere.get("error") is None:
        assert elsewhere["standing"]["value"] != "not_on_page"
    else:
        assert elsewhere["error"] == "no_match"


def test_the_choices_are_the_page_tools_choices(site, monkeypatch):
    on(monkeypatch)
    slug, candidates = mcp_server._by_name("medicine", "Fluticasone")
    if slug is not None or not candidates:
        pytest.skip("the small site has no medicine name that fits several pages")
    got = call([(TOOL, {"medicine": "Fluticasone", "disease": "asthma"})])[0]
    assert got["error"] == "no_match_choices" and got["matches"] == candidates


def test_it_answers_check_off_while_a_page_switch_is_off(site, monkeypatch):
    on(monkeypatch)
    for name in NEEDS:
        monkeypatch.delenv(name)
        got = call([(TOOL, {"medicine": "CHEMBL1512", "disease": "asthma"})])[0]
        assert got["error"] == "check_off", name
        assert TOOL in call([("moonlight_get_status", {})])[0]["switched_off"]
        monkeypatch.setenv(name, "1")
    assert TOOL not in call([("moonlight_get_status", {})])[0]["switched_off"]


def test_the_answer_never_says_the_banned_words(site, monkeypatch):
    on(monkeypatch)
    pairs = fifty_pairs()
    answers = call([(TOOL, {"medicine": m, "disease": d}) for found in pairs.values() for m, d in found])
    answers += call([(TOOL, {"medicine": "CHEMBL1263", "disease": "asthma"}),
                     (TOOL, {"medicine": "zzqx", "disease": "asthma"})])
    for answer in answers:
        for text in own_sentences(answer):
            assert not BANNED.search(text), text
            assert not re.search(r"(?i)\berror rate\b|\bDr\.?\s+[A-Z]|\b\d[\d,]* (right|wrong|unsure)\b", text), text
    words = json.dumps(mcp_server.WORDS["claim_check"])
    assert not BANNED.search(words)


# ------------------------------------------------------------------ hand_checks, list by list

def test_every_hand_list_row_for_a_pair_is_found():
    for name in claim_check.HAND_LISTS:
        for entry in claim_check._entries(name):
            if name == "trial_synonym_allow":
                found = claim_check.hand_checks([], entry["disease_id"], [entry["nct_id"]])
            elif entry.get("disease_id") == "*":
                found = claim_check.hand_checks([entry["medicine_id"]], "MONDO_0000000", [])
            else:
                found = claim_check.hand_checks([entry["medicine_id"]], entry["disease_id"], [])
            mine = [c for c in found if c["list"] == name and c["id"] == entry.get("id")
                    and c["date"] == claim_check.hand_check_date(name, entry)]
            assert mine, (name, entry)
            for check in mine:
                assert set(check) >= {"list", "id", "date", "link"}
                if name in claim_check.QUOTE_KEY:
                    assert "quote" in check
                if name in ("trialgap_allow", "trial_synonym_allow"):
                    assert check["link"].startswith("https://clinicaltrials.gov/study/NCT")


def test_a_hand_check_for_another_pair_is_not_listed():
    entry = claim_check._entries("corrections")[0]
    assert not [c for c in claim_check.hand_checks([entry["medicine_id"]], "MONDO_9999999", [])
                if c["list"] == "corrections" and c["id"] == entry["id"]]


# ------------------------------------------------------------------ the switch

def test_off_tools_list_and_descriptions_are_mains(monkeypatch):
    monkeypatch.delenv(SETTING, raising=False)
    off = listed(mcp_server.build())
    assert TOOL not in [tool.name for tool in off]
    disease = next(tool for tool in off if tool.name == "moonlight_get_disease")
    assert disease.description == " ".join(mcp_server.TOOLS["moonlight_get_disease"]["sentences"])
    assert "moonlight_check_claim" not in json.dumps([tool.model_dump(mode="json") for tool in off])
    monkeypatch.setenv(SETTING, "1")
    with_it = listed(mcp_server.build())
    assert [tool.name for tool in with_it] == [tool.name for tool in off] + [TOOL]
    for before, after in zip(off, with_it):
        before_text, after_text = before.model_dump(mode="json"), after.model_dump(mode="json")
        if before.name == "moonlight_get_disease":
            said = mcp_server.WORDS["claim_check"]
            after_text["description"] = after_text["description"].replace(said["sibling_sentence"],
                                                                          said["sibling_replaces"])
        assert before_text == after_text, before.name


def test_off_the_status_and_answers_do_not_name_it(site, monkeypatch):
    monkeypatch.delenv(SETTING, raising=False)
    mcp_server.server = mcp_server.build()
    status, disease = call([("moonlight_get_status", {}), ("moonlight_get_disease", {"name_or_id": "asthma"})])
    assert TOOL not in json.dumps(status) and TOOL not in json.dumps(disease)
    monkeypatch.setenv(SETTING, "1")
    mcp_server.server = mcp_server.build()
    status_on, disease_on = call([("moonlight_get_status", {}),
                                  ("moonlight_get_disease", {"name_or_id": "asthma"})])
    assert status_on == status and disease_on == disease  # with its three page switches on, it names nothing


def test_the_switch_reads_like_the_others(monkeypatch):
    for value, wanted in (("1", True), ("true", True), ("On", True), ("yes", True), ("", False), ("0", False),
                          ("off", False)):
        monkeypatch.setenv(SETTING, value)
        assert claim_check.enabled() is wanted, value
    monkeypatch.delenv(SETTING)
    assert claim_check.enabled() is False


# ------------------------------------------------------------------ the description (MCP5-A's rules)

def sentences(text):
    return [part for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part]


def test_the_description_follows_the_glama_rules(monkeypatch):
    monkeypatch.setenv(SETTING, "1")
    tool = next(t for t in listed(mcp_server.build()) if t.name == TOOL)
    said = tool.description
    assert said == claim_check.description()
    parts = sentences(said)
    assert len(said.split()) <= 100
    assert parts[0].startswith("Returns ")
    assert parts[1].startswith("Use it when ")
    assert parts[2].startswith("Do not use it when ") and "use moonlight_get_disease" in parts[2]
    assert "medicine" in parts[3] and "disease" in parts[3] and "no_match" in parts[3]  # parameters
    assert any(part.startswith("Example: " + TOOL) for part in parts)
    assert "never judges" in said  # what it does not do
    assert "20,000" in parts[-3] and "changes nothing" in parts[-3] and said.count("20,000") == 1
    assert parts[-2] == CLUES_IN_DESC and parts[-1] == SAFETY_DESC
    assert not BANNED.search(said)
    title = tool.title
    assert title == mcp_server.WORDS["claim_check"]["title"]
    assert 2 <= len(title.split()) <= 6 and len(title) > len(TOOL)
    assert tool.annotations.read_only_hint is True and tool.annotations.idempotent_hint is True
    assert tool.annotations.destructive_hint is False
    schema = tool.input_schema
    assert schema["required"] == ["medicine", "disease"]
    assert set(tool.output_schema["properties"]) >= {"standing", "evidence", "hand_checks", "medicine", "disease"}


def test_get_disease_names_it_only_while_the_switch_is_on(monkeypatch):
    sibling = mcp_server.WORDS["claim_check"]["sibling"]
    monkeypatch.delenv(SETTING, raising=False)
    assert sibling not in mcp_server.description("moonlight_get_disease")
    monkeypatch.setenv(SETTING, "1")
    said = mcp_server.description("moonlight_get_disease")
    parts = sentences(said)
    assert parts[3] == mcp_server.WORDS["claim_check"]["sibling_sentence"] and sibling in parts[3]
    assert said == mcp_server.description("moonlight_get_disease")
    assert parts[-2] == CLUES_IN_DESC and parts[-1] == SAFETY_DESC and "20,000" in parts[-3]
    assert len(said.split()) <= 100


def test_claude_md_names_the_module():
    text = (pathlib.Path(__file__).resolve().parent.parent / "CLAUDE.md").read_text(encoding="utf-8")
    assert "claim_check.py (ticket CHECK1" in text
