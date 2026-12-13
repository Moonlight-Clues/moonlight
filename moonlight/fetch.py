"""Fetch: ask Open Targets about a disease, its proteins, and their medicines.

Five questions, five functions:

    search_diseases(text)          -> list of Disease, the exact name typed first
    search_matches(text)           -> the same list, each with its "also called" names
    fetch_disease(disease_id)      -> one Disease with its description and its
                                      exact "also called" names filled in
    fetch_targets(disease, limit)  -> list of Target, highest score first
    fetch_paths(disease, target)   -> list of Path, one per Medicine family
    fetch_approved(disease)        -> list of Listed: the medicines Open Targets'
                                      own list says are approved for the disease
    fetch_withdrawn(disease)       -> list of Listed: the medicines on that same
                                      list that were withdrawn in any country
    fetch_family(disease)          -> Family: the disease's direct parents and
                                      direct children, one step only
    fetch_listed_medicines(disease) -> list of OnList: every medicine family on
                                      the disease's own list, as records
                                      (ticket 2.21). The same question again.
                                      Each says whether its whole family was
                                      seen on the list (ticket 2.24).

and one about the data itself:

    data_version()                 -> the Open Targets data release, like "26.09"

Ticket P3 (Kashish's decision A, 3 Dec 2026). Three of the questions are
answered from Moonlight's own Open Targets copy (moonlight/ot_copy.py) when it
holds the disease: fetch_targets, fetch_paths and the disease's own list
(fetch_listed_medicines, fetch_approved, fetch_withdrawn). The choice is made
once per page, by the page's disease (see page()), so one page never mixes the
copy's answers with live ones. Search, the disease record and its family are
asked live, exactly as before. Ticket G17: a medicine asked for by id
(fetch_drug_facts, for T7) is read from the copy on a copy page, live otherwise.

Nothing here sorts medicines into groups or ranks them.

Every question goes through _post_json. It looks in the saved results
(moonlight/cache.py) first and only asks Open Targets when the answer is
not there, or is past its use-by date of one day. Tests that swap
_post_json swap the saved results out with it.
Every real HTTP call goes through _send, on one shared connection.

Field names were read from the saved responses in fixtures/ and from
docs/schema-notes.md, not from memory. "meta", "dataVersion", "year",
"month" and "iteration" were read from the live API on 2026-11-12.
"category", "object", "synonyms", "relation" and "terms" in the search were
read from the live API on 2026-11-13 and are saved in fixtures/search/.
"drugWarnings", "warningType" and "childMolecules" were read from the live
API on 2026-11-15 and are saved in fixtures/withdrawn_probe/ and
fixtures/withdrawn/.
The fields of the disease's own medicine list ("drugAndClinicalCandidates"
on a disease, "maxClinicalStage" on its rows) were read from
fixtures/MONDO_0015924/disease_drugs.* and the live API on 2026-11-15.
"parents" and "children" on a disease were read from the live API on
2026-11-16 and are saved in fixtures/family/.
"description" and "synonyms" ("relation", "terms") on a disease were read
from the live API on 2026-11-16 and are saved in
fixtures/MONDO_0015924/disease_about.* and fixtures/MONDO_0100338/disease_about.*.
"clinicalStage" on a clinical report was read from the live API on
2026-11-16 and is saved in fixtures/approval_proof/.
"source" on a clinical report, and its values, were read from the answers
saved in fixtures/probe_p3/ on the branch probe-approval-proof (2026-11-17)
and from the live API on 2026-11-18. They are saved in fixtures/no_regulator/.
"functionDescriptions" on a target was read from the answers saved in
fixtures/probe_p8/ on the branch probe-uniprot (2026-11-22) and from the
live API on 2026-11-24. It is saved in fixtures/protein_sentence/.
"datatypeScores" ("id", "score") on an associatedTargets row was read from
the live API on 2026-11-25 (data 26.09). So was "therapeuticAreas" ("id") on
a disease. Both are saved in fixtures/gene_evidence/.
"""

import collections
import contextlib
import contextvars
import datetime
import json
import logging
import os
import pathlib
import threading
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Set, Tuple
from urllib.parse import urlsplit, urlunsplit

import requests
from requests.adapters import HTTPAdapter

from moonlight import abbreviations, cache, correction_ids, ot_copy
from moonlight.records import (
    STAGE_ORDER,
    Disease,
    Medicine,
    MedicineForm,
    Path,
    Target,
    stronger_stage,
)

URL = "https://api.2612.platform.opentargets.org/graphql"  # ticket OT2: the pinned 26.12 address (the old address ends 31 Jan 2027)
TIMEOUT_SECONDS = 30
SEARCH_SIZE = 10
VERSION_CHECK_SECONDS = 3600  # a long-running program reads the version again after this
# Kashish's decision, 2026-11-12. Open Targets sometimes gives a short
# answer to "which medicines act on this protein?", with reports missing.
# So that question is asked twice, and a third time only if the first two
# answers differ. "Which medicines are on this disease's own list?" is the
# same kind of question, so it is asked the same way (ticket 5.3). The answer with the most clinical reports is kept, and
# only then is it saved. The medicines must be the same in every answer.
# If they are not, Moonlight stops and saves nothing.
ASKS_AT_FIRST = 2
ASKS_AT_MOST = 3
# Kashish's decision, 2026-11-13. A saved Open Targets answer has a use-by
# date of one day, like milk. An older one is not used and is asked for
# fresh. So a short answer saved by mistake can only stay for a day.
USE_BY_SECONDS = 24 * 60 * 60

VERSION_QUERY = """
query DataVersion {
  meta { dataVersion { year month iteration } }
}
"""

SEARCH_QUERY = """
query DiseaseSearch($text: String!, $size: Int!) {
  search(queryString: $text, entityNames: ["disease"], page: {index: 0, size: $size}) {
    total
    hits {
      id
      entity
      name
      category
      object { ... on Disease { synonyms { relation terms } } }
    }
  }
}
"""

# Kashish's decision, 2026-11-13. Measurements are hidden from the list of
# matches. Open Targets says which entries they are: each search hit has a
# "category" list (its groups), and a measurement's list holds this word.
# Nothing is guessed from the name or the id.
# Kashish's decisions, 2026-11-16 (ticket 5.9). Open Targets files some real
# diseases, multiple sclerosis for one, under "measurement" as well as under
# disease groups. So a match is hidden only when "measurement" is its ONLY
# group. And a match whose name, or exact "also called" name, is exactly
# what the person typed is never hidden and always comes first.
MEASUREMENT = "measurement"
# The group of "also called" names that mean exactly the same disease.
EXACT_SYNONYM = "hasExactSynonym"

# Kashish's decision, 2026-11-15. If any country took a medicine off the
# shelves, Moonlight leaves it out. Open Targets keeps this in a list called
# "drugWarnings". Each warning has a "warningType". Only this type counts.
# The other type seen, "Black Box Warning", is not a withdrawal.
WITHDRAWN = "withdrawn"  # compared in small letters

_log = logging.getLogger(__name__)


# Ticket 3.23. Open Targets 26.09 gives some salt forms no parentMolecule
# (error E52, thread 2106). moonlight/salt_parents.json is a hand list:
# {"<salt id>": {"parent": "<parent id>", "parent_name": "...", "source": "...",
#                "date": "..."}}.
# A drug with no parentMolecule whose id is on it is treated as a form of that
# parent. Ticket FOLD1: the walk then goes on to the top, so a parent that is
# itself on the list (Open Targets' parent or the list's) folds further up.
# Ticket 3.24. "parent_name" is the medicine's name as its label writes it.
# When no Open Targets row names the parent, the family is named parent_name,
# never the salt's name.
SALT_PARENTS_FILE = pathlib.Path(__file__).resolve().parent / "salt_parents.json"
_SALT_PARENTS: Optional[Dict[str, dict]] = None
SALT_ROW_KEYS = {"parent", "parent_name", "source", "date"}  # ticket 3.24 added parent_name


def _salt_parents() -> Dict[str, dict]:
    """The one place the salt list is read. Tests replace this."""
    global _SALT_PARENTS
    if _SALT_PARENTS is None:
        found = json.loads(SALT_PARENTS_FILE.read_text(encoding="utf-8"))
        if not isinstance(found, dict):
            raise ValueError("salt_parents.json must hold an object.")
        for salt_id, row in found.items():
            # "id" (C-001) is allowed. The four salt fields are still required.
            body = correction_ids.without_id(row) if isinstance(row, dict) else row
            if not isinstance(body, dict) or set(body) != SALT_ROW_KEYS \
                    or not all(isinstance(body[key], str) and body[key].strip() for key in body):
                raise ValueError(
                    f"A salt row needs parent, parent_name, source and date: {salt_id!r}")
        _SALT_PARENTS = found
    return _SALT_PARENTS


# Ticket DEUT1 (Shreshth, MAIN 13, 13 Dec 2026). moonlight/SOURCES.md: "Deuterated forms
# are separate ingredients." Open Targets 26.12 files some deuterated forms as
# a form (childMolecule) of the plain medicine, so they were folded into it:
# deucrictibant's trials showed under crictibant. moonlight/deuterated_forms.json
# is a hand list of the deuterated forms that stand on their own:
# {"<deuterated id>": {"name": "...", "open_targets_parent": "<id>",
#                      "parent_name": "...", "source": "...", "date": "..."}}.
# An id on it has no parent, and is never counted as a form of its Open Targets
# parent. Like a twin with their own seat in class: same family tree, own desk.
DEUTERATED_FILE = pathlib.Path(__file__).resolve().parent / "deuterated_forms.json"
_DEUTERATED: Optional[Dict[str, dict]] = None
DEUTERATED_ROW_KEYS = {"name", "open_targets_parent", "parent_name", "source", "date"}


def _deuterated_forms() -> Dict[str, dict]:
    """The one place the deuterated list is read. Tests replace this."""
    global _DEUTERATED
    if _DEUTERATED is None:
        found = json.loads(DEUTERATED_FILE.read_text(encoding="utf-8"))
        forms = found.get("forms") if isinstance(found, dict) else None
        if not isinstance(forms, dict):
            raise ValueError("deuterated_forms.json must hold an object under \"forms\".")
        for drug_id, row in forms.items():
            if not (isinstance(drug_id, str) and drug_id.startswith("CHEMBL")
                    and isinstance(row, dict) and set(row) == DEUTERATED_ROW_KEYS
                    and all(isinstance(row[key], str) and row[key].strip() for key in row)):
                raise ValueError(f"A deuterated_forms.json row is not written as agreed: {drug_id!r}")
        _DEUTERATED = forms
    return _DEUTERATED


def forget_deuterated_forms() -> None:
    """Drop the cached list. Tests that point the list elsewhere call this."""
    global _DEUTERATED
    _DEUTERATED = None


def own_ingredient(drug_id: Optional[str]) -> bool:
    """True for a deuterated form on deuterated_forms.json (ticket DEUT1)."""
    return bool(drug_id) and drug_id in _deuterated_forms()


def _children(drug: dict) -> Optional[list]:
    """A drug's childMolecules without the deuterated forms that stand on their
    own (ticket DEUT1). None stays None: the answer did not say its forms."""
    children = drug.get("childMolecules")
    if children is None:
        return None
    return [child for child in children if not own_ingredient((child or {}).get("id"))]


def _parent_molecule(drug: dict) -> Optional[dict]:
    """Open Targets' parentMolecule, or None for a deuterated form on the
    list (ticket DEUT1): it is its own medicine."""
    if own_ingredient(drug.get("id")):
        return None
    return drug.get("parentMolecule") or None


def _hand_step(drug_id: str) -> Optional[dict]:
    """The hand list's parent of one id, named as its label writes it (ticket 3.24)."""
    row = _salt_parents().get(drug_id)
    if row:
        return {"id": row["parent"], "name": row["parent_name"]}
    return None


def _parent_of(drug: dict) -> Optional[dict]:
    """The medicine this drug is a form of, at the top: None if it is not a form.

    Ticket FOLD1 (Kashish, 3 Dec: salts and esters are the same medicine).
    Each step takes Open Targets' own parent first, else the hand list's
    parent, named as its label writes it (ticket 3.24). Steps repeat until
    there is no parent, so dexamethasone sodium phosphate (Open Targets: a
    form of dexamethasone phosphoric acid) reaches dexamethasone (the hand
    list: the ester's parent). A parent already met stops the walk, so a
    loop in the list never hangs. A step met with no row of its own carries
    no parentMolecule, so after Open Targets' one step only the list is read.
    A deuterated form on deuterated_forms.json skips Open Targets' parent and
    takes only the hand list's (tickets DEUT1, DEUT2).
    """
    seen = {drug["id"]}
    top = None
    if own_ingredient(drug["id"]):
        # Ticket DEUT1: a deuterated form on the list is never a form of its Open
        # Targets parent. Ticket DEUT2: it is still joined by the hand list of
        # salt parents, so deuruxolitinib phosphate is a form of deuruxolitinib.
        step = _hand_step(drug["id"])
    else:
        step = drug["parentMolecule"] or _hand_step(drug["id"])
    while step and step["id"] not in seen:
        seen.add(step["id"])
        top = step
        if own_ingredient(step["id"]):
            break  # ticket DEUT1: the walk stops at a deuterated form
        step = step.get("parentMolecule") or _hand_step(step["id"])
    return top


def _hand_top(drug_id: str) -> Optional[str]:
    """The id the hand list alone folds this id into, at the top; None if it is
    not on the list. The same walk as _parent_of, with the same loop stop."""
    top = _parent_of({"id": drug_id, "parentMolecule": None})
    return top["id"] if top else None


def _reached_by_hand(drug: dict, parent: Optional[dict]) -> bool:
    """True when the top was reached through the hand list at some step: it is
    not simply Open Targets' own parent of this drug (ticket 3.24's case, and
    FOLD1's ester-of-a-listed-ester)."""
    return bool(parent) and parent is not drug["parentMolecule"]

DISEASE_QUERY = """
query DiseaseRecord($diseaseId: String!) {
  disease(efoId: $diseaseId) { id name description synonyms { relation terms } }
}
"""

# Ticket 2.12. One sheet up and one sheet down. "parents" and "children" are
# the direct ones only. "ancestors" and "descendants" go further and are not
# asked for.
FAMILY_QUERY = """
query DiseaseFamily($diseaseId: String!) {
  disease(efoId: $diseaseId) {
    id
    name
    parents { id name }
    children { id name }
  }
}
"""

TARGETS_QUERY = """
query AssociatedTargets($diseaseId: String!, $size: Int!) {
  disease(efoId: $diseaseId) {
    id
    therapeuticAreas { id }
    associatedTargets(page: {index: 0, size: $size}) {
      count
      rows {
        score
        datatypeScores { id score }
        target { id approvedSymbol approvedName functionDescriptions }
      }
    }
  }
}
"""

TARGET_DRUGS_QUERY = """
query TargetDrugs($targetId: String!) {
  target(ensemblId: $targetId) {
    id
    drugAndClinicalCandidates {
      count
      rows {
        drug {
          id
          name
          maximumClinicalStage
          drugWarnings { warningType }
          parentMolecule { id name drugWarnings { warningType } }
          childMolecules { id name drugWarnings { warningType } }
          mechanismsOfAction {
            rows {
              actionType
              targets { id }
            }
          }
          indications {
            rows { maxClinicalStage disease { id } }
          }
        }
        clinicalReports { url }
      }
    }
  }
}
"""

# Ticket 5.3. Open Targets' own list of medicines for a disease. Each row is
# one medicine form, and "maxClinicalStage" on the row is how far that form
# got for THIS disease. "maximumClinicalStage" on the drug is how far it got
# for any disease.
# Ticket 2.13. Each report is one receipt. "clinicalStage" on the report says
# what kind: "APPROVAL" for an approval record, a phase word for a trial.
# Adding it changed the question's words, so an answer saved for the old
# question is filed under another name and is never read for this one.
# Ticket 2.17. "source" on the report says who wrote the receipt: a
# regulator like "DailyMed", or a second-hand list like "TTD". The same
# goes for this change: old saved answers are never read for the new words.
DISEASE_DRUGS_QUERY = """
query DiseaseDrugs($diseaseId: String!) {
  disease(efoId: $diseaseId) {
    id
    drugAndClinicalCandidates {
      count
      rows {
        maxClinicalStage
        drug {
          id
          name
          maximumClinicalStage
          drugWarnings { warningType }
          parentMolecule { id name drugWarnings { warningType } }
          childMolecules { id name drugWarnings { warningType } }
        }
        clinicalReports { url clinicalStage source }
      }
    }
  }
}
"""
APPROVAL = "APPROVAL"  # the stage word for "approved", in both stage fields
# Ticket 2.31. The stage word of a withdrawal report, letter for letter. It
# is a different field from the old flag above (a "Withdrawn" warning).
WITHDRAWAL = "WITHDRAWAL"

# Ticket 2.17, Kashish's decisions of 18 Nov. The Open Targets team told us
# which values of "source" are regulators: the offices that approve
# medicines. An approval report from one of these is a regulator record.
# Compared letter for letter. Nothing that only looks like one counts.
REGULATOR_SOURCES = ("DailyMed", "FDA", "EMA Human Drugs", "PMDA")
# Every value met so far: the regulators, the two second-hand lists the
# team named ("TTD", "ATC"), and three more met in the study of 124
# diseases. None of the others is a regulator. A value that is not here is
# new to Moonlight: it does not count as a regulator either, and it is
# written in the log so Kashish can be told.
# Ticket G9 (Kashish, decision 8, 3 Dec 2026): "EMA", letter for letter, is a
# source Moonlight has met. It is not in REGULATOR_SOURCES: the regulator
# value is "EMA Human Drugs". No page words change.
KNOWN_SOURCES = REGULATOR_SOURCES + ("TTD", "ATC", "ClinicalTrials.gov", "USAN", "INN", "EMA")
# Ticket 3.11. The source value of a report that is a study in the trials
# register, letter for letter (read from fixtures/labels_read/2.49/). A TTD
# report with a trial stage is a drug page, not a study, so it is not this.
STUDY_SOURCE = "ClinicalTrials.gov"

# The two "which medicines?" questions. Both are asked twice, see below.
MEDICINE_QUERIES = (TARGET_DRUGS_QUERY, DISEASE_DRUGS_QUERY)

# Ticket 3.37. Open Targets is moving to a new API (staging showed it on
# 2026-11-29, see STAGING_REPORT.md of ticket 3.36). Moonlight works on both.
# Which one is answering is read once per data version, from the version
# question (see data_version). The OLD API gets every query text above, word
# for word. The NEW API gets the same texts with these changes, all read from
# fixtures/new_api_3_37/ (the staging schema and saved answers):
#   1. "iteration" is gone from the version; "revision" took its place.
#   2. "datatypeScores" is gone; "datasourceScores" is asked for instead.
#   3. "drugWarnings" is a page {count rows} with a page of its own whose
#      default size is 10. Moonlight asks for 100 and "count", and pages each
#      list until its rows equal its count (see _complete_warnings).
#   4. "drugAndClinicalCandidates" takes "page" and "sort". Without "page" it
#      silently gives 10 rows, so every page is asked for until the rows
#      read equal "count" (see _send_every_page).
OLD_API = "old"
NEW_API = "new"
NEW_VERSION_TEXT = """
query DataVersion {
  meta { dataVersion { year month revision } }
}
"""
# Open Targets' own list of which source belongs to which kind of evidence.
# Asked once per data version, on the new API only.
SOURCES_TEXT = """
query AssociationDatasources {
  associationDatasources { datasource datatype }
}
"""
# The sort Moonlight asks for on the new API. Fixed and written out, so a
# change of Open Targets' default cannot change the order or break paging:
# staging's own default (strongest stage first, then most clinical reports,
# both from the staging schema answer) plus the drug name, A to Z, so that
# two rows can never swap places between pages. Moonlight names a family
# after the form Open Targets mentions first, so this order decides it.
NEW_API_SORT = (
    "[{key: MAX_CLINICAL_STAGE, direction: DESCENDING}, "
    "{key: CLINICAL_REPORT_COUNT, direction: DESCENDING}, "
    "{key: DRUG_NAME, direction: ASCENDING}]"
)
# The sizes tried, biggest first: (medicine rows per page, warnings per page).
# Staging counts the two together when it judges a question's complexity
# (ticket 3.36, STAGING_REPORT.md sections 5 and 6): 100 medicines with 100
# warnings was accepted for all 11 diseases; 1000 medicines with 100 warnings
# was refused. So Moonlight starts at the proven (100, 100) and, when a size
# is refused ("Query is too complex."), goes down the list. A refused size is
# not tried again in this run.
NEW_API_SIZES = ((100, 100), (50, 50), (25, 25), (10, 10))
TOO_COMPLEX = "Query is too complex."


def _swap(text: str, old: str, new: str, times: int = -1) -> str:
    if old not in text:
        raise AssertionError(f"new-API change did not apply: {old!r}")
    return text.replace(old, new, times)


def for_new_api(query: str, warnings: int = NEW_API_SIZES[0][1]) -> str:
    """The text of an old question, changed for the new API (see above).
    "warnings" is how many warnings one page of a drug's warnings holds."""
    if "datatypeScores { id score }" in query:
        query = _swap(query, "datatypeScores { id score }", "datasourceScores { id score }")
    if "drugWarnings { warningType }" in query:
        query = _swap(query, "drugWarnings { warningType }",
                      f"drugWarnings(page: {{index: 0, size: {warnings}}}) {{ count rows {{ warningType }} }}")
    if "drugAndClinicalCandidates {" in query:
        # The first ") {" is the end of the operation's variable list.
        query = _swap(query, ") {", ", $page: Page!) {", 1)
        query = _swap(query, "drugAndClinicalCandidates {",
                      f"drugAndClinicalCandidates(page: $page, sort: {NEW_API_SORT}) {{")
    return query



class FetchError(RuntimeError):
    """Open Targets answered, but with an error instead of data."""


class AnswersDisagree(FetchError):
    """Asked the same question again, Open Targets named different medicines."""


# The most questions Moonlight asks Open Targets at the same time (ticket 3.6a).
# engine.py reads this number as AT_ONCE. Grok's speed study of 25 Nov: 5 at a
# time took 14.1 s for about 50 calls, 15 took 5.5 s, 25 took 2.7 s, no failures.
AT_ONCE = 15

# One connection to Open Targets, opened once and used for every call.
# The pool keeps one lane for each question asked at once, so no lane is opened
# and thrown away (the default keeps only 10). No retries are added.
_session = requests.Session()
_session.mount("https://", HTTPAdapter(pool_connections=1, pool_maxsize=AT_ONCE))

_version: Optional[str] = None
_api: Optional[str] = None  # OLD_API or NEW_API, read together with _version
_size_step = 0  # which of NEW_API_SIZES is in use
_version_read_at = 0.0
_version_lock = threading.Lock()
_turn = threading.local()  # see started()


def _send(body: dict) -> dict:
    """The one place Moonlight talks to Open Targets. Tests replace this."""
    response = _session.post(URL, json=body, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json()


def data_version() -> str:
    """The Open Targets data release, read from the API. Like "26.09".

    It is read once and remembered, because every saved result is filed
    under it. A program that runs for a long time reads it again every hour.
    """
    global _version, _version_read_at, _api
    with _version_lock:
        now = time.monotonic()
        if _version is None or now - _version_read_at > VERSION_CHECK_SECONDS:
            answer = _send({"query": VERSION_QUERY, "variables": {}})
            if answer.get("errors") or not answer.get("data"):
                # Ticket 3.37. The old question has no answer: ask the new
                # one. If neither shape answers, nothing is guessed.
                answer = _send({"query": NEW_VERSION_TEXT, "variables": {}})
                if answer.get("errors") or not answer.get("data"):
                    raise FetchError(f"Open Targets did not give its data version: {answer}")
                shape, last = NEW_API, "revision"
            else:
                shape, last = OLD_API, "iteration"
            version = answer["data"]["meta"]["dataVersion"]
            parts = [version["year"], version["month"], version[last]]
            _version = ".".join(str(part) for part in parts if part)
            _api = shape
            _version_read_at = now
        return _version


def remembered_version() -> Optional[str]:
    """The data version if it was read less than an hour ago, else None.

    Ticket 3.6. Never asks Open Targets and changes nothing: it only looks at
    what data_version() already remembers. api.py uses it to file a finished
    page under the version without making a call of its own.
    """
    with _version_lock:
        if _version is not None and time.monotonic() - _version_read_at <= VERSION_CHECK_SECONDS:
            return _version
        return None


def forget_version() -> None:
    """Forget the data version, so the next question reads it again."""
    global _version, _api, _size_step
    with _version_lock:
        _version = None
        _api = None
        _size_step = 0


def _is_good(answer: dict) -> bool:
    return not answer.get("errors") and answer.get("data") is not None


def _rows(answer: dict) -> List[dict]:
    """The medicine rows of an answer, about a protein or about a disease."""
    asked_about = answer["data"].get("target") or answer["data"].get("disease") or {}
    return (asked_about.get("drugAndClinicalCandidates") or {}).get("rows") or []


def _report_count(answer: dict) -> int:
    """How many clinical reports a "which medicines?" answer holds."""
    return sum(len(row.get("clinicalReports") or []) for row in _rows(answer))


def _medicine_ids(answer: dict) -> List[str]:
    """The id of every medicine form in the answer, sorted."""
    return sorted((row.get("drug") or {}).get("id") or "" for row in _rows(answer))


def _send_keeping_the_fullest(body: dict, send=None) -> dict:
    """Ask twice. Ask a third time only if the first two answers differ.
    Keep the answer with the most clinical reports in total.

    If two answers are equally full, the earlier one is kept. An answer
    that is an error is handed straight back. If the answers do not hold
    the same medicines, AnswersDisagree is raised and nothing is saved.
    """
    answers: List[dict] = []
    while len(answers) < ASKS_AT_MOST:
        answer = (send or _send)(body)
        if not _is_good(answer):
            return answer
        answers.append(answer)
        if _medicine_ids(answer) != _medicine_ids(answers[0]):
            raise AnswersDisagree(
                "Open Targets gave different medicines for the same question "
                f"({body['variables']}). Nothing was saved. Please tell Kashish."
            )
        if len(answers) == ASKS_AT_FIRST and answers[0] == answers[1]:
            break
    return max(answers, key=_report_count)  # max keeps the earliest of equals


def _post_json(body: dict) -> dict:
    """One question for Open Targets: from the saved results if it is there
    and not past its use-by date, from the network if not. Only good answers
    are saved. Tests replace this.
    """
    version = data_version()
    # Ticket 3.37. On the new API the question is asked with the new text; the
    # saved answer is filed under that text, so old and new never mix.
    on_new_api = _api == NEW_API
    key = body
    if on_new_api:
        # Filed under the new text at the first sizes, whatever size is in use.
        key = {"query": for_new_api(body["query"]), "variables": body["variables"]}
    # Ticket CL5. What a visitor typed is never written to disk or Firestore.
    # A search is kept in memory only, with a size limit.
    searching = body["query"] == SEARCH_QUERY
    if searching:
        saved = _searches_load(version, key)
    else:
        saved = cache.load("open-targets", version, key, max_age_seconds=USE_BY_SECONDS)
    if saved is not None:
        return saved
    if on_new_api:
        answer = _send_keeping_the_fullest(body, _send_new_api) \
            if "drugAndClinicalCandidates" in body["query"] else _send_new_api(body)
    elif body["query"] in MEDICINE_QUERIES:
        answer = _send_keeping_the_fullest(body)
    else:
        answer = _send(body)
    if _is_good(answer):
        if searching:
            _searches_save(version, key, answer)
        else:
            cache.save("open-targets", version, key, answer)
    return answer


# Ticket CL5. Search answers, in memory only: (version, question) -> (answer,
# when kept). Oldest-used goes first once SEARCH_MEMORY_LIMIT are kept.
SEARCH_MEMORY_LIMIT = 500
_searches: "collections.OrderedDict[str, tuple]" = collections.OrderedDict()
_searches_lock = threading.Lock()


def _searches_key(version: str, key: dict) -> str:
    # The cache folder is in the key, as in cache.py, so a test or a run that
    # points at another folder never sees these answers.
    return str(cache.folder()) + "\n" + version + "\n" + json.dumps(key, sort_keys=True)


def _searches_load(version: str, key: dict):
    place = _searches_key(version, key)
    with _searches_lock:
        found = _searches.get(place)
        if found is None:
            return None
        if time.time() - found[1] > USE_BY_SECONDS:
            del _searches[place]
            return None
        _searches.move_to_end(place)
        return found[0]


def _searches_save(version: str, key: dict, answer: dict) -> None:
    with _searches_lock:
        _searches[_searches_key(version, key)] = (answer, time.time())
        _searches.move_to_end(_searches_key(version, key))
        while len(_searches) > SEARCH_MEMORY_LIMIT:
            _searches.popitem(last=False)


def forget_searches() -> None:
    with _searches_lock:
        _searches.clear()


def searches_kept() -> int:
    with _searches_lock:
        return len(_searches)


class _TooComplex(Exception):
    pass


def _send_checked(body: dict) -> dict:
    answer = _send(body)
    if TOO_COMPLEX in [str(error.get("message")) for error in answer.get("errors") or ()]:
        raise _TooComplex()
    return answer


def _asked_page(body: dict, index: int, size: int) -> dict:
    return _send_checked({"query": body["query"],
                          "variables": {**body["variables"], "page": {"index": index, "size": size}}})


def _read_pages(body: dict, size: int) -> dict:
    """Every page of a "which medicines?" answer, as one answer. FetchError
    unless the rows read equal "count" and every medicine form is there once."""
    first = _asked_page(body, 0, size)
    if not _is_good(first):
        return first
    asked_about = first["data"].get("target") or first["data"].get("disease")
    if asked_about is None:
        return first  # not known: the same answer as the old API gives
    count = asked_about["drugAndClinicalCandidates"]["count"]
    rows: List[dict] = list(asked_about["drugAndClinicalCandidates"]["rows"] or [])
    index = 0
    while len(rows) < count:
        index += 1
        page = _asked_page(body, index, size)
        if not _is_good(page):
            return page
        node = page["data"].get("target") or page["data"].get("disease") or {}
        candidates = node.get("drugAndClinicalCandidates") or {}
        got = candidates.get("rows") or []
        if candidates.get("count") != count or not got:
            raise FetchError(
                f"Open Targets gave {len(rows)} of {count} medicine rows and then page "
                f"{index} did not continue the list ({body['variables']}). Nothing was saved.")
        rows.extend(got)
    ids = [row["drug"]["id"] for row in rows if row.get("drug")]
    if len(rows) != count or len(ids) != len(set(ids)):
        raise FetchError(
            f"Open Targets gave {len(rows)} medicine rows for a count of {count}, or one "
            f"twice ({body['variables']}). Nothing was saved.")
    asked_about["drugAndClinicalCandidates"]["rows"] = rows
    return first


WARNINGS_TEXT = (
    "query Warnings($id0: String!, $page: Page!) "
    "{ id0: drug(chemblId: $id0) { id drugWarnings(page: $page) { count rows { warningType } } } }"
)


def _molecules_with_warnings(node) -> List[dict]:
    """Every drug, parent or child form in the answer that carries a page of warnings."""
    found: List[dict] = []
    if isinstance(node, dict):
        if node.get("id") and isinstance(node.get("drugWarnings"), dict):
            found.append(node)
        for value in node.values():
            found.extend(_molecules_with_warnings(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(_molecules_with_warnings(item))
    return found


def _complete_warnings(answer: dict, size: int) -> None:
    """Ticket 3.37, new API. Page each drug's warnings until its rows equal its
    count, on the drug, its parent and its child forms. The answer is changed
    in place. FetchError if a list never reaches its count."""
    short: Dict[str, List[dict]] = {}
    for molecule in _molecules_with_warnings(answer.get("data")):
        page = molecule["drugWarnings"]
        if page.get("rows") is not None and (page.get("count") or 0) > len(page["rows"]):
            short.setdefault(molecule["id"], []).append(molecule)
    for drug_id, molecules in short.items():
        page = molecules[0]["drugWarnings"]
        count, rows = page["count"], list(page["rows"])
        index = 0
        while len(rows) < count:
            index += 1
            got = _send_checked({"query": WARNINGS_TEXT, "variables": {
                "id0": drug_id, "page": {"index": index, "size": size}}})
            drug = ((got.get("data") or {}).get("id0") or {}).get("drugWarnings") or {}
            if got.get("errors") or drug.get("count") != count or not drug.get("rows"):
                raise FetchError(
                    f"Open Targets gave {len(rows)} of {count} warnings for {drug_id} and "
                    f"then page {index} did not continue the list. Nothing was saved.")
            rows.extend(drug["rows"])
        if len(rows) != count:
            raise FetchError(f"Open Targets gave {len(rows)} warnings for a count of {count} "
                             f"for {drug_id}. Nothing was saved.")
        for molecule in molecules:
            molecule["drugWarnings"] = {"count": count, "rows": rows}


def _send_new_api(body: dict) -> dict:
    """Ticket 3.37, new API only. Ask the new text, page by page when the
    question has medicine rows, then page the warnings. A size that is refused
    as too complex is left and the next smaller one is tried, from the
    start; when none is left, FetchError."""
    global _size_step
    while True:
        rows_size, warnings_size = NEW_API_SIZES[_size_step]
        new = {"query": for_new_api(body["query"], warnings_size), "variables": body["variables"]}
        try:
            if "drugAndClinicalCandidates" in new["query"]:
                answer = _read_pages(new, rows_size)
            else:
                answer = _send_checked(new)
            if _is_good(answer):
                _complete_warnings(answer, warnings_size)
            return answer
        except _TooComplex:
            if _size_step + 1 >= len(NEW_API_SIZES):
                raise FetchError(
                    "Open Targets refused even the smallest page of medicines as too complex.")
            _size_step += 1


def started(tell) -> None:
    """Ask to be told when this thread next begins a question.

    tell is called once, with nothing, at that moment. The engine uses it to
    start several proteins in order: the next one sets off as soon as this
    one has begun.
    """
    _turn.tell = tell


def _tell_started() -> None:
    tell = getattr(_turn, "tell", None)
    if tell is not None:
        _turn.tell = None
        tell()


# ---- ticket P3: the copy or live, chosen once per page ----

COPY = "copy"
LIVE = "live"
# The page's choice, for every question asked while the page is built. Lanes
# (engine._in_lanes) carry it into their threads. None outside a page: then
# each question is decided by its own disease.
_page_source: contextvars.ContextVar = contextvars.ContextVar("moonlight_page_source", default=None)


def choose(disease_id: str) -> str:
    """COPY when Moonlight's copy holds this disease, LIVE when it does not
    (or there is no copy). Going live is written in the log once."""
    return COPY if ot_copy.holds(disease_id) else LIVE


@contextlib.contextmanager
def page(disease_id: str):
    """Build one disease's page from one place. Inside it, every question the
    copy can answer is answered from the copy if the copy holds THIS disease,
    and live if it does not: for the disease itself and for its parents and
    children alike. Yields COPY or LIVE."""
    token = _page_source.set(choose(disease_id))
    try:
        yield _page_source.get()
    finally:
        _page_source.reset(token)


def page_source() -> Optional[str]:
    """COPY or LIVE inside page(), None outside it."""
    return _page_source.get()


def _uses_copy(disease_id: str) -> bool:
    chosen = _page_source.get()
    return (chosen or choose(disease_id)) == COPY and ot_copy.current() is not None


def _ask_about(disease_id: str, query: str, variables: dict, local) -> dict:
    """One of the three questions the copy answers: from the copy (local())
    when this page uses it, else _ask exactly as before."""
    if not _uses_copy(disease_id):
        return _ask(query, variables)
    _tell_started()
    return local(ot_copy.current())


def _ask(query: str, variables: dict) -> dict:
    """Send one question and hand back the "data" part of the answer."""
    _tell_started()
    answer = _post_json({"query": query, "variables": variables})
    if answer.get("errors"):
        raise FetchError(f"Open Targets returned errors: {answer['errors']}")
    data = answer.get("data")
    if data is None:
        raise FetchError("Open Targets returned no data.")
    return data


@dataclass(frozen=True)
class Match:
    """One search match and Open Targets' exact "also called" names for it."""

    disease: Disease
    also_called: Tuple[str, ...]
    # Ticket 3.47. The hand-list abbreviation that was typed to find this
    # entry, e.g. "DCMP". None for every other match.
    abbreviation: Optional[str] = None


def _exact_terms(groups: Optional[List[dict]]) -> Tuple[str, ...]:
    """The names in the group Open Targets calls exact, word for word and
    in its order. () if there is no such group, or no groups at all."""
    names: List[str] = []
    for group in groups or []:
        if group["relation"] == EXACT_SYNONYM:
            names.extend(group["terms"])
    return tuple(names)


def _exact_names(hit: dict) -> Tuple[str, ...]:
    """The names Open Targets says mean exactly this disease. () if none."""
    return _exact_terms((hit.get("object") or {}).get("synonyms"))


def plain_words(text: str) -> str:
    """Words in small letters with single spaces, for comparing."""
    return " ".join(text.split()).casefold()


def _only_a_measurement(hit: dict) -> bool:
    """Is "measurement" the hit's only group? No groups at all means no."""
    return set(hit.get("category") or []) == {MEASUREMENT}


def _is_what_was_typed(text: str, match: Match) -> bool:
    """Is the entry's name, or one of its exact "also called" names, exactly
    the words typed? Capitals and spaces at the ends do not count."""
    wanted = plain_words(text)
    names = (match.disease.name, *match.also_called)
    return bool(wanted) and wanted in [plain_words(name) for name in names]


# Ticket 3.60. Open Targets' search gives zero hits for "fragile X", though
# "fragile X syndrome" finds the disease. Only when it sends zero hits for the
# typed words, they are asked again, once with each ending below, in this
# order. The first answer with a hit is used and goes through the same filters.
# A search with at least one hit is asked once and is never changed.
EMPTY_SEARCH_RETRY_ENDINGS = (" syndrome", " disease")


def _search_answer(text: str) -> dict:
    data = _ask(SEARCH_QUERY, {"text": text, "size": SEARCH_SIZE})
    if data["search"]["hits"]:
        return data
    for ending in EMPTY_SEARCH_RETRY_ENDINGS:
        retry = _ask(SEARCH_QUERY, {"text": text.strip() + ending, "size": SEARCH_SIZE})
        if retry["search"]["hits"]:
            return retry
    return data


def search_matches(text: str) -> List[Match]:
    """Diseases matching the words, each with its exact "also called" names.

    Like a librarian's pile of books. A book is left off the pile only if
    its ONLY shelf is "measurement". The book whose title, or exact "also
    called" title, is exactly what the person asked for is never left off,
    and goes on top. Every other book stays in the order Open Targets
    ranked it.

    An answer saved before 2026-11-13 has no "category" and no "object".
    Then nothing is hidden and there are no "also called" names.
    """
    data = _search_answer(text)
    # Ticket 3.47 (W34). Typed exactly an abbreviation on the hand list: that
    # disease is first. Nothing else about the search changes.
    short = abbreviations.entry_for(text)
    listed = fetch_disease(short.disease_id) if short else None
    typed: List[Match] = []
    others: List[Match] = []
    for hit in data["search"]["hits"]:
        if hit["entity"] != "disease":
            continue
        match = Match(
            disease=Disease(id=hit["id"], name=hit["name"]), also_called=_exact_names(hit)
        )
        if listed is not None and hit["id"] == listed.id:
            continue  # it goes first, once
        if _is_what_was_typed(text, match):
            typed.append(match)
        elif not _only_a_measurement(hit):
            others.append(match)
    if listed is not None:
        first = Match(disease=Disease(id=listed.id, name=listed.name),
                      also_called=listed.also_called, abbreviation=short.abbreviation)
        return [first] + typed + others
    return typed + others


def search_diseases(text: str) -> List[Disease]:
    """Diseases matching the words: the exact name typed first, then the
    order Open Targets ranks them. Entries that are only measurements are
    left out."""
    return [match.disease for match in search_matches(text)]


def fetch_disease(disease_id: str) -> Optional[Disease]:
    """The disease with its description and its exact "also called" names
    filled in. None if the id is not known.

    Both are Open Targets' own words, kept word for word (ticket 5.5).
    Open Targets may send no description at all. Then it stays "", and
    nothing is made up to fill the gap. An answer saved before 2026-11-16
    has no "synonyms". Then there are no "also called" names.
    """
    data = _ask(DISEASE_QUERY, {"diseaseId": disease_id})
    record = data["disease"]
    if record is None:
        return None
    return Disease(
        id=record["id"],
        name=record["name"],
        description=(record["description"] or "").strip(),
        also_called=_exact_terms(record.get("synonyms")),
    )


@dataclass(frozen=True)
class Family:
    """A disease's direct parents and direct children, in Open Targets' order."""

    parents: Tuple[Disease, ...]
    children: Tuple[Disease, ...]


# Ticket CORR8c (MAIN 13, 13 Dec 2026). A signed row drops one direct step from the
# Family after it comes back, for the saved copy and for a live answer alike. The
# sqlite is not rewritten. sort_into_tabs is not changed. An unsigned row cuts nothing.
TREE_CUTS_FILE = pathlib.Path(__file__).resolve().parent / "tree_cuts.json"
TREE_CUT_KEYS = {"id", "child_id", "parent_id", "child_name", "parent_name",
                 "reason", "public", "signed_by", "signed_on"}
TREE_CUT_SIGNER = "Shreshth"
_tree_cuts: Optional[List[dict]] = None


def _read_tree_cuts() -> list:
    """The one place tree_cuts.json is read. Tests replace this."""
    return json.loads(TREE_CUTS_FILE.read_text(encoding="utf-8"))


def check_tree_cuts(rows) -> List[dict]:
    """Every row, signed or not. A row not written as agreed raises ValueError,
    and the list is never half-read: a bad row means no pair from the file is used."""
    if not isinstance(rows, list):
        raise ValueError("tree_cuts.json must hold a list.")
    seen_pairs = set()
    seen_ids = set()
    required = TREE_CUT_KEYS - {"signed_by", "signed_on"}
    for row in rows:
        if not isinstance(row, dict) or set(row) != TREE_CUT_KEYS:
            raise ValueError(f"A tree cut must hold exactly {sorted(TREE_CUT_KEYS)}: {row!r}")
        if not all(isinstance(row[key], str) for key in TREE_CUT_KEYS):
            raise ValueError(f"A tree cut's fields must be text: {row!r}")
        if not all(row[key] and row[key] == row[key].strip() for key in required):
            raise ValueError(
                f"A tree cut needs an id, both diseases, both names, a reason and a public line: {row!r}")
        if row["signed_by"] != row["signed_by"].strip() or row["signed_on"] != row["signed_on"].strip():
            raise ValueError(f"A tree cut's signature has stray spaces: {row!r}")
        correction_ids.check_id(row["id"])
        if bool(row["signed_by"]) != bool(row["signed_on"]):
            raise ValueError(f"A tree cut is signed with both a name and a day: {row!r}")
        if row["signed_by"]:
            if row["signed_by"] != TREE_CUT_SIGNER:
                raise ValueError(f"Only {TREE_CUT_SIGNER} signs tree_cuts.json: {row!r}")
            datetime.date.fromisoformat(row["signed_on"])
        pair = (row["child_id"], row["parent_id"])
        if pair in seen_pairs:
            raise ValueError(f"tree_cuts.json names the same pair twice: {pair!r}")
        if row["id"] in seen_ids:
            raise ValueError(f"tree_cuts.json uses the same id twice: {row['id']!r}")
        seen_pairs.add(pair)
        seen_ids.add(row["id"])
    return rows


def tree_cuts() -> List[dict]:
    """Every row of moonlight/tree_cuts.json. A bad file raises, and nothing is cached."""
    global _tree_cuts
    if _tree_cuts is None:
        _tree_cuts = check_tree_cuts(_read_tree_cuts())
    return _tree_cuts


def forget_tree_cuts() -> None:
    """Drop the cached cut list. Tests that point the reader elsewhere call this."""
    global _tree_cuts
    _tree_cuts = None


def signed_tree_cuts() -> Set[Tuple[str, str]]:
    """(child_id, parent_id) for each row Shreshth has signed. An empty signature adds nothing."""
    return {(row["child_id"], row["parent_id"]) for row in tree_cuts() if row["signed_by"]}


def _cut_family(disease_id: str, family: Family) -> Family:
    """Drop a signed child from this parent's children, and a signed parent from this child's parents."""
    cuts = signed_tree_cuts()
    if not cuts:
        return family
    parents = tuple(entry for entry in family.parents if (disease_id, entry.id) not in cuts)
    children = tuple(entry for entry in family.children if (entry.id, disease_id) not in cuts)
    if len(parents) == len(family.parents) and len(children) == len(family.children):
        return family
    return Family(parents=parents, children=children)


def fetch_family(disease: Disease) -> Family:
    """The entries one step up and one step down from the disease.

    Like the sheet above and the sheets below in a stack of paper. Only
    one step: not grandparents, not grandchildren. No parents and no
    children if the disease is not known, or if the answer does not hold
    those lists. Nothing is guessed.

    Ticket CORR8c: after the answer comes back, a signed row of tree_cuts.json
    drops that child and that parent. The same drop for the copy and for a live
    answer, because both return through here. The sqlite is left as Open Targets
    wrote it.
    """
    data = _ask(FAMILY_QUERY, {"diseaseId": disease.id})
    record = data["disease"] or {}

    def entries(field: str) -> Tuple[Disease, ...]:
        found: Dict[str, Disease] = {}
        for entry in record.get(field) or []:
            if entry["id"] != disease.id:  # never the disease itself
                found.setdefault(entry["id"], Disease(id=entry["id"], name=entry["name"]))
        return tuple(found.values())

    return _cut_family(disease.id, Family(parents=entries("parents"), children=entries("children")))


def kind_scores_from_sources(source_scores: Dict[str, float],
                             kind_of: Dict[str, str]) -> Optional[Tuple[Tuple[str, float], ...]]:
    """Ticket 3.37, new API. Each kind's score, built from its sources' scores.

    Open Targets' page https://platform-docs.opentargets.org/associations ("By
    data type") says a kind's score is a harmonic sum of its sources' scores:
    sorted high to low, term i is score / i squared, divided by the same sum for
    as many ones as there are sources. The sources counted are the ones the
    answer lists for the kind (a listed 0 counts).

    The page also lists "data source weights" (0.2 for Europe PMC, Expression
    Atlas and IMPC, 0.5 for Cancer Biomarkers). They are NOT applied here: the
    source scores the API sends already agree with the kind scores the live API
    sends without them. Checked on the 11 diseases' live answers
    (fixtures/new_api_3_37/live_evidence): all 894 kind scores equal this rule's
    to 1e-9 and all 275 evidence lines are identical; with the weights applied
    only 488 of 894 scores agree.

    Which source belongs to which kind comes only from kind_of (the API's own
    list, never a table of ours). None when nothing can be built without a
    guess: the list is empty, or a source in the answer has no kind in it.
    """
    if not kind_of or any(source not in kind_of for source in source_scores):
        return None
    by_kind: Dict[str, List[float]] = {}
    for source, score in source_scores.items():
        by_kind.setdefault(kind_of[source], []).append(score)
    built = []
    for kind, scores in by_kind.items():
        scores.sort(reverse=True)
        top = sum(score / (place + 1) ** 2 for place, score in enumerate(scores))
        most = sum(1 / (place + 1) ** 2 for place in range(len(scores)))
        built.append((kind, top / most))
    return tuple(built)


def _source_kinds() -> Dict[str, str]:
    """The API's own list: source id -> kind id. {} if it holds nothing."""
    data = _ask(SOURCES_TEXT, {})
    return {entry["datasource"]: entry["datatype"]
            for entry in data.get("associationDatasources") or ()}


def _evidence_scores(row: dict, kind_of: Dict[str, str]) -> Tuple[Tuple[str, float], ...]:
    if "datatypeScores" in row:  # the old API, exactly as before
        return tuple((kind["id"], kind["score"]) for kind in row.get("datatypeScores") or ())
    sources = {entry["id"]: entry["score"] for entry in row.get("datasourceScores") or ()}
    # None (no list, or a source with no kind): no scores, so no line. Never guessed.
    return kind_scores_from_sources(sources, kind_of) or ()


def fetch_targets(disease: Disease, limit: int = 25) -> List[Target]:
    """The proteins most strongly linked to the disease, highest score first."""
    data = _ask_about(disease.id, TARGETS_QUERY, {"diseaseId": disease.id, "size": limit},
                      lambda copy: copy.targets(disease.id, limit))
    if data["disease"] is None:
        return []
    # Ticket 3.1, decision 1 of 25 Nov. The disease's therapeutic areas, on
    # the same answer. Old saved answers do not hold them: then there are none.
    areas = tuple(area["id"] for area in data["disease"].get("therapeuticAreas") or ())
    rows = data["disease"]["associatedTargets"]["rows"]
    # Ticket 3.37. The new API has no kinds, only sources. Its list of which
    # source is which kind is read only if an answer needs it.
    kind_of = _source_kinds() if any(
        "datatypeScores" not in row and row.get("datasourceScores") for row in rows) else {}
    targets = [
        Target(
            id=row["target"]["id"],
            symbol=row["target"]["approvedSymbol"],
            name=row["target"]["approvedName"],
            score=row["score"],
            # Old saved answers do not hold this field: then there are no texts.
            function_texts=row["target"].get("functionDescriptions") or (),
            # Ticket 3.1. Each kind of evidence and its score, as sent. Old
            # saved answers do not hold this field: then there are none.
            evidence_scores=_evidence_scores(row, kind_of),
            disease_areas=areas,
        )
        for row in rows
    ]
    # Rows arrive highest first already. Sorting keeps the promise even if
    # that ever changes; equal scores keep the order they arrived in.
    targets.sort(key=lambda target: target.score, reverse=True)
    return targets


def _disease_stage(drug: dict, disease_id: str) -> Optional[str]:
    """How far this one form got for our disease. None if it has no link."""
    stage = None
    for indication in drug["indications"]["rows"]:
        linked = indication["disease"]
        if linked and linked["id"] == disease_id:
            stage = stronger_stage(stage, indication["maxClinicalStage"])
    return stage


def _action_types_on(drug: dict, target_id: str) -> List[str]:
    """What this form does to OUR target, ignoring its other targets."""
    found = []
    for mechanism in drug["mechanismsOfAction"]["rows"]:
        if any(hit["id"] == target_id for hit in mechanism["targets"]):
            action = mechanism["actionType"]
            if action and action not in found:
                found.append(action)
    return found


def _same_machine_ids(drug: dict, target_id: str) -> List[str]:
    """The other proteins that are pieces of the same machine as OUR target.

    One mechanism row is one machine. If a row lists our target, every other
    target in that row is a piece of the same machine.
    """
    found = []
    for mechanism in drug["mechanismsOfAction"]["rows"]:
        ids = [hit["id"] for hit in mechanism["targets"]]
        if target_id in ids:
            for other in ids:
                if other != target_id and other not in found:
                    found.append(other)
    return found


# Ticket CL6 (AUD1). The WHO ATC index moved from whocc.no to atcddd.fhi.no.
# Open Targets still sends the old host, so the link is pointed straight at the
# new one: same path and query, nothing else changed. Only these two exact
# hosts; a look-alike host, or the old address inside another link, is left alone.
_OLD_ATC_HOSTS = ("www.whocc.no", "whocc.no")
_NEW_ATC_HOST = "atcddd.fhi.no"


def straight_link(url):
    """A report link as Moonlight shows it: a WHO ATC link goes straight to
    atcddd.fhi.no (same path and query); every other link is returned as it is."""
    if not isinstance(url, str) or not url:
        return url
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc.lower() not in _OLD_ATC_HOSTS:
        return url
    return urlunsplit(parts._replace(netloc=_NEW_ATC_HOST))


def _was_withdrawn(drug: dict) -> Optional[bool]:
    """Was this form, the medicine it is a form of, or one of its own
    tablet forms withdrawn in any country?

    True if any of them has a warning of the type "Withdrawn". False if
    Open Targets sent the warnings for all of them and none is a withdrawal.
    None if a warnings list is missing and no withdrawal was found: then
    it is not known, and nothing is guessed.
    """
    told_everything = True
    if drug.get("childMolecules") is None:
        told_everything = False  # no word about its tablet forms
    # Ticket DEUT1: a deuterated form on the list is neither parent nor child here.
    molecules = [drug, _parent_molecule(drug)] + list(_children(drug) or [])
    for molecule in molecules:
        if molecule is None:
            continue  # it is not a form of another medicine
        warnings = molecule.get("drugWarnings")
        if warnings is None:
            told_everything = False
            continue
        if isinstance(warnings, dict):
            # Ticket 3.37, new API: a page {count, rows}. A page that holds
            # fewer rows than its count is not the whole list.
            rows = warnings.get("rows")
            if rows is None:
                told_everything = False
                continue
            if (warnings.get("count") or 0) > len(rows):
                told_everything = False
            warnings = rows
        for warning in warnings:
            if (warning.get("warningType") or "").strip().lower() == WITHDRAWN:
                return True
    return False if told_everything else None


def fetch_paths(disease: Disease, target: Target) -> List[Path]:
    """One Path per medicine family acting on the target.

    A form with a parent joins its parent's family, and the family is named
    after the parent. Families come out in the order Open Targets first
    mentions them. Each form remembers whether it was withdrawn in any
    country. If Open Targets did not say, that is written in the log.
    """
    data = _ask_about(disease.id, TARGET_DRUGS_QUERY, {"targetId": target.id},
                      lambda copy: copy.target_drugs(target.id))
    if data["target"] is None:
        return []

    families: Dict[str, dict] = {}  # family id -> what we have gathered so far
    for row in data["target"]["drugAndClinicalCandidates"]["rows"]:
        drug = row["drug"]
        if drug is None:
            continue
        parent = _parent_of(drug)
        family_id = parent["id"] if parent else drug["id"]
        family = families.setdefault(
            family_id, {"name": None, "forms": [], "actions": [], "sources": [], "machine": []}
        )
        if parent:
            # Named after the parent, even if the parent has no row of its own.
            family["name"] = family["name"] or parent["name"] or drug["name"]
        else:
            family["name"] = drug["name"]

        form = MedicineForm(
            id=drug["id"],
            name=drug["name"],
            best_stage=drug["maximumClinicalStage"],
            disease_stage=_disease_stage(drug, disease.id),
            parent_id=parent["id"] if parent else None,
            withdrawn=_was_withdrawn(drug),
        )
        if parent:
            family["forms"].append(form)
        else:
            family["forms"].insert(0, form)  # the parent itself goes first

        for action in _action_types_on(drug, target.id):
            if action not in family["actions"]:
                family["actions"].append(action)
        for other in _same_machine_ids(drug, target.id):
            if other not in family["machine"]:
                family["machine"].append(other)
        for report in row["clinicalReports"]:
            url = straight_link(report["url"])
            if url and url not in family["sources"]:
                family["sources"].append(url)

    paths = [
        Path(
            medicine=Medicine(name=family["name"], forms=family["forms"]),
            target=target,
            disease=disease,
            action_types=family["actions"],
            score=target.score,
            sources=family["sources"],
            same_machine_ids=sorted(family["machine"]),
        )
        for family in families.values()
    ]
    not_known = sum(1 for path in paths if path.medicine.withdrawn is None)
    if not_known:
        # Said out loud, never guessed. The medicines are counted, not named.
        _log.warning(
            "Open Targets did not say whether %d of the %d medicines acting on %s "
            "were withdrawn. Moonlight could not check them for withdrawal.",
            not_known, len(paths), target.symbol,
        )
    return paths


@dataclass(frozen=True)
class Listed:
    """One medicine family that Open Targets' own list for a disease says is
    approved for that disease.

    forms holds (id, name) for every form of the family on that list, the
    parent first. sources holds the family's report links, each once.

    approval_sources (ticket 2.13) holds only the links of the reports whose
    own stage is approval: the approval receipts. A trial's link is in
    sources but not here. It is empty if the answer did not say each
    report's stage, as answers saved before ticket 2.13 did not: nothing
    is guessed.

    regulator_record (ticket 2.17) answers: does the family, all its forms
    together, have a report whose stage is approval and whose source is one
    of REGULATOR_SOURCES? True: yes. False: none of the family's approval
    reports is a regulator's, or it has no approval report, or it has no
    report of any kind. None: not said. The family HAS reports and none of
    them carries a source value, as in answers saved before ticket 2.17.
    Not said is not the same as no (Kashish, 18 Nov).

    regulator_sources (ticket 2.53) holds the links of approval_sources
    whose own report's source is one of REGULATOR_SOURCES, in the same
    order, each once. Decided by the report's "source" field, never by the
    look of the link.
    """

    id: str  # the id shared by the medicine and its tablet forms
    name: str
    forms: Tuple[Tuple[str, str], ...]
    sources: Tuple[str, ...]
    # Always True from fetch_approved. fetch_withdrawn also hands over
    # families that are only in trials for the disease: then it is False.
    approved: bool = True
    approval_sources: Tuple[str, ...] = ()
    regulator_record: Optional[bool] = None
    # Ticket 2.53. The approval links whose report's source is a regulator.
    regulator_sources: Tuple[str, ...] = ()
    # Ticket 2.31. True if a report on this list, for any form of the
    # family, has the stage WITHDRAWAL. False if none has, or if the answer
    # did not say each report's stage: nothing is guessed.
    withdrawal_report: bool = False


def _list_families(disease: Disease) -> Dict[str, dict]:
    """Every medicine family on the disease's own list, by family id, with
    what was gathered about it. {} if the disease is not known."""
    data = _ask_about(disease.id, DISEASE_DRUGS_QUERY, {"diseaseId": disease.id},
                      lambda copy: copy.disease_drugs(disease.id))
    if data["disease"] is None:
        return {}

    rows = data["disease"]["drugAndClinicalCandidates"]["rows"]
    # Ticket 2.17. Every source value named anywhere in this answer.
    met = {report.get("source") for row in rows for report in row["clinicalReports"]}
    never_met = sorted(source for source in met if source and source not in KNOWN_SOURCES)
    if never_met:
        # Said out loud, never guessed. Only the source's own name is written.
        _log.warning(
            "Open Targets named a report source Moonlight has never met: %s. "
            "It does not count as a regulator. Please tell Kashish.",
            ", ".join(never_met),
        )

    families: Dict[str, dict] = {}  # family id -> what we have gathered so far
    for row in rows:
        drug = row["drug"]
        if drug is None:
            continue
        parent = _parent_of(drug)
        family_id = parent["id"] if parent else drug["id"]
        family = families.setdefault(
            family_id,
            {"name": None, "forms": [], "sources": [], "approved": False, "withdrawn": [],
             "approval_sources": [], "regulator_sources": [], "reports": 0, "source_said": False,
             "regulator_report": False, "records": [], "stage_reports": [],
             "named": set(), "told": True, "withdrawal_report": False, "study_links": [],
             "hand_parent": None, "own_regulator_sources": [], "own_links": []},
        )
        # Ticket 3.24. This row joined its family through the hand list of
        # salt parents: remember the parent's id and name as the list gives them.
        # FOLD1: at any step of the walk to the top.
        if _reached_by_hand(drug, parent):
            family["hand_parent"] = (parent["id"], parent["name"])
        # Ticket 2.24. Every relative this row names: the medicine it is a
        # form of, and its own tablet forms. If the answer does not say
        # the tablet forms at all, the family was not wholly told.
        if parent:
            family["named"].add(parent["id"])
        if drug.get("childMolecules") is None:
            family["told"] = False
        for child in _children(drug) or []:  # ticket DEUT1: not a deuterated form on the list
            family["named"].add(child["id"])
        # Ticket 2.21. The same form as a record: how far it got for any
        # disease, and how far for THIS disease (the row's own stage).
        record = MedicineForm(
            id=drug["id"],
            name=drug["name"],
            best_stage=drug["maximumClinicalStage"],
            disease_stage=row["maxClinicalStage"],
            parent_id=parent["id"] if parent else None,
            withdrawn=_was_withdrawn(drug),
        )
        if record.id not in [known.id for known in family["records"]]:
            if parent:
                family["records"].append(record)
            else:
                family["records"].insert(0, record)  # the parent itself goes first
        family["withdrawn"].append(_was_withdrawn(drug))  # True, False or None
        if parent:
            family["name"] = family["name"] or parent["name"] or drug["name"]
        else:
            family["name"] = drug["name"]

        form = (drug["id"], drug["name"])
        if form not in family["forms"]:
            if parent:
                family["forms"].append(form)
            else:
                family["forms"].insert(0, form)  # the parent itself goes first
        if row["maxClinicalStage"] == APPROVAL and drug["maximumClinicalStage"] == APPROVAL:
            family["approved"] = True
        for report in row["clinicalReports"]:
            url = straight_link(report["url"])
            if url and url not in family["sources"]:
                family["sources"].append(url)
            # Ticket 2.21. Each link once, with the stage of its own report.
            if url and url not in [link for link, _ in family["stage_reports"]]:
                family["stage_reports"].append((url, report.get("clinicalStage")))
            # Ticket 3.28. The links of the parent's own row.
            if url and drug["id"] == family_id and url not in family["own_links"]:
                family["own_links"].append(url)
            # .get: an answer to the old question has no stage on its reports.
            is_approval = report.get("clinicalStage") == APPROVAL
            # Ticket 2.31. Only this exact word counts. A link is not needed.
            if report.get("clinicalStage") == WITHDRAWAL:
                family["withdrawal_report"] = True
            if url and is_approval and url not in family["approval_sources"]:
                family["approval_sources"].append(url)
            # Ticket 3.11. A report whose source is exactly STUDY_SOURCE. No
            # source value is not a study: nothing is guessed from the link.
            if url and report.get("source") == STUDY_SOURCE and url not in family["study_links"]:
                family["study_links"].append(url)
            # Ticket 2.17. The source is matched exactly. No source, or one
            # that is not on the list, is not a regulator. A link is not needed.
            family["reports"] += 1
            if report.get("source"):
                family["source_said"] = True
            if is_approval and report.get("source") in REGULATOR_SOURCES:
                family["regulator_report"] = True
                # Ticket 2.53. The same receipt, with its link, if it has one.
                if url and url not in family["regulator_sources"]:
                    family["regulator_sources"].append(url)
                # Ticket 3.24. The same receipt, when it is the parent's own.
                if url and drug["id"] == family_id \
                        and url not in family["own_regulator_sources"]:
                    family["own_regulator_sources"].append(url)
    return families


def _regulator_record(family: dict) -> Optional[bool]:
    """Does the family have an approval report from a regulator?

    Like checking a folder of receipts. A regulator's approval receipt in
    it: True. An empty folder: False, there is no such receipt. Receipts
    that all have the "who wrote this" corner torn off: None, not said.
    Anything else: False.
    """
    if family["regulator_report"]:
        return True
    if family["reports"] and not family["source_said"]:
        return None
    return False


def _merged_by_hand(family: dict) -> Tuple[Tuple[Tuple[str, str], ...], Tuple[str, ...]]:
    """The forms and regulator links of a family, as Listed holds them.

    Ticket 3.24, only for a family that a listed salt joined through the hand
    list (salt_parents.json). Any other family is handed back as it is.
      * Forms: the forms belong to the medicine, not the page. If the list
        has no row for the parent, the parent is still listed first, named
        as the hand list names it.
      * Regulator links: if the parent has a regulator's label of its own,
        it comes first, so the card keeps the parent's own. A salt's label
        still beats a secondary source (engine's source_record reads
        regulator_sources first). Who wrote a report is read from its
        "source" field, never from the link.
    """
    forms, regulator = list(family["forms"]), list(family["regulator_sources"])
    if family["hand_parent"]:
        parent_id, parent_name = family["hand_parent"]
        if parent_id not in [form_id for form_id, _ in forms]:
            forms.insert(0, (parent_id, parent_name))
        own = [link for link in regulator if link in family["own_regulator_sources"]]
        regulator = own + [link for link in regulator if link not in own]
    return tuple(forms), tuple(regulator)


def _reports_parent_first(family: dict) -> Tuple[Tuple[str, Optional[str]], ...]:
    """A family's (link, stage) reports, as OnList holds them.

    Ticket 3.28, only for a family that a listed salt joined through the hand
    list (salt_parents.json): the parent's own reports come first, in the
    list's order, then the salt's. So an In-trials card opens the parent's
    own trial, as it did before the salt joined it. Any other family keeps
    the list's order.
    """
    reports = list(family["stage_reports"])
    if family["hand_parent"]:
        own = [report for report in reports if report[0] in family["own_links"]]
        reports = own + [report for report in reports if report not in own]
    return tuple(reports)


def _as_listed(family_id: str, family: dict) -> Listed:
    forms, regulator_sources = _merged_by_hand(family)
    return Listed(
        id=family_id,
        name=family["name"],
        forms=forms,
        sources=tuple(family["sources"]),
        approved=family["approved"],
        approval_sources=tuple(family["approval_sources"]),
        regulator_record=_regulator_record(family),
        regulator_sources=regulator_sources,
        withdrawal_report=family["withdrawal_report"],
    )


@dataclass(frozen=True)
class OnList:
    """One medicine family on the disease's own list, as records (ticket 2.21).

    medicine holds the family's forms that are on the list, the parent
    first if it has a row. Each form's best_stage is how far it got for any
    disease, and its disease_stage is how far it got for THIS disease, both
    in Open Targets' words. A form that is not on the list is not here:
    the list says nothing about its stages, so nothing is guessed.

    reports holds (link, stage) for each report link, once: the stage is
    that report's own, or None if the answer did not say.

    all_seen (ticket 2.24) answers: does every member of the family the
    answer names have a row of its own on the list? Like a family photo
    with the names written under it: True only if nobody named is missing
    from the picture. False if a row names a parent, or a tablet form,
    that has no row, or if a row does not say its tablet forms at all.
    Then nobody said how far the missing one got for any disease, so
    "approved for nothing" cannot be told from the list. Nothing is guessed.
    """

    medicine: Medicine
    reports: Tuple[Tuple[str, Optional[str]], ...]
    all_seen: bool = False  # not said is never taken as "wholly seen"
    # Ticket 2.31. True if a report on this list, for any form of the
    # family, has the stage WITHDRAWAL. False if none has, or if the answer
    # did not say each report's stage: nothing is guessed.
    withdrawal_report: bool = False
    # Ticket 3.11. The links of its reports whose "source" is exactly
    # STUDY_SOURCE (a study in the trials register), in the list's order.
    # () if none says so, or the answer did not say where reports come from.
    study_links: Tuple[str, ...] = ()
    # Ticket TRIALGAP2. Relatives named by the rows (and, on a copy page, by
    # the drug row's own children list) that have no row on this disease.
    # Filled only while TRIALS_FAMILY_FIX_ENABLED is on. () with the switch
    # off, and when the answer did not say the tablet forms: nothing is guessed.
    # missing_stages holds (id, maximumClinicalStage) for the ones our copy
    # has a row for. An id in missing_ids with no stage is not in the copy.
    missing_ids: Tuple[str, ...] = ()
    missing_stages: Tuple[Tuple[str, str], ...] = ()


# Ticket TRIALGAP2. Off unless the variable is 1, true, on or yes, the same
# words as the site's other switches. engine.py reads this one function.
FAMILY_FIX_SETTING = "TRIALS_FAMILY_FIX_ENABLED"
_GAP_AT_ONCE = 400  # SQLite's own limit on "?" marks is higher; this is plenty


def family_fix_on() -> bool:
    """True only while TRIALS_FAMILY_FIX_ENABLED is on (ticket TRIALGAP2)."""
    return os.environ.get(FAMILY_FIX_SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def fetch_listed_medicines(disease: Disease) -> List[OnList]:
    """Every medicine family on the disease's own list, approved for it or
    not, in the order Open Targets first mentions them. The same question
    as fetch_approved, so it is answered from the saved results. [] if the
    disease is not known.

    Nothing is sorted into groups here. engine.py does that, with the rule
    in filter.py.
    """
    families = _list_families(disease)
    _add_hand_parents(families)  # MAIN 8 (FOLD1)
    gaps: Dict[str, Tuple[str, ...]] = {}
    stages: Dict[str, str] = {}
    if family_fix_on():  # ticket TRIALGAP2: the switch off leaves these empty
        gaps = _gap_relatives(families)
        stages = _stages_in_copy([drug_id for ids in gaps.values() for drug_id in ids])
    return [
        OnList(
            medicine=Medicine(name=family["name"], forms=family["records"]),
            reports=_reports_parent_first(family),  # ticket 3.28
            all_seen=family["told"]
            and family["named"] <= {record.id for record in family["records"]},
            withdrawal_report=family["withdrawal_report"],
            study_links=tuple(family["study_links"]),
            missing_ids=gaps.get(family_id, ()),
            missing_stages=tuple((drug_id, stages[drug_id]) for drug_id in gaps.get(family_id, ())
                                 if drug_id in stages),
        )
        for family_id, family in families.items()
    ]


def _gap_relatives(families: Dict[str, dict]) -> Dict[str, Tuple[str, ...]]:
    """Family id -> relatives with no row on this list (ticket TRIALGAP2).

    Only a family the list did not wholly see, and only when the answer said
    the tablet forms. A copy page also counts a child id written on the drug
    row even when that child has no drug row of its own. With no copy, only
    the relatives the answer named are listed.
    """
    pending = []
    need = []
    for family_id, family in families.items():
        present = {record.id for record in family["records"]}
        if not family["told"] or family["named"] <= present:
            continue  # wholly seen, or the tablet forms were not said
        missing = set(family["named"]) - present
        record_ids = [record.id for record in family["records"]]
        pending.append((family_id, present, missing, record_ids))
        need.extend(record_ids)
    raw = _raw_relatives(need)
    gaps = {}
    for family_id, present, missing, record_ids in pending:
        for record_id in record_ids:
            missing.update(raw.get(record_id, ()))
        missing -= present
        gaps[family_id] = tuple(sorted(drug_id for drug_id in missing if drug_id))
    return gaps


def _copy_rows(sql: str, ids: Sequence[str]) -> list:
    """Rows from the open copy for these ids, in chunks. [] when this page
    is not reading the copy."""
    if page_source() != COPY or ot_copy.current() is None or not ids:
        return []
    copy = ot_copy.current()
    found = []
    wanted = list(dict.fromkeys(ids))
    for start in range(0, len(wanted), _GAP_AT_ONCE):
        chunk = wanted[start:start + _GAP_AT_ONCE]
        marks = ",".join("?" * len(chunk))
        found.extend(copy.rows(sql.format(marks=marks), tuple(chunk)))
    return found


def _raw_relatives(drug_ids: Sequence[str]) -> Dict[str, Tuple[str, ...]]:
    """Drug id -> the parent id and every child id written on its row."""
    found: Dict[str, Tuple[str, ...]] = {}
    for drug_id, parent, children in _copy_rows(
            "select id, parent_id, children from drug where id in ({marks})", drug_ids):
        if own_ingredient(drug_id):
            parent = None  # ticket DEUT1: its own medicine, no parent
        ids = [parent] if parent else []
        try:
            listed = json.loads(children or "[]")
        except ValueError:
            listed = []
        if isinstance(listed, list):
            ids.extend(item for item in listed
                       if isinstance(item, str) and item and not own_ingredient(item))
        found[drug_id] = tuple(ids)
    return found


def _stages_in_copy(drug_ids: Sequence[str]) -> Dict[str, str]:
    """Drug id -> maximumClinicalStage, for the ids our copy has a row for."""
    return {drug_id: stage for drug_id, stage in _copy_rows(
        "select id, max_stage from drug where id in ({marks})", drug_ids)
        if isinstance(stage, str) and stage}


def _add_hand_parents(families: Dict[str, dict]) -> None:
    """MAIN 8 (FOLD1). A family the hand list joined (salt_parents.json) whose
    parent has no row of its own on the disease's list: on a copy page the
    parent is read from Moonlight's copy by id (fetch_drug_facts, as ticket
    G17), and its own record goes first among the family's forms. It has no
    stage for this disease (it has no row), but its own stage for any disease
    and its withdrawals are known, so the family can be told whole (ticket
    2.24). One the copy does not hold is left out: nothing is guessed.

    Only on a copy page: reading the copy asks Open Targets nothing. A live
    page (a disease the copy does not hold) asks no new question and the
    family is as before FOLD1. Families with every member on the list are not
    touched."""
    if _page_source.get() != COPY or ot_copy.current() is None:
        return
    missing = {
        family_id: family for family_id, family in families.items()
        if family["hand_parent"] and family_id not in {record.id for record in family["records"]}
    }
    if not missing:
        return
    facts = fetch_drug_facts(list(missing))
    for family_id, family in missing.items():
        fact = facts.get(family_id)
        if fact is None:
            continue
        family["records"].insert(0, MedicineForm(
            id=fact.id, name=fact.name, best_stage=fact.best_stage, disease_stage=None,
            parent_id=None, withdrawn=fact.withdrawn))
        family["named"].add(fact.id)


def fetch_withdrawn(disease: Disease) -> List[Listed]:
    """The families on the disease's own list with a form that was withdrawn
    in any country (ticket 2.11), approved for this disease or not. The same
    question as fetch_approved, so it is answered from the saved results.
    [] if the list holds no withdrawn note: nothing is guessed.
    """
    return [
        _as_listed(family_id, family)
        for family_id, family in _list_families(disease).items()
        if True in family["withdrawn"]  # one withdrawn form is enough
    ]


def fetch_approved(disease: Disease) -> List[Listed]:
    """The medicines on the disease's own list whose stage for this disease
    is approval. One Listed per medicine family, in the order Open Targets
    first mentions them. [] if the disease is not known or none is approved.

    A medicine and its tablet forms are one item, named after the parent.
    The item takes the strongest stage of its forms: it is here if at least
    one form is approved for this disease. That form must also say it is
    approved for at least one disease. If it does not, the two stages
    disagree, and the form does not count. Nothing is guessed.

    Only the word "APPROVAL" is looked for. A form with any other stage
    word, even one Moonlight has never met, is only listed as a form.

    Kashish's decision, 2026-11-15. A medicine withdrawn in any country
    does not count as approved. If any form of a family on this list was
    withdrawn, the whole family is left out, even if the withdrawn form is
    not the approved one. If Open Targets did not say, nothing is guessed:
    the family stays, and that is written in the log.
    """
    families = _list_families(disease)
    approved = {
        family_id: family for family_id, family in families.items() if family["approved"]
    }
    not_known = sum(
        1 for family in approved.values()
        if True not in family["withdrawn"] and None in family["withdrawn"]
    )
    if not_known:
        # Said out loud, never guessed. The medicines are counted, not named.
        _log.warning(
            "Open Targets did not say whether %d of the %d medicines approved for %s "
            "were withdrawn. Moonlight could not check them for withdrawal.",
            not_known, len(approved), disease.name,
        )
    return [
        _as_listed(family_id, family)
        for family_id, family in approved.items()
        if True not in family["withdrawn"]  # one withdrawn form is enough
    ]


# Ticket T7. A matched medicine that is not already on the page. The fields
# are the ones a live drug() answer sends (checked 27 Nov 2026).

@dataclass(frozen=True)
class DrugFact:
    """One Open Targets medicine, enough to apply today's tab rules."""

    id: str
    name: str
    best_stage: str  # maximumClinicalStage
    withdrawn: Optional[bool]
    parent_id: Optional[str]
    parent_name: Optional[str]


_DRUG_FIELDS = """
    id
    name
    maximumClinicalStage
    drugWarnings { warningType }
    parentMolecule { id name drugWarnings { warningType } }
    childMolecules { id name drugWarnings { warningType } }
"""
_DRUGS_AT_ONCE = 40


def fetch_drug_facts(ids: Sequence[str]) -> Dict[str, DrugFact]:
    """The named medicines, from Open Targets. An id it does not know is left out.

    Ticket G17: inside a copy page (page() chose COPY) they are read from
    Moonlight's copy, never live, so one page never mixes the two. Outside a
    page, or on a live page, they are asked live as before.

    One question asks for up to 40, so a long list is not 40 separate waits.
    Tests replace _post_json, the same door as every other question.
    """
    wanted = []
    seen = set()
    for drug_id in ids:
        if drug_id and drug_id not in seen:
            seen.add(drug_id)
            wanted.append(drug_id)
    found: Dict[str, DrugFact] = {}
    for start in range(0, len(wanted), _DRUGS_AT_ONCE):
        chunk = wanted[start:start + _DRUGS_AT_ONCE]
        variables = {f"id{i}": drug_id for i, drug_id in enumerate(chunk)}
        var_defs = " ".join(f"${key}: String!" for key in variables)
        fields = " ".join(f"{key}: drug(chemblId: ${key}) {{ {_DRUG_FIELDS} }}" for key in variables)
        if _page_source.get() == COPY and ot_copy.current() is not None:
            # Ticket G17. A copy page asks the copy, never live: the page the
            # server drew (pages.sqlite) was built from the same copy, so the
            # browser's redraw shows the same medicines. One the copy does not
            # hold is left out, as it is in that build (XO-176 on cystic fibrosis).
            _tell_started()
            copy = ot_copy.current()
            data = {key: copy.drug(drug_id) for key, drug_id in variables.items()}
        else:
            data = _ask(f"query Drugs({var_defs}) {{ {fields} }}", variables)
        for key, drug_id in variables.items():
            fact = _drug_fact(data.get(key))
            if fact is not None and fact.id == drug_id:
                found[drug_id] = fact
    return found


def _drug_fact(drug: Optional[dict]) -> Optional[DrugFact]:
    if not drug or not drug.get("id") or not drug.get("name"):
        return None
    stage = drug.get("maximumClinicalStage")
    if stage not in STAGE_ORDER:
        return None
    parent = _parent_molecule(drug)  # ticket DEUT1
    return DrugFact(
        id=drug["id"],
        name=drug["name"],
        best_stage=stage,
        withdrawn=_was_withdrawn(drug),
        parent_id=parent.get("id") if parent else None,
        parent_name=parent.get("name") if parent else None,
    )
