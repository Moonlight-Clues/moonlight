"""Ticket TRIALSYN1. The whole Barth syndrome page, with the synonym switch off and on.

Off (the default): the page is the same HTML as main, byte for byte, for a fixed
fingerprint. On: a recruiting trial filed under more than 5 conditions, reached
through an exact synonym, sits on its own line under In trials and is not counted
in the In trials number or mixed into the direct recruiting list.

NCT05554835 lists Barth syndrome among 18 conditions. It is not in the trials
file, so it is not a direct trial. The two direct trials stay where they are.
"""

import datetime
import hashlib
import pathlib

import pytest

from moonlight import api, disease_page, trials

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures" / "trialsyn1"
PAGES = FIXTURES / "barth_pages.sqlite"
TRIALS = FIXTURES / "barth_trials.sqlite"
DISEASE = "MONDO_0010543"
TODAY = datetime.date(2026, 12, 10)
# The page rendered from these fixtures on main, before this ticket, with the
# fingerprint below. Header and footer are included; the fingerprint is fixed
# so the footer does not move.
OFF_SHA = "709d59502637b74b175ced74acaa866bdcb3e43e6cf1083abe7e37815411ca72"
AMONG = "Also lists this condition among others"
WIDE_TRIAL = "NCT05554835"  # 18 conditions, recruiting, not a direct link
DIRECT_TRIAL = "NCT07531251"


def _page(on: bool):
    if on:
        import os
        os.environ["TRIALS_SYNONYMS_ENABLED"] = "1"
    else:
        import os
        os.environ.pop("TRIALS_SYNONYMS_ENABLED", None)
    pages = disease_page.Pages.open(PAGES)
    row = pages.by_slug("barth-syndrome")
    file = trials.Trials.open(TRIALS)
    recruiting = api._recruiting(DISEASE, file, today=TODAY)
    html = disease_page.render(
        row, pages.record, recruiting=recruiting, fingerprint="fixedfp",
        paper_url="https://example.invalid/paper")
    return html, recruiting


def _sha(html: str) -> str:
    return hashlib.sha256(html.encode()).hexdigest()


def test_the_switch_off_barth_page_matches_main(monkeypatch):
    monkeypatch.delenv("TRIALS_SYNONYMS_ENABLED", raising=False)
    html, recruiting = _page(False)
    assert _sha(html) == OFF_SHA
    assert AMONG not in html
    assert WIDE_TRIAL not in html
    assert {item["nct_id"] for item in recruiting["trials"]} == {DIRECT_TRIAL}
    assert recruiting["total"] == 1


def test_the_switch_on_barth_page_puts_the_wide_trial_on_its_own_line(monkeypatch):
    monkeypatch.setenv("TRIALS_SYNONYMS_ENABLED", "1")
    html, recruiting = _page(True)
    assert 'id="tab-trials"' in html and "(1)</span>" in html[html.index('id="tab-trials"'):html.index('id="tab-trials"') + 400]
    assert 'id="recruiting-number" aria-hidden="true">1<' in html
    assert 'id="first-tab-line">No medicine is listed as approved for this exact name in Open Targets. 1 medicine is in trials for it.</p>' in html
    among = html[html.index('id="also-among-others"'):html.index('id="finished-note"')]
    assert AMONG in among
    assert WIDE_TRIAL in among
    recruiting_panel = html[html.index('id="recruiting-panel"'):html.index('id="panel-trials"')]
    assert WIDE_TRIAL not in recruiting_panel
    assert {item["nct_id"] for item in recruiting["trials"]} == {DIRECT_TRIAL}
    assert recruiting["total"] == 1
    off, _ = _page(False)
    assert _sha(off) == OFF_SHA
    assert html != off
    assert AMONG not in off


def test_an_empty_among_line_does_not_change_the_in_trials_panel():
    facts = {"ctgov_only": {"trials": 0, "cards": []}}
    plain, plain_count = disease_page.trials_panel(facts, "Barth syndrome", True)
    same, same_count = disease_page.trials_panel(facts, "Barth syndrome", True, "")
    assert plain == same
    assert plain_count == same_count == 0
    assert "also-among-others" not in plain


def test_a_wide_trial_is_not_added_to_the_in_trials_count():
    facts = {"ctgov_only": {"trials": 0, "cards": []}}
    row = ('<p class="trials-count" id="also-among-others">Also lists this condition among others</p>'
           '<ul class="studies" id="also-among-others-rows"><li>NCT05554835</li></ul>')
    panel, count = disease_page.trials_panel(facts, "Barth syndrome", True, row)
    assert count == 0
    assert "NCT05554835" in panel
    assert panel.index("also-among-others") < panel.index("finished-note")
