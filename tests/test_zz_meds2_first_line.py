"""Ticket MEDS2. A first line under the name on every full medicine page, and a search description on the listed
pages that had none. All words UNSIGNED, except the 4 Dec wording WIDER_FIRST_LINE, reused. No network.

Groups (the page's own numbers, the ones its tabs show; never New clues):
  A  a disease on the main Approved list
  B1 none there, but the folded no-regulator box holds one
  B2 none of those, but the wider-group box holds one
  C  no approval of either kind, in trials
  D  neither
With {t} = 0 the trials sentence is dropped, in first lines and descriptions alike.
"""

import re

import pytest

import meds2_restore
from moonlight import medicine_page as mp

RECORD = {"release": "26.12", "copy_built": "2026-12-05T00:00:00Z", "trials_checked": "2026-12-07"}
WIDE = "MONDO_WIDE"


def entry(n, name=None):
    return {"disease_id": f"MONDO_{n}", "disease_slug": f"disease-{n}", "disease_name": name or f"disease {n}",
            "card": {}}


def trial(n):
    return {**entry(n), "card": {"trial_phase": "Phase 2", "study_total": 3}}


def row(name="Testol", approved=0, no_regulator=0, wide=0, trials=0, page=mp.FULL, **extra):
    diseases = {"approved": [entry(i) for i in range(approved)] + [entry(900 + i) | {"disease_id": WIDE}
                                                                       for i in range(wide)],
                "no_regulator": [entry(100 + i) for i in range(no_regulator)],
                "in_trials": [trial(200 + i) for i in range(trials)]}
    return mp.row_for_tests(name=name, slug=name.lower(), diseases=diseases, page=page,
                            extra={"wide_groups": [WIDE], **extra})


# ------------------------------------------------------------------ the five first lines

@pytest.mark.parametrize("given,group,words", [
    (dict(approved=3, trials=8), "A", "Listed as approved for 3 diseases, and in trials for 8 diseases."),
    (dict(approved=1, trials=1), "A", "Listed as approved for 1 disease, and in trials for 1 disease."),
    (dict(approved=2), "A", "Listed as approved for 2 diseases."),
    (dict(approved=1), "A", "Listed as approved for 1 disease."),
    (dict(no_regulator=2, trials=4), "B1",
     "Not counted as approved here: the database lists it as approved for 2 diseases, but gives no regulator "
     "record. In trials for 4 diseases."),
    (dict(no_regulator=1, trials=1), "B1",
     "Not counted as approved here: the database lists it as approved for 1 disease, but gives no regulator "
     "record. In trials for 1 disease."),
    (dict(no_regulator=2), "B1",
     "Not counted as approved here: the database lists it as approved for 2 diseases, but gives no regulator "
     "record."),
    (dict(no_regulator=1), "B1",
     "Not counted as approved here: the database lists it as approved for 1 disease, but gives no regulator "
     "record."),
    (dict(wide=1, trials=11), "B2", "Not listed as approved for one exact disease. In trials for 11 diseases."),
    (dict(wide=1, trials=1), "B2", "Not listed as approved for one exact disease. In trials for 1 disease."),
    (dict(wide=1), "B2", "Not listed as approved for one exact disease."),
    (dict(trials=42), "C", "Not listed as approved for any disease. In trials for 42 diseases."),
    (dict(trials=1), "C", "Not listed as approved for any disease. In trials for 1 disease."),
    (dict(), "D", "Not listed as approved for any disease, and not in trials."),
])
def test_each_group_gets_its_words(given, group, words):
    assert mp.group_of(row(**given)) == group
    assert mp.first_line(row(**given)) == words


def test_the_signed_4_dec_sentence_is_reused_not_retyped():
    assert mp.first_line(row(wide=1)) == mp.WIDER_FIRST_LINE == "Not listed as approved for one exact disease."


def test_b1_counts_the_no_regulator_box_only_and_a_page_with_both_boxes_is_b1():
    both = row(no_regulator=2, wide=3)
    assert mp.group_of(both) == "B1"
    assert "approved for 2 diseases" in mp.first_line(both) and "Testol" not in mp.first_line(both)


def test_a_main_list_beats_the_boxes_and_counts_only_the_main_list():
    page = row(approved=2, no_regulator=5, wide=4, trials=1)
    assert mp.group_of(page) == "A"
    assert mp.first_line(page) == "Listed as approved for 2 diseases, and in trials for 1 disease."


def test_new_clues_never_count():
    plain = row(approved=1)
    with_clues = row(approved=1)
    with_clues["clues"] = [{"disease_slug": f"c{i}", "disease_id": f"C{i}"} for i in range(9)]
    assert mp.first_line(plain) == mp.first_line(with_clues)
    assert mp.first_line(row()) == mp.first_line(dict(row(), clues=with_clues["clues"]))  # D stays D


def test_the_trials_in_a_line_are_the_in_trials_tab_s_own_number():
    page = row(approved=1, trials=2)
    page["diseases"]["in_trials"].append(dict(page["diseases"]["approved"][0]))  # already counted on Approved
    assert mp.numbers_of(page)["trials"] == 2
    assert "in trials for 2 diseases" in mp.first_line(page)


def test_a_short_page_has_no_first_line():
    assert mp.first_line(row(approved=1, page=mp.SHORT)) == ""


# ------------------------------------------------------------------ the page

def test_the_line_sits_right_under_the_name_in_the_lede_class_and_only_once():
    page = mp.render(row(approved=2, trials=1), RECORD)
    # R2-MEDICINE: the summary is under the name's row (the name, and the drawing beside it), its first line first.
    wanted = ('<h1 id="medicine-title">Testol</h1></div></div><div class="med-sum" id="medicine-summary">'
              '<p class="muted under-name" id="first-line" data-slot="first-line">'
              'Listed as approved for 2 diseases, and in trials for 1 disease.</p>')
    assert page.count(wanted) == 1 and page.count('id="first-line"') == 1


def test_the_line_comes_before_the_database_name_and_forms_lines():
    given = row(approved=1, database_name="Testol Anhydrous")
    given["forms"] = ["Testol", "Testol sodium"]
    page = mp.render(given, RECORD)
    assert page.index('id="first-line"') < page.index('id="database-name"') < page.index('id="forms"')


def test_the_words_are_html_escaped():
    page = mp.render(row(name="A<b>&Co", no_regulator=1), RECORD)
    assert 'content="A&lt;b&gt;&amp;Co: not counted as approved' in page and "<b>&Co" not in page


def test_the_b1_line_does_not_name_the_medicine_and_its_tile_counts_the_box():
    page = mp.render(row(name="Zzzol", no_regulator=2, trials=1), RECORD)
    line = re.search(r'id="first-line"[^>]*>(.*?)</p>', page).group(1)
    assert "Zzzol" not in line and line.startswith("Not counted as approved here:")
    # Ticket COUNT1 (Harper, 17 Dec 2026): the tile counts every row of the Approved tab, the box's 2 too (was 0).
    assert re.search(r'data-tab="approved"[^>]*><span class="tab-count" data-part="count">2</span>', page)


@pytest.mark.parametrize("given", [dict(approved=1), dict(no_regulator=1), dict(wide=1), dict(trials=1), dict()])
def test_every_full_page_draws_it_and_a_short_page_does_not(given):
    assert 'data-slot="first-line"' in mp.render(row(**given), RECORD)
    assert 'data-slot="first-line"' not in mp.render(row(page=mp.SHORT, **given), RECORD)


# ------------------------------------------------------------------ descriptions

def test_b1_listed_page_gets_the_new_description():
    title, description = mp.title_and_description(row(no_regulator=2))
    assert title == "Testol | Moonlight"
    assert description == ("Testol: not counted as approved on Moonlight; the database gives no regulator record. "
                           "Source: Open Targets. Not medical advice.")
    assert mp.title_and_description(row(no_regulator=1))[1] == description  # the number is not in it
    assert "trials" not in description


def test_the_description_is_in_the_head_twice_and_only_for_that_group():
    page = mp.render(row(no_regulator=1), RECORD)
    words = mp.title_and_description(row(no_regulator=1))[1]
    assert page.count(f'content="{words}"') == 2


@pytest.mark.parametrize("given", [dict(wide=1, trials=3), dict(trials=2), dict(), dict(wide=2)])
def test_b2_c_d_and_unlisted_pages_get_no_description(given):
    assert mp.title_and_description(row(**given))[1] is None
    assert '<meta name="description"' not in mp.render(row(**given), RECORD)


def test_a_b1_page_that_is_not_listed_gets_no_description():
    unlisted = row(no_regulator=0)
    unlisted["diseases"]["no_regulator"] = [entry(1) | {"disease_id": WIDE}]  # a wide group never lists a page
    assert mp.group_of(unlisted) == "B1" and not mp.is_listed(unlisted)
    assert mp.title_and_description(unlisted)[1] is None
    assert mp.first_line(unlisted).startswith("Not counted as approved here:")  # but the first line is drawn


def test_a_group_a_description_is_left_alone():
    assert mp.title_and_description(row(approved=2, trials=1))[1] == (
        "Testol is approved for disease 0 and 1 more disease, and in trials for 1, according to Open Targets. "
        "Not medical advice.")


def test_every_b1_description_is_under_155_characters_and_a_too_long_one_is_left_out():
    for name in ("X", "A" * 20, "A" * 40, "A" * 60, "A" * 80):
        description = mp.title_and_description(row(name=name, no_regulator=1))[1]
        assert description is None or len(description) < mp.MEDS2_DESCRIPTION_MAX
    edge = len(mp.MEDS2_B1_DESCRIPTION.format(name=""))
    fits = "A" * (mp.MEDS2_DESCRIPTION_MAX - 1 - edge)  # the longest name that stays under 155
    assert len(mp.title_and_description(row(name=fits, no_regulator=1))[1]) == mp.MEDS2_DESCRIPTION_MAX - 1
    assert mp.title_and_description(row(name=fits + "A", no_regulator=1))[1] is None
    assert mp.title_and_description(row(name="A" * 80, no_regulator=1))[0] == f"{'A' * 80} | Moonlight"


# ------------------------------------------------------------------ taking it out gives the old page

@pytest.mark.parametrize("given", [dict(approved=1, trials=1), dict(no_regulator=2, trials=1), dict(wide=1),
                                   dict(trials=2), dict()])
def test_meds2_restore_gives_the_page_as_it_was_before(given, monkeypatch):
    new = mp.render(row(**given), RECORD)
    monkeypatch.setattr(mp, "first_line_html", lambda r: "")
    real = mp.title_and_description
    monkeypatch.setattr(mp, "title_and_description",
                        lambda r: (real(r)[0], None) if mp.group_of(r) == "B1" and not mp.split_approved(
                            r["diseases"], r["extra"].get("wide_groups"))[0] else real(r))
    old = mp.render(row(**given), RECORD)  # drawn with the line and the description off
    assert meds2_restore.restore(new) == old.replace(meds2_restore.CSS_RULE, "").replace(meds2_restore.HEADING_RULE, "")
    assert 'id="first-line"' not in meds2_restore.restore(new)
    assert "gives no regulator record for them. Source" not in meds2_restore.restore(new)


def test_restore_leaves_other_pages_as_they_are():
    short = mp.render(row(approved=1, page=mp.SHORT), RECORD)
    assert meds2_restore.restore("<html>a disease page</html>") == "<html>a disease page</html>"
    # a short page draws no line and no description; it only shares the sheet's heading rule
    assert meds2_restore.restore(short) == short.replace(meds2_restore.HEADING_RULE, "")
    assert 'id="first-line"' not in short


def test_no_first_line_says_open_targets_and_a_description_says_it_once():
    """Shreshth's rule (Kashish, MAIN 11): the on-page lines never name the source; the description does, once."""
    for given in (dict(approved=1, trials=2), dict(no_regulator=2, trials=1), dict(no_regulator=1), dict(wide=1, trials=3),
                  dict(trials=4), dict()):
        assert "Open Targets" not in mp.first_line(row(**given)), given
    description = mp.title_and_description(row(no_regulator=1))[1]
    assert description.count("Open Targets") == 1
