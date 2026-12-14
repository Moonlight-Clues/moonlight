"""Ticket CORR4c. Nine Approved cards showed a Source label for a different medicine.

Three cards now open their own medicine's DailyMed label (source_overrides.json): omeprazole on
duodenal ulcer and on gastric ulcer, and diphenhydramine on motion sickness. The other six have no
own label that names their disease, so they keep the link they had. Whole disease pages are drawn
through the real route, /disease/<slug>, from cards made by the real code (override_sources, then
the card's json). No network. The file sorts among zz so CI's four-part split barely moves.
"""

import json
import pathlib
import re

from fastapi.testclient import TestClient

from moonlight import api, engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
SET = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
OMEPRAZOLE_CAPS = SET + "72fb11b6-b08c-2f02-d82b-f60f52394903"   # Dr. Reddy's omeprazole capsules
DIPHENHYDRAMINE_INJ = SET + "f4f0c26b-dad0-47a1-a9e7-6558c11254c0"  # diphenhydramine injection
ESOMEPRAZOLE = SET + "009794ae-8199-4176-9dc6-4c5e752d845c"
VIMOVO = SET + "baa47781-7151-4c75-a9a2-d2eac0a7d55e"
DESLORATADINE = SET + "2a90b899-7746-43dc-ac8a-e754428eb30c"
IROSPAN = SET + "0722734e-5a30-47af-99a3-2512848b45cd"
DIMENHYDRINATE_A = SET + "0998947c-cfba-497e-bf7a-9c7f8fff1764"
DIMENHYDRINATE_B = SET + "056b6032-c92d-458e-97d4-a964d1adb38a"
OTHER = SET + "00000000-0000-4000-8000-0000000c04c0"  # a made-up label for a neighbour card

# (medicine id, disease id, old link, new link)
SWAPPED = (
    ("CHEMBL1503", "MONDO_0005412", ESOMEPRAZOLE, OMEPRAZOLE_CAPS),  # omeprazole / duodenal ulcer
    ("CHEMBL1503", "MONDO_0001126", ESOMEPRAZOLE, OMEPRAZOLE_CAPS),  # omeprazole / gastric ulcer
    ("CHEMBL657", "EFO_0006928", DIMENHYDRINATE_B, DIPHENHYDRAMINE_INJ),  # diphenhydramine / motion sickness
)
# (medicine id, disease id, the link it keeps): no own label names the disease.
# Ticket CORR6 (MAIN 13, 12 Dec 2026) later gave five of the six a new link (LATER_LINKED).
# They stay in UNCHANGED for the corr4_list.md check; the link tests read STILL_UNCHANGED.
UNCHANGED = (
    ("CHEMBL1503", "MONDO_0005178", VIMOVO),  # omeprazole / osteoarthritis
    ("CHEMBL998", "MONDO_0024332", DESLORATADINE),  # loratadine / perennial allergic rhinitis
    ("CHEMBL1201544", "EFO_0004272", IROSPAN),  # iron dextran / anemia (phenotype)
    ("CHEMBL657", "EFO_0009847", DIMENHYDRINATE_A),  # diphenhydramine / dizziness
    ("CHEMBL657", "HP_0002018", DIMENHYDRINATE_B),  # diphenhydramine / nausea
    ("CHEMBL657", "HP_0002013", DIMENHYDRINATE_B),  # diphenhydramine / vomiting
)
CORR6_DIPHENHYDRAMINE = SET + "6d1aa0e2-036d-4382-a458-fc0300dba7cb"  # diphenhydramine injection
LATER_LINKED = {
    ("CHEMBL998", "MONDO_0024332"): "https://medicines.org.uk/emc/product/8911/xpil/print",
    ("CHEMBL1201544", "EFO_0004272"): SET + "94b01b1e-794b-4bea-8e24-2e54683fc023",  # INFeD
    ("CHEMBL657", "EFO_0009847"): CORR6_DIPHENHYDRAMINE,
    ("CHEMBL657", "HP_0002018"): CORR6_DIPHENHYDRAMINE,
    ("CHEMBL657", "HP_0002013"): CORR6_DIPHENHYDRAMINE,
}
STILL_UNCHANGED = tuple(row for row in UNCHANGED if (row[0], row[1]) not in LATER_LINKED)
LIST = ROOT / "docs" / "reports" / "corr4_list.md"
NOTES = ROOT / "moonlight" / "card_notes.json"
OVERRIDES = ROOT / "moonlight" / "source_overrides.json"
HOME_PATHS = ("web/", "moonlight/home_page.py", "moonlight/site_chrome.py")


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


def _approved(medicine_id, name, old):
    """A card as the database gives it: its regulator receipt is the old link."""
    return engine.ApprovedMedicine(id=medicine_id, name=name, forms=(name,), clue=None,
                                   listed_sources=(old,), approval_sources=(old,),
                                   regulator_record=True, regulator_sources=(old,))


def _row(disease_id, slug, name, cards):
    return {
        "id": disease_id, "slug": slug, "name": name, "level": "listed", "release": "26.12",
        "approved_rows": len(cards), "approved_main": len(cards), "approved_red_main": 0,
        "approved_narrower": 0, "approved_wider": 0, "approved_red": 0, "approved_no_regulator": 0,
        "trials_tab": 0, "clues_main": 0, "proteins_total": 0, "proteins": [], "corrections": 1,
        "facts": {
            "disease": {"id": disease_id, "name": name},
            "about_disease": {},
            "approved": cards,
            "left_out": {"not_approved": 0, "unclear_link": 0},
        },
    }


def _page(monkeypatch, disease_id, slug, name, medicines):
    """Draw /disease/<slug> from cards made by the real code: override_sources, then the card json."""
    approved = engine.override_sources([_approved(*one) for one in medicines], disease_id)
    cards = [api._approved_json(medicine) for medicine in approved]
    monkeypatch.setattr(api, "_pages", _Pages([_row(disease_id, slug, name, cards)]))
    monkeypatch.setattr(api, "_trials", None)
    response = TestClient(api.app, follow_redirects=False).get(f"/disease/{slug}")
    assert response.status_code == 200, response.text
    return response.text


def one_card(html, name):
    found = [one for one in re.findall(r'<article class="card" data-slot="card".*?</article>', html,
                                       flags=re.S)
             if re.search(rf">\s*{re.escape(name)}\s*<", one)]
    assert len(found) == 1, (name, len(found))
    return found[0]


def source_links(card):
    return re.findall(r'<a class="source-link" data-slot="source" href="([^"]*)"', card)


def test_the_three_swapped_rows_are_on_the_real_list_with_the_own_label():
    links = engine.source_overrides()
    for medicine_id, disease_id, _old, new in SWAPPED:
        assert links[(medicine_id, disease_id)] == new
    rows = json.loads(OVERRIDES.read_text(encoding="utf-8"))
    ours = [row for row in rows if row["evidence_file"] == "corr4_list.md"
            and (row["medicine_id"], row["disease_id"]) in {(m, d) for m, d, _, _ in SWAPPED}]
    assert len(ours) == 3
    for row in ours:
        assert len(row["note"].split()) <= 15  # a label quote of 15 words or fewer
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["date"])


def test_the_six_cards_with_no_own_label_have_no_override():
    links = engine.source_overrides()
    for medicine_id, disease_id, _kept in STILL_UNCHANGED:
        assert (medicine_id, disease_id) not in links
        assert (medicine_id, engine.EVERY_PAGE) not in links
    # Ticket CORR6: five of the six now open the link MAIN 13 chose.
    for pair, link in LATER_LINKED.items():
        assert links[pair] == link


def test_an_override_changes_only_the_source_link():
    for medicine_id, disease_id, old, new in SWAPPED:
        before = _approved(medicine_id, "x", old)
        assert before.source_record == old
        after, = engine.override_sources([before], disease_id)
        assert after.source_record == new
        assert after.label == before.label and after.proof_note == before.proof_note
    for medicine_id, disease_id, kept in STILL_UNCHANGED:
        after, = engine.override_sources([_approved(medicine_id, "x", kept)], disease_id)
        assert after.source_record == kept


def test_the_whole_duodenal_ulcer_page_shows_omeprazoles_own_label(monkeypatch):
    html = _page(monkeypatch, "MONDO_0005412", "duodenal-ulcer", "duodenal ulcer", [
        ("CHEMBL1503", "OMEPRAZOLE", ESOMEPRAZOLE),
        ("CHEMBL9990404", "NEIGHBOUR", OTHER),
    ])
    assert source_links(one_card(html, "Omeprazole")) == [OMEPRAZOLE_CAPS]
    assert source_links(one_card(html, "Neighbour")) == [OTHER]
    assert ESOMEPRAZOLE not in html


def test_the_whole_motion_sickness_page_shows_diphenhydramines_own_label(monkeypatch):
    html = _page(monkeypatch, "EFO_0006928", "motion-sickness", "motion sickness", [
        ("CHEMBL657", "DIPHENHYDRAMINE", DIMENHYDRINATE_B),
        ("CHEMBL9990404", "NEIGHBOUR", OTHER),
    ])
    assert source_links(one_card(html, "Diphenhydramine")) == [DIPHENHYDRAMINE_INJ]
    assert source_links(one_card(html, "Neighbour")) == [OTHER]
    assert DIMENHYDRINATE_B not in html


def test_the_whole_dizziness_page_keeps_its_link(monkeypatch):
    # Ticket CORR6 (MAIN 13) later gave this card diphenhydramine's own injection label.
    html = _page(monkeypatch, "EFO_0009847", "dizziness", "dizziness", [
        ("CHEMBL657", "DIPHENHYDRAMINE", DIMENHYDRINATE_A),
    ])
    assert source_links(one_card(html, "Diphenhydramine")) == [CORR6_DIPHENHYDRAMINE]


def test_none_of_the_nine_cards_has_a_card_note():
    notes = json.loads(NOTES.read_text(encoding="utf-8"))
    nine = {(m, d) for m, d, _, _ in SWAPPED} | {(m, d) for m, d, _ in UNCHANGED}
    medicines = {m for m, _ in nine}
    assert [row for row in notes if (row["medicine_id"], row["disease_id"]) in nine] == []
    assert [row for row in notes if row["medicine_id"] in medicines and row["disease_id"] == "*"] == []


def test_the_corr4_list_holds_the_nine_cards_under_corr4c():
    text = LIST.read_text(encoding="utf-8")
    section = text.split("## CORR4c", 1)[1]
    rows = re.findall(r"^\| \d \|.*\|$", section, flags=re.M)
    assert len(rows) == 9
    assert sum(row.endswith("| swapped |") for row in rows) == 3
    assert sum(row.endswith("| needs a decision |") for row in rows) == 6
    assert "No own label: needs a decision" in section
    for _m, _d, old, new in SWAPPED:
        assert old in section and new in section
    for _m, _d, kept in UNCHANGED:
        assert kept in section


def test_the_home_page_header_and_footer_are_unchanged():
    text = (ROOT / "moonlight" / "home_page.py").read_text(encoding="utf-8")
    assert text.startswith('"""Ticket HP-4.')
    assert 'SETTING = "HOME_V2_ENABLED"' in text
    assert (
        'H1 = "An open-source explorer of diseases, medicines and proteins, built from public '
        'research data."'
        in text
    )
