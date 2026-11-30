# Desk batch B: missing trials and search (study only)

Ticket D-B. Nothing was built or changed under `moonlight/` or `web/`. Data read:
the live Open Targets API (26.09), a local copy of Moonlight's own API run against
it on 2026-11-30, `moonlight/trials.sqlite` (run date 2026-11-30, ClinicalTrials.gov
data of 2026-11-27) and the two older committed copies of that file (`8d2353c`,
`1d6f51a`). The page was driven in a real browser (Chromium, 390x844 phone and
1280x800 desktop).

## Summary for Kashish

Think of the trials file as a **drawer of race cards**, and each card is filed
under exactly **one** disease label. A page only looks in the drawer under its own
label. It never looks under the labels of sub-types.

1. **ARO-ATXN2.** It is in the drawer, filed under *spinocerebellar ataxia type 2*
   only. The *cerebellar ataxia* page looks under its own label, so it never opens
   that folder. (That is on purpose: the build says "no parent or child diseases are
   added".) And the trial is not on the SCA2 page either, for two other reasons:
   it is not a medicine Open Targets knows (so no card) and it is not recruiting
   (so not in "Recruiting now"). **100** trials sit only on sub-types of cerebellar ataxia.
2. **NCT05582837 (Ménière's).** I could not reproduce "missing". It is on the page,
   first row of the **Recruiting now** panel on the In trials tab. It has no medicine
   card because Open Targets lists no nortriptyline or topiramate for Ménière's, and
   the panel is shut until you tap "See the trials".
3. **"DCMP".** Open Targets does not hold DCMP as a name of dilated cardiomyopathy
   (it holds **DCM**). Typing DCMP, Open Targets sends back only "measurement"
   entries, and Moonlight hides those, so the list is empty. Only the Gemini
   "Did you mean" helper can rescue it, and it did (here), but it is not guaranteed.
4. **Anakinra.** On the Ménière's page it sits in two places. As a medicine card it is
   number 6 of 10 in the open box at the very bottom, about **14.6 phone screens**
   down. In the Recruiting panel it is row 2 of 2, but that panel starts shut.

Things I could not pin down are marked **UNSURE** in each section.

---

## 1. NCT06672445 (ARO-ATXN2), "missing from the cerebellar ataxia page"

### What happens

| Step | Finding | Where to see it |
|---|---|---|
| In the file? | **Yes.** start 2024-12-17, status `ACTIVE_NOT_RECRUITING`, interventional, drug "ARO-ATXN2 Injection" + placebo | `trials.sqlite` table `studies`; same in `8d2353c` |
| Linked to which disease ids? | **Exactly one:** `MONDO_0008458` (spinocerebellar ataxia type 2) | `SELECT disease_id FROM study_diseases WHERE nct_id='NCT06672445'` |
| Is SCA2 under cerebellar ataxia (`MONDO_0000437`)? | Yes, but **4 steps down**. Open Targets `descendants` of MONDO_0000437 holds it (151 ids). Direct children are only 7 (6 HP symptoms and hereditary cerebellar ataxia) | `{ disease(efoId:"MONDO_0000437"){ children{id} descendants } }` |
| Does the build copy links up the tree? | **No, by design:** "The ids exactly as given: no parent or child diseases are added." | `scripts/build_trials.py:196-213` |
| How does a page read the file? | `recruiting_for(disease_id)` matches `study_diseases.disease_id = ?` (exact id) | `moonlight/trials.py:223-268`, SQL at about line 240 |
| Would it show if the ids matched? | **No.** `recruiting_for` keeps only `RECRUITING` and `ENROLLING_BY_INVITATION` | `moonlight/trials.py:251` |
| Is it on the SCA2 page itself? | **No.** Local `/api/clues?disease_id=MONDO_0008458` does not contain the NCT number. SCA2 has `recruiting.total = 0`. Open Targets knows no drug named ARO-ATXN2 (`search(queryString:"ARO-ATXN2", entityNames:["drug"])` gives no hits), and the SCA2 drug list has only 3 rows (riluzole, lithium carbonate, immunoglobulin G), none citing the trial | `GET /api/clues?disease_id=MONDO_0008458`; Open Targets `disease(efoId:"MONDO_0008458"){drugAndClinicalCandidates{count rows{drug{name}}}}` |
| Is it on the cerebellar ataxia page? | **No** (`NCT06672445` absent from `/api/clues?disease_id=MONDO_0000437`) | same call |

**Cause (reproduced):** a trial is only reachable from a page by (a) a medicine card whose
Open Targets evidence cites it, or (b) the Recruiting now panel, which needs the exact
disease id *and* a recruiting status. ARO-ATXN2 fails (a) (not an Open Targets drug) and
(b) (status, and also the exact-id rule on the parent). So the report's premise is slightly
off: it is missing from the SCA2 page too, not only the parent.

**Not a build fault.** The file faithfully records what Open Targets' clinical report gave
(one disease id, no ancestors). The "exact id only" rule is documented and deliberate, so I
am not stopping for the build rule. Any option below that rolls trials up at build time **would** be
a change to `scripts/build_trials.py`, and would need its own ticket.

### Count: trials only on a sub-type, not on the parent page

Computed from `trials.sqlite` with the 151 descendants from Open Targets:

* Trials linked to the parent id itself: **34** (3 are recruiting, so the panel shows 3 today).
* Trials linked to at least one descendant: **102**. Of those, **100 sit on a sub-type and
  not on the parent id** (ARO-ATXN2 is one of them). 2 sit on both.
* Trials only on a *direct* child of cerebellar ataxia: **0** (a one-step roll-up gains nothing).
* Their status: 66 completed, 9 active not recruiting, 7 unknown, 7 recruiting, 6 terminated,
  4 withdrawn, 1 enrolling by invitation.
* Where they sit (distinct trials per sub-type): Friedreich ataxia 61, ataxia telangiectasia 14,
  Machado-Joseph disease 8, SCA2 4, cerebrotendinous xanthomatosis 4, SCA1 3, DRPLA 3,
  fragile X tremor/ataxia 3, and 7 more sub-types with 1 each.
* With a full roll-up, the Recruiting panel would go from **3 to 11** trials (7 recruiting + 1 by
  invitation added). ARO-ATXN2 would still not be in it (not recruiting).

### Options (nothing built)

**A. Roll recruiting trials up, in the panel only.** On the parent page, "Recruiting now" also
counts trials of every sub-type. Each row gets a label such as *"Filed under: spinocerebellar
ataxia type 2"*. The first sentence becomes *"11 trials are recruiting in 4 countries. 8 of
them are filed under a narrower disease."* ARO-ATXN2 still would not appear (it is not recruiting).
Needs: a list of sub-types (Open Targets `descendants`, one extra request per page, or a build-time
column) and an edit to the R-ticket wording. Small, and fits Kashish's existing narrower-disease idea.

**B. A folded box, like the medicine boxes.** Under the In trials list, a folded box:
*"Trials filed under a narrower disease (100)"*, with a short note: *"These trials are for a
sub-type, not for this disease itself. They are not shown as clues."* Rows grouped by sub-type
name, each with its status. This is the only option that would show ARO-ATXN2 (it lists every
status). It mirrors the rule that already puts medicines approved for narrower diseases in their own
folded box. Needs a new list on the page and a new API field, so a bigger ticket, and Kashish should
decide whether non-recruiting sub-type trials belong at all.

**C. A one-line pointer, nothing rolled up.** On the parent page: *"Trials for narrower diseases,
such as spinocerebellar ataxia type 2, are on those diseases' own pages."* with links to the
narrower pages that have trials. Smallest, no data change, but the person still has to click through,
and ARO-ATXN2 is still not on the SCA2 page (see above), so on its own this fixes nothing for this trial.

Whichever is chosen, a rolled-up trial must say it is for a **narrower** disease. It must not read
as a trial for the page's disease, in line with the "not a new clue / wider-narrower label" rules.

**UNSURE:** whether the reporter looked on the SCA2 page too. If they did, they would also have
found it missing there; the two causes above are the whole story for that page.

---

## 2. NCT05582837 (Ménière's disease), reported missing

### What happens

| Step | Finding | Where |
|---|---|---|
| In the file? | **Yes.** Title "Treatment of Meniere's Disease With Migraine Medications", start 2022-08-01, interventional, one drug entry "nortriptyline + topiramate" | `trials.sqlite` |
| Status | `RECRUITING` (same in the 26 Nov and 30 Nov builds) | `studies.study` JSON, `statusModule.overallStatus` |
| Linked disease ids | **One:** `MONDO_0007972` (Meniere disease) | `study_diseases` |
| Reaches the API? | **Yes.** `/api/clues?disease_id=MONDO_0007972` → `recruiting.trials[1]`: `NCT05582837`, `United States`, status `RECRUITING`, Phase 4, started 2022 | local API |
| Reaches the page? | **Yes.** In trials tab → "Recruiting now" panel → "See the trials" → **row 1 of 2** under the default country, United States | browser run below |
| Is there a medicine card for it? | **No.** Open Targets' Ménière's list has 23 rows, none is nortriptyline or topiramate, and none cites this trial. The words *nortriptyline* and *topiramate* appear nowhere in the page's answer | `disease(efoId:"MONDO_0007972"){drugAndClinicalCandidates{rows{drug{name} clinicalReports{url}}}}` |

### The exact step where it drops out

It does **not** drop out of the answer today. What it can't do is become a **card**: a card
needs an Open Targets row for a medicine, and Open Targets has none for this combination,
so the panel is its only home. (Moonlight's search file `disease_search.sqlite` covers only 4 diseases and
Ménière's is not one, so the ClinicalTrials.gov name-search route that adds extra cards does not run.)

On the page the route is:

1. The page opens on the **Approved** tab; the Recruiting panel is hidden there (`web/index.html:1386-1388`,
   `showRecruiting`: only when `currentTab === "trials"`).
2. Tap **In trials** (the tab bar sits at y = 960 px on a phone, below the first screen).
3. The panel is at y = 1038 px and its list is **closed** (`recruitingOpen = false`, `web/index.html:1365`).
   The "See the trials" button is at y = 1262 px, which is below the first screen even after tab 1
   (`scrollY` 173 + 844 < 1262).
4. Tap **See the trials**. Row 1 is `NCT05582837`.

So on a phone that is **2 taps and 2 short scrolls**. A person who scans the cards for a
nortriptyline/topiramate card will not find one.

### What could really make it disappear later (not happening now)

* `moonlight/api.py:862,891`: the whole Recruiting panel is dropped if the trials file is more than 14 days
  old. This file's date is 2026-11-30, so the panel goes after 2026-12-14 unless the file is rebuilt.
* `moonlight/trials.py:251`: if a later rebuild finds the status changed from RECRUITING (say to
  ACTIVE_NOT_RECRUITING), the row leaves the panel and nothing else shows the trial.

**UNSURE:** (a) where the reporter looked and when. The older file copies agree with today's, so
no earlier build would have dropped it; (b) why Open Targets has no drug row for this trial. That
happens inside Open Targets, which I can't see from the live API. The reporter's own screenshot or
URL would settle (a).

### Options

No fix needed to make it appear. If the desk wants it easier to find, see item 4's change (the same
panel, the same toggle).

---

## 3. "DCMP" finds nothing

### Step by step through the code

Reproduced with `GET /api/search?q=DCMP` against live Open Targets.

1. `moonlight/api.py:1001-1012` (`search`): counts the visit, length 4 is under the 100-letter limit,
   `text = "DCMP"`.
2. `moonlight/api.py:1019`: starts the Gemini side lane `translate.did_you_mean("DCMP")`.
3. `moonlight/api.py:1021`: `search_diseases` → `moonlight/fetch.py:734` `search_matches("DCMP")`.
4. `fetch.py:746`: one Open Targets request: `search(queryString:"DCMP", entityNames:["disease"], page:{index:0,size:10})`
   (`SEARCH_SIZE = 10`, `fetch.py:88`). Open Targets reports `total: 23`, and sends the first 10.
5. **All 10 hits are "measurement" entries** (for example `OBA_2040721` "level of autophagy protein 5 in blood
   serum", `EFO_0006827` "renin–angiotensin–aldosterone system measurement", `EFO_0800792` "X-18888 measurement"),
   each with `category = ["measurement"]` only.
6. `fetch.py:757` `elif not _only_a_measurement(hit)` (helper at `fetch.py:721`) drops every one of them
   (Kashish's 13 Nov / 16 Nov decisions). `_is_what_was_typed` finds nothing: no name or exact synonym equals "dcmp".
   `search_matches("DCMP")` returns `[]`.
7. `api.py:1021-1026` also asks `search_matches` for the "also called" word: nothing.
8. Side lane (`translate.py:230` `did_you_mean` → `:190` `suggest_names`): Gemini is given the typed word with
   a 3-second limit (`translate.py:54`). In 4 fresh runs it took 1.0-1.5 s and gave "Dilated cardiomyopathy" plus
   "Dyskeratosis congenita" (and sometimes "Decompression sickness" or "Decompensated cardiomyopathy": the names
   vary from run to run). Each name is looked up in Open Targets (`translate.py:218` `_confirm`) and kept only if
   Open Targets has it.
9. Local result: `{"matches": [], "did_you_mean": [dilated cardiomyopathy MONDO_0005021, dyskeratosis congenita MONDO_0015780]}`.
10. Page (`web/index.html:1090-1100`): shows the chips, and the note *"No disease matched “DCMP”."* With no suggestions
    the note adds *" Try another name."* and nothing else.

**Cause (reproduced):** Open Targets' text search for "DCMP" returns only measurement entries, which Moonlight
deliberately hides, so the real matches list is empty. The only rescue is Gemini's "Did you mean". If Gemini
is slow (over the 3-second limit), has no key, errors, or guesses other names, the person sees only
*"No disease matched “DCMP”. Try another name."*

### Does Open Targets hold "DCMP" as a synonym of dilated cardiomyopathy?

**No.** `disease(efoId:"MONDO_0005021"){synonyms{relation terms}}` has 26 exact synonyms, among them **"DCM"**,
"DCM - Dilated cardiomyopathy" and "Cardiomyopathy, dilated", plus 2 related, 0 narrow and 0 broad ones.
No term equals or contains "dcmp". Of the first 50 diseases returned for "dilated cardiomyopathy", none has a
"DCMP" synonym. Open Targets search for `DCM` finds MONDO_0005021 first; `DCMP1` and `DCM1` find nothing.

**UNSURE:** whether the person who reported it saw the "Did you mean" chips. It depends on the deployed
Gemini key, its speed at that moment and which names it gave. I can only say it works here, not that it always does.

### Options for a fix

**A. A small hand list of abbreviations** (new file, like `left_out.json`/`approvals.json`):
`{"dcmp": "MONDO_0005021"}`. In `search`, if the typed word equals a key (case and spaces ignored), look
that id up in Open Targets and offer it under "Did you mean", as *"DCMP → dilated cardiomyopathy"*. The id must
still be confirmed by Open Targets, so Moonlight never invents a disease. It works when Gemini is down. Kashish
would sign: (1) the **list itself**, each abbreviation with the one disease id it means; (2) that an abbreviation with
more than one meaning is **not** put on the list (DCMP also drew "decompression" guesses from Gemini);
(3) the wording shown to the person, for example *"DCMP is a common short name for dilated cardiomyopathy."*
Because this is a new hand-written fact that does not come from Open Targets, it needs her approval under
"Moonlight's code reads facts from two machine sources and no more". **I'd flag that rule to her.**

**B. Say it plainly when the list is empty.** Change the note to *"No disease matched “DCMP”. Short names often do not
match. Try the full name."* No data, no new fact. Needs her sign-off on the sentence only.

**C. Make the Gemini lane steadier.** For example, raise `GEMINI_SECONDS` or retry once. This helps the "slow"
case only, costs the person a longer wait, and Gemini's names still vary. **UNSURE** that it fixes what the reporter saw.

**D. Ask Open Targets to add "DCMP" as a synonym of MONDO_0005021.** The cleanest, because Moonlight would then find it
with no code. Outside our control and slow.

Suggested order: A + B together, D in the background.

---

## 4. Anakinra trial "on the page but hard to find" (desk row 84)

There is no desk sheet in the repo, so **I cannot confirm what row 84 says (UNSURE)**. The
only anakinra trial in a Ménière's context is `NCT03587701`, and it is on the Ménière's page
(`MONDO_0007972`), so I took that as the row. Anakinra appears nowhere else in the repo's tests except
`tests/source_2_53.py:93`.

### Where it sits, and why

It is on the page **twice**; both were measured (phone 390x844; desktop 1280x800 in brackets).

**(a) As a medicine card, which is probably what the reporter means.**
* The In trials tab holds 12 "Already being studied" cards, then the folded box
  *"More medicines in trials for this disease. They do not act on one of the 25 proteins."* (`web/index.html:581`;
  the box is **open** by default: `index.html:1615`). Anakinra is in that box: card **6 of 10**.
* Card position: y = **12,334 px** on a 14,273 px page, which is **14.6 screens** from the top
  (desktop 12.9). That is about 13 swipes on a phone, plus the first one to reach the tab bar.
* Taps: **1** (the In trials tab). The box needs no tap.
* **Why so far down:**
  1. The 12 cards above it are tall (about 733 px each, 8,802 px in all). These cards are for medicines that act on one of the 25
     proteins (`engine.py:1208-1222`).
  2. Anakinra does not act on one of the 25 proteins, so it lands in the "More medicines" box, below those cards.
  3. Inside the box the order is newest trial first (`api.py:827+`, ticket 3.31). Anakinra's trial started in 2019,
     behind five medicines whose trials started in 2020-2025 (Ebselen, Isosorbide, Bupropion, Lamotrigine, Venlafaxine, in that
     order), at about 462 px a card.
  4. The box title talks about "the 25 proteins", which tells a reader nothing about where to look.

**(b) In "Recruiting now"** (`NCT03587701` is recruiting, started 2019, Phase 2, United States).
* Row **2 of 2** under the default country (United States): the Ménière's trial `NCT05582837` is first.
* Taps: **2** (In trials, then "See the trials") and **2 short scrolls** (the "See the trials" button is at y = 1262 px, below
  the first screen). The row sits at y = 1485 px.
* **Why hard to find:** the list starts shut (`recruitingOpen = false`, `index.html:1365`), and a shut panel shows
  only a sentence: *"2 trials are recruiting in the United States."* No medicine name is visible until it is opened.

### One small change (not built)

**Open the Recruiting now list by itself when it holds 3 trials or fewer** (a one-line change where the page draws the
panel, `web/index.html:1365`: `recruitingOpen = recruiting.trials.length <= 3`). The Ménière's page would then show
both recruiting trials, Anakinra included, the moment the person lands on the tab, with no "See the trials" tap. For
longer lists the panel stays shut, as now.

It is small, touches no data, and weakens no safety text. Kashish should check it with the R3/R4 panel tests, because
they probably assume the list starts closed, and she would have to approve any test change that follows.

---

## Reproduce it

```
# Local app against live Open Targets (Gemini key is added by the session's proxy)
python -m uvicorn moonlight.api:app --port 8765
curl 'localhost:8765/api/clues?disease_id=MONDO_0007972'   # Ménière's
curl 'localhost:8765/api/clues?disease_id=MONDO_0008458'   # SCA2
curl 'localhost:8765/api/clues?disease_id=MONDO_0000437'   # cerebellar ataxia
curl 'localhost:8765/api/search?q=DCMP'
# Trials file
SELECT disease_id FROM study_diseases WHERE nct_id IN ('NCT06672445','NCT05582837');
# Open Targets (https://api.platform.opentargets.org/api/v4/graphql)
{ disease(efoId:"MONDO_0000437"){ children{id} descendants } }
{ disease(efoId:"MONDO_0005021"){ synonyms{relation terms} } }
{ search(queryString:"DCMP", entityNames:["disease"], page:{index:0,size:50}){ total hits{id name category} } }
```

## What was not verified

* The deployed site and its trials file, which may differ from this checkout's file.
* The desk sheet itself (rows, screenshots, dates), which is not in the repo.
* ClinicalTrials.gov directly (outside the allowed sources), so the statuses are those in the file.
* Why Open Targets holds no drug row for NCT05582837 and no record of ARO-ATXN2.
* Gemini behaviour in production (key, speed, names) for "DCMP".
