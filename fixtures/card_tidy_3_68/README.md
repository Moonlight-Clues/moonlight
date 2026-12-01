# Saved answer for tests/test_card_tidy_3_68.py (ticket 3.68)

`pah_clues_live.json` is the `/api/clues` answer for pulmonary arterial
hypertension (MONDO_0015924), saved on 1 Dec 2026 from the live Open Targets
API through the app itself (FastAPI test client with startup on, so the trial
rows come from moonlight/trials.sqlite as in the deployed app). Nothing in it
was edited by hand.

What the tests rely on:
- Approved: Sotatercept acts on INHBA, Down, 59 points.
- In trials: Udenafil has 2 trial rows (phase 2/3), Sorafenib has 1.
- New clues: Dibotermin Alfa acts on BMPR2, Up, 85 points.
- Opposite-way box: Methylene Blue Cation.
- Wider-group box (Approved tab): Tolazoline, no protein.
- Folded trial boxes: cards with and without trial rows.
