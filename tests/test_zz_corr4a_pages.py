"""Ticket CORR4a. Combination Source swapped for a single-medicine DailyMed label.

Each row of moonlight/source_overrides.json changes one thing: the link a card shows as
its Source record (the same way CORR2a swapped Source links). Two of the five cards are
drawn as a whole page through the real route, /disease/<slug>, and the Source link on
that card is the new one. Salmeterol on COPD's COMBO1 combination note is removed; other combination notes
unchanged. No network. The file
sorts among zz so CI's four-part split of the tests does not move.
"""

import json
import pathlib
import re

from fastapi.testclient import TestClient

from moonlight import api, disease_page, engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
SET = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
DIOVAN = SET + "5ddba454-f3e6-43c2-a7a6-58365d297213"
LIPITOR = SET + "a60cc18b-0631-4cf0-b021-9f52224ece65"
RUGBY = SET + "1ac05b1f-d508-4e9b-bef1-22e522ad740f"
ZETIA = SET + "174e45e0-45bb-48b7-9e60-8f6cfc1d22bb"
SEREVENT = SET + "12d9728e-6b5c-4aee-bfb0-745e542ed2e4"
NEXLIZET = SET + "3fa2108c-0300-47b8-9d34-f762af7c93c6"
ADVAIR = SET + "0bfe9d76-1b0e-47a4-831d-097168d66577"
ENTRESTO = SET + "000dc81d-ab91-450c-8eae-8eb74e72296f"
CADUET = SET + "062bf1a0-9a29-4dee-a8cb-f0d051f4c0b1"

SWAPPED = (
    ("CHEMBL1069", "MONDO_0005009", DIOVAN),   # valsartan / congestive heart failure
    ("CHEMBL1487", "MONDO_0005068", LIPITOR),  # atorvastatin / myocardial infarction
    ("CHEMBL1200370", "MONDO_0011438", RUGBY),  # benzoyl peroxide / acne
    ("CHEMBL1138", "MONDO_0005439", ZETIA),    # ezetimibe / familial hypercholesterolemia
)
PAGES = (
    ("CHEMBL1069", "MONDO_0005009", "congestive-heart-failure",
     "congestive heart failure", "Valsartan", DIOVAN),
    ("CHEMBL1487", "MONDO_0005068", "myocardial-infarction",
     "myocardial infarction", "Atorvastatin", LIPITOR),
)
NOTES = ROOT / "moonlight" / "card_notes.json"


class _Pages:
    """A tiny pages file: only the rows this test draws."""

    def __init__(self, rows):
        self.record = {"release": "26.12"}
        self._by_slug = {row["slug"]: row for row in rows}
        self._by_id = {row["id"]: row for row in rows}

    def by_slug(self, slug):
        return self._by_slug.get(slug)

    def slug_of(self, disease_id):
        row = self._by_id.get(disease_id)
        return None if row is None else row["slug"]

    def clash(self, slug):
        return []

    def has_id(self, disease_id):
        return disease_id in self._by_id


def _card(medicine_id, name, source):
    return {"id": medicine_id, "medicine": name, "forms": [name], "proteins": [],
            "source": source, "reports": 1}


def _row(disease_id, slug, name, medicine_id, medicine, source):
    return {
        "id": disease_id, "slug": slug, "name": name, "level": "listed", "release": "26.12",
        "approved_rows": 1, "approved_main": 1, "approved_red_main": 0, "approved_narrower": 0,
        "approved_wider": 0, "approved_red": 0, "approved_no_regulator": 0, "trials_tab": 0,
        "clues_main": 0, "proteins_total": 0, "proteins": [], "corrections": 1,
        "facts": {
            "disease": {"id": disease_id, "name": name},
            "about_disease": {},
            "approved": [_card(medicine_id, medicine, source)],
            "left_out": {"not_approved": 0, "unclear_link": 0},
        },
    }


def _approved(medicine_id, old):
    return engine.ApprovedMedicine(id=medicine_id, name="x", forms=("x",), clue=None,
                                   listed_sources=(old,))


def one_card(html, name):
    found = [one for one in re.findall(r'<article class="card" data-slot="card".*?</article>', html,
                                       flags=re.S)
             if re.search(rf">\s*{re.escape(name)}\s*<", one)]
    assert len(found) == 1, (name, len(found))
    return found[0]


def source_links(card):
    return re.findall(r'<a class="source-link" data-slot="source" href="([^"]*)"', card)


def test_the_swapped_rows_are_on_the_real_list_with_the_new_link():
    links = engine.source_overrides()
    for medicine_id, disease_id, url in SWAPPED:
        assert links[(medicine_id, disease_id)] == url
        assert url.startswith(SET)
    assert len(SWAPPED) <= 10


def test_salmeterol_on_copd_is_left_unchanged():
    assert engine.source_overrides()[("CHEMBL1263", "MONDO_0005002")] == SEREVENT


def test_combination_card_notes_ezetimibe_stays_salmeterol_on_copd_removed():
    notes = json.loads(NOTES.read_text(encoding="utf-8"))
    ezetimibe = [row for row in notes
                 if row["medicine_id"] == "CHEMBL1138" and row["disease_id"] == "MONDO_0005311"]
    fluticasone = [row for row in notes
                   if row["medicine_id"] == "CHEMBL1201396" and row["disease_id"] == "MONDO_0005002"]
    salmeterol = [row for row in notes
                  if row["medicine_id"] == "CHEMBL1263" and row["disease_id"] == "MONDO_0005002"]
    assert ezetimibe == [{
        "medicine_id": "CHEMBL1138", "disease_id": "MONDO_0005311", "date": "2026-12-10",
        "source": NEXLIZET,
        "note": "This approval is for a combination: bempedoic acid and ezetimibe.",
    }]
    assert fluticasone == [{
        "medicine_id": "CHEMBL1201396", "disease_id": "MONDO_0005002", "date": "2026-12-10",
        "source": ADVAIR,
        "note": "This approval is for a combination: fluticasone and salmeterol.",
    }]
    assert salmeterol == []


def test_a_row_changes_only_the_source_record_link():
    for medicine_id, disease_id, url in SWAPPED:
        old = ENTRESTO if medicine_id == "CHEMBL1069" else CADUET
        before = _approved(medicine_id, old)
        assert before.source_record == old
        after, = engine.override_sources([before], disease_id)
        assert after.source_record == url


def test_the_whole_congestive_heart_failure_page_shows_diovan_as_valsartan_source(monkeypatch):
    medicine_id, disease_id, slug, name, medicine, url = PAGES[0]
    assert engine.source_overrides()[(medicine_id, disease_id)] == url
    row = _row(disease_id, slug, name, medicine_id, medicine, url)
    monkeypatch.setattr(api, "_pages", _Pages([row]))
    monkeypatch.setattr(api, "_trials", None)
    response = TestClient(api.app, follow_redirects=False).get(f"/disease/{slug}")
    assert response.status_code == 200, response.text
    assert source_links(one_card(response.text, medicine)) == [url]


def test_the_whole_myocardial_infarction_page_shows_lipitor_as_atorvastatin_source(monkeypatch):
    medicine_id, disease_id, slug, name, medicine, url = PAGES[1]
    assert engine.source_overrides()[(medicine_id, disease_id)] == url
    row = _row(disease_id, slug, name, medicine_id, medicine, url)
    monkeypatch.setattr(api, "_pages", _Pages([row]))
    monkeypatch.setattr(api, "_trials", None)
    response = TestClient(api.app, follow_redirects=False).get(f"/disease/{slug}")
    assert response.status_code == 200, response.text
    assert source_links(one_card(response.text, medicine)) == [url]
