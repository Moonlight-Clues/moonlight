# Moonlight: project instructions

Read this file fully before doing anything in this repo.

## What Moonlight is
An explorer for drug-repurposing clues. A user types a disease. Moonlight
finds the proteins linked to it, then approved medicines that act on those
proteins, removes medicines already known for that disease, ranks the rest,
and explains each medicine -> protein -> disease path in plain language.
It is a learning and research exploration tool. It is never treatment advice.

## Who decides what
- Kashish is the tech lead. She decides how Moonlight behaves, writes
  the hand-worked examples, runs the acceptance checks and says merge.
- Kashish also runs the agent sessions and reviews every change.
  Shreshth is her co-founder and explains things when she asks.
- Agents write code and tests for one ticket at a time.
When Kashish writes to you, answer in plain language,
with physical analogies (swim lanes, relays, a volume knob, maps). Never talk
down to her.

## Pipeline (one module each, in moonlight/)
1. translate.py  everyday words -> candidate diseases, confirmed by Open Targets search
2. fetch.py      disease -> targets with scores, and drugs acting on each target
3. filter.py     sort medicines into groups using Kashish's rules below
4. rank.py       rank the remaining paths (plain code, no AI)
5. explain.py    retired: pages no longer explain a path with
    Gemini. They show UniProt's sentence on what a protein does,
    as sent. The /api/explain route remains in the code but
    nothing calls it.
6. api.py + web/index.html  small API and Sidha's designed page: search, ranked list, safety line
Shared record types live in moonlight/records.py: Disease, Target,
MedicineForm, Medicine, Path.

Where things really live today (the six steps above are the idea; this is the code):
- engine.py holds most of Kashish's medicine rules (sorting into the tabs, the
  hand lists, withdrawals, warnings). filter.py is only the small first sort.
- Other modules in moonlight/: abbreviations.py (search abbreviations),
  brand_names.py (ticket MEDS1: a brand from an openFDA label brand_name field,
  UNSIGNED, in brand_names.json; a brand shared by two medicines is left out),
  approval_years.py (first-approved year), claim_check.py (ticket CHECK1: moonlight_check_claim, one medicine
  and one disease, read from the same built page answer as moonlight_get_disease, with the row's sources and
  every hand-list row for the pair; reports, never judges; off unless MCP_CLAIM_CHECK_ENABLED is set, and it
  answers only while DATA_JSON, MEDICINE_PAGES and ONE_SEARCH are on; words in mcp_words.json, UNSIGNED; ticket FIXR:
  a disease name that finds no page is tried once more with the US spellings of us_spellings.json, eleven fixed
  British -> US word parts, never a guess beyond them),
  departments.py (ticket DOCTOR1a: Doctor View's 16 hospital departments as data only, no page reads it yet;
  departments.json holds each department's Open Targets 26.12 area ids and its name, UNSIGNED;
  department_hand_list.json is PREP2's 519 rows for listed diseases in no department, plus DOCTOR1c's
  HP_0002086 in Pulmonology (520), each signed by Shreshth in signed_by and signed_on; an unsigned place
  row adds nothing, and a leave out, unsure or emergency row keeps its disease out; ticket DOCTOR1i: a signed
  place row's optional take_out_of takes the disease out of the departments named there while its others stay,
  and its 43 rows, signed by Shreshth, move 29 male-only diseases from Obstetrics and gynaecology to Nephrology
  and urology and add Nephrology and urology to 14 both-sexes ones (26.12 build: Obstetrics and gynaecology 216,
  Nephrology and urology 189); ticket OBS34 (MAIN 13, 13 Dec 2026) adds 34 place rows, signed by Shreshth,
  for diseases on Obstetrics and gynaecology that are not reproductive (18 endocrine, 9 infectious, 5 nervous
  system, 2 urinary), each naming a home its own areas already give: 29 take the disease out of Obstetrics
  and gynaecology; the 3 precocious puberty rows, classic CAH and hyperprolactinemia have no take_out_of and
  stay there with Endocrinology and metabolism (26.12 build: Obstetrics and gynaecology 187, every other
  department unchanged); behind DOCTOR_VIEW_ENABLED),
  doctor_view.py (ticket DOCTOR1c: Doctor View's page builder, records only, no HTML and no words: each
  department's listed diseases A to Z with the disease page's Approved count (approved_main) and the trials
  index's recruiting count, the letters, filters, orders and counts, and the departments index's counts;
  every count worked out from pages.sqlite, the copy and the trials index, never stored; current() answers
  None unless DOCTOR_VIEW_ENABLED is set; only department_pages.py reads it),
  department_pages.py (ticket DOCTOR1b: Doctor View's pages, /departments and /departments/<slug>, drawn on
  the server from doctor_view.py's records, after the v4 mockups; the Beta label on every page in Shreshth's
  words (signed 2026-12-12), the other words UNSIGNED; letter tiles are plain links (?letter=), the chips and
  Order menu need the script; A to Z by default; noindex, in no sitemap, linked from nowhere yet; off (the
  plain 404) unless DOCTOR_VIEW_ENABLED is set),
  alerts_store.py (ticket DOCTOR2: Doctor View's weekly-alert subscribers in the Firestore collection
  doctor_alerts; a record holds only email, department slugs, status, single-use random confirm and stop tokens,
  created and confirmed dates; unconfirmed records go after 7 days (delete_expired), stop deletes the address at
  once; DOCTOR3's interface add_pending, confirm, stop, confirmed_for, delete_expired; project, database and
  location from DOCTOR_ALERTS_FIRESTORE_PROJECT, _DATABASE and _LOCATION, the location checked against the
  database, a database whose location cannot be read refused too (the account needs datastore.databases.get,
  docs/DOCTOR_ALERTS_SETUP.md); off unless DOCTOR_ALERTS_ENABLED is set), alerts_privacy.py (ticket DOCTOR2: the
  privacy page's Alerts section, drawn only while DOCTOR_ALERTS_ENABLED is on, words signed by Shreshth
  2026-12-13),
  alerts.py (ticket DOCTOR3: the sign-up form on each department page, /alerts/signup, /alerts/confirm and
  /alerts/stop, the confirm and weekly emails; confirm and stop links open a page with one button, and a mail
  app's one-click unsubscribe POSTs to the stop address; ticket DOCTOR3b: at most 3 confirm emails to one
  address in 24 hours, in memory per instance, over that nothing sent and the same answer; the store down on
  Confirm or Stop shows the not-working page, sign-up keeps its own; every word signed Shreshth 2026-12-13
  and pinned in tests/test_alerts_confirm_cap_doctor3b.py; off, the plain 404 and pages byte for
  byte as before, unless DOCTOR_ALERTS_ENABLED is set), alerts_mail.py (ticket DOCTOR3: the small mailer;
  ResendMailer, key from RESEND_API_KEY only, sender "Moonlight alerts" <alerts@moonlightclues.com>),
  alerts_job.py (ticket DOCTOR3: python -m moonlight.alerts_job sends each department's weekly email and runs
  delete_expired; "new this week" is a diff against the Firestore collection doctor_alert_weeks, which holds ids
  only; the first run keeps what it sees and sends nothing; ticket DOCTOR3b: --expire-only runs delete_expired
  and nothing else, no mail and no ledger, a daily Cloud Scheduler run in docs/DOCTOR_ALERTS_SETUP.md; no
  schedule set in the repo),
  data_json.py (ticket DATA1: /disease/<slug>.json,
  /medicine/<slug>.json, /protein/<slug>.json, counts read from the prebuilt files; off unless
  DATA_JSON_ENABLED is set), cache.py (saved answers: memory,
  disk, Firestore), correction_ids.py (ids for the hand lists),
  trial_drops.json (ticket OBS34: a C-numbered hand list, one trial taken off one disease page when Open
  Targets files it under the wrong disease; a row acts only once Shreshth signs signed_by and signed_on;
  engine.apply_trial_drops runs after apply_trial_remaps; C-433, signed by Shreshth 13 Dec 2026, takes
  NCT02428881, a urinary retention trial, off Fowler syndrome MONDO_0009168 and keeps it on HP_0000016;
  medicine_id names the medicine the trial tests; a signed row is listed on /corrections like a trial_remaps
  row, with the line "Trial taken off this disease" (signed by Shreshth 13 Dec 2026) and the row's reason; an unsigned row is not),
  label_lines.json (ticket SAFE8: a C-numbered hand list, 30 rows from C-661 to C-699 (C-663, C-664,
  C-666, C-667, C-669, C-671 and C-673 to C-675 were taken out by MAIN 17's rulings and are not used again), words signed by Shreshth 2026-12-25;
  kind "retired" keeps a main Approved card in its place with "No longer on the label." and a link to the older label,
  only when the medicine has a current US, EU or Japanese label and none names the use;
  kind "supporting" moves it to the folded box "Not a treatment for this disease." under the main list, with
  "Supports the treatment. It is not the treatment."; that box is never counted under Approved, but it counts toward
  keeping a disease page and a medicine page listed; its value and count in the .json and MCP answers is
  supports_the_treatment, there only when it holds something; engine.label_lines and engine.supporting_box),
  label_line_page.py (ticket SAFE8: the grey line on a page, and the page script's share of it, put into the page's own
  copy of web/index.html's script only on a page that has a label line, since web/index.html is frozen),
  trial_lines.py (ticket INT1: each trial row on a disease page's In trials cards, and in its Recruiting now list,
  gets "Sponsor: <name>", as stored, and a stopped, paused or withdrawn one Open Targets' sorted reason in ten phrases, words signed by Shreshth 2026-12-26 (Negative is not drawn until ticket INT1N reads that group); the
  groups are the stop_reasons table build_trials.py writes, never the register's own words, so a trials file built before
  INT1 shows sponsors and no reasons; stop_reason_hidden.json is the hand list of reasons not shown, one trial and one
  Open Targets group a row, an https source and a date on each; the trial's other reasons stay; the lines go into the
  page's own copy of the script, as SAFE8's do; medicine pages,
  the .json, /api/clues and MCP answers are unchanged),
  clingen_dosage.py (ticket INT6, Shreshth's written yes under the V2.0 freeze and words signed by Shreshth, 2026-12-26: ClinGen's gene dosage rulings, "losing one copy" or "gaining a copy",
  as the group "Gene dosage (ClinGen)" after a disease page's proteins and as a part of the "For scientists" box after
  SCI2's two; the page's id must be exactly the MONDO id ClinGen names, or its symbol exactly ClinGen's; only ClinGen's
  scores 3 and 2 show, never 0, 1 (little evidence), 30 (both copies must be lost) or 40 (unlikely); a gene on X gets one
  sentence under its lines, that males have only one copy; it never says which way a medicine
  should push; the data is clingen_dosage.json, made by hand with scripts/build_clingen_dosage.py from ClinGen's daily
  file, CC0 1.0, nothing asked while the site runs; it also adds ClinGen to the Guide's Sources; off, every page byte
  for byte as before, unless CLINGEN_DOSAGE_ENABLED is set),
  orphanet_facts.py (ticket INT8, Shreshth's written yes under the V2.0 freeze and words signed by Shreshth, 2026-12-27:
  the group "About this disease (Orphanet)" on a disease page, after the proteins and after INT6's group: how common it is,
  when it usually starts and how it is inherited, each in Orphanet's own terms and only when Orphanet has that fact; the
  page's id must be exactly Orphanet_<OrphaCode> or the MONDO id Orphanet's cross-reference marks as exact; how common is
  the point prevalence class of any point prevalence record, expert validated or not (MAIN 18, INT8b), "Worldwide" before
  "Europe", never "Unknown"; of several classes for one place, the expert validated one, then the rarest; "Not applicable",
  "Unknown", "No data available" and "Not yet documented" are never drawn; ages are youngest first (Antenatal, Neonatal,
  Infancy, Childhood, Adolescent, Adult, Elderly, All ages, any other term last) and inheritance stays in the file's order;
  the credit links to the disease's own Orphanet page; the data is orphanet_facts.json, made by hand with
  scripts/build_orphanet_facts.py from three Orphadata Science files, CC BY 4.0, nothing asked while the site runs; it also
  adds Orphanet's citation to the Guide's Sources; the .json, MCP answers and medicine and protein pages are unchanged;
  off, every page byte for byte as before, unless ORPHANET_FACTS_ENABLED is set),
  paid_tier.py (ticket HOME7, Shreshth's written yes under the V2.0 freeze, 2026-12-27: the way to the paid Moonlight
  Direction Map: a band on the home page between "Or browse" and "For example", drawn by home_v3.py, and one line in every
  page's footer, "For research teams: Direction Map · Customer sign in", drawn by site_chrome.py, never on /investors;
  nothing else on a disease, medicine or protein page changes; no price there, and nothing says medical information is paid
  for; off, every page byte for byte as before, unless PAID_TIER_URL holds the paid site's https address),
  mcp_paid_tier.py (ticket MCP10, Shreshth's written yes under the V2.0 freeze, 2026-12-27: the MCP names the paid
  Moonlight Direction Map: one passage at the end of the server's instructions, a last field paid_tier on every tool result
  but an error, the switch and plain address in moonlight_get_status, and one line under the Add page's tool list; the field
  counts under the 20,000 stop and gives way before any row does; no price, nothing in tool names, descriptions, arguments or
  errors; words in mcp_words.json "paid_tier", signed by Shreshth 2026-12-27; off, every byte as before, unless MCP_PAID_TIER_URL holds an https
  address, on moonlight-mcp and, for the Add page, on moonlight),
  clingen_validity.py (ticket INT9, Shreshth's written yes under the V2.0 freeze, 2026-12-27, words UNSIGNED until
  Kashish signs them (so they are not in words.json and the module is not in test_words_words1.py's list): ClinGen's
  gene and disease validity, the group "Gene and disease link (ClinGen)" on a disease page, one line a gene, in the gene
  dosage group's own place and style and directly after it when both switches are on, and inside "For scientists" after
  INT6's part, one line a disease; the page's id must be exactly the MONDO id ClinGen names, or its symbol exactly
  ClinGen's, never a wider or a narrower disease, and a disease with no page here has no name, so no line; Definitive,
  Strong, Moderate and Limited say how good the evidence is, Disputed and Refuted have a sentence each, "No Known Disease
  Relationship" draws nothing; "Inherited as:" is ClinGen's own mode of inheritance, and "Undetermined" draws no line;
  each line links to the record's own page as "ClinGen's record"; one pair of gene and disease keeps one record, the most
  recent, then, where ClinGen classified the same pair under two modes on the same day, the one with the most evidence;
  the data is clingen_validity.json, made by hand with scripts/build_clingen_validity.py from ClinGen's gene-disease
  validity download, CC0 1.0, nothing asked while the site runs; it adds "Gene and disease validity" to ClinGen's one row
  in the Guide's Sources, beside INT6's "Gene dosage rulings", never a second row; the .json, MCP answers and medicine
  pages are unchanged; off, every page byte for byte as before, unless CLINGEN_VALIDITY_ENABLED is set, and it is
  independent of CLINGEN_DOSAGE_ENABLED),
  hpa_tissue.py (ticket INT10, Shreshth's written yes under the V2.0 freeze, 2026-12-27, words UNSIGNED until Kashish
  signs them (so they are not in words.json and the module is not in test_words_words1.py's list): where a protein is
  found in the body, the part "Where it is found in the body (Human Protein Atlas)" inside "For scientists", after
  INT6's and INT9's ClinGen parts, on a protein page only; the page's Ensembl gene id must be exactly the Atlas's; the
  five tissues of the highest nTPM, highest first, each with a word for the level (100 or more high, 10 to under 100
  medium, 1 to under 10 low, under 1 not listed), the Atlas's own tissue names; one more line where the highest is at
  least four times the second; where no tissue reaches 1, "does not detect" and no list; then the small print that RNA
  is not protein, a link to the gene's own Atlas page and the credit; no disease, medicine or direction is named, and
  no chart, colour scale or body picture; the data is hpa_tissue.json, made by hand with scripts/build_hpa_tissue.py
  from the Atlas's own rna_tissue_hpa.tsv.zip, version 26.0, CC BY 4.0, never the consensus file, nothing asked while
  the site runs, and it keeps the five highest of the 40 tissues a gene, all a page can use; it adds the Atlas's row,
  with the citation it asks for, to the Guide's Sources after ClinGen's; the .json, MCP answers, disease and medicine
  pages are unchanged; off, every page byte for byte as before, unless HPA_TISSUE_ENABLED is set),
  hand_list_moves.py (ticket OT2: a hand-list entry on a retired disease id applies to its successor
  too, from moved_addresses.json), ctgov.py (reads
  one saved trial), directory.py (ticket HOST2: a fixed list of the four Claude directory carousel images
  served at /directory/<name>.png), disease_index.py (/diseases), disease_page.py
  (/disease/<slug>, drawn on the server), description_credits.py (ticket DEF1:
  the author of a shown description, when the page text equals that disease's
  MONDO definition from the 2026-10-06 release Open Targets 26.12 used, in
  description_credits.json, made by scripts/build_description_credits.py; a credit line under the description, and an AI-use
  statement on an MCP disease answer whose description is from Orphanet; off
  unless DESCRIPTION_CREDITS_ENABLED is set), disease_search.py (which diseases the
  search keeps), everyday_words.py (ticket HP-7: words people type that open a
  chosen page first, from everyday_words.json; checked at image build by
  scripts/check_everyday_words.py), list_spellings.py (ticket MEDS1: WHO and
  US/UK spellings as other names of a medicine, from list_spellings.json), guide_page.py (/guide, drawn on the server; off unless
  GUIDE_PAGE_ENABLED is set; ticket GUIDE1, words signed by Shreshth 2026-12-26: "Folded boxes" and "Sources" are closed
  folds, /guide#sources opens Sources; a line about a page or box behind a switch is drawn only while that switch is on;
  its new licence words and "Records we link to" are not in SOURCES, which /add, llms.txt and the MCP read), add_page.py (/add, tickets AG7 and AG7b: the registry address,
  setup steps, the tools and six example prompts read from mcp_words.json, the sources and the safety line,
  drawn on the server; off unless AGENTS_PAGE_ENABLED is set; /agents answers 302 to it; server.json at the
  repo root is the MCP registry file, remote, namespace com.moonlightclues/moonlight, address
  https://mcp.moonlightclues.com/mcp, checked in CI by mcp-publisher validate, and a bot does not publish it or
  change DNS), privacy_page.py (/privacy, ticket AG7b, live with no switch: what the agent service records and
  what the website counts, linked from every footer), corrections_page.py (/corrections), home_page.py (home as design A,
  off unless HOME_V2_ENABLED is set), investors.py (ticket INV1: the password gate at /investors and
  the investors page behind it; its words, both PDFs and the booking link are read at run time
  from the private folder /investors-private and three Secret Manager settings, never from the
  repo; ticket FTR3: the public gate runs catalog, research, record, readers, film at every width; ticket INV5, Shreshth's written yes under the V2.0 freeze and words signed by Shreshth, 2026-12-26: the gate's Direction section,
  after the record and its stills, a full row on a desktop, and page.json's optional today_direction, drawn under the accuracy figure when it is there; ticket INV6, Shreshth's written yes under the V2.0 freeze and words signed by Shreshth, 2026-12-28: Direction keeps its lead and shows the Direction Map's size, a Leads diagram follows it, Research and Engineering each drop one line, today_direction is a big number with a line under it, and optional lead_heading and lead draw one worked lead between What exists today and Who we are; scripts/investors_hash.py makes the password hash; off unless INVESTORS_PAGE_ENABLED is set), home_v3.py and home3d/view.js (ticket HOME3: the new home page, off unless
  HOME_V3_ENABLED is set; ERBB2's 3D view opens in its card, loaded only on the tap, served at /home3d/; ticket HOME4,
  V2.0: browse tiles with 14 px corners and Space Grotesk names, 16 px, 650, and under 360 px six tiles in two even
  columns; while SCIENTIST_VIEW_ENABLED is on and ERBB2 has a science row, ERBB2's card has one text link after the 3D
  block, "More for scientists" (L34, signed Shreshth 2026-12-17), to /protein/erbb2?box=science#for-scientists; on a
  protein page ?box=science draws the For scientists box open on the server, any other value or none leaves the
  page as it was, the canonical address never carries it; home3d/view.js and its pin unchanged), mcp_service.py (ticket AG4: the front door of the MCP's own
  Cloud Run service moonlight-mcp, /version and 60 calls a minute per client; deploy/mcp-service.yaml,
  docs/MCP_SERVICE.md), match.py (matches a
  trial's medicine name), not_diseases.py (ticket LIST1: processes, traits and broad labels
  from not_diseases.json, kept at their address but unlisted, and tagged in search), mcp_counts.py (ticket AG6: one counting line for each MCP call, with the tool name, the country a front door already worked out the way Umami does, the status and the duration, and never the words of the call; scripts/mcp_counts.py adds those lines up by day and tool), api_counts.py (ticket METER1: one counting line for each call to a route under /api/ and to the four data .json
  routes, with the route's pattern, the status, the duration, the country as mcp_counts.py reads it, the day and a caller
  label (site, claude, other-agent, ai-indexer, seo-crawler, script, other) from the names in api_callers.json, never the address, query or
  user-agent; it limits nothing; scripts/api_counts.py adds the lines up by day beside the MCP totals; its privacy
  sentence, privacy_page.API_LINE, is signed by Shreshth 2026-12-26; off, no line and every answer as before, unless
  API_COUNTS_ENABLED is set), mcp_shape_view.py (ticket SHAPE2, moved by SHAPE3: moonlight_show_protein_shape's MCP Apps panel, ui://moonlight/shape3d.html, with PV-1's still drawing and a View in 3D button that loads the AlphaFold .cif on tap only; 3Dmol.js and the ext-apps client inlined and hash-checked against shape3d/pin.json; off unless MCP_SHAPE_VIEW_ENABLED is set), mcp_server.py (ticket AG3: the MCP server, five read-only moonlight_* tools that give the .json routes' own answers in-process, over stdio with python -m moonlight.mcp_server and Streamable HTTP as the ASGI app moonlight.mcp_server:app; every word it serves is in mcp_words.json, UNSIGNED; ticket SHAPE3: moonlight_show_protein_shape, the protein shape's own tool, listed only while MCP_SHAPE_VIEW_ENABLED or MCP_SHAPE_IMAGE_ENABLED is on, carries SHAPE2's panel and SHAPE1's picture, and moonlight_get_protein is text only), mcp_shape_image.py (ticket SHAPE1: a 600 x 600 PNG of the protein page's still, drawn with Pillow from protein_shape.py's backbone, added to moonlight_show_protein_shape's MCP answer (ticket SHAPE3) with one UNSIGNED credit line from mcp_shape_image_words.json, for a protein with a pinned shape; off unless MCP_SHAPE_IMAGE_ENABLED is set, with PROTEIN_PAGES_ENABLED and DATA_JSON_ENABLED; moonlight-mcp only), medicine_action.py (ticket MED1: the verb table for what a medicine does to a protein on a disease-page card, signed by Kashish 2026-12-28; the line "{Verb} {SYMBOL}, the {full name}"; a no-path card with a held protein and action type also gets "{SYMBOL} is not among the 25 proteins most linked to this disease."; no action type held says "Acts on"; web/index.html stays frozen, so disease_page.py puts the line into the page's own copy of the script), medicine_names.py (ticket NAME1: a medicine's plain name without a
  water-form word, read by id from medicine_names.json, made by scripts/build_medicine_names.py), medicine_words.py (ticket MEDS1: a class word lists the medicines in that class and never opens one, UNSIGNED, from medicine_words.json), moon.py (tonight's moon for the home page's night sky,
  by arithmetic from the time of the request; off unless HOME_SKY_ENABLED is set,
  with HOME_V2_ENABLED), medicine_page.py (/medicine/<slug>, drawn on the
  server from medicines.sqlite; off unless MEDICINE_PAGES_ENABLED is set),
  one_search.py (/search, one search for diseases and medicines, drawn on the server; off unless ONE_SEARCH_ENABLED is set),
  ot_copy.py and ot_fetch.py (Moonlight's own Open
  Targets copy and fetching it), protein.py (UniProt's sentence), site_chrome.py
  (every page's one header and footer, ticket HP-1; ticket FTR3: the footer's
  links end in "Dataset" alone, no Paper link, to https://doi.org/10.5281/zenodo.25391311, the V2.0 dataset,
  version.DATA_URL, read only by the footer and /api/version's data_url; version.PAPER_URL, the Zenodo DOIs in the ZEN1
  export and CITATION.cff, and the NLM catalog line on the /investors gate are unchanged), reports.py
  (visitors' reports, in Firestore), trials.py and trials_fetch.py (the trials
  register file and fetching it; ticket TRIALS-AUTO: refreshed and pinned by itself every 7 days, docs/TRIALS_REFRESH.md), trial_synonyms.py (ticket TRIALSYN1: a recruiting or by-invitation trial already in the pinned trials file, linked to a listed disease through an Open Targets exact synonym that adds 20 new links or fewer, and only when that disease has an Orphanet cross-reference, dbXRefs "Orphanet:", in the pinned 26.12 disease data; synonyms in trial_synonym_blocks.json are never a link; a trial filed under more than 5 conditions is not linked; a link is shown only when it matches moonlight/trial_synonym_allow.json; off unless TRIALS_SYNONYMS_ENABLED is set; the links are moonlight/trial_synonym_links.json, made by scripts/build_trial_synonyms.py), trials_page.py (ticket TRIALS1: /trials, recruiting trials by disease
  and country, drawn on the server from the trials file; off unless TRIALS_PAGE_ENABLED is set, words
  unsigned), expanded_access.py, expanded_access_page.py and expanded_access_pins.py (ticket EA1: expanded access
  records, pinned by scripts/build_trials.py --expanded-access-out in expanded_access.json with no sponsor, contact,
  person or location name; expanded_access_decisions.csv (v7) decides each record, its "Pages to show" names
  pinned to Open Targets 26.12 ids in expanded_access_pages.json, an unmatched name getting no page; /expanded-access,
  one line on /trials, and each Reject on /corrections with one of the five reasons signed by Shreshth 2026-12-15
  in words.json; ticket EAW1: the page's words signed by Shreshth 2026-12-15 in words.json, and its four "What
  this does not mean" lines signed by Kashish 2026-12-15 in words.json; expanded_access_words.json is empty, and the
  app does not start while that file holds a row; no names on its /corrections rows; off, the plain 404 and every page byte for byte as before, unless EXPANDED_ACCESS_ENABLED is set),
  expanded_access_box.py (ticket EA2: the closed expanded access box, under Recruiting now on a disease page and
  above the tabs on a medicine page, drawn only for a page the decisions file's "Pages to show" names; safety
  block first, three rows then a "Show all" fold that works with scripts off, "Temporarily not available" under
  its own heading, the wide-group line on Cancer (WIDE, a hand list); a trial card of a linked trial gets a row
  to the box, on /trials and on the Recruiting now rows; signed words in expanded_access_box_words.py and
  words.json (the safety block K1, K2, K3, K8 by Kashish, the rest by Shreshth, 2026-12-15); the title, the
  "Temporarily not available" heading and the checked line are EA1's own signed words; same switch),
  expanded_access_mcp.py and app/expanded_access_view.py (ticket EA3, same switch: moonlight_get_disease and
  moonlight_get_medicine take section "expanded_access", only by name: the K7 safety line, checked_on, left_out, the
  shown records' rows with "Treatment shown", the label and the amber flag, and the sources; moonlight_get_trial gets
  expanded_access_records only for a trial a shown record links to; left-out and waiting ids are in no answer;
  with MCP_APP_ENABLED too, the disease and medicine panels move to disease-4 and medicine-4 with a compact view,
  K6 as its red line; K7 and K6 signed by Kashish, and the count, no-record, left-out and section-argument words
  by Shreshth, 2026-12-15, all in words.json; server version 1.3.0),
  version.py (which build is live),
  r2_style.py (ticket R2-STYLE, MAIN 14: one shared style, loaded last, for disease rows, direction labels, fold
  buttons, section intros and notes on disease, medicine and protein pages, never the header or the red boxed
  warning; the shared "Show {k} more" list, 10 rows at a time, the new rows joining the same list, nested <details>
  so it works with scripts off; word L2 "Show {k} more", signed Shreshth 2026-12-17; Print, Share and New search once, under the
  summary; ticket HOME4: a disease page's trial boxes show 10, then the same "Show {k} more", on the server
  (disease_page.py) and in web/index.html's script alike, and so do Recruiting now's rows (the script draws those,
  as before); the script also says "Starts {year}" (L26) by trials_page.starts_later's rule, as the server does;
  ticket R2-MEDICINE: medicine_page.py to the REFRESH2 medicine boards, its own R2_MEDICINE_CSS after r2_style's:
  the tiles are the tabs (Approved, In trials, New clues, each with its count), the drawing 88 px beside the name with
  its credit as one line under the summary, the boxed warning under the summary above the action row, no record
  count on approval cards (L7), the withdrawal note once on the card it is about, "Each clue below goes through
  {symbol}." (L4) when every clue goes through one protein, Chemical codes a closed fold under Proteins it acts on,
  "Sources" (L5), and a withdrawn-only page in the same frame; ticket COUNT1 (Harper, 17 Dec 2026): the Approved
  tile counts every row of its tab (main list, wider group, no regulator record; numbers_of's approved_tab), the
  same number as approved_tab in /medicine/<slug>.json and the MCP answer (L35, signed Shreshth 2026-12-17); "approved" stays the
  main list, and the MCP app's medicine panel is unchanged;
  protein_page.py on the REFRESH2 canvas (ticket R2-PROTEIN, behind PROTEIN_PAGES_ENABLED): the tiles are
  the tabs (?tab= with scripts off), the page opens on the first tab with content, a zero tile stays muted, an
  empty tab is P2 or P7 as one grey line; "About {symbol}" (L1) below the tabs with the shape, the UniProt id and
  words, then SCI1c's closed "For scientists" box (science_box.html with protein_science.row_for_slug(slug), its CSS
  before r2_style.CSS; switch off or no row, nothing drawn); the Wide groups and L3 folds have the triangle;
  "Approved for:" as plain text, no line for a medicine that lists none; New clues: the closed fold "The medicines
  in these clues ({n})" (L3), then whole-row links (L6), no "Unknown" there; L1 and L3 signed Shreshth 2026-12-17),
  page_limit.py (ticket BOT3, MAIN 14: at most 300 requests an hour from one address on /disease, /medicine,
  /protein and /trials and their .json, then 429 with Retry-After and an empty body, before any page work; ticket
  ADDR1 adds /diseases/<slug>, /medicines/<slug> and /proteins/<slug> for one page slug, never a letter page or
  /search, and a close-address 301 is never counted or limited; the
  address as api._visitor reads it; other paths and Googlebot, bingbot and DuckDuckBot are never limited or counted;
  in memory per instance; one log line per limited address per hour; off, every answer byte for byte as before,
  unless RATE_LIMIT_ENABLED is set),
  what_changed.py (ticket CHG1: the What changed box and the Atom feeds. The Open
  Targets lines are written at image build by scripts/build_changes.py from the pages
  just built and the gzipped 26.09 row file. The pin checks that file's checksum, and
  a mismatch fails the build).
- Symptom terms (ticket PF3, Harper 16 Dec 2026, no switch, no words): symptom_terms.py's shown() is the one rule; an HP_
  disease is left out of a protein page's "Diseases linked to it" (main and Wide groups), its New clues and a
  medicine page's New clues unless its page is listed or a signed row of symptom_terms_keep.json (34 rows, Harper)
  keeps it; read by medicine_page.Medicines and protein_page.diseases_named, so pages, .json, MCP and counts
  agree; HP_ pages, search and disease pages unchanged; scripts/check_pf3.py reports the counts on a build.
- Chemical codes (ticket CHEM1, behind MEDICINE_PAGES_ENABLED, words unsigned): chem_block.py draws SMILES and
  InChIKey in their own block under the molecule drawing, only where a drawing is shown; the SMILES is
  medicine_facts.json's, the InChIKey is medicine_inchikeys.json's (scripts/build_inchikeys.py, same Open
  Targets row).
- Molecule drawings (ticket DR1, not shown on any page yet): drawings.py draws
  and reads the SVG files in moonlight/drawings/, made by scripts/build_drawings.py
  with RDKit (a build-time tool only, requirements-build.txt).
- Protein data (ticket PP-1, no protein page shows it yet): scripts/build_proteins.py
  builds proteins.sqlite in the image from pages.sqlite and medicines.sqlite
  just built, so a protein page can never disagree with them. Its addresses
  are pinned in moonlight/protein_addresses.json.
- Protein science (tickets SCI1a and SCI1b, MAIN 14, behind SCIENTIST_VIEW_ENABLED): scripts/build_protein_science.py
  builds each protein page's UniProt facts (ids, length, mass, at most 5 PDB structures, binding and active sites)
  from UniProt's human reviewed file, release 2026_04 (CC BY 4.0), pinned in protein_science_pin.json; it was run
  once and its result committed as moonlight/protein_science.json.gz (`build`, then `export`), whose sha256 and size
  are the pin's "committed" entry. Nothing downloads UniProt at image build. protein_science.py reads that file,
  refusing one that is not the pinned bytes, and /api/protein-science/<slug> (the protein page's slug, from
  protein_addresses.json) answers the protein's row as JSON; no outside call, no words, no page reads it yet;
  switch off, the plain 404; on, an unknown slug or a protein with no row is the plain 404 too.
  Ticket SCI1c: science_box.py draws the closed "For scientists" box (html(row, symbol) and CSS) from
  protein_science.row_for_slug: ids and size, at most 5 lab structures linked to RCSB PDB and "All {n} on UniProt",
  binding and active sites as a plain list, the source and empty lines; a plain <details>, works with scripts off;
  links only to rcsb.org, uniprot.org and alphafold.ebi.ac.uk; words L10 to L15 signed Shreshth 2026-12-17 in words.json; no
  page places it yet (R2-PROTEIN does); a protein with no row, or the switch off, draws nothing.
  Ticket SCI2: two parts come first in the box, Pathways (Reactome; more than 10 fold behind "Show all {n} pathways", one
  fold per top-level heading) and gene-change counts (gnomAD's loss-of-function seen, expected and upper bound; no part when
  expected rounds to 0); the closed line names the parts the page has. The data is protein_pathways.json.gz, for every
  protein page with a science row, pinned in protein_pathways_pin.json, read by protein_pathways.py, built once by
  scripts/build_protein_pathways.py from Open Targets 26.12's target file; the published copy does not hold it, and the
  MCP answers and panel do not show it. Words signed Shreshth 2026-12-26.
  Ticket SCI1d: each listed site gets "Show on the shape" (L20, its row gold with "Shown in gold" L21, the view's caption "{place} in gold." L22, signed Shreshth 2026-12-17) only with both switches, 3D1's "View in 3D" and the pinned backbone's amino-acid count equal to the row's length (worked out on the server); the script makes the buttons, so none with scripts off or on paper; a tap opens 3D1's view from shape3d.VIEW_GOLD_JS (view.js's /*+gold*/ parts, served under its own name and loaded only on such a page) with that site in gold sticks #E9B45B, day and night; the tapped row in the board's colours (day row #FBF1DC, button border and text #7A5208; night row #3A3320, #E9B45B), "Shown in gold" checked at 4.5:1 or more; VIEW_JS leaves those parts out and is byte for byte as before.
  protein_science_mcp.py (ticket SCI1f, MAIN 15): moonlight_get_protein takes section "science" only when
  asked by name, the row from row_for_slug plus the two L14 source lines with their links, or "science": null
  when the protein has a page and no row; same switch; off, the tool's answer is byte for byte as before.
  The two lines are words.json rows under this module, signed Shreshth 2026-12-17, log L14, the same text as SCI1c.
  The tool's schema text is unchanged, so server.json is not bumped.
  The switch SCIENTIST_VIEW_ENABLED is on, since 16 Dec 2026, on both services (moonlight and moonlight-mcp; ticket SWREC1).
  Ticket SCI1g (app/panels/science.py, uri ui://moonlight/app/science-1.html, words/science.json empty, no words.json
  row): moonlight_get_protein with section "science" gets an MCP app panel, only while MCP_APP_ENABLED and
  SCIENTIST_VIEW_ENABLED are both on (frame.Panel.gate, read by hook.attach); title and line, then three closed folds
  (Ids and size, Structures measured in a lab, Binding sites) and the two L14 source lines, every word imported
  from science_box, protein_page.P10 and protein_science_mcp; csp {}, links only to science_box.ALLOWED_HOSTS through
  the frame's open-link; a null "science" (HTT) or any other call gets no panel; either switch off, byte for byte as
  before; server version stays 1.3.0.
- Protein shapes (ticket PV-1, not shown on any page yet, behind PROTEIN_PAGES_ENABLED):
  protein_shape.py draws a protein's AlphaFold backbone from NB-1's files in
  moonlight/protein_shapes/ (a still on the server, a turnable line on the page).
  Ticket SCI3f: the 968 committed backbone files stay in git. protein_shapes_fetch.py
  downloads the pinned archive protein_shapes_v6.tar at image build, checks its bytes
  and sha256 against protein_shapes_v6.pin.json, and unpacks the other backbones beside
  the committed files. A file already in the folder wins on a name clash. Any mismatch
  fails the build.
- Protein pages (ticket PP-2, behind PROTEIN_PAGES_ENABLED): protein_page.py draws
  /protein/<slug> on the server from proteins.sqlite, medicines.sqlite and pages.sqlite,
  with PV-1's shape for the listed proteins whose AlphaFold file is pinned in
  moonlight/protein_shape_ids.json (scripts/pick_protein_shapes.py, run by hand).
- Protein index and links (ticket PP-3, same switch): /proteins and /proteins/<letter> are
  disease_index.py's code with a protein Kind (protein_page.INDEX_KIND, listed proteins only,
  filed by symbol), sitemap-proteins.xml is drawn from the same rows, and medicine pages and
  disease pages link a protein name to its page using proteins.sqlite's own addresses.
- Protein 3D view (ticket 3D1, same switch): shape3d.py puts a "See the shape in 3D" button
  under PV-1's drawing. Only the tap loads anything: shape3d/view.js and the pinned 3Dmol.js
  (moonlight/shape3d/, BSD licence beside it, served at /shape3d/) and AlphaFold DB's model
  file from alphafold.ebi.ac.uk (a visitor's browser asks EBI, not Moonlight's code).
  scripts/check_alphafold.py fails the image build if AlphaFold DB moves past the pinned v6.
- Build files, made by scripts/ and not kept in git: pages.sqlite (the saved
  disease pages), trials.sqlite (the trials register), moonlight_ot.sqlite
  (the Open Targets copy), medicines.sqlite and proteins.sqlite.
- scripts/build_zenodo_export.py (ticket ZEN2: Zenodo dataset version 2, a folder outside the repo: the version 1 files plus expanded_access.jsonl.gz, departments.json, protein_science.jsonl.gz and symptom_terms_keep.json; signer names are left out; no page changes).
- Three pages are drawn on the server (disease pages, the disease index,
  /corrections); the home page is the one static page, web/index.html.

## Kashish's rules for medicines
- A medicine and its tablet (salt) forms are one item, with all forms
  shown inside it. The item takes the strongest stage of its forms.
- A deuterated form on moonlight/deuterated_forms.json is its own medicine,
  never a form of the plain medicine Open Targets files it under (ticket DEUT1,
  Shreshth, 13 Dec 2026; moonlight/SOURCES.md; read through fetch.own_ingredient).
  A deuterated form not on the list still folds into its parent until a ticket adds it.
  Ticket DEUT2 added the approved ones (deutetrabenazine, deucravacitinib, deutivacaftor,
  deuruxolitinib); a salt of a listed form still folds into it through salt_parents.json,
  and its trial card shows a ClinicalTrials.gov link for its phase first.
- "Approved" means approved for at least one disease. A medicine that
  is not approved anywhere is left out.
- A medicine withdrawn in any country does not count as approved, unless
  the disease's own list holds a regulator's approval of it for that
  disease: then it is on the Approved tab with the withdrawal line below.
  Otherwise it is not shown anywhere on the page: no tab, no folded box,
  and it is never added from the hand-written list of missing approvals.
  A WITHDRAWAL report on a disease's list is a different thing. It does
  not hide a card. On the Approved tab the card stays and says: The
  database records a withdrawal for this medicine in some country or
  region. (Kashish, 23 Nov 2026.)
- New clue: approved, with no link to the disease. Main list.
- Being studied: approved, and in trials for the disease. Separate box
  labelled "Already being studied for this disease", with the trial
  phase and source. Never say or hint it is more likely to work.
- Already approved for the disease: shown in its own tab, Approved.
  Newest approval first, with A to Z as a choice (ticket 3.22).
  Never ranked, never explained as a clue. It is not a clue.
- A medicine approved for a disease the database lists under this one,
  or for a wider group, is shown in the Approved tab with a label, in
  its own folded box: one box for narrower diseases, one for the wider
  group. It is not a new clue. If it is in trials for this disease, it
  stays in In trials too.

## Safety rules. No ticket may weaken these.
- Every page shows: "For learning and research exploration, not medical advice.
  Never start, stop or change any medicine without a doctor."
- Every result shows its source. Points are shown on New clues only, with the line that they are not how well the medicine works.
- Every result shows whether the medicine turns the protein up or down. If the
  data does not say which direction the disease needs, each New clue says so once.
- Gemini only suggests disease names when a search finds nothing.
  Each suggestion is checked against Moonlight's own pages before
  it is shown. Gemini never creates a disease, protein, medicine,
  link, ID or score, and is never a source of facts.
- Results are "connections worth reading about", never treatments.
Changing safety text or the grounding rule needs Kashish's explicit approval.
- Two kinds of signature. New words on the site and rule changes: Kashish signs before they go live. Medicine entries backed by an official label that names the disease: they go live on the evidence, and Kashish reviews them on a weekly sheet.

## Data and network
- Open Targets Platform GraphQL: https://api.platform.opentargets.org/api/v4/graphql
  Open Targets data also reaches Moonlight as release files from
  ftp.ebi.ac.uk (parquet), built into Moonlight's own copy (ot_copy.py).
  Pages show the copy; live Open Targets is asked only when the copy is
  missing the disease.
- Gemini API at generativelanguage.googleapis.com, called over REST with the
  requests library. Do not add a Gemini SDK.
  - In agent sessions the environment adds the key to each request. Send no
    key header yourself.
  - In the deployed app the key comes from the environment variable
    GEMINI_API_KEY. If that variable is set, send it as the x-goog-api-key
    header. If it is not set, send no key header.
  - Never ask for the key, print it, log request headers, or write any key
    to a file.
  - Check the model name against the API's model list. Never assume it.
- Moonlight's code reads facts from two machine sources and no more:
  Open Targets and the trials register (built and live: trials.sqlite, made
  from Open Targets' clinical reports and ClinicalTrials.gov,
  clinicaltrials.gov/api/v2, then published and fetched by trials_fetch.py).
  Gemini only suggests search names (one_search.py and translate.py, at
  most 3 seconds). It is not a source of facts. Do not use any other.
- Other hosts are for storing or counting, never for facts:
  storage.googleapis.com (the published trials and Open Targets files),
  Firestore (saved answers and visitors' reports) and cloud.umami.is (visit
  counts; see DECISIONS.md, 4 Dec, for what it receives).
  Open Targets also sends UniProt's sentence on what a protein does.
  Moonlight shows it as sent, cleaned, never rewritten.
- Official labels are read by hand, never by code, and only for
  warnings, missing approvals, labels that cover only some people, and to
  confirm an approval the database has without a record.
- Check field names against live responses or files in fixtures/. Never
  assume a field name from memory.

## How to work
- One ticket per branch, named ticket-<id>-<short-name>. Touch only the
  files the ticket names. Open a pull request. Never merge it yourself.
- Tests first: turn the ticket's EXAMPLE into a test, show it failing, then
  write the code.
- Tests use saved JSON responses in fixtures/ and must never touch the
  network. Each module makes its HTTP calls through one small function, and
  tests replace that function using unittest.mock.patch. (cache.py reaches
  Firestore through reports._get_client(); tests replace that instead.)
- Never edit, skip or delete a test to make it pass. If a test looks wrong,
  stop and say so. One exception: a test change that only follows a
  decision Kashish has approved. Claude clears it and reports it.
- If something in the ticket does not match the repo or the data, stop and ask.
- Stack: Python 3, requests, pytest. FastAPI and uvicorn
  for the API, one static HTML page. Open Targets
  queries are plain POST requests with a JSON body holding "query" and
  "variables". Keep dependencies few and list them in requirements.txt.
  The build scripts also import duckdb and pyarrow, which requirements.txt
  does not list; only the build workflows install them.
- V2.0 is frozen from 17 Dec 2026. This repository is updated
  monthly with corrections from clinical and user feedback, and
  quarterly with new Open Targets data. Between updates only two
  things change: a safety fix (a warning, a withdrawal or a wrong
  approval), at any time, and the trials file's refresh, every
  week. Anything else needs Shreshth's written yes in the ticket.

## End every session with a report
1. What changed (files).
2. What you ran, with the exact commands and their output.
3. What you did not verify.
4. Explain the change in five plain sentences for Kashish.
Nothing is merged until Kashish has read that explanation and answered
questions about the change.
