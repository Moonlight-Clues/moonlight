# fixtures/desk_a_3_49: saved answers for ticket 3.49

Three diseases, each with a whole search. Asked live on 2026-11-30 (Open
Targets Platform, data 26.09) with fetch.py's own questions, by running
/api/clues once per disease and saving each answer as sent. The
`target_drugs` answers are saved without indentation, because they are large.

- MONDO_0019735 polymyalgia rheumatica (rows 1 and 2: sarilumab, secukinumab)
- MONDO_0007972 Meniere disease (row 4: diphenhydramine; row 3: betahistine, on hold)
- MONDO_0007191 Behcet disease (row 5: ezogabine)

Filed by question, then by the id asked about, like `fixtures/approvals_by_hand/`:
`disease/`, `family/`, `associated_targets/`, `disease_drugs/`, `target_drugs/`.
Read by tests/test_desk_a_3_49.py. No network.
