# C3G AUDIT: dense deposit disease and C3 glomerulopathy (ticket 3.63, study only)

Run on 1 Dec 2026, from `main` at `2965b01`, branch `ticket-3-63-c3g-audit`. No code or data file was changed. This file is the only change.

For learning and research exploration, not medical advice. Never start, stop or change any medicine without a doctor. This audit says what the pages show and what the regulator records say. It does not say which treatment is better.

## One-page plain summary

**The two pages.** Moonlight has a page for dense deposit disease (DDD) and a page for C3 glomerulopathy (C3G). Open Targets names the second one "complement 3 glomerulopathy" and keeps "C3 glomerulopathy" and "C3G" as other names, so searching either works. DDD is a kind of C3G, like a breed of dog is a kind of dog. A third page, "C3 glomerulonephritis", is the other kind; I looked at it too, because it shows the same medicine.

**What the regulators say (both current, both read on 1 Dec 2026).**

| Medicine | FDA label (DailyMed) | EMA file | Names C3G? | Names DDD? |
|---|---|---|---|---|
| Iptacopan (Fabhalta) | label of 16 Jul 2026, section 1.3: "adults with complement 3 glomerulopathy (C3G), to reduce proteinuria" | Fabhalta, authorised 17 May 2024: "adult patients with complement 3 glomerulopathy (C3G)" with a RAS inhibitor, or if one cannot be used | **Yes, both** | No, in neither indication. (The FDA trial description says 24% of the Fabhalta group "had dense deposit disease", but that is about who was in the study, not what the medicine is approved for.) |
| Pegcetacoplan (Empaveli / Aspaveli) | label of 21 Aug 2026, section 1.2: "adult and pediatric patients aged 12 years and older with C3 glomerulopathy (C3G) or primary immune-complex membranoproliferative glomerulonephritis (IC-MPGN)" | Aspaveli, authorised 13 Dec 2021: "adult and adolescent patients aged 12 to 17 years with C3G or primary IC-MPGN" with a RAS inhibitor, unless one cannot be used | **Yes, both** | No. The word "dense deposit" is not in the label at all |

**What the pages show today.**

| Page | Approved | In trials | Recruiting now |
|---|---|---|---|
| C3 glomerulopathy | **0 in the tab.** The one card, pegcetacoplan, sits in the folded "no regulator record" box. The page also shows the "no approved medicine under this exact name" message | 8: iptacopan (Phase 3), danicopan, aliskiren, telitacicept, daratumumab, ruxoprubart, vensobafusp alfa, zaltenibart | **6** (India 1, United States 2, 25 countries) |
| dense deposit disease | **1**, in the wider-group box: pegcetacoplan, labelled "approved for complement 3 glomerulopathy, a wider group" | 4: avacopan, eculizumab, sulodexide, CDX-1135 | **0** |
| C3 glomerulonephritis | 1, in the wider-group box: pegcetacoplan (same label) | 2: avacopan, eculizumab | 0 |

**The gaps, in plain words.**
1. **Iptacopan is approved for C3G in the US and the EU, and the C3G page shows it as a trial card** (#1 in "In trials", Phase 3). It is not in the Approved tab. Our database (a September snapshot) has not caught up. This is the same kind of gap as atacicept and obinutuzumab in the kidney audit.
2. **Pegcetacoplan is approved for C3G in the US and the EU, and the C3G page does show it, but folded away** in the "no regulator record" box, with a link to a ClinicalTrials.gov page instead of the label. The Approved tab counter says 0. Both regulator records exist, so this is a "confirm an approval the database has without a record" case.
3. **Dense deposit disease is right as it is.** Neither label names it, so "wider group" is the honest place for pegcetacoplan. Iptacopan is not on that page at all (the database has no link from iptacopan to DDD), and nothing in the hand lists can put it there: an entry only works for the disease written on it.

**Proposed hand-list entries (Kashish decides; none applied).** Two rows: Iptacopan for C3G in `approvals.json`, Pegcetacoplan for C3G in `confirmed.json`. Exact rows and what each does are in "Proposed entries" below. I tried both in memory, with no file changed: the C3G Approved tab went from 0 to 2, and the In trials tab from 8 to 7 (iptacopan moves out of trials). The DDD and C3 glomerulonephritis pages did not change at all.

**Two questions for Kashish.** (a) Should the two cards carry the "label covers only some people" line? Both labels are for adults (iptacopan) or ages 12 and up (pegcetacoplan); the EMA wording for pegcetacoplan C3G is for 12 to 17 only, and EMA adds "with a RAS inhibitor". The earlier adult-only rows (obinutuzumab C-294, atacicept C-295) did not carry the line, so I wrote these two without it. (b) On the DDD and C3 glomerulonephritis pages the pegcetacoplan card keeps the grey line "gives no regulator record for it", even though both regulators have a record for C3G. I tried a `confirmed.json` row for each of those two pages in memory and the line did not go away. That would be a code ticket, not a hand-list row.

---

## Method and sources

- **Moonlight.** The app's own code (`moonlight/api.py`, `/api/search` and `/api/clues`) was run in-process with FastAPI's `TestClient` (inside `with`, so the app's start-up opens the trials file) against live Open Targets. Firestore cache off, fresh cache folder. The trials file in the repo (`moonlight/trials.sqlite`, run date 2026-11-30, Open Targets release 26.09) supplies "Recruiting now"; it is inside the app's 14-day limit. Raw answers were saved to the scratch folder, not committed.
- **Which counts the page shows.** I followed `web/index.html` (`draw()`): Approved tab = main + narrower box + wider box, without the red-warning box and the no-regulator box. In trials = the list + both folded boxes + the ClinicalTrials.gov-only box. None of the three pages has a narrower box, a red box or a ClinicalTrials.gov-only box.
- **FDA (DailyMed).** `dailymed.nlm.nih.gov/dailymed/services/v2`: `spls.json?drug_name=Fabhalta`, `?drug_name=Empaveli`, then each label's XML by set id. One request at a time, about 2 seconds apart. Four requests in all (two searches, two label files); none was refused. The Indications section (LOINC 34067-9) was read by a script and I read the extract by eye. I also searched each label's full text for "dense deposit", "DDD", "C3GN", "C3 glomerulonephritis" and "IC-MPGN".
- **EMA.** `medicines-output-medicines-report_en.xlsx`, downloaded once on 1 Dec 2026 (file stamp "01/12/2026 - 06:01"), human medicines only, 2,365 rows. I searched the "Therapeutic indication" text for "C3 glomerulopathy", "C3G", "dense deposit", "complement 3", "glomerulonephritis", "membranoproliferative" and "MPGN", and looked the two medicines up by name.
- **Not used:** openFDA, Drugs@FDA pages, any other source. I did not read any label for dosing, warnings or safety.

**Limits.** DailyMed cannot search label text by disease. For FDA I read only the two medicines you named. Other approved medicines for C3G or DDD could exist; I did not search for any beyond them. The EMA file search is complete for its indication text.

---

## Names: which pages exist

| What you called it | Open Targets name | Id | Page? |
|---|---|---|---|
| dense deposit disease | dense deposit disease | MONDO_0019736 | yes |
| C3 glomerulopathy / C3G | **complement 3 glomerulopathy** (alias "C3 glomerulopathy", "C3G") | MONDO_0018013 | yes, under the other name |
| C3 glomerulonephritis | C3 glomerulonephritis | MONDO_0013892 | yes (extra, looked at for context) |

Search notes: "dense deposit disease" finds it first. "C3 glomerulopathy" and "C3G" find complement 3 glomerulopathy first. "DDD" does **not** find it as a match (the top hits are Dowling-Degos disease); dense deposit disease only appears in "did you mean". "membranoproliferative glomerulonephritis" finds the parent page first, then both C3 pages.

---

## Per-page detail (live run)

"First approved" is the year the active ingredient was first approved anywhere, not the year for this disease. Boxed cards carry no year by design.

### 1. dense deposit disease
`MONDO_0019736`

**Approved tab:** 1 (main list 0, narrower box 0, wider box 1).

| Where | Card | First approved | Source link host | Warnings / grey lines |
|---|---|---|---|---|
| wider box | Pegcetacoplan (C3, 2 points, down) | no year | clinicaltrials.gov | label: Not listed as approved for this exact disease. Approved for complement 3 glomerulopathy, a wider group the database puts this disease in.; The database lists this as approved, but gives no regulator record for it. |

**In trials tab:** 4 medicines (2 in the list, 1 in the first folded box, 1 in the second folded box, 0 ClinicalTrials.gov-only).

| Where | Medicine | Phase | Source |
|---|---|---|---|
| list | Avacopan (C5AR1, 7 points, down) | Phase 2 | NCT03301467 |
| list | Eculizumab (C5, 4 points, down) | Phase 1 | NCT01221181 |
| first folded box | Sulodexide | Phase 1 | NCT00583427 |
| second folded box | CDX-1135 | Phase 1 | NCT01791686 |

**Recruiting now** (trials file checked 2026-11-30): all countries 0; by invitation 0. The file links 4 studies to this disease (the four above); none is recruiting.

**New clues:** 8 in the tab. Top five: Ravulizumab, Zilucoplan, Pozelimab, Vilobelimab, Crovalimab (all C5, 4 points, down). Left out: 16 not approved, 0 unclear link.

### 2. complement 3 glomerulopathy (C3 glomerulopathy, C3G)
`MONDO_0018013`

**Approved tab:** **0** (main list 0, narrower box 0, wider box 0). One card sits in the folded no-regulator box, which is not counted. The page shows its "The database lists no approved medicine under this exact name" message.

| Where | Card | First approved | Source link host | Warnings / grey lines |
|---|---|---|---|---|
| no-regulator box | Pegcetacoplan (C3, 65 points, down) | 2021 (US) | clinicaltrials.gov | The database lists this as approved, but gives no regulator record for it. |

**In trials tab:** 8 medicines (3 in the list, 2 in the first folded box, 3 in the second folded box, 0 ClinicalTrials.gov-only).

| Where | Medicine | Phase | Source |
|---|---|---|---|
| list | **Iptacopan** (also Iptacopan Hydrochloride; CFB, 55 points, down) | **Phase 3** | NCT03955445 |
| list | Danicopan (CFD, 10 points, down) | Phase 2 | NCT03124368 |
| list | Aliskiren (REN, 9 points, down) | Phase 2 | NCT04183101 |
| first folded box | Telitacicept | Phase 2 | NCT07522099 |
| first folded box | Daratumumab | Phase 2 | NCT03095118 |
| second folded box | Ruxoprubart | Phase 1/2 | NCT05647811 |
| second folded box | Vensobafusp Alfa | Phase 2 | NCT05517980 |
| second folded box | Zaltenibart | Phase 2 | NCT06209736 |

**Recruiting now** (trials file checked 2026-11-30): all countries **6** (+0 by invitation); India: **1** recruiting; United States: **2** recruiting. Countries with at least one recruiting trial: Argentina, Austria, Belgium, Brazil, Canada, China, Czechia, France, Germany, Greece, India, Israel, Italy, Japan, Latvia, Lithuania, Netherlands, Portugal, Serbia, Spain, Sweden, Switzerland, Turkey, United Kingdom, United States (25).

| Trial | Title (as the register has it) | Phase | Countries |
|---|---|---|---|
| NCT04817618 | Study of Efficacy and Safety of Iptacopan in Patients With C3 Glomerulopathy | 3 | 19 |
| NCT03955445 | Long-term Efficacy, Safety and Tolerability of Iptacopan in C3G or IC-MPGN | 3 | 17 |
| NCT07483827 | ... CPV-104 in Healthy People and Patients With C3-Glomerulopathy | 1 | 12 |
| NCT07522099 | Chinese Adults With Kidney Disease (Telitacicept) | 2 | 1 |
| NCT05517980 | ... KP104 to Treat Glomerulonephritis (Vensobafusp Alfa) | 2 | 1 |
| NCT04183101 | Aliskiren, Compared to Enalapril, in C3 Glomerulopathy | 2 | 1 |

**New clues:** 3 in the tab: Avacopan (C5AR1, 9 points, down), Collagenase Clostridium Histolyticum and Ocriplasmin (COL4A4/COL4A1/COL4A3, 9 points, direction unknown). Left out: 11 not approved, 0 unclear link.

### 3. C3 glomerulonephritis (extra, for context)
`MONDO_0013892`

**Approved tab:** 1 (wider box: Pegcetacoplan, C3, 46 points, down; same two grey lines as on the DDD page). **In trials:** 2 (avacopan in the list, Phase 2; eculizumab in the first folded box, Phase 1). **Recruiting now:** 0. New clues: 74 (top: Collagenase Clostridium Histolyticum, Ocriplasmin, then NSAIDs on PTGS2). Left out: 52 not approved.

---

## Where each label's medicine appears today

| Medicine | C3G page | DDD page | C3 glomerulonephritis page |
|---|---|---|---|
| **Iptacopan** (Fabhalta; FDA and EMA both name C3G) | **In trials list, #1, Phase 3.** Not in the Approved tab. Two of its Phase 3 studies are in the recruiting 6 | **Not on the page** (no link from iptacopan to DDD in the database) | Not on the page |
| **Pegcetacoplan** (Empaveli / Aspaveli; FDA and EMA both name C3G) | Approved tab, **folded no-regulator box** (tab counter 0), source link ClinicalTrials.gov | Approved tab, wider-group box ("approved for complement 3 glomerulopathy, a wider group"), same no-record grey line | Approved tab, wider-group box, same |

Both medicines are also approved for PNH, a different disease. Neither is a clue for these pages; they are "already approved" ones. EMA also lists pegcetacoplan as Syfovre (eye disease, geographic atrophy): status "Refused", the application was withdrawn on 4 Oct 2024 before any approval. No regulator record I read shows either medicine withdrawn from sale for C3G, and the card has no withdrawal line today.

---

## Proposed entries

Each row is written the way the file already allows. The id is the next free one (the highest `C-` id on main is C-305, in `corrections.json`). Kashish decides each one and reads the label first.

**1. `moonlight/approvals.json`: Iptacopan, C3G** (missing approval; same shape as C-294 and C-295)

```json
{"id": "C-306", "medicine_id": "CHEMBL4594448", "name": "Iptacopan", "disease_id": "MONDO_0018013", "date": "2026-12-01", "label": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a76b5845-6e21-4d3b-ad07-cd8df1b60bee"}
```

Label to read: Fabhalta, section 1.3 (set id `a76b5845-6e21-4d3b-ad07-cd8df1b60bee`, version 6, effective 16 Jul 2026). EMA: https://www.ema.europa.eu/en/medicines/human/EPAR/fabhalta (EMEA/H/C/005764). Effect in memory: Approved tab 0 to 2, iptacopan in the main list with year 2023 (US) and the grey line "This approval is missing from the database. We added it from the official label." In trials 8 to 7 (iptacopan leaves the list).

**2. `moonlight/confirmed.json`: Pegcetacoplan, C3G** (the database has the approval, with no record; same shape as C-296)

```json
{"id": "C-307", "medicine_id": "CHEMBL4298211", "disease_id": "MONDO_0018013", "date": "2026-12-01", "label": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c23d89e9-b00b-4520-e053-2995a90a95af"}
```

Label to read: Empaveli, section 1.2 (set id `c23d89e9-b00b-4520-e053-2995a90a95af`, version 14, effective 21 Aug 2026). EMA: https://www.ema.europa.eu/en/medicines/human/EPAR/aspaveli (EMEA/H/C/005553). Effect in memory (run together with row 1, not on its own): the card leaves the no-regulator box and appears in the main Approved list with no grey line. The Approved counter was 2 with both rows.

**Not proposed.**
- Anything for dense deposit disease. Neither label names it, so the wider-group box is the right place under Kashish's rule.
- A confirmed row for pegcetacoplan on the DDD or C3 glomerulonephritis page. I tried both in memory; the grey line stayed.
- A "limited" flag on either row (see the question in the summary).

---

## Things I noticed that are not hand-list rows

- **The pegcetacoplan link on all three pages is a ClinicalTrials.gov study (NCT04729062), not the label.** That is why the page says "no regulator record" although FDA and EMA both have one. The same pattern (page chooses a trial link over a regulator link) was seen for difelikefalin, furosemide and tafamidis in the kidney audit.
- **"DDD" as a search word finds Dowling-Degos disease first.** Dense deposit disease is only offered under "did you mean".
- **Hand lists:** nothing in `approvals.json`, `confirmed.json`, `corrections.json`, `limits.json`, `withdrawals.json`, `left_out.json`, `wider_labels.json` or `source_overrides.json` names any of the three diseases or either medicine.

## Not verified

- FDA completeness. I read two labels. I could not search DailyMed by disease; another medicine approved for C3G or DDD could exist.
- Whether the card year for iptacopan (2023, US) matches a regulator record; it comes from the app's approval-year table and is the year of the ingredient's first approval, not the C3G approval.
- The in-memory "what if" runs changed no file. They show what the code does with the two rows, not what a final file will do. I did not re-print the Recruiting numbers in those runs; they are read from the trials file by disease id, not from the hand lists (read from the code, not run).
- Anything in the browser. I ran the app's API, not the page's JavaScript. Tab counts follow `web/index.html` by reading it.
- The `pytest` suite was not run; no code changed.
- India and United States numbers use the trials file in the repo (checked 2026-11-30). I did not refresh it or ask ClinicalTrials.gov.
- Open Targets is a live service: a re-run on another day may differ.
- I made no medical judgement. I did not read either label for dosing, warnings or safety.
- The scripts that did the runs are in the session scratch folder, not in the repository.

---

## Appendix: commands run

```
git checkout -b ticket-3-63-c3g-audit             # from main at 2965b01
pip install -q "fastapi>=0.110" httpx             # the sandbox lacked them; requirements.txt already lists both
# search names, then build each page with the app's own code (MOONLIGHT_FIRESTORE_CACHE=0, fresh MOONLIGHT_CACHE_DIR):
python -I search.py "dense deposit disease" "C3 glomerulopathy" "C3G" "DDD" "membranoproliferative glomerulonephritis"
python -I run.py MONDO_0019736 MONDO_0018013 MONDO_0013892     # with TestClient(api.app): /api/clues -> HTTP 200 each
curl .../dailymed/services/v2/spls.json?drug_name=Fabhalta      # then ?drug_name=Empaveli
curl .../dailymed/services/v2/spls/a76b5845-6e21-4d3b-ad07-cd8df1b60bee.xml   # Fabhalta
curl .../dailymed/services/v2/spls/c23d89e9-b00b-4520-e053-2995a90a95af.xml   # Empaveli
curl https://www.ema.europa.eu/en/documents/report/medicines-output-medicines-report_en.xlsx   # once
python -I whatif.py                                # unittest.mock.patch on engine._read_approvals and engine._read_confirmed, in memory only
```

One slip on the way: my first run used the test client without its start-up, so the trials file was not open and "recruiting" came back empty. I re-ran inside `with TestClient(...)` and used only that run. No regulator site refused a request.
