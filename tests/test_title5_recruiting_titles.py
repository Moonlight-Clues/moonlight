"""Ticket TITLE5. Listed pages with trials recruiting now: title and description. No network."""
import pytest

from moonlight import disease_page as dp

BARTH = "MONDO_0010543"


def _row(**changes):
    row = {"id": "MONDO_0000001", "name": "Example disease", "level": dp.LISTED,
           "approved_main": 0, "approved_red": 0, "approved_no_regulator": 0, "approved_narrower": 0,
           "approved_wider": 0, "trials_tab": 0, "slug": "example"}
    row.update(changes)
    return row


def _rec(total, by_invitation=0):
    return {"checked": "2026-12-10", "total": total, "by_invitation_total": by_invitation,
            "countries": [], "trials": []}


def test_words_are_the_ticket_words():
    assert dp.L27_TITLE == "{name}: approved medicines, trials recruiting now"
    assert dp.L28_TITLE == "{name}: clinical trials recruiting now"
    assert dp.L29_SOME == "{r} trials recruiting now for {name}."
    assert dp.L30_ONE == "1 trial recruiting now for {name}."
    assert dp.L31_APPROVED == "Approved medicines: {n}."
    assert dp.L32_TRIALS == "Medicines in trials: {t}."
    assert dp.L33_SOURCES == "From Open Targets and ClinicalTrials.gov."


def test_example_1_approved_pah():
    row = _row(name="pulmonary arterial hypertension", approved_main=14, trials_tab=52)
    shown = dp.display_name(row["id"], row["name"])
    assert shown == "Pulmonary arterial hypertension"
    title, description = dp.title_and_description(row, _rec(12))
    # all four candidates are over 60 characters here (L28 alone is 64), so today's title stands
    assert all(len(f.format(name=shown) + s) > 60 for f in (dp.L27_TITLE, dp.L28_TITLE) for s in (" | Moonlight", ""))
    assert title == dp.shorten_title(dp.W137.format(name=shown) + " | Moonlight", shown)
    full = ("12 trials recruiting now for pulmonary arterial hypertension. Approved medicines: 14. "
            "Medicines in trials: 52. From Open Targets and ClinicalTrials.gov.")
    short = full.replace(" From Open Targets and ClinicalTrials.gov.", "")
    assert description == (full if len(full) < dp.SEARCH_DESCRIPTION_LIMIT else short)


def test_title_is_the_first_candidate_that_fits():
    title, _ = dp.title_and_description(_row(name="gout", approved_main=3, trials_tab=1), _rec(2))
    assert title == "Gout: approved medicines, trials recruiting now | Moonlight"  # 59
    title, _ = dp.title_and_description(_row(name="asthma", approved_main=3, trials_tab=1), _rec(2))
    assert title == "Asthma: approved medicines, trials recruiting now"  # with the suffix 61
    title, _ = dp.title_and_description(_row(name="asthma", approved_main=0, trials_tab=1), _rec(2))
    assert title == "Asthma: clinical trials recruiting now | Moonlight"


def test_fallthrough_to_each_later_candidate():
    def title_for(name, approved):
        return dp.title_and_description(_row(name=name, approved_main=approved, trials_tab=1), _rec(3))[0]

    suffix = " | Moonlight"
    l27 = len(dp.L27_TITLE.format(name=""))
    l28 = len(dp.L28_TITLE.format(name=""))
    assert (l27, l28) == (43, 32)
    name = "A" * (60 - l27 - 12)  # L27 + suffix is exactly 60
    assert title_for(name, 1) == dp.L27_TITLE.format(name=name) + suffix
    name = "A" * (60 - l27 - 12 + 1)  # one over: L27 alone
    assert title_for(name, 1) == dp.L27_TITLE.format(name=name)
    # L28 + suffix is never reached with approved medicines: L27 alone fits every name L28 + suffix does
    name = "A" * (60 - l27 + 1)  # L27 alone one over: L28 alone
    assert title_for(name, 1) == dp.L28_TITLE.format(name=name)
    name = "A" * (60 - l28 - 12 + 1)  # without approved medicines, L28 + suffix one over: L28 alone
    assert title_for(name, 0) == dp.L28_TITLE.format(name=name)
    # approved_main == 0 never uses L27
    name = "A" * (60 - l28 - 12)
    assert title_for(name, 0) == dp.L28_TITLE.format(name=name) + suffix


def test_example_2_barth_override_loses_and_description():
    row = _row(id=BARTH, name="Barth syndrome", approved_main=0, trials_tab=3, slug="barth-syndrome")
    assert BARTH in dp.title_overrides()
    title, description = dp.title_and_description(row, _rec(1))
    assert title == "Barth syndrome: clinical trials recruiting now | Moonlight"
    assert description == ("1 trial recruiting now for Barth syndrome. Medicines in trials: 3. "
                           "From Open Targets and ClinicalTrials.gov.")


@pytest.mark.parametrize("recruiting", (None, _rec(0, by_invitation=2)), ids=("none", "zero-total"))
@pytest.mark.parametrize("name,approved", (("Barth syndrome", 0), ("Asthma", 4)))
def test_example_3_not_r_is_unchanged(recruiting, name, approved):
    disease_id = BARTH if name == "Barth syndrome" else "MONDO_0004979"
    row = _row(id=disease_id, name=name, approved_main=approved, trials_tab=3)
    mid = dict(row)
    base_description = dp.search_description(row, recruiting)
    title, description = dp.title_and_description(row, recruiting)
    assert description == base_description
    assert "recruiting now" not in title
    assert row == mid


def test_example_4_unlisted_is_unchanged():
    row = _row(level="kept", name="Some disease", approved_main=2, trials_tab=2)
    title, description = dp.title_and_description(row, _rec(5))
    assert title == "Some disease | Moonlight"
    assert description is None


def test_example_5_long_name_keeps_todays_title():
    name = "A" * 40  # L28 alone is 76
    row = _row(name=name, approved_main=2, trials_tab=1)
    title, description = dp.title_and_description(row, _rec(2))
    assert title == dp.shorten_title(dp.W137.format(name=name) + " | Moonlight", name)
    assert description is not None and description.startswith("2 trials recruiting now for ")


def test_description_drops_l33_then_l32_then_l31_then_falls_back():
    def desc(name, approved=5, t=7, r=2):
        return dp.title_and_description(_row(name=name, approved_main=approved, trials_tab=t), _rec(r))[1]

    def build(name, parts):
        return " ".join(parts)

    for name in ("A" * k for k in range(1, 90)):
        d = desc(name)
        first = dp.L29_SOME.format(r=2, name=dp._mid_sentence(name, name))
        a, t, s = dp.L31_APPROVED.format(n=5), dp.L32_TRIALS.format(t=7), dp.L33_SOURCES
        for one in (" ".join([first, a, t, s]), " ".join([first, a, t]), " ".join([first, a]), first):
            if len(one) < dp.SEARCH_DESCRIPTION_LIMIT:
                assert d == one
                break
        else:
            assert d == dp.search_description(_row(name=name, approved_main=5, trials_tab=7), _rec(2))


def test_sections_left_out_when_zero():
    row = _row(name="gout", approved_main=0, trials_tab=0)
    _, description = dp.title_and_description(row, _rec(4))
    assert description == "4 trials recruiting now for gout. From Open Targets and ClinicalTrials.gov."


def test_og_tags_follow(monkeypatch):
    row = _row(id=BARTH, name="Barth syndrome", trials_tab=3, slug="barth-syndrome")
    title, description = dp.title_and_description(row, _rec(1))
    head = dp._head(title, description, "https://x/disease/barth-syndrome", "index")
    assert f'<meta property="og:title" content="{title}">' in head
    assert f'<meta property="og:description" content="{description}">' in head
