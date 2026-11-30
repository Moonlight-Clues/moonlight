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

# =====================================================================================
# Section 11 (follow-up, 2026-11-30): live run and the evidence line
# =====================================================================================
LV = FX / "run_3_37_live"
LS = json.loads((LV / "run_summary.json").read_text())
LC = json.loads((LV / "calls_index.json").read_text())
EC = json.loads((LV / "evidence_comparison.json").read_text())
LA = json.loads((LV / "audit.json").read_text()) if (LV / "audit.json").exists() else None
lev = sorted([(os.stat(LV / x["file"]).st_mtime - x["seconds"], os.stat(LV / x["file"]).st_mtime, x["seq"]) for x in LC])
l_over = sum(1 for a, b in zip(lev, lev[1:]) if b[0] < a[1] - 0.005)
l_pts = sorted([(a, 1) for a, _, _ in lev] + [(b, -1) for _, b, _ in lev])
cur = l_max = 0
for _, d_ in l_pts:
    cur += d_
    l_max = max(l_max, cur)
l_gap = min(b[0] - a[1] for a, b in zip(lev, lev[1:]))
(LV / "overlap.json").write_text(json.dumps({"requests": len(LC), "overlapping_pairs": l_over, "max_in_flight": l_max,
                                              "smallest_gap_seconds": round(l_gap, 3),
                                              "note": "from the time each answer file was written minus its recorded seconds"}, indent=1))
l_kind = collections.Counter(x["kind"] for x in LC)
l_status = collections.Counter(x["http_status"] for x in LC)
w.append("")
p("## 11. Follow-up (2026-11-30): the same 11 pages on live, and the \"Linked to this disease by\" line")
p("")
p("### 11.1 Harness fixed, live run")
p("")
p("The script now holds a lock around every request and its pause, so the engine's lanes queue and nothing is sent in parallel "
  "(`run337_serial.py`; the earlier staging run in sections 1-10 was not repeated, so its parallel stage stays as reported). "
  f"Live run with the same merged code (main 2cd2d63), `fetch.URL` set to the live address and asserted: **{len(LC)} requests, one at a time**: "
  f"{l_over} overlapping pairs, at most {l_max} request in flight, smallest gap between two requests {round(l_gap, 2)} s. "
  f"HTTP status: {', '.join(f'{k}: {v}' for k, v in l_status.items())}. Failures recorded: {len(LS['failures'])}. "
  f"Moonlight detected `fetch._api = {LS['detected_api']}`, data version `{LS['data_version']}`. "
  f"Requests by question: {', '.join(f'{k} {v}' for k, v in sorted(l_kind.items()))}. Saved under `fixtures/staging_3_36/run_3_37_live/`; the 11 pages "
  "were built offline from those answers with `api._build_clues` (`pages/`).")
p("")
p("### 11.2 What was compared")
p("")
p("The line is written under **each protein of a clue card** (new clues and being studied), from the ids in `protein.evidence`, with the page's own words "
  "(`web/index.html`, the same as `engine.EVIDENCE_NAMES`). Approved cards are never given it, by design. Cards are matched by tab and card id; proteins by symbol. "
  "\"Card has the line\" means at least one of its proteins has it. Live is data 26.09 and staging 26.12, so the two sides do not hold exactly the same cards.")
p("")
stray = sum(len(v) for r in EC["diseases"] for v in r["stray_evidence_keys"].values())
p(f"Check that no other card type carries an `evidence` key on either side: {stray} found.")
p("")
p("### 11.3 Counts per disease")
p("")
p("| Disease | Approved cards live / staging | Clue cards live / staging | In both | Only live | Only staging | Cards: line on both | Cards: line on live only | Cards: line on staging only | Cards: no line on either |")
p("|---|---|---|---|---|---|---|---|---|---|")
tot = collections.Counter()
for r in EC["diseases"]:
    cl = r["card_level"]
    both = cl.get("live line / staging line", 0)
    lo = cl.get("live line / no staging line", 0)
    so = cl.get("no live line / staging line", 0)
    no = cl.get("no live line / no staging line", 0)
    for k_, v_ in (("both", both), ("lo", lo), ("so", so), ("no", no), ("inboth", r["clue_cards_in_both"])):
        tot[k_] += v_
    p(f"| {r['name']} | {r['approved_cards']['live']} / {r['approved_cards']['staging']} | {r['clue_cards']['live']} / {r['clue_cards']['staging']} | "
      f"{r['clue_cards_in_both']} | {r['clue_cards_only_live']} | {r['clue_cards_only_staging']} | {both} | {lo} | {so} | {no} |")
p(f"| **all 11** | | | {tot['inboth']} | | | {tot['both']} | **{tot['lo']}** | {tot['so']} | {tot['no']} |")
p("")
p("Per protein under those cards in both (the line is per protein):")
p("")
p("| Disease | Same words | Both have it, different words | Live has it, staging not | Staging has it, live not | Neither |")
p("|---|---|---|---|---|---|")
ptot = collections.Counter()
for r in EC["diseases"]:
    pl = r["protein_level"]
    row_ = [pl.get("same line", 0), pl.get("both have it, different words", 0), pl.get("live only", 0), pl.get("staging only", 0), pl.get("neither has the line", 0)]
    for k_, v_ in zip(("same", "diff", "lo", "so", "no"), row_):
        ptot[k_] += v_
    p(f"| {r['name']} | " + " | ".join(map(str, row_)) + " |")
p(f"| **all 11** | {ptot['same']} | {ptot['diff']} | **{ptot['lo']}** | {ptot['so']} | {ptot['no']} |")
p("")
p("What the lines say (every protein line under every clue card, each side; the page writes one sentence per protein):")
p("")
texts = sorted(set(EC["line_texts"]["live"]) | set(EC["line_texts"]["staging"]), key=lambda t: -(EC["line_texts"]["live"].get(t, 0) + EC["line_texts"]["staging"].get(t, 0)))
p("| Line | Live | Staging |")
p("|---|---|---|")
for t in texts:
    p(f"| {t} | {EC['line_texts']['live'].get(t, 0)} | {EC['line_texts']['staging'].get(t, 0)} |")
p("")

p("### 11.4 Why a line is on live and not on staging")
p("")
p("**First check (as asked): source ids missing from `associationDatasources`.** "
  f"The staging targets answers use {EC['source_ids_used_in_staging_answers']} different source ids; `associationDatasources` lists "
  f"{EC['source_ids_in_associationDatasources']}. Missing ids: "
  + (", ".join(f"`{i}`" for i in EC["source_ids_missing_from_associationDatasources"]) if EC["source_ids_missing_from_associationDatasources"] else "**none**")
  + f". Cards hidden by a missing id: {sum(v['cards_hidden'] for v in EC['missing_source_ids'].values())}. "
  "So this is not the cause. (Had any id been missing, Moonlight would have left that protein's whole line off, as `kind_scores_from_sources` returns nothing then.)")
p("")
n_pairs = len(EC["cause_rows"])
n_cards = sum(1 for _ in {(r['disease'], tuple(r['card'])) for r in EC['cause_rows']})
n_prot = len({(r['disease'], r['protein']) for r in EC['cause_rows']})
p(f"**What it is.** {n_pairs} protein lines (on {n_cards} cards, {n_prot} distinct proteins) are on live and not on staging. "
  f"{tot['lo']} of those cards have no line at all on staging (section 11.3); the rest keep a line from another of their proteins. "
  + "; ".join(f"{v} of them: {k}" for k, v in EC["causes"].items())
  + ". Every one of these proteins has its kind scores built on staging (no missing source, no empty answer); the kind that would have named the line is simply below 0.5 there.")
p("")
p("| Disease | Protein | Kind | Live score | Staging score, built from sources | Staging sources of that kind (id, score) | Cards affected |")
p("|---|---|---|---|---|---|---|")
by_prot = collections.defaultdict(set)
for r in EC["cause_rows"]:
    by_prot[(r["disease"], r["protein"])].add(tuple(r["card"]))
srcs = {(x["disease"], x["protein"]): x for x in EC["live_only_proteins_sources"]}
for (did, sym), cardset in sorted(by_prot.items()):
    x = srcs[(did, sym)]
    row0 = next(r for r in EC["cause_rows"] if r["disease"] == did and r["protein"] == sym)
    for kind, sc in row0["scores_for_those_kinds"].items():
        p(f"| {dnames[did]} | {sym} | {kind} | {sc['live']:.3f} | {sc['staging']:.3f} | "
          + ", ".join(f"{i} {v:.2f}" for i, v in x["staging_sources_by_kind"].get(kind, [])) + f" | {len(cardset)} |")
p("")
p("**Is it one source?** Across all proteins read on both sides (the 275 per side), how each kind's score moved from live to staging "
  "(lower or higher means by more than 0.02):")
p("")
p("| Kind | Proteins with the kind on both | Staging lower | Staging higher | Same | Mean change | Staging sources of the kind |")
p("|---|---|---|---|---|---|---|")
for k_, b in sorted(EC["kind_score_movement_all_proteins"].items()):
    p(f"| {k_} | {b['proteins']} | {b['staging_lower']} | {b['staging_higher']} | {b['same']} | {b['mean_diff']:+.3f} | {', '.join(b['sources_on_staging'])} |")
p("")
am = EC["kind_score_movement_all_proteins"].get("animal_model")
if am:
    p(f"`animal_model`, whose only source is `impc`, is lower on staging for {am['staging_lower']} of {am['proteins']} proteins (mean {am['mean_diff']:+.3f}); "
      "the other kinds are mostly unchanged, and `literature` moves both ways. That fits a change specific to the `impc` source rather than random movement. "
      "**I cannot say from these two answers whether it is new 26.12 data or a new way Open Targets scores `impc`**: they are different releases, and "
      "the new API has no 26.09 answer to compare with. `fetch.py`'s comment says the sources' weights are not applied because the source scores agreed with live's kind scores "
      "on 26.09 (its own check, not repeated here). Whether that still holds on 26.12 is the open question; the rows above are what to ask Open Targets or check.")
p("")
dw = EC["different_words_causes"]
p(f"**Lines that exist on both sides with different words:** {EC['different_words_pairs']} protein lines ({EC['different_words_distinct_proteins']} distinct proteins): "
  + "; ".join(f"{v}: {k}" for k, v in dw.items()) + ".")
p("")
p("### 11.5 Not verified in this section")
p("")
p("- Not decided: new data against a new `impc` scoring (above).")
p("- Staging pages are from the earlier run; its parallel stage is not repeated. Its answers are data, so the pages do not depend on the order requests were sent.")
p("- Card matching is by id and tab; cards present on one side only are counted, not compared.")
p("- The live run took the same path as staging (including the batched question, 11 requests); the Approved comparison with section 7 was not repeated for live.")

pathlib.Path("/home/user/moonlight/STAGING_RUN_3_37.md").write_text("\n".join(w) + "\n")
print("report", len(w), "lines; overlap", overlap)
