"""Builds STAGING_REPORT.md from the saved files and analysis.json. Numbers come from data."""
import json
import pathlib
import sys
from collections import Counter

FX = pathlib.Path("/home/user/moonlight/fixtures/staging_3_36")
SC = pathlib.Path(sys.argv[1])
A = json.loads((SC / "analysis.json").read_text())
diseases = json.loads((FX / "diseases.json").read_text())
dname = {d["id"]: d["name"] for d in diseases}
proteins_for = json.loads((FX / "proteins_used.json").read_text())


def J(p):
    return json.loads((FX / p).read_text())


def esc(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


# ---- counts of saved requests ----
def n_files(sub):
    return len(list((FX / sub).rglob("*.json"))) if (FX / sub).exists() else 0


n_live = n_files("live")
n_stag = n_files("staging")
n_var = n_files("extra_variants")
n_nf = n_files("extra_notfound")
n_pg = n_files("extra_paged")
n_in = n_files("extra_introspection")
total_sent = n_live + n_stag + n_var + n_nf + n_pg + n_in

import math
non200 = 0
all_files = 0
for f in FX.rglob("*.json"):
    try:
        r = json.loads(f.read_text())
    except ValueError:
        continue
    if isinstance(r, dict) and "http_status" in r:
        all_files += 1
        if r["http_status"] != 200:
            non200 += 1
n_med = len(J("medicines_used.json"))
n_batches = math.ceil(n_med / 40)
asks_same = all(x["ask1_equals_ask2"] for x in A["second_asks"])
ver_live = J("live/version/version.json")["answer"]["data"]["meta"]["dataVersion"]
ver_stag_orig = J("staging/version/version.json")["answer"]
ver_stag = J("extra_variants/staging/version/version.json")["answer"]["data"]["meta"]["dataVersion"]

recs = A["records"]
by = {(r["kind"], r["name"]): r for r in recs}
rp = {n: {(x["kind"], x["name"]): x for x in A["replay_" + n]}
      for n in ("live_as_is", "staging_as_is", "staging_version_bypassed")}


def rows_text(kind, rows):
    if rows is None:
        return ""
    if kind == "search":
        return f"{rows['hits']} hits (total {rows['total']})"
    if kind == "disease":
        return f"{rows['disease']} record"
    if kind == "family":
        return f"{rows['parents']} parents, {rows['children']} children"
    if kind == "targets":
        return f"{rows['rows']} rows (count {rows['count']})"
    if kind in ("disease_drugs", "target_drugs"):
        return f"{rows['rows']} rows (count {rows['count']})"
    if kind == "batched_drugs":
        return f"{rows['found']} of {rows['aliases']} medicines found"
    if kind == "version":
        return f"{rows['year']}.{rows['month']}" + (f" iteration {rows['iteration']}" if rows.get("iteration") else "")
    return ""


def result_text(kind, side_rec):
    t = side_rec["status"]
    if side_rec["errors"]:
        msgs = sorted({e["message"] for e in side_rec["errors"]})
        t += ": " + "; ".join(msgs)
    else:
        t += " - " + rows_text(kind, side_rec["rows"])
    return t


def fails(kind, name):
    key = (kind, name.replace(".ask1", ""))
    key2 = (kind, name)
    r = rp["staging_as_is"].get(key2) or rp["staging_as_is"].get(key)
    return r


def replay_for(kind, name, which):
    base = name.replace(".ask1", "")
    return rp[which].get((kind, base)) or rp[which].get((kind, name))


out = []
w = out.append

w("# STAGING_REPORT.md: Moonlight's questions on Open Targets staging (ticket 3.36)")
w("")
w(f"Written 2026-11-29 from `main` at b568d5c. Nothing in `moonlight/`, `web/` or `tests/` was changed. "
  f"No pull request. Every number below was computed from the saved requests and answers in "
  f"`fixtures/staging_3_36/` ({total_sent} saved request/answer files).")
w("")
w("Plain-language answer: **yes, Moonlight would break on the new API, and in one place it would not "
  "even notice.** Three renamed fields make staging reject Moonlight's questions outright (Moonlight "
  "stops with `FetchError`). A fourth change is silent: staging now returns only the first 10 "
  "medicines of a list unless `page` is asked for.")
w("")

# ---- headline numbers ----
as_is = A["replay_staging_as_is"]
as_is_raised = [x for x in as_is if x["outcome"] == "raised"]
as_is_types = Counter((x.get("error_type"), x.get("is_FetchError")) for x in as_is_raised)
bypass = A["replay_staging_version_bypassed"]
bypass_raised = [x for x in bypass if x["outcome"] == "raised"]
bypass_ok = [x for x in bypass if x["outcome"] == "ok"]
live_ctl = A["replay_live_as_is"]
live_ctl_ok = [x for x in live_ctl if x["outcome"] == "ok"]
unmasked_total = len(as_is)

w("## 1. Headline findings")
w("")
w(f"1. **Data version.** Live reports {ver_live['year']}.{ver_live['month']}; staging reports "
  f"{ver_stag['year']}.{ver_stag['month']} (revision `{ver_stag['revision']}`). Staging does carry 26.12 data.")
w(f"2. **Every one of Moonlight's calls fails today on staging.** Offline replay of `fetch.py`'s own reading "
  f"code over all {unmasked_total} saved staging answers: {len(as_is_raised)} raise an error, of which "
  f"{sum(v for (t, f), v in as_is_types.items() if f)} are `FetchError` and "
  f"{sum(v for (t, f), v in as_is_types.items() if not f)} are any other kind. Reason: `data_version()` "
  f"asks for `meta.dataVersion.iteration`, and staging has no such field (it has `revision`). This step "
  f"runs before every question, so it hides everything behind it.")
w(f"3. **With the version step bypassed** (to see each question's own behaviour): "
  f"{len(bypass_raised)} of {len(bypass)} still raise `FetchError`: "
  + ", ".join(f"{k} ({v})" for k, v in sorted(Counter(x['kind'] for x in bypass_raised).items()))
  + f". Only {', '.join(sorted(set(x['kind'] for x in bypass_ok)))} read fine "
  f"({len(bypass_ok)} calls; the single `version` call only 'passes' because the replay pre-sets the version).")
w("4. **Staging rejects whole questions, with no data.** Not one answer came with both data and errors "
  f"({sum(1 for r in recs for s in ('live','staging') if r[s]['data_with_errors'])} found). "
  "The errors are validation errors, so `data` is `null` every time; the `FetchError` rule is not what hurts, "
  "the missing fields are.")
w("5. **Silent change, not in 4512:** `drugAndClinicalCandidates` now takes `page`, **default "
  "`{index: 0, size: 10}`**, and a default `sort`. Without `page` staging returns 10 rows whatever the count. "
  "Moonlight sends no `page`, so it would see 10 medicines where live gives hundreds. Details in section 6.")
w("6. **Complexity limit:** staging refuses with `Query is too complex.` for a large page "
  "(target-drugs question at page size 1000; disease-drugs question at 100000). See section 5.")
gain = sum(len(x["gained"]) for x in A["approved_w100"])
lose = sum(len(x["lost"]) for x in A["approved_w100"])
nodiff = [x["name"] for x in A["approved_w100"] if not x["gained"] and not x["lost"] and not x["same_name_different_forms"]]
w(f"7. **Approved lists** (section 7, adapted and paged question, so not Moonlight's own; corrected to page `drugWarnings` at 100): across the 11 diseases "
  f"{gain} medicines gained and {lose} lost on staging. No difference at all for: {', '.join(nodiff) if nodiff else 'none'}. "
  f"Live is 26.09 and staging is 26.12, so some of this is plain new data. Paging the warnings moved "
  f"{len(A['w100_moved'])} medicines between Approved and left out.")
w("8. **Warnings are cut at 10 too** (change 7 in section 6): `drugWarnings` has the same default page.")
w("")

# ---- scope notes ----
w("## 2. How this was run, and where I departed from the ticket")
w("")
w(f"- **11 diseases, not 12.** `fixtures/old_withdrawn_flag/` holds 9 diseases and one of them is "
  f"`MONDO_0005148` (type 2 diabetes), which the ticket adds again. So there are 11 distinct diseases: "
  + ", ".join(f"{d['name']} ({d['id']})" for d in diseases) + ". I did not invent a twelfth. "
  "Say which one you want added and I will run it.")
w("- **Query texts are taken from `fetch.py` unchanged** (imported, not retyped): version, search, disease, family, "
  "targets, target-drugs, disease-drugs, and the batched many-medicines question built by `fetch_drug_facts` "
  "itself. Search was typed with each disease's name; targets with size 25 (`TOP_TARGETS`); disease-drugs asked "
  f"twice, as `fetch.py` asks it (the two asks were identical on both sides: {'yes' if asks_same else 'NO'}).")
w("- **One request at a time, 1.5 s pause after each**, a plain `User-Agent: moonlight-staging-check`. "
  f"Of {all_files} saved calls, {non200} had an HTTP status other than 200. The stop rule (4 refusals in a row) "
  + ("was never reached." if non200 < 4 else "may have been reached; check the files."))
nprot = len(proteins_for)
w(f"- **Proteins and medicines.** The 11 pages need {nprot} distinct proteins (top 25 per disease, union of both "
  f"sides) and the batched question would cover {n_med} medicines in {n_batches} batches of up to 40. "
  f"Because staging checks a question's words before looking at the protein or medicine, and the first answer "
  f"was a validation failure, I did **not** send {nprot} identical failing requests. I asked the top protein of each "
  f"disease page, plus the first protein in the list ({len(list((FX/'staging'/'target_drugs').glob('*.json')))} proteins in all) and the first and last batch "
  "(2 of 63) on both sides. Full lists are in `proteins_used.json` and `medicines_used.json`. "
  "No medicines are listed for these diseases in `moonlight/disease_search.sqlite`, so no page asks the "
  "batched question today; the batch ids are the medicines on the 11 live and staging Approved-list answers.")
w("- **Extra probes, clearly not Moonlight's own text** (in separate folders, so they can't be mistaken):")
w("  - `extra_introspection/`: schema questions about `Version`, `Drug`, `DrugWarning(Page)`, `TargetAssociation`, "
  "`Disease`, `Target`, on both sides.")
w("  - `extra_variants/`: Moonlight's text with only `drugWarnings { warningType }` -> `drugWarnings { rows { warningType } }` "
  "and `datatypeScores { id score }` -> `datasourceScores { id score }`, plus a version question with `revision`. "
  "These show what is *behind* the rejected questions.")
w("  - `extra_paged/`: the variant plus `drugAndClinicalCandidates(page: {index: 0, size: N})`; and "
  "`extra_paged/staging/disease_drugs_warnings100/`, the disease-drugs question with `drugWarnings(page: {index: 0, size: 100}) { count rows { warningType } }` "
  "on every drug, parent and child form, fetched 100 rows at a time (section 7).")
w("  - `extra_introspection/staging/`: also `full_schema.json` and `full_schema_second_request.json` (full schema, two slightly different requests), "
  "`associationDatasources.json`, `drug_warnings_paged.json`, `drug_warnings_default_diclofenac.json`.")
w("  - `extra_notfound/`: unknown disease, unknown target, a target with no medicines, an unknown medicine id "
  "(4512 says some calls now return an Error when not found).")
w(f"- Saved files: live {n_live}, staging {n_stag}, variants {n_var}, not-found {n_nf}, paged {n_pg}, introspection {n_in}.")
w("")

# ---- data versions ----
w("## 3. Data versions (`meta { dataVersion }`)")
w("")
w("| Side | Answer saved in | Version |")
w("|---|---|---|")
w(f"| live | `live/version/version.json` | year {ver_live['year']}, month {ver_live['month']}, iteration `{ver_live['iteration']}` -> {ver_live['year']}.{ver_live['month']} |")
w(f"| staging, Moonlight's own text | `staging/version/version.json` | **refused**: {esc(ver_stag_orig['errors'][0]['message'])} |")
w(f"| staging, adapted text | `extra_variants/staging/version/version.json` | year {ver_stag['year']}, month {ver_stag['month']}, revision `{ver_stag['revision']}` -> {ver_stag['year']}.{ver_stag['month']} |")
w("")
w("So live and staging are **different data releases** (26.09 and 26.12). Any difference in counts or "
  "medicine lists below can be a real data change as well as an API change. This report cannot tell the two apart.")
w("")

# ---- main table ----
w("## 4. The table: query, disease, live result, staging result, would Moonlight fail today?")
w("")
w("*Would Moonlight fail today* = `fetch.py`'s own reading code, run offline on the saved staging answer, raised an "
  "error (replay file results are in `replay_results.json`). The last column asks the same with the version step "
  "bypassed, to show each question's own fault.")
w("")
w("| Query | Disease (or protein, then the pages needing it) | Live result | Staging result | Fails today? | Fails with version step bypassed? |")
w("|---|---|---|---|---|---|")


def yes_no(r):
    if r is None:
        return "not run"
    if r["outcome"] == "raised":
        return "yes (" + r["error_type"] + ")"
    if r["outcome"] == "ok":
        return "no"
    return "not run"


order = [("version", ["version"]),
         ("search", [d["id"] for d in diseases]),
         ("disease", [d["id"] for d in diseases]),
         ("family", [d["id"] for d in diseases]),
         ("targets", [d["id"] for d in diseases]),
         ("disease_drugs", [d["id"] + ".ask1" for d in diseases]),
         ("target_drugs", sorted(p.stem for p in (FX / "staging" / "target_drugs").glob("*.json"))),
         ("batched_drugs", ["batch_000", "batch_062"])]
label = {"version": "DataVersion", "search": "DiseaseSearch", "disease": "DiseaseRecord",
         "family": "DiseaseFamily", "targets": "AssociatedTargets", "disease_drugs": "DiseaseDrugs",
         "target_drugs": "TargetDrugs", "batched_drugs": "Drugs (batched, 40 aliases)"}
for kind, names in order:
    for name in names:
        r = by[(kind, name)]
        if kind == "target_drugs":
            who = f"{name} (pages: " + ", ".join(proteins_for[name]) + ")"
        elif kind == "batched_drugs":
            who = f"{name}: all 11 (medicines from the Approved-list answers)"
        elif kind == "version":
            who = "-"
        else:
            did = name.replace(".ask1", "")
            who = f"{dname[did]} ({did})"
        a = replay_for(kind, name, "staging_as_is")
        b = replay_for(kind, name, "staging_version_bypassed")
        if kind == "version":
            b = {"outcome": "ok"}  # the bypass sets the version by hand, so this cell is not a test
            bcell = "n/a (bypassed)"
        else:
            bcell = yes_no(b)
        w(f"| {label[kind]} | {esc(who)} | {esc(result_text(kind, r['live']))} | "
          f"{esc(result_text(kind, r['staging']))} | {yes_no(a)} | {bcell} |")
w("")
w("Control: the same offline replay on the saved **live** answers gives "
  f"{len(live_ctl_ok)} of {len(live_ctl)} calls fine and "
  f"{len(live_ctl) - len(live_ctl_ok)} errors, so the replay itself is sound.")
w("")
w("Rows counted per side are in the cells above (the `rows` figures are read straight from each saved answer). "
  "Where staging rejected the question, the row counts come from the adapted question, in section 6.")
w("")

# ---- errors verbatim ----
w("## 5. Errors, word for word")
w("")
w("Validation errors carry no `path`; they carry `locations` (line and column in the question text). "
  "Each is shown exactly as saved. 'Saved answers' = how many saved staging answers hold it. "
  "No answer was a refusal for size, depth or complexity **in Moonlight's own questions**; the "
  "`Query is too complex.` refusals below came only from my paged probes.")
w("")
w("| Query | First error entry (verbatim) | Error entries in total | Saved answers holding it |")
w("|---|---|---|---|")
groups = {}
for r in recs:
    errs = r["staging"]["errors"]
    for msg in sorted({e["message"] for e in errs}):
        g = groups.setdefault((r["kind"], msg), {"example": next(e for e in errs if e["message"] == msg),
                                                 "entries": 0, "records": 0})
        g["entries"] += sum(1 for e in errs if e["message"] == msg)
        g["records"] += 1
for (kind, msg), g in sorted(groups.items()):
    w(f"| {label[kind]} | `{esc(json.dumps(g['example'], sort_keys=True))}` | {g['entries']} | {g['records']} |")
w("")
w("The batched question gets one entry per place `warningType` appears in the 40 aliases, all with the same message.")
w("")
w("Live: " + ("no errors entries in any live answer." if not any(r["live"]["errors"] for r in recs)
              else "errors present (see saved files)."))
w("")
sp = sorted((FX / "extra_paged" / "staging" / "size_probe").glob("*.json")) + sorted((FX / "extra_paged" / "staging" / "disease_drugs_warnings100").glob("*REFUSED*.json"))
w("Size and complexity refusals seen in the paged probes (`extra_paged/staging/size_probe/` and `.../disease_drugs`, `.../target_drugs`):")
w("")
w("| Question | Page size | Result | File |")
w("|---|---|---|---|")
for f in sp:
    rec = json.loads(f.read_text())
    a = rec["answer"]
    errs = a.get("errors") or []
    res = ("refused: " + "; ".join(e["message"] for e in errs)) if errs else \
        "answered: " + str(len(((a["data"].get("target") or a["data"].get("disease"))["drugAndClinicalCandidates"]["rows"]))) + " rows"
    q = "TargetDrugs" if "target(" in rec["request"]["query"] else "DiseaseDrugs"
    ws = f" (warnings page {rec['warnings_page_size']})" if rec.get("warnings_page_size") else ""
    w(f"| {q} | {rec['page_size']}{ws} | {res} | `{f.relative_to(FX)}` |")
w("")
w("Medicine rows 1000 together with warnings 100: refused for the disease-drugs question; rows 100 with warnings 100: accepted. "
  "Between 500 (works) and 1000 (refused) for the target-drugs question; at least 1000 (works) and below 100000 "
  "(refused) for the disease-drugs question. The exact limit was not searched for (politeness).")
w("")

# ---- differences ----
w("## 6. Differences found, and whether issue 4512 names them")
w("")
w("Issue 4512 (\"List of breaking changes from the API rewrite\") was read by a helper agent through its public page; "
  "I am relaying its summary, not the page itself. It names four changes: `Variant.chromsome` string -> `Chromosome` enum; "
  "`ProteinCodingCoordinate` -> `ProteinCodingCoordinates`; clinical indications now return an Error when not found "
  "(for `Drug.indications` and `Disease.drugAndClinicalCandidates`); `ClinRepDrugListItem` -> `ClinicalReportDrugListItem`. "
  "It links only the parent issue 4355 and does not mention 4612 or 4764. Moonlight asks for none of the first, second "
  "or fourth. Issues 4612 and 4764 were not read.")
w("")
w("| # | Difference | Evidence (saved file) | In 4512? |")
w("|---|---|---|---|")
w("| 1 | `Version.iteration` is gone; staging's `Version` has `year`, `month`, `revision` (all non-null strings). "
  "Moonlight's version question is rejected, so `data_version()` raises `FetchError` before any other call. "
  "On live `iteration` is `null` and Moonlight's version string is `26.09`. | `staging/version/version.json`, `extra_introspection/staging/Version.json` | **No** |")
w("| 2 | `TargetAssociation.datatypeScores` is gone (staging has `score`, `datasourceScores`, `target`). "
  "The targets question is rejected. Moonlight reads `datatypeScores` for each protein's evidence bars. "
  "Adapted to `datasourceScores`, it answers; whether the two carry the same meaning was not checked. | "
  "`staging/targets/*.json`, `extra_introspection/staging/TargetAssociation.json` | **No** |")
w("| 3 | `drugWarnings` changed from a list of `{warningType}` to a page `{count, rows}` (type list -> object) on the "
  "drug, its parent and its child molecules. The disease-drugs, target-drugs and batched questions are rejected. "
  "Moonlight's withdrawal rule reads these warnings. | `staging/disease_drugs/*.json`, `extra_introspection/staging/DrugWarningPage.json` | **No** |")
w("| 4 | **Silent 10-row cut.** `Disease.drugAndClinicalCandidates` and `Target.drugAndClinicalCandidates` now take "
  "`page` (default `{index: 0, size: 10}`) and `sort`; live takes no arguments and returns every row. "
  "On the adapted question without `page`, staging gave 10 rows for each of the 11 diseases where the count was far larger "
  "(table below). Moonlight would not see an error. | `extra_variants/staging/disease_drugs/*.json`, "
  "`extra_introspection/staging/args_Disease.json` | **No** |")
w("| 5 | `Query is too complex.` refusal for large page sizes (section 5). Moonlight would have to page, in small pages. | "
  "`extra_paged/staging/size_probe/` | **No** |")
w("| 6 | Default `sort` on staging lists (`MAX_CLINICAL_STAGE`, then `CLINICAL_REPORT_COUNT`, descending). "
  "Row order differs from live. Moonlight keeps \"the order Open Targets first mentions them\". | "
  "`extra_introspection/staging/args_Disease.json` | **No** |")
dwp = J("extra_introspection/staging/drug_warnings_paged.json")["answer"]["data"]
dwd = J("extra_introspection/staging/drug_warnings_default_diclofenac.json")["answer"]["data"]["d"]["drugWarnings"]
w("| 7 | **Silent 10-row cut on warnings too.** `Drug.drugWarnings` takes `page` (default `{index: 0, size: 10}`) "
  f"and returns `{{count, rows}}`. Diclofenac with no page: count {dwd['count']}, {len(dwd['rows'])} rows. "
  "The eight drugs whose warning lists were exactly 10 rows long in the saved staging answers are tabulated just below. | "
  "`extra_introspection/staging/drug_warnings_default_diclofenac.json`, `drug_warnings_paged.json`, `full_schema_second_request.json` | **No** |")
w("| 8 | Not-found behaviour: unknown disease, unknown target, a target with no medicines, and an unknown medicine id "
  "all gave `null` or empty rows with **no error**, same as live. 4512's \"Error when not found\" did **not** "
  "show up in these four cases (other `indications` cases were not tried). | `extra_notfound/` | Named, but not reproduced |")
w("")
w("Change 7 in detail: the eight drugs, each asked with `drugWarnings(page: {index: 0, size: 100})` in one request "
  "(`drug_warnings_paged.json`; page size 100 was accepted on the first try, 50 was never needed). "
  "Their ids were found by scanning the saved staging answers for warning lists of exactly 10 rows.")
w("")
w("| Drug | Id | Warnings (`count`) | Rows returned at page 100 | Rows in the earlier saved answer | Cut off by the default page? |")
w("|---|---|---|---|---|---|")
for i in range(8):
    node = dwp[f"d{i}"]
    c = node["drugWarnings"]["count"]
    w(f"| {node['name']} | {node['id']} | {c} | {len(node['drugWarnings']['rows'])} | 10 | {'yes, ' + str(c - 10) + ' hidden' if c > 10 else 'no, exactly 10'} |")
w("")
sigs = A["sig"]
w("### Field-level comparison of the answered questions (live vs staging, same text)")
w("")
for k in ("search", "disease", "family"):
    s = sigs[k]
    w(f"- **{label[k]}**: fields missing in staging: {len(s['missing_in_staging'])}; new in staging: "
      f"{len(s['new_in_staging'])}; type changed: {len(s['type_changed'])}.")
w("")
vd = A["value_diffs_answered"]
same_n = sum(1 for x in vd if x["same"])
w(f"Values: of {len(vd)} (query, disease) pairs for search, disease and family, {same_n} are byte-identical. "
  "The rest differ like this (details per disease in the saved files):")
w("")
w("| Query | Disease | What differs |")
w("|---|---|---|")
for x in vd:
    if x["same"]:
        continue
    if x["kind"] == "search":
        bits = []
        if not x["same_ids_same_order"]:
            bits.append("hits in a different order or a different set")
        if x["total"][0] != x["total"][1]:
            bits.append(f"total {x['total'][0]} live vs {x['total'][1]} staging")
        c = Counter(n[0] for n in x["notes"])
        for k2, v in sorted(c.items()):
            bits.append(f"{v} hit(s): {k2}")
        w(f"| Search | {esc(dname[x['disease']])} | " + "; ".join(bits) + " |")
    else:
        bits = []
        for k2 in ("parents", "children"):
            if k2 in x["diff_keys"]:
                bits.append(f"{k2}: " + ("same set, different order" if x[k2 + "_set_equal"] else "different set"))
        w(f"| Family | {esc(dname[x['disease']])} | " + "; ".join(bits) + " |")
w("")
w("Moonlight's search sorts and filters hits itself; the order and category-order differences are listed here "
  "for completeness, they are probably harmless but were not tested end to end.")
w("")

w("### Disease and target medicine lists: rows returned (adapted question, no `page`, and with a large `page`)")
w("")
w("| Question | Subject | Live rows (count) | Staging, default page: rows (count) | Staging, large page: rows (count) | Medicine ids only on live | Only on staging |")
w("|---|---|---|---|---|---|---|")
for x in A["row_level_variant"]:
    if x["kind"] == "targets":
        continue
    w(f"| {label[x['kind']]} | {x['name'].replace('.ask1','')} | {x['rows'][0]} ({x['count'][0]}) | "
      f"{x['rows'][1]} ({x['count'][1]}) | {x['paged_rows']} ({x['paged_count']}) | "
      f"{len(x['paged_only_live'])} | {len(x['paged_only_staging'])} |")
w("")
w("The last two columns compare live with the large-page staging answer. They mix API change with the 26.09 -> 26.12 data change. "
  "Clinical-report counts per medicine also differ (many rows have fewer reports on staging, some have more). "
  "I looked for a hidden cap on `clinicalReports` and found none (counts reach the hundreds on both sides), so I treat "
  "this as a data difference, cause not proven.")
w("")
w("### Associated targets (adapted question)")
w("")
w("| Disease | Count live / staging | Same 25 proteins in the same order? | Proteins only on live | Only on staging | Score differences among shared rows |")
w("|---|---|---|---|---|---|")
for x in A["row_level_variant"]:
    if x["kind"] != "targets":
        continue
    w(f"| {dname[x['name']]} | {x['count'][0]} / {x['count'][1]} | {'yes' if x['ids_same_order'] else 'no'} | "
      f"{len(x['only_live'])} | {len(x['only_staging'])} | {x['score_diffs']} |")
w("")

# ---- Approved ----
w("## 7. Approved lists, live against staging: medicines gained and lost")
w("")
w("**Correction:** the first version of this section used the default warnings page (`{index: 0, size: 10}`) and has been corrected; "
  "its numbers are kept below, marked \"default warnings page\".")
w("")
W = A["approved_w100"]
w("How it was made, so you can judge it: live = `fetch_approved` run offline on the saved live answer. "
  "Staging = `fetch_approved` run offline on the saved staging answer of the **adapted** question, with `drugWarnings` "
  "paged at 100 on every drug, parent and child form, and the medicine rows paged 100 at a time "
  "(`extra_paged/staging/disease_drugs_warnings100/`), with `drugWarnings` turned back into the old list shape so the reader can run. "
  "Rows and warnings at page size 1000 and 100 together were refused as too complex (the two `_REFUSED` files in that folder; "
  "I stopped after two refusals), so rows are fetched 100 at a time. "
  "Both go through Moonlight's real rules (withdrawal, salt forms, regulator records). "
  "Differences include the 26.09 -> 26.12 data change; they are not all API changes. "
  "**On the unmodified Moonlight question staging gives no Approved list at all.**")
w("")
w("| Disease | Approved on live | Staging, default warnings page | Staging, warnings paged at 100 | Gained | Lost | Same medicine, different forms |")
w("|---|---|---|---|---|---|---|")
for x in W:
    w(f"| {x['name']} ({x['disease']}) | {x['live_count']} | {x['staging_default_warnings_count']} | {x['staging_count']} | "
      f"{len(x['gained'])} | {len(x['lost'])} | {len(x['same_name_different_forms'])} |")
w("")
same_lists = all(o["gained"] == n["gained"] and o["lost"] == n["lost"] and o["same_name_different_forms"] == n["same_name_different_forms"]
                 for o, n in zip(A["approved"], W))
w(f"The gained, lost and different-forms lists of the default-warnings-page version are identical to the corrected ones: "
  f"{'yes, for all 11 diseases' if same_lists else 'NO, see the saved analysis'}.")
w("")
moved = A["w100_moved"]
chk = A["w100_checks"]
w("### Did any medicine move between Approved and left out because of the change?")
w("")
if not moved:
    w("**No.** With `drugWarnings` paged at 100, the Approved list is the same as with the default warnings page for all 11 diseases, "
      "and the list of families withdrawn in any country is the same too.")
else:
    w("**Yes.** These medicines moved:")
    w("")
    w("| Disease | Medicine | Ids | Direction | First withdrawal seen beyond warning row 10 (role, id, name, warning count) |")
    w("|---|---|---|---|---|")
    for m in moved:
        w(f"| {m['name']} | {m['medicine']} | {', '.join(sorted(set(m['ids'])))} | {m['direction']} | {esc(m['first_withdrawal_seen_beyond_row_10'])} |")
w("")
w("Why nothing moved: only the warning lists longer than 10 rows could differ, and only a `Withdrawn` warning in a hidden row could change a decision. "
  "Across the 11 diseases these are the warning lists longer than 10 (the corrected answers have every list complete: `count` equals the rows returned, none over 100):")
w("")
w("| Disease | Drug, parent or child with more than 10 warnings (id, role, name, count) |")
w("|---|---|")
for c in chk:
    if c["hidden_nodes"]:
        w(f"| {dname[c['disease']]} | " + "; ".join(f"{i} ({r}) {n}: {k}" for i, r, n, k in c["hidden_nodes"]) + " |")
if not any(c["hidden_nodes"] for c in chk):
    w("| (none) | |")
w("")
w("| Disease | Row pages (100 each) | Rows / count | Same medicines as the earlier large-page answer? | Families withdrawn, default / paged | Approved list identical? |")
w("|---|---|---|---|---|---|")
for c in chk:
    w(f"| {dname[c['disease']]} | {c['pages']} | {c['rows']} / {c['count']} | {'yes' if c['same_medicine_ids_as_old_paged'] else 'NO'} | "
      f"{c['withdrawn_families_before']} / {c['withdrawn_families_after']} | {'yes' if c['approved_list_same_before_and_after'] else 'NO'} |")
w("")
w("Medicines gained (on staging, not on live) and lost (on live, not on staging), by name and Open Targets id "
  "(the family id and its form ids, sorted):")
w("")
for x in W:
    w(f"### {x['name']} ({x['disease']})")
    w("")
    if not x["gained"] and not x["lost"] and not x["same_name_different_forms"]:
        w("No difference.")
        w("")
        continue
    w("- **Gained:** " + ("none" if not x["gained"] else "; ".join(
        f"{n} ({', '.join(sorted(set(ids)))})" for n, ids in x["gained"])))
    w("- **Lost:** " + ("none" if not x["lost"] else "; ".join(
        f"{n} ({', '.join(sorted(set(ids)))})" for n, ids in x["lost"])))
    if x["same_name_different_forms"]:
        w("- **Same name, different form ids:** " + "; ".join(
            f"{n} (live {', '.join(sorted(set(a)))} / staging {', '.join(sorted(set(b)))})"
            for n, a, b in x["same_name_different_forms"]))
    w("")

w("Before Moonlight's own rules (rows whose own stage for the disease is `APPROVAL`, by medicine id), the same comparison gives:")
w("")
w("| Disease | Live rows | Staging rows | Gained (id name) | Lost (id name) |")
w("|---|---|---|---|---|")
for x in A["raw_approved_rows"]:
    g = "; ".join(f"{i} {n}" for i, n in x["gained"]) or "none"
    l = "; ".join(f"{i} {n}" for i, n in x["lost"]) or "none"
    w(f"| {dname[x['disease']]} | {x['live_rows']} | {x['staging_rows']} | {esc(g)} | {esc(l)} |")
w("")

# ---- not run ----
w("## 8. What I could not run, and why")
w("")
w("- **Moonlight's own text on staging beyond the first failure.** Staging validates the whole question first, so "
  "nothing behind the rejected fields (`iteration`, `datatypeScores`, `warningType`) could be observed with Moonlight's "
  "own words. The adapted variants stand in; they are my guess at the new shape, not Moonlight's question.")
w(f"- **All {nprot} proteins and all {n_batches} batches on staging.** Not sent, to be polite, because the answer is the same "
  "validation error whatever the protein or medicine. One protein per disease page, and batches 0 and 62, were sent on both sides.")
w("- **A twelfth disease** (see section 2).")
w("- **Warning lists beyond 100.** None seen in the corrected answers (every `count` equals the rows returned), so one page of 100 was enough; only page index 0 of warnings was asked.")
w("- **Target-drugs and batched questions with paged warnings.** Only the disease-drugs question was re-run with paged warnings; the others are rejected as written and were not needed for the Approved-list comparison.")
w("- **The second ask of the target-drugs and batched questions.** `fetch.py` asks these twice (a third time if they differ); "
  f"I asked them once. The disease-drugs question was asked twice on both sides; identical asks: {'yes' if asks_same else 'NO'}. "
  "Because staging is rejecting these questions, `AnswersDisagree` could not be exercised on staging at all.")
w("- **Moonlight's reading code on the adapted answers.** Not run as-is: `drugWarnings` is a different shape, so it would "
  "fail. I reshaped it only for the Approved comparison in section 7.")
w("- **Reading the other 4512 items and issues 4612 and 4764.** Only 4512's page text was read, by a helper agent. The "
  "`Variant`, `ProteinCodingCoordinate` and `ClinRepDrugListItem` changes do not touch Moonlight's questions.")
w("- **The `indications` Error-when-not-found case beyond the four not-found probes**, and any case that needs a medicine "
  "with no indications.")
w("- **The exact page-size limit**, and whether paging past the first page works the same (only index 0 was used).")
w("- **Whether staging's `datasourceScores` means what `datatypeScores` meant.** Not compared.")
w("- **Anything about the web page or Gemini.** Out of scope.")
w("")
w("## 9. Files")
w("")
w("- `fixtures/staging_3_36/{live,staging}/<question>/<name>.json`: each file holds the request (text and variables), the HTTP status, the answer. "
  "Moonlight's own questions only.")
w("- `fixtures/staging_3_36/extra_*`: my extra probes (section 2).")
w("- `fixtures/staging_3_36/diseases.json`, `proteins_used.json`, `medicines_used.json`: the lists used.")
w("- `fixtures/staging_3_36/replay_results.json`: the offline replay of `fetch.py`'s reading code (control on live, staging as is, staging with the version step bypassed).")
w("- `fixtures/staging_3_36/analysis.json`: the computed comparisons the tables above are built from.")
w("- `fixtures/staging_3_36/tools/`: the scripts that made and analysed these files (`probe.py`, `intro.py`, `intro2.py`, `variants.py`, `notfound.py`, `paged.py`, `paged_warnings.py`, `paged_warnings2.py`, `replay.py`, `analyze.py`, `analyze2.py`, `gen_report.py`). "
  "They keep this session's scratch paths in them. Three small requests were sent inline and have no script: the size probes below 1000 for the target-drugs question, the re-run of the twelve target-drugs at size 500, and the staging version question with `revision`; each one's request and answer is saved in its folder.")
w("- `scripts/` and `moonlight/` were not touched.")
w("")

pathlib.Path("/home/user/moonlight/STAGING_REPORT.md").write_text("\n".join(out) + "\n")
print("report", len(out), "lines")
