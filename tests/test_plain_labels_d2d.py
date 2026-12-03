"""Ticket D2-D. Plain labels (Kashish's decision 6 A, 3 Dec 2026).

W212  "Medicines left out of this page"            was "Left-out counts"
W213  "No test in people yet for this disease"     was "Unclear link"
W214  "1 record in the database" / "{n} records in the database"   was "1 record" / "{n} records"
The record count sits in the card's foot, next to "Source record", not beside the name.

Both render paths: the server's disease_page.py and the script in web/index.html.
No network.
"""

import pathlib
import re

from moonlight import disease_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "web" / "index.html").read_text(encoding="utf-8")

W212 = "Medicines left out of this page"
W213 = "No test in people yet for this disease"


def card(reports):
    return {"medicine": "Sotatercept", "forms": [], "proteins": [], "reports": reports,
            "source": "https://example.org/record"}


def parts(html):
    top = html[html.index('class="card-top"'):html.index('class="card-foot"')]
    foot = html[html.index('class="card-foot"'):]
    return top, foot


# ------------------------------------------------------------- server path

def test_the_words_are_the_signed_ones():
    assert disease_page.W212 == W212 and disease_page.LEFT_OUT_TITLE == W212
    assert disease_page.W213 == W213 and disease_page.UNCLEAR_LINK == W213
    assert disease_page.W214_ONE == "1 record in the database"
    assert disease_page.W214.format(n=17) == "17 records in the database"


def test_the_server_card_puts_the_count_in_the_foot_not_beside_the_name():
    top, foot = parts(disease_page.approved_card(card(17), "Pulmonary arterial hypertension"))
    assert "reports" not in top and "record" not in top
    assert "17 records in the database" in foot
    assert foot.index("Source record") < foot.index("17 records in the database")


def test_the_server_card_says_one_record_in_the_singular():
    _, foot = parts(disease_page.approved_card(card(1), "Pulmonary arterial hypertension"))
    assert "1 record in the database<" in foot and "1 records" not in foot


# ------------------------------------------------------------- script path

def test_the_script_writes_w214_with_its_plural():
    assert ('clue.reports === 1 ? "1 record in the database" : '
            'clue.reports + " records in the database"') in PAGE
    assert '" record" : " records"' not in PAGE


def test_the_card_template_has_the_count_inside_the_foot():
    template = PAGE[PAGE.index('<template id="card-template">'):PAGE.index('<template id="report-row-template">')]
    top = template[:template.index('class="card-foot"')]
    foot = template[template.index('class="card-foot"'):]
    assert 'data-slot="reports"' not in top
    assert foot.count('data-slot="reports"') == 1


def test_the_how_to_card_shows_the_count_in_its_foot_with_the_gold_letter_i():
    guide = PAGE[PAGE.index('id="guide-card"'):]
    guide = guide[:guide.index("</article>")]
    top, foot = parts(guide)
    assert "reports" not in top
    assert '<span class="reports">8 records in the database <span class="k" aria-label="I">I</span></span>' in foot


# ------------------------------------------------------------- left-out box, both paths

def test_the_left_out_box_on_the_static_page_has_w212_and_w213():
    box = PAGE[PAGE.index('data-slot="left-out"'):]
    box = box[:box.index("</section>")]
    assert f'<h2 id="left-out-title">{W212}</h2>' in box
    assert f"<span>{W213}</span>" in box
    assert "Left-out counts" not in box and "Unclear link<" not in box


def test_the_server_and_the_static_page_draw_the_same_left_out_words():
    server = disease_page.LEFT_OUT_TITLE, disease_page.UNCLEAR_LINK, disease_page.NOT_APPROVED_ANYWHERE
    box = PAGE[PAGE.index('data-slot="left-out"'):]
    box = box[:box.index("</section>")]
    static = (re.search(r'id="left-out-title">([^<]*)<', box).group(1),
              re.search(r'id="count-unclear-link">[^<]*</strong><span>([^<]*)<', box).group(1),
              re.search(r'id="count-not-approved">[^<]*</strong><span>([^<]*)<', box).group(1))
    assert server == static
