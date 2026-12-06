# NAME1: re-pinned pages, and the proof that only names changed

*Ticket NAME1, 6 Dec 2026. One commit holds every re-pin; nothing in it changes the site.*

## 1. Saved answers in fixtures/ (30 files)

Re-pinned by `scripts/name1_repin.py`. In each card whose id NAME1 renamed and whose `"medicine"` is that
medicine's database name, the value becomes the plain name, in the same capitals. Forms keep the database
name. A raw Open Targets answer (key `"name"`) is never touched.

**One card moves, and only one.** The two In trials boxes are A to Z inside each trial phase. "Tenofovir
Anhydrous" sorted after "Tenofovir Alafenamide"; "Tenofovir" sorts before it. In the whole 26.09 copy no other
renamed name can move like this (every copy name was checked: only Tenofovir Alafenamide and Tenofovir
Alafenamide Fumarate sit between "Tenofovir" and "Tenofovir Anhydrous"). On the saved pages it happens once:
multiple sclerosis symptom measurement (EFO_0803536), more_in_trials, place 103 -> 102.

The proof, run against the commit before the re-pin:

    python scripts/name1_repin.py --prove <the 30 files>

For every file it checks two things: (a) parsed as JSON, the new file equals the old one once NAME1's names are
put back (the In trials boxes read as sets of cards, for the one move); (b) the new bytes are exactly the old
bytes with only those names replaced and that card moved. Output:

```
ok  fixtures/approvals_by_hand/clues_before_2.26_MONDO_0003233.json: 1 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/broad_groups/removed_3_18.json: 1 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/no_regulator/approved_tab_before_2.17.json: 1 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/old_withdrawn_flag/clues_before_2.40_MONDO_0002050.json: 4 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/old_withdrawn_flag/clues_before_2.40_MONDO_0004979.json: 7 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/old_withdrawn_flag/clues_before_2.40_MONDO_0005027.json: 1 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/old_withdrawn_flag/clues_before_2.40_MONDO_0005148.json: 6 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/old_withdrawn_flag/clues_before_2.40_MONDO_0005180.json: 2 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/old_withdrawn_flag/clues_before_2.40_MONDO_0008383.json: 5 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/old_withdrawn_flag/clues_before_2.40_MONDO_0011996.json: 4 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/old_withdrawn_flag/clues_before_2.40_MONDO_0018874.json: 6 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/old_withdrawn_flag/clues_before_2.40_MONDO_0018912.json: 1 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/opposite_way_box/clues_before_2.28_MONDO_0004691.json: 3 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/red_warnings_2_62/before/EFO_0803536.clues.json: 6 card names changed, 1 cards moved [('more_in_trials', 'Tenofovir', 102, 101)], JSON equal with them put back: True, bytes as expected: True
ok  fixtures/red_warnings_2_62/before/MONDO_0004979.clues.json: 7 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/red_warnings_2_62/before/MONDO_0005002.clues.json: 8 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/red_warnings_2_62/before/MONDO_0005083.clues.json: 3 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/red_warnings_2_62/before/MONDO_0005277.clues.json: 3 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/red_warnings_2_62/before/MONDO_0008383.clues.json: 5 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/red_warnings_2_62/before/MONDO_0010200.clues.json: 1 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/red_warnings_2_62/before/MONDO_0019438.clues.json: 3 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/salt_3_24/before/MONDO_0003233.json: 1 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/salt_3_24/before/MONDO_0005148.json: 6 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/salt_3_24/before/MONDO_0007739.json: 1 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/salt_3_24/before/MONDO_0019438.json: 3 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/sickle_cell/clues_MONDO_0011382.json: 7 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/tafamidis_warning/clues_before_2.25.json: 3 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/wider_labels_2_63/clues_before_2.63_MONDO_0005148.json: 6 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/wider_labels_2_63/clues_before_2.63_MONDO_0008294.json: 1 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
ok  fixtures/wider_labels_2_63/clues_before_2.63_MONDO_0008294_salt.json: 1 card names changed, 0 cards moved , JSON equal with them put back: True, bytes as expected: True
```

Only the files whose tests read them were re-pinned. Other saved answers that hold a renamed card (for example
fixtures/sheet_25_nov, fixtures/task12_batch1) are untouched: their tests compare two saved files with each
other, and still pass.

## 2. The 18 proof disease pages (tests/med3/disease_pages_before.json)

Re-recorded with `tests/med3/make_before.py`: 48 of the 72 addresses change, on 12 of the 18 pages. The old pins
are kept as they were in `tests/med3/disease_pages_before_name1.json`.
`tests/test_name1_pages_proof.py` draws every page again with NAME1's names put back into the page's own saved
cards (`tests/name1_back.py`) and gets every old hash back, all 72. It also checks that a pin changed exactly where
a renamed medicine is on the page. `test_wordmark_is_the_only_change_prt1.py` (whose old pins predate NAME1)
puts the names back the same way.

Found while doing this, and fixed in the code (not in a pin): the trial matching read the card's name. It still
matches by the database name, so trial rows are exactly as before (`api._add_trials`, tested in
tests/test_medicine_names_name1.py). The "All N trials on ClinicalTrials.gov" link, by MAIN 9's ruling, names the
shown (plain) name, so on a page with a renamed medicine's trial card that link changes too; the pins above were
re-recorded after that change, and `tests/name1_back.py` puts the link's old name back with the card's name.
By the same ruling, a renamed medicine's database name is no longer in a card's forms (API and drawn page) or in
the forms Gemini is handed; it shows only on the medicine page's "Database name" line and in search.

## 3. Names written in test code

Each is the name the page now shows, in the same place in its list:

| Test file | Change |
|---|---|
| test_more_in_trials.py | PBC box: "Cyclophosphamide Anhydrous" -> "Cyclophosphamide" (also read by test_new_in_trials.py) |
| test_opposite_way_box.py | ADPKD list: "Tacrolimus Anhydrous" -> "Tacrolimus" |
| test_red_box_3_16.py | the six: "Lisinopril Anhydrous" -> "Lisinopril" (the test id changes with it) |
| test_trial_link_this_disease.py | ADPKD: "Lisinopril Anhydrous" -> "Lisinopril" |
| test_wrong_approvals_box.py | Huntington wider box: "Zinc Acetate Anhydrous" -> "Zinc Acetate" |
| test_salt_loose_ends_3_24.py | **needs MAIN's eye**: ticket 3.24 left "Tofogliflozin Anhydrous" as Open Targets names it (out of scope there). The test is renamed and now expects "Tofogliflozin". |

Where a list is shared with a test of the engine's own names (which NAME1 does not change), or the answer is pinned
as a hash, the test puts NAME1's names back first, as earlier tickets' "back to before" helpers do, and the old pin
holds: test_family.py and test_narrower_box.py (ALL_15), test_wrong_approvals_box.py and
test_huntington_limit_line.py (MAIN_SENT hashes).
