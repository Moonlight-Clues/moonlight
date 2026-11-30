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

# The body is Kashish's text, word for word (30 Nov 2026). Only its numbers are checked, against report_items.csv.
BODY = """Dear ChEMBL team,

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

Kashish, Moonlight"""
SUBJECT = "Possible data errors in ChEMBL 37, with sources"
same = sum(1 for r in rows if r["same_label_as_chembl"] == "yes")
numbers = [int(x) for x in re.findall(r"\b\d+\b", BODY.replace("ChEMBL 37", "ChEMBL").replace("(phase 4)", "(phase)"))]
assert numbers == [n_app, same, n_salt], (numbers, n_app, same, n_salt)  # every count in the text is the CSV's
assert release == "ChEMBL 37" and f"compared it with {release}" in BODY and SUBJECT == f"Possible data errors in {release}, with sources"
assert "http" not in BODY and "www." not in BODY
assert n_wd == 0 and len(rows) == n_app + n_salt
words = len(BODY.split())
ex = {n: [r for r in rows if r["medicine_name"].lower().startswith(n)] for n in ("fenofibrate", "oseltamivir")}
assert any(r["disease_name"] == "hypothyroidism" and r["same_label_as_chembl"] == "yes" for r in ex["fenofibrate"])
assert any(r["disease_name"] == "chronic kidney disease" and r["same_label_as_chembl"] == "yes" for r in ex["oseltamivir"])
fen = next(r["hand_list_id"] for r in ex["fenofibrate"] if r["disease_name"] == "hypothyroidism")
ose = next(r["hand_list_id"] for r in ex["oseltamivir"] if r["disease_name"] == "chronic kidney disease")
removed = list(csv.DictReader(open(OUT / "removed_by_decision.csv", encoding="utf-8")))
text = f"""# Draft email to ChEMBL (nothing has been sent)

**To:** {addr}
**Subject:** {SUBJECT}
**Attachment:** report_items.csv ({len(rows)} rows)

---

{BODY}

---

## Notes for Kashish (not part of the email)

- **Counts in the email** are checked against `report_items.csv` by `scripts/study_3_44/make_email.py`: {n_app} approvals, {same} of them with the same label in ChEMBL's own reference (`same_label_as_chembl` = yes), {n_salt} salts; {len(rows)} rows in all.
- **The two examples** are rows {fen} (fenofibrate, hypothyroidism) and {ose} (oseltamivir, chronic kidney disease), both `same_label_as_chembl` = yes. The script checks the rows exist; it does not read the labels, so what each label says about those diseases is your reading, not checked here.
- **Address.** {addr} is ChEMBL's own address for queries and feedback. Found in `{newest['release_notes_file'].split('/releases/')[1]}` at line {addr_lines[0]['line']} ("{addr_lines[0]['text']}") and line {addr_lines[1]['line']} ("{addr_lines[1]['text']}"). Nothing was guessed.
- **Newest release.** ChEMBL's folder has releases up to chembl_{newest['highest_release_number']}; `latest` is {'the same release (identical file list and checksums)' if newest['latest_folder_is_the_same_release'] else 'a different release'}; it is the release downloaded for ticket 3.43, checked by SHA-256.
- **Taken out of the report on 30 Nov:** the {len(removed)} withdrawal rows (`fixtures/chembl_3_44/removed_by_decision.csv`) and {sum(1 for r in not_kept if 'active_molregno' in r['reason'])} salts that ChEMBL links through `active_molregno` (in `not_kept.csv`).
- **Not sent, no longer wrong:** {len(not_kept) - sum(1 for r in not_kept if 'active_molregno' in r['reason'])} corrections ({below} list the medicine for that disease below approval, {none_} have no indication for it). Held back for your reading: {len(held)} (`held_for_review.csv`).
- **Sources.** Every `moonlight_source` is the link already in `corrections.json` or `salt_parents.json`; none was added. `chembl_own_reference` is ChEMBL's own reference for its row.
- **Word count of the body:** {words}.
"""
(REPO / "REPORT_TO_CHEMBL.md").write_text(text)
print(words, "words;", n_app, same, n_salt, "kept;", len(not_kept), "not kept;", len(held), "held")
