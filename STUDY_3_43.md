# STUDY_3_43.md: what would a ChEMBL cross-check find?

Study only, ticket 3.43. Written from `main` at 2cd2d63 on a new branch. Nothing in `moonlight/`, `web/` or `tests/` was changed, no hand list was changed, no pull request, no large download committed. Release read: ChEMBL 37 (`chembl_37_release_notes.txt`: "prepared on 01/05/2026"). Open Targets side: the saved live answers of 26.09 (ticket 3.36's files and the answers recorded by ticket 3.38 when it built the 11 pages). Every number below is written by `scripts/study_3_43/make_report.py` from the saved outputs in `fixtures/chembl_3_43/`; `scripts/study_3_43/run_all.sh` lists every step in order.

ChEMBL 37 is the release Open Targets 26.09 used: the Open Targets release notes list "ChEMBL 37" under "Public data source versions" (`fixtures/chembl_3_43/ot_docs_snippets.json`). Open Targets 26.09 also reads other sources for medicine-disease links: ClinicalTrials.gov via AACT, ChEMBL curated indications, ChEMBL drug warnings, Therapeutic Target Database (TTD), European Medical Agency Human Medicines (EMA), Japan’s Pharmaceuticals and Medical Devices Agency Approvals (PMDA).

## Ten-line answer

1. **Worth building, as a small report, not a gate.** On 2,502 medicines and 3,664 medicine-disease pairs across the 11 pages, ChEMBL agrees with Open Targets on most things and is very cheap to hold (24.9 MB, 5.9 MB gzipped).
2. **Indications:** 1,326 of 3,664 pairs are the same pair at the same stage; 405 are the same pair at a different stage; 984 only Open Targets has; 76 only ChEMBL has; 873 in neither (mostly New clues, which have no link by design).
3. **On the Approved tab** 324 of 422 cards are approved in ChEMBL too; 54 have the pair at a lower phase in ChEMBL and 44 have no ChEMBL indication at all. A cross-check would flag those 98 cards for reading by hand.
4. **Corrections:** 31 of the 142 entries touch the 11 diseases. In 18 ChEMBL lists the medicine as approved for that disease: the error is in ChEMBL's data too. In 13 it is not: ChEMBL lists it below approval or not at all, so ChEMBL does not make the same claim and the card's error comes from somewhere else in the chain (this study does not say where).
5. **Salt families:** all 10 of 10 salts in `salt_parents.json` are their own parent in ChEMBL's hierarchy too, so ChEMBL's hierarchy has no salt link for them either (the salt has no parent in ChEMBL, the problem the hand list works around). 9 other forms on the pages have a ChEMBL parent that Open Targets does not give; 433 families have tablet forms in ChEMBL that Open Targets does not list (639 of 651 such forms are not in Open Targets' medicine table at all).
6. **Withdrawn:** ChEMBL and Open Targets agree on every medicine: 8 withdrawn on both sides, none on one side only. 5 hand entries in `withdrawals.json`: ChEMBL has a withdrawn flag or warning for 0 of them, so ChEMBL has nothing to check that list against.
7. **First approval year:** 1,718 of 1,916 comparable entries in `approval_years.json` have the same year in ChEMBL; 198 differ (77 ChEMBL earlier, 121 later); ChEMBL has no year for 106. On the main Approved cards ChEMBL has a year where Moonlight has no entry for 33.
8. **Names:** ChEMBL holds a median of 8 names per medicine on the pages (12.2 on average); Moonlight's matcher can use a median of 6. 172 medicines have names in ChEMBL that the matcher cannot use today. Of 465 unmatched ClinicalTrials.gov names stored for 3 other diseases, 1 would have matched through a ChEMBL name.
9. **Limits:** the 11 diseases have no unmatched-trial-name list (`disease_search.sqlite` holds 3 stored diseases, none of the 11) and `trial_names.json` has 0 entries, so question 5's second part was answered on those 3 diseases. Disease matching for indications uses MeSH and EFO ids and misses what those ids cannot reach.
10. **Cost and licence:** one 2.10 GB download, read once while streaming (155 s), no database restored. ChEMBL is CC BY-SA 3.0: anything shared that is built from it must credit ChEMBL, keep the ChEMBL ids, show the release number, and carry the same licence. Section 9 quotes it.

## 0. How the comparison was made

- **The medicines.** Every card on the 11 pages built from live answers in ticket 3.38: 3,685 cards in 7 sections (more_in_trials 1,064, new_in_trials 1,042, new_clues 825, approved 422, being_studied 132, wider_group 125, narrower 75), 3,664 distinct (medicine family, disease) pairs, 2,502 distinct medicine families. New clues are included and reported as their own group.
- **Pair.** The medicine family on a card and the disease whose page shows it. Open Targets side: the stage of the family's rows on that disease's own list (strongest form). ChEMBL side: the family (parent and every molecule `molecule_hierarchy` files under it) and its `drug_indication` rows whose MeSH or EFO id is one of the page disease's ids (its own id and its `MESH:` / `EFO:` cross-references in Open Targets' disease table).
- **Stage words.** APPROVAL=4, PHASE_3=3, PHASE_2=2, PHASE_1=1, EARLY_PHASE_1=0.5. PHASE_1_2 and PHASE_2_3 have no ChEMBL number; a ChEMBL phase inside their range is counted as "compatible" below. Nothing is decided about which side is right.
- **Tables used.** The seven the ticket named: `molecule_dictionary`, `drug_indication`, `indication_refs`, `drug_warning`, `warning_refs`, `molecule_hierarchy`, `molecule_synonyms`. No other table was needed; Open Targets' own `drug_molecule` (the 3.38 download of the same 26.09 release) supplied only the forms and names that the saved answers do not mention.

## 1. Indications

| Group (a pair can be in more than one) | Pairs | same pair, same stage | same pair, different stage | only in ChEMBL | only in Open Targets | in neither |
|---|---|---|---|---|---|---|
| Approved | 422 | 324 | 54 | 0 | 44 | 0 |
| In trials | 2238 | 974 | 335 | 0 | 929 | 0 |
| Folded: narrower / wider | 200 | 43 | 22 | 35 | 11 | 89 |
| New clues | 825 | 0 | 0 | 41 | 0 | 784 |
| **All** | 3664 | 1326 | 405 | 76 | 984 | 873 |

0 medicine families are not in ChEMBL's `molecule_dictionary` at all. Pairs matched to ChEMBL by: efo,mesh 1685, mesh 35, efo 87.

**Same pair, different stage (405):** 149 are only a vocabulary difference (PHASE_1_2 or PHASE_2_3 against a ChEMBL phase inside the range); of the rest, ChEMBL is lower for 204 and higher for 69; 6 have an Open Targets word with no ChEMBL number (UNKNOWN). Every combination:

| Open Targets stage | ChEMBL phase | Pairs |
|---|---|---|
| PHASE_2 | 2.0 | 535 |
| APPROVAL | 4.0 | 322 |
| PHASE_3 | 3.0 | 273 |
| PHASE_1 | 1.0 | 185 |
| PHASE_1_2 | 1.0 | 105 |
| PHASE_2 | 1.0 | 57 |
| PHASE_3 | 2.0 | 47 |
| PHASE_2_3 | 2.0 | 34 |
| APPROVAL | 3.0 | 30 |
| PHASE_2 | 3.0 | 29 |
| PHASE_3 | 1.0 | 24 |
| APPROVAL | 2.0 | 16 |
| EARLY_PHASE_1 | 0.5 | 11 |
| PHASE_1 | 2.0 | 8 |
| PHASE_2_3 | 3.0 | 7 |
| PHASE_2_3 | 1.0 | 5 |
| APPROVAL | 1.0 | 4 |
| PHASE_1 | 3.0 | 4 |
| APPROVAL | -1.0 | 4 |
| PHASE_3 | 4.0 | 3 |
| UNKNOWN | 3.0 | 3 |
| EARLY_PHASE_1 | 3.0 | 3 |
| PHASE_1_2 | 3.0 | 3 |
| PHASE_1_2 | 2.0 | 3 |
| UNKNOWN | 4.0 | 2 |
| PHASE_2 | 0.5 | 2 |
| PHASE_2 | 4.0 | 2 |
| PHASE_3 | 0.5 | 2 |
| EARLY_PHASE_1 | 1.0 | 2 |
| PHASE_1 | 4.0 | 1 |
| UNKNOWN | 2.0 | 1 |
| PHASE_1_2 | 4.0 | 1 |
| PHASE_2_3 | 0.5 | 1 |
| PHASE_1 | 0.5 | 1 |
| PHASE_1_2 | 0.5 | 1 |

**References.** In pairs both sides list, the kind of reference each side holds (a pair can hold several kinds):

| Category | Pairs | OT label | ChEMBL label | OT trial | ChEMBL trial | OT ATC | ChEMBL ATC |
|---|---|---|---|---|---|---|---|
| same pair, same stage | 1326 | 277 | 277 | 1218 | 1236 | 62 | 85 |
| same pair, different stage | 405 | 23 | 4 | 378 | 374 | 16 | 28 |
| only in ChEMBL | 76 | 0 | 5 | 0 | 57 | 0 | 21 |
| only in Open Targets | 984 | 11 | 0 | 788 | 0 | 0 | 0 |
| in neither | 873 | 0 | 0 | 0 | 0 | 0 | 0 |

Label = DailyMed, FDA, EMA, PMDA. Trial = ClinicalTrials. ATC = WHO ATC. ChEMBL reference types seen on these pairs: ClinicalTrials 1667, ATC 134, FDA 57, DailyMed 243, USAN 56, EMA 87, INN 2.

Per disease:

| Disease | same pair, same stage | same pair, different stage | only in ChEMBL | only in Open Targets | in neither |
|---|---|---|---|---|---|
| depressive disorder | 77 | 46 | 57 | 81 | 139 |
| asthma | 186 | 29 | 1 | 125 | 125 |
| epilepsy | 59 | 16 | 1 | 38 | 74 |
| type 2 diabetes mellitus | 223 | 58 | 6 | 194 | 25 |
| Parkinson disease | 138 | 50 | 2 | 84 | 92 |
| pneumonia | 65 | 18 | 6 | 68 | 80 |
| rheumatoid arthritis | 226 | 33 | 2 | 127 | 131 |
| chronic myeloid leukemia | 46 | 37 | 0 | 72 | 29 |
| pulmonary arterial hypertension | 58 | 13 | 0 | 21 | 51 |
| acute myeloid leukemia | 242 | 105 | 0 | 169 | 24 |
| Cushing syndrome | 6 | 0 | 1 | 5 | 103 |

## 2. First approval year

| `approval_years.json` against ChEMBL `first_approval` | Entries |
|---|---|
| Entries in the file | 2022 |
| Same year | 1718 |
| Different year | 198 |
| of which ChEMBL earlier | 77 |
| of which ChEMBL later | 121 |
| ChEMBL has no year | 106 |
| Medicine not in ChEMBL | 0 |

Regions in the file: US 1844, EU 178. ChEMBL's year is the earliest known approval anywhere; the file's year is for its region, so a US-only year can legitimately be later than ChEMBL's.

On the main Approved cards of the 11 pages (422 cards, 402 medicines, 306 of them with an entry in the file):

| Card | Cards |
|---|---|
| same year | 282 |
| neither has a year | 64 |
| ChEMBL has a year, Moonlight has no entry | 33 |
| Moonlight has a year, ChEMBL has none | 7 |
| different year | 36 |

### Every difference in year (all 2,022 entries)

<details><summary>Different year, with Moonlight's source (198 rows)</summary>

| Medicine | Name | Moonlight year (region) | ChEMBL year | Moonlight source |
|---|---|---|---|---|
| CHEMBL1024 | IFOSFAMIDE | 1987 (US) | 1988 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=019763 |
| CHEMBL103 | PROGESTERONE | 1974 (US) | 1976 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=009238 |
| CHEMBL1043 | DAPSONE | 2005 (US) | 1979 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=021794 |
| CHEMBL107 | COLCHICINE | 2009 (US) | 1961 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=022352 |
| CHEMBL1077 | BROMFENAC | 2005 (US) | 1997 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=021664 |
| CHEMBL1095930 | CEFUROXIME AXETIL | 1983 (US) | 1987 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=050558 |
| CHEMBL1102 | GLUTETHIMIDE | 1957 (US) | 1976 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=009519 |
| CHEMBL113 | CAFFEINE | 1999 (US) | 1948 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=020793 |
| CHEMBL1161681 | NITROUS ACID | 2012 (US) | 2011 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=203922 |
| CHEMBL1165268 | IODIPAMIDE | 1954 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=009321 |
| CHEMBL1187833 | UMECLIDINIUM | 2014 (US) | 2013 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=205382 |
| CHEMBL1200370 | BENZOYL PEROXIDE | 2022 (US) | 1984 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=214510 |
| CHEMBL1200376 | BETAMETHASONE BENZOATE | 1961 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=012657 |
| CHEMBL1200384 | BETAMETHASONE DIPROPIONATE | 1961 (US) | 1975 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=012657 |
| CHEMBL1200430 | ESTRADIOL ACETATE | 1954 (US) | 2003 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=009402 |
| CHEMBL1200538 | BETAMETHASONE ACETATE | 1961 (US) | 1965 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=012657 |
| CHEMBL1200574 | SODIUM CHLORIDE | 1970 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=016733 |
| CHEMBL1200627 | PROPIOLACTONE | 1959 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=011657 |
| CHEMBL1200668 | CALCIUM CHLORIDE | 2000 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=021117 |
| CHEMBL1200770 | IOCETAMIC ACID | 1973 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017129 |
| CHEMBL1200790 | METHYPRYLON | 1955 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=009660 |
| CHEMBL1200800 | CALCIUM ACETATE | 1990 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=019976 |
| CHEMBL1200802 | TALBUTAL | 1954 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=009410 |
| CHEMBL1200854 | FLUPHENAZINE DECANOATE | 1959 (US) | 1972 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=012034 |
| CHEMBL1200928 | ZINC ACETATE ANHYDROUS | 1997 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=020458 |
| CHEMBL1200931 | TECHNETIUM TC 99M MEDRONATE | 1977 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017972 |
| CHEMBL1200953 | HYDROCORTISONE PROBUTATE | 1951 (US) | 1997 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=008228 |
| CHEMBL1200986 | HALOPERIDOL DECANOATE | 1967 (US) | 1986 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=015921 |
| CHEMBL1201012 | FLURANDRENOLIDE | 1963 (US) | 1965 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=013790 |
| CHEMBL1201058 | POTASSIUM ACETATE | 1984 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=018896 |
| CHEMBL1201096 | KRYPTON KR 81M | 1980 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=018088 |
| CHEMBL1201101 | TESTOSTERONE CYPIONATE | 1953 (US) | 1978 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=009165 |
| CHEMBL1201165 | QUINESTROL | 1996 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=016768 |
| CHEMBL1201207 | BETAMETHASONE PHOSPHORIC ACID | 1961 (US) | 1965 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=012657 |
| CHEMBL1201227 | CYCRIMINE | 1953 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=008951 |
| CHEMBL1201231 | PREDNISOLONE PHOSPHORIC ACID | 1955 (US) | 1973 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=010255 |
| CHEMBL1201236 | CARBIDOPA ANHYDROUS | 1977 (US) | 1975 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017830 |
| CHEMBL1201239 | IODAMIDE | 1978 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017902 |
| CHEMBL1201260 | BETHANIDINE | 1981 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017675 |
| CHEMBL1201265 | METHYLPREDNISOLONE HEMISUCCINATE | 1957 (US) | 1959 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=011153 |
| CHEMBL1201271 | BUCLIZINE | 1957 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=010911 |
| CHEMBL1201281 | CHLORAMPHENICOL SUCCINIC ACID | 1951 (US) | 1959 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=050143 |
| CHEMBL1201289 | CLINDAMYCIN PALMITATE | 1970 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=050162 |
| CHEMBL1201302 | DEXAMETHASONE PHOSPHORIC ACID | 1958 (US) | 1959 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=011664 |
| CHEMBL1201325 | HEXOCYCLIUM | 1957 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=010599 |
| CHEMBL1201329 | TRIMETHAPHAN | 1954 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=008983 |
| CHEMBL1201348 | MENADIOL DIPHOSPHORIC ACID | 1941 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=003718 |
| CHEMBL1201420 | UROKINASE | 1978 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=021846 |
| CHEMBL1201451 | ALBUMIN HUMAN | 1942 (US) | 1997 | https://purplebooksearch.fda.gov/advanced-search?query=101138 |
| CHEMBL1201471 | HYDROXYPROPYL CELLULOSE | 1981 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=018771 |
| CHEMBL1201479 | POLYETHYLENE GLYCOL 3350 | 1999 (US) | 1984 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=020698 |
| CHEMBL1201485 | SOYBEAN OIL | 1975 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017643 |
| CHEMBL1201498 | AMINO ACIDS | 1971 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=016822 |
| CHEMBL1201506 | GEMTUZUMAB OZOGAMICIN | 2017 (US) | 2000 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=761060 |
| CHEMBL1201513 | HEPARIN CALCIUM | 1939 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=000552 |
| CHEMBL1201529 | TECHNETIUM TC 99M SULFUR COLLOID | 1974 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=016923 |
| CHEMBL1201557 | INTERFERON ALFACON-1 | 1999 (EU) | 1997 | https://www.ema.europa.eu/en/medicines/human/EPAR/infergen |
| CHEMBL1201584 | ABCIXIMAB | 1994 (US) | 1993 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=103575 |
| CHEMBL1201593 | ALTEPLASE | 1987 (US) | 1996 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=103172 |
| CHEMBL1201605 | DACLIZUMAB | 1999 (EU) | 1997 | https://www.ema.europa.eu/en/medicines/human/EPAR/zenapax |
| CHEMBL1201621 | SOMATROPIN | 1986 (US) | 1976 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=019640 |
| CHEMBL1201660 | SAFFLOWER OIL | 1979 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=018203 |
| CHEMBL1201688 | FOMIVIRSEN | 1998 (US) | 1999 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=020961 |
| CHEMBL1201794 | RIBOFLAVIN 5'-PHOSPHATE | 2016 (US) | 1985 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=203324 |
| CHEMBL1201821 | PALIFERMIN | 2004 (US) | 2005 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=125103 |
| CHEMBL1201823 | ABATACEPT | 2005 (US) | 2006 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=125118 |
| CHEMBL1215 | PHENYLEPHRINE | 2012 (US) | 1952 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=203826 |
| CHEMBL1222250 | DEXTROSE | 1971 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=016694 |
| CHEMBL1230314 | ESTETROL ANHYDROUS | 2026 (EU) | 2021 | https://www.ema.europa.eu/en/medicines/human/EPAR/fylrevy |
| CHEMBL1235452 | SULFUR | 1940 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=002918 |
| CHEMBL1237022 | TOCILIZUMAB | 2009 (EU) | 2005 | https://www.ema.europa.eu/en/medicines/human/EPAR/roactemra |
| CHEMBL1289 | HALOPROGIN | 1971 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=016942 |
| CHEMBL135 | ESTRADIOL | 1954 (US) | 1975 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=009402 |
| CHEMBL1353 | SODIUM BICARBONATE | 1986 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=019443 |
| CHEMBL1354 | SODIUM ACETATE | 1983 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=018893 |
| CHEMBL1357 | SODIUM LACTATE | 1971 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=016692 |
| CHEMBL1364144 | METHYLPREDNISOLONE ACETATE | 1957 (US) | 1959 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=011153 |
| CHEMBL1389 | LEVONORGESTREL | 1990 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=019897 |
| CHEMBL1410 | NONOXYNOL 9 | 1963 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=014349 |
| CHEMBL1457 | HYDROCODONE | 2013 (US) | 1943 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202880 |
| CHEMBL1497 | BETAMETHASONE VALERATE | 1961 (US) | 1967 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=012657 |
| CHEMBL1504 | TRIAMCINOLONE ACETONIDE | 1958 (US) | 1960 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=011601 |
| CHEMBL1509 | DROSPIRENONE | 2019 (US) | 2001 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=211367 |
| CHEMBL1511 | ESTRADIOL VALERATE | 1954 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=009402 |
| CHEMBL1531 | ETONOGESTREL | 2006 (US) | 2001 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=021529 |
| CHEMBL1550 | PHYTONADIONE | 1955 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=010104 |
| CHEMBL1576 | ETHINAMATE | 1955 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=009750 |
| CHEMBL1590 | PSEUDOEPHEDRINE | 1975 (US) | 1963 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017603 |
| CHEMBL1615487 | IODOXAMIC ACID | 1981 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=018076 |
| CHEMBL1622 | FOLIC ACID | 1947 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=006135 |
| CHEMBL1624 | LEVOTHYROXINE | 2000 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=021210 |
| CHEMBL1644695 | SODIUM IODIDE | 1957 (US) | 1976 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=010929 |
| CHEMBL1682 | SORBITOL | 1978 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=016741 |
| CHEMBL1683 | HYDROCORTISONE BUTYRATE | 1951 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=008228 |
| CHEMBL1751 | DIGOXIN | 1954 (US) | 1975 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=009330 |
| CHEMBL1796998 | SULFUR HEXAFLUORIDE | 2014 (US) | 2001 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=203684 |
| CHEMBL1863513 | INGENOL MEBUTATE | 2012 (US) | 2010 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202833 |
| CHEMBL196 | ASCORBIC ACID | 2017 (US) | 1985 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=209112 |
| CHEMBL1963681 | AVANAFIL | 2012 (US) | 2011 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202276 |
| CHEMBL2021423 | MAGNESIUM SULFATE ANHYDROUS | 1986 (US) | 1981 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=019316 |
| CHEMBL204656 | ELVITEGRAVIR | 2013 (EU) | 2012 | https://www.ema.europa.eu/en/medicines/human/EPAR/vitekta |
| CHEMBL2048484 | CANAGLIFLOZIN ANHYDROUS | 2013 (US) | 2011 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=204042 |
| CHEMBL2079130 | VONOPRAZAN | 2023 (US) | 2022 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=215151 |
| CHEMBL2095208 | COBICISTAT | 2013 (EU) | 2012 | https://www.ema.europa.eu/en/medicines/human/EPAR/tybost |
| CHEMBL2095222 | OCRIPLASMIN | 2012 (US) | 2010 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=125422 |
| CHEMBL2096634 | SODIUM CHROMATE CR 51 | 1971 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=016708 |
| CHEMBL2096656 | TECHNETIUM TC 99M PENTETATE | 1974 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017264 |
| CHEMBL2097081 | NITROPRUSSIDE | 1974 (US) | 1981 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017546 |
| CHEMBL21 | SULFANILAMIDE | 1965 (US) | 1985 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=006530 |
| CHEMBL2103737 | HYDROXOCOBALAMIN | 2006 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=022041 |
| CHEMBL2103873 | MACITENTAN | 2013 (US) | 2010 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=204410 |
| CHEMBL2107360 | PALIPERIDONE PALMITATE | 2006 (US) | 2009 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=021999 |
| CHEMBL2107797 | NORGESTREL | 1973 (US) | 1968 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017031 |
| CHEMBL2107825 | TENOFOVIR ALAFENAMIDE | 2016 (US) | 2015 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=208464 |
| CHEMBL2108175 | HUMAN COAGULATION FACTOR VIII | 1974 (US) | 2013 | https://purplebooksearch.fda.gov/advanced-search?query=101130 |
| CHEMBL2108709 | COLLAGENASE CLOSTRIDIUM HISTOLYTICUM | 1965 (US) | 2010 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=101995 |
| CHEMBL2108738 | NIVOLUMAB | 2014 (US) | 2015 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=125554 |
| CHEMBL2108931 | CRISANTASPASE | 2021 (US) | 2023 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=761179 |
| CHEMBL2108989 | ASPARAGINASE | 1978 (US) | 1994 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=101063 |
| CHEMBL22 | TRIMETHOPRIM | 1980 (US) | 1973 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017943 |
| CHEMBL2403238 | CABOTEGRAVIR | 2020 (EU) | 2021 | https://www.ema.europa.eu/en/medicines/human/EPAR/vocabria |
| CHEMBL243712 | AMISULPRIDE | 2020 (US) | 1986 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=209510 |
| CHEMBL25 | ASPIRIN | 1965 (US) | 1950 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=016030 |
| CHEMBL262777 | VANCOMYCIN | 1986 (US) | 1964 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=050606 |
| CHEMBL267345 | AMPHOTERICIN B | 1965 (US) | 1964 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=050313 |
| CHEMBL29 | PENICILLIN G | 1951 (US) | 1947 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=050126 |
| CHEMBL3039520 | LASMIDITAN | 2019 (US) | 2020 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=211280 |
| CHEMBL31 | GATIFLOXACIN | 2003 (US) | 1999 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=021493 |
| CHEMBL3137312 | DASABUVIR | 2015 (EU) | 2014 | https://www.ema.europa.eu/en/medicines/human/EPAR/exviera |
| CHEMBL3184512 | CLINDAMYCIN PHOSPHATE | 1970 (US) | 1972 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=050162 |
| CHEMBL3301574 | TISAGENLECLEUCEL | 2017 (US) | 2018 | https://purplebooksearch.fda.gov/advanced-search?query=125646 |
| CHEMBL3545367 | LEMBOREXANT | 2019 (US) | 2020 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=212028 |
| CHEMBL3707275 | VORETIGENE NEPARVOVEC | 2017 (US) | 2018 | https://purplebooksearch.fda.gov/advanced-search?query=125610 |
| CHEMBL3707310 | LOTILANER | 2023 (US) | 2017 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=217603 |
| CHEMBL386630 | TESTOSTERONE | 1953 (US) | 1972 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=009165 |
| CHEMBL389621 | HYDROCORTISONE | 1951 (US) | 1952 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=008228 |
| CHEMBL3989751 | NEOMYCIN | 2009 (US) | 1957 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=050285 |
| CHEMBL3989949 | CENOBAMATE | 2019 (US) | 2020 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=212839 |
| CHEMBL3989989 | AXICABTAGENE CILOLEUCEL | 2017 (US) | 2018 | https://purplebooksearch.fda.gov/advanced-search?query=125643 |
| CHEMBL405 | AMPHETAMINE | 2016 (US) | 1955 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=204326 |
| CHEMBL4297240 | ONASEMNOGENE ABEPARVOVEC | 2019 (US) | 2020 | https://purplebooksearch.fda.gov/advanced-search?query=125694 |
| CHEMBL4297873 | OCTOCOG ALFA | 1992 (US) | 2000 | https://purplebooksearch.fda.gov/advanced-search?query=103375 |
| CHEMBL4297945 | EFMOROCTOCOG ALFA | 2014 (US) | 2015 | https://purplebooksearch.fda.gov/advanced-search?query=125487 |
| CHEMBL4297951 | COAGULATION FACTOR X HUMAN | 2015 (US) | 2016 | https://purplebooksearch.fda.gov/advanced-search?query=125506 |
| CHEMBL4297955 | FOLLITROPIN | 1997 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=020378 |
| CHEMBL4297986 | COAGULATION FACTOR IX HUMAN | 1990 (US) | 2001 | https://purplebooksearch.fda.gov/advanced-search?query=103249 |
| CHEMBL4298054 | STEM BROMELAIN | 2022 (US) | 2012 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=761192 |
| CHEMBL4303060 | MELPHALAN FLUFENAMIDE | 2022 (EU) | 2021 | https://www.ema.europa.eu/en/medicines/human/EPAR/pepaxti |
| CHEMBL442 | ERGOTAMINE | 1960 (US) | 1948 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=012102 |
| CHEMBL443 | SULFAMETHOXAZOLE | 1965 (US) | 1973 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=013664 |
| CHEMBL451887 | CARFILZOMIB | 2012 (US) | 2009 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202714 |
| CHEMBL453 | SULFISOXAZOLE | 1948 (US) | 1971 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=006525 |
| CHEMBL455 | SULFACETAMIDE | 1946 (US) | 1945 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=005963 |
| CHEMBL4594584 | ANTIHEMOPHILIC FACTOR, PEGYLATED (MW 20000) HUMAN SEQUENCE RECOMBINANT | 2015 (US) | 2018 | https://purplebooksearch.fda.gov/advanced-search?query=125566 |
| CHEMBL4594603 | LONOCTOCOG ALFA | 2016 (US) | 2017 | https://purplebooksearch.fda.gov/advanced-search?query=125591 |
| CHEMBL46286 | OMACETAXINE MEPESUCCINATE | 2012 (US) | 2009 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=203585 |
| CHEMBL463 | AMINOHIPPURIC ACID | 1944 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=005619 |
| CHEMBL4650246 | BIRCH TRITERPENES | 2023 (US) | 2016 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=215064 |
| CHEMBL4650299 | HEPARIN | 1939 (US) | 2023 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=000552 |
| CHEMBL468 | THALIDOMIDE | 1998 (US) | 1956 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=020785 |
| CHEMBL4802224 | FERRIC OXYHYDROXIDE | 2013 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=205109 |
| CHEMBL485 | CODEINE | 2009 (US) | 1952 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=022402 |
| CHEMBL494753 | ESTRONE SULFURIC ACID | 1941 (US) | 1977 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=003977 |
| CHEMBL505 | CHLORPHENIRAMINE | 1949 (US) | 1950 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=006921 |
| CHEMBL5095451 | ETRANACOGENE DEZAPARVOVEC | 2022 (US) | 2023 | https://purplebooksearch.fda.gov/advanced-search?query=125772 |
| CHEMBL517712 | ATROPINE | 1973 (US) | 1960 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017106 |
| CHEMBL524 | METHOXAMINE | 1949 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=006772 |
| CHEMBL525610 | TERIPARATIDE | 1987 (US) | 2002 | https://www.accessdata.fda.gov/scripts/opdlisting/oopd/detailedIndex.cfm?cfgridkey=14486 |
| CHEMBL5314341 | GLUCAGON | 1960 (US) | 1998 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=012122 |
| CHEMBL5314349 | SEVELAMER | 1998 (US) | 2007 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=020926 |
| CHEMBL5315078 | EPTACOG BETA (ACTIVATED) | 2020 (US) | 2022 | https://purplebooksearch.fda.gov/advanced-search?query=125641 |
| CHEMBL5315087 | PROTEIN C CONCENTRATE (HUMAN) | 2007 (US) | 2001 | https://purplebooksearch.fda.gov/advanced-search?query=125234 |
| CHEMBL5315092 | AUTOLOGOUS CULTURED CHONDROCYTES | 1997 (US) | 2009 | https://purplebooksearch.fda.gov/advanced-search?query=103661 |
| CHEMBL539 | ACETIC ACID | 1960 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=012179 |
| CHEMBL545 | ALCOHOL | 2018 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=207987 |
| CHEMBL573 | NIACIN | 1957 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=011073 |
| CHEMBL582 | ISOPROPYL ALCOHOL | 2019 (US) | 2000 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=210872 |
| CHEMBL592 | LEVORPHANOL | 1953 (US) | 1991 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=008719 |
| CHEMBL612 | DEXTROAMPHETAMINE | 1976 (US) | 1955 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017078 |
| CHEMBL61593 | CYCLOTHIAZIDE | 1963 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=013157 |
| CHEMBL646 | TRIAZOLAM | 1982 (US) | 1978 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017892 |
| CHEMBL648 | CYCLIZINE | 1954 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=009495 |
| CHEMBL656 | OXYCODONE | 1998 (US) | 1950 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=020932 |
| CHEMBL6622 | ISOSORBIDE DINITRATE | 1959 (US) | 1986 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=012093 |
| CHEMBL679 | EPINEPHRINE | 1951 (US) | 1965 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=007942 |
| CHEMBL691 | ETHINYL ESTRADIOL | 1943 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=005292 |
| CHEMBL698 | TETRACAINE | 2016 (US) | 2005 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=208135 |
| CHEMBL70418 | CLOBAZAM | 2011 (US) | 2005 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202067 |
| CHEMBL770 | TOLAZOLINE | 1948 (US) | 1985 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=006403 |
| CHEMBL773 | GLYCINE | 1976 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=017633 |
| CHEMBL782 | TOLBUTAMIDE | 1957 (US) | 1961 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=010670 |
| CHEMBL797 | PHENSUXIMIDE | 1953 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=008855 |
| CHEMBL866 | MYCOPHENOLIC ACID | 1995 (US) | 2004 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=050722 |
| CHEMBL87493 | FENFLURAMINE | 2020 (US) | 1963 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=212102 |
| CHEMBL908 | CHLORPROTHIXENE | 1962 (US) | 1967 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=012487 |
| CHEMBL977 | HYDROCORTISONE HEMISUCCINATE ANHYDROUS | 1951 (US) | 1955 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=008228 |
| CHEMBL985 | UREA | 1966 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=012154 |
| CHEMBL986 | RETINOL | 1949 (US) | 1982 | https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=006823 |

</details>

<details><summary>ChEMBL has no year, or medicine not in ChEMBL (106 rows)</summary>

| Medicine | Name | Moonlight year (region) | Why |
|---|---|---|---|
| CHEMBL1016 | CANDESARTAN | 1998 (US) | ChEMBL has no year |
| CHEMBL1201361 | ALCLOMETASONE | 1982 (US) | ChEMBL has no year |
| CHEMBL1201362 | CLOBETASOL | 1985 (US) | ChEMBL has no year |
| CHEMBL1201396 | FLUTICASONE | 1990 (US) | ChEMBL has no year |
| CHEMBL1201544 | IRON DEXTRAN | 1957 (US) | ChEMBL has no year |
| CHEMBL1201606 | IBRITUMOMAB TIUXETAN | 2002 (US) | ChEMBL has no year |
| CHEMBL1201779 | BENZYLPENICILLOYL POLYLYSINE | 1974 (US) | ChEMBL has no year |
| CHEMBL1234579 | NITROUS OXIDE | 2013 (US) | ChEMBL has no year |
| CHEMBL1237024 | SIPULEUCEL-T | 2010 (US) | ChEMBL has no year |
| CHEMBL1255653 | SEPIAPTERIN | 2025 (US) | ChEMBL has no year |
| CHEMBL1257051 | TEDIZOLID | 2014 (US) | ChEMBL has no year |
| CHEMBL1499 | CORTISONE | 1950 (US) | ChEMBL has no year |
| CHEMBL1516 | OLMESARTAN | 2002 (US) | ChEMBL has no year |
| CHEMBL1568 | FLUDARABINE | 1991 (US) | ChEMBL has no year |
| CHEMBL1575 | ESTRAMUSTINE | 1981 (US) | ChEMBL has no year |
| CHEMBL1579 | PARAMETHASONE | 1961 (US) | ChEMBL has no year |
| CHEMBL1586 | BECLOMETHASONE | 1976 (US) | ChEMBL has no year |
| CHEMBL1697785 | BETAMETHASONE BUTYRATE PROPIONATE | 1961 (US) | ChEMBL has no year |
| CHEMBL1743073 | SOTATERCEPT | 2024 (US) | ChEMBL has no year |
| CHEMBL1800159 | RELUGOLIX | 2020 (US) | ChEMBL has no year |
| CHEMBL20835 | ACECLIDINE | 2025 (US) | ChEMBL has no year |
| CHEMBL2103846 | ULIPRISTAL | 2009 (EU) | ChEMBL has no year |
| CHEMBL2104906 | NANDROLONE CYCLOTATE | 1959 (US) | ChEMBL has no year |
| CHEMBL2107486 | TEBIPENEM PIVOXIL | 2026 (US) | ChEMBL has no year |
| CHEMBL2107826 | VIBEGRON | 2020 (US) | ChEMBL has no year |
| CHEMBL2107856 | IMETELSTAT | 2024 (US) | ChEMBL has no year |
| CHEMBL2107875 | PATIROMER | 2015 (US) | ChEMBL has no year |
| CHEMBL2107909 | RABIES VACCINE | 1997 (US) | ChEMBL has no year |
| CHEMBL2108396 | DEFIBROTIDE | 2013 (EU) | ChEMBL has no year |
| CHEMBL2108574 | ANTITHROMBIN III HUMAN | 1991 (US) | ChEMBL has no year |
| CHEMBL2108822 | TYPHOID VI POLYSACCHARIDE VACCINE | 2000 (US) | ChEMBL has no year |
| CHEMBL2108905 | BCG VACCINE | 1989 (US) | ChEMBL has no year |
| CHEMBL2109042 | INFLUENZA VIRUS VACCINE | 1998 (US) | ChEMBL has no year |
| CHEMBL2109072 | FIBRINOGEN, HUMAN | 1947 (US) | ChEMBL has no year |
| CHEMBL2109201 | MUMPS VIRUS VACCINE LIVE | 1967 (US) | ChEMBL has no year |
| CHEMBL2109427 | ZOLBETUXIMAB | 2024 (US) | ChEMBL has no year |
| CHEMBL2109636 | VILOBELIMAB | 2025 (EU) | ChEMBL has no year |
| CHEMBL2141296 | IXAZOMIB | 2015 (US) | ChEMBL has no year |
| CHEMBL254328 | ABIRATERONE | 2011 (US) | ChEMBL has no year |
| CHEMBL315985 | ESLICARBAZEPINE | 2009 (EU) | ChEMBL has no year |
| CHEMBL325041 | BORTEZOMIB | 2003 (US) | ChEMBL has no year |
| CHEMBL3301572 | NUSINERSEN | 2016 (US) | ChEMBL has no year |
| CHEMBL3301800 | CEFPROZIL | 1991 (US) | ChEMBL has no year |
| CHEMBL3317856 | GEPOTIDACIN | 2025 (US) | ChEMBL has no year |
| CHEMBL3544994 | VOLANESORSEN | 2019 (EU) | ChEMBL has no year |
| CHEMBL3702854 | RILZABRUTINIB | 2025 (US) | ChEMBL has no year |
| CHEMBL3707312 | ETRIPAMIL | 2025 (US) | ChEMBL has no year |
| CHEMBL3707322 | LETIBOTULINUMTOXINA | 2024 (US) | ChEMBL has no year |
| CHEMBL3900409 | BRENSOCATIB | 2025 (US) | ChEMBL has no year |
| CHEMBL3989987 | PATISIRAN | 2018 (US) | ChEMBL has no year |
| CHEMBL3990033 | INCLISIRAN | 2020 (EU) | ChEMBL has no year |
| CHEMBL3990039 | MARSTACIMAB | 2024 (US) | ChEMBL has no year |
| CHEMBL408350 | EDOTREOTIDE | 2016 (EU) | ChEMBL has no year |
| CHEMBL409153 | ISAVUCONAZOLE | 2015 (EU) | ChEMBL has no year |
| CHEMBL41632 | TIRATRICOL | 2025 (EU) | ChEMBL has no year |
| CHEMBL4297236 | LISOCABTAGENE MARALEUCEL | 2021 (US) | ChEMBL has no year |
| CHEMBL4297245 | DONANEMAB | 2024 (US) | ChEMBL has no year |
| CHEMBL4297310 | DORDAVIPRONE | 2025 (US) | ChEMBL has no year |
| CHEMBL4297507 | DELGOCITINIB | 2024 (EU) | ChEMBL has no year |
| CHEMBL4297711 | BULEVIRTIDE | 2020 (EU) | ChEMBL has no year |
| CHEMBL4297729 | COSIBELIMAB | 2024 (US) | ChEMBL has no year |
| CHEMBL4297731 | COPPER HISTIDINE | 2026 (US) | ChEMBL has no year |
| CHEMBL4297741 | DASIGLUCAGON | 2021 (US) | ChEMBL has no year |
| CHEMBL4297754 | FITUSIRAN | 2025 (US) | ChEMBL has no year |
| CHEMBL4297760 | GIVOSIRAN | 2019 (US) | ChEMBL has no year |
| CHEMBL4297770 | INOTERSEN | 2018 (US) | ChEMBL has no year |
| CHEMBL4297779 | LUMASIRAN | 2020 (US) | ChEMBL has no year |
| CHEMBL4297794 | NEMOLIZUMAB | 2024 (US) | ChEMBL has no year |
| CHEMBL4297939 | DATOPOTAMAB DERUXTECAN | 2025 (US) | ChEMBL has no year |
| CHEMBL4297953 | ANTI-INHIBITOR COAGULANT COMPLEX | 1979 (US) | ChEMBL has no year |
| CHEMBL4298025 | ZENOCUTUZUMAB | 2024 (US) | ChEMBL has no year |
| CHEMBL4298084 | ODRONEXTAMAB | 2024 (EU) | ChEMBL has no year |
| CHEMBL4298207 | ZILUCOPLAN | 2023 (US) | ChEMBL has no year |
| CHEMBL431770 | ISTRADEFYLLINE | 2019 (US) | ChEMBL has no year |
| CHEMBL4483575 | REMIBRUTINIB | 2025 (US) | ChEMBL has no year |
| CHEMBL4594284 | PADELIPORFIN | 2017 (EU) | ChEMBL has no year |
| CHEMBL4594310 | NIPOCALIMAB | 2025 (US) | ChEMBL has no year |
| CHEMBL4594316 | CROVALIMAB | 2024 (US) | ChEMBL has no year |
| CHEMBL4594326 | APITEGROMAB | 2026 (US) | ChEMBL has no year |
| CHEMBL4594334 | EPLONTERSEN | 2023 (US) | ChEMBL has no year |
| CHEMBL4594550 | SERPLULIMAB | 2025 (EU) | ChEMBL has no year |
| CHEMBL4594608 | AXATILIMAB | 2024 (US) | ChEMBL has no year |
| CHEMBL4594614 | SIBEPRENLIMAB | 2025 (US) | ChEMBL has no year |
| CHEMBL4650235 | DONIDALORSEN | 2025 (US) | ChEMBL has no year |
| CHEMBL4650244 | NEDOSIRAN | 2023 (US) | ChEMBL has no year |
| CHEMBL4650256 | ZANIDATAMAB | 2024 (US) | ChEMBL has no year |
| CHEMBL4650438 | OLEZARSEN | 2024 (US) | ChEMBL has no year |
| CHEMBL4650469 | DEPEMOKIMAB | 2025 (US) | ChEMBL has no year |
| CHEMBL4761468 | AUMOLERTINIB | 2026 (EU) | ChEMBL has no year |
| CHEMBL4802157 | ELINZANETANT | 2025 (US) | ChEMBL has no year |
| CHEMBL4847050 | AFICAMTEN | 2025 (US) | ChEMBL has no year |
| CHEMBL507361 | MIRDAMETINIB | 2025 (US) | ChEMBL has no year |
| CHEMBL5095030 | MOTIXAFORTIDE | 2023 (US) | ChEMBL has no year |
| CHEMBL5095183 | IMLUNESTRANT | 2025 (US) | ChEMBL has no year |
| CHEMBL5095202 | VIMSELTINIB | 2025 (US) | ChEMBL has no year |
| CHEMBL5095248 | SEBETRALSTAT | 2025 (US) | ChEMBL has no year |
| CHEMBL5095292 | TARLATAMAB | 2024 (US) | ChEMBL has no year |
| CHEMBL5095373 | LINVOSELTAMAB | 2025 (US) | ChEMBL has no year |
| CHEMBL5183847 | ENSITRELVIR | 2026 (US) | ChEMBL has no year |
| CHEMBL5267842 | PALTUSOTINE | 2025 (US) | ChEMBL has no year |
| CHEMBL5314544 | TEGOMIL FUMARATE | 2025 (EU) | ChEMBL has no year |
| CHEMBL57242 | AZILSARTAN | 2011 (US) | ChEMBL has no year |
| CHEMBL6068573 | AVACINCAPTAD PEGOL | 2023 (US) | ChEMBL has no year |
| CHEMBL757 | NANDROLONE | 1959 (US) | ChEMBL has no year |
| CHEMBL90593 | PRASTERONE | 2016 (US) | ChEMBL has no year |
| CHEMBL9194 | ATRASENTAN | 2025 (US) | ChEMBL has no year |

</details>

<details><summary>Main Approved cards: any difference (includes ChEMBL has a year but Moonlight has no entry) (76 rows)</summary>

| Disease | Medicine | Name | Moonlight year | ChEMBL year | What |
|---|---|---|---|---|---|
| depressive disorder | CHEMBL86304 | Moclobemide | none | 1990 | ChEMBL has a year, Moonlight has no entry |
| depressive disorder | CHEMBL14370 | Reboxetine | none | 1997 | ChEMBL has a year, Moonlight has no entry |
| asthma | CHEMBL1586 | Beclomethasone | 1976 | none | Moonlight has a year, ChEMBL has none |
| asthma | CHEMBL1200538 | Betamethasone Acetate | 1961 | 1965 | different year |
| asthma | CHEMBL1201465 | Chymotrypsin | none | 1959 | ChEMBL has a year, Moonlight has no entry |
| asthma | CHEMBL428880 | Cromolyn | none | 1982 | ChEMBL has a year, Moonlight has no entry |
| asthma | CHEMBL4650469 | Depemokimab | 2025 | none | Moonlight has a year, ChEMBL has none |
| asthma | CHEMBL1201302 | Dexamethasone Phosphoric Acid | 1958 | 1959 | different year |
| asthma | CHEMBL679 | Epinephrine | 1951 | 1965 | different year |
| asthma | CHEMBL1200774 | Fluprednisolone | none | 1982 | ChEMBL has a year, Moonlight has no entry |
| asthma | CHEMBL389621 | Hydrocortisone | 1951 | 1952 | different year |
| asthma | CHEMBL977 | Hydrocortisone Hemisuccinate Anhydrous | 1951 | 1955 | different year |
| asthma | CHEMBL1201213 | Isoetharine | none | 1979 | ChEMBL has a year, Moonlight has no entry |
| asthma | CHEMBL1201096 | Krypton Kr 81M | 1980 | 1982 | different year |
| asthma | CHEMBL689 | Mannitol | none | 1982 | ChEMBL has a year, Moonlight has no entry |
| asthma | CHEMBL256087 | Menthol | none | 2008 | ChEMBL has a year, Moonlight has no entry |
| asthma | CHEMBL1364144 | Methylprednisolone Acetate | 1957 | 1959 | different year |
| asthma | CHEMBL1201265 | Methylprednisolone Hemisuccinate | 1957 | 1959 | different year |
| asthma | CHEMBL21333 | Pranlukast | none | 1995 | ChEMBL has a year, Moonlight has no entry |
| asthma | CHEMBL1201231 | Prednisolone Phosphoric Acid | 1955 | 1973 | different year |
| asthma | CHEMBL1201273 | Protokylol | none | 1982 | ChEMBL has a year, Moonlight has no entry |
| asthma | CHEMBL1504 | Triamcinolone Acetonide | 1958 | 1960 | different year |
| asthma | CHEMBL1187833 | Umeclidinium | 2014 | 2013 | different year |
| asthma | CHEMBL1198857 | Vilanterol | none | 2013 | ChEMBL has a year, Moonlight has no entry |
| epilepsy | CHEMBL3989949 | Cenobamate | 2019 | 2020 | different year |
| epilepsy | CHEMBL70418 | Clobazam | 2011 | 2005 | different year |
| epilepsy | CHEMBL315985 | Eslicarbazepine | 2009 | none | Moonlight has a year, ChEMBL has none |
| epilepsy | CHEMBL87493 | Fenfluramine | 2020 | 1963 | different year |
| epilepsy | CHEMBL450 | Metharbital | none | 1982 | ChEMBL has a year, Moonlight has no entry |
| epilepsy | CHEMBL797 | Phensuximide | 1953 | 1982 | different year |
| type 2 diabetes mellitus | CHEMBL857 | Biotin | none | 1985 | ChEMBL has a year, Moonlight has no entry |
| type 2 diabetes mellitus | CHEMBL2048484 | Canagliflozin Anhydrous | 2013 | 2011 | different year |
| type 2 diabetes mellitus | CHEMBL2110563 | Cyanocobalamin | none | 1982 | ChEMBL has a year, Moonlight has no entry |
| type 2 diabetes mellitus | CHEMBL1622 | Folic Acid | 1947 | 1982 | different year |
| type 2 diabetes mellitus | CHEMBL2018096 | Ipragliflozin | none | 2013 | ChEMBL has a year, Moonlight has no entry |
| type 2 diabetes mellitus | CHEMBL2105762 | Omarigliptin | none | 2015 | ChEMBL has a year, Moonlight has no entry |
| type 2 diabetes mellitus | CHEMBL1364 | Pyridoxine | none | 1982 | ChEMBL has a year, Moonlight has no entry |
| type 2 diabetes mellitus | CHEMBL782 | Tolbutamide | 1957 | 1961 | different year |
| type 2 diabetes mellitus | CHEMBL925 | Tyrosine | none | 1982 | ChEMBL has a year, Moonlight has no entry |
| type 2 diabetes mellitus | CHEMBL476960 | Voglibose | none | 1994 | ChEMBL has a year, Moonlight has no entry |
| Parkinson disease | CHEMBL660 | Amantadine | none | 1968 | ChEMBL has a year, Moonlight has no entry |
| Parkinson disease | CHEMBL517712 | Atropine | 1973 | 1960 | different year |
| Parkinson disease | CHEMBL1201236 | Carbidopa Anhydrous | 1977 | 1975 | different year |
| Parkinson disease | CHEMBL1201227 | Cycrimine | 1953 | 1982 | different year |
| Parkinson disease | CHEMBL1206 | Ethopropazine | none | 1982 | ChEMBL has a year, Moonlight has no entry |
| Parkinson disease | CHEMBL4594379 | Foslevodopa | none | 2024 | ChEMBL has a year, Moonlight has no entry |
| Parkinson disease | CHEMBL431770 | Istradefylline | 2019 | none | Moonlight has a year, ChEMBL has none |
| Parkinson disease | CHEMBL1201342 | Methixene | none | 1982 | ChEMBL has a year, Moonlight has no entry |
| pneumonia | CHEMBL196 | Ascorbic Acid | 2017 | 1985 | different year |
| pneumonia | CHEMBL1689063 | Avibactam | none | 2015 | ChEMBL has a year, Moonlight has no entry |
| pneumonia | CHEMBL1200558 | Bacitracin | none | 1948 | ChEMBL has a year, Moonlight has no entry |
| pneumonia | CHEMBL766 | Cilastatin | none | 1985 | ChEMBL has a year, Moonlight has no entry |
| pneumonia | CHEMBL777 | Clavulanic Acid | none | 1984 | ChEMBL has a year, Moonlight has no entry |
| pneumonia | CHEMBL3184512 | Clindamycin Phosphate | 1970 | 1972 | different year |
| pneumonia | CHEMBL1201302 | Dexamethasone Phosphoric Acid | 1958 | 1959 | different year |
| pneumonia | CHEMBL215303 | Garenoxacin | none | 2007 | ChEMBL has a year, Moonlight has no entry |
| pneumonia | CHEMBL389621 | Hydrocortisone | 1951 | 1952 | different year |
| pneumonia | CHEMBL148 | Imipenem Anhydrous | none | 1985 | ChEMBL has a year, Moonlight has no entry |
| pneumonia | CHEMBL372795 | Streptomycin | none | 1946 | ChEMBL has a year, Moonlight has no entry |
| pneumonia | CHEMBL404 | Tazobactam | none | 1993 | ChEMBL has a year, Moonlight has no entry |
| pneumonia | CHEMBL2107486 | Tebipenem Pivoxil | 2026 | none | Moonlight has a year, ChEMBL has none |
| pneumonia | CHEMBL3317857 | Vaborbactam | none | 2017 | ChEMBL has a year, Moonlight has no entry |
| pneumonia | CHEMBL262777 | Vancomycin | 1986 | 1964 | different year |
| rheumatoid arthritis | CHEMBL1201823 | Abatacept | 2005 | 2006 | different year |
| rheumatoid arthritis | CHEMBL1201302 | Dexamethasone Phosphoric Acid | 1958 | 1959 | different year |
| rheumatoid arthritis | CHEMBL389621 | Hydrocortisone | 1951 | 1952 | different year |
| rheumatoid arthritis | CHEMBL582 | Isopropyl Alcohol | 2019 | 2000 | different year |
| rheumatoid arthritis | CHEMBL1364144 | Methylprednisolone Acetate | 1957 | 1959 | different year |
| rheumatoid arthritis | CHEMBL1201265 | Methylprednisolone Hemisuccinate | 1957 | 1959 | different year |
| rheumatoid arthritis | CHEMBL3137308 | Peficitinib | none | 2019 | ChEMBL has a year, Moonlight has no entry |
| rheumatoid arthritis | CHEMBL90593 | Prasterone | 2016 | none | Moonlight has a year, ChEMBL has none |
| rheumatoid arthritis | CHEMBL1237022 | Tocilizumab | 2009 | 2005 | different year |
| rheumatoid arthritis | CHEMBL1504 | Triamcinolone Acetonide | 1958 | 1960 | different year |
| pulmonary arterial hypertension | CHEMBL2103873 | Macitentan | 2013 | 2010 | different year |
| pulmonary arterial hypertension | CHEMBL1743073 | Sotatercept | 2024 | none | Moonlight has a year, ChEMBL has none |
| acute myeloid leukemia | CHEMBL1201506 | Gemtuzumab Ozogamicin | 2017 | 2000 | different year |

</details>

## 3. Withdrawn

| Medicine families on the pages (2502) | Count |
|---|---|
| Open Targets not withdrawn | ChEMBL flag 0 | ChEMBL warning 0 | 2494 |
| Open Targets withdrawn | ChEMBL flag 1 | ChEMBL warning 1 | 8 |

Withdrawn by Moonlight's own rule over Open Targets' warnings: 8. Withdrawn by ChEMBL (flag or a warning of type Withdrawn): 8. Both: 8. ChEMBL `drug_warning` rows by type (whole table): Black Box Warning 1290, Withdrawn 1014.

Warning types, medicine family by family (Open Targets: any form, its parent or tablet forms; ChEMBL: `drug_warning` rows plus the `black_box_warning` flag of `molecule_dictionary`): same warning types 2497, different warning types 5. Differences: OT () | ChEMBL ('black box warning',): 5. Form by form (3,836 forms; each form's own warning rows only): same warning types 3683, different warning types 153. The form-level differences are warnings Open Targets attaches to every form of a family while ChEMBL keeps them on one molecule; the full list is in `q3_withdrawn.json`.

| Medicine | Name | Open Targets withdrawn | ChEMBL flag | ChEMBL warning |
|---|---|---|---|---|
| CHEMBL1201506 | Gemtuzumab Ozogamicin | True | True | True |
| CHEMBL121 | Rosiglitazone | True | True | True |
| CHEMBL1324 | Tolcapone | True | True | True |
| CHEMBL157101 | Ketoconazole | True | True | True |
| CHEMBL211456 | Ephedrine | True | True | True |
| CHEMBL776 | Metaproterenol | True | True | True |
| CHEMBL87493 | Fenfluramine | True | True | True |
| CHEMBL90593 | Prasterone | True | True | True |

### `withdrawals.json` against ChEMBL

| Entry | Medicine | Name | Disease | On a page | Open Targets withdrawn | ChEMBL flag | ChEMBL withdrawn warning | ChEMBL warning types | Moonlight source |
|---|---|---|---|---|---|---|---|---|---|
| C-186 | CHEMBL4297579 | VALOCTOCOGENE ROXAPARVOVEC | MONDO_0010602 | False | None | False | False | none | https://www.biomarin.com/news/company-statements/biomarin-voluntarily-withdraws-roctavian-from-the-market/ |
| C-187 | CHEMBL1469 | Phenylbutanoic Acid | MONDO_0004976 | True | None | False | False | none | https://www.amylyx.com/news/amylyx-pharmaceuticals-announces-formal-intention-to-remove-relyvrior/albriozatm-from-the-market-provides-updates-on-access-to-therapy-pipeline-corporate-restructuring-and-strategy |
| C-188 | CHEMBL3039540 | ADUCANUMAB | MONDO_0004975 | False | None | False | False | Black Box Warning | https://www.fda.gov/drugs/accelerated-approval-program/withdrawn-non-malignant-hematological-neurological-and-other-disorder-indications-accelerated |
| C-222 | CHEMBL817 | Tolazamide | type 2 diabetes mellitus | True | False | False | False | none | https://www.federalregister.gov/documents/2009/05/19/E9-11628/novartis-pharmaceuticals-corp-et-al-withdrawal-of-approval-of-92-new-drug-applications-and-49 |
| C-223 | CHEMBL782 | Tolbutamide | type 2 diabetes mellitus | True | False | False | False | none | https://www.federalregister.gov/documents/2007/11/07/E7-21886/lederle-laboratories-et-al-withdrawal-of-approval-of-73-new-drug-applications-and-62-abbreviated-new |

<details><summary>Warning types differ by family (5 rows)</summary>

| Medicine | Name | Open Targets | ChEMBL drug_warning rows | ChEMBL black-box flag |
|---|---|---|---|---|
| CHEMBL1068 | Oxcarbazepine | none | none | True |
| CHEMBL1214124 | Perampanel | none | none | True |
| CHEMBL306700 | Viloxazine | none | none | True |
| CHEMBL33 | Levofloxacin Anhydrous | none | none | True |
| CHEMBL395091 | Esketamine | none | none | True |

</details>

<details><summary>Warning types differ by form (153 rows)</summary>

| Form | Name | Open Targets | ChEMBL |
|---|---|---|---|
| CHEMBL2111101 | PIMAVANSERIN | black box warning | none |
| CHEMBL445 | NORTRIPTYLINE | black box warning | none |
| CHEMBL623 | NEFAZODONE | black box warning, withdrawn | withdrawn |
| CHEMBL1508 | ESCITALOPRAM | black box warning | none |
| CHEMBL191 | LOSARTAN | black box warning | none |
| CHEMBL439849 | VILAZODONE | black box warning | none |
| CHEMBL894 | BUPROPION | black box warning | none |
| CHEMBL121 | ROSIGLITAZONE | black box warning, withdrawn | withdrawn |
| CHEMBL415 | CLOMIPRAMINE | black box warning | none |
| CHEMBL72 | DESIPRAMINE | black box warning | none |
| CHEMBL1089 | PHENELZINE | black box warning | none |
| CHEMBL284092 | GEPIRONE | black box warning | none |
| CHEMBL1237021 | LURASIDONE | black box warning | none |
| CHEMBL1437 | NOREPINEPHRINE | black box warning | none |
| CHEMBL2023898 | DACLATASVIR | black box warning | none |
| CHEMBL589 | ROPINIROLE | black box warning | none |
| CHEMBL621 | TRAZODONE | black box warning | none |
| CHEMBL668 | PROTRIPTYLINE | black box warning | none |
| CHEMBL259209 | MILNACIPRAN | black box warning | none |
| CHEMBL1544 | LIOTHYRONINE | black box warning | none |
| CHEMBL549 | CITALOPRAM | black box warning | none |
| CHEMBL629 | AMITRIPTYLINE | black box warning | none |
| CHEMBL814 | FLUVOXAMINE | black box warning | none |
| CHEMBL451 | CHLORDIAZEPOXIDE | black box warning | none |
| CHEMBL716 | QUETIAPINE | black box warning | none |
| CHEMBL27 | PROPRANOLOL | black box warning | none |
| CHEMBL11 | IMIPRAMINE | black box warning | none |
| CHEMBL13 | METOPROLOL | black box warning | none |
| CHEMBL809 | SERTRALINE | black box warning | none |
| CHEMBL1628227 | DOXEPIN | black box warning | none |
| CHEMBL656 | OXYCODONE | black box warning, withdrawn | black box warning |
| CHEMBL3989843 | TRANYLCYPROMINE | black box warning | none |
| CHEMBL70 | MORPHINE | black box warning | none |
| CHEMBL2104993 | VORTIOXETINE | black box warning | none |
| CHEMBL398707 | HYDROMORPHONE | black box warning | none |
| CHEMBL708 | ZIPRASIDONE | black box warning | none |
| CHEMBL641 | ATOMOXETINE | black box warning | none |
| CHEMBL37744 | ZIMELDINE | withdrawn | none |
| CHEMBL703 | SUXAMETHONIUM | black box warning | none |
| CHEMBL41 | FLUOXETINE | black box warning | none |
| CHEMBL490 | PAROXETINE | black box warning | none |
| CHEMBL2097081 | NITROPRUSSIDE | black box warning | none |
| CHEMBL1431 | METFORMIN | black box warning | none |
| CHEMBL1624 | LEVOTHYROXINE | black box warning | none |
| CHEMBL1175 | DULOXETINE | black box warning | none |
| CHEMBL595 | PIOGLITAZONE | black box warning | none |
| CHEMBL3039502 | DUVELISIB | black box warning | none |
| CHEMBL269732 | TACROLIMUS ANHYDROUS | black box warning | none |
| CHEMBL1263 | SALMETEROL | black box warning | none |
| CHEMBL4085457 | RITLECITINIB | black box warning | none |
| CHEMBL1002 | LEVOSALBUTAMOL | black box warning | none |
| CHEMBL1760 | TERBUTALINE | black box warning | none |
| CHEMBL40 | PHENOBARBITAL | black box warning, withdrawn | withdrawn |
| CHEMBL16 | PHENYTOIN | black box warning | none |
| CHEMBL87493 | FENFLURAMINE | black box warning, withdrawn | withdrawn |
| CHEMBL1005 | REMIFENTANIL | black box warning | none |
| CHEMBL1201336 | FOSPHENYTOIN | black box warning | none |
| CHEMBL134 | CLONIDINE | black box warning | none |
| CHEMBL1581 | PERINDOPRIL | black box warning | none |
| CHEMBL79 | LIDOCAINE | black box warning | none |
| CHEMBL945 | AMILORIDE | black box warning | none |
| CHEMBL578 | ENALAPRIL | black box warning | none |
| CHEMBL1464 | WARFARIN | black box warning | none |
| CHEMBL2048484 | CANAGLIFLOZIN ANHYDROUS | black box warning | none |
| CHEMBL2219536 | MIPOMERSEN | black box warning | none |
| CHEMBL2028661 | AZILSARTAN MEDOXOMIL | black box warning | none |
| CHEMBL1639 | ALISKIREN | black box warning | none |
| CHEMBL483254 | PANOBINOSTAT | black box warning | none |
| CHEMBL4297526 | REMIMAZOLAM | black box warning | none |
| CHEMBL1201772 | PRASUGREL | black box warning | none |
| CHEMBL813 | EPROSARTAN | black box warning | none |
| CHEMBL2103758 | PRAMLINTIDE | black box warning | none |
| CHEMBL255863 | NILOTINIB | black box warning | none |
| CHEMBL652 | FLECAINIDE | black box warning | none |
| CHEMBL911 | ZOLPIDEM | black box warning | none |
| CHEMBL1294 | QUINIDINE | black box warning | none |
| CHEMBL71 | CHLORPROMAZINE | black box warning | none |
| CHEMBL29 | PENICILLIN G | black box warning | none |
| CHEMBL6067485 | GENTAMICIN | black box warning | none |
| CHEMBL32 | MOXIFLOXACIN | black box warning | none |
| CHEMBL221959 | TOFACITINIB | black box warning | none |
| CHEMBL1297 | FENOPROFEN | black box warning | none |
| CHEMBL1020 | TOLMETIN | black box warning | none |
| CHEMBL1098 | BUPIVACAINE | black box warning | none |
| CHEMBL1789941 | RUXOLITINIB | black box warning | none |
| CHEMBL3622821 | UPADACITINIB | black box warning | none |
| CHEMBL501849 | SIMEPREVIR | black box warning | none |
| CHEMBL3813873 | PEXIDARTINIB | black box warning | none |
| CHEMBL178 | DAUNORUBICIN | black box warning | none |
| CHEMBL2105737 | SONIDEGIB | black box warning | none |
| CHEMBL58 | MITOXANTRONE | black box warning | none |
| CHEMBL1117 | IDARUBICIN | black box warning | none |
| CHEMBL3301622 | GILTERITINIB | black box warning | none |
| CHEMBL90555 | VINCRISTINE | black box warning | none |
| CHEMBL1171837 | PONATINIB | black box warning | none |
| CHEMBL53463 | DOXORUBICIN | black box warning | none |
| CHEMBL461101 | ELTROMBOPAG | black box warning | none |
| CHEMBL4650827 | REVUMENIB | black box warning | none |
| CHEMBL477772 | PAZOPANIB | black box warning | none |
| CHEMBL2043437 | GLASDEGIB | black box warning | none |
| CHEMBL576982 | QUIZARTINIB | black box warning | none |
| CHEMBL84 | TOPOTECAN | black box warning | none |
| CHEMBL3989908 | ENASIDENIB | black box warning | none |
| CHEMBL2105717 | CABOZANTINIB | black box warning | none |
| CHEMBL535 | SUNITINIB | black box warning | none |
| CHEMBL1200375 | EDETATE CALCIUM DISODIUM ANHYDROUS | black box warning | none |
| CHEMBL644 | TRIMIPRAMINE | black box warning | none |
| CHEMBL422 | TRIFLUOPERAZINE | black box warning | none |
| CHEMBL1201776 | TAPENTADOL | black box warning | none |
| CHEMBL21731 | MAPROTILINE | black box warning | none |
| CHEMBL827 | DEXMETHYLPHENIDATE | black box warning | none |
| CHEMBL1201201 | METHAMPHETAMINE | black box warning | none |
| CHEMBL99946 | LEVOMILNACIPRAN | black box warning | none |
| CHEMBL1201222 | LISDEXAMFETAMINE | black box warning | none |
| CHEMBL1442422 | DIBENZEPIN | withdrawn | none |
| CHEMBL273575 | NOMIFENSINE | withdrawn | none |
| CHEMBL75880 | PERHEXILINE | withdrawn | none |
| CHEMBL1115 | PYRIDOSTIGMINE | black box warning | none |
| CHEMBL1592 | QUINAPRIL | black box warning | none |
| CHEMBL1237044 | TRAMADOL | black box warning | none |
| CHEMBL1201314 | VALGANCICLOVIR | black box warning | none |
| CHEMBL447 | SECOBARBITAL | withdrawn | none |
| CHEMBL968 | FLURAZEPAM | black box warning | none |
| CHEMBL1213252 | CLORAZEPIC ACID | black box warning | none |
| CHEMBL7413 | METHOHEXITAL | black box warning | none |
| CHEMBL1291 | METIPRANOLOL | withdrawn | none |
| CHEMBL471 | SOTALOL | black box warning | none |
| CHEMBL631 | PROPAFENONE | black box warning | none |
| CHEMBL768 | ESMOLOL | withdrawn | none |
| CHEMBL509 | MECLOFENAMIC ACID | black box warning | none |
| CHEMBL506 | PRIMAQUINE | black box warning | none |
| CHEMBL442 | ERGOTAMINE | black box warning, withdrawn | none |
| CHEMBL461522 | METAMIZOLE | withdrawn | none |
| CHEMBL469 | KETOROLAC | black box warning, withdrawn | withdrawn |
| CHEMBL1077 | BROMFENAC | withdrawn | none |
| CHEMBL1287853 | FEDRATINIB | black box warning | none |
| CHEMBL481 | IRINOTECAN | black box warning | none |
| CHEMBL315838 | ENCAINIDE | withdrawn | none |
| CHEMBL558 | MEXILETINE | black box warning | none |
| CHEMBL370805 | COCAINE | black box warning | none |
| CHEMBL184412 | DRONEDARONE | black box warning | none |
| CHEMBL1075 | MORICIZINE | black box warning | none |
| CHEMBL1762 | TOCAINIDE | black box warning | none |
| CHEMBL517 | DISOPYRAMIDE | black box warning | none |
| CHEMBL640 | PROCAINAMIDE | black box warning | none |
| CHEMBL607 | MEPERIDINE | black box warning | none |
| CHEMBL790 | CHLORHEXIDINE | withdrawn | none |
| CHEMBL507870 | TELAVANCIN | black box warning | none |
| CHEMBL460 | MOLINDONE | black box warning | none |
| CHEMBL1088 | MESORIDAZINE | black box warning | none |
| CHEMBL86 | METOCLOPRAMIDE | black box warning | none |
| CHEMBL726 | FLUPHENAZINE | black box warning | none |
| CHEMBL5314354 | POLYMYXIN B | black box warning | none |

</details>

## 4. Salt families

| Form by form (Open Targets parent against ChEMBL `parent_molregno`) | Forms |
|---|---|
| same: no parent in both | 2493 |
| same parent | 698 |
| Open Targets gives no parent, ChEMBL does | 9 |

Tablet forms of each family head (2,502 families): only ChEMBL has extra forms 433, same tablet forms 2069. The 651 forms only ChEMBL lists, by what Open Targets has for them: molecule has no record in Open Targets drug_molecule 639, Open Targets lists it with the same parent, but not under the parent's childMolecules 12.

### `salt_parents.json` against ChEMBL

| Entry | Salt | Name | Hand parent | Hand parent name | ChEMBL says the salt is | Hand parent in ChEMBL | Forms ChEMBL files under the hand parent | Open Targets parent | Agrees with ChEMBL |
|---|---|---|---|---|---|---|---|---|---|
| C-278 | CHEMBL4594265 | GIVOSIRAN SODIUM | CHEMBL4297760 | Givosiran | its own parent (no salt link) | True | none | none | False |
| C-279 | CHEMBL4297536 | PATISIRAN SODIUM | CHEMBL3989987 | Patisiran | its own parent (no salt link) | True | none | none | False |
| C-280 | CHEMBL4594335 | EPLONTERSEN SODIUM | CHEMBL4594334 | Eplontersen | its own parent (no salt link) | True | none | none | False |
| C-281 | CHEMBL5095303 | VUTRISIRAN SODIUM | CHEMBL4594511 | Vutrisiran | its own parent (no salt link) | True | none | none | False |
| C-282 | CHEMBL5315048 | ZILUCOPLAN SODIUM | CHEMBL4298207 | Zilucoplan | its own parent (no salt link) | True | none | none | False |
| C-283 | CHEMBL3707226 | DEFIBROTIDE SODIUM | CHEMBL2108396 | Defibrotide | its own parent (no salt link) | True | none | none | False |
| C-284 | CHEMBL4298005 | MITIGLINIDE CALCIUM DIHYDRATE | CHEMBL471498 | Mitiglinide | its own parent (no salt link) | True | CHEMBL1603301 | none | False |
| C-285 | CHEMBL4297658 | IPRAGLIFLOZIN L-PROLINE | CHEMBL2018096 | Ipragliflozin | its own parent (no salt link) | True | none | none | False |
| C-286 | CHEMBL3545432 | IXAZOMIB CITRATE | CHEMBL2141296 | Ixazomib | its own parent (no salt link) | True | CHEMBL5171825 | none | False |
| C-287 | CHEMBL87992 | ESLICARBAZEPINE ACETATE | CHEMBL315985 | Eslicarbazepine | its own parent (no salt link) | True | none | none | False |

| Form | Name | Family on a page | Kind | Open Targets parent | ChEMBL parent |
|---|---|---|---|---|---|
| CHEMBL1201096 | KRYPTON KR 81M | CHEMBL1201096 | Open Targets gives no parent, ChEMBL does | none | CHEMBL1233877 |
| CHEMBL3833379 | SODIUM AUROTIOSULFATE | CHEMBL3833379 | Open Targets gives no parent, ChEMBL does | none | CHEMBL3990248 |
| CHEMBL3989846 | MEQUITAMIUM IODIDE | CHEMBL3989846 | Open Targets gives no parent, ChEMBL does | none | CHEMBL3990386 |
| CHEMBL4297109 | OXITROPIUM BROMIDE | CHEMBL4297109 | Open Targets gives no parent, ChEMBL does | none | CHEMBL4297364 |
| CHEMBL4297430 | BESIGLIPTIN TOSYLATE | CHEMBL4297430 | Open Targets gives no parent, ChEMBL does | none | CHEMBL4300558 |
| CHEMBL4584965 | AMMONIUM TRICHLOROTELLURATE | CHEMBL4584965 | Open Targets gives no parent, ChEMBL does | none | CHEMBL4597200 |
| CHEMBL5314918 | IKT-001PRO | CHEMBL5314918 | Open Targets gives no parent, ChEMBL does | none | CHEMBL5316157 |
| CHEMBL6067962 | SODIUM STIBOGLUCONATE | CHEMBL6067962 | Open Targets gives no parent, ChEMBL does | none | CHEMBL2365492 |
| CHEMBL6067984 | CLOFEZONE | CHEMBL6067984 | Open Targets gives no parent, ChEMBL does | none | CHEMBL6069182 |

<details><summary>Families where ChEMBL lists tablet forms Open Targets does not (433 rows)</summary>

| Family | Name | Forms only ChEMBL lists | Forms only Open Targets lists |
|---|---|---|---|
| CHEMBL1002 | LEVOSALBUTAMOL | CHEMBL3989589 | none |
| CHEMBL1008 | BEPRIDIL | CHEMBL1257078 | none |
| CHEMBL101253 | VATALANIB | CHEMBL2142861, CHEMBL75232 | none |
| CHEMBL1020 | TOLMETIN | CHEMBL1437585, CHEMBL1556918 | none |
| CHEMBL1023 | BEXAROTENE | CHEMBL5290401 | none |
| CHEMBL1024 | IFOSFAMIDE | CHEMBL342466 | none |
| CHEMBL1060 | SODIUM PHOSPHATE, DIBASIC, ANHYDROUS | CHEMBL2107560 | none |
| CHEMBL1076903 | VARENICLINE | CHEMBL5303393, CHEMBL5316216 | none |
| CHEMBL1079175 | MK-2206 | CHEMBL4635254, CHEMBL5712047 | none |
| CHEMBL1093423 | LUSEOGLIFLOZIN | CHEMBL3781004 | none |
| CHEMBL1094 | FELBAMATE | CHEMBL2130858 | none |
| CHEMBL1094966 | PIRBUTEROL | CHEMBL1997417, CHEMBL3989646 | none |
| CHEMBL1095607 | REPROTEROL | CHEMBL2104771 | none |
| CHEMBL1095777 | INDACATEROL | CHEMBL3527369 | none |
| CHEMBL1096979 | BENSERAZIDE | CHEMBL1255778 | none |
| CHEMBL110094 | MELITRACEN | CHEMBL2107109 | none |
| CHEMBL1104 | EDROPHONIUM | CHEMBL60745 | none |
| CHEMBL1114 | THEOBROMINE | CHEMBL2106653, CHEMBL2107522, CHEMBL2107523 | none |
| CHEMBL1115 | PYRIDOSTIGMINE | CHEMBL4303667 | none |
| CHEMBL1118 | DESVENLAFAXINE | CHEMBL5723329 | none |
| CHEMBL1161681 |  | CHEMBL3186418 | none |
| CHEMBL1162496 | 3-HYDROXYBUTYRIC ACID, (+/-)- | CHEMBL3973787 | none |
| CHEMBL1174 | EPTIFIBATIDE | CHEMBL4068311 | none |
| CHEMBL118 | CELECOXIB | CHEMBL1801594, CHEMBL395268 | none |
| CHEMBL1189780 | NAFAGREL | CHEMBL539495 | none |
| CHEMBL1192517 | BIFEMELANE | CHEMBL543763 | none |
| CHEMBL1198857 | VILANTEROL | CHEMBL1084647 | none |
| CHEMBL12 | DIAZEPAM | CHEMBL543191 | none |
| CHEMBL1200574 | SODIUM CHLORIDE | CHEMBL2103896 | none |
| CHEMBL1200694 | SEVOFLURANE | CHEMBL5394621 | none |
| CHEMBL1200983 | GALLIUM NITRATE | CHEMBL1697699 | none |
| CHEMBL1201 | THIOTHIXENE | CHEMBL1200902 | none |
| CHEMBL1201198 | PEMIROLAST | CHEMBL1201050 | none |
| CHEMBL1201234 | MEPHENTERMINE | CHEMBL1200996 | none |
| CHEMBL1201266 | LODOXAMIDE | CHEMBL1201175, CHEMBL3989725 | none |
| CHEMBL1201302 | DEXAMETHASONE PHOSPHORIC ACID | CHEMBL1200637 | none |
| CHEMBL1201320 | ESOMEPRAZOLE | CHEMBL2105642, CHEMBL5279304 | none |
| CHEMBL1201336 | FOSPHENYTOIN | CHEMBL5205794 | none |
| CHEMBL1201342 | METHIXENE | CHEMBL2359044 | none |
| CHEMBL1201354 | TRIDIHEXETHYL | CHEMBL2107686 | none |
| CHEMBL1201774 | SAPROPTERIN | CHEMBL1515624 | none |
| CHEMBL1204644 | FOSFOCREATINE | CHEMBL7649 | none |
| CHEMBL1205402 | OXI-4503 | CHEMBL1812039, CHEMBL94021 | none |
| CHEMBL1206833 | IRALUKAST | CHEMBL315802 | none |
| CHEMBL121 | ROSIGLITAZONE | CHEMBL1704605 | none |
| CHEMBL1213456 | NEMONOXACIN | CHEMBL1213283 | none |
| CHEMBL1215923 | BIMOSIAMOSE | CHEMBL2146099 | none |
| CHEMBL1219 | RABEPRAZOLE | CHEMBL4303515 | none |
| CHEMBL1229 | OSELTAMIVIR | CHEMBL251990, CHEMBL3183419 | none |
| CHEMBL1231160 | PEVONEDISTAT | CHEMBL2364622 | none |
| CHEMBL1231840 | CARBON MONOXIDE | CHEMBL2364719 | none |
| CHEMBL1232131 |  | CHEMBL1514715, CHEMBL1707052 | none |
| CHEMBL1232583 | INDEGLITAZAR | CHEMBL5404470 | none |
| CHEMBL1233528 | VOLASERTIB | CHEMBL2105742 | none |
| CHEMBL1236395 | TREHALOSE | CHEMBL3188936 | none |
| CHEMBL1237 |  | CHEMBL1729579 | none |
| CHEMBL12420 | N,N-DIMETHYLTRYPTAMINE | CHEMBL3183055, CHEMBL5188505, CHEMBL5200350, CHEMBL5398630 | none |
| CHEMBL1256786 | FORMOTEROL | CHEMBL1893395 | none |
| CHEMBL1263 | SALMETEROL | CHEMBL3126379 | none |
| CHEMBL127 | MEROPENEM | CHEMBL4175954 | none |
| CHEMBL1289110 | TIANEPTINE | CHEMBL2361572 | none |
| CHEMBL1289494 | TIVOZANIB | CHEMBL3426917, CHEMBL4784300 | none |
| CHEMBL1289601 | LENVATINIB | CHEMBL3527309 | none |
| CHEMBL1294 | QUINIDINE | CHEMBL1435413, CHEMBL2068675, CHEMBL2165709 | none |
| CHEMBL1297 | FENOPROFEN | CHEMBL138241, CHEMBL2068720 | none |
| CHEMBL13 | METOPROLOL | CHEMBL1200337, CHEMBL1200840, CHEMBL545787 | none |
| CHEMBL1328898 | MELEVODOPA | CHEMBL1255756 | none |
| CHEMBL1334692 | LONAZOLAC | CHEMBL2172780, CHEMBL4750052 | none |
| CHEMBL1336 | SORAFENIB | CHEMBL1760433 | none |
| CHEMBL134561 | ICLAPRIM | CHEMBL2105645 | none |
| CHEMBL1359 | ERTAPENEM | CHEMBL5314359 | none |
| CHEMBL1363 | ARFORMOTEROL | CHEMBL1200811, CHEMBL3184383, CHEMBL605993 | none |
| CHEMBL1371770 | PIRIBEDIL | CHEMBL1468572, CHEMBL1865834, CHEMBL4594075 | none |
| CHEMBL1378 | THIETHYLPERAZINE | CHEMBL1200856, CHEMBL1201074, CHEMBL1326247 | none |
| CHEMBL1382 | TOLTERODINE | CHEMBL1200871 | none |
| CHEMBL139 | DICLOFENAC | CHEMBL3350449 | none |
| CHEMBL1397 | POSACONAZOLE | CHEMBL1908108, CHEMBL4303216 | none |
| CHEMBL1397886 | LORECLEZOLE | CHEMBL2359260 | none |
| CHEMBL140 | CURCUMIN | CHEMBL1916041 | none |
| CHEMBL1404 | RANOLAZINE | CHEMBL1526084, CHEMBL537649 | none |
| CHEMBL141 | LAMIVUDINE | CHEMBL537885 | none |
| CHEMBL1420 | PRALIDOXIME | CHEMBL14577, CHEMBL2104739, CHEMBL3335073 | none |
| CHEMBL1422 | SITAGLIPTIN | CHEMBL393336, CHEMBL539077 | none |
| CHEMBL14249 | ADENOSINE TRIPHOSPHATE | CHEMBL1447572, CHEMBL2106579, CHEMBL2364734, CHEMBL2364735 | none |
| CHEMBL1430 | PENICILLAMINE | CHEMBL1469737 | none |
| CHEMBL1433 |  | CHEMBL1200567, CHEMBL1256723, CHEMBL2106418, CHEMBL2364574 | none |
| CHEMBL1437 | NOREPINEPHRINE | CHEMBL1356607, CHEMBL2130595, CHEMBL2311152, CHEMBL3248963, CHEMBL3273169, CHEMBL5087452 | none |
| CHEMBL14370 | REBOXETINE | CHEMBL2146087 | none |
| CHEMBL1440 |  | CHEMBL1201071 | none |
| CHEMBL1448 | NICLOSAMIDE | CHEMBL3794255 | none |
| CHEMBL1487 | ATORVASTATIN | CHEMBL3349878 | none |
| CHEMBL1489 | AZACITIDINE | CHEMBL3250420, CHEMBL3250421 | none |
| CHEMBL1492500 | DOTHIEPIN | CHEMBL1711280 | none |
| CHEMBL1520 | VARDENAFIL | CHEMBL1874590, CHEMBL2106480, CHEMBL5715931 | none |
| CHEMBL1527608 | DOXOFYLLINE | CHEMBL5174400, CHEMBL5183499 | none |
| CHEMBL153479 | AMBROXOL | CHEMBL1514634 | none |
| CHEMBL1538 |  | CHEMBL3185360, CHEMBL4594453, CHEMBL6068332, CHEMBL6068341 | none |
| CHEMBL1542 | AZATHIOPRINE | CHEMBL3785780, CHEMBL3785814 | none |
| CHEMBL1544 | LIOTHYRONINE | CHEMBL1356342, CHEMBL2107398 | none |
| CHEMBL1551 | URSODIOL | CHEMBL2028234 | none |
| CHEMBL1556 | INOSINE | CHEMBL1213651 | none |
| CHEMBL157138 | LISURIDE | CHEMBL1257128 | none |
| CHEMBL16 | PHENYTOIN | CHEMBL3274483, CHEMBL553532 | none |
| CHEMBL161 | CEFTRIAXONE | CHEMBL4101392 | none |
| CHEMBL1614713 | CC-401 | CHEMBL6083020 | none |
| CHEMBL1621597 | IPRATROPIUM | CHEMBL3085123 | none |
| CHEMBL1622 | FOLIC ACID | CHEMBL2107429 | none |
| CHEMBL1624 | LEVOTHYROXINE | CHEMBL3989492, CHEMBL3989736 | none |
| CHEMBL1631540 | GSK163090 | CHEMBL3215829 | none |
| CHEMBL1639 | ALISKIREN | CHEMBL1667, CHEMBL3508698, CHEMBL559358 | none |
| CHEMBL1644695 | SODIUM IODIDE | CHEMBL2105877, CHEMBL3707217 | none |
| CHEMBL1650443 | TRELAGLIPTIN | CHEMBL1650456, CHEMBL1650457 | none |
| CHEMBL167731 | PIXANTRONE | CHEMBL537394 | none |
| CHEMBL1679 | LEUCOVORIN | CHEMBL3184463, CHEMBL3707260 | none |
| CHEMBL1680 | OCTREOTIDE | CHEMBL3545066 | none |
| CHEMBL1689772 | OMADACYCLINE | CHEMBL3942449, CHEMBL3954447 | none |
| CHEMBL1697838 | GLYMIDINE | CHEMBL2103771 | none |
| CHEMBL169901 | DEBRISOQUIN | CHEMBL1255735, CHEMBL1593558, CHEMBL3527581 | none |
| CHEMBL1727 |  | CHEMBL1200366 | none |
| CHEMBL1738757 | REBASTINIB | CHEMBL2107833 | none |
| CHEMBL174 | AMPICILLIN | CHEMBL1078033, CHEMBL453388 | none |
| CHEMBL1743259 | ETOPERIDONE | CHEMBL3085482, CHEMBL4748719 | none |
| CHEMBL1747 | TOBRAMYCIN | CHEMBL1200780, CHEMBL3764429 | none |
| CHEMBL175 | DEXIBUPROFEN | CHEMBL1778537 | none |
| CHEMBL1754 | DOXAPRAM | CHEMBL1200876 | none |
| CHEMBL1757 | FOSFOMYCIN | CHEMBL1256140, CHEMBL2322189, CHEMBL3188549, CHEMBL4576729 | none |
| CHEMBL1760 | TERBUTALINE | CHEMBL1160544 | none |
| CHEMBL1764 | LEVOMEPROMAZINE | CHEMBL1725730, CHEMBL2104973 | none |
| CHEMBL1765294 | FLUPAROXAN | CHEMBL3989732 | none |
| CHEMBL177 | AMIKACIN | CHEMBL1164318, CHEMBL1879513, CHEMBL4303360 | none |
| CHEMBL1770248 | ERTUGLIFLOZIN | CHEMBL3526992 | none |
| CHEMBL1794791 | OXALOACETATE | CHEMBL3950828 | none |
| CHEMBL18132 | SR-2640 | CHEMBL5483041 | none |
| CHEMBL182066 | RADIPRODIL | CHEMBL1802037 | none |
| CHEMBL1829174 | FASIGLIFAM | CHEMBL2047159, CHEMBL2047171 | none |
| CHEMBL18442 | PLERIXAFOR | CHEMBL1788331, CHEMBL2088494, CHEMBL2311028, CHEMBL2311089, CHEMBL2373140, CHEMBL5402188 | none |
| CHEMBL1851943 | PRACINOSTAT | CHEMBL3215861 | none |
| CHEMBL1852164 | LX-2931 | CHEMBL1802099 | none |
| CHEMBL186 | CEFEPIME | CHEMBL1201736 | none |
| CHEMBL186179 | MURAGLITAZAR | CHEMBL3527055, CHEMBL557580 | none |
| CHEMBL1879463 | DACTOLISIB | CHEMBL1911126, CHEMBL3039506 | none |
| CHEMBL189963 | PALBOCICLIB | CHEMBL3962672 | none |
| CHEMBL190 |  | CHEMBL2104089, CHEMBL2107084 | none |
| CHEMBL1900528 | TIOTROPIUM | CHEMBL4440620 | none |
| CHEMBL19019 | NALTREXONE | CHEMBL4303313 | none |
| CHEMBL1908355 | TENIDAP | CHEMBL2104833 | none |
| CHEMBL1908391 | MASITINIB | CHEMBL5315058 | none |
| CHEMBL191 | LOSARTAN | CHEMBL367465 | none |
| CHEMBL192 | SILDENAFIL | CHEMBL5276310 | none |
| CHEMBL1929396 | ANAGLIPTIN | CHEMBL1929387 | none |
| CHEMBL1933349 | MK-0893 | CHEMBL2159354 | none |
| CHEMBL1938870 | MK-8245 | CHEMBL2153602 | none |
| CHEMBL1940832 | MILVETEROL | CHEMBL2107356 | none |
| CHEMBL196 | ASCORBIC ACID | CHEMBL3350399 | none |
| CHEMBL19612 | SPERMIDINE | CHEMBL1256356, CHEMBL1473196 | none |
| CHEMBL197194 | VIDOFLUDIMUS | CHEMBL5405308 | none |
| CHEMBL2 | PRAZOSIN | CHEMBL1347191 | none |
| CHEMBL20 | ACETAZOLAMIDE | CHEMBL542496 | none |
| CHEMBL2027925 | CAPESEROD | CHEMBL2022742 | none |
| CHEMBL204021 | DARAPLADIB | CHEMBL3793364 | none |
| CHEMBL2043437 | GLASDEGIB | CHEMBL2043440 | none |
| CHEMBL2048484 | CANAGLIFLOZIN ANHYDROUS | CHEMBL2103841 | none |
| CHEMBL2068839 | RISLENEMDAZ | CHEMBL2036513 | none |
| CHEMBL2097081 | NITROPRUSSIDE | CHEMBL3183086 | none |
| CHEMBL209821 | NALUZOTAN | CHEMBL2105647 | none |
| CHEMBL2103832 | PARDOPRUNOX | CHEMBL2105649 | none |
| CHEMBL2103838 | DILMAPIMOD | CHEMBL2105674 | none |
| CHEMBL2104184 | BRASOFENSINE | CHEMBL2106525 | none |
| CHEMBL2104753 | RIVOGLITAZONE | CHEMBL3526905, CHEMBL3526906, CHEMBL3527103 | none |
| CHEMBL2104993 | VORTIOXETINE | CHEMBL2204360, CHEMBL3260563 | none |
| CHEMBL2105762 | OMARIGLIPTIN | CHEMBL3234203 | none |
| CHEMBL2107360 | PALIPERIDONE PALMITATE | CHEMBL4745890 | none |
| CHEMBL2107457 | ITOPRIDE | CHEMBL2139257 | none |
| CHEMBL2107723 | ACOTIAMIDE | CHEMBL5414074 | none |
| CHEMBL2110563 | CYANOCOBALAMIN | CHEMBL2104381 | none |
| CHEMBL2110814 | DELUCEMINE | CHEMBL2106165 | none |
| CHEMBL2110816 | BUTRIPTYLINE | CHEMBL2106170 | none |
| CHEMBL2110947 | PICUMETEROL | CHEMBL3989782 | none |
| CHEMBL2111055 | TIBENELAST | CHEMBL2107210 | none |
| CHEMBL2111101 | PIMAVANSERIN | CHEMBL5177911 | none |
| CHEMBL2111113 | FOSFRUCTOSE | CHEMBL3989816, CHEMBL5483021 | none |
| CHEMBL211456 | EPHEDRINE | CHEMBL526872 | none |
| CHEMBL21333 | PRANLUKAST | CHEMBL3810125 | none |
| CHEMBL2141296 | IXAZOMIB | CHEMBL5171825 | none |
| CHEMBL2146883 | COBIMETINIB | CHEMBL3526209 | none |
| CHEMBL2147777 | TENELIGLIPTIN | CHEMBL2147708, CHEMBL5596356 | none |
| CHEMBL21536 | XANOMELINE | CHEMBL73149 | none |
| CHEMBL2158051 | XEVINAPANT | CHEMBL2158055 | none |
| CHEMBL2177736 | (REL)-P505-15 | CHEMBL5306334 | none |
| CHEMBL218166 | BIFEPRUNOX | CHEMBL2107317 | none |
| CHEMBL219916 | DOMPERIDONE | CHEMBL3436365 | none |
| CHEMBL22 | TRIMETHOPRIM | CHEMBL1430611, CHEMBL2237501, CHEMBL2237502 | none |
| CHEMBL22016 | ABLUKAST | CHEMBL2105973 | none |
| CHEMBL2216859 | NEMIRALISIB | CHEMBL4297193 | none |
| CHEMBL2218861 | QUINAGOLIDE | CHEMBL5316219 | none |
| CHEMBL2219774 | GATAPARSEN | CHEMBL2219775 | none |
| CHEMBL222813 | ZANAMIVIR | CHEMBL1673195, CHEMBL3330707, CHEMBL57705 | none |
| CHEMBL224867 | TAUROCHOLIC ACID | CHEMBL1361792 | none |
| CHEMBL225072 | PEMETREXED | CHEMBL6068335 | none |
| CHEMBL228814 | ISPINESIB | CHEMBL2347651 | none |
| CHEMBL2316582 | OLVEREMBATINIB | CHEMBL5575988 | none |
| CHEMBL2347655 | FILANESIB | CHEMBL3544920 | none |
| CHEMBL240163 | PAZUFLOXACIN | CHEMBL3764913 | none |
| CHEMBL2403108 | CERITINIB | CHEMBL4468931, CHEMBL4476089, CHEMBL4542506 | none |
| CHEMBL240624 | PRELADENANT | CHEMBL540115 | none |
| CHEMBL24828 | VANDETANIB | CHEMBL533849 | none |
| CHEMBL25 | ASPIRIN | CHEMBL2296002 | none |
| CHEMBL25336 | BISANTRENE | CHEMBL3989424 | none |
| CHEMBL256147 | TILARGININE | CHEMBL1744478, CHEMBL3217190 | none |
| CHEMBL257990 | (+)-TRANYLCYPROMINE | CHEMBL1161957, CHEMBL67391 | none |
| CHEMBL259209 | MILNACIPRAN | CHEMBL3527085 | none |
| CHEMBL263881 | LYSERGIDE | CHEMBL269421, CHEMBL463207, CHEMBL5397327, CHEMBL5408754, CHEMBL5429061 | none |
| CHEMBL267476 | LINOLEIC ACID | CHEMBL3122088, CHEMBL5095085, CHEMBL571449 | none |
| CHEMBL272980 | MOCETINOSTAT | CHEMBL481122 | none |
| CHEMBL273348 | TOSUFLOXACIN | CHEMBL104270, CHEMBL542832 | none |
| CHEMBL273481 | MUSCIMOL | CHEMBL1256363 | none |
| CHEMBL27508 | KF-17837 | CHEMBL2311150 | none |
| CHEMBL275835 | DARBUFELONE | CHEMBL109745 | none |
| CHEMBL27759 | ENTINOSTAT | CHEMBL3093129 | none |
| CHEMBL278020 | NEOSTIGMINE | CHEMBL54126 | none |
| CHEMBL282614 | ELTOPRAZINE | CHEMBL3187065 | none |
| CHEMBL283800 | CREATINE | CHEMBL5275950 | none |
| CHEMBL288441 | BOSUTINIB | CHEMBL2131134 | none |
| CHEMBL29 | PENICILLIN G | CHEMBL1200651, CHEMBL2105364, CHEMBL2107679, CHEMBL3182097 | none |
| CHEMBL290194 | ALIZAPRIDE | CHEMBL1896987 | none |
| CHEMBL291962 | LEUCINE | CHEMBL5394043 | none |
| CHEMBL29292 | UBENIMEX | CHEMBL538595 | none |
| CHEMBL3 | NICOTINE | CHEMBL151515, CHEMBL225057, CHEMBL3137669, CHEMBL3182465 | none |
| CHEMBL301265 | PRAMIPEXOLE | CHEMBL3143955, CHEMBL542257 | none |
| CHEMBL3039530 | ABEDITEROL | CHEMBL3039510 | none |
| CHEMBL3040440 | VS-4718 | CHEMBL2430358 | none |
| CHEMBL312443 | GABOXADOL | CHEMBL1255746 | none |
| CHEMBL314854 | FINGOLIMOD | CHEMBL3526818 | none |
| CHEMBL31574 | FISETIN | CHEMBL1728023 | none |
| CHEMBL317094 | IMIDAPRIL | CHEMBL3183293 | none |
| CHEMBL3183409 | APALUTAMIDE | CHEMBL4062002, CHEMBL4082191, CHEMBL4100200, CHEMBL4105484 | none |
| CHEMBL32 | MOXIFLOXACIN | CHEMBL2326947, CHEMBL3765320 | none |
| CHEMBL325109 | CLEBOPRIDE | CHEMBL1599248 | none |
| CHEMBL33 |  | CHEMBL2237108 | none |
| CHEMBL3301595 | DASOTRALINE | CHEMBL3301596 | none |
| CHEMBL3301604 | RALINEPAG | CHEMBL3961431 | none |
| CHEMBL3301607 | FILGOTINIB | CHEMBL3301602 | none |
| CHEMBL3301622 | GILTERITINIB | CHEMBL4524472 | none |
| CHEMBL3304244 | LY-2940094 | CHEMBL3236487 | none |
| CHEMBL3305985 | ALCURONIUM | CHEMBL3188339 | none |
| CHEMBL3349607 | PASIREOTIDE | CHEMBL5316227 | none |
| CHEMBL34259 | METHOTREXATE | CHEMBL1376974 | none |
| CHEMBL35 | FUROSEMIDE | CHEMBL1788133 | none |
| CHEMBL351706 | BMS-214662 | CHEMBL5281687 | none |
| CHEMBL35228 | PYRONARIDINE | CHEMBL1398478 | none |
| CHEMBL3544911 | PREXASERTIB | CHEMBL5305850 | none |
| CHEMBL3544916 | GUADECITABINE | CHEMBL3544980 | none |
| CHEMBL3545108 | AZD9056 | CHEMBL3415305 | none |
| CHEMBL3545313 | BEMPEDOIC ACID | CHEMBL5397694, CHEMBL5410861, CHEMBL5412638, CHEMBL5418282 | none |
| CHEMBL3545413 | FLUMATINIB | CHEMBL3901539 | none |
| CHEMBL361497 | ARTESUNATE | CHEMBL207675 | none |
| CHEMBL3622820 | ITACITINIB | CHEMBL3707409, CHEMBL3947131, CHEMBL3948879 | none |
| CHEMBL3622821 | UPADACITINIB | CHEMBL3707269 | none |
| CHEMBL36591 | ALAPROCLATE | CHEMBL1256359 | none |
| CHEMBL3666807 | VELSECORAT | CHEMBL4093501 | none |
| CHEMBL3674570 | EDICOTINIB | CHEMBL4297225 | none |
| CHEMBL3688339 | MELK INHIBITOR | CHEMBL5305597 | none |
| CHEMBL3707235 | GEMIGLIPTIN | CHEMBL5598215 | none |
| CHEMBL3707347 | VERINURAD | CHEMBL5170470 | none |
| CHEMBL370753 | OPIPRAMOL | CHEMBL1524185 | none |
| CHEMBL376180 | AMINOPTERIN | CHEMBL2104643 | none |
| CHEMBL376359 | ALOGLIPTIN | CHEMBL458537, CHEMBL459806 | none |
| CHEMBL376897 | METHSCOPOLAMINE | CHEMBL1506225 | none |
| CHEMBL3781751 | IADADEMSTAT | CHEMBL4593062 | none |
| CHEMBL3786182 | GSK2879552 | CHEMBL5715245 | none |
| CHEMBL38 | TRETINOIN | CHEMBL2051965 | none |
| CHEMBL38380 |  | CHEMBL4459126 | none |
| CHEMBL385517 |  | CHEMBL3542376 | none |
| CHEMBL39 | SEROTONIN | CHEMBL535832 | none |
| CHEMBL3916717 | SELONSERTIB | CHEMBL5559017, CHEMBL5559907, CHEMBL5562336, CHEMBL5565908 | none |
| CHEMBL395429 | OXYTOCIN | CHEMBL3185709 | none |
| CHEMBL3989974 | CEFIDEROCOL | CHEMBL5568852, CHEMBL5572971 | none |
| CHEMBL3990804 | EDAGLITAZONE | CHEMBL3989761 | none |
| CHEMBL402548 | DANUSERTIB | CHEMBL534499 | none |
| CHEMBL403 | SULBACTAM | CHEMBL3989650 | none |
| CHEMBL405 | AMPHETAMINE | CHEMBL3250770, CHEMBL3250771, CHEMBL3250772, CHEMBL3250773, CHEMBL3250774, CHEMBL3250775, CHEMBL554211 | none |
| CHEMBL407 | FLUMAZENIL | CHEMBL5400970, CHEMBL5413203 | none |
| CHEMBL408701 | TAUROLITHOCHOLIC ACID | CHEMBL2028239 | none |
| CHEMBL413965 | FELBINAC | CHEMBL141152 | none |
| CHEMBL414804 | OXALIPLATIN | CHEMBL1983570 | none |
| CHEMBL4173974 | ASTX-660 | CHEMBL4165643, CHEMBL4176251 | none |
| CHEMBL419792 | SUMANIROLE | CHEMBL5071215 | none |
| CHEMBL42 | CLOZAPINE | CHEMBL538973 | none |
| CHEMBL421 | SULFASALAZINE | CHEMBL2311115, CHEMBL3765414 | none |
| CHEMBL422 | TRIFLUOPERAZINE | CHEMBL1710, CHEMBL1726794 | none |
| CHEMBL426926 | ARBEKACIN | CHEMBL3184482 | none |
| CHEMBL428690 | ALVOCIDIB | CHEMBL2105698 | none |
| CHEMBL428880 | CROMOLYN | CHEMBL351631, CHEMBL4797821 | none |
| CHEMBL4297310 | DORDAVIPRONE | CHEMBL5184009, CHEMBL5563117 | none |
| CHEMBL4297594 | VERDIPERSTAT | CHEMBL5191541 | none |
| CHEMBL4297625 | LICOGLIFLOZIN | CHEMBL4762033 | none |
| CHEMBL4297635 | SETOGEPRAM | CHEMBL4799780 | none |
| CHEMBL4297674 | BRANEBRUTINIB | CHEMBL4639484 | none |
| CHEMBL429910 | DAPAGLIFLOZIN | CHEMBL3125316, CHEMBL3125317, CHEMBL3125318, CHEMBL3125455, CHEMBL3125456, CHEMBL3125457, CHEMBL3125458 | none |
| CHEMBL43 | AMSACRINE | CHEMBL1256655, CHEMBL3229103, CHEMBL540070 | none |
| CHEMBL4303201 | CATEQUENTINIB | CHEMBL5572229 | none |
| CHEMBL44354 | CEFTAZIDIME | CHEMBL3186392 | none |
| CHEMBL443684 | NAVITOCLAX | CHEMBL2105690 | none |
| CHEMBL447664 | VIPADENANT | CHEMBL3216899, CHEMBL461006 | none |
| CHEMBL459 | METHYLDOPA | CHEMBL1591707, CHEMBL4063475 | none |
| CHEMBL461101 | ELTROMBOPAG | CHEMBL461805, CHEMBL461806 | none |
| CHEMBL467058 | LANINAMIVIR OCTANOATE | CHEMBL2093880 | none |
| CHEMBL471498 | MITIGLINIDE | CHEMBL1603301 | none |
| CHEMBL473417 | VISMODEGIB | CHEMBL4125998, CHEMBL4127241, CHEMBL4129312 | none |
| CHEMBL4747845 | BGP-15 | CHEMBL5027913 | none |
| CHEMBL481 | IRINOTECAN | CHEMBL541887 | none |
| CHEMBL483158 | ALISERTIB | CHEMBL2103871, CHEMBL3586471 | none |
| CHEMBL489095 | CAMICINAL | CHEMBL489679 | none |
| CHEMBL490 | PAROXETINE | CHEMBL1256912, CHEMBL1449490, CHEMBL1628650, CHEMBL1708, CHEMBL3133300 | none |
| CHEMBL491571 | DORIPENEM | CHEMBL1276416 | none |
| CHEMBL493 | BROMOCRIPTINE | CHEMBL1255752 | none |
| CHEMBL493287 | GLUCOSAMINE | CHEMBL3989618, CHEMBL3989707 | none |
| CHEMBL495727 | AT-9283 | CHEMBL496311 | none |
| CHEMBL50 | QUERCETIN | CHEMBL1173475, CHEMBL1520590 | none |
| CHEMBL501122 | CEFTAROLINE FOSAMIL | CHEMBL4790265 | none |
| CHEMBL502 | DONEPEZIL | CHEMBL2171854, CHEMBL2337271 | none |
| CHEMBL502620 | ACLARUBICIN | CHEMBL1697719 | none |
| CHEMBL506871 | VELIPARIB | CHEMBL5723363 | none |
| CHEMBL507674 | CEFOPERAZONE | CHEMBL1551899, CHEMBL1697715 | none |
| CHEMBL508583 | TRODUSQUEMINE | CHEMBL2028167, CHEMBL2386602 | none |
| CHEMBL509 | MECLOFENAMIC ACID | CHEMBL876 | none |
| CHEMBL51149 | GALLOPAMIL | CHEMBL1256940 | none |
| CHEMBL514 | LOMUSTINE | CHEMBL3250423, CHEMBL3250424, CHEMBL3250425 | none |
| CHEMBL515387 | GOSOGLIPTIN | CHEMBL3526419 | none |
| CHEMBL517712 | ATROPINE | CHEMBL1200752, CHEMBL3182372, CHEMBL3185794 | none |
| CHEMBL521 | IBUPROFEN | CHEMBL1241153, CHEMBL5201530 | none |
| CHEMBL521589 | BAMBUTEROL | CHEMBL1603534 | none |
| CHEMBL526 | PROPOFOL | CHEMBL154232, CHEMBL356637 | none |
| CHEMBL527 | PIROXICAM | CHEMBL1418195, CHEMBL2106953 | none |
| CHEMBL529 | AZITHROMYCIN | CHEMBL1200502 | none |
| CHEMBL52939 | SARPOGRELATE | CHEMBL541829 | none |
| CHEMBL532 | ERYTHROMYCIN | CHEMBL1200476, CHEMBL3786307 | none |
| CHEMBL53463 | DOXORUBICIN | CHEMBL216371, CHEMBL272706 | none |
| CHEMBL535 | SUNITINIB | CHEMBL3109278, CHEMBL3542310 | none |
| CHEMBL54 | HALOPERIDOL | CHEMBL1160253, CHEMBL2096643, CHEMBL2234294, CHEMBL545608 | none |
| CHEMBL546 | OXPRENOLOL | CHEMBL3245937 | none |
| CHEMBL549 | CITALOPRAM | CHEMBL1628605 | none |
| CHEMBL55 | PENTAMIDINE | CHEMBL494163, CHEMBL543544, CHEMBL935 | none |
| CHEMBL551978 | DROTAVERINE | CHEMBL5483040 | none |
| CHEMBL553 | ERLOTINIB | CHEMBL5220042 | none |
| CHEMBL563 | FLURBIPROFEN | CHEMBL1200990, CHEMBL5416694 | none |
| CHEMBL568 | OXAZEPAM | CHEMBL3251468 | none |
| CHEMBL569713 | SCOPOLAMINE | CHEMBL1530287, CHEMBL1877254, CHEMBL3185877 | none |
| CHEMBL570015 | GSK-256066 | CHEMBL5307584 | none |
| CHEMBL58 | MITOXANTRONE | CHEMBL1200827 | none |
| CHEMBL58323 | LACOSAMIDE | CHEMBL1213900 | none |
| CHEMBL588 | FENOLDOPAM | CHEMBL1256646 | none |
| CHEMBL59 | DOPAMINE | CHEMBL3247442 | none |
| CHEMBL597 | PHENTOLAMINE | CHEMBL1204146 | none |
| CHEMBL599 | MELOXICAM | CHEMBL1256873, CHEMBL1898907 | none |
| CHEMBL6 | INDOMETHACIN | CHEMBL2028292, CHEMBL4590319 | none |
| CHEMBL602 | CYSTEAMINE | CHEMBL2062263, CHEMBL3763421 | none |
| CHEMBL609 |  | CHEMBL1200783, CHEMBL5095420 | none |
| CHEMBL611 | TERAZOSIN | CHEMBL1201091, CHEMBL1256665 | none |
| CHEMBL612 | DEXTROAMPHETAMINE | CHEMBL2106669, CHEMBL287386 | none |
| CHEMBL615 | PENICILLIN V | CHEMBL2103963 | none |
| CHEMBL636 | RIVASTIGMINE | CHEMBL3187096 | none |
| CHEMBL637 | VENLAFAXINE | CHEMBL3133301 | none |
| CHEMBL64391 | ITRACONAZOLE | CHEMBL5483033 | none |
| CHEMBL650 | METHYLPREDNISOLONE | CHEMBL1200844 | none |
| CHEMBL652 | FLECAINIDE | CHEMBL4591096 | none |
| CHEMBL654 | MIRTAZAPINE | CHEMBL5315116 | none |
| CHEMBL659 | GALANTAMINE | CHEMBL3099484, CHEMBL4467191 | none |
| CHEMBL660 | AMANTADINE | CHEMBL1445834 | none |
| CHEMBL66115 | DOXECITINE | CHEMBL1356971, CHEMBL1873101 | none |
| CHEMBL666 |  | CHEMBL4063154 | none |
| CHEMBL667 | ACETYLCHOLINE | CHEMBL1427664, CHEMBL1736587, CHEMBL60457 | none |
| CHEMBL679 | EPINEPHRINE | CHEMBL1200818, CHEMBL227634 | none |
| CHEMBL681 | ETOMIDATE | CHEMBL5434355 | none |
| CHEMBL68117 | VOSAROXIN | CHEMBL543336 | none |
| CHEMBL69271 | NAXAGOLIDE | CHEMBL1288585, CHEMBL2106804 | none |
| CHEMBL6966 | VERAPAMIL | CHEMBL1707604, CHEMBL483787 | none |
| CHEMBL70 | MORPHINE | CHEMBL2096625, CHEMBL4068407 | none |
| CHEMBL70352 | BENACTYZINE | CHEMBL1584883 | none |
| CHEMBL714 | ALBUTEROL | CHEMBL1201026, CHEMBL1437301 | none |
| CHEMBL716 | QUETIAPINE | CHEMBL1200911 | none |
| CHEMBL72 | DESIPRAMINE | CHEMBL227644 | none |
| CHEMBL723 | CARVEDILOL | CHEMBL1437006 | none |
| CHEMBL7257 | MEBUFOTENIN | CHEMBL1256920 | none |
| CHEMBL726 | FLUPHENAZINE | CHEMBL1200792 | none |
| CHEMBL7303 | ARECOLINE | CHEMBL449209 | none |
| CHEMBL74355 | VOLINANSERIN | CHEMBL5173614, CHEMBL5189294 | none |
| CHEMBL744 | RILUZOLE | CHEMBL1531817 | none |
| CHEMBL746 | NEDOCROMIL | CHEMBL2105133 | none |
| CHEMBL750 | ZONISAMIDE | CHEMBL1596271 | none |
| CHEMBL76 | CHLOROQUINE | CHEMBL1669, CHEMBL2052012, CHEMBL4297165, CHEMBL5399629, CHEMBL5411819, CHEMBL5422185, CHEMBL5427439, CHEMBL5435980 | none |
| CHEMBL765 | GUANETHIDINE | CHEMBL2051958, CHEMBL3560112 | none |
| CHEMBL76688 | SIVELESTAT | CHEMBL2107493 | none |
| CHEMBL771 | CYCLOSERINE | CHEMBL1222336 | none |
| CHEMBL776 | METAPROTERENOL | CHEMBL1628446, CHEMBL2164775 | none |
| CHEMBL777 | CLAVULANIC ACID | CHEMBL8290, CHEMBL9306 | none |
| CHEMBL7890 | L-NAME | CHEMBL1256014 | none |
| CHEMBL79 | LIDOCAINE | CHEMBL3278065, CHEMBL541521 | none |
| CHEMBL8 | CIPROFLOXACIN | CHEMBL1077975, CHEMBL3764828, CHEMBL4303345 | none |
| CHEMBL80 | NALOXONE | CHEMBL1512507, CHEMBL3186613 | none |
| CHEMBL807 | MEMANTINE | CHEMBL1882685 | none |
| CHEMBL818 | IOBENGUANE | CHEMBL1255738, CHEMBL1374843, CHEMBL4584538 | none |
| CHEMBL821 |  | CHEMBL3187576 | none |
| CHEMBL84158 | TIAPRIDE | CHEMBL1256772 | none |
| CHEMBL844 | BRIMONIDINE | CHEMBL2062257 | none |
| CHEMBL846 | CALCITRIOL | CHEMBL578780 | none |
| CHEMBL86 | METOCLOPRAMIDE | CHEMBL1256771 | none |
| CHEMBL870 | ALENDRONIC ACID | CHEMBL2367465 | none |
| CHEMBL87708 | LOFEPRAMINE | CHEMBL2106638 | none |
| CHEMBL88 |  | CHEMBL2364721 | none |
| CHEMBL88055 | RIMITEROL | CHEMBL2000813 | none |
| CHEMBL89598 | VIGABATRIN | CHEMBL4303352 | none |
| CHEMBL898 | DIFLUNISAL | CHEMBL4745456 | none |
| CHEMBL90 |  | CHEMBL3989520, CHEMBL535166, CHEMBL544208 | none |
| CHEMBL908 | CHLORPROTHIXENE | CHEMBL1256658 | none |
| CHEMBL911 | ZOLPIDEM | CHEMBL1723343 | none |
| CHEMBL91829 | RUBOXISTAURIN | CHEMBL432130, CHEMBL5307356 | none |
| CHEMBL92401 | IPRONIAZID | CHEMBL1256361, CHEMBL1534878 | none |
| CHEMBL926 | DOBUTAMINE | CHEMBL4297079 | none |
| CHEMBL931 | HALOTHANE | CHEMBL3250431, CHEMBL5418247 | none |
| CHEMBL934 | METYRAPONE | CHEMBL3989720 | none |
| CHEMBL936 | DIPHENIDOL | CHEMBL2105784 | none |
| CHEMBL94 | PHYSOSTIGMINE | CHEMBL2105891, CHEMBL537674 | none |
| CHEMBL941 | IMATINIB | CHEMBL2386595 | none |
| CHEMBL945 | AMILORIDE | CHEMBL1201085, CHEMBL540851 | none |
| CHEMBL95 | TACRINE | CHEMBL1337960, CHEMBL6170062 | none |
| CHEMBL957 | BOSENTAN | CHEMBL175616 | none |
| CHEMBL96 | GAMMA-AMINOBUTYRIC ACID | CHEMBL5483025 | none |
| CHEMBL972 | SELEGILINE | CHEMBL5194110 | none |
| CHEMBL977 |  | CHEMBL3989663 | none |
| CHEMBL978 |  | CHEMBL12137, CHEMBL2106885 | none |
| CHEMBL9967 | PIRENZEPINE | CHEMBL1531864 | none |
| CHEMBL998 | LORATADINE | CHEMBL4092143 | none |

</details>

## 5. Names

| Per medicine family on the pages (2502) | Mean | Median | Max |
|---|---|---|---|
| ChEMBL names (pref_name and every synonym, medicine and tablet forms) | 12.2 | 8 | 151 |
| Names Moonlight's matcher can use today (Open Targets name, and ChEMBL-source synonyms and trade names) | 9.6 | 6 | 143 |

ChEMBL `molecule_synonyms` rows over these families, by type: OTHER 9784, TRADE_NAME 8274, RESEARCH_CODE 7134, INN 1930, USAN 1727, MERCK_INDEX 1579, ATC 1300, FDA 1287, INN_SPANISH 1072, BNF 948, JAN 794, PND 783, USP 716, BAN 603, EMA 533, INN_FRENCH 438, NATIONAL_FORMULARY 21, E_NUMBER 20, DCF 14.

172 families have 615 ChEMBL names (cleaned with Moonlight's own cleaner) that the matcher cannot use today; by type: OTHER 245, RESEARCH_CODE 150, USAN 78, TRADE_NAME 50, MERCK_INDEX 31, JAN 22, BNF 14, INN 11, INN_SPANISH 11, INN_FRENCH 10, USP 10, FDA 9, NATIONAL_FORMULARY 8, EMA 7, BAN 6, ATC 6. The other way round, 2 names the matcher can use are not in ChEMBL 37's tables.

### Unmatched ClinicalTrials.gov names

The ticket asks about medicines Moonlight could not match for the 11 diseases, using `trial_names.json`. Two facts make that impossible as asked: `moonlight/trial_names.json` holds 0 entries, and `moonlight/disease_search.sqlite` (where unmatched names are stored as `ctgov_only`) holds only 3 stored diseases (MONDO_0009061, MONDO_0018646, MONDO_0100339), none of the 11. So the test was run on what exists: the 465 stored unmatched names, against every name in ChEMBL 37, with Moonlight's own cleaner and its rule that a name pointing at two medicines matches nothing.

| Result | Names |
|---|---|
| no ChEMBL name matches | 350 |
| no usable name (combination or empty) | 103 |
| a name Moonlight can already use matches (not unmatched because of the name list) | 11 |
| only a ChEMBL name would match: one medicine | 1 |

| Disease | Trial name | ChEMBL id | ChEMBL name | Max phase | In Open Targets' medicine table |
|---|---|---|---|---|---|
| MONDO_0018646 | 11C-CSar | CHEMBL5095508 | CHOLYLSARCOSINE | 1 | True |

<details><summary>A name Moonlight can already use matches (so these names are unmatched for another reason) (11 rows)</summary>

| Disease | Trial name | Open Targets medicine(s) |
|---|---|---|
| MONDO_0009061 | ALX-009 | CHEMBL4297691 |
| MONDO_0009061 | CREON | CHEMBL2108073 |
| MONDO_0009061 | GLP-1 | CHEMBL1240772, CHEMBL4594475 |
| MONDO_0009061 | Insulin | CHEMBL1201631 |
| MONDO_0009061 | Molgramostim | CHEMBL2109134 |
| MONDO_0009061 | Pancrelipase | CHEMBL2108074 |
| MONDO_0009061 | Xylitol | CHEMBL96783 |
| MONDO_0018646 | Docosahexaenoic Acid (DHA) | CHEMBL367149 |
| MONDO_0018646 | Prednisone | CHEMBL635 |
| MONDO_0018646 | Seladelpar | CHEMBL230158 |
| MONDO_0100339 | nicotinamide | CHEMBL1140 |

</details>

<details><summary>Every ChEMBL name the matcher cannot use today (172 rows)</summary>

| Medicine | Names |
|---|---|
| CHEMBL1002 | levalbuterol sulfate; levalbuterol sulphate; levosalbutamol sulfate |
| CHEMBL1060 | natrum phosphoricum |
| CHEMBL1094966 | broncocor; cp-24314-1; exirel; nsc-355078; pirbuterol dihydrochloride; pirbuterol hydrochloride; pyrbuterol hydrochloride |
| CHEMBL1095607 | asmaterolo; bronchodil; bronchospasmin; d-1959 hydrochloride; d-1959.hcl; reproterol hydrochloride; w-2946m |
| CHEMBL110094 | melitracen hcl; melitracen hydrochloride; nsc-78229; u 24973a; u-24973a |
| CHEMBL1104 | edrophonium bromide |
| CHEMBL1114 | calcium diuretin; diuretin; theobromine calcium salicylate; theobromine sodium acetate; theobromine sodium salicylate; theocalcin; theophylline sodium acetate; theosalicin |
| CHEMBL1198857 | vilanterol acetate |
| CHEMBL12 | diazepam hydrochloride |
| CHEMBL1200574 | 22na; natritope chloride; sodium chloride ((sup 22)nacl); sodium chloride (sodium-22); sodium chloride na 22; sodium chloride na-22 |
| CHEMBL1200983 | gallium nitrate hydrate |
| CHEMBL1201096 | krypton |
| CHEMBL1201198 | alamast; alegysal; bmy-26517; pemilaston; pemirolast potassium; pemirolast potassium salt; permirolast potassium |
| CHEMBL1201266 | alomide; alomide allergy; lodoxamide trometamol; lodoxamide tromethamine; lodoxamide tromethamine salt; u-42585e |
| CHEMBL1201320 | esomeprazole potassium; nsc-759647 |
| CHEMBL1201354 | claviton; iodure de tridihexethyl; ioduro de tridihexetilo; propethonium iodide; tridihexethide; tridihexethyl iodide; tridihexide; trihexethyl iodide |
| CHEMBL1213456 | nemonoxacin malic acid |
| CHEMBL1215923 | bimosiamose disodium; bimosiamose disodium salt; tbc-1269; tbc-1269z; tbc1269z |
| CHEMBL1231160 | mln 4924 hydrochloride; mln-4924 hydrochloride; mln-4924-003; mln4924 hydrochloride; mln4924-003; pevonedistat hydrochloride |
| CHEMBL1231840 | ((sup 11)c)carbon monoxide; carbon (11c) monoxide; carbon monoxide c 11; carbon monoxide c-11; carbon-(sup 11)c monoxide |
| CHEMBL1232131 | dicynene; dicynene 1000; dicynone; diethylamine dobesilate; e 141; e-141; etamsilate; etamsilato; etamsylate; ethamsylate; md 141; md-141 |
| CHEMBL1233528 | bi 6727 cl3; bi 6727 trihydrochloride; bi-6727 cl3; bi-6727-cl3; volasertib hydrochloride; volasertib trihydrochloride |
| CHEMBL1294 | quinidine hydrochloride |
| CHEMBL1297 | fenoprofen sodium |
| CHEMBL1336 | [11c]-sorafenib |
| CHEMBL134561 | ar-100.001; ar-100001; iclaprim mesilate; iclaprim mesylate; iclaprim methanesulfonate; iclaprimmonomesilate |
| CHEMBL1363 | arformoterol fumarate |
| CHEMBL1397 | c-posaconazole |
| CHEMBL1404 | ranolazine dihydrochloride; ranolazine hcl; ranolazine hydrochloride; rs-43285 |
| CHEMBL1420 | iodure de pralidoxime; ioduro de pralidoxima; nsc-40164; nsc-7760; pam; pralidoxime iodide; pralidoxime mesilate; pralidoxime mesylate; pralidoxime methane sulphonate; pralidoxime methanesulfonate |
| CHEMBL14249 | adenosine triphosphate disodium; adenosine triphosphate disodium salt; atp disodium salt; disodium adenosine triphosphate; nsc-20268 |
| CHEMBL1433 | ab-08; ab08; dmsc; doxycycline calcium; doxycycline fosfatex; doxycycline hcl; doxycycline hydrochloride; nsc-756751 |
| CHEMBL1437 | [3h]norepinephrine |
| CHEMBL14370 | fce 20124; fce-20124; pnu-155950e; prolift; reboxetine mesilate; reboxetine mesylate; reboxetine methanesulfonate; reboxetine methanesulphonate; reboxetine methansulphonate; vestra |
| CHEMBL1440 | tetracycline hexametaphosphate; tetracycline metaphosphate; tetracycline phosphate complex; tetrex |
| CHEMBL1492500 | dopress; dosulepin hydrochloride; dothapax 25; dothapax 75; dothep; dothiepin hcl; dothiepin hydrochloride; ken-pro; nsc-172130; prepadine; prothiaden; thaden |
| CHEMBL1520 | nsc-759103; vardenafil dihydrochloride |
| CHEMBL1538 | bis-poc-pmpa aspartate; ckd-390; gs 4331 aspartate; gs-4331 aspartate; tenofovir disoproxil aspartate; tenofovir disoproxil maleate; tenofovir disoproxil mylan; tenofovir disoproxil phosphate; tenofovir disoproxil zentiva |
| CHEMBL1544 | liothyronine (125i); liothyronine i 125; liothyronine i-125 |
| CHEMBL16 | phenytoin chloride |
| CHEMBL1622 | folate sodium; folic acid sodium salt; sodium folate; sodium pteroylglutamate |
| CHEMBL1624 | thyroxine (131i); thyroxine i 125; thyroxine i 131; thyroxine i-125; thyroxine i-131; thyroxine-125i |
| CHEMBL1644695 | iodine (125i) sodium; iodotope i-125; iodure (125i) de sodium; ioduro (125i) de sodio; nez-033; sodium iodide (124i); sodium iodide (125 i); sodium iodide (125i); sodium iodide i 125; sodium iodide i-125; sodium iodide i125; sodium iodide-125 |
| CHEMBL1679 | disodium folinate; folinic acid disodium; leucovorin sodium; oncofolic; sodium folinate |
| CHEMBL1680 | cam-2029; cam2029; octreotide dihydrochloride; octreotide hydrochloride; sms-995-aaa; sms995-aaa |
| CHEMBL1697838 | glimidina de sodio; glyconormal; glymidine sodique; glymidine sodium; glymidine sodium salt; lycanol; sh 717; sh-717 |
| CHEMBL169901 | debrisoquin sulfate; debrisoquin sulphate; debrisoquine sulfate; declinax; nsc-139330 |
| CHEMBL1727 | cefalexin hydrochloride; cephalexin hcl; cephalexin hydrochloride; cephalexin monohydrochloride monohydrate; keftab; ly-061188; ly061188 |
| CHEMBL1738757 | dp-1919.to; rebastinib tosilate; rebastinib tosylate |
| CHEMBL1743259 | axiomin; depracer; etonin; etoperidone hcl; etoperidone hydrochloride; etoran; mcn-a-2673-11; nsc-304398 |
| CHEMBL1757 | fosfomycin disodium; nsc-136017; phosphomycin disodium |
| CHEMBL1764 | hirnamin; levinan; levomepromazine hcl; levomepromazine hydrochloride; levomepromazine hydrogen maleate; levomepromazine maleate; levomepromazinum; methotrimeprazine hydrochloride; milezin; minozinan; neuractil; neurocil; nozinan; sofmin; tisercin; veractil |
| CHEMBL1765294 | fluparoxan hydrochloride; gr50360a |
| CHEMBL186179 | muraglitazar chloride |
| CHEMBL1879463 | dactolisib tosilate; dactolisib tosylate; nvp-bez235-ana |
| CHEMBL190 | ambuphylline; bufylline; butaphyllamine; theophylline ethanolamine; theophylline monoethanolamine; theophylline olamine |
| CHEMBL1908355 | cp-66248-2; tenidap sodium; tenidap sodium salt |
| CHEMBL1908391 | ab-1010; ab1010; masican; masitinib mesilate; masitinib mesylate; masitinib methanesulfonate; masivet; masiviera |
| CHEMBL1929396 | anagliptin hydrochloride |
| CHEMBL1940832 | gsk-159797c; gsk159797c; milveterol hcl; milveterol hydrochloride |
| CHEMBL19612 | spermidine trihydrochloride |
| CHEMBL209821 | naluzotan hcl; naluzotan hydrochloride |
| CHEMBL2103832 | du 126891 hydrochloride; du-126891 hcl; du-126891 hydrochloride; pardoprunox hcl; pardoprunox hydrochloride; slv 308 hydrochloride; slv-308 hydrochloride; slv308 monohydrochloride |
| CHEMBL2103838 | dilmapimod tosilate; dilmapimod tosylate; sb-681323-t |
| CHEMBL2104184 | bms-204756-07; brasofensine maleate; ns 2214; ns-2214 |
| CHEMBL2110563 | cianocobalamina (58co); cobalt (58co) cyanocobalamin; cobalt (58co) cyanocobalamine; cobalt-58; cyanocobalamin (58 co); cyanocobalamin (58co); cyanocobalamin co 58; cyanocobalamin co-58; cyanocobalamine (58co); radioactive 58co vitamin b12 |
| CHEMBL2110814 | delucemine hcl; delucemine hydrochloride; nps 1506; nps-1506; nps-1506 hcl; nps-1506 hydrochloride |
| CHEMBL2110816 | ay-62014; butriptyline hcl; butriptyline hydrochloride |
| CHEMBL2110947 | gr 114297a; gr 114297x [picumeterol]; gr-114297a; picumeterol fumarate |
| CHEMBL2111055 | ly 186655; ly-186655; tibenelast sodium |
| CHEMBL2111113 | cpc-111; fosfructose trisodium; fosfructose trisodium octahydrate |
| CHEMBL211456 | ephedrine hemisulfate |
| CHEMBL218166 | bifeprunox mesilate; bifeprunox mesylate; bifeprunox methanesulfonate; du-127090; du127090 |
| CHEMBL22 | trimethoprim maleic acid salt; trimethoprim oxalic acid salt dihydrate |
| CHEMBL22016 | ablukast sodium; ro-233544001; ulpax |
| CHEMBL2216859 | gsk-2269557h; gsk2269557h; nemiralisib hemisuccinate; nemiralisib succinate |
| CHEMBL2219774 | gataparsen sodium; ly-2181308 heptadecasodium salt; ly-2181308 sodium; ly2181308 heptadecasodium salt; ly2181308 sodium |
| CHEMBL222813 | [14c]-zanamivir; zanamivir tfa |
| CHEMBL225072 | ciambra; pemetrexed accord; pemetrexed disodium hemipentahydrate; pemetrexed krka; pemetrexed medac; pemetrexed pfizer (previously pemetrexed hospira); pemetrexed sodium hemipentahydrate |
| CHEMBL228814 | ck-0238273; ispinesib mesilate; sb-715992-s |
| CHEMBL2347655 | arry-520 hydrochloride; filanesib hydrochloride |
| CHEMBL25336 | bisantrene dihydrochloride; bisantrene hcl; bisantrene hydrochloride; cl-216942; nsc-337766; orange crush; zantrene |
| CHEMBL263881 | [3h]lsd |
| CHEMBL267476 | acide deulinoleique; acido deulinoleico; deulinoleic acid; sodium linolate |
| CHEMBL272980 | mocetinostat dihbr; mocetinostat dihydrobromide |
| CHEMBL273348 | tosufloxacin tosylate |
| CHEMBL273481 | muscimol hydrobromide |
| CHEMBL275835 | ci-1004; darbufelone mesilate; darbufelone mesylate |
| CHEMBL278020 | bromure de neostigmine; bromuro de neostigmina; kirkstigmine bromide; neo proserine; neoproserine; neostigmine bromide; neostigmini bromidum; nsc-757233; syntostigmin bromide; vagostigmin |
| CHEMBL29 | benethamine penicillin; benethamine penicilline; benzylpenicillin calcium; calcium penicillin g; penicilina-benetamina; penicillin calcium; penicillin g benethamine; penicillin g calcium; triplopen |
| CHEMBL29292 | bestatin hydrochloride |
| CHEMBL3 | nicotine hydrochloride |
| CHEMBL3039530 | abediterol napadisylate; las-100977 napadisylate; las100977 napadisylate |
| CHEMBL32 | moxifloxacin hydrochloride hydrate |
| CHEMBL325109 | clebopride maleate |
| CHEMBL33 | levofloxacin hydrochloride |
| CHEMBL3301595 | dasotraline hydrochloride; sep-225289 hci; sep-225289 hydrochloride |
| CHEMBL3301607 | filgotinib hydrochloride trihydrate; g146034_101 |
| CHEMBL3305985 | alcuronii chloridum; alcuronium chloride; alcuronium dichloride; alloferin; chlorure d'alcuronium; cloruro de alcuronio; diallylnortoxiferene dichloride; ro 4-3816; ro-4-3816; ro-43816 |
| CHEMBL35 | furosemide hydrochloride |
| CHEMBL3544916 | guadecitabine sodium; s110 sodium salt; sgi-110 sodium salt |
| CHEMBL361497 | sodium aresunate |
| CHEMBL3622820 | incb-039110 adipate; incb039110 adipate; itacitinib adipate |
| CHEMBL3622821 | abt-494 tartrate tetrahydrate; upadacitinib tartrate |
| CHEMBL36591 | alaproclate hydrochloride |
| CHEMBL3674570 | edicotinib hydrochloride; jnj-40346527 hci; jnj-40346527-aac |
| CHEMBL370753 | g-33040; insidon; opipramol dihydrochloride; opipramol hcl; opipramol hydrochloride |
| CHEMBL376180 | aminopterin sodium; aminopterina de sodio; aminopterine sodique; nsc-257456 |
| CHEMBL376359 | alogliptin tfa |
| CHEMBL3833379 | gold sodium thiosulfate anhydrous; sodium aurotiosulfate anhydrous; sodium aurotiosulphate anhydrous; sodium dithiosulfatoaurate (i) |
| CHEMBL39 | serotonin hydrochloride |
| CHEMBL3989846 | mequitamium; mequitamium cation; mequitamium ion |
| CHEMBL3990804 | edaglitazone sodium; r02052349-602; ro-2052349-602; ro2052349-602 |
| CHEMBL403 | cp-45899-99; sulbactam benzathine |
| CHEMBL42 | clozapine chloride |
| CHEMBL421 | polymer of sulfasalazine |
| CHEMBL428690 | alvocidib hydrochloride; flavopiridol hydrochloride; l-86-8275 |
| CHEMBL4297109 | oxitropium |
| CHEMBL4297430 | besigliptin; shr-117887 free base; shr117887 free base |
| CHEMBL43 | amsacrine hydrochloride |
| CHEMBL443684 | a-855071.3; navitoclax dihydrochloride |
| CHEMBL4584965 | trichlorotellurate |
| CHEMBL483158 | mln8237-004 |
| CHEMBL490 | [3h]-paroxetine; [3h]paroxetine |
| CHEMBL491571 | [14c]-doripenem |
| CHEMBL493287 | glucosamine sulfate potassium chloride; glucosamine sulfate sodium chloride |
| CHEMBL50 | quercetin dihydrate |
| CHEMBL502 | [14c]donepezil hydrochloride; donepezil hydrochloride monohydrate |
| CHEMBL507674 | cefoperazone dihydrate |
| CHEMBL508583 | trodusquemine hydrochloride |
| CHEMBL51149 | gallopamil hydrochloride |
| CHEMBL526 | monodeuterated propofol; trideuterated propofol |
| CHEMBL527 | cp-16171-85; cp-1617185; piroxicam olamine |
| CHEMBL529 | azithromycin monohydrate |
| CHEMBL52939 | ls-187118; mci-9042; sarpogrelate hyrochloride |
| CHEMBL5314918 | ikt-001pro free base |
| CHEMBL53463 | doxorubicin trifluoroacetate |
| CHEMBL54 | [19f]-haloperidol; haloperidol hydrochloride |
| CHEMBL549 | [3h]-citalopram; [3h]citalopram |
| CHEMBL55 | pentamidine hydrochloride |
| CHEMBL588 | fenoldopam bromide |
| CHEMBL597 | nsc-757431; phentolamine hcl; phentolamine hydrochloride |
| CHEMBL599 | meloxicam sodium |
| CHEMBL6067962 | stibogluconic acid |
| CHEMBL6067984 | clofezone anhydrous |
| CHEMBL609 | cuprior; cuvrior; nsc-158271; teta 4hcl; trientine tetrahydrochloride |
| CHEMBL612 | amfe-dyn; bar-dex; depalone; dexamfetamine phosphate; dextroamphetamine phosphate |
| CHEMBL615 | bicillin v2 |
| CHEMBL654 | mirtazapine hemihydrate |
| CHEMBL667 | acetylcholine iodide |
| CHEMBL679 | [11c]-epinephrine; [11c]epinephrine |
| CHEMBL69271 | l-647339; mk-458; naxagolide hcl; naxagolide hydrochloride |
| CHEMBL7303 | arecoline hbr; arecoline hydrobromide; nsc-31750 |
| CHEMBL746 | fpl 59002kc; fpl-59002kc; nedocromil calcium |
| CHEMBL76 | [3h]-chloroquine; aralen hydrochloride; chloroquine [3h]; chloroquine hcl; chloroquine hydrochloride |
| CHEMBL765 | guanethidine sulfate; guanethidine sulphate; nsc-29863; su-5864 |
| CHEMBL777 | clavulanic acid (sodium); lithium clavulanate |
| CHEMBL8 | ciprofloxacin lactate |
| CHEMBL84158 | gramalil; italprid; luxoben; sereprile; tiapridal; tiapride hcl; tiapride hydrochloride; tiapridex |
| CHEMBL87708 | amplit; feprapax; gamanil; lofepramine hcl; lofepramine hydrochloride; lomont; whr-2908a |
| CHEMBL88055 | nsc-289336; pulmadil; pulmadil-auto; r 798; r-798; rimiterol hbr; rimiterol hydrobromide; wg-253 |
| CHEMBL90 | histamine bromide; histamine phosphate |
| CHEMBL908 | chlorprothixene hydrochloride |
| CHEMBL92401 | iproniazid phosphate; iproniazid sulfate |
| CHEMBL926 | dobutamine lactobionate; ly-207506; ly207506 |
| CHEMBL934 | metopirone ditartrate; metyrapone tartrate; su-4885 |
| CHEMBL936 | diphenidol embonate; diphenidol pamoate |
| CHEMBL94 | eserine hemisulfate salt; physostigmine sulfate; physostigmine sulfate (2:1); physostigmine sulphate; physostigmine sulphate (2:1) |
| CHEMBL957 | bosentan sodium |
| CHEMBL977 | cortisol 21-(hydrogen succinate); cortisol succinate; hydrocortisone hemisuccinate; hydrocortisone hydrogen succinate; hydrocortisone succinate; hydroxycortisone succinate; nsc-757049 |
| CHEMBL978 | mecholyl bromide; methacholine bromide |
| CHEMBL9967 | ls 519 c12; ls 519 cl2; ls-519 cl2; ls-519cl2; nsc-757846; pirenzepine dihydrochloride; pirenzepine hcl; pirenzepine hydrochloride |

</details>

## 6. Corrections

`corrections.json` holds 142 entries; 31 touch the 11 diseases (rheumatoid arthritis 8, type 2 diabetes mellitus 16, acute myeloid leukemia 1, asthma 4, depressive disorder 1, pulmonary arterial hypertension 1). "Same error" means ChEMBL lists the medicine for that disease at phase 4, which is what an Approved card claims. Open Targets (saved answer) has the pair as APPROVAL for 24 of them.

| Result | Entries |
|---|---|
| ChEMBL lists it as approved: same error in ChEMBL | 18 |
| ChEMBL lists it, not approved: ChEMBL differs from the card | 9 |
| ChEMBL has no indication for this disease: error did not start in ChEMBL | 4 |

| Entry | Medicine | Name | Disease | ChEMBL phase | ChEMBL reference types | Open Targets stage | Result | Label |
|---|---|---|---|---|---|---|---|---|
| C-045 | CHEMBL609 | TRIENTINE | rheumatoid arthritis | 4 | DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c34f77a7-996b-4470-b5df-d946a7fe5dbe |
| C-046 | CHEMBL672 | FENOFIBRATE | type 2 diabetes mellitus | 4 | ClinicalTrials, DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0f958942-1504-40a1-8ad8-43df2c3f717e |
| C-047 | CHEMBL981 | FENOFIBRIC ACID | type 2 diabetes mellitus | 4 | DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=31c80f84-0169-4659-b9cf-8f897ed319eb |
| C-048 | CHEMBL398435 | TICAGRELOR | type 2 diabetes mellitus | 4 | ClinicalTrials, DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4f9bd52a-99a7-4606-92b4-456a917aabef |
| C-049 | CHEMBL90593 | PRASTERONE | rheumatoid arthritis | 4 | DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=d509cc4f-d92f-4216-a117-16b467a29126 |
| C-069 | CHEMBL4297573 | TAGRAXOFUSP | acute myeloid leukemia | 4 | ClinicalTrials, FDA | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=80eb1080-fe20-4af0-b2a5-a67999923fa8 |
| C-082 | CHEMBL1512 | FLUNISOLIDE | asthma | 4 | FDA | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=34aea106-c7f3-4324-baa9-d6fd3028b108 |
| C-092 | CHEMBL49 | BUSPIRONE | depressive disorder | 4 | ClinicalTrials, DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=19a92a99-f73a-42f5-b048-28ba0b4df9e6 |
| C-127 | CHEMBL1200689 | NITRIC OXIDE | pulmonary arterial hypertension | 4 | ClinicalTrials, DailyMed, EMA | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=27586e4f-66f1-4583-981c-e0bccb8b02e0 |
| C-128 | CHEMBL857 | BIOTIN | type 2 diabetes mellitus | 4 | DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=06c485cd-ee30-44f2-be63-bb98f8d1a907 |
| C-129 | CHEMBL2110563 | CYANOCOBALAMIN | type 2 diabetes mellitus | 4 | ClinicalTrials, DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=06c485cd-ee30-44f2-be63-bb98f8d1a907 |
| C-130 | CHEMBL1622 | FOLIC ACID | type 2 diabetes mellitus | 4 | ClinicalTrials, DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=06c485cd-ee30-44f2-be63-bb98f8d1a907 |
| C-131 | CHEMBL1200711 | OMEGA-3-ACID ETHYL ESTERS | type 2 diabetes mellitus | 4 | ClinicalTrials, DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=06c485cd-ee30-44f2-be63-bb98f8d1a907 |
| C-132 | CHEMBL1364 | PYRIDOXINE | type 2 diabetes mellitus | 4 | DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=06c485cd-ee30-44f2-be63-bb98f8d1a907 |
| C-133 | CHEMBL925 | TYROSINE | type 2 diabetes mellitus | 4 | DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0569d5d5-70df-46d7-954a-fe00542a7191 |
| C-134 | CHEMBL1064 | SIMVASTATIN | type 2 diabetes mellitus | 3 | ClinicalTrials | APPROVAL | ChEMBL lists it, not approved: ChEMBL differs from the card | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2062b3d3-580f-46f8-94b6-4bdecb7b53b1 |
| C-189 | CHEMBL1014 | CANDESARTAN CILEXETIL | type 2 diabetes mellitus | 3 | ClinicalTrials | none | ChEMBL lists it, not approved: ChEMBL differs from the card | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=94a59260-d2b6-464a-b5b9-bbc599e57e10 |
| C-190 | CHEMBL1200692 | OLMESARTAN MEDOXOMIL | type 2 diabetes mellitus | none | none | none | ChEMBL has no indication for this disease: error did not start in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=dc3f1fd4-5578-4c5d-be7b-12e3f8f3e7df |
| C-191 | CHEMBL24 | ATENOLOL | type 2 diabetes mellitus | none | none | none | ChEMBL has no indication for this disease: error did not start in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6e850b1e-28a4-4ff8-8ed7-bb0b29faa28a |
| C-192 | CHEMBL1055 | CHLORTHALIDONE | type 2 diabetes mellitus | 3 | ClinicalTrials | none | ChEMBL lists it, not approved: ChEMBL differs from the card | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=36ef8d83-45f2-4873-b7cb-1be096d14d18 |
| C-193 | CHEMBL435 | HYDROCHLOROTHIAZIDE | type 2 diabetes mellitus | 3 | ClinicalTrials | PHASE_2 | ChEMBL lists it, not approved: ChEMBL differs from the card | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c9c44c37-bb49-4364-9293-3c8fd51b759e |
| C-194 | CHEMBL1237 | LISINOPRIL ANHYDROUS | type 2 diabetes mellitus | 3 | ClinicalTrials | UNKNOWN | ChEMBL lists it, not approved: ChEMBL differs from the card | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=838c2d78-d2d8-4981-9ec9-e50ef9e1a5d8 |
| C-196 | CHEMBL1095777 | INDACATEROL | asthma | 3 | ClinicalTrials | APPROVAL | ChEMBL lists it, not approved: ChEMBL differs from the card | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f7d013b1-5ee9-4126-8297-9efd9a5a8344 |
| C-197 | CHEMBL1187833 | UMECLIDINIUM | asthma | 3 | ClinicalTrials | APPROVAL | ChEMBL lists it, not approved: ChEMBL differs from the card | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=dbb64747-1505-49d7-9a33-99dd402e96d3 |
| C-198 | CHEMBL1201335 | GLYCOPYRRONIUM | asthma | 3 | ClinicalTrials | APPROVAL | ChEMBL lists it, not approved: ChEMBL differs from the card | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=78166def-5e2f-42a6-a1f1-0253e5765632 |
| C-208 | CHEMBL582 | ISOPROPYL ALCOHOL | rheumatoid arthritis | 4 | DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4817df03-05a2-4e85-bec2-a06f9d57d0b8 |
| C-209 | CHEMBL1201320 | ESOMEPRAZOLE | rheumatoid arthritis | 4 | DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f4853677-1622-4037-688b-fdf533a11d96 |
| C-210 | CHEMBL1503 | OMEPRAZOLE | rheumatoid arthritis | 1 | ClinicalTrials | APPROVAL | ChEMBL lists it, not approved: ChEMBL differs from the card | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b6761f84-53ac-4745-a8c8-1e5427d7e179 |
| C-211 | CHEMBL902 | FAMOTIDINE | rheumatoid arthritis | 4 | DailyMed | APPROVAL | ChEMBL lists it as approved: same error in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=09ef39a4-c6b3-4395-8211-3f551dc44830 |
| C-212 | CHEMBL606 | MISOPROSTOL | rheumatoid arthritis | none | none | APPROVAL | ChEMBL has no indication for this disease: error did not start in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4ab12da7-5731-4e06-bf1c-bc3f2e711f12 |
| C-213 | CHEMBL1201287 | DEXBROMPHENIRAMINE | rheumatoid arthritis | none | none | none | ChEMBL has no indication for this disease: error did not start in ChEMBL | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2a343656-ac6d-8b20-e063-6294a90ab319 |

## 7. Every disagreement in indications, by medicine and disease

Same pair at a different stage, only in ChEMBL, and only in Open Targets, one row per pair, with ids. "In neither" pairs are not disagreements. The Approved tab and the folded boxes are shown open; the larger groups are folded.

### Approved tab (98)

| Disease | Medicine | Name | Sections | Open Targets stage | ChEMBL phase | What | OT refs | ChEMBL refs |
|---|---|---|---|---|---|---|---|---|
| depressive disorder (MONDO_0002050) | CHEMBL100259 | Uridine | approved | APPROVAL | none | only in Open Targets | other | none |
| depressive disorder (MONDO_0002050) | CHEMBL1471 | Aprepitant | approved | APPROVAL | none | only in Open Targets | other | none |
| depressive disorder (MONDO_0002050) | CHEMBL1980854 | Glaziovine | approved | APPROVAL | none | only in Open Targets | other | none |
| depressive disorder (MONDO_0002050) | CHEMBL287631 | Progabide | approved | APPROVAL | none | only in Open Targets | other | none |
| depressive disorder (MONDO_0002050) | CHEMBL70352 | Benactyzine | approved | APPROVAL | none | only in Open Targets | other | none |
| depressive disorder (MONDO_0002050) | CHEMBL1175 | Duloxetine | approved | APPROVAL | 3 | same pair, different stage | label, other, trial | ATC, ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL2104993 | Vortioxetine | approved | APPROVAL | 3 | same pair, different stage | label, other, trial | ATC, ClinicalTrials, USAN |
| depressive disorder (MONDO_0002050) | CHEMBL41 | Fluoxetine | approved | APPROVAL | 3 | same pair, different stage | other, trial | ATC, ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL669 | Cyclobenzaprine | approved | APPROVAL | 1 | same pair, different stage | other | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL715 | Olanzapine | approved | APPROVAL | 3 | same pair, different stage | other, trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL1114 | Theobromine | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1200774 | Fluprednisolone | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1201096 | Krypton Kr 81M | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1201213 | Isoetharine | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1201266 | Lodoxamide | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1201273 | Protokylol | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1201295 | Bitolterol | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1201404 | Mometasone | approved | APPROVAL | none | only in Open Targets | label, other, trial | none |
| asthma (MONDO_0004979) | CHEMBL1201465 | Chymotrypsin | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1586 | Beclomethasone | approved | APPROVAL | none | only in Open Targets | other, trial | none |
| asthma (MONDO_0004979) | CHEMBL2105300 | Repirinast | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL21333 | Pranlukast | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL279898 | Enprofylline | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL283754 | Cinalukast | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL4297109 | Oxitropium Bromide | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL44746 | Khellin | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL521589 | Bambuterol | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL88055 | Rimiterol | approved | APPROVAL | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1095777 | Indacaterol | approved | APPROVAL | 3 | same pair, different stage | label, other, trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL1187833 | Umeclidinium | approved | APPROVAL | 3 | same pair, different stage | label, trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL1201335 | Glycopyrronium | approved | APPROVAL | 3 | same pair, different stage | label, trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL1527608 | Doxofylline | approved | APPROVAL | 3 | same pair, different stage | other, trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL160519 | Procaterol | approved | APPROVAL | 3 | same pair, different stage | other, trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL193240 | Roflumilast | approved | APPROVAL | 3 | same pair, different stage | other, trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL4650469 | Depemokimab | approved | APPROVAL | 3 | same pair, different stage | label, other, trial | ClinicalTrials, USAN |
| epilepsy (MONDO_0005027) | CHEMBL2110679 | Iomazenil | approved | APPROVAL | none | only in Open Targets | label | none |
| epilepsy (MONDO_0005027) | CHEMBL327407 | Eterobarb | approved | APPROVAL | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL13209 | Nitrazepam | approved | APPROVAL | 2 | same pair, different stage | other | ClinicalTrials |
| epilepsy (MONDO_0005027) | CHEMBL2087003 | Carisbamate | approved | APPROVAL | 3 | same pair, different stage | ATC, other, trial | ATC, ClinicalTrials |
| epilepsy (MONDO_0005027) | CHEMBL287631 | Progabide | approved | APPROVAL | 2 | same pair, different stage | ATC | ATC |
| epilepsy (MONDO_0005027) | CHEMBL3707389 | AMINO(DIPHENYLHYDANTOIN) Valeric Acid | approved | APPROVAL | -1 | same pair, different stage | ATC | ATC |
| epilepsy (MONDO_0005027) | CHEMBL70418 | Clobazam | approved | APPROVAL | 2 | same pair, different stage | other, trial | ClinicalTrials |
| epilepsy (MONDO_0005027) | CHEMBL93047 | Ethadione | approved | APPROVAL | -1 | same pair, different stage | ATC | ATC |
| epilepsy (MONDO_0005027) | CHEMBL93836 | Valpromide | approved | APPROVAL | 2 | same pair, different stage | ATC | ATC |
| epilepsy (MONDO_0005027) | CHEMBL96 | GAMMA-AMINOBUTYRIC Acid | approved | APPROVAL | 1 | same pair, different stage | ATC | ATC |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2103825 | Cetilistat | approved | APPROVAL | none | only in Open Targets | label, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2106618 | Glisoxepide | approved | APPROVAL | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1064 | Simvastatin | approved | APPROVAL | 3 | same pair, different stage | label, other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1650443 | Trelagliptin | approved | APPROVAL | 3 | same pair, different stage | label, other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1929396 | Anagliptin | approved | APPROVAL | 3 | same pair, different stage | label, other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2105762 | Omarigliptin | approved | APPROVAL | 3 | same pair, different stage | label, other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2107869 | Insulin Degludec | approved | APPROVAL | 3 | same pair, different stage | label, other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2110731 | Tofogliflozin Anhydrous | approved | APPROVAL | 2 | same pair, different stage | label, other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3585580 | Lobeglitazone | approved | APPROVAL | 3 | same pair, different stage | other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL476960 | Voglibose | approved | APPROVAL | 3 | same pair, different stage | label, trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL1201227 | Cycrimine | approved | APPROVAL | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1201569 | Rimabotulinumtoxinb | approved | APPROVAL | none | only in Open Targets | other, trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1096643 | Phenglutarimide | approved | APPROVAL | 2 | same pair, different stage | ATC | ATC |
| Parkinson disease (MONDO_0005180) | CHEMBL1328898 | Melevodopa | approved | APPROVAL | 2 | same pair, different stage | ATC, other, trial | ATC, ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL157138 | Lisuride | approved | APPROVAL | 3 | same pair, different stage | other, trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL1743263 | Dihydroergocryptine | approved | APPROVAL | -1 | same pair, different stage | ATC | ATC |
| Parkinson disease (MONDO_0005180) | CHEMBL1908364 | Dexetimide | approved | APPROVAL | 2 | same pair, different stage | ATC | ATC |
| Parkinson disease (MONDO_0005180) | CHEMBL2104273 | Ethybenztropine | approved | APPROVAL | 2 | same pair, different stage | ATC | ATC |
| Parkinson disease (MONDO_0005180) | CHEMBL2105187 | Mazaticol | approved | APPROVAL | 2 | same pair, different stage | ATC | ATC |
| Parkinson disease (MONDO_0005180) | CHEMBL2107294 | Tropatepine | approved | APPROVAL | 2 | same pair, different stage | ATC | ATC |
| Parkinson disease (MONDO_0005180) | CHEMBL334491 | Budipine | approved | APPROVAL | 2 | same pair, different stage | ATC | ATC |
| Parkinson disease (MONDO_0005180) | CHEMBL3707215 | Etanautine | approved | APPROVAL | -1 | same pair, different stage | ATC | ATC |
| Parkinson disease (MONDO_0005180) | CHEMBL4297087 | Bornaprine | approved | APPROVAL | 2 | same pair, different stage | ATC, other | ATC |
| Parkinson disease (MONDO_0005180) | CHEMBL4594379 | Foslevodopa | approved | APPROVAL | 3 | same pair, different stage | label, other, trial | ClinicalTrials, USAN |
| Parkinson disease (MONDO_0005180) | CHEMBL59 | Dopamine | approved | APPROVAL | 3 | same pair, different stage | other, trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL750 | Zonisamide | approved | APPROVAL | 2 | same pair, different stage | label, trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL108821 | Sitafloxacin Anhydrous | approved | APPROVAL | none | only in Open Targets | label | none |
| pneumonia (MONDO_0005249) | CHEMBL2107486 | Tebipenem Pivoxil | approved | APPROVAL | none | only in Open Targets | label | none |
| pneumonia (MONDO_0005249) | CHEMBL215303 | Garenoxacin | approved | APPROVAL | none | only in Open Targets | label | none |
| pneumonia (MONDO_0005249) | CHEMBL273348 | Tosufloxacin | approved | APPROVAL | none | only in Open Targets | label | none |
| pneumonia (MONDO_0005249) | CHEMBL3317857 | Vaborbactam | approved | APPROVAL | none | only in Open Targets | label | none |
| pneumonia (MONDO_0005249) | CHEMBL426926 | Arbekacin | approved | APPROVAL | none | only in Open Targets | label | none |
| pneumonia (MONDO_0005249) | CHEMBL6068006 | Lascufloxacin | approved | APPROVAL | none | only in Open Targets | label | none |
| pneumonia (MONDO_0005249) | CHEMBL127 | Meropenem | approved | APPROVAL | 3 | same pair, different stage | label, trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL1689063 | Avibactam | approved | APPROVAL | 3 | same pair, different stage | label | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL262777 | Vancomycin | approved | APPROVAL | 3 | same pair, different stage | label, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1451633 | Etofenamate | approved | APPROVAL | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL154111 | Salsalate | approved | APPROVAL | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1556 | Inosine | approved | APPROVAL | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL302795 | Tenoxicam | approved | APPROVAL | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL306043 | Gold Sodium Thiomalate | approved | APPROVAL | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL504 | Dimethyl Sulfoxide | approved | APPROVAL | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL606 | Misoprostol | approved | APPROVAL | none | only in Open Targets | label | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL63323 | Niflumic Acid | approved | APPROVAL | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1201834 | Canakinumab | approved | APPROVAL | 2 | same pair, different stage | other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1503 | Omeprazole | approved | APPROVAL | 1 | same pair, different stage | label, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1743054 | Ozoralizumab | approved | APPROVAL | 2 | same pair, different stage | label, other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2107455 | Iguratimod | approved | APPROVAL | 3 | same pair, different stage | label, other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL3137308 | Peficitinib | approved | APPROVAL | 3 | same pair, different stage | label, other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL416146 | Etoricoxib | approved | APPROVAL | 3 | same pair, different stage | other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4297565 | Certolizumab | approved | APPROVAL | 3 | same pair, different stage | other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL563 | Flurbiprofen | approved | APPROVAL | 1 | same pair, different stage | other | ClinicalTrials |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL1207745 | Beraprost | approved | APPROVAL | 3 | same pair, different stage | label, other, trial | ClinicalTrials |

### Folded boxes (narrower, wider group) (68)

| Disease | Medicine | Name | Sections | Open Targets stage | ChEMBL phase | What | OT refs | ChEMBL refs |
|---|---|---|---|---|---|---|---|---|
| depressive disorder (MONDO_0002050) | CHEMBL107360 | Quinupramine | narrower | none | 2 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL110094 | Melitracen | narrower | none | 3 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL1113 | Amoxapine | narrower | none | 4 | only in ChEMBL | none | ATC, DailyMed |
| depressive disorder (MONDO_0002050) | CHEMBL1192517 | Bifemelane | narrower | none | 2 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL126224 | Iprindole | narrower | none | 4 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL1328913 | Dimetacrine | narrower | none | 2 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL1355 | Sodium Citrate | narrower | none | 4 | only in ChEMBL | none | DailyMed |
| depressive disorder (MONDO_0002050) | CHEMBL1614644 | Imipraminoxide | narrower | none | 2 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL1622 | Folic Acid | narrower | none | 4 | only in ChEMBL | none | ClinicalTrials, DailyMed |
| depressive disorder (MONDO_0002050) | CHEMBL1743259 | Etoperidone | narrower | none | 2 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL18116 | Toloxatone | narrower | none | 4 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL2106996 | Oxaflozane | narrower | none | 2 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL2110816 | Butriptyline | narrower | none | 4 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL21731 | Maprotiline | narrower | none | 4 | only in ChEMBL | none | ATC, ClinicalTrials, DailyMed |
| depressive disorder (MONDO_0002050) | CHEMBL306700 | Viloxazine | narrower | none | 2 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL36591 | Alaproclate | narrower | none | 2 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL370753 | Opipramol | narrower | none | 3 | only in ChEMBL | none | ATC, ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL4105630 | Zuranolone | narrower | none | 4 | only in ChEMBL | none | ATC, ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL580 | Lorazepam | narrower | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL644 | Trimipramine | narrower | none | 4 | only in ChEMBL | none | ATC, ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL87708 | Lofepramine | narrower | none | 4 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL91238 | Iproclozide | narrower | none | 2 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL92401 | Iproniazid | narrower | none | 4 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL95889 | Betaine | narrower | none | 4 | only in ChEMBL | none | DailyMed |
| depressive disorder (MONDO_0002050) | CHEMBL99946 | Levomilnacipran | narrower | none | 4 | only in ChEMBL | none | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL257990 | (+)-TRANYLCYPROMINE | narrower | PHASE_1_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL80 | Naloxone | narrower | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL10878 | Agomelatine | being_studied, narrower | PHASE_1 | 4 | same pair, different stage | trial | ATC, ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1112 | Aripiprazole | narrower | UNKNOWN | 4 | same pair, different stage | trial | ClinicalTrials, FDA |
| depressive disorder (MONDO_0002050) | CHEMBL1118 | Desvenlafaxine | being_studied, narrower | PHASE_3 | 4 | same pair, different stage | trial | ATC, ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1200826 | Lithium Carbonate | narrower | PHASE_3 | 4 | same pair, different stage | trial | ClinicalTrials, DailyMed |
| depressive disorder (MONDO_0002050) | CHEMBL1289110 | Tianeptine | narrower | UNKNOWN | 3 | same pair, different stage | trial | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL1492500 | Dothiepin | narrower | UNKNOWN | 4 | same pair, different stage | trial | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL1870796 | Pivagabine | narrower | PHASE_1 | 2 | same pair, different stage | other | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL284092 | Gepirone | narrower | UNKNOWN | 2 | same pair, different stage | other | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL350221 | Oxitriptan | narrower | PHASE_2 | 4 | same pair, different stage | trial | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL3989843 | Tranylcypromine | being_studied, narrower | PHASE_1_2 | 4 | same pair, different stage | trial | ATC, ClinicalTrials, DailyMed |
| depressive disorder (MONDO_0002050) | CHEMBL439849 | Vilazodone | being_studied, narrower | PHASE_2 | 4 | same pair, different stage | trial | ATC |
| depressive disorder (MONDO_0002050) | CHEMBL741 | Lamotrigine | being_studied, narrower | PHASE_3 | 4 | same pair, different stage | trial | ClinicalTrials, DailyMed |
| epilepsy (MONDO_0005027) | CHEMBL580 | Lorazepam | narrower | none | 3 | only in ChEMBL | none | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1014 | Candesartan Cilexetil | wider_group | none | 3 | only in ChEMBL | none | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1055 | Chlorthalidone | wider_group | none | 3 | only in ChEMBL | none | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1480 | Felodipine | wider_group | none | 3 | only in ChEMBL | none | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL838 | Benazepril | wider_group | none | 3 | only in ChEMBL | none | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1093423 | Luseogliflozin | wider_group | PREAPPROVAL | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5095267 | Beinaglutide | wider_group | UNKNOWN | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1200574 | Sodium Chloride | wider_group | UNKNOWN | 3 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1237 | Lisinopril Anhydrous | wider_group | UNKNOWN | 3 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL435 | Hydrochlorothiazide | wider_group | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5314341 | Glucagon | wider_group | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL6966 | Verapamil | wider_group | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL1359 | Ertapenem | narrower | none | 3 | only in ChEMBL | none | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL1689772 | Omadacycline | narrower | none | 3 | only in ChEMBL | none | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL3291398 | Lefamulin | narrower | none | 3 | only in ChEMBL | none | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL3989974 | Cefiderocol | narrower | none | 3 | only in ChEMBL | none | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL1434 | Minocycline | wider_group | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL1747 | Tobramycin | wider_group | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL177 | Amikacin | wider_group | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL112 | Acetaminophen | wider_group | none | 2 | only in ChEMBL | none | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1908355 | Tenidap | wider_group | PHASE_3 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL493287 | Glucosamine | wider_group | PHASE_3 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1201835 | Ustekinumab | being_studied, narrower | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL3237547 | Cedazuridine | wider_group | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL3301622 | Gilteritinib | wider_group | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL66115 | Doxecitine | narrower | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3237547 | Cedazuridine | wider_group | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| Cushing syndrome (MONDO_0018912) | CHEMBL635 | Prednisone | wider_group | UNKNOWN | none | only in Open Targets | trial | none |
| Cushing syndrome (MONDO_0018912) | CHEMBL650 | Methylprednisolone | wider_group | UNKNOWN | none | only in Open Targets | trial | none |

<details><summary>In trials (In trials list and its two folded boxes) (1258 rows)</summary>

| Disease | Medicine | Name | Sections | Open Targets stage | ChEMBL phase | What | OT refs | ChEMBL refs |
|---|---|---|---|---|---|---|---|---|
| depressive disorder (MONDO_0002050) | CHEMBL1009 | Levodopa | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1076903 | Varenicline | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1149 | Levocarnitine | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1200496 | Calcium | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1201230 | Magnesium | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1201236 | Carbidopa Anhydrous | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1201333 | Lithium | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1201438 | Aldesleukin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1201565 | Epoetin Alfa | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1201566 | Darbepoetin Alfa | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1201581 | Infliximab | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1201774 | Sapropterin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1204644 | Fosfocreatine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1214124 | Perampanel | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1234579 | Nitrous Oxide | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1234886 | Oxygen | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1256 | Isoflurane | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1364 | Pyridoxine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL140 | Curcumin | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1431 | Metformin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1520 | Vardenafil | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL172513 | Carnitine | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1743034 | Ixekizumab | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1765294 | Fluparoxan | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| depressive disorder (MONDO_0002050) | CHEMBL190461 | Cannabidiol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL191083 | Methylene Blue Cation | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1921847 | Aticaprant | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL2021423 | Magnesium Sulfate Anhydrous | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL2103774 | Tibolone | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL2103827 | Droxidopa | being_studied | PHASE_1_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL2105373 | Pregnenolone Succinate | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL2105759 | Baricitinib | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL2108822 | Typhoid Vi Polysaccharide Vaccine | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL2109092 | Epoetin Beta | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL2110814 | Delucemine | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| depressive disorder (MONDO_0002050) | CHEMBL2111101 | Pimavanserin | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL2219642 | Magnesium Chloride Anhydrous | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL2338329 | Roxadustat | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL253363 | Pregnenolone | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL263881 | Lysergide | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL27 | Propranolol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL278703 | Erteberel | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL283800 | Creatine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL284348 | Dalfampridine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL285123 | (D)-SERINE | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL31574 | Fisetin | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL3304244 | LY-2940094 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL3306803 | Lumateperone | being_studied | PHASE_3 | none | only in Open Targets | other, trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL3544785 | N-DESETHYLOXYBUTYNIN | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL3544917 | Rapastinel | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL386630 | Testosterone | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL39 | Serotonin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL3914857 | Zanvipixant | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL3989420 | Beloxepin | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| depressive disorder (MONDO_0002050) | CHEMBL405 | Amphetamine | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL4297535 | Fish Oil Triglycerides | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL440464 | (+/-)NICOTINE | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL451 | Chlordiazepoxide | being_studied | PHASE_2_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL4630622 | Lps | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL465 | Dronabinol | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL4650303 | NV-5138 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL4650310 | IP-2018 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL46740 | Bazedoxifene | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL4802137 | CX-157 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL496634 | Docosapentaenoic Acid | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL5095389 | Salmonella Typhi TY2 Vi Polysaccharide Antigen | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL5314910 | Brezivaptan | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| depressive disorder (MONDO_0002050) | CHEMBL589 | Ropinirole | being_studied | PHASE_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL595 | Pioglitazone | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL612 | Dextroamphetamine | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL771 | Cycloserine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL8085 | Lysine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL888 | Gemcitabine | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL953 | Entacapone | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| depressive disorder (MONDO_0002050) | CHEMBL1042 | Cholecalciferol | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1088977 | Ademetionine | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL12420 | N,N-DIMETHYLTRYPTAMINE | new_in_trials | PHASE_1 | 2 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1373 | Modafinil | being_studied | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL139 | Diclofenac | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1496 | Rosuvastatin | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1521 | Zaleplon | being_studied | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL2364614 | Liafensine | new_in_trials | PHASE_1 | 2 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL25 | Aspirin | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL267936 | Mecamylamine | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL291962 | Leucine | new_in_trials | PHASE_2 | 0.5 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL3545305 | Cibinetide | new_in_trials | PHASE_2 | 1 | same pair, different stage | other | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL3545406 | LY2940094 | new_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL367149 | Doconexent | more_in_trials | EARLY_PHASE_1 | 3 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL3833369 | Fish Oil | more_in_trials | PHASE_1_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL3989727 | Vitamin E | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL4227736 | Toludesvenlafaxine | more_in_trials | PHASE_3 | 1 | same pair, different stage | other, trial | ClinicalTrials, USAN |
| depressive disorder (MONDO_0002050) | CHEMBL4298065 | OMEGA-3 Fatty Acids | more_in_trials | EARLY_PHASE_1 | 3 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL45 | Melatonin | more_in_trials | PHASE_2_3 | 3 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL452 | Clonazepam | being_studied | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL460026 | Icosapent | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL52440 | Dextromethorphan | being_studied | PHASE_3 | 2 | same pair, different stage | other, trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL526 | Propofol | being_studied | PHASE_2_3 | 0.5 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL573 | Niacin | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL600 | Acetylcysteine | more_in_trials | PHASE_3 | 0.5 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL7257 | Mebufotenin | new_in_trials | PHASE_1_2 | 2 | same pair, different stage (compatible range) | other, trial | INN |
| depressive disorder (MONDO_0002050) | CHEMBL796 | Methylphenidate | being_studied | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL807 | Memantine | being_studied | PHASE_2_3 | 3 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL940 | Gabapentin | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL1094785 | Carmoterol | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL112 | Acetaminophen | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1172 | Desloratadine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1189780 | Nafagrel | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1200384 | Betamethasone Dipropionate | being_studied | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1200391 | Tromethamine | more_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1200878 | Triamcinolone Hexacetonide | being_studied | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1200929 | Zinc Sulfate | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1201207 | Betamethasone Phosphoric Acid | being_studied | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1201230 | Magnesium | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1201459 | Desoxyribonuclease | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1201581 | Infliximab | more_in_trials | PHASE_3 | none | only in Open Targets | other, trial | none |
| asthma (MONDO_0004979) | CHEMBL1201631 | Insulin Human | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1201646 | Inulin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1201823 | Abatacept | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1201828 | Eculizumab | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1201891 | Deflazacort | being_studied | PHASE_2_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1206833 | Iralukast | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1215923 | Bimosiamose | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1219 | Rabeprazole | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1234886 | Oxygen | more_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| asthma (MONDO_0004979) | CHEMBL1329032 | Isospaglumic Acid | more_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1431 | Metformin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1433 | Doxycycline Anhydrous | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1451 | Triamcinolone | being_studied | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1453416 | Isbufylline | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1628662 | Foropafant | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL172513 | Carnitine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL1742475 | Flezelastine | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1742483 | Resolvin E1 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1742989 | Bavituximab | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1743083 | Tregalizumab | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| asthma (MONDO_0004979) | CHEMBL18132 | SR-2640 | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL1940832 | Milveterol | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| asthma (MONDO_0004979) | CHEMBL20403 | ZD-2138 | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2104074 | Ataprost | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2104187 | Butixocort | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2104625 | Quinotolast | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2104704 | Noberastine | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2104845 | Ontazolast | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2104988 | Tipelukast | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2105217 | Pirodomast | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2105475 | Broxaterol | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2105653 | Setileuton | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL2105906 | Bamaquimast | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2106626 | Acreozast | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2106994 | Pumafentrine | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2107428 | Israpafant | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2108167 | Vepalimomab | new_in_trials | PHASE_1_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2108208 | Lenercept | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2108568 | Trebananib | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2108659 | TRIGLYCERIDES, MEDIUM-CHAIN | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL2109452 | MEDI-4212 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2110947 | Picumeterol | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2111055 | Tibenelast | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2111113 | Fosfructose | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2181753 | AM-211 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL22016 | Ablukast | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL22542 | Imitrodast | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL2364648 | Guselkumab | more_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL260933 | Gs 6201 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL267345 | Amphotericin B | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL275835 | Darbufelone | new_in_trials | PHASE_2_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL278570 | Sulukast | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL290352 | CEP-1347 | new_in_trials | PHASE_2_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL316040 | Tepoxalin | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL33 | Levofloxacin Anhydrous | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL350221 | Oxitriptan | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL3544941 | RG7185 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL3545087 | GSK159802 | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| asthma (MONDO_0004979) | CHEMBL3695568 | JNJ-49095397 | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL3707446 | Rivipansel | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL3989846 | Mequitamium Iodide | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL4085457 | Ritlecitinib | more_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL418551 | RG-7152 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL4297287 | HT-0712 | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL4297356 | AZD-8848 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL4297402 | VP-14637 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL4297507 | Delgocitinib | more_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL4297652 | Antimony | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL4297663 | Ambroxol Acefyllinate | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL4297902 | AZX-100 | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL4297913 | BITS-7201A | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL4298042 | MEDIUM-CHAIN Triglycerides | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL4447181 | Londamocitinib | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| asthma (MONDO_0004979) | CHEMBL4483575 | Remibrutinib | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL4594414 | Mitoquinol Cation | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL4594567 | Rocatinlimab | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL4594606 | ANTI-PSGL-1 Antibody SELK2 | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| asthma (MONDO_0004979) | CHEMBL4630684 | Silymarin | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL4650312 | PF-5212372 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL4650400 | Incomplete FREUND'S Adjuvant | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL480 | Lansoprazole | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL4802182 | THR-18 | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL4802195 | Atuliflapon | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL4994054 | Acloproxalap | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL521 | Ibuprofen | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL5314398 | GRC-6211 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL5314681 | Freneslerbart | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL5314691 | Mevonlerbart | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL5314848 | Lunsekimig | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| asthma (MONDO_0004979) | CHEMBL5314882 | Solrikitug | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL59356 | Atreleuton | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL5940975 | RG6341 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL6068474 | Tilrekimig | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL632 | Betamethasone | being_studied | PHASE_3 | none | only in Open Targets | trial | none |
| asthma (MONDO_0004979) | CHEMBL88712 | Veliflapon | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| asthma (MONDO_0004979) | CHEMBL114551 | GW-274150 | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL1200574 | Sodium Chloride | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL1201570 | Anakinra | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL1487 | Atorvastatin | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL1738699 | N6022 | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL2109070 | Lactobacillus Acidophilus | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL2109463 | GSK-679586A | new_in_trials | PHASE_1 | 2 | same pair, different stage | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL2216859 | Nemiralisib | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL2386081 | Setipiprant | new_in_trials | PHASE_3 | 2 | same pair, different stage | other, trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL267476 | Linoleic Acid | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL367149 | Doconexent | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL460026 | Icosapent | more_in_trials | PHASE_2_3 | 3 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL464982 | Gamolenic Acid | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL503 | Lovastatin | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL5314499 | Aderamastat | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | USAN |
| asthma (MONDO_0004979) | CHEMBL5315002 | Verekitug | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials, USAN |
| asthma (MONDO_0004979) | CHEMBL6068013 | Frevecitinib | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | USAN |
| asthma (MONDO_0004979) | CHEMBL6068104 | Comekibart | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL6068152 | Ocankitug | new_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL64391 | Itraconazole | more_in_trials | PHASE_2_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL7890 | L-NAME | new_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL870 | Alendronic Acid | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| epilepsy (MONDO_0005027) | CHEMBL106124 | Senktide | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL1201451 | Albumin Human | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL1397886 | Loreclezole | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL1467 | Allopurinol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL1743007 | Daratumumab | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL1812161 | Vatiquinone | new_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL182066 | Radiprodil | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL1880349 | 2-DEOXY-D-GLUCOSE | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL209821 | Naluzotan | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL2104646 | Dezinamide | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL2107801 | Resequinil | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL22916 | Ameltolide | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL269732 | Tacrolimus Anhydrous | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL27 | Propranolol | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL291962 | Leucine | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL3092995 | JNJ-26489112 | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL318191 | Tonabersat | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL3337527 | JNJ-40411813 | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL367149 | Doconexent | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL3833333 | Nabiximols | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL3989601 | Losigamone | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL3989682 | Becampanel | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL39933 | Carabersat | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL413 | Sirolimus | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL4297585 | Triheptanoin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL465 | Dronabinol | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL4650313 | Zandatrigine | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL471638 | Valrocemide | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL5095264 | Azetukalner | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL53 | Apomorphine | more_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| epilepsy (MONDO_0005027) | CHEMBL550961 | Diazepinomicin | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL6068317 | Vormatrigine | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL717 | Medroxyprogesterone Acetate | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL807 | Memantine | being_studied | PHASE_1 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL809 | Sertraline | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL98 | Vorinostat | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| epilepsy (MONDO_0005027) | CHEMBL1200574 | Sodium Chloride | more_in_trials | PHASE_1 | 3 | same pair, different stage | trial | ClinicalTrials |
| epilepsy (MONDO_0005027) | CHEMBL2387742 | Cannabidivarin | new_in_trials | PHASE_2 | 1 | same pair, different stage | other | ClinicalTrials |
| epilepsy (MONDO_0005027) | CHEMBL4297521 | Padsevonil | new_in_trials | PHASE_3 | 1 | same pair, different stage | other, trial | ClinicalTrials, USAN |
| epilepsy (MONDO_0005027) | CHEMBL4298065 | OMEGA-3 Fatty Acids | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| epilepsy (MONDO_0005027) | CHEMBL45 | Melatonin | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| epilepsy (MONDO_0005027) | CHEMBL71752 | Vinpocetine | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| epilepsy (MONDO_0005027) | CHEMBL723 | Carvedilol | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| epilepsy (MONDO_0005027) | CHEMBL742 | Ketamine | being_studied | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL107 | Colchicine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1082 | Amoxicillin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1096 | Amlexanox | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1140 | Niacinamide | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1162496 | 3-HYDROXYBUTYRIC ACID, (+/-)- | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1163 | Atazanavir | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1164729 | Febuxostat | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL118 | Celecoxib | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL118722 | Tributyrin | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201087 | Cabergoline | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201228 | Chromium | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201247 | Goserelin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201304 | Indocyanine Green Acid Form | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201472 | Icodextrin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201570 | Anakinra | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201574 | Onabotulinumtoxina | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201583 | Bevacizumab | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201621 | Somatropin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201716 | Mecasermin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201723 | Sinecatechins | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201772 | Prasugrel | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1208974 | Salacinol | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1232583 | Indeglitazar | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1236395 | Trehalose | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1237023 | Denosumab | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1237025 | Pegloticase | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1269258 | CE-326597 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1276308 | Mifepristone | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL134 | Clonidine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL137 | Metronidazole | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1393 | Spironolactone | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1399 | Anastrozole | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1433 | Doxycycline Anhydrous | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1476022 | Nomegestrol Acetate | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1504 | Triamcinolone Acetonide | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1509 | Drospirenone | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1522 | Eszopiclone | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1528 | Sodium Fluoride | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1534 | Riboflavin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1556 | Inosine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1624 | Levothyroxine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1628688 | Zibotentan | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1743020 | Foralumab | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL175247 | Orlistat | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1753 | Clindamycin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1761322 | MK-0736 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1762621 | Bardoxolone Methyl | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL187734 | Tetradecylthioacetic Acid | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL189568 | Buloxibutid | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL19 | Methazolamide | more_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL19019 | Naltrexone | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL190461 | Cannabidiol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL192 | Sildenafil | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2028661 | Azilsartan Medoxomil | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL204021 | Darapladib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2104619 | Ocaperidone | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2104988 | Tipelukast | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2107067 | Testosterone Undecanoate | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2107882 | Relaxin | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2107920 | Ox Bile | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2108086 | Sulodexide | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2108221 | Aloe | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2108467 | GINSENG, Asian | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2108597 | Ferric Carboxymaltose | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2108973 | Insulin HUMAN, Isophane | being_studied | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2109377 | Pamrevlumab | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2109458 | AMG-108 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2109475 | PG-102 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2109540 | Alirocumab | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2109606 | GSK-1070806 | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL218490 | Dorzolamide | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2219536 | Mipomersen | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL224867 | Taurocholic Acid | new_in_trials | PHASE_1_2 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2364655 | Evolocumab | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2393130 | Apabetalone | new_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2396661 | Alpelisib | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL272427 | Taurursodiol | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL279260 | Rafabegron | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL284906 | Nicorandil | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL29411 | Thymol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3137301 | Sacubitril | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL317094 | Imidapril | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3260505 | MBX-2982 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3338194 | BMS-903452 | new_in_trials | PHASE_1 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3544994 | Volanesorsen | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3545278 | ATX08-001 | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3545305 | Cibinetide | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3545318 | REXLEMESTROCEL-L | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3545393 | XL550 | more_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3617964 | Alvelestat | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL367149 | Doconexent | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3673096 | JTT-251 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3707228 | Plozalizumab | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3707347 | Verinurad | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3707365 | Bemiparin | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL374385 | NCX-4016 | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3833369 | Fish Oil | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL386630 | Testosterone | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL389621 | Hydrocortisone | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3988900 | Zinc Oxide | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3989794 | Daglutril | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3990804 | Edaglitazone | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4068611 | Relacorilant | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4091374 | Lanifibranor | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4297214 | Praliciguat | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4297259 | ALT-2074 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4297504 | Beloranib | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4297626 | Nidufexor | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4297635 | Setogepram | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4297651 | Aclimostat | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4297672 | Methylcobalamin | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4297936 | Recombinant Human KALLIKREIN-1 | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4298055 | Aldafermin | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4298197 | Vupanorsen | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL429844 | ORE-1001 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL434394 | Nebivolol | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL438497 | Nicotinamide Riboside | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4457723 | BMS-741672 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL45 | Melatonin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL454801 | Ubidecarenone | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4549658 | PF-06835919 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4594389 | Efruxifermin | new_in_trials | PHASE_1 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4594424 | TZP-102 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4594475 | GLUCAGON-LIKE Peptide 1 | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL460026 | Icosapent | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL462653 | Isosteviol | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4646510 | Cofrogliptin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4650373 | Apelin | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4650412 | Olestra | new_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4650495 | Pegsebrenatide | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL46740 | Bazedoxifene | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL471737 | Ivabradine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4747845 | BGP-15 | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL480 | Lansoprazole | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4802167 | BMS-770767 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4802179 | Physioneal | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL483254 | Panobinostat | more_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL489095 | Camicinal | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL493287 | Glucosamine | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL499 | Timolol | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5072532 | BMS-820132 | new_in_trials | PHASE_1 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL508583 | Trodusquemine | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5095165 | Selonabant | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5095178 | Epeleuton | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5095242 | Ninerafaxstat | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5095347 | INCB-13739 | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5095363 | Golocdacimab | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL510095 | Ginsenoside Re | new_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL517712 | Atropine | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL526 | Propofol | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5314385 | CP-778875 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5314405 | CLX-0921 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5314422 | Berberine Ursodeoxycholate | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5314513 | Clofutriben | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5314566 | Vicasinabin | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5314704 | Rilparencel | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5314744 | Gulgafafusp Alfa | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5314751 | Maridebart Cafraglutide | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5314776 | Survodutide | new_in_trials | PHASE_3 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5314864 | Petrelintide | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5314895 | Visepegenatide | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5314971 | Menaquinone 6 | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5409389 | NT-0796 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL569766 | CHEMBL569766 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5750400 | Ofirnoflast | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL576 | Succinic Acid | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL578 | Enalapril | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL592054 | Imiglitazar | new_in_trials | PHASE_3 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL6068035 | Vicadrostat | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL6068040 | Aleniglipron | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL6068241 | Efsubaglutide Alfa | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL6068245 | Emugrobart | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL6068351 | ROTAVIRUS, Live Attenuated | more_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL6068358 | ROTAVIRUS, Live | more_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL6068462 | Eloralintide | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL6068487 | Macupatide | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL6068617 | MEDI-7219 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL659 | Galantamine | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL715 | Olanzapine | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL71595 | Hydrogen Peroxide | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL787 | Montelukast | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL79 | Lidocaine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL83626 | Succinobucol | new_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL846 | Calcitriol | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL849 | Triclosan | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL89598 | Vigabatrin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL914 | Fexofenadine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL9194 | Atrasentan | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL945 | Amiloride | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL9509 | Silibinin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1095097 | Eplerenone | more_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201539 | Insulin Pork | being_studied | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201834 | Canakinumab | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1222250 | Dextrose | more_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1232131 | Dobesilic Acid | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1234886 | Oxygen | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL13 | Metoprolol | more_in_trials | PHASE_2_3 | 3 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1502 | Pantoprazole | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1536 | Ergocalciferol | more_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL154111 | Salsalate | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1560 | Captopril | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1639 | Aliskiren | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1697733 | Acetylcarnitine | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1743026 | Gevokizumab | new_in_trials | PHASE_3 | 2 | same pair, different stage | other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1751 | Digoxin | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1771 | Clopidogrel | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL191 | Losartan | more_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL193240 | Roflumilast | more_in_trials | PHASE_3 | 2 | same pair, different stage | other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1938870 | MK-8245 | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2103824 | Arhalofenate | new_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2107910 | Olive Oil | more_in_trials | PHASE_1 | 0.5 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2108305 | Insulin Tregopil | new_in_trials | PHASE_2_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2108924 | Cinnamon | new_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2359370 | Mecobalamin | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL2401865 | Oxyntomodulin | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL295698 | Levoketoconazole | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL33864 | Lipoic ACID, Alpha | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL345714 | Acipimox | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL35 | Furosemide | more_in_trials | PHASE_1 | 3 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL3989727 | Vitamin E | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL412262 | Ibipinabant | new_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL41286 | Diacerein | more_in_trials | PHASE_3 | 2 | same pair, different stage | other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4297284 | Bezisterim | new_in_trials | PHASE_3 | 2 | same pair, different stage | other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4297576 | Efinopegdutide | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4297912 | Bifidobacterium SPP. | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4298213 | Volagidemab | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | other, trial | ClinicalTrials, USAN |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4303545 | SB-756050 | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4650398 | Hepalatide | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL4802213 | Pegloxenatide | more_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL5315028 | Nisotirostide | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL600 | Acetylcysteine | more_in_trials | PHASE_2 | 0.5 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL6068392 | Icovamenib | new_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL667 | Acetylcholine | more_in_trials | PHASE_1 | 2 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL894 | Bupropion | more_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL957 | Bosentan | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL1017 | Telmisartan | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1072 | Bumetanide | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1082 | Amoxicillin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL11298 | Serine | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1164729 | Febuxostat | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL118 | Celecoxib | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1201556 | Becaplermin | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1201565 | Epoetin Alfa | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1201566 | Darbepoetin Alfa | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1201568 | Pegfilgrastim | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1201649 | ESTROGENS, Conjugated | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL12098 | SCH-211803 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1231 | Oxybutynin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1231840 | Carbon Monoxide | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1232993 | Gadolinium | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1243298 | Quilostigmine | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1294 | Quinidine | more_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL134 | Clonidine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL134713 | GTS-21 | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1357517 | Dexefaroxan | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1471 | Aprepitant | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1503 | Omeprazole | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1522 | Eszopiclone | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1535 | Hydroxychloroquine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1536 | Ergocalciferol | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL1823681 | Etilevodopa | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL2027925 | Capeserod | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL2068839 | Rislenemdaz | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL2104184 | Brasofensine | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL2104682 | Nebracetam | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL2108165 | Valerian | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL2109128 | Lenograstim | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL2151437 | AZD0328 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL21536 | Xanomeline | being_studied | PHASE_2 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL219631 | Besonprodil | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL25263 | Miridesap | new_in_trials | PHASE_1_2 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL254206 | PT-320 | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL256087 | Menthol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL262777 | Vancomycin | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL272427 | Taurursodiol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL27508 | KF-17837 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL279597 | Alanine | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL282614 | Eltoprazine | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL284348 | Dalfampridine | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL29757 | D-ASPARTATE | new_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL3545232 | AQW051 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL3545351 | AV-101 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL3707322 | Letibotulinumtoxina | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL3989943 | Dapansutrile | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL403 | Sulbactam | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL416146 | Etoricoxib | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL41763 | (+)-MENTHOL | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL42 | Clozapine | being_studied | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL4297257 | Albuvirtide | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL4297525 | Relamorelin | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL4297561 | EPI-589 | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL4297620 | Solriamfetol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL4297622 | Rovatirelin | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL4297831 | Spartalizumab | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL4297862 | Botulinum Toxin Type A | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL4298189 | Eladocagene Exuparvovec | being_studied | PHASE_1 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL440464 | (+/-)NICOTINE | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL452 | Clonazepam | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL45305 | Befiradol | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL4571075 | BMS-984923 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL4630684 | Silymarin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL489095 | Camicinal | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL5095095 | Dalzanemdor | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL5095280 | Monosialotetrahexosylganglioside Sodium | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL520733 | Semagacestat | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL521606 | Nadolol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL592868 | Estrogen | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL652 | Flecainide | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL69271 | Naxagolide | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL71752 | Vinpocetine | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL723 | Carvedilol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL7303 | Arecoline | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| Parkinson disease (MONDO_0005180) | CHEMBL744 | Riluzole | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL799 | Cilostazol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL809 | Sertraline | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL914 | Fexofenadine | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL982 | Nalmefene | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Parkinson disease (MONDO_0005180) | CHEMBL118722 | Tributyrin | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL1431 | Metformin | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL1648 | Isradipine | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL165 | Resveratrol | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL1741 | Clarithromycin | more_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL1794791 | Oxaloacetate | new_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL2103827 | Droxidopa | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL2108035 | Incobotulinumtoxina | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL2108380 | Liatermin | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL2109092 | Epoetin Beta | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL220808 | Sarizotan | new_in_trials | PHASE_3 | 2 | same pair, different stage | other, trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL2346738 | Dipraglurant | new_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | other, trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL290352 | CEP-1347 | new_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL3421729 | Mevidalen | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials, USAN |
| Parkinson disease (MONDO_0005180) | CHEMBL407 | Flumazenil | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL413 | Sirolimus | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL4297184 | Ciforadenant | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | other | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL4297224 | Blarcamesine | new_in_trials | PHASE_1 | 2 | same pair, different stage | other | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL4297284 | Bezisterim | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL4297766 | Hydrogen | new_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL4298077 | Prasinezumab | new_in_trials | PHASE_3 | 2 | same pair, different stage | other, trial | ClinicalTrials, USAN |
| Parkinson disease (MONDO_0005180) | CHEMBL438497 | Nicotinamide Riboside | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL45 | Melatonin | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL4650337 | Ulotaront | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | USAN |
| Parkinson disease (MONDO_0005180) | CHEMBL4650368 | Irsenontrine | new_in_trials | PHASE_2 | 1 | same pair, different stage | other | USAN |
| Parkinson disease (MONDO_0005180) | CHEMBL4802203 | Solengepras | new_in_trials | PHASE_3 | 2 | same pair, different stage | other, trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL4802240 | Foscarbidopa | new_in_trials | PHASE_3 | 1 | same pair, different stage | other, trial | USAN |
| Parkinson disease (MONDO_0005180) | CHEMBL502 | Donepezil | being_studied | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL5095419 | Fosgonimeton | new_in_trials | PHASE_2 | 1 | same pair, different stage | other | USAN |
| Parkinson disease (MONDO_0005180) | CHEMBL5314586 | Nevadistinel | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | USAN |
| Parkinson disease (MONDO_0005180) | CHEMBL5314657 | Bemdaneprocel | new_in_trials | PHASE_3 | 2 | same pair, different stage | other, trial | INN, USAN |
| Parkinson disease (MONDO_0005180) | CHEMBL611 | Terazosin | more_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL641 | Atomoxetine | more_in_trials | PHASE_3 | 0.5 | same pair, different stage | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL650 | Methylprednisolone | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL70927 | Deferiprone | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL787 | Montelukast | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL1017 | Telmisartan | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL107 | Colchicine | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL1201207 | Betamethasone Phosphoric Acid | being_studied | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL1201599 | Human Immunoglobulin G | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL1201670 | Sargramostim | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL1201685 | Enoxaparin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL1229211 | Dolutegravir | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL129 | Zidovudine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL134561 | Iclaprim | more_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| pneumonia (MONDO_0005249) | CHEMBL141 | Lamivudine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL1451 | Triamcinolone | being_studied | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL1496 | Rosuvastatin | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL1536 | Ergocalciferol | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL161381 | EMTRICITABINE, (+/-)- | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL1628385 | Procaine Benzylpenicillin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL174 | Ampicillin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL1743039 | Mavrilimumab | new_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL1757 | Fosfomycin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL184 | Acyclovir | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL191 | Losartan | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL191083 | Methylene Blue Cation | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL2028850 | Icatibant | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL2108396 | Defibrotide | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL2109343 | Leronlimab | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL2109636 | Vilobelimab | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL2111107 | Sugammadex | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL2158685 | ABC-294640 | new_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL223228 | Efavirenz | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL23588 | Flufenamic Acid | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL263886 | Modithromycin | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL27 | Propranolol | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL273386 | 2,4-DINITROPHENOL | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL3137343 | Pembrolizumab | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL3235620 | Antroquinonol | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL3707247 | Ozanimod | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL3989929 | Azeliragon | new_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL3989986 | Ravulizumab | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL403 | Sulbactam | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL413 | Sirolimus | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL4297879 | .ALPHA.1-PROTEINASE Inhibitor Human | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL4297885 | Solnatide | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| pneumonia (MONDO_0005249) | CHEMBL4437054 | Rilematovir | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL4468815 | Ziresovir | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL45 | Melatonin | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL4594526 | Tosatoxumab | new_in_trials | PHASE_1_2 | none | only in Open Targets | other, trial | none |
| pneumonia (MONDO_0005249) | CHEMBL483 | Tenofovir Anhydrous | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL494 | Iloprost | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL507674 | Cefoperazone | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL5314888 | Troculeucel | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL5315029 | MAS-825 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL58061 | CO-TRIMOXAZOLE | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL584 | Nelfinavir | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL595 | Pioglitazone | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL6067485 | Gentamicin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL632 | Betamethasone | being_studied | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL71 | Chlorpromazine | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL76 | Chloroquine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL79 | Lidocaine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL852 | Melphalan | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL885 | Emtricitabine | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL960 | Leflunomide | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pneumonia (MONDO_0005249) | CHEMBL1042 | Cholecalciferol | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL1200689 | Nitric Oxide | more_in_trials | EARLY_PHASE_1 | 3 | same pair, different stage | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL1201451 | Albumin Human | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL1201570 | Anakinra | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL1229 | Oseltamivir | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL1353 | Sodium Bicarbonate | more_in_trials | PHASE_1_2 | 0.5 | same pair, different stage | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL2103872 | Ceftolozane | more_in_trials | PHASE_1 | 3 | same pair, different stage | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL2105759 | Baricitinib | being_studied | PHASE_2_3 | 3 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL2107811 | Zabofloxacin | new_in_trials | PHASE_3 | 2 | same pair, different stage | other | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL2108730 | Sarilumab | more_in_trials | PHASE_2_3 | 3 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL398435 | Ticagrelor | more_in_trials | PHASE_1 | 3 | same pair, different stage | trial | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL5095486 | Rildinadstrocel | new_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1042 | Cholecalciferol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1046 | Aminocaproic Acid | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL107 | Colchicine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1090089 | Pamapimod | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1140 | Niacinamide | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL115653 | Cipemastat | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL11672 | Roquinimex | more_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1172 | Desloratadine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL119385 | Neflamapimod | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL119709 | IB-MECA | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1200496 | Calcium | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1201207 | Betamethasone Phosphoric Acid | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1201228 | Chromium | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1201438 | Aldesleukin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1201565 | Epoetin Alfa | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1201567 | Filgrastim | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1201568 | Pegfilgrastim | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1256391 | Pirfenidone | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1320667 | VGX-1027 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL140 | Curcumin | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1440 | Tetracycline | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1451 | Triamcinolone | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1467 | Allopurinol | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1522 | Eszopiclone | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1536 | Ergocalciferol | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL165 | Resveratrol | more_in_trials | PHASE_3 | none | only in Open Targets | other, trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL172513 | Carnitine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1742483 | Resolvin E1 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1742992 | Blinatumomab | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1742995 | Briakinumab | being_studied | PHASE_1 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL17976 | Resiniferatoxin | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1835207 | Apricoxib | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL19019 | Naltrexone | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL191 | Losartan | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL193240 | Roflumilast | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL19612 | Spermidine | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2005186 | Belumosudil | more_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2031465 | AZD-6703 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2074847 | Interleukin 6 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2104958 | Camobucol | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2105659 | Varespladib Methyl | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2107844 | Briobacept | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2107941 | Poison Oak Extract | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2108054 | Tadekinig Alfa | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2108187 | Clenoliximab | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2108566 | Nerelimomab | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2108661 | Vehicle | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2108738 | Nivolumab | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2108981 | Antilymphocyte Immunoglobulin (HORSE) | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2109128 | Lenograstim | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2109334 | Inebilizumab | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2177736 | (REL)-P505-15 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2336071 | Siponimod | more_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2348780 | Vamorolone | being_studied | PHASE_1 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL272427 | Taurursodiol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL274893 | SC-57666 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL284906 | Nicorandil | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL325041 | Bortezomib | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL3545117 | AVE-9940 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL3545138 | PRT-2607 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL3685811 | MK-8457 | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL3707396 | EVT401 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL3833307 | Satralizumab | being_studied | PHASE_3 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL3833333 | Nabiximols | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL417675 | Palmidrol | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL42126 | Piclamilast | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL422704 | Cannabichromene | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4297363 | UCB-1184197 | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4297643 | Apilimod | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4297681 | AB-101 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4297787 | Monalizumab | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4297797 | NNC0114-0006 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4297808 | Dazukibart | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4297995 | Bazlitoran | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4298065 | OMEGA-3 Fatty Acids | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4298130 | Plamotamab | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4298134 | Obexelimab | new_in_trials | PHASE_1_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4298212 | Ravagalimab | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL429876 | Cilengitide | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL437526 | Pralnacasan | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL44 | Genistein | more_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL450940 | Prinaberel | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL454801 | Ubidecarenone | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL456341 | Lenabasum | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4594463 | Avdoralimab | new_in_trials | PHASE_1 | none | only in Open Targets | other, trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4594476 | Imvotamab | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4594518 | Lutikizumab | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4594564 | Tesnatilimab | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL459769 | Tasocitinib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4650245 | Rozibafusp Alfa | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4650336 | Emvododstat | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4650429 | Tozinameran | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4650491 | Elasomeran | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL5073622 | TAK-020 | new_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL5095097 | Edecesertib | new_in_trials | PHASE_2 | none | only in Open Targets | other, trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL5095147 | Rapcabtagene Autoleucel | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL5095293 | Telitacicept | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL5095370 | Tulisokibart | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL5314525 | Leramistat | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL5314888 | Troculeucel | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL573 | Niacin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL6068039 | Zemprocitinib | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL6068160 | Pacibekitug | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL6068198 | Afimkibart | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL6068226 | Cizutamig | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL6068301 | Surovatamig | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL6068475 | Zolacabtagene Autoleucel | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL628 | Pentoxifylline | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL632 | Betamethasone | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL637 | Venlafaxine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL70 | Morphine | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL76688 | Sivelestat | more_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL86473 | Vanadate | new_in_trials | PHASE_3 | none | only in Open Targets | other | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL870 | Alendronic Acid | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL877 | Tranexamic Acid | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL964 | Disulfiram | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL973 | Teriflunomide | more_in_trials | PHASE_3 | none | only in Open Targets | other, trial | none |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1168 | Ramipril | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1200574 | Sodium Chloride | more_in_trials | PHASE_1 | 2 | same pair, different stage | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1200878 | Triamcinolone Hexacetonide | being_studied | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1237023 | Denosumab | more_in_trials | PHASE_2 | 3 | same pair, different stage | other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1448 | Niclosamide | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1568 | Fludarabine | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1697771 | Rebamipide | more_in_trials | PHASE_1_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1742990 | Belatacept | being_studied | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1908391 | Masitinib | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2108063 | Zanolimumab | new_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2109250 | TGN-1412 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2109513 | PD-360324 | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2109530 | ASK-8007 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL2109598 | BIIB-023 | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL3039513 | Decernotinib | new_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL3989727 | Vitamin E | more_in_trials | PHASE_2_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4297284 | Bezisterim | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4297674 | Branebrutinib | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4298076 | Bevifimod | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4298204 | Efavaleukin Alfa | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4298210 | Iscalimab | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL4594357 | Ianalumab | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL5416250 | Ocadusertib | new_in_trials | PHASE_2 | 1 | same pair, different stage | other, trial | USAN |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL914 | Fexofenadine | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1006 | Amifostine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL109480 | Tanespimycin | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL118218 | Irofulven | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1201199 | Leuprolide | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1201564 | Interferon GAMMA-1B | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1201568 | Pegfilgrastim | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1201587 | Alemtuzumab | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1201608 | MUROMONAB-CD3 | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1201821 | Palifermin | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1289926 | Axitinib | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1351 | Carboplatin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1425 | Mercaptopurine Anhydrous | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1535 | Hydroxychloroquine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1554 | Dactinomycin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1580 | Pentostatin | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1619 | Cladribine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL16498 | SJG-136 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1679 | Leucovorin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1738 | Dexrazoxane | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1742992 | Blinatumomab | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL18442 | Plerixafor | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1908397 | KW-2449 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1976040 | Adavosertib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2103839 | Ridaforolimus | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2103879 | Ganetespib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2105737 | Sonidegib | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2107881 | Regramostim | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2108494 | Interferon | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2108508 | Interferon ALFA-2A | being_studied | PHASE_3 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2108546 | Pegaspargase | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2108981 | Antilymphocyte Immunoglobulin (HORSE) | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2108989 | Asparaginase | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2109128 | Lenograstim | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2109134 | Molgramostim | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2109150 | Lintuzumab | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2216870 | Idelalisib | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL228814 | Ispinesib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL231616 | Triapine | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2386346 | RO-5045337 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL260046 | Evofosfamide | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL305686 | Cordycepin | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL3137343 | Pembrolizumab | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL3187723 | Binimetinib | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL3545403 | BMS-833923 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL359164 | Troxacitabine | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL3688339 | Melk Inhibitor | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL370100 | Rebeccamycin | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL384467 | Dexamethasone | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL39541 | DOLASTATIN-10 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL3989978 | Prexigebersen | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL402548 | Danusertib | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL408513 | Belinostat | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL428647 | Paclitaxel | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL428690 | Alvocidib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL4297763 | GTI-2040 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL4298190 | Omidubicel | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL449158 | Bryostatin 1 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL4650374 | APG-2575 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL4650410 | Novaferon | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL481 | Irinotecan | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL495727 | AT-9283 | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL513 | Carmustine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL53463 | Doxorubicin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL608533 | Midostaurin | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL635 | Prednisone | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL650 | Methylprednisolone | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL84 | Topotecan | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL888 | Gemcitabine | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL90555 | Vincristine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL925 | Tyrosine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL101253 | Vatalanib | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1096882 | Fludarabine Phosphate | being_studied | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1117 | Idarubicin | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1201182 | Temsirolimus | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1201561 | Peginterferon ALFA-2B | being_studied | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1201567 | Filgrastim | being_studied | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1456 | Mycophenolate Mofetil | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1489 | Azacitidine | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL160 | Cyclosporine | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL178 | Daunorubicin | more_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL180022 | Neratinib | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL1908360 | Everolimus | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL2108611 | Inotuzumab Ozogamicin | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL269732 | Tacrolimus Anhydrous | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL289228 | Tipifarnib | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL3125702 | Navtemadlin | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL3707227 | Atezolizumab | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL3833373 | Avelumab | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL3989868 | Tucatinib | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL413 | Sirolimus | more_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL4130229 | Vodobatinib | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL4297478 | Vamotinib | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL4297772 | INTERLEUKIN-7 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL4297811 | PR1 Leukemia Peptide Vaccine | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL4297813 | PRI-724 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL4297819 | Ropeginterferon ALFA-2B | being_studied | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL44657 | Etoposide | more_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL460026 | Icosapent | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL46286 | Omacetaxine Mepesuccinate | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL4650400 | Incomplete FREUND'S Adjuvant | new_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL487253 | Bendamustine | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL5095030 | Motixafortide | more_in_trials | PHASE_1_2 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL5314888 | Troculeucel | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL5483015 | Arsenic Trioxide | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL572878 | Tozasertib | new_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL58 | Mitoxantrone | more_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| chronic myeloid leukemia (MONDO_0011996) | CHEMBL852 | Melphalan | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL1201451 | Albumin Human | more_in_trials | PHASE_1 | none | only in Open Targets | other | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL1201576 | Rituximab | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL129482 | (+)-EPICATECHIN | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL13960 | Dichloroacetic Acid | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL1496 | Rosuvastatin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL2107333 | Dimethyl Fumarate | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL2107830 | Empagliflozin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL2108349 | Tiprelestat | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL256147 | Tilarginine | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL299613 | 2-METHOXYESTRADIOL | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL361497 | Artesunate | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL431651 | Enrasentan | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL45 | Melatonin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL525028 | Vasoactive Intestinal Peptide | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL5314918 | IKT-001PRO | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL5944803 | Frespaciguat | new_in_trials | PHASE_2_3 | none | only in Open Targets | other, trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL645 | Bisoprolol | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL667 | Acetylcholine | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL73151 | Terguride | new_in_trials | PHASE_2 | none | only in Open Targets | other | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL902 | Famotidine | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL930 | Glutamine | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL1069 | Valsartan | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL1201774 | Sapropterin | being_studied | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL1231840 | Carbon Monoxide | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL1234886 | Oxygen | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL1404 | Ranolazine | more_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL163 | Ritonavir | more_in_trials | EARLY_PHASE_1 | 1 | same pair, different stage | trial | ClinicalTrials |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL189 | Milrinone | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL203266 | Trimetazidine | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL2103849 | Udenafil | being_studied | PHASE_2_3 | 3 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL421 | Sulfasalazine | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL4650232 | Treprostinil Palmitil | new_in_trials | PHASE_3 | 1 | same pair, different stage | other, trial | USAN |
| pulmonary arterial hypertension (MONDO_0015924) | CHEMBL521686 | Olaparib | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL105 | Mitomycin | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL107430 | NRX195183 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1078178 | Momelotinib | being_studied | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1079175 | MK-2206 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL109480 | Tanespimycin | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1097999 | E-6201 | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL113 | Caffeine | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1144 | Pravastatin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL118218 | Irofulven | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1200496 | Calcium | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1200826 | Lithium Carbonate | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201199 | Leuprolide | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201431 | Dornase Alfa | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201459 | Desoxyribonuclease | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201558 | Interferon ALFA-2B | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201560 | Peginterferon ALFA-2A | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201561 | Peginterferon ALFA-2B | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201564 | Interferon GAMMA-1B | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201583 | Bevacizumab | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201608 | MUROMONAB-CD3 | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201753 | Pitavastatin | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201823 | Abatacept | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201832 | Romiplostim | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL12948 | Semustine | more_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL131 | Prednisolone | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1353 | Sodium Bicarbonate | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1358 | Fulvestrant | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1431 | Metformin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1469 | Phenylbutanoic Acid | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1496 | Rosuvastatin | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1503 | Omeprazole | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL154111 | Salsalate | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1551724 | Acadesine | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1614701 | Selumetinib | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1614713 | CC-401 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1630575 | Caspofungin | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1644695 | Sodium Iodide | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1738757 | Rebastinib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1742982 | Aflibercept | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1742992 | Blinatumomab | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1743010 | Elotuzumab | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1743048 | Obinutuzumab | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL182 | Ganciclovir | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL185 | Fluorouracil | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1879463 | Dactolisib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1976040 | Adavosertib | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2103839 | Ridaforolimus | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2105661 | Litronesib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2105737 | Sonidegib | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2105745 | Glycerol Phenylbutyrate | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2107856 | Imetelstat | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2107881 | Regramostim | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2108252 | Apolizumab | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2108324 | Oblimersen | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2108494 | Interferon | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2108506 | Interferon Alfa | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2108568 | Trebananib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2108981 | Antilymphocyte Immunoglobulin (HORSE) | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2109229 | Oblimersen Sodium | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2109266 | AVE-9633 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2109328 | IMC-EB10 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2109398 | KB-004 | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2140408 | AMG-900 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2207503 | Mobinitinib | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2219776 | Cenersen Sodium | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2311128 | Tetrahydrouridine | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2386346 | RO-5045337 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2396661 | Alpelisib | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL276711 | Semaxanib | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3186011 | Eprenetapopt | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3187723 | Binimetinib | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3334759 | Granaticin B | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3357685 | Zelenirstat | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL343448 | Romidepsin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3545307 | Merestinib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL359164 | Troxacitabine | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3601411 | Tegavivint | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3655762 | CYC-065 | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3688339 | Melk Inhibitor | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL370100 | Rebeccamycin | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3701382 | VOB-560 | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL376180 | Aminopterin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3786182 | GSK2879552 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3828009 | LY-2874455 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3905910 | Voruciclib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3984425 | Eganelisib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3984441 | Ningetinib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3987016 | Mivebresib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4208229 | Asciminib | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4249337 | Onametostat | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL428647 | Paclitaxel | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297261 | APTO-253 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297321 | PR-104 | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297376 | E-7820 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297405 | TAK-243 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297582 | Tefinostat | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297723 | Cemiplimab | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297727 | Choline Magnesium Trisalicylate | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297739 | Danvatirsen | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297787 | Monalizumab | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297819 | Ropeginterferon ALFA-2B | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297831 | Spartalizumab | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297840 | Tislelizumab | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297843 | Toripalimab | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4298033 | MEDI-7247 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4298079 | SEPHB4-HSA | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4298190 | Omidubicel | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL429876 | Cilengitide | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL43452 | Pomalidomide | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL444172 | Zosuquidar | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4466233 | Pemrametostat | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL447868 | Sodium Salicylate | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL451930 | Plitidepsin | more_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4521078 | PLX-51107 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4594322 | Eftozanermin Alfa | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4594401 | Rafutrombopag | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4594461 | Autologous Cord Blood | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4594544 | Bexmarilimab | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4594608 | Axatilimab | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4597193 | Valemetostat | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4648616 | Mezigdomide | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4650408 | MRX-2843 | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4650410 | Novaferon | more_in_trials | EARLY_PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4650421 | Recombinant Human INTERLEUKIN-15 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4650626 | Yttrium | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4754493 | BTX-A51 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4802151 | Pelcitoclax | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4802174 | H3B-8800 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL481 | Irinotecan | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL495727 | AT-9283 | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL502495 | Tetradecanoyl Phorbol Acetate | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL506871 | Veliparib | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5095036 | Azenosertib | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5095110 | Briquilimab | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5095133 | Luveltamab Tazevibulin | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5095181 | Camibirstat | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5095208 | AB-8939 | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5095243 | INCB-059872 | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5095244 | Safimaltib | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5095321 | Anzurstobart | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5095332 | DVX-201 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5095343 | INTERLEUKIN-12 Human Recombinant | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5095365 | Nidanilimab | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL513 | Carmustine | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5202010 | Rogocekib | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL52440 | Dextromethorphan | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5314429 | Tamnorzatinib | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5314509 | Bleximenib | new_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5314538 | Rezatapopt | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5314779 | Timdarpacept | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5314871 | Rezetamig | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5314920 | JNJ-64264681 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5314951 | Sonrotoclax | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5314984 | Gentulizumab | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5315021 | Erzotabart | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL532 | Erythromycin | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL563 | Flurbiprofen | more_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5939817 | Zeprumetostat | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL6067962 | Sodium Stibogluconate | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL6068090 | Aplitabart | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL6068290 | Safimestomig | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL6068408 | Naxtarubicin | new_in_trials | PHASE_2_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL6068598 | AEG-35156 | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL6068624 | TAS-1553 | new_in_trials | PHASE_1 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL650 | Methylprednisolone | more_in_trials | PHASE_3 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL77517 | Indisulam | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL92 | Docetaxel Anhydrous | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL977 | Hydrocortisone Hemisuccinate Anhydrous | more_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1006 | Amifostine | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL101253 | Vatalanib | new_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201073 | Succimer | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201568 | Pegfilgrastim | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201576 | Rituximab | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1201821 | Palifermin | more_in_trials | PHASE_1_2 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1205402 | OXI-4503 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1233528 | Volasertib | new_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1241855 | Rigosertib | new_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL124660 | Tandutinib | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1393 | Spironolactone | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1397 | Posaconazole | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1425 | Mercaptopurine Anhydrous | more_in_trials | PHASE_1_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1487 | Atorvastatin | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL16498 | SJG-136 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL167691 | Laromustine | new_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL167731 | Pixantrone | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1742994 | Brentuximab Vedotin | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1743067 | Samalizumab | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1751 | Digoxin | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1789844 | Ipilimumab | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL18442 | Plerixafor | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL1873475 | Ibrutinib | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL189963 | Palbociclib | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2103879 | Ganetespib | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2108342 | Gemtuzumab | new_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2108728 | Calaspargase Pegol | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2108738 | Nivolumab | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2109150 | Lintuzumab | new_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2141296 | Ixazomib | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2216870 | Idelalisib | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2347655 | Filanesib | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL2386889 | SCH-900776 | new_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL269259 | Rimiducid | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL269732 | Tacrolimus Anhydrous | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL279115 | Phorbol Myristate Acetate | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3039522 | Birinapant | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3039543 | Ulocuplumab | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3125702 | Navtemadlin | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3137320 | Talazoparib | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL324846 | Octanoic Acid | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3414626 | Pinometostat | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL35 | Furosemide | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3581647 | Birabresib | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3590106 | Ulixertinib | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3621988 | Tucidinostat | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3707227 | Atezolizumab | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL372764 | Perifosine | new_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3809489 | Bemcentinib | new_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3813873 | Pexidartinib | being_studied | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3833373 | Avelumab | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3979920 | Mivavotinib | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3989843 | Tranylcypromine | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3989979 | Rivogenlecleucel | new_in_trials | PHASE_2_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL3990021 | Vadastuximab Talirine | new_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4078100 | AZD-5153 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4091801 | Alrizomadlin | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL413 | Sirolimus | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL414804 | Oxaliplatin | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL415049 | Barasertib | new_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL421 | Sulfasalazine | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4292264 | Milademetan | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297310 | Dordaviprone | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297466 | GO-203-2C | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297470 | Nefextinib | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297482 | AZD-5991 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297623 | Eltanexor | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297772 | INTERLEUKIN-7 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297803 | Pegzilarginase | more_in_trials | PHASE_1 | 2 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297811 | PR1 Leukemia Peptide Vaccine | new_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297813 | PRI-724 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297837 | Talacotuzumab | new_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297883 | Ivuxolimab | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4297991 | Pivekimab Sunirine | new_in_trials | PHASE_2_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4298096 | MIK-665 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL455186 | Treosulfan | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4594396 | 8-CHLOROADENOSINE | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4594553 | IBI-188 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4650288 | Flysyn | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4650374 | APG-2575 | new_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4650400 | Incomplete FREUND'S Adjuvant | new_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4650520 | Lemzoparlimab | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL467 | Hydroxyurea | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4790100 | AKN-028 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4802149 | Fosciclopirox | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL4802264 | Emerfetamab | new_in_trials | EARLY_PHASE_1 | 1 | same pair, different stage | other, trial | ClinicalTrials, USAN |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL483254 | Panobinostat | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL487253 | Bendamustine | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL491473 | Cediranib | being_studied | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL503 | Lovastatin | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5095038 | Ziftomenib | new_in_trials | PHASE_3 | 1 | same pair, different stage | other, trial | ClinicalTrials, USAN |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5314420 | Tuspetinib | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | other, trial | ClinicalTrials, USAN |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL5314915 | Enzomenib | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL535 | Sunitinib | being_studied | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL547 | Isotretinoin | being_studied | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL6068069 | Ranosidenib | new_in_trials | PHASE_3 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL6068545 | BN-104 | new_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL635 | Prednisone | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL655 | Midazolam | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL671 | Thiotepa | more_in_trials | PHASE_3 | 2 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL8 | Ciprofloxacin | more_in_trials | PHASE_1_2 | 1 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL866 | Mycophenolic Acid | more_in_trials | PHASE_2_3 | 2 | same pair, different stage (compatible range) | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL888 | Gemcitabine | more_in_trials | PHASE_2 | 1 | same pair, different stage | trial | ClinicalTrials |
| acute myeloid leukemia (MONDO_0018874) | CHEMBL90555 | Vincristine | more_in_trials | PHASE_2 | 3 | same pair, different stage | trial | ClinicalTrials |
| Cushing syndrome (MONDO_0018912) | CHEMBL271227 | Abiraterone Acetate | being_studied | PHASE_2 | none | only in Open Targets | trial | none |
| Cushing syndrome (MONDO_0018912) | CHEMBL5314513 | Clofutriben | new_in_trials | PHASE_2 | none | only in Open Targets | trial | none |
| Cushing syndrome (MONDO_0018912) | CHEMBL5414447 | Atumelnant | new_in_trials | PHASE_1_2 | none | only in Open Targets | trial | none |

</details>

<details><summary>New clues (41 rows)</summary>

| Disease | Medicine | Name | Sections | Open Targets stage | ChEMBL phase | What | OT refs | ChEMBL refs |
|---|---|---|---|---|---|---|---|---|
| depressive disorder (MONDO_0002050) | CHEMBL1068 | Oxcarbazepine | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL108 | Carbamazepine | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL12 | Diazepam | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1200951 | Fluphenazine Enanthate | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1201192 | Armodafinil | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1201222 | Lisdexamfetamine | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1201293 | Acamprosate | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1294 | Quinidine | new_clues | none | 2 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1423 | Pimozide | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL16 | Phenytoin | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1621 | Paliperidone | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL1764 | Levomepromazine | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL2028019 | Cariprazine | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL220492 | Topiramate | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL262075 | Indiplon | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL277062 | Bromazepam | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL28218 | Bromperidol | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL297302 | Benperidol | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL42 | Clozapine | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL46516 | Fluspirilene | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL54 | Haloperidol | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL567 | Perphenazine | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL568 | Oxazepam | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL661 | Alprazolam | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL679 | Epinephrine | new_clues | none | 0.5 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL70418 | Clobazam | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL84158 | Tiapride | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL862 | Guanfacine | new_clues | none | 2 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL908 | Chlorprothixene | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL911 | Zolpidem | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL967 | Temazepam | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| depressive disorder (MONDO_0002050) | CHEMBL968 | Flurazepam | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| asthma (MONDO_0004979) | CHEMBL1095607 | Reproterol | new_clues | none | 2 | only in ChEMBL | none | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL1201540 | Insulin Susp Isophane Recombinant Human | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| type 2 diabetes mellitus (MONDO_0005148) | CHEMBL264374 | Bezafibrate | new_clues | none | 2 | only in ChEMBL | none | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL1115 | Pyridostigmine | new_clues | none | 2 | only in ChEMBL | none | ClinicalTrials |
| Parkinson disease (MONDO_0005180) | CHEMBL219916 | Domperidone | new_clues | none | 2 | only in ChEMBL | none | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL1201265 | Methylprednisolone Hemisuccinate | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| pneumonia (MONDO_0005249) | CHEMBL1789941 | Ruxolitinib | new_clues | none | 1 | only in ChEMBL | none | ClinicalTrials |
| rheumatoid arthritis (MONDO_0008383) | CHEMBL1159650 | Clobetasol Propionate | new_clues | none | 3 | only in ChEMBL | none | ClinicalTrials |
| Cushing syndrome (MONDO_0018912) | CHEMBL3349607 | Pasireotide | new_clues | none | 2 | only in ChEMBL | none | ClinicalTrials |

</details>

## 8. Sizes

The ChEMBL 37 folder (`https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/releases/chembl_37/`) holds these files; the smallest that holds the seven tables as database tables is the one used:

| File | Size |
|---|---|
| chembl_uniprot_mapping.txt | 1.3 MB |
| chembl_37_monomer_library.xml | 3.9 MB |
| chembl_37.fa.gz | 4.8 MB |
| chembl_37_blast.fa.gz | 4.9 MB |
| chembl_37_hmmr.fa.gz | 4.9 MB |
| chembl_37.fps.gz | 176.2 MB |
| chembl_37_chemreps.txt.gz | 292.5 MB |
| chembl_37.h5 | 329.6 MB |
| chembl_37.sdf.gz | 931.2 MB |
| chembl_37_postgresql.tar.gz | 2,088.9 MB |
| chembl_37_mysql.tar.gz | 2,101.7 MB |
| chembl_37_sqlite.tar.gz | 5,764.3 MB |

Used: `chembl_37_mysql.tar.gz`, 2.10 GB (2,101,694,224 bytes on disk), SHA-256 matches the published `checksums.txt`. Not used: the PostgreSQL file (needs a restore to read single tables), the SQLite file (5.76 GB), the SDF and structure files. Small files read: `checksums.txt`, `schema_documentation.txt` (0.1 MB), `chembl_37_release_notes.txt`, `README`, `LICENSE`, `REQUIRED.ATTRIBUTION`.

**How the tables were pulled out:** `gzip -dc` streamed the tarball through `awk`, which kept only the `CREATE TABLE` blocks and `INSERT` lines of the seven tables; nothing was unpacked to disk and no database was restored. It took 155 s and gave drug_indication 60,055 rows, drug_warning 2,304 rows, indication_refs 93,733 rows, molecule_dictionary 2,921,148 rows, molecule_hierarchy 2,828,129 rows, molecule_synonyms 136,061 rows, warning_refs 4,946 rows. Scratch copy of those seven tables with every column: 293.4 MB (not committed).

| Per-release ChEMBL extract for Moonlight | Size |
|---|---|
| The extract (SQLite): only the columns the six questions read, only the 19,170 molecules in Open Targets' medicine table | **24.9 MB** |
| The same, gzipped | 5.9 MB |
| Rows: molecules / indication references / warning references / synonyms | 19,170 / 93,547 / 5,234 / 115,357 |
| `moonlight/trials.sqlite` today | 49.1 MB |
| Extract divided by the trial file | 0.51 times |
| Download needed to refresh it | 2.10 GB |

## 9. The ChEMBL licence, as stated in the release folder

`LICENSE` is titled "Creative Commons Attribution-ShareAlike 3.0 Unported".

`REQUIRED.ATTRIBUTION`, verbatim:

> The data in ChEMBL is covered by the licence in the file LICENSE.
>
> Under the -BY clause, we request attribution for subsequent use of ChEMBL.
>
> For publications using ChEMBL data, the primary current citation is:
>
> Mendez D, Gaulton A, Bento AP, Chambers J, De Veij M, Félix E, Magariños MP, Mosquera JF, Mutowo P, Nowotka M, Gordillo-Marañón M, Hunter F, Junco L, Mugumbate G, Rodriguez-Lopez M, Atkinson F, Bosc N, Radoux CJ, Segura-Cabrera A, Hersey A, Leach AR. ChEMBL: towards direct deposition of bioassay data. Nucleic Acids Res. 2019 47(D1):D930-D940. DOI: 10.1093/nar/gky1075
>
> If ChEMBL is incorporated into other works, we ask that the ChEMBL IDs are preserved, and that the release number of ChEMBL is clearly displayed.

`README`, verbatim:

> The data content in ChEMBL is licensed under a highly permissive Creative Commons license - specifically the "CC Attribution-ShareAlike 3.0 Unported license", see LICENSE file. The required attribution should contain the url of the ChEMBL resource, and also the release version, e.g.: ChEMBL data is from http://www.ebi.ac.uk/chembl - the version of ChEMBL is chembl_37. This should be visible on the entry portal for a web resource in which ChEMBL is integrated, or contained with the documentation for any further distribution.

`LICENSE` section 4(b), verbatim (shortened after the first sentences; the full text is in `fixtures/chembl_3_43/release_folder_texts/LICENSE`):

> b. You may Distribute or Publicly Perform an Adaptation only under the terms of: (i) this License; (ii) a later version of this License with the same License Elements as this License; (iii) a Creative Commons jurisdiction license (either this or a later license version) that contains the same License Elements as this License (e.g., Attribution-ShareAlike 3.0 US)); (iv) a Creative Commons Compatible License. If you license the Adaptation under one of the licenses mentioned in (iv), you must comply with the terms of that license. If you license the Adaptation under the terms of any of the licenses mentioned in (i), (ii) or (iii) (the "Applicable License"), you must comply with the terms of the Applicable License generally and the following provisions: (I) You must include a copy of, or the URI for, the Applicable License with every copy of each Adaptation You Distribute or Publicly Perform ...

`LICENSE` section 4(c), start, verbatim:

> c. If You Distribute, or Publicly Perform the Work or any Adaptations or Collections, You must, unless a request has been made pursuant to Section 4(a), keep intact all copyright notices for the Work and provide, reasonable to the medium or means You are utilizing: (i) the name of the Original Author (or pseudonym, if applicable) if supplied, and/or if the Original Author and/or Licensor designate another party or parties (e.g., a sponsor institute, publishing entity, journal) for attribution ("Attribution Parties") in Licensor's copyright notice, terms of service or by other reasonable means, the name of such party or parties; (ii) the title of the Work if supplied; (iii) to the extent reas ...

**What it asks of anyone who shares data built from ChEMBL** (reading of the texts above, not legal advice): (1) credit ChEMBL with its URL and the release ("chembl_37") where the data is shown or documented; (2) keep the ChEMBL ids (`CHEMBL...`) in the shared data; (3) because a database built from ChEMBL tables is an Adaptation, share it only under CC BY-SA 3.0 or a licence the text lists as compatible, with a copy or link of that licence; (4) do not add terms that restrict the licence. Moonlight's cards use the `CHEMBL` id as their own `id`. Whether the per-release extract in section 8 or a ChEMBL-based list (such as a hand list copied from it) would be shared is a decision for Kashish and Shreshth, not this study.

## 10. What I could not download, read or check, and why

- **Everything asked was downloadable.** The folder answered, the one file used came down in one `curl` stream with resume, and its SHA-256 matches. The ChEMBL web API (`www.ebi.ac.uk`) was not needed and not tried; no other route was used.
- **Question 5, second part, for the 11 diseases:** not answerable. `trial_names.json` is empty and `disease_search.sqlite` holds none of the 11 diseases (section 5). It was answered on the 3 stored diseases instead. A full answer needs the ClinicalTrials.gov batch run for the 11 diseases first; that is a different ticket.
- **Disease matching is by MeSH and EFO id.** A ChEMBL indication whose ids are not in the Open Targets disease table's cross-references for the page disease is not seen (and ChEMBL's indications on a child or parent disease are not counted for the page disease). The pair counts "only in Open Targets" and "in neither" are therefore upper bounds on real differences. The count of pairs matched by MeSH only, EFO only, or both is in section 1.
- **ChEMBL's source of a phase is not compared one reference at a time.** Reference kinds are counted per pair, not matched link to link.
- **Open Targets side comes from saved answers.** Forms and names the saved answers do not mention were read from the 3.38 download of Open Targets 26.09 (`drug_molecule`); 3.38 found it identical to live for every field it compared.
- **Release dates.** ChEMBL 37 is dated 01/05/2026 in its release notes and Open Targets 26.09 took it; I did not check whether Open Targets used a snapshot taken before the final ChEMBL 37 files, so some differences could be last-minute ChEMBL changes.
- **Which side is right is not decided anywhere.** A difference is only reported.
- **No advice on medicines.** All lines above are about records, not about treatment.
- **`run_all.sh` was not run in one go.** It lists the commands that were run, in order.

