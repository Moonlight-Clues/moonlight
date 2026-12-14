"""Ticket OT2. The proof disease pages, drawn from Open Targets 26.12.

The 18 proof diseases are drawn from the 26.12 proof cut (tests/fixtures/pages_p4/proof_cut_26_12.sqlite.xz, made by
scripts/build_pages.py cut from the 26.12 copy), on each of the four views (72 addresses). docs/OT2_26_12_move.md
gives the difference from the 26.09 cut, page by page, by reason.

PIN1b (MAIN 14, 14 Dec 2026): these 72 pages used to be pinned by hash (tests/ot2/disease_pages_26_12.json and its
"before" files, re-recorded by every page change). The pins are gone. The test below checks what OT2 is about
instead: every address answers, carries the site's own header and footer, names the 26.12 release and carries
the safety line. What the pages say is checked by each ticket's own tests (CHG1's box and feed link in
tests/test_what_changed_chg1.py). test_zz_trialgap2.py and test_zz_narrow1_narrower_hand.py borrow TODAY.

No network.
"""

import pathlib
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import chrome  # noqa: E402  (tests/chrome.py: the header and footer are the pieces')

from moonlight import api, disease_page, fetch, ot_copy, trials, version  # noqa: E402

pytestmark = helper.MARKS
TODAY = __import__("datetime").date(2026, 12, 3)  # the same day the 26.09 pages are drawn on


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    return helper.build_pages(tmp_path_factory.mktemp("ot2"), cut_xz=helper.CUT_26_12)


def draw(built, monkeypatch):
    """{address: page text} for the 72 addresses, drawn from the 26.12 cut."""
    cut, pages = built
    monkeypatch.setenv(ot_copy.FILE_ENV, str(cut))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", helper.P4.refuse_http)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(pages))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(api, "_today", lambda: TODAY)
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    site = TestClient(api.app, follow_redirects=False)
    found = {}
    try:
        for _disease_id, slug in helper.proof_slugs():
            for view in helper.VIEWS:
                answer = site.get(f"/disease/{slug}{view}")
                assert answer.status_code == 200, slug
                found[f"/disease/{slug}{view}"] = answer.text
    finally:
        ot_copy.forget()
        api.forget_answers()
    return found


def test_every_proof_page_on_26_12_answers_with_the_chrome_the_release_and_the_safety_line(
        built, monkeypatch, no_hidden_trials):
    found = draw(built, monkeypatch)
    assert len(found) == 18 * len(helper.VIEWS)
    for address, text in found.items():
        facts = chrome.check(text)  # the header and footer are exactly tests/chrome.py's pieces
        assert facts["release"] == "26.12", address
        assert text.count(disease_page.CAUTION_LINE) >= 1, address
        slug = address.split("?")[0]
        assert f'<link rel="canonical" href="https://moonlightclues.com{slug}">' in text, address
