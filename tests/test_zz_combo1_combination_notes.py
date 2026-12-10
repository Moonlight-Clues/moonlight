"""Ticket COMBO1. Combination-product card notes, using LBL1's own note list.

MAIN 11 scoped this to the roughly 20 disease pages with Search Console
impressions. Ranks 1 to 20 are the 8 Dec 2026 Search Console Pages export
(combo1_impression_pages.csv, held outside the repo). This PR adds at most
10 notes. Each added note uses LBL1's combination wording:

    This approval is for a combination: {name} and {name}.

Names are the two medicines on the label, lowercase, joined by and. A label
with three or more medicines would need new words, so those rows stay out.
No new public sentence. No network. Exemestane, carboprost, and the other
CORR1 pairs are left out by name.

MAIN 11: a "*" note sits on every card of that medicine. These ten medicines
also have single-medicine approvals, so each note names the disease card
whose Source record is the combination label. LBL1's two notes stay "*".
"""

import csv
import json
import pathlib
import subprocess

import pytest

from moonlight import engine
from test_zz_corr1_hand_corrections import CONFIRMED_ROWS, CORRECTION_ROWS, LEFT_OUT

pytestmark = pytest.mark.card_notes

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
# Home, header, footer and the guide. protein_page.py was listed here for COMBO1.
# Ticket PROT1 changes the protein page, so that file is no longer in this check.
HOME_PATHS = (
    "web/",
    "moonlight/home_page.py",
    "moonlight/site_chrome.py",
    "moonlight/guide_page.py",
)

# Ranks 1-20 of the 8 Dec 2026 Search Console Pages export, highest impressions first.
TOP20 = (
    "MONDO_0007818",  # 1 hyper-IgE recurrent infection syndrome 1, autosomal dominant
    "MONDO_0004855",  # 2 tenosynovitis
    "MONDO_0000918",  # 3 endometritis
    "MONDO_0005792",  # 4 herpes simplex virus gingivostomatitis
    "MONDO_0005311",  # 5 atherosclerosis
    "MONDO_0004822",  # 6 bronchiectasis
    "MONDO_0023305",  # 7 heavy metal poisoning
    "HP_0000132",     # 8 Menorrhagia
    "MONDO_0005009",  # 9 congestive heart failure
    "MONDO_0005480",  # 10 contact dermatitis
    "MONDO_0005010",  # 11 coronary artery disorder
    "MONDO_0005041",  # 12 glaucoma
    "MONDO_0004795",  # 13 otitis externa
    "MONDO_0001024",  # 14 pneumonic plague
    "MONDO_0029000",  # 15 poisoning
    "HP_0003119",     # 16 Abnormal circulating lipid concentration
    "MONDO_0020600",  # 17 acute pharyngitis
    "MONDO_0006625",  # 18 altitude sickness
    "MONDO_0005306",  # 19 ankylosing spondylitis
    "MONDO_0005649",  # 20 appendicitis
)

# Ten notes added, highest-impression confirmed two-ingredient rows first.
# disease_id is the disease the combination label is approved for (LBL1):
# main-list of that Source record; on a child page the note reaches the
# folded box through that neighbour. None of these ten may use "*".
# Each source was read. Quote is from that DailyMed / openFDA label.
ADDED = (
    ("CHEMBL129", "MONDO_0021094",  # zidovudine / immunodeficiency (hyper-IgE parent)
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1bc4c6c8-7e75-494e-810b-8f83135a3204",
     "This approval is for a combination: lamivudine and zidovudine."),
    ("CHEMBL108545", "MONDO_0004857",  # methyl salicylate / tendinitis (tenosynovitis parent)
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2a497698-9a99-404c-aac8-cf48ffc43eb3",
     "This approval is for a combination: methyl salicylate and menthol."),
    ("CHEMBL256087", "MONDO_0004857",  # menthol / tendinitis
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2a497698-9a99-404c-aac8-cf48ffc43eb3",
     "This approval is for a combination: methyl salicylate and menthol."),
    ("CHEMBL404", "MONDO_0000918",  # tazobactam / endometritis (main list)
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2cd82553-79dc-45f0-9755-2c08df524ed5",
     "This approval is for a combination: piperacillin and tazobactam."),
    ("CHEMBL702", "MONDO_0000918",  # piperacillin / endometritis
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2cd82553-79dc-45f0-9755-2c08df524ed5",
     "This approval is for a combination: piperacillin and tazobactam."),
    ("CHEMBL389621", "MONDO_0004609",  # hydrocortisone / herpes simplex (gingivostomatitis parent)
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3b6ac164-0f1e-4f36-94a1-1fdb07d710f5",
     "This approval is for a combination: acyclovir and hydrocortisone."),
    ("CHEMBL1138", "MONDO_0005311",  # ezetimibe / atherosclerosis (main list)
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3fa2108c-0300-47b8-9d34-f762af7c93c6",
     "This approval is for a combination: bempedoic acid and ezetimibe."),
    ("CHEMBL3545313", "MONDO_0005311",  # bempedoic acid / atherosclerosis
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3fa2108c-0300-47b8-9d34-f762af7c93c6",
     "This approval is for a combination: bempedoic acid and ezetimibe."),
    ("CHEMBL1201396", "MONDO_0005002",  # fluticasone / COPD (bronchiectasis parent)
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0bfe9d76-1b0e-47a4-831d-097168d66577",
     "This approval is for a combination: fluticasone and salmeterol."),
    ("CHEMBL1263", "MONDO_0005002",  # salmeterol / COPD
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0bfe9d76-1b0e-47a4-831d-097168d66577",
     "This approval is for a combination: fluticasone and salmeterol."),
)

THREE_OR_MORE = "three or more medicines; LBL1 wording is two names joined by and"
CAP = "this PR may add at most 10 rows"

# CSV rows on ranks 1-20 that did not get a note, in walk order (page rank, then CSV order).
LEFT_OUT_ON_TOP20 = (
    ("CHEMBL1229211", "MONDO_0007818", THREE_OR_MORE),  # Dolutegravir / abacavir / lamivudine
    ("CHEMBL1380", "MONDO_0007818", THREE_OR_MORE),      # Abacavir / dolutegravir / lamivudine
    ("CHEMBL1201335", "MONDO_0004822", THREE_OR_MORE),   # Glycopyrronium / budesonide / formoterol
    ("CHEMBL1370", "MONDO_0004822", THREE_OR_MORE),      # Budesonide / formoterol / glycopyrronium
    ("CHEMBL1900528", "MONDO_0004822", CAP),             # Tiotropium / olodaterol (label confirmed)
    ("CHEMBL605846", "MONDO_0004822", CAP),              # Olodaterol / tiotropium (label confirmed)
    ("CHEMBL1420", "MONDO_0023305", CAP),                # Pralidoxime / atropine
    ("CHEMBL517712", "MONDO_0023305", CAP),              # Atropine / pralidoxime
    ("CHEMBL1201864", "HP_0000132", CAP),                # Dienogest / estradiol valerate
    ("CHEMBL135", "HP_0000132", CAP),                    # Estradiol / dienogest
    ("CHEMBL2107797", "HP_0000132", CAP),                # Norgestrel; Mirena is levonorgestrel alone
    ("CHEMBL1069", "MONDO_0005009", CAP),                # Valsartan / sacubitril
    ("CHEMBL3137301", "MONDO_0005009", CAP),             # Sacubitril / valsartan
    ("CHEMBL3988900", "MONDO_0005480", CAP),             # Zinc oxide / dimethicone
    ("CHEMBL1487", "MONDO_0005010", CAP),                # Atorvastatin / amlodipine
    ("CHEMBL844", "MONDO_0005041", CAP),                 # Brimonidine / timolol
    ("CHEMBL389621", "MONDO_0004795", CAP),              # Hydrocortisone n=3 otitis externa
    ("CHEMBL720", "MONDO_0004795", CAP),                 # Benzyl alcohol n=3
    ("CHEMBL777", "MONDO_0001024", CAP),                 # Clavulanic acid / amoxicillin
    ("CHEMBL1420", "MONDO_0029000", CAP),                # Pralidoxime (same DuoDote label as rank 7)
    ("CHEMBL517712", "MONDO_0029000", CAP),              # Atropine (same DuoDote label as rank 7)
    ("CHEMBL1422", "HP_0003119", CAP),                   # Sitagliptin / simvastatin
    ("CHEMBL1215", "MONDO_0020600", CAP),                # Phenylephrine n=4
    ("CHEMBL52440", "MONDO_0020600", CAP),               # Dextromethorphan n=4
    ("CHEMBL855", "MONDO_0020600", CAP),                 # Triprolidine n=3
    ("CHEMBL980", "MONDO_0020600", CAP),                 # Guaifenesin n=4
    ("CHEMBL15768", "MONDO_0006625", CAP),               # Camphor / menthol
    ("CHEMBL256087", "MONDO_0006625", CAP),              # Menthol already has a note for the tendinitis label
    ("CHEMBL1201320", "MONDO_0005306", CAP),             # Esomeprazole / naproxen
    ("CHEMBL1201580", "MONDO_0005306", CAP),             # Adalimumab; Humira kit, not a combination
    ("CHEMBL1503", "MONDO_0005306", CAP),                # Omeprazole n=3; also CORR1 C-380
    ("CHEMBL154", "MONDO_0005306", CAP),                 # Naproxen / esomeprazole
    ("CHEMBL582", "MONDO_0005306", CAP),                 # Isopropyl alcohol; CORR1 C-379; Humira kit
    ("CHEMBL606", "MONDO_0005306", CAP),                 # Misoprostol / diclofenac
    ("CHEMBL902", "MONDO_0005306", CAP),                 # Famotidine / ibuprofen
    ("CHEMBL404", "MONDO_0005649", CAP),                 # Tazobactam already added from endometritis
    ("CHEMBL702", "MONDO_0005649", CAP),                 # Piperacillin already added from endometritis
)


def _csv_rows():
    with CSV.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _notes():
    return json.loads(NOTES.read_text(encoding="utf-8"))


def _combo1_notes():
    return [row for row in _notes() if row["date"] == THE_DAY]


def test_the_top_20_pages_are_in_the_combination_csv():
    ids = {row["disease_id"] for row in _csv_rows()}
    assert set(TOP20) <= ids
    assert len(TOP20) == 20
    assert len(set(TOP20)) == 20


def test_combo1_appends_ten_lbl1_combination_notes():
    assert _notes()[:2] == [
        {"medicine_id": FLUOXETINE, "disease_id": "*", "date": "2026-12-09",
         "source": LBL1_COMBINATION_LABEL, "note": LBL1_COMBINATION},
        {"medicine_id": LITHIUM_CITRATE, "disease_id": "*", "date": "2026-12-09",
         "source": LITHIUM_LABEL, "note": LITHIUM},
    ]
    added = _combo1_notes()
    assert len(added) == 10
    assert [(row["medicine_id"], row["disease_id"], row["source"], row["note"])
            for row in added] == list(ADDED)
    for row in added:
        assert row["disease_id"] != "*"
        assert row["date"] == THE_DAY
        assert set(row) == {"medicine_id", "disease_id", "date", "source", "note"}


def test_combo1_notes_name_the_disease_card_not_every_page():
    """A "*" note would also sit on each medicine's single-medicine cards."""
    assert [row["disease_id"] for row in _combo1_notes()] == [d for _m, d, _s, _n in ADDED]
    assert "*" not in {row["disease_id"] for row in _combo1_notes()}
    found = [(one.medicine_id, one.disease_id) for one in engine.card_notes_by_hand()]
    assert found[:2] == [(FLUOXETINE, "*"), (LITHIUM_CITRATE, "*")]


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


def test_the_hand_list_engine_reads_is_lbl1_then_combo1():
    found = [(one.medicine_id, one.disease_id, one.note, one.source)
             for one in engine.card_notes_by_hand()]
    assert found[:2] == [
        (FLUOXETINE, "*", LBL1_COMBINATION, LBL1_COMBINATION_LABEL),
        (LITHIUM_CITRATE, "*", LITHIUM, LITHIUM_LABEL),
    ]
    assert found[2:] == [(m, d, note, source) for m, d, source, note in ADDED]


def test_corr1_rows_are_not_given_combination_notes():
    held = {(row["medicine_id"], row["disease_id"]) for row in _combo1_notes()}
    corr1 = LEFT_OUT + tuple((m, d) for _cid, m, d, _label in CORRECTION_ROWS + CONFIRMED_ROWS)
    assert not set(corr1) & held
    by_medicine = {row["medicine_id"] for row in _combo1_notes()}
    assert "CHEMBL1200374" not in by_medicine  # exemestane
    assert "CHEMBL1237122" not in by_medicine  # carboprost


def test_the_rows_left_out_on_the_top_20_pages_are_the_ones_not_added():
    by_rank = {disease_id: rank for rank, disease_id in enumerate(TOP20, start=1)}
    on_top20 = [row for row in _csv_rows() if row["disease_id"] in by_rank]
    on_top20.sort(key=lambda row: by_rank[row["disease_id"]])  # stable: CSV order within a page
    added_ids = set()
    picked = []
    left = []
    for row in on_top20:
        n = int(row["medicines_linked_to_label"])
        if len(picked) < 10 and n == 2 and row["medicine_id"] not in added_ids:
            picked.append(row["medicine_id"])
            added_ids.add(row["medicine_id"])
            continue
        left.append((row["medicine_id"], row["disease_id"]))
    assert [m for m, _disease, _source, _note in ADDED] == picked
    assert [(m, d) for m, d, _reason in LEFT_OUT_ON_TOP20] == left


def test_the_home_page_header_and_footer_are_unchanged():
    diff = subprocess.run(
        ["git", "diff", "origin/main", "--", *HOME_PATHS],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    assert diff == ""
