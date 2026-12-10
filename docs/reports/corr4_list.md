# CORR4: combination Source swapped for a single-medicine label

Ticket CORR4 starts this list. Some Approved cards show a combination-product
DailyMed label as Source, although the medicine is also approved on its own
for that disease. Each row names the card, the combination label it showed,
the single-medicine label that names the disease, and a short quote from
that indication.

CORR4a holds the first five cards. Those five are combination Source swaps.
They are not rows of correction_candidates.csv. The remaining CORR1 candidates
from correction_candidates.csv follow later, at most 10 rows per PR. That CSV
is not in git (like combo1_impression_pages.csv).

CORR4b takes the next ten remaining rows of that CSV, in its order, after
skipping the nine rows CORR1 already wrote. Each of the ten stays unchanged.

## CORR4a

| # | Medicine | Disease | Old Source | New Source | Indication (15 words or fewer) | Status |
|---|---|---|---|---|---|---|
| 1 | Valsartan | congestive heart failure | [Entresto](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=000dc81d-ab91-450c-8eae-8eb74e72296f) | [Diovan](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5ddba454-f3e6-43c2-a7a6-58365d297213) | Heart failure (NYHA class II-IV), to reduce hospitalization for heart failure in adults | swapped |
| 2 | Atorvastatin | myocardial infarction | [Caduet](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=062bf1a0-9a29-4dee-a8cb-f0d051f4c0b1) | [Lipitor](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a60cc18b-0631-4cf0-b021-9f52224ece65) | To reduce the risk of myocardial infarction in adults | swapped |
| 3 | Benzoyl peroxide | acne | [erythromycin and benzoyl peroxide gel](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=d449d7e2-5c25-406d-87ab-30809d292476) | [Rugby benzoyl peroxide](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1ac05b1f-d508-4e9b-bef1-22e522ad740f) | Use for the treatment of acne | swapped |
| 4 | Ezetimibe | familial hypercholesterolemia | [Nexlizet](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3fa2108c-0300-47b8-9d34-f762af7c93c6) | [Zetia](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=174e45e0-45bb-48b7-9e60-8f6cfc1d22bb) | Reduce elevated LDL-C in heterozygous familial hypercholesterolemia | swapped |
| 5 | Salmeterol | chronic obstructive pulmonary disease | [SEREVENT DISKUS](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=12d9728e-6b5c-4aee-bfb0-745e542ed2e4) | same | Maintenance treatment of bronchospasm associated with COPD | unchanged |

COMBO1's ezetimibe note stays on atherosclerosis with Nexlizet. COMBO1's
fluticasone note stays on COPD (fluticasone alone is not approved for COPD).
The salmeterol-on-COPD combination note (CHEMBL1263, MONDO_0005002) was
removed: that card's Source is already SEREVENT DISKUS (source_overrides.json,
ticket 3.17), the only single-medicine DailyMed label for salmeterol, and it
already names COPD.

The COMBO1 ezetimibe card on atherosclerosis was not swapped: Zetia does not
name atherosclerosis. The swap is the familial hypercholesterolemia card,
whose disease the ticket names as hypercholesterolaemia and whose Zetia
indication names heterozygous familial hypercholesterolemia (HeFH).

## CORR4b (this PR)

The next 10 remaining CORR1 candidates, in the CSV's order. CORR1 already
wrote toripalimab on Niemann-Pick disease type B, betaxolol and latanoprostene
bunod on glaucoma, isopropyl alcohol and omeprazole on ankylosing spondylitis,
eflapegrastim on neutropenia, garetosmab on fibrodysplasia ossificans
progressiva, and reteplase and sitagliptin on myocardial infarction. These
ten are the next rows. None of them is a hand correction or a Source swap,
so no hand list changes.

| # | Medicine | Disease | Label | Indication (15 words or fewer) | Status |
|---|---|---|---|---|---|
| 1 | Ammonia N-13 | coronary artery disorder | [Ammonia N 13](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c857724f-b172-4844-ad42-6fa4c42b0405) | PET imaging of myocardial perfusion in suspected or existing coronary artery disease | unchanged |
| 2 | Rubidium Rb-82 | coronary artery disorder | [RUBY-FILL](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b3c0cc0c-2f4b-4e08-8a84-3cb77473c2e8) | PET imaging of regional myocardial perfusion in adults with coronary artery disease | unchanged |
| 3 | Technetium Tc-99m sestamibi | coronary artery disorder | [Technetium Tc 99m Sestamibi](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=07c893fc-cfba-1d98-0232-6448463afb87) | Detecting coronary artery disease by localizing myocardial ischemia and infarction | unchanged |
| 4 | Thallous chloride Tl-201 | coronary artery disorder | [Thallous Chloride Tl 201](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0da81fc0-a137-46d3-9378-d8053a82e61a) | Myocardial perfusion imaging for the diagnosis of coronary artery disease | unchanged |
| 5 | Dipyridamole | coronary artery disorder | [Dipyridamole Injection](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=02e40b4e-80bb-4456-9d16-6f8a2f7ec5f0) | Alternative to exercise in thallium imaging to evaluate coronary artery disease | unchanged |
| 6 | Epinephrine | glaucoma | [epinephrine injection](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3ed35d7d-616c-43cd-9776-705821afc1f0) | Uses include simple (open-angle) glaucoma, among many others | unchanged |
| 7 | Apraclonidine | glaucoma | [Iopidine 1%](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00f18845-ccde-8678-e063-6294a90a3374) and [apraclonidine 0.5%](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=04ad82af-e7ba-4f40-a120-be9d33cf0c7b) | Post-surgical intraocular pressure control, or short-term adjunct pressure reduction | unchanged |
| 8 | Echothiophate | glaucoma | [Phospholine Iodide](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8afc8951-db76-4f27-8752-7c0d6aa47244) | Reduction of elevated intraocular pressure and accommodative esotropia | unchanged |
| 9 | Riboflavin | keratoconus | [Photrexa](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f82cfe92-1a24-11e3-8ffd-0800200c9a66) | Corneal collagen cross-linking for progressive keratoconus and corneal ectasia | unchanged |
| 10 | Regdanvimab | COVID-19 | [Regkirona](https://www.ema.europa.eu/en/medicines/human/EPAR/regkirona) | Treatment of COVID-19 in at-risk adults who do not need oxygen | unchanged |

Why each row stays unchanged. Rows 1 to 5 were the scan agents CORR1 held
back. Signed decision R6 says imaging agents are not shown in the medicine
lists. The DIAGNOSTIC tag does not hide a card. This ticket does not choose
between those two decisions.

1. Ammonia N-13 is a PET scan of the heart. The label names coronary artery
   disease as what is being imaged. A different-disease correction would be
   false, and the card already cites this label, so a Source swap does not fit.
2. Rubidium Rb-82 is the same kind of PET scan. Same reason as row 1.
3. Technetium Tc-99m sestamibi is a scan that localizes ischemia and
   infarction. Same reason as row 1.
4. Thallous chloride Tl-201 is a scan for the diagnosis of coronary artery
   disease. Same reason as row 1.
5. Dipyridamole injection is a stress agent for that scan, not a treatment.
   A tag on every page would also mark oral dipyridamole, which is a
   treatment on other pages.
6. The epinephrine label names simple (open-angle) glaucoma among many uses.
   A different-disease correction would be false. The Source link is already
   that label.
7. The apraclonidine labels say intraocular pressure around surgery, or a
   short-term adjunct. They do not say glaucoma. Confirming would claim the
   label names glaucoma.
8. The echothiophate label says reduction of elevated intraocular pressure,
   and accommodative esotropia. It does not say glaucoma. Same as row 7.
9. The label that names keratoconus is Photrexa, riboflavin 5'-phosphate.
   Plain riboflavin is a different card. That is a forms question, not a
   correction and not a Source swap.
10. The Regkirona record names COVID-19, and the European Commission withdrew
    it on 14 April 2025. A different-disease correction would be false.
    Confirmed rows have no precedent for a withdrawn record. The page already
    cites this EPAR, so a Source swap does not fit.

## Remaining CORR1 candidates

The remaining CORR1 candidates from correction_candidates.csv follow later,
at most 10 rows per PR. The next row is sotrovimab on COVID-19.
