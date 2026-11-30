# Draft email to ChEMBL (nothing has been sent)

**To:** chembl-help@ebi.ac.uk
**Subject:** Possible data errors in ChEMBL 37, with sources
**Attachment:** report_items.csv (109 rows)

---

Dear ChEMBL team,

Moonlight is a small learning and research tool that explores connections between medicines, proteins and diseases using public data, including ChEMBL through Open Targets. It gives no medical advice.

While checking our pages we read an official label or record by hand for each item below and compared it with ChEMBL 37, the newest release. We found 94 places where ChEMBL lists a medicine as approved (phase 4) for a disease that the official label we read does not cover; 10 salt forms that are their own parent in molecule_hierarchy, with no link to the medicine they belong to; and 5 medicines with a withdrawal recorded in our sources but no withdrawn flag or warning in ChEMBL.

We know the withdrawn flag is defined for toxicity, so those 5 may fall outside its meaning. We may also have misread a label, and we would welcome any correction.

The attached CSV (report_items.csv) lists every item with the ChEMBL molecule id, the medicine, the disease, what ChEMBL says, what we recorded, and the source we used.

Thank you for maintaining ChEMBL.

Kashish, Moonlight

---

## Notes for Kashish (not part of the email)

- **Address.** chembl-help@ebi.ac.uk is ChEMBL's own address for queries and feedback. Found in `chembl_37/chembl_37_release_notes.txt` at line 192 ("If you require further information about ChEMBL, please contact us: chembl-help@ebi.ac.uk") and line 196 ("# For general queries/feedback please email: chembl-help@ebi.ac.uk"). Nothing was guessed.
- **Newest release.** ChEMBL's download folder has releases up to chembl_37; its `latest` folder is the same release (identical file list and checksums). It is the release already downloaded for ticket 3.43, checked by SHA-256, so no new download was needed.
- **Counts in the email** come from `report_items.csv`: 94 + 10 + 5 = 109 items.
- **Not sent.** 42 entries are no longer wrong in ChEMBL 37: 15 list the medicine for that disease below approval, 27 have no indication for that disease. This cannot tell "fixed" from "never ChEMBL's" without an older release. They are in `fixtures/chembl_3_44/not_kept.csv`.
- **Held back for your reading.** 6 entries are not in the CSV because ChEMBL's disease heading is not the disease named on the card (for example Lambert-Eaton for myasthenia gravis, which may simply be correct in ChEMBL). They are in `fixtures/chembl_3_44/held_for_review.csv`; add any you agree with.
- **The 5 withdrawal items may not be errors.** ChEMBL defines its withdrawn flag as: "Indicates an approved drug has been withdrawn for toxicity reasons for all indications, for all populations at all doses in at least one country (not necessarily in the US). (1 = yes, 0 = default value)" Our entries record withdrawals for other reasons, so the email says so. Remove those rows and that sentence if you prefer.
- **Sources.** Every `moonlight_source` is the link already in `corrections.json`, `salt_parents.json` or `withdrawals.json`; none was added. The `chembl_own_reference` column is ChEMBL's own reference for its row.
- **Word count of the body:** 184.
