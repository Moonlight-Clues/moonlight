# LIST2: every GO id is a process

*Written by Claude Code for ticket LIST2, 7 Dec 2026, for Shreshth and Kashish. Built on main `78ee8ee`
(LIST1b in it).*

A GO id is a biological process by definition, so this is the one place where a rule by id is right.
Every `GO_` disease page is now treated exactly as a LIST1 "process" (`docs/LIST1_not_diseases.md`):
unlisted (noindex, out of every sitemap and the Diseases A to Z), tagged **Process** in search, ranked like a
measurement, never opened on its own, and its page says LIST1's line in place of W202. Traits and broad labels
are still judged one by one (MAIN 9). No new words: the tag and the line are LIST1's (still UNSIGNED).

**LIST1's guard stays:** a GO page with a main Approved card stays listed and says "Disease". Shreshth decides
those by hand.

The code: `moonlight/not_diseases.py` `get()` gives a "process" entry for any GO id not on
`not_diseases.json`; `unlists()` uses `get()`. A GO row already on the hand list keeps its own words.

## Proof (Open Targets 26.12, full build)

Two full builds of `pages.sqlite` with `scripts/build_pages.py build --workers 4`: *before* with main `78ee8ee`,
*after* with this branch. Both used the pinned 26.12 copy (`moonlight/ot_pin.json`, sha256 `b654ac4c...`,
175,321,088 bytes, fetched from the published file) and the pinned trials file (`moonlight/trials_pin.json`,
run 2026-12-07, sha256 `457f78f2...`). Script: `proof.py` in the session (not committed).

| Check | Result |
|---|---|
| Rows | 20905 before, 20905 after, same ids |
| Columns that differ in any row | `level` only |
| GO pages | **470** |
| GO pages listed | 3 before -> 2 after |
| **Newly unlisted** | **1**: `GO_0002524` hypersensitivity (0 main Approved / 2 In trials) |
| **Kept listed by the guard** | **2**: `GO_0042697` menopause (11 / 11), `GO_0045453` bone resorption (1 / 0) |
| Listed pages (sitemap and A to Z follow this) | 3109 -> 3108 |
| GO pages tagged "Process" in search | 17 (the hand list) -> 468 (451 more; all were already unlisted) |
| The 72 pinned 26.12 pages (`tests/ot2/disease_pages_26_12.json`) | re-recorded with `OT2_RECORD=1`: byte for byte the same (sha256 `52cf6406...`). No pin changes. |

Why so few move: 26.12 already leaves almost every GO page unlisted on its own (no main Approved card and no
In trials card). The rule makes sure a later release that links trials to them does not list them again.

### Search, real 26.12 files (first five rows, before -> after)

- **sleep**: Sleep (Disease), Sleep disorder, Sleep-wake disorder, Sleep disturbance, Sleep apnea syndrome
  -> **Sleep disorder** (Disease), Sleep-wake disorder, Sleep disturbance, Sleep apnea syndrome, Sleepiness.
  Sleep (`GO_0030431`) is still found, tagged Process, in the exact-match section below the diseases (LIST1b).
- **hypersensitivity**: Hypersensitivity (Disease) first -> Hypersensitivity reaction disease (Disease) first,
  Hypersensitivity (Process) second.
- **menopause**, **bone resorption**: unchanged (kept by the guard, still "Disease").

## For Shreshth: please check

1. **Hypersensitivity (`GO_0002524`) is now unlisted.** LIST1 (section 5) kept it listed as *borderline*:
   people who type "hypersensitivity" usually mean an allergic reaction. MAIN 9 ruled then that borderline
   entries stay listed. LIST2's rule by id overrides that for GO ids. Say if you want it kept listed
   (that would need a way to keep a GO id out of the rule). Type IV hypersensitivity (`GO_0001806`) was
   already unlisted on 26.12 and stays so; it is now tagged Process.
2. **Kept by the guard (yours to decide, as in LIST1 section 4):** menopause (`GO_0042697`) and bone resorption
   (`GO_0045453`).

## Re-pins (last, in their own commit)

Re-recorded after the code change, on this branch:

    OT2_RECORD=1 python -m pytest tests/test_ot2_pinned_pages_26_12.py -q -p no:cacheprovider
    1 passed
    sha256 tests/ot2/disease_pages_26_12.json: 52cf64062b151c9a0a3e53f4f6ab5a01d7a0f5d7c75d691783d09fe00882da5c (before and after)

The file comes out byte for byte the same, so this commit holds no pin change: none of the 18 proof diseases
is a GO page. The 26.09 pins (`tests/med3/disease_pages_before*.json`) are drawn by tests that pass unchanged.
