# AUDIT_N8: check of four lists against their sources

Report only. Nothing in `moonlight/source_overrides.json`, `names.json`, `trial_names.json`, `broad_groups.json`, any other json, `moonlight/*.py`, `web/`, tests, workflows or any other file was changed. This file is the only change.
Checked on 3 Dec 2026. For learning and research exploration, not medical advice.

## Result

- Entries checked: **436** in four files: source_overrides 57, names 373 (239 medicines, 134 diseases), trial_names 0 (the file is an empty object), broad_groups 6.
- Each file answers a different question. The question is written at the top of its section.

| File | Entries | Link opens (y) | Right item (y) | Supports: yes | Supports: unclear | Supports: no |
|---|---|---|---|---|---|---|
| source_overrides.json | 57 | 57 | 57 | 53 | 4 | 0 |
| names.json | 373 | n/a (no link in the file) | 373 | 371 | 2 | 0 |
| trial_names.json | 0 | - | - | - | - | - |
| broad_groups.json | 6 | 6 | 6 | 6 | 0 | 0 |

- Pass all checks (opens y or n/a, right item y, supports yes): **430** (53 + 371 + 0 + 6). Do not pass: **6** (4 source_overrides entries and 2 names entries, all marked unclear). Supports = "no": **0**.
- No link was dead, so no replacement link is suggested for any entry. Every link in source_overrides.json opened (see the note on plain clients under "How each check was done").
- Nothing was changed for any problem entry below. They are for Kashish to decide.

**Problem entries and things Kashish should look at**

1. **source_overrides.json: 4 entries are "unclear" (SO-20, SO-41, SO-42, SO-45).**
   - **SO-20 tetrabenazine on essential tremor.** The label (Xenazine) is for chorea in Huntington's disease. It does not name essential tremor or movement disorder. Open Targets links the card to this page only through the wider group "movement disorder", and only on the record of deutetrabenazine, not tetrabenazine. There is no correction for the pair. (`tests/test_source_overrides.py` uses this pair as its worked example, so it was chosen on purpose; the audit only says the page itself does not back the disease.)
   - **SO-41 dorzolamide, SO-42 brinzolamide, SO-45 pilocarpine on "hypertensive disorder".** All three labels are for raised eye pressure (ocular hypertension, glaucoma), not high blood pressure. The cards are on the hypertension page only because Open Targets files "ocular hypertension" below "hypertensive disorder". A reader of the hypertension page who opens the Source record gets an eye-drop label. This is the same kind of problem as the "too broad" groups (Q9).
2. **source_overrides.json: 10 entries whose label does not list the page's disease as a use (SO-19, 21, 22, 23, 24, 25, 27, 28, 30, 48).** All ten are pairs on `corrections.json` (C-049, C-192, C-134, C-131, C-194, C-130, C-129, C-191, C-193, C-138), each saying "official label is for a different disease". So the label is meant to show that. Marked "yes" for *replacing the database's source*; none of the ten backs an approval for the disease (rheumatoid arthritis, type 2 diabetes or ulcerative colitis). For SO-24 (Zestril) the words "type 2 diabetes" appear only in warnings and study text, not in the uses. Eight of the ten (not SO-24 and SO-28) have a different page on the corrections list than the Source record link. Only the links in `source_overrides.json` and `corrections.json` were compared; this repeats a point already made in AUDIT_N5.
3. **source_overrides.json, other things to know (not counted as unclear):**
   - The recorded `date` equals the page's own "Drug Label Information Updated" date for all 54 DailyMed entries, and the EMA "last updated" date and the FDA supplement date for the EMA and Drugs@FDA entries. DailyMed's version list shows a later "published" date for 52 of the 54 (days to months), but the label text still holds every recorded sentence.
   - All 57 recorded sentences were found on their pages, word for word, once spacing, ®/TM marks and punctuation were ignored.
   - Old labels: ACEON (SO-38, 2013) and UNIVASC (SO-33, 2016) are old brand labels whose newest DailyMed version is from the recorded year, and AVANDIA (SO-55) is a 2019 Drugs@FDA PDF (the newest label Drugs@FDA lists for NDA 021071). Whether those products are still sold was not checked.
   - SO-10 (alpha1-proteinase inhibitor) is for emphysema from hereditary deficiency, a narrower disease than COPD, so it sits in the narrower box. SO-1 and SO-2 share one label; SO-3 and SO-8, SO-24 and SO-35 share one label for two diseases each.
4. **names.json: 2 medicine names are "unclear".** CHEMBL1201302 "DEXAMETHASONE PHOSPHORIC ACID" and CHEMBL1469 "PHENYLBUTANOIC ACID" are the acid parents. No register lists these exact names. FDA lists the salts (dexamethasone sodium phosphate; sodium phenylbutyrate and glycerol phenylbutyrate; the active moiety on the Buphenyl DailyMed label is spelt "PHENYLBUTYRIC ACID"). Both ids are in `corrections.json`, so the card name shown on the corrections page is the acid name.
5. **names.json, other things to know (all marked yes):**
   - **EFO_0803536 "multiple sclerosis symptom measurement".** The name is exactly the ontology's. It reads like a measurement trait, not a disease, but it is the id Open Targets gives for multiple sclerosis (its own search for "multiple sclerosis" lists it first). It sits under "brain disorder". The corrections page shows this name.
   - **MONDO_0008294 "acute intermittent porphyria".** The ontology (EBI OLS) now spells it "acute intermittent porphyria (autosomal dominant)". Open Targets 26.09 and the file have the older label. A newer data release will change the name; the file is built from 26.09.
   - **24 medicine names are the base name of what the regulator lists.** For example PAROXETINE (FDA lists paroxetine hydrochloride), CODEINE (codeine phosphate), TIOTROPIUM (tiotropium bromide). This fits Kashish's rule that a medicine and its salts are one item.
   - **16 medicine names are in no FDA label list or EMA list.** 11 are Japan-only medicines whose names are in the PMDA summary pages the file already links (for example topiroxostat, pemafibrate, evocalcet). 5 (anagliptin, mitiglinide, mitiglinide calcium dihydrate, tofogliflozin anhydrous, ipragliflozin L-proline) were found only in FDA's substance register (GSRS). Both are real register names. Only the PMDA pages named in `pmda_summaries.json` were opened.
   - **US names that differ from the name used in the EU:** ACETAMINOPHEN (INN: paracetamol), ASPIRIN (acetylsalicylic acid), HYDROXYUREA (hydroxycarbamide), EZOGABINE (retigabine), NIACIN (nicotinic acid). The last four are in EMA's list under the EU name. The file uses the US (FDA) name for medicines, which is what Open Targets sends.
   - Three names look odd but are FDA's own active-moiety words: LISINOPRIL ANHYDROUS, CANAGLIFLOZIN ANHYDROUS, THIAMINE ION (read from the DailyMed SPL of Zestril, Invokana and a thiamine injection). They do not appear in openFDA's name lists, which hold the shorter forms.
   - `names.json` holds names only for ids in seven other hand lists (as `SOURCES.md` says). It has no name for 33 of the 52 medicine ids in `source_overrides.json`, for one disease id in it (MONDO_0007254 breast cancer), or for any of the 6 `broad_groups.json` ids. Nothing needs those names today (only the corrections page reads the file).
6. **trial_names.json is empty** (`{}`). There is nothing to check. The code (`match._read_trial_names`) accepts an empty object, and `tests/test_match.py` pins the empty file. It has been empty since ticket T5. No open pull request adds entries.
7. **broad_groups.json (6 entries, all pass).** Open Targets confirms each as a body-system umbrella group: 30 to 61 direct children and 217 to 1,148 descendants, against 2 to 19 descendants for the single-disease pages the hand lists name (type 2 diabetes 2, asthma 10, heart failure 13, COPD 19). Two cautions: (a) the descendant count alone does not separate umbrella groups from big single diseases (epilepsy has 263); the file's judgement rests on the group being a body-system class. (b) The file names six groups; other big groups in Open Targets are not on it (for example "cardiovascular disorder", "nervous system disorder", "cancer"). That is a question for Q9, not a problem in the six entries. Every page the reasons name is a direct child of its group, including the lupus page (systemic lupus erythematosus has "kidney disorder" as a direct parent).

## How each check was done

1. **Link opens (source_overrides)**: each link was fetched over HTTPS from the agent machine with browser-style headers and the HTTP status read. All 57 answered HTTP 200 (55 different links; the EMA page and two FDA files included). Drugs@FDA (`accessdata.fda.gov`) answered a plain command-line request with an "abuse detection" HTTP 404, and EMA answered one plain request with HTTP 429; the same links open with browser-style headers. Not tried in a real browser. "Opens" does not mean the page is the newest one. names.json and trial_names.json hold no link, so their rows say n/a. The broad_groups rows use the Open Targets disease page (a page shell that always answers 200) and the GraphQL API.
2. **Right item**: source_overrides: every `medicine_id` was looked up on the Open Targets public GraphQL API (read only, data release 26.09) for its name, synonyms, trade names, parent and child forms. The DailyMed page title (the "Label:" line) had to hold one of those names; for the EMA page and the two FDA files the page text had to. All 54 DailyMed titles passed, and every page is a single-medicine label (no combination product). names: each id's name on Open Targets today must equal the name in the file (all 373 did), and each disease id was also read in the ontology service EBI OLS (132 equal, 1 newer spelling, 1 term found by its IRI). broad_groups: the Open Targets name for the id must equal the name in the file (6 of 6).
3. **Supports**:
   - source_overrides: the recorded sentence must be on the page (checked by code, spacing and marks ignored); the label must be the medicine's own single-medicine label; and the label must list the page's disease as a use, or a narrower or wider disease that Open Targets gives as the reason the card is on this page. If the label lists none of those, the entry is "unclear", unless the pair is on `corrections.json` (then it is "yes" for replacing the database source, with a note).
   - names (medicines): the recorded name must be a name an official register uses: the openFDA label list (`openfda.substance_name`) or `drugsfda` list (exact match, capital letters ignored), or EMA's published medicines list (INN or active substance column, exact), or, if neither, the base name of a salt name one of them holds, an FDA active-moiety word in a DailyMed SPL, the PMDA page, or FDA's substance register GSRS. "Unclear" means none had this name.
   - names (diseases): the name must be the label of that id in the ontology (EBI OLS, and Open Targets). Disease names have no regulator; the register is the ontology Open Targets uses.
   - broad_groups: the id must be a body-system group in Open Targets: its children and descendants were counted, its parents read, and the reported disease pages checked to be inside it.
4. Quotes are shortened to 14 words or fewer and not changed, except for spacing. For source_overrides every quote was checked by code to appear in the page text.

Sources used: DailyMed (54 labels, plus SPL files for three active-moiety words), one EMA EPAR page, one Drugs@FDA PDF and its Drugs@FDA overview page, one FDA PDF with its product page, Open Targets Platform GraphQL, EBI OLS, openFDA (`label`, `drugsfda`), EMA's medicines list (`medicines-output-medicines-report_en.xlsx`, dated 3 Dec 2026), FDA GSRS, and 15 PMDA summary pages already named in `pmda_summaries.json`. openFDA, EMA's list, GSRS and OLS are **not** sources Moonlight's code uses. They were used here only to check names, read only.

Ids: the lists have no row ids except that `names.json` is keyed by id. Rows are numbered SO-1 to SO-57 (source_overrides) and BG-1 to BG-6 (broad_groups) in file order; names rows carry the file's own key.

## 1. source_overrides.json

**Question this list answers:** does the cited source support replacing the database's source? That is: is the link the medicine's own current label, and does the recorded sentence sit in it? (engine.py ticket 3.17, Q8; `tests/test_source_overrides.py`; `DECISIONS.md` 25N-8.) An Approved card the list names for a page gets this link as its Source record, before any other choice. Nothing else on the card changes.

Entries: **57** (55 different links). Keys per entry: `medicine_id`, `disease_id`, `url`, `date`, `note`, `evidence_file`.

| Id | Medicine (id) on disease (id) | What is recorded | Source link | Opens | Right item | Supports | Words found | Notes |
|---|---|---|---|---|---|---|---|---|
| SO-1 | Mometasone Furoate (CHEMBL1161) on asthma (MONDO_0004979) | Own current label, dated 2026-07-07, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0c6d63da-41bc-4894-bead-198e66c848ac) | y (HTTP 200) | y | yes | "1.1 Treatment of Asthma ASMANEX® HFA is indicated for the maintenance treatment of asthma" | ASMANEX HFA- mometasone furoate aerosol; page date = recorded date. OT approved link to this page: same. Two ids share this one label (mometasone furoate and mometasone). |
| SO-2 | Mometasone (CHEMBL1201404) on asthma (MONDO_0004979) | Own current label, dated 2026-07-07, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0c6d63da-41bc-4894-bead-198e66c848ac) | y (HTTP 200) | y | yes | "1.1 Treatment of Asthma ASMANEX® HFA is indicated for the maintenance treatment of asthma" | ASMANEX HFA- mometasone furoate aerosol; page date = recorded date. OT approved link to this page: same. Two ids share this one label (mometasone furoate and mometasone). |
| SO-3 | Salmeterol (CHEMBL1263) on asthma (MONDO_0004979) | Own current label, dated 2022-10-10, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=12d9728e-6b5c-4aee-bfb0-745e542ed2e4) | y (HTTP 200) | y | yes | "1.1 Treatment of Asthma SEREVENT DISKUS is indicated for the treatment of asthma and" | SEREVENT DISKUS- salmeterol xinafoate powder, metered; page date = recorded date. OT approved link to this page: same. Same page is used for asthma and for COPD. |
| SO-4 | Ephedrine (CHEMBL211456) on asthma (MONDO_0004979) | Own current label, dated 2026-09-23, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e338deef-efad-1d82-e053-2995a90a1bf9) | y (HTTP 200) | y | yes | "of mild symptoms of intermittent asthma:  wheezing  tightness of chest  shortness" | EPHEDRINE SULFATE tablet, film coated; page date = recorded date. OT approved link to this page: same. |
| SO-5 | Albuterol (CHEMBL714) on asthma (MONDO_0004979) | Own current label, dated 2026-07-16, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=32474c0e-af35-69d1-e063-6394a90a53c6) | y (HTTP 200) | y | yes | "12 years of age with asthma (reversible obstructive airway disease)." | ALBUTEROL SULFATE solution; page date = recorded date. OT approved link to this page: same. |
| SO-6 | Umeclidinium (CHEMBL1187833) on chronic obstructive pulmonary disease (MONDO_0005002) | Own current label, dated 2025-11-06, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=763388a5-cc89-4c25-8562-521df679b7e8) | y (HTTP 200) | y | yes | "maintenance treatment of patients with chronic obstructive pulmonary disease (COPD)." | UMECLIDINIUM ELLIPTA- umeclidinium aerosol, powder; page date = recorded date. OT approved link to this page: same. |
| SO-7 | Glycopyrronium (CHEMBL1201335) on chronic obstructive pulmonary disease (MONDO_0005002) | Own current label, dated 2026-01-26, read in task12a.csv | [link](https://www.ema.europa.eu/en/medicines/human/EPAR/tovanor-breezhaler) | y (HTTP 200) | y | yes | "symptoms in adult patients with chronic obstructive pulmonary disease (COPD)." | EMA EPAR page, status 'Authorised'; product information last updated 26/01/2026 = recorded date. OT approved link to this page: same. |
| SO-8 | Salmeterol (CHEMBL1263) on chronic obstructive pulmonary disease (MONDO_0005002) | Own current label, dated 2022-10-10, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=12d9728e-6b5c-4aee-bfb0-745e542ed2e4) | y (HTTP 200) | y | yes | "1.3 Maintenance Treatment of Chronic Obstructive Pulmonary Disease SEREVENT DISKUS is indicated for the" | SEREVENT DISKUS- salmeterol xinafoate powder, metered; page date = recorded date. OT approved link to this page: same. Same page is used for asthma and for COPD. |
| SO-9 | Tiotropium (CHEMBL1900528) on chronic obstructive pulmonary disease (MONDO_0005002) | Own current label, dated 2026-10-31, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=496b38ee-45b6-4bb2-a35e-9023c3b73719) | y (HTTP 200) | y | yes | "treatment of bronchospasm associated with chronic obstructive pulmonary disease (COPD), including chronic bronchitis and" | TIOTROPIUM BROMIDE capsule; page date = recorded date. OT approved link to this page: same. |
| SO-10 | .Alpha.1-Proteinase Inhibitor Human (CHEMBL4297879) on chronic obstructive pulmonary disease (MONDO_0005002) | Own current label, dated 2026-11-01, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2b620e6b-6a24-0957-1288-ae529c4cc3a2) | y (HTTP 200) | y | yes | "PROLASTIN®-C LIQUID is an Alpha1-Proteinase Inhibitor (Human) (Alpha1-PI) indicated for chronic augmentation and maintenance" | PROLASTIN-C LIQUID (alpha1-proteinase inhibitor- human ; page date = recorded date. OT approved link to this page: narrower/wider. Label names emphysema (hereditary alpha1-antitrypsin deficiency), a narrower disease than COPD. |
| SO-11 | Olodaterol (CHEMBL605846) on chronic obstructive pulmonary disease (MONDO_0005002) | Own current label, dated 2025-01-03, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5d9a5433-857e-44ea-b3d6-2a400ca0cef5) | y (HTTP 200) | y | yes | "airflow obstruction in patients with chronic obstructive pulmonary disease (COPD), including chronic bronchitis and/or" | STRIVERDI RESPIMAT- olodaterol respimat inhalation spra; page date = recorded date. OT approved link to this page: same. |
| SO-12 | Betamethasone Dipropionate (CHEMBL1200384) on psoriasis (MONDO_0005083) | Own current label, dated 2026-04-22, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b1b3d1b0-da9b-11eb-ad76-0800200c9a66) | y (HTTP 200) | y | yes | "of mild to moderate plaque psoriasis in patients 18 years of age or older." | SERNIVO- betamethasone dipropionate spray; page date = recorded date. OT approved link to this page: narrower/same/wider. |
| SO-13 | Coal Tar (CHEMBL2108232) on psoriasis (MONDO_0005083) | Own current label, dated 2026-08-21, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=96cc5455-f3b8-4ded-a158-5de209d7bf0d) | y (HTTP 200) | y | yes | "Uses ■ helps prevent the recurrence and relief of symptoms associated withpsoriasis including itching," | DERMATOLOGY PSORIASIS CREAM- coal tar cream; page date = recorded date. OT approved link to this page: narrower/same. |
| SO-14 | Salicylic Acid (CHEMBL424) on psoriasis (MONDO_0005083) | Own current label, dated 2026-10-06, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8195e4e0-b812-11de-81b4-0002a5d5c51b) | y (HTTP 200) | y | yes | "including scaling associated with scalp psoriasis or thickened skin of palms and soles, corns" | KERALYT- salicylic acid gel; page date = recorded date. OT approved link to this page: same/wider. |
| SO-15 | Levodopa (CHEMBL1009) on Parkinson disease (MONDO_0005180) | Own current label, dated 2026-07-20, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=077c0f39-a3a2-4b2b-a184-09131889dcfb) | y (HTTP 200) | y | yes | "OFF episodes in patients with Parkinson's disease treated with carbidopa/levodopa." | INBRIJA- levodopa capsule; page date = recorded date. OT approved link to this page: same. |
| SO-16 | Carbidopa Anhydrous (CHEMBL1201236) on Parkinson disease (MONDO_0005180) | Own current label, dated 2025-12-17, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=55b99f22-9eb2-4df6-9979-bc4c3af5e454) | y (HTTP 200) | y | yes | "treatment of the symptoms of idiopathic Parkinson's disease (paralysis agitans), postencephalitic parkinsonism, and symptomatic" | CARBIDOPA tablet; page date = recorded date. OT approved link to this page: none. OT lists no indication row for the id itself; the carbidopa parent record links Parkinson disease. |
| SO-17 | Ergotamine (CHEMBL442) on migraine disorder (MONDO_0005277) | Own current label, dated 2025-02-25, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a9582fdb-7ddd-4f69-aa7a-66247cdb8c92) | y (HTTP 200) | y | yes | "prevent vascular headache, e.g., migraine, migraine variants or so-called "histaminic cephalalgia"." | ERGOMAR SUBLINGUAL- ergotamine tartrate tablet; page date = recorded date. OT approved link to this page: same. |
| SO-18 | Diclofenac (CHEMBL139) on rheumatoid arthritis (MONDO_0008383) | Own current label, dated 2026-11-12, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=08e41a9d-644c-4ac6-aba3-38d7c3f36d36) | y (HTTP 200) | y | yes | "the signs and symptoms of rheumatoid arthritis" | DICLOFENAC POTASSIUM tablet, film coated; page date = recorded date. OT approved link to this page: same/wider. |
| SO-19 | Prasterone (CHEMBL90593) on rheumatoid arthritis (MONDO_0008383) | Own current label, dated 2026-07-17, read in task12a.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ada639d4-bac0-2ad0-e053-2a95a90afce7) | y (HTTP 200) | y | yes | "INTRAROSA® is a steroid indicated for the treatment of moderate to severe dyspareunia, a" | INTRAROSA- prasterone insert; page date = recorded date. The label's uses do not include rheumatoid arthritis. Pair is on the corrections list as C-049 ('official label is for a different disease'); its corrections link is a different page. So the label supports replacing the database source, not an approval for this disease. |
| SO-20 | Tetrabenazine (CHEMBL117785) on essential tremor (MONDO_0003233) | Own current label, dated 2026-11-06, read in task13_15_earlier12.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ac768bab-8afa-4446-bc7f-caeeffec0cda) | y (HTTP 200) | y | unclear | "XENAZINE is indicated for the treatment of chorea associated with Huntington’s disease." | XENAZINE- tetrabenazine tablet; page date = recorded date. Label is for chorea in Huntington's disease; it does not name essential tremor or movement disorder. OT links the card only through a wider group, 'movement disorder', and only on the record of deutetrabenazine, not tetrabenazine. No correction on the list for this pair. |
| SO-21 | Chlorthalidone (CHEMBL1055) on type 2 diabetes mellitus (MONDO_0005148) | Own current label, dated 2026-10-30, read in task13_15_earlier12.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=08b7ee65-53a5-ffbb-e063-6294a90ad4ee) | y (HTTP 200) | y | yes | "Diuretics such as chlorthalidone are indicated in the management of hypertension either as the" | CHLORTHALIDONE tablet; page date = recorded date. The label's uses do not include type 2 diabetes mellitus. Pair is on the corrections list as C-192 ('official label is for a different disease'); its corrections link is a different page. So the label supports replacing the database source, not an approval for this disease. |
| SO-22 | Simvastatin (CHEMBL1064) on type 2 diabetes mellitus (MONDO_0005148) | Own current label, dated 2025-03-28, read in task13_15_earlier12.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8f55d5de-5a4f-4a39-8c84-c53976dd6af9) | y (HTTP 200) | y | yes | "ZOCOR® is indicated: To reduce the risk of total mortality by reducing risk of" | ZOCOR- simvastatin tablet, film coated; page date = recorded date. The label's uses do not include type 2 diabetes mellitus. Pair is on the corrections list as C-134 ('official label is for a different disease'); its corrections link is a different page. So the label supports replacing the database source, not an approval for this disease. |
| SO-23 | Omega-3-Acid Ethyl Esters (CHEMBL1200711) on type 2 diabetes mellitus (MONDO_0005148) | Own current label, dated 2026-10-30, read in task13_15_earlier12.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=21cfa4ce-0b05-47ed-b268-339eb1b83b75) | y (HTTP 200) | y | yes | "LOVAZA (omega-3-acid ethyl esters) is indicated as an adjunct to diet to reduce triglyceride" | LOVAZA- omega-3-acid ethyl esters capsule; page date = recorded date. The label's uses do not include type 2 diabetes mellitus. Pair is on the corrections list as C-131 ('official label is for a different disease'); its corrections link is a different page. So the label supports replacing the database source, not an approval for this disease. |
| SO-24 | Lisinopril Anhydrous (CHEMBL1237) on type 2 diabetes mellitus (MONDO_0005148) | Own current label, dated 2025-01-02, read in task13_15_earlier12.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=838c2d78-d2d8-4981-9ec9-e50ef9e1a5d8) | y (HTTP 200) | y | yes | "Zestril is indicated for the treatment of hypertension in adult patients and pediatric patients" | ZESTRIL- lisinopril tablet; page date = recorded date. The label's uses do not include type 2 diabetes mellitus (the words type 2 diabetes appear only in other parts of the label). Pair is on the corrections list as C-194 ('official label is for a different disease'); its corrections link is this same page. So the label supports replacing the database source, not an approval for this disease. |
| SO-25 | Folic Acid (CHEMBL1622) on type 2 diabetes mellitus (MONDO_0005148) | Own current label, dated 2026-11-18, read in task13_15_earlier12.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b1cca8e7-3177-421e-a49c-478ed766f643) | y (HTTP 200) | y | yes | "Folic acid, USP is effective in the treatment of megaloblastic anemias due to a" | FOLIC ACID tablet; page date = recorded date. The label's uses do not include type 2 diabetes mellitus. Pair is on the corrections list as C-130 ('official label is for a different disease'); its corrections link is a different page. So the label supports replacing the database source, not an approval for this disease. |
| SO-26 | Insulin Degludec (CHEMBL2107869) on type 2 diabetes mellitus (MONDO_0005148) | Own current label, dated 2022-07-01, read in task13_15_earlier12.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=456c5e87-3dfd-46fa-8ac0-c6128d4c97c6) | y (HTTP 200) | y | yes | "TRESIBA is indicated to improve glycemic control in patients 1 year of age and" | TRESIBA- insulin degludec injection, solution; page date = recorded date. OT approved link to this page: same/wider. Recorded words give 'diabetes mellitus' (wider); page also names type 2 diabetes. |
| SO-27 | Cyanocobalamin (CHEMBL2110563) on type 2 diabetes mellitus (MONDO_0005148) | Own current label, dated 2026-11-19, read in task13_15_earlier12.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c6436212-9246-4e29-8540-9af992b667eb) | y (HTTP 200) | y | yes | "Cyanocobalamin is indicated for vitamin B12 deficiencies due to malabsorption which may be associated" | CYANOCOBALAMIN injection; page date = recorded date. The label's uses do not include type 2 diabetes mellitus. Pair is on the corrections list as C-129 ('official label is for a different disease'); its corrections link is a different page. So the label supports replacing the database source, not an approval for this disease. |
| SO-28 | Atenolol (CHEMBL24) on type 2 diabetes mellitus (MONDO_0005148) | Own current label, dated 2025-09-18, read in task13_15_earlier12.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6e850b1e-28a4-4ff8-8ed7-bb0b29faa28a) | y (HTTP 200) | y | yes | "TENORMIN is indicated for the treatment of hypertension, to lower blood pressure." | TENORMIN- atenolol tablet; page date = recorded date. The label's uses do not include type 2 diabetes mellitus. Pair is on the corrections list as C-191 ('official label is for a different disease'); its corrections link is this same page. So the label supports replacing the database source, not an approval for this disease. |
| SO-29 | Alogliptin (CHEMBL376359) on type 2 diabetes mellitus (MONDO_0005148) | Own current label, dated 2025-02-28, read in task13_15_earlier12.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a3768c7e-aa4c-44d3-bc53-43bb7346c0b0) | y (HTTP 200) | y | yes | "glycemic control in adults with type 2 diabetes mellitus." | NESINA- alogliptin tablet, film coated; page date = recorded date. OT approved link to this page: same/wider. |
| SO-30 | Hydrochlorothiazide (CHEMBL435) on type 2 diabetes mellitus (MONDO_0005148) | Own current label, dated 2024-06-26, read in task13_15_earlier12.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=01f1f478-5493-439f-9b99-f4f82023781c) | y (HTTP 200) | y | yes | "Hydrochlorothiazide tablets, USP are indicated in the management of hypertension either as the sole" | HYDROCHLOROTHIAZIDE tablet; page date = recorded date. The label's uses do not include type 2 diabetes mellitus. Pair is on the corrections list as C-193 ('official label is for a different disease'); its corrections link is a different page. So the label supports replacing the database source, not an approval for this disease. |
| SO-31 | Macitentan (CHEMBL2103873) on pulmonary arterial hypertension (MONDO_0015924) | Own current label, dated 2025-04-11, read in task13_15_earlier12.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1e484a50-55db-4b85-8c57-6cd1b0353abd) | y (HTTP 200) | y | yes | "indicated for the treatment of pulmonary arterial hypertension (PAH, WHO Group I) in adults" | OPSUMIT- macitentan tablet, film coated; page date = recorded date. OT approved link to this page: same/wider. |
| SO-32 | Valsartan (CHEMBL1069) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2026-08-11, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5ddba454-f3e6-43c2-a7a6-58365d297213) | y (HTTP 200) | y | yes | "indicated for the treatment of hypertension, to lower blood pressure in adults and pediatric" | DIOVAN- valsartan tablet; page date = recorded date. OT approved link to this page: same/wider. |
| SO-33 | Moexipril (CHEMBL1165) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2016-02-23, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e16c2ad3-1ce5-48fc-96b2-5d63dc6b68d5) | y (HTTP 200) | y | yes | "for treatment of patients with hypertension." | UNIVASC- moexipril hydrochloride tablet, film coated; page date = recorded date. OT approved link to this page: same/wider. Old brand label: newest DailyMed version is from the recorded year. |
| SO-34 | Olmesartan Medoxomil (CHEMBL1200692) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2025-09-23, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=dc3f1fd4-5578-4c5d-be7b-12e3f8f3e7df) | y (HTTP 200) | y | yes | "indicated for the treatment of hypertension in adults and children six years of age" | BENICAR- olmesartan medoxomil tablet, film coated; page date = recorded date. OT approved link to this page: same/wider. |
| SO-35 | Lisinopril Anhydrous (CHEMBL1237) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2025-01-02, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=838c2d78-d2d8-4981-9ec9-e50ef9e1a5d8) | y (HTTP 200) | y | yes | "indicated for the treatment of hypertension in adult patients and pediatric patients 6 years" | ZESTRIL- lisinopril tablet; page date = recorded date. OT approved link to this page: none. |
| SO-36 | Clonidine (CHEMBL134) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2026-08-12, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=826de1dc-378e-4c90-86d1-e33f7a4248cd) | y (HTTP 200) | y | yes | "indicated for the treatment of hypertension, to lower blood pressure in adults." | QLONILIK- clonidine hydrochloride solution; page date = recorded date. OT approved link to this page: same. |
| SO-37 | Irbesartan (CHEMBL1513) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2026-08-24, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7885b2a8-be4e-48ab-8113-4e6ab791eb98) | y (HTTP 200) | y | yes | "indicated for the treatment of hypertension, to lower blood pressure." | AVAPRO- irbesartan tablet, film coated; page date = recorded date. OT approved link to this page: same/wider. |
| SO-38 | Perindopril (CHEMBL1581) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2013-03-11, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=97a9e8bf-91ed-4256-97d4-f9504bb01373) | y (HTTP 200) | y | yes | "treatment of patients with essential hypertension." | ACEON- perindopril erbumine tablet; page date = recorded date. OT approved link to this page: same/wider. Old brand label: newest DailyMed version is from the recorded year. |
| SO-39 | Quinapril (CHEMBL1592) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2024-05-30, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a62d0ed3-8fcc-45fb-9246-b57b08a11f60) | y (HTTP 200) | y | yes | "Hypertension Quinapril tablets, USP are indicated for the treatment of hypertension, to lower blood" | QUINAPRIL- quinapril hydrochloride tablet, film coated; page date = recorded date. OT approved link to this page: same/wider. |
| SO-40 | Aliskiren (CHEMBL1639) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2023-05-01, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=41c0e5e0-eb26-4d9e-bcd2-d0f2cc8fc6db) | y (HTTP 200) | y | yes | "indicated for the treatment of hypertension in adults and in pediatric patients weighing 50" | ALISKIREN- aliskiren hemifumarate tablet, film coated; page date = recorded date. OT approved link to this page: same/wider. |
| SO-41 | Dorzolamide (CHEMBL218490) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2026-11-14, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4698e4e1-c5f6-4db1-9328-74464a85afea) | y (HTTP 200) | y | unclear | "pressure in patients with ocular hypertension or open-angle glaucoma." | DORZOLAMIDE HYDROCHLORIDE OPHTHALMIC SOLUTION- dorzolam; page date = recorded date. Label is for raised eye pressure (ocular hypertension, glaucoma), not high blood pressure. The card is on the hypertension page only because OT files 'ocular hypertension' below 'hypertensive disorder'. Needs Kashish's look. |
| SO-42 | Brinzolamide (CHEMBL220491) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2026-09-28, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=37b19837-fcab-4536-abad-6f4f92dfe794) | y (HTTP 200) | y | unclear | "(IOP) in patients with ocular hypertension or open-angle glaucoma." | BRINZOLAMIDE suspension/ drops; page date = recorded date. Same as SO-41: label is for eye pressure, not blood pressure. OT files 'ocular hypertension' below 'hypertensive disorder'. |
| SO-43 | Hydrochlorothiazide (CHEMBL435) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2026-11-10, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c9c44c37-bb49-4364-9293-3c8fd51b759e) | y (HTTP 200) | y | yes | "indicated in the management of hypertension either as the sole therapeutic agent or to" | HYDROCHLOROTHIAZIDE tablet; page date = recorded date. OT approved link to this page: narrower/same/wider. |
| SO-44 | Nadolol (CHEMBL521606) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2026-11-17, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=33dcfdb9-1741-71e1-e063-6294a90afdff) | y (HTTP 200) | y | yes | "indicated for the treatment of hypertension, to lower blood pressure." | NADOLOL tablet; page date = recorded date. OT approved link to this page: same/wider. |
| SO-45 | Pilocarpine (CHEMBL550) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2026-11-02, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=189762b1-608a-4240-b1b5-0db3278224bb) | y (HTTP 200) | y | unclear | "with Open-Angle Glaucoma or Ocular Hypertension." | PILOCARPINE HYDROCHLORIDE solution/ drops; page date = recorded date. Same as SO-41: label is for eye pressure in glaucoma or ocular hypertension (pilocarpine eye drops), not blood pressure. |
| SO-46 | Bisoprolol (CHEMBL645) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2026-03-11, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c3ee566c-74c4-45f4-a947-526a7313e326) | y (HTTP 200) | y | yes | "indicated in the management of hypertension." | BISOPROLOL- bisoprolol fumarate tablet, film coated BIS; page date = recorded date. OT approved link to this page: same/wider. |
| SO-47 | Benazepril (CHEMBL838) on hypertensive disorder (MONDO_0005044) | Own current label, dated 2025-09-30, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2abb091b-a53e-46b0-9b84-e5ee8f2bdd8e) | y (HTTP 200) | y | yes | "indicated for the treatment of hypertension, to lower blood pressure." | LOTENSIN- benazepril hydrochloride tablet; page date = recorded date. OT approved link to this page: same/wider. |
| SO-48 | Isopropyl Alcohol (CHEMBL582) on ulcerative colitis (MONDO_0005101) | Own current label, dated 2026-11-03, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00737139-bab8-40be-ad85-32526b5eab10) | y (HTTP 200) | y | yes | "first aid to help prevent the risk of infection in minor cuts, scrapes, and" | ISOPROPYL ALCOHOL liquid; page date = recorded date. The label's uses do not include ulcerative colitis. Pair is on the corrections list as C-138 ('official label is for a different disease'); its corrections link is a different page. So the label supports replacing the database source, not an approval for this disease. |
| SO-49 | Valsartan (CHEMBL1069) on heart failure (MONDO_0005252) | Own current label, dated 2026-09-23, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=170427e5-c74c-c7fc-e063-6294a90a6860) | y (HTTP 200) | y | yes | "1.2 Heart Failure Valsartan tablets are indicated to reduce the risk of hospitalization for" | VALSARTAN tablet, film coated; page date = recorded date. OT approved link to this page: narrower/same/wider. |
| SO-50 | Dapagliflozin (CHEMBL429910) on heart failure (MONDO_0005252) | Own current label, dated 2026-06-03, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=72ad22ae-efe6-4cd6-a302-98aaee423d69) | y (HTTP 200) | y | yes | "of CV death, hospitalization for heart failure, and urgent heart failure visit in adults" | FARXIGA- dapagliflozin tablet, film coated; page date = recorded date. OT approved link to this page: narrower/same. |
| SO-51 | Hydrochlorothiazide (CHEMBL435) on heart failure (MONDO_0005252) | Own current label, dated 2026-07-16, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=03b7e52e-0003-47c3-af12-93ef00800b37) | y (HTTP 200) | y | yes | "in edema associated with congestive heart failure, hepatic cirrhosis, and corticosteroid and estrogen therapy." | HYDROCHLOROTHIAZIDE tablet; page date = recorded date. OT approved link to this page: narrower/same/wider. Words: edema with congestive heart failure. |
| SO-52 | Trastuzumab (CHEMBL1201585) on breast cancer (MONDO_0007254) | Own current label, dated 2026-05-29, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=492dbdb2-077e-4064-bff3-372d6af0a7a2) | y (HTTP 200) | y | yes | "first-line treatment of HER2-overexpressing metastatic breast cancer As a single agent for treatment of" | HERCEPTIN- trastuzumab injection, powder, lyophilized, ; page date = recorded date. OT approved link to this page: narrower/same/wider. |
| SO-53 | Letrozole (CHEMBL1444) on breast cancer (MONDO_0007254) | Own current label, dated 2026-11-13, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=32d7dd83-a3ef-41fe-e063-6394a90ae62a) | y (HTTP 200) | y | yes | "Extended Adjuvant Treatment of Early Breast Cancer Letrozole Tablets, USP are indicated for the" | LETROZOLE- letrozole tablets tablet, film coated; page date = recorded date. OT approved link to this page: narrower/same/wider. |
| SO-54 | Ribociclib (CHEMBL3545110) on breast cancer (MONDO_0007254) | Own current label, dated 2026-07-01, read in task18.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=aaeaef94-f3f5-4367-8ea2-b181d7be2da8) | y (HTTP 200) | y | yes | "HR-positive, HER2-negative advanced or metastatic breast cancer in combination with: an aromatase inhibitor as" | KISQALI- ribociclib tablet, film coated; page date = recorded date. OT approved link to this page: wider. |
| SO-55 | Rosiglitazone (CHEMBL121) on type 2 diabetes mellitus (MONDO_0005148) | Own current label, dated 2019-02-05, read in task3_26nov_90cards.csv | [link](https://www.accessdata.fda.gov/drugsatfda_docs/label/2019/021071s052lbl.pdf) | y (HTTP 200) | y | yes | "glycemic control in adults with type 2 diabetes mellitus." | Drugs@FDA label PDF (supplement 052, 5 Feb 2019), the newest label listed for NDA 021071. Browser-style request HTTP 200; a plain client got 404. OT approved link to this page: same/wider. |
| SO-56 | Valoctocogene Roxaparvovec (CHEMBL4297579) on hemophilia A (MONDO_0010602) | Own current label, dated 2023-06-01, read in task3_26nov_90cards.csv | [link](https://www.fda.gov/media/169937/download) | y (HTTP 200) | y | yes | "with severe hemophilia A (congenital factor VIII deficiency with factor VIII activity < 1" | FDA 'Package Insert - ROCTAVIAN' (Revised 06/2023); fda.gov product page lists this file and says content current as of 10/08/2025. Browser-style request HTTP 200. OT approved link to this page: same. |
| SO-57 | Givosiran (CHEMBL4297760) on Acute hepatic porphyria (Orphanet_95157) | Own current label, dated 2025-09-10, read in task20_label_reads.csv | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=167e663c-11e1-497b-a3fc-951d65d58eaa) | y (HTTP 200) | y | yes | "the treatment of adults with acute hepatic porphyria (AHP)." | GIVLAARI- givosiran sodium injection, solution; page date = recorded date. OT approved link to this page: same. |

## 2. names.json

**Question this list answers:** is this the name the regulator or register uses? (`scripts/build_names.py`, `moonlight/SOURCES.md`; `tests/test_names.py`.) One name for every medicine id and disease id in seven hand lists, as Open Targets 26.09 sends it. The only code that reads it is the public corrections page (`corrections_page.py`). The file has no link and no source per entry, so "Opens" is n/a in every row; the register records were read by machine as described above.

Entries: **373**: 239 medicines (`CHEMBL...`) and 134 diseases. Key = the id; value = the name. Rows are in the file's own order (sorted by id).

### 2a. Medicines

Of 239: 197 have this exact name in an FDA or EMA record, 24 have it as the base of the regulator's salt name, 11 are in the PMDA pages, 5 are in FDA's substance register only, 2 are unclear.

| Id | What is recorded | Opens | Right item | Supports | Words found | Notes |
|---|---|---|---|---|---|---|
| CHEMBL1014 | name "CANDESARTAN CILEXETIL" | n/a | y | yes | FDA label substance_name: "CANDESARTAN CILEXETIL" |  |
| CHEMBL1017 | name "TELMISARTAN" | n/a | y | yes | FDA label substance_name: "TELMISARTAN" |  |
| CHEMBL1051 | name "LATANOPROST" | n/a | y | yes | FDA label substance_name: "LATANOPROST" |  |
| CHEMBL1055 | name "CHLORTHALIDONE" | n/a | y | yes | FDA label substance_name: "CHLORTHALIDONE" |  |
| CHEMBL1064 | name "SIMVASTATIN" | n/a | y | yes | FDA label substance_name: "SIMVASTATIN" |  |
| CHEMBL1069 | name "VALSARTAN" | n/a | y | yes | FDA label substance_name: "VALSARTAN" |  |
| CHEMBL1078178 | name "MOMELOTINIB" | n/a | y | yes | EMA INN/active substance: "momelotinib" |  |
| CHEMBL1078685 | name "TOPIROXOSTAT" | n/a | y | yes | PMDA: "Topiroxostat (JAN)" | Japan-only register name (PMDA). |
| CHEMBL1094 | name "FELBAMATE" | n/a | y | yes | FDA label substance_name: "FELBAMATE" |  |
| CHEMBL1095097 | name "EPLERENONE" | n/a | y | yes | FDA label substance_name: "EPLERENONE" |  |
| CHEMBL1095777 | name "INDACATEROL" | n/a | y | yes | EMA INN/active substance: "indacaterol" |  |
| CHEMBL112 | name "ACETAMINOPHEN" | n/a | y | yes | FDA label substance_name: "ACETAMINOPHEN" | EU INN: paracetamol (US name used) |
| CHEMBL113 | name "CAFFEINE" | n/a | y | yes | FDA label substance_name: "CAFFEINE" |  |
| CHEMBL1148 | name "TORSEMIDE" | n/a | y | yes | FDA label substance_name: "TORSEMIDE" |  |
| CHEMBL117785 | name "TETRABENAZINE" | n/a | y | yes | FDA label substance_name: "TETRABENAZINE" |  |
| CHEMBL118 | name "CELECOXIB" | n/a | y | yes | FDA label substance_name: "CELECOXIB" |  |
| CHEMBL1187833 | name "UMECLIDINIUM" | n/a | y | yes | EMA INN/active substance: "umeclidinium" |  |
| CHEMBL1200500 | name "BECLOMETHASONE DIPROPIONATE" | n/a | y | yes | FDA label substance_name: "BECLOMETHASONE DIPROPIONATE" |  |
| CHEMBL1200574 | name "SODIUM CHLORIDE" | n/a | y | yes | FDA label substance_name: "SODIUM CHLORIDE" |  |
| CHEMBL1200662 | name "HEMIN" | n/a | y | yes | FDA label substance_name: "HEMIN" |  |
| CHEMBL1200689 | name "NITRIC OXIDE" | n/a | y | yes | FDA label substance_name: "NITRIC OXIDE" |  |
| CHEMBL1200692 | name "OLMESARTAN MEDOXOMIL" | n/a | y | yes | FDA label substance_name: "OLMESARTAN MEDOXOMIL" |  |
| CHEMBL1200711 | name "OMEGA-3-ACID ETHYL ESTERS" | n/a | y | yes | FDA label substance_name: "OMEGA-3-ACID ETHYL ESTERS" |  |
| CHEMBL1200929 | name "ZINC SULFATE" | n/a | y | yes | FDA label substance_name: "ZINC SULFATE" |  |
| CHEMBL1200969 | name "DUTASTERIDE" | n/a | y | yes | FDA label substance_name: "DUTASTERIDE" |  |
| CHEMBL1201222 | name "LISDEXAMFETAMINE" | n/a | y | yes | FDA: "LISDEXAMFETAMINE DIMESYLATE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL1201287 | name "DEXBROMPHENIRAMINE" | n/a | y | yes | FDA: "DEXBROMPHENIRAMINE MALEATE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL1201302 | name "DEXAMETHASONE PHOSPHORIC ACID" | n/a | y | unclear | none found | Name is the acid form. FDA lists DEXAMETHASONE SODIUM PHOSPHATE (drugsfda); no register lists this exact name. Only the salt child has a regulator name. |
| CHEMBL1201320 | name "ESOMEPRAZOLE" | n/a | y | yes | FDA label substance_name: "ESOMEPRAZOLE" |  |
| CHEMBL1201335 | name "GLYCOPYRRONIUM" | n/a | y | yes | EMA INN/active substance: "glycopyrronium" |  |
| CHEMBL1201506 | name "GEMTUZUMAB OZOGAMICIN" | n/a | y | yes | FDA label substance_name: "GEMTUZUMAB OZOGAMICIN" |  |
| CHEMBL1201580 | name "ADALIMUMAB" | n/a | y | yes | FDA label substance_name: "ADALIMUMAB" |  |
| CHEMBL1201583 | name "BEVACIZUMAB" | n/a | y | yes | FDA label substance_name: "BEVACIZUMAB" |  |
| CHEMBL1201610 | name "CORTICOTROPIN" | n/a | y | yes | FDA label substance_name: "CORTICOTROPIN" |  |
| CHEMBL1201625 | name "CHOLESTYRAMINE" | n/a | y | yes | FDA label substance_name: "CHOLESTYRAMINE" |  |
| CHEMBL1201632 | name "IMIGLUCERASE" | n/a | y | yes | FDA label substance_name: "IMIGLUCERASE" |  |
| CHEMBL1201670 | name "SARGRAMOSTIM" | n/a | y | yes | FDA label substance_name: "SARGRAMOSTIM" |  |
| CHEMBL1201716 | name "MECASERMIN" | n/a | y | yes | FDA label substance_name: "MECASERMIN" |  |
| CHEMBL1201828 | name "ECULIZUMAB" | n/a | y | yes | FDA label substance_name: "ECULIZUMAB" |  |
| CHEMBL1229 | name "OSELTAMIVIR" | n/a | y | yes | EMA INN/active substance: "oseltamivir" |  |
| CHEMBL1237 | name "LISINOPRIL ANHYDROUS" | n/a | y | yes | DailyMed SPL (Zestril) active moiety: "LISINOPRIL ANHYDROUS" |  |
| CHEMBL1282 | name "IMIQUIMOD" | n/a | y | yes | FDA label substance_name: "IMIQUIMOD" |  |
| CHEMBL1294 | name "QUINIDINE" | n/a | y | yes | EMA INN/active substance: "quinidine" |  |
| CHEMBL131 | name "PREDNISOLONE" | n/a | y | yes | FDA label substance_name: "PREDNISOLONE" |  |
| CHEMBL1324 | name "TOLCAPONE" | n/a | y | yes | FDA label substance_name: "TOLCAPONE" |  |
| CHEMBL1364 | name "PYRIDOXINE" | n/a | y | yes | FDA label substance_name: "PYRIDOXINE" |  |
| CHEMBL1370 | name "BUDESONIDE" | n/a | y | yes | FDA label substance_name: "BUDESONIDE" |  |
| CHEMBL1393 | name "SPIRONOLACTONE" | n/a | y | yes | FDA label substance_name: "SPIRONOLACTONE" |  |
| CHEMBL1397 | name "POSACONAZOLE" | n/a | y | yes | FDA label substance_name: "POSACONAZOLE" |  |
| CHEMBL1420 | name "PRALIDOXIME" | n/a | y | yes | FDA: "PRALIDOXIME CHLORIDE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL1429 | name "DESMOPRESSIN" | n/a | y | yes | FDA: "DESMOPRESSIN ACETATE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL1430 | name "PENICILLAMINE" | n/a | y | yes | FDA label substance_name: "PENICILLAMINE" |  |
| CHEMBL1433 | name "DOXYCYCLINE ANHYDROUS" | n/a | y | yes | FDA label substance_name: "DOXYCYCLINE ANHYDROUS" |  |
| CHEMBL1447 | name "LINCOMYCIN" | n/a | y | yes | FDA label substance_name: "LINCOMYCIN" |  |
| CHEMBL1466 | name "DICUMAROL" | n/a | y | yes | FDA drugsfda active ingredient: "DICUMAROL" |  |
| CHEMBL1469 | name "PHENYLBUTANOIC ACID" | n/a | y | unclear | none found | Name is the acid form. FDA label moiety is PHENYLBUTYRIC ACID (spelt differently); FDA sells SODIUM PHENYLBUTYRATE and GLYCEROL PHENYLBUTYRATE. No register lists this exact name. |
| CHEMBL1473 | name "FLUTICASONE PROPIONATE" | n/a | y | yes | FDA label substance_name: "FLUTICASONE PROPIONATE" |  |
| CHEMBL1491 | name "AMLODIPINE" | n/a | y | yes | FDA label substance_name: "AMLODIPINE" |  |
| CHEMBL1503 | name "OMEPRAZOLE" | n/a | y | yes | FDA label substance_name: "OMEPRAZOLE" |  |
| CHEMBL1512 | name "FLUNISOLIDE" | n/a | y | yes | FDA label substance_name: "FLUNISOLIDE" |  |
| CHEMBL1515 | name "METHIMAZOLE" | n/a | y | yes | FDA label substance_name: "METHIMAZOLE" |  |
| CHEMBL1518 | name "PROPYLTHIOURACIL" | n/a | y | yes | FDA label substance_name: "PROPYLTHIOURACIL" |  |
| CHEMBL1534 | name "RIBOFLAVIN" | n/a | y | yes | FDA label substance_name: "RIBOFLAVIN" |  |
| CHEMBL1535 | name "HYDROXYCHLOROQUINE" | n/a | y | yes | FDA: "HYDROXYCHLOROQUINE SULFATE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL1542 | name "AZATHIOPRINE" | n/a | y | yes | FDA label substance_name: "AZATHIOPRINE" |  |
| CHEMBL1547 | name "THIAMINE ION" | n/a | y | yes | DailyMed SPL (thiamine injection) active moiety: "THIAMINE ION" |  |
| CHEMBL1551 | name "URSODIOL" | n/a | y | yes | FDA label substance_name: "URSODIOL" |  |
| CHEMBL1580 | name "PENTOSTATIN" | n/a | y | yes | FDA label substance_name: "PENTOSTATIN" |  |
| CHEMBL1586 | name "BECLOMETHASONE" | n/a | y | yes | FDA: "BECLOMETHASONE DIPROPIONATE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL1590 | name "PSEUDOEPHEDRINE" | n/a | y | yes | EMA INN/active substance: "pseudoephedrine" |  |
| CHEMBL1594 | name "PANTOTHENIC ACID" | n/a | y | yes | FDA label substance_name: "PANTOTHENIC ACID" |  |
| CHEMBL1619 | name "CLADRIBINE" | n/a | y | yes | FDA label substance_name: "CLADRIBINE" |  |
| CHEMBL1622 | name "FOLIC ACID" | n/a | y | yes | FDA label substance_name: "FOLIC ACID" |  |
| CHEMBL1643 | name "RIBAVIRIN" | n/a | y | yes | FDA label substance_name: "RIBAVIRIN" |  |
| CHEMBL1650443 | name "TRELAGLIPTIN" | n/a | y | yes | PMDA: "Trelagliptin Succinate (JAN)" | Japan-only register name (PMDA). |
| CHEMBL1676 | name "FLUTICASONE FUROATE" | n/a | y | yes | FDA label substance_name: "FLUTICASONE FUROATE" |  |
| CHEMBL1742986 | name "ATACICEPT" | n/a | y | yes | FDA label substance_name: "ATACICEPT" |  |
| CHEMBL1742996 | name "BRODALUMAB" | n/a | y | yes | FDA label substance_name: "BRODALUMAB" |  |
| CHEMBL1743007 | name "DARATUMUMAB" | n/a | y | yes | FDA label substance_name: "DARATUMUMAB" |  |
| CHEMBL1743034 | name "IXEKIZUMAB" | n/a | y | yes | FDA label substance_name: "IXEKIZUMAB" |  |
| CHEMBL1743048 | name "OBINUTUZUMAB" | n/a | y | yes | FDA label substance_name: "OBINUTUZUMAB" |  |
| CHEMBL1743062 | name "RAMUCIRUMAB" | n/a | y | yes | FDA label substance_name: "RAMUCIRUMAB" |  |
| CHEMBL1743068 | name "SECUKINUMAB" | n/a | y | yes | FDA drugsfda active ingredient: "SECUKINUMAB" |  |
| CHEMBL1755 | name "CONIVAPTAN" | n/a | y | yes | FDA: "CONIVAPTAN HYDROCHLORIDE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL1770248 | name "ERTUGLIFLOZIN" | n/a | y | yes | FDA drugsfda active ingredient: "ERTUGLIFLOZIN" |  |
| CHEMBL1800159 | name "RELUGOLIX" | n/a | y | yes | FDA label substance_name: "RELUGOLIX" |  |
| CHEMBL18442 | name "PLERIXAFOR" | n/a | y | yes | FDA label substance_name: "PLERIXAFOR" |  |
| CHEMBL1873475 | name "IBRUTINIB" | n/a | y | yes | FDA label substance_name: "IBRUTINIB" |  |
| CHEMBL1900528 | name "TIOTROPIUM" | n/a | y | yes | FDA: "TIOTROPIUM BROMIDE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL1908841 | name "LEVOLEUCOVORIN" | n/a | y | yes | FDA drugsfda active ingredient: "LEVOLEUCOVORIN" |  |
| CHEMBL1929396 | name "ANAGLIPTIN" | n/a | y | yes | FDA GSRS substance name: "ANAGLIPTIN" | In FDA's substance register; not in FDA label/EMA lists. |
| CHEMBL196 | name "ASCORBIC ACID" | n/a | y | yes | FDA label substance_name: "ASCORBIC ACID" |  |
| CHEMBL2018096 | name "IPRAGLIFLOZIN" | n/a | y | yes | PMDA: "Ipragliflozin L-Proline (JAN)" | Japan-only register name (PMDA). |
| CHEMBL2035187 | name "PACRITINIB" | n/a | y | yes | FDA label substance_name: "PACRITINIB" |  |
| CHEMBL2048484 | name "CANAGLIFLOZIN ANHYDROUS" | n/a | y | yes | DailyMed SPL (Invokana) active moiety: "CANAGLIFLOZIN ANHYDROUS" |  |
| CHEMBL2079130 | name "VONOPRAZAN" | n/a | y | yes | FDA: "VONOPRAZAN FUMARATE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL2103837 | name "TAFAMIDIS" | n/a | y | yes | FDA label substance_name: "TAFAMIDIS" |  |
| CHEMBL2103877 | name "EFINACONAZOLE" | n/a | y | yes | FDA label substance_name: "EFINACONAZOLE" |  |
| CHEMBL2103883 | name "AVATROMBOPAG" | n/a | y | yes | EMA INN/active substance: "avatrombopag" |  |
| CHEMBL2105759 | name "BARICITINIB" | n/a | y | yes | FDA label substance_name: "BARICITINIB" |  |
| CHEMBL2107834 | name "RIOCIGUAT" | n/a | y | yes | FDA label substance_name: "RIOCIGUAT" |  |
| CHEMBL2108175 | name "HUMAN COAGULATION FACTOR VIII" | n/a | y | yes | EMA INN/active substance: "human coagulation factor viii" |  |
| CHEMBL2108334 | name "EPTACOG ALFA (ACTIVATED)" | n/a | y | yes | EMA INN/active substance: "eptacog alfa (activated)" |  |
| CHEMBL2108396 | name "DEFIBROTIDE" | n/a | y | yes | EMA INN/active substance: "defibrotide" |  |
| CHEMBL2108675 | name "DUPILUMAB" | n/a | y | yes | FDA label substance_name: "DUPILUMAB" |  |
| CHEMBL2108724 | name "SEMAGLUTIDE" | n/a | y | yes | FDA label substance_name: "SEMAGLUTIDE" |  |
| CHEMBL2108730 | name "SARILUMAB" | n/a | y | yes | FDA label substance_name: "SARILUMAB" |  |
| CHEMBL2108738 | name "NIVOLUMAB" | n/a | y | yes | FDA label substance_name: "NIVOLUMAB" |  |
| CHEMBL2109540 | name "ALIROCUMAB" | n/a | y | yes | FDA label substance_name: "ALIROCUMAB" |  |
| CHEMBL2110563 | name "CYANOCOBALAMIN" | n/a | y | yes | FDA label substance_name: "CYANOCOBALAMIN" |  |
| CHEMBL2110731 | name "TOFOGLIFLOZIN ANHYDROUS" | n/a | y | yes | FDA GSRS substance name: "TOFOGLIFLOZIN ANHYDROUS" | In FDA's substance register; not in FDA label/EMA lists. |
| CHEMBL2141296 | name "IXAZOMIB" | n/a | y | yes | EMA INN/active substance: "ixazomib" |  |
| CHEMBL215303 | name "GARENOXACIN" | n/a | y | yes | EMA: "garenoxacin mesylate" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL230158 | name "SELADELPAR" | n/a | y | yes | FDA: "SELADELPAR LYSINE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL2336071 | name "SIPONIMOD" | n/a | y | yes | FDA label substance_name: "SIPONIMOD" |  |
| CHEMBL2359370 | name "MECOBALAMIN" | n/a | y | yes | PMDA: "Mecobalamin (JAN)" | Japan-only register name (PMDA). |
| CHEMBL2364639 | name "VALBENAZINE" | n/a | y | yes | FDA drugsfda active ingredient: "VALBENAZINE" |  |
| CHEMBL2364648 | name "GUSELKUMAB" | n/a | y | yes | FDA label substance_name: "GUSELKUMAB" |  |
| CHEMBL24 | name "ATENOLOL" | n/a | y | yes | FDA label substance_name: "ATENOLOL" |  |
| CHEMBL247951 | name "PEMAFIBRATE" | n/a | y | yes | PMDA: "Pemafibrate (JAN)" | Japan-only register name (PMDA). |
| CHEMBL25 | name "ASPIRIN" | n/a | y | yes | FDA label substance_name: "ASPIRIN" | EU INN: acetylsalicylic acid (US name used) |
| CHEMBL256087 | name "MENTHOL" | n/a | y | yes | FDA label substance_name: "MENTHOL" |  |
| CHEMBL27 | name "PROPRANOLOL" | n/a | y | yes | EMA INN/active substance: "propranolol" |  |
| CHEMBL278020 | name "NEOSTIGMINE" | n/a | y | yes | FDA: "NEOSTIGMINE METHYLSULFATE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL3039540 | name "ADUCANUMAB" | n/a | y | yes | EMA INN/active substance: "aducanumab" |  |
| CHEMBL3137308 | name "PEFICITINIB" | n/a | y | yes | PMDA: "Peficitinib Hydrobromide (JAN)" | Japan-only register name (PMDA). |
| CHEMBL315985 | name "ESLICARBAZEPINE" | n/a | y | yes | FDA: "ESLICARBAZEPINE ACETATE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL3184512 | name "CLINDAMYCIN PHOSPHATE" | n/a | y | yes | FDA label substance_name: "CLINDAMYCIN PHOSPHATE" |  |
| CHEMBL3261331 | name "RESMETIROM" | n/a | y | yes | FDA label substance_name: "RESMETIROM" |  |
| CHEMBL3304485 | name "TENAPANOR" | n/a | y | yes | FDA: "TENAPANOR HYDROCHLORIDE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL3349607 | name "PASIREOTIDE" | n/a | y | yes | FDA label substance_name: "PASIREOTIDE" |  |
| CHEMBL344159 | name "TOLVAPTAN" | n/a | y | yes | FDA label substance_name: "TOLVAPTAN" |  |
| CHEMBL354077 | name "AMIFAMPRIDINE" | n/a | y | yes | FDA drugsfda active ingredient: "AMIFAMPRIDINE" |  |
| CHEMBL3545313 | name "BEMPEDOIC ACID" | n/a | y | yes | FDA label substance_name: "BEMPEDOIC ACID" |  |
| CHEMBL3545432 | name "IXAZOMIB CITRATE" | n/a | y | yes | FDA label substance_name: "IXAZOMIB CITRATE" |  |
| CHEMBL3707226 | name "DEFIBROTIDE SODIUM" | n/a | y | yes | FDA label substance_name: "DEFIBROTIDE SODIUM" |  |
| CHEMBL3707395 | name "ELAFIBRANOR" | n/a | y | yes | FDA label substance_name: "ELAFIBRANOR" |  |
| CHEMBL384467 | name "DEXAMETHASONE" | n/a | y | yes | FDA label substance_name: "DEXAMETHASONE" |  |
| CHEMBL389621 | name "HYDROCORTISONE" | n/a | y | yes | FDA label substance_name: "HYDROCORTISONE" |  |
| CHEMBL398435 | name "TICAGRELOR" | n/a | y | yes | FDA label substance_name: "TICAGRELOR" |  |
| CHEMBL3988900 | name "ZINC OXIDE" | n/a | y | yes | FDA label substance_name: "ZINC OXIDE" |  |
| CHEMBL3989986 | name "RAVULIZUMAB" | n/a | y | yes | FDA label substance_name: "RAVULIZUMAB" |  |
| CHEMBL3989987 | name "PATISIRAN" | n/a | y | yes | EMA INN/active substance: "patisiran" |  |
| CHEMBL3990029 | name "RISANKIZUMAB" | n/a | y | yes | FDA label substance_name: "RISANKIZUMAB" |  |
| CHEMBL4 | name "OFLOXACIN" | n/a | y | yes | FDA label substance_name: "OFLOXACIN" |  |
| CHEMBL406 | name "INDAPAMIDE" | n/a | y | yes | FDA label substance_name: "INDAPAMIDE" |  |
| CHEMBL4084119 | name "LIRAGLUTIDE" | n/a | y | yes | FDA label substance_name: "LIRAGLUTIDE" |  |
| CHEMBL413 | name "SIROLIMUS" | n/a | y | yes | FDA label substance_name: "SIROLIMUS" |  |
| CHEMBL41355 | name "EZOGABINE" | n/a | y | yes | FDA drugsfda active ingredient: "EZOGABINE" | EU INN: retigabine (US name used) |
| CHEMBL4204794 | name "AVAPRITINIB" | n/a | y | yes | FDA label substance_name: "AVAPRITINIB" |  |
| CHEMBL4297536 | name "PATISIRAN SODIUM" | n/a | y | yes | FDA label substance_name: "PATISIRAN SODIUM" |  |
| CHEMBL4297551 | name "EFGARTIGIMOD ALFA" | n/a | y | yes | FDA drugsfda active ingredient: "EFGARTIGIMOD ALFA" |  |
| CHEMBL4297573 | name "TAGRAXOFUSP" | n/a | y | yes | FDA label substance_name: "TAGRAXOFUSP" |  |
| CHEMBL4297579 | name "VALOCTOCOGENE ROXAPARVOVEC" | n/a | y | yes | EMA INN/active substance: "valoctocogene roxaparvovec" |  |
| CHEMBL4297592 | name "AMENAMEVIR" | n/a | y | yes | PMDA: "Amenamevir (JAN)" | Japan-only register name (PMDA). |
| CHEMBL4297621 | name "EVOCALCET" | n/a | y | yes | PMDA: "Evocalcet (JAN)" | Japan-only register name (PMDA). |
| CHEMBL4297658 | name "IPRAGLIFLOZIN L-PROLINE" | n/a | y | yes | FDA GSRS substance name: "IPRAGLIFLOZIN L-PROLINE" | In FDA's substance register; not in FDA label/EMA lists. |
| CHEMBL4297700 | name "BIMEKIZUMAB" | n/a | y | yes | FDA label substance_name: "BIMEKIZUMAB" |  |
| CHEMBL4297723 | name "CEMIPLIMAB" | n/a | y | yes | FDA label substance_name: "CEMIPLIMAB" |  |
| CHEMBL4297754 | name "FITUSIRAN" | n/a | y | yes | FDA label substance_name: "FITUSIRAN" |  |
| CHEMBL4297760 | name "GIVOSIRAN" | n/a | y | yes | EMA INN/active substance: "givosiran" |  |
| CHEMBL4297953 | name "ANTI-INHIBITOR COAGULANT COMPLEX" | n/a | y | yes | FDA label generic_name (FEIBA): "ANTI-INHIBITOR COAGULANT COMPLEX" |  |
| CHEMBL4298005 | name "MITIGLINIDE CALCIUM DIHYDRATE" | n/a | y | yes | FDA GSRS substance name: "MITIGLINIDE CALCIUM DIHYDRATE" | In FDA's substance register; not in FDA label/EMA lists. |
| CHEMBL4298088 | name "CETUXIMAB SAROTALOCAN" | n/a | y | yes | PMDA: "Cetuximab Sarotalocan Sodium (Genetical Recombination) (JAN)" | Japan-only register name (PMDA). FDA CETUXIMAB is a different medicine (Erbitux). |
| CHEMBL4298207 | name "ZILUCOPLAN" | n/a | y | yes | EMA INN/active substance: "zilucoplan" |  |
| CHEMBL4298211 | name "PEGCETACOPLAN" | n/a | y | yes | FDA label substance_name: "PEGCETACOPLAN" |  |
| CHEMBL4303525 | name "OMAVELOXOLONE" | n/a | y | yes | FDA label substance_name: "OMAVELOXOLONE" |  |
| CHEMBL435 | name "HYDROCHLOROTHIAZIDE" | n/a | y | yes | FDA label substance_name: "HYDROCHLOROTHIAZIDE" |  |
| CHEMBL450449 | name "TRABECTEDIN" | n/a | y | yes | FDA label substance_name: "TRABECTEDIN" |  |
| CHEMBL454 | name "BUTALBITAL" | n/a | y | yes | FDA label substance_name: "BUTALBITAL" |  |
| CHEMBL4594265 | name "GIVOSIRAN SODIUM" | n/a | y | yes | FDA label substance_name: "GIVOSIRAN SODIUM" |  |
| CHEMBL4594326 | name "APITEGROMAB" | n/a | y | yes | FDA label substance_name: "APITEGROMAB" |  |
| CHEMBL4594334 | name "EPLONTERSEN" | n/a | y | yes | FDA label substance_name: "EPLONTERSEN" |  |
| CHEMBL4594335 | name "EPLONTERSEN SODIUM" | n/a | y | yes | FDA drugsfda active ingredient: "EPLONTERSEN SODIUM" |  |
| CHEMBL4594448 | name "IPTACOPAN" | n/a | y | yes | EMA INN/active substance: "iptacopan" |  |
| CHEMBL4594511 | name "VUTRISIRAN" | n/a | y | yes | EMA INN/active substance: "vutrisiran" |  |
| CHEMBL4594565 | name "PABINAFUSP ALFA" | n/a | y | yes | PMDA: "Pabinafusp Alfa (Genetical Recombination) (JAN)" | Japan-only register name (PMDA). |
| CHEMBL4594614 | name "SIBEPRENLIMAB" | n/a | y | yes | FDA label substance_name: "SIBEPRENLIMAB" |  |
| CHEMBL4597193 | name "VALEMETOSTAT" | n/a | y | yes | PMDA: "Valemetostat Tosilate (JAN)" | Japan-only register name (PMDA). |
| CHEMBL4650241 | name "DELANDISTROGENE MOXEPARVOVEC" | n/a | y | yes | EMA INN/active substance: "delandistrogene moxeparvovec" |  |
| CHEMBL467 | name "HYDROXYUREA" | n/a | y | yes | FDA label substance_name: "HYDROXYUREA" | EU INN: hydroxycarbamide (US name used) |
| CHEMBL471498 | name "MITIGLINIDE" | n/a | y | yes | FDA GSRS substance name: "MITIGLINIDE" | In FDA's substance register; not in FDA label/EMA lists. |
| CHEMBL477772 | name "PAZOPANIB" | n/a | y | yes | FDA label substance_name: "PAZOPANIB" |  |
| CHEMBL485 | name "CODEINE" | n/a | y | yes | FDA: "CODEINE PHOSPHATE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL487253 | name "BENDAMUSTINE" | n/a | y | yes | FDA: "BENDAMUSTINE HYDROCHLORIDE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL49 | name "BUSPIRONE" | n/a | y | yes | FDA label substance_name: "BUSPIRONE" |  |
| CHEMBL490 | name "PAROXETINE" | n/a | y | yes | FDA: "PAROXETINE HYDROCHLORIDE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL501122 | name "CEFTAROLINE FOSAMIL" | n/a | y | yes | FDA label substance_name: "CEFTAROLINE FOSAMIL" |  |
| CHEMBL5095303 | name "VUTRISIRAN SODIUM" | n/a | y | yes | FDA label substance_name: "VUTRISIRAN SODIUM" |  |
| CHEMBL515 | name "CHLORAMBUCIL" | n/a | y | yes | FDA label substance_name: "CHLORAMBUCIL" |  |
| CHEMBL521 | name "IBUPROFEN" | n/a | y | yes | FDA label substance_name: "IBUPROFEN" |  |
| CHEMBL521606 | name "NADOLOL" | n/a | y | yes | FDA label substance_name: "NADOLOL" |  |
| CHEMBL529 | name "AZITHROMYCIN" | n/a | y | yes | FDA drugsfda active ingredient: "AZITHROMYCIN" |  |
| CHEMBL5314348 | name "BIVALIRUDIN" | n/a | y | yes | FDA label substance_name: "BIVALIRUDIN" |  |
| CHEMBL5315048 | name "ZILUCOPLAN SODIUM" | n/a | y | yes | FDA drugsfda active ingredient: "ZILUCOPLAN SODIUM" |  |
| CHEMBL5315075 | name "SUSOCTOCOG ALFA" | n/a | y | yes | EMA INN/active substance: "susoctocog alfa" |  |
| CHEMBL5315078 | name "EPTACOG BETA (ACTIVATED)" | n/a | y | yes | EMA INN/active substance: "eptacog beta (activated)" |  |
| CHEMBL53463 | name "DOXORUBICIN" | n/a | y | yes | EMA INN/active substance: "doxorubicin" |  |
| CHEMBL539423 | name "SPARSENTAN" | n/a | y | yes | FDA label substance_name: "SPARSENTAN" |  |
| CHEMBL539697 | name "DABIGATRAN ETEXILATE" | n/a | y | yes | EMA INN/active substance: "dabigatran etexilate" |  |
| CHEMBL556 | name "DEFEROXAMINE" | n/a | y | yes | FDA: "DEFEROXAMINE MESYLATE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL562 | name "GRISEOFULVIN" | n/a | y | yes | FDA label substance_name: "GRISEOFULVIN" |  |
| CHEMBL573 | name "NIACIN" | n/a | y | yes | FDA label substance_name: "NIACIN" | EU name: nicotinic acid (US name used) |
| CHEMBL582 | name "ISOPROPYL ALCOHOL" | n/a | y | yes | FDA label substance_name: "ISOPROPYL ALCOHOL" |  |
| CHEMBL585 | name "TRIAMTERENE" | n/a | y | yes | FDA label substance_name: "TRIAMTERENE" |  |
| CHEMBL596 | name "FENTANYL" | n/a | y | yes | FDA label substance_name: "FENTANYL" |  |
| CHEMBL606 | name "MISOPROSTOL" | n/a | y | yes | FDA label substance_name: "MISOPROSTOL" |  |
| CHEMBL609 | name "TRIENTINE" | n/a | y | yes | EMA INN/active substance: "trientine" |  |
| CHEMBL612 | name "DEXTROAMPHETAMINE" | n/a | y | yes | FDA label substance_name: "DEXTROAMPHETAMINE" |  |
| CHEMBL622 | name "ETODOLAC" | n/a | y | yes | FDA label substance_name: "ETODOLAC" |  |
| CHEMBL635 | name "PREDNISONE" | n/a | y | yes | FDA label substance_name: "PREDNISONE" |  |
| CHEMBL637 | name "VENLAFAXINE" | n/a | y | yes | FDA: "VENLAFAXINE HYDROCHLORIDE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL641 | name "ATOMOXETINE" | n/a | y | yes | FDA: "ATOMOXETINE HYDROCHLORIDE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL643 | name "PROMETHAZINE" | n/a | y | yes | FDA: "PROMETHAZINE HYDROCHLORIDE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL654 | name "MIRTAZAPINE" | n/a | y | yes | FDA label substance_name: "MIRTAZAPINE" |  |
| CHEMBL657 | name "DIPHENHYDRAMINE" | n/a | y | yes | FDA label substance_name: "DIPHENHYDRAMINE" |  |
| CHEMBL672 | name "FENOFIBRATE" | n/a | y | yes | FDA label substance_name: "FENOFIBRATE" |  |
| CHEMBL689 | name "MANNITOL" | n/a | y | yes | FDA label substance_name: "MANNITOL" |  |
| CHEMBL707 | name "DOXAZOSIN" | n/a | y | yes | FDA: "DOXAZOSIN MESYLATE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL708 | name "ZIPRASIDONE" | n/a | y | yes | FDA label substance_name: "ZIPRASIDONE" |  |
| CHEMBL750 | name "ZONISAMIDE" | n/a | y | yes | FDA label substance_name: "ZONISAMIDE" |  |
| CHEMBL782 | name "TOLBUTAMIDE" | n/a | y | yes | FDA drugsfda active ingredient: "TOLBUTAMIDE" |  |
| CHEMBL796 | name "METHYLPHENIDATE" | n/a | y | yes | FDA label substance_name: "METHYLPHENIDATE" |  |
| CHEMBL8 | name "CIPROFLOXACIN" | n/a | y | yes | FDA label substance_name: "CIPROFLOXACIN" |  |
| CHEMBL817 | name "TOLAZAMIDE" | n/a | y | yes | FDA drugsfda active ingredient: "TOLAZAMIDE" |  |
| CHEMBL821 | name "GUANIDINE" | n/a | y | yes | FDA: "GUANIDINE HYDROCHLORIDE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL842 | name "CHLOROTHIAZIDE" | n/a | y | yes | FDA label substance_name: "CHLOROTHIAZIDE" |  |
| CHEMBL844 | name "BRIMONIDINE" | n/a | y | yes | EMA INN/active substance: "brimonidine" |  |
| CHEMBL856 | name "PRIMIDONE" | n/a | y | yes | FDA label substance_name: "PRIMIDONE" |  |
| CHEMBL857 | name "BIOTIN" | n/a | y | yes | FDA label substance_name: "BIOTIN" |  |
| CHEMBL862 | name "GUANFACINE" | n/a | y | yes | FDA label substance_name: "GUANFACINE" |  |
| CHEMBL878 | name "METOLAZONE" | n/a | y | yes | FDA label substance_name: "METOLAZONE" |  |
| CHEMBL87992 | name "ESLICARBAZEPINE ACETATE" | n/a | y | yes | FDA label substance_name: "ESLICARBAZEPINE ACETATE" |  |
| CHEMBL902 | name "FAMOTIDINE" | n/a | y | yes | FDA label substance_name: "FAMOTIDINE" |  |
| CHEMBL90593 | name "PRASTERONE" | n/a | y | yes | FDA label substance_name: "PRASTERONE" |  |
| CHEMBL9194 | name "ATRASENTAN" | n/a | y | yes | FDA: "ATRASENTAN HYDROCHLORIDE" | Regulator lists the salt; the recorded name is its base. |
| CHEMBL925 | name "TYROSINE" | n/a | y | yes | FDA label substance_name: "TYROSINE" |  |
| CHEMBL941 | name "IMATINIB" | n/a | y | yes | EMA INN/active substance: "imatinib" |  |
| CHEMBL981 | name "FENOFIBRIC ACID" | n/a | y | yes | FDA label substance_name: "FENOFIBRIC ACID" |  |

### 2b. Diseases

| Id | What is recorded | Opens | Right item | Supports | Words found | Notes |
|---|---|---|---|---|---|---|
| EFO_0003913 | name "angina pectoris" | n/a | y | yes | OLS label: "angina pectoris" |  |
| EFO_0009104 | name "hyperuricemia" | n/a | y | yes | OLS label: "hyperuricemia" |  |
| EFO_0022954 | name "chronic thromboembolic pulmonary hypertension" | n/a | y | yes | OLS label: "chronic thromboembolic pulmonary hypertension" |  |
| EFO_0700065 | name "hereditary ATTR amyloidosis" | n/a | y | yes | OLS label: "hereditary ATTR amyloidosis" |  |
| EFO_0803536 | name "multiple sclerosis symptom measurement" | n/a | y | yes | OLS label: "multiple sclerosis symptom measurement" | Name is a measurement term, not the disease. It is the id Open Targets gives for multiple sclerosis (its own search shows it first). |
| EFO_1000642 | name "hemochromatosis" | n/a | y | yes | OLS label: "hemochromatosis" |  |
| HP_0003124 | name "Hypercholesterolemia" | n/a | y | yes | OLS label: "Hypercholesterolemia" |  |
| HP_0012721 | name "Venous malformation" | n/a | y | yes | OLS label: "Venous malformation" |  |
| MONDO_0000328 | name "hyperphosphatemia" | n/a | y | yes | OLS label: "hyperphosphatemia" |  |
| MONDO_0000450 | name "secondary progressive multiple sclerosis" | n/a | y | yes | OLS label: "secondary progressive multiple sclerosis" |  |
| MONDO_0001039 | name "tonsillitis" | n/a | y | yes | OLS label: "tonsillitis" |  |
| MONDO_0001056 | name "gastric cancer" | n/a | y | yes | OLS label: "gastric cancer" |  |
| MONDO_0001115 | name "familial polycythemia" | n/a | y | yes | OLS label: "familial polycythemia" |  |
| MONDO_0001126 | name "gastric ulcer" | n/a | y | yes | OLS label: "gastric ulcer" |  |
| MONDO_0001336 | name "familial hyperlipidemia" | n/a | y | yes | OLS label: "familial hyperlipidemia" |  |
| MONDO_0001475 | name "neutropenia" | n/a | y | yes | OLS label: "neutropenia" |  |
| MONDO_0001516 | name "spinal muscular atrophy" | n/a | y | yes | OLS label: "spinal muscular atrophy" |  |
| MONDO_0001628 | name "tinea unguium" | n/a | y | yes | OLS label: "tinea unguium" |  |
| MONDO_0002013 | name "lymphangioma" | n/a | y | yes | OLS label: "lymphangioma" |  |
| MONDO_0002026 | name "candidiasis" | n/a | y | yes | OLS label: "candidiasis" |  |
| MONDO_0002050 | name "depressive disorder" | n/a | y | yes | OLS label: "depressive disorder" |  |
| MONDO_0002249 | name "thrombocytosis disease" | n/a | y | yes | OLS label: "thrombocytosis disease" |  |
| MONDO_0002280 | name "anemia" | n/a | y | yes | OLS label: "anemia" |  |
| MONDO_0002974 | name "cervical cancer" | n/a | y | yes | OLS label: "cervical cancer" |  |
| MONDO_0003233 | name "essential tremor" | n/a | y | yes | OLS label: "essential tremor" |  |
| MONDO_0003308 | name "pleural mesothelioma" | n/a | y | yes | OLS label: "pleural mesothelioma" |  |
| MONDO_0003937 | name "spondylitis" | n/a | y | yes | OLS label: "spondylitis" |  |
| MONDO_0004247 | name "peptic ulcer disease" | n/a | y | yes | OLS label: "peptic ulcer disease" |  |
| MONDO_0004967 | name "acute lymphoblastic leukemia" | n/a | y | yes | OLS label: "acute lymphoblastic leukemia" |  |
| MONDO_0004975 | name "Alzheimer disease" | n/a | y | yes | OLS label: "Alzheimer disease" |  |
| MONDO_0004976 | name "amyotrophic lateral sclerosis" | n/a | y | yes | OLS label: "amyotrophic lateral sclerosis" |  |
| MONDO_0004979 | name "asthma" | n/a | y | yes | OLS label: "asthma" |  |
| MONDO_0004980 | name "atopic eczema" | n/a | y | yes | OLS label: "atopic eczema" |  |
| MONDO_0005002 | name "chronic obstructive pulmonary disease" | n/a | y | yes | OLS label: "chronic obstructive pulmonary disease" |  |
| MONDO_0005029 | name "essential thrombocythemia" | n/a | y | yes | OLS label: "essential thrombocythemia" |  |
| MONDO_0005041 | name "glaucoma" | n/a | y | yes | OLS label: "glaucoma" |  |
| MONDO_0005044 | name "hypertensive disorder" | n/a | y | yes | OLS label: "hypertensive disorder" |  |
| MONDO_0005052 | name "irritable bowel syndrome" | n/a | y | yes | OLS label: "irritable bowel syndrome" |  |
| MONDO_0005068 | name "myocardial infarction" | n/a | y | yes | OLS label: "myocardial infarction" |  |
| MONDO_0005081 | name "preeclampsia" | n/a | y | yes | OLS label: "preeclampsia" |  |
| MONDO_0005083 | name "psoriasis" | n/a | y | yes | OLS label: "psoriasis" |  |
| MONDO_0005101 | name "ulcerative colitis" | n/a | y | yes | OLS label: "ulcerative colitis" |  |
| MONDO_0005105 | name "melanoma" | n/a | y | yes | OLS label: "melanoma" |  |
| MONDO_0005136 | name "malaria" | n/a | y | yes | OLS label: "malaria" |  |
| MONDO_0005146 | name "post-traumatic stress disorder" | n/a | y | yes | OLS label: "post-traumatic stress disorder" |  |
| MONDO_0005148 | name "type 2 diabetes mellitus" | n/a | y | yes | OLS label: "type 2 diabetes mellitus" |  |
| MONDO_0005155 | name "cirrhosis of liver" | n/a | y | yes | OLS label: "cirrhosis of liver" |  |
| MONDO_0005178 | name "osteoarthritis" | n/a | y | yes | OLS label: "osteoarthritis" |  |
| MONDO_0005180 | name "Parkinson disease" | n/a | y | yes | OLS label: "Parkinson disease" |  |
| MONDO_0005249 | name "pneumonia" | n/a | y | yes | OLS label: "pneumonia" |  |
| MONDO_0005252 | name "heart failure" | n/a | y | yes | OLS label: "heart failure" |  |
| MONDO_0005277 | name "migraine disorder" | n/a | y | yes | OLS label: "migraine disorder" |  |
| MONDO_0005279 | name "pulmonary embolism" | n/a | y | yes | OLS label: "pulmonary embolism" |  |
| MONDO_0005300 | name "chronic kidney disease" | n/a | y | yes | OLS label: "chronic kidney disease" |  |
| MONDO_0005311 | name "atherosclerosis" | n/a | y | yes | OLS label: "atherosclerosis" |  |
| MONDO_0005339 | name "androgenetic alopecia" | n/a | y | yes | OLS label: "androgenetic alopecia" |  |
| MONDO_0005342 | name "IgA glomerulonephritis" | n/a | y | yes | OLS label: "IgA glomerulonephritis" |  |
| MONDO_0005361 | name "eosinophilic esophagitis" | n/a | y | yes | OLS label: "eosinophilic esophagitis" |  |
| MONDO_0005364 | name "Graves disease" | n/a | y | yes | OLS label: "Graves disease" |  |
| MONDO_0005383 | name "panic disorder" | n/a | y | yes | OLS label: "panic disorder" |  |
| MONDO_0005388 | name "primary biliary cholangitis" | n/a | y | yes | OLS label: "primary biliary cholangitis" |  |
| MONDO_0005393 | name "gout" | n/a | y | yes | OLS label: "gout" |  |
| MONDO_0005412 | name "duodenal ulcer" | n/a | y | yes | OLS label: "duodenal ulcer" |  |
| MONDO_0005420 | name "hypothyroidism" | n/a | y | yes | OLS label: "hypothyroidism" |  |
| MONDO_0005441 | name "otitis media" | n/a | y | yes | OLS label: "otitis media" |  |
| MONDO_0005477 | name "ventricular tachycardia" | n/a | y | yes | OLS label: "ventricular tachycardia" |  |
| MONDO_0005556 | name "lupus nephritis" | n/a | y | yes | OLS label: "lupus nephritis" |  |
| MONDO_0005575 | name "colorectal cancer" | n/a | y | yes | OLS label: "colorectal cancer" |  |
| MONDO_0005609 | name "herpes zoster" | n/a | y | yes | OLS label: "herpes zoster" |  |
| MONDO_0005619 | name "typhoid fever" | n/a | y | yes | OLS label: "typhoid fever" |  |
| MONDO_0005627 | name "head and neck cancer" | n/a | y | yes | OLS label: "head and neck cancer" |  |
| MONDO_0005892 | name "otitis media with effusion" | n/a | y | yes | OLS label: "otitis media with effusion" |  |
| MONDO_0005906 | name "peritonsillar abscess" | n/a | y | yes | OLS label: "peritonsillar abscess" |  |
| MONDO_0005961 | name "sinusitis" | n/a | y | yes | OLS label: "sinusitis" |  |
| MONDO_0006559 | name "hidradenitis suppurativa" | n/a | y | yes | OLS label: "hidradenitis suppurativa" |  |
| MONDO_0006702 | name "chronic inflammatory demyelinating polyradiculoneuropathy" | n/a | y | yes | OLS label: "chronic inflammatory demyelinating polyradiculoneuropathy" |  |
| MONDO_0006805 | name "intermediate coronary syndrome" | n/a | y | yes | OLS label: "intermediate coronary syndrome" |  |
| MONDO_0006840 | name "lymphangiectasis" | n/a | y | yes | OLS label: "lymphangiectasis" |  |
| MONDO_0006964 | name "secondary hyperparathyroidism" | n/a | y | yes | OLS label: "secondary hyperparathyroidism" |  |
| MONDO_0007191 | name "Behcet disease" | n/a | y | yes | OLS label: "Behcet disease" |  |
| MONDO_0007203 | name "blue rubber bleb nevus" | n/a | y | yes | OLS label: "blue rubber bleb nevus" |  |
| MONDO_0007414 | name "Gorham-Stout disease" | n/a | y | yes | OLS label: "Gorham-Stout disease" |  |
| MONDO_0007739 | name "Huntington disease" | n/a | y | yes | OLS label: "Huntington disease" |  |
| MONDO_0007886 | name "uterine corpus leiomyoma" | n/a | y | yes | OLS label: "uterine corpus leiomyoma" |  |
| MONDO_0007915 | name "systemic lupus erythematosus" | n/a | y | yes | OLS label: "systemic lupus erythematosus" |  |
| MONDO_0007972 | name "Meniere disease" | n/a | y | yes | OLS label: "Meniere disease" |  |
| MONDO_0008114 | name "obsessive-compulsive disorder" | n/a | y | yes | OLS label: "obsessive-compulsive disorder" |  |
| MONDO_0008294 | name "acute intermittent porphyria" | n/a | y | yes | OLS label: "acute intermittent porphyria (autosomal dominant)" | Ontology now spells it "acute intermittent porphyria (autosomal dominant)"; Open Targets 26.09 and the file use the older label. |
| MONDO_0008383 | name "rheumatoid arthritis" | n/a | y | yes | OLS label: "rheumatoid arthritis" |  |
| MONDO_0008558 | name "autoimmune thrombocytopenic purpura" | n/a | y | yes | OLS label: "autoimmune thrombocytopenic purpura" |  |
| MONDO_0009061 | name "cystic fibrosis" | n/a | y | yes | OLS label: "cystic fibrosis" |  |
| MONDO_0009688 | name "myasthenia gravis" | n/a | y | yes | OLS label: "myasthenia gravis" |  |
| MONDO_0009891 | name "acquired polycythemia vera" | n/a | y | yes | OLS label: "acquired polycythemia vera" |  |
| MONDO_0010200 | name "Wilson disease" | n/a | y | yes | OLS label: "Wilson disease" |  |
| MONDO_0010602 | name "hemophilia A" | n/a | y | yes | OLS label: "hemophilia A" |  |
| MONDO_0010674 | name "mucopolysaccharidosis type 2" | n/a | y | yes | OLS label: "mucopolysaccharidosis type 2" |  |
| MONDO_0010679 | name "Duchenne muscular dystrophy" | n/a | y | yes | OLS label: "Duchenne muscular dystrophy" |  |
| MONDO_0011429 | name "juvenile idiopathic arthritis" | n/a | y | yes | OLS label: "juvenile idiopathic arthritis" |  |
| MONDO_0011438 | name "acne" | n/a | y | yes | OLS label: "acne" |  |
| MONDO_0011786 | name "allergic rhinitis" | n/a | y | yes | OLS label: "allergic rhinitis" |  |
| MONDO_0011849 | name "psoriatic arthritis" | n/a | y | yes | OLS label: "psoriatic arthritis" |  |
| MONDO_0011927 | name "tufted angioma" | n/a | y | yes | OLS label: "tufted angioma" |  |
| MONDO_0012579 | name "autoimmune pulmonary alveolar proteinosis" | n/a | y | yes | OLS label: "autoimmune pulmonary alveolar proteinosis" |  |
| MONDO_0013600 | name "insomnia" | n/a | y | yes | OLS label: "insomnia" |  |
| MONDO_0015129 | name "chronic primary adrenal insufficiency" | n/a | y | yes | OLS label: "chronic primary adrenal insufficiency" |  |
| MONDO_0015909 | name "aplastic anemia" | n/a | y | yes | OLS label: "aplastic anemia" |  |
| MONDO_0015924 | name "pulmonary arterial hypertension" | n/a | y | yes | OLS label: "pulmonary arterial hypertension" |  |
| MONDO_0016244 | name "atypical hemolytic-uremic syndrome" | n/a | y | yes | OLS label: "atypical hemolytic-uremic syndrome" |  |
| MONDO_0016367 | name "dermatomyositis" | n/a | y | yes | OLS label: "dermatomyositis" |  |
| MONDO_0016586 | name "systemic mastocytosis" | n/a | y | yes | OLS label: "systemic mastocytosis" |  |
| MONDO_0017255 | name "panuveitis" | n/a | y | yes | OLS label: "panuveitis" |  |
| MONDO_0018013 | name "complement 3 glomerulopathy" | n/a | y | yes | OLS label: "complement 3 glomerulopathy" |  |
| MONDO_0018078 | name "soft tissue sarcoma" | n/a | y | yes | OLS label: "soft tissue sarcoma" |  |
| MONDO_0018874 | name "acute myeloid leukemia" | n/a | y | yes | OLS label: "acute myeloid leukemia" |  |
| MONDO_0018876 | name "mantle cell lymphoma" | n/a | y | yes | OLS label: "mantle cell lymphoma" |  |
| MONDO_0019100 | name "neuromyelitis optica" | n/a | y | yes | OLS label: "neuromyelitis optica" |  |
| MONDO_0019313 | name "lymphatic malformation" | n/a | y | yes | OLS label: "lymphatic malformation" |  |
| MONDO_0019438 | name "AL amyloidosis" | n/a | y | yes | OLS label: "AL amyloidosis" |  |
| MONDO_0019471 | name "adult T-cell leukemia/lymphoma" | n/a | y | yes | OLS label: "adult T-cell leukemia/lymphoma" |  |
| MONDO_0019735 | name "polymyalgia rheumatica" | n/a | y | yes | OLS label: "polymyalgia rheumatica" |  |
| MONDO_0019933 | name "acromegaly" | n/a | y | yes | OLS label: "acromegaly" |  |
| MONDO_0020511 | name "precursor B-cell acute lymphoblastic leukemia" | n/a | y | yes | OLS label: "precursor B-cell acute lymphoblastic leukemia" |  |
| MONDO_0020703 | name "erythroid neoplasm" | n/a | y | yes | OLS label: "erythroid neoplasm" |  |
| MONDO_0020804 | name "basal cell carcinoma" | n/a | y | yes | OLS label: "basal cell carcinoma" |  |
| MONDO_0021107 | name "narcolepsy" | n/a | y | yes | OLS label: "narcolepsy" |  |
| MONDO_0021121 | name "hemangioendothelioma" | n/a | y | yes | OLS label: "hemangioendothelioma" |  |
| MONDO_0021248 | name "nervous system neoplasm" | n/a | y | yes | OLS label: "nervous system neoplasm" |  |
| MONDO_0022205 | name "pustular psoriasis" | n/a | y | yes | OLS label: "pustular psoriasis" |  |
| MONDO_0023603 | name "hereditary disorder of connective tissue" | n/a | y | yes | OLS label: "hereditary disorder of connective tissue" |  |
| MONDO_0024291 | name "vascular malformation" | n/a | y | yes | OLS label: "vascular malformation" |  |
| MONDO_0024296 | name "vascular neoplasm" | n/a | y | yes | OLS label: "vascular neoplasm" |  |
| MONDO_0100313 | name "focal segmental glomerulosclerosis" | n/a | y | yes | OLS label: "focal segmental glomerulosclerosis" |  |
| MONDO_0100339 | name "Friedreich ataxia" | n/a | y | yes | OLS label: "Friedreich ataxia" |  |
| Orphanet_95157 | name "Acute hepatic porphyria" | n/a | y | yes | OLS label: "Acute hepatic porphyria" | ORDO term found by IRI (not by short form); orpha.net page opens. |

## 3. trial_names.json

**Question this list answers:** is this the name the trial register (for example ClinicalTrials.gov) uses for that trial's medicine? The file is a hand list `{"<trial name>": {"id": "CHEMBL...", "source": "...", "date": "..."}}`. `match.match()` compares its names, cleaned the same way as trial names, and returns the id. (Ticket T5; the checks of ticket T9 are not built.)

Entries: **0**. The file holds `{}`. There is nothing to check, so there are no rows. The code that reads it accepts an empty object, and `tests/test_match.py::test_the_real_hand_list_is_an_empty_object` pins that. Only the code was read, not run, for this file. No row to check against ClinicalTrials.gov; the register's API answered HTTP 200 from this machine, so a later audit of real entries is possible.

## 4. broad_groups.json

**Question this list answers:** is the disease really a wide umbrella group in Open Targets? (engine.py ticket 3.18, Q9, Kashish's decision of 25 Nov; `tests/test_broad_groups.py`; `DECISIONS.md` 25N-9.) A card that reaches the folded wider-group box only through a group on this list is not shown. A card that also reaches it through a group not on the list stays.

Entries: **6**. Keys per entry: `disease_id`, `name`, `date`, `reason`. Open Targets Platform GraphQL, release 26.09, read only: `disease(efoId)` with `parents`, `children`, `descendants`, `ancestors`.

| Id | What is recorded | Source link | Opens | Right item | Supports | Words found | Notes |
|---|---|---|---|---|---|---|---|
| BG-1 | MONDO_0005240 "kidney disorder": too broad, 2026-11-25 | [link](https://platform.opentargets.org/disease/MONDO_0005240) | y (HTTP 200) | y (name equal) | yes | "48 children, 489 descendants; parent: urinary system disorder" | Open Targets name: kidney disorder. Therapeutic area: urinary system disorder. Reason names the lupus page(s); each is a direct child of this group in Open Targets. |
| BG-2 | MONDO_0005046 "immune system disorder": too broad, 2026-11-25 | [link](https://platform.opentargets.org/disease/MONDO_0005046) | y (HTTP 200) | y (name equal) | yes | "46 children, 1148 descendants; parent: none (top level)" | Open Targets name: immune system disorder. Therapeutic area: immune system disorder. Reason names the psoriasis page(s); each is a direct child of this group in Open Targets. |
| BG-3 | MONDO_0005275 "lung disorder": too broad, 2026-11-25 | [link](https://platform.opentargets.org/disease/MONDO_0005275) | y (HTTP 200) | y (name equal) | yes | "30 children, 217 descendants; parent: lower respiratory tract disorder" | Open Targets name: lung disorder. Therapeutic area: respiratory or thoracic disease. Reason names the COPD page(s); each is a direct child of this group in Open Targets. |
| BG-4 | MONDO_0005560 "brain disorder": too broad, 2026-11-25 | [link](https://platform.opentargets.org/disease/MONDO_0005560) | y (HTTP 200) | y (name equal) | yes | "61 children, 1124 descendants; parent: central nervous system disorder" | Open Targets name: brain disorder. Therapeutic area: nervous system disorder. Reason names the multiple sclerosis, epilepsy, migraine page(s); each is a direct child of this group in Open Targets. |
| BG-5 | MONDO_0005267 "heart disorder": too broad, 2026-11-25 | [link](https://platform.opentargets.org/disease/MONDO_0005267) | y (HTTP 200) | y (name equal) | yes | "40 children, 670 descendants; parent: cardiovascular disorder" | Open Targets name: heart disorder. Therapeutic area: cardiovascular disorder. Reason names the heart failure page(s); each is a direct child of this group in Open Targets. |
| BG-6 | MONDO_0005087 "respiratory system disorder": too broad, 2026-11-25 | [link](https://platform.opentargets.org/disease/MONDO_0005087) | y (HTTP 200) | y (name equal) | yes | "42 children, 543 descendants; parent: respiratory or thoracic disease" | Open Targets name: respiratory system disorder. Therapeutic area: respiratory or thoracic disease. Reason names the cystic fibrosis page(s); each is a direct child of this group in Open Targets. |

