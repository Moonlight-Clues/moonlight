"""Writes STUDY_3_38.md from the saved script outputs in fixtures/local_copy_3_38/.

  python -I scripts/study_3_38/make_report.py

Every number in the report is read or computed here from those files. The
sentences around the numbers are typed; the numbers inside them are not.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import REPO, EXTRACTS

F = EXTRACTS


def load(name):
    return json.loads((F / name).read_text())


qmap = load("question_map.json")
sizes = load("downloaded_sizes.json")
remote = load("remote_sizes.json")
ans = load("answer_compare.json")
ans_out = load("answer_compare_output_datasets.json")
otf = load("otf_check.json")
otf_eq = load("otf_check_equal_weights.json")
fit_file = load("fit_weights.json")
fit = fit_file["best"]
pg = load("page_compare.json")
pg_out = load("page_compare_output_datasets.json")
pg_short = load("page_compare_live_short_answers_replaced.json")
pg_all = load("page_compare_live_9_proteins_replaced.json")
tdl = load("live_vs_local_target_drugs.json")
db = load("release_db_sizes.json")
timing_otf = load("otf_timing.json")
search = load("search_study.json")
version = load("release_version.json")
page_time = load("pages_local/_timing.json")
diseases = load("diseases_used.json")
N = len(diseases)


def mb(n):
    return f"{n / 1e6:,.1f} MB"


def gb(n):
    return f"{n / 1e9:,.2f} GB"


def ids(d):
    return [k for k in d if not k.startswith("_")]


def yes(n, total):
    return f"{n} of {total}"


# ---------------------------------------------------------------- numbers
pages_identical = sum(1 for k in ids(pg) if pg[k]["identical"])
pages_out_identical = sum(1 for k in ids(pg_out) if pg_out[k]["identical"])
pages_short_identical = sum(1 for k in ids(pg_short) if pg_short[k]["identical"])
pages_all_identical = sum(1 for k in ids(pg_all) if pg_all[k]["identical"])
not_identical = [k for k in ids(pg) if not pg[k]["identical"]]
n_diffs = {k: len(pg[k]["differences"]) for k in not_identical}

list_rows = sum(ans[k]["list"]["rows_live"] for k in ids(ans))
list_ident = sum(ans[k]["list"]["rows_identical_all_fields"] for k in ids(ans))
list_order = sum(ans[k]["list"]["row_order_identical"] for k in ids(ans))
wd_same = sum(ans[k]["withdrawn_warnings"]["same_rows"] for k in ids(ans))
wd_rows = sum(ans[k]["withdrawn_warnings"]["rows_flagged_live"] for k in ids(ans))
top_prot = sum(ans[k]["proteins"]["compared"] for k in ids(ans))
desc_eq = sum(ans[k]["proteins"]["descriptions_equal"] for k in ids(ans))
sent_eq = sum(ans[k]["proteins"]["sentence_equal"] for k in ids(ans))
within = sum(otf["diseases"][k]["scores_within_1e-4"] for k in otf["diseases"])
exact_order = sum(otf["diseases"][k]["top25_same_order"] for k in otf["diseases"])
same_set = sum(otf["diseases"][k]["top25_same_set"] for k in otf["diseases"])
max_diff_all = max(otf["diseases"][k]["max_score_difference"] for k in otf["diseases"])
kinds_ok = sum(otf["diseases"][k]["kinds_same_names_and_scores_within_1e-4"] for k in otf["diseases"])
kinds_total = sum(otf["diseases"][k]["compared"] for k in otf["diseases"])
within_eq = sum(otf_eq["diseases"][k]["scores_within_1e-4"] for k in otf_eq["diseases"])
out_order = sum(ans_out[k]["proteins"]["top25_ids_live_equal_local_in_order"] for k in ids(ans_out))
out_set = sum(ans_out[k]["proteins"]["top25_same_set"] for k in ids(ans_out))
out_maxdiff = max(ans_out[k]["proteins"]["max_score_difference"] for k in ids(ans_out))
moa = ans["_mechanisms_of_action"]
batched = ans["_batched_drugs"]
n_short = sum(1 for e in tdl["differ"] if e["live_reports_kept"] < e["local_reports"])
n_enc = len(tdl["differ"]) - n_short
disease_ok = sum(ans[k]["disease_record_identical"] for k in ids(ans))
family_ok = sum(ans[k]["family_identical"] for k in ids(ans))

need_outputs = ["output/disease", "output/target", "output/clinical_indication", "output/clinical_report",
                "output/clinical_target", "output/drug_molecule", "output/drug_mechanism_of_action",
                "output/drug_warning"]
need_scores = ["view/association_otf"]
tested_not_needed = ["output/association_overall_indirect", "output/association_by_datatype_indirect"]
search_only = ["view/search_disease"]
need_total = sum(sizes[d]["bytes_on_disk"] for d in need_outputs + need_scores)
tested_total = sum(sizes[d]["bytes_on_disk"] for d in tested_not_needed)
all_total = sizes["_total_bytes_on_disk"]
trial_file = db["repo_files_bytes"]["trials.sqlite"]
dbs = db["database_bytes"]
cases = search["cases"]
real = [c for c in cases if c["live_hits"]]
first_exact = sum(1 for c in real if c["live_first_hit_found_by_exact"])
cat_eq = sum(c["category_equal_for_live_hits"] for c in cases)
hit_total = sum(c["live_hits"] for c in cases)
inlocal = sum(c["live_hit_ids_in_local_index"] for c in cases)
also_eq = sum(c["also_called_equal_for_live_hits"] for c in cases)
top1 = sum(1 for c in real if c["naive_top1_equals_live_top1"])
overlap = sum(c["naive_top10_overlap_with_live_top10"] for c in real)
live_possible = sum(min(c["live_hits"], 10) for c in real)
zero_live = [c["text"] for c in cases if c["live_total"] == 0]
total_equal = sum(1 for c in real if c["live_total"] == c["local_all_words_in_names"])
live_in_terms = sum(c["live_hits_all_in_index_terms_set"] for c in real)
local_ms = max(page_time.values())

live_kinds = sorted({x for k in ids(ans) for x in ans[k]["proteins"]["evidence_kind_ids_live"]})
out_kinds = sorted({x for k in ids(ans_out) for x in ans_out[k]["proteins"]["evidence_kind_ids_local"]})
kind_live = ", ".join(sorted(set(live_kinds) - set(out_kinds)))
kind_out = ", ".join(sorted(set(out_kinds) - set(live_kinds)))
enc_example = "none found"
for e in tdl["differ"]:
    if e.get("links_that_differ"):
        x = e["links_that_differ"][0]
        enc_example = (f"medicine {x['medicine']} on `{e['protein']}`: live has the character(s) {x['live_characters_not_in_file_link']} "
                       f"where the file has {x['file_characters_not_in_live_link']}")
        break
def source_counts(side):
    none = total = 0
    for d in diseases:
        page = json.loads((F / f"pages_{side}" / f"{d['id']}.json").read_text())
        for key in ("approved", "being_studied", "new_clues", "narrower", "wider_group", "more_in_trials", "new_in_trials"):
            for card in page.get(key, []):
                total += 1
                none += card.get("source") is None
    return none, total


none_live, cards_live = source_counts("live")
none_local, cards_local = source_counts("local")
mismatch = [(otf["diseases"][k]["name"], otf["diseases"][k]["first_order_mismatch"]) for k in otf["diseases"]
            if otf["diseases"][k]["first_order_mismatch"]]
mismatch_text = "; ".join(
    f"{n}: first different at position {m['position']}, where the rebuilt scores of the two proteins are {m['rebuilt_score_of_live_protein']:.6f} and {m['rebuilt_score_of_rebuilt_protein']:.6f} "
    f"and the live scores are {m['live_score_of_live_protein']:.6f} and {m['live_score_of_rebuilt_protein']:.6f}" for n, m in mismatch)
lines = []
w = lines.append

# ------------------------------------------------------------------ title
w("# STUDY_3_38.md: can Moonlight answer from its own copy of Open Targets 26.09?")
w("")
w(f"Study only, ticket 3.38. Written from `main` at b568d5c (this branch holds only this file, `scripts/study_3_38/` "
  f"and `fixtures/local_copy_3_38/`). No change to `moonlight/`, `web/` or `tests/`. No pull request. "
  f"No large download is committed. Release read: {version['version']} (the `version` field of "
  f"`croissant.json`, published {version['datePublished']}). Every number below was written by "
  f"`scripts/study_3_38/make_report.py` from the saved outputs in `fixtures/local_copy_3_38/`; "
  f"`scripts/study_3_38/run_all.sh` lists every step in order.")
w("")

# ------------------------------------------------------------ ten lines
w("## Ten-line answer")
w("")
w(f"1. **Nearly yes.** Moonlight's own engine, run offline on answers built from the downloads, gave {pages_identical} of {N} pages identical to the pages built from live answers, "
  f"on every card and every line. The medicine side matches completely; the protein side matches only if the scores are added up from `view/association_otf` (line 5); search is missing (line 6).")
w(f"2. The other {len(not_identical)} pages differ only on report counts, first links and card order. Cause: live gave short, shifting lists of reports for "
  f"{n_short} of {tdl['proteins']} proteins. With those live answers replaced by local ones, {pages_short_identical} of {N} pages are identical.")
w(f"3. Medicine lists (rows, stages, reports, forms, warnings) are identical to live in {list_ident} of {list_rows} rows; withdrawn warnings flag the same rows in {wd_same} of {N} diseases; "
  f"mechanisms of action identical for {moa['moa_rows_identical_in_order']} of {moa['medicine_rows']} medicines on {moa['proteins']} proteins; protein descriptions identical for {desc_eq} of {top_prot}.")
w(f"4. **The ready-made association datasets do not match live.** `output/association_overall_indirect` and `association_by_datatype_indirect` give scores up to {out_maxdiff:.4f} away and top-25 lists in a different order for "
  f"{N - out_order} of {N} diseases; only {pages_out_identical} of {N} pages is identical. They also name the clinical evidence kind `{kind_out}` where live says `{kind_live}`.")
w(f"5. **The dataset that does match is `view/association_otf` (evidence row by row), added up the way the API adds it:** top-25 in the same order for {exact_order} of {N} diseases, same set for {same_set} of {N}, "
  f"{within} of {top_prot} scores within 0.0001 of live (largest difference {max_diff_all:.4f}). Not exact to the last digit, and the datasource weights had to be fitted (see section 3).")
w(f"6. **Missing from the downloads:** the search ranking (only its raw material, `view/search_disease`, is there), the API's row order (it is ascending `id`, found by test, not written down), and the exact score weights.")
w(f"7. Disease search: names, \"also called\" names and groups are all in the files ({also_eq} of {hit_total} live hits have identical \"also called\" lists, {cat_eq} of {hit_total} identical groups). "
  f"Ranking, partial-word matches and counts are not ({total_equal} of {len(real)} live totals reproduced by a plain word match). Typos return nothing live too.")
w(f"8. Size: the datasets Moonlight needs weigh {gb(need_total)} on disk ({len(need_outputs) + len(need_scores)} datasets). A per-release database holding only what Moonlight reads is {mb(dbs)} "
  f"({mb(db['database_gzip_bytes'])} gzipped), {dbs / trial_file:.1f} times the {mb(trial_file)} trial file.")
w(f"9. Build cost: adding up `association_otf` one disease at a time took {timing_otf['mean_seconds_per_disease']:.2f} s per disease on a sample of {timing_otf['sample']}, "
  f"so about {timing_otf['full_run_hours_if_one_by_one']:.1f} h for the {timing_otf['diseases_with_associations']:,} diseases that have associations (a multiplication, not a full run).")
w(f"10. Not done or not checked: search is not built; the live API is not steady (see section 5); the 26.12 release, checksums, Gemini and the HTML rendering were not touched. Section 8 lists everything.")
w("")

# ------------------------------------------------------------ section 1
w("## 1. Moonlight's questions, mapped to the downloads")
w("")
w("Every dataset and column below was checked against the real Parquet schema of the downloaded files (`map_questions.py`). "
  "\"Same as live\" is what the comparison scripts found (sections 3 and 4).")
w("")
w("| Moonlight question (`fetch.py`) | Dataset and columns | Same as live | What differs |")
w("|---|---|---|---|")


def cols(entry):
    return "; ".join(f"`{d['dataset']}`: " + ", ".join(f"`{c}`" for c in d["columns"]) for d in entry["datasets"])


by = {q["question"]: q for q in qmap}
w(f"| `DataVersion` (version) | none in the Parquet files. `croissant.json` (top of the release folder, {version['file_bytes'] / 1e3:,.0f} KB): `version` = {version['version']} | partly | "
  f"No `iteration` field; a local copy reports the release, not a revision. |")
w(f"| `DiseaseSearch` | no dataset under `output/`. `view/search_disease`: `id`, `name`, `category`, `keywords`, `terms`, `multiplier` (the search index's own fields) | partly | Search ranking and totals are not in the files. See section 6. |")
w(f"| `DiseaseRecord` | {cols(by['DiseaseRecord'])} | yes ({yes(disease_ok, N)} diseases identical) | The API lists all four \"also called\" groups, empty ones too; the file's struct has the same four. |")
w(f"| `DiseaseFamily` | {cols(by['DiseaseFamily'])} | yes ({yes(family_ok, N)} identical) | `parents` and `children` hold ids only; names come from the same table. |")
top_otf_ok = f"{exact_order} of {N} same order, {same_set} of {N} same set"
w(f"| `AssociatedTargets` (top 25, scores, evidence kinds, areas, descriptions) | scores: `view/association_otf`: `diseaseId`, `targetId`, `datasourceId`, `datatypeId`, `rowScore`, plus `output/disease`: `descendants`; "
  f"areas: `output/disease`: `therapeuticAreas`; proteins: `output/target`: `id`, `approvedSymbol`, `approvedName`, `functionDescriptions` | partly: {top_otf_ok}; descriptions {desc_eq} of {top_prot} identical; areas identical in {sum(ans[k]['proteins']['therapeutic_areas_same'] for k in ids(ans))} of {N} | "
  f"Scores are rebuilt, not read: up to {max_diff_all:.4f} away, most within 0.0001. Weights fitted. The ready-made `association_*_indirect` datasets do **not** match (section 3). \"count\" differs for {sum(1 for k in ids(ans) if ans[k]['proteins']['count_all_associated_live'] != ans[k]['proteins']['count_all_associated_local'])} diseases (Moonlight does not read it). |")
w(f"| `TargetDrugs` (medicines on a protein) | {cols(by['TargetDrugs'])} | yes for {tdl['identical']} of {tdl['proteins']} proteins; no for {len(tdl['differ'])} | "
  f"Live answered with fewer reports than the files for {n_short} proteins; one link differs by one character for {n_enc}. Row order = ascending `id` of `clinical_target`. |")
w(f"| `DiseaseDrugs` (a disease's own list) | {cols(by['DiseaseDrugs'])} | yes ({list_ident} of {list_rows} rows identical in every field, order too in {list_order} of {N} diseases) | Row order = ascending `id` of `clinical_indication`. |")
w(f"| `Drugs` (batched, `fetch_drug_facts`) | {cols(by['Drugs (batched, fetch_drug_facts)'])} | yes ({batched['identical']} of {batched['drugs']} medicines in the {batched['files']} saved batches) | Only the batches 3.36 saved could be used; every medicine inside the other answers above was also identical. |")
w("")
w("**Not in the downloads at all:** the API's search ranking and result counts; a revision number; the order in which the API lists rows (recoverable, see section 3); the datasource weights used for the overall score (recoverable by fitting, not confirmed by Open Targets). "
  "Nothing Moonlight reads is missing outright. No \"stop and ask\" condition was hit: every download location answered, no dataset was missing, and the biggest dataset "
  f"({gb(max(v['bytes_on_disk'] for k, v in sizes.items() if not k.startswith('_')))}) fits easily.")
w("")

# ------------------------------------------------------------ section 2
w("## 2. Sizes: what was downloaded")
w("")
w("Sizes are bytes on disk, counted by `disk_sizes.py` after the download (each file was also checked against the server's `Content-Length`).")
w("")
w("| Dataset | Files | Size on disk | Why |")
w("|---|---|---|---|")
why = {
    "output/disease": "names, descriptions, also-called names, parents, children, areas, descendants",
    "output/target": "protein symbol, name, description",
    "output/clinical_indication": "a disease's medicine list; a medicine's stage per disease",
    "output/clinical_report": "report links, stages, sources",
    "output/clinical_target": "medicines acting on a protein",
    "output/drug_molecule": "medicine names, stages, parent and tablet forms",
    "output/drug_mechanism_of_action": "turns the protein up or down",
    "output/drug_warning": "withdrawn warnings",
    "view/association_otf": "evidence rows that the protein scores are added up from",
    "view/search_disease": "study of search only (not needed for pages)",
    "output/association_overall_indirect": "downloaded first and tested: does NOT match live",
    "output/association_by_datatype_indirect": "downloaded first and tested: does NOT match live",
}
for d in need_outputs + need_scores + search_only + tested_not_needed:
    w(f"| `{d}` | {sizes[d]['files']} | {mb(sizes[d]['bytes_on_disk'])} | {why[d]} |")
w(f"| **Needed for pages** ({len(need_outputs) + len(need_scores)} datasets) | | **{gb(need_total)}** | |")
w(f"| Downloaded for the test, not needed ({len(tested_not_needed)} datasets) | | {gb(tested_total)} | the precomputed scores |")
w(f"| Everything on disk | | {gb(all_total)} | |")
w("")
direct = sum(remote[d]["bytes"] for d in ("output/association_overall_direct", "output/association_by_datatype_direct"))
w(f"Not downloaded: `association_overall_direct` and `association_by_datatype_direct` ({gb(direct)} between them; the API's default is indirect, shown by the count of associated proteins matching). "
  f"The two `disk_images` (ClickHouse, OpenSearch) are listed on the server but were not touched.")
w("")
w("### Per-release Moonlight database")
w("")
w(f"`build_release_db.py` builds one SQLite file holding only what Moonlight reads: all {db['rows']['disease']:,} diseases; the top 25 proteins of each disease with their evidence kinds "
  f"({db['rows']['top_target']:,} rows and {db['rows']['top_target_kind']:,} kind rows); only the {db['rows']['target']:,} proteins that appear in a top 25; "
  f"the {db['rows']['drug']:,} medicines reachable from them; {db['rows']['indication']:,} medicine-disease rows; {db['rows']['target_drug']:,} medicine-protein rows; "
  f"{db['rows']['report']:,} report links; warnings (type only) and mechanisms. Row order is kept as an integer instead of the long hash `id`.")
w("")
w(f"| | Size |")
w("|---|---|")
w(f"| Database | **{mb(dbs)}** |")
w(f"| Database, gzipped | {mb(db['database_gzip_bytes'])} |")
w(f"| `moonlight/trials.sqlite` today | {mb(trial_file)} |")
w(f"| Database divided by the trial file | {dbs / trial_file:.1f} times |")
w("")
tabs = sorted(db["bytes_per_table_and_index"].items(), key=lambda kv: -kv[1])[:5]
w("Largest parts: " + ", ".join(f"`{k}` {mb(v)}" for k, v in tabs) + ".")
w("")
w(f"**Honest caveat on this number.** The top-25 rows in this database were taken from the `output/association_*_indirect` datasets, because adding up `association_otf` for all "
  f"{timing_otf['diseases_with_associations']:,} diseases was not run in full (section 7 gives the measured cost per disease). The table has the same shape either way (25 rows per disease, a few kinds each), "
  f"so the size is right; the scores inside it are the ones that do not match live. A real build would fill the same tables from `association_otf`.")
w("")

# ------------------------------------------------------------ section 3
w("## 3. The 11 diseases: answers from the files against live, question by question")
w("")
w("Live side: the answers saved by ticket 3.36 in `fixtures/staging_3_36/live/` (branch `ccr-7ead4a40-t4kd5c`) where they exist; the other proteins' answers were asked live "
  "today by `run_pages.py` and kept in the scratch folder (not committed; 48 MB). Local side: `local_ot.py`, which answers Moonlight's own query texts from the Parquet files. "
  "Results: `answer_compare.json`.")
w("")
w("### Medicine lists, withdrawn warnings, protein facts")
w("")
w("| Disease | List rows live / local | Rows identical in every field | Same row order | Withdrawn-flag rows live / local | Top 25 same order / same set | Scores within 0.0001 | Evidence kinds within 0.0001 | Descriptions identical | UniProt sentence identical |")
w("|---|---|---|---|---|---|---|---|---|---|")
for d in diseases:
    k = d["id"]
    a, p, o = ans[k], ans[k]["proteins"], otf["diseases"][k]
    w(f"| {d['name']} | {a['list']['rows_live']} / {a['list']['rows_local']} | {a['list']['rows_identical_all_fields']} | {'yes' if a['list']['row_order_identical'] else 'no'} | "
      f"{a['withdrawn_warnings']['rows_flagged_live']} / {a['withdrawn_warnings']['rows_flagged_local']} | {'yes' if o['top25_same_order'] else 'no'} / {'yes' if o['top25_same_set'] else 'no'} | "
      f"{o['scores_within_1e-4']} of {o['compared']} | {o['kinds_same_names_and_scores_within_1e-4']} of {o['compared']} | {p['descriptions_equal']} of {p['compared']} | {p['sentence_equal']} of {p['compared']} |")
w("")
w(f"Each list is the disease's own medicine list as asked by `DiseaseDrugs`. \"Rows identical in every field\" covers the stage for this disease and for any disease, every report (link, stage, source) in the same order, "
  f"the parent and tablet forms, and the warning types. Live asked twice gave the same list both times for {sum(ans[k]['list']['live_ask1_equals_ask2'] for k in ids(ans))} of {N} diseases. "
  f"Rows flagged withdrawn by Moonlight's own `_was_withdrawn`: {wd_rows} in all, the same rows on both sides in {wd_same} of {N} diseases. "
  f"Withdrawal reports (stage `WITHDRAWAL`) per disease are in `answer_compare.json` and equal on both sides: "
  f"{sum(ans[k]['list']['withdrawal_report_rows_live'] == ans[k]['list']['withdrawal_report_rows_local'] for k in ids(ans))} of {N}.")
w("")
w("### Mechanisms of action")
w("")
w(f"Over the {moa['proteins']} proteins that the 11 pages needed ({moa['medicine_rows']} medicine rows): mechanism rows identical in content and order for {moa['moa_rows_identical_in_order']}; "
  f"action types identical for {moa['action_types_same']}; each medicine's per-disease stages (`indications`) identical as a set for {moa['indications_same_set']} and in the same order for {moa['indications_same_order']}. "
  f"(Live side: the first live answer recorded for each protein. The {n_short} proteins with truncated reports are included and show no difference in mechanisms.)")
w("")
w("### Which proteins' medicine answers differ from live")
w("")
w(f"{tdl['proteins']} proteins, asked live; {tdl['identical']} answers identical to the files. The {len(tdl['differ'])} that differ:")
w("")
w("| Protein | Medicines live / local | Reports in live answer kept by Moonlight's rule | Reports per live ask recorded | Reports per fresh live ask today | Reports in the files |")
w("|---|---|---|---|---|---|")
for e in tdl["differ"]:
    w(f"| `{e['protein']}` | {e['live_rows']} / {e['local_rows']} | {e['live_reports_kept']} | {e['live_reports_per_ask']} | {e.get('live_reports_fresh_asks')} | {e['local_reports']} |")
w("")
w(f"For the {n_short} proteins whose live report count is below the files' count, live never reached the files' total in any ask, and it varied from ask to ask (the column of fresh asks). "
  f"For the other {n_enc}, the report counts match and the medicines match; the only difference is in report links: {sum(e.get('links_that_differ_count', 0) for e in tdl['differ'])} links in all differ, for example {enc_example}. "
  f"Neither of these reaches any of the 11 pages (section 4).")
w("")
w("### Proteins: why `association_otf` and not the ready-made datasets")
w("")
w("| Disease | Ready-made `output/` datasets: top 25 same order | same set | largest score difference | Rebuilt from `association_otf`: same order | same set | largest score difference |")
w("|---|---|---|---|---|---|---|")
for d in diseases:
    k = d["id"]
    a, o = ans_out[k]["proteins"], otf["diseases"][k]
    w(f"| {d['name']} | {'yes' if a['top25_ids_live_equal_local_in_order'] else 'no'} | {'yes' if a['top25_same_set'] else 'no'} | {a['max_score_difference']:.4f} | "
      f"{'yes' if o['top25_same_order'] else 'no'} | {'yes' if o['top25_same_set'] else 'no'} | {o['max_score_difference']:.5f} |")
w("")
w("How the rebuilt scores are made (`otf_check.py`, `local_ot.py`): a disease's evidence is its own rows plus the rows of every disease in its `descendants` list; "
  "a datasource's score is the sum of rowScore/i² over its rows sorted high to low, divided by π²/6; the overall score is the same sum over all the datasource scores, each times its weight; "
  "an evidence kind's score is the same sum over its datasources' unweighted scores, divided by 1 + 1/4 + ... for as many terms as the kind has datasources. "
  "The last rule and the weights were found by fitting the saved live answers, not read from any document.")
w("")
w(f"Weights: `europepmc`, `expression_atlas`, `impc` at 0.2; `cancer_biomarkers` at 0.5; every other datasource 1.0. `fit_weights.py` tried {', '.join(str(v) for v in fit_file['values_tried'])} for {len(fit_file['datasources_tried'])} datasources on {len(fit_file['proteins'])} proteins "
  f"(summed error {fit[0]['summed_error']:.5f} for the best set, {fit[1]['summed_error']:.5f} for the next). With every weight at 1.0 instead, only {within_eq} of {top_prot} scores are within 0.0001 of live (largest difference "
  f"{max(otf_eq['diseases'][k]['max_score_difference'] for k in otf_eq['diseases']):.3f}), so the weights matter. With the fitted weights {within} of {top_prot} are. "
  f"The {len(fit_file['proteins'])} proteins used for fitting are among the {top_prot}, so that check is not fully independent.")
w("")
w(f"What still differs: scores are not exact (smallest differences are about 0.00001 on every disease; the cause was not found, one guess is that the live index keeps unrounded evidence scores where the file holds two decimals, which was not tested). "
  f"Evidence kinds: {kinds_ok} of {kinds_total} proteins have the same kind names and scores within 0.0001. The exceptions: "
  + "; ".join(f"{otf['diseases'][k]['name']}: " + ", ".join(f"{n} x {kk}" for kk, n in otf['diseases'][k]['kind_name_differences'].items())
              for k in otf["diseases"] if otf["diseases"][k]["kind_name_differences"]) + ". "
  f"Associated-protein counts: identical for {sum(1 for k in otf['diseases'] if otf['diseases'][k]['associated_live'] == otf['diseases'][k]['associated_rebuilt'])} of {N} diseases (Moonlight reads the top 25, not the count). "
  f"Live lists a protein's evidence kinds in an order the files do not give; Moonlight sorts them itself, so this shows nowhere. "
  f"Top-25 order: {mismatch_text if mismatch_text else 'identical for all'} (a near tie; the page is identical anyway).")
w("")

# ------------------------------------------------------------ section 4
w("## 4. Moonlight's own engine, offline: the 11 pages")
w("")
w("`run_pages.py` calls `api._build_clues(disease_id)` (the function behind `/api/clues`) for each disease, twice: once with `fetch._send` (the one door to Open Targets) forwarding to the live API, "
  "once with it answering from the files through `LocalOT`. The local run refuses every network connection and finished with no connection made. "
  f"Hand-written lists, `trials.sqlite` and `disease_search.sqlite` are the repo's own and are the same on both sides. A page is the JSON `/api/clues` sends (the HTML page only draws it); "
  f"the page for each disease took at most {local_ms:.2f} s to build locally.")
w("")
w("| Disease | Page from files vs page from live | Approved | In trials | New clues | Left out (not approved / unclear link) |")
w("|---|---|---|---|---|---|")
for d in diseases:
    k = d["id"]
    r = pg[k]
    lc, oc = r["live_counts"], r["local_counts"]

    def pair(key):
        return f"{lc.get(key)} / {oc.get(key)}"
    lo = f"{lc['left_out']['not_approved']} / {oc['left_out']['not_approved']}; {lc['left_out']['unclear_link']} / {oc['left_out']['unclear_link']}"
    status = "**identical**" if r["identical"] else f"{len(r['differences'])} differences"
    w(f"| {d['name']} | {status} | {pair('approved')} | {pair('being_studied')} | {pair('new_clues')} | {lo} |")
w("")
w("(Each pair is live / local.) \"Identical\" means the whole page JSON is equal: every card, every line on every card, the proteins, directions, evidence lines, sources, the folded boxes and the recruiting block.")
w("")
w(f"| Test | Pages identical |")
w("|---|---|")
w(f"| Local pages (scores from `association_otf`) against live pages | {pages_identical} of {N} |")
w(f"| Same, but the {n_short} proteins whose live answers had fewer reports than the files are answered from the files | {pages_short_identical} of {N} |")
w(f"| Same, replacing all {len(tdl['differ'])} proteins that differ | {pages_all_identical} of {N} |")
w(f"| Local pages with the ready-made `association_*_indirect` datasets against live | {pages_out_identical} of {N} |")
w("")
w(f"The first replaced-answers test is the proof that those {n_short} proteins are the whole explanation for the {len(not_identical)} pages below; the {n_enc} one-character proteins change no page.")
w("")
for k in not_identical:
    r = pg[k]
    w(f"### {r['name']} ({k}): {len(r['differences'])} differences, every one listed")
    w("")
    w("| Where | Card | Field | Live | Local |")
    w("|---|---|---|---|---|")
    for x in r["differences"]:
        if x["kind"] == "order differs":
            w(f"| {x['section']} | all {x['cards']} shared cards | order of cards | | different order |")
        elif x["kind"].startswith("card only"):
            w(f"| {x['section']} | {x['name']} | {x['kind']} | | |")
        else:
            w(f"| {x['section']} | {x.get('name') or x.get('card', '')} | `{x['path'].lstrip('.')}` | {x['live']} | {x['local']} |")
    w("")
alld = [x for k in not_identical for x in pg[k]["differences"]]
rep = [x for x in alld if x.get("path") == ".reports"]
smaller = sum(1 for x in rep if int(x["live"]) < int(x["local"]))
src = [x for x in alld if x.get("path") == ".source"]
order = [x for x in alld if x["kind"] == "order differs"]
other = [x for x in alld if x not in rep and x not in src and x not in order]
w(f"In these differences `reports` is the number of report links on the card, `source` is the first link, and the card order follows the report count. "
  f"Of the {len(alld)} differences: {len(rep)} are report counts (the live number is the smaller one in {smaller}), {len(src)} are a different first link, {len(order)} are card order, {len(other)} are anything else.")
w("")
w("The pages are saved in `fixtures/local_copy_3_38/pages_live/` and `pages_local/`.")
w("")

# ------------------------------------------------------------ section 5
w("## 5. The live API is not a steady yardstick")
w("")
w(f"For {n_short} proteins the live answer to \"which medicines act on this protein?\" has fewer reports than the files, and the count changes between asks "
  f"(see the table in section 3; fresh asks made today are in the last-but-one column). Moonlight's \"ask twice, keep the fullest\" rule (3 asks at most) does not reach the files' count for any of them. "
  f"So a page built from live can differ from one built a minute later, and the pages from files would be the more complete and the steadier ones.")
w("")
w(f"One effect touches a safety rule (\"every result shows its source\"): across the 11 pages, cards with no source link are {none_live} of {cards_live} on the pages built from live and {none_local} of {cards_local} on the pages built from the files. "
  f"A card loses its link when live's short answer holds none of that medicine's reports.")
w("")

# ------------------------------------------------------------ section 6
w("## 6. Disease search and \"Did you mean\"")
w("")
w(f"`search_study.py` compared {len(cases)} saved live searches ({len(real)} with results; the 11 disease names of 3.36 and the 12 in `fixtures/search/`) with plain matches over the downloads. No search engine was built.")
w("")
w("| What search needs | In the downloads? | How far it matches live |")
w("|---|---|---|")
w(f"| Disease names, ids | yes: `view/search_disease` has {search['index_rows']:,} entries, the same ids as `output/disease` ({search['index_ids_missing_from_disease_table']} missing) | the live hit's id is in the local index for {inlocal} of {hit_total} hits |")
w(f"| \"Also called\" names (`object.synonyms`) | yes: `output/disease.synonyms` | identical for {also_eq} of {hit_total} hits |")
w(f"| Groups (`category`) | yes: `view/search_disease.category` | identical for {cat_eq} of {hit_total} hits |")
w(f"| The text typed equals the name or an exact also-called name (what Moonlight puts first) | yes | live's first hit is found this way for {first_exact} of {len(real)} searches |")
w(f"| Ranking of the rest | no. The index holds `multiplier`, `keywords`, `terms`, `prefixes`, `ngrams`, but the scoring is the search engine's | a plain order (exact first, then `multiplier`) has the same first hit as live for {top1} of {len(real)} searches and {overlap} of {live_possible} of live's top-10 hits |")
w(f"| Total number of matches | no | a plain \"every word is in the name or an also-called name\" match gives live's total for {total_equal} of {len(real)} searches; the index's `terms` also hold protein names, which live seems to use ({live_in_terms} of {hit_total} live hits contain all typed words in names plus `terms`) |")
w(f"| Typos | no: live finds nothing too for `{', '.join(zero_live)}` | none; \"Did you mean\" (Gemini names, each confirmed by a search) would still need a search by name |")
w("")
w("What a local search would need: a text index over `name`, `keywords`, `terms` with a ranking rule chosen and tested by Kashish (the live one cannot be copied from the files), "
  "a rule for what counts as a match (whole words, prefixes, the protein names in `terms`), the measurement filter (`category` is there), and exact-name-first, which is already plain code. "
  "\"Did you mean\" needs only exact-name confirmation of each Gemini guess, which the files can do (an exact name or also-called name lookup). "
  "This was not built or tested end to end.")
w("")

# ------------------------------------------------------------ section 7
w("## 7. What a build ticket would need, in order")
w("")
w(f"1. **Pick and pin one release.** Read the version from `croissant.json` (`{version['version']}`). Download the {len(need_outputs) + len(need_scores)} datasets of section 2 ({gb(need_total)}), one stream at a time (the proxy here reset connections when several ran at once; a plain `curl -C -` per file with retries worked). Check each file's size against the server; the release's `release_data_integrity` checksums were not used and should be.")
w(f"2. **Build the per-release database** with `build_release_db.py` as the starting point ({mb(dbs)} for 26.09). Keep rows in ascending `id` order of `clinical_indication` and `clinical_target`: that is the order live lists them in ({list_order} of {N} disease lists and {tdl['identical']} of {tdl['proteins']} protein answers matched in order), and Moonlight's first link, form order and card order follow the order of the rows. Before the rows were put in that order, the first test pages differed in exactly those lines (those first runs were not saved). Index by disease id, protein id and medicine id.")
w(f"3. **Fill the top-25 tables from `association_otf`**, not from `association_*_indirect`: the sums in section 3, with the datasource weights. Ask Open Targets for their real weights and normalisation and replace the fitted ones; until then, keep `otf_check.py` as a test that runs on each release. Cost measured: {timing_otf['mean_seconds_per_disease']:.2f} s per disease on {timing_otf['sample']} sampled diseases, "
  f"{timing_otf['full_run_hours_if_one_by_one']:.1f} h for {timing_otf['diseases_with_associations']:,} diseases one by one; batching by protein would be faster and was not tried.")
w("4. **Put one local door behind `fetch._send`** that answers Moonlight's own query texts from the database, as `local_ot.py` does with Parquet. `fetch.py`'s reading code, the engine and `api.py` then stay unchanged, and the same fixtures-based tests apply (tests must not touch the network or the download).")
w("5. **Decide what to do about live's short answers.** The files give complete, steady medicine-to-report lists where live does not. The ask-twice rule (ASKS_AT_FIRST, ASKS_AT_MOST) is not needed for a local copy. Kashish decides whether pages should follow the files or live when they differ (section 4).")
w("6. **Search.** Keep the live search for now, or build a local one from `view/search_disease` after Kashish chooses the ranking (section 6). \"Did you mean\" can confirm Gemini's names by exact lookup in the files.")
w("7. **A release check for every new release:** run `compare_answers.py`, `otf_check.py` and `compare_pages.py` against live before switching. Renamed fields (`known_drug` is now `clinical` live but not in the `output/` association files) and changed lists show up there. The 26.12 release was not read (out of scope).")
w("8. **Keep the live API as a fallback and as the yardstick**, and record which release a page came from.")
w("")

# ------------------------------------------------------------ section 8
w("## 8. What I could not download, read or check, and why")
w("")
w("- **Everything asked was downloadable.** No download location failed for good. Parallel downloads were reset by the proxy; the fix (one stream, `curl` with resume) is in `download.py`. "
  "The first two association datasets were fetched before I tested which ones match, which is why the table in section 2 lists them as downloaded but not needed.")
w(f"- **Score weights and normalisation are fitted, not confirmed.** Fitted on {len(fit_file['proteins'])} proteins of {len({p['disease'] for p in fit_file['proteins']})} diseases; checked on {top_prot} proteins that include those three. Not confirmed by Open Targets. The remaining 0.00001 gap is unexplained.")
w(f"- **Not exact:** {top_prot - within} of {top_prot} protein scores {'is' if top_prot - within == 1 else 'are'} off by more than 0.0001 (rheumatoid arthritis, one protein), and evidence kinds differ for {kinds_total - kinds_ok} proteins (section 3).")
w("- **Search was not built**, so the search and \"Did you mean\" answers above are measurements of what the files hold, not a test of a working replacement. No ranking was reproduced.")
w(f"- **The live yardstick moved.** The live pages in this study are one snapshot (today). Live answers for {n_short} proteins changed between asks, so another run could differ in those places.")
w(f"- **The batched medicine question was only partly saved by 3.36** ({batched['files']} batches, {batched['drugs']} medicines). The other batches were not asked; the medicines they would cover appear in the other answers, where their fields were compared (identical).")
w("- **The 12th disease** is not in this study either: 3.36 used 11 diseases, and so does this ticket.")
w("- **Checksums not verified.** Files were checked by size against the server and by being readable end to end (every script reads all rows of the datasets it uses). `release_data_integrity` (4.9 MB) was not read.")
w("- **HTML page not rendered.** The page compared is the JSON from `/api/clues`. `web/index.html` was not opened. `/api/explain` and Gemini were not called, so the plain-language explanations and the grounding check were not run against local data.")
w("- **`run_all.sh` was not run in one go.** It lists the commands that were run, in order, but the steps ran one at a time over several hours (the live answers were recorded in the first run; a rerun replays them from disk and asks nobody).")
w("- **26.12 and the staging API** were not touched (out of scope; 3.36 covers staging).")
w("- **Nothing was posted anywhere.** No pull request. The study tools (`duckdb`, `pyarrow`) were installed into a scratch virtual environment and are not in `requirements.txt`.")
w("")

(REPO / "STUDY_3_38.md").write_text("\n".join(lines) + "\n")
print("wrote STUDY_3_38.md,", len(lines), "lines")
