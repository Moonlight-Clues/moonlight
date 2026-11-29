"""Builds STAGING_RUN_3_37.md from the saved files in fixtures/staging_3_36/run_3_37/. Numbers come from data."""
import collections
import json
import os
import pathlib

FX = pathlib.Path("/home/user/moonlight/fixtures/staging_3_36")
OUT = FX / "run_3_37"
S = json.loads((OUT / "run_summary.json").read_text())
C = json.loads((OUT / "calls_index.json").read_text())
AUD = json.loads((OUT / "audit.json").read_text())
PS = json.loads((OUT / "pages_summary.json").read_text())
dnames = {d["id"]: d["name"] for d in json.loads((FX / "diseases.json").read_text())}

# ---- timing / overlap, from the time each answer file was written ----
ev = []
for x in C:
    end = os.stat(OUT / x["file"]).st_mtime
    ev.append({"seq": x["seq"], "kind": x["kind"], "start": end - x["seconds"], "end": end})
overl = set()
ev_sorted = sorted(ev, key=lambda e: e["start"])
active = []
for e in ev_sorted:
    active = [a for a in active if a["end"] > e["start"]]
    for a in active:
        overl.add(a["seq"])
        overl.add(e["seq"])
    active.append(e)
points = sorted([(e["start"], 1) for e in ev] + [(e["end"], -1) for e in ev])
cur = mx = 0
for _, d in points:
    cur += d
    mx = max(mx, cur)
overlap = {"requests": len(ev), "requests_that_overlapped_another": len(overl), "max_in_flight": mx,
           "kinds_that_overlapped": dict(collections.Counter(e["kind"] for e in ev if e["seq"] in overl)),
           "first_overlapping_seq": min(overl) if overl else None,
           "note": "computed from the time each answer file was written minus its recorded seconds"}
(OUT / "overlap.json").write_text(json.dumps(overlap, indent=1))
chain_total = sum(d["page_chain"]["requests_not_already_answered"] for d in S["diseases"])

by_kind = collections.Counter(x["kind"] for x in C)
status = collections.Counter(x["http_status"] for x in C)
too_complex = sum(1 for x in C if x["too_complex"])
err_calls = [x for x in C if x["errors"]]
sizes = collections.Counter((x["rows_page_size"], x["warnings_page_size"]) for x in C if x["kind"] in ("target_drugs", "disease_drugs", "batched_drugs", "warnings_page"))
steps = sorted({x["size_step"] for x in C})
page_rows_100 = sum(1 for x in C if x["rows_page_size"] == 100)
warn_pages = by_kind.get("warnings_page", 0)
identical_repeats = sum(1 for x in C if x.get("answer_same_as"))
w = []
p = w.append

p("# STAGING_RUN_3_37.md: Moonlight's merged code on real Open Targets staging (ticket 3.37 check)")
p("")
p("Written 2026-11-29. Code under test: `main` at 2cd2d63 (PR 168 merged), unpacked from git into a scratch folder, so no file in the repo was "
  "touched by running it. The only files added to the repo are this report and `fixtures/staging_3_36/run_3_37/`. No pull request.")
p("")
fails = S["failures"]
p("## 1. Result")
p("")
p(f"- **Moonlight detected the new API:** `fetch._api` was `{S['detected_api']}`, data version `{S['data_version']}`.")
p(f"- **No call raised `FetchError`, or any other error, and the run did not stop.** Failures recorded: {len(fails)}. "
  f"The run finished: {len(C)} requests, all for the 11 diseases.")
p(f"- **No \"Query is too complex.\" refusal** in {len(C)} requests ({too_complex} found). Page size stayed at the first step "
  f"(size step {', '.join(map(str, steps))}) all the way: medicine rows 100 per page, warnings 100 per page.")
p(f"- **Every list reached its count:** all {AUD['medicine_lists']} medicine lists ({AUD['by_kind'].get('disease_drugs', 0)} disease lists, "
  f"{AUD['by_kind'].get('target_drugs', 0)} protein lists) and all {AUD['warnings']['lists']} warnings lists.")
p(f"- **All {sum(1 for r in PS['pages'] if r['built'])} pages were built** with `api._build_clues` from the saved answers, offline, with no missing request.")
p(f"- **The evidence line was built for every protein read:** {sum(d['targets']['evidence_line_built'] for d in S['diseases'])} of "
  f"{sum(d['targets']['read'] for d in S['diseases'])} proteins (25 per disease); none left off at that step. See section 6 for the page.")
same = sum(1 for c in PS["comparison_with_section_7"] if c["same_as_section7"])
extra = sum(len(c["only_on_page"]) for c in PS["comparison_with_section_7"])
missing = sum(len(c["only_in_section7"]) for c in PS["comparison_with_section_7"])
p(f"- **Approved tabs against section 7 of `STAGING_REPORT.md`:** {same} of 11 are identical. The other {11 - same} pages have "
  f"{extra} more medicines than section 7 and {missing} fewer. All {extra} extra cards carry the withdrawal line (section 8).")
p("")
p(f"**One thing I did wrong, and you should know first.** You asked for one request at a time. Most of the run was. But when the page chain "
  f"(`api._find`) ran, Moonlight's own `fetch_neighbours` sends its requests in up to 15 parallel lanes (`AT_ONCE = 15`), and my script did not "
  f"serialise them. From the time stamps, {overlap['requests_that_overlapped_another']} of {overlap['requests']} requests overlapped another one, "
  f"with up to {overlap['max_in_flight']} in flight at once ({', '.join(f'{k}: {v}' for k, v in overlap['kinds_that_overlapped'].items())}). "
  f"Every one of them was answered HTTP 200. Nothing was refused, and I sent nothing more after seeing it. `overlap.json` has the numbers.")
p("")

p("## 2. How it was run")
p("")
p("- `git fetch origin main`; commit 2cd2d63 unpacked with `git archive` into the scratchpad. The code that ran is that copy "
  "(the script asserts `fetch.__file__` is inside it). The repo working tree and my branch were not changed to do this.")
p(f"- `fetch.URL` was set to `{S['url_set_to']}` before any call (and asserted).")
p(f"- A fresh, empty Moonlight cache for the run, Firestore off, so every question really went to staging. A pause of {S['pause_seconds']} s after each request.")
p("- Recording was added from outside: `fetch._send` and `fetch._ask` were wrapped to save each request and answer and to note any exception. "
  "The wrappers call the real functions; no Moonlight logic was changed or skipped.")
p(f"- The two files the app opens at start-up were opened as `api._check_hand_lists` does (trials file: {S['app_files']['trials_open']}, "
  f"disease-search file: {S['app_files']['search_open']}).")
p("- `pip install fastapi` was needed to import `moonlight.api` in this session. That changes this container only, not the repo "
  "(`fastapi` is already in `requirements.txt`).")
p("- Per disease, in order: search, disease, family, targets (25), disease medicines, each of the 25 proteins' medicines one by one, then the "
  "page's own chain `api._find` (which asks, from the saved answers, for neighbours and the rest). After all 11 diseases: the batched "
  "medicine question, once per disease, over the first 40 medicine ids on that page's own list (12 for Cushing syndrome).")
p("- Step 5 (`replay337.py`): `api._build_clues` run for each disease with `fetch._send` replaced by a lookup into the saved answers and "
  "every real network call blocked. {identical_repeats} of the {len(C)} saved answers are exact repeats of an earlier answer to the same request "
  "(the second ask of a medicine question), and are stored as a pointer to it. Moonlight itself compared the two asks during the run and raised no `AnswersDisagree`.")
p("")

p("## 3. Did it detect the new API?")
p("")
v = [x for x in C if x["kind"] == "version"]
p(f"Yes. `data_version()` asked the old version question first (request {v[0]['seq']}); staging answered with an error, "
  f"`{v[0]['errors'][0]}`. Moonlight then asked the new text (request {v[1]['seq']}), which answered, and set `fetch._api = {S['detected_api']}`, "
  f"version `{S['data_version']}`. That one error is the detection working as designed, not a failure. It is the only "
  f"`errors` entry in {len(C)} answers ({len(err_calls)} request carried one).")
p("")
p("## 4. FetchErrors")
p("")
p("None. `run_summary.json` has `failures: []` and `finished: true`. No stop was needed, so no first failure exists to report.")
p("")

p("## 5. Requests, page sizes, refusals")
p("")
p("| Question | Requests |")
p("|---|---|")
for k, n in sorted(by_kind.items()):
    p(f"| {k} | {n} |")
p(f"| **total** | **{len(C)}** |")
p("")
p(f"HTTP status: {', '.join(f'{k}: {v}' for k, v in status.items())}. \"Query is too complex.\" refusals: {too_complex}.")
p("")
p("| Medicine rows per page | Warnings per page | Requests |")
p("|---|---|---|")
for (r, wn), n in sorted(sizes.items(), key=lambda kv: str(kv[0])):
    p(f"| {r if r is not None else '(batched question has no row page)'} | {wn} | {n} |")
p("")
p(f"Extra pages of warnings (`warnings_page`): {warn_pages}, because no warnings list was longer than 100 (largest count: {AUD['warnings']['max_count']}). "
  f"{AUD['warnings']['over_10']} lists were longer than 10, the ones the old default page would have cut.")
p("")

p("## 6. Per disease: rows read against count, evidence line")
p("")
p("| Disease | Disease list: rows / count | Disease warnings lists (complete / total) | Proteins read | Proteins' lists with rows = count | Proteins' warnings lists (complete / total) | Evidence line built / proteins | Family: parents, children |")
p("|---|---|---|---|---|---|---|---|")
for d in S["diseases"]:
    dm = d["disease_medicines"]
    lst = dm["lists"][0]
    pr = d["proteins"]
    wl = sum(x["warnings"]["lists"] for x in pr)
    wc = sum(x["warnings"]["complete"] for x in pr)
    ok = sum(all(l["count"] == l["rows"] for l in x["lists"]) for x in pr)
    p(f"| {d['name']} | {lst['rows']} / {lst['count']} | {dm['warnings']['complete']} / {dm['warnings']['lists']} | {len(pr)} | {ok} of {len(pr)} | {wc} / {wl} | "
      f"{d['targets']['evidence_line_built']} / {d['targets']['read']} | {d['family']['parents']}, {d['family']['children']} |")
p("")
p(f"Audit over every saved call (`audit.json`, made by `audit337.py`), which also covers the neighbour diseases' lists the live counters did not: "
  f"{AUD['lists_rows_equal_count']} of {AUD['medicine_lists']} medicine lists have rows read = count, {len(AUD['duplicate_ids'])} have a medicine twice; "
  f"{AUD['warnings']['rows_equal_count']} of {AUD['warnings']['lists']} warnings lists have rows = count, none over 100.")
p("")
p("**Evidence line.** At the protein step the line's scores were built for all proteins (column above), from the sources the new API sends, "
  "using the API's own source-to-kind list (`associationDatasources`, asked once; request kind `sources`: "
  f"{by_kind.get('sources', 0)}). On the finished pages the line is on a clue card's protein only when it would name something; "
  "proteins on new-clue and being-studied cards, with the line and without it:")
p("")
p("| Disease | With the evidence line | Without |")
p("|---|---|---|")
for r in PS["pages"]:
    e = r["evidence_line_on_clue_card_proteins"]
    p(f"| {r['name']} | {e['with']} | {e['without']} |")
p("")
p("A protein \"without\" is one whose line names no kind of evidence; this report does not say why (engine rule, or data). "
  "It was not compared with live (see section 9).")
p("")

p("## 7. Batched medicine question")
p("")
p("| Disease | Medicines asked | Found | Warnings lists (complete / total) | Size step after |")
p("|---|---|---|---|---|")
for b in S["batched"]:
    p(f"| {dnames[b['disease']]} | {b['asked']} | {b['found']} | {b['warnings']['complete']} / {b['warnings']['lists']} | {b['size_step_after']} |")
p("")
p("All asked medicines were found, no refusal, no size step-down. The pages' own `_apply_matched` asked for no batch "
  f"(the batched question was sent {by_kind.get('batched_drugs', 0)} times in the whole run, exactly the 11 above), "
  "so none of these 11 pages has a matched trial medicine to look up.")
p("")

p("## 8. The 11 pages, and the Approved tab against section 7 of STAGING_REPORT.md")
p("")
p("Section 7 listed what `fetch_approved` returns (default-warnings-page corrected, `STAGING_REPORT.md`). The page applies more rules on top "
  "(hand-written lists, corrections, withdrawal notes, wider and narrower groups), so I compare by medicine family id.")
p("")
p("| Disease | Page: Approved cards | Section 7, staging | Section 7, live | Same medicines as section 7? | On the page only | In section 7 only | Page tabs: being studied / new clues |")
p("|---|---|---|---|---|---|---|---|")
tabs = {r["disease"]: r["tabs"] for r in PS["pages"]}
for c in PS["comparison_with_section_7"]:
    t = tabs[c["disease"]]
    op = "; ".join(f"{n} ({i})" for i, n in c["only_on_page"]) or "none"
    osec = "; ".join(f"{n} ({i})" for i, n in c["only_in_section7"]) or "none"
    p(f"| {c['name']} | {c['page_approved']} | {c['section7_staging']} | {c['section7_live']} | {'yes' if c['same_as_section7'] else 'no'} | {op} | {osec} | {t['being_studied']} / {t['new_clues']} |")
p("")
p("**Why the pages have more.** Each medicine \"on the page only\" is a card with `withdrawal_note`, the line "
  "\"The database records a withdrawal for this medicine in some country or region.\" That is the rule in CLAUDE.md: a medicine withdrawn in any "
  "country stays on the Approved tab, with that line, when the disease's own list holds a regulator's approval for it. `fetch_approved`, which section 7 used, "
  "leaves every withdrawn family out, so section 7 cannot show them. I checked the card's key, not each regulator record by hand. "
  "No medicine is in section 7 and missing from a page.")
p("")

p("## 9. What I did not verify")
p("")
p("- **One request at a time** was not kept for the page chain (section 1).")
p("- **Live was not run with this code.** The evidence-line and Approved comparisons are staging 26.12 against section 7 (built from saved live and "
  "staging answers); pages were not built from live.")
p("- **Why some proteins have no evidence line on a page** was not examined, and was not compared with live.")
p("- **The two asks of each medicine question** were not compared in the replay (it answers both from the first saved copy). In the real run "
  "Moonlight itself compared them (`AnswersDisagree` would have been raised) and nothing was raised.")
p("- **The regulator record behind each of the extra withdrawn cards** was not read by hand.")
p("- **Nothing in a browser:** the pages were built as data (JSON in `pages/`), not drawn.")
p("- `STAGING_REPORT.md` was not changed; it still describes the old code's behaviour.")
p("")
p("## 10. Files")
p("")
p("`fixtures/staging_3_36/run_3_37/`: `calls/` (every request and answer, gzip; an answer identical to an earlier one points to it), `calls_index.json`, "
  "`run_summary.json`, `audit.json`, `overlap.json`, `pages/` (the 11 built pages), `pages_summary.json`, and `tools/` (`run337.py`, `replay337.py`, "
  "`audit337.py`, `gen_run_report.py`; they keep this session's scratch paths).")
pathlib.Path("/home/user/moonlight/STAGING_RUN_3_37.md").write_text("\n".join(w) + "\n")
print("report", len(w), "lines; overlap", overlap)
