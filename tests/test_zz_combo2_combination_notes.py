"""Ticket COMBO2. Five more combination-product card notes, after COMBO1.

COMBO1 covered ranks 1 to 20 of the 8 Dec 2026 Search Console Pages export
(combo1_impression_pages.csv, held outside the repo). This PR takes ranks
21 to 28, skips rows COMBO1 already covered, and adds 5 notes. Each added
note uses LBL1's combination wording:

    This approval is for a combination: {name} and {name}.

Names are the two medicines on the label, lowercase, joined by and. A label
with three or more medicines would need new words, so those rows stay out.
No new public sentence. No network. Exemestane, carboprost, and the other
CORR1 pairs are left out by name.

MAIN 11: a "*" note sits on every card of that medicine. Each of these five
medicines also has single-medicine approvals on other pages (or a source
override to a single-medicine label), so each note names the disease card whose
Source record is the combination label. LBL1's two notes stay "*". COMBO1's ten
stay as they are. Valsartan, atorvastatin and benzoyl peroxide were left out
because each is also approved on its own for that disease.
"""

import csv
import json
import pathlib
import re
import shutil
import sqlite3
import subprocess
import sys

import pytest

from moonlight import add_page, api, disease_page, engine, home_page, mcp_server, ot_copy, site_chrome
from test_zz_combo1_combination_notes import ADDED as COMBO1_ADDED, TOP20
from test_zz_corr1_hand_corrections import CONFIRMED_ROWS, CORRECTION_ROWS, LEFT_OUT

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402
from test_mcp_server_ag3 import _site, built  # noqa: E402,F401

pytestmark = [*helper.MARKS, pytest.mark.card_notes]

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSV = ROOT / "docs" / "reports" / "combination_labels.csv"
NOTES = ROOT / "moonlight" / "card_notes.json"
THE_DAY = "2026-12-10"
PREFIX = "This approval is for a combination: "
LBL1_COMBINATION = "This approval is for a combination: olanzapine and fluoxetine."
LITHIUM = "This label covers lithium carbonate and lithium citrate."
FLUOXETINE = "CHEMBL41"
LITHIUM_CITRATE = "CHEMBL1201170"
LBL1_COMBINATION_LABEL = (
    "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
    "2f6ceda3-3edc-4427-98a6-23e3c930c44d"
)
LITHIUM_LABEL = (
    "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
    "1a04cc23-61fa-455b-9718-2cdcf54036e0"
)
HOME_PATHS = (
    "web/",
    "moonlight/home_page.py",
    "moonlight/site_chrome.py",
    "moonlight/guide_page.py",
    "moonlight/protein_page.py",
)
P4 = helper.load_script("build_pages")
SWITCHES = (home_page.SETTING, home_page.SKY_SETTING, api.MEDICINE_PAGES_SETTING,
            site_chrome.PROTEIN_PAGES_SETTING, site_chrome.ONE_SEARCH_SETTING, add_page.SETTING)

# Ranks 21-28 of the same 8 Dec 2026 Search Console Pages export COMBO1 used.
NEXT8 = (
    "MONDO_0005642",  # 21 atopic conjunctivitis
    "MONDO_0006727",  # 22 diastolic heart failure
    "MONDO_0005252",  # 23 heart failure
    "MONDO_0014226",  # 24 idiopathic CD4 lymphocytopenia
    "MONDO_0005068",  # 25 myocardial infarction
    "MONDO_0021167",  # 26 myositis disease
    "MONDO_0011438",  # 27 acne
    "MONDO_0010481",  # 28 angioedema
)

ZYLET = (
    "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
    "3dd9b060-5355-404d-bdf1-09ee8b52a9f5"
)
ENTRESTO = (
    "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
    "000dc81d-ab91-450c-8eae-8eb74e72296f"
)
TILIA_FE = (
    "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
    "01765e76-e656-4539-8112-8b7709597c79"
)
ORTHO_TRI_CYCLEN = (
    "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
    "384e7a40-dcbd-4908-bf5e-65abc9932973"
)
ZYLET_NOTE = "This approval is for a combination: loteprednol etabonate and tobramycin."
ENTRESTO_NOTE = "This approval is for a combination: sacubitril and valsartan."
TILIA_NOTE = "This approval is for a combination: norethindrone and ethinyl estradiol."
ORTHO_NOTE = "This approval is for a combination: norgestimate and ethinyl estradiol."

MAX_COMBO2 = 5
# Five notes added, highest-impression confirmed two-ingredient rows first
# after COMBO1's twenty pages. disease_id is the disease the combination label
# is approved for (LBL1): main-list of that Source record; on a child page the
# note reaches the folded box through that neighbour. None of these five may
# use "*". Each source was read. Quote is from that DailyMed / openFDA label.
ADDED = (
    ("CHEMBL1200865", "MONDO_0005642",  # loteprednol etabonate / atopic conjunctivitis (main list)
     ZYLET, ZYLET_NOTE),
    ("CHEMBL1747", "MONDO_0005642",  # tobramycin / atopic conjunctivitis
     ZYLET, ZYLET_NOTE),
    ("CHEMBL3137301", "MONDO_0005009",  # sacubitril / congestive heart failure
     ENTRESTO, ENTRESTO_NOTE),
    ("CHEMBL1162", "MONDO_0011438",  # norethindrone / acne (main list)
     TILIA_FE, TILIA_NOTE),
    ("CHEMBL1200934", "MONDO_0011438",  # norgestimate / acne
     ORTHO_TRI_CYCLEN, ORTHO_NOTE),
)

THREE_OR_MORE = "three or more medicines; LBL1 wording is two names joined by and"
ALSO_ALONE = (
    "also approved on its own for this disease; a combination note would mislead"
)
CAP = f"this PR may add at most {MAX_COMBO2} rows"
# CSV page rows for medicines left out because a combination note would mislead.
MISLEADING_ON_NEXT8 = (
    ("CHEMBL1069", "MONDO_0006727"),  # valsartan; also approved alone on CHF
    ("CHEMBL1487", "MONDO_0005068"),  # atorvastatin; Lipitor-class on MI
    ("CHEMBL1200370", "MONDO_0011438"),  # benzoyl peroxide; single-medicine acne
)
ALREADY_COMBO1 = "COMBO1 already covered this medicine's combination label"
ALREADY_PICKED = "already added in this PR from an earlier page"
CORR1 = "CORR1 C-381; sitagliptin on myocardial infarction"

# CSV rows on ranks 21-28 that did not get a note, in walk order (page rank, then CSV order).
LEFT_OUT_ON_NEXT8 = (
    ("CHEMBL1069", "MONDO_0006727", ALSO_ALONE),  # Valsartan; also approved alone on CHF
    ("CHEMBL3137301", "MONDO_0005252", ALREADY_PICKED),  # Sacubitril already added from diastolic HF
    ("CHEMBL1229211", "MONDO_0014226", THREE_OR_MORE),  # Dolutegravir / abacavir / lamivudine
    ("CHEMBL129", "MONDO_0014226", ALREADY_COMBO1),  # Zidovudine; COMBIVIR, COMBO1
    ("CHEMBL1380", "MONDO_0014226", THREE_OR_MORE),  # Abacavir / dolutegravir / lamivudine
    ("CHEMBL1422", "MONDO_0005068", CORR1),  # Sitagliptin / simvastatin; CORR1 C-381
    ("CHEMBL1487", "MONDO_0005068", ALSO_ALONE),  # Atorvastatin; also approved alone on MI
    ("CHEMBL108545", "MONDO_0021167", ALREADY_COMBO1),  # Methyl salicylate / menthol, COMBO1
    ("CHEMBL256087", "MONDO_0021167", ALREADY_COMBO1),  # Menthol, COMBO1
    ("CHEMBL1140", "MONDO_0011438", THREE_OR_MORE),  # Niacinamide n=4
    ("CHEMBL1200370", "MONDO_0011438", ALSO_ALONE),  # Benzoyl peroxide; also approved alone on acne
    ("CHEMBL1231574", "MONDO_0011438", THREE_OR_MORE),  # Levomefolic acid n=3
    ("CHEMBL1509", "MONDO_0011438", CAP),  # Drospirenone / ethinyl estradiol (label confirmed)
    ("CHEMBL1622", "MONDO_0011438", THREE_OR_MORE),  # Folic acid n=4
    ("CHEMBL2103737", "MONDO_0011438", THREE_OR_MORE),  # Hydroxocobalamin n=4
    ("CHEMBL532", "MONDO_0011438", CAP),  # Erythromycin / benzoyl peroxide
    ("CHEMBL573", "MONDO_0011438", THREE_OR_MORE),  # Niacin n=4
    ("CHEMBL691", "MONDO_0011438", CAP),  # Ethinyl estradiol / norethindrone
    ("CHEMBL3988900", "MONDO_0011438", CAP),  # Zinc oxide / dimethicone
    ("CHEMBL1172", "MONDO_0010481", CAP),  # Desloratadine / loratadine
    ("CHEMBL998", "MONDO_0010481", CAP),  # Loratadine / desloratadine
)

PAGES = (
    ("MONDO_0005642", "atopic-conjunctivitis", "atopic conjunctivitis",
     (("CHEMBL1200865", "Loteprednol Etabonate", ZYLET, ZYLET_NOTE),
      ("CHEMBL1747", "Tobramycin", ZYLET, ZYLET_NOTE))),
    ("MONDO_0011438", "acne", "acne",
     (("CHEMBL1162", "Norethindrone", TILIA_FE, TILIA_NOTE),
      ("CHEMBL1200934", "Norgestimate", ORTHO_TRI_CYCLEN, ORTHO_NOTE))),
)


def _csv_rows():
    with CSV.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _notes():
    return json.loads(NOTES.read_text(encoding="utf-8"))


def _combo2_notes():
    wanted = {(m, d) for m, d, _s, _n in ADDED}
    return [row for row in _notes() if (row["medicine_id"], row["disease_id"]) in wanted]


def _card(medicine_id, name, source, note):
    return {"id": medicine_id, "medicine": name, "forms": [name], "reports": 1,
            "source": source, "proteins": [], "hand_note": note}


def _facts(disease_id, name, cards):
    return {
        "disease": {"id": disease_id, "name": name},
        "about_disease": {},
        "approved": [_card(*one) for one in cards],
        "left_out": {"not_approved": 0, "unclear_link": 0},
    }


def _with_pages(built, folder):
    """A copy of the built site's pages.sqlite with the COMBO2 page injected."""
    out = folder / "pages_with_combo2.sqlite"
    shutil.copy(built["pages"], out)
    lite = sqlite3.connect(out)
    for disease_id, slug, name, cards in PAGES:
        facts = _facts(disease_id, name, cards)
        counts = P4.counts_of(facts)
        counts["clues_main"] = 0
        lite.execute("insert into page values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            disease_id, slug, "listed", name, ot_copy.release(), 0,
            counts["approved_rows"], counts["approved_main"], counts["approved_red_main"],
            counts["approved_narrower"], counts["approved_wider"], counts["approved_red"],
            counts["approved_no_regulator"], counts["trials_tab"],
            counts["clues_main"], 0,
            json.dumps(facts, ensure_ascii=False, separators=(",", ":")),
            json.dumps([], ensure_ascii=False, separators=(",", ":"))))
    lite.commit()
    lite.close()
    return out


@pytest.fixture
def pages(built, monkeypatch, tmp_path):
    client = _site(built, monkeypatch)
    for setting in SWITCHES:
        monkeypatch.setenv(setting, "1")
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(_with_pages(built, tmp_path)))
    api.forget_answers()
    found = {}
    for _disease_id, slug, _name, _cards in PAGES:
        response = client.get(f"/disease/{slug}")
        assert response.status_code == 200, response.text
        found[slug] = response.text
    yield found
    ot_copy.forget()
    mcp_server.forget()
    api.forget_answers()
    monkeypatch.undo()
    mcp_server.refresh()


def cards(html):
    return re.findall(r'<article class="card" data-slot="card".*?</article>', html, flags=re.S)


def one_card(html, name):
    found = [one for one in cards(html) if re.search(rf">\s*{re.escape(name)}\s*<", one)]
    assert len(found) == 1, (name, len(found))
    return found[0]


def notes_of(card):
    return re.findall(r'<p class="proof-note" data-slot="hand-note">([^<]*)</p>', card)


def source_links(card):
    return re.findall(r'<a class="source-link" data-slot="source" href="([^"]*)"', card)


def test_the_next_8_pages_are_in_the_combination_csv_and_not_combo1s_top_20():
    ids = {row["disease_id"] for row in _csv_rows()}
    assert set(NEXT8) <= ids
    assert len(NEXT8) == 8
    assert len(set(NEXT8)) == 8
    assert set(NEXT8).isdisjoint(TOP20)


def test_combo2_appends_five_lbl1_combination_notes_after_combo1():
    assert _notes()[:2] == [
        {"medicine_id": FLUOXETINE, "disease_id": "*", "date": "2026-12-09",
         "source": LBL1_COMBINATION_LABEL, "note": LBL1_COMBINATION},
        {"medicine_id": LITHIUM_CITRATE, "disease_id": "*", "date": "2026-12-09",
         "source": LITHIUM_LABEL, "note": LITHIUM},
    ]
    assert [(row["medicine_id"], row["disease_id"], row["source"], row["note"])
            for row in _notes()[2:12]] == list(COMBO1_ADDED)
    added = _combo2_notes()
    assert len(added) == MAX_COMBO2
    assert [(row["medicine_id"], row["disease_id"], row["source"], row["note"])
            for row in added] == list(ADDED)
    for row in added:
        assert row["disease_id"] != "*"
        assert row["date"] == THE_DAY
        assert set(row) == {"medicine_id", "disease_id", "date", "source", "note"}


def test_combo2_notes_name_the_disease_card_not_every_page():
    """A "*" note would also sit on each medicine's single-medicine cards."""
    assert [row["disease_id"] for row in _combo2_notes()] == [d for _m, d, _s, _n in ADDED]
    assert "*" not in {row["disease_id"] for row in _combo2_notes()}


def test_each_new_note_uses_lbl1_combination_wording():
    for _medicine, _disease, _source, note in ADDED:
        assert note.startswith(PREFIX)
        assert note.endswith(".")
        rest = note[len(PREFIX):-1]
        left, sep, right = rest.partition(" and ")
        assert sep == " and "
        assert left and right
        assert left == left.lower() and right == right.lower()
        assert "," not in rest  # three names would need new words


def test_the_hand_list_engine_reads_is_lbl1_then_combo1_then_combo2():
    found = [(one.medicine_id, one.disease_id, one.note, one.source)
             for one in engine.card_notes_by_hand()]
    assert found[:2] == [
        (FLUOXETINE, "*", LBL1_COMBINATION, LBL1_COMBINATION_LABEL),
        (LITHIUM_CITRATE, "*", LITHIUM, LITHIUM_LABEL),
    ]
    assert found[2:12] == [(m, d, note, source) for m, d, source, note in COMBO1_ADDED]
    assert found[12:] == [(m, d, note, source) for m, d, source, note in ADDED]


def test_corr1_rows_are_not_given_combination_notes():
    held = {(row["medicine_id"], row["disease_id"]) for row in _combo2_notes()}
    corr1 = LEFT_OUT + tuple((m, d) for _cid, m, d, _label in CORRECTION_ROWS + CONFIRMED_ROWS)
    assert not set(corr1) & held
    by_medicine = {row["medicine_id"] for row in _combo2_notes()}
    assert "CHEMBL1200374" not in by_medicine  # exemestane
    assert "CHEMBL1237122" not in by_medicine  # carboprost
    assert "CHEMBL1422" not in by_medicine  # sitagliptin; CORR1 C-381 on myocardial infarction


def test_combo1_medicines_are_not_given_a_second_note():
    combo1 = {row[0] for row in COMBO1_ADDED}
    assert not combo1 & {row[0] for row in ADDED}


def test_the_rows_left_out_on_the_next_8_pages_are_the_ones_not_added():
    combo1_meds = {m for m, _d, _s, _n in COMBO1_ADDED}
    corr1 = set(LEFT_OUT) | {(m, d) for _cid, m, d, _label in CORRECTION_ROWS + CONFIRMED_ROWS}
    by_rank = {disease_id: rank for rank, disease_id in enumerate(NEXT8, start=21)}
    on_next8 = [row for row in _csv_rows() if row["disease_id"] in by_rank]
    on_next8.sort(key=lambda row: by_rank[row["disease_id"]])  # stable: CSV order within a page
    added_ids = set()
    picked = []
    left = []
    for row in on_next8:
        n = int(row["medicines_linked_to_label"])
        medicine_id, disease_id = row["medicine_id"], row["disease_id"]
        if (medicine_id, disease_id) in MISLEADING_ON_NEXT8:
            left.append((medicine_id, disease_id))
            continue
        if n != 2 or medicine_id in combo1_meds or (medicine_id, disease_id) in corr1:
            left.append((medicine_id, disease_id))
            continue
        if len(picked) < MAX_COMBO2 and medicine_id not in added_ids:
            picked.append(medicine_id)
            added_ids.add(medicine_id)
            continue
        left.append((medicine_id, disease_id))
    assert [m for m, _disease, _source, _note in ADDED] == picked
    assert [(m, d) for m, d, _reason in LEFT_OUT_ON_NEXT8] == left


def test_the_atopic_conjunctivitis_page_shows_the_zylet_note_on_both_cards(pages):
    html = pages["atopic-conjunctivitis"]
    loteprednol = one_card(html, "Loteprednol Etabonate")
    tobramycin = one_card(html, "Tobramycin")
    assert notes_of(loteprednol) == [ZYLET_NOTE]
    assert notes_of(tobramycin) == [ZYLET_NOTE]
    assert source_links(loteprednol) == [ZYLET]
    assert source_links(tobramycin) == [ZYLET]
    assert sorted(re.findall(r'data-slot="hand-note">([^<]*)<', html)) == [ZYLET_NOTE, ZYLET_NOTE]


def test_the_acne_page_shows_the_tilia_and_ortho_notes_on_the_right_cards(pages):
    html = pages["acne"]
    norethindrone = one_card(html, "Norethindrone")
    norgestimate = one_card(html, "Norgestimate")
    assert notes_of(norethindrone) == [TILIA_NOTE]
    assert notes_of(norgestimate) == [ORTHO_NOTE]
    assert source_links(norethindrone) == [TILIA_FE]
    assert source_links(norgestimate) == [ORTHO_TRI_CYCLEN]
    assert sorted(re.findall(r'data-slot="hand-note">([^<]*)<', html)) == sorted(
        [TILIA_NOTE, ORTHO_NOTE]
    )
    assert ZYLET_NOTE not in html


def test_the_home_page_header_and_footer_are_unchanged():
    diff = subprocess.run(
        ["git", "diff", "origin/main", "--", *HOME_PATHS],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    assert diff == ""
