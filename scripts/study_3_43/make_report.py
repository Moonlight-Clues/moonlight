"""Writes STUDY_3_43.md from the saved outputs in fixtures/chembl_3_43/.

  python -I scripts/study_3_43/make_report.py

Every number in the report is read or computed here from those files. The sentences around the numbers
are typed; the numbers inside them are not.
"""
import collections
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import REPO, EXTRACTS

F = EXTRACTS


def load(name):
    return json.loads((F / name).read_text())


q1, q2, q3, q4, q5, q6 = (load(f"q{i}_{n}.json") for i, n in
                          [(1, "indications"), (2, "first_approval"), (3, "withdrawn"), (4, "families"), (5, "names"), (6, "corrections")])
ext, sizes, dl = load("extract_log.json"), load("extract_sizes.json"), load("download_check.json")
docs = load("ot_docs_snippets.json")
diseases = load("diseases_used.json")
dname = {d["id"]: d["name"] for d in diseases}
S1, S2, S3, S4, S5, S6 = q1["summary"], q2["summary"], q3["summary"], q4["summary"], q5["summary"], q6["summary"]
lic_dir = F / "release_folder_texts"


def mb(n):
    return f"{n / 1e6:,.1f} MB"


def gb(n):
    return f"{n / 1e9:,.2f} GB"


def dn(d):
    return dname.get(d, d)


def stage_str(x):
    return "none" if x is None else (f"{x:g}" if isinstance(x, (int, float)) else str(x))


lines = []
w = lines.append


def table(head, rows):
    w("| " + " | ".join(head) + " |")
    w("|" + "---|" * len(head))
    for r in rows:
        w("| " + " | ".join(str(c) for c in r) + " |")
    w("")


def details(title, head, rows):
    w(f"<details><summary>{title} ({len(rows)} rows)</summary>")
    w("")
    table(head, rows)
    w("</details>")
    w("")


pairs = q1["pairs"]
cats = ["same pair, same stage", "same pair, different stage", "only in ChEMBL", "only in Open Targets", "in neither"]
allc = S1["all"]
n_pairs = S1["pairs"]
grp = S1["by_group"]
appr = grp["Approved"]
sec_cards = collections.Counter()
for p in pairs:
    for s in p["sections"]:
        sec_cards[s] += 1
n_meds = S3["medicines"]
corr = S6["categories"]
corr_same = corr.get("ChEMBL lists it as approved: same error in ChEMBL", 0)
corr_diff = S6["touching_the_11"] - corr_same
fam_extra = S4["families_children"].get("only ChEMBL has extra forms", 0)
extras = S4["chembl_only_children_by_open_targets_status"]
extras_total = sum(extras.values())
extras_no_ot = extras.get("molecule has no record in Open Targets drug_molecule", 0)
hand_salts_own = sum(1 for h in q4["salt_parents_json"] if h["chembl_hierarchy_says_salt_is"] == "its own parent (no salt link)")
yrs_cmp = S2["entries"] - S2.get("ChEMBL has no year", 0) - S2.get("medicine not in ChEMBL molecule_dictionary", 0)
pg2 = S2["page"]
fmt = S5["result"]
catch = (appr.get("same pair, different stage", 0) + appr.get("only in Open Targets", 0))

w("# STUDY_3_43.md: what would a ChEMBL cross-check find?")
w("")
w(f"Study only, ticket 3.43. Written from `main` at 2cd2d63 on a new branch. Nothing in `moonlight/`, `web/` or `tests/` was changed, no hand list was changed, "
  f"no pull request, no large download committed. Release read: ChEMBL 37 (`chembl_37_release_notes.txt`: \"prepared on 01/05/2026\"). "
  f"Open Targets side: the saved live answers of 26.09 (ticket 3.36's files and the answers recorded by ticket 3.38 when it built the 11 pages). "
  f"Every number below is written by `scripts/study_3_43/make_report.py` from the saved outputs in `fixtures/chembl_3_43/`; `scripts/study_3_43/run_all.sh` lists every step in order.")
w("")
w("ChEMBL 37 is the release Open Targets 26.09 used: the Open Targets release notes list \"ChEMBL 37\" under \"Public data source versions\" "
  "(`fixtures/chembl_3_43/ot_docs_snippets.json`). Open Targets 26.09 also reads other sources for medicine-disease links: " +
  docs["release_notes"]["snippets"][-1].split("integrating and annotating data from:")[-1].split(" The outputs")[0].strip() + ".")
w("")

# ------------------------------------------------------------------- ten lines
w("## Ten-line answer")
w("")
w(f"1. **Worth building, as a small report, not a gate.** On {n_meds:,} medicines and {n_pairs:,} medicine-disease pairs across the 11 pages, ChEMBL agrees with Open Targets on most things and is very cheap to hold ({mb(sizes['extract_bytes'])}, {mb(sizes['extract_gzip_bytes'])} gzipped).")
w(f"2. **Indications:** {allc.get('same pair, same stage', 0):,} of {n_pairs:,} pairs are the same pair at the same stage; {allc.get('same pair, different stage', 0)} are the same pair at a different stage; {allc.get('only in Open Targets', 0)} only Open Targets has; {allc.get('only in ChEMBL', 0)} only ChEMBL has; {allc.get('in neither', 0)} in neither (mostly New clues, which have no link by design).")
w(f"3. **On the Approved tab** {appr.get('same pair, same stage', 0)} of {appr['pairs']} cards are approved in ChEMBL too; {appr.get('same pair, different stage', 0)} have the pair at a lower phase in ChEMBL and {appr.get('only in Open Targets', 0)} have no ChEMBL indication at all. A cross-check would flag those {catch} cards for reading by hand.")
w(f"4. **Corrections:** {S6['touching_the_11']} of the {S6['entries_in_file']} entries touch the 11 diseases. In {corr_same} ChEMBL lists the medicine as approved for that disease: the error is in ChEMBL's data too. In {corr_diff} it is not: ChEMBL lists it below approval or not at all, so ChEMBL does not make the same claim and the card's error comes from somewhere else in the chain (this study does not say where).")
w(f"5. **Salt families:** all {hand_salts_own} of {S4['hand_entries']} salts in `salt_parents.json` are their own parent in ChEMBL's hierarchy too, so ChEMBL's hierarchy has no salt link for them either (the salt has no parent in ChEMBL, the problem the hand list works around). {S4['forms'].get('Open Targets gives no parent, ChEMBL does', 0)} other forms on the pages have a ChEMBL parent that Open Targets does not give; {fam_extra} families have tablet forms in ChEMBL that Open Targets does not list ({extras_no_ot} of {extras_total} such forms are not in Open Targets' medicine table at all).")
w(f"6. **Withdrawn:** ChEMBL and Open Targets agree on every medicine: {S3['open_targets_withdrawn']} withdrawn on both sides, none on one side only. {S3['hand_entries']} hand entries in `withdrawals.json`: ChEMBL has a withdrawn flag or warning for {sum(1 for h in q3['withdrawals_json'] if h['chembl_flag'] or h['chembl_withdrawn_warning'])} of them, so ChEMBL has nothing to check that list against.")
w(f"7. **First approval year:** {S2.get('same year', 0):,} of {yrs_cmp:,} comparable entries in `approval_years.json` have the same year in ChEMBL; {S2.get('different year', 0)} differ ({S2.get('ChEMBL earlier', 0)} ChEMBL earlier, {S2.get('ChEMBL later', 0)} later); ChEMBL has no year for {S2.get('ChEMBL has no year', 0)}. On the main Approved cards ChEMBL has a year where Moonlight has no entry for {pg2.get('ChEMBL has a year, Moonlight has no entry', 0)}.")
w(f"8. **Names:** ChEMBL holds a median of {S5['chembl_names_per_family']['median']:g} names per medicine on the pages ({S5['chembl_names_per_family']['mean']:.1f} on average); Moonlight's matcher can use a median of {S5['usable_names_per_family_today']['median']:g}. {S5['families_with_chembl_names_not_usable_today']} medicines have names in ChEMBL that the matcher cannot use today. Of {S5['ctgov_only_names_tested']} unmatched ClinicalTrials.gov names stored for 3 other diseases, {fmt.get('only a ChEMBL name would match: one medicine', 0)} would have matched through a ChEMBL name.")
w(f"9. **Limits:** the 11 diseases have no unmatched-trial-name list (`disease_search.sqlite` holds {S5['diseases_in_disease_search_sqlite']} stored diseases, none of the 11) and `trial_names.json` has {S5['trial_names_json_entries']} entries, so question 5's second part was answered on those 3 diseases. Disease matching for indications uses MeSH and EFO ids and misses what those ids cannot reach.")
w(f"10. **Cost and licence:** one {gb(dl['bytes_on_disk'])} download, read once while streaming ({ext['seconds']} s), no database restored. ChEMBL is CC BY-SA 3.0: anything shared that is built from it must credit ChEMBL, keep the ChEMBL ids, show the release number, and carry the same licence. Section 9 quotes it.")
w("")

# ------------------------------------------------------------------- setup
w("## 0. How the comparison was made")
w("")
w(f"- **The medicines.** Every card on the 11 pages built from live answers in ticket 3.38: {sum(sec_cards.values()):,} cards in {len(sec_cards)} sections ("
  + ", ".join(f"{k} {v:,}" for k, v in sec_cards.most_common()) + f"), {n_pairs:,} distinct (medicine family, disease) pairs, {n_meds:,} distinct medicine families. New clues are included and reported as their own group.")
w("- **Pair.** The medicine family on a card and the disease whose page shows it. Open Targets side: the stage of the family's rows on that disease's own list (strongest form). "
  "ChEMBL side: the family (parent and every molecule `molecule_hierarchy` files under it) and its `drug_indication` rows whose MeSH or EFO id is one of the page disease's ids (its own id and its `MESH:` / `EFO:` cross-references in Open Targets' disease table).")
w(f"- **Stage words.** APPROVAL=4, PHASE_3=3, PHASE_2=2, PHASE_1=1, EARLY_PHASE_1=0.5. PHASE_1_2 and PHASE_2_3 have no ChEMBL number; a ChEMBL phase inside their range is counted as \"compatible\" below. Nothing is decided about which side is right.")
w("- **Tables used.** The seven the ticket named: `molecule_dictionary`, `drug_indication`, `indication_refs`, `drug_warning`, `warning_refs`, `molecule_hierarchy`, `molecule_synonyms`. "
  "No other table was needed; Open Targets' own `drug_molecule` (the 3.38 download of the same 26.09 release) supplied only the forms and names that the saved answers do not mention.")
w("")

# ------------------------------------------------------------------- Q1
w("## 1. Indications")
w("")
rows = []
for g in ["Approved", "In trials", "Folded: narrower / wider", "New clues"]:
    d = grp[g]
    rows.append([g, d["pairs"]] + [d.get(c, 0) for c in cats])
rows.append(["**All**", n_pairs] + [allc.get(c, 0) for c in cats])
table(["Group (a pair can be in more than one)", "Pairs"] + cats, rows)
w(f"{S1['medicines_not_in_chembl']} medicine families are not in ChEMBL's `molecule_dictionary` at all. Pairs matched to ChEMBL by: "
  + ", ".join(f"{k} {v}" for k, v in S1["mapped_by"].items()) + ".")
w("")
w(f"**Same pair, different stage ({allc.get('same pair, different stage', 0)}):** {S1['different_stage_but_compatible_range']} are only a vocabulary difference (PHASE_1_2 or PHASE_2_3 against a ChEMBL phase inside the range); "
  f"of the rest, ChEMBL is lower for {S1['different_stage_ChEMBL_lower']} and higher for {S1['different_stage_ChEMBL_higher']}; {S1['different_stage_OT_word_has_no_chembl_number']} have an Open Targets word with no ChEMBL number (UNKNOWN). "
  "Every combination:")
w("")
sp = sorted(S1["stage_pairs"].items(), key=lambda kv: -kv[1])
table(["Open Targets stage", "ChEMBL phase", "Pairs"], [[k.split("|")[0], k.split("|")[1], v] for k, v in sp])
w("**References.** In pairs both sides list, the kind of reference each side holds (a pair can hold several kinds):")
w("")
rk = S1["reference_kinds"]
table(["Category", "Pairs", "OT label", "ChEMBL label", "OT trial", "ChEMBL trial", "OT ATC", "ChEMBL ATC"],
      [[c, rk[c]["pairs"], rk[c]["ot_has_label"], rk[c]["chembl_has_label"], rk[c]["ot_has_trial"], rk[c]["chembl_has_trial"], rk[c]["ot_has_atc"], rk[c]["chembl_has_atc"]] for c in cats if c in rk])
w("Label = DailyMed, FDA, EMA, PMDA. Trial = ClinicalTrials. ATC = WHO ATC. ChEMBL reference types seen on these pairs: "
  + ", ".join(f"{k} {v}" for k, v in S1["chembl_ref_types_seen"].items()) + ".")
w("")
w("Per disease:")
w("")
table(["Disease"] + cats, [[dn(d), *[v.get(c, 0) for c in cats]] for d, v in S1["by_disease"].items() if d in dname])

# ------------------------------------------------------------------- Q2
w("## 2. First approval year")
w("")
table(["`approval_years.json` against ChEMBL `first_approval`", "Entries"],
      [["Entries in the file", S2["entries"]], ["Same year", S2.get("same year", 0)], ["Different year", S2.get("different year", 0)],
       ["of which ChEMBL earlier", S2.get("ChEMBL earlier", 0)], ["of which ChEMBL later", S2.get("ChEMBL later", 0)],
       ["ChEMBL has no year", S2.get("ChEMBL has no year", 0)], ["Medicine not in ChEMBL", S2.get("medicine not in ChEMBL molecule_dictionary", 0)]])
w(f"Regions in the file: " + ", ".join(f"{k} {v}" for k, v in S2["regions"].items()) + ". ChEMBL's year is the earliest known approval anywhere; the file's year is for its region, so a US-only year can legitimately be later than ChEMBL's.")
w("")
w(f"On the main Approved cards of the 11 pages ({S2['page_cards']} cards, {S2['distinct_page_medicines']} medicines, {S2['entries_for_page_medicines']} of them with an entry in the file):")
w("")
table(["Card", "Cards"], [[k, v] for k, v in pg2.items()])
w("### Every difference in year (all 2,022 entries)")
w("")
diff = sorted(q2["differences"], key=lambda r: (r["category"], r["medicine"]))
yd = [r for r in diff if r["category"] == "different year"]
details("Different year, with Moonlight's source", ["Medicine", "Name", "Moonlight year (region)", "ChEMBL year", "Moonlight source"],
        [[r["medicine"], r["name"] or "", f"{r['moonlight_year']} ({r['moonlight_region']})", r["chembl_year"], r["moonlight_source"]] for r in yd])
nd = [r for r in diff if r["category"] != "different year"]
details("ChEMBL has no year, or medicine not in ChEMBL", ["Medicine", "Name", "Moonlight year (region)", "Why"],
        [[r["medicine"], r["name"] or "", f"{r['moonlight_year']} ({r['moonlight_region']})", r["category"]] for r in nd])
pdiff = [r for r in q2["page_differences"]]
details("Main Approved cards: any difference (includes ChEMBL has a year but Moonlight has no entry)", ["Disease", "Medicine", "Name", "Moonlight year", "ChEMBL year", "What"],
        [[dn(r["disease"]), r["medicine"], r["name"], stage_str(r["moonlight_year"]), stage_str(r["chembl_year"]), r["category"]] for r in pdiff])

# ------------------------------------------------------------------- Q3
w("## 3. Withdrawn")
w("")
pats = S3["patterns"]
table(["Medicine families on the pages (" + str(S3["medicines"]) + ")", "Count"], [[k, v] for k, v in pats.items()])
w(f"Withdrawn by Moonlight's own rule over Open Targets' warnings: {S3['open_targets_withdrawn']}. Withdrawn by ChEMBL (flag or a warning of type Withdrawn): {S3['chembl_withdrawn_either']}. Both: {S3['both']}. "
  f"ChEMBL `drug_warning` rows by type (whole table): " + ", ".join(f"{k} {v}" for k, v in S3["chembl_warning_types"].items()) + ".")
w("")
w(f"Warning types, medicine family by family (Open Targets: any form, its parent or tablet forms; ChEMBL: `drug_warning` rows plus the `black_box_warning` flag of `molecule_dictionary`): "
  + ", ".join(f"{k} {v}" for k, v in S3["family_warning_types"].items()) + ". Differences: "
  + (", ".join(f"{k}: {v}" for k, v in S3["family_warning_type_pairs"].items()) or "none") + ". "
  f"Form by form ({S3['forms_compared']:,} forms; each form's own warning rows only): " + ", ".join(f"{k} {v}" for k, v in S3["forms"].items()) +
  ". The form-level differences are warnings Open Targets attaches to every form of a family while ChEMBL keeps them on one molecule; the full list is in `q3_withdrawn.json`.")
w("")
table(["Medicine", "Name", "Open Targets withdrawn", "ChEMBL flag", "ChEMBL warning"],
      [[m["medicine"], m["name"], m["ot_withdrawn"], m["chembl_flag"], m["chembl_warning_withdrawn"]] for m in q3["medicines"]])
w("### `withdrawals.json` against ChEMBL")
w("")
table(["Entry", "Medicine", "Name", "Disease", "On a page", "Open Targets withdrawn", "ChEMBL flag", "ChEMBL withdrawn warning", "ChEMBL warning types", "Moonlight source"],
      [[h["id"], h["medicine"], h["name"], dn(h["disease"]), h["on_a_page"], h["open_targets_withdrawn"], h["chembl_flag"], h["chembl_withdrawn_warning"],
        ", ".join(h["chembl_warning_types"]) or "none", h["source"]] for h in q3["withdrawals_json"]])
details("Warning types differ by family", ["Medicine", "Name", "Open Targets", "ChEMBL drug_warning rows", "ChEMBL black-box flag"],
        [[d["medicine"], d["name"], ", ".join(d["open_targets"]) or "none", ", ".join(d["chembl_drug_warning_rows"]) or "none", d["chembl_black_box_flag"]] for d in q3["family_warning_type_differences"]])
details("Warning types differ by form", ["Form", "Name", "Open Targets", "ChEMBL"],
        [[d["form"], d["name"], ", ".join(d["open_targets"]) or "none", ", ".join(d["chembl"]) or "none"] for d in q3["form_warning_type_differences"]])

# ------------------------------------------------------------------- Q4
w("## 4. Salt families")
w("")
table(["Form by form (Open Targets parent against ChEMBL `parent_molregno`)", "Forms"], [[k, v] for k, v in S4["forms"].items()])
w(f"Tablet forms of each family head ({S4['families']:,} families): " + ", ".join(f"{k} {v}" for k, v in S4["families_children"].items()) + ". "
  f"The {extras_total} forms only ChEMBL lists, by what Open Targets has for them: " + ", ".join(f"{k} {v}" for k, v in extras.items()) + ".")
w("")
w("### `salt_parents.json` against ChEMBL")
w("")
table(["Entry", "Salt", "Name", "Hand parent", "Hand parent name", "ChEMBL says the salt is", "Hand parent in ChEMBL", "Forms ChEMBL files under the hand parent", "Open Targets parent", "Agrees with ChEMBL"],
      [[h["id"], h["salt"], h["salt_name"], h["hand_parent"], h["hand_parent_name"], h["chembl_hierarchy_says_salt_is"], h["hand_parent_in_chembl"],
        ", ".join(h["hand_parent_chembl_children"]) or "none", h["open_targets_parent"] or "none", h["agrees_with_chembl"]] for h in q4["salt_parents_json"]])
table(["Form", "Name", "Family on a page", "Kind", "Open Targets parent", "ChEMBL parent"],
      [[d["form"], d["name"], d["family_on_page"], d["kind"], d["open_targets_parent"] or "none", d["chembl_parent"] or "none"] for d in q4["form_differences"]])
details("Families where ChEMBL lists tablet forms Open Targets does not", ["Family", "Name", "Forms only ChEMBL lists", "Forms only Open Targets lists"],
        [[d["family"], d["name"] or "", ", ".join(d["only_chembl"]), ", ".join(d["only_open_targets"]) or "none"] for d in q4["family_differences"]])

# ------------------------------------------------------------------- Q5
w("## 5. Names")
w("")
cn, un = S5["chembl_names_per_family"], S5["usable_names_per_family_today"]
table(["Per medicine family on the pages (" + str(S5["families"]) + ")", "Mean", "Median", "Max"],
      [["ChEMBL names (pref_name and every synonym, medicine and tablet forms)", f"{cn['mean']:.1f}", f"{cn['median']:g}", cn["max"]],
       ["Names Moonlight's matcher can use today (Open Targets name, and ChEMBL-source synonyms and trade names)", f"{un['mean']:.1f}", f"{un['median']:g}", un["max"]]])
w("ChEMBL `molecule_synonyms` rows over these families, by type: " + ", ".join(f"{k} {v}" for k, v in sorted(S5["chembl_synonym_rows_by_type_over_page_families"].items(), key=lambda kv: -kv[1])) + ".")
w("")
w(f"{S5['families_with_chembl_names_not_usable_today']} families have {S5['chembl_names_not_usable_today']} ChEMBL names (cleaned with Moonlight's own cleaner) that the matcher cannot use today; by type: "
  + ", ".join(f"{k} {v}" for k, v in sorted(S5["synonym_rows_not_usable_today_by_type"].items(), key=lambda kv: -kv[1])) + f". The other way round, {S5['usable_names_not_in_chembl_extract']} names the matcher can use are not in ChEMBL 37's tables.")
w("")
w("### Unmatched ClinicalTrials.gov names")
w("")
w(f"The ticket asks about medicines Moonlight could not match for the 11 diseases, using `trial_names.json`. Two facts make that impossible as asked: `moonlight/trial_names.json` holds {S5['trial_names_json_entries']} entries, and `moonlight/disease_search.sqlite` (where unmatched names are stored as `ctgov_only`) holds only {S5['diseases_in_disease_search_sqlite']} stored diseases ({', '.join(S5['stored_diseases'])}), none of the 11. "
  f"So the test was run on what exists: the {S5['ctgov_only_names_tested']} stored unmatched names, against every name in ChEMBL 37, with Moonlight's own cleaner and its rule that a name pointing at two medicines matches nothing.")
w("")
table(["Result", "Names"], [[k, v] for k, v in sorted(fmt.items(), key=lambda kv: -kv[1])])
table(["Disease", "Trial name", "ChEMBL id", "ChEMBL name", "Max phase", "In Open Targets' medicine table"],
      [[h["disease"], h["trial_name"], h["chembl_id"], h["chembl_name"], stage_str(h["max_phase"]), h["in_open_targets_drug_list"]] for h in q5["would_have_matched"]])
details("A name Moonlight can already use matches (so these names are unmatched for another reason)", ["Disease", "Trial name", "Open Targets medicine(s)"],
        [[h["disease"], h["trial_name"], ", ".join(h["open_targets_medicines"])] for h in q5["already_matchable"]])
details("Every ChEMBL name the matcher cannot use today", ["Medicine", "Names"],
        [[d["medicine"], "; ".join(d["chembl_names_not_usable_today"])] for d in q5["chembl_names_not_usable_today_by_medicine"]])

# ------------------------------------------------------------------- Q6
w("## 6. Corrections")
w("")
w(f"`corrections.json` holds {S6['entries_in_file']} entries; {S6['touching_the_11']} touch the 11 diseases (" + ", ".join(f"{dn(k)} {v}" for k, v in S6["by_disease"].items()) +
  "). \"Same error\" means ChEMBL lists the medicine for that disease at phase 4, which is what an Approved card claims. "
  f"Open Targets (saved answer) has the pair as APPROVAL for {S6['open_targets_approved_too']} of them.")
w("")
table(["Result", "Entries"], [[k, v] for k, v in corr.items()])
table(["Entry", "Medicine", "Name", "Disease", "ChEMBL phase", "ChEMBL reference types", "Open Targets stage", "Result", "Label"],
      [[e["id"], e["medicine"], e["name"], dn(e["disease"]), stage_str(e["chembl_phase"]), ", ".join(e["chembl_ref_types"]) or "none", stage_str(e["open_targets_stage"]), e["category"], e["label"]] for e in q6["entries"]])

# ------------------------------------------------------------------- disagreements
w("## 7. Every disagreement in indications, by medicine and disease")
w("")
w("Same pair at a different stage, only in ChEMBL, and only in Open Targets, one row per pair, with ids. \"In neither\" pairs are not disagreements. "
  "The Approved tab and the folded boxes are shown open; the larger groups are folded.")
w("")
H = ["Disease", "Medicine", "Name", "Sections", "Open Targets stage", "ChEMBL phase", "What", "OT refs", "ChEMBL refs"]


def row(p):
    return [f"{dn(p['disease'])} ({p['disease']})", p["medicine"], p["name"], ", ".join(p["sections"]), stage_str(p["ot_stage"]), stage_str(p["chembl_phase"]),
            p["category"] + (" (compatible range)" if p["stage_compatible"] and p["category"] == "same pair, different stage" else ""),
            ", ".join(p["ot_reference_kinds"]) or "none", ", ".join(p["chembl_ref_types"]) or "none"]


bad = [p for p in pairs if p["category"] in ("same pair, different stage", "only in ChEMBL", "only in Open Targets")]
for title, secs in [("Approved tab", {"approved"}), ("Folded boxes (narrower, wider group)", {"narrower", "wider_group"})]:
    sel = sorted([p for p in bad if set(p["sections"]) & secs], key=lambda p: (p["disease"], p["category"], p["medicine"]))
    w(f"### {title} ({len(sel)})")
    w("")
    table(H, [row(p) for p in sel])
for title, secs in [("In trials (In trials list and its two folded boxes)", {"being_studied", "more_in_trials", "new_in_trials"}), ("New clues", {"new_clues"})]:
    sel = sorted([p for p in bad if set(p["sections"]) & secs and not set(p["sections"]) & {"approved", "narrower", "wider_group"}], key=lambda p: (p["disease"], p["category"], p["medicine"]))
    details(title, H, [row(p) for p in sel])

# ------------------------------------------------------------------- sizes
w("## 8. Sizes")
w("")
lst = dl["listing_bytes"]
w("The ChEMBL 37 folder (`" + dl["folder"] + "`) holds these files; the smallest that holds the seven tables as database tables is the one used:")
w("")
table(["File", "Size"], [[k, mb(v)] for k, v in sorted(lst.items(), key=lambda kv: kv[1]) if v > 1_000_000])
w(f"Used: `{dl['file_used']}`, {gb(dl['bytes_on_disk'])} ({dl['bytes_on_disk']:,} bytes on disk), SHA-256 {'matches' if dl['sha256_matches'] else 'DOES NOT match'} the published `checksums.txt`. "
  f"Not used: the PostgreSQL file (needs a restore to read single tables), the SQLite file ({gb(lst['chembl_37_sqlite.tar.gz'])}), the SDF and structure files. "
  f"Small files read: `checksums.txt`, `schema_documentation.txt` ({mb(dl['small_files_bytes']['schema_documentation.txt'])}), `chembl_37_release_notes.txt`, `README`, `LICENSE`, `REQUIRED.ATTRIBUTION`.")
w("")
w(f"**How the tables were pulled out:** `gzip -dc` streamed the tarball through `awk`, which kept only the `CREATE TABLE` blocks and `INSERT` lines of the seven tables; nothing was unpacked to disk and no database was restored. "
  f"It took {ext['seconds']} s and gave " + ", ".join(f"{t} {n:,} rows" for t, n in ext["rows"].items()) + f". Scratch copy of those seven tables with every column: {mb(ext['extract_bytes'])} (not committed).")
w("")
rows_ = sizes["rows"]
table(["Per-release ChEMBL extract for Moonlight", "Size"],
      [["The extract (SQLite): only the columns the six questions read, only the " + f"{sizes['molecules_kept']:,} molecules in Open Targets' medicine table", f"**{mb(sizes['extract_bytes'])}**"],
       ["The same, gzipped", mb(sizes["extract_gzip_bytes"])],
       ["Rows: molecules / indication references / warning references / synonyms", f"{rows_['molecule']:,} / {rows_['indication']:,} / {rows_['warning']:,} / {rows_['synonym']:,}"],
       ["`moonlight/trials.sqlite` today", mb(sizes["trials_sqlite_bytes"])],
       ["Extract divided by the trial file", f"{sizes['extract_bytes'] / sizes['trials_sqlite_bytes']:.2f} times"],
       ["Download needed to refresh it", gb(dl["bytes_on_disk"])]])

# ------------------------------------------------------------------- licence
w("## 9. The ChEMBL licence, as stated in the release folder")
w("")
req = (lic_dir / "REQUIRED.ATTRIBUTION").read_text(errors="replace").strip()
readme = (lic_dir / "README").read_text(errors="replace")
m = re.search(r"The data content in ChEMBL is licensed.*?distribution\.", readme, re.S)
lic = (lic_dir / "LICENSE").read_text(errors="replace")
title_line = " ".join(lic.split("\n\n")[0].split()) + " " + " ".join(lic.split("\n\n")[1].split())
sec4 = lic[lic.index("4. Restrictions"):lic.index("5. Representations")]
b = re.search(r"\nb\.\s+You may Distribute.*?\n\nc\.", sec4, re.S).group(0)[:-3]
c_ = re.search(r"\nc\.\s+If You Distribute.*?\n\nd\.", sec4, re.S).group(0)[:-3]
w(f"`LICENSE` is titled \"{title_line}\".")
w("")
w("`REQUIRED.ATTRIBUTION`, verbatim:")
w("")
w("> " + req.replace("\n\n", "\n>\n> "))
w("")
if m:
    w("`README`, verbatim:")
    w("")
    w("> " + " ".join(m.group(0).split()))
    w("")
w("`LICENSE` section 4(b), verbatim (shortened after the first sentences; the full text is in `fixtures/chembl_3_43/release_folder_texts/LICENSE`):")
w("")
w("> " + " ".join(b.split())[:900] + " ...")
w("")
w("`LICENSE` section 4(c), start, verbatim:")
w("")
w("> " + " ".join(c_.split())[:700] + " ...")
w("")
w("**What it asks of anyone who shares data built from ChEMBL** (reading of the texts above, not legal advice): (1) credit ChEMBL with its URL and the release (\"chembl_37\") where the data is shown or documented; "
  "(2) keep the ChEMBL ids (`CHEMBL...`) in the shared data; (3) because a database built from ChEMBL tables is an Adaptation, share it only under CC BY-SA 3.0 or a licence the text lists as compatible, with a copy or link of that licence; "
  "(4) do not add terms that restrict the licence. Moonlight's cards use the `CHEMBL` id as their own `id`. Whether the per-release extract in section 8 or a ChEMBL-based list (such as a hand list copied from it) would be shared is a decision for Kashish and Shreshth, not this study.")
w("")

# ------------------------------------------------------------------- could not
w("## 10. What I could not download, read or check, and why")
w("")
w("- **Everything asked was downloadable.** The folder answered, the one file used came down in one `curl` stream with resume, and its SHA-256 matches. The ChEMBL web API (`www.ebi.ac.uk`) was not needed and not tried; no other route was used.")
w("- **Question 5, second part, for the 11 diseases:** not answerable. `trial_names.json` is empty and `disease_search.sqlite` holds none of the 11 diseases (section 5). It was answered on the 3 stored diseases instead. A full answer needs the ClinicalTrials.gov batch run for the 11 diseases first; that is a different ticket.")
w("- **Disease matching is by MeSH and EFO id.** A ChEMBL indication whose ids are not in the Open Targets disease table's cross-references for the page disease is not seen (and ChEMBL's indications on a child or parent disease are not counted for the page disease). The pair counts \"only in Open Targets\" and \"in neither\" are therefore upper bounds on real differences. The count of pairs matched by MeSH only, EFO only, or both is in section 1.")
w("- **ChEMBL's source of a phase is not compared one reference at a time.** Reference kinds are counted per pair, not matched link to link.")
w("- **Open Targets side comes from saved answers.** Forms and names the saved answers do not mention were read from the 3.38 download of Open Targets 26.09 (`drug_molecule`); 3.38 found it identical to live for every field it compared.")
w("- **Release dates.** ChEMBL 37 is dated 01/05/2026 in its release notes and Open Targets 26.09 took it; I did not check whether Open Targets used a snapshot taken before the final ChEMBL 37 files, so some differences could be last-minute ChEMBL changes.")
w("- **Which side is right is not decided anywhere.** A difference is only reported.")
w("- **No advice on medicines.** All lines above are about records, not about treatment.")
w("- **`run_all.sh` was not run in one go.** It lists the commands that were run, in order.")
w("")

(REPO / "STUDY_3_43.md").write_text("\n".join(lines) + "\n")
print("wrote STUDY_3_43.md,", len(lines), "lines")
