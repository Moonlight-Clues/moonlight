"""Ticket 3.37. Moonlight works on the old and the new Open Targets API.

Nothing here touches the network. Every test replaces fetch._send, the one
function that talks to Open Targets, with a fake that hands back the saved
answers in fixtures/new_api_3_37/ (copied from fixtures/staging_3_36/ of
the branch ccr-7ead4a40-t4kd5c): "live" answers for the old API, "staging"
answers for the new one.
"""

import copy
import json
import pathlib
import re
from unittest.mock import patch

import pytest

from moonlight import cache, engine, fetch
from moonlight.records import Disease, Target

FX = pathlib.Path(__file__).resolve().parent.parent / "fixtures" / "new_api_3_37"
DISEASES = {
    "MONDO_0002050": "depressive disorder", "MONDO_0004979": "asthma",
    "MONDO_0005027": "epilepsy", "MONDO_0005148": "type 2 diabetes mellitus",
    "MONDO_0005180": "Parkinson disease", "MONDO_0008383": "rheumatoid arthritis",
    "MONDO_0011996": "chronic myeloid leukemia", "MONDO_0018874": "acute myeloid leukemia",
    "MONDO_0018912": "Cushing syndrome", "MONDO_0015924": "pulmonary arterial hypertension",
    "MONDO_0005249": "pneumonia",
}


def load(*parts):
    """The "answer" part of a saved file in fixtures/new_api_3_37/."""
    return json.loads(pathlib.Path(FX, *parts).read_text(encoding="utf-8"))["answer"]


@pytest.fixture(autouse=True)
def clean(tmp_path, monkeypatch):
    monkeypatch.setenv("MOONLIGHT_CACHE_DIR", str(tmp_path / "saved"))
    cache.forget_memory()
    fetch.forget_version()
    yield
    cache.forget_memory()
    fetch.forget_version()


# --- a small checker of question texts against the staging schema answer ----

def _schema():
    types = {t["name"]: t for t in load("schema", "staging_full_schema.json")["data"]["__schema"]["types"]}
    return types


def _named(type_ref):
    while type_ref.get("name") is None:
        type_ref = type_ref["ofType"]
    return type_ref["name"]


def check_against_staging_schema(query):
    """Every field and every argument name in the text must exist on the staging
    schema. Returns the list of problems (empty = fine). Field names and argument
    names only: that is what the staging report showed being refused."""
    types = _schema()
    text = re.sub(r"\s+", " ", query)
    problems = []
    pos = text.index("{")
    if "(" in text[:pos]:  # the variable list comes first
        pos = text.index("{", text.index(")"))

    def skip_ws(i):
        while text[i] == " ":
            i += 1
        return i

    def selection(i, type_name):
        assert text[i] == "{"
        i = skip_ws(i + 1)
        while text[i] != "}":
            m = re.compile(r"[A-Za-z_]\w*").match(text, i)
            name = m.group(0)
            i = skip_ws(m.end())
            if text[i] == ":":  # alias
                i = skip_ws(i + 1)
                m = re.compile(r"[A-Za-z_]\w*").match(text, i)
                name = m.group(0)
                i = skip_ws(m.end())
            fields = {f["name"]: f for f in types[type_name].get("fields") or ()}
            field = fields.get(name)
            if field is None:
                problems.append(f'Unknown field "{name}" on type "{type_name}".')
            if text[i] == "(":
                depth, start = 0, i
                while True:
                    depth += text[i] in "([{"
                    depth -= text[i] in ")]}"
                    i += 1
                    if depth == 0:
                        break
                inside = text[start + 1:i - 1]
                level, top = 0, ""
                for ch in inside:
                    level += ch in "[{"
                    level -= ch in "]}"
                    top += ch if level == 0 else " "
                if field is not None:
                    allowed = {a["name"] for a in field["args"]}
                    for arg in re.findall(r"(\w+)\s*:", top):
                        if arg not in allowed:
                            problems.append(f'Unknown argument "{arg}" on "{name}".')
                i = skip_ws(i)
            if text[i] == "{":
                child = _named(field["type"]) if field is not None else type_name
                i = selection(i, child) if field is not None else _skip_block(i)
                i = skip_ws(i)
        return i + 1

    def _skip_block(i):
        depth = 0
        while True:
            depth += text[i] == "{"
            depth -= text[i] == "}"
            i += 1
            if depth == 0:
                return i

    selection(pos, "Query")
    return problems


# --- fakes -------------------------------------------------------------------

class Fake:
    """Stands in for fetch._send. mode "old" answers like the live API, "new"
    like the staging one. Remembers every body it was sent."""

    def __init__(self, mode, too_complex_above=10**9):
        self.mode = mode
        self.too_complex_above = too_complex_above
        self.bodies = []

    def __call__(self, body):
        self.bodies.append(body)
        query, variables = body["query"], body["variables"]
        if "DataVersion" in query:
            if self.mode == "old":
                return load("live", "version", "version.json")
            if "iteration" in query:
                return load("staging", "version", "refused_with_iteration.json")
            return load("staging", "version", "with_revision.json")
        if self.mode == "old":
            return self.old(query, variables)
        problems = check_against_staging_schema(query)
        if problems:
            return {"errors": [{"message": problem} for problem in problems]}
        return self.new(query, variables)

    def old(self, query, variables):
        if "AssociatedTargets" in query:
            return load("live", "targets", f"{variables['diseaseId']}.json")
        if "DiseaseDrugs" in query:
            return load("live", "disease_drugs", f"{variables['diseaseId']}.json")
        if "TargetDrugs" in query:
            return load("live", "target_drugs", f"{variables['targetId']}.json")
        raise AssertionError(query)

    def new(self, query, variables):
        if "AssociatedTargets" in query:
            return load("staging", "targets", f"{variables['diseaseId']}.json")
        if "DiseaseDrugs" in query:
            saved = load("staging", "disease_drugs", f"{variables['diseaseId']}.json")
            return self.page(saved, "disease", variables["page"])
        if "TargetDrugs" in query:
            saved = load("staging", "target_drugs", f"{variables['targetId']}.json")
            return self.page(saved, "target", variables["page"])
        raise AssertionError(query)

    def page(self, saved, key, page):
        if page["size"] > self.too_complex_above:
            return {"errors": [{"message": "Query is too complex."}], "data": None}
        answer = copy.deepcopy(saved)
        candidates = answer["data"][key]["drugAndClinicalCandidates"]
        start = page["index"] * page["size"]
        candidates["rows"] = candidates["rows"][start:start + page["size"]]
        return answer

    def pages_asked(self):
        return [body["variables"]["page"] for body in self.bodies if "page" in body["variables"]]


def on(mode, **kwargs):
    fake = Fake(mode, **kwargs)
    return fake, patch("moonlight.fetch._send", side_effect=fake)


# --- a. which API is answering ----------------------------------------------

def test_a_the_old_api_is_known_by_its_iteration_and_asked_once():
    fake, patched = on("old")
    with patched:
        assert fetch.data_version() == "26.09"
        assert fetch.data_version() == "26.09"
    assert [body["query"] for body in fake.bodies] == [fetch.VERSION_QUERY]
    assert fetch._api == fetch.OLD_API


def test_a_the_new_api_is_known_by_its_revision_and_asked_once():
    fake, patched = on("new")
    with patched:
        assert fetch.data_version() == "26.12"
        assert fetch.data_version() == "26.12"
    assert [body["query"] for body in fake.bodies] == [fetch.VERSION_QUERY, fetch.NEW_VERSION_TEXT]
    assert fetch._api == fetch.NEW_API


def test_a_if_neither_shape_answers_it_is_a_fetch_error():
    with patch("moonlight.fetch._send", return_value={"errors": [{"message": "no"}], "data": None}):
        with pytest.raises(fetch.FetchError):
            fetch.data_version()
    assert fetch._api is None


def test_a_forgetting_the_version_forgets_the_shape():
    _, patched = on("new")
    with patched:
        fetch.data_version()
    fetch.forget_version()
    assert fetch._api is None


# --- e. the old API is exactly as today -------------------------------------

def test_e_old_api_sends_every_query_text_unchanged_and_no_page():
    fake, patched = on("old")
    with patched:
        disease = Disease(id="MONDO_0005148", name=DISEASES["MONDO_0005148"])
        targets = fetch.fetch_targets(disease)
        fetch.fetch_approved(disease)
        fetch.fetch_paths(disease, Target(id="ENSG00000000938", symbol="X", name="x", score=0.5))
    sent = [body["query"] for body in fake.bodies if "DataVersion" not in body["query"]]
    assert set(sent) == {fetch.TARGETS_QUERY, fetch.DISEASE_DRUGS_QUERY, fetch.TARGET_DRUGS_QUERY}
    assert all("page" not in body["variables"] for body in fake.bodies)
    assert "datatypeScores" in fetch.TARGETS_QUERY and "iteration" in fetch.VERSION_QUERY
    assert len(targets) == 25


@pytest.mark.parametrize("disease_id", sorted(DISEASES))
def test_e_old_api_evidence_line_is_built_from_the_kinds_as_today(disease_id):
    _, patched = on("old")
    with patched:
        targets = fetch.fetch_targets(Disease(id=disease_id, name=DISEASES[disease_id]))
    saved = load("live", "targets", f"{disease_id}.json")["data"]["disease"]["associatedTargets"]["rows"]
    for target, row in zip(targets, saved):
        assert target.evidence_scores == tuple((k["id"], k["score"]) for k in row["datatypeScores"])
    assert any(engine.evidence_ids(target) for target in targets)


# --- the new API's question texts are valid on the staging schema ----------

@pytest.mark.parametrize("query", [fetch.TARGETS_QUERY, fetch.TARGET_DRUGS_QUERY,
                                   fetch.DISEASE_DRUGS_QUERY,
                                   "query Drugs($id0: String!) { id0: drug(chemblId: $id0) { %s } }"
                                   % fetch._DRUG_FIELDS])
def test_new_api_texts_use_only_fields_and_arguments_the_staging_schema_has(query):
    assert check_against_staging_schema(query) != []  # the OLD text is refused...
    assert check_against_staging_schema(fetch.for_new_api(query)) == []  # ...the new one is not


def test_the_old_version_text_is_refused_and_the_new_one_is_not():
    assert check_against_staging_schema(fetch.VERSION_QUERY) != []
    assert check_against_staging_schema(fetch.NEW_VERSION_TEXT) == []


def test_d_the_new_api_sort_is_written_out_and_has_a_name_tie_break():
    text = fetch.for_new_api(fetch.DISEASE_DRUGS_QUERY)
    assert fetch.NEW_API_SORT in text
    assert fetch.NEW_API_SORT.endswith("{key: DRUG_NAME, direction: ASCENDING}]")
    assert "$page: Page!" in text


# --- b. every page, rows equal count ----------------------------------------

def test_example_type_2_diabetes_count_365_rows_365_every_row_once():
    fake, patched = on("new")
    disease = Disease(id="MONDO_0005148", name=DISEASES["MONDO_0005148"])
    with patched:
        answer = fetch._ask(fetch.DISEASE_DRUGS_QUERY, {"diseaseId": disease.id})
    candidates = answer["disease"]["drugAndClinicalCandidates"]
    ids = [row["drug"]["id"] for row in candidates["rows"]]
    assert candidates["count"] == 365 and len(ids) == 365 and len(set(ids)) == 365
    # asked twice (Kashish's rule), each time in pages of 200: 200 + 165
    assert fake.pages_asked() == [{"index": 0, "size": 200}, {"index": 1, "size": 200}] * 2


def test_b_a_list_that_pages_never_add_up_to_the_count_is_a_fetch_error():
    class Short(Fake):
        def page(self, saved, key, page):
            answer = super().page(saved, key, page)
            if page["index"] == 1:
                answer["data"][key]["drugAndClinicalCandidates"]["rows"] = []  # list stops early
            return answer
    fake = Short("new")
    with patch("moonlight.fetch._send", side_effect=fake):
        with pytest.raises(fetch.FetchError):
            fetch._ask(fetch.DISEASE_DRUGS_QUERY, {"diseaseId": "MONDO_0005148"})


def test_b_a_page_that_repeats_a_row_is_a_fetch_error_not_a_full_list():
    class Repeats(Fake):
        def page(self, saved, key, page):
            answer = super().page(saved, key, page)
            if page["index"] == 1:
                rows = answer["data"][key]["drugAndClinicalCandidates"]["rows"]
                rows[0] = copy.deepcopy(saved["data"][key]["drugAndClinicalCandidates"]["rows"][0])
            return answer
    fake = Repeats("new")
    with patch("moonlight.fetch._send", side_effect=fake):
        with pytest.raises(fetch.FetchError):
            fetch._ask(fetch.DISEASE_DRUGS_QUERY, {"diseaseId": "MONDO_0005148"})


def test_b_a_count_that_changes_between_pages_is_a_fetch_error():
    class Moves(Fake):
        def page(self, saved, key, page):
            answer = super().page(saved, key, page)
            if page["index"] == 1:
                answer["data"][key]["drugAndClinicalCandidates"]["count"] += 1
            return answer
    with patch("moonlight.fetch._send", side_effect=Moves("new")):
        with pytest.raises(fetch.FetchError):
            fetch._ask(fetch.DISEASE_DRUGS_QUERY, {"diseaseId": "MONDO_0005148"})


def test_b_an_unknown_disease_is_still_not_known_not_an_error():
    class Unknown(Fake):
        def new(self, query, variables):
            return {"data": {"disease": None}}
    with patch("moonlight.fetch._send", side_effect=Unknown("new")):
        assert fetch._ask(fetch.DISEASE_DRUGS_QUERY, {"diseaseId": "MONDO_9"}) == {"disease": None}


def test_b_a_page_refused_as_too_complex_is_asked_again_smaller():
    fake = Fake("new", too_complex_above=100)
    with patch("moonlight.fetch._send", side_effect=fake):
        answer = fetch._ask(fetch.DISEASE_DRUGS_QUERY, {"diseaseId": "MONDO_0005148"})
    assert len(answer["disease"]["drugAndClinicalCandidates"]["rows"]) == 365
    sizes = [page["size"] for page in fake.pages_asked()]
    assert sizes[0] == 200 and sizes[1] == 100  # 200 was refused, 100 was tried
    assert set(sizes[1:]) == {100}  # and the refused size is not tried again


def test_b_when_every_size_is_refused_it_is_a_fetch_error():
    fake = Fake("new", too_complex_above=0)
    with patch("moonlight.fetch._send", side_effect=fake):
        with pytest.raises(fetch.FetchError):
            fetch._ask(fetch.DISEASE_DRUGS_QUERY, {"diseaseId": "MONDO_0005148"})
    assert [p["size"] for p in fake.pages_asked()] == list(fetch.NEW_API_PAGE_SIZES)


def test_b_another_error_from_open_targets_is_handed_on_as_it_is():
    class Refuses(Fake):
        def new(self, query, variables):
            return {"errors": [{"message": "Something else."}], "data": None}
    with patch("moonlight.fetch._send", side_effect=Refuses("new")):
        with pytest.raises(fetch.FetchError):
            fetch._ask(fetch.DISEASE_DRUGS_QUERY, {"diseaseId": "MONDO_0005148"})


# --- c. withdrawals read from drugWarnings.rows -----------------------------

def page_of(*types, count=None):
    rows = [{"warningType": t} for t in types]
    return {"count": len(rows) if count is None else count, "rows": rows}


def drug(own, parent=None, children=()):
    return {"drugWarnings": own, "parentMolecule": parent, "childMolecules": list(children)}


def test_c_a_withdrawal_in_the_rows_is_true():
    assert fetch._was_withdrawn(drug(page_of("Black Box Warning", "Withdrawn"))) is True
    assert fetch._was_withdrawn(drug(page_of(), {"drugWarnings": page_of("withdrawn")})) is True
    assert fetch._was_withdrawn(drug(page_of(), None, [{"drugWarnings": page_of("Withdrawn")}])) is True


def test_c_no_withdrawal_in_complete_pages_is_false():
    assert fetch._was_withdrawn(drug(page_of("Black Box Warning"), {"drugWarnings": page_of()})) is False


def test_c_not_known_keeps_its_meaning():
    assert fetch._was_withdrawn(drug(None)) is None
    assert fetch._was_withdrawn(drug({"count": 0, "rows": None})) is None
    assert fetch._was_withdrawn({"drugWarnings": page_of()}) is None  # no word on tablet forms


def test_c_a_page_shorter_than_its_count_is_not_known_unless_a_withdrawal_is_in_it():
    short = page_of("Black Box Warning", count=11)
    assert fetch._was_withdrawn(drug(short)) is None
    assert fetch._was_withdrawn(drug(page_of("Withdrawn", count=11))) is True


def test_c_the_old_list_shape_still_reads_as_before():
    assert fetch._was_withdrawn(drug([{"warningType": "Withdrawn"}])) is True
    assert fetch._was_withdrawn(drug([])) is False


# --- the 11 diseases, offline, on staging answers ---------------------------

def old_shape(answer):
    """The staging answer with drugWarnings turned back into the old list: the
    way the report of 3.36 made its large-page lists (section 7)."""
    answer = copy.deepcopy(answer)

    def walk(node):
        if isinstance(node, dict):
            for key, value in list(node.items()):
                if key == "drugWarnings" and isinstance(value, dict):
                    node[key] = value["rows"]
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)
    walk(answer)
    return answer


def approved_summary(listed):
    return [(item.name, sorted(form_id for form_id, _ in item.forms)) for item in listed]


@pytest.mark.parametrize("disease_id", sorted(DISEASES))
def test_eleven_diseases_on_staging_answers_lists_are_whole_and_match_the_report(disease_id):
    disease = Disease(id=disease_id, name=DISEASES[disease_id])
    fake, patched = on("new")
    with patched:
        got = fetch.fetch_approved(disease)
        listed = fetch.fetch_listed_medicines(disease)
    with patched:
        whole = fetch._ask(fetch.DISEASE_DRUGS_QUERY, {"diseaseId": disease_id})
    candidates = whole["disease"]["drugAndClinicalCandidates"]
    assert len(candidates["rows"]) == candidates["count"]  # rows read equal "count"
    count = candidates["count"]
    # the report's large-page list: the saved big page read by today's code
    saved = old_shape(load("staging", "disease_drugs", f"{disease_id}.json"))
    fetch.forget_version()
    cache.forget_memory()
    with patch("moonlight.fetch._post_json", return_value=saved):
        expected = fetch.fetch_approved(disease)
    assert approved_summary(got) == approved_summary(expected)
    assert listed or count == 0


@pytest.mark.parametrize("disease_id", sorted(DISEASES))
def test_eleven_diseases_on_staging_answers_proteins_and_their_medicines_read_fine(disease_id):
    disease = Disease(id=disease_id, name=DISEASES[disease_id])
    fake, patched = on("new")
    with patched:
        targets = fetch.fetch_targets(disease)
        assert len(targets) == 25
        for symbol_target in targets:
            if (FX / "staging" / "target_drugs" / f"{symbol_target.id}.json").exists():
                paths = fetch.fetch_paths(disease, symbol_target)
                count = load("staging", "target_drugs", f"{symbol_target.id}.json")["data"][
                    "target"]["drugAndClinicalCandidates"]["count"]
                forms = sum(len(path.medicine.forms) for path in paths)
                assert forms == count  # every row once, none missing


# --- the evidence line, one test per side -----------------------------------
# Shreshth, 29 Nov 2026, for Kashish to confirm: on the new API the line is
# left off the card and nothing is shown in its place, until the check of
# step 1b says the new API's sources can be turned into kinds without guessing.

def test_evidence_line_old_api_is_built_from_kinds_as_today():
    _, patched = on("old")
    with patched:
        targets = fetch.fetch_targets(Disease(id="MONDO_0005148", name="t2d"))
    line = engine.evidence_line(engine.evidence_ids(targets[0]))
    assert line and line.startswith(engine.EVIDENCE_START)


def test_evidence_line_new_api_is_left_off_every_card():
    _, patched = on("new")
    with patched:
        targets = fetch.fetch_targets(Disease(id="MONDO_0005148", name="t2d"))
    assert len(targets) == 25
    assert all(target.evidence_scores == () for target in targets)
    assert all(engine.evidence_ids(target) == () for target in targets)
    assert all(engine.evidence_line(engine.evidence_ids(target)) is None for target in targets)
