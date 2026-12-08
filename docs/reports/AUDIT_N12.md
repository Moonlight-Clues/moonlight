# AUDIT_N12: Claude batch classification of the register-name trial links (report only)

Report only. No app code, page or test changed. Written on 3 Dec 2026 (India time). For learning and research exploration, not medical advice. Never start, stop or change any medicine without a doctor.

The categories below are a machine reading of each trial's title and condition list. They are here so Kashish can pick a rule. They are not a rate for the site and not a claim about how often a link is right. Part C (the label re-read) is a separate PR: it re-read 109 DailyMed labels behind the red-line corrections and flagged C-126, C-127 and C-083 for the clinician (see that PR). Part C was reported in PR #238.

## What was run
- **Links:** the 52,237 register-name links (`linked_by = 1`) in the pinned file `trials/2026-12-03/trials.sqlite` (sha256 a5c4871f…e60999, matches `moonlight/trials_pin.json`), on 3,066 pages. Disease names come from the pinned Open Targets 26.09 copy (`ot/26.09/moonlight_ot.sqlite`, sha256 866512b0…). That is a source for names, not an endorsement.
- **Conditions:** the file does not store them. They were fetched once from the ClinicalTrials.gov API v2 by script (not the model), for the 39,910 distinct NCT numbers, 500 ids per call, using `scripts/build_trials.py`'s own `Fetcher` (2 s gap, back-off on 429/5xx; one 30 s wait happened, no stop). All 39,910 came back, and every link's page name equals one of its trial's listed conditions after the 3.61 cleanup (52,237 of 52,237). Saved as `docs/audit_n12/conditions.jsonl.gz` (nct, conditions, found). The register was read on 3 Dec 2026, about 19:25 to 19:36 India time.
- **Part A:** claude-sonnet-5-5, Message Batches API, one fixed prompt, one request per link, 52,237 links in 5 batches (a 1,000-link pilot, then four). No `temperature` (both models refuse it). Thinking was left at the model default; some replies explained first and ended with the JSON, so the parser takes the last JSON object in the reply. Unparseable or failed replies: 0.
- **Part B:** claude-opus-5-5, the same prompt, on the exact 300 rows of `AUDIT_N11.csv` (PR 237, branch `cursor/task-n11-trial-match-categories-c5ab`, head 4ceb892df0aea1a0b463f47d533216ca109a70d5). **Sample used: N11's own 300, not my reproduction.** For these 300 the page flag and the conditions were taken from that CSV.
- **Broad group** and the **name in the brief title** test follow N11 exactly (the list of words in AUDIT_N11.md; NFKD, lower-case, letters and digits only). Rules R1 to R4 are N11's: R1 keep all; R2 keep when the name is in the title or at most 3 conditions; R3 = R2, or keep when the page is not broad and at most 6 conditions; R4 drop every link on a broad page.
- **"Gained more than 50%":** the same way N11 did it, from the one 3 Dec file: before = studies linked with `linked_by = 0` whose stored status is RECRUITING or ENROLLING_BY_INVITATION; after = both link kinds; gained when after is more than 1.5 times before, including 0 to some. That gives 1,755 pages holding 43,140 links. I also checked it the other way (previous pinned file, 2026-12-02, sha256 c13bbfb5…, before = its recruiting count): the same 52,237 of 52,237 links land on the same side.

## Part A: every register-name link, sorted by Claude Sonnet

### All 52,237 links
| Category | Links |
|---|---:|
| DIRECT | 14,529 |
| SUBTYPE | 14,117 |
| BASKET | 11,154 |
| SUPPORTIVE | 8,792 |
| OUTCOME | 2,302 |
| UNRELATED | 902 |
| UNSURE | 441 |
| **Total** | **52,237** |

| Rule | DIRECT kept | SUBTYPE kept | BASKET kept | SUPPORTIVE kept | Four kept (of total) | OUTCOME dropped | UNRELATED dropped | Two dropped (of total) | UNSURE kept |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| R1 | 14,529 | 14,117 | 11,154 | 8,792 | 48,592 of 48,592 | 0 | 0 | 0 of 3,204 | 441 |
| R2 | 12,733 | 11,896 | 2,578 | 6,455 | 33,662 of 48,592 | 1,214 | 538 | 1,752 of 3,204 | 314 |
| R3 | 13,933 | 13,308 | 5,746 | 7,733 | 40,720 of 48,592 | 427 | 316 | 743 of 3,204 | 411 |
| R4 | 14,010 | 12,883 | 10,956 | 8,167 | 46,016 of 48,592 | 287 | 143 | 430 of 3,204 | 397 |

### Pages that gained more than 50% (43,140 links)
| Category | Links |
|---|---:|
| DIRECT | 12,003 |
| SUBTYPE | 12,410 |
| BASKET | 7,876 |
| SUPPORTIVE | 7,712 |
| OUTCOME | 1,968 |
| UNRELATED | 769 |
| UNSURE | 402 |
| **Total** | **43,140** |

| Rule | DIRECT kept | SUBTYPE kept | BASKET kept | SUPPORTIVE kept | Four kept (of total) | OUTCOME dropped | UNRELATED dropped | Two dropped (of total) | UNSURE kept |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| R1 | 12,003 | 12,410 | 7,876 | 7,712 | 40,001 of 40,001 | 0 | 0 | 0 of 2,737 | 402 |
| R2 | 10,679 | 10,586 | 2,022 | 5,787 | 29,074 of 40,001 | 1,032 | 462 | 1,494 of 2,737 | 287 |
| R3 | 11,601 | 11,738 | 4,316 | 6,880 | 34,535 of 40,001 | 378 | 270 | 648 of 2,737 | 373 |
| R4 | 11,515 | 11,255 | 7,686 | 7,106 | 37,562 of 40,001 | 272 | 137 | 409 of 2,737 | 359 |

### The rest (9,097 links)
| Category | Links |
|---|---:|
| DIRECT | 2,526 |
| SUBTYPE | 1,707 |
| BASKET | 3,278 |
| SUPPORTIVE | 1,080 |
| OUTCOME | 334 |
| UNRELATED | 133 |
| UNSURE | 39 |
| **Total** | **9,097** |

| Rule | DIRECT kept | SUBTYPE kept | BASKET kept | SUPPORTIVE kept | Four kept (of total) | OUTCOME dropped | UNRELATED dropped | Two dropped (of total) | UNSURE kept |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| R1 | 2,526 | 1,707 | 3,278 | 1,080 | 8,591 of 8,591 | 0 | 0 | 0 of 467 | 39 |
| R2 | 2,054 | 1,310 | 556 | 668 | 4,588 of 8,591 | 182 | 76 | 258 of 467 | 27 |
| R3 | 2,332 | 1,570 | 1,430 | 853 | 6,185 of 8,591 | 49 | 46 | 95 of 467 | 38 |
| R4 | 2,495 | 1,628 | 3,270 | 1,061 | 8,454 of 8,591 | 15 | 6 | 21 of 467 | 38 |

"Kept" counts links the rule keeps among DIRECT, SUBTYPE, BASKET, SUPPORTIVE. "Dropped" counts links the rule drops among OUTCOME, UNRELATED. UNSURE is separate.

`docs/audit_n12/all_links_sonnet_categories.csv.gz` has one row per link: page id, NCT, category, reason.

## Part B: second reader on N11's 300

Agreement on the 300 (Grok = N11's category column; Sonnet = its Part A answer for the same page and trial):

| Pair | Same category |
|---|---:|
| Grok and Opus | 209 of 300 (70%) |
| Grok and Sonnet | 184 of 300 (61%) |
| Opus and Sonnet | 237 of 300 (79%) |
| All three the same | 172 of 300 (57%) |
| All three different | 14 |

Grok (rows) against Opus (columns):

| Grok ↓ / → | DIRECT | SUBTYPE | BASKET | SUPPORTIVE | OUTCOME | UNRELATED | UNSURE |
|---|---:|---:|---:|---:|---:|---:|---:|
| DIRECT | 78 | 12 | 0 | 5 | 0 | 0 | 0 |
| SUBTYPE | 1 | 33 | 0 | 1 | 0 | 0 | 0 |
| BASKET | 17 | 7 | 47 | 7 | 1 | 0 | 1 |
| SUPPORTIVE | 1 | 7 | 0 | 30 | 1 | 0 | 0 |
| OUTCOME | 6 | 2 | 0 | 0 | 17 | 1 | 0 |
| UNRELATED | 1 | 0 | 11 | 5 | 0 | 3 | 0 |
| UNSURE | 0 | 1 | 1 | 0 | 1 | 1 | 1 |

Grok (rows) against Sonnet (columns):

| Grok ↓ / → | DIRECT | SUBTYPE | BASKET | SUPPORTIVE | OUTCOME | UNRELATED | UNSURE |
|---|---:|---:|---:|---:|---:|---:|---:|
| DIRECT | 62 | 27 | 0 | 5 | 0 | 0 | 1 |
| SUBTYPE | 4 | 31 | 0 | 0 | 0 | 0 | 0 |
| BASKET | 22 | 7 | 47 | 4 | 0 | 0 | 0 |
| SUPPORTIVE | 1 | 8 | 2 | 27 | 1 | 0 | 0 |
| OUTCOME | 4 | 5 | 0 | 3 | 14 | 0 | 0 |
| UNRELATED | 2 | 0 | 10 | 6 | 1 | 1 | 0 |
| UNSURE | 0 | 1 | 2 | 0 | 0 | 0 | 2 |

Opus (rows) against Sonnet (columns):

| Opus ↓ / → | DIRECT | SUBTYPE | BASKET | SUPPORTIVE | OUTCOME | UNRELATED | UNSURE |
|---|---:|---:|---:|---:|---:|---:|---:|
| DIRECT | 78 | 21 | 2 | 2 | 0 | 0 | 1 |
| SUBTYPE | 6 | 53 | 1 | 2 | 0 | 0 | 0 |
| BASKET | 6 | 1 | 52 | 0 | 0 | 0 | 0 |
| SUPPORTIVE | 3 | 1 | 4 | 39 | 1 | 0 | 0 |
| OUTCOME | 2 | 3 | 0 | 1 | 13 | 0 | 1 |
| UNRELATED | 0 | 0 | 1 | 1 | 2 | 1 | 0 |
| UNSURE | 0 | 0 | 1 | 0 | 0 | 0 | 1 |

### The 128 links where the three do not all agree (the clinician's edge cases)

| N11 row | Page | Trial | Title | Grok | Opus | Sonnet |
|---|---|---|---|---|---|---|
| 11 | diabetes mellitus | [NCT05084079](https://clinicaltrials.gov/study/NCT05084079) | Different Initial Insulin Dose Regimens on Time to Achieve Glycemic Targets and Treatment  | DIRECT | SUBTYPE | SUBTYPE |
| 13 | coronary artery calcification | [NCT01101698](https://clinicaltrials.gov/study/NCT01101698) | Vitamin K2 and Vessel Calcification in Chronic Kidney Disease Patients | DIRECT | DIRECT | SUBTYPE |
| 14 | deep vein thrombosis | [NCT01613794](https://clinicaltrials.gov/study/NCT01613794) | Rosuvastatin Use to Improve the Coagulation Profile in Patients With Venous Thrombosis | BASKET | DIRECT | DIRECT |
| 16 | Sleep disturbance | [NCT07717385](https://clinicaltrials.gov/study/NCT07717385) | Sleep More, Stress Less: 90-Day Trial of Neuralli Mood | BASKET | DIRECT | BASKET |
| 18 | diabetes mellitus | [NCT03869931](https://clinicaltrials.gov/study/NCT03869931) | Effects of Fenofibrate Therapy in Diabetic Nephropathy | SUPPORTIVE | SUBTYPE | SUBTYPE |
| 19 | lung carcinoma | [NCT02237183](https://clinicaltrials.gov/study/NCT02237183) | Iloprost in Preventing Lung Cancer in Former Smokers | OUTCOME | DIRECT | SUPPORTIVE |
| 20 | Allergy | [NCT02953106](https://clinicaltrials.gov/study/NCT02953106) | Effects of Intranasal Fluticasone Plus Azelastine on Airway Inflammation in Patients With  | BASKET | SUBTYPE | SUBTYPE |
| 24 | liver cancer | [NCT00858429](https://clinicaltrials.gov/study/NCT00858429) | Yttrium Y 90 Glass Microspheres and Capecitabine in Treating Patients With Liver Cholangio | BASKET | SUBTYPE | BASKET |
| 27 | C3 glomerulonephritis | [NCT01791686](https://clinicaltrials.gov/study/NCT01791686) | Clinical Trial of CDX-1135 in Pediatric and Adult Patients With Dense Deposit Disease | UNSURE | SUBTYPE | SUBTYPE |
| 32 | migraine with aura | [NCT03901482](https://clinicaltrials.gov/study/NCT03901482) | A Randomized, Double-Blind, Placebo-Controlled Study to Evaluate STS101 in the Acute Treat | BASKET | DIRECT | DIRECT |
| 35 | plasma cell leukemia | [NCT01163357](https://clinicaltrials.gov/study/NCT01163357) | Bortezomib, Total Marrow Irradiation, Fludarabine Phosphate, and Melphalan in Treating Pat | UNSURE | BASKET | BASKET |
| 36 | Fatigue | [NCT01097317](https://clinicaltrials.gov/study/NCT01097317) | First-Line Chemotherapy With or Without Neuromuscular Electrical Stimulation in Treating P | SUPPORTIVE | OUTCOME | SUBTYPE |
| 37 | intracranial hypertension | [NCT06634069](https://clinicaltrials.gov/study/NCT06634069) | Study SOLACE SEPSIS | UNSURE | OUTCOME | UNSURE |
| 39 | Waldenstrom macroglobulinemia | [NCT04893564](https://clinicaltrials.gov/study/NCT04893564) | Prognostic Value of Circulating Tumoral DNA After the First 6 Months of Treatment in Patie | DIRECT | SUPPORTIVE | DIRECT |
| 40 | Acute bronchitis | [NCT07030855](https://clinicaltrials.gov/study/NCT07030855) | Efficacy of Elixirium Thymi Compositum in the Treatment of Acute Bronchitis in Pediatric P | DIRECT | DIRECT | SUBTYPE |
| 43 | asthma | [NCT06560255](https://clinicaltrials.gov/study/NCT06560255) | Fish Oil in pREgnancY for Personalized Prevention of Early Childhood Asthma | OUTCOME | DIRECT | DIRECT |
| 44 | osteoarthritis, hip | [NCT03491904](https://clinicaltrials.gov/study/NCT03491904) | To Assess the Patients' Ability to Self-Administer Fasinumab | SUPPORTIVE | DIRECT | BASKET |
| 46 | Kawasaki disease | [NCT06978439](https://clinicaltrials.gov/study/NCT06978439) | Model-informed Dose Optimization for Rivaroxaban in Children With Giant Coronary Artery An | SUPPORTIVE | SUBTYPE | SUBTYPE |
| 47 | Sleep disturbance | [NCT02277886](https://clinicaltrials.gov/study/NCT02277886) | Esomeprazole Plus Alginate vs. Esomeprazole Alone for Treatment of Nighttime Reflux Sympto | BASKET | OUTCOME | DIRECT |
| 48 | thyroid cancer | [NCT06929650](https://clinicaltrials.gov/study/NCT06929650) | The Safety and Feasibility of Radiofrequency Ablation to Treat Low-risk Thyroid Cancer | DIRECT | DIRECT | SUBTYPE |
| 53 | Urinary incontinence | [NCT07426861](https://clinicaltrials.gov/study/NCT07426861) | Pre-Operative Nurse-Led Education With Direct Physiotherapy Referral to Reduce Post-Prosta | OUTCOME | SUBTYPE | SUBTYPE |
| 55 | renal cell carcinoma | [NCT02855203](https://clinicaltrials.gov/study/NCT02855203) | Stereotactic Radiotherapy and Anti-PD1 Antibody (Pembrolizumab) for Oligometastatic Renal  | DIRECT | DIRECT | SUBTYPE |
| 57 | anxiety | [NCT07789236](https://clinicaltrials.gov/study/NCT07789236) | Mandala Coloring and Music for Cancer Fear and Screening Anxiety | DIRECT | SUBTYPE | SUBTYPE |
| 59 | anemia | [NCT00341055](https://clinicaltrials.gov/study/NCT00341055) | A Study to Evaluate the Hematologic Response Rate (the Rate at Which the Hemoglobin Level  | DIRECT | SUBTYPE | SUBTYPE |
| 60 | severe aplastic anemia | [NCT03173937](https://clinicaltrials.gov/study/NCT03173937) | Unrelated Umbilical Cord Blood Transplantation for Severe Aplastic Anemia and Hypo-plastic | BASKET | DIRECT | DIRECT |
| 64 | endometrial undifferentiated carcinoma | [NCT00575952](https://clinicaltrials.gov/study/NCT00575952) | Intraperitoneal Paclitaxel, Doxorubicin Hydrochloride, and Cisplatin in Treating Patients  | BASKET | BASKET | DIRECT |
| 65 | acute lung injury | [NCT00290602](https://clinicaltrials.gov/study/NCT00290602) | Early Low Dose Steroid Therapy of Acute Respiratory Distress Syndrome | SUBTYPE | SUBTYPE | DIRECT |
| 66 | tongue cancer | [NCT00939627](https://clinicaltrials.gov/study/NCT00939627) | Phase II Randomized Trial of the Combination of Cetuximab and Sorafenib or Single Agent Ce | UNRELATED | BASKET | BASKET |
| 67 | leukoplakia | [NCT07210775](https://clinicaltrials.gov/study/NCT07210775) | Topical Imiquimod Treatment of Oral Dysplasia | SUBTYPE | SUBTYPE | DIRECT |
| 68 | colorectal cancer | [NCT00544011](https://clinicaltrials.gov/study/NCT00544011) | Bevacizumab and Combination Chemotherapy in Treating Patients With Metastatic Colorectal C | DIRECT | DIRECT | SUBTYPE |
| 74 | sleep | [NCT06644573](https://clinicaltrials.gov/study/NCT06644573) | Evaluating the Efficacy and Safety of PROSOMNIA Sleep Therapy™ in Patients With Sleep Depr | DIRECT | SUBTYPE | SUBTYPE |
| 77 | sarcoma | [NCT07447050](https://clinicaltrials.gov/study/NCT07447050) | Riluzole For Preventing Cognitive Dysfunction in Ca Pts Receiving Chemo (REFOCUS): Pilot T | UNRELATED | SUPPORTIVE | SUPPORTIVE |
| 78 | wound healing | [NCT07040683](https://clinicaltrials.gov/study/NCT07040683) | Lower Extremity Graft Study (LEGS): A Multicentre Randomised Controlled Trial of Negative  | DIRECT | DIRECT | SUBTYPE |
| 83 | Alzheimer disease | [NCT05477862](https://clinicaltrials.gov/study/NCT05477862) | Neural Mechanisms of Clinically Designed Improvisatory Music for Alzheimer's Disease | DIRECT | SUPPORTIVE | SUPPORTIVE |
| 84 | anemia | [NCT00559195](https://clinicaltrials.gov/study/NCT00559195) | Epoetin Beta in Treating Fatigue and Anemia in Patients Receiving Palliative Care for Mali | DIRECT | SUBTYPE | SUBTYPE |
| 98 | radiation-induced disorder | [NCT04676828](https://clinicaltrials.gov/study/NCT04676828) | Functional Lung Avoidance SPECT-guided Radiation Therapy of Lung Cancer | OUTCOME | OUTCOME | SUBTYPE |
| 100 | autism spectrum disorder | [NCT03757585](https://clinicaltrials.gov/study/NCT03757585) | Natural Treatments for the Management of Emotional Dysregulation in Youth With Non-verbal  | BASKET | SUPPORTIVE | SUPPORTIVE |
| 101 | Pain | [NCT05803096](https://clinicaltrials.gov/study/NCT05803096) | Self-Administered Nitrous Oxide (SANO) During Transrectal Prostate Biopsy to Reduce Patien | DIRECT | SUBTYPE | SUBTYPE |
| 102 | metabolic syndrome | [NCT07189234](https://clinicaltrials.gov/study/NCT07189234) | Long Term Impact of Time-Restricted Eating on Parameters of Cardiometabolic Health | BASKET | DIRECT | DIRECT |
| 103 | colorectal cancer | [NCT06280690](https://clinicaltrials.gov/study/NCT06280690) | SGM-101 Tumor Targeted Fluorescence Endoscopy in Rectal Polyps With Suspected T1 Adenocarc | SUBTYPE | SUPPORTIVE | SUBTYPE |
| 106 | Syncope | [NCT03487237](https://clinicaltrials.gov/study/NCT03487237) | Prevalence of PE in ED Patients With Isolated Syncope | DIRECT | SUPPORTIVE | SUPPORTIVE |
| 110 | Overweight | [NCT06075667](https://clinicaltrials.gov/study/NCT06075667) | A Study of Tirzepatide (LY3298176) Once Weekly in Adolescent Participants Who Have Obesity | DIRECT | DIRECT | SUBTYPE |
| 113 | COVID-19 | [NCT04351243](https://clinicaltrials.gov/study/NCT04351243) | A Study to Assess the Efficacy and Safety of Gimsilumab in Subjects With Lung Injury or Ac | SUPPORTIVE | SUBTYPE | SUBTYPE |
| 117 | atrial fibrillation | [NCT04688723](https://clinicaltrials.gov/study/NCT04688723) | Dual Therapy With Dabigatran/Ticagrelor Versus Dual Therapy With Dabigatran/Clopidogrel in | BASKET | DIRECT | SUBTYPE |
| 119 | primary progressive multiple sclerosis | [NCT05232825](https://clinicaltrials.gov/study/NCT05232825) | A Phase III, Non-Inferiority, Randomized, Open-Label, Parallel Group, Multicenter Study To | BASKET | DIRECT | DIRECT |
| 121 | fallopian tube carcinosarcoma | [NCT00989651](https://clinicaltrials.gov/study/NCT00989651) | Carboplatin, Paclitaxel, Bevacizumab, and Veliparib in Treating Patients With Newly Diagno | UNRELATED | BASKET | BASKET |
| 122 | heart failure | [NCT05594342](https://clinicaltrials.gov/study/NCT05594342) | Ivabradine Effects in Cardiogenic Shock Requiring Inotropic Support | SUPPORTIVE | SUBTYPE | SUBTYPE |
| 125 | ovarian cancer | [NCT03790423](https://clinicaltrials.gov/study/NCT03790423) | 18F-ASIS PET/CT Imaging of Tissue Factor Expression In Patients With Primary and Metastast | BASKET | SUPPORTIVE | BASKET |
| 128 | Vertigo | [NCT04674735](https://clinicaltrials.gov/study/NCT04674735) | Safety of APSLXR in Patients Presenting Vertigo of Vestibular Origin or Meniere's Disease | BASKET | DIRECT | DIRECT |
| 129 | ovarian cancer | [NCT07776691](https://clinicaltrials.gov/study/NCT07776691) | A Study of Raludotatug Deruxtecan With or Without Bevacizumab as First-Line Maintenance Tr | BASKET | SUBTYPE | SUBTYPE |
| 130 | Cognitive impairment | [NCT05230758](https://clinicaltrials.gov/study/NCT05230758) | Effect of Metformin on Behaviour and the Brain in Children Treated for a Brain Tumour | DIRECT | SUBTYPE | SUPPORTIVE |
| 132 | overactive bladder | [NCT04907032](https://clinicaltrials.gov/study/NCT04907032) | Posterior Tibial Nerve Stimulation (PTNS) Plus Mirabegron to Treat Refractory OAB Symptoms | DIRECT | DIRECT | SUBTYPE |
| 137 | Tourette syndrome | [NCT03944447](https://clinicaltrials.gov/study/NCT03944447) | Outcomes Mandate National Integration With Cannabis as Medicine | UNRELATED | BASKET | BASKET |
| 142 | rectal cancer | [NCT00411450](https://clinicaltrials.gov/study/NCT00411450) | Panitumumab Regimen Evaluation in Colorectal Cancer to Estimate Primary Response to Treatm | BASKET | DIRECT | DIRECT |
| 143 | myocardial infarction | [NCT01572129](https://clinicaltrials.gov/study/NCT01572129) | Clopidogrel Reloading in Patients With NSTEACS Undergoing Percutaneous Coronary Interventi | BASKET | SUBTYPE | SUBTYPE |
| 145 | exercise | [NCT06290713](https://clinicaltrials.gov/study/NCT06290713) | Vasodilator and Exercise Study for DMD (VASO-REx) | OUTCOME | UNRELATED | OUTCOME |
| 147 | atrial fibrillation | [NCT04267159](https://clinicaltrials.gov/study/NCT04267159) | Acute Atrial Fibrillation and Flutter Treated Electively | BASKET | DIRECT | DIRECT |
| 151 | scoliosis | [NCT03506334](https://clinicaltrials.gov/study/NCT03506334) | Anterior Vertebral Body Tethering (AVBT) Using Zimmer Biomet Tether System or Dynesys Syst | DIRECT | DIRECT | SUBTYPE |
| 152 | osteoradionecrosis | [NCT04265430](https://clinicaltrials.gov/study/NCT04265430) | Serial Magnetic Resonance Imaging for the Prediction of Radiation-Induced Changes in Norma | OUTCOME | OUTCOME | SUPPORTIVE |
| 153 | physical activity | [NCT07613333](https://clinicaltrials.gov/study/NCT07613333) | Postpartum Exercise Intervention | DIRECT | DIRECT | SUBTYPE |
| 156 | diabetic retinopathy | [NCT03752840](https://clinicaltrials.gov/study/NCT03752840) | Village-Integrated Eye Worker Trial II | BASKET | SUPPORTIVE | SUPPORTIVE |
| 157 | Infertility | [NCT04445025](https://clinicaltrials.gov/study/NCT04445025) | Comparison Elagolix vs Depot Leuprolide Prior to Frozen Embryo Transfers in Patients With  | DIRECT | SUBTYPE | SUBTYPE |
| 160 | acute biphenotypic leukemia | [NCT01951885](https://clinicaltrials.gov/study/NCT01951885) | Tac, Mini-MTX, MMF Versus Tac, MTX for GVHD Prevention | BASKET | SUPPORTIVE | SUPPORTIVE |
| 162 | renal cell carcinoma | [NCT03329950](https://clinicaltrials.gov/study/NCT03329950) | A Study of CDX-1140 (CD40) as Monotherapy or in Combination in Patients With Advanced Mali | UNRELATED | BASKET | BASKET |
| 163 | Back pain | [NCT04895306](https://clinicaltrials.gov/study/NCT04895306) | Testosterone Replacement to Alleviate Pain in Postmenopausal Women (TRAPP Trial) | DIRECT | DIRECT | UNSURE |
| 164 | male breast carcinoma | [NCT00699491](https://clinicaltrials.gov/study/NCT00699491) | Cixutumumab and Temsirolimus in Treating Patients With Locally Recurrent or Metastatic Bre | SUBTYPE | DIRECT | DIRECT |
| 168 | Hypovolemia | [NCT02645851](https://clinicaltrials.gov/study/NCT02645851) | RApid Fluid Volume EXpansion in Patients in Shock After the Initial Phase of Resuscitation | BASKET | DIRECT | SUBTYPE |
| 171 | anaplastic oligodendroglioma | [NCT03180502](https://clinicaltrials.gov/study/NCT03180502) | Proton Beam or Intensity-Modulated Radiation Therapy in Preserving Brain Function in Patie | BASKET | BASKET | DIRECT |
| 172 | migraine without aura | [NCT06244823](https://clinicaltrials.gov/study/NCT06244823) | The FreMRI Study: Advanced MRI on Migraine Patients Treated With Fremanezumab | BASKET | DIRECT | DIRECT |
| 173 | sexual dysfunction | [NCT02612714](https://clinicaltrials.gov/study/NCT02612714) | Statin Lowering Testosterone and Sexual Function | OUTCOME | OUTCOME | DIRECT |
| 174 | glaucoma | [NCT00383019](https://clinicaltrials.gov/study/NCT00383019) | A Study Comparing Xalacom And Xalatan In Patients With Primary Open Angle Glaucoma (POAG)  | BASKET | SUBTYPE | SUBTYPE |
| 175 | rectal cancer | [NCT05049317](https://clinicaltrials.gov/study/NCT05049317) | Multicenter Study on Postoperative Urinary and Sexual Function During Laparoscopic Functio | SUPPORTIVE | SUPPORTIVE | DIRECT |
| 179 | endometrial mucinous adenocarcinoma | [NCT01440998](https://clinicaltrials.gov/study/NCT01440998) | Dasatinib, Paclitaxel, and Carboplatin in Treating Patients With Stage III-IV or Recurrent | BASKET | DIRECT | DIRECT |
| 180 | Chest pain | [NCT01114100](https://clinicaltrials.gov/study/NCT01114100) | The Effects of Treatment With Sertraline for Noncardiac Chest Pain | DIRECT | SUBTYPE | SUBTYPE |
| 184 | premature birth | [NCT07716072](https://clinicaltrials.gov/study/NCT07716072) | Home Play-based Intervention for Parents and Infants | BASKET | SUPPORTIVE | SUPPORTIVE |
| 189 | Shoulder pain | [NCT04134442](https://clinicaltrials.gov/study/NCT04134442) | Improving Pain Management After Total Shoulder Replacement Using Bupivacaine Liposome | DIRECT | SUBTYPE | SUPPORTIVE |
| 190 | Cannabis use | [NCT04935619](https://clinicaltrials.gov/study/NCT04935619) | Extended Effects of Cannabis Abstinence on Clinical Symptoms and Cognition in Depression | DIRECT | DIRECT | SUBTYPE |
| 191 | Epiretinal membrane | [NCT06232616](https://clinicaltrials.gov/study/NCT06232616) | Vitrectomy Combined With Intravitreal Dexamethasone Implant for Idiopathic Epiretinal Memb | DIRECT | DIRECT | SUBTYPE |
| 194 | chronic myelomonocytic leukemia | [NCT00112593](https://clinicaltrials.gov/study/NCT00112593) | Fludarabine and Total-Body Irradiation Followed By Donor Stem Cell Transplant and Cyclospo | UNRELATED | BASKET | BASKET |
| 195 | spinal stenosis | [NCT04559295](https://clinicaltrials.gov/study/NCT04559295) | Bone Marrow Concentrate (BMC) Injection in Intervertebral Discs | BASKET | UNSURE | BASKET |
| 199 | Osteopenia | [NCT01724489](https://clinicaltrials.gov/study/NCT01724489) | Study of Growth Hormone and Bone in Obesity | OUTCOME | OUTCOME | SUBTYPE |
| 202 | precancerous condition | [NCT00255749](https://clinicaltrials.gov/study/NCT00255749) | Epoetin Alfa in Treating Patients With Anemia Who Are Undergoing Chemotherapy for Cancer | UNRELATED | UNRELATED | SUPPORTIVE |
| 203 | Nasal congestion | [NCT01199497](https://clinicaltrials.gov/study/NCT01199497) | Study to Evaluate the Efficacy and Safety of Fixed Dose Combination of Diphenhydramine + P | BASKET | DIRECT | DIRECT |
| 208 | metabolic dysfunction-associated steatohepatitis | [NCT06138821](https://clinicaltrials.gov/study/NCT06138821) | Effect of Endoscopic Sleeve Gastroplasty in Patients With Obesity and MASH: A Randomized C | DIRECT | DIRECT | SUBTYPE |
| 209 | Lewy body dementia | [NCT06631742](https://clinicaltrials.gov/study/NCT06631742) | Exergaming Revolution in Dementia | BASKET | SUPPORTIVE | BASKET |
| 210 | hemorrhage | [NCT00147420](https://clinicaltrials.gov/study/NCT00147420) | RCT of Zhi Byed 11 (ZB11) Versus Misoprostol in Tibet | DIRECT | SUBTYPE | SUBTYPE |
| 212 | type 2 diabetes mellitus | [NCT04389775](https://clinicaltrials.gov/study/NCT04389775) | To Evaluate the Safety, Tolerability, PK, and PD of XW003 Injection in Healthy Adult Parti | UNSURE | UNRELATED | BASKET |
| 215 | HIV-1 infection | [NCT03683524](https://clinicaltrials.gov/study/NCT03683524) | EFFICACY AND SAFETY OF A SIMPLIFICATION STRATEGY BASED ON DOLUTEGRAVIR AND DARUNAVIR / COB | DIRECT | DIRECT | SUBTYPE |
| 216 | squamous cell neoplasm | [NCT02376699](https://clinicaltrials.gov/study/NCT02376699) | Safety Study of SEA-CD40 in Cancer Patients | UNRELATED | BASKET | BASKET |
| 217 | glioblastoma | [NCT04424966](https://clinicaltrials.gov/study/NCT04424966) | Infigratinib in Recurrent High-Grade Glioma Patients | BASKET | SUBTYPE | DIRECT |
| 218 | meningococcemia | [NCT00777790](https://clinicaltrials.gov/study/NCT00777790) | Study of a Booster Dose of Meningococcal Diphtheria Toxoid Conjugate Vaccine in Adolescent | OUTCOME | DIRECT | SUPPORTIVE |
| 220 | brain neoplasm | [NCT02798406](https://clinicaltrials.gov/study/NCT02798406) | Combination Adenovirus + Pembrolizumab to Trigger Immune Virus Effects | DIRECT | SUBTYPE | DIRECT |
| 222 | fallopian tube mucinous adenocarcinoma | [NCT04739800](https://clinicaltrials.gov/study/NCT04739800) | Comparison of Standard of Care Treatment With a Triplet Combination of Targeted Immunother | UNRELATED | BASKET | DIRECT |
| 226 | T-cell acute lymphoblastic leukemia | [NCT05679895](https://clinicaltrials.gov/study/NCT05679895) | Safety and Efficacy of OC-1 Therapy in Patients With R/R T-ALL/LL | BASKET | DIRECT | DIRECT |
| 234 | dysthymic disorder | [NCT01942187](https://clinicaltrials.gov/study/NCT01942187) | A Comparison of Medication Augmentation and PST in the Treatment of Depression in Older Ad | BASKET | BASKET | DIRECT |
| 236 | Respiratory tract infection | [NCT04032093](https://clinicaltrials.gov/study/NCT04032093) | A PHASE 2B PLACEBO-CONTROLLED, RANDOMIZED STUDY OF A RESPIRATORY SYNCYTIAL VIRUS (RSV) VAC | OUTCOME | SUBTYPE | SUBTYPE |
| 237 | diverticulitis | [NCT03042091](https://clinicaltrials.gov/study/NCT03042091) | Neomycin and Metronidazole Hydrochloride With or Without Polyethylene Glycol in Reducing I | SUPPORTIVE | SUPPORTIVE | BASKET |
| 238 | extragonadal germ cell tumor | [NCT00005590](https://clinicaltrials.gov/study/NCT00005590) | Levofloxacin to Prevent Infection Following Chemotherapy in Treating Patients With Solid T | UNRELATED | SUPPORTIVE | SUPPORTIVE |
| 240 | systemic lupus erythematosus | [NCT07935174](https://clinicaltrials.gov/study/NCT07935174) | ^68Ga-grazytracer PET for In Vivo Visualization of Immune Cell Effector Functions | BASKET | SUPPORTIVE | BASKET |
| 241 | venous insufficiency | [NCT02191280](https://clinicaltrials.gov/study/NCT02191280) | Antistax® in Patients With Chronic Venous Insufficiency | DIRECT | DIRECT | SUBTYPE |
| 243 | endometrial serous adenocarcinoma | [NCT01642082](https://clinicaltrials.gov/study/NCT01642082) | Dalantercept in Treating Patients With Recurrent or Persistent Endometrial Cancer | BASKET | BASKET | DIRECT |
| 247 | Plasmodium vivax malaria | [NCT02001428](https://clinicaltrials.gov/study/NCT02001428) | Malaria in Early Life Study | BASKET | BASKET | DIRECT |
| 248 | Usher syndrome type 2 | [NCT06627179](https://clinicaltrials.gov/study/NCT06627179) | Study to Evaluate Ultevursen in Subjects With Retinitis Pigmentosa (RP) Due to Mutations i | SUBTYPE | SUBTYPE | DIRECT |
| 249 | glioblastoma | [NCT02394626](https://clinicaltrials.gov/study/NCT02394626) | Surgery for Recurrent Glioblastoma | DIRECT | DIRECT | SUBTYPE |
| 251 | Iron deficiency anemia | [NCT05340465](https://clinicaltrials.gov/study/NCT05340465) | Darbe Plus IV Iron to Decrease Transfusions While Maintaining Iron Sufficiency in Preterm  | DIRECT | DIRECT | SUBTYPE |
| 256 | endometrial serous adenocarcinoma | [NCT01010126](https://clinicaltrials.gov/study/NCT01010126) | Temsirolimus and Bevacizumab in Treating Patients With Advanced Endometrial, Ovarian, Live | UNRELATED | BASKET | BASKET |
| 258 | systemic sclerosis | [NCT05339087](https://clinicaltrials.gov/study/NCT05339087) | Efficacy and Safety of Riociguat in Incipient Pulmonary Vascular Disease as an Indicator f | SUPPORTIVE | SUBTYPE | SUBTYPE |
| 263 | type 2 diabetes mellitus | [NCT00407680](https://clinicaltrials.gov/study/NCT00407680) | Intensive Medical Treatment for Nephropathy Caused by Type 2 Diabetes With Hypertension | SUPPORTIVE | SUBTYPE | SUBTYPE |
| 264 | dysuria | [NCT03210038](https://clinicaltrials.gov/study/NCT03210038) | Cystoscopy in Females: Is There a Difference Between Rigid and Flex Cystoscopy, and Does i | SUPPORTIVE | SUPPORTIVE | OUTCOME |
| 265 | T-cell prolymphocytic leukemia | [NCT00005803](https://clinicaltrials.gov/study/NCT00005803) | Autologous Stem Cell Transplant Followed by Donor Stem Cell Transplant in Treating Patient | UNRELATED | BASKET | BASKET |
| 266 | T-cell large granular lymphocyte leukemia | [NCT01588015](https://clinicaltrials.gov/study/NCT01588015) | Vaccine Therapy in Preventing Cytomegalovirus Infection in Patients With Hematological Mal | UNRELATED | SUPPORTIVE | SUPPORTIVE |
| 267 | diffuse large B-cell lymphoma | [NCT05256641](https://clinicaltrials.gov/study/NCT05256641) | Acalabrutinib Maintenance for the Treatment of Patients With Large B-cell Lymphoma | BASKET | DIRECT | DIRECT |
| 269 | Thromboembolism | [NCT00168805](https://clinicaltrials.gov/study/NCT00168805) | RE-MODEL Dabigatran Etexilate 150mg or 220mg Once Daily (o.d.) Versus (v.s.) Enoxaparin 40 | OUTCOME | DIRECT | DIRECT |
| 273 | systemic lupus erythematosus | [NCT00976300](https://clinicaltrials.gov/study/NCT00976300) | Cyclosporine A or Intravenous Cyclophosphamide for Lupus Nephritis: The Cyclofa-Lune Study | SUPPORTIVE | SUBTYPE | SUBTYPE |
| 274 | graft versus host disease | [NCT00006055](https://clinicaltrials.gov/study/NCT00006055) | Autologous Peripheral Blood Stem Cell Transplantation in Patients With Life Threatening Au | UNRELATED | UNRELATED | OUTCOME |
| 275 | meningococcal meningitis | [NCT01339923](https://clinicaltrials.gov/study/NCT01339923) | A Phase 3B, Open Label, Multi-Center Study to Evaluate the Safety, Tolerability and Immuno | OUTCOME | DIRECT | SUBTYPE |
| 276 | non-Hodgkin lymphoma | [NCT00196885](https://clinicaltrials.gov/study/NCT00196885) | Effect of an Antioxidant on Cancer-Cachectic Patients Undergoing Exercise Training | UNRELATED | SUPPORTIVE | SUPPORTIVE |
| 279 | pancreatic ductal adenocarcinoma | [NCT01962909](https://clinicaltrials.gov/study/NCT01962909) | Phase 0 Biodistribution of Novel Imaging for Resectable Pancreatic Cancer | DIRECT | SUPPORTIVE | SUPPORTIVE |
| 280 | Multifocal breast carcinoma | [NCT04481113](https://clinicaltrials.gov/study/NCT04481113) | Abemaciclib and Niraparib Before Surgery for the Treatment of Hormone Receptor Positive HE | UNRELATED | DIRECT | DIRECT |
| 284 | myelofibrosis | [NCT02493530](https://clinicaltrials.gov/study/NCT02493530) | TGR-1202 + Ruxolitinib PMF PPV-MF PET-MF MDS/MPN Polycythemia Vera Resistant to Hydroxyure | BASKET | BASKET | SUBTYPE |
| 285 | Plasmodium falciparum malaria | [NCT01623557](https://clinicaltrials.gov/study/NCT01623557) | A Challenge Study to Assess the Protective Efficacy of Two Malaria Vaccine Candidates | OUTCOME | DIRECT | DIRECT |
| 288 | myelodysplastic syndrome | [NCT06793410](https://clinicaltrials.gov/study/NCT06793410) | Vaccination Against Human Papillomavirus (HPV) After Allogeneic Stem Cell Transplantation | UNRELATED | SUPPORTIVE | SUPPORTIVE |
| 290 | gastric ulcer | [NCT01037491](https://clinicaltrials.gov/study/NCT01037491) | Comparison of Ulcer Healing in Patients Taking Rabeprazole With Different Antiplatelets | BASKET | DIRECT | DIRECT |
| 291 | malignant glioma | [NCT03213678](https://clinicaltrials.gov/study/NCT03213678) | Samotolisib in Treating Patients With Relapsed or Refractory Advanced Solid Tumors, Non-Ho | UNRELATED | BASKET | BASKET |
| 294 | pancreatic adenocarcinoma | [NCT03384238](https://clinicaltrials.gov/study/NCT03384238) | Panitumumab-IRDye800 in Patients With Pancreatic Cancer Undergoing Surgery | DIRECT | SUPPORTIVE | DIRECT |
| 295 | diffuse large B-cell lymphoma | [NCT07539688](https://clinicaltrials.gov/study/NCT07539688) | Phase I Clinical Study on the Safety and Efficacy of CY-219 CAR-T Cell Injection in the Tr | BASKET | SUBTYPE | DIRECT |
| 299 | hepatocellular carcinoma | [NCT06178198](https://clinicaltrials.gov/study/NCT06178198) | Radiation Major Hepatectomy to Selectively Treat Large Unifocal Hepatocellular Carcinoma | DIRECT | DIRECT | SUBTYPE |
| 300 | endometrial adenosquamous carcinoma | [NCT02020707](https://clinicaltrials.gov/study/NCT02020707) | Nab-Paclitaxel and Bevacizumab in Treating Patients With Unresectable Stage IV Melanoma or | UNRELATED | BASKET | BASKET |

Full 300 rows with both models' reasons: `docs/audit_n12/part_b_three_way.csv`.

## The exact prompt (Parts A and B)
System prompt (cached; the same text for every request):
```
You sort clinical-trial links for a disease information page. For one link you get the page's disease name, whether the page is a broad group (many different diseases under one name), the trial's NCT number, its title, and the full list of conditions the trial register gives. Decide how the trial relates to the page's disease. Choose exactly one category:

DIRECT: the trial is about this exact disease; a person with it would want to see it.
SUBTYPE: the trial is about a specific type, stage or form of this disease (narrower than the page).
BASKET: the trial deliberately covers several diseases and this disease is one of the diseases it studies and treats.
SUPPORTIVE: the trial studies care for people who have this disease (symptoms, side effects of its treatment, quality of life, rehabilitation, screening, diagnosis), not the disease itself.
OUTCOME: the disease is only an outcome, side effect, complication or risk measured in a trial about something else.
UNRELATED: the words match but the trial is not about this disease or the people who have it (for example a stray entry in a long list of conditions).
UNSURE: you cannot tell from the title and conditions.

Worked examples (two per category):

Example 1:
Page disease name: cervical cancer
Broad group: no
NCT: NCT-EXAMPLE
Title: Serplulimab Plus Chemoradiotherapy for Stage III-IVA Cervical Cancer
Conditions: Cervical Cancer
Answer: {"category": "DIRECT", "reason": "Treatment trial for cervical cancer itself."}

Example 2:
Page disease name: type 2 diabetes mellitus
Broad group: no
NCT: NCT-EXAMPLE
Title: Insulin Glargine Versus Sitagliptin in Type 2 Diabetes
Conditions: Type 2 Diabetes Mellitus
Answer: {"category": "DIRECT", "reason": "Compares treatments for type 2 diabetes itself."}

Example 3:
Page disease name: lung cancer
Broad group: no
NCT: NCT-EXAMPLE
Title: Osimertinib After Surgery in EGFR-Mutant Non-Small Cell Lung Cancer
Conditions: Lung Cancer; EGFR Mutation
Answer: {"category": "SUBTYPE", "reason": "Studies one lung cancer type, EGFR-mutant non-small cell."}

Example 4:
Page disease name: epilepsy
Broad group: no
NCT: NCT-EXAMPLE
Title: Cannabidiol for Seizures in Dravet Syndrome
Conditions: Dravet Syndrome; Epilepsy
Answer: {"category": "SUBTYPE", "reason": "Studies Dravet syndrome, one specific form of epilepsy."}

Example 5:
Page disease name: lymphoma
Broad group: no
NCT: NCT-EXAMPLE
Title: Pembrolizumab in Advanced Solid Tumors or Lymphoma With MSI-High Status
Conditions: Solid Tumor; Lymphoma; Colorectal Cancer
Answer: {"category": "BASKET", "reason": "Deliberately treats several cancers including lymphoma."}

Example 6:
Page disease name: breast cancer
Broad group: no
NCT: NCT-EXAMPLE
Title: Targeted Therapy for NTRK Fusion-Positive Cancers of Any Site
Conditions: Breast Cancer; Thyroid Cancer; Sarcoma; Colorectal Cancer
Answer: {"category": "BASKET", "reason": "Basket trial treating several cancer types, breast included."}

Example 7:
Page disease name: multiple sclerosis
Broad group: no
NCT: NCT-EXAMPLE
Title: Exercise Program to Reduce Fatigue in People With Multiple Sclerosis
Conditions: Multiple Sclerosis; Fatigue
Answer: {"category": "SUPPORTIVE", "reason": "Eases fatigue in people living with multiple sclerosis."}

Example 8:
Page disease name: lung cancer
Broad group: no
NCT: NCT-EXAMPLE
Title: Couple-Based Meditation for Metastatic Lung Cancer Patients and Their Partners
Conditions: Lung Cancer
Answer: {"category": "SUPPORTIVE", "reason": "Mental-wellbeing support for people living with lung cancer."}

Example 9:
Page disease name: retinal degeneration
Broad group: no
NCT: NCT-EXAMPLE
Title: Minocycline for Chronic Autoimmune Uveitis
Conditions: Minocycline; Uveitis; Retinal Degeneration
Answer: {"category": "OUTCOME", "reason": "About uveitis; retinal degeneration is only a listed complication."}

Example 10:
Page disease name: acute liver failure
Broad group: no
NCT: NCT-EXAMPLE
Title: Liver Function After Intravenous Methylprednisolone in Graves Ophthalmopathy
Conditions: Graves Disease; Liver Injury; Acute Liver Failure; Glucocorticoids Toxicity
Answer: {"category": "OUTCOME", "reason": "Liver injury is a side effect watched in Graves patients."}

Example 11:
Page disease name: pain
Broad group: yes
NCT: NCT-EXAMPLE
Title: Perioperative Chemoimmunotherapy for Locally Advanced Gastric Cancer
Conditions: Stomach Neoplasms; Pain; Gastrectomy
Answer: {"category": "UNRELATED", "reason": "Gastric cancer trial; pain is only a generic tag."}

Example 12:
Page disease name: hypertension
Broad group: no
NCT: NCT-EXAMPLE
Title: Vaccine Response in Healthy Adults Over 65
Conditions: Influenza; Hypertension; Diabetes; Obesity; Asthma; Heart Failure; Arthritis; Stroke
Answer: {"category": "UNRELATED", "reason": "Vaccine trial; hypertension is one stray entry in a long list."}

Example 13:
Page disease name: hypertension
Broad group: no
NCT: NCT-EXAMPLE
Title: A Study of a New Device in Adults
Conditions: Cardiovascular Disease
Answer: {"category": "UNSURE", "reason": "Nothing shows hypertension is the disease studied."}

Example 14:
Page disease name: psoriasis
Broad group: no
NCT: NCT-EXAMPLE
Title: Study of Drug X in Adults
Conditions: Skin Disease
Answer: {"category": "UNSURE", "reason": "Title and conditions do not say whether psoriasis is studied."}

Answer with JSON only and no other text, exactly in this form: {"category": "<one of DIRECT, SUBTYPE, BASKET, SUPPORTIVE, OUTCOME, UNRELATED, UNSURE>", "reason": "<fewer than 15 words>"}
```
User turn:
```
Page disease name: <name>
Broad group: yes|no
NCT: <NCT number>
Title: <brief title>
Conditions: <conditions joined with "; ">
```

## Batches and cost
Batch prices (half the standard price; from Anthropic's pricing page: Sonnet 5.5 $2 in / $10 out, Opus 5.5 $4 in / $20 out per million tokens; cache reads 0.05 of the input price; 1-hour cache writes 2x input). Tokens are input / cache-write / cache-read / output.

| Batch | Model | Requests | Tokens | Cost |
|---|---|---:|---|---:|
| msgbatch_01GV79AXcK9D2kLhqR9j4Veu | claude-sonnet-5-5 | 1,000 | 168,677 / 0 / 2,454,000 / 88,579 | $0.73 |
| msgbatch_01V5NHS5CcSF1VpWnJQ8NLYD | claude-sonnet-5-5 | 13,000 | 2,146,223 / 0 / 31,902,000 / 1,168,508 | $9.58 |
| msgbatch_012YFMXy6coERupqLKc3Q3NM | claude-sonnet-5-5 | 13,000 | 2,130,047 / 0 / 31,902,000 / 1,154,233 | $9.50 |
| msgbatch_01JZTuCJEi8tETWBRv2kbxmR | claude-sonnet-5-5 | 13,000 | 2,077,736 / 0 / 31,902,000 / 1,170,752 | $9.53 |
| msgbatch_01FXt1yY9CcQfvPrWEA2JumW | claude-sonnet-5-5 | 12,237 | 2,022,846 / 0 / 30,029,598 / 1,104,154 | $9.05 |
| msgbatch_01AJZvBYnWssJCdRyEeAjWD3 | claude-opus-5-5 | 300 | 56,050 / 2,454 / 733,746 / 47,966 | $0.67 |
| **Total** | | | | **$39.06** |

Computed from the usage numbers in the results. Earlier test batches (5 links, Sonnet, `msgbatch_01F324FN8Qy7RpJrH98C6brU`) and Part C's batches are not included here. The key was read only from the environment and never written down.

## What could not be verified
- Whether any category is "right": the three readers disagree on some links, which is the point of Part B; only a clinician can settle those.
- The conditions are the register's live list on 3 Dec 2026, not a stored copy in the trials file.
- Without `temperature`, a rerun can give a few different answers.
- Part A's broad flag and name-in-title test use N11's word list; pages such as lymphoma or leukemia are not called broad.

## Part D: Opus second reading of the 902 links Sonnet called UNRELATED

Task N12-D (report only). claude-opus-5-5, Message Batches API, the same prompt and the same inputs as Part A (page name, broad flag, NCT, brief title, conditions), on exactly the 902 links Sonnet marked UNRELATED. Batch `msgbatch_01JLhjFpboCqLLefenTZ5AHg`: 902 of 902 succeeded, none unparseable. Tokens: 159,045 input, 2,213,508 cache-read, 194,170 output; batch cost about **$2.48**. Raw output: `docs/audit_n12/part_d_batch.jsonl.gz`.

| Opus's category on these 902 | Links |
|---|---:|
| UNRELATED (agrees with Sonnet) | 556 |
| OUTCOME | 164 |
| UNSURE | 24 |
| *Not poor: SUPPORTIVE* | 80 |
| *Not poor: DIRECT* | 40 |
| *Not poor: BASKET* | 20 |
| *Not poor: SUBTYPE* | 18 |
| **Total** | **902** |

- Opus also calls 556 UNRELATED (62%), 164 OUTCOME and 24 UNSURE: 744 not called good.
- Opus calls 158 good (DIRECT 40, SUBTYPE 18, BASKET 20, SUPPORTIVE 80).
- `docs/audit_n12/drop_candidates.csv` holds only the **556 links both models call UNRELATED** (columns disease_id, nct_id, sonnet_reason, opus_reason). The other 346 stay for the clinician.
- These are machine readings of titles and condition lists, not a rate for the site. Without `temperature`, a rerun could differ slightly.
