Flags are leads for a person to read. A flag is not a finding.

# OTHER_TYPE review (ticket OTHER1)

Report only. No page, .json, MCP answer or pinned test was touched, and the build fingerprint is the same as main.

What was read: the trials file of 2026-12-07 and Open Targets release 26.12 (the files named in moonlight/trials_pin.json and moonlight/ot_pin.json, downloaded from storage.googleapis.com and checked against the pinned sha256), pages.sqlite built from them with scripts/build_pages.py, and openFDA's label answers read by scripts/label_check.py. No label text is copied here: each row gives the disease, the subtype name the label's indications name (the name of a sibling disease in Open Targets, at most three per row), and the card's own Source record link.

OTHER_TYPE means: on a main-list row of the Approved tab, the label's indications name a sibling type (another child of this disease's parent) that is neither this disease nor one of its narrower types.

## Counts

| | Rows |
|---|---|
| Main-list rows on the Approved tab | 5536 |
| Main-list rows checked against a label | 3613 |
| Main-list rows flagged OTHER_TYPE | 727 |
| Medicines with at least one flagged row | 362 |
| Diseases with at least one flagged row | 224 |
| Flagged rows whose label also has the NARROWER_TYPE flag | 121 |
| Flagged rows whose label also has the DISEASE_NOT_NAMED flag | 60 |
| Flagged rows whose label also has the COMBINATION flag | 38 |

## Medicines, most flagged rows first

| Medicine | Flagged rows |
|---|---|
| Prednisolone | 31 |
| Prednisone | 31 |
| Dexamethasone | 30 |
| Cortisone | 24 |
| Methylprednisolone | 15 |
| Hydrocortisone | 12 |
| Doxycycline | 9 |
| Triamcinolone Acetonide | 8 |
| Naproxen | 6 |
| Amphotericin B | 5 |
| Canakinumab | 5 |
| Ibuprofen | 5 |
| Menthol | 5 |
| Methotrexate | 5 |
| Betamethasone | 4 |
| Clindamycin | 4 |
| Diphenhydramine | 4 |
| Doxorubicin | 4 |
| Esomeprazole | 4 |
| Etanercept | 4 |
| Famotidine | 4 |
| Omeprazole | 4 |
| Ondansetron | 4 |
| Sodium Bicarbonate | 4 |
| Valacyclovir | 4 |
| Acyclovir | 3 |
| Adalimumab | 3 |
| Amiodarone | 3 |
| Amlodipine | 3 |
| Aprepitant | 3 |
| Aspirin | 3 |
| Atorvastatin | 3 |
| Azelastine | 3 |
| Baclofen | 3 |
| Bevacizumab | 3 |
| Capsaicin | 3 |
| Carbinoxamine | 3 |
| Celecoxib | 3 |
| Certolizumab Pegol | 3 |
| Dexchlorpheniramine | 3 |
| Famciclovir | 3 |
| Gentamicin | 3 |
| Heparin | 3 |
| Indomethacin | 3 |
| Infliximab | 3 |
| Isopropyl Alcohol | 3 |
| Lidocaine | 3 |
| Meclizine | 3 |
| Meclofenamic Acid | 3 |
| Meloxicam | 3 |
| Metoclopramide | 3 |
| Miltefosine | 3 |
| Minocycline | 3 |
| Niacin | 3 |
| Oxaprozin | 3 |
| Pilocarpine | 3 |
| Rituximab | 3 |
| Secukinumab | 3 |
| Streptomycin | 3 |
| Voriconazole | 3 |
| Abatacept | 2 |
| Aceclofenac | 2 |
| Acetaminophen | 2 |
| Alprazolam | 2 |
| Alteplase | 2 |
| Azithromycin | 2 |
| Bendamustine | 2 |
| Botulinum Toxin Type A | 2 |
| Brentuximab Vedotin | 2 |
| Bretylium | 2 |
| Brimonidine | 2 |
| Cefazolin | 2 |
| Ceftriaxone | 2 |
| Cemiplimab | 2 |
| Ciclesonide | 2 |
| Cilastatin | 2 |
| Clarithromycin | 2 |
| Clozapine | 2 |
| Desloratadine | 2 |
| Dexlansoprazole | 2 |
| Diazepam | 2 |
| Diclofenac | 2 |
| Diflunisal | 2 |
| Docetaxel | 2 |
| Dorzolamide | 2 |
| Dronabinol | 2 |
| Estradiol | 2 |
| ESTROGENS, Conjugated | 2 |
| ESTROGENS, Conjugated Synthetic A | 2 |
| ESTROGENS, Esterified | 2 |
| Estrone Sulfuric Acid | 2 |
| Etodolac | 2 |
| Ezetimibe | 2 |
| Fenoprofen | 2 |
| Fluoxetine | 2 |
| Formoterol | 2 |
| Gemcitabine | 2 |
| Golimumab | 2 |
| Granisetron | 2 |
| Idelalisib | 2 |
| Imipenem | 2 |
| Insulin Detemir | 2 |
| Insulin Glargine | 2 |
| Ivabradine | 2 |
| Ivermectin | 2 |
| Ketoconazole | 2 |
| Ketoprofen | 2 |
| Lansoprazole | 2 |
| Latanoprost | 2 |
| Levocetirizine | 2 |
| Metronidazole | 2 |
| Mometasone | 2 |
| Montelukast | 2 |
| Nabumetone | 2 |
| Ospemifene | 2 |
| Paclitaxel | 2 |
| Paliperidone | 2 |
| Palonosetron | 2 |
| Pantoprazole | 2 |
| Paroxetine | 2 |
| Penicillin V | 2 |
| Piroxicam | 2 |
| Pitavastatin | 2 |
| Praziquantel | 2 |
| Propafenone | 2 |
| Quetiapine | 2 |
| Ranitidine | 2 |
| Rilonacept | 2 |
| Rosuvastatin | 2 |
| Salicylic Acid | 2 |
| Salmeterol | 2 |
| Simvastatin | 2 |
| Sulindac | 2 |
| Synthetic Conjugated ESTROGENS, B | 2 |
| Tazarotene | 2 |
| Terbutaline | 2 |
| Tetracycline | 2 |
| Timolol | 2 |
| Tinidazole | 2 |
| Tiotropium | 2 |
| Tocilizumab | 2 |
| Tolmetin | 2 |
| Trabectedin | 2 |
| Venlafaxine | 2 |
| Zinc Oxide | 2 |
| Acetazolamide | 1 |
| Acetylcysteine | 1 |
| Adenosine | 1 |
| Albiglutide | 1 |
| Alendronic Acid | 1 |
| Alogliptin | 1 |
| Alosetron | 1 |
| Amantadine | 1 |
| Amikacin | 1 |
| Amoxicillin | 1 |
| Ampicillin | 1 |
| Arformoterol | 1 |
| Aripiprazole | 1 |
| Ascorbic Acid | 1 |
| Asparaginase | 1 |
| Auranofin | 1 |
| Azacitidine | 1 |
| Belimumab | 1 |
| Betaxolol | 1 |
| Bimatoprost | 1 |
| Biotin | 1 |
| Bisacodyl | 1 |
| Brinzolamide | 1 |
| Bromocriptine | 1 |
| Budesonide | 1 |
| Buspirone | 1 |
| Calcitriol | 1 |
| Calcium Carbonate | 1 |
| Canagliflozin | 1 |
| Capecitabine | 1 |
| Carbamazepine | 1 |
| Cariprazine | 1 |
| Caspofungin | 1 |
| Cefaclor | 1 |
| Cefadroxil | 1 |
| Cefdinir | 1 |
| Cefditoren Pivoxil | 1 |
| Cefixime | 1 |
| Cefoxitin | 1 |
| Cefprozil ANHYDROUS, (E)- | 1 |
| Cefuroxime Axetil | 1 |
| Chlorhexidine | 1 |
| Chloroquine | 1 |
| Cholecalciferol | 1 |
| Cholestyramine | 1 |
| Ciclopirox | 1 |
| Cinacalcet | 1 |
| Ciprofloxacin | 1 |
| Clavulanic Acid | 1 |
| Clomiphene | 1 |
| Clotrimazole | 1 |
| Coal Tar | 1 |
| Colesevelam | 1 |
| Corticorelin Ovine Triflutate | 1 |
| Corticotropin | 1 |
| Cromolyn | 1 |
| Cupric Sulfate | 1 |
| Cyanocobalamin | 1 |
| Cyclophosphamide | 1 |
| Cyclosporine | 1 |
| Cyproheptadine | 1 |
| Daptomycin | 1 |
| Darbepoetin Alfa | 1 |
| Darifenacin | 1 |
| Decitabine | 1 |
| Deferiprone | 1 |
| Desmopressin | 1 |
| Dexbrompheniramine | 1 |
| Dextroamphetamine | 1 |
| Diltiazem | 1 |
| Disopyramide | 1 |
| Docusate | 1 |
| Dolasetron | 1 |
| Dopamine | 1 |
| Doxepin | 1 |
| Duloxetine | 1 |
| Duvelisib | 1 |
| Empagliflozin | 1 |
| Ephedrine | 1 |
| Epinephrine | 1 |
| Ertugliflozin | 1 |
| Escitalopram | 1 |
| Everolimus | 1 |
| Fedratinib | 1 |
| Fenofibrate | 1 |
| Ferrous Fumarate | 1 |
| Ferrous Gluconate Anhydrous | 1 |
| Fesoterodine | 1 |
| Flecainide | 1 |
| Flucytosine | 1 |
| Fluticasone | 1 |
| Fluvastatin | 1 |
| Folic Acid | 1 |
| Follitropin | 1 |
| Fosaprepitant | 1 |
| Fosfomycin | 1 |
| Gabapentin | 1 |
| Glimepiride | 1 |
| Glipizide | 1 |
| Griseofulvin | 1 |
| Hydrogen Peroxide | 1 |
| Hydroquinone | 1 |
| Hydroxychloroquine | 1 |
| Hydroxypropyl Cellulose | 1 |
| Hydroxyzine | 1 |
| Indacaterol | 1 |
| Insulin Degludec | 1 |
| Intrinsic Factor | 1 |
| Ipilimumab | 1 |
| Ipratropium | 1 |
| Iron Dextran | 1 |
| Isavuconazonium | 1 |
| Isoproterenol | 1 |
| Itraconazole | 1 |
| Ixekizumab | 1 |
| Latanoprostene Bunod | 1 |
| Levobunolol | 1 |
| Levothyroxine | 1 |
| Linagliptin | 1 |
| Liothyronine | 1 |
| Lixisenatide | 1 |
| Loratadine | 1 |
| Loteprednol Etabonate | 1 |
| Lovastatin | 1 |
| Luliconazole | 1 |
| Luspatercept | 1 |
| Magnesium Sulfate | 1 |
| Manganese Sulfate Anhydrous | 1 |
| Meropenem | 1 |
| Metaproterenol | 1 |
| Methamphetamine | 1 |
| Methazolamide | 1 |
| Methoxy Polyethylene GLYCOL-EPOETIN Beta | 1 |
| Methyl Salicylate | 1 |
| Mexiletine | 1 |
| Miconazole | 1 |
| Midostaurin | 1 |
| Mirabegron | 1 |
| Misoprostol | 1 |
| Naftifine | 1 |
| Nateglinide | 1 |
| Netarsudil | 1 |
| Netupitant | 1 |
| Niacinamide | 1 |
| Nizatidine | 1 |
| Obinutuzumab | 1 |
| Octreotide | 1 |
| Ofloxacin | 1 |
| Olanzapine | 1 |
| Olodaterol | 1 |
| Omalizumab | 1 |
| Orlistat | 1 |
| Oxazepam | 1 |
| Oxiconazole | 1 |
| Oxybutynin | 1 |
| Oxytocin | 1 |
| Pegaptanib Sodium | 1 |
| Phytonadione | 1 |
| Pimavanserin | 1 |
| Pioglitazone | 1 |
| Posaconazole | 1 |
| Potassium Iodide | 1 |
| Pravastatin | 1 |
| Pregabalin | 1 |
| Procainamide | 1 |
| Promethazine | 1 |
| Propylthiouracil | 1 |
| Pseudoephedrine | 1 |
| Pyridoxine | 1 |
| Quinidine | 1 |
| Ramipril | 1 |
| Ravulizumab | 1 |
| Riboflavin | 1 |
| Riociguat | 1 |
| Rolapitant | 1 |
| Sacubitril | 1 |
| Sarilumab | 1 |
| Scopolamine | 1 |
| Sertraline | 1 |
| Sitagliptin | 1 |
| Sodium Ascorbate | 1 |
| Sodium Citrate | 1 |
| Solifenacin | 1 |
| Sotalol | 1 |
| Stannous Fluoride | 1 |
| Sulconazole | 1 |
| Sulfasalazine | 1 |
| Tafluprost | 1 |
| Tapentadol | 1 |
| Temozolomide | 1 |
| Testosterone | 1 |
| Theophylline | 1 |
| Thiamine Ion | 1 |
| Thiotepa | 1 |
| Tipiracil | 1 |
| Tobramycin | 1 |
| Tofacitinib | 1 |
| Tolnaftate | 1 |
| Tolterodine | 1 |
| Topiramate | 1 |
| Trastuzumab | 1 |
| Trastuzumab Deruxtecan | 1 |
| Travoprost | 1 |
| Triamcinolone | 1 |
| Trifluridine | 1 |
| Trimethobenzamide | 1 |
| Trospium | 1 |
| Tucatinib | 1 |
| Umbralisib | 1 |
| Ustekinumab | 1 |
| Valproic Acid | 1 |
| Valsartan | 1 |
| Vedolizumab | 1 |
| Vibegron | 1 |
| Warfarin | 1 |
| Zinc Sulfate | 1 |
| Zoledronic Acid | 1 |

## Rows by medicine

### Prednisolone (31)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ankylosing spondylitis | psoriatic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| asthma | Aspiration; meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=26c4a7ad-934a-4b10-809e-82ac53306266 |
| atopic eczema | psoriasis; contact dermatitis; dermatomyositis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=26c4a7ad-934a-4b10-809e-82ac53306266 |
| chorioretinitis | iridocyclitis; iritis; posterior uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| chronic obstructive pulmonary disease | bronchiolitis; pneumonitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5b3201f8-fa99-41bf-84c1-4e9355a58ce6 |
| contact dermatitis | psoriasis; seborrheic dermatitis; dermatomyositis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| Crohn disease | colitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=26c4a7ad-934a-4b10-809e-82ac53306266 |
| dermatitis herpetiformis | pemphigus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| dermatomyositis | lupus erythematosus; rheumatoid arthritis; psoriasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| erythema multiforme | dermatitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| exfoliative dermatitis | psoriasis; contact dermatitis; seborrheic dermatitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| frozen shoulder | tenosynovitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| gout | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| iridocyclitis | chorioretinitis; iritis; posterior uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| iritis | chorioretinitis; posterior uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| juvenile idiopathic arthritis | synovitis; osteoarthritis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=26c4a7ad-934a-4b10-809e-82ac53306266 |
| keratitis | conjunctivitis; uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| non-autoimmune hemolytic anemia | autoimmune hemolytic anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| optic neuritis | meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| osteoarthritis | synovitis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=26c4a7ad-934a-4b10-809e-82ac53306266 |
| pneumonia | aspiration pneumonitis; keratitis; conjunctivitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| posterior uveitis | chorioretinitis; iridocyclitis; iritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| psoriasis | contact dermatitis; seborrheic dermatitis; dermatomyositis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| pulmonary fibrosis | hypersensitivity pneumonitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9f4b181e-2675-40c6-a3d7-a8fe671230c1 |
| rheumatoid arthritis | synovitis; osteoarthritis; lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=26c4a7ad-934a-4b10-809e-82ac53306266 |
| seborrheic dermatitis | psoriasis; contact dermatitis; dermatomyositis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| synovitis | osteoarthritis; rheumatoid arthritis; rheumatic disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| tenosynovitis | bursitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| type III hypersensitivity disease | lupus erythematosus; systemic lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=863ad743-eec0-46f0-beba-c1556384c636 |
| uveitis | pneumonia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1e379543-c4cf-4e72-953b-db15b7f0c2a1 |

### Prednisone (31)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ankylosing spondylitis | psoriatic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| arthritic joint disease | epicondylitis; bursitis; tenosynovitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| asthma | Aspiration; meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| atopic eczema | psoriasis; contact dermatitis; dermatomyositis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| brain neoplasm | multiple sclerosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=281ab967-7565-4bef-9c0c-a646589c671e |
| bursitis | tenosynovitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0102376b-8b25-43fc-9657-bee3d3041f6d |
| chorioretinitis | iridocyclitis; iritis; posterior uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| contact dermatitis | psoriasis; seborrheic dermatitis; dermatomyositis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| Crohn disease | colitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| dermatitis herpetiformis | pemphigus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| dermatomyositis | lupus erythematosus; rheumatoid arthritis; psoriasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| erythema multiforme | dermatitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| exfoliative dermatitis | psoriasis; contact dermatitis; seborrheic dermatitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| gout | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| iridocyclitis | chorioretinitis; iritis; posterior uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| iritis | chorioretinitis; posterior uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| juvenile idiopathic arthritis | synovitis; osteoarthritis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| keratitis | conjunctivitis; uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| non-autoimmune hemolytic anemia | autoimmune hemolytic anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| optic neuritis | meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| osteoarthritis | synovitis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| pneumonia | aspiration pneumonitis; keratitis; conjunctivitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| posterior uveitis | chorioretinitis; iridocyclitis; iritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| psoriasis | contact dermatitis; seborrheic dermatitis; dermatomyositis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| rheumatoid arthritis | synovitis; osteoarthritis; lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| seasonal allergic rhinitis | perennial allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| seborrheic dermatitis | psoriasis; contact dermatitis; dermatomyositis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| synovitis | osteoarthritis; rheumatoid arthritis; rheumatic disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| tenosynovitis | bursitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |
| type III hypersensitivity disease | lupus erythematosus; systemic lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0016c77a-64fa-45a1-8721-4fd3a826a885 |

### Dexamethasone (30)

| Disease | Subtype the label names | Source record |
|---|---|---|
| adrenal gland hyperfunction | adrenocortical insufficiency | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| ankylosing spondylitis | psoriatic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| asthma | meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2f385450-cf96-4a17-9ea0-23a4f68c08c4 |
| atopic eczema | psoriasis; contact dermatitis; exfoliative dermatitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| chorioretinitis | iridocyclitis; iritis; posterior uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| contact dermatitis | psoriasis; seborrheic dermatitis; exfoliative dermatitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| Crohn disease | colitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| dermatitis | erythema multiforme; edema | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2f385450-cf96-4a17-9ea0-23a4f68c08c4 |
| dermatitis herpetiformis | pemphigus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| erythema multiforme | dermatitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| exfoliative dermatitis | psoriasis; contact dermatitis; seborrheic dermatitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| frozen shoulder | tenosynovitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ce01733f-33b7-483e-9bc4-cf43937e6998 |
| gout | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| iridocyclitis | chorioretinitis; iritis; posterior uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| iritis | chorioretinitis; posterior uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| juvenile idiopathic arthritis | synovitis; osteoarthritis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| keratitis | conjunctivitis; uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| non-autoimmune hemolytic anemia | autoimmune hemolytic anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| optic neuritis | meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| osteoarthritis | synovitis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| pneumonia | aspiration pneumonitis; keratitis; conjunctivitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| posterior uveitis | chorioretinitis; iridocyclitis; iritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| psoriasis | contact dermatitis; seborrheic dermatitis; exfoliative dermatitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ce01733f-33b7-483e-9bc4-cf43937e6998 |
| rheumatoid arthritis | synovitis; osteoarthritis; lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| seasonal allergic rhinitis | perennial allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| seborrheic dermatitis | psoriasis; contact dermatitis; exfoliative dermatitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| synovitis | osteoarthritis; rheumatoid arthritis; rheumatic disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| tenosynovitis | bursitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=320747b3-5cf1-4e0c-b670-c6a9e72a8845 |
| type III hypersensitivity disease | lupus erythematosus; systemic lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2f385450-cf96-4a17-9ea0-23a4f68c08c4 |

### Cortisone (24)

| Disease | Subtype the label names | Source record |
|---|---|---|
| allergic disease | systemic lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| aplastic anemia | Hemolytic anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| asthma | Aspiration; meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| atopic eczema | psoriasis; contact dermatitis; dermatomyositis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| contact dermatitis | psoriasis; seborrheic dermatitis; dermatomyositis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| dermatitis herpetiformis | pemphigus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| dermatomyositis | lupus erythematosus; rheumatoid arthritis; psoriasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| enteritis | colitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| erythema multiforme | dermatitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| exfoliative dermatitis | psoriasis; contact dermatitis; seborrheic dermatitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| frozen shoulder | tenosynovitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| gout | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f7548498-142c-4feb-83ed-4c20dcd6108b |
| iridocyclitis | chorioretinitis; iritis; posterior uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| iritis | chorioretinitis; posterior uveitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| juvenile idiopathic arthritis | synovitis; osteoarthritis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| non-autoimmune hemolytic anemia | autoimmune hemolytic anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| osteoarthritis | synovitis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| pneumonia | aspiration pneumonitis; keratitis; conjunctivitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f7548498-142c-4feb-83ed-4c20dcd6108b |
| posterior uveitis | chorioretinitis; iridocyclitis; iritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f7548498-142c-4feb-83ed-4c20dcd6108b |
| rheumatoid arthritis | synovitis; osteoarthritis; lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f7548498-142c-4feb-83ed-4c20dcd6108b |
| seborrheic dermatitis | psoriasis; contact dermatitis; dermatomyositis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| synovitis | osteoarthritis; rheumatoid arthritis; rheumatic disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |
| tenosynovitis | bursitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=85cfed58-e5f1-4170-8d83-60e6bebd3610 |

### Methylprednisolone (15)

| Disease | Subtype the label names | Source record |
|---|---|---|
| asthma | Aspiration; meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d7c3b1f-d60e-43f3-8d7d-fb0cd6036350 |
| atopic eczema | psoriasis; contact dermatitis; dermatomyositis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d7c3b1f-d60e-43f3-8d7d-fb0cd6036350 |
| bursitis | tenosynovitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f27afd42-f81e-483a-ad1a-e0ea03c4f63e |
| Crohn disease | colitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d7c3b1f-d60e-43f3-8d7d-fb0cd6036350 |
| dermatitis | erythema multiforme | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b1447b82-9e72-4e93-97c3-51fe7484517f |
| frozen shoulder | tenosynovitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4c0dd824-b099-47c3-aaf5-f6ddb873b3ee |
| juvenile idiopathic arthritis | synovitis; osteoarthritis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f27afd42-f81e-483a-ad1a-e0ea03c4f63e |
| osteoarthritis | synovitis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d7c3b1f-d60e-43f3-8d7d-fb0cd6036350 |
| pneumonia | aspiration pneumonitis; keratitis; conjunctivitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d7c3b1f-d60e-43f3-8d7d-fb0cd6036350 |
| posterior uveitis | chorioretinitis; iridocyclitis; iritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f27afd42-f81e-483a-ad1a-e0ea03c4f63e |
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d7c3b1f-d60e-43f3-8d7d-fb0cd6036350 |
| rheumatoid arthritis | synovitis; osteoarthritis; lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d7c3b1f-d60e-43f3-8d7d-fb0cd6036350 |
| tenosynovitis | bursitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d7c3b1f-d60e-43f3-8d7d-fb0cd6036350 |
| type III hypersensitivity disease | lupus erythematosus; systemic lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b1447b82-9e72-4e93-97c3-51fe7484517f |
| uveitis | pneumonia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=18dacdba-793c-490d-aa73-9e76bec41fae |

### Hydrocortisone (12)

| Disease | Subtype the label names | Source record |
|---|---|---|
| asthma | Aspiration; meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2596b87c-de70-4bfa-b2fc-cc5ad47093ce |
| atopic eczema | psoriasis; contact dermatitis; dermatomyositis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2596b87c-de70-4bfa-b2fc-cc5ad47093ce |
| bursitis | tenosynovitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4e16f4eb-5bd1-4143-9bf8-d852175a598a |
| Crohn disease | colitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2596b87c-de70-4bfa-b2fc-cc5ad47093ce |
| dermatitis | erythema multiforme; edema | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=65eefd58-b166-4d71-ade6-45c8fdf86922 |
| juvenile idiopathic arthritis | synovitis; osteoarthritis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4e16f4eb-5bd1-4143-9bf8-d852175a598a |
| osteoarthritis | synovitis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2596b87c-de70-4bfa-b2fc-cc5ad47093ce |
| pneumonia | aspiration pneumonitis; keratitis; conjunctivitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2596b87c-de70-4bfa-b2fc-cc5ad47093ce |
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4e16f4eb-5bd1-4143-9bf8-d852175a598a |
| rheumatoid arthritis | synovitis; osteoarthritis; lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4e16f4eb-5bd1-4143-9bf8-d852175a598a |
| tenosynovitis | bursitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4e16f4eb-5bd1-4143-9bf8-d852175a598a |
| type III hypersensitivity disease | lupus erythematosus; systemic lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=65eefd58-b166-4d71-ade6-45c8fdf86922 |

### Doxycycline (9)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anthrax infection | gonorrhea; bartonellosis; brucellosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=50490db4-9728-6d7e-e054-00144ff88e88 |
| brucellosis | gonorrhea; bartonellosis; granuloma inguinale | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=50490db4-9728-6d7e-e054-00144ff88e88 |
| gonorrhea | granuloma inguinale; bartonellosis; brucellosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=50490db4-9728-6d7e-e054-00144ff88e88 |
| malaria | spotted fever; typhus; listeriosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f9277bb8-982d-444d-9325-35d5c53a2d35 |
| ornithosis | gonorrhea; bartonellosis; brucellosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=50490db4-9728-6d7e-e054-00144ff88e88 |
| pneumonia | conjunctivitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e0e80435-1b6a-4361-8c8a-e432f8f23a1b |
| spotted fever | typhus; listeriosis; tularemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=50490db4-9728-6d7e-e054-00144ff88e88 |
| tularemia | spotted fever; typhus; listeriosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=50490db4-9728-6d7e-e054-00144ff88e88 |
| typhus | spotted fever; listeriosis; tularemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=50490db4-9728-6d7e-e054-00144ff88e88 |

### Triamcinolone Acetonide (8)

| Disease | Subtype the label names | Source record |
|---|---|---|
| asthma | meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9c798561-a746-4176-80b3-94e5f1210271 |
| bursitis | tenosynovitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=653ec195-0966-478d-be47-6b1ff158e111 |
| dermatitis | erythema multiforme; edema | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9c798561-a746-4176-80b3-94e5f1210271 |
| gout | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=179c5bbf-fc7f-43af-b817-a5b7633710ae |
| osteoarthritis | synovitis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=179c5bbf-fc7f-43af-b817-a5b7633710ae |
| rheumatoid arthritis | synovitis; osteoarthritis; lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=653ec195-0966-478d-be47-6b1ff158e111 |
| tenosynovitis | bursitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=653ec195-0966-478d-be47-6b1ff158e111 |
| type III hypersensitivity disease | lupus erythematosus; systemic lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9c798561-a746-4176-80b3-94e5f1210271 |

### Naproxen (6)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Back pain | toothache | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=002052df-83ac-4efd-926c-b60a8f64cec4 |
| gout | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4bbe6e74-b13e-4609-b4cc-aa0b00d66df8 |
| juvenile idiopathic arthritis | osteoarthritis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0879f244-ec2f-4091-b0e3-ca9c1475ab21 |
| osteoarthritis | rheumatoid arthritis; juvenile idiopathic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=02dcffa7-1968-4bd3-a801-eddeed1703e4 |
| rheumatoid arthritis | gout; osteoarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4bbe6e74-b13e-4609-b4cc-aa0b00d66df8 |
| tendinitis | rheumatoid arthritis; juvenile idiopathic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=02dcffa7-1968-4bd3-a801-eddeed1703e4 |

### Amphotericin B (5)

| Disease | Subtype the label names | Source record |
|---|---|---|
| aspergillosis | candidiasis; cryptococcosis; fusariosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5587db37-f21a-4a39-a319-e1077032ced9 |
| candidiasis | aspergillosis; cryptococcosis; fusariosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5587db37-f21a-4a39-a319-e1077032ced9 |
| cryptococcosis | candidiasis; aspergillosis; Zygomycosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a0a54943-9ce4-4f3e-b681-a1a9144c16ce |
| histoplasmosis | blastomycosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a0a54943-9ce4-4f3e-b681-a1a9144c16ce |
| Zygomycosis | candidiasis; aspergillosis; cryptococcosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a0a54943-9ce4-4f3e-b681-a1a9144c16ce |

### Canakinumab (5)

| Disease | Subtype the label names | Source record |
|---|---|---|
| cryopyrin-associated periodic syndrome | familial Mediterranean fever; mevalonate kinase deficiency | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d271f3b-e4f9-4d80-8dcf-28d49123f80e |
| familial Mediterranean fever | cryopyrin-associated periodic syndrome; mevalonate kinase deficiency | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d271f3b-e4f9-4d80-8dcf-28d49123f80e |
| juvenile idiopathic arthritis | autoinflammatory syndrome | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d271f3b-e4f9-4d80-8dcf-28d49123f80e |
| mevalonate kinase deficiency | cryopyrin-associated periodic syndrome; familial Mediterranean fever | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d271f3b-e4f9-4d80-8dcf-28d49123f80e |
| Muckle-Wells syndrome | familial cold autoinflammatory syndrome | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d271f3b-e4f9-4d80-8dcf-28d49123f80e |

### Ibuprofen (5)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Back pain | toothache | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=490e551c-0e80-3d95-e054-00144ff8d46c |
| influenza | common cold | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7249b0f9-b24c-4f7f-81f2-22473a4d5b0c |
| juvenile idiopathic arthritis | osteoarthritis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=07f01136-4649-4c5d-93c5-a8a7dbced9a1 |
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00872852-680a-41b3-901b-b991b12a176d |
| rheumatoid arthritis | osteoarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00872852-680a-41b3-901b-b991b12a176d |

### Menthol (5)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Arthralgia | Myalgia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=538d1229-f28a-4023-9019-0675315d178c |
| asthma | bronchitis; Cough | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=451dfafc-15ea-0ce8-e054-00144ff88e88 |
| bronchitis | asthma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=451dfafc-15ea-0ce8-e054-00144ff88e88 |
| Muscle spasm | Muscle stiffness | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2db23534-31bb-4897-b105-95039166f5a7 |
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=11f724d8-63cd-10d9-e054-00144ff8d46c |

### Methotrexate (5)

| Disease | Subtype the label names | Source record |
|---|---|---|
| breast cancer | lung cancer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=68623ad0-a395-4847-88d4-48413c1f4fcf |
| choriocarcinoma | hydatidiform mole | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=68623ad0-a395-4847-88d4-48413c1f4fcf |
| juvenile idiopathic arthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4767fe9f-aa42-46cd-8101-9df7101f55e1 |
| lung cancer | breast cancer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=68623ad0-a395-4847-88d4-48413c1f4fcf |
| non-Hodgkin lymphoma | Hodgkins lymphoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0e30eaef-5a09-4104-8a11-c32933eadeab |

### Betamethasone (4)

| Disease | Subtype the label names | Source record |
|---|---|---|
| asthma | meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1addcff1-1c03-44d9-b751-5c2ffbec7520 |
| dermatitis | erythema multiforme; edema | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1addcff1-1c03-44d9-b751-5c2ffbec7520 |
| tinea pedis | tinea corporis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e4e9f244-4a85-4c0d-9917-93182c4a6e87 |
| type III hypersensitivity disease | lupus erythematosus; systemic lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1addcff1-1c03-44d9-b751-5c2ffbec7520 |

### Clindamycin (4)

| Disease | Subtype the label names | Source record |
|---|---|---|
| abdominal abscess | lung abscess | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00088ecd-e45d-4080-b124-e66376ad7694 |
| lung abscess | pneumonia; abdominal abscess | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00088ecd-e45d-4080-b124-e66376ad7694 |
| pneumonia | lung abscess | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00088ecd-e45d-4080-b124-e66376ad7694 |
| respiratory tract infectious disorder | abscess | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00088ecd-e45d-4080-b124-e66376ad7694 |

### Diphenhydramine (4)

| Disease | Subtype the label names | Source record |
|---|---|---|
| dizziness | motion sickness | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0998947c-cfba-497e-bf7a-9c7f8fff1764 |
| motion sickness | dizziness | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=056b6032-c92d-458e-97d4-a964d1adb38a |
| Nausea | Vomiting | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=056b6032-c92d-458e-97d4-a964d1adb38a |
| Vomiting | Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=056b6032-c92d-458e-97d4-a964d1adb38a |

### Doxorubicin (4)

| Disease | Subtype the label names | Source record |
|---|---|---|
| bone sarcoma | soft tissue sarcoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00634b2b-4e48-4178-8877-28582af894ad |
| Hodgkins lymphoma | non-Hodgkin lymphoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00634b2b-4e48-4178-8877-28582af894ad |
| non-Hodgkin lymphoma | Hodgkins lymphoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00634b2b-4e48-4178-8877-28582af894ad |
| sarcoma | carcinoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00634b2b-4e48-4178-8877-28582af894ad |

### Esomeprazole (4)

| Disease | Subtype the label names | Source record |
|---|---|---|
| esophagitis | gastroesophageal reflux disease | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=adaf210b-9a04-42f0-8887-2e1252efd1e2 |
| gastric ulcer | duodenal ulcer; gastroesophageal reflux disease | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=61a5a84e-0194-4f11-91f8-83d7ac404932 |
| gastroesophageal reflux disease | gastric ulcer; esophagitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0a4e27bd-151c-462f-ac47-4d0a1105aa9d |
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9513589d-ef5d-4b8d-a90a-6adb6af2ae11 |

### Etanercept (4)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ankylosing spondylitis | psoriatic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a002b40c-097d-47a5-957f-7a7b1807af7f |
| juvenile idiopathic arthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a002b40c-097d-47a5-957f-7a7b1807af7f |
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2dc2ed4b-f234-4ccc-bd95-0b63ac3ef421 |
| rheumatoid arthritis | juvenile idiopathic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2dc2ed4b-f234-4ccc-bd95-0b63ac3ef421 |

### Famotidine (4)

| Disease | Subtype the label names | Source record |
|---|---|---|
| duodenal ulcer | gastric ulcer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1fdf16e5-145d-4c19-a318-fc6c10794b50 |
| esophagitis | gastroesophageal reflux disease | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4f1a0b58-f7c8-485e-a317-432e1c374d2f |
| gastric ulcer | duodenal ulcer; gastroesophageal reflux disease | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1fdf16e5-145d-4c19-a318-fc6c10794b50 |
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4493d4cd-ca8e-4b0a-9b65-b75e55bf8b9e |

### Omeprazole (4)

| Disease | Subtype the label names | Source record |
|---|---|---|
| duodenal ulcer | gastric ulcer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=009794ae-8199-4176-9dc6-4c5e752d845c |
| gastric ulcer | duodenal ulcer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=009794ae-8199-4176-9dc6-4c5e752d845c |
| gastroesophageal reflux disease | gastric ulcer; esophagitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00b0e183-eddc-4613-b506-94ef07db2c05 |
| osteoarthritis | rheumatoid arthritis; juvenile idiopathic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=baa47781-7151-4c75-a9a2-d2eac0a7d55e |

### Ondansetron (4)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Chemotherapy-induced nausea and vomiting | Vomiting; Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=04800a86-2391-44e6-8763-d65e8a916c26 |
| Nausea | Vomiting | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1b9c2d9f-62a8-4d26-a041-a598bc59e300 |
| post operative nausea and vomiting | Vomiting; Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0defd6c7-c493-4230-9e09-cc3784e480e2 |
| Vomiting | Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0b658a68-eb03-48dc-bf0b-bbc417f318fc |

### Sodium Bicarbonate (4)

| Disease | Subtype the label names | Source record |
|---|---|---|
| duodenal ulcer | gastric ulcer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a107804e-b308-4e79-9447-07d93016f70f |
| esophagitis | gastroesophageal reflux disease | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a107804e-b308-4e79-9447-07d93016f70f |
| gastric ulcer | duodenal ulcer; gastroesophageal reflux disease | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a107804e-b308-4e79-9447-07d93016f70f |
| gastroesophageal reflux disease | gastric ulcer; esophagitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=456ca6dc-1d19-4750-998f-406e84173959 |

### Valacyclovir (4)

| Disease | Subtype the label names | Source record |
|---|---|---|
| chickenpox | herpes zoster | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9d6b1146-e7c6-40d5-abe5-46321f4b9b1a |
| genital herpes | herpes labialis; herpes zoster | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d38cbdb-4e4d-4174-461d-7a3b6475e6a5 |
| herpes labialis | herpes zoster; genital herpes | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1ef0f51a-f730-435c-bc0d-2175fee91a9e |
| herpes zoster | chickenpox; genital herpes; herpes labialis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d38cbdb-4e4d-4174-461d-7a3b6475e6a5 |

### Acyclovir (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| chickenpox | herpes zoster | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0910335b-6796-459f-b97e-d7ef5439a060 |
| genital herpes | herpes simplex encephalitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=badf347b-eeee-4239-9c74-966f262925aa |
| herpes zoster | chickenpox; genital herpes | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0910335b-6796-459f-b97e-d7ef5439a060 |

### Adalimumab (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ankylosing spondylitis | psoriatic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=608d4f0d-b19f-46d3-749a-7159aa5f933d |
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=608d4f0d-b19f-46d3-749a-7159aa5f933d |
| rheumatoid arthritis | juvenile idiopathic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=608d4f0d-b19f-46d3-749a-7159aa5f933d |

### Amiodarone (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Ventricular arrhythmia | Tachycardia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=57df7b65-7829-4364-894f-ae4c2772c733 |
| ventricular fibrillation | ventricular tachycardia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=04efa7dc-7be0-495c-85a4-3d9d6ed5840a |
| ventricular tachycardia | ventricular fibrillation | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=04efa7dc-7be0-495c-85a4-3d9d6ed5840a |

### Amlodipine (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| coronary artery disorder | heart failure | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=003dd1ec-16f8-4f96-b6a8-c4689d35892a |
| Hypercholesterolemia | hyperlipidemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=909fad96-a941-443a-a39f-4f93607410fb |
| hyperlipidemia | diabetic kidney disease; Hypercholesterolemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=062bf1a0-9a29-4dee-a8cb-f0d051f4c0b1 |

### Aprepitant (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Chemotherapy-induced nausea and vomiting | Vomiting; Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=696f9e80-9cae-403b-de9e-078343ce4713 |
| Nausea | Vomiting; Chemotherapy-induced nausea and vomiting | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=d72e0e10-4557-41b0-b65d-d395468cad19 |
| post operative nausea and vomiting | Vomiting; Nausea; Chemotherapy-induced nausea and vomiting | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=db16d6b9-3b89-431d-97f9-9b4a8300e913 |

### Aspirin (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Back pain | toothache | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1118dc27-0a9e-4a48-b86c-1338bf28fecc |
| Dysmenorrhea | toothache | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4ca79a79-b977-40e5-87d6-fd7d7a1240a9 |
| Myalgia | toothache | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4ca79a79-b977-40e5-87d6-fd7d7a1240a9 |

### Atorvastatin (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| coronary artery disorder | heart failure | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=062bf1a0-9a29-4dee-a8cb-f0d051f4c0b1 |
| Hypercholesterolemia | hyperlipidemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00966aac-118a-4ee5-9230-a53a3ce5142e |
| hyperlipidemia | hypertriglyceridemia; Hypercholesterolemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00966aac-118a-4ee5-9230-a53a3ce5142e |

### Azelastine (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| perennial allergic rhinitis | seasonal allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ccb6046c-3c10-42c6-aa22-23192c21a5fa |
| seasonal allergic rhinitis | vasomotor rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0a1de051-166f-4b9e-9bdc-a9557b29770a |
| vasomotor rhinitis | seasonal allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0a1de051-166f-4b9e-9bdc-a9557b29770a |

### Baclofen (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| brain injury | multiple sclerosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e05080ef-53d9-4060-aaa4-86a6935467de |
| Rigidity | Spasticity | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4679a275-9307-4b0f-a2eb-2d83227ea84d |
| spinal cord disorder | palsy | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ffcc6de3-ecea-4c7b-b850-13b45563ca9e |

### Bevacizumab (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| colonic neoplasm | colorectal cancer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=939b5d1f-9fb2-4499-80ef-0607aa6b114e |
| colorectal adenocarcinoma | renal cell carcinoma; hepatocellular carcinoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=939b5d1f-9fb2-4499-80ef-0607aa6b114e |
| renal cell carcinoma | hepatocellular carcinoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=939b5d1f-9fb2-4499-80ef-0607aa6b114e |

### Capsaicin (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| arthritic joint disease | bursitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2db23534-31bb-4897-b105-95039166f5a7 |
| Muscle spasm | Muscle stiffness | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2db23534-31bb-4897-b105-95039166f5a7 |
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8820b651-cda0-4318-8ef8-903d1a79034e |

### Carbinoxamine (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| perennial allergic rhinitis | vasomotor rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1741b4f2-af49-43fe-8319-7b8a38fa25d2 |
| seasonal allergic rhinitis | vasomotor rhinitis; perennial allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1741b4f2-af49-43fe-8319-7b8a38fa25d2 |
| vasomotor rhinitis | perennial allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1741b4f2-af49-43fe-8319-7b8a38fa25d2 |

### Celecoxib (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| juvenile idiopathic arthritis | osteoarthritis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=05224473-27dc-4f6d-a52a-c40a7af2f2f4 |
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=05224473-27dc-4f6d-a52a-c40a7af2f2f4 |
| rheumatoid arthritis | osteoarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=05224473-27dc-4f6d-a52a-c40a7af2f2f4 |

### Certolizumab Pegol (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ankylosing spondylitis | psoriatic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b4c2c9dc-a0bb-4d64-a667-a67ebe88392d |
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b4c2c9dc-a0bb-4d64-a667-a67ebe88392d |
| rheumatoid arthritis | juvenile idiopathic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b4c2c9dc-a0bb-4d64-a667-a67ebe88392d |

### Dexchlorpheniramine (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| perennial allergic rhinitis | seasonal allergic rhinitis; vasomotor rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1950f4d6-7fc2-44cd-9f7d-1359315353fc |
| seasonal allergic rhinitis | vasomotor rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1950f4d6-7fc2-44cd-9f7d-1359315353fc |
| vasomotor rhinitis | seasonal allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1950f4d6-7fc2-44cd-9f7d-1359315353fc |

### Famciclovir (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| genital herpes | herpes labialis; herpes zoster | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0359a546-036b-a1d7-d32c-cd9137d82257 |
| herpes labialis | herpes zoster; genital herpes | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0359a546-036b-a1d7-d32c-cd9137d82257 |
| herpes zoster | genital herpes; herpes labialis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0359a546-036b-a1d7-d32c-cd9137d82257 |

### Gentamicin (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| conjunctivitis | keratitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=74c092e7-126c-57e3-e053-2a91aa0a6b94 |
| dermatitis | pyoderma; paronychia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f986fa2a-e667-452f-be4c-bad8588af525 |
| keratitis | conjunctivitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=74c092e7-126c-57e3-e053-2a91aa0a6b94 |

### Heparin (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pulmonary embolism | arterial embolism | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=02fb700d-a28c-4d45-b78d-382dc0d5986c |
| Thromboembolism | Venous thrombosis; Disseminated intravascular coagulation | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=02fb700d-a28c-4d45-b78d-382dc0d5986c |
| Venous thrombosis | Disseminated intravascular coagulation | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=02fb700d-a28c-4d45-b78d-382dc0d5986c |

### Indomethacin (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| gout | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=009097a5-2c1e-4f5d-8054-896cf896cb3d |
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=009097a5-2c1e-4f5d-8054-896cf896cb3d |
| rheumatoid arthritis | osteoarthritis; tendinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=009097a5-2c1e-4f5d-8054-896cf896cb3d |

### Infliximab (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ankylosing spondylitis | psoriatic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a0a046c1-056d-45a9-bfd9-13b47c24f257 |
| Crohn disease | colitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a0a046c1-056d-45a9-bfd9-13b47c24f257 |
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a0a046c1-056d-45a9-bfd9-13b47c24f257 |

### Isopropyl Alcohol (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=168f94ea-2faf-4aeb-88a5-8753ad60a1c4 |
| ankylosing spondylitis | psoriatic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=608d4f0d-b19f-46d3-749a-7159aa5f933d |
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=608d4f0d-b19f-46d3-749a-7159aa5f933d |

### Lidocaine (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| arthritic joint disease | bursitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2db23534-31bb-4897-b105-95039166f5a7 |
| Muscle spasm | Muscle stiffness | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2db23534-31bb-4897-b105-95039166f5a7 |
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=11f724d8-63cd-10d9-e054-00144ff8d46c |

### Meclizine (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| motion sickness | dizziness | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=020b7dd4-c270-4046-97f2-c646ce067168 |
| Nausea | Vomiting | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=02e21ae8-bbc9-456a-88ff-27b83b374ec4 |
| Vomiting | Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=02e21ae8-bbc9-456a-88ff-27b83b374ec4 |

### Meclofenamic Acid (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| juvenile idiopathic arthritis | osteoarthritis; rheumatoid arthritis; tendinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=96f19af4-de8f-4fd7-90d8-55fe6ebdd81d |
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=96f19af4-de8f-4fd7-90d8-55fe6ebdd81d |
| rheumatoid arthritis | osteoarthritis; tendinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=96f19af4-de8f-4fd7-90d8-55fe6ebdd81d |

### Meloxicam (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| juvenile idiopathic arthritis | osteoarthritis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1598d8d4-a927-4fa5-88e6-c0ab127e72b1 |
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0060d1b1-4cfc-4b69-86a8-9bd44a071e94 |
| rheumatoid arthritis | osteoarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0060d1b1-4cfc-4b69-86a8-9bd44a071e94 |

### Metoclopramide (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| dyspepsia | gastroparesis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=80fb18a3-824a-4360-947e-63f0a167245b |
| post operative nausea and vomiting | Vomiting; Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=373ba08b-33ad-49fc-28a7-928e89a65314 |
| Vomiting | Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=94e5acdf-f19c-749a-e053-2995a90ae451 |

### Miltefosine (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| cutaneous leishmaniasis | visceral leishmaniasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=d6658aeb-7bc1-4eef-ad0d-0a873ddbecf5 |
| mucocutaneous leishmaniasis | visceral leishmaniasis; cutaneous leishmaniasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=d6658aeb-7bc1-4eef-ad0d-0a873ddbecf5 |
| visceral leishmaniasis | cutaneous leishmaniasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=d6658aeb-7bc1-4eef-ad0d-0a873ddbecf5 |

### Minocycline (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ornithosis | bartonellosis; brucellosis; granuloma inguinale | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=55df55fb-18ec-4e00-9ed0-10bba0da513b |
| respiratory tract infectious disorder | urinary tract infection | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=55df55fb-18ec-4e00-9ed0-10bba0da513b |
| spotted fever | typhus; listeriosis; tularemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=55df55fb-18ec-4e00-9ed0-10bba0da513b |

### Niacin (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd |
| Hypercholesterolemia | hyperlipidemia; hyperlipoproteinemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3b3e7629-1a19-46c9-8795-8e280b318af3 |
| hyperlipidemia | hypertriglyceridemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=068b9b2e-0ec1-4635-8257-62bb852f0d71 |

### Oxaprozin (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| juvenile idiopathic arthritis | osteoarthritis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=cb1c0ab4-a102-46fe-b4cf-0a43fd6d91d9 |
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=53d958ba-7a60-461b-8622-b73831a00725 |
| rheumatoid arthritis | osteoarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=53d958ba-7a60-461b-8622-b73831a00725 |

### Pilocarpine (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| angle-closure glaucoma | open-angle glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=84428e9a-f486-44d9-ad93-4ea9069a6787 |
| ocular hypertension | glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=84428e9a-f486-44d9-ad93-4ea9069a6787 |
| open-angle glaucoma | angle-closure glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=84428e9a-f486-44d9-ad93-4ea9069a6787 |

### Rituximab (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| B-cell chronic lymphocytic leukemia | Burkitt lymphoma; diffuse large B-cell lymphoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b172773b-3905-4a1c-ad95-bab4b6126563 |
| granulomatosis with polyangiitis | microscopic polyangiitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b172773b-3905-4a1c-ad95-bab4b6126563 |
| microscopic polyangiitis | granulomatosis with polyangiitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b172773b-3905-4a1c-ad95-bab4b6126563 |

### Secukinumab (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| polymyalgia rheumatica | enthesitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=77c4b13e-7df3-42d4-81db-3d0cddb7f67a |
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=77c4b13e-7df3-42d4-81db-3d0cddb7f67a |
| spondyloarthropathy | psoriasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=77c4b13e-7df3-42d4-81db-3d0cddb7f67a |

### Streptomycin (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| granuloma inguinale | tuberculosis; tularemia; plague | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=abd1f64e-4283-4370-aae8-3666316aa36e |
| tuberculosis | granuloma inguinale; tularemia; plague | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=abd1f64e-4283-4370-aae8-3666316aa36e |
| tularemia | plague; granuloma inguinale; tuberculosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=abd1f64e-4283-4370-aae8-3666316aa36e |

### Voriconazole (3)

| Disease | Subtype the label names | Source record |
|---|---|---|
| aspergillosis | candidiasis; fusariosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=08d08721-1f4c-478a-8abf-d9c402d50553 |
| candidiasis | aspergillosis; fusariosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=08d08721-1f4c-478a-8abf-d9c402d50553 |
| fusariosis | candidiasis; aspergillosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b4c934c0-c1bb-4b0a-bc32-fb9e77ef65fc |

### Abatacept (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| juvenile idiopathic arthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0836c6ac-ee37-5640-2fed-a3185a0b16eb |
| rheumatoid arthritis | juvenile idiopathic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0836c6ac-ee37-5640-2fed-a3185a0b16eb |

### Aceclofenac (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| osteoarthritis | periarthritis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8a023942-01e8-4849-aa3c-1a640ffc7fd3 |
| rheumatoid arthritis | osteoarthritis; periarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8a023942-01e8-4849-aa3c-1a640ffc7fd3 |

### Acetaminophen (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Back pain | toothache | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=42e4219a-a4ef-f090-f6a4-2fd2e213d397 |
| Dysmenorrhea | toothache | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=42e4219a-a4ef-f090-f6a4-2fd2e213d397 |

### Alprazolam (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| generalized anxiety disorder | panic disorder; anxiety | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=388e249d-b9b6-44c3-9f8f-880eced0239f |
| panic disorder | generalized anxiety disorder; anxiety | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=027f1a06-d920-4876-9343-6271bd566abc |

### Alteplase (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| congestive heart failure | pulmonary embolism | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c669f77c-fa48-478b-a14b-80b20a0139c2 |
| stroke disorder | intracranial hemorrhage | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c669f77c-fa48-478b-a14b-80b20a0139c2 |

### Azithromycin (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pharyngitis | tonsillitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0d22c365-0f7c-44f7-8fa8-a2a7e0a2c490 |
| pneumonia | Acute otitis media | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=011fa7e7-e135-429e-9e42-75124132555f |

### Bendamustine (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| neoplasm of mature B-cells | B-cell non-Hodgkin lymphoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=39d53698-57fa-7c99-fc5b-f52a55684826 |
| non-Hodgkin lymphoma | Hodgkins lymphoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=39d53698-57fa-7c99-fc5b-f52a55684826 |

### Botulinum Toxin Type A (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| migraine disorder | multiple sclerosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=33d066a9-34ff-4a1a-b38b-d10983df3300 |
| overactive bladder | Urinary incontinence | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=33d066a9-34ff-4a1a-b38b-d10983df3300 |

### Brentuximab Vedotin (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anaplastic large cell lymphoma | angioimmunoblastic T-cell lymphoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3904f8dd-1aef-3490-e48f-bd55f32ed67f |
| Hodgkins lymphoma | angioimmunoblastic T-cell lymphoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3904f8dd-1aef-3490-e48f-bd55f32ed67f |

### Bretylium (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Ventricular arrhythmia | Tachycardia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b5b9b1de-d819-4e49-ac0b-05b29033df1c |
| ventricular fibrillation | ventricular tachycardia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b5b9b1de-d819-4e49-ac0b-05b29033df1c |

### Brimonidine (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| glaucoma | ocular hypertension | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8c641b6c-3335-4ec3-89b9-2d97a8901062 |
| ocular hypertension | glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1ce6d79a-32c1-44dc-b50c-ada8848f39c3 |

### Cefazolin (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| endocarditis | epididymitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=06091653-e568-4e82-acc7-aefbce16de17 |
| Sepsis | Cholecystitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=06091653-e568-4e82-acc7-aefbce16de17 |

### Ceftriaxone (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| respiratory tract infectious disorder | urinary tract infection | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1781fc07-5a2a-4b31-aad9-d0457eb704f4 |
| Sepsis | Cholecystitis; meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1781fc07-5a2a-4b31-aad9-d0457eb704f4 |

### Cemiplimab (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| basal cell carcinoma | squamous cell carcinoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4347ae1f-d397-4f18-8b70-03897e1c054a |
| squamous cell carcinoma | basal cell carcinoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4347ae1f-d397-4f18-8b70-03897e1c054a |

### Ciclesonide (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| perennial allergic rhinitis | seasonal allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=45e1c9d9-b8bc-4df9-acbb-d3a9c31a24b0 |
| seasonal allergic rhinitis | perennial allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=45e1c9d9-b8bc-4df9-acbb-d3a9c31a24b0 |

### Cilastatin (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pneumonia | endocarditis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0a1dd9b9-ada1-4bff-9dcb-18961254e9e8 |
| Sepsis | meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0a1dd9b9-ada1-4bff-9dcb-18961254e9e8 |

### Clarithromycin (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pharyngitis | tonsillitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=903939b3-a01d-4593-85ca-cfe8d4d48d3e |
| pneumonia | Acute otitis media | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=05c41447-f0d7-4a7c-8d44-a749ff55fc9d |

### Clozapine (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| schizoaffective disorder | schizophrenia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0cf63b13-48b2-4b07-b241-617725b52f6b |
| schizophrenia | schizoaffective disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0cf63b13-48b2-4b07-b241-617725b52f6b |

### Desloratadine (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| perennial allergic rhinitis | seasonal allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2a90b899-7746-43dc-ac8a-e754428eb30c |
| seasonal allergic rhinitis | perennial allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2a90b899-7746-43dc-ac8a-e754428eb30c |

### Dexlansoprazole (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| esophagitis | gastroesophageal reflux disease | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8a957692-7f20-4752-b29a-53cff9325dd2 |
| gastroesophageal reflux disease | esophagitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8a957692-7f20-4752-b29a-53cff9325dd2 |

### Diazepam (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Agitation | anxiety | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0744670f-b72b-4bee-93a4-56385199dff7 |
| cerebral palsy | paraplegia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=23d3765c-8f10-4bfc-9489-e1ed064ad813 |

### Diclofenac (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=08e41a9d-644c-4ac6-aba3-38d7c3f36d36 |
| rheumatoid arthritis | osteoarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=08e41a9d-644c-4ac6-aba3-38d7c3f36d36 |

### Diflunisal (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=666f89b4-fd81-420a-a390-eb1cd4014f61 |
| rheumatoid arthritis | osteoarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=666f89b4-fd81-420a-a390-eb1cd4014f61 |

### Docetaxel (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| breast cancer | lung cancer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=45e6dce4-92e2-4ad1-bf11-bbcefb753636 |
| breast carcinoma | adenocarcinoma; squamous cell carcinoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2c806400-5fdc-4398-8475-37f700b3191f |

### Dorzolamide (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| glaucoma | ocular hypertension | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=45a7e3c2-8527-4447-90fe-07ce688f25d3 |
| ocular hypertension | glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=06c062ca-add7-4ddf-ba7c-7b5dd531e9ec |

### Dronabinol (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Anorexia | Nausea and vomiting | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5050ed63-c6bc-4761-9a81-ef8e5f3f378e |
| Nausea and vomiting | Anorexia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5050ed63-c6bc-4761-9a81-ef8e5f3f378e |

### Estradiol (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Atrophy | menopause | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0178a92c-62b1-d5cf-cf54-2c85af88a74a |
| menopause | Atrophy | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0178a92c-62b1-d5cf-cf54-2c85af88a74a |

### ESTROGENS, Conjugated (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Atrophy | menopause | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=751b6213-92d8-40f8-a2d5-83e8dad086dd |
| menopause | Atrophy | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=751b6213-92d8-40f8-a2d5-83e8dad086dd |

### ESTROGENS, Conjugated Synthetic A (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Atrophy | menopause | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1cd07b54-f66f-4040-9058-462324267196 |
| menopause | Atrophy | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1cd07b54-f66f-4040-9058-462324267196 |

### ESTROGENS, Esterified (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Atrophy | menopause | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e0141598-0bb2-4cf0-c9b8-6867b34bbb17 |
| menopause | Atrophy | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e0141598-0bb2-4cf0-c9b8-6867b34bbb17 |

### Estrone Sulfuric Acid (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Atrophy | menopause | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=03cdbf5b-b572-448f-80e9-b3e812959901 |
| menopause | Atrophy | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=03cdbf5b-b572-448f-80e9-b3e812959901 |

### Etodolac (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3b3610c8-b937-41a4-e054-00144ff88e88 |
| rheumatoid arthritis | osteoarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3b3610c8-b937-41a4-e054-00144ff88e88 |

### Ezetimibe (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Hypercholesterolemia | hyperlipidemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=029e1676-60c5-490a-b176-94f0f41f1077 |
| hyperlipidemia | Hypercholesterolemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=029e1676-60c5-490a-b176-94f0f41f1077 |

### Fenoprofen (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0cd15e8f-e9a1-4e88-a6f2-80b20e4a0e79 |
| rheumatoid arthritis | osteoarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0cd15e8f-e9a1-4e88-a6f2-80b20e4a0e79 |

### Fluoxetine (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| bipolar disorder | depressive disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2f6ceda3-3edc-4427-98a6-23e3c930c44d |
| obsessive-compulsive disorder | panic disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6f4e4e9f-9ded-452f-b3ef-ab6aa9c72952 |

### Formoterol (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| asthma | bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=04212000-ec03-42a3-8b9e-3a28237f415e |
| pulmonary emphysema | chronic bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=04212000-ec03-42a3-8b9e-3a28237f415e |

### Gemcitabine (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| breast cancer | lung cancer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9dc35c59-f4f3-43b4-8251-0cf5c06cdc80 |
| breast carcinoma | adenocarcinoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=49f9e774-52f9-40af-aecf-217c11e243ce |

### Golimumab (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9e260a47-55af-4c92-8d88-a86ccc767fff |
| rheumatoid arthritis | juvenile idiopathic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9e260a47-55af-4c92-8d88-a86ccc767fff |

### Granisetron (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Chemotherapy-induced nausea and vomiting | Vomiting; Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=02dc4c34-04e8-4f16-8109-b04d600a9c61 |
| Nausea | Vomiting | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=65d31bc7-c6a6-4515-8e3a-93e0754540b2 |

### Idelalisib (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| B-cell chronic lymphocytic leukemia | follicular lymphoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=efbdafa9-d18c-4e85-b4a2-1e620fc74e50 |
| non-Hodgkin lymphoma | Hodgkins lymphoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=efbdafa9-d18c-4e85-b4a2-1e620fc74e50 |

### Imipenem (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pneumonia | endocarditis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0a1dd9b9-ada1-4bff-9dcb-18961254e9e8 |
| Sepsis | meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0a1dd9b9-ada1-4bff-9dcb-18961254e9e8 |

### Insulin Detemir (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 1 diabetes mellitus | type 2 diabetes mellitus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2b8d9730-686b-444b-9941-7b5877255924 |
| type 2 diabetes mellitus | type 1 diabetes mellitus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2b8d9730-686b-444b-9941-7b5877255924 |

### Insulin Glargine (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 1 diabetes mellitus | type 2 diabetes mellitus; diabetic ketoacidosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6c81d894-67eb-4c68-8af1-8cc220adb6f5 |
| type 2 diabetes mellitus | diabetic ketoacidosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3a97c40f-0c83-42d7-a8ee-484b208db4e3 |

### Ivabradine (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| congestive heart failure | symptomatic heart failure | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=92018a65-38f6-45f7-91d4-a34921b81d0d |
| heart failure | cardiomyopathy | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=92018a65-38f6-45f7-91d4-a34921b81d0d |

### Ivermectin (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| onchocerciasis | strongyloidiasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=104a5045-94b1-4022-bc49-719521f30f0d |
| strongyloidiasis | onchocerciasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=104a5045-94b1-4022-bc49-719521f30f0d |

### Ketoconazole (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| blastomycosis | coccidioidomycosis; paracoccidioidomycosis; histoplasmosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0d12b5f7-0f03-46d3-acdd-0e397133e6c3 |
| tinea pedis | tinea corporis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=074bcd7b-a9cc-44bd-a78a-0d150c04cc1e |

### Ketoprofen (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=198a4140-f4c0-4478-9157-ee1d68d0bb96 |
| rheumatoid arthritis | osteoarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=198a4140-f4c0-4478-9157-ee1d68d0bb96 |

### Lansoprazole (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| gastric ulcer | duodenal ulcer; gastroesophageal reflux disease | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1e8f34ce-a484-483f-aba9-a0820ec6d1a1 |
| gastroesophageal reflux disease | gastric ulcer; esophagitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=16173653-698f-44e6-821d-cc1e4f126902 |

### Latanoprost (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| glaucoma | ocular hypertension | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=45a335f1-363a-46f8-951c-55e4ae6e7267 |
| ocular hypertension | glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0f4881ec-2984-4853-bc25-5b14c3b79da7 |

### Levocetirizine (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| perennial allergic rhinitis | seasonal allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=371ca86d-7ffd-4f20-b6c6-af0a9ff7362f |
| seasonal allergic rhinitis | perennial allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=371ca86d-7ffd-4f20-b6c6-af0a9ff7362f |

### Metronidazole (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pneumonia | lung abscess; endocarditis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0ff3b187-4773-1d14-e054-00144ff88e88 |
| Sepsis | meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0ff3b187-4773-1d14-e054-00144ff88e88 |

### Mometasone (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Nasal polyposis | Nasal congestion | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=12df48a0-fd2e-4e1c-b135-e616a1f31f42 |
| seasonal allergic rhinitis | perennial allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=12df48a0-fd2e-4e1c-b135-e616a1f31f42 |

### Montelukast (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| perennial allergic rhinitis | seasonal allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=48f21349-b66a-474d-ba2a-bd9eed04210e |
| seasonal allergic rhinitis | perennial allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ce512844-5220-4661-809f-56d088699c9c |

### Nabumetone (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9845018d-6d10-4414-b94d-f7bd9888ad99 |
| rheumatoid arthritis | osteoarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9845018d-6d10-4414-b94d-f7bd9888ad99 |

### Ospemifene (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Atrophy | menopause | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8462d6ab-e3cd-4efa-a360-75bf8f917287 |
| menopause | Atrophy | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8462d6ab-e3cd-4efa-a360-75bf8f917287 |

### Paclitaxel (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| breast cancer | lung cancer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=24d10449-2936-4cd3-b7db-a7683db721e4 |
| carcinoma | sarcoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2ca3c0d4-e629-4d89-a969-3515a62886c6 |

### Paliperidone (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| schizoaffective disorder | schizophrenia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7b8e5b26-b9e4-4704-921b-3c3c0d159916 |
| schizophrenia | schizoaffective disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7b8e5b26-b9e4-4704-921b-3c3c0d159916 |

### Palonosetron (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Nausea | Vomiting | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b93fae8e-2b76-421e-95bc-ba08c211a7ea |
| post operative nausea and vomiting | Vomiting; Nausea; Chemotherapy-induced nausea and vomiting | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1b51c34d-9631-4520-83af-6f6fb21a58a4 |

### Pantoprazole (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| esophagitis | gastroesophageal reflux disease | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=09deec82-47ce-4126-b1a2-3cc8dd0ec2ae |
| gastroesophageal reflux disease | esophagitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9daa1483-5a36-44db-9e0d-904d100da262 |

### Paroxetine (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| obsessive-compulsive disorder | anxiety; generalized anxiety disorder; panic disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ef3b5cbe-f9e1-c1ac-79da-cfe14e3a7e7e |
| panic disorder | generalized anxiety disorder; obsessive-compulsive disorder; anxiety | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ef3b5cbe-f9e1-c1ac-79da-cfe14e3a7e7e |

### Penicillin V (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| bacterial endocarditis | empyema; staphylococcal infection | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=86e6f050-92c9-7b28-e053-2991aa0a9754 |
| scarlet fever | erysipelas; pneumococcal infection | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=86e6f050-92c9-7b28-e053-2991aa0a9754 |

### Piroxicam (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0c12b60f-ec25-4c59-8b2e-4445e600d051 |
| rheumatoid arthritis | osteoarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0c12b60f-ec25-4c59-8b2e-4445e600d051 |

### Pitavastatin (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Hypercholesterolemia | hyperlipidemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=44dcbf97-99ec-427c-ba50-207e0069d6d2 |
| hyperlipidemia | Hypercholesterolemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=44dcbf97-99ec-427c-ba50-207e0069d6d2 |

### Praziquantel (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| opisthorchiasis | clonorchiasis; schistosomiasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=34ce1cdd-648e-4f1e-8512-bf3d4cc22eb9 |
| schistosomiasis | clonorchiasis; opisthorchiasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=34ce1cdd-648e-4f1e-8512-bf3d4cc22eb9 |

### Propafenone (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| atrial fibrillation | Supraventricular tachycardia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8bb1bc4a-a019-49c8-af81-be899822428f |
| Ventricular arrhythmia | Tachycardia; Paroxysmal atrial fibrillation | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a313c111-e539-47bc-9d57-c3767f74bcca |

### Quetiapine (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| bipolar I disorder | bipolar II disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=03517f29-f270-4350-a57a-fbe1967b0096 |
| bipolar II disorder | bipolar I disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=03517f29-f270-4350-a57a-fbe1967b0096 |

### Ranitidine (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| duodenal ulcer | gastric ulcer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=912e31e8-f308-47a9-8ab9-05cc9cc954ab |
| gastric ulcer | duodenal ulcer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=912e31e8-f308-47a9-8ab9-05cc9cc954ab |

### Rilonacept (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| familial cold autoinflammatory syndrome | Muckle-Wells syndrome | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=282f4099-e848-432a-bac1-e041c192a5ba |
| Muckle-Wells syndrome | familial cold autoinflammatory syndrome | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=282f4099-e848-432a-bac1-e041c192a5ba |

### Rosuvastatin (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| hyperlipidemia | hypertriglyceridemia; hyperlipoproteinemia; Hypercholesterolemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=04450191-364a-4d88-98a4-4339424ff06f |
| hyperlipoproteinemia type 3 | familial hypercholesterolemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=033d8c8f-bbe9-96b5-fd53-cb0ef929857a |

### Salicylic Acid (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| common wart | plantar wart | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=26f6c375-5a86-4c48-9c09-76c6121204c6 |
| seborrheic dermatitis | psoriasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=16ba7145-0e8c-48b8-b557-43ac1be317ac |

### Salmeterol (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| asthma | bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=12d9728e-6b5c-4aee-bfb0-745e542ed2e4 |
| pulmonary emphysema | chronic bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=58ed5fef-3da7-41d2-850d-55f72efcdb78 |

### Simvastatin (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Hypercholesterolemia | hyperlipidemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=012be6a1-42eb-478c-94c2-3326c40fbe72 |
| hyperlipidemia | hypertriglyceridemia; Hypercholesterolemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=012be6a1-42eb-478c-94c2-3326c40fbe72 |

### Sulindac (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=13a2cdb5-580f-470e-8b64-cc22ed56a8bb |
| rheumatoid arthritis | osteoarthritis; tendinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=13a2cdb5-580f-470e-8b64-cc22ed56a8bb |

### Synthetic Conjugated ESTROGENS, B (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Atrophy | menopause | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0625060-29c7-4cda-b6f9-cfa15e59775e |
| menopause | Atrophy | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0625060-29c7-4cda-b6f9-cfa15e59775e |

### Tazarotene (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| acne | psoriasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=10ac61b3-cf91-4d83-b253-e9b0b22567ac |
| psoriasis | acne | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=75145c21-6ef2-455a-8a67-d48ddd4181a4 |

### Terbutaline (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| asthma | bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0a95bc4f-34d3-4b5e-841b-6839e1c1e0c7 |
| bronchitis | asthma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0a95bc4f-34d3-4b5e-841b-6839e1c1e0c7 |

### Tetracycline (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ornithosis | bartonellosis; brucellosis; syphilis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=edf54a38-41a7-42ec-a05f-46ab20cb6fc3 |
| tularemia | spotted fever; typhus; Q fever | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=edf54a38-41a7-42ec-a05f-46ab20cb6fc3 |

### Timolol (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| glaucoma | ocular hypertension | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3c20b537-88c6-4ec7-a359-e0ba67afe431 |
| ocular hypertension | glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=06c062ca-add7-4ddf-ba7c-7b5dd531e9ec |

### Tinidazole (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| amebiasis | giardiasis; trichomoniasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9719883b-496d-42bb-e053-2995a90a1ab1 |
| trichomoniasis | giardiasis; amebiasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9719883b-496d-42bb-e053-2995a90a1ab1 |

### Tiotropium (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| asthma | bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7b656b14-fcaa-2741-f6f0-e0be48971c02 |
| pulmonary emphysema | chronic bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1cf82d42-5ad0-4b86-838e-9230c61cf3d4 |

### Tocilizumab (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| juvenile idiopathic arthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2e5365ff-cb2a-4b16-b2c7-e35c6bf2de13 |
| rheumatoid arthritis | juvenile idiopathic arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2e5365ff-cb2a-4b16-b2c7-e35c6bf2de13 |

### Tolmetin (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4b4b0091-bcf9-499e-a23e-efcee252f2f6 |
| rheumatoid arthritis | osteoarthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4b4b0091-bcf9-499e-a23e-efcee252f2f6 |

### Trabectedin (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| leiomyosarcoma | liposarcoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=472bd78e-be17-4b9d-90f4-9482c3aec9ff |
| liposarcoma | leiomyosarcoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=472bd78e-be17-4b9d-90f4-9482c3aec9ff |

### Venlafaxine (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| melancholia | major depressive disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3423487c-80e3-6bff-e054-00144ff88e88 |
| panic disorder | generalized anxiety disorder; anxiety | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c848a5d8-ba94-4c84-80e3-0bf35fb8e32e |

### Zinc Oxide (2)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3c2df670-f894-48e5-b08a-6ad5d293429b |
| sprain | burn | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a14480ef-a816-4d13-b919-d33cc8a84b44 |

### Acetazolamide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| angle-closure glaucoma | open-angle glaucoma; secondary glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=14271670-a13b-4f7d-a27b-a92a27199cc6 |

### Acetylcysteine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| injury | complication | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5558a5f5-e821-473b-7d8a-5d33d09f0586 |

### Adenosine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| paroxysmal tachycardia | Supraventricular tachycardia; atrial fibrillation; ventricular tachycardia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=356dac0f-258b-48a4-b7de-528ba2d241c8 |

### Albiglutide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | type 1 diabetes mellitus; diabetic ketoacidosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5fcad939-76e7-49cf-af94-4e6aef17901f |

### Alendronic Acid (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| bone Paget disease | osteoporosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00b5de12-6ee7-400f-92da-dcdc17249328 |

### Alogliptin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | type 1 diabetes mellitus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a3768c7e-aa4c-44d3-bc53-43bb7346c0b0 |

### Alosetron (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| irritable bowel syndrome | fecal incontinence | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=35cbb9d5-639b-207a-e054-00144ff88e88 |

### Amantadine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Parkinsonism | Paralysis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=14452da8-3b48-497d-9017-bdfb967b7f56 |

### Amikacin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Sepsis | meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6ec3129b-c53b-4bdb-913d-a2d0060fa140 |

### Amoxicillin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pharyngitis | tonsillitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a6c0e721-2021-4983-a305-49bdf8f135a9 |

### Ampicillin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Sepsis | meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0642ef5e-7eff-4117-a0df-4bd15d7b7d63 |

### Arformoterol (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pulmonary emphysema | chronic bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7134ae7c-6c64-470d-ab4e-81e35413b839 |

### Aripiprazole (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| bipolar disorder | depressive disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0424faf3-202f-438a-b65e-2a228790b8f9 |

### Ascorbic Acid (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d207dad-c8bf-44d9-9065-692a3ea5217b |

### Asparaginase (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| lymphoblastic lymphoma | acute lymphoblastic leukemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=857e53aa-1098-4dad-b654-0276cdd43e03 |

### Auranofin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| rheumatoid arthritis | synovitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=05c34ddf-a0f7-4267-83f5-d02be3defc37 |

### Azacitidine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| myelodysplastic syndrome with excess blasts | leukemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3495a71a-cc04-4776-851f-f185956f32af |

### Belimumab (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| systemic lupus erythematosus | nephritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2fa3c528-1777-4628-8a55-a69dae2381a3 |

### Betaxolol (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ocular hypertension | glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1fc0a413-4e6b-4ed7-9957-ace4c8cfab55 |

### Bimatoprost (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ocular hypertension | glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6094c742-7cea-429d-8d21-b7cbf8bfe1bd |

### Biotin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd |

### Bisacodyl (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| constipation disorder | Anorexia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0c2fb345-d45e-4d17-897a-3d7d2c2296cb |

### Brinzolamide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ocular hypertension | glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a49c157e-6310-0011-7b7f-e26fc1820d59 |

### Bromocriptine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | diabetic ketoacidosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3e719d6a-342e-428b-93d3-377d31cb15c7 |

### Budesonide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pulmonary emphysema | chronic bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=fafa4cf1-99c2-43d5-73ad-51f256de3be0 |

### Buspirone (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| generalized anxiety disorder | anxiety | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=19a92a99-f73a-42f5-b048-28ba0b4df9e6 |

### Calcitriol (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| hypoparathyroidism | hyperparathyroidism | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1b2aa7df-0f38-460e-b1f1-d7473be4ab3c |

### Calcium Carbonate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd |

### Canagliflozin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | type 1 diabetes mellitus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b9057d3b-b104-4f09-8a61-c61ef9d4a3f3 |

### Capecitabine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| colonic neoplasm | colorectal cancer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=03dd3301-e9ce-40af-84e1-7b70fc6557b0 |

### Carbamazepine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| trigeminal neuralgia | glossopharyngeal neuralgia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0526a054-3eda-49b4-b390-7d5d16e30af8 |

### Cariprazine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| bipolar disorder | depressive disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4b5f7c65-aa2d-452a-b3db-bc85c06ff12f |

### Caspofungin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| aspergillosis | candidiasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3bad23a6-09a6-4194-9182-093ed61bc71c |

### Cefaclor (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pharyngitis | tonsillitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0878bdc2-0410-4938-9890-96523aa81c2f |

### Cefadroxil (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pharyngitis | tonsillitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a7e74b63-9d5c-7baa-e053-2a95a90a98b2 |

### Cefdinir (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pharyngitis | tonsillitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=145e4a41-286e-4033-97c4-92d674d7bb89 |

### Cefditoren Pivoxil (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pharyngitis | tonsillitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1c90b649-5536-417c-82cb-89663137f14f |

### Cefixime (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pharyngitis | tonsillitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5007152e-a679-4e85-ac3f-c46087812774 |

### Cefoxitin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pneumonia | lung abscess | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6c7e9485-1ede-411c-8c46-911439332864 |

### Cefprozil ANHYDROUS, (E)- (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pharyngitis | tonsillitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1c924c12-fa53-42a1-bab9-f4daf435c466 |

### Cefuroxime Axetil (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pharyngitis | tonsillitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=90001905-36e4-b0e1-e053-2995a90a4d93 |

### Chlorhexidine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| gingivitis | Gingival bleeding | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=06425e7a-7473-40c0-87b1-d886ed49a124 |

### Chloroquine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| malaria | amebiasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=04e873d3-bc40-4f6c-bc7e-7658a23cdba1 |

### Cholecalciferol (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3c2df670-f894-48e5-b08a-6ad5d293429b |

### Cholestyramine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Hypercholesterolemia | hyperlipoproteinemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=362ddd91-a63f-4ec6-841a-75785dd208c8 |

### Ciclopirox (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| tinea pedis | tinea corporis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=88324009-d5cc-4982-be3e-058e0436f608 |

### Cinacalcet (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| secondary hyperparathyroidism | primary hyperparathyroidism | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=42e99112-c402-4662-877f-9e3a84dff9f2 |

### Ciprofloxacin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| gonorrhea | plague | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c7cea146-f179-5620-e053-2995a90acf83 |

### Clavulanic Acid (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| respiratory tract infectious disorder | urinary tract infection | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ffb158a1-83ba-4100-9221-175aa986dc3e |

### Clomiphene (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| polycystic ovary syndrome | ovarian hyperstimulation syndrome | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=834802c8-911f-55e7-e053-2a91aa0a5c7d |

### Clotrimazole (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| tinea pedis | tinea corporis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=02df90b9-4879-4e73-b03a-0e96f3d099ea |

### Coal Tar (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| seborrheic dermatitis | psoriasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1648ffc5-13aa-46a1-ad7a-71dacc198727 |

### Colesevelam (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | diabetic ketoacidosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4a06d3b2-7229-4398-baba-5d0a72f63821 |

### Corticorelin Ovine Triflutate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| adenoma | carcinoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3c39dcea-d8f7-8594-01e6-24e8d6fa4d2f |

### Corticotropin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| dermatomyositis | lupus erythematosus; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7b48ddec-e815-45f4-9ca0-5c0daaf56f30 |

### Cromolyn (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Vomiting | Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00623958-a8fe-47d1-a0d2-0aa4e2f7966e |

### Cupric Sulfate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=50fa1766-1db6-4360-97b1-c1550695c75c |

### Cyanocobalamin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00bdb9f4-94b3-46dc-a6fb-56dd7b7f768a |

### Cyclophosphamide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| breast carcinoma | adenocarcinoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0e9e22fa-178a-42fc-9f82-c303db3b245a |

### Cyclosporine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| keratoconjunctivitis | Keratoconjunctivitis sicca | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=48c3d8a3-4289-4b52-9189-58b48596095c |

### Cyproheptadine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| seasonal allergic rhinitis | vasomotor rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=47625688-0684-4c63-945d-9398da43a4fc |

### Daptomycin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| endocarditis | pneumonia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1957b6ce-7382-4a7b-bf02-3595948d09c6 |

### Darbepoetin Alfa (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0fd36cb9-c4f6-4167-93c9-8530865db3f9 |

### Darifenacin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| overactive bladder | Urinary incontinence | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a293cece-e97a-4e67-be72-b187568e3b11 |

### Decitabine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| myelodysplastic syndrome with excess blasts | leukemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0b9599e8-9018-42ee-b247-e2a944c36510 |

### Deferiprone (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| sickle cell disease | thalassemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=946718ff-df43-1baa-74d1-e5bcfbe8ad86 |

### Desmopressin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| von Willebrand disease (hereditary or acquired) | hemophilia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=651f6fee-a2c7-431b-8d5d-58b156c72244 |

### Dexbrompheniramine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Back pain | toothache | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=55768b45-fd98-4779-85b6-6a50c628677e |

### Dextroamphetamine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| narcolepsy-cataplexy syndrome | mental disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ffd56d70-d884-43be-a994-6e70a10e823e |

### Diltiazem (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| atrial fibrillation | Supraventricular tachycardia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d8e8b1e-f67b-57d2-e053-2991aa0a8d12 |

### Disopyramide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Ventricular arrhythmia | Tachycardia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4c02f1b8-4493-429c-b9f7-21f364e330f8 |

### Docusate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=50fa1766-1db6-4360-97b1-c1550695c75c |

### Dolasetron (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| post operative nausea and vomiting | Vomiting; Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6600dfea-fcf2-4f89-ab45-66282dee969f |

### Dopamine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| congestive heart failure | Shock | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=763d2b07-9cea-782e-e053-2a91aa0adc01 |

### Doxepin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| bipolar disorder | depressive disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1edc1fca-9ac7-4adf-b894-bf8ca392ce4d |

### Duloxetine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Chronic pain | neuropathic pain | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=800192cd-c01e-4790-a2d0-5005c1326b04 |

### Duvelisib (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| B-cell chronic lymphocytic leukemia | follicular lymphoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=47547f93-489c-4298-aeea-d6a37ca6cb1d |

### Empagliflozin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | type 1 diabetes mellitus; diabetic ketoacidosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5777b8a8-ada6-4950-8548-43a1de11f075 |

### Ephedrine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| asthma | Wheezing | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e338deef-efad-1d82-e053-2995a90a1bf9 |

### Epinephrine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| allergic disease | anaphylaxis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3b7a4364-668d-4eb2-a20c-04adc35aabe4 |

### Ertugliflozin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | type 1 diabetes mellitus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e6f3e718-bb99-48f1-ab94-b9f0af05fed6 |

### Escitalopram (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| generalized anxiety disorder | anxiety | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=04b9e41d-85e9-41e8-9ea4-95eca367bb9b |

### Everolimus (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| hamartoma | cancer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=45d54974-3fc4-4237-a2fa-3158ca1a8105 |

### Fedratinib (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| myelofibrosis | essential thrombocythemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f0f55a2a-4e0c-4cba-8571-03e1424486d7 |

### Fenofibrate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Hypercholesterolemia | hyperlipidemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0f958942-1504-40a1-8ad8-43df2c3f717e |

### Ferrous Fumarate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3c2df670-f894-48e5-b08a-6ad5d293429b |

### Ferrous Gluconate Anhydrous (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=878e22cc-9f69-3074-3212-2b36763b2a65 |

### Fesoterodine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| overactive bladder | Urinary incontinence | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4f01dced-195a-4712-a614-d68012bc29df |

### Flecainide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Ventricular arrhythmia | Tachycardia; Paroxysmal atrial fibrillation | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=fa68b35e-9f50-408b-9e70-e84cecf3fd6e |

### Flucytosine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| candidiasis | cryptococcosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=aea0df00-a88c-4a16-abcf-750f3ff2004e |

### Fluticasone (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pulmonary emphysema | chronic bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=58ed5fef-3da7-41d2-850d-55f72efcdb78 |

### Fluvastatin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Hypercholesterolemia | hyperlipidemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8a1823e7-26fb-4858-bac7-9e152e5ea16a |

### Folic Acid (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd |

### Follitropin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| hypogonadotropic hypogonadism | Infertility | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=96f11b5d-cc7b-48aa-830a-a28e1962d871 |

### Fosaprepitant (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Chemotherapy-induced nausea and vomiting | Vomiting; Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=44f634f4-b794-4d55-8ab7-037fdef8ff0f |

### Fosfomycin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| urinary tract infection | bacteriuria; abscess | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ad155d62-9b49-4a50-a2ae-d3aad8155936 |

### Gabapentin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| epilepsy | insomnia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0002eded-a283-4590-a78c-b6ff2027e684 |

### Glimepiride (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | type 1 diabetes mellitus; diabetic ketoacidosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0003458f-352a-46fa-9d99-230daa76ae29 |

### Glipizide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | type 1 diabetes mellitus; diabetic ketoacidosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=02b6b0e9-1796-4460-a7a2-017c36fd46a4 |

### Griseofulvin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| tinea pedis | tinea corporis; tinea unguium | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5bafb97f-621b-4b96-a787-68e0bb5c8637 |

### Hydrogen Peroxide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| gingivitis | Gingival bleeding | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=bf6aa711-8693-443e-9a0b-f59084bfe345 |

### Hydroquinone (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| hyperpigmentation of the skin | freckles | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0036ad62-e92a-42cb-b0ae-61bb87049ff2 |

### Hydroxychloroquine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| rheumatoid arthritis | lupus erythematosus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0fd85527-b048-3f4a-e054-00144ff8d46c |

### Hydroxypropyl Cellulose (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| keratoconjunctivitis | Keratoconjunctivitis sicca | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=cc7a6a52-0b77-4df7-8403-dd21c1334f6c |

### Hydroxyzine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| neurotic disorder | anxiety | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=480add5c-5f90-69d8-e054-00144ff88e88 |

### Indacaterol (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pulmonary emphysema | chronic bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f7d013b1-5ee9-4126-8297-9efd9a5a8344 |

### Insulin Degludec (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | diabetic ketoacidosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=456c5e87-3dfd-46fa-8ac0-c6128d4c97c6 |

### Intrinsic Factor (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5e273c62-e582-4a40-90aa-c7c723cbcdf1 |

### Ipilimumab (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| metastatic melanoma | cutaneous melanoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2265ef30-253e-11df-8a39-0800200c9a66 |

### Ipratropium (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pulmonary emphysema | chronic bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=170e98ef-5560-4068-be7d-e649068eb884 |

### Iron Dextran (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd |

### Isavuconazonium (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Zygomycosis | aspergillosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8f7f73b8-586a-4df0-935f-fecd4696c16c |

### Isoproterenol (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| congestive heart failure | Shock | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=046f2941-3bc0-4755-861c-71bedb49e706 |

### Itraconazole (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| blastomycosis | histoplasmosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a4d555fa-787c-40fb-bb7d-b0d4f7318fd0 |

### Ixekizumab (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ac96658a-d7dc-4c7c-8928-2adcdf4318b2 |

### Latanoprostene Bunod (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ocular hypertension | glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=60ce7900-a677-4fc2-88d0-1603baa9dbd4 |

### Levobunolol (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| glaucoma | ocular hypertension | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1a32c0e8-7d10-447e-a7c4-252c98b629bd |

### Levothyroxine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| hypothyroidism | thyroiditis; hyperthyroidism; goiter | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00a4fc0b-7162-455e-8ed3-56efdbbe182e |

### Linagliptin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | type 1 diabetes mellitus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c797ea5c-cab7-494b-9044-27eba0cfe40f |

### Liothyronine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| hypothyroidism | thyroiditis; hyperthyroidism; goiter | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=51452b31-ff68-4e0c-b982-c15502ebf1d3 |

### Lixisenatide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | type 1 diabetes mellitus | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1727cc16-4f86-4f13-b8b5-804d4984fa8c |

### Loratadine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| perennial allergic rhinitis | seasonal allergic rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2a90b899-7746-43dc-ac8a-e754428eb30c |

### Loteprednol Etabonate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anterior uveitis | iritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3dd9b060-5355-404d-bdf1-09ee8b52a9f5 |

### Lovastatin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Hypercholesterolemia | hyperlipoproteinemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=56680dfa-abe6-4587-b222-364315fd78f4 |

### Luliconazole (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| tinea pedis | tinea corporis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a7016010-ce43-4c09-8d21-aeb697ffed31 |

### Luspatercept (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| myelodysplastic syndrome | myeloproliferative neoplasm | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=82f4d266-3f52-41eb-86ba-0abf3cf468e8 |

### Magnesium Sulfate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4d4d823b-ff2f-4746-9bd7-44def2b81347 |

### Manganese Sulfate Anhydrous (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4d4d823b-ff2f-4746-9bd7-44def2b81347 |

### Meropenem (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| bacterial infectious disease with sepsis | bacterial meningitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8f0c2a90-956a-4430-b26d-00d48169a9b0 |

### Metaproterenol (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| asthma | bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=43ff5156-e08b-4dc4-93a6-8c727676daa1 |

### Methamphetamine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| attention deficit-hyperactivity disorder | learning disability | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f03a68d5-ed00-8a2d-af68-28be909ea85f |

### Methazolamide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| open-angle glaucoma | angle-closure glaucoma; secondary glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4c9fc6f5-acd4-4fc0-bf4b-c493a08aa3d6 |

### Methoxy Polyethylene GLYCOL-EPOETIN Beta (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4c6b7448-152f-435f-a672-7404b1bfe7eb |

### Methyl Salicylate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Muscle spasm | Muscle stiffness | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2db23534-31bb-4897-b105-95039166f5a7 |

### Mexiletine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Ventricular arrhythmia | Tachycardia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=402b3836-89de-4468-8266-8910430d0053 |

### Miconazole (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| tinea pedis | tinea corporis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=776ca76a-a6cc-5238-e053-2a91aa0abfcb |

### Midostaurin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| mast cell leukemia | aggressive systemic mastocytosis; myeloid leukemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=11fa3fc9-6776-49a6-b1c1-653f627c3e58 |

### Mirabegron (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| overactive bladder | Urinary incontinence | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ba9e9e15-e666-4c56-9271-2e24739cfa2d |

### Misoprostol (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| osteoarthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=253ee985-e0a0-4674-a114-cfea96304c79 |

### Naftifine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| tinea pedis | tinea corporis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=29c570d7-9483-42dd-a7a4-d466256e8259 |

### Nateglinide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | type 1 diabetes mellitus; diabetic ketoacidosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5cbda9bc-3c0d-4d75-a37a-994844680c8c |

### Netarsudil (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ocular hypertension | glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d4f0e3a-5b86-4c43-982a-813b22ae7e22 |

### Netupitant (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Chemotherapy-induced nausea and vomiting | Vomiting; Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2daa0c22-3051-4f12-a860-e5404c862760 |

### Niacinamide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2d207dad-c8bf-44d9-9065-692a3ea5217b |

### Nizatidine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| duodenal ulcer | gastric ulcer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=005909e4-77d2-440f-a10b-30fab27ffbc3 |

### Obinutuzumab (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| B-cell chronic lymphocytic leukemia | follicular lymphoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=df12ceb2-5b4b-4ab5-a317-2a36bf2a3cda |

### Octreotide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| carcinoid tumor | VIPoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=20ed4e79-ad4c-426f-859d-83790c00439b |

### Ofloxacin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| keratitis | conjunctivitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ef145ece-56d8-4dea-a136-ec462b335641 |

### Olanzapine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| bipolar disorder | depressive disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=028aa88e-fa50-7aa8-cc0b-97c0c9a0357c |

### Olodaterol (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pulmonary emphysema | chronic bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5d9a5433-857e-44ea-b3d6-2a400ca0cef5 |

### Omalizumab (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| asthma | Allergy | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7f6a2191-adfb-48b9-9bfa-0d9920479f0d |

### Orlistat (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| obesity disorder | Overweight | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6240792b-9224-2d10-e053-2a91aa0a2c3e |

### Oxazepam (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Agitation | anxiety | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1382470a-7eec-4e7c-aa86-15254fb57a5a |

### Oxiconazole (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| tinea pedis | tinea corporis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=094d5b1e-ccf6-4384-b208-fd70360ffda2 |

### Oxybutynin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| overactive bladder | Neurogenic bladder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0c021aad-97a3-4404-a11e-cdd2ec731c6b |

### Oxytocin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Uterine Inertia | abortion | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=18fe8365-86e3-414e-84dc-c98e097a2f36 |

### Pegaptanib Sodium (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| wet macular degeneration | age related macular degeneration 1 | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=45d03177-5d52-492c-b2e0-01afc7c8d2e0 |

### Phytonadione (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| celiac disease | enteritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4a4e56d0-b466-42d5-91ef-f4a33409bbc5 |

### Pimavanserin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Hallucinations | Delusion | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1e6bea44-57d6-4bac-9328-46e1ee59f83b |

### Pioglitazone (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| type 2 diabetes mellitus | diabetic ketoacidosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0478f0e7-87fb-4adb-ae9b-6624555ccbe4 |

### Posaconazole (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| aspergillosis | candidiasis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b073b082-7b57-4423-8c06-4fd4263d6f84 |

### Potassium Iodide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3c2df670-f894-48e5-b08a-6ad5d293429b |

### Pravastatin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Hypercholesterolemia | hyperlipidemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00bf4e02-633e-453b-8c3c-fb8b1d829887 |

### Pregabalin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| fibromyalgia | neuralgia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=09ee9b0c-4b8b-4239-bce7-14f5352f3458 |

### Procainamide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Ventricular arrhythmia | Tachycardia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8192d79d-da2b-2532-e053-2991aa0ae8ad |

### Promethazine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| seasonal allergic rhinitis | vasomotor rhinitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=24086b53-a85c-443e-ad85-c1295ddf23c7 |

### Propylthiouracil (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| hyperthyroidism | goiter | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b0c23a2c-b250-4c0d-9b2a-c1483faa2ca0 |

### Pseudoephedrine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| influenza | common cold | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7249b0f9-b24c-4f7f-81f2-22473a4d5b0c |

### Pyridoxine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd |

### Quinidine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Ventricular arrhythmia | Tachycardia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3af30c3b-944e-4293-baa5-38965b1d1137 |

### Ramipril (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| coronary artery disorder | heart failure | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3c3f2f6c-855e-41e6-aee2-3ad153931768 |

### Ravulizumab (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| hemolytic-uremic syndrome | thrombotic microangiopathy | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a9a590d9-0217-43c7-908d-e62a71279791 |

### Riboflavin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd |

### Riociguat (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| pulmonary arterial hypertension | chronic thromboembolic pulmonary hypertension | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7b57509a-3d5d-41d4-8fed-1471e26372a3 |

### Rolapitant (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Chemotherapy-induced nausea and vomiting | Vomiting; Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ed3ef3f8-8cb7-40db-9d75-e728ee607760 |

### Sacubitril (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| congestive heart failure | symptomatic heart failure | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=000dc81d-ab91-450c-8eae-8eb74e72296f |

### Sarilumab (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| rheumatoid arthritis | juvenile idiopathic arthritis; polymyalgia rheumatica | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=827bc01c-d379-4266-a18c-c7f904b76af3 |

### Scopolamine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| post operative nausea and vomiting | Vomiting; Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4d705c57-fa98-46e0-97f3-38e1b0ada76b |

### Sertraline (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| obsessive-compulsive disorder | anxiety; panic disorder | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=06c47a1b-e41a-457d-8a4f-863cece11d1c |

### Sitagliptin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| hyperlipidemia | hypertriglyceridemia; Hypercholesterolemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2062b3d3-580f-46f8-94b6-4bdecb7b53b1 |

### Sodium Ascorbate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd |

### Sodium Citrate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5e273c62-e582-4a40-90aa-c7c723cbcdf1 |

### Solifenacin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| overactive bladder | Urinary incontinence | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0b1172d6-8591-40fe-987f-b0066cf71989 |

### Sotalol (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Ventricular arrhythmia | Tachycardia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1f33f900-0777-4a92-a7f7-00cf3d57d95c |

### Stannous Fluoride (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Gingival bleeding | gingivitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=445ec57e-dc3c-49a0-8ca9-4806fcdc0303 |

### Sulconazole (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| tinea pedis | tinea corporis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1d822e06-f37e-4984-8365-efd4c4451478 |

### Sulfasalazine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| juvenile idiopathic arthritis | rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=257cee60-b68f-4c2b-b57d-8e4d73d17e09 |

### Tafluprost (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ocular hypertension | glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a3173c26-0e19-47af-a01c-3fc06b2700d1 |

### Tapentadol (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Chronic pain | neuropathic pain | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=8aac7e48-f10c-4623-8fb5-1d74d5e22520 |

### Temozolomide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| glioblastoma | anaplastic astrocytoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=046a9011-3911-4d3f-a15f-fbb56d5aad56 |

### Testosterone (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| hypogonadotropic hypogonadism | cryptorchidism | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=053a7300-0bce-11e0-9d16-0002a5d5c51b |

### Theophylline (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| asthma | bronchitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4bc5d8ca-58de-4683-a27a-3e216b20e82b |

### Thiamine Ion (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0722734e-5a30-47af-99a3-2512848b45cd |

### Thiotepa (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| adenocarcinoma | papillary carcinoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6cd6ae89-c553-4328-9262-4363610a1f19 |

### Tipiracil (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| colorectal adenocarcinoma | gastroesophageal junction adenocarcinoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f5beed22-d71d-4c0d-8dca-2c7317d65d85 |

### Tobramycin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anterior uveitis | iritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3dd9b060-5355-404d-bdf1-09ee8b52a9f5 |

### Tofacitinib (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| psoriatic arthritis | ankylosing spondylitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=68e3d6b2-7838-4d2d-a417-09d919b43e13 |

### Tolnaftate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| tinea pedis | tinea corporis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=28ab9f1b-65cd-4405-a9a3-f3c9b836693d |

### Tolterodine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| overactive bladder | Urinary incontinence | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0565f75a-3f4f-436e-930e-c31c6fa2b1e7 |

### Topiramate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| migraine disorder | epilepsy | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=202b1a2a-11dc-4c3d-aa53-27512a98a042 |

### Trastuzumab (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| breast carcinoma | adenocarcinoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=492dbdb2-077e-4064-bff3-372d6af0a7a2 |

### Trastuzumab Deruxtecan (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| breast cancer | lung cancer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7e67e73e-ddf4-4e4d-8b50-09d7514910b6 |

### Travoprost (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| ocular hypertension | glaucoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=028455e0-ae77-4213-8819-3b58ef7d6a14 |

### Triamcinolone (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| osteoarthritis | synovitis; rheumatoid arthritis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f280d8f5-4224-4f3b-be1b-ceb7587b15c3 |

### Trifluridine (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| colorectal adenocarcinoma | gastroesophageal junction adenocarcinoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f5beed22-d71d-4c0d-8dca-2c7317d65d85 |

### Trimethobenzamide (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| post operative nausea and vomiting | Vomiting; Nausea | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=05845d9b-a9ce-42c8-8598-48a938d9ac38 |

### Trospium (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| overactive bladder | Urinary incontinence | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0ac65eae-b3dd-4cda-aec2-ff1e954a93a4 |

### Tucatinib (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| colorectal carcinoma | metastatic colorectal cancer | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f27eb1b9-b7fc-424e-988f-84dd7bb195a3 |

### Umbralisib (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| follicular lymphoma | marginal zone lymphoma | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2cdecefe-c9e4-4af3-bbaa-a1111c768d29 |

### Ustekinumab (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Crohn disease | colitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c77a9664-e3bb-4023-b400-127aa53bca2b |

### Valproic Acid (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| migraine disorder | epilepsy | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=08a65cf4-7749-4ceb-6895-8f4805e2b01f |

### Valsartan (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| congestive heart failure | symptomatic heart failure | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=000dc81d-ab91-450c-8eae-8eb74e72296f |

### Vedolizumab (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Crohn disease | colitis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6e94621c-1a95-4af9-98d1-52b9e6f1949c |

### Vibegron (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| overactive bladder | Urinary incontinence | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=25f21d25-14f8-4fda-91f6-7aa8b68aa1c8 |

### Warfarin (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| Thromboembolism | Venous thrombosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=06b0fad4-fb3d-497f-8bf1-8d8a79ac4164 |

### Zinc Sulfate (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| anemia (phenotype) | anemia | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4d4d823b-ff2f-4746-9bd7-44def2b81347 |

### Zoledronic Acid (1)

| Disease | Subtype the label names | Source record |
|---|---|---|
| bone Paget disease | osteoporosis | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=164500d7-51cf-438a-8bee-7a7dce76ad7a |
