"""Ticket DOCTOR1g. Doctor View's words, signed Shreshth 13 Dec 2026. Every word is pinned here.

No network. Pages are drawn from a small view, as in DOCTOR1b's tests.
"""

import json
import pathlib
import re

import pytest

from moonlight import department_pages as dp, doctor_view as dv
from tests.test_department_pages_doctor1b import EXTRAS, _dept, _index, _text, _view

SRC = (pathlib.Path(__file__).resolve().parent.parent / "moonlight" / "department_pages.py").read_text(encoding="utf-8")

PLAIN = {
    "cardiology": "Diseases of the heart and blood vessels.",
    "neurology": "Diseases of the brain, spinal cord and nerves.",
    "psychiatry": "Conditions of mood, thought and behaviour.",
    "nephrology-urology": "Diseases of the kidneys, urinary tract and male reproductive system.",
    "haematology": "Diseases of the blood and bone marrow.",
    "immunology": "Diseases of the immune system.",
    "endocrinology-metabolism": "Diseases of the hormone glands, nutrition and metabolism.",
    "gastroenterology-hepatology": "Diseases of the digestive system, liver and bile ducts.",
    "pulmonology": "Diseases of the lungs, airways and chest.",
    "dermatology": "Diseases of the skin, hair and nails.",
    "oncology": "Cancers and benign tumours.",
    "infectious-diseases": "Infections caused by bacteria, viruses, fungi and parasites.",
    "ophthalmology": "Diseases of the eye and vision.",
    "rheumatology-orthopaedics": "Diseases of the joints, muscles, bones and connective tissue.",
    "obstetrics-gynaecology": "Diseases of pregnancy, the female reproductive system and the breast.",
    "ear-nose-throat": "Diseases of the ear, nose and throat.",
}


WORDS = ("KIND INDEX_TITLE INDEX_LINE DEPARTMENTS DISEASES A_LABEL T_LABEL A_COL T_COL NAME_COL NOT_TITLE STRIP_KEY "
         "STRIP_LABEL LETTERS_LABEL CHIPS_LABEL CHIPS ORDER ORDERS SHOWING CHIP_WORDS JOIN GAP GAP_LINK INDEX_GAP "
         "MEDICINES_SOURCE CRUMB_HOME PLAIN NOT_FIRST").split()


@pytest.mark.parametrize("name", WORDS)
def test_every_word_constant_is_marked_signed_on_13_dec(name):
    line = next(l for l in SRC.splitlines() if re.match(rf"{name}\b[^=]*= ", l))
    assert "signed Shreshth 2026-12-13" in line, name


def test_beta_keeps_its_12_dec_mark():
    line = next(l for l in SRC.splitlines() if l.startswith("BETA = "))
    assert "signed 2026-12-12" in line and "2026-12-13" not in line


def test_the_index_line():
    assert dp.INDEX_LINE == ("Diseases grouped by hospital department. Each shows how many of its diseases have an "
                             "approved medicine and how many have a trial recruiting.")
    assert dp.INDEX_LINE in _text(_index())


def test_the_gap_lines():
    assert dp.GAP == "Some diseases are not in any department yet, so one may be missing here. The full list is in"
    assert dp.INDEX_GAP == ("A disease can sit in more than one department. Some are not in any department yet; "
                            "the full list is in")
    assert re.search(re.escape(dp.GAP) + r" <a href=\"/diseases\">Diseases A to Z</a>\.</p>", _dept())
    assert re.search(re.escape(dp.INDEX_GAP) + r" <a href=\"/diseases\">Diseases A to Z</a>\.</p>", _index())


def test_the_first_does_not_mean_bullet_is_Shreshths_and_the_disease_page_keeps_its_own():
    from moonlight import disease_page
    first = "Approved means approved in at least one country, according to the database. Nothing here says how well any medicine works."
    assert dp.NOT_LINES[0] == first
    for page in (_dept(), _index()):
        assert f"<ul><li>{first}</li>" in page
    assert "Listed A to Z" not in dp.NOT_LINES[0]
    assert disease_page.APPROVED_WORDS.startswith("Already approved for this disease in at least one country")


def test_the_chip_words_and_the_join():
    assert dp.CHIP_WORDS[dv.BOTH] == "with an approved medicine and a trial recruiting"
    assert dp.CHIP_WORDS[dv.NEITHER] == "with no approved medicine and no trial recruiting"
    assert dp.CHIP_WORDS[dv.APPROVED] == "with an approved medicine"
    assert dp.CHIP_WORDS[dv.RECRUITING] == "with a trial recruiting"
    assert dp.JOIN == ", "
    page = _dept()
    words = json.loads(re.search(r'id="dv-words">(.*?)</script>', page, flags=re.S).group(1))
    assert words["join"] == ", "
    assert "W.join+what" in dp.SCRIPT and "' '+what" not in dp.SCRIPT


def test_the_showing_line_joins_with_a_comma():
    assert dp.showing_line(3, "C", dv.BOTH) == ("Showing 3 diseases starting with C, with an approved medicine "
                                                "and a trial recruiting.")
    assert dp.showing_line(3, "C", dv.ALL) == "Showing 3 diseases starting with C."
    assert dp.showing_line(1, "C", dv.BOTH) == "Showing 1 disease starting with C, with an approved medicine and a trial recruiting."
    assert dp.showing_line(2, "C", dv.NEITHER) == "Showing 2 diseases starting with C, with no approved medicine and no trial recruiting."


def test_the_trial_date_is_written_as_trials_writes_it():
    page = _text(_dept())
    assert "Trial details from ClinicalTrials.gov, checked on 7 December 2026." in page
    assert "2026-12-07" not in page
    assert "checked on 7 December 2026." in _text(_index())


def test_plain_lines_all_sixteen_are_pinned():
    assert dp.PLAIN == PLAIN and len(dp.PLAIN) == 16


@pytest.mark.parametrize("slug", sorted(PLAIN))
def test_each_plain_line_is_drawn_under_its_title(slug):
    from moonlight import departments as dep
    view = dv.build((dv.Listed("D1", "heart-failure", "heart failure", 1),), {"D1": ("A",)}, {"D1": 1}, "26.12",
                    "2026-12-07", (dep.Department(slug, slug.title(), ("A",)),), {})
    page = dp.department_page(view, view.page(slug), None, EXTRAS)
    assert f'<p class="t-line">{PLAIN[slug]}</p>' in page


def test_the_title_is_sized_by_its_own_column_and_never_breaks_inside_a_word():
    assert ".t-lead{container-type:inline-size}" in dp.CSS
    rule = (".t-sky h1.dv-h1,.t-sky h1.dx-h1{font-size:min(88px,calc(100cqi / 8.8));letter-spacing:-.045em;"
            "line-height:1.02;overflow-wrap:normal}")
    assert rule in dp.CSS
    assert "100vw" not in dp.CSS.split(".t-lead{container-type")[1].split("}")[1]
