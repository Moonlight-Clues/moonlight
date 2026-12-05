# Moonlight v1.5.0

Released 6 December 2026.

Moonlight is an explorer for drug-repurposing clues. It is a learning and research
exploration tool. It is never treatment advice.

These notes cover everything that reached the main line from pull request 254 onward.
Several new pages arrive switched off, each behind its own switch, until Kashish says go.
Where that is so, the line says "switched off".

> **PLACEHOLDERS, NOT FINAL. Remove this block before the release is tagged.**
> - **AF1:** TO BE FILLED IN by MAIN 8. AF1 has no pull request and nothing on main yet, so its change is not written here.

## Medicines

- **Medicine pages.** Every medicine can now have its own page, built from the disease
  pages Moonlight already holds. The pages are built and shipped, and they are switched off
  (`MEDICINE_PAGES_ENABLED`).
- **Medicine facts.** Each medicine record now carries its type, its structure, any
  withdrawals and whether it has a boxed warning. Forms with no name are left off.
- **Boxed-warning line.** The line follows the hand-checked list of official labels.
- **Salts and esters.** They fold fully into their medicine, so a medicine and its tablet
  forms read as one item.
- **Molecule drawings.** Drawings now appear on the medicine page. In the large view the
  molecule draws itself, and you can tap an atom.
- **Easier to tap and read.** Small links such as a medicine's name or first-approved year
  have bigger tap areas. On a very narrow phone the two top buttons get their own row so they
  no longer sit on top of the page's trail of links. The keyboard focus ring and the edges of
  buttons use a darker colour the site already had, so they show up better. "Show more" is
  settled before the page first appears, so the page stops jumping. The little triangle on
  folded boxes is one small drawing that turns when the box opens. No words changed.
- **Cleaner cards.** There is a Medicines link, a tighter boxed-warning box and a trial
  phase line under the medicine's name.
- **Pages that would show nothing.** A medicine page with nothing to show now says so, or
  is a 404 instead of an empty page. A disease with an exact "no regulator record" is
  listed.
- **Trial links.** Trial links that did not belong to a medicine were dropped from the
  trials register. Some Open Targets trial pairs no longer appear under "Recruiting now".
- **Printed snapshot.** The printed copy of a page carries the In trials tab, with fixes
  after review.
- **One address moved.** Segesterone's medicine page has a new address. The old one
  redirects to it.

## Proteins

- **Protein data.** Moonlight builds its protein list from the disease and medicine data it
  has just built, so a protein page cannot disagree with them. Twenty-one proteins that the
  Open Targets copy leaves unnamed now have names from HGNC.
- **Protein shapes.** A protein's predicted shape is drawn from AlphaFold DB's backbone:
  a still on the server and a turnable line on the page.
- **Protein pages.** `/protein/<name>` shows the protein, its shape and the medicines that
  act on it. Switched off (`PROTEIN_PAGES_ENABLED`).
- **Proteins A to Z.** `/proteins` and `/proteins/<letter>` list the proteins, with their
  own sitemap part. Medicine pages and disease pages link a protein's name to its page.
  Switched off, with the protein pages.

## Search

- **The right page first.** Search now puts the best match at the top.
- **One search.** `/search` looks for diseases and medicines together. Switched off
  (`ONE_SEARCH_ENABLED`).
- **Everyday words.** Words people type, such as everyday names for a condition, open a
  chosen page first.
- **What search engines read.** The page description and the counts in the server's HTML
  were corrected. The structured data now carries the disease code. Medicine pages say
  what they are about in the structured data too.

## Home and guide

- **One header and one footer.** Every page now has the same header and the same footer,
  drawn from one place. The footer carries the release line, "Data: Open Targets release
  26.09", and a Sources link. The Sources link goes to the guide when the guide is switched
  on. The two indexes, `/diseases` and `/medicines`, link to each other.
- **Night view.** A sun and moon button switches the page between day and night.
- **New home page.** The home page in design A is built. Switched off (`HOME_V2_ENABLED`).
- **Night sky.** The new home page can show tonight's moon, worked out from the time of the
  request. Switched off (`HOME_SKY_ENABLED`).
- **The guide.** `/guide` explains how to read Moonlight and lists its sources with their
  licences. Switched off (`GUIDE_PAGE_ENABLED`).
- **Print and New search.** A print button and a New search button sit at the top of a page.
- **Corrections page.** The page that lists every change made by hand has fixes from its
  review.

## Trust and safety

- **The safety line stays on every page:** "For learning and research exploration, not
  medical advice. Never start, stop or change any medicine without a doctor."
- **Privacy and headers.** A set of privacy and security-header fixes from the code and
  build audit.
- **Preview mode.** A preview switch lets a page be looked at before it goes live, and it
  writes nothing to Firestore.
- **Published data files are written once.** A published file is never replaced.
- **Deploys tell the truth.** A deploy reports what it really did.
- **Rollback.** There is a written rollback runbook and a snapshot of the service that cannot be changed.
- **Reports written down.** The code and build audit, the display-names list for Kashish to
  sign, the note on why there is no multiple sclerosis page and the Open Targets 26.12
  comparison with 26.09 are all in the repository. Reading them changes nothing on the site.

## Under the hood

- Every Python package is pinned to the last good build, and the constraints file is part
  of the build.
- The tests were made more trustworthy. The app's start-up state is reset between test
  files, and a test no longer leaks the Open Targets file setting into the next one.
- A build step now copies the web files before the page build.
- A tidy-up of leftover code and notes from the audit.

## Credits

Moonlight reads facts from Open Targets and the trials register. Gemini explains what it is
handed and is not a source of facts. These are the data sources behind this release, each
with its licence line.

| Source | Used for | Credit line |
| --- | --- | --- |
| Open Targets | Diseases, medicines, proteins, links | CC0 1.0. |
| ClinicalTrials.gov | Trials and recruiting status | ClinicalTrials.gov (U.S. National Library of Medicine) |
| ChEMBL | Molecule structures for drawings | CC BY-SA 3.0. Drawn by Moonlight from ChEMBL data (CC BY-SA 3.0). |
| UniProt | What each protein does | CC BY 4.0. Written by UniProt, read through Open Targets. |
| AlphaFold DB | Predicted protein shapes | CC BY 4.0. Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight. |
| HGNC | Names for proteins the Open Targets copy leaves unnamed | HGNC (CC0) |
| Regulators' public records (FDA, EMA, PMDA) | Approvals and boxed warnings | FDA (openFDA): CC0 1.0. FDA labels, read on DailyMed: Source: National Library of Medicine. EMA: Source: European Medicines Agency. PMDA: Public Data License 1.0. Source: Pharmaceuticals and Medical Devices Agency (PMDA) website, linked on each card. |
