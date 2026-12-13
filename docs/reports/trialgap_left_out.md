# TRIALGAP3: the TRIALGAP2 cards left out

With TRIALS_FAMILY_FIX_ENABLED on, TRIALGAP2 adds 1,342 In-trials cards. Claude Duet's D1 read judged each card on its source trial on ClinicalTrials.gov: 1,145 RIGHT, 58 WRONG and 139 UNSURE. TRIALGAP3 shows only the RIGHT cards on moonlight/trialgap_allow.json. This file lists the 197 WRONG and UNSURE cards, one line each: disease, medicine, source trial, the phase shown, and the reason. The groups follow D1's summary; the UNSURE groups are approximate.

| Group | Cards |
|---|---|
| WRONG: prevention or healthy-volunteer trials (the disease is only an outcome) | 29 |
| WRONG: wrong molecule from name matching | 9 |
| WRONG: spread to a different disease | 20 |
| UNSURE: basket trials (the card's disease or subtype is not named in the record) | 86 |
| UNSURE: company codes only (the record names only a code) | 15 |
| UNSURE: deuterated drugs (the record tests the deuterated form) | 9 |
| UNSURE: other | 29 |
| **All** | **197** |

Later second reads (this list is kept as D1 left it): CORR6 (12 Dec 2026) settled 14 of the UNSURE cards, 6 on the allow list and 8 off (docs/reports/corr6_list.md). GAP4 (13 Dec 2026) settled the other 125: 111 RIGHT, of which 107 are on the allow list and 4 named only by an element stay off, and 14 WRONG (docs/reports/gap4_list.md, docs/reports/trial_unsure_second_read.csv).

## WRONG: prevention or healthy-volunteer trials (the disease is only an outcome) (29)

- acute graft versus host disease (MONDO_0020546) / Ivarmacitinib (CHEMBL5095398), NCT07570745, Phase 2: Ivarmacitinib for acute GVHD prevention after transplant; GVHD is the outcome
- acute lung injury (MONDO_0015796) / L-CITRULLINE (CHEMBL444814), NCT02891837, Phase 3: Prevention of acute lung injury after cardiopulmonary bypass; the disease is the outcome
- bacterial infectious disease (MONDO_0005113) / Exeporfinium (CHEMBL3824393), NCT02282605, Phase 1/2: XF-73 nasal decolonisation of S. aureus in healthy subjects; no infection at entry
- bronchopulmonary dysplasia (MONDO_0019091) / L-CITRULLINE (CHEMBL444814), NCT00742534, Phase 1: IV citrulline to prevent BPD in preterm infants; BPD is the outcome, not an entry condition
- Cerebral ischemia (HP_0002637) / Clazosentan (CHEMBL109648), NCT03585270, Phase 3: Clazosentan to prevent vasospasm after subarachnoid haemorrhage; cerebral ischemia is the outcome
- common cold (MONDO_0005709) / Cetylpyridinium (CHEMBL305906), NCT06479226, Phase 3: Cetylpyridinium mouthwash in healthy people; cold and flu symptoms are the outcome
- graft versus host disease (MONDO_0013730) / Abatacept (CHEMBL1201823), NCT04380740, Phase 2: Abatacept for GVHD prophylaxis after transplant; GVHD is the outcome
- graft versus host disease (MONDO_0013730) / Alefacept (CHEMBL1201571), NCT00361413, Phase 3: Alefacept to prevent GVHD; GVHD is the outcome, not an entry condition
- graft versus host disease (MONDO_0013730) / Tocilizumab (CHEMBL1237022), NCT04395222, Phase 2: Tocilizumab to prevent graft failure and GVHD; GVHD is the outcome
- hearing loss disorder (MONDO_0005365) / ORC-13661 (CHEMBL4116269), NCT05730283, Phase 2: ORC-13661 to prevent amikacin ototoxicity; hearing loss is the outcome
- hepatic veno-occlusive disease (MONDO_0019514) / L-CITRULLINE (CHEMBL444814), NCT00223730, Phase 2: Citrulline to reduce chemotherapy toxicity in cancer; veno-occlusive disease not entry condition
- hepatitis B virus infection (MONDO_0005344) / Agatolimod (CHEMBL2103792), NCT00100633, Phase 1/2: CpG 7909 as adjuvant to hepatitis B vaccine in HIV+ and HIV- people; HBV not entry condition
- hypertension, pregnancy-induced (MONDO_0024664) / L-CITRULLINE (CHEMBL444814), NCT04979793, Phase 1: L-citrulline to prevent pregnancy-associated hypertension; the disease is the outcome
- hypotensive disorder (MONDO_0005468) / Heptaminol (CHEMBL2111076), NCT06564935, Phase 3: Heptaminol to prevent hypotension after spinal anaesthesia; hypotension is the outcome
- influenza (MONDO_0005812) / Agatolimod (CHEMBL2103792), NCT00559975, Phase 1: CpG 7909 (agatolimod) as flu vaccine adjuvant; influenza not an entry condition
- influenza (MONDO_0005812) / Cetylpyridinium (CHEMBL305906), NCT06479226, Phase 3: Cetylpyridinium mouthwash in healthy people; cold and flu symptoms are the outcome
- invasive breast carcinoma (MONDO_0006256) / Arzoxifene (CHEMBL226267), NCT00088010, Phase 3: Arzoxifene in postmenopausal osteoporosis; breast cancer incidence is an outcome
- metastasis (EFO_0009708) / Ifetroban (CHEMBL3301673), NCT03694249, Phase 2: Ifetroban to prevent metastatic recurrence in solid tumours; metastasis is the outcome
- motion sickness (EFO_0006928) / Phencynonate (CHEMBL4299850), NCT02241629, Phase 2: Levo-phencynonate to prevent seasickness; motion sickness is the outcome, not an entry condition
- post operative nausea and vomiting (EFO_0004888) / Vestipitant (CHEMBL522987), NCT00600990, Phase 2: GW597599 (vestipitant) to prevent PONV after surgery; PONV is the outcome, not an entry condition
- postherpetic neuralgia (MONDO_0041052) / Valnivudine (CHEMBL4300944), NCT02412917, Phase 3: Trial treats shingles to prevent postherpetic neuralgia; PHN is the outcome, not an entry condition
- premature birth (EFO_0003917) / Cetylpyridinium (CHEMBL305906), NCT07553286, Phase 3: Oral health package with cetylpyridinium rinse in pregnancy; preterm birth and SGA are outcomes
- radiodermatitis (MONDO_0043771) / Pentaborate (CHEMBL5316166), NCT04239560, Phase 3: Boron gel to prevent radiation dermatitis; the disease is the outcome
- Small for gestational age (HP_0001518) / Cetylpyridinium (CHEMBL305906), NCT07553286, Phase 3: Oral health package with cetylpyridinium rinse in pregnancy; preterm birth and SGA are outcomes
- spinal fracture (MONDO_0005309) / Arzoxifene (CHEMBL226267), NCT00088010, Phase 3: Arzoxifene in postmenopausal osteoporosis; fractures are an outcome
- staphylococcal infection (MONDO_0024313) / Exeporfinium (CHEMBL3824393), NCT03915470, Phase 2: XF-73 nasal decolonisation to prevent post-operative staph infection; infection is the outcome
- stroke disorder (MONDO_0005098) / Idraparinux (CHEMBL5314801), NCT00580216, Phase 3: AF trial (BOREALIS-AF); stroke is the outcome, and the drug is idrabiotaparinux not idraparinux
- Thromboembolism (HP_0001907) / Idraparinux (CHEMBL5314801), NCT00070655, Phase 3: Idraparinux in atrial fibrillation (AMADEUS); thromboembolism is the outcome
- transplant rejection (MONDO_1010185) / Sotrastaurin (CHEMBL565612), NCT01064791, Phase 2: Sotrastaurin in renal transplant patients to prevent rejection; rejection is the outcome, not an entry condition

## WRONG: wrong molecule from name matching (9)

- amyotrophic lateral sclerosis (MONDO_0004976) / Taurolithocholic Acid (CHEMBL408701), NCT03800524, Phase 3: Record tests tauroursodeoxycholic acid (TUDCA), not taurolithocholic acid
- beta thalassemia (MONDO_0019402) / Lobenzarit (CHEMBL1986706), NCT02772016, Early Phase 1: Record tests Colla corii asini (donkey-hide gelatin), not lobenzarit
- cirrhosis of liver (MONDO_0005155) / Taurolithocholic Acid (CHEMBL408701), NCT04727320, Early Phase 1: Record tests tauroursodeoxycholic acid (TUDCA), not taurolithocholic acid
- glioblastoma (MONDO_0018177) / Iopofosine (CHEMBL208375), NCT05450744, Phase 1: Record tests 131I-IPA (iodophenylalanine, TLX-101), not iopofosine
- hematopoietic and lymphoid cell neoplasm (MONDO_0044881) / Retaspimycin (CHEMBL1184904), NCT01193491, Phase 1: Trial tests IPI-493 (a different HSP90 inhibitor), not IPI-504 retaspimycin
- Hepatic fibrosis (HP_0001395) / Taurolithocholic Acid (CHEMBL408701), NCT04727320, Early Phase 1: Record tests tauroursodeoxycholic acid (TUDCA), not taurolithocholic acid
- melanoma (MONDO_0005105) / Neotetrazolium (CHEMBL1183691), NCT05798533, Phase 1: Record tests Neo-T neoantigen T cells, not the dye neotetrazolium; name-match error
- multiple sclerosis (MONDO_0005301) / Taurolithocholic Acid (CHEMBL408701), NCT03423121, Phase 1/2: Record tests tauroursodeoxycholic acid (TUDCA), not taurolithocholic acid
- non-small cell lung carcinoma (MONDO_0005233) / Neotetrazolium (CHEMBL1183691), NCT05798533, Phase 1: Record tests Neo-T neoantigen T cells, not the dye neotetrazolium; name-match error

## WRONG: spread to a different disease (20)

- acute graft vs. host disease (EFO_0004599) / Tacrolimus (CHEMBL269732), NCT03380936, Early Phase 1: Record is antibody-mediated rejection in kidney transplant recipients, not graft-versus-host disease
- alopecia universalis congenita (MONDO_0008757) / Ifidancitinib (CHEMBL4594441), NCT03315689, Phase 2: Trial is in autoimmune alopecia universalis; alopecia universalis congenita is a different hereditary condition
- ankylosing spondylitis (MONDO_0005306) / Ivarmacitinib (CHEMBL5095398), NCT05324631, Phase 3: Record is non-radiographic axial spondyloarthritis, not ankylosing spondylitis
- aplastic anemia (MONDO_0015909) / Obatoclax (CHEMBL408194), NCT00438178, Phase 1: Obatoclax trial in hematological malignancies; aplastic anemia is not listed
- carcinoma of esophagus (MONDO_0019086) / Varlitinib (CHEMBL2103842), NCT01614522, Phase 2: ASLAN001 (varlitinib) trial is in gastric cancer; esophageal cancer not an entry condition
- esophageal cancer (MONDO_0007576) / Varlitinib (CHEMBL2103842), NCT01614522, Phase 2: ASLAN001 (varlitinib) trial is in gastric cancer; esophageal cancer not an entry condition
- Familial gastric cancer (Orphanet_26106) / Rivoceranib (CHEMBL3186534), NCT03355612, Phase 3: Record is sporadic gastric signet-ring carcinoma; no hereditary or familial gastric cancer
- galactosialidosis (MONDO_0009737) / Venglustat (CHEMBL4297611), NCT04221451, Phase 3: Record is late-onset GM2 (Tay-Sachs, Sandhoff); galactosialidosis is a different disease
- GM1 gangliosidosis (MONDO_0018149) / Venglustat (CHEMBL4297611), NCT04221451, Phase 3: Record is late-onset GM2 (Tay-Sachs, Sandhoff); GM1 gangliosidosis is a different disease
- hereditary diffuse gastric adenocarcinoma (MONDO_0007648) / Rivoceranib (CHEMBL3186534), NCT03355612, Phase 3: Record is sporadic gastric signet-ring carcinoma; no hereditary or familial gastric cancer
- Hodgkins lymphoma (MONDO_0004952) / Sovleplenib (CHEMBL5095034), NCT03779113, Phase 1: Record is non-Hodgkin lymphoma; Hodgkin lymphoma is a different condition
- hypersensitivity reaction disease (MONDO_0000605) / Human Immunoglobulin G (CHEMBL1201599), NCT00000935, Phase 3: Highly sensitized kidney transplant candidates with ESRD; not hypersensitivity reaction disease
- marginal zone lymphoma (MONDO_0017604) / Golcadomide (CHEMBL5095226), NCT06271057, Phase 2: Record is aggressive large B-cell lymphoma after CAR-T; marginal zone lymphoma is not included
- myelodysplastic/myeloproliferative neoplasm (MONDO_0006311) / JBI-802 Free Base (CHEMBL5316158), NCT07612280, Phase 1/2: Record is essential thrombocythemia and polycythemia vera, not myelodysplastic/myeloproliferative neoplasm
- Pain (HP_0012531) / Pidolic Acid (CHEMBL397976), NCT00040456, Phase 2: Magnesium pidolate in hemoglobin SC disease; pain is not the condition
- paraganglioma (MONDO_0000448) / Iopofosine (CHEMBL208375), NCT01778088, Phase 2: I-131-CLR1404 trial is in recurrent glioma; paraganglioma not an entry condition
- paraganglioma (MONDO_0000448) / Safusidenib (CHEMBL4651002), NCT05303519, Phase 3: Record is IDH1-mutant glioma; paraganglioma is a different condition
- Paroxysmal supraventricular tachycardia (HP_0004763) / Azimilide (CHEMBL123558), NCT00035464, Phase 3: Azimilide trial in atrial fibrillation only, not supraventricular tachycardia
- Recurrent lower respiratory tract infections (HP_0002783) / Sisunatovir (CHEMBL4297497), NCT04225897, Phase 2: Record is acute RSV lower respiratory tract infection in infants, not recurrent infections
- sialidosis type 1 (MONDO_0019346) / Venglustat (CHEMBL4297611), NCT04221451, Phase 3: Record is late-onset GM2 (Tay-Sachs, Sandhoff); sialidosis is a different disease

## UNSURE: basket trials (the card's disease or subtype is not named in the record) (86)

- B-cell chronic lymphocytic leukemia (MONDO_0004948) / Mivavotinib (CHEMBL3979920), NCT02000934, Phase 1: TAK-659 (mivavotinib) in solid tumours and lymphoma; this subtype not named in record
- B-cell chronic lymphocytic leukemia (MONDO_0004948) / Sovleplenib (CHEMBL5095034), NCT02503033, Phase 1: HMPL-523 in hematologic malignancies; this subtype is not named in the record
- borderline ovarian serous tumor (MONDO_0020662) / Pimasertib (CHEMBL2107832), NCT01936363, Phase 2: Pimasertib trial lists ovarian cancer only; this condition not named in record
- breast cancer (MONDO_0007254) / E-7766 (CHEMBL5095233), NCT04144140, Phase 1: E7766 in advanced solid tumours or lymphomas; this cancer is not named in the record
- cervical cancer (MONDO_0002974) / Xevinapant (CHEMBL2158051), NCT04122625, Phase 1/2: Debio 1143 with nivolumab in solid tumours; this cancer is not named in the record
- cervical carcinoma (MONDO_0005131) / ASTX-660 (CHEMBL4173974), NCT02503423, Phase 1/2: ASTX660 in advanced solid tumours and lymphomas; this tumour type is not named in the record
- chondrosarcoma (MONDO_0008977) / Zanzalintinib (CHEMBL5314428), NCT07193550, Phase 2: Zanzalintinib in bone sarcomas; chondrosarcoma is not named
- cirrhosis of liver (MONDO_0005155) / Cenicriviroc (CHEMBL2110727), NCT03028740, Phase 3: Record is NASH with liver fibrosis; cirrhosis is not named as an entry condition
- colorectal cancer (MONDO_0005575) / Dazostinag (CHEMBL6067966), NCT04420884, Phase 1/2: Dazostinag in solid tumours; this cancer is not named in the record
- colorectal cancer (MONDO_0005575) / E-7766 (CHEMBL5095233), NCT04144140, Phase 1: E7766 in advanced solid tumours or lymphomas; this cancer is not named in the record
- diabetic foot (EFO_1001459) / Pentaborate (CHEMBL5316166), NCT02241811, Phase 1: Sodium pentaborate in wound healing; diabetic foot not named in record
- differentiated thyroid carcinoma (MONDO_0015447) / Zanzalintinib (CHEMBL5314428), NCT06959511, Phase 2: Zanzalintinib in advanced thyroid cancer; this thyroid cancer type is not named
- diffuse large B-cell lymphoma (MONDO_0018905) / ASTX-660 (CHEMBL4173974), NCT02503423, Phase 1/2: ASTX660 in advanced solid tumours and lymphomas; this tumour type is not named in the record
- diffuse large B-cell lymphoma (MONDO_0018905) / Milademetan (CHEMBL4292264), NCT01877382, Phase 1: Milademetan phase 1 in advanced solid tumours or lymphoma; DLBCL not named in record
- diffuse large B-cell lymphoma (MONDO_0018905) / Sovleplenib (CHEMBL5095034), NCT02857998, Phase 1: HMPL-523 in mature B-cell neoplasms; DLBCL is not named in the record
- endometrial cancer (MONDO_0011962) / Xevinapant (CHEMBL2158051), NCT04122625, Phase 1/2: Debio 1143 with nivolumab in solid tumours; this cancer is not named in the record
- fallopian tube cancer (MONDO_0002158) / Cediranib (CHEMBL491473), NCT00532194, Phase 3: Cediranib ICON6 trial; record lists ovarian cancer only, no fallopian tube cancer
- fallopian tube cancer (MONDO_0002158) / Radium (CHEMBL4300465), NCT06504147, Phase 2: Radspherin in ovarian cancer with peritoneal spread; fallopian tube cancer is not named
- fallopian tube carcinoma (MONDO_0006206) / Quisinostat (CHEMBL2105763), NCT02948075, Phase 2: Record lists ovarian cancer only; fallopian tube cancer is not named
- fallopian tube carcinoma (MONDO_0006206) / Radium (CHEMBL4300465), NCT03732768, Phase 1: Record lists ovarian cancer with peritoneal carcinomatosis; fallopian tube cancer is not named
- female reproductive organ cancer (MONDO_0001416) / Beroterkib Anhydrous (CHEMBL4847260), NCT03520075, Phase 1/2: ASTX029 in advanced solid tumours; this cancer is not named in the record
- follicular lymphoma (MONDO_0018906) / Mivavotinib (CHEMBL3979920), NCT02954406, Phase 1: TAK-659 combinations in NHL; this subtype is not named in the record
- follicular lymphoma (MONDO_0018906) / Sovleplenib (CHEMBL5095034), NCT02503033, Phase 1: HMPL-523 in hematologic malignancies; this subtype is not named in the record
- glioblastoma (MONDO_0018177) / Rivoceranib (CHEMBL3186534), NCT03660761, Phase 2: Apatinib in recurrent intracranial CNS malignant tumours; glioblastoma is not named
- head and neck squamous cell carcinoma (MONDO_0010150) / ASTX-660 (CHEMBL4173974), NCT02503423, Phase 1/2: ASTX660 in advanced solid tumours and lymphomas; this tumour type is not named in the record
- head and neck squamous cell carcinoma (MONDO_0010150) / Dazostinag (CHEMBL6067966), NCT04420884, Phase 1/2: Dazostinag in solid tumours; this cancer is not named in the record
- head and neck squamous cell carcinoma (MONDO_0010150) / E-7766 (CHEMBL5095233), NCT04144140, Phase 1: E7766 in advanced solid tumours or lymphomas; this cancer is not named in the record
- head and neck squamous cell carcinoma (MONDO_0010150) / Migoprotafib (CHEMBL5314471), NCT05487235, Phase 1: GDC-1971 (migoprotafib) in advanced solid tumours; this cancer is not named
- head and neck squamous cell carcinoma (MONDO_0010150) / Numidargistat (CHEMBL4218271), NCT02903914, Phase 1: Record lists head and neck cancer without subtype; HNSCC is not named
- hepatocellular carcinoma (MONDO_0007256) / ASP-5878 (CHEMBL4594428), NCT02038673, Phase 1: ASP5878 phase 1 in solid tumours; this cancer type not named in record
- lymphoplasmacytic lymphoma (MONDO_0000432) / Sovleplenib (CHEMBL5095034), NCT03779113, Phase 1: HMPL-523 in non-Hodgkin lymphoma; this subtype is not named in the record
- mantle cell lymphoma (MONDO_0018876) / Golcadomide (CHEMBL5095226), NCT05283720, Phase 2: Epcoritamab combinations incl. CC-99282 in non-Hodgkin lymphoma; mantle cell lymphoma is not named
- mantle cell lymphoma (MONDO_0018876) / Mivavotinib (CHEMBL3979920), NCT02000934, Phase 1: TAK-659 (mivavotinib) in solid tumours and lymphoma; this subtype not named in record
- mantle cell lymphoma (MONDO_0018876) / Sovleplenib (CHEMBL5095034), NCT02503033, Phase 1: HMPL-523 in hematologic malignancies; this subtype is not named in the record
- marginal zone lymphoma (MONDO_0017604) / Mivavotinib (CHEMBL3979920), NCT02954406, Phase 1: TAK-659 combinations in NHL; this subtype is not named in the record
- marginal zone lymphoma (MONDO_0017604) / Pulrodemstat (CHEMBL4651180), NCT02875223, Phase 1: CC-90011 in solid tumours and NHL; this subtype is not named in the record
- marginal zone lymphoma (MONDO_0017604) / Sovleplenib (CHEMBL5095034), NCT02503033, Phase 1: HMPL-523 in hematologic malignancies; this subtype is not named in the record
- mature T-cell and NK-cell non-Hodgkin lymphoma (MONDO_0000430) / ASTX-660 (CHEMBL4173974), NCT02503423, Phase 1/2: ASTX660 in advanced solid tumours and lymphomas; this tumour type is not named in the record
- mature T-cell and NK-cell non-Hodgkin lymphoma (MONDO_0000430) / Sovleplenib (CHEMBL5095034), NCT03779113, Phase 1: HMPL-523 in non-Hodgkin lymphoma; this subtype is not named in the record
- medullary thyroid gland carcinoma (MONDO_0015277) / Zanzalintinib (CHEMBL5314428), NCT06959511, Phase 2: Zanzalintinib in advanced thyroid cancer; this thyroid cancer type is not named
- medullary thyroid gland carcinoma (MONDO_0015277) / Zeteletinib (CHEMBL5095497), NCT03780517, Phase 1: BOS172738 (zeteletinib) in RET-altered tumours; this cancer is not named in the record
- melanoma (MONDO_0005105) / Beroterkib Anhydrous (CHEMBL4847260), NCT03520075, Phase 1/2: ASTX029 in advanced solid tumours; this cancer is not named in the record
- melanoma (MONDO_0005105) / E-7766 (CHEMBL5095233), NCT04144140, Phase 1: E7766 in advanced solid tumours or lymphomas; this cancer is not named in the record
- melanoma (MONDO_0005105) / Inupadenant (CHEMBL4650331), NCT03873883, Phase 1: EOS100850 (inupadenant) in solid tumours; this cancer is not named in the record
- melanoma (MONDO_0005105) / Lifirafenib (CHEMBL4209157), NCT03641586, Phase 1: BGB-283 (lifirafenib) in solid tumours; melanoma is not named in the record
- melanoma (MONDO_0005105) / Migoprotafib (CHEMBL5314471), NCT05487235, Phase 1: GDC-1971 (migoprotafib) in advanced solid tumours; this cancer is not named
- melanoma (MONDO_0005105) / Milademetan (CHEMBL4292264), NCT01877382, Phase 1: Milademetan phase 1 in advanced solid tumours or lymphoma; melanoma not named in record
- melanoma (MONDO_0005105) / Numidargistat (CHEMBL4218271), NCT02903914, Phase 1: INCB001158 basket trial; melanoma is not named in the record
- neuroendocrine carcinoma (MONDO_0002120) / Pulrodemstat (CHEMBL4651180), NCT02875223, Phase 1: CC-90011 in solid tumours and NHL; this subtype is not named in the record
- neuroendocrine neoplasm (MONDO_0019496) / JBI-802 Free Base (CHEMBL5316158), NCT05268666, Phase 1/2: JBI-802 in advanced solid tumours; this cancer is not named in the record
- neuroendocrine neoplasm (MONDO_0019496) / Pulrodemstat (CHEMBL4651180), NCT02875223, Phase 1: CC-90011 in solid tumours and NHL; this subtype is not named in the record
- nodal marginal zone B-cell lymphoma (MONDO_0019465) / Pulrodemstat (CHEMBL4651180), NCT02875223, Phase 1: CC-90011 in solid tumours and NHL; this subtype is not named in the record
- non-small cell lung carcinoma (MONDO_0005233) / Beroterkib Anhydrous (CHEMBL4847260), NCT03520075, Phase 1/2: ASTX029 in advanced solid tumours; this cancer is not named in the record
- non-small cell lung carcinoma (MONDO_0005233) / Migoprotafib (CHEMBL5314471), NCT05487235, Phase 1: GDC-1971 (migoprotafib) in advanced solid tumours; this cancer is not named
- non-small cell lung carcinoma (MONDO_0005233) / Numidargistat (CHEMBL4218271), NCT02903914, Phase 1: Record lists lung cancer without subtype; NSCLC is not named
- non-small cell lung carcinoma (MONDO_0005233) / Parsaclisib (CHEMBL4297615), NCT02646748, Phase 1: Record lists lung cancer without subtype; this lung cancer type is not named
- non-small cell lung carcinoma (MONDO_0005233) / Zeteletinib (CHEMBL5095497), NCT03780517, Phase 1: BOS172738 (zeteletinib) in RET-altered tumours; this cancer is not named in the record
- non-small cell squamous lung carcinoma (MONDO_0056806) / Pulrodemstat (CHEMBL4651180), NCT04350463, Phase 2: CC-90011 with nivolumab in advanced cancers; this lung cancer type is not named
- non-small cell squamous lung carcinoma (MONDO_0056806) / Xevinapant (CHEMBL2158051), NCT01930292, Phase 1: Debio 1143 with chemo in advanced solid tumours; this cancer type not named in record
- ovarian cancer (MONDO_0008170) / Pimasertib (CHEMBL2107832), NCT01936363, Phase 2: Pimasertib trial lists ovarian cancer only; this condition not named in record
- ovarian cancer (MONDO_0008170) / Xevinapant (CHEMBL2158051), NCT04122625, Phase 1/2: Debio 1143 with nivolumab in solid tumours; this cancer is not named in the record
- paraganglioma (MONDO_0000448) / Crelosidenib (CHEMBL6000618), NCT04521686, Phase 1: LY3410738 in IDH-mutant solid tumours; paraganglioma is not named in the record
- peritoneal neoplasm (MONDO_0006901) / Pimasertib (CHEMBL2107832), NCT01936363, Phase 2: Pimasertib trial lists ovarian cancer only; this condition not named in record
- peritoneum cancer (MONDO_0002087) / Cediranib (CHEMBL491473), NCT03278717, Phase 3: Record lists ovarian cancer only; peritoneal cancer is not named
- peritoneum cancer (MONDO_0002087) / Pimasertib (CHEMBL2107832), NCT01936363, Phase 2: Pimasertib trial lists ovarian cancer only; this condition not named in record
- poorly differentiated thyroid gland carcinoma (MONDO_0006382) / Zanzalintinib (CHEMBL5314428), NCT06959511, Phase 2: Zanzalintinib in advanced thyroid cancer; this thyroid cancer type is not named
- post-transplant lymphoproliferative disease (MONDO_0019088) / Mivavotinib (CHEMBL3979920), NCT02000934, Phase 1: TAK-659 (mivavotinib) in solid tumours and lymphoma; this subtype not named in record
- primary cutaneous T-cell non-Hodgkin lymphoma (MONDO_0000607) / ASTX-660 (CHEMBL4173974), NCT02503423, Phase 1/2: ASTX660 in advanced solid tumours and lymphomas; this tumour type is not named in the record
- primary peritoneal carcinoma (MONDO_0015686) / Quisinostat (CHEMBL2105763), NCT02948075, Phase 2: Record lists ovarian cancer only; primary peritoneal cancer is not named
- primary peritoneal carcinoma (MONDO_0015686) / Radium (CHEMBL4300465), NCT06504147, Phase 2: Radspherin in ovarian cancer with peritoneal spread; primary peritoneal carcinoma is not named
- primary peritoneal carcinoma (MONDO_0015686) / Xevinapant (CHEMBL2158051), NCT04122625, Phase 1/2: Debio 1143 with nivolumab in solid tumours; this cancer is not named in the record
- prostate cancer (MONDO_0008315) / CT-7001 (CHEMBL4297488), NCT03363893, Phase 1/2: CT7001 in advanced solid malignancies; this cancer is not named in the record
- prostate cancer (MONDO_0008315) / Inupadenant (CHEMBL4650331), NCT03873883, Phase 1: EOS100850 (inupadenant) in solid tumours; this cancer is not named in the record
- prostate cancer (MONDO_0008315) / JBI-802 Free Base (CHEMBL5316158), NCT05268666, Phase 1/2: JBI-802 in advanced solid tumours; this cancer is not named in the record
- small cell lung carcinoma (MONDO_0008433) / JBI-802 Free Base (CHEMBL5316158), NCT05268666, Phase 1/2: JBI-802 in advanced solid tumours; this cancer is not named in the record
- small cell lung carcinoma (MONDO_0008433) / Parsaclisib (CHEMBL4297615), NCT02646748, Phase 1: Record lists lung cancer without subtype; this lung cancer type is not named
- small cell lung carcinoma (MONDO_0008433) / Pulrodemstat (CHEMBL4651180), NCT04350463, Phase 2: CC-90011 with nivolumab in advanced cancers; this lung cancer type is not named
- small cell lung carcinoma (MONDO_0008433) / Xevinapant (CHEMBL2158051), NCT04122625, Phase 1/2: Debio 1143 with nivolumab in solid tumours; this cancer is not named in the record
- splenic marginal zone lymphoma (MONDO_0019462) / Pulrodemstat (CHEMBL4651180), NCT02875223, Phase 1: CC-90011 in solid tumours and NHL; this subtype is not named in the record
- squamous cell lung carcinoma (MONDO_0005097) / ASP-5878 (CHEMBL4594428), NCT02038673, Phase 1: ASP5878 phase 1 in solid tumours; this cancer type not named in record
- triple-negative breast carcinoma (MONDO_0005494) / BOS-172722 (CHEMBL3924132), NCT03328494, Phase 1: BOS172722 in advanced non-haematologic cancers; TNBC is not named in the record
- triple-negative breast carcinoma (MONDO_0005494) / CT-7001 (CHEMBL4297488), NCT03363893, Phase 1/2: CT7001 in advanced solid malignancies; this cancer is not named in the record
- triple-negative breast carcinoma (MONDO_0005494) / Inupadenant (CHEMBL4650331), NCT03873883, Phase 1: EOS100850 (inupadenant) in solid tumours; this cancer is not named in the record
- triple-negative breast carcinoma (MONDO_0005494) / Xevinapant (CHEMBL2158051), NCT01930292, Phase 1: Debio 1143 with chemo in advanced solid tumours; this cancer type not named in record
- urothelial carcinoma (MONDO_0040679) / ASP-5878 (CHEMBL4594428), NCT02038673, Phase 1: ASP5878 phase 1 in solid tumours; this cancer type not named in record
- Waldenstrom macroglobulinemia (MONDO_0100280) / Sovleplenib (CHEMBL5095034), NCT02503033, Phase 1: HMPL-523 in hematologic malignancies; this subtype is not named in the record

## UNSURE: company codes only (the record names only a code) (15)

- acute respiratory distress syndrome (MONDO_0006502) / Aspirin Trelamine (CHEMBL5314595), NCT05212818, Phase 2: Record names only TF0023 in COVID-19 pneumonia; cannot confirm it is aspirin trelamine
- chronic myelomonocytic leukemia (MONDO_0020311) / Beroterkib Anhydrous (CHEMBL4847260), NCT06284460, Phase 1/2: Record names only ASTX029 in RAS-mutant MDS and MDS/MPN; cannot confirm it is beroterkib
- HIV-1 infection (EFO_0000180) / Zegruvirimat (CHEMBL6067965), NCT06061081, Phase 2: Record names only VH3739937 in HIV-1; cannot confirm it is zegruvirimat
- ischemic stroke (MONDO_1060198) / Aspirin Trelamine (CHEMBL5314595), NCT02785120, Phase 2: Record names only TF0023 spray in ischemic stroke; cannot confirm it is aspirin trelamine
- Lipedema (MONDO_0013577) / Utenpanium (CHEMBL5316162), NCT03492840, Phase 2: Record names only RZL-012 in lipedema; cannot confirm it is utenpanium
- lipoma (MONDO_0005106) / Utenpanium (CHEMBL5316162), NCT04229030, Phase 2: Record names only RZL-012 in Dercum's disease lipomas; cannot confirm it is utenpanium
- major depressive disorder (MONDO_0002009) / Tebitorexant (CHEMBL4802293), NCT04080752, Phase 2: Record names only JNJ-61393215 in depression with anxious distress; cannot confirm it is tebitorexant
- Multiple myeloma (HP_0006775) / Frenlosirsen (CHEMBL4650261), NCT04398485, Phase 1: Record names only ION251 in multiple myeloma; cannot confirm it is frenlosirsen
- myelodysplastic syndrome (MONDO_0018881) / Beroterkib Anhydrous (CHEMBL4847260), NCT06284460, Phase 1/2: Record names only ASTX029 in RAS-mutant MDS and MDS/MPN; cannot confirm it is beroterkib
- myelodysplastic/myeloproliferative neoplasm (MONDO_0006311) / Beroterkib Anhydrous (CHEMBL4847260), NCT06284460, Phase 1/2: Record names only ASTX029 in RAS-mutant MDS and MDS/MPN; cannot confirm it is beroterkib
- obesity disorder (MONDO_0011122) / Utenpanium (CHEMBL5316162), NCT03171415, Phase 2: Record names only RZL-012 in obesity; cannot confirm it is utenpanium
- osteoarthritis, knee (MONDO_0005416) / Ebaresdax (CHEMBL5095417), NCT05008835, Phase 2: Record names only ACP-044 in knee osteoarthritis pain; cannot confirm it is ebaresdax
- pneumonia (MONDO_0005249) / Aspirin Trelamine (CHEMBL5314595), NCT05212818, Phase 2: Record names only TF0023 in COVID-19 pneumonia; cannot confirm it is aspirin trelamine
- prostate cancer (MONDO_0008315) / Lutetium Tezuvotidexetan (CHEMBL6068768), NCT05413850, Phase 1/2: Record names 177Lu-rhPSMA-10.1 in prostate cancer; cannot confirm it is lutetium tezuvotidexetan
- psoriasis (MONDO_0005083) / Lomecitinib (CHEMBL5316168), NCT05730725, Phase 2: Record names only BMS-986322 in psoriasis; cannot confirm it is lomecitinib

## UNSURE: deuterated drugs (the record tests the deuterated form) (9)

- acquired angioedema (MONDO_0019624) / Crictibant (CHEMBL5095506), NCT07266805, Phase 3: Record tests deucrictibant (deuterated) in acquired angioedema; card names crictibant
- angioedema (MONDO_0010481) / Crictibant (CHEMBL5095506), NCT06669754, Phase 3: Record tests deucrictibant (deuterated) for HAE prophylaxis; card names crictibant
- COVID-19 (MONDO_0100096) / Remidevir (CHEMBL4876167), NCT05279235, Phase 3: Record tests JT001 (VV116, deuremidevir); card names remidevir, the non-deuterated form
- diabetic kidney disease (MONDO_0005016) / LISOFYLLINE, (S)- (CHEMBL4300766), NCT01487109, Phase 2: CTP-499 (deuterated analogue) in diabetic nephropathy; not confirmed the same molecule as (S)-lisofylline
- hereditary angioedema (MONDO_0019623) / Crictibant (CHEMBL5095506), NCT06343779, Phase 3: Record tests deucrictibant (deuterated); card names crictibant
- necrobiosis lipoidica (MONDO_0006583) / LISOFYLLINE, (S)- (CHEMBL4300766), NCT03698864, Phase 2: Record tests PCS499, a deuterated pentoxifylline analog, not lisofylline itself
- psoriasis vulgaris (EFO_1001494) / Envucitinib (CHEMBL5499275), NCT06586112, Phase 3: Record tests ESK-001 (envudeucitinib, deuterated) in plaque psoriasis; card names envucitinib
- systemic lupus erythematosus (MONDO_0007915) / Envucitinib (CHEMBL5499275), NCT05966480, Phase 2: Record tests ESK-001 (envudeucitinib, deuterated) in SLE; card names envucitinib
- uveitis (MONDO_0020283) / Envucitinib (CHEMBL5499275), NCT05953688, Phase 2: Record tests ESK-001 (envudeucitinib, deuterated); card names envucitinib

## UNSURE: other (29)

- Abdominal pain (HP_0002027) / Venglustat (CHEMBL4297611), NCT05206773, Phase 3: Venglustat in Fabry disease; pain is the target and the record lists only Fabry disease
- acute kidney injury (MONDO_0002492) / Isuzinaxib (CHEMBL4650894), NCT05758896, Phase 2: APX-115 around PCI for contrast-induced AKI; record does not say AKI is present at entry
- breast cancer (MONDO_0007254) / Samarium (CHEMBL4300244), NCT00429507, Phase 2: Trial uses Sm-153 EDTMP (lexidronam); card names plain samarium
- cardiovascular disorder (MONDO_0004995) / Alagebrium (CHEMBL2111081), NCT01014572, Phase 2: Alagebrium with exercise on diastolic function; condition is ventricular function, heart disease not clear as entry
- cognitive disorder (MONDO_0002039) / Dihydrexidine (CHEMBL25856), NCT02507206, Phase 2: Record condition is schizotypal personality disorder; working memory is the target outcome
- Cognitive impairment (HP_0100543) / JNJ-18038683 Free Base (CHEMBL4205783), NCT02466685, Phase 2: Record condition is bipolar disorder only; cognition is the target outcome, not a listed entry condition
- Cognitive impairment (HP_0100543) / Mitoquinone Cation (CHEMBL1229093), NCT06191965, Phase 2/3: MitoQ in early schizophrenia-spectrum disorder; cognition is a target, not clearly an entry condition
- corneal edema (MONDO_0006712) / Y-27632 (CHEMBL559147), NCT05309135, Phase 1: Record lists only HCEC-1 cell therapy for corneal edema; Y-27632 is not named
- Dyskinesia (HP_0100660) / Sarizotan (CHEMBL220808), NCT00009048, Phase 2: EMD 128130 (sarizotan) in Parkinson's disease; dyskinesia not a listed condition
- familial multiple nevi flammei (MONDO_0008094) / Talaporfin (CHEMBL2111186), NCT01924273, Phase 1: Talaporfin with laser in port-wine stain in general; familial multiple form not stated
- glioblastoma (MONDO_0018177) / Agatolimod (CHEMBL2103792), NCT00190424, Phase 2: Glioblastoma trial of "CpG-ODN"; record does not say it is CPG 7909 (agatolimod)
- glioblastoma (MONDO_0018177) / Cesium (CHEMBL4302507), NCT07195591, Phase 3: Record names GammaTile brachytherapy in glioblastoma; cesium is not named
- Headache (HP_0002315) / BGC-20-1531 Free Base (CHEMBL1628698), NCT00957983, Phase 1/2: BGC20-1531 in a PGE2 headache model; record does not show participants have headache disorder
- heart disorder (MONDO_0005267) / Alagebrium (CHEMBL2111081), NCT01014572, Phase 2: Alagebrium with exercise on diastolic function; condition is ventricular function, heart disease not clear as entry
- heart failure (MONDO_0005252) / Bucindolol (CHEMBL321582), NCT00000560, Phase 3: Heart failure trial (BEST), but record names only "adrenergic beta antagonists", not bucindolol
- hepatocellular carcinoma (MONDO_0007256) / Pyrazoloacridine (CHEMBL118841), NCT00003714, Phase 2: Conditions list liver cancer but title says kidney cancer
- hypotensive disorder (MONDO_0005468) / N-METHYL-D-GLUCAMINE Dithiocarbamate (CHEMBL4301787), NCT01672008, Phase 2: NOX-100 to prevent hypotension during hemodialysis; hypotension may be the outcome rather than an entry condition
- Insulin resistance (HP_0000855) / Eritoran (CHEMBL501259), NCT02321111, Phase 2: Eritoran on lipid-induced insulin resistance; participants may be healthy volunteers
- lung adenocarcinoma (MONDO_0005061) / Poziotinib (CHEMBL3545154), NCT01718847, Phase 2: Poziotinib in EGFR-TKI-resistant NSCLC; record does not say adenocarcinoma
- macular retinal edema (MONDO_0003005) / Sotrastaurin (CHEMBL565612), NCT00615693, Phase 2: AEB071 (sotrastaurin) in uveitis; record lists uveitis only, macular edema not an entry condition
- melanoma (MONDO_0005105) / Obatoclax (CHEMBL408194), NCT00724841, Phase 1/2: Record names obatoclax but title and other name say GMX1777, a different molecule; record looks mislabeled
- migraine disorder (MONDO_0005277) / Magnesium LACTATE, L- (CHEMBL6068765), NCT02322333, Phase 2/3: MLD10 (record says elemental magnesium) for migraine prevention in migraine patients; salt not confirmed as magnesium lactate
- neuropathic pain (EFO_0005762) / Venglustat (CHEMBL4297611), NCT05206773, Phase 3: Venglustat in Fabry disease; pain is the target and the record lists only Fabry disease
- osteosarcoma (MONDO_0009807) / Samarium (CHEMBL4300244), NCT01886105, Phase 2: Sm-153 EDTMP with radiotherapy in osteosarcoma; card names samarium, not the Sm-153 EDTMP complex
- premenstrual tension (MONDO_0004169) / Hypericin (CHEMBL286494), NCT01365676, Phase 3: HIPERICIN product (St John's wort extract) with GAMALINE in PMS; not hypericin itself
- rheumatoid arthritis (MONDO_0008383) / LX-2931 (CHEMBL1852164), NCT00903383, Phase 2: Record names LX3305 in rheumatoid arthritis; not confirmed to be the same molecule as LX-2931
- sarcopenia (EFO_1000653) / Cetylpyridinium (CHEMBL305906), NCT02297997, Early Phase 1: Cetylpyridinium for prevention of sarcopenia; not clear participants have sarcopenia
- small cell lung carcinoma (MONDO_0008433) / Cediranib (CHEMBL491473), NCT00245063, Phase 2: Title says small cell lung cancer but condition says non-small cell
- tumor of meninges (MONDO_0016743) / Berubicin (CHEMBL2110580), NCT00527410, Phase 1: RTA 744 in neoplastic meningitis (leptomeningeal metastasis), not a primary meningeal tumour

## Right, but left out until they have a display name (15)

The D1 read marked these RIGHT, but the name shown on the card is a bare id, a placeholder or an element rather than the medicine's name. They are not on the allow list.

- head and neck cancer (MONDO_0005627) / "Cesium" (CHEMBL4302507), NCT02467738, Early Phase 1: Cesium-131 brachytherapy after resection of recurrent head and neck carcinoma
- obesity disorder (MONDO_0011122) / "CHEMBL4301607" (CHEMBL4301607), NCT01719185, Early Phase 1: Phentermine with vitamin B12 in obese patients (card shows a bare ChEMBL id as the medicine name)
- psoriasis (MONDO_0005083) / "CHEMBL4301607" (CHEMBL4301607), NCT00350116, Phase 3: Topical vitamin B12 in plaque psoriasis (CHEMBL4301607 is vitamin B12's parent)
- acute lymphoblastic leukemia (MONDO_0004967) / "Melk Inhibitor" (CHEMBL3688339), NCT02795520, Phase 1/2: OTS167 (MELK inhibitor) in AML, ALL, MDS, CML and MPN
- acute myeloid leukemia (MONDO_0018874) / "Melk Inhibitor" (CHEMBL3688339), NCT02795520, Phase 1/2: OTS167 (MELK inhibitor) in AML, ALL, MDS, CML and MPN
- breast cancer (MONDO_0007254) / "Melk Inhibitor" (CHEMBL3688339), NCT02926690, Phase 1: Oral MELK inhibitor OTS167 in advanced breast cancer and TNBC
- chronic myeloid leukemia (MONDO_0011996) / "Melk Inhibitor" (CHEMBL3688339), NCT02795520, Phase 1/2: OTS167 (MELK inhibitor) in AML, ALL, MDS, CML and MPN
- myelodysplastic syndrome (MONDO_0018881) / "Melk Inhibitor" (CHEMBL3688339), NCT02795520, Phase 1/2: OTS167 (MELK inhibitor) in AML, ALL, MDS, CML and MPN
- myeloproliferative neoplasm (MONDO_0020076) / "Melk Inhibitor" (CHEMBL3688339), NCT02795520, Phase 1/2: OTS167 (MELK inhibitor) in AML, ALL, MDS, CML and MPN
- triple-negative breast carcinoma (MONDO_0005494) / "Melk Inhibitor" (CHEMBL3688339), NCT02926690, Phase 1: Oral MELK inhibitor OTS167 in advanced breast cancer and TNBC
- Stress urinary incontinence (HP_0010992) / "Parent Of TAS-303" (CHEMBL5095507), NCT02906683, Phase 2: TAS-303 in women with stress urinary incontinence
- non-small cell lung carcinoma (MONDO_0005233) / "Radium" (CHEMBL4300465), NCT02283749, Phase 2: Radium-223 in NSCLC with bone metastases
- ovarian cancer (MONDO_0008170) / "Radium" (CHEMBL4300465), NCT06504147, Phase 2: Radspherin (radium-224) in ovarian cancer with peritoneal metastasis
- ovarian carcinoma (MONDO_0005140) / "Radium" (CHEMBL4300465), NCT03732768, Phase 1: Radspherin (radium-224) in recurrent ovarian cancer with peritoneal carcinomatosis
- prostate cancer (MONDO_0008315) / "Radium" (CHEMBL4300465), NCT02194842, Phase 3: Radium-223 with enzalutamide in metastatic CRPC (PEACE III)
