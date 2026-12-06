# LIST1: pages that are not diseases (processes, traits, broad labels)

*Written by Claude Code for ticket LIST1, 6 Dec 2026, for Shreshth and Kashish. Built on OT2's branch
(`claude/brave-dirac-axm40p` at `52ed402`). Every candidate is in `docs/list1/candidates.csv`.*

Shreshth chose option A: these pages keep their address, but are **unlisted** (noindex, out of every sitemap
and the Diseases A to Z). In search their row says **Process**, **Trait** or **Label** instead of "Disease",
and, like a measurement, they are never first and never opened on their own (MAIN 9). The list is `moonlight/not_diseases.json`,
written by hand; each row was judged one by one (MAIN 9), never by a word in the name.

**New words, all UNSIGNED until Kashish signs them: the three search tags ("Process", "Trait", "Label") and the unlisted line (section 9).**

## 1. Counts

| Kind | On the list | Listed today on live (26.09) | Listed on 26.12 before LIST1 |
|---|---:|---:|---:|
| Process (GO biological process) | 17 | 17 | 2 |
| Trait (EFO measurement or trait) | 16 | 16 | 5 |
| Label (broad label) | 8 | 7 | 4 |
| **Total** | **41** | **40** | **11** |

| Other tables in this report | Entries | What happens in this PR |
|---|---:|---|
| Has approved medicines: Shreshth decides (section 4) | 24 | stay listed, say "Disease" |
| Borderline: Shreshth decides (section 5) | 13 | stay listed, say "Disease" |
| Real conditions, checked and kept (section 6) | 127 | nothing |
| No page on 26.12 (retired or a measurement; OT2 redirects them) | 23 | nothing (on the list only if judged above) |

**Why 26.12 lists fewer of them.** OT2's move to 26.12 already takes most of these pages off the list by
itself: 26.12 links fewer trials to them, and a page with no main Approved card and no In trials card is
unlisted. Memory, Short-term memory and Complication are all unlisted on 26.12 without LIST1 (0 In trials
cards each; Complication keeps one card in its narrower box, which does not list a page). They are on the
list anyway, so a later release that links trials to them again does not list them again.

## 2. The three the ticket starts with

| Id | Live page | Kind | 26.09 (live): approved main / In trials | 26.12 |
|---|---|---|---|---|
| `GO_0007613` | /disease/memory | Process | listed (0 / 1) | unlisted (0 / 0) |
| `EFO_0004335` | /disease/short-term-memory | Trait | listed (0 / 3) | unlisted (0 / 0) |
| `EFO_0009518` | /disease/complication | Label | listed (0 / 1) | unlisted (0 / 0) |

## 3. Unlisted by this PR (41)

"(a / t)" is the page's main Approved cards / In trials cards. Every one has 0 main Approved cards in both releases.

| Id | Name | Tag in search | 26.09 (live) | 26.12 (OT2) | Why |
|---|---|---|---|---|---|
| `GO_0007596` | blood coagulation | Process | listed (0 / 7) | unlisted (0 / 0) | The body's clotting process. Clotting diseases (for example blood coagulation disease) have their own pages. |
| `GO_0006956` | complement activation | Process | listed (0 / 1) | unlisted (0 / 0) | An immune process, not a disease. |
| `GO_0035483` | gastric emptying | Process | listed (0 / 1) | unlisted (0 / 0) | How the stomach empties. The disease is gastroparesis (its own listed page). |
| `GO_0042593` | glucose homeostasis | Process | listed (0 / 1) | unlisted (0 / 0) | How the body keeps blood sugar steady, not a disease. |
| `GO_0006006` | glucose metabolic process | Process | listed (0 / 3) | unlisted (0 / 0) | How cells use sugar, not a disease. |
| `GO_0006954` | inflammatory response | Process | listed (0 / 6) | unlisted (0 / 0) | The body's inflammation process, not one disease. |
| `GO_0030073` | insulin secretion | Process | listed (0 / 1) | unlisted (0 / 0) | How the pancreas releases insulin, not a disease. |
| `GO_0007613` | memory | Process | listed (0 / 1) | unlisted (0 / 0) | What the brain does to remember, not a disease. (Memory impairment is a separate, real page.) |
| `GO_0008152` | metabolic process | Process | listed (0 / 1) | unlisted (0 / 0) | All of the body's chemistry, not a disease. |
| `GO_0001503` | ossification | Process | listed (0 / 1) | unlisted (0 / 0) | How bone is made, not a disease. |
| `GO_0030168` | platelet activation | Process | listed (0 / 4) | unlisted (0 / 0) | What platelets do, not a disease. |
| `GO_0070527` | platelet aggregation | Process | listed (0 / 4) | unlisted (0 / 0) | Platelets sticking together, a normal process, not a disease. |
| `GO_1901558` | response to metformin | Process | listed (0 / 1) | unlisted (0 / 0) | How cells respond to one medicine, not a disease. |
| `GO_0006950` | response to stress | Process | listed (0 / 3) | listed (0 / 1) | How cells respond to stress, not a disease. |
| `GO_0019233` | sensory perception of pain | Process | listed (0 / 2) | unlisted (0 / 0) | How the body senses pain, not a disease. Pain conditions have their own pages. |
| `GO_0044691` | tooth eruption | Process | listed (0 / 1) | unlisted (0 / 0) | Teeth coming through, a normal process, not a disease. |
| `GO_0042060` | wound healing | Process | listed (0 / 22) | listed (0 / 9) | How the body heals a wound, not a disease. Wounds and ulcers have their own pages. |
| `EFO_0022597` | aging | Trait | listed (0 / 9) | listed (0 / 1) | Getting older, not a disease. |
| `EFO_0004329` | alcohol drinking | Trait | listed (0 / 5) | listed (0 / 2) | A behaviour (drinking alcohol), not a disease. Alcohol dependence is the condition (its own listed page). |
| `EFO_0004566` | body weight gain | Trait | listed (0 / 1) | listed (0 / 3) | A measured change (weight going up), not a disease. |
| `EFO_0009837` | bronchodilation | Trait | listed (0 / 2) | unlisted (0 / 0) | Airways widening, a body response, not a disease. |
| `EFO_0007585` | Cannabis use | Trait | listed (0 / 5) | unlisted (0 / 0) | A behaviour (using cannabis), not a disease. Cannabis dependence is the condition (its own listed page). |
| `EFO_0003925` | cognition | Trait | listed (0 / 5) | unlisted (0 / 0) | A measured ability (thinking), not a disease. |
| `EFO_0005109` | energy expenditure | Trait | listed (0 / 2) | unlisted (0 / 0) | A measurement (energy the body uses), not a disease. |
| `EFO_0003939` | energy intake | Trait | listed (0 / 1) | unlisted (0 / 0) | A measurement (how much a person eats), not a disease. |
| `EFO_0002756` | fasting | Trait | listed (0 / 1) | unlisted (0 / 0) | Not eating for a time, not a disease. |
| `EFO_0004699` | gambling behaviour | Trait | listed (0 / 9) | listed (0 / 8) | A behaviour, not a disease. Pathological gambling is the condition (its own listed page). |
| `EFO_0004803` | male fertility | Trait | listed (0 / 1) | unlisted (0 / 0) | A trait (male fertility), not a disease. Male infertility has its own listed page. |
| `EFO_1001905` | oxidative stress | Trait | listed (0 / 9) | unlisted (0 / 0) | A state of cells, not a disease. |
| `EFO_0920045` | response to penicillin | Trait | listed (0 / 1) | unlisted (0 / 0) | How a person responds to one medicine, not a disease. |
| `EFO_0004335` | short-term memory | Trait | listed (0 / 3) | unlisted (0 / 0) | A measured ability (a memory test score), not a disease. |
| `EFO_0004318` | smoking behavior | Trait | listed (0 / 19) | unlisted (0 / 0) | A behaviour (smoking), not a disease. Nicotine dependence is the condition (its own listed page). |
| `EFO_0004319` | smoking cessation | Trait | listed (0 / 21) | listed (0 / 16) | A behaviour (stopping smoking), not a disease. |
| `EFO_0003837` | calcification | Label | listed (0 / 3) | no page | A broad label (calcium building up anywhere), not one disease. |
| `EFO_0009518` | complication | Label | listed (0 / 1) | unlisted (0 / 0) | A broad label for anything that goes wrong after an illness or treatment, not one disease. |
| `EFO_0002460` | hypertrophy | Label | unlisted (0 / 0) | listed (0 / 1) | A broad label (a body part growing bigger), not one disease. Cardiac hypertrophy is a real page. |
| `EFO_0009426` | necrosis | Label | listed (0 / 1) | unlisted (0 / 0) | A broad label (tissue dying anywhere), not one disease. |
| `EFO_0004364` | neurobehavioral manifestations | Label | listed (0 / 1) | listed (0 / 1) | A broad label for changes in behaviour, not one disease. |
| `EFO_0005323` | post-operative sign or symptom | Label | listed (0 / 3) | listed (0 / 1) | A broad label for any sign or symptom after an operation, not one disease. |
| `EFO_0003765` | sign or symptom | Label | listed (0 / 1) | unlisted (0 / 0) | A broad label for any sign or symptom, not one disease. |
| `EFO_0006818` | stricture | Label | listed (0 / 5) | listed (0 / 5) | A broad label (any narrowing of a tube in the body), not one disease. |

## 4. Has approved medicines: Shreshth decides (24)

Each is a process, trait or broad label, but its page has at least one main Approved card in 26.09 or 26.12.
MAIN 9: these stay listed in this PR and keep "Disease". They are **not** on `not_diseases.json`. (The code
also has a guard: an entry of the list with a main Approved card is never unlisted.) The kind column is my
suggestion if Shreshth decides to unlist one.

| Id | Name | Suggested kind | 26.09 (live) | 26.12 (OT2) |
|---|---|---|---|---|
| `GO_0045453` | bone resorption | Process | listed (1 / 0) | listed (1 / 0) |
| `GO_0040007` | growth | Process | listed (1 / 0) | unlisted (0 / 0) |
| `GO_0042697` | menopause | Process | listed (11 / 13) | listed (11 / 11) |
| `GO_0030728` | ovulation | Process | listed (1 / 12) | unlisted (0 / 0) |
| `EFO_0003015` | aggressive behavior | Trait | listed (2 / 23) | listed (2 / 11) |
| `EFO_0003963` | freckles | Trait | listed (8 / 29) | listed (8 / 18) |
| `EFO_0009473` | hemolysis | Trait | listed (2 / 1) | listed (2 / 0) |
| `EFO_0009708` | metastasis | Trait | listed (7 / 7) | listed (7 / 12) |
| `EFO_0002950` | pregnancy | Trait | listed (1 / 41) | listed (1 / 25) |
| `EFO_0005422` | skin aging | Trait | listed (4 / 4) | listed (4 / 10) |
| `EFO_1000096` | Atrophy | Label | listed (8 / 0) | listed (8 / 0) |
| `MONDO_0004995` | cardiovascular disorder | Label | listed (2 / 122) | listed (4 / 207) |
| `MONDO_0021205` | disorder of ear | Label | listed (1 / 0) | listed (1 / 0) |
| `MONDO_0005151` | endocrine system disorder | Label | listed (4 / 0) | listed (4 / 0) |
| `MONDO_0005570` | hematologic disorder | Label | listed (0 / 25) | listed (2 / 4) |
| `MP_0001914` | hemorrhage | Label | listed (30 / 42) | listed (42 / 54) |
| `MONDO_0005046` | immune system disorder | Label | listed (1 / 16) | listed (0 / 25) |
| `EFO_0000544` | infection | Label | listed (114 / 48) | listed (118 / 41) |
| `MONDO_0005550` | infectious disease | Label | listed (1 / 9) | listed (0 / 10) |
| `MP_0001845` | inflammation | Label | listed (31 / 77) | listed (31 / 30) |
| `MONDO_0021178` | injury | Label | listed (8 / 36) | listed (6 / 29) |
| `MONDO_0005071` | nervous system disorder | Label | listed (1 / 8) | listed (0 / 13) |
| `OTAR_0000020` | nutritional or metabolic disease | Label | listed (2 / 0) | listed (2 / 0) |
| `MONDO_0002118` | urinary system disorder | Label | listed (1 / 0) | listed (1 / 4) |

## 5. Borderline: kept listed, Shreshth decides (13)

Not plainly a disease, but people may mean a real condition by these words, or the word needs care.
They stay listed and keep "Disease" in this PR.

| Id | Name | 26.09 (live) | 26.12 (OT2) | Why it is borderline |
|---|---|---|---|---|
| `EFO_0004347` | addictive behaviour | unlisted (0 / 0) | listed (0 / 1) | A behaviour, but close to addiction, a real condition. |
| `EFO_0004321` | attempted suicide | listed (0 / 8) | unlisted (0 / 0) | An event, not a disease. A sensitive word: Shreshth decides how to show it. |
| `EFO_0009836` | bronchoconstriction | listed (0 / 1) | listed (0 / 7) | A body response, but often studied as a condition (exercise-induced bronchoconstriction). |
| `EFO_0020003` | drug toxicity | unlisted (0 / 0) | listed (0 / 11) | A broad label for harm from medicines, but often treated as one clinical problem. |
| `EFO_0010282` | gastrointestinal disease | listed (0 / 13) | listed (0 / 45) | One of Open Targets' top groups. A broad label, but also a real disease group like heart disorder. |
| `MONDO_0002515` | hepatobiliary disorder | listed (0 / 1) | unlisted (0 / 0) | One of Open Targets' top groups (broad label), but a real disease group. |
| `EFO_0004595` | HIV mother to child transmission | unlisted (0 / 0) | listed (0 / 4) | An event, not a disease, but preventing it is a real clinical topic. |
| `GO_0002524` | hypersensitivity | listed (0 / 3) | listed (0 / 2) | The GO entry is the immune process, but people typing 'hypersensitivity' usually mean an allergic reaction, a real condition. |
| `MONDO_0002025` | psychiatric disorder | listed (0 / 15) | listed (0 / 5) | One of Open Targets' top groups (broad label), but a real disease group. |
| `EFO_0008527` | steatosis | listed (0 / 7) | unlisted (0 / 0) | A finding (fatty change in an organ); usually means fatty liver, a real condition. |
| `EFO_0007624` | suicide | listed (0 / 7) | listed (0 / 5) | An event, not a disease. A sensitive word: Shreshth decides how to show it. |
| `EFO_0920000` | systemic inflammation | listed (0 / 4) | listed (0 / 1) | A broad state, close to a condition. |
| `GO_0001806` | type IV hypersensitivity | listed (0 / 1) | unlisted (0 / 0) | Same as hypersensitivity: the GO process, but 'delayed allergy' is a real condition. |

## 6. Real conditions, checked and kept (127)

Found by the area search (an EFO, MP or other non-MONDO id filed under measurement, phenotype or biological
process), read one by one, and judged a real condition, sign or disease. They stay listed and say "Disease".
Memory impairment (`EFO_0001072`) is one of them, as MAIN 9 thought.

abnormal glucose tolerance (`EFO_0002546`), acute-on-chronic liver failure (`EFO_0007949`), airway hyperresponsiveness (`EFO_0005414`), albuminuria (`EFO_0004285`), alloimmunization (`EFO_0006804`), anemia (phenotype) (`EFO_0004272`), angina pectoris (`EFO_0003913`), angina unstable (`EFO_0020925`), asthenia (`EFO_0007625`), atopic asthma (`EFO_0010638`), atrophic macular degeneration (`EFO_1001492`), autonomic dysreflexia (`EFO_1001762`), biliary liver cirrhosis (`EFO_0004267`), bone metastasis (`EFO_0009870`), cancer pain (`EFO_0801084`), cardiac arrest (`EFO_0009492`), cardiac hypertrophy (`EFO_0002503`), Chemotherapy-induced nausea and vomiting (`EFO_0006911`), choroidal melanoma (`EFO_0009093`), chronic back pain (`EFO_0022861`), chronic hepatitis (`EFO_0008496`), chronic musculoskeletal pain (`EFO_0022195`), chronic neck pain (`EFO_0022862`), chronic shoulder pain (`EFO_0022864`), chronic thromboembolic pulmonary hypertension (`EFO_0022954`), chronic ulcer of skin (`EFO_0007066`), chronic widespread pain (`EFO_0010099`), cleft lip (`EFO_0003959`), colonic pseudo-obstruction (`EFO_1000871`), convulsion (`EFO_0009853`), coronary artery calcification (`EFO_0004723`), decreased kidney function (`EFO_0020912`), decubitus ulcer (`EFO_0007067`), deep vein thrombosis (`EFO_0003907`), dizziness (`EFO_0009847`), dysuria (`EFO_0003901`), edema (`EFO_0009373`), epistaxis (`EFO_0003895`), extended oligoarticular juvenile idiopathic arthritis (`EFO_0009746`), eye inflammation (`EFO_0005752`), eye swelling (`EFO_0010679`), facial pain (`EFO_0009625`), fecal incontinence (`EFO_0009523`), fetal hypoxia (`EFO_1001793`), folate deficiency (`EFO_0001070`), frontal fibrosing alopecia (`EFO_0009855`), gastrointestinal mucositis (`EFO_1001891`), Graves ophthalmopathy (`EFO_1001466`), hand eczema (`EFO_0022959`), heart transplant rejection (`EFO_0003046`), hematoma (`EFO_0010680`), HIV-associated neurocognitive disorder (`EFO_0007948`), hyperuricemia (`EFO_0009104`), hypoxia (`EFO_0009444`), idiopathic pulmonary fibrosis (`EFO_0000768`), impetigo (`EFO_1000714`), intestinal necrosis (`EFO_0005632`), intestinal pseudo-obstruction (`EFO_1000988`), intracranial hemorrhage (`EFO_0000551`), intracranial subdural hematoma (`EFO_1001801`), ischemia (`EFO_0000556`), latent autoimmune diabetes in adults (`EFO_0009706`), left ventricular hypertrophy (`EFO_0003896`), lichen planopilaris (`EFO_0009856`), lobar intracerebral hemorrhage (`EFO_0010177`), lower urinary tract symptom (`EFO_0008008`), lumbar disc herniation (`EFO_1002005`), major depressive episode (`EFO_0007634`), mastodynia (`EFO_1001366`), memory impairment (`EFO_0001072`), monoclonal B-cell lymphocytosis (`EFO_0006889`), motion sickness (`EFO_0006928`), mucositis (`EFO_1001898`), muscle atrophy (`EFO_0009851`), muscle cramp (`EFO_0009846`), myelosuppression (`EFO_0007053`), neonatal encephalopathy (`EFO_0022985`), neuropathic pain (`EFO_0005762`), nightmare (`EFO_0009844`), non-infectious posterior uveitis (`EFO_0700108`), non-small cell lung adenocarcinoma (`EFO_0005288`), oral lichen planus (`EFO_0008517`), osteomalacia (`EFO_1002027`), ototoxicity (`EFO_0006951`), pancreatic tubular adenocarcinoma (`EFO_0006471`), paroxysmal tachycardia (`EFO_0009493`), pathological myopia (`EFO_0004207`), Plantar Fasciitis (`EFO_1001909`), post operative nausea and vomiting (`EFO_0004888`), post-operative atrial fibrillation (`EFO_0009952`), post-operative delirium (`EFO_0009954`), postpartum hemorrhage (`EFO_0009579`), postprandial hyperlipidemia (`EFO_0007632`), premature birth (`EFO_0003917`), psoriasis vulgaris (`EFO_1001494`), psychotic symptoms (`EFO_0005940`), Pulmonary arterial hypertension associated with portal hypertension (`EFO_0009197`), pulmonary vascular congestion (`EFO_0009866`), Purpura Fulminans (`EFO_1001913`), Radiation-induced nausea and vomiting (`EFO_0006912`), renal colic (`EFO_1001412`), respiratory depression (`EFO_0009842`), septic shock (`EFO_0006834`), severe aplastic anemia (`EFO_0006927`), sexual dysfunction (`EFO_0004714`), shortness of breath (`EFO_0009727`), skin wound (`EFO_0005756`), small vessel stroke (`EFO_1001504`), stenosing tenosynovitis (`EFO_0010822`), sudden cardiac arrest (`EFO_0004278`), suicidal ideation (`EFO_0004320`), systemic inflammatory response syndrome (`EFO_1001478`), Thiamine deficiency (`EFO_0008569`), toothache (`EFO_0010072`), treatment-resistant hypertension (`EFO_1002006`), tympanic membrane perforation (`EFO_0009472`), Unclassified Renal Cell Carcinoma (`EFO_1000603`), ureter urothelial carcinoma (`EFO_1001973`), urgency urinary incontinence (`EFO_0006865`), vaginal discharge (`EFO_0009365`), varicose ulcer (`EFO_1001923`), ventilator-associated pneumonia (`EFO_1001865`), ventral hernia (`EFO_1001866`), ventricular ectopy (`EFO_0009276`), vitamin D deficiency (`EFO_0003762`), xerostomia (`EFO_0009869`), Zinc deficiency (`EFO_1000003`).

No page on 26.12 (retired or now a measurement, so OT2 redirects them; unchanged here):
anaplastic lung carcinoma (`EFO_1000016`), aortic stenosis (`EFO_0000266`), ascorbic acid deficiency (`EFO_1000822`), Atrophic Vaginitis (`EFO_1001271`), bronchioloalveolar carcinoma (`EFO_1001941`), cardiac arrhythmia (`EFO_0004269`), cystic fibrosis-related diabetes (`EFO_0801077`), End Stage Liver Disease (`EFO_1001311`), extrinsic allergic alveolitis (`EFO_1001321`), hemorrhagic stroke (`EFO_0020921`), hereditary ATTR amyloidosis (`EFO_0700065`), limited scleroderma (`EFO_1001017`), Medullary Cystic Kidney Disease Type II (`EFO_0008618`), multiple sclerosis symptom measurement (`EFO_0803536`), neuropathy (`EFO_0004149`), non-alcoholic fatty liver (`EFO_1001248`), oral mucositis (`EFO_1001904`), pigmented villonodular synovitis (`EFO_1001106`), pneumococcal pneumonia (`EFO_1001474`), pyoderma gangrenosum (`EFO_0006835`), pyruvate decarboxylase deficiency (`EFO_0007459`), vaginal inflammation (`EFO_0005757`), vitamin deficiency (`EFO_0005878`).

## 7. NB's live sitemap report, cross-checked

NB's numbers match a build of `main` on the live files (26.09 copy, 3 Dec trials file): **3,273** listed disease
pages, **23** GO ids listed. Each of NB's 27 ids:

| Id | Name | Verdict | 26.09 (live) | 26.12 (OT2) |
|---|---|---|---|---|
| `EFO_0001072` | memory impairment | real condition: kept | listed (0 / 15) | listed (0 / 9) |
| `EFO_0004335` | short-term memory | unlisted: Trait | listed (0 / 3) | unlisted (0 / 0) |
| `EFO_0009518` | complication | unlisted: Label | listed (0 / 1) | unlisted (0 / 0) |
| `EFO_0803536` | multiple sclerosis symptom measurement | no page on 26.12 | listed (29 / 208) | no page |
| `GO_0001503` | ossification | unlisted: Process | listed (0 / 1) | unlisted (0 / 0) |
| `GO_0001806` | type IV hypersensitivity | borderline: Shreshth decides | listed (0 / 1) | unlisted (0 / 0) |
| `GO_0002524` | hypersensitivity | borderline: Shreshth decides | listed (0 / 3) | listed (0 / 2) |
| `GO_0006006` | glucose metabolic process | unlisted: Process | listed (0 / 3) | unlisted (0 / 0) |
| `GO_0006950` | response to stress | unlisted: Process | listed (0 / 3) | listed (0 / 1) |
| `GO_0006954` | inflammatory response | unlisted: Process | listed (0 / 6) | unlisted (0 / 0) |
| `GO_0006956` | complement activation | unlisted: Process | listed (0 / 1) | unlisted (0 / 0) |
| `GO_0007596` | blood coagulation | unlisted: Process | listed (0 / 7) | unlisted (0 / 0) |
| `GO_0007613` | memory | unlisted: Process | listed (0 / 1) | unlisted (0 / 0) |
| `GO_0008152` | metabolic process | unlisted: Process | listed (0 / 1) | unlisted (0 / 0) |
| `GO_0019233` | sensory perception of pain | unlisted: Process | listed (0 / 2) | unlisted (0 / 0) |
| `GO_0030073` | insulin secretion | unlisted: Process | listed (0 / 1) | unlisted (0 / 0) |
| `GO_0030168` | platelet activation | unlisted: Process | listed (0 / 4) | unlisted (0 / 0) |
| `GO_0030728` | ovulation | has approved medicines: Shreshth decides | listed (1 / 12) | unlisted (0 / 0) |
| `GO_0035483` | gastric emptying | unlisted: Process | listed (0 / 1) | unlisted (0 / 0) |
| `GO_0040007` | growth | has approved medicines: Shreshth decides | listed (1 / 0) | unlisted (0 / 0) |
| `GO_0042060` | wound healing | unlisted: Process | listed (0 / 22) | listed (0 / 9) |
| `GO_0042593` | glucose homeostasis | unlisted: Process | listed (0 / 1) | unlisted (0 / 0) |
| `GO_0042697` | menopause | has approved medicines: Shreshth decides | listed (11 / 13) | listed (11 / 11) |
| `GO_0044691` | tooth eruption | unlisted: Process | listed (0 / 1) | unlisted (0 / 0) |
| `GO_0045453` | bone resorption | has approved medicines: Shreshth decides | listed (1 / 0) | listed (1 / 0) |
| `GO_0070527` | platelet aggregation | unlisted: Process | listed (0 / 4) | unlisted (0 / 0) |
| `GO_1901558` | response to metformin | unlisted: Process | listed (0 / 1) | unlisted (0 / 0) |

## 8. How the candidates were found

1. NB's 23 GO and 4 EFO ids (live sitemap, 6 Dec).
2. Every page listed on 26.09 or on 26.12 whose id is a GO id; or a non-MONDO, non-HP, non-Orphanet id (EFO,
   MP, OBA ...) whose Open Targets areas include measurement (`EFO_0001444`), phenotype (`EFO_0000651`) or
   biological process (`GO_0008150`; Short-term memory is filed there); or an id that is itself one of
   Open Targets' top areas (or an OTAR id).
3. A read of every listed page name for broad words ("complication", "injury", "sign or symptom",
   "disease", "disorder" ...). This found Complication (filed under "injury, poisoning or other
   complication", so step 2 missed it) and injury.
4. Each candidate read and judged by hand (sections 3 to 6).

Not checked, on purpose: HP ids (the clinical signs ontology: 380 listed on live, e.g. "Atypical behavior",
`HP_0000708`) and MONDO groups below Open Targets' top areas ("heart disorder", "eye disorder"). Both are
outside the ticket's three kinds; say if you want them read the same way.

## 9. MAIN 9's rulings (6 Dec), applied in this PR

1. **Sections 4 and 5:** none of them is unlisted. Any entry with a main Approved card, and anything
   borderline, stays listed and goes to Shreshth (the PR body has both tables). That includes Menopause,
   Hypersensitivity and Memory impairment.
2. **Search order: exactly as a measurement.** These entries are never first, even when the typed words are
   the entry's whole name, unless an everyday-words row chooses them (SR1 step 4, one rule for all
   non-disease entries). They stay in the results. On `/search`, if the entry is the *only* whole match it
   still heads the "Exact match" box, exactly as a lone measurement does today; with any real whole match,
   the real one goes first. On the home search (one list) the first real disease moves above it.
3. **Never opened on their own,** the same as measurements: "memory" shows the results list with Memory in it.
4. **The unlisted line,** for these entries only: "{Name} is a {kind} in the research data, not a disease, so
   Moonlight does not list it with the diseases." ({kind}: process, trait or label, lower case.) Every other
   unlisted page keeps W202 unchanged.

**Words for Kashish's sheet (all UNSIGNED):** the search tags "Process", "Trait", "Label", and the line above
(`disease_page.W_LIST1`).

Not changed, noticed: the small kind line above an unlisted page's name still says "Disease" (W106), on these
pages too. Changing it would be new words; say if you want it.

## 10. Proof: only listing and search order change

Full 26.12 build, both times with this branch's code, the 26.12 copy built here (175,321,088 bytes, as OT2)
and the 26.12 trials file built here (168,814 studies, 52,789,248 bytes, as OT2). *Before* used a list of only
the three ticket ids (all three already unlisted by 26.12's own data, so this equals the build without LIST1);
*after* used the final list. Script: `proof.py` in the session (not committed); numbers below are its output.

| Check | Result |
|---|---|
| Rows | 20905 before, 20905 after, same ids |
| Columns that differ in any row | `level` (11 rows) |
| Rows whose level moved | 11, all listed -> unlisted, exactly the list's ids that were listed |
| Listed pages | 3120 -> 3109 |
| `sitemap-1.xml` | 3120 -> 3109 lines: 11 left, 0 joined |
| Diseases A to Z | 3120 -> 3109 pages; the same letters |
| One search (`/search`) | 90 searches (every word of every name on the list): the same pages found every time; order, tag or both differ in 86 |
| The 72 pinned 26.12 pages (`tests/ot2/disease_pages_26_12.json`) | re-recorded with `OT2_RECORD=1` after MAIN 9's rulings: the file comes out byte for byte the same (sha256 `03d0b152...`), so the re-pin commit holds no pin change. None of the 18 proof diseases is on the list. |

Pages that leave the sitemap and the A to Z on 26.12: `/disease/aging`, `/disease/alcohol-drinking`, `/disease/body-weight-gain`, `/disease/gambling-behaviour`, `/disease/hypertrophy`, `/disease/neurobehavioral-manifestations`, `/disease/post-operative-sign-or-symptom`, `/disease/response-to-stress`, `/disease/smoking-cessation`, `/disease/stricture`, `/disease/wound-healing`.

The pages themselves: an unlisted page already says `noindex` and drops its description; that comes from the
level alone. On these pages LIST1's line takes W202's place ("{Name} is a {kind} in the research data, not a
disease, so Moonlight does not list it with the diseases."; UNSIGNED). No other part of a page changes.

Search examples (first rows, before -> after):

- **aging**: Aging (Disease), Hippocampal sclerosis of aging (Disease), Skin aging (Disease), Acroosteolysis-keloid-like lesions-premature aging syndrome (Disease), Brain imaging abnormality (Disease) -> Aging (Trait), Hippocampal sclerosis of aging (Disease), Skin aging (Disease), Acroosteolysis-keloid-like lesions-premature aging syndrome (Disease), Brain imaging abnormality (Disease)
- **smoking**: Nicotine dependence (Disease), Smoking behavior (Disease), Smoking cessation (Disease), Smoking initiation (Disease), Response to smoking cessation agent (Disease) -> Nicotine dependence (Disease), Smoking behavior (Trait), Smoking initiation (Disease), Smoking cessation (Trait), Response to smoking cessation agent (Disease)
- **wound healing**: Wound healing (Disease), Abnormal vascular wound healing (Disease), Negative regulation of wound healing (Disease), Poor wound healing (Disease), Regulation of wound healing (Disease) -> Wound healing (Process), Abnormal vascular wound healing (Disease), Negative regulation of wound healing (Disease), Poor wound healing (Disease), Regulation of wound healing (Disease)
