# DW3: an index page for the listed disease pages

**Status: design study. Nothing here is built or live. Every new word below is a proposal, unsigned.** Written 3 Dec 2026. It follows Kashish's 1 Dec decisions in `PAGE_DESIGN.md` and does not reopen them.

- Mockups (390 px, real names and counts): `docs/index_design/mock_*.html`, drawn by `make_mockups.py` with the live site's own CSS. Shots: `docs/index_design/*.png`, taken by `shoot.js`.
- Numbers: `docs/index_design/counts.json` and `measures.json`. The 3,273 rows: `docs/index_design/listed.json`.

## The short answer

Build **one page at `/diseases`**: every listed disease, A to Z, on one page, with a letter grid, a filter box that works inside the browser, and each row showing the name plus the same two numbers the disease page shows on its tiles.

The strongest reason to build it: **today nothing links to the disease pages.** The home page's only pointer is the Quick start chip, which is a button, not a link. No disease page links to another. The sitemap is switched off (`/sitemap.xml` answers 404). A search engine that reaches the home page has no road to any of the 3,273 pages. This index is that road.

![The proposed page, first screen](docs/index_design/az_counts_390_first.png)
![The list starts](docs/index_design/az_counts_390_list.png)

## Where the numbers come from

I ran the site's own page build (`scripts/build_pages.py`) on the pinned Open Targets 26.09 copy and the pinned trials file of 3 Dec. Both checksums match the pins. It made 20,562 pages: **3,273 listed**, 17,289 kept but unlisted. The 3,273 are picked by the sitemap's own function (`build_sitemap.listed_slugs`), so the index and the sitemap can never disagree.

Of the 3,273: 1,042 have at least one approved medicine on the main list; 2,231 have trials only.

## 1. Address

**Recommend `/diseases` as the page, with `/disease` and `/disease/` sending people on to it (a 301).**

- Plural for the list, singular for one thing: `/diseases` is the shelf, `/disease/cystic-fibrosis` is one book on it.
- The live breadcrumb already says "Diseases" (W104). The word and the address match.
- It repeats cleanly: `/medicines`, `/proteins`.
- `/diseases/` with a slash at the end should also go to `/diseases`.

What the live site does today (checked 3 Dec):

| Address | Answer |
|---|---|
| `www.moonlightclues.com/…` (anything) | 301 to `moonlightclues.com/…` |
| `/diseases`, `/disease`, `/disease/` | 404, and the body is the bare text `{"detail":"Not Found"}`, not Moonlight's not-found page |
| `/medicines`, `/proteins` | the same bare 404 |
| `/sitemap.xml` | 404 (the sitemap switch is off). `robots.txt` names no sitemap. |

## 2. The sentence that says what a disease is

Both are 15 words, and no sentence on the page is longer than 20 (the 12 Nov rule).

- **A (recommended):** "A disease is something that goes wrong in the body and makes a person unwell."
- **B:** "A disease is a sickness: a part of the body stops working the way it should."

A is recommended because it stays true for the widest range of rows. B's "a part of the body" fits asthma but fits an infection less well.

**Something Kashish should know.** The listed pages include things most people would not call a disease, because Open Targets files them in the same drawer: about 400 signs and symptoms ("Abdominal pain", "Drowsiness", "Freckles"), 18 operations and procedures ("Amputation", "Cesarean section", "Contraception", "Kidney transplant"), and one mouse disease ("Experimental autoimmune encephalomyelitis"). On single pages nobody notices. On one long list, right under a sentence that defines "disease", they show. This study does not change which pages are listed. It proposes one honest line under the definition:

> "3,273 diseases have at least one approved medicine or one trial in the database. Each has a page. The database also files some signs, like pain, and some operations under diseases. They are on this list too."

The first two sentences also tell a visitor from a kept-but-unlisted page why their disease is not on this list.

## 3. Layout

### Option A: A to Z with a letter grid (recommended)

Entries per letter:

| A | B | C | D | E | F | G | H | I |
|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 335 | 136 | **359** | 128 | 134 | 87 | 111 | 237 | 132 |

| J | K | L | M | N | O | P | Q | R |
|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 14 | 28 | 121 | 230 | 129 | 111 | 355 | 1 | 107 |

| S | T | U | V | W | X | Y | Z | 0–9 |
|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 234 | 126 | 56 | 64 | 19 | 10 | 3 | 4 | 2 |

Every letter has at least one entry, so no letter in the grid is dead. Q has one ("Quadriplegia"). The two names that start with a number ("15q11q13 microduplication syndrome", "22q11.2 deletion syndrome") get a "0–9" cell at the end.

**One page, not one page per letter.** Recommended, because:

- One address to link, to put in the sitemap and to explain.
- The filter box can search the whole list with nothing loaded.
- It is not heavy. The list part is 383 KB before squeezing and **55 KB** after (gzip), with numbers on every row. The live PAH page is 259 KB before squeezing.
- It works with scripts turned off: the letters are plain jump links.

**How long is it on a phone?** Measured in the mockup at 390 × 844:

| | Name only | Name + numbers |
|---|--:|--:|
| Longest letter, C (359 rows) | 16,416 px, about 19 screens | 19,576 px, about 23 screens |
| Whole page (3,273 rows) | about 180 screens | about 214 screens |

Nobody scrolls 214 screens, and nobody has to. The letter grid is a lift: tap C and you are at C. Every letter heading has an "↑ A to Z" link back to the grid. The filter is the fast road.

The one-page-per-letter version is mocked too (`mock_letter_c.html`, shot `letter_c_390_first.png`). It is the right shape for proteins later (section 8), not for 3,273 diseases.

![One page per letter, for comparison](docs/index_design/letter_c_390_first.png)

### Option B: by body area, from Open Targets' therapeutic areas

![By body area](docs/index_design/areas_390_full.png)

What the data says:

- **2,092 of the 3,273 (64%) sit in two or more areas** as Open Targets sends them. One disease has 9 (ataxia telangiectasia).
- Five of the 26 "areas" are not body areas at all: `phenotype` (1,313 diseases carry it), `biological_process` (55), `medical procedure` (18), `measurement` (5), `non-human animal disease` (1). With those set aside: 1,773 (54%) are in two or more body areas, 1,028 in exactly one, and **472 (14%) in none**.
- Listed under every area they belong to, the 3,273 diseases become 6,116 rows.
- The areas do not always match where a person would look. **Pulmonary arterial hypertension is under "cardiovascular disorder" only, not under lungs.** Type 2 diabetes is under three areas, one of them "gastrointestinal disease".

Area names that read badly to a non-doctor, with a plain label for each (all 22 would be new words for Kashish to sign):

| Open Targets' name | Proposed plain label | Listed diseases |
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
| phenotype, biological_process, medical procedure (no body area) | Signs, operations and others | 472 |

The worst to read: integumentary, hematologic, hepatobiliary, endocrine, "respiratory or thoracic", "perinatal", "musculoskeletal or connective tissue", and the two that are not words a visitor would know at all, `phenotype` and `biological_process` (with its underscore).

How I would handle both problems if Kashish picks B: show a disease under **every** area it belongs to and say so once; show the plain label large with Open Targets' own name small beneath it, so the source is never hidden; put the 472 in one last group.

**Why A is recommended over B.** A name has exactly one first letter, so A needs no judgement and no new words beyond the page's own. B needs 22 hand-written labels, doubles the list, and still puts PAH where a parent would not look. B can be added later as a second view on the same page without undoing A.

## 4. What each row shows

| Name only | Name + numbers (recommended) |
|---|---|
| ![Name only](docs/index_design/az_names_390_rows.png) | ![Name and numbers](docs/index_design/az_counts_390_rows.png) |

**Recommend name + numbers**, written as on the brief: "13 approved · 478 in trials" (that row is real: Cystic fibrosis).

- They are facts already on each page: the same two numbers as its first two tiles and its Google description. Not points, not a ranking. The list stays A to Z.
- They tell a reader what is behind the door before tapping. 622 pages have exactly one medicine in trials and nothing else.
- A zero part is left out. 2,231 rows would otherwise start "0 approved". So "Cystic fibrosis-related diabetes" says "13 in trials".
- One line above the list explains them once: "The numbers count medicines: approved for the disease, and in trials for it."

The cost is length (23 screens for C, not 19) and more ink on a page that is meant to be quiet.

**One thing for Main:** the row must use the page's own tile number (`approved_main`). PAH's row says 11 approved, as its live page does, not the 13 rows in the raw list.

## 5. A filter box: yes

**Yes, and it loads nothing from outside.** Every name is already in the page. A few lines of script inside the page hide the rows that do not match. What is typed never leaves the browser, so the 16 Nov rule holds (the visit counter never gets what someone types).

| Typing "pulm": 28 of 3,273 | Nothing matches |
|---|---|
| ![Filter in use](docs/index_design/filter_390.png) | ![Filter, no match](docs/index_design/filter_none_390.png) |

- It is labelled **"Filter this list"**, not "Search". The home page's search knows other names and everyday words ("PAH"). This box only matches letters in the names on this list. Different job, different word.
- When nothing matches, it says so and offers "Search every disease", which goes to the home page. That also catches the 17,289 kept-but-unlisted pages, which are never on this list.
- With scripts off, the box is not drawn. The letter grid still works.

## 6. Links

- **Every disease page:** the breadcrumb's second word, "Diseases", becomes a link to `/diseases`. It is already on the page as plain text. No new word.

![Breadcrumb link](docs/index_design/disease_crumb_390.png)

- **Home page:** one line under Quick start, "Browse diseases, A to Z" (a new word to sign).
- **Every page's footer:** "Diseases", next to "Corrections". This gives the guide and the corrections page a road to the list too.

![Home page with the two links](docs/index_design/home_link_390.png)

- **Sitemap: yes.** `/diseases` goes in as one more line, marked `index`, with itself as its canonical address. It never lists a noindex page, because it is built from the same function as the sitemap. A test should hold the two lists equal.
- **Visit counter:** it is told `/diseases` and nothing else.

## 7. What Google would show

| | Title | Description |
|---|---|---|
| **1 (recommended)** | Diseases A to Z: approved medicines and trials \| Moonlight (58) | An A to Z list of 3,273 diseases with at least one approved medicine or trial, according to Open Targets and ClinicalTrials.gov. Not medical advice. (148) |
| **2** | List of diseases, A to Z \| Moonlight (36) | Browse 3,273 disease pages. Each shows the medicines approved for the disease and the medicines in trials for it, with sources. Not medical advice. (147) |

Option 1 matches the disease pages' own pattern (W137, W138). "According to" names where the facts come from without saying Open Targets checked or backs Moonlight. Neither option says "complete", "accurate", "all" or "every". The number is filled in by the build, so it changes when the data does.

## 8. Later: /medicines and /proteins

The same page, three times. Only the glyph, the definition sentence and the row's second line change.

| | /diseases | /medicines | /proteins |
|---|---|---|---|
| Glyph (from PAGE_DESIGN) | ringed dot | capsule | hexagon |
| Rows | listed disease pages | listed medicine pages | listed protein pages |
| Rough size | 3,273 | at most about 3,800 | up to about 14,700 |
| Row's second line | 13 approved · 478 in trials | approved for 2 diseases · in trials for 255 | epidermal growth factor receptor · 23 medicines |
| Shape | one page | one page | one page per letter |

- **The rule for the shape:** one page while the list is under about 5,000 rows; above that, one page per letter at `/proteins/c`, with the same grid as the way between letters. Proteins need it: the letter C alone holds about 1,900.
- On a per-letter page the filter only sees that letter, so it would be labelled for the letter, or left off.
- The sizes are rough. They are counted from the Open Targets copy before Moonlight's own rules: medicines with any approved use (3,812), proteins with a UniProt sentence (14,698). The real lists will be smaller.
- "Kept but unlisted" pages stay off all three lists, by the same single rule.

## 9. The proposed words (all unsigned)

Main gives these their W numbers.

| | Words | Where |
|---|---|---|
| X1 | Diseases, A to Z | page heading |
| X2 | A disease is something that goes wrong in the body and makes a person unwell. | definition, A |
| X3 | A disease is a sickness: a part of the body stops working the way it should. | definition, B |
| X4 | {n} diseases have at least one approved medicine or one trial in the database. Each has a page. | under the definition |
| X5 | The database also files some signs, like pain, and some operations under diseases. They are on this list too. | under X4 |
| X6 | Filter this list | filter label |
| X7 | Type part of a name | inside the box |
| X8 | {k} of {n} | under the box while filtering |
| X9 | No name on this list has those letters. | no match |
| X10 | Search every disease | link beside X9 |
| X11 | The numbers count medicines: approved for the disease, and in trials for it. | above the list |
| X12 | {n} approved · {n} in trials | each row |
| X13 | ↑ A to Z | each letter heading |
| X14 | Browse diseases, A to Z | home page |
| X15, X16 | the title and the description in section 7 | search engines, browser tab |

Reused, already live: "Diseases" (W104), "Breadcrumb" (W207), the safety line, the header, the footer.

## 10. Five questions for Kashish

Think of the index as the contents page at the front of a big book with 3,273 chapters.

1. **How should the contents page be sorted?**
   **A (recommended):** by first letter, like a phone book. Every name has one place.
   B: by body area. A disease can be in many areas, so most names appear two or more times, and PAH is under "heart", not "lungs".
2. **What does each line show?**
   **A (recommended):** the name and its two numbers, like "13 approved · 478 in trials".
   B: the name only. Shorter and quieter.
3. **Which sentence says what a disease is?**
   **A (recommended):** "A disease is something that goes wrong in the body and makes a person unwell."
   B: "A disease is a sickness: a part of the body stops working the way it should."
4. **Should the page have a filter box?**
   **A (recommended):** yes. It is like a sieve: type "pulm" and only names with those letters stay. Nothing you type leaves your screen.
   B: no box. People use the letters, or the search on the home page.
5. **The list holds things like "Pain", "Freckles" and "Kidney transplant", because the database keeps them in the disease drawer. Should the page say so?**
   **A (recommended):** yes, with one honest line (X5).
   B: no line. The list is the same either way.

## 11. What was not checked

- The 3,273 comes from a build I ran on 3 Dec from this branch, not from the deployed image. It matches the number in the brief. I did not compare it row by row with the deployed pages file.
- The phone lengths are from Chromium at 390 × 844. No real phone and no screen reader were used.
- The 55 KB figure is the list squeezed on its own. The real page adds the site's CSS, as every page does.
- I did not test how search engines treat one page with 3,273 links.
- The plain labels for body areas are first drafts. No doctor has read them.
- The medicine and protein sizes are rough upper counts from the copy, not from a build.
- The home page and breadcrumb shots are the live pages with the proposed link drawn on top in the browser. No live page changed.
- No site code, test or live page changed. `docs/index_design/` holds only the study's own scripts and files.
