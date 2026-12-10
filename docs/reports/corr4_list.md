# CORR4: combination Source swapped for a single-medicine label

Ticket CORR4 starts this list. Some Approved cards show a combination-product
DailyMed label as Source, although the medicine is also approved on its own
for that disease. Each row names the card, the combination label it showed,
the single-medicine label that names the disease, and a short quote from
that indication.

CORR4a holds the first five cards. The remaining CORR1 candidates from
correction_candidates.csv follow later, at most 10 rows per PR. That CSV is
not in git (like combo1_impression_pages.csv).

## CORR4a (this PR)

| # | Medicine | Disease | Old Source | New Source | Indication (15 words or fewer) | Status |
|---|---|---|---|---|---|---|
| 1 | Valsartan | congestive heart failure | [Entresto](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=000dc81d-ab91-450c-8eae-8eb74e72296f) | [Diovan](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5ddba454-f3e6-43c2-a7a6-58365d297213) | Heart failure (NYHA class II-IV), to reduce hospitalization for heart failure in adults | swapped |
| 2 | Atorvastatin | myocardial infarction | [Caduet](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=062bf1a0-9a29-4dee-a8cb-f0d051f4c0b1) | [Lipitor](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a60cc18b-0631-4cf0-b021-9f52224ece65) | To reduce the risk of myocardial infarction in adults | swapped |
| 3 | Benzoyl peroxide | acne | [erythromycin and benzoyl peroxide gel](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=d449d7e2-5c25-406d-87ab-30809d292476) | [Rugby benzoyl peroxide](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1ac05b1f-d508-4e9b-bef1-22e522ad740f) | Use for the treatment of acne | swapped |
| 4 | Ezetimibe | familial hypercholesterolemia | [Nexlizet](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3fa2108c-0300-47b8-9d34-f762af7c93c6) | [Zetia](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=174e45e0-45bb-48b7-9e60-8f6cfc1d22bb) | Reduce elevated LDL-C in heterozygous familial hypercholesterolemia | swapped |
| 5 | Salmeterol | chronic obstructive pulmonary disease | [SEREVENT DISKUS](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=12d9728e-6b5c-4aee-bfb0-745e542ed2e4) | same | Maintenance treatment of bronchospasm associated with COPD | unchanged |

The combination card notes themselves (moonlight/card_notes.json) were not
changed. COMBO1's ezetimibe note stays on atherosclerosis with Nexlizet;
COMBO1's salmeterol note stays on COPD with the fluticasone-and-salmeterol
label. Salmeterol on COPD already shows SEREVENT DISKUS (source_overrides.json,
ticket 3.17), the only single-medicine DailyMed label for salmeterol, and that
label already names COPD.

The COMBO1 ezetimibe card on atherosclerosis was not swapped: Zetia does not
name atherosclerosis. The swap is the familial hypercholesterolemia card,
whose disease the ticket names as hypercholesterolaemia and whose Zetia
indication names heterozygous familial hypercholesterolemia (HeFH).

## Remaining CORR1 candidates

The remaining CORR1 candidates from correction_candidates.csv follow later,
at most 10 rows per PR.
