# Design review D-1: the disease page, final design for P4 to P6

**Status: design. Kashish decided questions 1 to 4 on 3 Dec 2026 (all A, section 14). Not for merge until MAIN says so. Nothing here is live. No file in `moonlight/`, `web/`, `tests/` or any workflow was changed. Words W200 to W208 are proposals, unsigned.**

- Written 3 Dec 2026 on Open Targets 26.09 and the trials file checked 2 Dec 2026.
- Mockups: `docs/disease_review/*.html`, with shots at 390 px and 1280 px (list in section 13).
- The mockups are the live page's own cards, tabs, boxes, words, CSS and font. `docs/disease_review/build.js` opens the live page on a local server, lets it draw the real data, moves the parts into the new layout and saves plain HTML with no script. Only the new parts have new CSS.
- Sources read: CLAUDE.md, PAGE_DESIGN.md (D-P), PAGE_STRUCTURE.md (ticket 3.51, on its branch), DECISIONS.md from 26 Nov, and the live page for six diseases at both widths.

---

## 1. For Kashish, in five sentences

1. Today a disease page is drawn by the reader's browser, like a drawing made at the table; the new page arrives already drawn, like a printed page from a library shelf, so search engines can read it.
2. The printed part holds only facts: the disease's name, the Approved and In trials tabs exactly as they are today, a list of its proteins, and a line saying which Open Targets release it shows.
3. New clues are never printed: the browser adds them afterwards, behind a dashed tab, so a search engine never sees one.
4. An old link from WhatsApp or the paper still works: it lands on the new address with the same tab open and the same A to Z order.
5. I found one place where two of your decisions pulled in different directions (points on the protein list), drew the safer one, and asked you four A or B questions; you chose A for all four on 3 Dec (section 14).

---

## 2. The page, top to bottom

Shots: `pah_390.png`, `pah_390_first.png`, `pah_1280.png`. The order is the same at both widths. At 1280 px the page is one 760 px column, as today, with "On this page" in a 200 px column on its left.

**Server** means the words are in the HTML the server sends. **Browser** means a script adds them after the page arrives. "The copy" is Moonlight's own checked copy of the Open Targets release (ticket P2), cooked into `pages.sqlite` by P4.

| # | Block | What fills it | Where the data comes from | Words | Drawn by |
|---|---|---|---|---|---|
| 1 | Header: "Moonlight" and the tagline | fixed | none | live | Server |
| 2 | Safety line, pinned | fixed | none | live safety line | Server |
| 3 | Breadcrumb: Moonlight › Diseases › name | the database's name | the copy | W104. "Diseases" is plain text, not a link (see note a) | Server |
| 4 | Kind label "Disease" with the ringed dot | fixed | none | W106. It replaces today's "Disease results" | Server |
| 5 | Name (the page's one H1) | name, first letter made a capital as today | the copy | none | Server |
| 6 | "Also called" and the description, folded with "Show more" | Open Targets' own names and description | the copy | live: "Also called:", "Show more", "Source: Open Targets" | Server. The fold needs the browser; with no script the whole text shows |
| 7 | The line under the name | fixed | none | live: "What open research data says about medicines and this disease. Nothing here is medical advice." | Server |
| 8 | Kept-but-unlisted line | only on a kept-but-unlisted page | level from `pages.sqlite` | W202 | Server |
| 9 | "Print this page" | fixed | none | live | Browser (it needs the script, as today) |
| 10 | How we know box | release, the day the copy was checked, the day the trials file was checked, number of hand corrections | release and date: the copy's manifest. Trials date: the trials file. Corrections: `corrections.json` rows for this disease | W50 (or W208 when the page has no trial fact), W51, live "Corrections" link. W200 on a live fallback | Server |
| 11 | Fact tiles (three, or four) | (1) cards on the main Approved list; (2) the In trials tab's number; (3) proteins linked. A fourth tile, "approved for a wider group", shows only when tile 1 is 0 and the wider box holds cards | (1) and (2): the copy plus every hand list, through `engine.sort_into_tabs`; the trials file for matched medicines. (3): the copy | W107, W108, W109, W121 | Server |
| 12 | "On this page" (1280 px only) | fixed list: Approved, In trials, New clues, Proteins most linked to it | none | W41, live tab names, W105 | Server |
| 13 | The three tabs | Approved and In trials with their numbers; New clues with a dashed edge | numbers from `pages.sqlite` | live. The New clues number is not in the server's HTML | Server draws the bar. Browser adds the New clues number |
| 14 | "How to read a card" link | fixed | none | live. Hidden while Recruiting now shows (D10) | Server |
| 15 | Approved tab: its line, the doctor line, the order switch, the "more in the folded box" line, the cards, the empty words, and the four folded boxes | as today | the copy, plus `approvals.json`, `corrections.json`, `confirmed.json`, `limits.json`, `withdrawals.json`, `wider_labels.json`, `diagnostic.json`, `discontinued.json`, `combination_only.json`, `source_overrides.json`, `pmda_summaries.json`, `salt_parents.json`, `approval_years.json`, `broad_groups.json` | all live, unchanged | Server. "Report" on each card: Browser, as today |
| 16 | In trials tab: Recruiting now panel | number, fact line, country picker, trial rows | the trials file (`trials.sqlite`) | live (W8 to W33) | Server draws the panel for the United States (D6). Picker, "See the trials" and the rows: Browser. See section 8 for the 14-day rule |
| 17 | In trials tab: heading, lines, cards, the three boxes | as today | the copy, `left_out.json`, the trials file | all live | Server |
| 18 | New clues tab | everything in it | `/api/clues`, as today | all live | **Browser only.** The panel is empty in the server's HTML and marked `data-nosnippet` |
| 19 | Proteins most linked to it | the six strongest, each with its full name and the "Linked to this disease by" words; the rest of the top 25 inside "Show more proteins" | the copy (the disease's own association list) | W105, W96, W111, live "Linked to this disease by:" and its six evidence names | Server. **No points are shown** (question 1) |
| 20 | Left-out counts | two numbers, no names | the copy, through the engine | live | Server |
| 21 | "New search" | a plain link to the home page | none | live | Server |
| 22 | Footer | contact line, footer note, Corrections, Paper, build line, "Trial details checked …", "Data: Open Targets release 26.09" | build fingerprint; trials file; the copy's manifest | all live (W35 is the release line) | Server. Today the last three lines are added by the browser |

Notes:

- **a. "Diseases" is not a link.** P4 to P6 build no list-of-diseases page. A link there would be broken, and a promise. It becomes a link when such a page exists.
- **b. Medicine and protein names are not links yet, and "All about ‹medicine› →" (W110) is not drawn.** Medicine and protein pages are P8 and P9. `pages.sqlite` keeps each medicine's family id and each protein's id so the links can be switched on by those tickets without a rebuild of the design.
- **c. No "On this page" chips at 390 px.** On a phone the tiles already jump to the same three places, and the tab bar is the fourth. D-P lists W41 on the medicine and protein pages only.
- **d. The tab bar is higher than today.** At 390 px the tab bar starts about 950 px down the new page (measured on the mockup, without the mockup's note). Today it starts 1,053 px down, because the search box sits above the results.
- **e. The live page uses `id="about"` twice** (the description block and the footer). The new template must not copy that.

### The Approved number (tile 1, the title and the description)

Tile 1 counts the cards on the **main Approved list** only. For PAH that is **11**.

| PAH, live on 3 Dec | Cards |
|---|---:|
| Main Approved list | 11 |
| Approved for a wider group (folded) | 1 |
| No regulator record (folded) | 1 |
| Look like mistakes (folded, red) | 1 |
| The tab says | Approved (12) |

The tab's number stays as it is today (main list + narrower box + wider box). The live line "1 more approved medicine is in the folded box below." already explains the difference. D-P wrote 13 for this tile; 13 is the number of rows the API sends and counts the red card and the no-regulator card. A medicine approved for a wider group is not "approved for it", and a card that looks like a mistake is not a fact to put in a search result, so the tile, the title and the description use 11.

When the main list is empty **and** the red box or the no-regulator box holds a card, tile 1 is not drawn and no description is sent. Today's page hides its "no approved medicine" words in that same case, because they would be untrue.

---

## 3. Before and after

| | Today (`/?disease=<id>`) | New page (`/disease/<slug>`) |
|---|---|---|
| Address | `/?disease=MONDO_0015924&tab=approved` | `/disease/pulmonary-arterial-hypertension` (the tab and order ride along as `?tab=` and `&order=az`) |
| Browser tab title | "Moonlight" | names the disease (decided 1 Dec) |
| What arrives first | the home page, then "Please wait, fetching data", then the disease | the disease, already drawn |
| **Disappears** | The search block above the results: "Explore open research", the home heading, the search box, "New here? How to use Moonlight.", "Quick start" and its chip | Nothing replaces it on this page (question 3). "Moonlight" in the header and breadcrumb, and "New search" at the bottom, go to the home page |
| **Disappears** | "Disease results" | replaced by the kind label "Disease" |
| **Disappears** | "Please wait, fetching data" for Approved and In trials | it shows only inside the New clues tab while the browser fetches |
| **Appears** | none | breadcrumb; How we know box; fact tiles; "On this page" at 1280 px; "Proteins most linked to it"; a dashed edge on the New clues tab; on kept-but-unlisted pages, W202 |
| **Moves** | "Data: Open Targets release 26.09" and "Trial details checked …" are added to the footer by the browser | the server writes them, in the same place, with the same words |
| **Moves** | "New search" is a button that clears the page | a link to the home page |
| **Changes** | the tabs are buttons that need the script | the tabs are links that work with no script; with the script they behave exactly as today |
| **Changes** | two H1 headings on a disease page (the home heading and the disease) | one H1 |
| **Stays** | header, safety line, the line under the name, description fold, Print, every tab line, every card, every folded box, Recruiting now, Left-out counts, the guide link, footer, Report | the same words and the same looks |

Shots that show it: today, `docs/moonlight_lunar_disease_390.png`; new, `docs/disease_review/pah_390_first.png`.

---

## 4. The three levels

The test runs once per disease in the P4 build, on the page as the engine draws it with every hand list applied. It is stored in `pages.sqlite` as the page's level.

| Level | Exact test, in order | Count (PAGE_STRUCTURE.md section 2, 26.09) | What happens |
|---|---|---:|---|
| **No page** | Open Targets marks the entry as a measurement and nothing else (the same mark that hides it from search since 13 Nov). | 25,334 | No slug in `addresses.json`. `/disease/<anything else>` answers 404 with W201 and the live "Search for a disease" words (W127). |
| **Listed** | Not a measurement, and the main Approved list holds at least one card (hand approvals count) **or** the In trials tab's number is at least 1. | 3,356 (1,312 with an approval + 2,044 with trials only) | In the sitemap. `index`. Title and description as in section 7. |
| **Kept but unlisted** | Every other disease. It may have only folded-box approvals (4,995), only linked proteins (10,252), or nothing but its name and description (1,959). | 17,206 | The same page and the same tabs. `noindex` in a header and a meta tag. Not in the sitemap. No description. Shows W202. |

Total: 25,334 + 3,356 + 17,206 = 45,896, the number of entries in Open Targets 26.09.

Why the 1,959 "nothing at all" diseases are kept and not dropped: old `/?disease=<id>` links "must keep working forever" (PAGE_STRUCTURE.md section 3), and the page still says one true thing, the live empty words on the Approved tab.

Why a page with only folded-box approvals is not listed: the same facts are on the wider or narrower disease's own page (PAGE_STRUCTURE.md section 2). D-P's proposed test would list more pages; that is question 2.

The counts were made without the red box and no-regulator box rules, so the listed number can move by a few when P4 runs the real engine. P4 prints its own counts.

### Three real examples of each (checked on the live page and Open Targets, 3 Dec)

| Level | Id | Name | Why |
|---|---|---|---|
| Listed | MONDO_0015924 | pulmonary arterial hypertension | 11 on the main Approved list, 79 in trials |
| Listed | MONDO_0018013 | complement 3 glomerulopathy | 2 approved, 7 in trials |
| Listed | MONDO_0007827 | inclusion body myositis | 0 approved, 18 in trials |
| Kept but unlisted | MONDO_0017829 | autosomal dominant proximal renal tubular acidosis | only the wider-group box (4 cards), no trial |
| Kept but unlisted | EFO_0009196 | Pulmonary arterial hypertension associated with connective tissue disease | 5 linked proteins, no medicine on its list (mockup 3) |
| Kept but unlisted | EFO_0009198 | Pulmonary arterial hypertension associated with schistosomiasis | a description, no protein, no medicine |
| No page | EFO_0006336 | diastolic blood pressure | measurement |
| No page | EFO_0004352 | mortality | measurement (it has 65 medicine rows, and stays hidden) |
| No page | EFO_0004952 | disease recurrence | measurement (44 medicine rows) |

Heritable PAH (MONDO_0017148) is **listed**: nothing is approved under its exact name, but 1 medicine is in trials for it.

---

## 5. The release line

The live words fit, so no new words are needed for the normal case.

| Where | Exact words | Status |
|---|---|---|
| Footer, last line, on every disease page | **Data: Open Targets release 26.09** | Live (W35, signed 2 Dec). Today the browser adds it; the server now writes it. |
| Footer, the line above it, when the page has a trial fact | **Trial details checked 2 December 2026.** | Live. |
| How we know box, under the line below the name | **How we know:** from the Open Targets Platform 26.09, read 3 Dec 2026, and ClinicalTrials.gov, checked 2 Dec 2026. Each fact below names its source. | W50, proposed in D-P, unsigned. |

Rules for the numbers in those lines:

- The release is the one written in the copy's manifest, never a number typed into the template and never the live API's number.
- "read {date}" is the day the copy was built and checked against the live API (ticket P2's check step).
- "checked {date}" is the trials file's checked date, the same one the footer line uses.
- On a **live fallback** page (section 8) the release is the one the live API sends with that answer, and the box adds W200: "Read live from Open Targets, not from Moonlight's checked copy."

---

## 6. Arriving from an old link

Shots: `old_link_390.png`, `old_link_390_first.png`, `old_link_1280.png`.

The visitor opens `/?disease=MONDO_0015924&tab=trials&order=az`.

1. The server answers **301** to `/disease/pulmonary-arterial-hypertension?tab=trials&order=az`. `tab` and `order` are copied across; any other part of the old address is dropped.
2. The server draws the page with **In trials open**, because it reads `?tab=`. This works with no script.
3. The browser scrolls so the tab bar sits just under the pinned safety line, as the live page does today for a link with `&tab=`.
4. `order=az` stays in the address. It changes nothing on In trials. When the visitor taps Approved, the tab's link carries `order=az`, so the list is A to Z, and the "A to Z" button is the pressed one. The server sorts the cards itself when it sees `order=az`.
5. Nothing on the page says "you were moved". No new words.
6. The canonical address in the page's head is `https://www.moonlightclues.com/disease/pulmonary-arterial-hypertension`, with no `tab` and no `order`.

Other old links:

| Old link | What happens |
|---|---|
| `&tab=clues` | Lands on the new address with New clues open. The server's HTML has an empty clue panel; the browser fills it. With no script it shows W206. |
| `&tab=` anything else, or missing | Approved opens (it always opens first, 15 Nov). |
| an id Open Targets has retired | follows the copy's `obsoleteTerms` list to the new id's page (PAGE_STRUCTURE.md section 3). |
| an id that is in neither the copy nor `addresses.json` | no redirect; see "live fallback" in section 8. |
| an id nobody knows | the home page, with no error, as today. |
| a measurement id | the home page, like an unknown id (decided 3 Dec, Q4). |
| `/?guide=1` | unchanged. |

---

## 7. Title, description and canonical for the five live examples

Rules (PAGE_DESIGN.md section 7): built only from facts on the page, never a clue, and the browser tab shows the same title. The numbers are the main Approved list and the In trials tab, read from the live page on 3 Dec.

| Disease | Title | Description | Canonical |
|---|---|---|---|
| pulmonary arterial hypertension (MONDO_0015924) | Pulmonary arterial hypertension: approved medicines and trials \| Moonlight (74) | 11 medicines approved for pulmonary arterial hypertension and 79 in trials, according to Open Targets and ClinicalTrials.gov. Not medical advice. (145) | `https://www.moonlightclues.com/disease/pulmonary-arterial-hypertension` |
| rheumatoid arthritis (MONDO_0008383) | Rheumatoid arthritis: approved medicines and trials \| Moonlight (63) | 51 medicines approved for rheumatoid arthritis and 310 in trials, according to Open Targets and ClinicalTrials.gov. Not medical advice. (135) | `https://www.moonlightclues.com/disease/rheumatoid-arthritis` |
| complement 3 glomerulopathy (MONDO_0018013) | Complement 3 glomerulopathy: approved medicines and trials \| Moonlight (70) | 2 medicines approved for complement 3 glomerulopathy and 7 in trials, according to Open Targets and ClinicalTrials.gov. Not medical advice. (139) | `https://www.moonlightclues.com/disease/complement-3-glomerulopathy` |
| heritable pulmonary arterial hypertension (MONDO_0017148) | Heritable pulmonary arterial hypertension: medicines in trials \| Moonlight (74) | No medicine is listed as approved for this exact name in Open Targets. 14 approved for a wider group, 1 in trials. Not medical advice. (134) | `https://www.moonlightclues.com/disease/heritable-pulmonary-arterial-hypertension` |
| inclusion body myositis (MONDO_0007827) | Inclusion body myositis: medicines in trials \| Moonlight (56) | No medicine is listed as approved for this exact name in Open Targets. 18 in trials. Not medical advice. (104) | `https://www.moonlightclues.com/disease/inclusion-body-myositis` |

Numbers in brackets are letters.

- Title words: W137 when the main Approved list has a card; W205 when it is empty.
- Description words: W138 (W204 for exactly one medicine); W203 when the main list is empty.
- The slug comes from the database's name ("complement 3 glomerulopathy"), not from what people type ("C3 glomerulopathy").
- A kept-but-unlisted page has the title "‹Name› | Moonlight", no description, `noindex`, and a canonical to itself.
- The description never names a medicine or a protein, and never gives a clue count.

---

## 8. Little or no data, errors and slow states

Every state uses live words unless a W-number from 200 on is named.

| State | Real example | What the visitor sees |
|---|---|---|
| No approved medicine | inclusion body myositis | Tiles: 0, 18, 1,169. Approved tab: the live empty words, "The database lists no approved medicine under this exact name. That does not mean there is none. Ask a doctor." Title W205, description W203. Listed, because it has trials. |
| Only wider-group approvals | heritable PAH (`hpah_390.png`) | Tiles: 0 approved, **14 approved for a wider group** (W121), 1 in trials, 1,314 proteins. The Approved tab says (14) and the wider box is already open, as today. The empty words are not shown, as today. |
| Only wider-group approvals and no trial | autosomal dominant proximal renal tubular acidosis | The same, but kept and unlisted, with W202. |
| No trials | PAH associated with connective tissue disease (`kept_390.png`) | In trials (0). The panel shows the live "No medicine in this data is being studied for this disease." No Recruiting now panel. The How we know box uses W208, which leaves out ClinicalTrials.gov. No "Trial details checked" line in the footer, as today. |
| Nothing but a name | heterotaxy, visceral, 13, autosomal | Kept and unlisted. No description block at all (nothing is shown in its place, as today). Tiles 0, 0, 1. Both tabs show their live empty words. One protein, DAND5. This uses the normal page, not the short list D-P drew for it; see note below. |
| Trials panel past its 14-day limit (D9) | any | The Recruiting now panel is not drawn. Trial rows on cards, the In trials number and "Trial details checked …" stay, each with its date. **The check is made when the page is asked for, not when `pages.sqlite` is built**, or a page built on day 1 would still show the panel on day 20. |
| The copy is missing the disease (live fallback) | an id new in a later release | No slug exists, so there is no redirect. The old address `/?disease=<id>` keeps serving **today's page**, drawn in the browser from the live API. It is `noindex`. Its footer release line shows the live release, and W200 shows under the line below the name. |
| Open Targets live is down | any | A page from the copy is not touched: Approved, In trials, proteins and New clues all come from the copy. Only a live fallback page fails, with today's live box: "Moonlight could not get the data." |
| New clues are slow | any | Inside the New clues panel only: the live "Please wait, fetching data". The rest of the page is already there and does not move. |
| New clues fail | any | Inside the panel only: the live "Moonlight could not get the data." box. |
| No new clues | PAH associated with schistosomiasis | The live "No new clues found for this disease." box. |
| Scripts are off | any | Approved, In trials, proteins and every folded box work. New clues shows W206. Print, Report, the description fold, the country picker and the trial rows of Recruiting now are not drawn. |
| Unknown slug | `/disease/not-a-disease` | 404, `noindex`: W201 and "Search for a disease" (W127). |

**Note on the kept-but-unlisted layout.** D-P drew heterotaxy 13 as a short list (W123, W128, W129, W130). This review uses the normal page for every kept disease instead, because (1) most kept pages have New clues, and an old link with `&tab=clues` must still open them; (2) "the tabs and live words stay as they are today"; (3) the live empty words already say what W129 and W130 say. So W123, W128, W129 and W130 are not used on the disease page. W128 also carried points, which question 1 keeps off this page.

---

## 9. Accessibility

Checked on the mockups in Chromium. No screen reader and no real phone were used (section 12).

### Headings order

```
H1  Pulmonary arterial hypertension
  H2  Approved                         (new, read by screen readers only; the tab's own live word)
    H3  Sotatercept … one per card
  H2  Recruiting now                   (In trials tab)
  H2  Already being studied for this disease
    H3  one per card
  H2  New clues                        (browser only; same hidden heading)
  H2  Proteins most linked to it
  H2  Left-out counts
```

Today the Approved cards (H3) come straight after the H1 with no H2, and the page has two H1s. The hidden H2 fixes the first; removing the home block fixes the second.

### Focus order (Tab key), top to bottom

Moonlight (header) → Moonlight (breadcrumb) → Show more → Print this page → Corrections (How we know) → tile 1 → tile 2 → tile 3 → at 1280 px, the four "On this page" links → the tab bar → How to read a card → everything in the open tab, in reading order → Show more proteins → New search → footer links.

- "On this page" is on the left of the screen at 1280 px but sits **after the tiles** in the HTML, so the focus order matches the reading order.
- With the script: the tab bar is one stop, and the arrow keys move between tabs, as today. With no script: three links, three stops.
- The pinned safety line covers about 50 px at the top. `#tabs` and `#proteins` have a scroll margin of 64 px so a jump never lands under it.

### How the tabs work with no script

- The server sends the tab bar as three links inside a `nav`: `?tab=approved`, `?tab=trials`, `?tab=clues`, each ending `#tabs` and carrying `&order=az` when it is set. The open one has `aria-current="true"`.
- The server sends **both** fact panels, Approved and In trials, and hides the one that is not asked for. A search engine reading the canonical address gets both.
- Tapping a link loads the same address with the other panel open. Nothing else on the page changes.
- When the script runs it turns the same three links into today's tabs (`role="tablist"`, `role="tab"`, `aria-selected`, arrow keys) and switches panels without loading. It then fetches New clues and writes the number on the dashed tab.

### Contrast against the current palette (WCAG ratio; small text needs 4.5, edges need 3)

| Pair | Ratio | Result |
|---|---:|---|
| Navy text `#101F31` on cream `#F5F0E8` | 14.66 | pass |
| Muted text `#566877` on cream (breadcrumb, also called, tab lines) | 5.08 | pass |
| Muted text on white (tile labels, card lines) | 5.77 | pass |
| Safety line `#F4F0E9` on `#203448` | 11.23 | pass |
| White on the open tab `#287D7C` | 4.87 | pass |
| Kind label, new: `#267776` on cream, 11 px | 4.65 | pass. D-P's `#327F80` gives 4.13, a fail, so the mockups use the darker teal |
| "Corrections" link in the How we know box, new: `#287D7C` on white | 4.87 | pass |
| Dashed edge of the New clues tab `#5F9E9B` on white | 3.07 | pass for an edge |
| **Live, not changed here:** section headings and "Show more" `#327F80` on cream | 4.13 | fail for 13 px "Show more"; pass for the large headings (needs 3) |
| **Live, not changed here:** plain links in `--teal` `#429D9A` on white ("Report", "How to read a card", trial numbers) | 3.22 | fail |
| **Live, not changed here:** the same links on cream (footer email, Corrections, Paper) | 2.84 | fail |

The three live fails are today's page. This review does not change live looks; they are listed so a later ticket can fix them with Sidha.

### Tap targets, 44 px

Every **new** link is at least 44 px tall: both "Moonlight" links, the tiles (64 px or more), the "On this page" links, the tab links (46 px), "Corrections" in the How we know box, "Show more proteins" and "New search".

Live controls measured under 44 px, unchanged here: "Show more" (36), "Print this page" (39), the "Newest approval first" and "A to Z" buttons (37), "How to read a card" (15), "Source record" (19), the approval-year link (15), and the footer links (14 to 15). P6 must not make them smaller. Fixing them is a separate ticket.

No page is wider than its screen: the mockups measure 390 px wide at 390 px.

---

## 10. What each ticket needs from this design

### P4: the `pages.sqlite` build step

- [ ] One row per disease that is not a measurement, keyed by the Open Targets id.
- [ ] The row's **level**: listed or kept, by the test in section 4. Print the three counts at the end of the build.
- [ ] Everything the Approved and In trials tabs draw today (`_approved_json`, `_more_in_trials_json`, the boxes' card ids, `left_out`), made by the same engine with every hand list in section 2, row 15.
- [ ] The **four separate Approved numbers**: main list, narrower box, wider box, and whether the red box or no-regulator box holds a card. Tile 1, the title and the description use the main list only.
- [ ] The In trials tab's number, counted as the live page counts it (list + both boxes + the ClinicalTrials.gov-only box).
- [ ] The top 25 proteins in the live API's order (ties included), each with symbol, full name, id and evidence kinds; and the total number of linked proteins.
- [ ] The name, "also called" names, description, and the number of `corrections.json` rows for the disease.
- [ ] New clues stored **apart** from the facts (their own column or table), so the page template cannot print them by accident. `/api/clues` reads them from there.
- [ ] Each medicine's family id on every card, for P8's links.
- [ ] The Recruiting now data with its checked date. The 14-day test is **not** baked in.
- [ ] One build-wide record: the release and the checked date from the copy's manifest, and the trials file's checked date.
- [ ] A test that no fact column of any fixture row holds a New clue medicine's name.

### P5: addresses and redirects

- [ ] `/?disease=<id>` → 301 to `/disease/<slug>`, copying only `tab` and `order`.
- [ ] An id with no slug is **not** redirected: today's page keeps serving it (live fallback), with `noindex`.
- [ ] A retired id follows the copy's `obsoleteTerms` to the new id's slug.
- [ ] An unknown id goes to the home page, as today. A measurement id does the same (decided 3 Dec, Q4).
- [ ] `/disease/<unknown>` → 404 with W201 and `noindex`.
- [ ] Slugs come from the database's name. The two same-name clashes get hand-chosen tails.
- [ ] `/api/clues?disease_id=` and `/?guide=1` stay.
- [ ] The edge cache keeps `?tab=` and `?order=` as different copies of a page, and never serves the Approved copy to a `?tab=trials` request.
- [ ] Tests: the redirect keeps `tab` and `order`; the canonical has neither.

### P6: the server-drawn `/disease/<slug>`

- [ ] The blocks of section 2, in that order, marked server or browser as in the table.
- [ ] The server's HTML holds **no** New clue: no card, no medicine name, no count on the tab, no count in a tile, title or description. The clue panel is empty and marked `data-nosnippet`. `robots.txt` keeps `Disallow: /api/`.
- [ ] Tabs are links; both fact panels are in the HTML; `?tab=` and `?order=az` are read by the server (section 9).
- [ ] The release line in the footer and the How we know box come from the row's build record (section 5).
- [ ] Title, description, canonical and robots by the rules in section 7. `noindex` goes in a header and a meta tag.
- [ ] The Recruiting now panel is dropped when the trials file's date is more than 14 days before **the day of the request**.
- [ ] No link on a medicine or protein name, and no W110, until P8 and P9.
- [ ] One H1. A hidden H2 "Approved". No element id used twice.
- [ ] The visit counter is told `/disease`, never the slug. Today `moonlightVisit` sends `location.pathname`, which on the new address is the disease's name. The title it sends stays "Moonlight". The test in `test_umami.py` is extended to pin this.
- [ ] With the script off, nothing that needs the script is drawn (Print, Report, the country picker, "See the trials").
- [ ] The safety line is in the HTML of every answer, including the 404 and the kept-but-unlisted page.
- [ ] No points anywhere outside the New clues panel (decided 3 Dec, Q1).
- [ ] Tests that follow a decision and need Kashish's approval before they are re-pinned: `test_page_title_3_29.py` (title), `test_address_back_3_27.py` (address).
- [ ] Lighthouse after against the "before" in PAGE_STRUCTURE.md: the largest thing painted is the disease's name, and nothing shifts when New clues arrive, because they arrive inside a hidden panel.

---

## 11. New words (all unsigned)

Numbering starts at W200, as the ticket asks. D-P's own numbers end at W163. No line here replaces a live line.

| No. | Words (proposed, unsigned) | Where | Why no live or D-P line fits |
|---|---|---|---|
| W200 | Read live from Open Targets, not from Moonlight's checked copy. | Live fallback page, under the line below the name | Decision A (3 Dec) makes a second kind of page; the reader should know which kind this is. |
| W201 | Moonlight has no page for this disease. | 404 for an unknown `/disease/` address | W131 says "medicine". |
| W202 | Moonlight has little of its own to say about {name}, so this page is not listed on search engines. | Kept-but-unlisted pages | **Changes W122.** W122 ends "… about {name} yet", and "yet" reads as a promise of more. "of its own" is true for a page whose only cards are a wider group's. |
| W203 | No medicine is listed as approved for this exact name in Open Targets. {n} approved for a wider group, {n} in trials. Not medical advice. | Search description when the main Approved list is empty. The wider-group part is left out when there is none. | **Changes W140**, which named no source and had no "Not medical advice". |
| W204 | 1 medicine approved for {name} and {n} in trials, according to Open Targets and ClinicalTrials.gov. Not medical advice. | Search description, exactly one approved medicine | W138 says "medicines". |
| W205 | {name}: medicines in trials | Title when the main Approved list is empty | W137 says "approved medicines", which is not a fact on such a page. |
| W206 | New clues are worked out in your browser. Scripts are turned off here, so they cannot be shown. | New clues tab, scripts off | New state: today the whole page needs scripts. |
| W207 | Breadcrumb | Read by screen readers only, as the name of block 3 | New block. |
| W208 | How we know: from the Open Targets Platform {release}, read {date}. Each fact below names its source. | How we know box on a page with no trial fact | **Changes W50**, which would name ClinicalTrials.gov on a page that shows nothing from it. |

D-P words this page uses as proposed: W41 (1280 px only), W50, W51, W96, W104, W105, W106, W107, W108, W109, W111, W121, W127, W137, W138.

D-P words this page does **not** use: W46 ("New clues, folded": on the disease page New clues is a tab, so the list says "New clues"); W95 and W97 (points; question 1); W110 (waits for P8); W122 and W140 (changed above); W123, W128, W129, W130 (section 8).

---

## 12. What I did not check

- **The 3 Dec decision (P3, decision A) is not in DECISIONS.md.** I took it from the ticket text. P3 itself is not on main.
- **The copy's manifest.** I did not open a built `moonlight_ot.sqlite` or its `manifest.json`, so the exact field that holds the "read" date is not confirmed. The mockups show 3 Dec 2026, the day I read the data from the live API.
- **The mockup data came from the live API (release 26.09), not from the copy.** PAGE_STRUCTURE.md found the two equal for PAH on 1 Dec; I did not repeat that.
- The counts in section 4 are PAGE_STRUCTURE.md's. I did not recount them, and they do not model the red box, the no-regulator box, T7 matched medicines or broad groups.
- The examples in section 4 were checked one by one on the live page, not against the build's grouping, which does not exist yet.
- Rheumatoid arthritis: the wider box drew 60 cards while the API's list holds 61. I did not find out why.
- The "live fallback" case could not be tried: there is no copy to be missing from yet.
- The no-script behaviour is a design. The mockups have no script at all, so they show the server's HTML, but no server made them.
- No screen reader, no keyboard-only run on a real server-drawn page, no real phone. Contrast was worked out from the colour codes, not measured on a screen.
- Recruiting now with scripts off (panel without picker or rows) is described, not drawn.
- Whether the edge cache (Cloudflare) can keep `?tab=` copies apart as section 10 asks was not tried.
- The mockups cut long card lists and say so in a dashed note. `build.js` was run against the app at commit `39cbc71`; it is a drawing tool, has no tests, and is not app code.
- Titles and descriptions were not tried in a real search engine's preview.

---

## 13. Mockups and shots

All in `docs/disease_review/`. Remake them with `node docs/disease_review/build.js` while the app runs on port 8080. The yellow dashed strip at the top of each, and the dashed "Mockup note" lines, are not part of the page.

| Mockup | HTML | 390 px, whole page | 390 px, first screen | 1280 px, whole page |
|---|---|---|---|---|
| 1. PAH, listed | `pah.html` | `pah_390.png` | `pah_390_first.png` | `pah_1280.png` |
| 2. Heritable PAH, little data | `hpah.html` | `hpah_390.png` | `hpah_390_first.png` | `hpah_1280.png` |
| 3. PAH associated with connective tissue disease, kept but unlisted | `kept.html` | `kept_390.png` | `kept_390_first.png` | `kept_1280.png` |
| 4. PAH, arriving from the old link `/?disease=MONDO_0015924&tab=trials&order=az` | `old_link.html` | `old_link_390.png` | `old_link_390_first.png` | `old_link_1280.png` |

`facts.json` holds each mockup's title, description, canonical, robots word, numbers and measurements, as the build wrote them.

In the mockups the New clues tab shows its number as it looks after the browser has run. The number is not in what the server sends, and the saved HTML has an empty New clues panel.

---

## 14. Questions, and Kashish's decisions (3 Dec 2026)

**Kashish decided all four on 3 Dec 2026: Q1 A, Q2 A, Q3 A, Q4 A.** The mockups and sections 2 to 10 already follow A in each case, so nothing else in this document changes. The words W200 to W208 are still unsigned.

**Q1. Points on the protein list. DECIDED: A, no points outside New clues.** Your safety rule of 2 Dec says points are shown on New clues only, but D-P's disease page shows points beside each protein ("BMPR2 85 / 100") and a tile "85 points, its strongest link".
- **A (decided): no points outside New clues.** The protein list stays in strongest-first order with its "Linked to this disease by" words, and there is no points tile. Why: it keeps the safety rule exactly as you signed it, and the server's HTML is what a search engine quotes, so a bare "85 points" could appear beside a disease name with no line explaining it. The mockups are drawn this way.
- B: show the points on the protein list and the tile, with the line W97 under them. This changes a safety rule, so it needs your signature on new rule words.

**Q2. Which pages are listed on search engines. DECIDED: A, only pages with their own approved medicine or their own trial.** D-P's test would list any page with a description or a wider-group approval; PAGE_STRUCTURE's lists only a page with its own approved or in-trials medicine.
- **A (decided): only pages with their own approved medicine or their own trial: 3,356 pages.** Why: the other pages either repeat facts that are on a wider disease's page or have nothing but clues, which a search engine must never see. They still open for anyone with a link.
- B: also list pages that have only a description, a wider-group approval or linked proteins: up to 17,206 more pages.

**Q3. The search box on a disease page. DECIDED: A, no search box on the disease page.** Today the search box sits above every disease's results; D-P's page starts with the disease and has no box.
- **A (decided): no search box on the disease page.** "Moonlight" at the top and "New search" at the bottom go to the home page. Why: the disease's name is then the first thing a reader and a search engine see, and the tab bar sits higher than today.
- B: keep the live search box (label, box and "Explore") under the safety line on every disease page.

**Q4. Old links to a measurement. DECIDED: A, the old link goes to the home page.** A measurement such as "mortality" is hidden from search but its old link `/?disease=EFO_0004352` still opens a page today, with 65 medicine rows.
- **A (decided): the old link goes to the home page, like an unknown id.** Why: you decided on 13 Nov that a measurement is not a disease, and this makes links and search agree.
- B: keep today's browser-drawn page for measurement ids, unlisted.

O1 to O4 in PAGE_DESIGN.md do not touch the disease page, so none is asked here.
