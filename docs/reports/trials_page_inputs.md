# Trials page inputs: report only (ticket TRIALS0)

Nothing live changes: no page, .json, MCP answer or pinned test was touched, and the build fingerprint is the same as main. Counts only. No trial contact details are copied here (the trials file keeps none).

Read: the trials file of 2026-12-07 (the one named in moonlight/trials_pin.json, sha256 457f78f2...c77703), Open Targets release 26.12 (moonlight/ot_pin.json), and pages.sqlite and medicines.sqlite built from those two with scripts/build_pages.py and scripts/build_medicines.py, as the Dockerfile builds them. The files were downloaded from storage.googleapis.com by the repo's own fetch tools, checked against the pinned sha256, and kept outside git. No request went to ClinicalTrials.gov.

Words: "shown trials" are the ones the site can show today, overallStatus RECRUITING or ENROLLING_BY_INVITATION (moonlight/trials.py SHOWN_STATUSES). NOT_YET_RECRUITING stays out, as it does on the pages.

## 1. What we hold

### Trials in the file

| Status | Trials |
|---|---|
| RECRUITING | 27104 |
| ENROLLING_BY_INVITATION | 1480 |
| Both | 28584 |

The file holds 168814 interventional studies in all (counts row of its meta table). It also holds NOT_YET_RECRUITING (6153), ACTIVE_NOT_RECRUITING (7234), SUSPENDED (536) and finished or stopped studies; this report does not use them.

### By country

A trial that lists several countries is counted once in each, so the rows add up to more than the trial totals. Trials listing more than one country: 3062 recruiting, 97 by invitation. Trials listing no country: 0 recruiting, 5 by invitation. Countries named at least once: 159.

| Country | Recruiting | By invitation | Both |
|---|---|---|---|
| United States | 11127 | 628 | 11755 |
| China | 6565 | 245 | 6810 |
| France | 2386 | 52 | 2438 |
| Canada | 1890 | 89 | 1979 |
| Spain | 1736 | 86 | 1822 |
| Italy | 1524 | 73 | 1597 |
| United Kingdom | 1425 | 66 | 1491 |
| Germany | 1385 | 58 | 1443 |
| Australia | 1262 | 39 | 1301 |
| South Korea | 1146 | 49 | 1195 |
| Poland | 975 | 49 | 1024 |
| Netherlands | 919 | 44 | 963 |
| Taiwan | 879 | 57 | 936 |
| Belgium | 882 | 43 | 925 |
| Japan | 882 | 26 | 908 |
| Turkey (Türkiye) | 787 | 84 | 871 |
| Brazil | 763 | 48 | 811 |
| Denmark | 691 | 38 | 729 |
| Sweden | 566 | 40 | 606 |
| Israel | 560 | 22 | 582 |
| Egypt | 536 | 39 | 575 |
| Czechia | 507 | 35 | 542 |
| Switzerland | 512 | 10 | 522 |
| Argentina | 453 | 27 | 480 |
| Greece | 428 | 20 | 448 |
| Hungary | 390 | 28 | 418 |
| Austria | 399 | 16 | 415 |
| India | 366 | 9 | 375 |
| Mexico | 346 | 27 | 373 |
| Norway | 323 | 18 | 341 |
| Hong Kong | 320 | 14 | 334 |
| Portugal | 306 | 26 | 332 |
| Romania | 318 | 12 | 330 |
| Pakistan | 272 | 37 | 309 |
| Puerto Rico | 272 | 8 | 280 |
| Bulgaria | 250 | 23 | 273 |
| Singapore | 259 | 7 | 266 |
| New Zealand | 250 | 15 | 265 |
| Finland | 242 | 14 | 256 |
| Thailand | 223 | 21 | 244 |
| Chile | 218 | 23 | 241 |
| Ireland | 187 | 6 | 193 |
| Russia | 181 | 11 | 192 |
| Malaysia | 179 | 7 | 186 |
| South Africa | 173 | 11 | 184 |
| Slovakia | 161 | 12 | 173 |
| Colombia | 153 | 8 | 161 |
| Serbia | 145 | 13 | 158 |
| Georgia | 132 | 8 | 140 |
| Ukraine | 106 | 8 | 114 |
| Vietnam | 110 | 3 | 113 |
| Croatia | 104 | 7 | 111 |
| Lithuania | 87 | 8 | 95 |
| Saudi Arabia | 89 | 5 | 94 |
| Peru | 79 | 7 | 86 |
| Slovenia | 74 | 4 | 78 |
| Philippines | 55 | 7 | 62 |
| Estonia | 55 | 2 | 57 |
| Indonesia | 50 | 7 | 57 |
| Bangladesh | 43 | 5 | 48 |
| Latvia | 43 | 3 | 46 |
| Moldova | 43 | 2 | 45 |
| Uganda | 43 | 2 | 45 |
| Kenya | 42 | 0 | 42 |
| United Arab Emirates | 32 | 2 | 34 |
| Nigeria | 32 | 0 | 32 |
| Jordan | 26 | 5 | 31 |
| Iran | 16 | 7 | 23 |
| Tunisia | 21 | 2 | 23 |
| Lebanon | 20 | 2 | 22 |
| Iraq | 19 | 2 | 21 |
| Panama | 19 | 2 | 21 |
| Ghana | 18 | 1 | 19 |
| Tanzania | 18 | 1 | 19 |
| Zambia | 18 | 0 | 18 |
| Kazakhstan | 16 | 1 | 17 |
| Guatemala | 16 | 0 | 16 |
| Oman | 14 | 2 | 16 |
| Belarus | 13 | 2 | 15 |
| Bosnia and Herzegovina | 14 | 0 | 14 |
| Ethiopia | 12 | 2 | 14 |
| Armenia | 12 | 1 | 13 |
| Cyprus | 11 | 2 | 13 |
| Nepal | 13 | 0 | 13 |
| Zimbabwe | 12 | 0 | 12 |
| Malawi | 11 | 0 | 11 |
| Qatar | 10 | 1 | 11 |
| Iceland | 7 | 3 | 10 |
| Mozambique | 10 | 0 | 10 |
| Sri Lanka | 9 | 1 | 10 |
| Dominican Republic | 9 | 0 | 9 |
| North Macedonia | 7 | 2 | 9 |
| Uruguay | 9 | 0 | 9 |
| Burkina Faso | 8 | 0 | 8 |
| Costa Rica | 7 | 1 | 8 |
| Honduras | 8 | 0 | 8 |
| Reunion | 8 | 0 | 8 |
| Uzbekistan | 6 | 2 | 8 |
| Côte d’Ivoire | 7 | 0 | 7 |
| Syria | 7 | 0 | 7 |
| Botswana | 5 | 1 | 6 |
| Guadeloupe | 6 | 0 | 6 |
| Kosovo | 1 | 5 | 6 |
| Laos | 6 | 0 | 6 |
| Luxembourg | 6 | 0 | 6 |
| Democratic Republic of the Congo | 5 | 0 | 5 |
| Ecuador | 4 | 1 | 5 |
| Gabon | 5 | 0 | 5 |
| Kuwait | 5 | 0 | 5 |
| Martinique | 5 | 0 | 5 |
| Morocco | 5 | 0 | 5 |
| Rwanda | 5 | 0 | 5 |
| The Gambia | 5 | 0 | 5 |
| Yemen | 4 | 1 | 5 |
| Benin | 4 | 0 | 4 |
| El Salvador | 4 | 0 | 4 |
| Mali | 4 | 0 | 4 |
| Cameroon | 3 | 0 | 3 |
| French Guiana | 3 | 0 | 3 |
| Guinea-Bissau | 2 | 1 | 3 |
| Haiti | 3 | 0 | 3 |
| Macau | 3 | 0 | 3 |
| Mauritius | 3 | 0 | 3 |
| Monaco | 3 | 0 | 3 |
| Paraguay | 3 | 0 | 3 |
| Albania | 2 | 0 | 2 |
| Algeria | 2 | 0 | 2 |
| Azerbaijan | 2 | 0 | 2 |
| Cambodia | 2 | 0 | 2 |
| Faroe Islands | 2 | 0 | 2 |
| Fiji | 2 | 0 | 2 |
| Greenland | 2 | 0 | 2 |
| Guam | 2 | 0 | 2 |
| Jamaica | 2 | 0 | 2 |
| Jersey | 1 | 1 | 2 |
| Kyrgyzstan | 2 | 0 | 2 |
| Liberia | 2 | 0 | 2 |
| Madagascar | 2 | 0 | 2 |
| Mongolia | 2 | 0 | 2 |
| Montenegro | 2 | 0 | 2 |
| Niger | 2 | 0 | 2 |
| Palestinian Territories | 2 | 0 | 2 |
| Papua New Guinea | 2 | 0 | 2 |
| Senegal | 2 | 0 | 2 |
| Sierra Leone | 2 | 0 | 2 |
| Afghanistan | 1 | 0 | 1 |
| Angola | 1 | 0 | 1 |
| Bolivia | 1 | 0 | 1 |
| Burma | 1 | 0 | 1 |
| Central African Republic | 1 | 0 | 1 |
| Comoros | 1 | 0 | 1 |
| Eswatini | 1 | 0 | 1 |
| Guinea | 1 | 0 | 1 |
| Mayotte | 1 | 0 | 1 |
| Niue | 1 | 0 | 1 |
| Tajikistan | 1 | 0 | 1 |
| The Bahamas | 1 | 0 | 1 |
| Timor-Leste | 1 | 0 | 1 |
| Venezuela | 0 | 1 | 1 |

### Top 30 diseases by recruiting trials

Trials are linked to a disease by the file's study_diseases table (exact disease id; narrower diseases are not added). Ties go to the lower disease id. All 30 have a listed page.

| # | Disease | Id | Recruiting | By invitation |
|---|---|---|---|---|
| 1 | breast cancer | MONDO_0007254 | 1165 | 21 |
| 2 | non-small cell lung carcinoma | MONDO_0005233 | 724 | 7 |
| 3 | prostate cancer | MONDO_0008315 | 703 | 24 |
| 4 | Pain | HP_0012531 | 652 | 72 |
| 5 | colorectal cancer | MONDO_0005575 | 603 | 21 |
| 6 | acute myeloid leukemia | MONDO_0018874 | 454 | 12 |
| 7 | cancer | MONDO_0004992 | 447 | 26 |
| 8 | Multiple myeloma | HP_0006775 | 387 | 4 |
| 9 | hepatocellular carcinoma | MONDO_0007256 | 375 | 5 |
| 10 | ovarian cancer | MONDO_0008170 | 375 | 5 |
| 11 | heart failure | MONDO_0005252 | 335 | 24 |
| 12 | anxiety | MONDO_0011918 | 313 | 30 |
| 13 | gastric cancer | MONDO_0001056 | 309 | 7 |
| 14 | lung cancer | MONDO_0008903 | 272 | 3 |
| 15 | head and neck squamous cell carcinoma | MONDO_0010150 | 267 | 3 |
| 16 | major depressive disorder | MONDO_0002009 | 247 | 9 |
| 17 | Alzheimer disease | MONDO_0004975 | 245 | 19 |
| 18 | Parkinson disease | MONDO_0005180 | 244 | 25 |
| 19 | melanoma | MONDO_0005105 | 226 | 1 |
| 20 | cervical cancer | MONDO_0002974 | 225 | 8 |
| 21 | glioblastoma | MONDO_0018177 | 221 | 4 |
| 22 | ischemic stroke | MONDO_1060198 | 213 | 4 |
| 23 | multiple sclerosis | MONDO_0005301 | 205 | 22 |
| 24 | endometrial cancer | MONDO_0011962 | 200 | 2 |
| 25 | triple-negative breast carcinoma | MONDO_0005494 | 196 | 5 |
| 26 | Chronic pain | HP_0012532 | 193 | 16 |
| 27 | rectal cancer | MONDO_0006519 | 193 | 3 |
| 28 | small cell lung carcinoma | MONDO_0008433 | 189 | 3 |
| 29 | head and neck cancer | MONDO_0005627 | 183 | 3 |
| 30 | autism spectrum disorder | MONDO_0005258 | 182 | 19 |

### Top 30 medicines by recruiting trials

A trial counts for a medicine when a clinical report in Open Targets' copy names that trial's NCT number under an indication of the medicine or one of its forms (medicines.sqlite's form table folds forms into the medicine), and the trial is a shown trial. The medicine pages do not store a full trial list, so this is the one link the data gives. Trials that name a medicine only in their intervention list, with no Open Targets report, are not counted. Ties go to the lower id. All 30 are listed medicines.

| # | Medicine | Id | Recruiting | By invitation |
|---|---|---|---|---|
| 1 | Pembrolizumab | CHEMBL3137343 | 246 | 1 |
| 2 | Paclitaxel | CHEMBL428647 | 193 | 1 |
| 3 | Venetoclax | CHEMBL3137309 | 184 | 3 |
| 4 | Oxaliplatin | CHEMBL414804 | 162 | 1 |
| 5 | Tislelizumab | CHEMBL4297840 | 159 | 2 |
| 6 | Fluorouracil | CHEMBL185 | 140 | 1 |
| 7 | Bevacizumab | CHEMBL1201583 | 135 | 3 |
| 8 | Irinotecan | CHEMBL481 | 130 | 1 |
| 9 | Toripalimab | CHEMBL4297843 | 127 | 1 |
| 10 | Nivolumab | CHEMBL2108738 | 126 | 4 |
| 11 | Sintilimab | CHEMBL4297829 | 126 | 1 |
| 12 | Cisplatin | CHEMBL11359 | 118 | 2 |
| 13 | Carboplatin | CHEMBL1351 | 111 | 1 |
| 14 | Capecitabine | CHEMBL1773 | 108 | 2 |
| 15 | Adebrelimab | CHEMBL4297828 | 100 | 3 |
| 16 | Leucovorin | CHEMBL1679 | 99 | 1 |
| 17 | Docetaxel | CHEMBL92 | 93 | 2 |
| 18 | Lenvatinib | CHEMBL1289601 | 89 | 4 |
| 19 | Cyclophosphamide | CHEMBL88 | 84 | 1 |
| 20 | Gemcitabine | CHEMBL888 | 83 | 1 |
| 21 | Durvalumab | CHEMBL3301587 | 82 | 1 |
| 22 | Dexamethasone | CHEMBL384467 | 80 | 8 |
| 23 | Camrelizumab | CHEMBL4297715 | 80 | 2 |
| 24 | Ivonescimab | CHEMBL6068451 | 80 | 2 |
| 25 | Rituximab | CHEMBL1201576 | 77 | 2 |
| 26 | Ipilimumab | CHEMBL1789844 | 76 | 0 |
| 27 | Azacitidine | CHEMBL1489 | 75 | 5 |
| 28 | Cadonilimab | CHEMBL4594456 | 72 | 2 |
| 29 | Tucidinostat | CHEMBL3621988 | 66 | 1 |
| 30 | Cytarabine | CHEMBL803 | 66 | 3 |

### Trials that link to a listed page

Listed means level = listed in pages.sqlite (3108 diseases) or listed = 1 in medicines.sqlite (7866 medicines).

| Link | Recruiting | By invitation | Both |
|---|---|---|---|
| At least one listed disease page | 25854 | 1336 | 27190 |
| At least one listed medicine page | 8926 | 284 | 9210 |
| Both | 8911 | 283 | 9194 |
| Either | 25869 | 1337 | 27206 |
| Neither | 1235 | 143 | 1378 |

- Every shown trial has at least one disease link in the file (28584 of 28584); the 1394 not on a listed disease page link only to unlisted diseases (37 linked disease ids have no page row at all).
- Listed diseases with at least one shown trial: 2117 of 3108.
- Listed medicines with at least one shown trial by the rule above: 2171 of 7866. Open Targets drug ids that match no medicine in medicines.sqlite: 61 (left out).

### Recruiting only, by country

The country table above has a Recruiting column of its own; these are the same figures with by-invitation trials left out, for the two long lists and the paging cut points. Recruiting trials in all: 27104, in 158 countries (by-invitation trials add the 159th, and 1480 more rows).

| Country | Recruiting trials | HTML | HTML gzipped |
|---|---|---|---|
| United States | 11127 | 3210 KB | 509 KB |
| China | 6565 | 1974 KB | 288 KB |

Countries with more than 500 recruiting trials: 23. With more than 1000: 10. (With by-invitation trials added, the counts are 23 and 11.) Sizes are whole kilobytes, rounded down, for the list lines alone, built the same way as in step 4.

### Listed diseases with recruiting trials elsewhere and none in one country

Each pair below is a listed disease with recruiting trials in other countries, and no recruiting trial linked to it lists the named country. The country is one of the 15 countries with the most recruiting trials, so a page filtered to it would be empty for this disease. "Recruiting trials for the disease" counts the disease's recruiting trials in every country (a trial in several countries counts once). I also checked by-invitation trials: none of the three pairs has one either.

| Disease | Id | Recruiting trials for the disease | In the named country | Country's own recruiting trials, all diseases | For comparison: the disease in the United States |
|---|---|---|---|---|---|
| multiple sclerosis | MONDO_0005301 | 205 | South Korea: 0 | 1146 | 89 |
| anxiety | MONDO_0011918 | 313 | Japan: 0 | 882 | 124 |
| schizophrenia | MONDO_0005090 | 166 | Netherlands: 0 | 919 | 80 |

Others of the same kind among the top 40 diseases: pain and atrial fibrillation (Japan), autism spectrum disorder (United Kingdom), chronic pain (Germany, Netherlands, Japan). A trials page filtered by country and disease has to show an empty state for these, not an error.

## 2. What the file has, field by field

Each trial is one zlib-compressed JSON study (a small cut of the register's record: protocolSection with identificationModule, designModule, statusModule and armsInterventionsModule only), plus the columns start_date, last_update and countries, and the table study_diseases. "Always" is counted over the 28584 shown trials (27104 recruiting, 1480 by invitation).

| Field | Where it is stored | Present (recruiting / by invitation) | Verdict |
|---|---|---|---|
| Trial id | studies.nct_id, identificationModule.nctId | 27104 / 1480 | Always |
| Title | identificationModule.briefTitle (up to 300 characters, median 90) | 27104 / 1480 | Always. Only the brief title; no official title |
| Phase | designModule.phases (a list) | 27104 / 1480 | Always a list. NA alone (no phase) on 10503 recruiting and 892 by invitation, so "NA" needs a plain word |
| Status | statusModule.overallStatus | 27104 / 1480 | Always |
| Start date | studies.start_date, statusModule.startDateStruct | 27104 / 1480 | Always there. A full day on 26491 / 1421, year and month only on 613 / 59. Dates the sort treats as unknown (before 1950 or more than 10 years ahead): 2 trials look odd by year (1988: 1, 2032: 1) |
| Start date type (actual or expected) | startDateStruct.type | 26994 / 1465 | Sometimes missing: 110 recruiting and 15 by invitation have a date with no type |
| Completion date | statusModule.completionDateStruct | 27103 / 1480 | Almost always: 1 recruiting trial has none |
| Countries | studies.countries (JSON list of country names, sorted) | 27104 / 1475 | Always for recruiting; 5 by-invitation trials have none (the register lists no site). Names only, taken from the register's location list |
| Sites | not stored | 0 / 0 | Missing. The file keeps no site name, city, state or facility, and no site count. The country list is the only location |
| Conditions | not stored as text | 0 / 0 | Missing as written. The file keeps only the diseases the trial is linked to (study_diseases: 39377 rows for the shown trials, every shown trial has at least one). The register's own condition words are not in the file |
| Interventions | armsInterventionsModule.interventions: name, type, otherNames, armGroupLabels | 27104 / 1480 | Always at least one (median 2, most 64). Types seen: DRUG 33858, OTHER 6951, PROCEDURE 5858, BEHAVIORAL 4890, DEVICE 4425, and others. otherNames is sometimes there, armGroupLabels almost always |
| Checked-on date | meta.run_date (the whole file: 2026-12-07); studies.last_update (the study's own last post date) | 27104 / 1480 | Both always there. The file date is one value for every trial; last_update is per trial and is the register's date, not a Moonlight check |

### What a trials page would need that we do not store

- Site cities, states, facility names and the number of sites: not stored. Needs the register's locations module (ClinicalTrials.gov). Today the only way to place a trial is its country name.
- Contact links: no contact name, phone or email is stored, and none should be copied. The page's link already goes to the register's own "contacts and locations" section (trials.CONTACTS_ANCHOR), which is what recruiting_for sends. That link needs no new data.
- Condition words as the trial states them: not stored. The disease link is the only condition text available.
- Official title, eligibility, age or sex limits, enrolment size, sponsor, brief summary: not stored.
- A per-trial "seen on" date from Moonlight: only the file-wide 2026-12-07.
- A country filter or counts by country would be built from the stored list, which is enough.
- A trial's medicines by name: the intervention names are stored, but Moonlight's trial-to-medicine link today comes from Open Targets reports and the matching in moonlight/match.py, not from a stored list.

## 3. Fit with TRIALSYN1a

Source: docs/reports/trial_synonyms_summary.md (Open Targets 26.12, trials file of 2026-12-07, the same file as here). Its counts, as written there:

| Item | Count |
|---|---|
| Listed diseases | 3108 |
| New links beyond today's links | 88991 |
| New links the job would drop (trial not in the file, not recruiting or by invitation) | 63139 |
| New links the job would keep | 25852 |
| Diseases that would gain a link | 1229 |
| Trials that would gain a disease | 22495 |
| Gaining diseases with an empty Approved tab | 661 (all already open on In trials) |

What that does to the step 1 counts:

- Trials in the file: the number of shown trials can only grow by trials the job adds, that is a recruiting or by-invitation trial that is not in the file but is linked by a synonym. The 25852 kept links are made of two kinds, links to trials already in the file (any status, so some are finished trials and would not change step 1) and links to trials that would be added. The summary does not split them, so how many trials would be added cannot be stated from it. 25852 is a ceiling on added links, not on added trials, and added trials are a subset of those links' trials.
- Links to shown trials: a kept link to a trial already in the file adds a disease to a trial that is already counted. It raises that disease's count in the top 30 table and the number of listed-page links only if the trial was linked to no listed disease before. Today only 1394 shown trials sit off every listed disease page (step 1), so at most that many could move onto one; whether they do depends on the synonym rows.
- Diseases: 1229 diseases would gain a link. How many of those gain a recruiting or by-invitation trial, and so move in the top 30 diseases, cannot be stated from the summary. Its only per-disease detail is the 30 synonyms that add the most new links; the top ones (HIV Infections, stroke, diabetes, obesity, hypertension, breast neoplasms) are broad diseases, and several would enter or climb the top 30 if their new links are to shown trials.
- Medicines: no change. The synonym links join trials to diseases only. The medicine counts and the medicine page links in step 1 come from Open Targets reports and do not use them.
- Country counts: no change for trials already in the file. A trial the job adds would bring its countries with it, but they come from the register read, so they cannot be counted before it runs.

Why no exact numbers: trial_synonyms.csv (one row per condition and synonym) is kept local, not in git, and is not in this checkout. Making it again with scripts/trial_synonyms_report.py needs the build's ctgov_conditions cache, which holds the register's condition names, and the cache is read from ClinicalTrials.gov. That is the one field this report would need the register for, so it was not run. Say so if it should be, and the step 3 table can be filled with: shown trials added, listed-disease links added to shown trials, and the changed top 30 diseases.

## 4. Size

A row is the item recruiting_for gives for each trial (id, title, phases, countries, link, start year, status) drawn as one list line. Measured on all 28584 shown trials: one line is about 297 bytes of HTML on average (the JSON item is about 330), and about 48 bytes after gzip.

| Country | Trials (recruiting and by invitation) | HTML | HTML gzipped | JSON |
|---|---|---|---|---|
| United States | 11755 | 3390 KB | 539 KB | 3808 KB |
| China | 6810 | 2050 KB | 301 KB | 2230 KB |
| France | 2438 | 747 KB | 126 KB | 948 KB |
| Germany | 1443 | 454 KB | 72 KB | 647 KB |
| Japan | 908 | 294 KB | 43 KB | 438 KB |
| United Kingdom | 1491 | 464 KB | 73 KB | 657 KB |
| Canada | 1979 | 590 KB | 95 KB | 765 KB |
| Egypt | 575 | 165 KB | 26 KB | 172 KB |
| All countries together | 28584 | 8291 KB | 1332 KB | |

Sizes are in whole kilobytes, rounded down, and are for the list alone, without the page's header, footer, styles or fonts. The rows above include by-invitation trials. Recruiting only is smaller by 628 rows for the United States and 245 for China; the recruiting-only sizes are in step 1.

Countries by number of trials listed: more than 100 trials, 52 countries; more than 250, 39; more than 500, 23; more than 1000, 11; more than 2000, 3; more than 5000, 2 (United States and China). 159 countries in all.

Does it need paging? Judged by the table: most country lists are small and need none. A list of about 500 rows is about 150 KB of HTML (about 25 KB gzipped), fine on one page. The United States (11755 rows, about 3.4 MB of HTML, about 540 KB gzipped) and China (6810 rows, about 2 MB) are too long for one page on a phone, and France (2438), Canada (1979), Spain, Italy, Germany and the United Kingdom sit in between at about 0.4 to 0.8 MB. A cut at 500 rows per page would page 23 countries; a cut at 1000 would page 11. Because the order is already fixed (newest start first, unknown dates last, ties to the higher NCT number, recruiting before by invitation), page N is stable between two asks. For comparison, trials.condition_search_url (ticket T7) is the code's existing answer for a list that was too long to store: a link to the register's own search. I did not check how the disease pages cut their lists.

## What was not checked

- Medicine links use Open Targets reports only (see step 1); a stricter or looser rule would move the medicine counts.
- Page weights are measured on a plain list line I drew for the measurement, not on a designed trials page.
- Sites, conditions and contacts were not looked at in the register, by the stop rule.
- The file was read as built; the 25852 and 22495 figures in step 3 are quoted, not recomputed.
