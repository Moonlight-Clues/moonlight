# PP-1 report: the protein data

Ticket PP-1. Sections 1 to 5 are the report written before the build.
Kashish said go on 5 Dec, with the answers in section 7. Section 8 is what
was built and checked.

Measured on 5 Dec 2026 from the files the image builds: the Open Targets copy
26.09 (`ot_pin.json`), the trials file of 2026-12-03 (`trials_pin.json`),
`pages.sqlite` and `medicines.sqlite`. Both were built here exactly as the
Dockerfile builds them. To run it again:

```bash
python docs/pp1/protein_study.py --out-dir /some/scratch/folder > study.json
```

## In plain words (for Kashish)

Think of the disease pages and the medicine pages as two maps that are
already drawn. A protein page would be a third map, traced from the first two,
not drawn from scratch. That way its roads can never point somewhere the other
maps don't. About 13,300 proteins appear somewhere on those maps. About 1,060
of them have a medicine with a page acting on them. Under your rule, 843
would be "listed". One part is far too big as planned: the New clue link
rows. A single protein (SCN8A) would have almost 74,000 of them. So I need you
to choose how they are grouped before I build.

## 1. How many proteins

A protein here is one Open Targets target id. A disease page's cards only hold
proteins from that page's top 25. So "on a disease page" and "in a disease
page's top-proteins box" turn out to be the same set: 0 proteins are on a card
without being in a top box.

| Set | Proteins |
|---|---|
| In the Open Targets copy | 16,890 |
| On at least one disease page (pages with an address, 20,559 of them) | **13,249** |
| …only on unlisted disease pages | 4,239 |
| At least one medicine with a full medicine page acts on it | **1,057** |
| …and also on a disease page | 1,018 |
| …but on no disease page | 39 |
| On a disease page, no medicine | 12,231 |
| **Neither**: in the copy, but on no disease page and acted on by no medicine with a page | **3,623** |
| Either set (union) | 13,288 |
| Union with a UniProt sentence (`protein.py`, unchanged) | 10,513 |

Medicines without a full page that act on proteins are not counted in the
1,057:
- withdrawn medicines with a short page give 369 links;
- medicines approved for no disease give 4,553 links.

See question 3.

## 2. File size, memory, build time

The proteins file would hold ids only: a protein's symbol, name, sentence and
level, then three tables of links (protein to disease with rank, protein to
medicine with direction, protein to New clue). Medicine names, forms and their
Approved diseases are not copied. The page would read them from
`medicines.sqlite` and `pages.sqlite`, which already ship in the image. So a
protein page reads the exact same rows as the other two pages. A first try
that copied everything into each protein's row was 260 MiB, so this layout is
the one I propose.

File size (MiB), by set and by how the New clue rows are kept:

| Set | Proteins | Every clue row (disease × medicine) | One clue row per disease | No clue rows |
|---|---|---|---|---|
| On disease pages | 13,249 | 57.4 | 19.2 | 16.0 |
| Medicine acts on it | 1,057 | 45.3 | 7.0 | 3.9 |
| Either (union) | 13,288 | 57.4 | 19.2 | 16.0 |
| Everything in the copy (adds "neither") | 16,911 | 58.0 | 19.8 | 16.6 |

The "neither" set on its own costs about 0.6 MiB: name and sentence only.

**Memory on the 1 GiB server.** The file is opened read-only and asked one
protein at a time, the way `medicine_page.py` opens `medicines.sqlite`. It is
never loaded whole. I measured a fresh Python process that served the biggest
proteins (SCN8A, EGFR, FGFR3, NR3C1) plus 3,000 random ones:
- Every clue row: grows by 7 to 8 MiB, peak 36 MiB. That is 23 MiB above Python alone (13 MiB), all of it while drawing SCN8A's 73,950 rows.
- One clue row per disease, or no clue rows: grows by 4 to 5 MiB, peak 17.6 MiB.

For contrast, loading every protein's whole row into memory, as the first
try's layout did, takes about 800 MiB. That would not fit beside the app, so
the build will not do it.

**Build time added to the image.** About 10 seconds: reading the two files
takes 6.6 s and writing takes 1 to 2.5 s. The pages build stays about 12.6 min
and the medicines build 18 s. Memory while building is not on the server: the
study peaked at 1.7 GB because it holds everything at once. The real build will
read row by row. For comparison, the medicines build already peaks at 1.3 GB
today.

## 3. The proposed "listed" rule and its count

Kashish's starting rule: **listed = at least one medicine that acts on it has a
card on the main Approved list of some disease page** (`page_listed = 1` in
`medicines.sqlite`). Others get a full page, unlisted, if they show anything.
Nothing to show means no page (EMP1).

| Level | Proteins |
|---|---|
| Listed | **843** (826 of them have New clue rows) |
| Unlisted, shows something | 12,445 (180 with New clue rows) |
| No page | 3,623 (the "neither" set) |

Other rules, for comparison only:
- Any medicine with a full page: 1,057.
- Any medicine with a full page or a UniProt sentence (PAGE_DESIGN section 6's test): 10,513 or more.

I recommend your starting rule.

## 4. CONTRACT for the build (per protein)

| Field | From | Notes |
|---|---|---|
| id | Open Targets target id | the key |
| symbol, name | the copy's `target` table | the name is trimmed: 41 names in the copy end in a stray space |
| sentence | `protein.sentence(function_texts)` | already signed; None when there is none |
| medicines | `medicines.sqlite` rows with `page = 'full'` whose `proteins` hold this id | each: medicine id and the direction from that medicine's own row. At page time: name, forms folded as FOLD1 (its `forms`), and Approved diseases (`split_approved`, main list and wide-group box), all read from that row |
| diseases most linked | `pages.sqlite` `proteins` (the top-proteins box), only pages with an address | each: disease id and rank (1–25, its place on that disease's list). Ordered by rank, then A to Z |
| wide groups | the same, where the disease is a wide group (`build_medicines.wide_group_ids`: the copy's top groups and `broad_groups.json`, 32 ids, as K1 A on medicine pages) | in their own box (O2) |
| New clues | the clue rows `medicines.sqlite` already holds (from the clue file the pages build writes), where the path's proteins include this symbol | link rows (O4), each to its disease page. See question 2 for the grouping |
| level | rule in section 3 | listed / unlisted / no page |
| address | `/protein/<symbol in small letters>`, pinned in `moonlight/protein_addresses.json` | an id keeps its address for good; the image build only reads the file |

**Shared symbols.** 18 small-letter symbols belong to two proteins, and both
are on disease pages, for example CD99, SHOX and IL3RA. That is 38 proteins:
4 listed, 32 unlisted, 2 no page. I propose the medicines' rule: neither gets
the bare symbol, and each gets the symbol plus its id
(`cd99-ensg00000002586`). A disease page's protein chip names only a symbol.
It is matched through that page's own top 25.

*Correction found while building (5 Dec):* the line here said this always
gives one protein. It does not. The study script quietly kept the last match.
On a few pages the top 25 holds both copies of one gene (the X and Y
chromosome copies):
- CSF2RA on MONDO_0001437: the medicine acts on one copy only, so the chip is one protein.
- IL3RA on MONDO_0019467: tagraxofusp acts on both copies, so its chip and its New clue mean both.

The build counts these and does not guess: a clue row goes on every copy the
medicine acts on. It stops only if a chip or clue matches no protein at all.
Which protein page a chip links to is for PP-2.

**No symbol.** 21 proteins that medicines act on are not in the copy's
`target` table, so they have no symbol. 5 of them would be listed. They cannot
have a `/protein/<symbol>` address. The medicine page already shows them
without a symbol. See question 5.

## 5. STOP AND ASK: numbers and choices I need from Kashish

1. **Rank.** A disease page prints its proteins in order ("Strongest link
   first. Showing 6 of 25") but prints no rank number and no score. Printing
   "3rd" or "rank 3" on a protein page would be a new number. The design
   mockup's "cancer 93" points and "5,860 diseases" count are not printed on
   any disease or medicine page today either. **My recommendation:** store the
   rank, use it only for order, and print no number.
2. **How many New clue rows.** Counting every (disease, medicine) pair gives
   938,586 rows. The biggest are SCN8A with 73,950, SCN4A 38,372, EGFR 33,730
   and NR3C1 31,021. That is far too many for a page. One row per disease
   gives 94,978 in total, at most 2,690 (FGFR3). Choices:
   - (a) one link row per disease, with its medicines named inside the row: 19.2 MiB file;
   - (b) every pair: 57.4 MiB;
   - (c) no clue rows on protein pages for now: 16.0 MiB.

   I recommend (a). A "N more" count would be a new number, so that is also yours to decide.
3. **Medicines with no full page.** Withdrawn medicines with a short page give
   369 links, and medicines approved for nothing give 4,553 links. Should they
   be named without links in a folded box, as the EGFR mockup's 49 are (Q8)?
   Or left off? **My recommendation:** full-page medicines only in PP-1, and
   decide the folded box in PP-2.
4. **The "listed" rule.** Keep your starting rule (843)? See section 3.
5. **The 21 proteins with no symbol.** I recommend no page, with the medicine page keeping them unlinked.
6. **Shared symbols.** Is the symbol-plus-id address OK for the 38 proteins in section 4?
7. **Wide groups (O2).** Use the same 32 wide groups as medicine pages (K1 A)?

## 6. What happens after the go

`scripts/build_proteins.py` (tests first, from fixtures, no network), the
Dockerfile step after `build_medicines.py`, and `moonlight/protein_addresses.json`.
Then the CHECK: for 20 proteins, every medicine and disease on the protein's
row must be on the matching medicine and disease page, and the reverse. Then
the Dockerfile steps run in a clean copy. Out of scope: the page (PP-2) and
the index (PP-3).

## 7. Kashish's answers (MAIN 8, 5 Dec)

1. **Rank:** stored for order only. No number is printed: no "93 points", no disease counts.
2. **New clues:** (a), one link row per disease with its medicines named inside. The page shows the first 10, then the signed "Show all {n}" (`medicine_page.SHOW_ALL`). No other new count. The page itself is PP-2.
3. **Medicines:** full-page medicines only.
4. **Listed rule:** kept.
5. **The 21 with no symbol:** no page.
6. **Shared symbols:** the symbol plus the id.
7. **Wide groups:** the same 32 as medicine pages.

Unlisted protein pages send noindex and stay out of the sitemap, like
unlisted disease and medicine pages. That part is for PP-2 and PP-3.

## 8. What was built

**Files**
- `scripts/build_proteins.py`: `build`, `check` and `addresses`.
- `moonlight/protein_addresses.json`: 13,267 addresses, pinned.
- `tests/test_proteins_pp1.py`.
- A Dockerfile step after `build_medicines.py`, which builds the file and then checks it. Any difference fails the image build.
- `.dockerignore` and `.gitignore` lines.
- `moonlight/version.py`: `proteins.sqlite` joins the build-made files and `build_proteins.py` the build steps (ticket CL2's fingerprint).
- CLAUDE.md lines.
- The study script moved to `docs/pp1/` (no test runs it).

**The file** (`proteins.sqlite`, schema `pp1-1`) has five tables:

| Table | What it holds |
|---|---|
| `protein` | id, slug, symbol, name, sentence, level |
| `protein_disease` | protein, disease, rank (1–25), wide |
| `protein_medicine` | protein, medicine, direction |
| `protein_clue` | protein, disease, and its medicines as a JSON list of ids: one row per disease (answer 2) |
| `build` | the record: the sha256 of pages.sqlite, medicines.sqlite and the copy it was built from, and the counts |

Names, forms and Approved diseases are not copied. The page reads them from
`medicines.sqlite` and `pages.sqlite`.

**Numbers from the real build** (copy 26.09, trials 2026-12-03):

| | |
|---|---|
| Proteins with a page | 13,267 |
| Listed | 838 (the 843 in section 3, minus the 5 with no symbol) |
| Unlisted | 12,429 |
| No page: no symbol | 21 (5 would have been listed) |
| No page: on no disease page and no medicine | 3,623 |
| No page: no pinned address | 0 |
| Disease rows | 381,342 |
| Medicine rows | 5,520 |
| New clue rows, one per disease | 94,977 |
| Chips or clues whose symbol two copies share | 4 and 4 |
| File size | 33.3 MiB (section 2's 19.2 MiB had no medicine ids inside the clue rows) |
| Build time | 7 s (the check adds about 5 s) |
| Memory serving it | a fresh process grows 6.3 MiB (peak 19.6 MiB, Python alone 13.4) serving SCN8A, EGFR, FGFR3, NR3C1 and 3,000 random proteins |

**The CHECK.** `python scripts/build_proteins.py check --render 20` reads the
three files back:
- **Every protein, both ways (13,267, 0 problems).** Each protein's diseases, medicines and New clue rows are exactly the disease pages, full medicine pages and medicine-page clue rows that show it. No link is stored for a protein with no page. The Dockerfile runs this part on every image build.
- **20 proteins drawn as the site draws the pages (7,437 pages, 0 problems, 59 s).** The sample is the ones named in this report (EGFR, BMPR2, SCN8A, FGFR3, SOX17, NR3C1), two shared symbols, then evenly by id until 10 are listed and 10 unlisted. For each: every disease page and full medicine page that holds the protein is drawn (`disease_page.render`, `medicine_page.render`), and its symbol must be in that page's protein section. The pages that hold it must be exactly the ones on its row, and every clue row's disease must be on that medicine page's New clue rows.

| Protein | Level | Diseases | Medicines | Clue rows |
|---|---|---|---|---|
| EGFR | listed | 1,503 | 23 | 1,502 |
| BMPR2 | listed | 83 | 2 | 81 |
| SCN8A | listed | 1,817 | 41 | 1,817 |
| FGFR3 | listed | 2,692 | 8 | 2,690 |
| SOX17 | unlisted | 84 | 0 | 0 |
| NR3C1 | listed | 822 | 41 | 821 |
| CD99 (`cd99-ensg00000002586`) | unlisted | 18 | 0 | 0 |
| PDE8B (shared symbol) | listed | 50 | 3 | 50 |
| FGR | listed | 36 | 1 | 33 |
| APOC3 | listed | 47 | 2 | 42 |
| KCNH5 | listed | 21 | 4 | 21 |
| S1PR1 | listed | 28 | 5 | 28 |
| TSPAN6 | unlisted | 2 | 0 | 0 |
| SLC25A1 | unlisted | 11 | 0 | 0 |
| IFIH1 | unlisted | 68 | 0 | 0 |
| MKRN1 | unlisted | 2 | 0 | 0 |
| PMP2 | unlisted | 3 | 0 | 0 |
| TBXT | unlisted | 15 | 0 | 0 |
| SLC35G1 | unlisted | 1 | 0 | 0 |
| ADH5 | unlisted | 4 | 0 | 0 |

A test (`test_the_check_finds_a_missing_disease_a_missing_medicine_and_a_wrong_clue`)
breaks one row of each kind and shows that the check reports all three.

**Dockerfile steps in a clean copy.** A fresh `git clone` at the pushed head,
built with `docker build`. The repo's own Dockerfile cannot reach the internet
from inside this session's sandbox. So the clean copy also gets a second file,
`Dockerfile.ccr`: the same Dockerfile with two lines after `FROM` that add this
session's network proxy certificate. Every other step is the repo's, unchanged,
and the image copies in the repo's own Dockerfile.

| Step | Result |
|---|---|
| pip install, pinned set check | passed |
| `trials_fetch`, `ot_fetch` | passed (sha256 as pinned) |
| `build_pages.py` | 951 s, 160.6 MB |
| `build_medicines.py` | 4,021 full pages (1,808 listed), 18 s |
| `build_proteins.py build` | 13,267 proteins: 838 listed, 12,429 unlisted; no page: 21 no symbol, 0 no address, 3,623 on no page; 8 s |
| `build_proteins.py check` | 13,267 proteins both ways, 0 problems, 7 s |
| sitemap, disease index | passed |
| whole build | 16 min 43 s; rebuilt at the final head in 22 s (cached up to the protein step) |
| the image, run | the home page and `/disease/pulmonary-arterial-hypertension` answer 200; `moonlight/proteins.sqlite` is 33.3 MiB; the build fingerprint `de9a6b450666` is the checkout's |

## 9. After merging main: one question for Kashish

Merging `main` brought in EMP1b (MAIN 8, 5 Dec). A **medicine** page is now
also listed when a disease that is not a wide group sits in its folded "no
regulator record" box. That raised listed medicine pages from 1,808 to 3,388.

My first build read that medicine flag (`page_listed`), so listed **protein**
pages went from 838 to 1,005 without anyone deciding it. The build now checks
your words exactly: listed = a medicine acting on it has a card on the **main
Approved list** of some disease page, read the way the medicine page reads that
list, with wide groups kept apart. That gives **838 listed and 12,429
unlisted**. It no longer moves when the medicine-page rule changes.

**Question:** should protein pages follow EMP1b too, so that a medicine listed
only through its no-regulator box also lists its proteins? That would give
1,005 listed. It is a one-line change.

Rechecked on the merged head (`4720f6b`), clean copy, `docker build`:
- every step passed in 16 min 41 s;
- the files copied out of that image, built with the rule above: 13,267 proteins (838 listed, 12,429 unlisted);
- `check`: every protein both ways, 0 problems;
- the 20 proteins drawn: 7,437 pages, 0 problems.

CI on `4720f6b` (both halves of the full suite): passed.
