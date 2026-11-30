# Reddit strategy to 3 December (ticket 3.46)

Study and drafts only. Nothing was posted, voted on, joined or messaged. Written 30 November 2026.

## One-page summary

**Read this first: what could and could not be seen.**
Reddit refused every direct visit from the agent's machine ("blocked by network security"), so no subreddit page was opened first-hand. As the ticket allows, everything here comes from web search. That means:

- Every rule in the map is second-hand: a search result showing a copy of the rules, a news report, or a third-party summary. Each row says which.
- No member count and no "posts in the last week" figure was seen on Reddit. Those cells say "not seen". Nothing was estimated.
- **Our account's posts could not be read.** Search found only two traces on outside aggregator sites (Part C). So Part E is built from the rules alone, as the ticket says to do.
- Before any draft is posted, a person must open that subreddit's rules on a phone and check the lines marked **Check first**.

**The map (reddit_map.csv): 24 subreddits.**

| | High fit | Medium fit | Low fit | Rule text seen (second-hand) |
|---|---|---|---|---|
| A. Builders (15) | 2 | 6 | 7 | 9 yes, 2 partly, 4 no |
| B. Rare disease (9) | 2 | 4 | 3 | 5 yes, 2 partly, 2 no |

- Best builder places: **r/SideProject** (made for showing a project) and **r/coolgithubprojects** (made for repo links).
- Best patient places: **r/CysticFibrosis** (has a weekly thread for this) and **r/rarediseases** (needs a moderator's yes first).
- Closed to us: **r/opensource**. News reports say its October 2026 rules bar projects made with AI and projects under a year old. Moonlight is both. Do not post there.
- r/bioinformatics removes posts that promote your own software. A discussion with **no link** is the only honest way in.

**The plan (Part E): six items in four days, never more than two a day.**

| Day | Item | Where | Link? |
|---|---|---|---|
| Mon 30 Nov | 1. Build story | r/SideProject | yes |
| Mon 30 Nov | (message, not a post) Ask r/rarediseases moderators | modmail | no |
| Tue 1 Dec | 2. Repo link | r/coolgithubprojects | yes |
| Tue 1 Dec | 3. Discussion question | r/bioinformatics | **no link** |
| Wed 2 Dec | 4. Showcase | r/Python | yes |
| Thu 3 Dec | 5. Comment in the weekly thread | r/CysticFibrosis | yes |
| Thu 3 Dec | 6. Comment in the monthly thread | r/CaregiverSupport | yes |
| Only after a yes | 7. Discussion post | r/rarediseases | only if moderators allow |

**Three things to decide before posting** (they are choices for Kashish and Shreshth, not for an agent):

1. Reddit's own rules need users to be 13 or older, so an adult has to do the posting and replying.
2. Whether posts say the product lead's age. The drafts say "a family team" and mark the one optional line.
3. Whether replies to questions on our own threads count toward "two a day". This plan assumes they do not, because rule 2 says every real question gets an answer.

---

## What is true about Moonlight (from the repo, used in every draft)

Taken from README.md, the guide inside web/index.html, docs/benchmarks and CLAUDE.md. Nothing else is claimed.

- Type a disease, pick the one you mean, get one page in plain words with three tabs: **Approved**, **In trials**, **New clues**.
- Facts come from the Open Targets Platform; trials from ClinicalTrials.gov. "Not every trial is listed."
- New clues are approved medicines that act on a protein linked to the disease, with no trial for it recorded. "Connections worth reading about, never treatments."
- Every card shows its source, and a Report button. Every page shows the safety line.
- The audit "Do the labels agree?": 4,631 Approved cards on 1,313 disease pages checked against official labels. Where a label could be read (3,934 cards) it at least partly supports the card in 83.2% of cases and fully matches in 25.3%. A program read the labels; no doctor has checked it yet. DOI 10.5281/zenodo.24549100.
- Open Targets confirmed seven wrong approval records we reported and will correct them in release 26.12. That is a correction to their data, not an endorsement of Moonlight.
- Open source, MIT. Python, FastAPI, one static HTML page. Tests run on saved answers and never touch the network.
- Gemini only puts handed records into plain words; it is never a source of facts. What a visitor types is sent to Gemini, so they should type no names or private details.
- Visits are counted with Umami, no cookies, never the disease or anything typed.
- Team: The SMAKS Project, Kochi. The code is written by AI coding agents, one ticket at a time, and a person reviews every change.

**Do not say** (not in the repo): "about 20,000 diseases", or that Moonlight helped any person find a trial or a treatment. An outside aggregator's summary used both. See Part C.

---

## Part A: Builder subreddits

Full rows with sources are in reddit_map.csv. "Not seen" means the fact was not visible in any source.

| Subreddit | Self-promotion | Words seen (under 15) | Medical advice | Fit |
|---|---|---|---|---|
| r/SideProject | allowed, per third-party pages that disagree on details | none from the subreddit | not seen | **High**: made for showing a project and asking for feedback |
| r/coolgithubprojects | allowed | "share you own project or simply some cool findings" | not seen | **High**: a repo link is what the place is for |
| r/Python | Showcase flair only | (paraphrase) showcase flairs merged into one, Feb 2024 | not seen | Medium: right language, rules seen are from 2024 |
| r/bioinformatics | not allowed | (paraphrase) promoting software you built is removed | not seen | Medium: right readers, no-link discussion only |
| r/webdev | Saturdays only | "limited to Showoff Saturday" | not seen | Medium: next Saturday is 5 December |
| r/healthIT | not seen | none | not seen | Medium: ask moderators first |
| r/datasets | not seen | none | not seen | Medium: the audit is a real public dataset |
| r/DrugDesign | not seen | none | not seen | Medium: closest drug-discovery place found |
| r/opensource | **not allowed for us** | (paraphrase of news) AI-made and under-one-year projects barred | not seen | Low |
| r/learnprogramming | allowed, sparingly | "No spam or tasteless self-promotion" | not seen | Low: it is for learners' questions |
| r/indiehackers | unclear | "we will likely introduce a weekly self-promotion thread" | not seen | Low: business talk |
| r/medicine | not seen; flair and karma needed | "not for personal medical advice" | **yes** | Low for now: strict entry |
| r/dataisbeautiful | charts only | (paraphrase) credit the maker and the data | not seen | Low: we have no chart |
| r/InternetIsBeautiful | not seen | "No Aggregations or Collections" | not seen | Low |
| r/biotech | not seen | none | not seen | Low: industry and careers |

Gaps to be honest about: no community just for parent-and-child coding or family builders turned up in search. r/drugdiscovery did not turn up at all.

## Part B: Rare-disease subreddits

"Diseases Moonlight has pages for" was read as: the 50 diseases in docs/benchmarks/2026-11-24-per-disease.csv, the diseases with stored trial searches (cystic fibrosis, Friedreich ataxia, sclerosing cholangitis) and the quick-start disease (pulmonary arterial hypertension). Moonlight can open a page for other diseases too.

| Subreddit | Self-promotion | Words seen (under 15) | Medical advice | Fit |
|---|---|---|---|---|
| r/CysticFibrosis | weekly thread only | "General Weekly Self-Promotion Thread" (thread title) | not seen | **High**: a thread exists for this, and Moonlight stores cystic fibrosis trials |
| r/rarediseases | unclear: ask moderators | (paraphrase) Rule 1 recently changed to keep the focus on rare conditions | not seen | **High**, needs a moderator's yes |
| r/CaregiverSupport | monthly thread only | "Research Requests Monthly Edition" (thread title) | not seen | Medium: the thread takes app-testing requests |
| r/ChronicIllness | not seen | "This is not a subreddit for medical advice." | **yes** | Medium: ask moderators |
| r/ALS | not seen | (paraphrase) no asking for a diagnosis | yes, for diagnosis questions | Medium: rules seen are old, ask moderators |
| r/MuscularDystrophy | not seen | none | not seen | Medium: ask moderators |
| r/MultipleSclerosis | under a 10-to-1 rule | "self-promotion posts must comprise less than 10% of your posts" | **yes** | Low: our account has no history there |
| r/lupus | not seen | none | not seen | Low |
| r/clinicalresearch | not seen | none | not seen | Low: a workplace community |

**Not checked at all.** Search returned nothing usable for communities on Huntington disease, pulmonary hypertension, myasthenia gravis, sickle cell disease, haemophilia, Friedreich ataxia, sclerosing cholangitis, amyloidosis, IgA nephropathy, polycystic kidney disease, neuromyelitis optica, or for patient-advocacy communities. They are not in the CSV because even their names were not confirmed.

One caution from our own data: the Huntington disease page had 6 Approved cards in the 24 November benchmark, and the label reader marked 4 of them NO and none YES. Do not send Huntington families there until someone has looked at those cards.

---

## Part C: Our posts so far

**They could not be read.** Reddit blocked direct visits, and search engines returned no Reddit page for our account or for "moonlightclues". Two outside aggregator sites carried traces (reddit_our_posts.csv):

| Date shown | Title shown | Subreddit | Status, score, replies, moderator action |
|---|---|---|---|
| 25 Nov 2026 | "Open-source medicines explorer Moonlight helps an Indian patient find a US clinical trial" (listed under our account) | not seen | not seen |
| 23 Nov 2026 | "Moonlight: search explorer of approved and trial medicines across ~20,000 diseases" (the aggregator's headline; maybe not our title; not confirmed as our account) | not seen | not seen; the site shows "16 engagement", meaning unknown |

The second site's AI-written summary says patients on Reddit reported errors after Moonlight was tried in rare-disease communities. That is unconfirmed.

### What worked and what didn't

This cannot be answered from evidence. No reply, score, removal or moderator note was seen. What can be said:

- **Which subreddits were open to us:** unknown. Shreshth or Kashish can fill in reddit_our_posts.csv from the account's own profile page in a few minutes; that would turn this section into a real one.
- **Which kinds of post got real replies:** unknown. If the aggregator summary is right, the most useful replies were people pointing out errors. That matches what Moonlight is good at: asking "what is wrong on this page?"
- **What to stop doing** (from the rules and from Moonlight's own safety rules, not from results):
  - Stop using titles that say Moonlight *helped a patient* find a trial or a medicine. In a patient community that reads as a promise, and the page itself says "this is not advice to join one".
  - Stop using "about 20,000 diseases" unless a ticket shows where the number comes from. It is not in the README.
  - Do not post in r/opensource under its current rules.
  - Do not paste one text into several subreddits.

---

## Part D: Strategy

### 1. Who we want

| Who | What Moonlight gives them, in one sentence | Where they should land |
|---|---|---|
| Patients and caregivers | One plain-language page showing which medicines the records list as approved or in trials for their disease, each with its source, to take to their doctor as questions. | Their disease's page, on the tab they asked about: `https://www.moonlightclues.com/?disease=<id>&tab=approved` or `&tab=trials` |
| Doctors, pharmacists | A quick way to test a condition they know well and tell us what is missing or wrong, with the official label beside each card. | The guide, which ends with "Doctor, pharmacist or researcher?": `https://www.moonlightclues.com/?guide=1`, then a disease of their choice |
| Builders | An open, small, tested codebase and a public audit of how well an open database agrees with official labels. | The GitHub repo `https://github.com/Moonlight-Clues/moonlight`, then `/corrections` and the audit DOI |

### 2. Honest posting rules

1. Every post and comment says plainly: **we build Moonlight.** It also says the code is written with AI agents wherever a community cares about that.
2. No medical advice, ever. If someone asks "should I take this?", the answer is the safety line and "that is a question for your doctor".
3. No posting where the rules forbid it. Where rules are unclear or unseen, ask the moderators first and wait for a yes.
4. Never the same text in two subreddits. Every draft below is written separately.
5. Reply to every real question, within a day.
6. Never ask anyone for health details. Remind people to type no names or private details into the search box.
7. If a post is removed, do not repost it. Read the removal note, thank the moderators, write it down in reddit_our_posts.csv.

**Draft message to moderators** (change the two bracketed parts for each subreddit):

> Subject: May we share a free, open-source research page here? Asking first.
>
> Hello. We build Moonlight (moonlightclues.com), a free, open-source page that shows, for one disease, the medicines public records list as approved, in trials, or linked by research. Every card shows its source. It is for learning and research, not medical advice, and it says so on every page. We earn nothing from it and there are no ads.
>
> We would like to [post once asking what people wish such a page told them / leave one comment in your weekly thread]. We read your rules and could not tell whether that is allowed [say which rule]. If the answer is no, we will not post. If yes, tell us any wording or flair you want, and whether a link is all right. We will answer every question ourselves and will not give medical advice.
>
> Thank you for looking after this community.

### 3. Post types that fit

Part C gave no results to rank by. This order comes from the rules and is marked as a guess:

1. **Answers in threads made for it** (weekly or monthly threads). Lowest risk: the community has already said yes.
2. **A discussion question with no link.** Useful to them even if nobody ever visits us.
3. **A build story** in builder communities that exist for it.
4. **A "what's in trials for this disease" walk-through.** Only where moderators have said yes, and only for a disease page we have checked by hand that week.
5. **A stand-alone post in a patient community.** Last, and only with a yes.

After 3 December, re-rank this list using real numbers.

### 4. From visit to use

**What a new visitor sees first** (from web/index.html): the name and tagline, the safety line, "Research a disease: approved medicines, trials and new clues", a search box with an Explore button, "New here? How to use Moonlight.", and one Quick start button: Pulmonary arterial hypertension. After a search they pick the disease they mean, wait while data is fetched, and the Approved tab opens first.

**Up to five small ideas. Ideas only; nothing was built.**

1. **More Quick start buttons.** One button means most visitors have nothing of their own to tap. Add a few diseases whose pages have been checked by hand.
2. **Always share the deep link.** A link like `?disease=MONDO_0009061&tab=trials` skips typing, choosing and one wait. Use it in every patient-community post.
3. **One "start here" sentence above the tabs** for first-time visitors, for example: "Approved shows what exists today. In trials shows what is being tested. New clues are only things to read about."
4. **A feedback line near the top of a result page**, not only at the bottom: "Something wrong or confusing? Tell us." Reddit visitors who are annoyed leave before they reach the footer.
5. **Say how long the wait is.** "Please wait, fetching data" could say roughly how long, so people do not leave during the first load.

### 5. How we'll know it worked

Using only what exists today. No new trackers, no cookies.

- **Replies:** for each item, count real questions, corrections offered, and whether the post stayed up. Write them in reddit_our_posts.csv the next day.
- **The feedback desk:** count new reports per day and per disease in the reports collection, before and after each post. A cystic fibrosis report the day after the cystic fibrosis comment is the clearest signal there is.
- **Email and GitHub:** messages to hello@moonlightclues.com, new "Wrong medicine" issues, new stars or forks after the builder posts.
- **Visit counts already in place:** the Umami count the page already uses (no cookies, never the disease), and the hosting service's own request counts for `/api/clues`, if someone can read them. Compare each posting day with the same weekday a week before.
- **What counts as worked:** at least one real correction or question per post, no removals, and more `/api/clues` requests than visits to the front page alone would explain. Three removals means stop and rethink.

---

## Part E: Posting plan, 30 November to 3 December

At most two posts or comments a day. Patient communities come last. An adult posts. Before each item, do its **Check first** line on the phone; if the check fails, skip the item and do not swap in another subreddit that day.

### Monday 30 November

**Item 1. r/SideProject: build story (post)**

- *Why allowed:* the community exists for showing a project and asking for feedback (several third-party summaries; the subreddit's own rules were not seen).
- *Check first:* open the rules. Look for any limit on links, on AI-built projects, or on how new an account must be.

> **Title:** We build Moonlight: type a disease, get its approved medicines, trials and research clues on one plain page
>
> We are a small family team in Kochi, India, and we build Moonlight. I'm posting to ask for feedback, not to sell anything. It is free, open source (MIT), and has no ads.
>
> The problem: records of which medicines are approved or in trials for a disease are public, but scattered and written for scientists. Moonlight reads one open database (Open Targets) plus ClinicalTrials.gov and puts one disease on one page with three tabs: Approved, In trials, and New clues. Every card shows where its fact came from.
>
> The hard part was not the code. It was finding out the database is sometimes wrong. We checked 4,631 "approved" cards against official labels. Where a label could be read, it at least partly agreed 83% of the time and fully matched only 25% of the time. A program did that reading and no doctor has checked it yet, so we say so. We reported seven clearly wrong records and Open Targets confirmed all seven.
>
> How it is built: Python, FastAPI, one static HTML page. The code is written by AI coding agents, one small ticket at a time, and a person reviews every change. Tests run on saved data and never touch the network.
>
> [Optional line, family's choice: Our product lead is nine. She decides how it behaves and says when to merge.]
>
> It is for learning and research, not medical advice.
>
> What I'd love to know: open it, try a disease you know something about, and tell me the first thing that confused you.
>
> https://www.moonlightclues.com
> Code: https://github.com/Moonlight-Clues/moonlight

*Likely question 1:* "Couldn't this lead someone to change their medicine?"
> That is the thing we worry about most. Every page carries the line "Never start, stop or change any medicine without a doctor." The New clues tab says on every card that these are things to read about, never treatments, and it says when the data does not show which direction the disease needs. If you see wording anywhere that sounds like advice, please tell me. We treat that as a bug.

*Likely question 2:* "What does the AI do? Does it make things up?"
> There are two different uses. AI agents write the code, and a person reviews it. On the site, an AI model only turns records it is handed into plain sentences, and a check then makes sure it added no disease, medicine or link of its own. It is never the source of a fact. The facts come from Open Targets and ClinicalTrials.gov, and each card links to them.

**Also on Monday (a message, not a post):** send the moderator message from Part D to r/rarediseases, with "post once asking what people wish such a page told them". Do nothing there until they answer.

### Tuesday 1 December

**Item 2. r/coolgithubprojects: repo link (link post plus one comment)**

- *Why allowed:* the sidebar copy seen says the place is for sharing "you own project or simply some cool findings".
- *Check first:* the title format. Many posts there end with the language in brackets; copy what the newest posts do.

> **Title:** Moonlight: explorer of approved medicines, trials and repurposing clues for a disease, with a source on every card [Python]
> **Link:** https://github.com/Moonlight-Clues/moonlight
>
> **First comment:** I'm one of the people who build this. Short version of what is inside:
>
> - A small pipeline, one module per step: find the disease, fetch its proteins and medicines from Open Targets, sort the medicines with written rules, rank with plain code, then explain one path in plain words.
> - A FastAPI app and a single HTML page. Few dependencies.
> - Every hand-made correction to the data is in one JSON file and shown on a public /corrections page.
> - Tests use saved JSON answers, so `pytest` runs offline.
> - MIT licence. Most code is written by AI agents and reviewed by a person; the repo's CLAUDE.md shows the rules they work under.
>
> It is a research and learning tool, not medical advice. Issues are welcome, especially "this medicine is wrong for this disease".

*Likely question 1:* "How do the tests work without calling the API?"
> Each module makes its HTTP calls through one small function. Tests swap that function for one that returns a saved response from the fixtures folder. So a test can never reach the network, and a change in the live API cannot quietly break or pass a test.

*Likely question 2:* "Why read only one database?"
> On purpose. Two machine sources and no more: Open Targets for facts and ClinicalTrials.gov for trials. If a medicine is missing there, it is missing here, and the page says so. Fewer sources means every card can show exactly where its fact came from.

**Item 3. r/bioinformatics: discussion question (post, NO LINK)**

- *Why allowed:* it is a real methods question with no link and nothing to sell. The rule seen there removes posts promoting your own software, so this post must not point anywhere.
- *Check first:* read the pinned "before you post" note. If it bans even naming your own project, remove the name and say only "a small open-source explorer we build".
- **This is the plan's no-link item.**

> **Title:** How do you sanity-check "approved for this indication" records from Open Targets?
>
> Disclosure first: we build a small open-source explorer on top of Open Targets called Moonlight. I'm not linking it; I'm here for the methods question.
>
> We compared 4,631 medicine-and-disease pairs that the data marks as approved against the indications in official labels. Where a label could be read (3,934 pairs), it at least partly supported the pair 83.2% of the time and matched fully 25.3% of the time. A program read the labels and no clinician has reviewed its work, so treat those numbers as a first pass. We reported seven pairs that were plainly wrong, and the Open Targets team confirmed them for correction in release 26.12.
>
> The messy cases are where I'd value your experience:
>
> 1. Salt forms and parent molecules: do you merge them before counting approvals, and at which step?
> 2. A label that covers a narrower group than the disease term, or a wider one. Do you count that as a match?
> 3. Medicines withdrawn in one region but not another.
> 4. Disease terms that are really measurements or symptoms.
>
> How do you handle these in your own pipelines? Is there a standard approach I've missed?

*Likely question 1:* "Is the comparison data available?"
> Yes, the report, data and code are public under a DOI. I left the link out because of the rule on promoting your own work. If a moderator says it's fine, I'll add it here.

*Likely question 2:* "How did the label reading work?"
> A program was given the indications part of each label and one fixed question: does this label say the medicine is approved for this disease? I don't want to oversell it: no doctor has checked the answers yet, and "partly supports" is counted as agreement, which is why the full-match figure is so much lower.

### Wednesday 2 December

**Item 4. r/Python: Showcase (post)**

- *Why allowed:* a 2024 moderator update describes a "Showcase" flair for projects.
- *Check first:* the current Showcase rules. The three headings below are the format we believe that flair asks for, but it was **not confirmed**; copy the headings from the rules as they are today. Also check for any rule on AI-written code.
- The second slot on Wednesday is left empty on purpose, for answering questions from Monday and Tuesday.

> **Title:** Showcase: Moonlight, a FastAPI app that turns open drug-research records into one plain-language page per disease
>
> **What my project does**
> We build Moonlight. You type a disease; it asks Open Targets (GraphQL, plain POST requests) for the proteins linked to it and the medicines that act on them, sorts them into Approved, In trials and New clues with rules written down in the repo, and serves one page. Each card links to its source record.
>
> **Target audience**
> People who want to read what public research records say about a disease without learning a scientist's database: carers, students, curious clinicians. It is a learning and research tool, not medical advice, and not meant for clinical use.
>
> **Comparison**
> The Open Targets Platform is the source and is far more complete; it is built for researchers. Moonlight shows a small slice of it in everyday words, adds the official label beside approved medicines, and publishes every hand-made correction. If you need depth, use Open Targets itself.
>
> **For Python people**
> Stack is deliberately small: requests, FastAPI, uvicorn, pytest, SQLite files for stored trial matches. Each module does its HTTP through one function, which tests replace with `unittest.mock.patch` and saved JSON. The code is written by AI coding agents under a rules file in the repo, and a person reviews each change.
>
> Repo (MIT): https://github.com/Moonlight-Clues/moonlight
> Live: https://www.moonlightclues.com

*Likely question 1:* "Why call the AI model over REST and not use its SDK?"
> To keep the dependency list short and the behaviour easy to see. It is one POST with requests, through one function, so tests can replace it like every other call.

*Likely question 2:* "How do you stop the language model inventing facts?"
> It is only handed the records for one path and asked to put them into plain words. Afterwards, plain code checks the text against those records. Ranking and sorting use no AI at all.

### Thursday 3 December (patient and caregiver communities, last)

**Item 5. r/CysticFibrosis: comment in the weekly self-promotion thread**

- *Why allowed:* a weekly thread exists for members' own projects and requests (seen as a thread title and description in search results).
- *Check first:* that this week's thread is up and what it allows. Then open the cystic fibrosis page on the phone and make sure it loads and the In trials tab looks right. If the thread says projects need moderator approval, send the Part D message and wait. **If in doubt, treat this as needing a moderator's yes.**

> Hello. We're a small family team and we build Moonlight, a free, open-source page that gathers what public records say about medicines for one disease. No ads, nothing to buy.
>
> This link opens the cystic fibrosis page on the "In trials" tab: https://www.moonlightclues.com/?disease=MONDO_0009061&tab=trials
>
> Each row is a trial from ClinicalTrials.gov and opens the trial's own page. Not every trial is listed, "finished" only means a trial ended, and nothing on the page is advice to join one or to change a medicine. That is for your CF team.
>
> What would help us most: if you know CF medicines well and something on that page is missing, wrong or confusing, tell us here or with the Report button on the card. Please don't share personal health details with us, and type only the disease name in the search box.

*Likely question 1:* "A medicine I know about isn't there. Why?"
> Thank you, that's exactly what we need to hear. Moonlight reads one open database, so if a medicine is missing or late there, it is missing here too. Tell me the name and I'll check the source record and report it to the database if it's their gap.

*Likely question 2:* "Does the New clues tab mean those medicines might work for CF?"
> No. It only means an approved medicine acts on a protein that research links to the disease, and no trial is recorded. Often the data does not even say which direction the disease needs, and the card says so. They are things to read about, never treatments. Please never start, stop or change a medicine without your doctor.

**Item 6. r/CaregiverSupport: comment in the monthly research-requests thread**

- *Why allowed:* a monthly thread takes requests about research, app testing and surveys; the 2024 edition said such posts elsewhere are deleted.
- *Check first:* that December's thread is posted (it may only appear on the 1st or later) and that it still takes app-testing requests. If it is not up, hold this item.

> I help build Moonlight, a free and open-source website, and I'm asking for five minutes from anyone who looks after someone with a long-term or rare condition.
>
> You type the condition, choose the one you mean, and get a page listing the medicines public records show as approved for it and ones being tested, each with its source. It is for learning, and for writing down questions to take to the doctor. It gives no medical advice and never will.
>
> The request: try it once with the condition you know best, then tell me the first thing that was unclear, or anything that looks wrong. https://www.moonlightclues.com
>
> We don't ask who you are. Please type only the condition, no names or private details.

*Likely question 1:* "What do you do with what I type?"
> The words you type are sent to an AI service only to match them to a disease name, which is why we ask for no names or private details. Visits are counted without cookies, and never with the disease or anything you typed. A report about a card keeps the card and your note, and nothing about you.

*Likely question 2:* "Who pays for this? What's the catch?"
> No catch. It's a family project called The SMAKS Project. The code is public under the MIT licence, and there are no ads and nothing for sale. We have applied to a non-profit host for open-source projects; that is still pending.

### Needs a moderator's yes first

**Item 7. r/rarediseases: discussion post.** Post only after the moderators answer Monday's message with a yes. If the yes comes by Thursday, it replaces Item 6 that day (two a day stays the limit). If not, it waits.

> **Title:** What do you wish a plain-language "what is in trials for my disease" page told you?
>
> [Posted with the moderators' permission.] We build Moonlight, a free open-source page that shows what public records say about medicines for one disease. I'd like to learn from people who have actually gone looking.
>
> When you searched for trials or approved medicines for a rare disease, what was hardest? The wording? Not knowing if a trial was still open, or in your country? Not knowing whether a list was complete?
>
> Ours is not complete, and it says so: it reads one research database and one trial register, and rare diseases are where records are thinnest. So I'd rather hear what's missing than tell you what's there.
>
> This is not medical advice and I won't answer treatment questions. [Link only if the moderators allowed one.]

*Likely question 1:* "My disease has almost nothing on your page."
> That is honest and useful to know. For very rare diseases the records themselves are thin, and the page should say "no record found", never "nothing exists". If you tell me the disease, I'll look at what the sources hold and whether we show it properly.

*Likely question 2:* "Can it tell me which trial I could join?"
> No. It can show trials the register lists as recruiting and take you to the register's own page. Whether a trial suits a person is for their doctor and the trial team.

### Hold until after 3 December

- **r/webdev:** Showoff Saturday only; the next one is 5 December.
- **r/opensource:** not while its October 2026 rules stand.
- **r/healthIT, r/datasets, r/DrugDesign, r/ChronicIllness, r/ALS, r/MuscularDystrophy:** rules not seen. Read them, then ask moderators.
- **r/medicine:** needs flair, account age and comment history first.
- **Every disease community not checked** (Huntington, pulmonary hypertension, myasthenia gravis, sickle cell and the rest). Check each page by hand before sending its families there, Huntington first.
- **A "what's in trials" walk-through post** for any disease: only after Item 5 shows how such a comment is received.
- **The Open Targets 26.12 news:** when the seven corrections are live, that is a true and useful update for builder communities.
- **Any story about a person who used Moonlight.** Hold unless that person agrees in writing and the wording promises nothing.

---

## Sources

All found by web search on 30 November 2026. Reddit itself was not reachable.

- News on r/opensource's October 2026 rules: helpnetsecurity.com (26 Oct 2026), linux-magazine.com, theregister.com.
- Third-party rule summaries for r/SideProject: alldirectories.org, mediafa.st, indiehackers.com.
- Public mirror copies of subreddit pages, shown in search results (not opened directly): r/coolgithubprojects sidebar; r/webdev rules; r/bioinformatics pinned note (Dec 2024); r/Python moderator update (Feb 2024); r/learnprogramming rules announcement (2019); r/indiehackers announcement (Dec 2025); r/medicine wiki; r/ChronicIllness wiki; r/MultipleSclerosis rules; r/ALS posting guidelines (2015, 2022); r/CysticFibrosis weekly thread; r/CaregiverSupport monthly thread (2024); r/rarediseases rules update; r/clinicalresearch wiki (May 2025).
- Wikipedia's article on r/dataisbeautiful. Directory listings on thehiveindex.com. A size figure for r/healthIT on reddgrow.ai.
- Traces of our posts: agihunt.info and kblip.com (aggregators).
