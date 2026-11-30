# DESK_A: desk batch A, wrong approval labels (study only)

Ticket D-A. Branch `ticket-d-a-approval-labels`, from `origin/main` at `648a50e`. Date of study: 30 Nov 2026.
Nothing under `moonlight/` or `web/` was changed. Every entry below is a **proposal** for Kashish to sign.

## Sources and how they were read

| What | Source | Version read |
|---|---|---|
| What the live code shows | Moonlight's own `api._build_clues`, run against live Open Targets (data release 26.09, API v4 GraphQL), 30 Nov 2026 | n/a |
| US records | Drugs@FDA data files (`https://www.fda.gov/media/89850/download`), files dated 26 Nov 2026 | `Products.txt`, `Submissions.txt`, `MarketingStatus.txt`, `ApplicationDocs.txt` |
| US labels | **DailyMed** (NLM's copy of the FDA labels), SPL XML via the DailyMed v2 services, one request at a time. FDA's own label server (`accessdata.fda.gov`) refused the first label download ("FDA Apology", excessive requests) and was **not** used again for labels in this run. | see per row |
| EU | EMA medicines data file (`medicines-output-medicines-report_en.xlsx`), generated 30/11/2026 06:00; Kevzara EPAR page read once | n/a |
| Ireland | HPRA "latest human medicines list" XML (`assets.hpra.ie/products/xml/latestHumanlist.xml`), published 2026-11-29 | n/a |
| UK | MHRA Products site. **Not read.** The search page is JavaScript-only, the page's own data address could not be found without guessing, and one guess (POST to `/api/graphql`) got HTTP 405. I stopped there. | none |

No year or status was taken from ChEMBL or Wikipedia.

DailyMed labels read (SET ID, label version, effective date, DailyMed publish date):

| Label | SET ID | Version | Effective | DailyMed published |
|---|---|---|---|---|
| Kevzara (sarilumab) | `827bc01c-d379-4266-a18c-c7f904b76af3` | 15 | 27 Feb 2026 | 11 Mar 2026 |
| Cosentyx (secukinumab) | `77c4b13e-7df3-42d4-81db-3d0cddb7f67a` | 32 | 16 Nov 2026 | 23 Nov 2026 |
| Diphenhydramine HCl Injection USP, Rx only (Henry Schein) | `af972e71-62ab-40c6-925a-cbcb4d6720a4` | 6 | 28 Oct 2026 | 30 Oct 2026 |
| Potiga (ezogabine) | none: DailyMed has no label for `potiga` or `ezogabine` | n/a | n/a | n/a |

---

## Row 1. Sarilumab, polymyalgia rheumatica (PMR) (`CHEMBL2108730`, `MONDO_0019735`)

**1. Live code today.** Section: **Being studied** (In trials). Open Targets row on PMR's own list: `maxClinicalStage PHASE_3`, one report, `NCT03600818`, source ClinicalTrials.gov, stage PHASE_3. The drug's own `maximumClinicalStage` is APPROVAL (for other diseases). No row from a regulator for PMR. No entry in any hand list.

**2. Regulator record.**
- US: Drugs@FDA BLA **761037** (Kevzara, Sanofi). Original approval 22 May 2017. Efficacy supplement **761037/013 approved 28 Feb 2023** (label document for it dated 1 Mar 2023). The data file does not say which indication that supplement added, and its label was not read (FDA site refused). The date matches the desk report.
- US label (DailyMed v15, effective 27 Feb 2026), Indications section 1.2: "KEVZARA is indicated for treatment of adult patients with polymyalgia rheumatica who have had an inadequate response to corticosteroids or who cannot tolerate corticosteroid taper." **Yes, names PMR.**
- EU: EMA `EMEA/H/C/004254` (Kevzara), authorised 23 Jun 2017, status Authorised, latest EC decision 19 Feb 2026. The indication text in the data file and on the EPAR page names PMR ("adult patients who have had an inadequate response to corticosteroids or who experience a relapse during corticosteroid taper"). The data file does not give the date PMR was added.
- UK / Ireland: not looked up (not needed for this row).

**3. Verdict.** US: **MOVE TO APPROVED**. EU: **MOVE TO APPROVED**. Overall: **MOVE TO APPROVED**.

**4. Proposed entry**, `approvals.json` (the format the file already uses; the id is the next free one, `python -m moonlight.correction_ids` printed C-288):

```json
{"id": "C-288", "medicine_id": "CHEMBL2108730", "name": "Sarilumab", "disease_id": "MONDO_0019735", "date": "2026-11-30", "label": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=827bc01c-d379-4266-a18c-c7f904b76af3"}
```

No change to `approval_years.json`: the existing entry (2017, US, ApplNo 761037) matches Drugs@FDA (22 May 2017). No `corrections.json` or `withdrawals.json` entry.
Tested by patching the entry in memory and running the app's code: the card leaves Being studied and appears on Approved with the grey line "This approval is missing from the database. We added it from the official label."

---

## Row 2. Secukinumab, polymyalgia rheumatica (`CHEMBL1743068`, `MONDO_0019735`)

**1. Live code today.** Section: **Being studied**. Open Targets row on PMR's own list: `maxClinicalStage PHASE_3`, four reports, all ClinicalTrials.gov (`NCT05767034` and `NCT06331312` Phase 3, `NCT01364389` Phase 2, `NCT06130540` Phase 1). No regulator row for PMR. The only hand-list entry for this medicine is `approvals.json` C-051, for a different disease (`MONDO_0006559`).

**2. Regulator record.**
- US: Drugs@FDA BLA **125504** (Cosentyx, Novartis; original 21 Jan 2015) and BLA **761349** (Cosentyx IV, original 6 Oct 2023). Both had supplements approved on 16 Nov 2026 (125504/101 class Efficacy; 761349/016 class Labeling) and an efficacy supplement on 15 Oct 2026 (761349/013). The data file does not say which one added PMR.
- US label (DailyMed v32, effective 16 Nov 2026), Indications section 1.7: "COSENTYX is indicated for the treatment of adult patients with polymyalgia rheumatica (PMR) who have had an inadequate response to corticosteroids or who cannot tolerate corticosteroid taper." **Yes, names PMR.** The date PMR became approved in the US is **not established** here; the current label carries it.
- EU: EMA `EMEA/H/C/003729` (Cosentyx), authorised 14 Jan 2015, status Authorised, latest EC decision 19 Oct 2026. The indication text names PMR ("adults who have had an inadequate response to glucocorticoids or who experience a relapse during glucocorticoid taper"). Date PMR was added: not in the data file.
- UK / Ireland: not looked up.

**3. Verdict.** US: **MOVE TO APPROVED**. EU: **MOVE TO APPROVED**. Overall: **MOVE TO APPROVED**. The desk's "may be approved, confirm from the label" is answered: yes, both the US label and the EU record name PMR.

**4. Proposed entry**, `approvals.json`:

```json
{"id": "C-289", "medicine_id": "CHEMBL1743068", "name": "Secukinumab", "disease_id": "MONDO_0019735", "date": "2026-11-30", "label": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=77c4b13e-7df3-42d4-81db-3d0cddb7f67a"}
```

No change to `approval_years.json` (existing: 2015, US, ApplNo 125504, matches Drugs@FDA 21 Jan 2015; EU was 14 Jan 2015, same year, US wins the tie). Tested the same way as row 1: same result.

---

## Row 3. Betahistine, Ménière's disease (`CHEMBL24441`, `MONDO_0007972`)

**1. Live code today.** Section: **Being studied**. Open Targets row on Ménière's own list: `maxClinicalStage PHASE_2`, two reports, `NCT06544434` (Phase 2) and `NCT06001593` (Phase 1/2), both ClinicalTrials.gov. The drug's own stage is APPROVAL (for vertigo, `HP_0002321`). No regulator row for Ménière's. No hand-list entry.

**2. Regulator record.**
- US: **no record.** No product with betahistine as an active ingredient is in the Drugs@FDA data files (searched `Products.txt`). This supports "not by FDA".
- EU central: **no record.** Betahistine is not in EMA's medicines list. (Nationally authorised medicines are not in that file.)
- Ireland (HPRA list, published 29 Nov 2026), ten betahistine licences, for example:
  - Serc 8 mg Tablets, Viatris Healthcare Limited, licence **PA23355/014/001**, authorised **01/04/1979**, marketed.
  - Serc 16 mg Tablets, Viatris, **PA23355/014/002**, authorised 15/10/1990, marketed.
  - Betahistine dihydrochloride 8 mg and 16 mg tablets, Accord Healthcare Ireland, **PA2315/078/001** and **/002**, authorised 07/10/2011, marketed.
  - Others: Azure (PA22871/017/001 to 003, 21/01/2022), Vertigon (PA1445/023/001 and 002, 03/10/2014, not marketed), Serc 16 mg parallel import PPA0465/482/001 (12/11/2021).
  The HPRA list gives licence numbers and dates but **not the indication**. The SmPC (section 4.1) was not read, so "licensed for Ménière's" is **not confirmed** from HPRA.
- UK (MHRA): **not read** (see sources). No licence number or date.

**3. Verdict.** US: not approved (no record), so nothing to add for the US. Ireland: a licence exists (1979); indication not confirmed. UK: not read. Overall: **UNSURE**. Reasons: the MHRA record and both SmPC indications were not read, and today's hand lists cannot hold a UK/Ireland-only approval anyway (below).

**4. Proposed entry.** None can be written today. A `approvals.json` entry is accepted by the code only if it holds exactly `id, medicine_id, name, disease_id, date, label` (plus `"limited": true`). It would be accepted and would move the card to Approved, but its grey line says only "This approval is missing from the database. We added it from the official label." It would say **nothing about country**, so the page would suggest a general approval. That breaks the desk's own rule that card words state approval and country only. `approval_years.json` has no entry either: its rule counts US and central EU only ("approved only nationally in the EU ... have no entry").

**Can today's hand lists express "approved in the UK and Ireland"? No.** What would have to change (not built):
1. `approvals.json`: allow one more key, for example `"country": "UK and Ireland"`. `APPROVAL_KEYS` / `APPROVAL_EXTRA_KEY` in `moonlight/engine.py` (`approvals_by_hand`, around line 1670) refuse any other key today.
2. A second grey line (or a new sentence next to `ADDED_LINE`) that names the country; `api.py` (`_approved_json`) and `web/index.html` would carry it. New card words need Kashish's approval.
3. A decision by Kashish that UK and Irish regulators count as sources for an Approved card. CLAUDE.md names only Open Targets and the trials register as machine sources, and the hand lists are for "missing approvals" read from official labels. The regulators Open Targets uses are `DailyMed`, `FDA`, `EMA Human Drugs` and `PMDA`.
4. A UK/Ireland link must be the SmPC from MHRA or HPRA. The `label` field accepts any `https://` link, so no code change is needed there.

This is the "fix would need a change to how the app reads the hand lists" case in the ticket; I did not change anything.

---

## Row 4. Diphenhydramine, Ménière's disease (`CHEMBL657`, `MONDO_0007972`)

**1. Live code today.** Section: **Approved** (the only card there), carrying the grey line "The database lists this as approved, but gives no regulator record for it." Open Targets row on Ménière's own list: `maxClinicalStage APPROVAL`, one report, `https://ttd.idrblab.cn/data/drug/details/D01FGR`, **source TTD, stage APPROVAL**. TTD is a second-hand list, not a regulator (`fetch.REGULATOR_SOURCES` is DailyMed, FDA, EMA Human Drugs, PMDA). No hand-list entry. Open Targets' drug page also lists "Ménière disease: APPROVAL" and "peripheral vertigo: UNKNOWN" for this drug.

**2. Regulator record.** Scope as instructed: the prescription injection label only.
- DailyMed `af972e71-62ab-40c6-925a-cbcb4d6720a4`, "Diphenhydramine Hydrochloride Injection, USP, Rx only", v6, effective 28 Oct 2026. Indications section: antihistaminic (allergic reactions, anaphylaxis adjunct), motion sickness (active treatment), antiparkinsonism. **The word Ménière / Meniere does not appear anywhere in this label** (0 matches in the whole text).
- Drugs@FDA: for example Benadryl NDA **005845** (original 4 Mar 1946), Benadryl injection NDA **006146**. Indications of those were not read. No claim is made beyond the one label above.
- EU / UK / Ireland: not looked up.

**3. Verdict.** **REMOVE FROM APPROVED**, with the limit stated: the only evidence is that this one regulator-approved label does not list Ménière's, plus the fact that the approval row comes from TTD alone. This is a "this card is shaky" finding, not proof that no regulator anywhere approves it for Ménière's.

**4. Proposed entry**, `corrections.json`. Note: a correction does not delete a card. It gives it a red warning and moves it into the folded "approvals that look wrong" box on the Approved tab. The note is one of the three fixed notes the code accepts; the one below is the one used for a label for a different disease.

```json
{"id": "C-290", "medicine_id": "CHEMBL657", "disease_id": "MONDO_0007972", "date": "2026-11-30", "note": "This looks like a mistake in the database. The official label is for a different disease.", "label": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=af972e71-62ab-40c6-925a-cbcb4d6720a4"}
```

Tested by patching it in: the card stays in the list data with the red warning (the page then folds it into the wrong-approvals box). `approval_years.json`: existing 1946, US, ApplNo 005845 matches Drugs@FDA (4 Mar 1946); no change.
Kashish should decide whether she is happy with "The official label is for a different disease" when the evidence is one label. The other two notes need a doctor or a different reason, so they do not fit.

---

## Row 5. Ezogabine, Behçet's disease (`CHEMBL41355`, `MONDO_0007191`)

**1. Live code today.** Section: **Approved**, with the "no regulator record" grey line. Open Targets row on Behçet's own list: `maxClinicalStage APPROVAL`, one report, `https://ttd.idrblab.cn/data/drug/details/D0X7GL`, **source TTD, stage APPROVAL**. No hand-list entry. Open Targets' drug page also lists "Behcet disease: APPROVAL" among its 9 indications (others: epilepsy APPROVAL, seizure APPROVAL, Lennox-Gastaut Phase 3, ALS Phase 2, and so on).

**Where the Behçet's link comes from.** From that one TTD row (Open Targets' copy of a TTD drug page, stage APPROVAL). There is no FDA, EMA, DailyMed or PMDA row for Behçet's. I did not open the TTD page itself, so why TTD pairs this drug with Behçet's is not known. Both the US and EU records are for epilepsy.

**2. Regulator record.**
- US: Drugs@FDA NDA **022345** (Potiga, GlaxoSmithKline), original approval **10 Jun 2011**. All four products (50, 200, 300, 400 mg) have marketing status **Discontinued**. Last label document in the file: `022345s011lbl.pdf`, 23 May 2016. **The label was not available**: DailyMed has none, and FDA's own site was not used again. So the US indication was not read.
- EU: EMA `EMEA/H/C/001245` (Trobalt, retigabine, the EU name for ezogabine), authorised **27 Mar 2011**, status **Withdrawn**, withdrawal date **19 Jul 2018**. Indication: "adjunctive treatment of drug-resistant partial-onset seizures ... in patients aged 18 years or older with epilepsy". No Behçet's.
- UK / Ireland: not looked up. (Neither is needed for the verdict.)

**Is it withdrawn?** EU: **yes**, withdrawn 19 Jul 2018 (EMA). US: **discontinued** (Drugs@FDA marketing status); the data file shows no withdrawal of the application and no date for the discontinuation. I did not read any Federal Register notice. Open Targets lists only a US "Black Box Warning" for it and **no "Withdrawn" warning**, which is why Moonlight's code does not treat it as withdrawn and does not hide it. Under Kashish's rule (a medicine withdrawn in any country, with no regulator approval for the searched disease, is "not shown anywhere"), this card should not be shown at all. **The hand lists cannot hide a card**: hiding is driven only by Open Targets' "Withdrawn" warning. `withdrawals.json` adds a grey line only, and `corrections.json` makes it red and folds it. Hiding it by hand would need a code change to how the lists are read. I did not build that.

**3. Verdict.** **REMOVE FROM APPROVED.** Epilepsy is the approved use in both regulators' records; Behçet's rests on one TTD row. US label not read (not available), so for the US the verdict rests on the Drugs@FDA record plus the EMA record.

**4. Proposed entries** (both ids are the next free ones).

`corrections.json`:
```json
{"id": "C-291", "medicine_id": "CHEMBL41355", "disease_id": "MONDO_0007191", "date": "2026-11-30", "note": "This looks like a mistake in the database. The official label is for a different disease.", "label": "https://www.ema.europa.eu/en/medicines/human/EPAR/trobalt"}
```
The link is EMA's product page, not a US label, because the US label was not available. The card says "official label"; the EMA product information is the nearest official text read.

`withdrawals.json` (format with `region`, which the code accepts only as exactly `"US"` or `"EU"`):
```json
{"id": "C-292", "medicine_id": "CHEMBL41355", "disease_id": "MONDO_0007191", "region": "EU", "date": "2026-11-30", "source": "https://www.ema.europa.eu/en/medicines/human/EPAR/trobalt"}
```
Card words that result: "Its approval was withdrawn in the EU. It may still be sold elsewhere." (signed words, 26 Nov). No US entry: the US record says Discontinued, not withdrawn, and `discontinued.json` (the "maker stopped selling it" list) was not touched; it holds no entries today (`[]`).

Tested by patching both in: the card keeps the red warning and carries the EU sentence. Nothing in the test failed on clashes between the two lists.
`approval_years.json`: existing 2011, US, ApplNo 022345 matches Drugs@FDA (10 Jun 2011); EU was earlier in the year (27 Mar 2011), but the rule gives ties of the same year to the US. No change.

---

## Card words: approval and country only

Words proposed for the sign-off sheet. None says how well a medicine works.

| Medicine | Words |
|---|---|
| Sarilumab, PMR | Approved for this disease in the US and the EU. |
| Secukinumab, PMR | Approved for this disease in the US and the EU. |
| Betahistine, Ménière's | Not written. Licensed in Ireland since 1979 (indication not confirmed); UK not read; not approved in the US. The hand lists cannot carry a country today. |
| Diphenhydramine, Ménière's | No new words. Red warning only (signed words already in the code). |
| Ezogabine, Behçet's | Its approval was withdrawn in the EU. It may still be sold elsewhere. (signed words already in the code) |

Note: the two PMR cards would show the existing grey line "This approval is missing from the database. We added it from the official label." That line names no country. Country words for them would need the same change as betahistine (item 1 and 2 above). The desk's rule is met only if that line is acceptable as it is.

---

## What was not verified

- MHRA (UK) records: none read.
- SmPC indications for any HPRA betahistine licence.
- The Indications of the FDA labels for Kevzara supplement 013 and for the Drugs@FDA diphenhydramine and Potiga labels (FDA's label server refused, and was not used again).
- Which Cosentyx supplement added PMR, and when; and the dates the PMR indication was added in the EU for Kevzara and Cosentyx.
- Why TTD pairs ezogabine with Behçet's (TTD page not opened).
- No tests were run: no code or test file changed. The proposed entries were checked only by patching them into memory and running the app's own `_build_clues` against live Open Targets.
