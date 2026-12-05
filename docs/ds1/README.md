# DS1: DA14's top 10 for the medicine pages (MAIN 8, 5 Dec)

No words change. The medicine pages are still behind `MEDICINE_PAGES_ENABLED` (off).

## MAIN 8's two answers during the ticket

- **Q1 (item 1).** A 112 px drawing would have broken the 4 Dec legibility rule (bonds at least 9 px, measured at
  140 px) for 1,331 of the 5,365 drawings. MAIN 8 chose: two sizes only. At 390 px and below the drawing sits beside
  the title at 112 px when its bonds are still at least 9 px at 112 px, otherwise at 140 px. Each drawing's size is
  worked out from the record DR1 already stores (`drawings.phone_px`). No new RDKit build, and the skipped list
  stays as it is. Of the 5,365 drawings, 4,034 are 112 px on a phone and 1,331 are 140 px.
- **Q2 (item 9).** "No border" meant: don't add DA14's optional extra border. UI1's box stays exactly as it is.
  Item 9 is only the sentence at 14 px and the warning colour under one shared name (`--warn`, set in web/index.html).

- **Item 4, changed (MAIN 8, 5 Dec).** Not the disease-page grid with an empty rail. From 1024 px, a page with no
  side rail gives its header, content and footer one left edge and one width (760 px), centred in the window: home,
  medicine pages, /medicines, /diseases and their letter pages. The safety line's text follows the header. A page with
  a rail (a disease page, from 1100 px, where the rail shows) keeps its grid, and its header, safety line and footer
  span the grid's outer edges: 1016 px, from the rail's left edge to the column's right edge. CSS only (one
  `:has(.toc-rail)` test tells the two kinds apart; nothing in the HTML changes for it). /corrections already had one
  edge for all three, 1060 px wide; it is unchanged.

### Left edges, in px (header's text column / content / footer's text column)

Measured in Chromium on the pages MED3's test site draws (switch on). "Before" is main 8a804bd.

| page | width | rail | before: header / content / footer | after: header / content / footer |
|---|---|---|---|---|
| home | 1280 | no | 110 / 260 / 260 | 260 / 260 / 260 |
| home | 1536 | no | 238 / 388 / 388 | 388 / 388 / 388 |
| disease | 1280 | yes | 110 / 388 / 260 | 132 / 388 / 132 |
| disease | 1536 | yes | 238 / 516 / 388 | 260 / 516 / 260 |
| medicine | 1280 | no | 110 / 260 / 260 | 260 / 260 / 260 |
| medicine | 1536 | no | 238 / 388 / 388 | 388 / 388 / 388 |
| medicines | 1280 | no | 110 / 388 / 260 | 260 / 260 / 260 |
| medicines | 1536 | no | 238 / 516 / 388 | 388 / 388 / 388 |
| medicines letter | 1280 | no | 110 / 388 / 260 | 260 / 260 / 260 |
| medicines letter | 1536 | no | 238 / 516 / 388 | 388 / 388 / 388 |
| diseases | 1280 | no | 110 / 388 / 260 | 260 / 260 / 260 |
| diseases | 1536 | no | 238 / 516 / 388 | 388 / 388 / 388 |
| diseases letter | 1280 | no | 110 / 388 / 260 | 260 / 260 / 260 |
| diseases letter | 1536 | no | 238 / 516 / 388 | 388 / 388 / 388 |
| corrections | 1280 | no | 110 / 110 / 110 | 110 / 110 / 110 |
| corrections | 1536 | no | 238 / 238 / 238 | 238 / 238 / 238 |

On the disease page the header and footer start at the rail's left edge, and the content starts at the column after
the rail. Their right edges are equal too: at 1280 the column ends at 1148, which is 132 + 1016. Screenshots:
`ds1_edges_medicines_1280.png`, `ds1_edges_medicines_1536.png`, `ds1_edges_diseases_1280.png`, `ds1_edges_diseases_1536.png`
(and the same for one medicine page and one disease page).

## Per-page diffs (item 12)

`tests/ds1/page_diffs.py` compares every saved page drawn by main (8a804bd, after DR3, DR4, EMP1, TR3 and FLAKE1) with the same page drawn by
DS1. It sorts every changed line into one of the kinds below, and it checks that every page's visible words stay
exactly the same. Any line that fits no kind fails the check. Result: **0 lines outside these kinds on all 5,379
pages, and no visible words changed.**

| kind | what it is |
|---|---|
| css | the style lines: one new style block for each page kind (every disease page has the same one, and every medicine page has the same one). This includes item 4's edge rule |
| safety-landmark | `<aside class="safety-band">` around the safety line (same words, same `role="note"`) |
| drawing-phone-size | `data-phone="112"` or `"140"` on the drawing's `<figure>` |
| drawing-script | the large-view script marks the letters that are not on a dot |
| opening-tab | only on a medicine page's own address (no `?tab=`) when Approved is 0: which tab is marked `on` and which panel is `hidden` |

Switch off (what is live today): the 72 saved disease addresses, the home page and /corrections. 74 pages: `css safety-landmark`.
Switch on (MED3's test site): 5,305 pages. 2,440 `css drawing-phone-size drawing-script safety-landmark`;
1,538 `css safety-landmark`; 893 `css drawing-phone-size drawing-script opening-tab safety-landmark`;
434 `css opening-tab safety-landmark`. One row per page is in `page_diffs_switch_off.csv` and `page_diffs_switch_on.csv`.

Three full diffs, as examples: `diff_disease_asthma.txt` (a saved disease page), `diff_medicine_acetazolamide.txt` and
`diff_medicine_acetaminophen_opens_in_trials.txt` (Approved 0, so it opens on In trials).

`tests/med3/disease_pages_before.json` is re-recorded: all 72 addresses change, by `css safety-landmark` only.

## Screenshots

`ds1_*.png`: main on the left, DS1 on the right, at device scale 2. Acetazolamide at 360, 390, 768 and 1280, day and
night; acetaminophen (Approved 0: opens on In trials); adalimumab (the plain Protein medicine badge); sildenafil on a phone (140 px:
its bonds would be 8.8 px at 112) and its night large view.
