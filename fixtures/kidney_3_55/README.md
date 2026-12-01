# fixtures/kidney_3_55: saved answers for ticket 3.55

Five diseases, each with a whole search. Asked live on 2026-12-01 (Open
Targets Platform, data 26.09) with fetch.py's own questions, by running
/api/clues once per disease and saving each answer as sent. The
`target_drugs` answers are saved without indentation, because they are large.

- MONDO_0100313 focal segmental glomerulosclerosis (K1: sparsentan)
- MONDO_0005556 lupus nephritis (K2: obinutuzumab)
- MONDO_0005342 IgA glomerulonephritis (K3: atacicept)
- EFO_0700065 hereditary ATTR amyloidosis (K4: tafamidis)
- MONDO_0005300 chronic kidney disease (K5: nine vitamin cards)

Filed by question, then by the id asked about, like `fixtures/desk_a_3_49/`:
`disease/`, `family/`, `associated_targets/`, `disease_drugs/`, `target_drugs/`.
Read by tests/test_kidney_3_55.py. No network.
