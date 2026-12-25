"""Ticket CHECK1. moonlight_check_claim: where one medicine and disease pair stands on Moonlight's own pages.

An agent hands in a medicine (a name or ChEMBL id) and a disease (a name or Open Targets id). Moonlight finds
each the way the page tools do (mcp_server: an id, a page address, or a whole name; a retired disease id goes
where /disease/<id> sends it), reads the disease page's built answer (the same answer /disease/<slug>.json and
moonlight_get_disease give: data_json.disease_answer over pages.sqlite, with the New clues of /api/clues), and
says which part of that page holds the medicine. It reports what the page and its sources say. It never judges.

The standing is exactly one of STANDINGS, taken in this order, so it is always the first place the page shows
the medicine:
    approved, supports_the_treatment, approved_narrower, approved_wider_group, no_regulator_record,
    looks_like_a_mistake
                    the Approved tab: its main list, then its five folded boxes, as the tab orders its rows
    in_trials       any box of the In trials tab
    new_clue        any box of the New clues tab
    left_out        on no tab, and left out by hand for this disease (engine.pushes_wrong_way, the list the
                    page itself reads)
    not_on_page     on no tab and not left out by hand
When the New clues tab cannot be read (api._copy_clues gave None) and the pair is on no other tab and not left
out by hand, the answer is the error clues_unavailable: not_on_page is never said without the New clues read.

Each standing carries the "means" sentence moonlight_get_disease's counts already use (data_json.DISEASE_COUNTS).
new_clue takes the first two sentences of "new_clues" (its third is about the count). left_out and not_on_page
have no count sentence, so theirs are new words in mcp_words.json, UNSIGNED.

hand_checks: every row of the hand lists in HAND_LISTS that touches this pair, list order, then file order: the
list's name, its C-id where it has one, the date it was read, its link, and its label quote where the list holds
one (source_overrides' note, narrower_hand's quote). source_overrides.json date is the label's version date;
hand_checks takes the read date from source_override_reads.json by evidence_file (ticket DATE1). A salt form's entry counts for its medicine, as the pages
fold a form into its medicine. corrections and confirmed follow a retired disease id to its successor
(hand_list_moves). A card note for every disease ("*") and a withdrawal with a region (every page of that
medicine, as data_json.hand_entries files it) count too. The two trial allow lists have no date; their link is
the trial's ClinicalTrials.gov record. trial_synonym_allow is keyed by disease and trial: a row counts when its
trial is one of this medicine's studies on the page's card. A quote holding one of BANNED is left out, with
QUOTE_LEFT_OUT, so the answer never holds those words in its own sentences; names, ids and links are not changed.

The ticket names eleven lists. approvals and pmda_summaries are hand lists too (correction_ids.HAND_LISTS, the
C-id sequence): a hand-added approval or a PMDA summary on record for the pair is listed as well, so "No hand
check on record for this pair." is never said when one is.

OFF unless MCP_CLAIM_CHECK_ENABLED is 1, true, on or yes when the MCP server is built (moonlight-mcp only). Off,
the tool is not listed and every other answer and description is as main serves it. On, it answers only while
DATA_JSON_ENABLED, MEDICINE_PAGES_ENABLED and ONE_SEARCH_ENABLED are on; otherwise it answers check_off, and
moonlight_get_status names it under switched_off. Read-only and idempotent. No network of its own: New clues
come as they do for moonlight_get_disease (api._copy_clues, kept for a day).
"""

import json
import os
import pathlib
import re
from typing import Annotated, Any, List, Optional, Tuple

from pydantic import Field

from moonlight import api, data_json, engine, hand_list_moves, medicine_page, one_search, ot_copy, trials

SETTING = "MCP_CLAIM_CHECK_ENABLED"
NEEDS = (data_json.SETTING, api.MEDICINE_PAGES_SETTING, api.ONE_SEARCH_SETTING)
TOOL = "moonlight_check_claim"
HERE = pathlib.Path(__file__).resolve().parent

STANDINGS = ("approved", "supports_the_treatment", "approved_narrower", "approved_wider_group", "no_regulator_record",
             "looks_like_a_mistake", "in_trials", "new_clue", "left_out", "not_on_page")
# An Approved tab row's box -> its standing (data_json.disease_tabs' boxes).
APPROVED_BOXES = {"main": "approved", "supports_the_treatment": "supports_the_treatment",  # ticket SAFE8
                  "narrower": "approved_narrower", "wider_group": "approved_wider_group",
                  "no_regulator_record": "no_regulator_record", "looks_like_a_mistake": "looks_like_a_mistake"}
TAB_OF = {"in_trials": "trials", "new_clue": "clues"}  # the page's ?tab= for a standing; the Approved tab is the page

# Every hand list that holds pairs, in this order (the ticket's eleven, then the two other C-id lists).
HAND_LISTS = ("corrections", "confirmed", "source_overrides", "narrower_hand", "limits", "wider_labels",
              "withdrawals", "left_out", "card_notes", "trialgap_allow", "trial_synonym_allow",
              "approvals", "pmda_summaries", "label_lines")
MOVES_WITH_DISEASE = ("corrections", "confirmed")  # hand_list_moves.LISTS, the ones among these
LINK_KEY = {"corrections": "label", "confirmed": "label", "source_overrides": "url", "narrower_hand": "source",
            "limits": "label", "wider_labels": "label", "withdrawals": "source", "left_out": "source",
            "card_notes": "source", "approvals": "label", "pmda_summaries": "link",
            "label_lines": "label"}
QUOTE_KEY = {"source_overrides": "note", "narrower_hand": "quote"}
BANNED = ("verified", "safe", "correct", "confirmed true", "recommended", "free", "only", "broadest")
BANNED_RE = re.compile(r"(?i)\b(" + "|".join(re.escape(word) for word in BANNED) + r")\b")
NCT_RE = re.compile(r"NCT\d{8}")
_SOURCE_OVERRIDE_READS: Optional[dict] = None


def enabled() -> bool:
    """True only when MCP_CLAIM_CHECK_ENABLED is 1, true, on or yes (as the site's other switches)."""
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def needs_on() -> bool:
    """The three switches the answer reads: the .json answers, the medicine pages and the one search."""
    return all(os.environ.get(name, "").strip().lower() in ("1", "true", "on", "yes") for name in NEEDS)


def words() -> dict:
    from moonlight import mcp_server
    return mcp_server.WORDS["claim_check"]


def means(standing: str) -> str:
    """The sentence that says what a standing means: get_disease's own count sentence where there is one."""
    if standing in data_json.SUPPORTING_COUNT:  # ticket SAFE8
        return data_json.SUPPORTING_COUNT[standing]
    if standing in data_json.DISEASE_COUNTS:
        return data_json.DISEASE_COUNTS[standing]
    if standing == "new_clue":
        said = data_json.DISEASE_COUNTS["new_clues"]
        return " ".join(re.split(r"(?<=\.)\s+", said)[:2])
    return words()["means"][standing]


# ---------------------------------------------------------------- the hand lists

def _read(name: str):
    return json.loads((HERE / f"{name}.json").read_text(encoding="utf-8"))


def _entries(name: str) -> List[dict]:
    if name == "left_out":
        return list(engine._read_left_out())  # the one place the left-out list is read (ticket 2.18)
    held = _read(name)
    if name == "trialgap_allow":
        return list(held["cards"])
    if name == "trial_synonym_allow":
        return list(held["links"])
    return list(held)


def _quote(text: Optional[str]) -> Tuple[Optional[str], bool]:
    """(the quote, False), or (None, True) when it holds a word the answer never says."""
    if not text:
        return None, False
    return (None, True) if BANNED_RE.search(text) else (text, False)


def _source_override_reads() -> dict:
    """Ticket DATE1. When the label was read for each source_overrides evidence_file (not label_date)."""
    global _SOURCE_OVERRIDE_READS
    if _SOURCE_OVERRIDE_READS is None:
        held = json.loads((HERE / "source_override_reads.json").read_text(encoding="utf-8"))
        if not isinstance(held, dict):
            raise ValueError("source_override_reads.json must hold an object.")
        _SOURCE_OVERRIDE_READS = held
    return _SOURCE_OVERRIDE_READS


def hand_check_date(list_name: str, entry: dict) -> Optional[str]:
    """The date a hand-list row was read. source_overrides.json holds label_date in date; reads map by evidence_file."""
    if list_name == "source_overrides":
        file = entry.get("evidence_file")
        if file not in _source_override_reads():
            raise ValueError(f"No read date for source override evidence {file!r}")
        return _source_override_reads()[file]
    return entry.get("date")


def _check(name: str, entry: dict) -> dict:
    nct_ids = list(entry.get("nct_ids") or ([entry["nct_id"]] if entry.get("nct_id") else []))
    link = entry.get(LINK_KEY.get(name, "")) or (trials.study_url(nct_ids[0]) if nct_ids else None)
    out = {"list": name, "id": entry.get("id"), "date": hand_check_date(name, entry), "link": link}
    if nct_ids:
        out["nct_ids"] = nct_ids
    if name in QUOTE_KEY:
        quote, left = _quote(entry.get(QUOTE_KEY[name]))
        out["quote"] = quote
        if left:
            out["quote_note"] = words()["quote_left_out"]
    return out


def _diseases_of(name: str, disease_id: str) -> Tuple[str, ...]:
    if name in MOVES_WITH_DISEASE:
        return hand_list_moves.applies_to(disease_id)
    return (disease_id,)


def hand_checks(medicine_ids: List[str], disease_id: str, nct_ids: List[str]) -> List[dict]:
    """Every hand-list row that touches this pair, list by list in HAND_LISTS order, file order inside."""
    medicines = set(medicine_ids)
    trials_here = set(nct_ids)
    found: List[dict] = []
    for name in HAND_LISTS:
        for entry in _entries(name):
            if name == "trial_synonym_allow":
                if entry.get("nct_id") in trials_here and disease_id in _diseases_of(name, entry.get("disease_id", "")):
                    found.append(_check(name, entry))
                continue
            if entry.get("medicine_id") not in medicines:
                continue
            everywhere = entry.get("disease_id") == "*" or (name == "withdrawals" and entry.get("region"))
            if everywhere or disease_id in _diseases_of(name, entry.get("disease_id", "")):
                found.append(_check(name, entry))
    return found


# ---------------------------------------------------------------- the page

def page_answer(row: dict) -> dict:
    """The disease page's whole built answer, every row of every tab, as /disease/<slug>.json reads it
    (api.disease_json, before data_json.shaped cuts it into parts)."""
    return data_json.disease_answer(row, api._copy_clues(row["id"]), api._page_medicine_links(),
                                    api._pages.record.get("copy_built", ""))


def _first_row(tab: Optional[dict], ids: set) -> Optional[dict]:
    for one in (tab or {}).get("rows") or []:
        if one.get("id") in ids:
            return one
    return None


def _studies(row: dict, ids: set) -> List[str]:
    """Every NCT number of this medicine's cards on the page's In trials tab (each card's own study list,
    its source and its shown links), in the page's order, once each."""
    found: List[str] = []
    facts = row["facts"]
    cards = list(facts.get("being_studied") or []) + list(facts.get("more_in_trials") or []) + \
        list(facts.get("new_in_trials") or []) + list((facts.get("ctgov_only") or {}).get("cards") or [])
    for card in cards:
        if card.get("id") not in ids:
            continue
        texts = [study.get("nct_id") or "" for study in card.get("studies") or []]
        texts += [study.get("url") or "" for study in card.get("studies") or []]
        texts.append(card.get("source") or "")
        for text in texts:
            for nct in NCT_RE.findall(text):
                if nct not in found:
                    found.append(nct)
    return found


def standing_of(answer: dict, ids: set, disease_id: str) -> Tuple[Optional[str], Optional[dict]]:
    """(the standing, the page row it was read from). (None, None) when the New clues tab could not be read
    and nothing else places the medicine."""
    tabs = answer["tabs"]
    for one in (tabs["approved"] or {}).get("rows") or []:
        if one.get("id") in ids:
            return APPROVED_BOXES[one["box"]], one
    found = _first_row(tabs["in_trials"], ids)
    if found is not None:
        return "in_trials", found
    if tabs["new_clues"] is not None:
        found = _first_row(tabs["new_clues"], ids)
        if found is not None:
            return "new_clue", found
    if ids & engine.pushes_wrong_way(disease_id):
        return "left_out", None
    if tabs["new_clues"] is None:
        return None, None
    return "not_on_page", None


def evidence(standing: str, found: Optional[dict], page_url: str, nct_ids: List[str]) -> dict:
    """The row's source links, as the page links them; for in_trials, its phase and its trials' records."""
    out = {"page": page_url + (f"?tab={TAB_OF[standing]}" if standing in TAB_OF else ""),
           "box": found.get("box") if found else None,
           "links": list(found.get("sources") or []) if found else []}
    if standing == "in_trials":
        out["phase"] = found.get("phase")
        out["trials"] = [{"nct_id": nct, "url": trials.study_url(nct)} for nct in nct_ids]
    return out


# ---------------------------------------------------------------- finding the two pages

def _on_page(page: dict, medicine_id: str) -> Optional[dict]:
    for tab in ("approved", "in_trials", "new_clues"):
        for one in (page["tabs"][tab] or {}).get("rows") or []:
            if one.get("id") == medicine_id:
                return one
    return None


def _medicine(text: str, page: dict, disease_id: str):
    """(the medicine {id, name, url}, its ids, None) or (None, None, an error answer).

    A medicine page is found the way moonlight_get_medicine finds it. A ChEMBL id with no medicine page is
    still found when this disease's page lists it (a medicine in trials and approved nowhere has a row but no
    page) or leaves it out by hand: its name is the row's, or the Open Targets copy's, and its url is the
    row's (None when the page links nowhere)."""
    from moonlight import mcp_server
    slug = mcp_server._medicine_slug(text)
    candidates: List[dict] = []
    if slug is None:
        slug, candidates = mcp_server._by_name("medicine", text)
    row = api._medicines.by_slug(slug) if slug else None
    if row is not None:
        found = {"id": row["id"], "name": row["name"], "url": mcp_server.SITE + "/medicine/" + row["slug"]}
        return found, api._medicines.form_ids(row["id"]), None
    if medicine_page.CHEMBL_ID.fullmatch(text):
        medicine_id = text.upper()
        shown = _on_page(page, medicine_id)
        if shown is not None:
            return {"id": medicine_id, "name": shown.get("name"), "url": shown.get("url")}, [medicine_id], None
        if medicine_id in engine.pushes_wrong_way(disease_id):
            copy = ot_copy.current()
            held = copy.drug(medicine_id) if copy is not None else None
            name = held["name"] if held else None
            return {"id": medicine_id, "name": name, "url": None}, [medicine_id], None
    if candidates:
        return None, None, {**mcp_server._error("no_match_choices", kind="medicine", typed=text, tool=TOOL),
                            "matches": candidates}
    return None, None, mcp_server._error("no_match", kind="medicine", typed=text, tool=TOOL)


def us_spellings() -> List[List[str]]:
    """Ticket FIXR (V27): the fixed list of British -> US word parts, us_spellings.json, in its order."""
    return [list(pair) for pair in _read("us_spellings")["pairs"]]


def us_spelling(text: str) -> str:
    """text with every part on the list changed to its US spelling, case kept for a capital first letter
    ("Oesophageal" -> "Esophageal"). Nothing else changes."""
    for uk, us in us_spellings():
        text = re.sub(re.escape(uk), lambda hit, us=us: us.capitalize() if hit.group(0)[0].isupper() else us,
                      text, flags=re.IGNORECASE)
    return text


def _disease(text: str):
    """(the disease row, moved_from or None, None) or (None, None, an error answer). Found the way
    moonlight_get_disease finds it. Ticket FIXR (V27): on a miss, the same once more with the US spellings of
    us_spellings.json; still a miss, the first answer stands."""
    row, moved_from, refused = _disease_as_typed(text)
    if row is None:
        us = us_spelling(text)
        if us != text:
            again = _disease_as_typed(us)
            if again[0] is not None:
                return again
    return row, moved_from, refused


def _disease_as_typed(text: str):
    from moonlight import mcp_server
    moved = mcp_server._moved_disease(text)
    slug = moved[1] if moved is not None else mcp_server._disease_slug(text)
    if moved is not None and slug is None:
        return None, None, {**mcp_server._error("moved_no_page", typed=text), "moved_from": moved[0]}
    candidates: List[dict] = []
    if slug is None:
        slug, candidates = mcp_server._by_name("disease", text)
    row = api._pages.by_slug(slug) if slug and api._pages is not None else None
    if row is None:
        if candidates:
            return None, None, {**mcp_server._error("no_match_choices", kind="disease", typed=text, tool=TOOL),
                                "matches": candidates}
        return None, None, mcp_server._error("no_match", kind="disease", typed=text, tool=TOOL)
    return row, (moved[0] if moved else None), None


def _refusal(code: str, **fill) -> dict:
    said = words()["errors"][code]
    return {"error": code, "message": said["message"].format(**fill), "how_to_fix": said["how_to_fix"].format(**fill)}


# ---------------------------------------------------------------- the answer

def answer(medicine: str, disease: str) -> dict:
    """The tool's answer, before mcp_server's safety line, schema and token count."""
    from moonlight import mcp_server
    medicine = (medicine or "").strip()[:one_search.QUERY_LONGEST]
    disease = (disease or "").strip()[:one_search.QUERY_LONGEST]
    if not needs_on() or api._pages is None or api._medicines is None:
        return _refusal("check_off", site=mcp_server.SITE)
    if not medicine:
        return mcp_server._error("empty", what="a medicine name or ChEMBL id", tool=TOOL,
                                 example='"omeprazole" or "CHEMBL1503"')
    if not disease:
        return mcp_server._error("empty", what="a disease name or Open Targets id", tool=TOOL,
                                 example='"duodenal ulcer" or "MONDO_0005412"')
    row, moved_from, refused = _disease(disease)
    if refused is not None:
        return refused
    page = page_answer(row)
    found_medicine, form_ids, refused = _medicine(medicine, page, row["id"])
    if refused is not None:
        return refused
    ids = set(form_ids)
    standing, found = standing_of(page, ids, row["id"])
    if standing is None:
        return _refusal("clues_unavailable", name=page["name"], tool=TOOL)
    studies = _studies(row, ids)
    checks = hand_checks(form_ids, row["id"], studies)
    out = {"kind": "claim_check", "medicine": found_medicine,
           "disease": {"id": row["id"], "name": page["name"], "url": page["url"]}}
    if moved_from:
        out["moved_from"] = moved_from
    out["standing"] = {"value": standing, "means": means(standing)}
    out["evidence"] = evidence(standing, found, page["url"], studies if standing == "in_trials" else [])
    out["hand_checks"] = checks
    if not checks:
        out["hand_checks_note"] = words()["no_hand_check"]
    out.update({"release": page["release"], "release_read_on": page["release_read_on"], "build": page["build"],
                "sources": [dict(source) for source in data_json.SOURCES["disease"]]})
    return out


# ---------------------------------------------------------------- the tool on the MCP server

def description() -> str:
    """The description tools/list serves (MCP5-A's shape), from the file's sentences. UNSIGNED."""
    return " ".join(words()["sentences"])


def output_properties() -> dict:
    """Descriptions of answer fields, published on the output schema. Not part of any answer. UNSIGNED."""
    return dict(words()["output"])


def register(made) -> None:
    """Add moonlight_check_claim to a server being built. mcp_server.build calls this only while the switch
    is on, so with it off tools/list is main's."""
    from moonlight import mcp_server
    said = words()

    @mcp_server.counted
    def moonlight_check_claim(medicine: Annotated[str, Field(description=said["medicine"])],
                              disease: Annotated[str, Field(description=said["disease"])]) -> dict[str, Any]:
        return mcp_server._sized(answer(medicine, disease))

    made.add_tool(moonlight_check_claim, title=said["title"], description=description(),
                  annotations=mcp_server.TOOL_NOTE, structured_output=True)
    info = made._tool_manager.get_tool(TOOL)
    info.__dict__.pop("output_schema", None)
    info.fn_metadata.output_schema = {
        "additionalProperties": True,
        "properties": {key: {"description": text} for key, text in output_properties().items()},
        "title": TOOL + "DictOutput",
        "type": "object",
    }
