# DS1b: fixes from DA-3 and DA-4 (5 Dec)

No words change. Measured on a local site built from the real Open Targets copy 26.09 and the 2026-12-03 trials
file, with MEDICINE_PAGES_ENABLED and ONE_SEARCH_ENABLED on. Chromium 1243, Firefox 155 and WebKit 26.6 (Playwright).
The DA-4 report itself is not in the repo, so "before" is measured on main (b543738), not copied from DA-4.

| item | before | after |
|---|---|---|
| 1 tap area, disease-name link on a medicine page's Approved card | Firefox 43 px (Chromium, WebKit 44) | 46 px in all three |
| 1 tap area, medicine-name link on a disease page's card (osteoarthritis, hypertensive disorder) | 28 px | 46 px (47 in WebKit) |
| 1 trial rows, New clue rows, search result rows | 45 to 56 px | unchanged, 44 or more |
| 2 CLS, osteoarthritis, 1350x940, CPU x4, slow 4G | 0.1095 | 0.0000 |
| 2 CLS, hypertensive disorder, same | 0.1095 | 0.0000 |
| 2 CLS, dexamethasone, same | not measured before | 0.0000 |
| 3 doctor line at 390: room beside the sentence (sentence is 318 px) | 5 px | 15 px |
| 4 folded-box triangle | the browser's own marker | 16 x 16 px in all three |

Tap areas are measured by walking `elementFromPoint` up and down from the link's centre, so a pseudo-element counts.
Pages: osteoarthritis, hypertensive disorder, dexamethasone (Approved, In trials), sildenafil (New clues), two search
result pages; at 390 and 1280, in all three browsers: 0 links under 44 px.

## What was wrong, and what changed
1. `a::after{height:max(100%,44px);transform:translateY(-50%)}` came out 43 px in Firefox. Now top and bottom edges:
   `top/bottom: calc(50% - max(50%,23px))` (46 px, or the link's own height if taller). The same area is added to the
   medicine-name links on disease-page cards (`LINK_CSS`, only when the medicine pages are on). Files:
   `medicine_page.py`, `disease_page.py`.
2. The server draws "Show more" hidden and the page script showed it after first paint: the row grew 44 px, moving the
   tiles, tabs and cards by about 26 px. `disease_page._about` now ends with a small script that runs the same
   `fitAbout` test as the page as it is read, before first paint.
3. `@media(max-width:390px)` the doctor line has 10 px side padding (was 15). It still wraps at 360 and below, but
   that is the same in every browser and does not change after paint. Reserving a second line was not used, because it
   would leave an empty line in browsers where the sentence fits. **Not verified:** this container's system font is
   narrower than Windows or macOS fonts, so Firefox on a real phone or laptop may still wrap with 15 px of slack.
4. `.wider-box summary` hides the native marker and draws a 16 px triangle (`::before`, turns when open). It applies to
   every folded box (wider, narrower, no regulator, red, ClinicalTrials.gov-only) so they stay alike.

## Tests changed (follows MAIN 8's ticket)
`tests/med3/disease_pages_before.json` (all 72 addresses) and `fixtures/night_nv1/index_before.html` were re-recorded,
as DS1 did: the pages differ only by the script and CSS lines above. New: `tests/test_ds1b_fixes.py`.

Screenshots (mine): `ds1b_osteoarthritis_390_{firefox,webkit}.png`, `ds1b_dexamethasone_390_{firefox,webkit}.png`.
