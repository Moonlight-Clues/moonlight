# CORR7: combination and kit rows, and CORR5's follow-ups (12 Dec 2026)

The corrections log for ticket CORR7 (MAIN 13). Built on main d1615db (CORR5 982f2cfe and CORR6 e6ba1098 in). Every link is the DailyMed label the row was judged on.

## 1. The combination sentence

A fourth red note, `engine.COMBINATION_NOTE`, for a combination or kit label whose indication belongs to another medicine in it:

> This looks like a mistake in the database. The official label is for a combination or kit, and another medicine in it treats this disease.

Drafted in CORR7 and approved by Shreshth on 12 Dec 2026 ("Go ahead"). CLAUDE.md says Kashish signs new words on the site before they go live; this sentence is new site words, so it waits on her signature the same way.

## 2. Rows that now carry the combination sentence (33)

### CORR5's combination and kit rows (29), note changed

These keep their id, medicine, disease, date and label. Only the note changes, from the second note ("The official label is for a different disease.") to the combination sentence.

| Id | Medicine | Disease | Label | Why |
|---|---|---|---|---|
| C-387 | Amlodipine (CHEMBL1491) | Hypercholesterolemia (HP_0003124) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=909fad96-a941-443a-a39f-4f93607410fb) | Amlodipine/atorvastatin label; the lipid indication belongs to atorvastatin. |
| C-388 | Amlodipine (CHEMBL1491) | hyperlipidemia (MONDO_0021187) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=062bf1a0-9a29-4dee-a8cb-f0d051f4c0b1) | Amlodipine/atorvastatin label; the hyperlipidemia indication belongs to atorvastatin. |
| C-389 | Ascorbic Acid (CHEMBL196) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d207dad-c8bf-44d9-9065-692a3ea5217b) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Ascorbic acid does not carry it. |
| C-390 | Biotin (CHEMBL857) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Biotin does not carry it. |
| C-391 | Calcium Carbonate (CHEMBL1200539) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Calcium carbonate does not carry it. |
| C-393 | Cholecalciferol (CHEMBL1042) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3c2df670-f894-48e5-b08a-6ad5d293429b) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Cholecalciferol does not carry it. |
| C-395 | Cupric Sulfate (CHEMBL604) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=50fa1766-1db6-4360-97b1-c1550695c75c) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Cupric sulfate does not carry it. |
| C-397 | Dexbrompheniramine (CHEMBL1201287) | Back pain (HP_0003418) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=55768b45-fd98-4779-85b6-6a50c628677e) | Combination with acetaminophen; the backache relief comes from acetaminophen. |
| C-398 | Docusate (CHEMBL1477036) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=50fa1766-1db6-4360-97b1-c1550695c75c) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Docusate does not carry it. |
| C-399 | Esomeprazole (CHEMBL1201320) | osteoarthritis (MONDO_0005178) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9513589d-ef5d-4b8d-a90a-6adb6af2ae11) | Naproxen/esomeprazole label; the osteoarthritis indication belongs to naproxen. |
| C-400 | Famotidine (CHEMBL902) | osteoarthritis (MONDO_0005178) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4493d4cd-ca8e-4b0a-9b65-b75e55bf8b9e) | Ibuprofen/famotidine label; the osteoarthritis indication belongs to ibuprofen. |
| C-401 | Hydrogen Peroxide (CHEMBL71595) | gingivitis (MONDO_0002508) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=bf6aa711-8693-443e-9a0b-f59084bfe345) | Kit label; the gingivitis indication belongs to chlorhexidine, not hydrogen peroxide. |
| C-402 | Isopropyl Alcohol (CHEMBL582) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=168f94ea-2faf-4aeb-88a5-8753ad60a1c4) | B12 kit; isopropyl alcohol is only the prep pad. |
| C-403 | Isopropyl Alcohol (CHEMBL582) | psoriatic arthritis (MONDO_0011849) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=608d4f0d-b19f-46d3-749a-7159aa5f933d) | Humira kit; the indication belongs to adalimumab, not the alcohol pad. |
| C-405 | Magnesium Sulfate (CHEMBL3989857) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4d4d823b-ff2f-4746-9bd7-44def2b81347) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Magnesium sulfate does not carry it. |
| C-406 | Manganese Sulfate Anhydrous (CHEMBL1200557) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4d4d823b-ff2f-4746-9bd7-44def2b81347) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Manganese sulfate does not carry it. |
| C-411 | Misoprostol (CHEMBL606) | osteoarthritis (MONDO_0005178) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=253ee985-e0a0-4674-a114-cfea96304c79) | Diclofenac/misoprostol label; the osteoarthritis indication belongs to diclofenac. |
| C-412 | Niacin (CHEMBL573) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Niacin does not carry it. |
| C-413 | Niacinamide (CHEMBL1140) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d207dad-c8bf-44d9-9065-692a3ea5217b) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Niacinamide does not carry it. |
| C-414 | Omeprazole (CHEMBL1503) | osteoarthritis (MONDO_0005178) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=baa47781-7151-4c75-a9a2-d2eac0a7d55e) | Naproxen/esomeprazole label, not omeprazole; the osteoarthritis indication belongs to naproxen. |
| C-416 | Potassium Iodide (CHEMBL1141) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3c2df670-f894-48e5-b08a-6ad5d293429b) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Potassium iodide does not carry it. |
| C-417 | Pyridoxine (CHEMBL1364) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Pyridoxine does not carry it. |
| C-418 | Riboflavin (CHEMBL1534) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Riboflavin does not carry it. |
| C-419 | Sitagliptin (CHEMBL1422) | hyperlipidemia (MONDO_0021187) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2062b3d3-580f-46f8-94b6-4bdecb7b53b1) | Sitagliptin/simvastatin label; the lipid indication belongs to simvastatin. |
| C-420 | Sodium Ascorbate (CHEMBL591665) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Sodium ascorbate does not carry it. |
| C-421 | Sodium Citrate (CHEMBL1355) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5e273c62-e582-4a40-90aa-c7c723cbcdf1) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Sodium citrate does not carry it. |
| C-422 | Thiamine Ion (CHEMBL1547) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Thiamine does not carry it. |
| C-423 | Zinc Oxide (CHEMBL3988900) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3c2df670-f894-48e5-b08a-6ad5d293429b) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Zinc oxide does not carry it. |
| C-424 | Zinc Sulfate (CHEMBL1200929) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4d4d823b-ff2f-4746-9bd7-44def2b81347) | Multi-ingredient iron/vitamin product; the anemia indication comes from the iron, folate or B12. Zinc sulfate does not carry it. |

The other 8 CORR5 rows keep the second note, because their labels are not combinations: C-392, C-394, C-404, C-407, C-408, C-409, C-410, C-415.

### New corrections (4), C-426 to C-429

| Id | Medicine | Disease | Label | Why |
|---|---|---|---|---|
| C-426 | Sodium Bicarbonate (CHEMBL1353) | esophagitis (MONDO_0001409) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a107804e-b308-4e79-9447-07d93016f70f) | Omeprazole and sodium bicarbonate capsules; the erosive esophagitis indication belongs to omeprazole. |
| C-427 | Ferrous Fumarate (CHEMBL1200640) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3c2df670-f894-48e5-b08a-6ad5d293429b) | Prenatal vitamin; its only anaemia words are about folate (megaloblastic anaemias), not ferrous fumarate. |
| C-428 | Folic Acid (CHEMBL1622) | anemia (phenotype) (EFO_0004272) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd) | Irospan 24/6 kit, for anaemias that respond to oral iron; the indication belongs to the iron. |
| C-429 | Clavulanic Acid (CHEMBL777) | respiratory tract infectious disorder (MONDO_0024355) | [label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ffb158a1-83ba-4100-9221-175aa986dc3e) | Amoxicillin and clavulanate label; the infection is treated by amoxicillin, and clavulanic acid only protects it from bacterial enzymes. |

C-426 to C-428 are the three rows CORR5 left out of the narrower box. C-429 was a narrower-box row ("lower respiratory tract infection"); Shreshth approved moving it to the corrections on 12 Dec 2026, so it left `narrower_hand.json`.

## 3. Deferiprone on sickle cell disease: corrections to the narrower box

C-396 (deferiprone CHEMBL70927, sickle cell disease MONDO_0011382) is removed from `corrections.json`. The pair is now a narrower-box row in `narrower_hand.json`:

- Subtype: transfusional iron overload in sickle cell disease
- Label: [FERRIPROX tablets](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=946718ff-df43-1baa-74d1-e5bcfbe8ad86). Its indication: "indicated for the treatment of transfusional iron overload in adult and pediatric patients 8 years of age and older with thalassemia syndromes, sickle cell disease or other anemias." Read on DailyMed on 12 Dec 2026 from a copy dated 6 Dec 2026.
- Quote kept on the row (15 words or fewer): "indicated for the treatment of transfusional iron overload in adult and pediatric patients"
- Signed by Shreshth, 2026-12-12.

It moves into the narrower box only while `NARROWER_HAND_LIST_ENABLED` is on, like every row there.

## 4. Amphotericin B: stays in the narrower box

The ticket asked to read amphotericin B's label and take it out of the narrower box if it names candidiasis. The label on the row is [ABELCET](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5587db37-f21a-4a39-a319-e1077032ced9). Its indication: "treatment of invasive fungal infections in patients who are refractory to or intolerant of conventional amphotericin B therapy." Candida appears only in the microbiology, clinical studies and pediatric sections, not in the indication. So the row stays as it is, with the subtype "invasive fungal infections". Shreshth agreed on 12 Dec 2026.

## 5. CORR5's narrower-box words, signed (52)

CORR5 added 53 rows. One of them (clavulanic acid, part 2) has left the box. The other 52 now carry `signed_by: "Shreshth"` and `signed_on: "2026-12-12"`, approved by Shreshth on 12 Dec 2026. The list he approved is CORR5's table in `docs/reports/corr5_list.md`, section 3. The deferiprone row is signed the same way, so 53 more rows are signed by Shreshth today. With CORR6's 13 signed rows, 66 of the 101 rows in `narrower_hand.json` are signed; the other 35 older rows are unchanged.

## 6. Not changed

- C-425 (intrinsic factor) stays as it is.
- The homepage (web/, home_page.py, site_chrome.py) is untouched.

## Names and tests

- `moonlight/names.json`: added the five names the new rows need: CHEMBL1353 SODIUM BICARBONATE, CHEMBL1200640 FERROUS FUMARATE, CHEMBL777 CLAVULANIC ACID, MONDO_0001409 esophagitis, MONDO_0024355 respiratory tract infectious disorder.
- New test file `tests/test_zz_corr7_kit_rows.py` (marked corr5, so CORR5's rows are on for it).
- Older tests changed only to follow this approved decision:
  - `tests/test_red_note_2_55.py` and `tests/test_second_warning.py`: the list of notes now has a fourth, the combination sentence; `test_second_warning.py`'s list of known words on the file now includes it too.
  - `tests/test_zz_corr5_wrong_and_narrower.py`: expects 37 CORR5 corrections (C-396 gone), the combination sentence on the 29 combination rows, and clavulanic acid out of the narrower box.
  - `tests/test_zz_corr6_read2_verdicts.py`: CORR6's rows are still signed; other rows may now be signed too (CORR5's).
  - `tests/test_approval_proof.py` and `tests/test_label_batch.py`: a correction may carry the combination sentence.
  - `tests/test_zz_narrow1_narrower_hand.py`: the deferiprone row's box words are MAIN 13's own ("transfusional iron overload in sickle cell disease"), not a phrase from the label, so it joins the rows MAIN 13 worded and skips the words-in-the-quote check.
  - `tests/corr5_restore.py` and `tests/conftest.py`: older tests set aside C-426 to C-429 as well as CORR5's rows, because they pin pages and MCP answers recorded before them. Tests marked corr5 see them.
- `fixtures/hand_lists_snapshot.json`: C-426 to C-429 and the deferiprone row are appended. Two entries are taken out: C-396 from corrections and the clavulanic acid row from the narrower box. The hand lists are append-only, and this file says a deletion needs Kashish's explicit approval and a snapshot edit she can see in the pull request. Shreshth approved both moves on 12 Dec 2026; this is that visible edit, and it waits on the owner's approval before merge.
