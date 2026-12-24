"""Ticket G16. A tab's number counts only its main list (Kashish's decisions
12 A and 13 A, 3 Dec 2026).

    Approved (n)   n is the main list: the first tile and pages.sqlite's
                   approved_main. The narrower-disease box, the wider-group
                   box, "no regulator record" and "look like mistakes" each
                   show their own count in their heading and are not added.
    New clues (n)  n is the main clues; the folded "These push the opposite
                   way" box shows its own count.
    In trials (n)  unchanged: its folded boxes are parts of its own list.

When a main list is empty but a box has cards, the tab reads (0), the empty
words show, then the boxes as before. Which tab opens first and each box's
open or shut default do not change.

Both render paths: the server page (moonlight/disease_page.py) and the
browser page (web/index.html, /?disease= and after the browser redraws a
/disease/ page). No network: the pages file is built by P4's own build from
the saved cut of the 26.09 copy, and the three live questions are answered
from P4's saved live answers, as in tests/test_disease_page_p6.py.

Two numbers in the ticket are older than D2-E (merged 3 Dec): fragile X no
longer has a wider-group card, and heritable PAH's wider-group box holds 13,
not 14. The numbers below follow the data on main.
"""

import html as html_lib
import json
import lzma
import re
import shutil
import socket
import sqlite3
import subprocess
import threading
import time

import pytest
import uvicorn
from fastapi.testclient import TestClient

import test_disease_page_p6 as p6
from moonlight import api, disease_page, fetch, ot_copy, trials

P4 = p6.P4
READ = p6.ROOT / "tests" / "tab_counts_g16" / "read.js"

PAH, HPAH, RA, C3G, FRAGILE_X = p6.PAH, p6.HPAH, p6.RA, p6.C3G, p6.FRAGILE_X
T2D, AML, CUSHING, EPILEPSY, ASTHMA, PARKINSON = ("MONDO_0005148", "MONDO_0018874", "MONDO_0018912",
                                                  "MONDO_0005027", "MONDO_0004979", "MONDO_0005180")
SLUGS = {**p6.SLUGS, T2D: "type-2-diabetes-mellitus", AML: "acute-myeloid-leukemia", CUSHING: "cushing-syndrome",
         EPILEPSY: "epilepsy", ASTHMA: "asthma", PARKINSON: "parkinson-disease"}

# The Approved tab's number on each page: the main list only (the ticket's "Expected").
# FOLD1 (MAIN 8): RA 51 -> 48 and asthma 48 -> 42, salt and ester cards folded into their parents' cards
# SAFE7 (MAIN 17): asthma 42 -> 41. C-649 moves aclidinium into the red box, off the main list.
APPROVED = {FRAGILE_X: 0, HPAH: 0, PAH: 11, RA: 48, T2D: 44, AML: 15, CUSHING: 4, EPILEPSY: 23, ASTHMA: 41,
            C3G: 2}
WIDER_TITLE = "Approved for a wider group"
OPPOSITE_TITLE = "These push the opposite way to the approved medicines for this disease."
APPROVED_EMPTY_START = "The database lists no approved medicine under this exact name."

pytestmark = [pytest.mark.salt_parents, pytest.mark.wider_labels, pytest.mark.pmda_summaries,
              pytest.mark.approval_years]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("g16")
    cut = folder / "proof_cut.sqlite"
    cut.write_bytes(lzma.decompress(p6.CUT.read_bytes()))
    out = folder / "pages.sqlite"
    import conftest
    with pytest.MonkeyPatch.context() as mp:
        p6._restore_doors(mp)
        mp.setenv(ot_copy.FILE_ENV, str(cut))
        mp.setattr(conftest, "_years_on", True)
        try:
            P4.build(cut, out, sorted(SLUGS.items()), workers=1, log=lambda line: None)
        finally:
            P4.stop_app()
            ot_copy.forget()
            api.forget_answers()
    return {"cut": cut, "pages": out}


@pytest.fixture(scope="module")
def rows(built):
    lite = sqlite3.connect(built["pages"])
    lite.row_factory = sqlite3.Row
    found = {r["id"]: dict(r) for r in lite.execute("select * from page")}
    lite.close()
    return found


def _serve(built, mp):
    mp.setenv(ot_copy.FILE_ENV, str(built["cut"]))
    ot_copy.forget()
    mp.setattr(fetch, "_post_json", p6._door_for_today(built["cut"]))
    mp.setattr(fetch, "_send", P4.refuse_http)
    mp.setattr(api, "_pages", disease_page.Pages.open(built["pages"]))
    mp.setattr(api, "_trials", trials.Trials.open())
    mp.setattr(api, "_today", lambda: p6.TODAY)
    mp.delenv(api.REDIRECT_SETTING, raising=False)


@pytest.fixture
def site(built, monkeypatch):
    _serve(built, monkeypatch)
    yield TestClient(api.app, follow_redirects=False)
    ot_copy.forget()
    api.forget_answers()


text_of, element, opening_tag = p6.text_of, p6.element, p6.opening_tag


def summary_of(page, box_id):
    box = element(page, box_id)
    summary = re.search(r"(?s)<summary>(.*?)</summary>", box).group(1)
    summary = re.sub(r'(?s)<span data-part="tap">.*?</span>', "", summary)
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"(?s)<[^>]+>", "", summary))).strip()  # as textContent


# ---------------------------------------------------------- the server page

@pytest.mark.parametrize("disease_id", list(APPROVED))
def test_the_server_approved_tab_counts_its_main_list(site, rows, disease_id):
    _, page = p6.get(site, "/disease/" + SLUGS[disease_id])
    row = rows[disease_id]
    assert text_of(element(page, "tab-approved")) == f"Approved ({APPROVED[disease_id]})"
    assert row["approved_main"] == APPROVED[disease_id]  # pages.sqlite's approved_main
    assert len(re.findall(r'<article class="card"', element(page, "approved-cards"))) == APPROVED[disease_id]
    tiles = text_of(element(page, "tiles"))  # the first tile says the same number (D2-H: on every page)
    assert tiles.startswith(f"{APPROVED[disease_id]} medicine"), tiles


@pytest.mark.parametrize("disease_id", list(APPROVED))
def test_the_server_in_trials_tab_does_not_change(site, rows, disease_id):
    _, page = p6.get(site, "/disease/" + SLUGS[disease_id])
    assert text_of(element(page, "tab-trials")) == f"In trials ({rows[disease_id]['trials_tab']})"


def test_heritable_pah_reads_0_with_the_empty_words_then_its_wider_box(site, rows):
    _, page = p6.get(site, "/disease/heritable-pulmonary-arterial-hypertension")
    wider = rows[HPAH]["approved_wider"]
    assert wider == 13  # D2-E: 14 -> 13
    assert text_of(element(page, "tab-approved")) == "Approved (0)"
    assert "hidden" not in opening_tag(page, "approved-empty")
    assert text_of(element(page, "approved-empty")).startswith(APPROVED_EMPTY_START)
    assert summary_of(page, "wider-box") == f"{WIDER_TITLE} ({wider})"
    assert " open" in opening_tag(page, "wider-box")  # open when it is all there is, as before
    panel = element(page, "panel-approved")
    assert panel.index('id="approved-empty"') < panel.index('id="wider-box"')  # the words, then the box


def test_fragile_x_reads_0_and_says_so(site, rows):
    _, page = p6.get(site, "/disease/fragile-x-syndrome")
    row = rows[FRAGILE_X]
    assert row["approved_main"] == row["approved_wider"] == row["approved_narrower"] == 0  # D2-E
    assert text_of(element(page, "tab-approved")) == "Approved (0)"
    assert "hidden" not in opening_tag(page, "approved-empty")


@pytest.mark.parametrize("disease_id", list(APPROVED))
def test_every_server_box_shows_its_own_count(site, disease_id):
    _, page = p6.get(site, "/disease/" + SLUGS[disease_id])
    for box in re.finditer(r'<details class="wider-box" id="([\w-]+)"(?! hidden)', page):
        # Ticket CHG1. What changed uses the same folded box and is not a counted list.
        if box.group(1) == "what-changed":
            continue
        cards = len(re.findall(r'<article class="card"', element(page, box.group(1))))
        assert summary_of(page, box.group(1)).endswith(f"({cards})") or box.group(1) == "ctgov-only-box", box.group(1)


def test_the_first_tab_and_box_defaults_do_not_change(site):
    _, page = p6.get(site, "/disease/pulmonary-arterial-hypertension")
    assert 'aria-current="true"' in opening_tag(page, "tab-approved")
    assert " open" not in opening_tag(page, "wrong-box") and " open" not in opening_tag(page, "no-regulator-box")


# ---------------------------------------------------------- the browser page

def _free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


WIDTHS = (360, 390)
BROWSER = list(APPROVED) + [PARKINSON]


@pytest.fixture(scope="module")
def drawn(built):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    pages = []
    for disease_id in BROWSER:
        for width in WIDTHS:
            pages.append({"key": f"today {disease_id} {width}", "url": f"/?disease={disease_id}", "width": width})
            pages.append({"key": f"hydrated {disease_id} {width}", "url": "/disease/" + SLUGS[disease_id],
                          "width": width})
    import conftest
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(conftest, "_years_on", True)
        _serve(built, mp)
        port = _free_port()
        server = uvicorn.Server(uvicorn.Config(api.app, host="127.0.0.1", port=port, log_level="error",
                                               lifespan="off"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        while not server.started:
            time.sleep(0.05)
        try:
            run = subprocess.run([node, str(READ), f"http://127.0.0.1:{port}", json.dumps(pages)],
                                 capture_output=True, text=True, timeout=1500)
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            ot_copy.forget()
            api.forget_answers()
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def _both(drawn, disease_id):
    return [drawn[f"{kind} {disease_id} {width}"] for kind in ("today", "hydrated") for width in WIDTHS]


@pytest.mark.parametrize("disease_id", list(APPROVED))
def test_the_browser_approved_tab_counts_its_main_list(drawn, rows, site, disease_id):
    _, server_page = p6.get(site, "/disease/" + SLUGS[disease_id])
    for one in _both(drawn, disease_id):
        assert one["errors"] == []
        assert one["counts"]["approved"] == f"({APPROVED[disease_id]})"
        assert one["main"]["approved"] == APPROVED[disease_id]
        # Both render paths give the same numbers.
        assert one["counts"]["approved"] == text_of(element(server_page, "tab-approved")).split(" ", 1)[1]
        assert one["counts"]["trials"] == f"({rows[disease_id]['trials_tab']})"  # unchanged
        assert one["fits"]


def test_parkinson_new_clues_counts_45_and_its_opposite_box_45(drawn):
    # FOLD1 (MAIN 8): New clues 46 -> 45 and the opposite box 48 -> 45, after the folds
    for one in _both(drawn, PARKINSON):
        assert one["errors"] == []
        assert one["counts"]["clues"] == "(45)"
        assert one["main"]["clues"] == 45
        assert ["opposite-box", f"{OPPOSITE_TITLE} (45)", "shut"] in one["boxes"]
        assert one["fits"]


def test_asthma_new_clues_drop_by_their_folded_count(drawn):
    for one in _both(drawn, ASTHMA):
        assert one["counts"]["clues"] == f"({one['main']['clues']})"
        folded = [box for box in one["boxes"] if box[0] == "opposite-box"]
        assert folded, "asthma has an opposite-way box"
        boxed = int(re.search(r"\((\d+)\)$", folded[0][1]).group(1))
        # the old New clues (126 before FOLD1, 118 after its folds), less its folded count
        assert one["main"]["clues"] + boxed == 118


def test_the_browser_heritable_pah_shows_the_empty_words_then_its_box(drawn):
    for one in _both(drawn, HPAH):
        assert one["counts"]["approved"] == "(0)"
        assert one["empty"]["approved"]
        assert ["wider-box", f"{WIDER_TITLE} (13)", "open"] in one["boxes"]


@pytest.mark.parametrize("disease_id", BROWSER)
def test_every_browser_box_shows_its_own_count(drawn, disease_id):
    for one in _both(drawn, disease_id):
        for box_id, heading, _ in one["boxes"]:
            assert re.search(r"\(\d+( trials?)?\)$", heading), (box_id, heading)
