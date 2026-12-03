# Design review D-2: polishing the live disease page

**Status: design only. Not for merge until Kashish signs. Nothing in `moonlight/`, `web/`, `tests/` or any workflow was changed. Words W210 to W214 are proposals, unsigned.**

**Already issued by MAIN on 3 Dec, so not in this review's tickets:** G15 ("1 medicine", the repeated Forms line, 44 px tap targets, fonts and header on the not-found and "Did you mean" pages), G16 (Kashish's decision 12 A: the Approved tab counts the main list only; every set-aside box shows its own number), G17 (cystic fibrosis 478 → 479). The fixes stay in the list below so the pictures make sense, each marked with its ticket.

- Written 3 Dec 2026 from the live site (`https://moonlightclues.com/disease/<slug>`, build `cd7363efc92b`, Open Targets 26.09), read the same day.
- Pages looked at, at 390 px and 1280 px: fragile X syndrome, pulmonary arterial hypertension (PAH), heritable PAH, rheumatoid arthritis, complement 3 glomerulopathy, one empty page (PAH associated with schistosomiasis) and one "Did you mean" page (`/disease/birt-hogg-dube-syndrome`). The tab bar and safety line were also measured at 320, 360, 375 and 412 px.
- Mockups and pictures: `docs/disease_polish/` (list in section 10).
- The design scout's findings (DS1) arrived as a summary from MAIN 7 on 3 Dec; the file itself is not in the repo. Section 12 goes through them and says which I checked myself. MAIN 7's three earlier notes are answered in section 11.

---

## 1. For Kashish, in five sentences

1. The disease page says the right things, but it is like a tidy school bag packed in the wrong order: on a phone you scroll past a long description, a Print button and a "How we know" box before you reach the first fact.
2. I moved the facts up, so the number tiles and the three tabs now fit on the first screen of a phone, and the Print button and "How we know" box wait lower down where they are still easy to find.
3. The New clues tab had a dashed edge, which looks like a cut-out coupon that nobody finished; I drew it instead with a small star and a thin line beside it, like a rope between two swim lanes: facts on one side, ideas on the other.
4. Two numbers on the page disagreed (the tile said 11 and the tab said 12), so I wrote one counting rule, like a scoreboard where each number counts only the players under its own label.
5. I changed no words on the real site; I drew five new wordings for labels that sound like our own notes, and I have six A-or-B questions for you.

---

## 2. Why is New clues in a separate box?

**The reason is right. The drawing is wrong.**

Approved and In trials are facts from records. New clues are ideas worked out from data. D-1 gave the New clues tab a dashed edge to mark three true things: the server never prints clues, search engines never see them, and they are not facts. But on screens a dashed outline already has a meaning: "empty", "placeholder", "drop something here". So the tab reads as unfinished, not as different. It also wraps to two lines by itself at 360 px while its neighbours stay on one, which makes it look broken.

Three ways to say "this tab is ideas, not facts" that look intended:

| | Treatment | New words | Changes a decision | Risk |
|---|---|---|---|---|
| **A (recommended, drawn)** | The two fact tabs sit together. A thin line separates the New clues tab. It carries a small four-point star (gold with a navy edge, the gold of the dot after "Moonlight"). When open it turns **navy**, where the fact tabs turn teal. On phones every tab puts its number under its name, so no tab wraps alone. | none | none | The star is a new picture. It must also appear beside New clues in "On this page" (drawn). |
| B | The same, plus two tiny captions over the bar: "From the records" over the fact tabs and "Ideas from data" over New clues. | two captions, unsigned | none | More words above the tabs, and 20 px more height on a phone. |
| C | New clues leaves the tab bar. The bar has two fact tabs. Under the facts sits a full-width door, "New clues (14)", with the signed line "Connections worth reading about, never treatments." | none | yes: "The results are three tabs" (13 Nov) | Clearest split, but clues become harder to find and old `?tab=clues` links need care. |

**Recommendation: A.** It uses three signals that need no reading (place, picture, colour), no new words and no changed decision. The signed sentence inside the tab ("Connections worth reading about, never treatments.") keeps doing the explaining.

Before and after: `docs/disease_polish/crops/tabs_390.png`, `crops/tabs_360.png`.

---

## 3. The fix list

"Pinned by" lists tests found by searching `tests/` for the class, id or words. I did not read each test line by line (section 9).

One thing every ticket must know: with scripts on, the page's script draws the tabs and cards **again** from `/api/clues`. So a card or tab change must be made twice, in `moonlight/disease_page.py` (server) and in `web/index.html` (script), or `tests/test_disease_page_p6.py::test_the_server_page_shows_todays_cards_order_counts_and_words` fails, as it should.

### Tier 1: quick fixes (CSS only, no words, no data)

| # | Issue | What is wrong, and where | The fix | Before / after | What could break |
|---|---|---|---|---|---|
| 1.1 | c | The digit 1 in the tiles. `.tile .num` has `font-variant-numeric:tabular-nums` and `letter-spacing:-.03em`. Tabular numbers swap in Space Grotesk's wide "1" with a foot, and the tight spacing pushes it into the next digit. Checked by drawing the same digits with and without it. | Remove `tabular-nums` from `.tile .num` and set `letter-spacing:0`. The font stays. | `crops/tiles_390.png` | Nothing pins it. `NEW_CSS` in `disease_page.py`. |
| 1.2 | d | One tile has a teal edge. The rule is `a.tile:hover{border-color:var(--teal)}`. A phone keeps `:hover` on the last thing tapped, so the tapped tile stays teal. On a page with no proteins the third tile is a `div`, not a link, and never gets it. | Wrap the hover rule in `@media(hover:hover)`. Add `a.tile:active{background:var(--mist)}` so a tap still answers. | not drawn. On a touch phone emulated at 360 px, a tapped tile showed the teal edge with `:hover` on in one run of two; a tap gives it focus but no focus ring (`:focus-visible` is off). The hover rule is the only rule that can turn a tile's edge teal. | Nothing pins it. |
| 1.3 | f | Two stacked grey notes on one card: a grey `.proof-note`, a gap, then the grey `.no-path` box ("…so no path is shown."). | `.no-path` loses its box and becomes plain small muted text. Two `.proof-note` lines in a row join into one box. | `crops/card_asfotase_390.png` | `.proof-note` and `.no-path` live in `web/index.html`, so the old page and the print view change too. Searched: `test_approval_proof.py`, `test_label_limit_line.py`, `test_no_regulator_line.py`, `test_print_page.py`, `test_wider_labels_2_63.py`, `test_withdrawal_line.py` name `proof-note`. |
| 1.4 | g | Protein rows are uneven: a short full name sits beside the symbol, a long one drops below it. | The full name always sits on its own line under the symbol, lined up with it. | `crops/proteins_390.png` | Nothing pins `.prow`, `.pname`, `.plist`. |
| 1.5 | h | The pinned safety line is 51 px at 375 to 412 px (two lines), but **67 px at 320 and 360 px** (three lines). | Padding 9 → 8 px on phones. Under 375 px the shield picture is not drawn, which gives the words room for two lines: 67 → 49 px. Every word stays, and it stays pinned. | `crops/safety_360.png` | `.safety` is in `web/index.html`: `test_design_pass.py`, `test_small_words.py`, `test_address_back_3_27.py` (it measures the line's height). **Layout of the safety line: Kashish should see the picture before it ships, though no word changes.** |
| 1.6 **→ G15** | – | Small tap targets on the page (measured): "Show more" 36 px, "Print this page" 39, "Newest approval first" and "A to Z" 37, "How to read a card" 15. | Give each `min-height:44px`. | in the mockups | `.order-switch`, `.card-help`, `.about-more` are in `web/index.html`. |
| 1.7 | – | Two tile styles on one page (the scout's finding, checked in the CSS): the top tiles are 24 px Space Grotesk, left-aligned; the left-out numbers are 26 px, centred, in the system face. | The left-out numbers take the top tiles' style. | `crops/left_out_390.png` | `.count` is in `web/index.html`; the guide may show the same box. Searched: the `left-out` tests check numbers, not looks. |

### Tier 2: layout changes (markup moves, no new words)

| # | Issue | What is wrong, and where | The fix | Before / after | What could break |
|---|---|---|---|---|---|
| 2.1 | a | The New clues tab (section 2). | Treatment A. Markup: each tab gets `<span class="tab-name">`; the New clues tab and its "On this page" link get the star (an inline SVG, `aria-hidden`). CSS: drop the dashed edge, add the thin line, navy when open, number under the name at 540 px and below. | `crops/tabs_390.png`, `crops/tabs_360.png` | `test_the_tab_numbers_are_todays` reads the tab's text ("Approved (12)"): keep one space between name and number. The script rewrites tabs (`role="tab"`, the count): check it keeps the new span. `test_contrast_g3.py`. |
| 2.2 | k, j | Block order on a phone: name → also called → description → Show more → source → the line under the name → **Print** → **How we know** → tiles → tabs. The first fact (the tiles) starts 806 to 985 px down. | New order (section 5): name → the line under the name → description (3 lines on a phone) → tiles → tabs → cards → proteins → How we know → left-out numbers → Print and New search. | `*_before_390_first.png` against `*_after_390_first.png` | `test_how_we_know_names_the_release_and_both_dates`, `test_with_no_script_nothing_that_needs_one_is_drawn` (`print-line`), the print tests that click `#print-page`. The script looks parts up by id, so ids must not change. |
| 2.3 | k | "Also called" (2 lines) plus description (4 lines) plus "Show more" plus "Source: Open Targets" take 203 px on a phone. The breadcrumb's last part repeats the heading right under it. | On phones: description folds at 3 lines; "Also called" shows after "Show more"; "Show more" and "Source: Open Targets" share one row (the source stays visible). The last breadcrumb part is hidden from eyes on phones and kept for screen readers. With no script everything shows whole, as today. | first-screen shots | `test_disease_description.py`, `test_names_and_the_breadcrumb_stay_plain_text`. Search engines still get the whole text. |
| 2.4 | g | On a wide screen each protein row is two stacked lines of different lengths. | From 760 px: two fixed columns, name on the left, "Linked to this disease by" on the right. | `crops/proteins_1280.png` | Nothing pins it. Rows with no "Linked by" words still look shorter (see 3.6). |
| 2.5 | k | Gaps between blocks are 14, 16, 22 and 46 px with no pattern. | One step of 16 px between blocks in the top part, 40 px before each section. | full-page shots | Nothing pins it. |
| 2.6 | – | Empty states differ (the scout's finding, seen on the empty page): an empty Approved tab is a bold sentence in a box; an empty In trials tab is a small grey line. | "No medicine in this data is being studied for this disease." gets the same box as the Approved empty words. No word changes. | not drawn | `#studied-note` is filled by the script too. |
| 2.7 | – | The tile row changes shape: 3 tiles across, or 4 in a 2 × 2 grid when the wider-group tile shows, with rows of 81 and 65 px. At 360 px a three-across label wraps to 3 lines. | Leave the shape. Fixing it costs first-screen height: one tile per row adds about 70 px, and the labels are signed words that cannot be shortened here. After G16 the wider-group tile matters more, not less, because the tab no longer counts those cards. | – | Parked on purpose. |

### Tier 3: needs a decision or new words

| # | Issue | What is wrong | The proposal | Before / after | Needs |
|---|---|---|---|---|---|
| 3.1 **→ G16 for Approved (decided 12 A)** | b | Tile and tab disagree. Fragile X: tile "0 medicines approved for it", tab "Approved (1)". PAH: 11 and 12. Rheumatoid arthritis: **51 and 119**. The tab adds the narrower and wider folded boxes; the tile does not. | The count rule in section 4: the tab counts the main list only. | `crops/tabs_390.png`, `crops/tiles_390.png` | Approved: decided, ticket G16. Still open: the New clues tab and its opposite-way box (**question 1**). Pinned by `test_the_tab_numbers_are_todays`, the browser comparison test, `scripts/smoke_live.py` (G5), and by search `test_pages_p4.py`, `test_no_regulator_box.py`, `test_wrong_approvals_box.py`, `test_withdrawal_line.py`, `test_no_score_in_trials_3_62.py`. |
| 3.2 **→ G15** | – | Heritable PAH's tile reads "1 medicines in trials for it". | **W210** and **W211**: with exactly one, the tile says "medicine". | `crops/tiles_390.png` | Signature on W210, W211. `test_the_fact_tiles_use_the_main_list` pins "1 medicines in trials for it". |
| 3.3 **→ G15** | e | "Forms: Asfotase Alfa" right under the name "Asfotase Alfa". | The Forms line is not drawn when its only form is the name itself. A medicine with two or more forms keeps the line. | `crops/card_asfotase_390.png`, `crops/card_sotatercept_390.png` | Issued as G15. The scout counted the Forms line identical to the name on 2,320 of 2,665 cards (87%; not recounted by me). `test_more_in_trials.py`, `test_new_in_trials.py`, `test_api.py`, `test_caution_once.py`, `test_protein_sentence.py` name the Forms line. |
| 3.4 | i | Labels that sound like our own notes: "Left-out counts", "Unclear link", "1 record". | **W212**, **W213**, **W214** (table below). The record count also moves from beside the name to the card's foot, next to "Source record", so a long medicine name gets the whole row. | `crops/left_out_390.png`, `crops/card_sotatercept_390.png` | **Question 6.** "Unclear link" is in `test_api.py`, `test_condensed_guide.py`, `test_guide_and_front_page.py`. "record(s)" is in many card tests, including `test_hide_zero_records_t13.py`, `test_card_words_3_10.py`, `test_guide_card_3_9.py`. The guide and the left-out box must change together with the page. |
| 3.5 | l | Asfotase alfa shows on fragile X and on heritable PAH as "Approved for hereditary disease, a wider group the database puts this disease in." Nearly every genetic disease sits inside "hereditary disease", so that card would appear on thousands of pages and tells the reader nothing about this disease. | Add "hereditary disease" to `moonlight/broad_groups.json` under decision 25N-9 (no wider-group box for groups that are too broad). Fragile X's Approved tab then shows its live empty words, and its page stays listed because it has 28 medicines in trials. | not drawn | **Question 4.** A data entry under an existing rule. The ticket must read the group's id from the data, not from memory. Fragile X's search description (W203) loses "1 approved for a wider group". |
| 3.6 | g | Three of fragile X's six proteins (GABBR2, GABBR1, PDE4D) have no "Linked to this disease by" line. The engine names six kinds of evidence; these proteins are linked by a kind it does not name. | Leave as it is after 1.4 and 2.4. Naming a seventh kind is a rule change, not polish. | `crops/proteins_390.png` | Parked. No question. |
| 3.7 | m | Fragile X's description from Open Targets contains an outdated, hurtful term inside the protein's old name. The protein list on the same page shows the current name, also from Open Targets ("fragile X messenger ribonucleoprotein 1"). | Options in question 5. | not drawn | **Question 5.** |
| 3.8 | – | Found while looking: the "Did you mean" page for `/disease/birt-hogg-dube-syndrome` offers "Birt-Hogg-Dube syndrome" and "Birt-Hogg-Dubé syndrome". A reader cannot tell them apart. | Show something that differs under each choice, for example each one's numbers of approved and in-trials medicines. | not drawn | Parked for a later ticket; it needs its own words. |

### New words (all unsigned)

| No. | Proposed words | Replaces | Where |
|---|---|---|---|
| W210 | medicine in trials for it | "medicines in trials for it", only when the number is 1 | tile |
| W211 | medicine approved for it | "medicines approved for it", only when the number is 1 | tile |
| W212 | Medicines left out of this page | "Left-out counts" | heading of the left-out box |
| W213 | No test in people yet for this disease | "Unclear link" | left-out box (her own words of 15 Nov: "no test in people has started") |
| W214 | 1 record in the database / {n} records in the database | "1 record" / "{n} records" | Approved cards |

In the mockups these have a dotted amber line under them. The line is not part of the design.

---

## 4. The count rule

> **Every number counts only the cards listed straight under its own words. A box of medicines that were set aside is never added into a tab's number and shows its own number in its heading. Where a tab's list is split into parts, the parts add up to the tab's number. A tile and a tab with the same meaning always show the same number.**

What that means for each number on the page:

| Number | Counts | Today | Change |
|---|---|---|---|
| Tile "medicines approved for it" | cards on the main Approved list | the same | none |
| Tab "Approved" | cards on the main Approved list | main list + narrower box + wider box | **yes** |
| Box "Approved for a narrower disease" | its own cards (set aside) | its own cards, and also inside the tab's number | leaves the tab's number |
| Box "Approved for a wider group", and the tile of the same name | its own cards (set aside) | its own cards, and also inside the tab's number | leaves the tab's number |
| Box "…no regulator record…" | its own cards (set aside) | the same; not in the tab's number (24 Nov) | none |
| Box "…They look like mistakes." | its own cards (set aside) | the same; not in the tab's number | none |
| Tile "medicines in trials for it" and tab "In trials" | every medicine in trials: the main list plus the tab's boxes, which are **parts** of the list, not set aside | the same sum | none to the rule; one bug below |
| The In trials boxes | their own cards. "Medicines found only on ClinicalTrials.gov" counts **trials** and says so ("420 trials") | the same | none |
| Tab "New clues" (browser only) | cards on the main clue list | main clue list + the "opposite way" box | **yes** |
| Box "These push the opposite way…" | its own cards (set aside, 23 Nov) | its own cards, and also inside the tab's number | leaves the tab's number |
| Tile "proteins linked to it"; "Showing 6 of 1,429" | all linked proteins; rows shown | the same | none |

Why the two folded Approved boxes and the opposite-way box are "set aside": each card in them says why it does not truly sit under the tab's name ("Not listed as approved for this exact disease", "push the opposite way"). The In trials boxes are different: every medicine in them is in trials for this disease.

Read from the live site at 360 px on 3 Dec, with scripts on. **Bold** marks a tile and tab that disagree today.

| Page | Tile approved | Tab Approved today → rule | Narrower | Wider | No regulator | Mistakes | In trials tile / tab | New clues today → rule | Opposite way |
|---|---:|---|---:|---:|---:|---:|---|---|---:|
| Fragile X | 0 | **(1)** → (0) | – | 1 | – | – | 28 / 28 | (14) → (14) | – |
| PAH | 11 | **(12)** → (11) | – | 1 | 1 | 1 | 79 / 79 | (50) → (49) | 1 |
| Heritable PAH | 0 | **(14)** → (0) | – | 14 | – | – | 1 / 1 | (90) → (90) | – |
| Rheumatoid arthritis | 51 | **(119)** → (51) | 8 | 60 | 12 | 8 | 310 / 310 | (76) → (73) | 3 |
| C3 glomerulopathy | 2 | (2) | – | – | – | – | 7 / 7 | (3) | – |
| Empty page | 0 | (0) | – | – | – | – | 0 / 0 | (0) | – |
| Epilepsy | 23 | **(24)** → (23) | 1 | – | 31 | – | 59 / 59 | (74) → (69) | 5 |
| Hemophilia A | 21 | **(31)** → (21) | – | 10 | – | 2 | 20 / 20 | (27) → (24) | 3 |
| Type 2 diabetes | 44 | **(80)** → (44) | – | 36 | 6 | 16 | 398 / 398 | (11) → (9) | 2 |
| Lupus | 8 | **(10)** → (8) | – | 2 | – | – | 174 / 174 | (61) → (47) | 14 |
| Asthma | 48 | (48) | – | – | 20 | 4 | 268 / 268 | (126) → (102) | 24 |
| Huntington disease | 2 | **(6)** → (2) | – | 4 | – | 4 | 47 / 47 | (174) → (174) | – |
| Parkinson disease | 21 | (21) | – | – | 23 | – | 228 / 228 | (94) → (46) | 48 |
| Cystic fibrosis | 13 | (13) | – | – | 1 | 1 | **478 / 479** | (2) → (1) | 1 |

What the table shows:

- Tile and tab disagree on 9 of these 14 pages, always for the same reason: the tab adds the narrower and wider boxes.
- Epilepsy: the tab says 24 and the tab holds 55 cards (23 + 1 + 31). Under the rule the tab says 23, and each box says its own number, so every card is counted exactly once and in the place it sits.
- The New clues tab has the same habit: on Parkinson disease it says 94, and 48 of those are in the folded opposite-way box.
- **A separate bug, cystic fibrosis:** the server sends tile 478 and tab (478); after the page's script runs, the tab says (479) while the tile stays 478. Issued as G17.
- Every box heading already equals the cards inside it on all 14 pages.

Things that stay:

- The live line "1 more approved medicine is in the folded box below." stays and keeps counting the narrower and wider boxes only.
- The honest cost: on heritable PAH the tab would read "Approved (0)" with 14 cards in the wider-group box inside it. Two things soften that: the tile beside it says "14 approved for a wider group", and that box already opens by itself when the main list is empty.
- The old browser-drawn page (`/?disease=`) must follow the same rule, or the two pages disagree.

---

## 5. Phone-first order

Recommended order, top to bottom:

| # | Block | Why here |
|---|---|---|
| 1 | Header | unchanged |
| 2 | Safety line, pinned | unchanged; always on screen |
| 3 | Breadcrumb, "Disease", the name | says where you are |
| 4 | "What open research data says about medicines and this disease. Nothing here is medical advice." | D-1 called this "the line under the name", but today the whole description sits between them. A first-time reader should meet it second. |
| 5 | Description, three lines, with "Show more" and its source | a carer usually knows the disease; three lines confirm it is the right one |
| 6 | Tiles | **the first facts**, and they jump to the tabs |
| 7 | Tabs, then the open tab's cards | the main content |
| 8 | Proteins most linked to it | for the reader who wants to go deeper |
| 9 | How we know | provenance for the whole page; each card still names its own source |
| 10 | Left-out numbers | bookkeeping |
| 11 | Print this page, New search | actions for someone who has finished reading |

Distance from the top of the page to the first fact (the tiles), in px. A phone screen here is 390 × 844.

| Page | 390 px before | 390 px after | Tabs before | Tabs after | 1280 px before (live) | 1280 px after |
|---|---:|---:|---:|---:|---:|---:|
| Fragile X | 806 | 477 | 982 | 647 | 694 | 532 |
| PAH | 840 | 511 | 942 | 608 | 734 | 532 |
| Heritable PAH | 840 | 511 | 1,015 | 680 | 743 | 581 |
| Empty page | 985 | 656 | 1,088 | 753 | 780 | 635 |

At 360 px (Shreshth's phone; screen taken as 360 × 780) the same distances are:

| Page | Tiles before | Tiles after | Tabs before | Tabs after | Safety line before | after |
|---|---:|---:|---:|---:|---:|---:|
| Fragile X | 846 | 477 | 1,021 | 647 | 67 | 49 |
| PAH | 879 | 511 | 998 | 624 | 67 | 49 |
| Heritable PAH | 879 | 511 | 1,054 | 680 | 67 | 49 |
| Empty page | 1,024 | 656 | 1,143 | 769 | 67 | 49 |

At 360 px today no tile is on the first screen at all. After, the tiles and the tab bar are on it for fragile X, PAH and heritable PAH (`*_after_360_first.png`).

Before, a 390 px phone showed at most the top edge of the tiles on the first screen. After, on fragile X, PAH and heritable PAH the tiles and the whole tab bar are on the first screen. The first medicine card moves up by about 300 px (PAH: 1,296 → 992).

Not proposed: hiding the header's tagline on phones. It would save about 45 px more, but it removes signed words from a page.

---

## 6. Accessibility after the changes

Measured on the mockups in Chromium. No screen reader and no real phone (section 9).

**Contrast** (worked out from the colour codes; small text needs 4.5, pictures and edges 3)

| Pair | Ratio | Result |
|---|---:|---|
| New: white on the open New clues tab, navy `#101F31` | 16.64 | pass |
| New: gold star `#E9B45B` on the navy tab | 8.83 | pass |
| New: the star's navy edge on white (tab not open) | 16.64 | pass |
| New: the thin line beside New clues, `#D5E0E2` on white | 1.35 | decoration only; the star and the place carry the meaning |
| White on the open fact tab `#287D7C` | 4.87 | pass, unchanged |
| Muted text `#566877` on white / on cream | 5.77 / 5.08 | pass, unchanged |
| Text teal `#2F7778` on white / on cream | 5.21 / 4.59 | pass, unchanged (G3) |

No new colour is used. Open and closed tabs differ by fill, not by colour alone.

**Focus order** (Tab key): Moonlight (header) → Moonlight (breadcrumb) → Show more → tiles → at 1280 px the "On this page" links → the three tabs → How to read a card → the open tab → Show more proteins → Corrections (How we know) → Print this page → New search → footer. It matches the reading order, because the blocks move in the HTML, not only on screen.

**44 px targets.** Fixed in the mockups: Show more, Print this page, both order buttons, How to read a card. Tabs are 52 px on phones, 46 px wide. Still under 44 px and **not** fixed here: "Source record" (19 px) and the first-approved year link (15 px); they need a card-foot rethink, so they go in ticket D2-B as a listed item.

**Tabs with no script.** Nothing about how tabs work changes. They stay three real links (`?tab=…#tabs`), the server still sends both fact panels, and the star is a picture inside the link with `aria-hidden`. The tab's read-out stays "New clues (14)".

**Width.** No mockup is wider than its screen (390 at 390, 1280 at 1280).

---

## 7. Questions for Kashish

1. **The tab numbers.** The tile says 11 medicines approved and the tab says 12 (rheumatoid arthritis: 51 and 119), because the tab also counts two of its folded boxes; the New clues tab does the same with its "opposite way" box.
   - **Decided for the Approved tab: 12 A, 3 Dec (ticket G16).** Still to answer, for the other two tabs:
   - **A (recommended): the New clues tab also counts its main list only, and the "opposite way" box shows its own number; the In trials tab keeps adding its boxes, because every medicine in them is in trials for this disease.** Then all three tabs follow one rule.
   - B: leave New clues counting its folded box (Parkinson disease: 94 on the tab, 48 of them folded).
2. **The New clues tab.** Its dashed edge looks unfinished.
   - **A (recommended): a small star, a thin line beside it, and navy when open; no new words.**
   - B: take New clues out of the tab bar and give it its own door under the facts (this changes "three tabs", 13 Nov).
3. **"Forms: Asfotase Alfa" under "Asfotase Alfa".** The line repeats the name when a medicine has only one form.
   - **Settled: issued as ticket G15.** No answer needed here.
4. **Very wide groups.** Asfotase alfa shows on fragile X only because both sit inside "hereditary disease", a group that holds almost every genetic disease.
   - **A (recommended): add "hereditary disease" to the too-broad list (25N-9), so that card is not shown.** The scout names three more wide groups to look at on the weekly sheet (section 12).
   - B: keep showing it in the wider-group box.
5. **The fragile X description.** Open Targets' sentence holds an outdated, hurtful word inside the protein's old name.
   - **A (recommended): a hand list leaves the description out on this one page, we write to Open Targets, and it returns when they fix it.** Nothing is rewritten and no new source is used.
   - B: show it as sourced, as now. (A third way, writing our own sentence, would need a new rule: today no decision lets Moonlight write a disease description, and it would bring in a source beyond the two we allow.)
6. **Plain labels.** "Left-out counts", "Unclear link" and "1 record" sound like our own notes.
   - **A (recommended): sign W212, W213 and W214.** (W210 and W211, the "1 medicine" words, belong to G15.)
   - B: keep today's labels.

---

## 8. Build tickets for MAIN 7

Each ticket: tests first, show them failing, then code. None may change the safety line's words, put a clue or a point in the server's HTML, or change a colour.

### D2-A. Tier 1 quick fixes. Model: Sonnet
- **Scope:** fixes 1.1 to 1.5 and 1.7. CSS only. Fix 1.6 (tap targets under 44 px) is G15.
- **Files:** `moonlight/disease_page.py` (`NEW_CSS` only), `web/index.html` (the `<style>` block only: `.proof-note`, `.no-path`, `.safety-inner`, `.safety svg`, `.order-switch button`, `.card-help`, `.about-more`).
- **Tests to add** (in `tests/test_disease_page_p6.py`, browser part; run each at 360 px and 390 px): the tile number's computed `font-variant-numeric` is `normal`; at 360 px the safety line is at most 52 px tall and holds every word of the safety line; a card with a `.no-path` line has no grey box under a `.proof-note`; "Show more", both order buttons and "How to read a card" are at least 44 px tall.
- **Old tests that pin the look:** `test_design_pass.py`, `test_small_words.py`, `test_address_back_3_27.py` (safety line); the six `proof-note` files in 1.3; `test_print_page.py`.
- **Needs first:** Kashish has seen `crops/safety_360.png`.

### D2-B. Tier 2 layout. Model: Opus
- **Scope:** fixes 2.1 to 2.6. (Tap targets are G15.)
- **Files:** `moonlight/disease_page.py` (`render`, `_about`, `_toc`, `NEW_CSS`, `NOSCRIPT_CSS`), `web/index.html` (the script where it touches the tabs and the description fold; CSS).
- **Tests to add:** in the server's HTML the order is name, the line under the name, description, tiles, tabs; `#print-page` and `#how-we-know` come after the last panel; each tab's text is still "Name (n)"; the New clues tab has no `dashed` border and holds one `aria-hidden` picture; at 360 px all three tabs are the same height and no tab's name wraps; at 360 px and at 390 px the tiles start above 560 px on PAH; with no script the description shows whole and Print is not drawn; no id is used twice.
- **Old tests that pin the look:** `test_the_tab_numbers_are_todays`, `test_tabs_are_real_links_that_work_with_no_script`, `test_how_we_know_names_the_release_and_both_dates`, `test_with_no_script_nothing_that_needs_one_is_drawn`, `test_one_h1_and_no_id_used_twice`, `test_the_server_page_shows_todays_cards_order_counts_and_words`, `test_disease_description.py`, `test_print_page.py`, `test_contrast_g3.py`.
- **Needs first:** question 2.

### D2-C. The count rule for New clues and In trials. Model: Opus
- **Not in this ticket:** the Approved tab (G16) and cystic fibrosis 478 → 479 (G17).
- **Scope:** the New clues tab's number is the main clue list; the opposite-way box keeps its own number. The In trials tile and tab stay the sum of the list and its boxes. Browser only for New clues: the server still never writes a clue number.
- **Files:** `web/index.html` (`draw()`, where the New clues count is written).
- **Tests to add** (browser, at 360 px and 390 px): on a fixture with both lists, the New clues tab's number equals the cards in `#new-cards` and the opposite-way box's number equals its own cards; no clue card is counted twice; the In trials tab equals its list plus its three boxes; the server's HTML still holds no clue number.
- **Old tests that pin today's number:** by search `test_opposite_way_box.py`, `test_snapshot_opposite_way.py`, and the browser comparison test in `test_disease_page_p6.py` (`counts`).
- **Needs first:** question 1 answered A, and a new DECISIONS.md line. Build on G16 so the two do not collide in `draw()`.

### D2-D. Words and the Forms line. Model: Sonnet
- **Not in this ticket:** the "1 medicine" words (3.2) and the repeated Forms line (3.3). They are G15.
- **Scope:** fix 3.4 only: W212, W213, W214, and the record count moved to the card's foot.
- **Files:** `moonlight/disease_page.py` (`W107`, `W108`, `_tiles`, `_top`, `LEFT_OUT_TITLE`, `UNCLEAR_LINK`), `web/index.html` (card drawing, left-out box, guide where it shows the same labels).
- **Tests to add:** the record count sits in the card foot with W214; the left-out box shows W212 and W213; the server page and the script draw the same words.
- **Old tests that pin the words:** the "record" files listed in 3.4; `test_api.py`, `test_condensed_guide.py`, `test_guide_and_front_page.py`.
- **Needs first:** question 6, and Kashish's signature on W212 to W214.

### D2-E. "Hereditary disease" is too broad. Model: Sonnet
- **Scope:** fix 3.5. One entry in `moonlight/broad_groups.json`.
- **Files:** `moonlight/broad_groups.json`, a fixture for the test.
- **Tests to add:** from a saved fragile X response, asfotase alfa is in no Approved box; a medicine approved for a group that is not on the list still shows.
- **Old tests:** `test_broad_groups.py`, `tests/broad_3_18.py`, the hand-list snapshot test, `scripts/smoke_live.py` (G5 checks fragile X's shape).
- **Needs first:** question 4. The ticket reads the group's id from the live data or a fixture.

### D2-F. The fragile X description. Model: Sonnet
- **Scope:** fix 3.7, option A: a hand list of descriptions left out, one entry, with its reason and date.
- **Files:** a new hand list in `moonlight/`, `scripts/build_pages.py`, `moonlight/engine.py` or `api.py` where the description is passed on.
- **Tests to add:** fragile X's page has no description block and no "Source: Open Targets" line under the name; PAH's is untouched; the hand list refuses an entry with no reason.
- **Old tests:** `test_disease_description.py`.
- **Needs first:** question 5 and a new DECISIONS.md line. Someone writes to Open Targets.

Order: D2-A can go now, after G15 lands (both touch the same CSS). D2-B after question 2. D2-C after G16 and question 1. D2-D, D2-E and D2-F each wait for their question.

---

## 9. What I did not check

- `DESIGN_SCOUT_DS1.md` and its screenshots were not in the repo.
- The tests in "Pinned by" were found by searching for words, classes and ids. I did not read each one, and I ran no test: nothing they test was changed.
- Rheumatoid arthritis and complement 3 glomerulopathy were measured and their first screens captured, but I did not study their full pages card by card.
- The teal tile edge (1.2): seen once in two runs on an emulated touch phone at 360 px, not on a real phone. A real phone may also keep the edge until the next tap elsewhere; I could not test that.
- The font on the not-found and "Did you mean" pages: in Chromium at 360 px Space Grotesk loads on both (section 11). I could not make the fallback font appear, so I cannot confirm that item.
- The 1280 px mockups are made from a page drawn at 390 px, so "Show more" shows on them where the live wide page sometimes hides it. The 1280 px "before" distances in section 5 are from the live page, not the mockup.
- The mockups cut long card lists and say so in a dashed note. The In trials tab was not redrawn or studied; its cards get the same card fixes but I did not look at them.
- No screen reader, no keyboard-only run, no real phone, no iOS Safari. Contrast is worked out from colour codes.
- Whether the page's script keeps the new `tab-name` span when it redraws the tabs: not tried. The mockups have no page script.
- The print view after 1.3 and after the Print button moves: not checked.
- The id of "hereditary disease" and how many pages show a card through it: not looked up. "Thousands of pages" in 3.5 is my reasoning from how wide the group is, not a count.
- Why GABBR2, GABBR1 and PDE4D have no "Linked by" line: I read the six named kinds in `engine.py`; I did not look at those proteins' evidence.
- Asfotase alfa and the fragile X wording were read from the live page only. I opened no official label.

---

## 10. Mockups and pictures

All in `docs/disease_polish/`. Remake with `node docs/disease_polish/build.js`, then `node docs/disease_polish/crops.js`, then `python3 docs/disease_polish/pair.py`. The yellow strip at the top of each mockup and the dashed "Mockup note" lines are not part of the page.

Each saved HTML file is the live page with every script, template and the New clues panel removed. `build.js` stops if a New clue's name is left in a file. The number on the New clues tab is written by three lines of script at the end of the file, as the live page's own script does.

First screens at 360 px (360 × 780): `<name>_before_360_first.png` and `<name>_after_360_first.png` for `fragile_x`, `pah`, `hpah` and `empty`.

| Page | HTML before / after | 390 px whole page | 390 px first screen | 1280 px whole page |
|---|---|---|---|---|
| Fragile X | `fragile_x_before.html`, `fragile_x_after.html` | `fragile_x_before_390.png`, `fragile_x_after_390.png` | `fragile_x_before_390_first.png`, `fragile_x_after_390_first.png` | `fragile_x_before_1280.png`, `fragile_x_after_1280.png` |
| PAH | `pah_before.html`, `pah_after.html` | `pah_before_390.png`, `pah_after_390.png` | `pah_before_390_first.png`, `pah_after_390_first.png` | `pah_before_1280.png`, `pah_after_1280.png` |
| Heritable PAH | `hpah_before.html`, `hpah_after.html` | `hpah_before_390.png`, `hpah_after_390.png` | `hpah_before_390_first.png`, `hpah_after_390_first.png` | `hpah_before_1280.png`, `hpah_after_1280.png` |
| Empty page | `empty_before.html`, `empty_after.html` | `empty_before_390.png`, `empty_after_390.png` | `empty_before_390_first.png`, `empty_after_390_first.png` | `empty_before_1280.png`, `empty_after_1280.png` |

Before/after crops, in `docs/disease_polish/crops/`: `tabs_390.png`, `tabs_360.png`, `tiles_390.png`, `card_asfotase_390.png`, `card_sotatercept_390.png`, `proteins_390.png`, `proteins_1280.png`, `safety_360.png`, `left_out_390.png`, `page_foot_390.png`.

`facts.json` holds the measurements behind sections 5 and 6.

The "after" mockups are drawn with the recommended answers to questions 1, 2, 3 and 6, except that the New clues tab's number is left as the live page wrote it (question 1's open half is not drawn). Questions 4 and 5 are not drawn: the asfotase alfa card and the fragile X description are still there.

---

## 11. MAIN 7's notes of 3 Dec, checked

**360 px.** Confirmed on the live site at 360 px (and 320 px):

- All three tabs wrap to two lines there whenever any number has two or more digits (tab height 53 px, against 46 px at 375 px and up). With the dashed edge, the New clues tab is the one that looks broken. In the mockups every tab is two lines on purpose at every phone width (52 px), so nothing wraps by itself: `crops/tabs_360.png`.
- The safety line is three lines, 67 px, on every page including the not-found and "Did you mean" pages. After: two lines, 49 px.
- The teal edge on one tile: see fix 1.2. It is a stuck `:hover`, not a focus ring. A tapped tile does keep focus, but the page draws a focus ring only for keyboard focus.
- The mockups now have first-screen shots at 360 px, and every ticket's tests name 360 px as well as 390.

**The count problem.** Confirmed and widened: section 4 now covers the tiles, all three tabs, each folded box and the New clues tab's opposite-way box, with 14 live pages. I measured 9 of my 14 pages with tile and tab disagreeing (I do not know which 11 pages the scout used). Epilepsy is as MAIN says: tab 24, 55 cards. One more bug turned up on cystic fibrosis (478 against 479).

**The four G15 items.** Confirmed only; no more time spent:

| Item | Confirmed? | Where |
|---|---|---|
| "1 medicines in trials for it" | Yes. Heritable PAH, in the server's HTML. | fix 3.2 |
| "Forms: X" when X is the name | Yes. Asfotase Alfa, Sotatercept, Selexipag, Macitentan, Riociguat and more. Beraprost ("Beraprost, Beraprost Sodium") must keep its line. | fix 3.3 |
| Tap targets under 44 px | Yes: Show more 36, Print this page 39, the two order buttons 37, How to read a card 15, Source record 19, the approval-year link 15. | fix 1.6 |
| Font fallback on the not-found and "Did you mean" pages | **Not reproduced.** At 360 px in Chromium both pages preload and use Space Grotesk for the heading. It may show only on a slow first load (the font is set to swap in late) or in another browser. G15 should first find a way to see it. | – |

G15 changes the same lines as fixes 1.6, 3.2 and 3.3, so tickets D2-A and D2-D now say to skip what G15 has done.

---

## 12. The design scout's findings (DS1), gone through

"Checked" means I measured it myself on the live site or read it in the code. "Scout's number" means I am passing it on unchecked.

| Scout's finding | Checked by me? | Where it lands |
|---|---|---|
| Tile and Approved tab disagree on 9 of 11 pages | Checked on fragile X, heritable PAH, PAH, RA, T2D, epilepsy (same numbers). AML, Cushing, Wolcott-Rallison: scout's numbers. | Decided 12 A, ticket G16 |
| The Approved tab leaves out the "no regulator" and "mistakes" boxes (epilepsy 24 against 55, asthma 48 against 72, T2D 80 against 102, RA 119 against 139) | Checked: all four match my counts | Section 4: those boxes are set aside and show their own number. G16 |
| New clues counts the cards folded in the opposite-way box (asthma 126, about 24 folded) | Checked: asthma 102 + 24 | Question 1, ticket D2-C |
| 3 or 4 tiles; rows 81 and 65 px; labels wrap to 3 lines | Checked (81 and 65 px; 3 lines at 360 px) | Fix 2.7, parked with the reason |
| "N records" reads like a score | Not a measurement. I agree: it sits where a score would. | Fix 3.4, W214, moved to the card's foot |
| Fragile X's wider box opens by itself, PAH's is folded | Checked in the code: the box opens when the main list is empty | Leave. It is the rule that softens "Approved (0)". |
| PAH In trials says 79 but shows 44 with "Show all 48" and "Show all 27" | Checked in the code: each box shows 20 first (4 + 20 + 20) | Leave. The number is true and the buttons say how many more. |
| The digit 1; "1,429" jammed | Checked, and the cause found | Fix 1.1 |
| Tab digits are a different face from tile digits | Checked in the CSS (tabs use the system face) | Leave: tabs are labels, tiles are display numbers. Fix 1.7 makes the two tile styles one. |
| Dashed tab; small square in the desktop rail | Checked | Fix 2.1 (the rail gets the star too) |
| Teal border and tab wrapping not seen at 390 px | Checked: both belong to 360 px | Section 11 |
| Forms line identical on 87% of cards | Scout's number | G15 |
| 459 cards with 2 or more note boxes, 95 with 3 or more, one RA card with 4 | Scout's number. I looked at one two-note card. | Fix 1.3 joins neighbouring grey notes. **I did not look at a 3- or 4-note card**; D2-A must test one from RA. |
| Protein rows 50 to 93 px (fragile X), 93 to 129 px (PAH) | Seen, not measured row by row | Fixes 1.4, 2.4, and 3.6 parked |
| Gaps of 6, 10, 15, 16, 22, 8, 22, 46 px | I measured 14, 16, 22, 46 between the big blocks | Fix 2.5 |
| Two tile styles | Checked in the CSS | Fix 1.7 (new, drawn) |
| Safety line 50.9 px, 6% of the screen; header and safety line 20.7% | Checked: 51 px at 390, 67 px at 360 | Fix 1.5. Not proposed: shrinking the header (it removes signed words from view). |
| No body text reaches 16 px on a phone | Checked in the CSS: body is 15 px, most lines 11 to 14 | **Parked for a ticket with Sidha.** Raising the base size reflows every card and the guide's 4,000 px height test. It is the biggest readability win not in this review. |
| Tap targets under 44 px | Checked | G15 |
| Metformin on fragile X lists 15 pathway proteins one by one | Scout's finding; I did not open that card | Parked. Folding a card's protein list needs its own words ("Show all 15 proteins") and a look at the direction rule: every result must show up or down. |
| Empty states differ | Checked on the empty page | Fix 2.6 (new) |
| "Did you mean": two near-identical links, a quarter screen empty | Checked | Fix 3.8, parked; G15 has the page's header |
| Desktop column about 730 px of 1280, right side empty | Checked: 760 px column, rail on the left | Leave. A reading column should not be wider, and the right side is where medicine and protein links will want room later. |
| First card at 1.5 screens, pages of 41 to 96 screens on New clues | First card: checked (1,296 px on PAH, 992 px after). Page lengths: scout's numbers. | Section 5 for the top. Long lists are parked: "20, then Show all" already exists on the trial boxes and could be reused for New clues and long Approved lists in a later ticket. |
| Title block 473 to 507 px; "How we know" 143 px | Checked (143 px; title block within that range) | Fixes 2.2, 2.3 |
| Wider groups too wide: "hereditary disease", "endocrine system disorder" (Cushing), "rheumatic disorder" and "arthritic joint disease" (RA) | Only "hereditary disease" checked | Question 4 and ticket D2-E for "hereditary disease". The other three go on Kashish's weekly sheet with their cards listed: "rheumatic disorder" and "arthritic joint disease" are near enough to RA that I would not drop them unseen. |
| Labels a first-timer may not know | Agree | "Left-out counts", "Unclear link", "N records": W212 to W214. "1 medicines", "Forms:": G15. "Not approved anywhere" is clear enough to keep. The rest ("path", "Up" and "Down", "pieces of one machine", trial phases, "Status unknown · Expected to end 2021") are explained in "How to use Moonlight"; rewording them is a guide-and-card ticket of its own, not polish. |
| Benchmarks | Not checked; ideas only | Two are already in this review's direction: open one section and fold the rest (the description fold, facts first), and one fixed order per card. Paging long lists is the parked item above. |
