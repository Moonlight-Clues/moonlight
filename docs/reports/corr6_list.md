# CORR6: READ2's 36 verdicts, applied (12 Dec 2026)

Ticket CORR6 from MAIN 13, run on branch ticket-CORR6-read2-verdicts. Source: READ2's corr6_list.csv. The new box words are signed by Shreshth, 12 Dec 2026 (see Sign-off).

## What changed

- 14 approval rows are in the box "Approved for a narrower disease" (moonlight/narrower_hand.json). Six of them, the bare "Atrophy" rows of five estrogens and estradiol, were already there from NARROW1 (dated 2026-12-11), so 13 rows are new: these 8 plus the 5 below.
- 5 narrower rows open a new label (moonlight/source_overrides.json too): iron dextran (INFeD), diphenhydramine on dizziness, nausea and vomiting, and ramipril.
- 2 rows stay approved and open a new link: aspirin on myalgia, loratadine on perennial allergic rhinitis. A card shows one Source link, so loratadine's card opens the UK leaflet; the US label is the second link in this log.
- 1 row is "This looks like a mistake": intrinsic factor on anaemia, correction C-425 (CORR5 holds C-387 to C-424).
- 6 trial cards go on the TRIALGAP3 allow list (moonlight/trialgap_allow.json). 8 stay off it. None of the 8 was on the list. No remaps in this ticket.

## Sign-off

Shreshth approved the box words on 12 Dec 2026 (MAIN 13), with two changes: doxepin and ospemifene. The linked ospemifene label (OSPHENA, revised 3/2023) names both moderate to severe dyspareunia and moderate to severe vaginal dryness, so his ospemifene wording is used. Each of the 13 new rows in narrower_hand.json carries signed_by "Shreshth" and signed_on "2026-12-12".

## Live re-read of the 11 rows READ2 marked "no" (12 Dec 2026)

- Diphenhydramine on vomiting, dopamine, doxepin, terbutaline, ospemifene: still approved, with the link READ2 lists. Same as READ2.
- The six estrogen and estradiol "Atrophy" rows differ: they are already in the narrower box ("vulvar and vaginal atrophy"), from NARROW1. Left as they are.

## All 36 rows

| # | List | Disease | Medicine | Trial | READ2 | Done here | Link |
|---|---|---|---|---|---|---|---|
| 1 | approval | perennial allergic rhinitis | Loratadine |  | RELINK | Stays approved. New link: UK leaflet (first); US label kept in this log (second). | https://medicines.org.uk/emc/product/8911/xpil/print ; https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=53fbf8c1-cbfb-4440-94d2-9662f2cc9ca2 |
| 2 | approval | anemia (phenotype) | Iron Dextran |  | NARROWER_RELINK | Narrower box: documented iron deficiency. New link: INFeD. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=94b01b1e-794b-4bea-8e24-2e54683fc023 |
| 3 | approval | injury | Acetylcysteine |  | NARROWER | Narrower box: liver injury after a paracetamol overdose (label words). | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5558a5f5-e821-473b-7d8a-5d33d09f0586 |
| 4 | approval | Myalgia | Aspirin |  | RELINK | Stays approved. New link: aspirin label that names muscle pain. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=26942d32-d6e6-464d-8fc4-ffd9806d3e62 |
| 5 | approval | spinal cord disorder | Baclofen |  | OFF | Narrower box (MAIN 13, not off): spasticity from spinal cord injury or disease. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ffcc6de3-ecea-4c7b-b850-13b45563ca9e |
| 6 | approval | polycystic ovary syndrome | Clomiphene |  | NARROWER | Narrower box: ovulatory dysfunction in women desiring pregnancy. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=834802c8-911f-55e7-e053-2a91aa0a5c7d |
| 7 | approval | dizziness | Diphenhydramine |  | NARROWER_RELINK | Narrower box: motion sickness. New link: diphenhydramine's own label. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6d1aa0e2-036d-4382-a458-fc0300dba7cb |
| 8 | approval | Nausea | Diphenhydramine |  | NARROWER_RELINK | Narrower box: motion sickness. New link: diphenhydramine's own label. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6d1aa0e2-036d-4382-a458-fc0300dba7cb |
| 9 | approval | Vomiting | Diphenhydramine |  | NARROWER_RELINK | Narrower box: motion sickness. New link: diphenhydramine's own label. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6d1aa0e2-036d-4382-a458-fc0300dba7cb |
| 10 | approval | congestive heart failure | Dopamine |  | NARROWER | Narrower box (MAIN 13 words): cardiac decompensation. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=763d2b07-9cea-782e-e053-2a91aa0adc01 |
| 11 | approval | bipolar disorder | Doxepin |  | NARROWER | Narrower box (Shreshth's words): depression and/or anxiety in manic-depressive disorders. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1edc1fca-9ac7-4adf-b894-bf8ca392ce4d |
| 12 | approval | bipolar disorder | Fluoxetine |  | NARROWER | Narrower box (MAIN 13): acute depressive episodes in bipolar I disorder, with olanzapine. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2f6ceda3-3edc-4427-98a6-23e3c930c44d |
| 13 | approval | anemia (phenotype) | Intrinsic Factor |  | OFF | Looks like a mistake: C-425. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5e273c62-e582-4a40-90aa-c7c723cbcdf1 |
| 14 | approval | coronary artery disorder | Ramipril |  | NARROWER_RELINK | Narrower box: risk reduction with a history of coronary artery disease. New link. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3806abdc-6aec-4252-bd79-e2c115b849aa |
| 15 | approval | bronchitis | Terbutaline |  | NARROWER | Narrower box: reversible bronchospasm associated with bronchitis. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0a95bc4f-34d3-4b5e-841b-6839e1c1e0c7 |
| 16 | approval | Atrophy | Estradiol |  | NARROWER | Already in the narrower box from NARROW1 (vulvar and vaginal atrophy). Unchanged. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0178a92c-62b1-d5cf-cf54-2c85af88a74a |
| 17 | approval | Atrophy | ESTROGENS, Conjugated |  | NARROWER | Already in the narrower box from NARROW1 (vulvar and vaginal atrophy). Unchanged. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=751b6213-92d8-40f8-a2d5-83e8dad086dd |
| 18 | approval | Atrophy | ESTROGENS, Conjugated Synthetic A |  | NARROWER | Already in the narrower box from NARROW1 (vulvar and vaginal atrophy). Unchanged. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1cd07b54-f66f-4040-9058-462324267196 |
| 19 | approval | Atrophy | ESTROGENS, Esterified |  | NARROWER | Already in the narrower box from NARROW1 (vulvar and vaginal atrophy). Unchanged. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e0141598-0bb2-4cf0-c9b8-6867b34bbb17 |
| 20 | approval | Atrophy | Estrone Sulfuric Acid |  | NARROWER | Already in the narrower box from NARROW1 (vulvar and vaginal atrophy). Unchanged. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=03cdbf5b-b572-448f-80e9-b3e812959901 |
| 21 | approval | Atrophy | Synthetic Conjugated ESTROGENS, B |  | NARROWER | Already in the narrower box from NARROW1 (vulvar and vaginal atrophy). Unchanged. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0625060-29c7-4cda-b6f9-cfa15e59775e |
| 22 | approval | Atrophy | Ospemifene |  | NARROWER | Narrower box (Shreshth's words; the label names both): dyspareunia or vaginal dryness, symptoms of vulvar and vaginal atrophy, due to menopause. | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8462d6ab-e3cd-4efa-a360-75bf8f917287 |
| 23 | trial | glioblastoma | Agatolimod | NCT00190424 | OFF | Stays off the allow list: the record names only CpG-ODN. | https://clinicaltrials.gov/study/NCT00190424 |
| 24 | trial | breast cancer | Samarium | NCT00429507 | OFF | Stays off the allow list: the trial uses samarium lexidronam (153Sm-EDTMP), a separate ingredient. | https://clinicaltrials.gov/study/NCT00429507 ; https://moonlightclues.com/medicine/samarium-lexidronam-pentasodium |
| 25 | trial | tumor of meninges | Berubicin | NCT00527410 | KEEP | On the allow list. | https://clinicaltrials.gov/study/NCT00527410 ; https://veri.larvol.com/associations/berubicin-rta-744/drug ; https://ctv.veeva.com/study/a-safety-study-of-rta-744-in-recurrent-progressive-or-refractory-neoplastic-meningitis |
| 26 | trial | rheumatoid arthritis | LX-2931 | NCT00903383 | KEEP | On the allow list. | https://clinicaltrials.gov/study/NCT00903383 ; https://ctv.veeva.com/study/study-of-lx3305-in-subjects-with-active-rheumatoid-arthritis-on-stable-methotrexate |
| 27 | trial | premenstrual tension | Hypericin | NCT01365676 | OFF | Stays off the allow list: HIPERICIN is a St John's wort extract, not the molecule hypericin. | https://clinicaltrials.gov/study/NCT01365676 |
| 28 | trial | hypotensive disorder | N-METHYL-D-GLUCAMINE Dithiocarbamate | NCT01672008 | KEEP | On the allow list. | https://clinicaltrials.gov/study/NCT01672008 ; https://www.targetmol.com/compound/norathiol ; https://drugmap.idrblab.net/data/drug/details/DMBIM92 |
| 29 | trial | osteosarcoma | Samarium | NCT01886105 | OFF | Stays off the allow list: the trial uses samarium lexidronam (153Sm-EDTMP), a separate ingredient. | https://clinicaltrials.gov/study/NCT01886105 ; https://moonlightclues.com/medicine/samarium-lexidronam-pentasodium |
| 30 | trial | familial multiple nevi flammei | Talaporfin | NCT01924273 | OFF | Stays off the allow list: the record enrols adults with port-wine stains; nothing familial or multiple. | https://clinicaltrials.gov/study/NCT01924273 ; https://ctv.veeva.com/study/novel-treatment-for-port-wine-stain-birthmarks |
| 31 | trial | migraine disorder | Magnesium LACTATE, L- | NCT02322333 | KEEP | On the allow list. | https://clinicaltrials.gov/study/NCT02322333 ; https://cdn.clinicaltrials.gov/large-docs/33/NCT02322333/Prot_000.pdf |
| 32 | trial | diffuse large B-cell lymphoma | Sovleplenib | NCT02857998 | KEEP | On the allow list. | https://clinicaltrials.gov/study/NCT02857998 ; https://ctv.veeva.com/study/a-study-of-hutchison-medipharma-limited-hmpl-523-in-patients-with-relapsed-or-refractory-mature-b-c |
| 33 | trial | major depressive disorder | Tebitorexant | NCT04080752 | OFF | Stays off the allow list: the trial drug is the deuterated form, tebideutorexant. | https://clinicaltrials.gov/study/NCT04080752 ; https://en.wikipedia.org/wiki/Tebideutorexant ; https://www.ebi.ac.uk/chembl/api/data/molecule/CHEMBL4802293.json |
| 34 | trial | Multiple myeloma | Frenlosirsen | NCT04398485 | KEEP | On the allow list. | https://clinicaltrials.gov/study/NCT04398485 ; https://www.cismef.org/page/detail/en/NCI_CO_C173725 |
| 35 | trial | paraganglioma | Crelosidenib | NCT04521686 | OFF | Stays off the allow list: the record never names paraganglioma. | https://clinicaltrials.gov/study/NCT04521686 ; https://www.mycancergenome.org/content/clinical_trials/NCT04521686 |
| 36 | trial | psoriasis | Lomecitinib | NCT05730725 | OFF | Stays off the allow list: the trial drug is the deuterated form, lomedeucitinib. | https://clinicaltrials.gov/study/NCT05730725 ; https://www.ebi.ac.uk/chebi/CHEBI:759305 ; https://www.ebi.ac.uk/chembl/api/data/molecule/CHEMBL5316168.json |
