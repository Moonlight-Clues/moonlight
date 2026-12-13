# DEUT1: deuterated forms as their own medicines (13 Dec 2026)

The corrections log for ticket DEUT1 (MAIN 13), run on branch ticket-DEUT1-deuterated-forms, built on main a2600cd. Ticket, Shreshth's words: "Map deuterated forms as their own ingredients, not the parent: the 9 trial cards from trial_unsure_second_read.csv, plus tebideutorexant and lomedeucitinib. Each its own medicine page where Open Targets has one; otherwise the card stays off."

## What changed

- Open Targets 26.12 files each of these six deuterated forms as a form (child) of the plain medicine. The engine folded them into that medicine's family, and the parent's card was off, so the trials did not show.
- New hand list `moonlight/deuterated_forms.json`: six deuterated forms, each with its Open Targets parent and a source. An id on it has no parent and is never counted as a form of its parent (`fetch.own_ingredient`, read in `fetch._parent_of`, `_children`, `_parent_molecule`, `_was_withdrawn`, `_list_families`, `_raw_relatives`, `_drug_fact`, `match._index`, `scripts/build_medicines.families_from_copy`).
- Each of the 11 pages below gains one card in "New, in trials", filed under the deuterated form's own ChEMBL id and named as Open Targets names it. Nothing else on those pages changes. The cards show with the TRIALGAP family switch off or on: the deuterated form is now a family of one, so it is not one of TRIALGAP2's "fresh" seats and the TRIALGAP3 allow list does not apply. `trialgap_allow.json` is unchanged.
- The parent cards stay off, as CORR6 left them (tebitorexant on major depressive disorder, lomecitinib on psoriasis). No parent has an indication of its own in the copy.
- No new site words. No change to the homepage.

## Own page: all 11 have their own Open Targets record

Every one of the 11 has its own ChEMBL record in Open Targets 26.12, so no card stays off. None of them gets a Moonlight /medicine page: those pages are for medicines approved for at least one disease, and all six are in trials only (the same as every other trial card).

| # | Disease | Card (own ChEMBL id) | Open Targets parent, no longer used | Trial on the card | Stage |
|---|---|---|---|---|---|
| 1 | psoriasis vulgaris (EFO_1001494) | Envudeucitinib (CHEMBL5415395) | Envucitinib (CHEMBL5499275) | https://clinicaltrials.gov/study/NCT06586112 | Phase 3 |
| 2 | major depressive disorder (MONDO_0002009) | Tebideutorexant (CHEMBL4776719) | Tebitorexant (CHEMBL4802293) | https://clinicaltrials.gov/study/NCT04080752 | Phase 2 |
| 3 | diabetic kidney disease (MONDO_0005016) | PCS-499 (CHEMBL4297371) | Lisofylline, (S)- (CHEMBL4300766) | https://clinicaltrials.gov/study/NCT01487109 | Phase 2 |
| 4 | psoriasis (MONDO_0005083) | Lomedeucitinib (CHEMBL5314608) | Lomecitinib (CHEMBL5316168) | https://clinicaltrials.gov/study/NCT05730725 | Phase 2 |
| 5 | necrobiosis lipoidica (MONDO_0006583) | PCS-499 (CHEMBL4297371) | Lisofylline, (S)- (CHEMBL4300766) | https://clinicaltrials.gov/study/NCT03698864 | Phase 2 |
| 6 | systemic lupus erythematosus (MONDO_0007915) | Envudeucitinib (CHEMBL5415395) | Envucitinib (CHEMBL5499275) | https://clinicaltrials.gov/study/NCT05966480 | Phase 2 |
| 7 | angioedema (MONDO_0010481) | Deucrictibant (CHEMBL5095059) | Crictibant (CHEMBL5095506) | https://clinicaltrials.gov/study/NCT06669754 | Phase 3 |
| 8 | hereditary angioedema (MONDO_0019623) | Deucrictibant (CHEMBL5095059) | Crictibant (CHEMBL5095506) | https://clinicaltrials.gov/study/NCT06343779 | Phase 3 |
| 9 | acquired angioedema (MONDO_0019624) | Deucrictibant (CHEMBL5095059) | Crictibant (CHEMBL5095506) | https://clinicaltrials.gov/study/NCT07266805 | Phase 3 |
| 10 | uveitis (MONDO_0020283) | Envudeucitinib (CHEMBL5415395) | Envucitinib (CHEMBL5499275) | https://clinicaltrials.gov/study/NCT05953688 | Phase 2 |
| 11 | COVID-19 (MONDO_0100096) | Deuremidevir Hydrobromide (CHEMBL5314972) | Remidevir (CHEMBL4876167) | https://clinicaltrials.gov/study/NCT05279235 | Phase 3 |

Rows 1, 3, 5 to 11 are the nine trial cards of trial_unsure_second_read.csv; rows 2 and 4 are tebideutorexant and lomedeucitinib. The trial shown is the first trial link the built card carries; on rows 2 and 3 the card's first source link is the TTD entry (D0WZC1, D0J6UA), the trial is the second, as the copy lists them. Every trial is filed in the copy under the deuterated id itself.

The name on row 11 is Open Targets' own, "DEUREMIDEVIR HYDROBROMIDE" (the copy has no free-base record). Shown as every other card name is shown; no new words.

## Sources for the list

One source per form, in `deuterated_forms.json`:

- PCS-499: https://clinicaltrials.gov/study/NCT03698864
- Tebideutorexant: https://go.drugbank.com/drugs/DB21562
- Deucrictibant: https://searchusan.ama-assn.org/finder/usan/search/DEUCRICTIBANT/relevant/1/
- Lomedeucitinib: https://www.ebi.ac.uk/chebi/CHEBI:759305
- Deuremidevir hydrobromide: https://clinicaltrials.gov/study/NCT05279235
- Envudeucitinib: https://www.who.int/publications/m/item/inn-pl-130

Not re-read live today: ChEMBL (www.ebi.ac.uk) and ClinicalTrials.gov were out of reach from the build machine. The ids, parents and trials come from the pinned copy (Open Targets 26.12) and the second read of 11 Dec 2026.

## How it was checked

- Pages built from the pinned copy, main a2600cd against this branch, switch off and on: the 11 pages above each gain exactly the one card and lose nothing.
- 121 related pages built the same way (every disease where any of the 12 medicines or their families has an indication, the top diseases of their proteins, and neighbours): no other page changes (cards, facts, proteins, clue counts, approved rows).
- Tests: tests/test_deut1_deuterated_forms.py.

## Not in this ticket: other deuterated forms still folded

Open Targets 26.12 files more deuterated forms under their plain medicine. They are not on the list and still fold into the parent. Some are approved, so a split would move approval rows and medicine pages, and is a decision of its own: deutetrabenazine (under tetrabenazine), deucravacitinib, deutivacaftor, deuruxolitinib and its phosphate. Others are in trials: deudextromethorphan, deutenzalutamide, deupirfenidone, deudomperidone, deutarserine, gildeuretinol, mindeudesivir (another child of remidevir), vodudeutentan, deulinoleate ethyl, asandeutertinib, deulorlatinib, and deuterium oxide.
