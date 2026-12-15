# SCI0: scientist-view data report

Ticket SCI0 (MAIN 14). This is a report only. No site code, page, test or build file changed.
Everything here was made by `sci0_report.py` in this folder, from the three pinned inputs below.
Its outputs are `sci0_counts.json` (every number in this report) and `sci0_per_protein.tsv` (one row
per listed page).

## Inputs (pinned)

| Input | What | Pin |
|---|---|---|
| Listed protein pages | `https://moonlightclues.com/sitemap-proteins.xml`, fetched 15 Dec 2026, copy in `inputs/`. It holds 998 `/protein/<slug>` pages, the same rows as the /proteins index (ticket PP-3) | sha256 `2ec6641bd6ef36307fa6648fd5564b940c112e08d771984af4b6fd5d44810913` |
| UniProt human reviewed download | `uniprot_sprot_human.dat.gz`, UniProt release 2026_04 (4 Nov 2026), 119,015,991 bytes, from `ftp.ebi.ac.uk/pub/databases/uniprot/current_release/knowledgebase/taxonomic_divisions/`. It holds 20,429 entries | sha256 `01a6dff2d9cd50910e30e8f6389f236880a1ef3bf4fb3459c667c3e25a9c4cda` |
| Open Targets tractability | Open Targets 26.12 `output/target_tractability/00000000.parquet` | sha1 `59fa5db55a0eb26dd390a045b30b58df9ff047d1`, the same as the release's own `release_data_integrity` |

The script stops if either download's hash is not the pinned one. `current_release` on the FTP
moves when UniProt publishes 2027_01, so a rerun after that needs the 2026_04 file from UniProt's
`previous_releases` archive.

**Which UniProt entry a page uses.** The same rule as `scripts/build_proteins.py` (PROT1, PROT2):
`moonlight/protein_uniprot.json` "ids". If a protein is in "more_than_one", the page uses the
accession in `protein_shape_ids.json` when it is one of those. Nothing else is matched. All 996
accessions found this way are primary accessions in the UniProt file.

**What counts.**
- Lab structures: one or more `DR   PDB;` lines. These are experimental structures (X-ray, EM, NMR and so on).
- Binding sites: one or more `FT   BINDING` features.
- AlphaFold id: a `DR   AlphaFoldDB;` line.

## Counts (998 listed pages)

| | Pages |
|---|---|
| Listed pages | 998 |
| With a Swiss-Prot accession (the site's rule) | 996 |
| **With lab structures** | **845** |
| **With binding sites** | **484** |
| **With an AlphaFold id** | **987** |
| With all three | 415 |
| With an accession but none of the three | 2 (lama1, col7a1) |

- Every AlphaFold id is the same as the page's own accession.
- 9 pages have an accession but no AlphaFold id. They are apob, lama1, col7a1, kmt2a, muc16, ryr1,
  lama2, txnrd1 and ryr3. Most are very long proteins.
- PDB lines across the 996 pages: 39,668. By method: EM 21,722, X-ray 17,232, NMR 682, Other 21,
  Neutron 11. Most pages have few: ca2 has 1,243, kras 523, esr1 479, f2 477 and ttr 462.
- Binding-site features: 3,287 in all.

**Two pages have no accession, and they are a finding for Shreshth.** They are ephb6
(ENSG00000106123) and ighg3 (ENSG00000211897). Open Targets 26.12 files their Swiss-Prot accessions,
O15197 and P01860, as `uniprot_obsolete`. That leaves them out of `protein_uniprot.json`. Both are
still reviewed entries in UniProt 2026_04:
- EPHB6_HUMAN: 1 PDB line, 1 binding site, AlphaFold O15197.
- IGHG3_HUMAN: 6 PDB lines, 0 binding sites, AlphaFold P01860.

They are counted here as having nothing, because that is the site's rule today. Counted by
UniProt's own entry, the totals would be 846 lab structures, 485 binding sites and 989 AlphaFold ids.

## Real added size

The record measured is what a page would store if it showed all of it:
- every PDB line's four fields (id, method, resolution, chains and range);
- every binding site's position, ligand name and ChEBI ligand id;
- the AlphaFold id.

These are measured bytes, not estimates.

| Measure | Bytes |
|---|---|
| Per protein, compact JSON: median | 514 (513.5) |
| Per protein: mean | 1,637 |
| Per protein: 90th percentile | 5,459 |
| Per protein: smallest | 40 (no data, empty fields) |
| Per protein: largest | 45,093 (ca2), then f2 23,204, kras 20,172, esr1 19,359, ttr 18,434 |
| **Total, compact JSON, 996 proteins** | **1,630,777 (about 1.6 MB)** |
| One JSON file of all 996 | 1,631,774 |
| That file gzipped (level 9) | 275,687 (about 0.28 MB) |
| **Added to a SQLite file**: one new table, built and vacuumed the way proteins.sqlite is built | **2,412,544 (about 2.4 MB)** |

The PDB lines are 1,459,933 of the JSON bytes (about 90%), binding sites are 131,040 and
AlphaFold ids are 7,932. If a page showed only a count of structures rather than the list, nearly
all of the size would go.

## Open Targets tractability labels, as they appear (for Shreshth)

The order below is the order of first appearance in the 26.12 file. The file calls the label
`category`. The live GraphQL API, still on 26.09 today, calls the same words `label`, in the same
order, as checked on ERBB2. Each label is true or false for a protein.
- The file has 528,332 rows for 18,869 targets.
- 993 of the 998 listed pages have rows: one row per label each.
- The 5 with no rows are ephb6, smn2, hba1, ighg3 and il3ra-ensg00000292332.

| Modality | Label (as written) | True, all targets | True, listed pages |
|---|---|---|---|
| SM | Approved Drug | 780 | 733 |
| SM | Advanced Clinical | 312 | 50 |
| SM | Phase 1 Clinical | 18 | 3 |
| SM | Structure with Ligand | 4,540 | 694 |
| SM | High-Quality Ligand | 2,352 | 697 |
| SM | High-Quality Pocket | 982 | 174 |
| SM | Med-Quality Pocket | 552 | 66 |
| SM | Druggable Family | 2,292 | 657 |
| AB | Approved Drug | 69 | 69 |
| AB | Advanced Clinical | 192 | 48 |
| AB | Phase 1 Clinical | 20 | 9 |
| AB | UniProt loc high conf | 3,236 | 372 |
| AB | GO CC high conf | 4,628 | 622 |
| AB | UniProt loc med conf | 2,920 | 284 |
| AB | UniProt SigP or TMHMM | 6,780 | 590 |
| AB | GO CC med conf | 2,345 | 39 |
| AB | Human Protein Atlas loc | 1,633 | 141 |
| PR | Approved Drug | 0 | 0 |
| PR | Advanced Clinical | 2 | 2 |
| PR | Phase 1 Clinical | 2 | 1 |
| PR | Literature | 269 | 80 |
| PR | UniProt Ubiquitination | 2,692 | 211 |
| PR | Database Ubiquitination | 11,521 | 605 |
| PR | Half-life Data | 8,182 | 499 |
| PR | Small Molecule Binder | 3,047 | 727 |
| OC | Approved Drug | 211 | 209 |
| OC | Advanced Clinical | 259 | 143 |
| OC | Phase 1 Clinical | 9 | 4 |

The modality codes are written as the file writes them: SM, AB, PR and OC. Open Targets' own
documentation spells them out as small molecule, antibody, PROTAC and other clinical. That reading
is not checked against a field in the file, which holds only the codes. These labels are Open
Targets' words and have not been signed for the site.

## Rerun

```
python3 -m venv venv && venv/bin/pip install pyarrow
curl -O https://ftp.ebi.ac.uk/pub/databases/uniprot/current_release/knowledgebase/taxonomic_divisions/uniprot_sprot_human.dat.gz
curl -o target_tractability.parquet https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.12/output/target_tractability/00000000.parquet
venv/bin/python research/sci0/sci0_report.py --sitemap research/sci0/inputs/sitemap-proteins.xml \
    --uniprot uniprot_sprot_human.dat.gz --tractability target_tractability.parquet --out research/sci0
```
