# GAP4: the second read of TRIALGAP2's unsure trial cards, applied (13 Dec 2026)

Ticket GAP4 from MAIN 13, run on branch ticket-GAP4-trial-unsure-rescued. Source: docs/reports/trial_unsure_second_read.csv, Claude Duet's second read of all 139 cards that D1 marked unsure, each against its trial's own ClinicalTrials.gov record (API v2, read 11 Dec 2026).

## What changed

- 107 RIGHT cards go on the TRIALGAP3 allow list (moonlight/trialgap_allow.json), each row's reason ending "(GAP4)".
- 4 RIGHT cards stay off: the shown name is only an element (Radium, Cesium), TRIALGAP3's existing display-name rule.
- 14 WRONG cards stay off. None was on the list.
- 14 STILL_UNSURE cards follow CORR6 (docs/reports/corr6_list.md): 6 already on the list, 8 off. Unchanged here.
- With TRIALS_FAMILY_FIX_ENABLED on (as live), the 107 appear as new In-trials cards once deployed. No card already shown moves or goes, so no corrections-log entry (as in CORR6).
- Two added cards name the disease but enrol healthy volunteers in a model of it: NCT00957983 (headache) and NCT02507206 (cognitive disorder). The second read marked them right; they are flagged here for a look. No new site words. Homepage untouched.
- Allow list counts: right 1,264, wrong 78, unsure 0, needs a display name 19, allowed 1,245. REMAP1 had counted its two samarium lexidronam cards as moving from unsure to right; CORR6 had already counted those samarium cards as wrong, so GAP4 counts the move from wrong.

## Added (107)

| Disease | Medicine | Trial |
|---|---|---|
| heart failure | Bucindolol | NCT00000560 |
| hepatocellular carcinoma | Pyrazoloacridine | NCT00003714 |
| Dyskinesia | Sarizotan | NCT00009048 |
| small cell lung carcinoma | Cediranib | NCT00245063 |
| fallopian tube cancer | Cediranib | NCT00532194 |
| macular retinal edema | Sotrastaurin | NCT00615693 |
| Headache | BGC-20-1531 Free Base | NCT00957983 |
| lung adenocarcinoma | Poziotinib | NCT01718847 |
| melanoma | Milademetan | NCT01877382 |
| diffuse large B-cell lymphoma | Milademetan | NCT01877382 |
| triple-negative breast carcinoma | Xevinapant | NCT01930292 |
| non-small cell squamous lung carcinoma | Xevinapant | NCT01930292 |
| peritoneum cancer | Pimasertib | NCT01936363 |
| peritoneal neoplasm | Pimasertib | NCT01936363 |
| ovarian cancer | Pimasertib | NCT01936363 |
| borderline ovarian serous tumor | Pimasertib | NCT01936363 |
| B-cell chronic lymphocytic leukemia | Mivavotinib | NCT02000934 |
| mantle cell lymphoma | Mivavotinib | NCT02000934 |
| post-transplant lymphoproliferative disease | Mivavotinib | NCT02000934 |
| squamous cell lung carcinoma | ASP-5878 | NCT02038673 |
| hepatocellular carcinoma | ASP-5878 | NCT02038673 |
| urothelial carcinoma | ASP-5878 | NCT02038673 |
| diabetic foot | Pentaborate | NCT02241811 |
| sarcopenia | Cetylpyridinium | NCT02297997 |
| Cognitive impairment | JNJ-18038683 Free Base | NCT02466685 |
| B-cell chronic lymphocytic leukemia | Sovleplenib | NCT02503033 |
| marginal zone lymphoma | Sovleplenib | NCT02503033 |
| mantle cell lymphoma | Sovleplenib | NCT02503033 |
| follicular lymphoma | Sovleplenib | NCT02503033 |
| Waldenstrom macroglobulinemia | Sovleplenib | NCT02503033 |
| mature T-cell and NK-cell non-Hodgkin lymphoma | ASTX-660 | NCT02503423 |
| primary cutaneous T-cell non-Hodgkin lymphoma | ASTX-660 | NCT02503423 |
| cervical carcinoma | ASTX-660 | NCT02503423 |
| head and neck squamous cell carcinoma | ASTX-660 | NCT02503423 |
| diffuse large B-cell lymphoma | ASTX-660 | NCT02503423 |
| cognitive disorder | Dihydrexidine | NCT02507206 |
| non-small cell lung carcinoma | Parsaclisib | NCT02646748 |
| small cell lung carcinoma | Parsaclisib | NCT02646748 |
| ischemic stroke | Aspirin Trelamine | NCT02785120 |
| neuroendocrine carcinoma | Pulrodemstat | NCT02875223 |
| marginal zone lymphoma | Pulrodemstat | NCT02875223 |
| splenic marginal zone lymphoma | Pulrodemstat | NCT02875223 |
| nodal marginal zone B-cell lymphoma | Pulrodemstat | NCT02875223 |
| neuroendocrine neoplasm | Pulrodemstat | NCT02875223 |
| melanoma | Numidargistat | NCT02903914 |
| non-small cell lung carcinoma | Numidargistat | NCT02903914 |
| head and neck squamous cell carcinoma | Numidargistat | NCT02903914 |
| fallopian tube carcinoma | Quisinostat | NCT02948075 |
| primary peritoneal carcinoma | Quisinostat | NCT02948075 |
| marginal zone lymphoma | Mivavotinib | NCT02954406 |
| follicular lymphoma | Mivavotinib | NCT02954406 |
| obesity disorder | Utenpanium | NCT03171415 |
| peritoneum cancer | Cediranib | NCT03278717 |
| triple-negative breast carcinoma | BOS-172722 | NCT03328494 |
| triple-negative breast carcinoma | CT-7001 | NCT03363893 |
| prostate cancer | CT-7001 | NCT03363893 |
| Lipedema | Utenpanium | NCT03492840 |
| female reproductive organ cancer | Beroterkib Anhydrous | NCT03520075 |
| melanoma | Beroterkib Anhydrous | NCT03520075 |
| non-small cell lung carcinoma | Beroterkib Anhydrous | NCT03520075 |
| melanoma | Lifirafenib | NCT03641586 |
| glioblastoma | Rivoceranib | NCT03660761 |
| mature T-cell and NK-cell non-Hodgkin lymphoma | Sovleplenib | NCT03779113 |
| lymphoplasmacytic lymphoma | Sovleplenib | NCT03779113 |
| non-small cell lung carcinoma | Zeteletinib | NCT03780517 |
| medullary thyroid gland carcinoma | Zeteletinib | NCT03780517 |
| melanoma | Inupadenant | NCT03873883 |
| triple-negative breast carcinoma | Inupadenant | NCT03873883 |
| prostate cancer | Inupadenant | NCT03873883 |
| cervical cancer | Xevinapant | NCT04122625 |
| ovarian cancer | Xevinapant | NCT04122625 |
| small cell lung carcinoma | Xevinapant | NCT04122625 |
| endometrial cancer | Xevinapant | NCT04122625 |
| primary peritoneal carcinoma | Xevinapant | NCT04122625 |
| melanoma | E-7766 | NCT04144140 |
| colorectal cancer | E-7766 | NCT04144140 |
| breast cancer | E-7766 | NCT04144140 |
| head and neck squamous cell carcinoma | E-7766 | NCT04144140 |
| lipoma | Utenpanium | NCT04229030 |
| small cell lung carcinoma | Pulrodemstat | NCT04350463 |
| non-small cell squamous lung carcinoma | Pulrodemstat | NCT04350463 |
| colorectal cancer | Dazostinag | NCT04420884 |
| head and neck squamous cell carcinoma | Dazostinag | NCT04420884 |
| osteoarthritis, knee | Ebaresdax | NCT05008835 |
| neuropathic pain | Venglustat | NCT05206773 |
| Abdominal pain | Venglustat | NCT05206773 |
| pneumonia | Aspirin Trelamine | NCT05212818 |
| acute respiratory distress syndrome | Aspirin Trelamine | NCT05212818 |
| prostate cancer | JBI-802 Free Base | NCT05268666 |
| small cell lung carcinoma | JBI-802 Free Base | NCT05268666 |
| neuroendocrine neoplasm | JBI-802 Free Base | NCT05268666 |
| mantle cell lymphoma | Golcadomide | NCT05283720 |
| corneal edema | Y-27632 | NCT05309135 |
| prostate cancer | Lutetium Tezuvotidexetan | NCT05413850 |
| melanoma | Migoprotafib | NCT05487235 |
| non-small cell lung carcinoma | Migoprotafib | NCT05487235 |
| head and neck squamous cell carcinoma | Migoprotafib | NCT05487235 |
| acute kidney injury | Isuzinaxib | NCT05758896 |
| HIV-1 infection | Zegruvirimat | NCT06061081 |
| Cognitive impairment | Mitoquinone Cation | NCT06191965 |
| myelodysplastic/myeloproliferative neoplasm | Beroterkib Anhydrous | NCT06284460 |
| myelodysplastic syndrome | Beroterkib Anhydrous | NCT06284460 |
| chronic myelomonocytic leukemia | Beroterkib Anhydrous | NCT06284460 |
| poorly differentiated thyroid gland carcinoma | Zanzalintinib | NCT06959511 |
| medullary thyroid gland carcinoma | Zanzalintinib | NCT06959511 |
| differentiated thyroid carcinoma | Zanzalintinib | NCT06959511 |
| chondrosarcoma | Zanzalintinib | NCT07193550 |

## Right, kept off for the display-name rule (4)

| Disease | Medicine | Trial |
|---|---|---|
| fallopian tube carcinoma | Radium | NCT03732768 |
| fallopian tube cancer | Radium | NCT06504147 |
| primary peritoneal carcinoma | Radium | NCT06504147 |
| glioblastoma | Cesium | NCT07195591 |

## Wrong, kept off (14)

| Disease | Medicine | Trial | Why |
|---|---|---|---|
| melanoma | Obatoclax | NCT00724841 | Record says "Obatoclax Mesylate (GMX1777)... pro-drug of GMX1778", but GMX1777 is a prodrug of the NAMPT inhibitor GMX1778, not obatoclax (GX15-070). Wrong molecule. |
| cardiovascular disorder | Alagebrium | NCT01014572 | Healthy volunteers; summary "reverse the stiffening of the heart that takes place naturally with aging". No heart disease. |
| heart disorder | Alagebrium | NCT01014572 | Healthy volunteers; summary "reverse the stiffening of the heart that takes place naturally with aging". No heart disease. |
| diabetic kidney disease | LISOFYLLINE, (S)- | NCT01487109 | CTP-499 is deuterated; under SOURCES.md "Deuterated forms are separate ingredients", so the lisofylline card needs a mapping fix. |
| Insulin resistance | Eritoran | NCT02321111 | "Lean, normal glucose tolerant" healthy subjects with lipid-induced insulin resistance; no disease. |
| cirrhosis of liver | Cenicriviroc | NCT03028740 | Exclusion: "History or presence of cirrhosis"; fibrosis F2 to F3 only. |
| necrobiosis lipoidica | LISOFYLLINE, (S)- | NCT03698864 | PCS499 is a "deuterated pentoxifylline analog"; mapping fix under the deuterated rule. |
| COVID-19 | Remidevir | NCT05279235 | VV116 is deuterated (deuremidevir); mapping fix under the deuterated rule. |
| uveitis | Envucitinib | NCT05953688 | Envudeucitinib is deuterated; mapping fix under the deuterated rule. |
| systemic lupus erythematosus | Envucitinib | NCT05966480 | Envudeucitinib is deuterated; mapping fix under the deuterated rule. |
| hereditary angioedema | Crictibant | NCT06343779 | Deucrictibant is deuterated; mapping fix under the deuterated rule. |
| psoriasis vulgaris | Envucitinib | NCT06586112 | Envudeucitinib is deuterated; mapping fix under the deuterated rule. |
| angioedema | Crictibant | NCT06669754 | Deucrictibant is deuterated; mapping fix under the deuterated rule. |
| acquired angioedema | Crictibant | NCT07266805 | Deucrictibant is deuterated; mapping fix under the deuterated rule. |
