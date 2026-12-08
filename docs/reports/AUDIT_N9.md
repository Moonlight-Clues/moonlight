# AUDIT_N9: proposed plainer notes for 23 corrections

Report only for these notes. None of the 23 entries below was edited. No app code and no page file was changed. Written on 3 Dec 2026.
For learning and research exploration, not medical advice.

## What this is

`AUDIT_N5.md` marked 36 corrections as not passing. Of those, 23 carry the note "This looks like a mistake in the database. The official label is for a different disease.", yet the label names the disease in some other role (another name for it, a different ingredient of the same product, people at risk of it, a wider group, or only in a warning). The other 13 are not in this list: 12 carry a different note ("A doctor confirmed this looks wrong.", C-001 to C-012) and one (C-136) carries the blood-thinner note.

The brief said "about 30" entries. The count from AUDIT_N5 is 23, so this list has 23. If Kashish also wants the entries that passed but where a label names the disease in a role other than a use (for example C-013, where polycythemia vera is named only as the origin of myelofibrosis), say so and they can be added.

Each proposed note is under 20 words and is for Kashish to choose, change or reject. A proposal is not applied anywhere. `engine.py` allows only three fixed notes today, so using any of these would need a rule change, which needs Kashish's explicit approval, and a ticket that touches the code and its tests.

## Table

| C-number | Medicine | Disease | Current note | Proposed note | Why |
|---|---|---|---|---|---|
| C-049 | Prasterone | rheumatoid arthritis | This looks like a mistake in the database. The official label is for a different disease. | The label names this disease, but for a different medicine in the same kit. (14 words) | N5 found the Prastera kit label names this disease for its ibuprofen part. Prasterone's own part is for lupus. |
| C-083 | Bempedoic Acid | atherosclerosis | This looks like a mistake in the database. The official label is for a different disease. | The label is about cholesterol and heart problems. It names this disease only in a pregnancy warning. (17 words) | N5 found the label's uses are cholesterol and heart-event risk, and atherosclerosis appears only in the pregnancy section. |
| C-111 | Prasterone | osteoarthritis | This looks like a mistake in the database. The official label is for a different disease. | The label names this disease, but for a different medicine in the same kit. (14 words) | N5 found the Prastera kit label names this disease for its ibuprofen part. Prasterone's own part is for lupus. |
| C-126 | Susoctocog Alfa | hemophilia A | This looks like a mistake in the database. The official label is for a different disease. | The label is for a form of this disease that a person is not born with. (16 words) | N5 found the label is for acquired hemophilia A. The label does not itself say the medicine is not for the form people are born with, so Kashish may want to check this wording. |
| C-127 | Nitric Oxide | pulmonary arterial hypertension | This looks like a mistake in the database. The official label is for a different disease. | The label is for newborns with high pressure in the lungs' blood vessels, a wider group. (16 words) | N5 found the label names "pulmonary hypertension" in newborns, the wider group that this disease sits under in Open Targets. |
| C-128 | Biotin | type 2 diabetes mellitus | This looks like a mistake in the database. The official label is for a different disease. | The label names this disease only for people at risk of getting it, not people who have it. (18 words) | N5 found the Divista label says "at risk of developing type 2 diabetes". The disease is named, but for a different group of people, so "different disease" is not quite right. |
| C-129 | Cyanocobalamin | type 2 diabetes mellitus | This looks like a mistake in the database. The official label is for a different disease. | The label names this disease only for people at risk of getting it, not people who have it. (18 words) | N5 found the Divista label says "at risk of developing type 2 diabetes". The disease is named, but for a different group of people, so "different disease" is not quite right. |
| C-130 | Folic Acid | type 2 diabetes mellitus | This looks like a mistake in the database. The official label is for a different disease. | The label names this disease only for people at risk of getting it, not people who have it. (18 words) | N5 found the Divista label says "at risk of developing type 2 diabetes". The disease is named, but for a different group of people, so "different disease" is not quite right. |
| C-131 | Omega-3-Acid Ethyl Esters | type 2 diabetes mellitus | This looks like a mistake in the database. The official label is for a different disease. | The label names this disease only for people at risk of getting it, not people who have it. (18 words) | N5 found the Divista label says "at risk of developing type 2 diabetes". The disease is named, but for a different group of people, so "different disease" is not quite right. |
| C-132 | Pyridoxine | type 2 diabetes mellitus | This looks like a mistake in the database. The official label is for a different disease. | The label names this disease only for people at risk of getting it, not people who have it. (18 words) | N5 found the Divista label says "at risk of developing type 2 diabetes". The disease is named, but for a different group of people, so "different disease" is not quite right. |
| C-133 | Tyrosine | type 2 diabetes mellitus | This looks like a mistake in the database. The official label is for a different disease. | The label names this disease, but for a different medicine in the same kit. (14 words) | N5 found the Appformin kit names type 2 diabetes for its metformin part. Tyrosine's own part is for something else. |
| C-134 | Simvastatin | type 2 diabetes mellitus | This looks like a mistake in the database. The official label is for a different disease. | The label names this disease, but for a different medicine in the same pill. (14 words) | N5 found the Juvisync pill names type 2 diabetes for its sitagliptin part. Simvastatin's own part is for cholesterol. |
| C-141 | Brimonidine | hypertensive disorder | This looks like a mistake in the database. The official label is for a different disease. | The label is for high pressure inside the eye, not high blood pressure. (13 words) | N5 found the label names "ocular hypertension" (eye pressure). Open Targets files that under hypertensive disorder, but it is not blood pressure. |
| C-142 | Latanoprost | hypertensive disorder | This looks like a mistake in the database. The official label is for a different disease. | The label is for high pressure inside the eye, not high blood pressure. (13 words) | N5 found the label names "ocular hypertension" (eye pressure). Open Targets files that under hypertensive disorder, but it is not blood pressure. |
| C-297 | Ascorbic Acid | chronic kidney disease | This looks like a mistake in the database. The official label is for a different disease. | The label uses another name for this same disease, so this may not be a mistake. (16 words) | N5 found the Nephrocaps label says "chronic renal failure", which Open Targets lists as the same disease. The label does name it, just with another name. |
| C-298 | Biotin | chronic kidney disease | This looks like a mistake in the database. The official label is for a different disease. | The label uses another name for this same disease, so this may not be a mistake. (16 words) | N5 found the Nephrocaps label says "chronic renal failure", which Open Targets lists as the same disease. The label does name it, just with another name. |
| C-299 | Cyanocobalamin | chronic kidney disease | This looks like a mistake in the database. The official label is for a different disease. | The label uses another name for this same disease, so this may not be a mistake. (16 words) | N5 found the Nephrocaps label says "chronic renal failure", which Open Targets lists as the same disease. The label does name it, just with another name. |
| C-300 | Folic Acid | chronic kidney disease | This looks like a mistake in the database. The official label is for a different disease. | The label uses another name for this same disease, so this may not be a mistake. (16 words) | N5 found the Nephrocaps label says "chronic renal failure", which Open Targets lists as the same disease. The label does name it, just with another name. |
| C-301 | Niacin | chronic kidney disease | This looks like a mistake in the database. The official label is for a different disease. | The label uses another name for this same disease, so this may not be a mistake. (16 words) | N5 found the Nephrocaps label says "chronic renal failure", which Open Targets lists as the same disease. The label does name it, just with another name. |
| C-302 | Pantothenic Acid | chronic kidney disease | This looks like a mistake in the database. The official label is for a different disease. | The label uses another name for this same disease, so this may not be a mistake. (16 words) | N5 found the Nephrocaps label says "chronic renal failure", which Open Targets lists as the same disease. The label does name it, just with another name. |
| C-303 | Pyridoxine | chronic kidney disease | This looks like a mistake in the database. The official label is for a different disease. | The label uses another name for this same disease, so this may not be a mistake. (16 words) | N5 found the Nephrocaps label says "chronic renal failure", which Open Targets lists as the same disease. The label does name it, just with another name. |
| C-304 | Riboflavin | chronic kidney disease | This looks like a mistake in the database. The official label is for a different disease. | The label uses another name for this same disease, so this may not be a mistake. (16 words) | N5 found the Nephrocaps label says "chronic renal failure", which Open Targets lists as the same disease. The label does name it, just with another name. |
| C-305 | Thiamine Ion | chronic kidney disease | This looks like a mistake in the database. The official label is for a different disease. | The label uses another name for this same disease, so this may not be a mistake. (16 words) | N5 found the Nephrocaps label says "chronic renal failure", which Open Targets lists as the same disease. The label does name it, just with another name. |

## Same wording, grouped

- C-128 to C-132 (five vitamins and omega-3, type 2 diabetes): one proposal.
- C-297 to C-305 (nine vitamins, chronic kidney disease): one proposal.
- C-049, C-111, C-133, C-134 (the disease is named for another ingredient of a kit or pill): same idea, wording differs by kit or pill.
- C-141, C-142 (eye pressure): one proposal.
- C-083, C-126, C-127: one each.

## Also for Kashish: the three new entries of Task N9a

These three were added on 3 Dec 2026 with the same current note as C-141 and C-142. They are not part of the 23. If Kashish picks a plain note for C-141 and C-142, the same one would fit them.

| C-number | Medicine | Disease | Current note | Proposed note | Why |
|---|---|---|---|---|---|
| C-308 | Dorzolamide | hypertensive disorder | This looks like a mistake in the database. The official label is for a different disease. | The label is for high pressure inside the eye, not high blood pressure. (13 words) | Label is for raised eye pressure (ocular hypertension, open-angle glaucoma). |
| C-309 | Brinzolamide | hypertensive disorder | This looks like a mistake in the database. The official label is for a different disease. | The label is for high pressure inside the eye, not high blood pressure. (13 words) | Label is for raised eye pressure (ocular hypertension, open-angle glaucoma). |
| C-310 | Pilocarpine | hypertensive disorder | This looks like a mistake in the database. The official label is for a different disease. | The label is for high pressure inside the eye, not high blood pressure. (13 words) | Label is for raised eye pressure (open-angle glaucoma, ocular hypertension) and other eye uses. |

Tetrabenazine on essential tremor is not in this list. MAIN 7 chose to move it to a later ticket, so no C-311 line was kept. A plain note for that later ticket, if wanted, is: "The label is for sudden jerky movements in Huntington's disease, not for this disease." (14 words). The Xenazine label is for chorea in Huntington's disease and does not name essential tremor.

## What was and was not checked

- Three medicine names were added to `moonlight/names.json` (DORZOLAMIDE, BRINZOLAMIDE, PILOCARPINE), copied from saved Open Targets answers already in the repo. MAIN 7 confirmed those three names. No existing name was changed. The corrections page refuses a card with no name.
- Every current note was read from `moonlight/corrections.json` and matches the wording above.
- Every "why" comes from the matching row of `AUDIT_N5.md`. The labels for the 23 were not opened again for this audit. The three labels of the new entries were opened on 3 Dec 2026. The Xenazine label was also opened that day, then the tetrabenazine line was left for a later ticket.
- Word counts were made by splitting on spaces. The reading level was judged by eye, not with a tool.
- C-126: the label says the medicine is for acquired hemophilia A. It does not say it is not for the form people are born with, so the proposal says only "a person is not born with".
- C-083: AUDIT_N5 marked this "unclear" because the label is for a wider, related condition. It names atherosclerosis only in the pregnancy section, the loosest fit to "another role" in this list.
