# KIDNEY AUDIT: what a nephrologist will see on Moonlight (ticket 3.53, study only)

Run on 1 Dec 2026, from `main` at `c993b73`, branch `ticket-3-53-kidney-audit`. No code or data file was changed. This file is the only change.

For learning and research exploration, not medical advice. Never start, stop or change any medicine without a doctor. This audit says what the page shows and what the regulator records say. It does not say which treatment is better.

## One-page summary

**How to read it.** "Solid" means the Approved tab agrees with a current FDA or EMA record. "Missing" means a current FDA or EMA record names this disease and Moonlight does not show that medicine as Approved. FDA counts are a floor: DailyMed cannot search by disease, so I checked named medicines one by one (see Method).

| Page (name Open Targets uses) | Approved tab | Missing | Worst gap |
|---|---|---|---|
| amyloidosis | 7 (+1 in the no-record box) | 1 | Daratumumab (AL amyloidosis, FDA and EMA) is on this page only as a trial card |
| AL amyloidosis | 6 (1 main, 5 wider box; +1 red) | 0 | The only real approval is daratumumab. Top "new clues" are three ATTR medicines |
| AA amyloidosis | 6 (all wider box) | 0 | No EMA record, and no DailyMed label I checked, names AA. Top five clues are all pain/fever medicines at 5 points |
| hereditary ATTR amyloidosis ("transthyretin amyloidosis") | 7 (6 main, 1 wider; +1 in the no-record box) | 0 (1 mis-filed) | Tafamidis sits in the "no regulator record" box, though FDA and EMA both have it |
| IgA glomerulonephritis ("IgA nephropathy") | 8 (5 main, 3 wider) | 1 | Atacicept (Trutakna, FDA label dated 7 Aug 2026) is in the "approved for nothing" trial box |
| focal segmental glomerulosclerosis | 0 | 1 | Approved tab is empty, but the current Filspari label lists FSGS |
| lupus nephritis | 5 (2 main, 3 wider) | 1 | Obinutuzumab (FDA and EMA, lupus nephritis) shows only as a trial card |
| membranous glomerulonephritis ("membranous nephropathy") | 3 (all wider box) | 0 | No record found. The three cards are water pills approved for swelling |
| autosomal dominant polycystic kidney disease | 1 | 0 | Nothing missing. The cleanest page |
| chronic kidney disease | 46 (+2 red, +5 no-record) | 4 (+1 child disease) | Nine vitamin cards link to a label FDA marks "not found safe and effective" |

### Per page: what is solid, what is missing, what to say honestly

- **amyloidosis.** Solid: tafamidis, patisiran, inotersen, and four narrower-box cards all match regulator records. Missing: daratumumab. Say: "This is a parent page for many diseases. Use the child pages. Medicines for AL do not travel up to it." Look before you rely on it: the top five clues are four Alzheimer's medicines plus human fibrinogen.
- **AL amyloidosis.** Solid: daratumumab (added by hand from the label, with the "covers only some people" line). Tafamidis correctly sits in the red box. Missing: nothing. Say: "One approved medicine is solid. The rest of the tab is a wider-group box that shows nervous-system and no-record cards." Top clues (acoramidis, eplontersen, vutrisiran) are ATTR medicines acting on the TTR protein, so they look odd on an AL page.
- **AA amyloidosis.** Solid: nothing. The EMA file has no AA record, and no medicine I checked on DailyMed names AA. Say: "Nothing is approved for AA by name in these records. The cards you see are for the wider group." The top five clues are all pain/fever medicines at 5 points.
- **hereditary ATTR amyloidosis.** Solid: acoramidis, diflunisal, eplontersen, inotersen, patisiran, vutrisiran, all with EMA or FDA links. Mis-filed: tafamidis. Say: "Tafamidis is approved. Our link for it on this page is a trial, so it is in a folded box; that is our fault, not the medicine's." Also: there is no page for wild-type ATTR or ATTR-CM (searching them returns nothing).
- **IgA nephropathy.** Solid: budesonide, iptacopan, sparsentan, plus atrasentan and sibeprenlimab added by hand. Missing: atacicept (Trutakna), whose FDA label is dated 7 Aug 2026 on DailyMed. Say: "Five approvals are here; one from August is not yet." Caveat: the card year for budesonide is 1994 (first approval of the ingredient), not the 2021 IgAN approval.
- **FSGS.** Solid: nothing on Approved (0). Missing: sparsentan. The Filspari label (Apr 2026) lists FSGS without nephrotic syndrome, and Moonlight shows sparsentan as a trial card. Say: "We show 0 approved; the current Filspari label has an FSGS line, and we have not added it yet."
- **lupus nephritis.** Solid: belimumab and voclosporin. Missing: obinutuzumab. Say: "Two approvals are shown; obinutuzumab was added by FDA and EMA for lupus nephritis and we show it under trials." Top clues are JAK inhibitors (ruxolitinib, upadacitinib, filgotinib, momelotinib) and belatacept.
- **membranous nephropathy.** Solid: nothing. The EMA file has no record for it, and no medicine I checked on DailyMed names it. Say: "No medicine is approved for it by name in the records. Moonlight's page is named 'membranous glomerulonephritis'; the 'primary' version is a separate page with 0 approved." Top clues are anti-CD20 medicines (not rituximab, which is a trial card on this page).
- **ADPKD.** Solid: tolvaptan (EMA Jinarc, FDA Jynarque). Missing: nothing. Say: "One approved medicine, matching both regulators." The opposite-way box holds desmopressin, vasopressin, argipressin tannate and lypressin; terlipressin is left out by hand; the top two clues are conivaptan and mozavaptan (both AVPR2, "down").
- **chronic kidney disease.** Solid: most of the 46 (SGLT2 inhibitors, finerenone, anaemia and mineral-bone medicines) match regulator records. Not solid: nine vitamin cards (see below); five cards in the no-record box. Missing by name: semaglutide (Ozempic, kidney line), ferric carboxymaltose, ferric derisomaltose, sodium ferric gluconate. Say: "This page is broad, and some cards come from a database that mixes in vitamin products. Use it as a map, not a list."

### Three things that will come up in the room
1. **FDA/EMA approvals newer than Open Targets' data** (atacicept, Filspari for FSGS, Gazyva for lupus nephritis) show as trials. Honest answer: "Our database is a snapshot from September; regulators moved after that and we add some by hand."
2. **Search words.** "LN" goes to lobular neoplasia, not lupus nephritis. "ATTR-CM" and "wild-type transthyretin amyloidosis" return nothing. "IgA nephropathy" and "membranous nephropathy" work, but the page title is the other name.
3. **Vitamins.** Nine B-vitamin and vitamin C cards on the CKD Approved tab link to a DailyMed label whose own banner says "This drug has not been found by FDA to be safe and effective".

---

## Method and sources

- **Moonlight.** The app's own code (`moonlight/api.py`, `/api/clues` and `/api/search`) was run in-process with FastAPI's `TestClient` against live Open Targets (data version 26.09, `meta.dataVersion`). The trials file in the repo (`moonlight/trials.sqlite`, checked 2026-11-30) supplies "Recruiting now"; it is inside the app's 14-day limit. Firestore cache was off and a fresh cache folder was used, so nothing was served from an old copy. Raw answers were saved to a scratch folder, not committed.
- **Which counts the page shows.** I followed `web/index.html` (`draw()`): Approved tab = main + narrower box + wider box, without the red-warning box and the no-regulator box; In trials = list + both folded boxes + ClinicalTrials.gov-only box; the top five clues are the list above the opposite-way box.
- **EMA.** `medicines-output-medicines-report_en.xlsx`, downloaded once on 1 Dec 2026 (file stamp "01/12/2026 06:01"), human medicines only, 2,365 rows. I searched its "Therapeutic indication" text for each disease name and its common variants.
- **FDA (DailyMed).** DailyMed's own web search and API cannot search label text (a test search for "IgA nephropathy" returned 0). So for FDA I named candidate medicines (everything EMA lists for the disease, every medicine Moonlight shows, and medicines I know to be approved for these diseases) and read each current label's Indications section through `dailymed.nlm.nih.gov/dailymed/services/v2`, one request at a time, 1.5 seconds apart. DailyMed's own database date was 30 Nov 2026. Neither regulator refused a request.
- **Not used:** openFDA, Drugs@FDA pages, any other source.

**Limits.** The FDA "missing" counts are a floor, not a full list. A medicine I did not think to name could be missing too. The label text for each medicine was read by a script that pulls the Indications section; I read the extracts by eye.

---

## Names: which pages exist

| What you called it | Open Targets name | Id | Page? |
|---|---|---|---|
| amyloidosis | amyloidosis | MONDO_0019065 | yes |
| AL amyloidosis | AL amyloidosis | MONDO_0019438 | yes |
| AA amyloidosis | AA amyloidosis | MONDO_0019439 | yes |
| transthyretin amyloidosis | **hereditary ATTR amyloidosis** (alias "transthyretin amyloidosis") | EFO_0700065 | yes, under the other name |
| IgA nephropathy | **IgA glomerulonephritis** (alias "IgA Nephropathy") | MONDO_0005342 | yes, under the other name |
| focal segmental glomerulosclerosis | focal segmental glomerulosclerosis | MONDO_0100313 | yes |
| lupus nephritis | lupus nephritis | MONDO_0005556 | yes |
| membranous nephropathy | **membranous glomerulonephritis** (alias "membranous nephropathy"); "idiopathic membranous glomerulonephritis" is a separate page (MONDO_0013860) | MONDO_0005376 | yes, under the other name |
| autosomal dominant polycystic kidney disease | same | MONDO_0004691 | yes |
| chronic kidney disease | same | MONDO_0005300 | yes |

**No page of its own:** "IgA nephropathy", "membranous nephropathy" and "transthyretin amyloidosis" as names (each lands on the page above). **No page at all:** wild-type / senile ATTR amyloidosis and "ATTR-CM" (both searches return nothing). "Cardiac amyloidosis" does have a page (EFO_1001984).

Search traps seen: "LN" -> lobular neoplasia. "IgAN" -> IgA glomerulonephritis (works). "FSGS", "ADPKD" work. "CKD" works.

---

## Per-page detail (live run)

"First approved" is the year the active ingredient was first approved anywhere, not the year for this disease. Narrower- and wider-box cards carry no year by design (the API only adds a year to the main list). "Opposite-way note" is the per-protein `opposite_way` flag on the card.

### 1. amyloidosis (the parent page)
`MONDO_0019065`

**Approved tab** (tab number = main + narrower + wider boxes; the red box and the no-regulator box are not counted)

| Where | Card | First approved | Source link host | Warnings / grey lines |
|---|---|---|---|---|
| main | Inotersen | 2018 (US) | www.ema.europa.eu | - |
| no-regulator box | Ixazomib | 2015 (US) | ttd.idrblab.cn | The database lists this as approved, but gives no regulator record for it. |
| main | Patisiran | 2018 (US) | dailymed.nlm.nih.gov | - |
| main | Tafamidis | 2011 (EU) | dailymed.nlm.nih.gov | - |
| narrower box | Acoramidis | no year | www.ema.europa.eu | label: Not listed as approved for this exact disease. Approved for hereditary ATTR amyloidosis and cardiac amyloidosis, which the database lists under this disease. |
| narrower box | Diflunisal | no year | www.ema.europa.eu | label: Not listed as approved for this exact disease. Approved for hereditary ATTR amyloidosis, which the database lists under this disease. |
| narrower box | Eplontersen | no year | www.ema.europa.eu | label: Not listed as approved for this exact disease. Approved for hereditary ATTR amyloidosis, which the database lists under this disease. |
| narrower box | Vutrisiran | no year | www.ema.europa.eu | label: Not listed as approved for this exact disease. Approved for hereditary amyloidosis and hereditary ATTR amyloidosis, which the database lists under this disease. |

**In trials tab:** 36 medicines (2 in the list, 27 in the first folded box, 7 in the second folded box, 0 ClinicalTrials.gov-only).
**Recruiting now** (trials file checked 2026-11-30): all countries 8; India: not in the country list (0); United States: 7 recruiting.

**New clues:** 10 in the tab (10 above the opposite-way box, 0 inside it). Hand-left-out line: none.

| # | Medicine | Protein (points, direction) | Opposite-way note on card? |
|---|---|---|---|
| 1 | Lecanemab | APP (87, down) | no |
| 2 | Donanemab | APP (87, unknown) | no |
| 3 | Aducanumab | APP (87, unknown) | no |
| 4 | Tramiprosate | APP (87, unknown) | no |
| 5 | FIBRINOGEN, Human | FGA (79, unknown) | no |

### 2. AL amyloidosis
`MONDO_0019438`

**Approved tab** (tab number = main + narrower + wider boxes; the red box and the no-regulator box are not counted)

| Where | Card | First approved | Source link host | Warnings / grey lines |
|---|---|---|---|---|
| main | Daratumumab | 2015 (US) | dailymed.nlm.nih.gov | limited-label line; This approval is missing from the database. We added it from the official label. |
| red box | Tafamidis | 2011 (EU) | www.accessdata.fda.gov | RED: This looks like a mistake in the database. The official label is for a different disease. |
| wider box | Amifampridine | no year | www.ema.europa.eu | label: Not listed as approved for this exact disease. Approved for nervous system disorder, a wider group the database puts this disease in. |
| wider box | Inotersen | no year | www.ema.europa.eu | label: Not listed as approved for this exact disease. Approved for amyloidosis, a wider group the database puts this disease in. |
| wider box | Ixazomib | no year | ttd.idrblab.cn | The database lists this as approved, but gives no regulator record for it.; label: Not listed as approved for this exact disease. Approved for amyloidosis, a wider group the database puts this disease in. |
| wider box | Patisiran | no year | dailymed.nlm.nih.gov | label: Not listed as approved for this exact disease. Approved for amyloidosis, a wider group the database puts this disease in. |
| wider box | Regramostim | no year | ttd.idrblab.cn | The database lists this as approved, but gives no regulator record for it.; label: Not listed as approved for this exact disease. Approved for nervous system disorder, a wider group the database puts this disease in. |

**In trials tab:** 23 medicines (1 in the list, 17 in the first folded box, 5 in the second folded box, 0 ClinicalTrials.gov-only).
**Recruiting now** (trials file checked 2026-11-30): all countries 9; India: not in the country list (0); United States: 3 recruiting.

**New clues:** 71 in the tab (71 above the opposite-way box, 0 inside it). Hand-left-out line: none.

| # | Medicine | Protein (points, direction) | Opposite-way note on card? |
|---|---|---|---|
| 1 | Acoramidis | TTR (64, unknown) | no |
| 2 | Eplontersen | TTR (64, unknown) | no |
| 3 | Vutrisiran | TTR (64, unknown) | no |
| 4 | Palbociclib | CCND1 (51, down) | no |
| 5 | Galcanezumab | CALCA (47, down) | no |

### 3. AA amyloidosis
`MONDO_0019439`

**Approved tab** (tab number = main + narrower + wider boxes; the red box and the no-regulator box are not counted)

| Where | Card | First approved | Source link host | Warnings / grey lines |
|---|---|---|---|---|
| wider box | Amifampridine | no year | www.ema.europa.eu | label: Not listed as approved for this exact disease. Approved for nervous system disorder, a wider group the database puts this disease in. |
| wider box | Inotersen | no year | www.ema.europa.eu | label: Not listed as approved for this exact disease. Approved for amyloidosis, a wider group the database puts this disease in. |
| wider box | Ixazomib | no year | ttd.idrblab.cn | The database lists this as approved, but gives no regulator record for it.; label: Not listed as approved for this exact disease. Approved for amyloidosis, a wider group the database puts this disease in. |
| wider box | Patisiran | no year | dailymed.nlm.nih.gov | label: Not listed as approved for this exact disease. Approved for amyloidosis, a wider group the database puts this disease in. |
| wider box | Regramostim | no year | ttd.idrblab.cn | The database lists this as approved, but gives no regulator record for it.; label: Not listed as approved for this exact disease. Approved for nervous system disorder, a wider group the database puts this disease in. |
| wider box | Tafamidis | no year | dailymed.nlm.nih.gov | label: Not listed as approved for this exact disease. Approved for amyloidosis, a wider group the database puts this disease in. |

**In trials tab:** 0 medicines (0 in the list, 0 in the first folded box, 0 in the second folded box, 0 ClinicalTrials.gov-only).
**Recruiting now** (trials file checked 2026-11-30): all countries 0; India: not in the country list (0); United States: not in the country list (0).

**New clues:** 64 in the tab (64 above the opposite-way box, 0 inside it). Hand-left-out line: none.

| # | Medicine | Protein (points, direction) | Opposite-way note on card? |
|---|---|---|---|
| 1 | Acetaminophen | PTGS2 (5, down) | no |
| 2 | Ibuprofen | PTGS2 (5, down) | no |
| 3 | Aspirin | PTGS2 (5, down) | no |
| 4 | Celecoxib | PTGS2 (5, down) | no |
| 5 | Naproxen | PTGS2 (5, down) | no |

### 4. hereditary ATTR amyloidosis (Open Targets' name for "transthyretin amyloidosis")
`EFO_0700065`

**Approved tab** (tab number = main + narrower + wider boxes; the red box and the no-regulator box are not counted)

| Where | Card | First approved | Source link host | Warnings / grey lines |
|---|---|---|---|---|
| main | Acoramidis | 2024 (US) | www.ema.europa.eu | - |
| main | Diflunisal | 1982 (US) | www.ema.europa.eu | - |
| main | Eplontersen | 2023 (US) | www.ema.europa.eu | - |
| main | Inotersen | 2018 (US) | www.accessdata.fda.gov | - |
| main | Patisiran | 2018 (US) | www.accessdata.fda.gov | - |
| no-regulator box | Tafamidis | 2011 (EU) | clinicaltrials.gov | The database lists this as approved, but gives no regulator record for it. |
| main | Vutrisiran | 2022 (US) | www.ema.europa.eu | - |
| wider box | Ixazomib | no year | ttd.idrblab.cn | The database lists this as approved, but gives no regulator record for it.; label: Not listed as approved for this exact disease. Approved for amyloidosis, a wider group the database puts this disease in. |

**In trials tab:** 4 medicines (2 in the list, 2 in the first folded box, 0 in the second folded box, 0 ClinicalTrials.gov-only).
**Recruiting now** (trials file checked 2026-11-30): all countries 4; India: not in the country list (0); United States: 1 recruiting.

**New clues:** 96 in the tab (96 above the opposite-way box, 0 inside it). Hand-left-out line: none.

| # | Medicine | Protein (points, direction) | Opposite-way note on card? |
|---|---|---|---|
| 1 | Acetaminophen | PTGS2 (38, down), PTGS1 (38, down) | no |
| 2 | Ibuprofen | PTGS2 (38, down), PTGS1 (38, down) | no |
| 3 | Aspirin | PTGS2 (38, down), PTGS1 (38, down) | no |
| 4 | Naproxen | PTGS2 (38, down), PTGS1 (38, down) | no |
| 5 | Diclofenac | PTGS2 (38, down), PTGS1 (38, down) | no |

### 5. IgA glomerulonephritis (Open Targets' name for "IgA nephropathy")
`MONDO_0005342`

**Approved tab** (tab number = main + narrower + wider boxes; the red box and the no-regulator box are not counted)

| Where | Card | First approved | Source link host | Warnings / grey lines |
|---|---|---|---|---|
| main | Atrasentan | 2025 (US) | www.accessdata.fda.gov | This approval is missing from the database. We added it from the official label. |
| main | Budesonide | 1994 (US) | www.ema.europa.eu | - |
| main | Iptacopan | 2023 (US) | www.accessdata.fda.gov | - |
| main | Sibeprenlimab | 2025 (US) | www.accessdata.fda.gov | This approval is missing from the database. We added it from the official label. |
| main | Sparsentan | 2023 (US) | www.ema.europa.eu | - |
| wider box | Chlorothiazide | no year | dailymed.nlm.nih.gov | label: Not listed as approved for this exact disease. Approved for glomerulonephritis, a wider group the database puts this disease in. |
| wider box | Chlorthalidone | no year | dailymed.nlm.nih.gov | label: Not listed as approved for this exact disease. Approved for glomerulonephritis, a wider group the database puts this disease in. |
| wider box | Hydrochlorothiazide | no year | dailymed.nlm.nih.gov | label: Not listed as approved for this exact disease. Approved for glomerulonephritis, a wider group the database puts this disease in. |

**In trials tab:** 53 medicines (14 in the list, 20 in the first folded box, 19 in the second folded box, 0 ClinicalTrials.gov-only).
**Recruiting now** (trials file checked 2026-11-30): all countries 38 (+3 by invitation); India: 4 recruiting (+1 by invitation); United States: 16 recruiting (+2 by invitation).

**New clues:** 92 in the tab (89 above the opposite-way box, 3 inside it). Hand-left-out line: none.

| # | Medicine | Protein (points, direction) | Opposite-way note on card? |
|---|---|---|---|
| 1 | Hydrocortisone | NR3C1 (57, up) | no |
| 2 | Fluticasone Propionate | NR3C1 (57, up) | no |
| 3 | Beclomethasone Dipropionate | NR3C1 (57, up) | no |
| 4 | Fluticasone Furoate | NR3C1 (57, up) | no |
| 5 | Mometasone Furoate | NR3C1 (57, up) | no |

Inside the opposite-way box: Mifepristone (NR3C1), Cyproterone Acetate (NR3C1), Angiotensin Ii (AGTR1).

### 6. focal segmental glomerulosclerosis
`MONDO_0100313`

**Approved tab** (tab number = main + narrower + wider boxes; the red box and the no-regulator box are not counted)

| Where | Card | First approved | Source link host | Warnings / grey lines |
|---|---|---|---|---|
| (nothing) | | | | |

**In trials tab:** 39 medicines (2 in the list, 22 in the first folded box, 15 in the second folded box, 0 ClinicalTrials.gov-only).
**Recruiting now** (trials file checked 2026-11-30): all countries 11; India: 2 recruiting; United States: 10 recruiting.

**New clues:** 16 in the tab (16 above the opposite-way box, 0 inside it). Hand-left-out line: none.

| # | Medicine | Protein (points, direction) | Opposite-way note on card? |
|---|---|---|---|
| 1 | Collagenase Clostridium Histolyticum | COL4A4 (54, unknown), COL4A3 (50, unknown), COL4A5 (46, unknown) | no |
| 2 | Ocriplasmin | COL4A4 (54, unknown), COL4A3 (50, unknown), COL4A5 (46, unknown) | no |
| 3 | Valsartan | AGTR1 (40, down) | no |
| 4 | Losartan | AGTR1 (40, down) | no |
| 5 | Telmisartan | AGTR1 (40, down) | no |

### 7. lupus nephritis
`MONDO_0005556`

**Approved tab** (tab number = main + narrower + wider boxes; the red box and the no-regulator box are not counted)

| Where | Card | First approved | Source link host | Warnings / grey lines |
|---|---|---|---|---|
| main | Belimumab | 2011 (US) | dailymed.nlm.nih.gov | - |
| main | Voclosporin | 2021 (US) | www.ema.europa.eu | - |
| wider box | Chlorothiazide | no year | dailymed.nlm.nih.gov | label: Not listed as approved for this exact disease. Approved for glomerulonephritis, a wider group the database puts this disease in. |
| wider box | Chlorthalidone | no year | dailymed.nlm.nih.gov | label: Not listed as approved for this exact disease. Approved for glomerulonephritis, a wider group the database puts this disease in. |
| wider box | Hydrochlorothiazide | no year | dailymed.nlm.nih.gov | label: Not listed as approved for this exact disease. Approved for glomerulonephritis, a wider group the database puts this disease in. |

**In trials tab:** 76 medicines (28 in the list, 23 in the first folded box, 25 in the second folded box, 0 ClinicalTrials.gov-only).
**Recruiting now** (trials file checked 2026-11-30): all countries 45 (+2 by invitation); India: not in the country list (0); United States: 17 recruiting (+1 by invitation).

**New clues:** 98 in the tab (98 above the opposite-way box, 0 inside it). Hand-left-out line: none.

| # | Medicine | Protein (points, direction) | Opposite-way note on card? |
|---|---|---|---|
| 1 | Ruxolitinib | JAK2 (31, down), JAK1 (31, down) | no |
| 2 | Upadacitinib | JAK2 (31, down), JAK1 (31, down) | no |
| 3 | Filgotinib | JAK2 (31, down), JAK1 (31, down) | no |
| 4 | Momelotinib | JAK2 (31, down), JAK1 (31, down) | no |
| 5 | Belatacept | CD80 (30, down), CD86 (30, down) | no |

### 8. membranous glomerulonephritis (Open Targets' name for "membranous nephropathy")
`MONDO_0005376`

**Approved tab** (tab number = main + narrower + wider boxes; the red box and the no-regulator box are not counted)

| Where | Card | First approved | Source link host | Warnings / grey lines |
|---|---|---|---|---|
| wider box | Chlorothiazide | no year | dailymed.nlm.nih.gov | label: Not listed as approved for this exact disease. Approved for glomerulonephritis, a wider group the database puts this disease in. |
| wider box | Chlorthalidone | no year | dailymed.nlm.nih.gov | label: Not listed as approved for this exact disease. Approved for glomerulonephritis, a wider group the database puts this disease in. |
| wider box | Hydrochlorothiazide | no year | dailymed.nlm.nih.gov | label: Not listed as approved for this exact disease. Approved for glomerulonephritis, a wider group the database puts this disease in. |

**In trials tab:** 22 medicines (15 in the list, 2 in the first folded box, 5 in the second folded box, 0 ClinicalTrials.gov-only).
**Recruiting now** (trials file checked 2026-11-30): all countries 14; India: 3 recruiting; United States: 6 recruiting.

**New clues:** 81 in the tab (81 above the opposite-way box, 0 inside it). Hand-left-out line: none.

| # | Medicine | Protein (points, direction) | Opposite-way note on card? |
|---|---|---|---|
| 1 | Ofatumumab | MS4A1 (41, unknown) | no |
| 2 | Ocrelizumab | MS4A1 (41, unknown) | no |
| 3 | Glofitamab | MS4A1 (41, unknown) | no |
| 4 | Epcoritamab | MS4A1 (41, unknown) | no |
| 5 | Mosunetuzumab | MS4A1 (41, unknown) | no |

### 9. autosomal dominant polycystic kidney disease
`MONDO_0004691`

**Approved tab** (tab number = main + narrower + wider boxes; the red box and the no-regulator box are not counted)

| Where | Card | First approved | Source link host | Warnings / grey lines |
|---|---|---|---|---|
| main | Tolvaptan | 2009 (US) | www.ema.europa.eu | - |

**In trials tab:** 34 medicines (9 in the list, 17 in the first folded box, 8 in the second folded box, 0 ClinicalTrials.gov-only).
**Recruiting now** (trials file checked 2026-11-30): all countries 11 (+1 by invitation); India: not in the country list (0); United States: 5 recruiting.

**New clues:** 41 in the tab (37 above the opposite-way box, 4 inside it). Hand-left-out line: 1 medicine left out because it pushes the wrong way for this disease..

| # | Medicine | Protein (points, direction) | Opposite-way note on card? |
|---|---|---|---|
| 1 | Conivaptan | AVPR2 (58, down) | no |
| 2 | Mozavaptan | AVPR2 (58, down) | no |
| 3 | Tacrolimus Anhydrous | FKBP1A (39, down) | no |
| 4 | Temsirolimus | FKBP1A (39, down) | no |
| 5 | Pimecrolimus | FKBP1A (39, down) | no |

Inside the opposite-way box: Desmopressin (AVPR2), Vasopressin (AVPR2), Argipressin Tannate (AVPR2), Lypressin (AVPR2).

### 10. chronic kidney disease
`MONDO_0005300`

**Approved tab** (tab number = main + narrower + wider boxes; the red box and the no-regulator box are not counted)

| Where | Card | First approved | Source link host | Warnings / grey lines |
|---|---|---|---|---|
| main | Ascorbic Acid | 2017 (US) | dailymed.nlm.nih.gov | - |
| main | Biotin | no year | dailymed.nlm.nih.gov | - |
| no-regulator box | Bixalomer | no year | www.pmda.go.jp | Approved in Japan, according to the database. Moonlight could not find the exact record for this disease. |
| main | Calcifediol Anhydrous | 1980 (US) | dailymed.nlm.nih.gov | - |
| main | Calcitriol | 1978 (US) | dailymed.nlm.nih.gov | - |
| main | Calcium Acetate | 1990 (US) | dailymed.nlm.nih.gov | - |
| red box | Ceftaroline Fosamil | 2010 (US) | dailymed.nlm.nih.gov | RED: This looks like a mistake in the database. The official label is for a different disease. |
| main | Chlorothiazide | 1958 (US) | dailymed.nlm.nih.gov | - |
| main | Chlorthalidone | 1960 (US) | dailymed.nlm.nih.gov | - |
| main | Cinacalcet | 2004 (US) | dailymed.nlm.nih.gov | - |
| main | Cyanocobalamin | no year | dailymed.nlm.nih.gov | - |
| main | Dapagliflozin | 2012 (EU) | www.ema.europa.eu | - |
| main | Daprodustat | 2023 (US) | www.accessdata.fda.gov | - |
| main | Darbepoetin Alfa | 2001 (US) | dailymed.nlm.nih.gov | withdrawal line |
| main | Difelikefalin | 2021 (US) | clinicaltrials.gov | - |
| main | Doxercalciferol | 1999 (US) | dailymed.nlm.nih.gov | - |
| main | Empagliflozin | 2014 (US) | www.ema.europa.eu | - |
| main | Epoetin Alfa | 1989 (US) | dailymed.nlm.nih.gov | - |
| main | Epoetin Beta | 1997 (EU) | www.ema.europa.eu | - |
| no-regulator box | Epoetin Delta | 2002 (EU) | www.ema.europa.eu | withdrawal line; The database lists this as approved, but gives no regulator record for it. |
| main | Epoetin Theta | 2009 (EU) | www.ema.europa.eu | - |
| main | Epoetin Zeta | 2007 (EU) | www.ema.europa.eu | - |
| main | Etelcalcetide | 2016 (EU) | dailymed.nlm.nih.gov | - |
| main | Ferric Citrate | 2014 (US) | www.ema.europa.eu | - |
| main | Ferric Oxyhydroxide | 2013 (US) | dailymed.nlm.nih.gov | - |
| main | Ferric Pyrophosphate Citrate | 2015 (US) | dailymed.nlm.nih.gov | - |
| no-regulator box | Ferumoxytol | 2009 (US) | ttd.idrblab.cn | withdrawal line; The database lists this as approved, but gives no regulator record for it. |
| main | Finerenone | 2021 (US) | www.ema.europa.eu | - |
| main | Folic Acid | 1947 (US) | dailymed.nlm.nih.gov | - |
| no-regulator box | Furosemide | 1966 (US) | clinicaltrials.gov | The database lists this as approved, but gives no regulator record for it. |
| main | Hydrochlorothiazide | 1959 (US) | dailymed.nlm.nih.gov | - |
| main | Irbesartan | 1997 (US) | dailymed.nlm.nih.gov | - |
| main | Iron Sucrose | 2000 (US) | dailymed.nlm.nih.gov | - |
| main | Lanthanum Carbonate | 2004 (US) | dailymed.nlm.nih.gov | - |
| main | Levocarnitine | 1985 (US) | dailymed.nlm.nih.gov | - |
| main | Losartan | 1995 (US) | dailymed.nlm.nih.gov | - |
| main | Methoxy Polyethylene GLYCOL-EPOETIN Beta | 2007 (US) | dailymed.nlm.nih.gov | - |
| main | Niacin | 1957 (US) | dailymed.nlm.nih.gov | - |
| red box | Oseltamivir | 1999 (US) | dailymed.nlm.nih.gov | RED: This looks like a mistake in the database. The official label is for a different disease. |
| main | Pantothenic Acid | no year | dailymed.nlm.nih.gov | - |
| main | Paricalcitol | 1998 (US) | dailymed.nlm.nih.gov | - |
| main | Pyridoxine | no year | dailymed.nlm.nih.gov | - |
| main | Riboflavin | no year | dailymed.nlm.nih.gov | - |
| main | Roxadustat | 2021 (EU) | www.ema.europa.eu | - |
| main | Sevelamer | 1998 (US) | dailymed.nlm.nih.gov | - |
| main | Sevelamer Hydrochloride | 1998 (US) | dailymed.nlm.nih.gov | - |
| main | Somatropin | 1986 (US) | dailymed.nlm.nih.gov | - |
| main | Sotagliflozin | 2019 (EU) | www.accessdata.fda.gov | - |
| no-regulator box | Tenapanor | 2019 (US) | www.pmda.go.jp | Approved in Japan, according to the database. Moonlight could not find the exact record for this disease. |
| main | Thiamine Ion | no year | dailymed.nlm.nih.gov | - |
| main | Vadadustat | 2023 (EU) | www.ema.europa.eu | - |
| narrower box | Captopril | no year | dailymed.nlm.nih.gov | label: Not listed as approved for this exact disease. Approved for diabetic kidney disease, which the database lists under this disease. |
| narrower box | Corticotropin | no year | ttd.idrblab.cn | The database lists this as approved, but gives no regulator record for it.; label: Not listed as approved for this exact disease. Approved for diabetic kidney disease, which the database lists under this disease. |

**In trials tab:** 221 medicines (22 in the list, 151 in the first folded box, 48 in the second folded box, 0 ClinicalTrials.gov-only).
**Recruiting now** (trials file checked 2026-11-30): all countries 98 (+7 by invitation); India: 8 recruiting; United States: 30 recruiting (+3 by invitation).

**New clues:** 48 in the tab (43 above the opposite-way box, 5 inside it). Hand-left-out line: none.

| # | Medicine | Protein (points, direction) | Opposite-way note on card? |
|---|---|---|---|
| 1 | Perindopril | ACE (69, down) | no |
| 2 | Quinapril | ACE (69, down) | no |
| 3 | Trandolapril | ACE (69, down) | no |
| 4 | Moexipril | ACE (69, down) | no |
| 5 | Enalaprilat Anhydrous | ACE (69, down) | no |

Inside the opposite-way box: Angiotensin Ii (AGTR1), Fludrocortisone Acetate (NR3C2), Desoxycorticosterone Acetate (NR3C2), Desoxycorticosterone Pivalate (NR3C2), Pegvisomant (GHR).

---

## What a nephrologist would expect and not find

Each row is a current regulator record that names the disease, for a medicine that is not a card on the page's Approved tab. DailyMed links: `https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=<setid>`. EMA links come from the "Medicine URL" column of the EMA file.

| Page | Medicine | Where Moonlight shows it | Regulator record |
|---|---|---|---|
| amyloidosis | daratumumab | In trials, first folded box (#1) | FDA: Darzalex Faspro, setid `4bb241af-4299-4373-8762-2d6709515db0` (label dated 14 Oct 2026): "light chain (AL) amyloidosis in combination with bortezomib, cyclophosphamide and dexamethasone in newly diagnosed patients". EMA: Darzalex, EMEA/H/C/004077, authorised 20 May 2016: AL amyloidosis in combination with cyclophosphamide, bortezomib and dexamethasone |
| IgAN | atacicept | In trials, second folded box (#8), phase 3 | FDA: Trutakna (atacicept), Vera Therapeutics, setid `24aa29f6-ccff-45d3-89af-4d26e525cef8` (label dated 7 Aug 2026): "to reduce proteinuria in adults with primary immunoglobulin A nephropathy (IgAN) at risk for disease progression", accelerated approval. EMA: no record in the file |
| FSGS | sparsentan | In trials list (#2), phase 3 | FDA: Filspari, setid `d7354af1-f304-f4d9-e053-2995a90ab219` (label dated 17 Apr 2026), 1.2: "to reduce proteinuria in adult and pediatric patients aged 8 years and older with focal segmental glomerulosclerosis (FSGS) without nephrotic syndrome". EMA: Filspari, EMEA/H/C/005783, IgAN only |
| lupus nephritis | obinutuzumab | In trials list (#7), phase 3 | FDA: Gazyva, setid `df12ceb2-5b4b-4ab5-a317-2a36bf2a3cda` (label dated 26 Nov 2026): "adult patients with active lupus nephritis (LN) who are receiving standard therapy". EMA: Gazyvaro, EMEA/H/C/002799: lupus nephritis, class III or IV, with mycophenolate mofetil |
| CKD | semaglutide | In trials, first folded box (#9) | FDA: Ozempic (Novo Nordisk), setid `adec4fd2-6858-4c99-91d4-531f5f2a2d79` (label dated 10 Jun 2026): "to reduce the risk of sustained eGFR decline, end-stage kidney disease, and cardiovascular death in adults with type 2 diabetes mellitus and chronic kidney disease". EMA: no CKD line in the indication |
| CKD | ferric carboxymaltose | In trials, first folded box (#124) | FDA: Injectafer, setid `517b4a19-45b3-4286-9f6a-ced4e10447de` (Aug 2026): iron deficiency in "adult patients who have non-dialysis dependent chronic kidney disease" |
| CKD | ferric derisomaltose | In trials, first folded box (#78) | FDA: Monoferric, setid `55859d2d-0456-4fa9-b41f-f535accc97db` (Nov 2026): iron deficiency anemia in adults "who have non-hemodialysis-dependent chronic kidney disease (NDD-CKD)" |
| CKD | sodium ferric gluconate | In trials, first folded box (#143) | FDA: Ferrlecit, setid `1fe028ff-42ac-4329-b1a5-a9dadfcb79f6` (Nov 2025): iron deficiency anemia in "chronic kidney disease receiving hemodialysis who are receiving supplemental epoetin therapy" |
| CKD (child disease) | canagliflozin | In trials list (#11) | FDA: Invokana, setid `4e946ba3-02c4-4a10-9d5e-f2d87b534dc3` (Sep 2026): "type 2 diabetes mellitus and diabetic nephropathy with albuminuria greater than 300 mg/day". Diabetic kidney disease is a narrower disease under CKD, where two cards sit (captopril, corticotropin) and this one does not |

Checked and found **nothing missing**: AL amyloidosis (daratumumab is shown), AA amyloidosis, hereditary ATTR amyloidosis (Onpattro, Amvuttra, Tegsedi, Wainua/Wainzua, Attrogy, Attruby/Beyonttra, Vyndaqel/Vyndamax: all shown, tafamidis in the no-record box), membranous nephropathy, ADPKD (Jynarque setid `3febc0a1-9e5a-4ce0-843d-210f21d862c4`, Oct 2026; EMA Jinarc EMEA/H/C/002788), and the rest of the IgAN list (Tarpeyo `938cada4-d6bf-4252-836f-dd40f9eadb4d`, Fabhalta `a76b5845-6e21-4d3b-ad07-cd8df1b60bee`, Vanrafia `9a7e7f85-bfd0-44a0-beda-3bcfa8215c64`, Voyxact `c8a93b32-0676-4704-86dc-cb65f425c6e5`, Filspari; EMA Kinpeygo, Filspari).

Borderline (not counted as missing): Fendrix (EMA, EMEA/H/C/000550: hepatitis B vaccine "for patients with renal insufficiency"); Acthar Gel and Purified Cortrophin Gel (FDA: proteinuria in "nephrotic syndrome ... idiopathic type or that due to lupus erythematosus", not FSGS or lupus nephritis by name); Furoscix (FDA: oedema in chronic heart failure or CKD including nephrotic syndrome; the furosemide card is in the no-record box); Inpefa/sotagliflozin (FDA: "heart failure, or type 2 diabetes mellitus, chronic kidney disease, and other cardiovascular risk factors"; shown as an Approved CKD card).

## Anything on the Approved tab with no regulator record

| Page | Card | What the card shows | What the regulators say |
|---|---|---|---|
| amyloidosis, AL, AA, hATTR, cardiac | **Ixazomib** | Link to TTD (ttd.idrblab.cn); grey line "no regulator record" (in the folded box on the parent page; shown inside the wider box on the others) | FDA Ninlaro (setid `038f2461-834b-4488-9ebd-863c83eef5a7`) and EMA Ninlaro (EMEA/H/C/003844) are for multiple myeloma only. No amyloidosis record |
| AL, AA | **Regramostim** | TTD link; grey line; wider box ("nervous system disorder") | Not in the EMA file. Not checked on DailyMed (no US product I know of) |
| AL, AA | **Amifampridine** | EPAR link; wider box ("nervous system disorder") | EMA: Lambert-Eaton myasthenic syndrome only. Record is real, but not for amyloidosis |
| CKD | **Nine vitamin cards**: ascorbic acid, biotin, cyanocobalamin, folic acid, niacin, pantothenic acid, pyridoxine, riboflavin, thiamine | Main list, no warning, all link to one DailyMed label (setid `2e1625cd-7337-4eed-95b1-b371c7169b97`) | The label is Nephrocaps (Cardinal Health repack). Its own banner: "This drug has not been found by FDA to be safe and effective, and this labeling has not been approved by FDA." Marketing category: "Unapproved drug other", ended 31 Mar 2014. Its "Suggested Use" mentions "chronic renal failure". The DailyMed API returns 404 for the XML of this setid; the web page loads |
| CKD | **Bixalomer** | PMDA general list; grey Japan line; no-record box | Not in the EMA file; I did not find a DailyMed label (no match for the name) |
| CKD | **Corticotropin** (narrower box, "diabetic kidney disease") | TTD link; grey line | FDA Acthar / Cortrophin: nephrotic syndrome, not diabetic kidney disease |
| CKD | **Tenapanor** | PMDA link; Japan line; no-record box | FDA has it: Xphozah, setid `c57e279c-0f1b-4238-81b7-4e0dc0cc60c5` (Jul 2025): "reduce serum phosphorus in adults with chronic kidney disease (CKD) on dialysis". The card is for the right disease and has the wrong evidence line |
| CKD | **Furosemide** | ClinicalTrials.gov link; grey line | FDA Furoscix, setid `eac958dd-8d43-e44e-e053-2995a90a4d4d` (Aug 2026) and EMA Bopediat (EMEA/H/C/006617, 29 May 2026) name CKD |
| CKD | **Ferumoxytol** | TTD link; grey line; withdrawal line | FDA Feraheme, setid `32b0e320-a739-11dc-a704-0002a5d5c51b` (Jun 2026): IDA in "chronic kidney disease (CKD)". EMA Rienso (EMEA/H/C/002215): Withdrawn |
| CKD | **Epoetin delta** | EPAR link (Dynepo); grey line "no regulator record"; withdrawal line | EMA Dynepo, EMEA/H/C/000372, Withdrawn: it IS a regulator record. The grey line is wrong in words, though the withdrawal line is right |
| CKD | **Difelikefalin** (main list, no grey line) | ClinicalTrials.gov link, nothing flagged | FDA Korsuva, setid `0c7b81f2-0fd3-47cb-8b0f-185e07f19c87`; EMA Kapruvia, EMEA/H/C/005612. Real approvals, but the card's source is a trial |
| hATTR | **Tafamidis** | ClinicalTrials.gov link; grey line; no-record box | FDA Vyndaqel/Vyndamax, setid `1b4121ee-a733-4456-a917-be2603477839` (May 2026): "cardiomyopathy of wild-type or hereditary transthyretin-mediated amyloidosis". EMA Vyndaqel, EMEA/H/C/002294: "transthyretin amyloidosis ... polyneuropathy" |
| cardiac amyloidosis (not requested; seen on the way) | **Acoramidis** | PMDA link; Japan line; no-record box | FDA Attruby, setid `913552ef-875d-4cb7-bf05-a7d20a394c38` (Jul 2026), EMA Beyonttra, EMEA/H/C/006333: ATTR-CM |

Also seen on that page: vutrisiran and eplontersen are the top two new clues for cardiac amyloidosis; FDA Amvuttra (setid `8db0facb-81b6-4006-9239-27dc6409c5d3`) lists "the cardiomyopathy of wild-type or hereditary transthyretin-mediated amyloidosis".

Also the wider box on IgAN, lupus nephritis and membranous pages holds chlorothiazide, chlorthalidone and hydrochlorothiazide "approved for glomerulonephritis". The chlorothiazide label (setid `1d9fa4e6-6516-45cd-a316-292c6a529ecc`) says "edema due to various forms of renal dysfunction such as nephrotic syndrome, acute glomerulonephritis, and chronic renal failure". That is a real label line about swelling, not a medicine for the kidney disease, and the box wording ("approved for glomerulonephritis") overstates it.

## Other things that look odd on their face

- **Alzheimer's medicines on amyloidosis.** Lecanemab, donanemab, aducanumab, tramiprosate are clues 1 to 4 (APP, 87 points). Human fibrinogen is clue 5.
- **Pain/fever medicines at the top of AA and hATTR.** Acetaminophen, ibuprofen, aspirin, celecoxib, naproxen are clues 1 to 5 on AA, at 5 points each (the lowest of any top five here). Five of them (acetaminophen, ibuprofen, aspirin, naproxen, diclofenac) top hereditary ATTR at 38 points. None of them carries an opposite-way note. A kidney specialist may react to NSAIDs high on a kidney page. Moonlight says nothing about that either way, and I do not either.
- **Collagen-digesting enzymes on FSGS.** Collagenase clostridium histolyticum and ocriplasmin are clues 1 and 2 (three collagen proteins, direction unknown).
- **Topical and inhaled steroids on IgAN** (hydrocortisone, fluticasone, beclomethasone, mometasone) are clues 1 to 5, with the "turns the protein up" direction on NR3C1.
- **No clue in any top five carries the opposite-way note;** the boxes hold them: IgAN 3 (mifepristone, cyproterone acetate, angiotensin II), ADPKD 4 (desmopressin, vasopressin, argipressin tannate, lypressin), CKD 5 (angiotensin II, fludrocortisone, two desoxycorticosterone esters, pegvisomant). Every card ends with the "Nobody knows if the disease needs this protein turned up or down" line.
- **Wider-box nervous-system medicines on AL and AA** (amifampridine, regramostim).
- **Years.** Cards for budesonide (1994), tolvaptan (2009) and others show the ingredient's first approval, not the year for the disease; the page already says so. In CKD, biotin, cyanocobalamin, pantothenic acid, pyridoxine, riboflavin and thiamine have no year.
- **Page coverage.** AA amyloidosis shows no Recruiting panel (0 recruiting) and its In trials tab is empty.

## Hand corrections already on these pages

- AL amyloidosis: daratumumab added from the label (C-027, limited); tafamidis red-warning (C-024).
- IgAN: atrasentan (C-028) and sibeprenlimab (C-029) added from labels.
- CKD: ceftaroline fosamil (C-086) and oseltamivir (C-087) red-warning.
- ADPKD: terlipressin left out by hand.
- Diagnostic-scan medicines (13) are tagged on every page; none appears on these pages.
- Nothing else in `approvals.json`, `corrections.json`, `limits.json`, `wider_labels.json`, `withdrawals.json`, `source_overrides.json`, `confirmed.json` or `left_out.json` names these ten diseases.

## Quick hand-list fixes (for Kashish before the meeting; none applied)

Each is a row that `approvals.json` already allows (shape: id, medicine_id, name, disease_id, date, label). Kashish decides each one and reads the label first.

| Page | Medicine (ChEMBL id) | Label to read |
|---|---|---|
| IgAN | Atacicept (`CHEMBL1742986`) | `https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=24aa29f6-ccff-45d3-89af-4d26e525cef8` |
| FSGS | Sparsentan (`CHEMBL539423`) | `https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=d7354af1-f304-f4d9-e053-2995a90ab219` (section 1.2) |
| lupus nephritis | Obinutuzumab (`CHEMBL1743048`) | `https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=df12ceb2-5b4b-4ab5-a317-2a36bf2a3cda` |
| CKD | Semaglutide (`CHEMBL2108724`) | `https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=adec4fd2-6858-4c99-91d4-531f5f2a2d79` |
| CKD | Ferric carboxymaltose (`CHEMBL2108597`) | `https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=517b4a19-45b3-4286-9f6a-ced4e10447de` |
| CKD | Ferric derisomaltose (`CHEMBL4298187`) | `https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=55859d2d-0456-4fa9-b41f-f535accc97db` |
| CKD | Sodium ferric gluconate complex (`CHEMBL1201494`) | `https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1fe028ff-42ac-4329-b1a5-a9dadfcb79f6` |
| amyloidosis (parent) | Daratumumab (`CHEMBL1743007`) | Same label as AL (C-027). Open question for Kashish: should an AL approval show in the parent's narrower box? Today the hand-added approval stays on the AL page |
| hATTR | Tafamidis (`CHEMBL2103837`) | `https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1b4121ee-a733-4456-a917-be2603477839`. This is a "confirm an approval the database has without a record" case (`confirmed.json`) |
| CKD | The nine vitamin cards | A decision, not an addition: the linked label is an unapproved product. This needs Kashish's rule for "approved". |

Beyond the hand list: the "Missing" and no-record rows above mostly come from Open Targets lagging the regulators, and from the page choosing a trial link over a regulator link (difelikefalin, furosemide, tafamidis). Those would be code tickets, not hand-list rows. This audit proposes none.

## Not verified

- FDA completeness. I named candidates; I could not search DailyMed by disease. A medicine I did not name could be missing.
- Whether each shown card's DailyMed or EPAR link actually lists the disease. I read the links only for the cards in the no-record list, the nine vitamins, the thiazides, and a sample of CKD cards. I did not open every one of the 99 Approved-tab cards across the ten pages.
- Anything in the browser. I ran the app's API, not the page's JavaScript. Tab counts follow `web/index.html`'s own rules by reading it, not by loading it.
- India and United States numbers use the trials file in the repo (checked 2026-11-30). I did not refresh it or ask ClinicalTrials.gov.
- Open Targets is a live service: a re-run on another day may differ (data version 26.09 here).
- The `pytest` suite was not run; no code changed.
- I did not read any label for dosing, warnings or safety, and I made no medical judgement.
- The scripts that did the runs are in the session scratch folder, not in the repository. Ask if you want them committed as a separate ticket.

---

## Appendix: commands run

```
git checkout -b ticket-3-53-kidney-audit
pip install -q "fastapi>=0.110" httpx        # the sandbox lacked them; requirements.txt already lists both
# search names, then build each page with the app's own code (MOONLIGHT_FIRESTORE_CACHE=0, fresh MOONLIGHT_CACHE_DIR):
python - <<E   # TestClient(api.app).get("/api/search", params={"q": name}) for the ten names
python run.py MONDO_0019065 MONDO_0019438 MONDO_0019439 EFO_0700065 MONDO_0005342 MONDO_0100313 \
  MONDO_0005556 MONDO_0005376 MONDO_0004691 MONDO_0005300 MONDO_0013860 MONDO_0005363 EFO_1001984
          # each: TestClient(api.app).get("/api/clues", params={"disease_id": id}) -> HTTP 200
curl .../dailymed/services/v2/spls.json?drug_name=<name>   # then .../spls/<setid>.xml, one at a time, 1.5 s apart
curl https://www.ema.europa.eu/en/documents/report/medicines-output-medicines-report_en.xlsx   # once
```

Regulator requests that did not return a record: `spls/2e1625cd-...xml` (404, the Nephrocaps label; its web page loaded) and "bixalomer" (no DailyMed match). No regulator site refused a request.
