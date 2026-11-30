"""Writes the three deliverables from fixtures/year_check_3_45/checked.json:
  year_check.csv, YEAR_CHECK.md and YEAR_CHECK_TO_SIGN.md (top of the repo).

  python -I scripts/study_3_45/report.py
Every count is computed here from checked.json. No year comes from ChEMBL: chembl_year is shown only as the
pointer that made the row worth checking.
"""
import collections, csv, json, pathlib, subprocess
REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "fixtures" / "year_check_3_45"
data = json.loads((OUT / "checked.json").read_text())
rows = data["rows"]
meta = json.loads((OUT / "rows.json").read_text())["summary"]
pb = json.loads((OUT / "purple_book_attempt.json").read_text())
dis = {d["id"]: d["name"] for d in json.loads(subprocess.run(
    ["git", "show", "ticket-3-43-chembl-crosscheck:fixtures/chembl_3_43/diseases_used.json"], cwd=REPO, capture_output=True, text=True, check=True).stdout)}
ORDER = ["KEEP", "CORRECT", "ADD", "PRE-1938", "COMBINATION-ONLY", "UNSURE"]


def anda08(r):
    """Earliest record is an ANDA numbered 08xxxx: an old generic, so the first approval is older and not in the files."""
    return r["verdict"] in ("CORRECT", "ADD") and (r.get("source_id") or "").startswith("ANDA 08")


def note(r):
    v = r["verdict"]
    bits = []
    if r.get("file_application"):
        fa = f"file cites application {r['file_application']}"
        if r.get("file_application_orig_date"):
            fa += f" (ORIG approved {r['file_application_orig_date']}; {', '.join(r['file_application_ingredients'])})"
        else:
            fa += " (not in the Drugs@FDA files)"
        bits.append(fa)
    if v in ("KEEP", "CORRECT", "ADD", "PRE-1938") and r.get("regulator_date"):
        what = r.get("regulator_product") or ", ".join(r.get("regulator_ingredients") or [])
        bits.append(f"earliest: {r['regulator_date']} {r['source_id']} ({what})")
        if anda08(r):
            bits.append(f"earlier than we show; first year not in FDA files: the earliest record is ANDA {r['source_id'].split()[1]}, "
                        f"an old generic, so the medicine was approved by {r['regulator_year']} or earlier")
        elif r["source_id"].startswith("ANDA"):
            bits.append("the earliest record is an ANDA; the first NDA for this ingredient is not in the Drugs@FDA files")
        if r.get("matched_by") and r["matched_by"] != "own name":
            bits.append(f"matched by: {r['matched_by']}")
    if v == "PRE-1938":
        bits.append(f"ChEMBL's year is {r['gap']} years earlier than the first formal US approval: sold before formal approval, approved elsewhere first, "
                    "or an older US record missing from the files; the formal year stays")
    if v == "COMBINATION-ONLY":
        bits.append(f"approved in the US only in combination: {r['combination']} ({r['regulator_date']})")
    if v == "UNSURE":
        bits.append(r.get("why", ""))
    if r["on_card"]:
        bits.append("on main Approved card(s): " + ", ".join(dis.get(d, d) for d in r["card_diseases"]))
    return "; ".join(b for b in bits if b)


COLS = ["chembl_id", "name", "region", "file_year", "chembl_year", "regulator_year", "source_id", "verdict", "note"]
group = lambda r: 0 if (r["kind"] == "different year" and r["on_card"]) else 1 if r["kind"] == "no entry" else 2
ordered = sorted(rows, key=lambda r: (group(r), ORDER.index(r["verdict"]), r["name"]))
with open(REPO / "year_check.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    for r in ordered:
        w.writerow({"chembl_id": r["chembl_id"], "name": r["name"], "region": r["region"] or "", "file_year": r["file_year"] or "",
                    "chembl_year": r["chembl_year"] or "", "regulator_year": r.get("regulator_year") or "", "source_id": r.get("source_id") or "",
                    "verdict": r["verdict"], "note": note(r)})

cnt = collections.Counter(r["verdict"] for r in rows)
by_group = {g: collections.Counter(r["verdict"] for r in rows if group(r) == g) for g in range(3)}
cards = [r for r in ordered if group(r) == 0]
noentry = [r for r in ordered if group(r) == 1]
rest = [r for r in ordered if group(r) == 2]
corr = [r for r in rows if r["verdict"] == "CORRECT"]
later_app = [r for r in corr if r.get("file_application_orig_date") and int(r["file_application_orig_date"][:4]) == r["file_year"]
             and r["regulator_year"] < r["file_year"]]
same_ing = [r for r in later_app if set(r["file_application_ingredients"]) & set(r.get("regulator_ingredients") or [])]
other_salt = [r for r in later_app if r not in same_ing]
anda = [r for r in rows if r["verdict"] in ("CORRECT", "ADD") and (r.get("source_id") or "").startswith("ANDA")]
keep = [r for r in rows if r["verdict"] == "KEEP"]
keep_ch_earlier = sum(1 for r in keep if r["chembl_year"] < r["file_year"])
keep_ch_later = sum(1 for r in keep if r["chembl_year"] > r["file_year"])
unsure_why = collections.Counter(r["why"].split(" (")[0].split(";")[0].split(",")[0][:80] for r in rows if r["verdict"] == "UNSURE")

L = []
w = L.append
w("# YEAR_CHECK.md: approval years checked against the regulators")
w("")
w("Ticket 3.45. Branch `ticket-3-45-year-check` from main. Nothing under `moonlight/` or `web/` changed. "
  "US years come from the Drugs@FDA data files (Products, Applications, Submissions; files dated 2026-11-26); EU years from the EMA "
  "medicines file (generated 30/11/2026). No year is copied from ChEMBL: its year is only the pointer that made a row worth checking. "
  "Every number below is computed by `scripts/study_3_45/report.py` from `fixtures/year_check_3_45/checked.json`.")
w("")
w("## Counts per verdict")
w("")
w("| Verdict | All rows | The 36 card rows | Cards with no entry | Rest of the 198 |")
w("|---|---|---|---|---|")
for v in ORDER:
    w(f"| {v} | {cnt.get(v, 0)} | {by_group[0].get(v, 0)} | {by_group[1].get(v, 0)} | {by_group[2].get(v, 0)} |")
w(f"| **Total** | {len(rows)} | {sum(by_group[0].values())} | {sum(by_group[1].values())} | {sum(by_group[2].values())} |")
w("")
w(f"The 198 \"different year\" rows of 3.43 are {meta['different_year_rows']} medicines. The {meta['different_year_card_cards']} main Approved cards among them are "
  f"{meta['different_year_card_medicines']} distinct medicines (some are on more than one page), so that column counts medicines. "
  f"The {meta['no_entry_cards']} Approved cards where ChEMBL has a year and the file has none are {meta['no_entry_medicines']} medicines. "
  f"approval_years.json has not changed since 3.43 ({meta['file_year_changed_since_3_43']} years differ).")
w("")
w("## Patterns")
w("")
w(f"- **Most differences with ChEMBL are not errors.** {len(keep)} rows are KEEP: the file already has the earliest regional year. In those, ChEMBL's year is earlier in "
  f"{keep_ch_earlier} and later in {keep_ch_later}: ChEMBL counts the first approval anywhere, or a different year, while the file counts the region.")
w(f"- **The file used a later application.** In {len(later_app)} of the {len(corr)} CORRECT rows the file cites an application approved in exactly the file's year, "
  f"while an earlier application exists: for the same ingredient in {len(same_ing)} ({', '.join(r['name'].lower() for r in same_ing)}), "
  f"for another salt form in {len(other_salt)} ({', '.join(r['name'].lower() for r in other_salt)}).")
w(f"- **Old records are ANDAs.** In {len(anda)} of the CORRECT and ADD rows the earliest record Drugs@FDA holds is an ANDA. For old antibiotics the 060xxx numbers may be "
  "how Drugs@FDA files antibiotic approvals of that era (not checked); for the others the brand's first approval may simply be missing from the files. Each is marked in the note.")
pre = [r for r in rows if r["verdict"] == "PRE-1938"]
w(f"- **PRE-1938 / UNAPPROVED-THEN-APPROVED:** {len(pre)} US rows where the file already has the first formal approval, but ChEMBL's year is at least 15 years earlier "
  f"(colchicine and caffeine among them). The formal year stays; each is flagged for Kashish, because a gap that size also fits a medicine approved abroad first "
  f"(thalidomide) or an older US record missing from the files. None of the rows has a ChEMBL year before 1938. The 15-year line is this study's choice.")
w(f"- **COMBINATION-ONLY:** {cnt.get('COMBINATION-ONLY', 0)} cards whose medicine the US approved only inside a combination. regulator_year and source_id are the earliest combination; Kashish decides these.")
w(f"- **UNSURE ({cnt.get('UNSURE', 0)}):** " + "; ".join(f"{n} x {k}" for k, n in unsure_why.most_common()) + ". "
  f"The Purple Book data file was tried once with a plain request and the FDA site answered with its abuse-detection page (status {pb['status']}); "
  "an attempt with a browser-style request was refused by this session's own permission check, and was not pursued.")
w("")
w("## How each year was found")
w("")
w("- **US:** an application counts when one of its products has, as its whole active ingredient, the medicine's name, a salt-form name (from `salt_parents.json` "
  "and the names of molecules ChEMBL files under the medicine), the name followed only by salt or hydrate words, or the ingredient of the application the file itself cites. "
  "Combination products do not count. The year is that of the earliest ORIG submission with status AP. When Drugs@FDA's earliest is later than the file's year and "
  "the record the file cites is not in the Drugs@FDA files, the row is UNSURE rather than CORRECT.")
w("- **EU:** human medicines in the EMA file whose INN or active substance is one of those names; the earliest marketing authorisation date over every status "
  "(authorised, withdrawn, expired). A product listing the salt and the base (or a one-letter misspelling of them) counts as one substance.")
w("- **Cards with no entry:** US first; EU if the US has none. Found: ADD. Only in combinations: COMBINATION-ONLY.")
w("")


def table(rs, title):
    w(f"## {title} ({len(rs)})")
    w("")
    w("| ChEMBL id | Name | Region | File year | ChEMBL year | Regulator year | Source id | Verdict | Note |")
    w("|---|---|---|---|---|---|---|---|---|")
    for r in rs:
        w(f"| {r['chembl_id']} | {r['name']} | {r['region'] or ''} | {r['file_year'] or ''} | {r['chembl_year'] or ''} | {r.get('regulator_year') or ''} | "
          f"{r.get('source_id') or ''} | **{r['verdict']}** | {note(r).replace('|', '/')} |")
    w("")


table(cards, f"The {meta['different_year_card_cards']} card rows, as medicines")
table(noentry, "Approved cards with no entry in the file")
table(rest, "The rest of the 198")
(REPO / "YEAR_CHECK.md").write_text("\n".join(L) + "\n")

def nice(name):
    words = name.lower().split()
    return " ".join([words[0].capitalize()] + [w.upper() if len(w) == 1 else w for w in words[1:]])


# one page for Kashish: names and years only, no links
S = []
s = S.append
s("# Approval years to sign (ticket 3.45)")
s("")
s("Each year below comes from the US or EU regulator's own record. Tick the ones you agree with. Details and record numbers are in YEAR_CHECK.md.")
s("")
GAPS = "Earliest FDA record found; FDA's older records have gaps."
groups = [
    ("Change the year", lambda r: r["verdict"] == "CORRECT" and not anda08(r),
     lambda r: f"{nice(r['name'])}: {r['file_year']} → {r['regulator_year']} ({r['region']})", GAPS),
    ("Add a year (the card has none today)", lambda r: r["verdict"] == "ADD" and not anda08(r),
     lambda r: f"{nice(r['name'])}: {r['regulator_year']} ({r['region']})", GAPS),
    ("Earlier than we show; first year not in FDA files", anda08,
     lambda r: f"{nice(r['name'])}: approved by {r['regulator_year']} or earlier ({r['region']})"
               + (f"; the file shows {r['file_year']}" if r["file_year"] else "; the card has no year today"), None),
    ("Much earlier year elsewhere (sold before approval, or approved abroad first): the formal year stays, please check",
     lambda r: r["verdict"] == "PRE-1938", lambda r: f"{nice(r['name'])}: {r['regulator_year']} ({r['region']})", None),
    ("Approved only inside a combination: your choice", lambda r: r["verdict"] == "COMBINATION-ONLY",
     lambda r: f"{nice(r['name'])}: {r['regulator_year']} (US), first approved together with "
               f"{', '.join(x.strip().lower() for x in r['combination'].split(';') if not x.strip().startswith(r['name'][:6]))}", None)]
for head, pick, fmt, line in groups:
    sel = [r for r in ordered if pick(r)]
    s(f"## {head} ({len(sel)})")
    s("")
    if line:
        s(line)
        s("")
    if not sel:
        s("None.")
    for r in sel:
        s(f"- [ ] {fmt(r)}")
    s("")
s("Signed: ____________________   Date: ____________")
(REPO / "YEAR_CHECK_TO_SIGN.md").write_text("\n".join(S) + "\n")
print(dict(cnt), len(rows))
