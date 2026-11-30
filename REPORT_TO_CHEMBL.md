# Draft email to ChEMBL (nothing has been sent)

**To:** chembl-help@ebi.ac.uk
**Subject:** Possible data errors in ChEMBL 37, with sources
**Attachment:** report_items.csv (102 rows)

---

Dear ChEMBL team,

Moonlight is a small learning and research tool that explores
connections between medicines, proteins and diseases using public
data, including ChEMBL through Open Targets. It gives no medical
advice.

While checking our pages we read an official label by hand for each
item below and compared it with ChEMBL 37.

We found 94 places where ChEMBL lists a medicine as approved
(phase 4) for a disease the label does not cover. In 73 of them,
ChEMBL's own reference is the same label we read. There the disease
appears only as something to rule out, or in dose advice. For
example, a fenofibrate label names hypothyroidism as a cause of
high lipids to look for and treat, and an oseltamivir label
mentions kidney failure only for dosing.

We also found 8 salt forms that are their own parent in
molecule_hierarchy, with no link to the medicine they belong to.

The attached CSV lists every item with the ChEMBL molecule id, the
medicine, the disease, what ChEMBL says, what we recorded, and the
label we used. We may have misread a label, and we would welcome
any correction.

Thank you for maintaining ChEMBL.

Kashish, Moonlight

---

## Notes for Kashish (not part of the email)

- **Counts in the email** are checked against `report_items.csv` by `scripts/study_3_44/make_email.py`: 94 approvals, 73 of them with the same label in ChEMBL's own reference (`same_label_as_chembl` = yes), 8 salts; 102 rows in all.
- **The two examples** are rows C-036 (fenofibrate, hypothyroidism) and C-087 (oseltamivir, chronic kidney disease), both `same_label_as_chembl` = yes. The script checks the rows exist; it does not read the labels, so what each label says about those diseases is your reading, not checked here.
- **Address.** chembl-help@ebi.ac.uk is ChEMBL's own address for queries and feedback. Found in `chembl_37/chembl_37_release_notes.txt` at line 192 ("If you require further information about ChEMBL, please contact us: chembl-help@ebi.ac.uk") and line 196 ("# For general queries/feedback please email: chembl-help@ebi.ac.uk"). Nothing was guessed.
- **Newest release.** ChEMBL's folder has releases up to chembl_37; `latest` is the same release (identical file list and checksums); it is the release downloaded for ticket 3.43, checked by SHA-256.
- **Taken out of the report on 30 Nov:** the 5 withdrawal rows (`fixtures/chembl_3_44/removed_by_decision.csv`) and 2 salts that ChEMBL links through `active_molregno` (in `not_kept.csv`).
- **Not sent, no longer wrong:** 42 corrections (15 list the medicine for that disease below approval, 27 have no indication for it). Held back for your reading: 6 (`held_for_review.csv`).
- **Sources.** Every `moonlight_source` is the link already in `corrections.json` or `salt_parents.json`; none was added. `chembl_own_reference` is ChEMBL's own reference for its row.
- **Word count of the body:** 196.
