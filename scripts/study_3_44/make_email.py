"""Writes REPORT_TO_CHEMBL.md (the draft email) from report_items.csv and the saved checks.

  python -I scripts/study_3_44/make_email.py
Every count comes from report_items.csv (items kept) or fixtures/chembl_3_44/ (items not kept). The body
is checked to be under 250 words and to hold no link. Nothing is sent.
"""
import collections, csv, json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import REPO, OUT

rows = list(csv.DictReader(open(REPO / "report_items.csv", encoding="utf-8")))
kinds = collections.Counter(r["kind"] for r in rows)
n_salt = kinds["salt without parent link"]
n_wd = kinds["withdrawn but no withdrawn flag or warning"]
n_app = kinds["approved (phase 4) for a disease the label does not cover"]
rel = {r["chembl_release"] for r in rows}
assert len(rel) == 1
release = rel.pop()
newest = json.loads((OUT / "newest_release.json").read_text())
summ = json.loads((OUT / "summary.json").read_text())
addr_lines = newest["address_lines"]
addr = re.search(r"[\w.-]+@[\w.-]+", addr_lines[0]["text"]).group(0)
assert all(addr in l["text"] for l in addr_lines)
not_kept = list(csv.DictReader(open(OUT / "not_kept.csv", encoding="utf-8")))
held = list(csv.DictReader(open(OUT / "held_for_review.csv", encoding="utf-8")))
below = sum(1 for r in not_kept if "below approval" in r["reason"])
none_ = sum(1 for r in not_kept if "no indication" in r["reason"])
fixed_other = len(not_kept) - below - none_

body = f"""Dear ChEMBL team,

Moonlight is a small learning and research tool that explores connections between medicines, proteins and diseases using public data, including ChEMBL through Open Targets. It gives no medical advice.

While checking our pages we read an official label or record by hand for each item below and compared it with {release}, the newest release. We found {n_app} places where ChEMBL lists a medicine as approved (phase 4) for a disease that the official label we read does not cover; {n_salt} salt forms that are their own parent in molecule_hierarchy, with no link to the medicine they belong to; and {n_wd} medicines with a withdrawal recorded in our sources but no withdrawn flag or warning in ChEMBL.

We know the withdrawn flag is defined for toxicity, so those {n_wd} may fall outside its meaning. We may also have misread a label, and we would welcome any correction.

The attached CSV (report_items.csv) lists every item with the ChEMBL molecule id, the medicine, the disease, what ChEMBL says, what we recorded, and the source we used.

Thank you for maintaining ChEMBL.

Kashish, Moonlight"""
words = len(body.split())
assert words < 250, words
assert "http" not in body and "www." not in body
text = f"""# Draft email to ChEMBL (nothing has been sent)

**To:** {addr}
**Subject:** Possible data errors in {release}, with sources
**Attachment:** report_items.csv ({len(rows)} rows)

---

{body}

---

## Notes for Kashish (not part of the email)

- **Address.** {addr} is ChEMBL's own address for queries and feedback. Found in `{newest['release_notes_file'].split('/releases/')[1]}` at line {addr_lines[0]['line']} ("{addr_lines[0]['text']}") and line {addr_lines[1]['line']} ("{addr_lines[1]['text']}"). Nothing was guessed.
- **Newest release.** ChEMBL's download folder has releases up to chembl_{newest['highest_release_number']}; its `latest` folder is {'the same release (identical file list and checksums)' if newest['latest_folder_is_the_same_release'] else 'a different release'}. {'It is the release already downloaded for ticket 3.43, checked by SHA-256, so no new download was needed.' if newest['newest_is_the_release_3_43_downloaded'] else ''}
- **Counts in the email** come from `report_items.csv`: {n_app} + {n_salt} + {n_wd} = {len(rows)} items.
- **Not sent.** {len(not_kept)} entries are no longer wrong in {release}: {below} list the medicine for that disease below approval, {none_} have no indication for that disease{'' if not fixed_other else f', {fixed_other} other'}. This cannot tell "fixed" from "never ChEMBL's" without an older release. They are in `fixtures/chembl_3_44/not_kept.csv`.
- **Held back for your reading.** {len(held)} entries are not in the CSV because ChEMBL's disease heading is not the disease named on the card (for example Lambert-Eaton for myasthenia gravis, which may simply be correct in ChEMBL). They are in `fixtures/chembl_3_44/held_for_review.csv`; add any you agree with.
- **The {n_wd} withdrawal items may not be errors.** ChEMBL defines its withdrawn flag as: "{summ['withdrawn_flag_definition']}" Our entries record withdrawals for other reasons, so the email says so. Remove those rows and that sentence if you prefer.
- **Sources.** Every `moonlight_source` is the link already in `corrections.json`, `salt_parents.json` or `withdrawals.json`; none was added. The `chembl_own_reference` column is ChEMBL's own reference for its row.
- **Word count of the body:** {words}.
"""
(REPO / "REPORT_TO_CHEMBL.md").write_text(text)
print(words, "words;", n_app, n_salt, n_wd, "kept;", len(not_kept), "not kept;", len(held), "held")
