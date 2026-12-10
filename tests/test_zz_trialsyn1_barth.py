"""Ticket TRIALSYN1. Whole disease pages with the synonym switch off and on.

Off (the default): Barth syndrome is the same HTML as main, byte for byte, for a
fixed fingerprint. Barth gains nothing: its only extra registry trial is
observational and matched by its own name, and this ticket does not use those.

On, for narcolepsy-cataplexy syndrome: a recruiting trial reached through an
exact synonym and filed under more than 5 conditions sits on its own line at
the end of the In trials panel, after the trial cards. It is not counted in
the In trials number and not mixed into the direct recruiting list. Synonym
trials with 5 conditions or fewer join the recruiting list after the direct
trials.
"""

import datetime
import hashlib
import pathlib

from moonlight import api, disease_page, trials

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures" / "trialsyn1"
PAGES = FIXTURES / "two_pages.sqlite"
TRIALS = FIXTURES / "two_trials.sqlite"
TODAY = datetime.date(2026, 12, 10)
# The Barth page rendered from these fixtures on main, before this ticket, with
# the fingerprint below. Header and footer are included; the fingerprint is fixed
# so the footer does not move.
OFF_SHA = "709d59502637b74b175ced74acaa866bdcb3e43e6cf1083abe7e37815411ca72"
AMONG = "Also lists this condition among others"
BARTH = "MONDO_0010543"
BARTH_DIRECT = "NCT07531251"
# Observational, matched by the disease's own name. Not a synonym link.
BARTH_LEFT_OUT = "NCT05554835"
# Narcolepsy-cataplexy syndrome, Orphanet:2073. Replaces intracranial
# hemorrhage: that disease has no Orphanet cross-reference, and NCT06878066
# was a thrombolysis trial that listed hemorrhage as a complication.
NARCOLEPSY = "MONDO_0016158"
# NCT06383806 studies nightmares in adults with narcolepsy. Its six conditions
# are narcolepsy, narcolepsy type 1, narcolepsy with cataplexy, narcolepsy
# without cataplexy, nightmare, and nightmare disorder. The matched synonym
# "narcolepsy type 1" is the disease itself, not an outcome of some other trial.
WIDE_TRIAL = "NCT06383806"
# The same disease, 5 conditions or fewer: these join the recruiting list.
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
    return hashlib.sha256(html.encode()).hexdigest()


def test_the_switch_off_barth_page_matches_main(monkeypatch):
    monkeypatch.delenv("TRIALS_SYNONYMS_ENABLED", raising=False)
    html, recruiting = _page(False, "barth-syndrome", BARTH)
    assert _sha(html) == OFF_SHA
    assert AMONG not in html
    assert BARTH_LEFT_OUT not in html
    assert {item["nct_id"] for item in recruiting["trials"]} == {BARTH_DIRECT}
    assert recruiting["total"] == 1


def test_the_switch_on_barth_page_stays_the_same(monkeypatch):
    monkeypatch.setenv("TRIALS_SYNONYMS_ENABLED", "1")
    html, recruiting = _page(True, "barth-syndrome", BARTH)
    assert _sha(html) == OFF_SHA
    assert AMONG not in html
    assert BARTH_LEFT_OUT not in html
    assert {item["nct_id"] for item in recruiting["trials"]} == {BARTH_DIRECT}
    assert recruiting["total"] == 1


def test_a_wide_synonym_trial_goes_last_and_a_narrow_one_joins_recruiting(monkeypatch):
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
    assert all(nct in on_ids for nct in NARROW) and WIDE_TRIAL not in on_ids
    assert recruiting["total"] == off_recruiting["total"] + len(NARROW)
    assert AMONG not in off
    start = html.index('id="also-among-others"')
    assert html.index('id="studied-cards"') < start
    assert html.index('id="ctgov-only-box"') < start
    among = html[start:html.index("</section>", start)]
    assert AMONG in among
    assert WIDE_TRIAL in among
    assert all(nct not in among for nct in NARROW)
    recruiting_panel = html[html.index('id="recruiting-panel"'):html.index('id="panel-trials"')]
    assert WIDE_TRIAL not in recruiting_panel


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
    assert panel.index("studied-cards") < panel.index("also-among-others")
    assert panel.index("ctgov-only-box") < panel.index("also-among-others")
    assert panel.index("also-among-others") < panel.rindex("</section>")
