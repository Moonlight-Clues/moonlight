# DW3: an index for the listed disease pages

**Status: design study, third version (3 Dec 2026), with DA2 read in full and folded in. Nothing here is built or live. Every new word below is a proposal, unsigned.** It follows Kashish's 1 Dec decisions in `PAGE_DESIGN.md` and does not reopen them.

DA2's Part 3 measures are now the acceptance checks in section 9, each with what the mockups measure today.

- Mockups (390 px, real names): `docs/index_design/mock_diseases.html` and 27 pages `mock_letter_<x>.html`, drawn by `make_mockups.py` with the live site's own CSS. They are plain pages with no script, and they link to each other, so they can be tapped through.
- Shots: `docs/index_design/*.png`, taken by `shoot.js` **with scripts turned off**. The same script writes `measures.json`. `check.js` tests the mockups against DA2's measures and writes `checks.json`.
- Counts: `docs/index_design/counts.json`. The 3,273 rows: `listed.json`.

## What changed from the first version

| | First version | Now (DA2) |
|---|---|---|
| Shape | one long page | `/diseases` is the letter grid; each letter has its own page |
| Letter buttons | 38 px wide, no counts | 67 × 60 px, each with its count |
| Rows | name + two numbers, 44 px | name only, 56 px |
| Sorting | plain alphabet | natural: type 2 before type 10 |
| Long letters | one stretch | C, P and A get two-letter headings to jump to |
| Filter box | yes, needs a script | gone. Every page works with scripts off |
| 0–9 group | at the end | first, as DA2's measure 8 asks |
| Keyboard | no skip link | "Skip to the list" is the first thing Tab reaches |

## The short answer

`/diseases` is a small page: one sentence, then 27 big letter buttons, each showing how many diseases it holds. Tapping C opens `/diseases/c`, a page of names. Every row is one link. No page needs a script.

The reason to build it: **no page on the site links to the disease pages.** The home page's Quick start chip is a button, not a link, and no disease page links to another. The sitemap was switched on during 3 Dec (it answered 404 at my first check and holds 3,273 addresses now), so search engines have a list. People still have no page to browse.

![The /diseases landing](docs/index_design/landing_390_full.png)
![The page for C](docs/index_design/letter_c_390_first.png)

## Where the numbers come from

I ran the site's own page build (`scripts/build_pages.py`) on the pinned Open Targets 26.09 copy and the pinned trials file of 3 Dec. Both checksums match the pins. It made 20,562 pages: **3,273 listed**, 17,289 kept but unlisted. The 3,273 are picked by the sitemap's own function (`build_sitemap.listed_slugs`), so the index and the sitemap cannot disagree. **The live sitemap agrees: its 3,273 addresses are exactly my 3,273, none missing, none extra.** DA2 opened every one and found no dead link and no duplicate name.

## 1. Addresses

| Address | What it is |
|---|---|
| `/diseases` | the landing: the letter grid |
| `/diseases/a` … `/diseases/z` | one page per letter, 26 of them |
| `/diseases/0-9` | names that start with a number, first in the grid |
| `/disease`, `/disease/`, `/diseases/` | sent on to `/diseases` (301) |
| `/diseases/C` | sent on to `/diseases/c` (301) |
| `/diseases/anything-else` | Moonlight's not-found page |

Plural for the shelf, singular for one book: `/diseases` and `/disease/cystic-fibrosis`. The live breadcrumb already says "Diseases" (W104).

What the live site does today (checked 3 Dec): `www.moonlightclues.com` sends everything to `moonlightclues.com`. `/diseases`, `/disease`, `/disease/`, `/medicines` and `/proteins` all answer 404 with the bare text `{"detail":"Not Found"}`, not Moonlight's not-found page. `/sitemap.xml` now answers with the 3,273 disease addresses, and `robots.txt` names it.

## 2. The sentence that says what a disease is

It sits on the landing only. Both are 15 words.

- **A (recommended):** "A disease is something that goes wrong in the body and makes a person unwell."
- **B:** "A disease is a sickness: a part of the body stops working the way it should."

A stays true for more rows. B's "a part of the body" fits asthma but fits an infection less well.

**Something Kashish should know.** The listed pages include things most people would not call a disease, because Open Targets keeps them in the same drawer: about 400 signs and symptoms ("Abdominal pain", "Drowsiness", "Freckles"), 18 operations ("Amputation", "Cesarean section", "Contraception", "Kidney transplant") and one mouse disease. On single pages nobody notices. On a list under a sentence that defines "disease", they show. This study does not change which pages are listed. It proposes one honest line:

> "3,273 diseases have at least one approved medicine or one trial in the database. Each has a page. The database also files some signs, like pain, and some operations under diseases. They are on this list too."

## 3. Layout

### A. A to Z (the design)

**The landing is the letter grid.** 27 buttons, five across on a phone, with 0–9 first. Each shows its letter and its count. The smallest is 67 × 60 px. The whole landing is 1.5 phone screens.

| A | B | C | D | E | F | G | H | I |
|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 335 | 136 | **359** | 128 | 134 | 87 | 111 | 237 | 132 |

| J | K | L | M | N | O | P | Q | R |
|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 14 | 28 | 121 | 230 | 129 | 111 | 355 | 1 | 107 |

| S | T | U | V | W | X | Y | Z | 0–9 |
|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 234 | 126 | 56 | 64 | 19 | 10 | 3 | 4 | 2 |

Every letter has at least one entry, so no button is dead. Q has one ("Quadriplegia"). **0–9** is its own group at the start, with two names: "15q11q13 microduplication syndrome" and "22q11.2 deletion syndrome".

**Each letter page** has: the breadcrumb (Moonlight › Diseases), the heading, one count line, the names, then "← B" and "D →" to step to the next letter, then the same letter grid again under "Other letters" with this letter filled in.

![The end of a letter page](docs/index_design/letter_c_390_end.png)

**Natural sort.** Numbers inside a name sort as numbers. It moves six rows today, and they are the ones a reader would notice:

![Natural sort](docs/index_design/natural_sort_390.png)

Before, "type 10" and "type 11" came ahead of "type 2". "Vitamin B deficiency" now comes before "Vitamin B12 deficiency". Capitals do not matter: "CADASIL" sits between "Cachexia" and "Calcification".

**Two-letter headings for C, P and A.** These three have over 300 names each. Their page starts with a row of jump buttons, and the list is cut under headings.

![Jumped to Co](docs/index_design/letter_c_390_jumped.png)

| Letter | Jump buttons |
|---|---|
| C (359) | C3 1 · Ca 53 · Cd 2 · Ce 52 · Ch 93 · Ci 9 · Cl 15 · **Co 100** · Cr 13 · Cu 11 · Cy 10 |
| P (355) | Pa 55 · Pe 54 · Pf 1 · Ph 13 · Pi 16 · Pl 24 · Pm 1 · Pn 9 · Po 53 · Pr 82 · Ps 17 · Pt 3 · Pu 20 · Py 7 |
| A (335) | Ab 18 · Ac 60 · Ad 29 · Ag 9 · Ai 6 · Al 40 · Am 11 · An 56 · Ao 10 · Ap 7 · Ar 15 · As 14 · At 25 · Au 33 · Av 1 · Az 1 |

Each jump button is at least 56 × 44 px. Each heading has an "↑ Top" link.

**How long on a phone** (390 × 844, rows 56 px, measured):

| Page | Rows | Phone screens |
|---|--:|--:|
| Landing | 27 buttons | 1.5 |
| C | 359 | 26.9 |
| P | 355 | 26.9 |
| A | 335 | 25.7 |
| H | 237 | 17.5 |
| S | 234 | 17.3 |
| M | 230 | 17.0 |
| Q (shortest) | 1 | 1.4 |

With the two-letter headings, the longest stretch with no heading on C, P or A is "Co": 100 rows, about 7 screens.

**A note for Main.** H, S and M have no two-letter headings, so each is about 17 screens in one stretch. That is longer than any stretch on C, P or A. If the rule were "over 200 names" in place of "over 300", those three would get headings too (H would be He 104, Hy 84 and four small ones). I kept DA2's three letters. This is cheap to change.

The biggest letter page is 36 KB of HTML before squeezing.

### B. By body area (looked at, not recommended)

![By body area](docs/index_design/areas_390_full.png)

- **2,092 of the 3,273 (64%) sit in two or more areas** as Open Targets sends them. One has 9.
- Five of the 26 "areas" are not body areas: `phenotype` (1,313 diseases carry it), `biological_process` (55), `medical procedure` (18), `measurement` (5), `non-human animal disease` (1). Setting those aside: 1,773 (54%) are in two or more body areas, 1,028 in exactly one, **472 (14%) in none**.
- Listed under every area they belong to, 3,273 diseases become 6,116 rows.
- **Pulmonary arterial hypertension is under "cardiovascular disorder" only, not under lungs.** Type 2 diabetes is under three areas, one of them "gastrointestinal disease".

Names that read badly, with a plain label for each (22 new words to sign if this were ever built):

| Open Targets' name | Plain label | Listed |
|---|---|--:|
| cancer or benign tumor | Cancer and other tumors | 817 |
| genetic, familial or congenital disease | Born with it, or runs in families | 698 |
| nervous system disorder | Brain and nerves | 573 |
| musculoskeletal or connective tissue disease | Bones, muscles and joints | 341 |
| gastrointestinal disease | Stomach and gut | 310 |
| endocrine system disorder | Hormones and glands | 308 |
| immune system disorder | The body's defences | 294 |
| infectious disease | Infections | 285 |
| cardiovascular disorder | Heart and blood vessels | 272 |
| hematologic disorder | Blood | 269 |
| nutritional or metabolic disease | Food and how the body uses it | 254 |
| integumentary system disorder | Skin, hair and nails | 234 |
| reproductive system or breast disease | Reproductive organs and breast | 233 |
| disorder of visual system | Eyes | 179 |
| respiratory or thoracic disease | Lungs and chest | 153 |
| urinary system disorder | Kidneys and bladder | 125 |
| psychiatric disorder | Mind and mood | 119 |
| hepatobiliary disorder | Liver and gallbladder | 83 |
| injury, poisoning or other complication | Injuries and poisoning | 62 |
| pregnancy or perinatal disease | Pregnancy and birth | 18 |
| disorder of ear | Ears | 17 |
| phenotype, biological_process, medical procedure | Signs, operations and others | 472 |

How both problems would be handled: show a disease under every area it belongs to and say so once; show the plain label large with Open Targets' own name small beneath it; put the 472 in one last group. A name has exactly one first letter, which is why A to Z needs none of this.

## 4. What each row shows

**The name only.** The whole row is the link, 56 px tall or more, so a thumb cannot miss it. A long name wraps and the row grows. Nothing is cut off. At 390 px, 126 names take two lines and 8 take three or more (DA2 counted 121 and 7 with a slightly lighter font).

The first version put "13 approved · 478 in trials" under each name. That is out of the first build and listed as a later question (section 11).

## 5. Search or filter box

**No box.** A filter needs a script, and every page here must work with scripts off. The landing has one plain link under the grid, "Or search every disease by name", which goes to the home page's search. DA2's fifth pattern is a search that matches other names and sits next to the list. That is the home page's search today, one tap away: it also knows other names ("PAH") and finds the 17,289 kept-but-unlisted pages, which are never on these lists.

## 6. Links

- **Every disease page:** the breadcrumb's second word, "Diseases", becomes a link to `/diseases`. It is already there as plain text. No new word.

![Breadcrumb link](docs/index_design/disease_crumb_390.png)

- **Home page:** one line under Quick start, "Browse diseases, A to Z".
- **Every page's footer:** "Diseases", next to "Corrections".

![Home page with the two links](docs/index_design/home_link_390.png)

- **Sitemap: yes, 28 more lines** beside the 3,273 already there. `/diseases` and the 27 letter pages, each marked `index` with itself as its canonical address. No noindex page can appear, because the lists come from the sitemap's own function.
- **Visit counter:** it is told `/diseases` for the landing and for every letter page. It never gets the letter.

## 7. What Google would show

For `/diseases`:

| | Title | Description |
|---|---|---|
| **1 (recommended)** | Diseases A to Z: approved medicines and trials \| Moonlight (58) | An A to Z list of 3,273 diseases with at least one approved medicine or trial, according to Open Targets and ClinicalTrials.gov. Not medical advice. (148) |
| **2** | List of diseases, A to Z \| Moonlight (36) | Browse 3,273 disease pages. Each shows the medicines approved for the disease and the medicines in trials for it, with sources. Not medical advice. (147) |

For a letter page, one pattern: title "Diseases starting with C \| Moonlight" (36); description "359 diseases starting with C, from C3 glomerulonephritis to Cytomegalovirus retinitis. Each page lists approved medicines and trials. Not medical advice." (148). For 0–9 the title says "starting with a number".

Option 1 matches the disease pages' own pattern (W137, W138). "According to" names where facts come from without saying Open Targets checked or backs Moonlight. Nothing says "complete", "accurate", "all" or "every". The build fills in the numbers and the first and last names.

## 8. Later: /medicines and /proteins

The same two pages, three times. Only the glyph, the definition sentence and the address change.

| | /diseases | /medicines | /proteins |
|---|---|---|---|
| Glyph (PAGE_DESIGN) | ringed dot | capsule | hexagon |
| Landing | letter grid with counts | the same | the same |
| Letter pages | `/diseases/c` | `/medicines/c` | `/proteins/c` |
| Rough size | 3,273 | at most about 3,800 | up to about 14,700 |
| Biggest letter today | C, 359 | not counted | C, about 1,900 |

- The letter-per-page shape is what makes proteins possible. Their C alone is five times the size of the diseases' C.
- **One rule for headings, written once:** a letter over the limit (300 today) gets two-letter headings. For proteins, a two-letter group can itself be long, so the same rule would need to run a second time, or the group gets its own page. That is a question for the proteins ticket.
- The sizes are rough upper counts from the Open Targets copy before Moonlight's own rules: medicines with any approved use (3,812), proteins with a UniProt sentence (14,698).
- Kept-but-unlisted pages stay off all three, by the same single rule.

## 9. Acceptance checks (DA2 Part 3)

DA2's eight measures, kept as written. "Mockups today" is what `check.js` and `shoot.js` measure on the 28 mock pages, in Chromium with scripts off. The real page must be tested again when it is built.

| # | DA2 measure | Pass when | Mockups today |
|--:|---|---|---|
| 1 | Taps to reach any disease | 3 or fewer by browsing; 2 or fewer by search; every link resolves; the page lists exactly the sitemap's addresses | **Browsing: passes.** 39 sampled names walked with touch: 2 taps, or 3 on C, P and A. Addresses equal the live sitemap: 3,273, 0 missing, 0 extra. **Search: not met.** See below. |
| 2 | Page weight | first view 150 KB or less; a letter page's HTML 30 KB or less (gzip) | Passes. Landing first view 36 KB (HTML 1.6 KB, CSS 12 KB, font 22 KB). Biggest letter page 7 KB of HTML, 42 KB first view. |
| 3 | Time to first paint | first paint within 1.8 s and largest paint within 2.5 s on slow 4G; no layout shift | **Not measured.** A mockup opened from a file says nothing true about this. Test on the built page. |
| 4 | Tap targets 44 px both ways | every link and button at least 44 × 44 at 360 and 390 px, no overlap | Passes for the index's own parts: 4,219 links, smallest 44 × 44, 0 overlaps, at both widths. The site's footer links were not measured here. |
| 5 | Works with scripts off | letters are real links; every name is a plain link | Passes. No index page holds a script. Every test here ran with scripts off. |
| 6 | Keyboard and screen reader | focus follows the page; a labelled letter `nav`; headings and lists; under 10 Tab presses to the first name; no two rows read the same; axe: 0 serious; fine at 200% zoom | Passes on what a machine can test. Tab presses to the first name: 2 on the landing and on B, 3 on C, P and A, using the skip link. Without the skip link C, P and A took 16 to 21, because the jump buttons come first. Three labelled navs. One `h1`; `h2` + list under each two-letter heading. 0 rows read the same. axe-core: 0 serious on three pages. No sideways scroll at 195 px wide. **VoiceOver and TalkBack: not tested.** |
| 7 | Wrapping and cut-off names | no ellipsis; no sideways scroll at 360 and 390; rows grow | Passes. 0 names cut. Rows grow to two, three or four lines. |
| 8 | Sort order | 0–9 first; natural number order; same with and without capitals | Passes. The pages' order equals a separate natural sort of all 3,273 names, and equals it again with every name in lower case. |

**Two things for Main.**

- **Measure 1, the search half.** DA2 asks for 2 taps by search (focus, pick). With no search box on the page, search is 3 taps: the link to the home page, focus, pick. A box on `/diseases` would need a script, or the home search form would need to work as a plain form (DA2 notes it has no `action` today). Both are outside this design. Either relax this half for the first build or open a ticket for the form.
- **Measure 6, the skip link.** I found no skip link on the live disease page. The mockups add one, "Skip to the list", drawn only when it has keyboard focus. It is a new word (X14), and it is what brings C, P and A under 10 Tab presses.

axe-core also reports one "moderate" note on every page: the safety line sits outside a landmark. That is the site's own shell, not the index.

Checks beyond DA2's eight, from Main's list, all passing on the mockups: 27 letter pages; the landing holds the grid and no rows; each button's count equals its page's rows, and they add up to 3,273; C, P and A have two-letter headings and every jump lands; the shortest row is 56 px; the smallest letter button is 67 × 60.

## 10. The proposed words (all unsigned)

Main gives these their W numbers.

| | Words | Where |
|---|---|---|
| X1 | Diseases, A to Z | landing heading |
| X2 | A disease is something that goes wrong in the body and makes a person unwell. | definition, A |
| X3 | A disease is a sickness: a part of the body stops working the way it should. | definition, B |
| X4 | {n} diseases have at least one approved medicine or one trial in the database. Each has a page. | landing |
| X5 | The database also files some signs, like pain, and some operations under diseases. They are on this list too. | landing |
| X6 | Pick a letter | above the grid |
| X7 | Or search every disease by name | under the grid |
| X8 | Diseases: {letter} | letter page heading |
| X9 | {n} diseases start with {letter}. / 1 disease starts with {letter}. / {n} diseases start with a number. | letter page |
| X10 | Jump to | above the two-letter buttons |
| X11 | ↑ Top | each two-letter heading |
| X12 | Other letters | above the grid at the end |
| X13 | Browse diseases, A to Z | home page |
| X14 | Skip to the list | first keyboard stop on each page, shown only on focus |
| X15 to X18 | the titles and descriptions in section 7 | search engines, browser tab |

Reused, already live: "Diseases" (W104), "Breadcrumb" (W207), the safety line, the header, the footer.

## 11. Questions for Kashish

Think of it as the contents pages at the front of a big book with 3,273 chapters.

1. **Which sentence says what a disease is?**
   **A (recommended):** "A disease is something that goes wrong in the body and makes a person unwell."
   B: "A disease is a sickness: a part of the body stops working the way it should."
2. **The list holds things like "Pain", "Freckles" and "Kidney transplant", because the database keeps them in the disease drawer. Should the page say so?**
   **A (recommended):** yes, with one honest line (X5).
   B: no line. The list is the same either way.
3. **What should Google show for the page?**
   **A (recommended):** "Diseases A to Z: approved medicines and trials", like the disease pages.
   B: "List of diseases, A to Z", shorter.

### Later questions, not for the first build

- **Alias rows.** Should an everyday name point to its page, like "Flu, see Orthomyxoviridae infectious disease"? Out of scope for the first build. DA2 found 30 names a non-doctor may not know, 26 of them ending "infectious disease", and a few that search does not catch ("bedwetting" finds nothing). It needs its own rules: who owns the alias list, and how to keep alias rows from looking like extra diseases.
- **Subtypes.** Should "Mucopolysaccharidosis type 1" sit under "Mucopolysaccharidosis", or stay a flat row as now? DA2 lists 22 such groups.
- **A search box on the page** (DA2 measure 1's search half).
- **Numbers on rows.** "13 approved · 478 in trials" under each name. Mocked in the first version, then dropped.
- **A filter box**, as an extra for people with scripts on.
- **A body-area view** beside A to Z (section 3 B).

## 12. What was not checked

- DA2's measure 3 (paint times) and the screen-reader part of measure 6.
- DA2's own numbers (the eight other sites, the wrap counts, the search checks) are quoted from DA2, not re-measured.
- The 3,273 comes from a build I ran on 3 Dec from this branch, not from the deployed image. It matches the number in the brief. I did not compare it row by row with the deployed pages file.
- Sizes and lengths are from Chromium at 390 × 844. No real phone and no screen reader were used.
- I did not test how search engines treat 28 linked pages.
- The plain labels for body areas are first drafts. No doctor has read them.
- The medicine and protein sizes are rough upper counts from the copy, not from a build.
- The home page and breadcrumb shots are the live pages with the proposed link drawn on top in the browser. No live page changed.
- The repo's test suite: my one run was cut off at 9 minutes with no result. This study adds no site code.
- No site code, test or live page changed. `docs/index_design/` holds only the study's own scripts and files.
