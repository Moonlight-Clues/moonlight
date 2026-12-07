"""Ticket DATA1. A read-only data address per page, read from the prebuilt files:

    /disease/<slug>.json    from pages.sqlite
    /medicine/<slug>.json   from medicines.sqlite (only with MEDICINE_PAGES_ENABLED on, as its page)
    /protein/<slug>.json    from proteins.sqlite, medicines.sqlite, pages.sqlite (only with
                            PROTEIN_PAGES_ENABLED on, as its page)

OFF unless DATA_JSON_ENABLED is 1, true, on or yes: off, every address answers the plain 404 of an
address the site never had. Not in any sitemap, linked from no page, never under /api/ (robots.txt
is unchanged). No live Open Targets, no Gemini: only the files the pages are drawn from.

Each answer: name, id, kind, the page's address, the counts the HTML page shows (each with what it
means), the listed flag, the Open Targets release, the sources with their licences, and the safety
line, word for word. Every count that claims an approval says "according to the database".

What is left out on purpose: names of medicines, diseases or proteins inside a count (bulk output is
out of scope); points; any explanation; regulator label text (a medicine's boxed warning is our one
line, medicine_page.BOXED_WARNING_LINE, and nothing else); UniProt's sentence; and the molecule
drawings, the one thing Moonlight takes from ChEMBL (CC BY-SA 3.0), so its share-alike licence
touches no field here.

The counts are worked out with the pages' own functions, so a count can never differ from the page.
"""

import os
from typing import Dict, Optional

from moonlight import corrections_page, disease_page, medicine_page, protein_page

SETTING = "DATA_JSON_ENABLED"
SAFETY_LINE = corrections_page.SAFETY_LINE  # the safety band of every page, word for word
SITE = disease_page.SITE
RELEASE = "Open Targets {release}"
NOT_FOUND = "Not found"

# ---------------------------------------------------------------- the words
# UNSIGNED: Kashish signs these before DATA_JSON_ENABLED goes on. Where a line is already on a page,
# it is reused as it stands (noted after it).

DISEASE_COUNTS = {
    # disease_page.APPROVED_WORDS, first sentence
    "approved": "Already approved for this disease in at least one country, according to the database.",
    "approved_narrower": "Approved for a narrower disease, according to the database. Not counted under approved.",
    "approved_wider_group": "Approved for a wider group, according to the database. Not counted under approved.",
    "no_regulator_record": ("Listed as approved for this disease, according to the database, but the database "
                            "gives no regulator record for them. Not counted under approved."),
    "looks_like_a_mistake": ("Listed as approved for this disease, according to the database. They look like "
                             "mistakes. Not counted under approved."),
    # disease_page.TRIALS_WORDS, first two sentences
    "in_trials": ("Medicines being tested for this disease. A separate research category, not a prediction of "
                  "effectiveness."),
    "new_clues": ("Medicines approved for some other disease, according to the database, that act on a protein "
                  "linked to this disease. Connections worth reading about, never treatments. Empty when the "
                  "page does not count them."),
    "left_out_not_approved": "Left out of the page: not approved anywhere, according to the database.",
    "left_out_no_test_in_people": "Left out of the page: no test in people yet for this disease.",
}

MEDICINE_COUNTS = {
    "approved": "Diseases it is approved for in at least one country, according to the database.",
    "approved_wider_group": ("Wider groups of diseases it is approved for, according to the database. Not counted "
                             "under approved."),
    "no_regulator_record": ("Diseases it is listed as approved for, according to the database, with no regulator "
                            "record. Not counted under approved."),
    "in_trials": ("Diseases it is being tested for, leaving out those it is approved for, according to the "
                  "database. Not a prediction of effectiveness."),
    "proteins": "Proteins it acts on. The pieces of one machine count once.",
}

PROTEIN_COUNTS = {
    "medicines": ("Medicines that act on it, each approved for at least one disease, according to the "
                  "database."),
    # protein_page.P3, without the order
    "diseases": "Diseases whose own page lists it among its most linked proteins.",
    "wide_groups": "Wide groups of diseases linked to it.",  # protein_page.P4
}

# The sources, with the licence lines of the guide's Sources part (guide_page.SOURCES), as plain text: a link
# is written as its words, then its address in brackets.
_CTGOV_TERMS = ("Terms: ClinicalTrials.gov terms and conditions "
                "(https://clinicaltrials.gov/about-site/terms-conditions).")
_REGULATORS = ("FDA (openFDA): CC0 1.0. FDA labels, read on DailyMed: Source: National Library of Medicine. "
               "EMA: Source: European Medicines Agency. PMDA: Public Data License 1.0. Source: Pharmaceuticals and "
               "Medical Devices Agency (PMDA) website, linked on each card.")
OPEN_TARGETS = {"name": "Open Targets", "used_for": "Diseases, medicines, proteins, links", "licence": "CC0 1.0."}
CLINICAL_TRIALS = {"name": "ClinicalTrials.gov", "used_for": "Trials", "licence": _CTGOV_TERMS}
REGULATORS = {"name": "FDA, EMA, PMDA", "used_for": "Approvals and boxed warnings, read by hand",
              "licence": _REGULATORS}
HGNC = {"name": "HGNC", "used_for": "Protein symbols and names", "licence": "CC0."}
SOURCES = {
    "disease": [OPEN_TARGETS, CLINICAL_TRIALS, REGULATORS],
    "medicine": [OPEN_TARGETS, CLINICAL_TRIALS, REGULATORS],
    "protein": [OPEN_TARGETS, HGNC, REGULATORS],
}


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def not_found() -> dict:
    return {"error": NOT_FOUND, "safety": SAFETY_LINE}


def _counts(words: Dict[str, str], numbers: Dict[str, Optional[int]]) -> Dict[str, dict]:
    return {key: {"n": numbers[key], "means": means} for key, means in words.items()}


def _answer(kind: str, item_id: str, name: str, path: str, listed: bool, release: str,
            counts: Dict[str, dict], **more) -> dict:
    return {"kind": kind, "id": item_id, "name": name, **more, "url": SITE + path, "listed": listed,
            "release": RELEASE.format(release=release) if release else None, "counts": counts,
            "sources": [dict(s) for s in SOURCES[kind]], "safety": SAFETY_LINE}


# ---------------------------------------------------------------- disease

def disease_numbers(row: dict) -> Dict[str, Optional[int]]:
    """The numbers /disease/<slug> shows: its three tab counts, each folded box's count, and the
    two left-out counts. Worked out as disease_page.approved_panel and trials_panel do."""
    facts = row["facts"]
    approved = facts.get("approved") or []
    wrong_ids = facts.get("wrong_approvals_box") or []
    not_wrong, _ = disease_page._above_and_box(approved, wrong_ids)
    main, no_regulator = disease_page._above_and_box(not_wrong, facts.get("no_regulator_box"))
    narrower, _ = disease_page._above_and_box(facts.get("narrower") or [], wrong_ids)
    wider, _ = disease_page._above_and_box(facts.get("wider_group") or [], wrong_ids)
    card_of = {}
    for item in approved + (facts.get("narrower") or []) + (facts.get("wider_group") or []):
        card_of[item["id"]] = item
    wrong = [i for i in wrong_ids if i in card_of]
    _panel, in_trials = disease_page.trials_panel(facts, "", False)
    left_out = facts.get("left_out") or {}
    return {"approved": len(main), "approved_narrower": len(narrower), "approved_wider_group": len(wider),
            "no_regulator_record": len(no_regulator), "looks_like_a_mistake": len(wrong),
            "in_trials": in_trials, "new_clues": row.get("clues_main"),
            "left_out_not_approved": int(left_out.get("not_approved", 0) or 0),
            "left_out_no_test_in_people": int(left_out.get("unclear_link", 0) or 0)}


def disease_answer(row: dict) -> dict:
    return _answer("disease", row["id"], disease_page.display_name(row["id"], row["facts"]["disease"]["name"]),
                   f"/disease/{row['slug']}", row["level"] == disease_page.LISTED, row.get("release") or "",
                   _counts(DISEASE_COUNTS, disease_numbers(row)))


# ---------------------------------------------------------------- medicine

def medicine_answer(row: dict, record: dict) -> dict:
    """A full page: its tab counts, its two folded boxes and its proteins tile. The short page of a
    withdrawn medicine no disease page shows has no counts."""
    extra = row["extra"]
    if row.get("page") == medicine_page.SHORT:
        counts: Dict[str, dict] = {}
        withdrawal = medicine_page.WITHDRAWAL_LINE
        warning = None
    else:
        numbers = medicine_page.numbers_of(row)
        counts = _counts(MEDICINE_COUNTS, {
            "approved": numbers["approved"], "approved_wider_group": numbers["wide"],
            "no_regulator_record": len(medicine_page.no_regulator_rows(row["diseases"])),
            "in_trials": numbers["trials"], "proteins": numbers["proteins"]})
        withdrawal = medicine_page.WITHDRAWAL_LINE if extra.get("database_withdrawal") else None
        warning = medicine_page.BOXED_WARNING_LINE if extra.get("boxed_warning_source") else None
    answer = _answer("medicine", row["id"], row["name"], f"/medicine/{row['slug']}", medicine_page.is_listed(row),
                     record.get("release", ""), counts)
    answer["withdrawal"] = withdrawal
    answer["boxed_warning"] = warning
    return answer


# ---------------------------------------------------------------- protein

def protein_answer(row: dict, record: dict, medicines: Optional[medicine_page.Medicines],
                   pages: Optional[disease_page.Pages]) -> dict:
    entries = protein_page.medicine_entries(row, medicines)
    named = protein_page.diseases_named(pages, [d for d, _rank, _wide in row["diseases"]])
    main, wide = protein_page.disease_rows(row, named)
    counts = _counts(PROTEIN_COUNTS, {"medicines": len(entries), "diseases": len(main), "wide_groups": len(wide)})
    return _answer("protein", row["id"], row["symbol"], f"/protein/{row['slug']}", protein_page.is_listed(row),
                   record.get("release", ""), counts, full_name=row.get("name") or None)
