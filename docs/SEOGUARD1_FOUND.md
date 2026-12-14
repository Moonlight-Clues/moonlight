# SEOGUARD1: known faults left for MAIN

Ticket SEOGUARD1 (MAIN 13). The standing guard in `tests/test_seo_guard.py` runs on the LIVE1 proof site. These findings are marked **xfail** in that file until a later ticket fixes them. Do not fix them in SEOGUARD1.

## Internal links to noindex trial list pages

**Check:** No indexable page links to a 404, and a link to a noindex page must carry `rel="nofollow"`.

**Finding:** With `TRIALS_PAGE_ENABLED` on, every listed disease page on the proof site links `/trials/<slug>`. Those trial list pages are noindex (TRIALS1d). The link does not carry `rel="nofollow"`. On the 18-disease proof build there are 18 such links.

**Needs a call:** Drop the link from disease pages, allow `/trials/<slug>` to be indexed, or write a narrow exception into LINK1.

**Guard:** `tests/test_seo_guard.py::test_indexable_pages_do_not_link_404_or_noindex_without_nofollow` (xfail).