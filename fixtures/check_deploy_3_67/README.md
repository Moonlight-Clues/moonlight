# Saved answers for tests/test_check_deploy_3_67.py (ticket 3.67)

No live calls. `home.html`, `robots.txt` and `corrections.html` are what the app
itself serves at `/`, `/robots.txt` and `/corrections` (saved with a test client,
no network). `clues_pah.json` is the real answer shape of `/api/clues` for PAH
(MONDO_0015924): the three tabs hold one made-up card each, and "recruiting" is the
real block from moonlight/trials.sqlite (trimmed to two trials). `search_dcmp.json`
is written by hand in the shape of `/api/search` for "DCMP" (id from
fixtures/abbreviations_3_47). Not checked against the live site.
