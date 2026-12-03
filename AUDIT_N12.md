# AUDIT_N12: Part C label re-read (report only)

This file is the Part C report. Parts A and B will follow in a second PR.

Run on the box, 3 Dec 2026, from main at ac767a9. Nothing in moonlight/, web/ or tests changed. For learning and research exploration, not medical advice.

Note: the pinned trials file (`trials/2026-12-03/trials.sqlite`, sha256 a5c4871f..., read from the bucket's public address without credentials and checked against `moonlight/trials_pin.json`) does not store conditions. The stored study records hold only title, status, phase, dates, and interventions. The conditions were read from the register at build time and used to make the links, then thrown away (`scripts/build_trials.py`, ticket 3.61), so they cannot be had without a register call.

### Two things found while testing
- **`temperature` is refused by both models** ("`temperature` is deprecated for this model"). The brief says temperature 0; it can't be set. Prompts must run without it.
- Both models can return a "thinking" block before the text; the answer is the text block, and max_tokens must leave room (I used 1500 in Part C; one 150-token test answer was cut off).

## Part C: label re-read (claude-opus-5-5, batch)

corrections.json has 157 entries: 155 DailyMed, 1 accessdata.fda.gov, 1 EMA. Of the 155 DailyMed entries (116 distinct labels), the Indications section was fetched by script (DailyMed SPL XML, one request per label, 1.5 s apart):
- 109 entries (87 labels) got an Indications section and were asked.
- **46 entries could not be asked**: their DailyMed set ids return 404 from the DailyMed web service (29 labels, likely retired or replaced). IDs: C-036, C-039, C-040, C-042, C-043, C-067, C-073, C-075, C-076, C-077, C-078, C-079, C-080, C-081, C-082, C-084, C-089, C-091, C-092, C-095, C-099, C-105, C-106, C-113, C-114, C-115, C-116, C-125, C-128, C-129, C-130, C-131, C-132, C-134, C-139, C-196, C-198, C-297, C-298, C-299, C-300, C-301, C-302, C-303, C-304, C-305.

Question asked (system prompt below, user turn = the Indications text then): "Does this label's indication cover <disease name>? Answer yes / no / unsure, with a quote under 15 words."

Result over the 109: **no 105, yes 2, unsure 2** (one answer was "no" but its quote was cut off; counted as no).

| Entry | Medicine (as in names.json) | Disease | Answer | Quote from the label |
|---|---|---|---|---|
| C-126 | SUSOCTOCOG ALFA | hemophilia A | **yes** | "control of bleeding episodes in adults with acquired hemophilia A" |
| C-133 | TYROSINE | type 2 diabetes mellitus | **yes** | "improve glycemic control in adults and children with type 2 diabetes mellitus" |
| C-083 | BEMPEDOIC ACID | atherosclerosis | unsure | "To reduce the risk of major adverse cardiovascular events" |
| C-127 | NITRIC OXIDE | pulmonary arterial hypertension | unsure | "hypoxic respiratory failure associated with clinical or echocardiographic evidence of pulmonary hypertension" |

C-133: combination product; tyrosine is the other ingredient; no change. AUDIT_N5 already found this.

## For the clinician

- C-126: the label is OBIZUR, for **acquired** hemophilia A; the page is plain hemophilia A. Whether acquired hemophilia A counts under it is the question.
- C-127: nitric oxide's label is for newborn respiratory failure with pulmonary hypertension, not adult pulmonary arterial hypertension.
- C-083: the label is NEXLIZET (bempedoic acid + ezetimibe); its first indication is lowering LDL-C; the heart-risk line is a second indication. Atherosclerosis is not named.

Full table of all 109: `docs/audit_n12/part_c_label_reread.csv`; raw model output: `docs/audit_n12/part_c_batch_results.jsonl`.

System prompt used in Part C:
```
You check a medicine label against a disease. You are given the Indications and Usage section of a medicine label and a disease name. Answer with JSON only and no other text, exactly: {"answer": "yes" | "no" | "unsure", "quote": "<a quote of fewer than 15 words copied from the label, or empty if none>"}
```
(Indications text cut at 15,000 characters.)

## Models, batches, cost
| Batch | Model | Items | Status |
|---|---|---|---|
| msgbatch_01F324FN8Qy7RpJrH98C6brU | claude-sonnet-5-5 | 5 (prompt test for A/B) | succeeded |
| msgbatch_01WRHWFNVFidAVUJUg6QSsVL | claude-opus-5-5 | 5 (Part C test) | succeeded |
| msgbatch_01XqHE9WMDKsA96P7x6X6Dph | claude-opus-5-5 | 109 (Part C) | succeeded, 109/109 |

Tokens: Sonnet test 379 input + 2,454 cache-write + 9,816 cache-read + 362 output. Opus Part C: 72,108 + 2,151 input, 10,467 + 184 output. Batch prices (half of $2/$10 for Sonnet 5.5, half of $4/$20 for Opus 5.5, from Anthropic's pricing page): about **$0.26 in total**.
