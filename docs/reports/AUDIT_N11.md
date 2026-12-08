# AUDIT_N11: trial-match categories (report only)

Report only. No app code, no page, and no test was changed. Written on 3 Dec 2026.

For learning and research exploration, not medical advice. Never start, stop or change any medicine without a doctor.

The 300 labels below are one reading of each trial's title and its condition list. They are here so Kashish can ask questions about them. They are not a rate for the site, and they are not a claim about how often a link is right.

## Where the 300 links came from

The file is the one named in `moonlight/trials_pin.json`:

- bucket `moonlight-clues-data`
- path `trials/2026-12-03/trials.sqlite`
- sha256 `a5c4871fae0a2a06b4e18f8163ec103868a15179335ed32a9f66107a85e60999`
- 55,578,624 bytes
- the file's own `run_date` is `2026-12-03`

The download matched that fingerprint. The file's `link_kinds` table says `0` is `open_targets` and `1` is `register_condition`. A register-name link is a row with `linked_by = 1`. There are 52,237 of them, the same number the file's `counts` field stores as `register_condition_links_new`. Open Targets links stay `linked_by = 0` even when the register name also matches (`scripts/build_trials.py`, `all_links`).

### How "gained more than 50%" was computed

This is the same idea as `TRIAL_MATCH_SAMPLE.md` (1 Dec 2026): a page's recruiting count, before the register-name links and after them. It was computed from this one file, not from an older file.

A study counts as recruiting when the status stored in its row is `RECRUITING` or `ENROLLING_BY_INVITATION`. Those are the two statuses the recruiting panel shows (`moonlight/trials.py`, `SHOWN_STATUSES`). `NOT_YET_RECRUITING` is left out. The publish check in `scripts/publish_trials.py` counts only `RECRUITING`. This report uses both statuses, the same pair as the panel and as `TRIAL_MATCH_SAMPLE.md`. The status is the one inside the study JSON. The file's `ctgov_data_timestamp` is `2026-12-02T10:00:05`.

For each disease id that has at least one register-name link:

- **before** = studies linked with `linked_by = 0` whose stored status is one of those two
- **after** = studies linked with either code whose stored status is one of those two
- the rise is `(after - before) / before`

A page **gained more than 50%** when `after` is more than one and a half times `before`. The check was `after * 2 > before * 3`, so a rise of exactly 50% stays with the rest. A page that had 0 recruiting studies before and at least 1 after counts as gained more than 50%, the same way the 1 Dec sample counted a page that went from 0 to some.

| Group | Pages | Register-name links |
|---|---:|---:|
| From 0 to at least 1 recruiting study | 956 | 5,764 |
| Rise more than 50% (before was at least 1) | 799 | 37,376 |
| **Gained more than 50%** | **1,755** | **43,140** |
| Rise of exactly 50% | 65 | 706 |
| Rise under 50% | 472 | 6,245 |
| Register-name links, and the recruiting count stayed 0 | 774 | 2,146 |
| **The rest** | **1,311** | **9,097** |
| Pages with any register-name link | 3,066 | 52,237 |

### How the 300 were drawn

`random.Random(3611)` in Python. The gaining links were sorted by disease id, then NCT id, then shuffled. A link was taken when that trial had not been taken yet and that page did not already have 2 links. The draw stopped at 200. The rest of the links were sorted the same way, shuffled with the same generator, and 100 were taken with the same two limits. The two halves do not share a trial. The draw is 300 trials, 249 pages, and no page has more than 2 links. A trial that is a register-name link on both a gaining page and another page could only land in the gaining half, because that half was drawn first. 2,356 trials sit in both pools.

Doing that again with the same file and the same seed gives the same 300 rows in the same order.

## How each row was labelled

For each of the 300, ClinicalTrials.gov API v2 was asked for the brief title, the official title, the condition list, and the status. The call was one request on 3 Dec 2026 (`apiVersion` 2.0.5, `dataTimestamp` `2026-12-03T10:00:05`). All 300 came back. Every brief title matched the title stored in the 3 Dec file. The condition list is the live one. The file does not store conditions.

The page name is the `name` Open Targets Platform returns for that id (`disease(efoId:)` on `https://api.platform.opentargets.org/api/v4/graphql`, read the same day). All 249 ids came back with the id that was asked. That is Open Targets' name for the id. It is a source of the name. It is not an endorsement of Moonlight.

Each row is in exactly one category, from the brief title and the condition list:

| Category | Meaning used here |
|---|---|
| DIRECT | The study is about this disease. A stage or a line of care (metastatic, recurrent, newly diagnosed) still counts as this disease. |
| SUBTYPE | The study is about a narrower kind, with its own name (acute lymphoblastic leukemia on the leukemia page, non-small cell lung cancer on the lung cancer page). |
| BASKET | One study takes several diseases, and this one is among them. |
| SUPPORTIVE | The people have this disease. The study is care, daily life, or a complication, and it is not a treatment of the disease itself. |
| OUTCOME | This disease is something the study measures or tries to prevent. |
| UNRELATED | The name is one item in the list, and the title is about something else. |
| UNSURE | The title and the condition list do not settle a category. |

A stage word on the same disease name was called DIRECT. A different disease name that is a kind of the page's disease was called SUBTYPE. When the title names several diseases, or names a class such as "solid tumors" and the list is that class, the row was called BASKET. When the list is long and the title does not name this disease, the row was called UNRELATED. One short list was also called UNRELATED: Wilms tumor on a mesothelioma study with 3 conditions (row 79). The title is a different disease.

**Name in the title.** Both strings go through Unicode NFKD, marks such as accents are dropped, letters are lower-cased, and every character that is not a letter or a digit becomes a space. The whole disease name then has to appear as one phrase in the brief title. "pain" matches the word pain. It does not match Spain. The official title was not used for the rules. The name is in the brief title on 73 rows. On 19 further rows it is in the official title only.

**Broad group.** A page is a broad group when its id is in `moonlight/broad_groups.json`, or its name, after the same cleanup, is exactly one of these words: carcinoma, adenocarcinoma, neoplasm, neoplasia, cancer, tumor, tumour, pain, anxiety, aging, ageing, fatigue, headache, inflammation, infection. A tumour word with one leading word from malignant, benign, primary, secondary, metastatic, advanced also counts (so metastatic carcinoma counts). Neck pain, chronic pain, and lung cancer do not: the name is more specific than the single word. Disease-family names such as lymphoma, leukemia, sarcoma, and glioma were not called broad. None of the six ids in `broad_groups.json` landed in the 300, so that part of the rule was not exercised by this draw.

The 12 broad-group links in the draw, on 8 pages:

| Page | Id | Links in the 300 | Why |
|---|---|---:|---|
| adenocarcinoma | MONDO_0004970 | 1 | the name is the single word |
| aging | EFO_0022597 | 2 | the name is the single word |
| anxiety | MONDO_0011918 | 2 | the name is the single word |
| cancer | MONDO_0004992 | 2 | the name is the single word |
| Fatigue | HP_0012378 | 1 | the name is the single word |
| Headache | HP_0002315 | 1 | the name is the single word |
| metastatic carcinoma | MONDO_0024879 | 1 | tumour word plus one qualifier |
| Pain | HP_0012531 | 2 | the name is the single word |

## Count per category

| Category | Gained more than 50% | The rest | Total |
|---|---:|---:|---:|
| DIRECT | 69 | 26 | 95 |
| SUBTYPE | 29 | 6 | 35 |
| BASKET | 45 | 35 | 80 |
| SUPPORTIVE | 27 | 12 | 39 |
| OUTCOME | 19 | 7 | 26 |
| UNRELATED | 7 | 13 | 20 |
| UNSURE | 4 | 1 | 5 |
| **Total** | **200** | **100** | **300** |

DIRECT, SUBTYPE, BASKET and SUPPORTIVE together are 249. OUTCOME and UNRELATED together are 46. UNSURE is 5, and it is kept out of both of those sums.

## What each rule does in this sample of 300

The rules are applied to these 300 rows only.

- **R1.** Keep every link. This is what the file does today.
- **R2.** Keep a link when the page's disease name is in the brief title, or the trial lists at most 3 conditions.
- **R3.** R2, and also keep a link when the page is not a broad group and the trial lists at most 6 conditions.
- **R4.** Drop every link on a broad-group page. Keep every other link.

"Keeps" counts rows labelled DIRECT, SUBTYPE, BASKET or SUPPORTIVE that the rule keeps. "Drops" counts rows labelled OUTCOME or UNRELATED that the rule drops. UNSURE is in its own column.

| Rule | DIRECT kept | SUBTYPE kept | BASKET kept | SUPPORTIVE kept | Those four kept | OUTCOME dropped | UNRELATED dropped | Those two dropped | UNSURE kept |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| R1 | 95 of 95 | 35 of 35 | 80 of 80 | 39 of 39 | 249 of 249 | 0 of 26 | 0 of 20 | 0 of 46 | 5 of 5 |
| R2 | 80 of 95 | 30 of 35 | 31 of 80 | 29 of 39 | 170 of 249 | 10 of 26 | 19 of 20 | 29 of 46 | 4 of 5 |
| R3 | 90 of 95 | 33 of 35 | 52 of 80 | 36 of 39 | 211 of 249 | 0 of 26 | 17 of 20 | 17 of 46 | 5 of 5 |
| R4 | 89 of 95 | 33 of 35 | 79 of 80 | 36 of 39 | 237 of 249 | 0 of 26 | 0 of 20 | 0 of 46 | 5 of 5 |

In this sample:

- R2 is the rule that drops the long lists. It drops 19 of the 20 UNRELATED rows. The one it keeps is row 79, Wilms tumor, because that trial lists 3 conditions, and R2 keeps a list of at most 3 even when the name is not in the title. R2 also drops 49 of the 80 BASKET rows, because a basket often has more than 3 conditions and does not put every disease in the title.
- R3 pulls rows back when the page is a specific disease and the list has at most 6 conditions. Every OUTCOME row that R2 would drop has 6 or fewer conditions and is not a broad-group page, so R3 drops 0 of the 26 OUTCOME rows.
- R4 only touches the 12 broad-group links. In this draw those 12 were labelled DIRECT 6, SUPPORTIVE 3, SUBTYPE 2, BASKET 1. No OUTCOME row and no UNRELATED row sat on a broad-group page, so R4 drops 0 of those 46.

## Five rows left UNSURE

The title and the condition list point different ways. They were not forced into another category.

1. **Cancer pain** (`EFO_0801084`), [NCT06209970](https://clinicaltrials.gov/study/NCT06209970). Title: "35kDa Hyaluronan Fragment Treatment of Colorectal and Rectal Cancer". The only condition is Cancer Pain.
2. **C3 glomerulonephritis** (`MONDO_0013892`), [NCT01791686](https://clinicaltrials.gov/study/NCT01791686). Title: "Clinical Trial of CDX-1135 in Pediatric and Adult Patients With Dense Deposit Disease". Conditions: Dense Deposit Disease; Membranoproliferative Glomerulonephritis Type II; C3 Glomerulonephritis. The title names one sister disease.
3. **Plasma cell leukemia** (`MONDO_0018689`), [NCT01163357](https://clinicaltrials.gov/study/NCT01163357). Title: a transplant study "For High-Risk Stage I or II Multiple Myeloma". Plasma cell leukemia is one of five conditions. Five is not a long list, and the title does not name it.
4. **Intracranial hypertension** (`MONDO_0006810`), [NCT06634069](https://clinicaltrials.gov/study/NCT06634069). Title: "Study SOLACE SEPSIS". Conditions: Septic Shock; Intracranial Hypertension.
5. **Type 2 diabetes mellitus** (`MONDO_0005148`), [NCT04389775](https://clinicaltrials.gov/study/NCT04389775). Title: a study of XW003 "in Healthy Adult Participants". Conditions: Type 2 Diabetes Mellitus; Obesity; Nonalcoholic Steatohepatitis.

## Fifteen edge cases to ask a clinician

Each one is a row this reading already labelled. The question is whether that label is the one Kashish wants. No treatment advice sits under any of them.

### Five labelled BASKET

1. **Metastatic colorectal cancer** (`EFO_1001480`), [NCT06553885](https://clinicaltrials.gov/study/NCT06553885). Title: "Ph II Study of Enfortumab Vedotin in Patients With Advanced or Metastatic CRC or HCC". Conditions: Metastatic Colorectal Cancer; Hepatocellular Carcinoma. Question: when one study takes two different cancers, and both are named, should each page show it?
2. **Endometrial cancer** (`MONDO_0011962`), [NCT05383482](https://clinicaltrials.gov/study/NCT05383482). Title: a study in "Selected Solid Tumors" that already resisted another drug. Endometrial cancer is one of six conditions and is not in the title. Question: is a cancer that appears only in the condition list still a cancer this study is for?
3. **Ovarian cancer** (`MONDO_0008170`), [NCT07776691](https://clinicaltrials.gov/study/NCT07776691). Title names advanced ovarian cancer. Conditions also list peritoneal cancer and fallopian tube cancer. Question: for this kind of study, are the ovary, the fallopian tube, and the lining of the belly one disease or three?
4. **Cervical cancer** (`MONDO_0002974`), [NCT06444815](https://clinicaltrials.gov/study/NCT06444815). Title: "A Study of VET3-TGI in Patients With Solid Tumors". Cervical cancer is one of 13 conditions. Question: is this one study for many cancers, or is cervical cancer only a word in the list?
5. **Metastatic melanoma** (`MONDO_0005191`), [NCT06626256](https://clinicaltrials.gov/study/NCT06626256). The title names pancreatic cancer, colorectal cancer, renal cell cancer, cervical cancer, and melanoma. The whole page name, metastatic melanoma, is not a phrase in that title. The condition list has 27 lines, and one of them is Metastatic Melanoma. Question: the title names melanoma among other cancers. Does the long list change the label?

### Five labelled SUPPORTIVE

1. **Cancer** (`MONDO_0004992`), [NCT00465595](https://clinicaltrials.gov/study/NCT00465595). Title: "Psychopharmacology of Psilocybin in Cancer Patients". Conditions: Depressive Symptoms; Anxiety; Cancer. This page is a broad group. Question: a study of mood in people who have cancer. Should the cancer page show it?
2. **Breast cancer** (`MONDO_0007254`), [NCT05841849](https://clinicaltrials.gov/study/NCT05841849). Title: drugs "for the Prevention of CINV in Breast Cancer" (sickness from chemotherapy). Question: is preventing the sickness from the cancer medicine a breast cancer study, or care around it?
3. **Endometriosis** (`MONDO_0005133`), [NCT06559852](https://clinicaltrials.gov/study/NCT06559852). Title: "The Impact of Yoga on Endometriosis-Related Pain". The only condition is Endometriosis. Question: a study of the pain, with yoga. Is that about the disease, or care for people who have it?
4. **Systemic lupus erythematosus** (`MONDO_0007915`), [NCT00976300](https://clinicaltrials.gov/study/NCT00976300). Title: "Cyclosporine A or Intravenous Cyclophosphamide for Lupus Nephritis". Conditions: Systemic Lupus Erythematosus; Lupus Nephritis. Question: the kidney problem is a complication of this disease, and it is also a main way the disease is treated. Which label fits?
5. **Herpes zoster** (`MONDO_0005609`), [NCT00034710](https://clinicaltrials.gov/study/NCT00034710). Title: "Pilot Study of High-Dose Capsaicin Patches to Treat Postherpetic Neuralgia Pain". Herpes zoster is one of four conditions. Question: pain that stays after shingles. Should the shingles page show it?

### Five labelled OUTCOME

1. **Lung carcinoma** (`MONDO_0005138`), [NCT02237183](https://clinicaltrials.gov/study/NCT02237183). Title: "Iloprost in Preventing Lung Cancer in Former Smokers". The only condition is Lung Carcinoma. Question: the people in the title do not have the disease. The study tries to stop it. Should the page show it?
2. **Asthma** (`MONDO_0004979`), [NCT06560255](https://clinicaltrials.gov/study/NCT06560255). Title: "Fish Oil in pREgnancY for Personalized Prevention of Early Childhood Asthma". Asthma is the first of 11 conditions. Question: the study tries to stop asthma in a child who does not have it yet. Should the asthma page show it?
3. **Pulmonary embolism** (`MONDO_0005279`), [NCT06195540](https://clinicaltrials.gov/study/NCT06195540). Title: rivaroxaban versus a heparin "for" people with a lower-limb injury in a brace or a cast. Pulmonary embolism is one of six conditions, next to the words thromboprophylaxis and immobilisation. Question: a clot in the lung is what the study hopes will not happen. Is the disease only something prevented?
4. **Meningococcemia** (`MONDO_0042972`), [NCT00777790](https://clinicaltrials.gov/study/NCT00777790). Title: a booster dose of a meningococcal vaccine in adolescents. Conditions: Meningitis; Meningococcemia. Question: healthy people, and a vaccine aimed at this disease. Does that belong on the page?
5. **Plasmodium falciparum malaria** (`MONDO_0005920`), [NCT01623557](https://clinicaltrials.gov/study/NCT01623557). Title: "A Challenge Study to Assess the Protective Efficacy of Two Malaria Vaccine Candidates". The only condition is Plasmodium Falciparum Malaria. Question: a challenge study gives the disease to healthy people to test a vaccine. Is that "the disease is only prevented"?

## The rows

`AUDIT_N11.csv`, beside this file, has all 300 rows: the stratum, the disease id and name, the NCT id and the ClinicalTrials.gov address, the page's recruiting count before and after, whether the page is a broad group and why, the brief title, the official title, the condition count and the conditions, whether the name is in the brief title, the category, and a one-line note.

## Sources

- `moonlight/trials_pin.json` and the file it names, checked by sha256 on 3 Dec 2026.
- The file's `meta` row: Open Targets release 26.09, `ctgov_api_version` 2.0.5, `ctgov_data_timestamp` 2026-12-02, `link_kinds`, and the `counts` object.
- `moonlight/broad_groups.json` (six disease ids, read and not edited).
- `TRIAL_MATCH_SAMPLE.md` for the earlier meaning of "gained more than 50%" (recruiting count, including a page that goes from 0 to some).
- ClinicalTrials.gov API v2, `GET https://clinicaltrials.gov/api/v2/studies` with `filter.ids` for these 300, fields for the id, brief title, official title, conditions, and status. Version endpoint the same day: apiVersion 2.0.5, dataTimestamp 2026-12-03T10:00:05.
- Open Targets Platform GraphQL, `https://api.platform.opentargets.org/api/v4/graphql`, field `disease(efoId:) { id name }`, for the 249 ids in the draw.

## What was not checked

- The full protocol, the eligibility text, and the outcome measures were not opened. The label uses the brief title and the condition list.
- A second person has not read the 300 labels. A clinician has not answered the 15 questions.
- The official title was read and stored in the CSV. The rules use the brief title.
- The recruiting counts use the status stored in the 3 Dec file. They were not recomputed from the 3 Dec live status.
- `broad_groups.json` did not contribute a page to this draw. Adding lymphoma, leukemia, sarcoma, or glioma to the broad-name list would change R3 and R4. That was not done.
- The rules were counted on these 300 rows. They were not counted on all 52,237 register-name links.
