# MAP1 desk: what is here, and every command behind it

**Job** MAP1 (v1), MAIN 17 → PRODUCT, 26 Dec 2026. Model: Grok 4.7.
**Base** `main` at `707ba395`, desk branch `claude/nifty-hamilton-wcwk4w`.
**Kind** Read-only. No file outside `jobs/2026-12-26-map1/` was created, changed or deleted. No pull request.
Nothing published. The test suite was not run, because nothing it tests changed.

## Files on this desk

| File | What it is |
|---|---|
| `report.md` | The answer to MAP1's seven points, in prose, with the ten example rows. |
| `numbers.json` | Every count in the report, machine-readable, each under the point it answers. |
| `not_verified.md` | What I could not establish, and what I deliberately did not judge. |
| `MANIFEST.md` | This file: the commands. |

## Sources read

**Inside the repository, at `707ba395`:** `moonlight/left_out.json`, `engine.py`, `records.py`, `rank.py`,
`api.py`, `data_json.py`, `fetch.py`, `explain.py`, `disease_page.py`, `medicine_page.py`, `protein_page.py`,
`mcp_server.py`, `guide_page.py`, `corrections_page.py`, `correction_ids.py`, `claim_check.py`,
`addresses.json`, `ot_pin.json`, `mcp_words.json`, `words.json`, `SOURCES.md`; `scripts/build_pages.py`,
`build_proteins.py`, `build_medicines.py`, `build_ot_copy.py`, `build_zenodo_export.py`; `web/index.html`;
the 15 CLUE tests — the 11 matching `tests/test_zz_clue*_left_out.py` (CLUE5–13, 15, 18) plus
`test_zz_clue1_two_clues.py`, `test_zz_clue2_lost_protein.py`, `test_zz_clue3_kir62_channel.py` and
`test_zz_clue4_insulin.py`; `fixtures/hand_lists_snapshot.json`,
`fixtures/schema/types.response.json`, `fixtures/new_api_3_37/schema/staging_full_schema.json`;
`README.md`, `DECISIONS.md`, `GOVERNANCE.md`, `CLAUDE.md`, `LICENSE`, `CITATION.cff`,
`docs/OT1_26_12_diff.md`, `deploy/service.yaml`, `deploy/mcp-service.yaml`.

**Off `main`, read with `git show`:** `fixtures/probe_p4/*` at `d4007566` and `423e84a1`
(branch `origin/probe-direction`); `WRONG_WAY_CLUES.md` at `4ecb731f`
(branch `origin/claude/ticket-3-52-wrong-way-clues-q41obo`). Neither is an ancestor of `main`.

**GitHub, read-only:** the titles and bodies of pull requests 587, 589, 590, 591, 593, 596, 597, 598, 599,
600, 603, 604, 606, 612, 614, 615, via `gh api repos/Moonlight-Clues/moonlight/pulls/<n>`.

**Moonlight's own published MCP service**, four read-only calls, 26 Dec 2026 — the only live reads in this
job, made so that point 5 is observed and not inferred:

```
moonlight_get_disease  name_or_id=MONDO_0021023  section=new_clues  limit=5  detail=full
moonlight_get_disease  name_or_id=MONDO_0010602  section=new_clues  limit=6  detail=full
moonlight_get_disease  name_or_id=MONDO_0010602  section=new_clues  cursor=30  limit=4  detail=full
moonlight_list_corrections  disease=MONDO_0021023  limit=50
```

**Not called:** Open Targets, ClinicalTrials.gov, Gemini, any other host. No fact in this report was read with
a model.

## Commands

### Getting the whole history (the checkout arrived shallow)

```bash
cat .git/shallow                 # 3 lines: the clone began at 2026-12-16
git rev-list --count HEAD        # 182 before
git fetch origin '+refs/heads/*:refs/remotes/origin/*'
git fetch --unshallow
git rev-list --count HEAD        # 2143 after (HEAD's history; git rev-list --all --count is 2280)
git branch -r | wc -l            # 432
```

### Looking for the ticket's missing inputs

```bash
git log --all --format='%h|%s|%b' \
  | grep -iE 'otdir|gencc|pack30|dir-rule|clue14|clue16|clue17|map1|sealed|held (clue|lead)'
git grep -n -iE 'OTDIR1|GenCC|PACK30' HEAD --
for b in $(git branch -r --format='%(refname:short)'); do
  out=$(git grep -l -iE 'OTDIR1|GenCC|PACK30|CLUE16|CLUE17' "$b" --) 
  [ -n "$out" ] && { echo "### $b"; echo "$out"; }
done
gh api -X GET search/code -f q='OTDIR1 repo:Moonlight-Clues/moonlight'
```

Result: `OTDIR1`, `OTDIR1B`, `GENCC1`, `PACK30`, `DIR-RULE` and `CLUE14` match nothing. `CLUE16` and `CLUE17`
match one file each — `tests/test_zz_clue18_left_out.py`. `PACK30` matches 0 commit messages.

### The 539 rows, counted and attributed

```bash
python3 -c "
import json, collections, urllib.parse
rows = json.load(open('moonlight/left_out.json'))
print('rows', len(rows))
print('medicines', len({r[\"medicine_id\"] for r in rows}))
print('diseases',  len({r[\"disease_id\"]  for r in rows}))
print('with source', sum(1 for r in rows if 'source' in r))
print(collections.Counter(tuple(sorted(r)) for r in rows))
print(collections.Counter(r['date'] for r in rows))
print(collections.Counter(urllib.parse.urlparse(r['source']).netloc or r['source']
                          for r in rows if 'source' in r).most_common())"
```

Attribution, commit by commit (the script diffs the file at each of the 24 commits that touch it and assigns
each new pair to the first commit that introduced it):

```bash
git log --full-history --no-merges --reverse --format='%h|%ad|%s' --date=short -- moonlight/left_out.json
# 24 commits, oldest first. For each, compare
#   git show <h>:moonlight/left_out.json
# against the running union of (medicine_id, disease_id) pairs, and attribute each NEW pair to the first
# commit that introduced it.
```

`--no-merges` matters: without it the same command returns 61 lines on this clone, because 37 merge commits
also change the file's tree.

Totals: 64 before CLUE1 (tickets 2.18 → 4, 2.20 → 33, 2.43 → 16, 2.54 → 6, 3.54 → 2, TRIALGAP2 → 3) and 475
across CLUE1–CLUE18. 64 + 475 = 539. Per-ticket rows, diseases and medicines are in
`numbers.json → point_1_rows.population_B_hand_readings.by_ticket`.

Public page addresses:

```bash
python3 -c "
import json
a = json.load(open('moonlight/addresses.json')); s = a['slugs']
rows = json.load(open('moonlight/left_out.json'))
d = {r['disease_id'] for r in rows}
print(len(s), 'page addresses;', len(d), 'left-out diseases;', len(d & set(s)), 'with a page')"
# 20902 page addresses; 130 left-out diseases; 130 with a page
```

### The fields, and where a direction lives

```bash
sed -n '3688,3714p' moonlight/engine.py     # one_way_proteins
sed -n '3717,3743p' moonlight/engine.py     # opposite_way, opposite_box
sed -n '3652,3685p' moonlight/engine.py     # pushes_wrong_way, leave_out, wrong_way_line
sed -n '29,35p;65,80p;202,205p' moonlight/records.py   # the action-word lists and Path.direction
sed -n '55,65p' moonlight/explain.py        # ENDING
sed -n '1043p' web/index.html               # the direction note
grep -o 'title="The medicine turns this protein [a-z]*"' web/index.html
grep -n 'NEVER_KEYS' scripts/build_pages.py
grep -n 'protein_disease\|protein_medicine\|protein_clue' scripts/build_proteins.py
grep -rn 'direction' moonlight/*.json       # only mcp_words.json:275
```

### The expert-record question

```bash
grep -c 'directionOnTrait\|variantEffect' fixtures/schema/types.response.json      # 0
git grep -l -I 'directionOnTrait' HEAD --   # fixtures/new_api_3_37/schema/staging_full_schema.json only
git grep -l -I -i 'gencc' HEAD --           # nothing
grep -n 'gene2phenotype' moonlight/left_out.json   # lines 288 and 335
```

The two direction fields exist on 8 Open Targets `Evidence` types each, including `EvidenceGene2Phenotype`,
`EvidenceOrphanet`, `EvidenceEva` and `EvidenceImpc`, in the pinned introspection snapshot. Moonlight's ten
GraphQL queries (`moonlight/fetch.py:119-138, 307-407, 451-462, 767-770, 1905-1912`) and its nine release
datasets (`scripts/build_ot_copy.py:63-73`) ask for none of them.

### The two prior studies

```bash
git ls-tree -r --name-only d4007566 -- fixtures/probe_p4 | wc -l    # 1572
git show d4007566:fixtures/probe_p4/REPORT.md       | wc -l         # 3233
git show d4007566:fixtures/probe_p4/REPORT_NOTES.md
git show d4007566:fixtures/probe_p4/both_ways_proteins.csv
git show d4007566:fixtures/probe_p4/doctor_review.csv  | wc -l      # 478 (477 data rows)
git show d4007566:fixtures/probe_p4/opposite_cards.csv | wc -l      # 574 (573 data rows)
git show 4ecb731f:WRONG_WAY_CLUES.md                | wc -l         # 302
git merge-base --is-ancestor d4007566 HEAD ; echo $?                # not an ancestor
git branch -a --contains d4007566                                   # origin/probe-direction
git branch -a --contains 4ecb731f    # origin/claude/ticket-3-52-wrong-way-clues-q41obo
```

The 459-pair coverage table is `WRONG_WAY_CLUES.md:83-95`; the `clinical_precedence` trap is line 79; the
"no direction at all" statement about the association level is line 77; the Rule A/B/C result table is in
section 3; the un-committed-scripts note is line 301.

### Licences

### The two build files that come close

```bash
sed -n '44,52p;94,101p' scripts/build_medicines.py   # the clues and proteins column docstrings
sed -n '150,182p' scripts/build_medicines.py          # the medicine table, including `clues text not null`
sed -n '338,352p' scripts/build_pages.py              # clue_links_of (ticket MED3)
sed -n '468,476p;500,556p' scripts/build_pages.py     # write_clue_links and build()
```

Both hold a (medicine, disease, gene, direction) row; neither is kept in git; in both the direction is the
medicine's action on the protein.

### Every moonlight/*.json scanned for a gene-plus-disease or direction key

```bash
python3 -c "
import json, glob
for path in sorted(glob.glob('moonlight/*.json')):
    d = json.load(open(path))
    # collect keys to depth 3, then look for a protein-ish key beside a disease key,
    # or any key naming a direction
    ..."
```

81 files; 3 matched and all 3 are false positives (`expanded_access_pages.json` uses disease names as keys,
`mcp_words.json` is a wording file, `moved_addresses.json` holds slugs).

### Licences

```bash
sed -n '44,58p' README.md
sed -n '120,170p' moonlight/guide_page.py
grep -n -i 'licen[cs]e\|CC BY\|CC0' moonlight/SOURCES.md     # FDA licence types only
sed -n '78,84p;140,145p;198,205p' scripts/build_zenodo_export.py
sed -n '1,3p' LICENSE ; grep -n 'license' CITATION.cff
```

## How to check this desk

1. `git log -1 --format=%H` on branch `claude/nifty-hamilton-wcwk4w` gives the desk commit, and
   `git show --stat HEAD` should list only files under `jobs/2026-12-26-map1/`.
2. `git diff 707ba395 HEAD --stat` should show only those four files.
3. Every count in `report.md` has a line in `numbers.json`; every number in `numbers.json` has a command above.
4. Any number that could not be computed is written as a string saying so, never as 0 or an estimate.

## Checked against

An adversarial pass re-derived every count and opened every citation in this desk independently. It found
seven errors, all corrected before this commit and all recorded here: the claim that
`protein_medicine.direction` was the only direction column in any schema (it is not — `medicines.sqlite`'s
`clues` column and MED3's clue-links file hold a medicine-disease-gene-direction row, now in section 1); the
450-row histogram cut off at 8 medicines (it runs to 30); example row 2's claim of a relative reading on a
page where none has ever been measured; example row 10's source list (PubMed 30409907 only); a licence table
row for PMDA with no hand rows behind it; "roughly 90" where the figure is 195; and a licence split of 264
that double-counted the 17 Orphanet and NCI Thesaurus rows whose publisher the live guide does name. The
pass found no breach of the ticket's rules: no unpublished or held lead is named, nothing is ranked, and no
claim is made about which medicine is likelier to work.
