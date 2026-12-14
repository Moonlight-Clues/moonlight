"""Ticket TRIALSYN1. Whole disease pages with the synonym switch off and on.

Off (the default): Barth syndrome is the same HTML as main, byte for byte, for a
fixed fingerprint. Barth gains nothing: its only extra registry trial is
observational and matched by its own name, and this ticket does not use those.

On, for narcolepsy-cataplexy syndrome: synonym trials with 5 conditions or
fewer join the recruiting list after the direct trials. A trial filed under
more than 5 conditions is not shown. The In trials tab number does not change.
"""

import datetime
import hashlib
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import da2_restore  # ticket DA2: layout CSS/HTML, undone first (tests/da2_restore.py)
import handnote1_restore  # ticket HANDNOTE1: the newest change, undone first (tests/handnote1_restore.py)

from moonlight import api, disease_page, trials  # noqa: E402

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures" / "trialsyn1"
PAGES = FIXTURES / "two_pages.sqlite"
TRIALS = FIXTURES / "two_trials.sqlite"
TODAY = datetime.date(2026, 12, 10)
# The Barth page rendered from these fixtures on main, before this ticket, with
# the fingerprint below. Header and footer are included; the fingerprint is fixed
# so the footer does not move.
OFF_SHA = "20a0f966b63b25608642947a2d25aa1468140753f64ca6f7dc30427bd80c6d55"
BARTH = "MONDO_0010543"
BARTH_DIRECT = "NCT07531251"
# Observational, matched by the disease's own name. Not a synonym link.
BARTH_LEFT_OUT = "NCT05554835"
# Narcolepsy-cataplexy syndrome, Orphanet:2073. Replaces intracranial
# hemorrhage: that disease has no Orphanet cross-reference, and NCT06878066
# was a thrombolysis trial that listed hemorrhage as a complication.
NARCOLEPSY = "MONDO_0016158"
# Six conditions. Not linked: a trial filed under more than 5 conditions is left out.
WIDE_TRIAL = "NCT06383806"
# Five conditions or fewer: these join the recruiting list.
NARROW = ["NCT06457945", "NCT06484348"]
DIRECT = ["NCT07540897", "NCT07646678", "NCT07633301", "NCT07598708", "NCT07455383",
          "NCT06809803", "NCT07871006", "NCT07096674", "NCT06767683", "NCT06752668",
          "NCT05816382"]


def _page(on: bool, slug: str, disease_id: str):
    import os
    if on:
        os.environ["TRIALS_SYNONYMS_ENABLED"] = "1"
    else:
        os.environ.pop("TRIALS_SYNONYMS_ENABLED", None)
    pages = disease_page.Pages.open(PAGES)
    row = pages.by_slug(slug)
    file = trials.Trials.open(TRIALS)
    recruiting = api._recruiting(disease_id, file, today=TODAY)
    html = disease_page.render(
        row, pages.record, recruiting=recruiting, fingerprint="fixedfp",
        paper_url="https://example.invalid/paper")
    return html, recruiting


def _sha(html: str) -> str:
    return hashlib.sha256(da2_restore.restore(handnote1_restore.restore(html)).encode()).hexdigest()


def test_the_switch_off_barth_page_matches_main(monkeypatch):
    monkeypatch.delenv("TRIALS_SYNONYMS_ENABLED", raising=False)
    html, recruiting = _page(False, "barth-syndrome", BARTH)
    assert _sha(html) == OFF_SHA
    assert BARTH_LEFT_OUT not in html
    assert {item["nct_id"] for item in recruiting["trials"]} == {BARTH_DIRECT}
    assert recruiting["total"] == 1


def test_the_switch_on_barth_page_stays_the_same(monkeypatch):
    monkeypatch.setenv("TRIALS_SYNONYMS_ENABLED", "1")
    html, recruiting = _page(True, "barth-syndrome", BARTH)
    assert _sha(html) == OFF_SHA
    assert BARTH_LEFT_OUT not in html
    assert {item["nct_id"] for item in recruiting["trials"]} == {BARTH_DIRECT}
    assert recruiting["total"] == 1


def test_five_or_fewer_join_recruiting_and_a_wider_trial_is_left_out(monkeypatch):
    monkeypatch.delenv("TRIALS_SYNONYMS_ENABLED", raising=False)
    off, off_recruiting = _page(False, "narcolepsy-cataplexy-syndrome", NARCOLEPSY)
    monkeypatch.setenv("TRIALS_SYNONYMS_ENABLED", "1")
    html, recruiting = _page(True, "narcolepsy-cataplexy-syndrome", NARCOLEPSY)
    assert 'id="tab-trials"' in off and 'id="tab-trials"' in html
    off_tab = off[off.index('id="tab-trials"'):off.index('id="tab-trials"') + 400]
    on_tab = html[html.index('id="tab-trials"'):html.index('id="tab-trials"') + 400]
    assert "(3)</span>" in off_tab and off_tab == on_tab
    off_ids = [item["nct_id"] for item in off_recruiting["trials"]]
    on_ids = [item["nct_id"] for item in recruiting["trials"]]
    assert off_ids == DIRECT
    assert on_ids[:len(DIRECT)] == DIRECT
    assert all(nct in on_ids for nct in NARROW)
    assert WIDE_TRIAL not in on_ids and WIDE_TRIAL not in html
    assert recruiting["total"] == off_recruiting["total"] + len(NARROW)
    assert "also-among-others" not in html and "also-among-others" not in off
