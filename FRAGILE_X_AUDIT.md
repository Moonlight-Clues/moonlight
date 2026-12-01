# FRAGILE X AUDIT: what a fragile X family or clinician will see on Moonlight (ticket 3.57, study only)

Run on 1 Dec 2026, from `main` at `b2ae2e3`, branch `ticket-3-57-fragile-x-audit`. No code or data file was changed. This file is the only change.

For learning and research exploration, not medical advice. Never start, stop or change any medicine without a doctor. This audit says what the page shows and what the regulator records say. It does not say which treatment is better, and it says nothing about what anyone should take.

## One-page summary

**The short version.** Nothing is approved for fragile X syndrome by name, in either regulator's records I could read. The page agrees with that: its main Approved list is empty. The page's real gap is not a missing approval. It is the **"Recruiting now" panel, which shows 3 trials when ClinicalTrials.gov, checked live today, lists 12 interventional trials recruiting or enrolling by invitation that name fragile X syndrome.**

| Question | Answer |
|---|---|
| Page | fragile X syndrome, `MONDO_0010383` (Open Targets data version 26.09) |
| Approved tab | **1 card** (0 main list, 0 narrower box, 1 wider box). The card is asfotase alfa, in the folded "wider group" box. It is approved for a bone disease, not for fragile X |
| Approved by name for fragile X? | **No.** EMA file: 0 hits. FDA (DailyMed): 0 of the 78 labels I read mention fragile X anywhere |
| Missing approvals (regulator names fragile X, page lacks it) | **0** |
| Approved card with no regulator record | **1**: asfotase alfa (grey line "no regulator record"). The regulators have real records for it, but for hypophosphatasia |
| In trials tab | **28 cards** (4 in the list, 15 in the first folded box, 9 in the second, 0 ClinicalTrials.gov-only). No "N trials" count line is shown (see below) |
| Recruiting now (the page's panel) | **3 trials, 4 countries**: Canada 1, Israel 1, Spain 1, United States 1. By invitation: 0. India: 0 (not in the country list) |
| Top five new clues | Oxybate (GABBR2/GABBR1, 38 points, up), then four medicines on PDE4D (36 points, down): apremilast, dipyridamole, amlexanox, crisaborole |
| New clues in all | 14 (0 in the opposite-way box). 37 medicines left out as "not approved anywhere" (counted only) |

**Worst gap.** The Recruiting panel. Live ClinicalTrials.gov has 12 interventional studies (10 recruiting, 2 by invitation) that list fragile X syndrome. Moonlight shows 3 of them and none by invitation. Seven of the missing 9 are not in `trials.sqlite` at all; two are in it but linked to other diseases. By country, the live register has: United States 5 recruiting (+2 by invitation), Canada 2, Spain 2, France 1, Israel 1. Moonlight shows Canada 1, Israel 1, Spain 1, United States 1 and no France. This is how the file is built, not a bug: it keeps only studies that Open Targets links to the disease (`scripts/build_trials.py`). A family reading "3 trials" would read it as "all of them".

**Second gap, smaller.** One of the 3 shown (NCT00768820, Israel) is titled "Velocardiofacial Syndrome". The register does list fragile X as one of its three conditions (checked live), so the link is real, but the title does not say so.

**What to say honestly.**
- "No medicine is approved for fragile X syndrome by name in the FDA or EMA records I could read. The Approved tab's one card is a bone-disease medicine that a database puts under the wider group 'hereditary disease'."
- "The Recruiting panel is a floor, not a full list. Our trials file follows the links Open Targets has. The register itself has more."
- "Everything under New clues and In trials is a connection worth reading about, not a treatment."

**Search traps.** "fragile X" (without "syndrome") returns no matches, only "did you mean" suggestions (fragile X syndrome, FXTAS, premature ovarian failure 1). "fragile x syndrom" (typo) the same. "FXS", "Martin-Bell syndrome", "FRAXA" and "fragile X syndrome" work. "FXPOI" returns nothing. "FMR1" returns a mixed list (fragile X syndrome is second, after "premature ovarian failure 1"; it also lists unrelated entries such as "male homosexuality" and "Dyscalculia").

---

## Method and sources

- **Moonlight.** The app's own code (`moonlight/api.py`, `/api/clues` and `/api/search`) was run in-process with FastAPI's `TestClient`, started as a context manager so the app's startup step ran and `trials.sqlite` was opened (without it the "recruiting" block comes back empty). Live Open Targets (`meta.dataVersion` 26.09). Firestore cache off (`MOONLIGHT_FIRESTORE_CACHE=0`), fresh `MOONLIGHT_CACHE_DIR`, so nothing was served from an old copy. Raw answers were saved to a scratch folder, not committed. The trials file in the repo (`moonlight/trials.sqlite`, checked 2026-11-30) supplies "Recruiting now"; it is inside the app's 14-day limit.
- **Which counts the page shows.** I followed `web/index.html` (`draw()`): Approved tab = main + narrower box + wider box, without the red-warning box and the no-regulator box; In trials = list + both folded boxes + ClinicalTrials.gov-only box; the top five clues are the first five of the New clues list.
- **EMA.** `medicines-output-medicines-report_en.xlsx`, downloaded once on 1 Dec 2026 (file stamp "01/12/2026 - 06:01"): 2,765 rows, of which 2,365 are human medicines. I searched "Therapeutic indication" and "Therapeutic area (MeSH)" for "fragile", "FMR1", "Martin-Bell" and "FXS". Then I scanned the indication text for related terms (Rett, intellectual disability, autism, neurodevelopmental, X-linked) to see what sits next door.
- **FDA (DailyMed).** DailyMed cannot search label text by disease (the kidney audit showed this). So I named candidates and read each one's labels through `dailymed.nlm.nih.gov/dailymed/services/v2`, one request at a time, 1.5 seconds apart. Candidates: every medicine on the page's Approved and In trials tabs and the top clues, plus medicines that come up in fragile X care discussions (guanfacine, methylphenidate, risperidone, folic acid) and the one US-approved medicine for the neighbouring condition Rett syndrome (trofinetide). 37 names, up to 3 labels each, 78 labels in all. For each label I searched the whole text for "fragile" and read the Indications section. DailyMed's own database date was 30 Nov 2026. Neither regulator refused a request.
- **ClinicalTrials.gov cross-check.** Two read-only requests to the v2 API (the trials register is one of Moonlight's two named sources): the list of recruiting and by-invitation studies whose conditions include "fragile X syndrome", and each one's study type. One more request fetched the conditions of NCT00768820. No key, no refusal.
- **Not used:** openFDA, Drugs@FDA pages, any other source.

**Limits.** The FDA "none found" is a floor, not proof. A medicine I did not think to name could have a label I did not read. For medicines with many labels (metformin 567, folic acid 427, sertraline 246, baclofen 218) I read only the first 3. Indications text was pulled by a script and I read the extracts by eye.

---

## Names: which pages exist

| What you called it | Open Targets name | Id | Page? |
|---|---|---|---|
| fragile X syndrome | fragile X syndrome (aliases FRAXA syndrome, FXS, FraX syndrome, Fragile X syndrome X-linked dominant, Martin-Bell syndrome, fragile X intellectual disability syndrome, marker X syndrome) | MONDO_0010383 | yes |
| FXTAS | fragile X-associated tremor/ataxia syndrome | MONDO_0010382 | yes |
| fragile X premature ovarian insufficiency | **premature ovarian failure 1** (alias "fragile x-associated primary ovarian insufficiency") | MONDO_0010706 | yes, under the other name |

No page of its own for "FXPOI". The two neighbours are only summarised at the end; the audit is of the fragile X syndrome page.

---

## Per-page detail (live run): fragile X syndrome

`MONDO_0010383`

**Approved tab** (tab number = main + narrower + wider boxes; the red box and the no-regulator box are not counted)

| Where | Card | First approved | Source link host | Warnings / grey lines |
|---|---|---|---|---|
| wider box | Asfotase alfa | no year (by design: boxes carry no year) | ttd.idrblab.cn | label: "Not listed as approved for this exact disease. Approved for hereditary disease, a wider group the database puts this disease in." Grey line: "The database lists this as approved, but gives no regulator record for it." |

The wider box is open by default, because it is all the Approved tab holds. Main list: empty. Narrower box: none. Red box: none. No-regulator box: none (the box only collects cards from the main list; this card is in the wider box, so it carries the grey line in place).

**In trials tab:** 28 medicines (4 in the list, 15 in the first folded box, 9 in the second, 0 ClinicalTrials.gov-only). There is **no "N trials" count line and no register-only box**: both need the page's disease to be stored in `moonlight/disease_search.sqlite`, and that file holds only 4 diseases (breast cancer and three others) and not this one.

| Where | Medicines (stage shown) |
|---|---|
| List (4) | Baclofen (Phase 3), Roflumilast (Phase 2), Cannabidiol (Phase 3), Metformin (Phase 2/3) |
| First folded box (15) | Gaboxadol, Memantine, Sulindac, Ergoloid, Oxitriptan, Lovastatin, Minocycline, Acamprosate, Trofinetide, Ganaxolone, Sertraline, Donepezil, Aripiprazole, Oxytocin, Lithium (all Phase 2) |
| Second folded box (9) | SRX246 (Phase 2), Zatolmilast (Phase 3), AZD7325 (Phase 1), Mavoglurant (Phase 2/3), Basimglurant (Phase 2), Arbaclofen (Phase 3), STX107 (Phase 2), CX516 (Phase 2), Arbaclofen placarbil (Phase 3) |

Two things to know about the cards, as the page states them, with no medical judgement from me: the Zatolmilast card shows "Phase 3" but its lead study (NCT05358886) is "Finished 2025"; its open-label extension is listed as "Running, not recruiting". Trofinetide is a card here, but the regulators approve it for Rett syndrome only (see below).

**Recruiting now** (trials file checked 2026-11-30): all countries **3** (0 by invitation); India: not in the country list (0); United States: 1 recruiting.

| Country | Recruiting | By invitation |
|---|---|---|
| Canada | 1 | 0 |
| Israel | 1 | 0 |
| Spain | 1 | 0 |
| United States | 1 | 0 |

The three studies: NCT07209462 (MRM-3379, "BLOOM", Phase 2, Spain and United States, started 2025); NCT06261502 (cannabidiol oral solution and placebo, Canada, Phase 2, started 2025); NCT00768820 (psychiatric and cognitive phenotypes in velocardiofacial syndrome, Israel, Phase 4, started 2001; conditions listed on the register: velocardiofacial syndrome, Williams syndrome, fragile X syndrome). The page opens the US list by default (1 row, so it starts open).

For the file as a whole: 65 studies are linked to this disease: 45 completed, 5 terminated, 3 recruiting, 3 active not recruiting, 3 withdrawn, 3 not yet recruiting, 2 suspended, 1 unknown.

**New clues:** 14 in the tab (14 above the opposite-way box, 0 inside it). Hand-left-out line: none. Left out as "not approved anywhere": 37 (counted only; none named).

| # | Medicine | Protein (points, direction) | Opposite-way note on card? |
|---|---|---|---|
| 1 | Oxybate | GABBR2 (38, up), GABBR1 (38, up) | no |
| 2 | Apremilast | PDE4D (36, down) | no |
| 3 | Dipyridamole | PDE4D (36, down) | no |
| 4 | Amlexanox | PDE4D (36, down) | no |
| 5 | Crisaborole | PDE4D (36, down) | no |

Ranks 6 to 14: drotaverine, dyphylline, ensifentrine, flavoxate, ibudilast, pentoxifylline, theophylline anhydrous (all PDE4D, 36, down), dronabinol and nabilone (CNR1, 33, up). Every card ends with the "Nobody knows from our information if the disease needs these proteins turned up or down" line, as the page does for every clue.

**Where the points come from (live Open Targets check).** FMR1 itself scores 80, then FMR1-AS1 39, GABBR2 38, GABBR1 38, PDE4D 36. 1,429 targets are linked in all. No medicine acts on FMR1 or FMR1-AS1 in the data Moonlight reads, so the clues begin at the third target.

### The two neighbouring pages (summary only)

| Page | Id | Approved tab | In trials | Recruiting | New clues (top) |
|---|---|---|---|---|---|
| fragile X-associated tremor/ataxia syndrome | MONDO_0010382 | 0 | 2 (1 list: brexanolone; 1 in the first box) | 0 | 92 (topiramate, cenobamate, primidone, sevoflurane, desflurane; GABRA1/GABRB3, 9 points) |
| premature ovarian failure 1 | MONDO_0010706 | 0 | 0 | 0 | 109 (menotropins, follitropin and relatives; FSHR 7 points) |

The EMA file has no record naming either condition. I did not read DailyMed labels for these two pages.

---

## What a fragile X clinician would expect and not find

**Regulator records that name fragile X syndrome for a medicine that is not an Approved card: none found.**

- **EMA.** Searching "Therapeutic indication" and "Therapeutic area (MeSH)" for fragile / FMR1 / Martin-Bell / FXS: **0 of 2,765 rows**. Neighbouring records, for context only: Daybu (trofinetide, EMA, Authorised): "neurobehavioural symptoms of Rett syndrome". Slenyto (melatonin, Authorised): insomnia in children with autism spectrum disorder "and / or neurogenetic disorders with aberrant diurnal melatonin secretion and /or nocturnal awakenings"; fragile X is not named, so I do not count it.
- **FDA.** 78 current DailyMed labels, 37 names (listed in the appendix). **0 labels contain the word "fragile" anywhere**, in Indications or elsewhere. Neighbouring records for context: Daybue (trofinetide, setid `67e6f2d9-21f6-466f-9def-826c6a4b8257`, Sep 2026): Rett syndrome. Epidiolex (setid `8bf27097-4870-43fb-94f0-f3d0871d1eec`, Jun 2026): seizures in LGS, Dravet syndrome and TSC. Ztalmy (setid `d91612c4-b03a-4be4-a1ee-6a13e3b83d4e`, Sep 2026): seizures in CDKL5 deficiency disorder.
- **Names with no DailyMed label found:** amlexanox, nabilone, dyphylline (0 matches for the drug name), and zatolmilast, arbaclofen, gaboxadol (0 matches; none is an approved US medicine, as expected). Nabilone's page card links to a DailyMed label (setid `83c7ac15-ece9-47de-b83c-d575544fa449`), so a search under a brand name would likely find it; I did not try other names.

So there are **no rows for a hand-list fix** (`approvals.json`) from this audit.

### Trials the page's panel does not show (live ClinicalTrials.gov, 1 Dec 2026)

15 recruiting or by-invitation records list fragile X syndrome as a condition; 12 are interventional and 3 are observational. Moonlight's file holds only interventional studies, so the 3 observational ones are out by design and are listed here only for completeness. "In file" means the NCT is in `trials.sqlite`; "FXS-linked" means the file links it to `MONDO_0010383`.

| NCT | Status | Country | What it tests (the register's intervention words) | In file | FXS-linked | Shown on page |
|---|---|---|---|---|---|---|
| NCT07209462 | Recruiting | Spain, US | MRM-3379 | yes | yes | **yes** |
| NCT06261502 | Recruiting | Canada | CBD oral solution; placebo | yes | yes | **yes** |
| NCT00768820 | Recruiting | Israel | methylphenidate, fluoxetine, risperidone (the register's wording) | yes | yes | **yes** |
| NCT06081348 | Recruiting | Canada | Sertraline; placebo | yes | **no** | no |
| NCT05301361 | By invitation | US | Methylphenidate oral solution | yes | **no** | no |
| NCT07654114 | Recruiting | Spain | CTH120; placebo capsules | **no** | no | no |
| NCT06740162 | Recruiting | US | PACE program (physical activity) | no | no | no |
| NCT06868979 | Recruiting | France | Clinical, parental questionnaire and cognitive assessments | no | no | no |
| NCT05957549 | Recruiting | US | Speech discrimination | no | no | no |
| NCT06560242 | Recruiting | US | Speech discrimination | no | no | no |
| NCT06227780 | Recruiting | US | Alpha auditory entrainment; sham | no | no | no |
| NCT03836300 | By invitation | US | Parent-Infant Inter(X)action Intervention (PIXI) | no | no | no |

Observational, not in the file by design: NCT07434037 (France), NCT07493096 (US), NCT06147414 (France).

Live count of the 12 interventional studies by country (a study in two countries counts in each): United States 7 (5 recruiting, 2 by invitation), Canada 2, Spain 2, France 1, Israel 1. Page: United States 1, Canada 1, Spain 1, Israel 1, France 0.

Why: the file takes its NCT numbers from Open Targets' `clinical_report` dataset (26.09). A study the register lists for fragile X but that Open Targets did not link to the disease is not in the panel. Whether that is a rule to keep or a gap to close is Kashish's decision. This audit proposes no change.

---

## Anything on the Approved tab with no regulator record

| Page | Card | What the card shows | What the regulators say |
|---|---|---|---|
| fragile X syndrome | **Asfotase alfa** (wider box, "hereditary disease") | Link to TTD (ttd.idrblab.cn/data/drug/details/D05XSJ); grey line "no regulator record"; wider-group label | FDA Strensiq, setid `3387574f-5eaa-4501-a71d-4cbfbd563031` (label dated 16 Dec 2025): "perinatal/infantile- and juvenile-onset hypophosphatasia (HPP)". EMA Strensiq, EMEA/H/C/003794, Authorised: "paediatric-onset hypophosphatasia ... bone manifestations". Real, current records, but for hypophosphatasia, not fragile X |

So the grey line ("no regulator record") is true for the link the card opens, and the regulators do have records for the medicine. It is the only card on the Approved tab, so the tab's number reads "1" when nothing is approved for fragile X by name. The card follows the rules in `CLAUDE.md` (a medicine approved for a wider group the database lists this disease under goes in the wider-group box, with its label); the surprise comes from Open Targets putting this disease under "hereditary disease". Nothing on the Approved tab is a red-warning or no-regulator-box card.

---

## Other things that look odd on their face

- **Recruiting panel shows an unrelated-looking title.** NCT00768820 reads "Velocardiofacial Syndrome" (see summary).
- **No count line.** The In trials tab has 28 cards but no "N trials, M studies" line and no register-only box, because fragile X is not one of the 4 diseases stored in `disease_search.sqlite`.
- **Top five clues are one protein family.** Four of five sit on PDE4D (36 points, "down"); the fifth is Oxybate on GABBR2/GABBR1. Roflumilast, another PDE4D medicine, is in the In trials list, not in the clues, because it is in trials for this disease. No clue in the top five carries an opposite-way note, and the opposite-way box does not exist on this page.
- **GABBR medicines on both sides.** Baclofen (GABBR1/GABBR2, up) is in the In trials list; Oxybate (the same two proteins, up) is New clue #1. The page shows both with their own sources and says nothing about which is better, and I do not either.
- **Source links.** Several trial cards open a TTD page rather than a trial or a label (Gaboxadol, Trofinetide, Lithium, Mavoglurant, Basimglurant, Arbaclofen placarbil). That is by design for cards with no study link.
- **Years.** The Approved card carries no year (wider-box cards never do).
- **A trial-stage vs study mismatch.** Zatolmilast shows "Phase 3" on a card whose lead study is finished; its extension is still running. The card says what Open Targets says.
- **Search.** "fragile X" and common typos return no matches, only suggestions.

## Hand corrections already on these pages

None. No hand list (`approvals.json`, `corrections.json`, `limits.json`, `wider_labels.json`, `withdrawals.json`, `source_overrides.json`, `confirmed.json`, `left_out.json`, `diagnostic.json`, `discontinued.json`) names this disease, its two neighbours, or any exact medicine id on the fragile X syndrome page for this disease. (`left_out.json` has ergoloid for another disease, `MONDO_0100053`; it does not apply here, and ergoloid is on this page's first folded box.)

## Quick hand-list fixes (for Kashish; none applied)

**None.** No regulator record names fragile X syndrome, so there is nothing to add to `approvals.json`. Decisions only Kashish can make (not hand-list rows):

1. Whether the Recruiting panel should say it is a partial list, or whether to fill it from the live register. A code ticket, not a hand edit; I propose none.
2. Whether a wider-group card with the grey "no regulator record" line (asfotase alfa) should count in the Approved tab's number.

## Not verified

- FDA completeness. I named 37 candidates and read at most 3 labels each; I could not search DailyMed by disease. A medicine I did not name could have a label that names fragile X.
- National (non-central) EU approvals. The EMA file lists centrally authorised medicines only. I did not check national regulators or any other country's regulator.
- Whether each card's link opens a page that lists fragile X. I read only the asfotase alfa label and the neighbouring labels listed above.
- Anything in the browser. I ran the app's API, not the page's JavaScript. Tab counts follow `web/index.html`'s own rules by reading it, not by loading it.
- The trials file numbers use the repo's file (checked 2026-11-30). I did not refresh it. The ClinicalTrials.gov cross-check is live on 1 Dec 2026 and may differ on another day; I did not open each study to read its eligibility.
- Open Targets is a live service: a re-run on another day may differ (data version 26.09 here).
- The `pytest` suite was not run; no code changed.
- I did not read any label for dosing, warnings or safety, and I made no medical judgement.
- The scripts that did the runs are in the session scratch folder, not in the repository. Ask if you want them committed as a separate ticket.

---

## Appendix: commands run

```
git checkout -b ticket-3-57-fragile-x-audit main        # main = b2ae2e3
pip install -q "fastapi>=0.110" httpx                   # the sandbox lacked them; requirements.txt already lists both
# names, then the page, with the app's own code (MOONLIGHT_FIRESTORE_CACHE=0, fresh MOONLIGHT_CACHE_DIR):
python search.py <cache> "fragile X syndrome" "fragile X" "FXS" "FXTAS" "FMR1" "Martin-Bell syndrome" "FRAXA" ...
python run.py <cache> MONDO_0010383 MONDO_0010382 MONDO_0010706
          # each: with TestClient(api.app) as c: c.get("/api/clues", params={"disease_id": id}) -> HTTP 200
curl https://www.ema.europa.eu/en/documents/report/medicines-output-medicines-report_en.xlsx   # once
python dm.py <out> <names>   # DailyMed: spls.json?drug_name=<name>&pagesize=4, then spls/<setid>.xml, one at a time, 1.5 s apart
curl "https://clinicaltrials.gov/api/v2/studies?query.cond=%22fragile+X+syndrome%22&filter.overallStatus=RECRUITING|ENROLLING_BY_INVITATION&..."   # twice
curl "https://clinicaltrials.gov/api/v2/studies/NCT00768820?fields=..."                        # once
curl https://api.platform.opentargets.org/api/v4/graphql  # data version and the five top targets for MONDO_0010383
```

DailyMed names read (37): trofinetide, strensiq, baclofen, roflumilast, epidiolex, metformin, memantine, sulindac, lovastatin, minocycline, acamprosate, ganaxolone, sertraline, donepezil, aripiprazole, oxytocin, lithium, sodium oxybate, apremilast, dipyridamole, amlexanox, crisaborole, ensifentrine, pentoxifylline, theophylline, dronabinol, nabilone, flavoxate, dyphylline, ergoloid, guanfacine, methylphenidate, risperidone, zatolmilast, arbaclofen, gaboxadol, folic acid.

Regulator requests that did not return a record: no DailyMed label for the names amlexanox, nabilone, dyphylline, zatolmilast, arbaclofen and gaboxadol. No regulator site refused a request.
