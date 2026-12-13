# DEUT2: the four approved deuterated forms (13 Dec 2026)

The corrections log for ticket DEUT2 (MAIN 13), run on branch ticket-DEUT2-approved-deuterated-forms, built on main 0ba586c8 (DEUT1, REMAP1 and GAP4 merged). Ticket, Shreshth's words: "Check the four approved deuterated forms: deutetrabenazine, deucravacitinib, deutivacaftor, deuruxolitinib. For each, report what Moonlight shows now (which medicine the approval sits under, and whether its own /medicine page exists), with the label link. Then add each that is wrong to deuterated_forms.json, as DEUT1 did. Also give tebideutorexant and PCS-499 (diabetic kidney disease) their trial links first. Card diff before and after; tests; log. Homepage untouched."

## What Moonlight showed before (live build 434ac3eebf75, Open Targets 26.12)

All four were wrong in the same way: Open Targets 26.12 files each as a form (child) of the plain medicine, so its approval sat under the plain medicine and it had no /medicine page of its own. Searching its name went to the plain medicine's page.

| Deuterated form (ChEMBL) | Approval sat under | Own /medicine page | What was wrong on the page | Label |
|---|---|---|---|---|
| Deutetrabenazine (CHEMBL3137326) | Tetrabenazine (CHEMBL117785), /medicine/tetrabenazine | No | Tetrabenazine was shown approved for tardive dyskinesia (Austedo EPAR) and its choreatic disease row cited Austedo's FDA label (208082). Its boxed-warning link was Austedo's label, not Xenazine's. | Austedo / Austedo XR: https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7ea3c60a-45c7-44cc-afc2-d87fa53993c0 |
| Deucravacitinib (CHEMBL4435170) | Cravacitinib (CHEMBL4596392), /medicine/cravacitinib | No | The whole cravacitinib page was deucravacitinib's (psoriasis, psoriatic arthritis, Sotyktu). Cravacitinib has no indication of its own in the copy. | Sotyktu: https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ff4d7258-5068-4cdf-9692-8cae04c3198e |
| Deutivacaftor (CHEMBL4297603) | Ivacaftor (CHEMBL2010601), /medicine/ivacaftor | No | Alyftrek's EPAR was folded into ivacaftor's cystic fibrosis row. | Alyftrek: https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7e635909-c6fd-4f0d-ae77-cdff03653a20 |
| Deuruxolitinib (CHEMBL4594381; the approval is on its phosphate, CHEMBL4594382) | Ruxolitinib (CHEMBL1789941), /medicine/ruxolitinib | No | Ruxolitinib was shown approved for alopecia areata, sourced from Leqselvi's FDA label (217900), which is deuruxolitinib. | Leqselvi: https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a603f231-d09e-4bad-ad5e-b55f865da095 |

What each label says (DailyMed, read 13 Dec 2026): Austedo, chorea of Huntington's disease and tardive dyskinesia, boxed warning "Depression and suicidality in patients with Huntington's disease". Sotyktu, plaque psoriasis and psoriatic arthritis, no boxed warning. Alyftrek (vanzacaftor, tezacaftor and deutivacaftor), cystic fibrosis from age 6, boxed warning "Drug-induced liver injury and liver failure". Leqselvi, severe alopecia areata, boxed warning "Serious infections, mortality, malignancy, major adverse cardiovascular events, and thrombosis".

## What changed

- `moonlight/deuterated_forms.json`: five rows added, one per form, each with its Open Targets parent and its DailyMed label as the source: deutetrabenazine, deucravacitinib, deutivacaftor, deuruxolitinib and deuruxolitinib phosphate. The list now holds 11.
- `moonlight/salt_parents.json`: C-432, deuruxolitinib phosphate (CHEMBL4594382) is a form of deuruxolitinib (CHEMBL4594381), source the Leqselvi label. Open Targets files both under ruxolitinib; the copy has the approval on the phosphate and the free base in Phase 3.
- `moonlight/fetch.py` `_parent_of`: a deuterated form on the list still skips Open Targets' parent (DEUT1), but now takes the hand list's parent, so the phosphate folds into deuruxolitinib. No DEUT1 form has a hand-list row, so DEUT1's behaviour is unchanged.
- `moonlight/engine.py` `_trial_medicine`: a trial card of a deuterated form on the list shows a ClinicalTrials.gov link for the card's phase ahead of TTD, with the family switch off or on. The phase is unchanged; a register link for another phase keeps its place. Only two cards change (below).
- `moonlight/medicine_addresses.json`: four new pinned addresses, from `python scripts/build_medicines.py addresses`: deutetrabenazine, deucravacitinib, deutivacaftor, deuruxolitinib. No address removed.
- `moonlight/boxed_warning_checks.json`: five entries added from the labels above (deutetrabenazine yes, deucravacitinib no, deutivacaftor yes, deuruxolitinib and its phosphate yes). Tetrabenazine (CHEMBL117785) now points at Xenazine's own label (https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ac768bab-8afa-4446-bc7f-caeeffec0cda, boxed warning "Depression and suicidality"), not Austedo's. Counts 518: 505 yes, 13 no.
- `moonlight/names.json`: names for CHEMBL4594381 and CHEMBL4594382, which the corrections page needs for C-432 (Open Targets' names).
- No new site words. No change to the homepage.

## Trial links first

| Disease | Card | First link before | First link after | Phase |
|---|---|---|---|---|
| major depressive disorder (MONDO_0002009) | Tebideutorexant (CHEMBL4776719) | https://ttd.idrblab.cn/data/drug/details/D0WZC1 | https://clinicaltrials.gov/study/NCT04080752 | Phase 2 |
| diabetic kidney disease (MONDO_0005016) | PCS-499 (CHEMBL4297371) | https://ttd.idrblab.cn/data/drug/details/D0J6UA | https://clinicaltrials.gov/study/NCT01487109 | Phase 2 |

PCS-499 on necrobiosis lipoidica already showed its trial first. No other DEUT1 card changes order.

## Card diff, before and after

Both sides built from the pinned copy (Open Targets 26.12, sha b654ac4c) and trials file (2026-12-07, sha 457f78f2), with the four Dockerfile switches on: main 1aa500ad against this branch. 20,905 disease pages each side; 777 differ.

- 651 pages: only the New clues count goes up by one. Each new medicine is now its own clue where its proteins link to the disease: deuruxolitinib on 498 pages, deutivacaftor 215, deucravacitinib 130 (replacing cravacitinib's 130), deutetrabenazine 48. Tetrabenazine becomes a clue on tardive dyskinesia and dystonic disorder, and ruxolitinib on alopecia (MONDO_0004907), where the deuterated form's records no longer count as theirs.
- 69 pages: only the forms and report counts on a parent's card change (ruxolitinib, ivacaftor, tetrabenazine lose the deuterated form from their forms line).
- 57 pages: cards change. The full list is in the review zip (card_diff_57.txt). The main ones:
  - Huntington disease: Deutetrabenazine added to Approved (Austedo label); tetrabenazine stays.
  - choreatic disease: Deutetrabenazine added to Approved (FDA 208082); tetrabenazine stays, its link now its own label.
  - tardive dyskinesia: Tetrabenazine leaves Approved, Deutetrabenazine takes its place (Austedo EPAR).
  - psoriasis, psoriasis vulgaris, psoriatic arthritis: Cravacitinib leaves Approved, Deucravacitinib takes its place, same label. Pustular psoriasis: the same in the no-regulator box. Cravacitinib's trial cards on 21 pages become Deucravacitinib, same trial.
  - cystic fibrosis: Deutivacaftor added to Approved (Alyftrek EPAR); ivacaftor stays.
  - alopecia areata: Ruxolitinib leaves Approved, Deuruxolitinib takes its place (Leqselvi, FDA 217900). Ruxolitinib moves to Being studied (Phase 2, NCT01950780).
  - asthma: a new card, Deuruxolitinib, Phase 2, in New, in trials. Its only link is TTD D01UAU; it was folded into ruxolitinib before.
  - Tourette syndrome, dystonic disorder, Dyskinesia: deutetrabenazine's trials now show under Deutetrabenazine, not Tetrabenazine.
  - The two trial-link cards above.
  - Wider and narrower group boxes on the related pages follow the same moves.

Medicine pages (medicines.sqlite): 8,994 before, 8,998 after. Four new full pages: /medicine/deutetrabenazine (16 diseases), /medicine/deucravacitinib (33), /medicine/deutivacaftor (4), /medicine/deuruxolitinib (3). Tetrabenazine, ruxolitinib and ivacaftor keep their pages with fewer diseases. /medicine/cravacitinib has no page any more: cravacitinib is still approved in the copy's record but has nothing of its own to show. Shreshth's call (13 Dec 2026): its old address goes to /medicine/deucravacitinib for good (301), since the whole old page was deucravacitinib's. `scripts/build_medicines.py` (`deuterated_parent_aliases`) adds that redirect for a deuterated form with a page whose Open Targets parent has a row but no page; on this build only cravacitinib fits. The names deutetrabenazine, deucravacitinib, deutivacaftor and deuruxolitinib no longer redirect to the parent; they are pages.

## Not verified here

- ChEMBL, ClinicalTrials.gov, the Open Targets API, the FDA site and EBI's files were out of reach from the build machine. The ids, parents, indications and trials come from the pinned Open Targets 26.12 copy. The labels were read on DailyMed's pages through a web reader, not its SPL service.
- The four new pages have no drug type, drawing or first-approval year: medicine_facts.json and approval_years.json are built from EBI and FDA files this machine cannot reach.
- Leqselvi's label version number was not shown on the page read; its entry leaves it blank.
- Deutivacaftor is approved only inside Alyftrek. Its page shows the approval as Open Targets files it, with no combination note: a note would be new words.

## How it was checked

- New tests: tests/test_deut2_approved_forms.py, marked `deut2`, including the cravacitinib redirect (a 301, keeping the tab).
- Older tests keep their pinned answers. As CORR5 and CORR7 did, tests/conftest.py sets DEUT2's five rows aside for any test without the `deut2` marker (tests/deut2_back.py: the four forms fold into their parents again and deuruxolitinib phosphate loses its salt step). The readers and the files are untouched, so the reader tests still read the real files.
- Test changes, each following this ticket:
  - tests/test_deut1_deuterated_forms.py: the off-list example is now deutenzalutamide, since deutetrabenazine is on the list; the list test now allows more rows.
  - tests/test_boxed_warning_checks_mp2c.py: counts follow the new entries (518 total, 495 lines); the whole-file test is marked `deut2`.
  - tests/test_source_overrides.py and tests/test_wrong_approvals_box.py: new `deut2` tests show Huntington's disease and movement disorder with deutetrabenazine's own approval; the older tests stay as they were.
  - tests/test_salt_parents_3_23.py, tests/test_salt_loose_ends_3_24.py, tests/test_fold1.py, tests/test_night_view_nv1.py: allow the new salt row C-432 (date 2026-12-13; one more corrections row).
  - fixtures/correction_ids.json and fixtures/hand_lists_snapshot.json: C-432 added (C-430 and C-431 were taken by REMAP1).
  - tests/shape3/off_before.json: re-recorded; only the answer of moonlight_list_corrections changed, for the new C-432 row.
- One existing hand row now names no card: the Xenazine row in source_overrides for tetrabenazine on essential tremor. Its approval there was deutetrabenazine's, which now shows under deutetrabenazine with the Austedo label. The row is left in place.
- Full builds of disease and medicine pages, main against this branch, compared card by card.
- Whole suite in four parts as CI runs it; browser tests need Playwright, which is not installed here, so CI checks those.
