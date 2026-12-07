"""Ticket G17: one page, one source (P3's rule, Kashish's decision A).

On /disease/cystic-fibrosis the server's HTML (pages.sqlite, built from the
26.09 copy) said In trials 478; after the page's script redrew it from
/api/clues, the tab said 479. The 479th was XO-176 (CHEMBL6068547).

Cause: T7 (api._apply_matched) asks for the disease-search file's matched
medicines by id (fetch.fetch_drug_facts). That one question still went to live
Open Targets, even on a page drawn from the copy. The P4 build answers it from
the copy, which holds no XO-176, so the row left it out; live has it, so the
redraw added it. One page, two sources.

The rule tested here: inside a copy page, a medicine asked for by id is read
from the copy too. One the copy does not hold is left out, as in the build.

No network. The copy is P4's cut of the published 26.09 copy
(tests/fixtures/pages_p4/proof_cut_26_09.sqlite.xz). The questions the copy
still does not answer (the disease record, its family) come from P4's saved
live answers, as in the P6 tests. Those saved answers DO hold XO-176, the way
live Open Targets does, so the old mix would show here.
"""

import importlib.util
import json
import lzma
import pathlib
import re
import shutil
import socket
import subprocess
import threading
import time

import pytest
import uvicorn
from fastapi.testclient import TestClient

from moonlight import api, disease_page, disease_search, fetch, ot_copy, trials

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures" / "pages_p4"
CUT = FIX / "proof_cut_26_09.sqlite.xz"
LIVE = FIX / "live_answers.json.gz"
COMPARE = ROOT / "tests" / "disease_page_p6" / "compare.js"

pytestmark = [pytest.mark.salt_parents, pytest.mark.wider_labels, pytest.mark.pmda_summaries,
              pytest.mark.approval_years]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P4 = _load("build_pages")

CF = "MONDO_0009061"
# The two other diseases: the other two the disease-search file stored, so the
# other two pages that ask for medicines by id.
PSC = "MONDO_0018646"  # sclerosing cholangitis
FA = "MONDO_0100339"  # Friedreich ataxia
SLUGS = {CF: "cystic-fibrosis", PSC: "sclerosing-cholangitis", FA: "friedreich-ataxia"}
XO_176 = "CHEMBL6068547"  # in live Open Targets, not in the 26.09 copy
IN_COPY = "CHEMBL272427"  # asked for on the CF page too, and held by the copy


@pytest.fixture(scope="module")
def cut(tmp_path_factory):
    path = tmp_path_factory.mktemp("g17") / "proof_cut.sqlite"
    path.write_bytes(lzma.decompress(CUT.read_bytes()))
    return path


class Door:
    """fetch's door while the site runs. The disease record and its family come
    from P4's saved live answers (the copy does not answer them yet). A
    medicine asked for by id is answered from the saved live answers too, as
    live Open Targets would, and written down, so a test can see it was asked."""

    def __init__(self):
        self.live = P4.saved_live(LIVE)
        self.drugs_asked = []

    def __call__(self, body):
        if body["query"].startswith("query Drugs("):
            self.drugs_asked.append(sorted(body["variables"].values()))
            return self.live(body)
        if body["query"] in P4.LIVE_ASKED:
            return self.live(body)
        raise AssertionError("asked live: " + body["query"][:60])


# ---------------------------------------------------- 1. the lookup itself

class LiveKnowsAll(Door):
    """For the lookup tests: live Open Targets knows every medicine asked for
    (one stage, no warnings), XO-176 under its own name."""

    def __call__(self, body):
        if not body["query"].startswith("query Drugs("):
            return super().__call__(body)
        self.drugs_asked.append(sorted(body["variables"].values()))
        return {"data": {key: {"id": drug_id, "name": "XO-176" if drug_id == XO_176 else "live " + drug_id,
                               "maximumClinicalStage": "PHASE_1_2", "drugWarnings": [],
                               "parentMolecule": None, "childMolecules": []}
                         for key, drug_id in body["variables"].items()}}


@pytest.fixture
def copy_on(cut, monkeypatch):
    monkeypatch.setenv(ot_copy.FILE_ENV, str(cut))
    ot_copy.forget()
    door = LiveKnowsAll()
    monkeypatch.setattr(fetch, "_post_json", door)
    monkeypatch.setattr(fetch, "_send", P4.refuse_http)
    yield door
    ot_copy.forget()


def test_inside_a_copy_page_a_medicine_by_id_is_read_from_the_copy(copy_on):
    with fetch.page(CF) as source:
        assert source == fetch.COPY
        facts = fetch.fetch_drug_facts([XO_176, IN_COPY])
    assert copy_on.drugs_asked == []  # live was never asked
    assert XO_176 not in facts  # the copy does not hold it: left out
    assert facts[IN_COPY].id == IN_COPY


def test_the_copy_answer_is_the_one_the_build_gets(copy_on):
    # The P4 build answers the same question from the same copy (answer_from_copy).
    ids = [IN_COPY, XO_176, "CHEMBL212432"]
    with fetch.page(CF):
        from_page = fetch.fetch_drug_facts(ids)
    variables = {f"id{i}": drug_id for i, drug_id in enumerate(ids)}
    built = P4.answer_from_copy({"query": "query Drugs(...)", "variables": variables}, ot_copy.current())
    from_build = {fetch._drug_fact(drug).id: fetch._drug_fact(drug)
                  for drug in built["data"].values() if fetch._drug_fact(drug) is not None}
    assert from_page == from_build


def test_outside_a_page_and_on_a_live_page_it_is_asked_live_as_before(copy_on):
    facts = fetch.fetch_drug_facts([XO_176])  # no page: as before
    assert facts[XO_176].name == "XO-176"
    assert copy_on.drugs_asked == [[XO_176]]
    with fetch.page("MONDO_9999999") as source:  # a disease the copy does not hold
        assert source == fetch.LIVE
        assert fetch.fetch_drug_facts([XO_176])[XO_176].name == "XO-176"
    assert copy_on.drugs_asked == [[XO_176], [XO_176]]


# -------------------------------- 2. the server's row equals /api/clues

@pytest.fixture(scope="module", autouse=True)
def search_file_26_09():
    """Ticket OT2: these pages are built from the 26.09 cut, so they read the 26.09 disease-search file
    (moonlight/disease_search.sqlite is 26.12's now)."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(disease_search, "SEARCH_PATH", ROOT / "tests" / "fixtures" / "disease_search_26_09.sqlite")
        yield


@pytest.fixture(scope="module")
def proof_result(cut):
    import conftest
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(fetch, "_post_json", fetch._post_json)
        mp.setattr(fetch, "_send", fetch._send)
        mp.setenv(ot_copy.FILE_ENV, str(cut))
        mp.setattr(conftest, "_years_on", True)
        door = Door()
        try:
            result = P4.proof(cut, door, list(SLUGS), slugs=SLUGS)
        finally:
            P4.stop_app()
            ot_copy.forget()
            api.forget_answers()
    return result, door


@pytest.mark.parametrize("disease_id", list(SLUGS))
def test_api_clues_equals_the_pages_row(proof_result, disease_id):
    result, door = proof_result
    found = result[disease_id]
    assert found["same"], found["differ"]
    assert found["counts_same"]
    assert door.drugs_asked == []


def test_cystic_fibrosis_says_478_in_trials(proof_result):
    result, _ = proof_result
    assert result[CF]["trials_tab"] == 478


# ------------------------------------ 3. the server page and the redraw

@pytest.fixture(scope="module")
def built(cut, tmp_path_factory):
    out = tmp_path_factory.mktemp("g17_pages") / "pages.sqlite"
    import conftest
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(fetch, "_post_json", fetch._post_json)
        mp.setattr(fetch, "_send", fetch._send)
        mp.setenv(ot_copy.FILE_ENV, str(cut))
        mp.setattr(conftest, "_years_on", True)
        try:
            P4.build(cut, out, sorted(SLUGS.items()), workers=1, log=lambda line: None)
        finally:
            P4.stop_app()
            ot_copy.forget()
            api.forget_answers()
    return out


def _site(mp, cut, pages, door):
    import conftest
    mp.setattr(conftest, "_years_on", True)
    mp.setenv(ot_copy.FILE_ENV, str(cut))
    ot_copy.forget()
    api.forget_answers()
    mp.setattr(fetch, "_post_json", door)
    mp.setattr(fetch, "_send", P4.refuse_http)
    mp.setattr(api, "_pages", disease_page.Pages.open(pages))
    mp.setattr(api, "_trials", trials.Trials.open())
    mp.delenv(api.REDIRECT_SETTING, raising=False)


def _tab_number(page, tab):
    found = re.search(rf'id="tab-{tab}"[^>]*>.*?data-part="count"[^>]*>([^<]*)</span>', page, re.S)
    assert found, tab
    return found.group(1).strip()


@pytest.mark.parametrize("disease_id", list(SLUGS))
def test_the_server_numbers_equal_the_numbers_the_redraw_counts(cut, built, disease_id):
    # The browser's redraw reads /api/clues and counts its cards the way
    # build_pages.counts_of does (the copy of web/index.html's draw()).
    door = Door()
    with pytest.MonkeyPatch.context() as mp:
        _site(mp, cut, built, door)
        try:
            client = TestClient(api.app)
            page = client.get("/disease/" + SLUGS[disease_id]).text
            answer = client.get("/api/clues", params={"disease_id": disease_id}).json()
        finally:
            ot_copy.forget()
            api.forget_answers()
    counts = P4.counts_of(P4.facts_of(answer))
    assert _tab_number(page, "approved") == f"({counts['approved_main']})"  # ticket G16: the main list only
    assert _tab_number(page, "trials") == f"({counts['trials_tab']})"
    assert door.drugs_asked == []


def _free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="module")
def compared(cut, built):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    door = Door()
    with pytest.MonkeyPatch.context() as mp:
        _site(mp, cut, built, door)
        port = _free_port()
        server = uvicorn.Server(uvicorn.Config(api.app, host="127.0.0.1", port=port, log_level="error",
                                               lifespan="off"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        while not server.started:
            time.sleep(0.05)
        try:
            diseases = [{"id": i, "slug": s} for i, s in SLUGS.items()]
            run = subprocess.run([node, str(COMPARE), f"http://127.0.0.1:{port}", json.dumps(diseases)],
                                 capture_output=True, text=True, timeout=900)
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            ot_copy.forget()
            api.forget_answers()
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout), door


@pytest.mark.parametrize("disease_id", list(SLUGS))
@pytest.mark.parametrize("tab", ["approved", "trials"])
def test_in_a_real_browser_the_redraw_keeps_the_servers_numbers(compared, disease_id, tab):
    result, door = compared
    one = result[disease_id][tab]
    server, hydrated = one["server"], one["hydrated"]
    assert hydrated["errors"] == []
    assert hydrated["counts"]["approved"] == server["counts"]["approved"]
    assert hydrated["counts"]["trials"] == server["counts"]["trials"]
    assert hydrated["names"] == server["names"]
    assert door.drugs_asked == []
    if disease_id == CF:
        assert server["counts"]["trials"] == hydrated["counts"]["trials"] == "(478)"
