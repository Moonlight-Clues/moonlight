# MS1: why is there no page for MONDO_0005301? (report only)

Base: `main` at `8a804bd`. Open Targets 26.09. No code changed; this file is the only change.

## Cause: an id change

In Open Targets 26.09, multiple sclerosis lives under **EFO_0803536**
("multiple sclerosis symptom measurement"). MONDO_0005301 is not in that
release, so it has no slug in `moonlight/addresses.json`, and
`scripts/build_pages.py` writes one row per id that has a slug. The MS page
exists at `/disease/multiple-sclerosis-symptom-measurement`.

| Suspect | Result |
|---|---|
| Filtered as a measurement | No. EFO_0803536 has four groups, so it is not a pure measurement (not in `measurements`). MONDO_0005301 never reaches that test. |
| Left out by a hand list | No. MONDO_0005301 is in no `moonlight/*.json` or `*.py` file. C-195 (lincomycin) uses EFO_0803536. |
| Id change | **Yes.** `fixtures/ms_lookalike/` (ticket 3.14): `disease(MONDO_0005301)` is null; EFO_0803536 lists MONDO_0005301 and EFO_0003885 as `obsoleteTerms`. |
| No Approved medicines | No. `docs/OT1_26_12_diff.md` counts 32 main Approved cards and 214 In trials on the EFO_0803536 page. |

## Smallest fix

For 26.09: none; a MONDO_0005301 row would duplicate the existing page.

For 26.12 (MONDO_0005301 returns, EFO_0803536 becomes a pure measurement, and
`build_addresses.py` stops), OT1's C4/C5, which needs Kashish's decision, all together with the
`fetch.URL` switch and the 26.12 copy:
1. Move EFO_0803536 to `measurements`.
2. Give MONDO_0005301 the slug `multiple-sclerosis`.
3. 301 redirect `/disease/multiple-sclerosis-symptom-measurement` to `/disease/multiple-sclerosis`.
4. Move the C-195 red line to MONDO_0005301.

## Not verified

`pages.sqlite` is not in git and was never opened; the "no row" result is worked out
from the build's input and rules. Pages were not rebuilt. The card counts come from OT1.
