# DS1b: fixes from DA-3, DA-4 and DA14b (5 Dec)

No words change. Measured on a local site built from the real Open Targets copy 26.09 and the 2026-12-03 trials
file, with MEDICINE_PAGES_ENABLED, ONE_SEARCH_ENABLED and HOME_V2_ENABLED on. Chromium 1243, Firefox 155 and
WebKit 26.6 (Playwright). The DA-3, DA-4 and DA14b reports are not in the repo, so "before" is measured on main, not
copied from them. This branch contains main (43fee7d and later) and HP-1 (PR 298, 135adc5).

| item | before | after |
|---|---|---|
| 1 tap area, disease-name link on a medicine page's Approved card | Firefox 43 px high (Chromium, WebKit 44) | 46 px high in all three; at least 46 px wide (Gout, Iritis, Acne were 34 to 40) |
| 1 tap area, medicine-name link on a disease page's card | 28 px | 46 px |
| 1 year link ("1998", "First approved") on cards and the medicine page | 25 to 31 px wide; 38 px high where the line below covered it | 46 x 46 |
| 1 disease links in the medicine page's In trials rows | 38 px (the "Phase . trials" line covered the bottom 7 px) | 45 or more |
| 2 pair "Print this page / New search" at 320 px (sildenafil) | starts at x=128, crumb "Medicines" ends at 147: they overlap | own row under the crumb at 340 px and below; no overlap at 320, 340, 341 in all three |
| 3 day focus ring on cream | 2.84 : 1 (teal #429D9A) | 4.29 : 1 on cream, 4.87 white, 4.22 mist (#287D7C, the buttons' own colour) |
| 3 button border, day (ghost, Show all, Cancel, summary buttons) | 1.75 : 1 (#A9CACB) | 4.29 to 4.87 : 1 (#287D7C) |
| 3 "A to Z" order button border, day / night | 1.31 / 2.03 | 4.29 / 6.38 |
| 3 button border, night | 2.92 : 1 (#3F6E72) | 6.38 : 1 on the page, 5.5 on a card (night --teal #4FAFAB) |

Tap areas are measured by walking `elementFromPoint` up, down, left and right from the link's centre, so a pseudo-element
counts. Pages: osteoarthritis, hypertensive disorder, dexamethasone (Approved, In trials), sildenafil (In trials,
New clues), two search-result pages, home; at 390 and 1280, in all three browsers.

## Items 1 to 4 of the earlier PR text (still true)
- Card name links: area made from top and bottom edges, not a height and a transform (Firefox gave 43).
- Osteoarthritis layout shift (CLS 0.1095 to 0.0000): "Show more" is settled by a small script as the page is read.
- Doctor line at 390 px and below: 10 px side padding (15 px of slack in Firefox, was 5).
- Folded-box triangle: one inline SVG polygon, 16 px, `fill="currentColor"`, `aria-hidden`, turns 90 degrees when open
  (MAIN 8: no gradient, no clip-path, no border trick).

## DA14b
1. **Tap targets.** The name link's area grows upward only (the Source record link sits 3 to 6 px under it), and
   sideways to 46 px for short names. The year link has a centred 46 x 46 area (`.first-year a.source-link::after`, and
   `#first-year a` on the medicine page). The "Phase . trials" line in a trial row ignores taps, so they reach the link.
   Left alone, as asked: the home "Quick start" chip. Not asked, so left: the footer's "Sources" (43 px wide), "Paper"
   (32) and "GitHub" (42) links (HP-1's footer), and the /corrections page's text links.
2. **320 px.** At 340 px and below the pair sits at the left on its own row under the crumb. The room is added under
   the crumbs: 12 px on a disease page, 44 px on a medicine page (its "MEDICINE" label is right under the crumbs).
   Screenshots: `ds1b_sildenafil_320_{firefox,webkit}.png`.
3. **Contrast.** Only existing colours: `#287D7C` (the buttons' own colour) for the day ring and borders, the night
   `--teal` for night borders, the night gold for the night ring (already so). The ring has one name, `--focus`.
   `--teal-text` is not used for an outline (test_contrast_g3 allows it for text only). Also moved: the focus ring of
   the molecule and protein-shape buttons (they use `--focus`). Not changed: the /corrections page's ring (a frozen
   recording), chip, search-box and input borders (not buttons in DA14b's numbers).
4. **Cicletanine and segesterone.** Both have Approved (0) and exactly 1 card in the no-regulator box, so the box is
   not empty: they open on Approved, with the box open (MAIN 8's rule, as drawn). Checked in Chromium on a local build
   (`/medicine/cicletanine`, `/medicine/segesterone`). The build holds the diseases of these two medicines in the
   Open Targets copy (cicletanine: cardiovascular disease, hypertensive disorder, diabetes mellitus, PAH; segesterone:
   EFO_0009520, EFO_0002950, MONDO_0005133).

## Tests changed (follow MAIN 8)
`tests/med3/disease_pages_before.json` (72 addresses) and `fixtures/night_nv1/index_before.html` re-recorded; nine older
tests skip the aria-hidden triangle SVG when they read a summary (`test_tap_line_tidy`, `test_disease_page_p6`,
`test_guide_no_doctors_3_34`, `test_more_in_trials`, `test_new_in_trials`, `test_narrower_box`,
`test_no_regulator_box`, `test_wrong_approvals_box`, `test_opposite_way_box`). New: `tests/test_ds1b_fixes.py`.

Screenshots (mine): `ds1b_osteoarthritis_390_*`, `ds1b_dexamethasone_390_*`, `ds1b_sildenafil_320_*`.
