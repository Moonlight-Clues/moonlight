# fixtures/c3g_3_64: saved answers for ticket 3.64

Three diseases, each with a whole search. Asked live on 2026-12-01 (Open
Targets Platform, data 26.09) with fetch.py's own questions, by running
/api/clues once per disease and saving each answer as sent. The
`target_drugs` answers are saved without indentation, because they are large.

- MONDO_0018013 complement 3 glomerulopathy (C1: iptacopan, C2: pegcetacoplan)
- MONDO_0019736 dense deposit disease (must not change)
- MONDO_0013892 C3 glomerulonephritis (must not change)

Filed by question, then by the id asked about, like `fixtures/kidney_3_55/`:
`disease/`, `family/`, `associated_targets/`, `disease_drugs/`, `target_drugs/`.
Read by tests/test_c3g_3_64.py. No network.
