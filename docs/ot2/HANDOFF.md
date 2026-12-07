# OT2 handoff (7 Dec 2026)

Branch `claude/brave-dirac-axm40p`, PR 324, rebased onto main `4de025e` (3D1 merged). Never merge.

## Done
- Copy, live calls (26.12 GraphQL), moved-address redirects (302 unless `MOVED_ADDRESSES_PERMANENT`), counts, sitemaps, pinned pages re-pinned with proof, new medicine addresses, Tocophersolan row removed.
- NB's fixes 3 to 7, with MAIN's rulings:
  3. Trials guard: main's OT2a version is kept. `build_trials` defaults to 26.12.
  4. Lost medicine and protein pages get a short page, not a 404: `tests/test_ot2_lost_medicine_pages.py` and `tests/test_ot2_lost_protein_pages.py`.
  5. Hand lists follow their disease: `moonlight/hand_list_moves.py`, `tests/test_ot2_hand_lists_follow_their_disease.py`, and the table in the PR body.
  6. Search files rebuilt from 26.12: `tests/test_ot2_search_no_retired_ids.py`.
  7. Redirects answer 302 unless the switch is on.
- Import fix: `scripts/build_trials.py` adds the repo root to `sys.path`, as the other scripts do. A test runs the workflow's exact command (`tests/test_ot2_hand_lists_follow_their_disease.py`).
- `ot_pin.json` names the published 26.12 copy: sha256 `b654ac4c…3644`, built 2026-12-06T23:31:57Z.
- Protein shapes re-picked from 26.12: 998 listed, 970 with a shape, 28 without.
- llms.txt counts (`7ec07ba`): taken from `api._home_rows()`, the home page's A to Z source. The release comes from `_site_release()`, else `ot_pin.json`. Tests are in `tests/test_llms_txt_llm1.py`, including "same three numbers as the home page". The new wording needs Kashish's signature.
- 3D1's no-model test, 18 → 28 (`a3e221e`, its own commit). Checked by hand: all 970 listed proteins with a model still show the 3D button.
- Trials counts from a fresh build (commit 160476e): expected_studies=168814, expected_recruiting=27104.

## Half-done
- `docs/OT2_26_12_move.md` does not yet cover the rebase onto `4de025e`, the pin, the shapes or llms.txt.
- Full local suite on `a3e221e` was started but its result was not seen. Rerun it: `python3 -m pytest -q tests/`, with a timeout of 2 hours or more. Afterwards run `git checkout docs/*.png`.
- PR body v4 is posted. It still needs the final suite result and the trials pin.

## Open items
1. `moonlight/trials_pin.json`: set it only once MAIN 9 sends refresh-trials run #19's manifest (path and sha256). The run was still in progress at handoff.
2. CI green on the PR.
3. Preview image build. Keep its address out of chat and the PR. Post the head and fingerprint.
4. Questions for MAIN 9 and Kashish, listed in the PR body:
   - C-296 sits in the wider-group box.
   - L-479 is the only drop that reaches a successor page.
   - 21 EMP1 medicines still answer 404.
   - Whether to add a live search guard.

## TP53 and INS on 26.12 (report only)
Neither has a drawing after the re-pick, and neither had one on main.
- **TP53** (ENSG00000141510) is not listed on 26.12: its level in `proteins.sqlite` is `unlisted`. NB-1's set has an AlphaFold file for it (`P04637.csv.gz`), but the pick keeps listed proteins only.
- **INS** (ENSG00000254647) is also unlisted on 26.12. NB-1's set also has no file for it (`P01308`).
