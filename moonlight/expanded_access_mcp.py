"""Ticket EA3. Expanded access records in the MCP answers, behind EXPANDED_ACCESS_ENABLED (EA1's switch), off.

Off, nothing here is read: every tool, every resource and every answer is byte for byte what it was.

On:
    moonlight_get_disease and moonlight_get_medicine take section "expanded_access". It is never in an answer that
    did not ask for it by name, so every default answer (and its token count) is byte for byte what it was. The
    answer is the page's own head (kind, id, name, url, listed, release, release_read_on, build, as the .json route
    gives it), then one section:

        expanded_access
            safety_line     K7, the expanded access safety line (signed by Kashish, 2026-12-15)
            checked_on      the pin date of moonlight/expanded_access.json
            summary         "{n} records shown, each listed as available." ("1 record shown, listed as available."),
                            signed by Shreshth 2026-12-15; only when every row is listed as available
            left_out        that some records are left out by hand, and where each is listed with its reason
                            (/corrections). Never a left-out id and never a count of them.
            rows_total, shown, cut_short, cursor, next_cursor   as every other list (data_json.paging)
            rows            one row for each shown record whose decided pages name this disease or medicine:
                            nct_id, treatment (the decisions file's "Treatment shown" where it is filled, else the
                            register's), diseases (the record's decided disease pages, else the register's
                            conditions; [] when the register lists none, with diseases_note "Not given in the
                            record", the signed expanded_access_page.WHO_NONE, ticket EA7a), who, label (the decisions file's Label; a CHECK: label shows nothing),
                            status, last_confirmed, amber (EA1's amber note when the record was last confirmed
                            more than 12 months before the pin date, else null) and url (the register record)
            list_page       /expanded-access
            sources         ClinicalTrials.gov
        No contact, sponsor, person or location name: the records file holds none (EA1).

    moonlight_get_trial gets one field, expanded_access_records, only when a shown record names the trial as linked:
    each such record's NCT number, treatment and register address. Any other trial's answer is what it was.

Only shown records are read (expanded_access.Data.entries). A waiting record (Look closer, or not in the decisions
file) and a left-out record (Reject) are in no answer, no count and no panel. An "Include with flag" record has no
page, so it is in no disease or medicine section either.

K7 and K6 are signed by Kashish (2026-12-15); the count line, the no-record line, left_out's note and the section
argument's sentence by Shreshth (2026-12-15); all in words.json. The holding file (expanded_access_words.json) is
empty. A page with no record answers rows [] and the note "Moonlight shows no expanded access
record for {name}.".
"""

from typing import Any, Dict, List, Optional, Sequence

from moonlight import data_json, expanded_access, expanded_access_page, trials_page

SECTION = "expanded_access"
TRIAL_FIELD = "expanded_access_records"
LIST_PAGE = data_json.SITE + expanded_access_page.PATH
CORRECTIONS = data_json.SITE + "/corrections"

# ---------------------------------------------------------------- the words
# Signed, in words.json: K7 and K6 by Kashish on 2026-12-15 (safety text); the count line, the no-record line, the
# left-out note and the section argument by Shreshth on 2026-12-15. This module is in WORDS1's live set, so each is
# checked against its row there. The holding file (expanded_access_words.json) is empty.
K7 = "Records in a public register, not offers of treatment. A record does not say who would be accepted."
K6 = "Register records, not offers of treatment."
SHOWN_LINE = "{n} records shown, each listed as available."
SHOWN_LINE_ONE = "1 record shown, listed as available."
NONE_HERE = "Moonlight shows no expanded access record for {name}."
LEFT_OUT = "Some records are left out by hand. Each one is on the Corrections page, with the reason."
SECTION_ARGUMENT = "Ask for expanded_access to see the expanded access records."


def left_out_words() -> str:
    return LEFT_OUT


def section_argument() -> str:
    """The sentence the disease and medicine tools' section words end with while the switch is on (with its space)."""
    return " " + SECTION_ARGUMENT


def enabled() -> bool:
    return expanded_access.enabled()


def page_ids(kind: str, item_id: str) -> List[str]:
    """The ids a page's records are found by: a disease's own id; a medicine's id and its forms' ids (a record's
    pinned medicine may be a salt form, which the page folds in)."""
    if kind != "medicine":
        return [item_id]
    from moonlight import api  # the open medicines file, only while the switch is on
    medicines = api._medicines
    forms: List[str] = []
    if medicines is not None:
        try:
            forms = [r["id"] for r in medicines._all("select id from form where medicine_id = ? order by id",
                                                     (item_id,))]
        except Exception:  # an older file with no form table: the medicine's own id only
            forms = []
    return [item_id] + [f for f in forms if f != item_id]


def shown_name(disease_id: str) -> Optional[str]:
    """A listed disease page's shown name (the name /trials and /expanded-access give it), else None."""
    from moonlight import api
    try:
        listed = api._listed_for_trials()
    except Exception:
        return None
    found = listed.get(disease_id) if listed else None
    return found[1] if found else None


def _entries_for(kind: str, ids: Sequence[str]) -> List["expanded_access.Entry"]:
    wanted = set(ids)
    found = []
    for entry in expanded_access.current().entries:
        if entry.flagged:
            continue
        held = entry.disease_ids if kind == "disease" else entry.medicine_ids
        if wanted.intersection(held):
            found.append(entry)
    return found


def disease_names(entry: "expanded_access.Entry", named=shown_name) -> List[str]:
    """The record's decided disease pages by their shown names (named(id) where it gives one), else the
    register's conditions. Plain text."""
    if entry.disease_ids:
        out = []
        for disease_id, name in zip(entry.disease_ids, entry.disease_names):
            out.append((named(disease_id) if named else None) or expanded_access.clean_name(name))
        return out
    return list(entry.conditions)


def row(entry: "expanded_access.Entry", named=shown_name) -> dict:
    diseases = disease_names(entry, named)
    out = {
        "nct_id": entry.nct,
        "treatment": list(entry.treatments),
        "diseases": diseases,
        "who": expanded_access_page.who_words(entry),
        "label": entry.label or None,
        "status": entry.status,
        "last_confirmed": entry.confirmed,
        "amber": expanded_access_page.OLD if entry.amber else None,
        "url": expanded_access_page.REGISTER + entry.nct,
    }
    if not diseases:   # ticket EA7a: the register lists no condition; say so (signed WHO_NONE), never an empty line
        out = {**{k: out[k] for k in ("nct_id", "treatment", "diseases")},
               "diseases_note": expanded_access_page.WHO_NONE,
               **{k: v for k, v in out.items() if k not in ("nct_id", "treatment", "diseases")}}
    return out


HEAD_KEYS = ("kind", "id", "name", "url", "listed", "release", "release_read_on", "build")


def answer(head: dict, kind: str, start: int, limit: int, named=shown_name) -> dict:
    """The section answer: the page's head, then the expanded_access section with rows from start, at most limit,
    fewer if the answer would pass data_json.TOKEN_CAP."""
    every = [row(e, named) for e in _entries_for(kind, page_ids(kind, head["id"]))]
    start = min(start, len(every))
    base = {k: head[k] for k in HEAD_KEYS if k in head}
    while True:
        part = every[start:start + limit]
        after = start + len(part)
        told = data_json.paging(len(part), start, len(every),
                                data_json.AGAIN_TAB.format(section=SECTION, cursor=after))
        section = {"safety_line": K7, "checked_on": expanded_access.current().pin_date}
        line = summary(every)
        if line:
            section["summary"] = line
        section.update({"left_out": {"note": left_out_words(), "url": CORRECTIONS},
                   "rows_total": len(every), **told, "cursor": str(start), "rows": part,
                   "next_cursor": str(after) if after < len(every) else None})
        if not every:
            section["note"] = NONE_HERE.format(name=head.get("name") or "")
        section["list_page"] = LIST_PAGE
        section["sources"] = [dict(data_json.CLINICAL_TRIALS)]
        out = data_json.with_tokens({"safety": data_json.SAFETY_LINE, **base, SECTION: section})
        if out["tokens"] <= data_json.TOKEN_CAP or limit <= 1:
            return out
        limit = max(1, min(limit - 1, int(limit * data_json.TOKEN_CAP / out["tokens"] * 0.9)))


def summary(rows: Sequence[dict]) -> Optional[str]:
    """The signed count line, for every row of the section (not one part of it). Its words say each record is listed
    as available, so it is given only when that is true of every row; with no row, or a row temporarily not
    available, there is none (the rows' own status says so)."""
    if not rows or any(r.get("status") != expanded_access.AVAILABLE for r in rows):
        return None
    return SHOWN_LINE_ONE if len(rows) == 1 else SHOWN_LINE.format(n=f"{len(rows):,}")


def linked_records(nct_id: str) -> List[dict]:
    """The shown records that name this trial as linked, for moonlight_get_trial: [] when none does."""
    return [{"nct_id": e.nct, "treatment": list(e.treatments), "url": expanded_access_page.REGISTER + e.nct}
            for e in expanded_access.current().entries if nct_id in e.linked_trials]


# ---------------------------------------------------------------- the panel's data (moonlight/app)

def panel_rows(entries: Sequence["expanded_access.Entry"], named=shown_name, most: int = 10) -> List[dict]:
    """Compact rows: the first treatment and the first disease, each with how many more, as plain text."""
    out = []
    for entry in entries[:most]:
        names = disease_names(entry, named)
        out.append({"treatment": entry.treatments[0] if entry.treatments else "",
                    "treatment_more": max(0, len(entry.treatments) - 1),
                    "disease": names[0] if names else expanded_access_page.WHO_NONE,   # ticket EA7a
                    "disease_none": not names, "disease_more": max(0, len(names) - 1),
                    "who": expanded_access_page.who_words(entry), "label": entry.label,
                    "confirmed": expanded_access_page.CONFIRMED.format(
                        month=expanded_access_page.month_words(entry.confirmed)),
                    "amber": entry.amber, "paused": not entry.available,
                    "nct": entry.nct, "url": expanded_access_page.REGISTER + entry.nct})
    return out


def panel_data(answer_: dict, named=shown_name, most: int = 10) -> Optional[Dict[str, Any]]:
    """The panel's data for an expanded_access section answer, or None for any other answer."""
    if not isinstance(answer_, dict) or not isinstance(answer_.get(SECTION), dict):
        return None
    kind, item_id = answer_.get("kind"), answer_.get("id")
    if kind not in ("disease", "medicine") or not isinstance(item_id, str):
        return None
    entries = _entries_for(kind, page_ids(kind, item_id))
    return {"mode": SECTION, "red": K6,
            "checked": trials_page.CHECKED.format(  # signed: "Checked on {date}."
                date=expanded_access_page.day_words(expanded_access.current().pin_date)),
            "count": len(entries), "rows": panel_rows(entries, named, most),
            "empty": NONE_HERE.format(name=answer_.get("name") or "") if not entries else "", "list": LIST_PAGE}
