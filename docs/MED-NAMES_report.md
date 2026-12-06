# MED-NAMES: do the names people say open the right page?

Report only. No code was changed. The live site was https://moonlightclues.com, checked on 6 December 2026.

## The short version

I asked the live search for 200 medicine names people actually say. **147** came out right, **3** came out wrong, and **50** came out as nothing.

Right does not always mean the search walked you through the door. Of the 147 right answers, **88** did walk to the medicine page (the search answered 303, then that page answered 200). The other **59** stayed in the lobby: a results page whose match is the right medicine, or, for a group word, a results page that does show that kind of medicine.

| Verdict | How many | What it means here |
|---|---:|---|
| right | 147 | The medicine's own page, or a results page that shows it. For a group word, a fair medicine or disease page for that word. |
| wrong | 3 | A results page that shows a different kind of page, and not the medicine. |
| nothing | 50 | The page says no page has this name. No 404 and no connection error in this pass. |

Of the right ones: 88 opened the page, 59 stayed on the results list.

| Where the name came from | right | wrong | nothing |
|---|---:|---:|---:|
| WHO EML 24th, the list's own title (140) | 127 | 0 | 13 |
| WHO EML 24th, the other name printed beside the title (3) | 2 | 0 | 1 |
| US spelling of a list name (10) | 10 | 0 | 0 |
| Everyday word, added (22) | 7 | 3 | 12 |
| Brand name, added (25) | 1 | 0 | 24 |

## Where the 200 names came from

The base is the **WHO Model List of Essential Medicines, 24th list (2025)**.

- Citation: *The selection and use of essential medicines, 2025: WHO Model List of Essential Medicines, 24th list.* Geneva: World Health Organization; 2025. https://doi.org/10.2471/B09474
- The list's own page: https://www.who.int/groups/expert-committee-on-selection-and-use-of-essential-medicines/essential-medicines-lists
- The names were read on 6 December 2026 from the WHO Electronic Essential Medicines List, the online database of that list: https://list.essentialmeds.org/

That day the eEML page said it had found 1,430 recommendations for 667 medicines. The page markup held 650 medicine titles. I did not take a random 140 of those. I took 140 titles people say out loud: pain, infection, heart, diabetes, lungs, mood, contraception, and a few widely used global medicines (ivermectin, the artemether combination, the tuberculosis drugs). Most cancer medicines and most vaccines were left out on purpose.

On top of those titles I added 60 names and marked each one:

- **3 other names the 24th list prints beside the title:** acetaminophen (beside paracetamol), adrenaline (beside epinephrine), sodium valproate (beside valproic acid).
- **10 US spellings** of a list name: albuterol, acyclovir, cephalexin, cyclosporine, chlorthalidone, cholecalciferol, indomethacin, valacyclovir, beclomethasone, rifampin.
- **22 everyday words,** including the ones in the brief (insulin, aspirin, the pill, statins, antibiotics) and close kin (birth control, blood thinner, water pill, painkiller, inhaler, antidepressant, blood pressure medicine, antacid, steroid, penicillin, cortisone, vitamin D, vitamin C, iron tablets, nitroglycerin). Lisinopril is only inside combinations on the 24th list, and sildenafil is not a 24th-list title; both are included as words people say, and marked that way.
- **25 brand names:** Tylenol, Advil, Panadol, Lipitor, Glucophage, Ventolin, Prozac, Zoloft, Viagra, Lasix, Augmentin, Zocor, Norvasc, Prilosec, Crestor, Ozempic, Humira, Synthroid, Eliquis, Plavix, Zithromax, Cipro, Bactrim, Tamiflu, EpiPen.

## How each name was tried

For each name I requested `https://moonlightclues.com/search?q=` plus the name, with the name URL-encoded (`the pill` became `the%20pill`, and a plus sign became `%2B`). Redirects were followed by hand. Before every request, including the second hop of a redirect, the script waited 0.55 seconds. That is under two requests a second. This pass made 288 HTTP requests in 272 seconds. The User-Agent was `Moonlight-MED-NAMES-report/1.0`. No key, cookie, or other secret was sent or stored.

Every search ended on a page that answered 200. 88 searches first answered 303 ("see this other page") and then the page answered 200. 112 searches answered 200 themselves and stayed on `/search`. The status column writes `303→200` or `200`.

The "Did you mean" line is filled in by a script after the page is drawn. I did not call that address. A verdict of nothing means the page the server returned already says that no page has the name.

## How I scored right, wrong and nothing

The three words are the ones the brief asked for. A results page is not empty, so it is not nothing. I called it right or wrong by what it showed.

- **right** — the browser landed on that medicine's own page (`/medicine/...`, including the same medicine under its other spelling, or the salt the page uses, such as heparin sodium landing on `/medicine/heparin`). Or the search stayed on the results page and the exact match was that medicine. For a group word, right means the results include a fair page for the group (insulin's own medicines, penicillin G and V, the cortisone page).
- **wrong** — the results are a different kind of page, and the medicine is not among them.
- **nothing** — the server says no page has this name. (None of the 200 came back as a 404 or a network error.)

So "right" is split on purpose in the counts above. Fifty-nine right answers did not open the medicine page. Fifty-six of them stopped on a list whose exact match is the medicine, because some other page also contains the word (often a disease such as "Response to metformin"). The other three, insulin, penicillin and Cipro, have no exact match. The medicine is on the list, under other rows.

## What failed, in one place

**13 list titles came back as nothing:** acetylsalicylic acid; amoxicillin + clavulanic acid; cefalexin; sulfamethoxazole + trimethoprim; artemether + lumefantrine; glyceryl trinitrate; hyoscine butylbromide; oral rehydration salts; beclometasone; budesonide + formoterol; ferrous salt; ethinylestradiol + levonorgestrel; levodopa + carbidopa.

Five of those miss a door that opened under the other spelling in this same pass: acetylsalicylic acid (aspirin opens `/medicine/aspirin`); cefalexin (cephalexin opens `/medicine/cephalexin`); beclometasone (beclomethasone finds `/medicine/beclomethasone`); glyceryl trinitrate (nitroglycerin opens `/medicine/nitroglycerin`); and, from the other-name rows, sodium valproate (valproic acid opens `/medicine/valproic-acid`).

Six list titles are two medicines written with a plus sign, and the whole line is not a page name: amoxicillin + clavulanic acid; sulfamethoxazole + trimethoprim; artemether + lumefantrine; budesonide + formoterol; ethinylestradiol + levonorgestrel; levodopa + carbidopa. Hyoscine butylbromide, oral rehydration salts and ferrous salt came back empty too.

**Everyday words that found nothing:** the pill; statins; antibiotics; birth control; blood thinner; water pill; painkiller; inhaler; blood pressure medicine; antacid; vitamin C; iron tablets.

**Everyday words that found the wrong kind of page:** antidepressant; steroid; vitamin D. Antidepressant shows side-effect diseases only. Steroid shows steroid-resistant nephrotic syndrome and steroid metabolism, not prednisolone or dexamethasone. Vitamin D shows vitamin deficiency (the letters "vitamin d" start the words "vitamin deficiency"), vitamin D deficiency, and a metabolic process. It does not show cholecalciferol, which opened when that name was searched on its own.

**Brands:** 24 of 25 found nothing (Tylenol; Advil; Panadol; Lipitor; Glucophage; Ventolin; Prozac; Zoloft; Viagra; Lasix; Augmentin; Zocor; Norvasc; Prilosec; Crestor; Ozempic; Humira; Synthroid; Eliquis; Plavix; Zithromax; Bactrim; Tamiflu; EpiPen). The one that did not fail is Cipro. It stays on a results page that does list ciprofloxacin, after an unrelated disease (Tachycardia, Reciprocating, because "reciprocating" contains the letters cipro) and a different medicine (Ciprofibrate).

**What already works.** All 10 US spellings in this set found the medicine. Acetaminophen walks straight to `/medicine/acetaminophen`. Adrenaline walks straight to `/medicine/epinephrine`. Paracetamol, salbutamol, aciclovir, rifampicin, chlortalidone, colecalciferol and ciclosporin find the US-named page as an exact match (some of them then walk in, some stay on the list because another page contains the word). Lisinopril and sildenafil, which are not standalone titles on the 24th list, each open their own page.

## The most useful fixes

No change was made. These are the fixes I would do first.

1. **Give the group words a door.** the pill, statins, antibiotics, birth control, blood thinner, water pill, painkiller, inhaler, blood pressure medicine, antacid, vitamin C and iron tablets all get "no page has this name." Antidepressant, steroid and vitamin D get a misleading disease list. One signed everyday-words row each, pointing at one real page (a contraceptive, atorvastatin or the high-cholesterol page, amoxicillin, depression, prednisolone, cholecalciferol, and so on), would catch the words people type. New words on the site need Kashish's signature before they go live.
2. **Put brand names on the medicine as other names.** Tylenol, Advil, Lipitor, Ozempic, Ventolin, Prozac and the other 18 empty brands are nicknames with no sign on the door. Cipro only "works" by accident of spelling, and it also offers Ciprofibrate. A real synonym is safer than a letter match.
3. **Teach the search the list's own spelling when the page uses the other one.** acetylsalicylic acid, cefalexin, beclometasone, glyceryl trinitrate and sodium valproate are empty, and the other spelling of each one found the page in this same pass. Those five strings are how the WHO list, and a lot of people outside the US, say the medicine.
4. **Let a two-part WHO line find the one product.** The plus-sign lines (co-amoxiclav, co-trimoxazole, the artemether combination, the budesonide inhaler, the pill's ethinylestradiol + levonorgestrel, levodopa + carbidopa) came back empty. In this repo's address file, not re-checked as extra live requests, related pages are filed under different strings: `amoxicillin-clavulanic-acid`, `co-trimoxazole`, `lumefantrine-co-artemether`, `butylscopolamine`. The live search never saw those strings in this pass. Ferrous salt and oral rehydration salts need a plain name too.
5. **When the only exact match is the medicine, walk to that door.** Metformin, aspirin, ibuprofen, amoxicillin and dozens of others already have the right medicine as the exact match, then stay on the list because a disease contains the word. That is 56 of the right answers. The other hits can stay one click away. This is a behaviour change, so it needs a yes before anyone builds it.

A smaller cousin of fix 5: a short string of 4 or 5 letters is allowed to match the inside of another name, which is why Cipro hits "reciprocating" and vitamin D hits "vitamin deficiency". Names under 4 letters already match whole names only.

## What I did not verify

- The "Did you mean" suggestions. They load after the page, through a script, and I did not request them.
- Whether the other slugs in the address file (`amoxicillin-clavulanic-acid` and the rest) open on the live site. I did not send those extra requests.
- Any page other than the search result and, when the search redirected, the one page it opened.
- Phones, layout, or the night and day themes. This pass was HTTP only.

## Five sentences for Kashish

I tried 200 medicine names that people really say, on the live Moonlight search, and I did not change any code. Think of search as a receptionist in a lobby of doors: for 88 names she walked me straight to the right door, and for 56 more the right door was the exact match at the top of the list she handed me, but she stayed in the lobby because another door also had the word on it. Nicknames such as Tylenol and Lipitor, and group words such as "the pill", "statins" and "antibiotics", have no door with that sign, so she said nobody has that name. A few official spellings miss a door that opens if you use the other spelling, like acetylsalicylic acid missing while aspirin finds the door. The useful fixes are to hang the nicknames and the group words on the right door, to teach her the list's own spelling, and, when only one door is an exact match, to walk the person to that door.

## The 200 rows

The rows are in source order: the 140 list titles, the 3 other names, the 10 US spellings, the 22 everyday words, then the 25 brands. The final URL is where the browser ended after redirects. The status is the search's own code, then the page's code when they differ.

| Name | Source | Final URL | Status | Verdict | Note |
|---|---|---|---|---|---|
| paracetamol | WHO EML 24th | https://moonlightclues.com/search?q=paracetamol | 200 | right | Stays on the results page. Exact match is Acetaminophen (/medicine/acetaminophen). |
| ibuprofen | WHO EML 24th | https://moonlightclues.com/search?q=ibuprofen | 200 | right | Stays on the results page. Exact match is Ibuprofen (/medicine/ibuprofen). |
| acetylsalicylic acid | WHO EML 24th | https://moonlightclues.com/search?q=acetylsalicylic%20acid | 200 | nothing | The page says no page has this name. The everyday word aspirin, searched separately, stays on a results page whose exact match is /medicine/aspirin. |
| naproxen | WHO EML 24th | https://moonlightclues.com/medicine/naproxen | 303→200 | right | Opens /medicine/naproxen (Naproxen). |
| morphine | WHO EML 24th | https://moonlightclues.com/search?q=morphine | 200 | right | Stays on the results page. Exact match is Morphine (/medicine/morphine). |
| codeine | WHO EML 24th | https://moonlightclues.com/search?q=codeine | 200 | right | Stays on the results page. Exact match is Codeine (/medicine/codeine). |
| oxycodone | WHO EML 24th | https://moonlightclues.com/medicine/oxycodone | 303→200 | right | Opens /medicine/oxycodone (Oxycodone). |
| fentanyl | WHO EML 24th | https://moonlightclues.com/medicine/fentanyl | 303→200 | right | Opens /medicine/fentanyl (Fentanyl). |
| sumatriptan | WHO EML 24th | https://moonlightclues.com/medicine/sumatriptan | 303→200 | right | Opens /medicine/sumatriptan (Sumatriptan). |
| ondansetron | WHO EML 24th | https://moonlightclues.com/search?q=ondansetron | 200 | right | Stays on the results page. Exact match is Ondansetron (/medicine/ondansetron). |
| diazepam | WHO EML 24th | https://moonlightclues.com/search?q=diazepam | 200 | right | Stays on the results page. Exact match is Diazepam (/medicine/diazepam). |
| lorazepam | WHO EML 24th | https://moonlightclues.com/search?q=lorazepam | 200 | right | Stays on the results page. Exact match is Lorazepam (/medicine/lorazepam). |
| amitriptyline | WHO EML 24th | https://moonlightclues.com/medicine/amitriptyline | 303→200 | right | Opens /medicine/amitriptyline (Amitriptyline). |
| fluoxetine | WHO EML 24th | https://moonlightclues.com/medicine/fluoxetine | 303→200 | right | Opens /medicine/fluoxetine (Fluoxetine). |
| sertraline | WHO EML 24th | https://moonlightclues.com/search?q=sertraline | 200 | right | Stays on the results page. Exact match is Sertraline (/medicine/sertraline). |
| citalopram | WHO EML 24th | https://moonlightclues.com/search?q=citalopram | 200 | right | Stays on the results page. Exact match is Citalopram (/medicine/citalopram). |
| escitalopram | WHO EML 24th | https://moonlightclues.com/search?q=escitalopram | 200 | right | Stays on the results page. Exact match is Escitalopram (/medicine/escitalopram). |
| paroxetine | WHO EML 24th | https://moonlightclues.com/medicine/paroxetine | 303→200 | right | Opens /medicine/paroxetine (Paroxetine). |
| carbamazepine | WHO EML 24th | https://moonlightclues.com/search?q=carbamazepine | 200 | right | Stays on the results page. Exact match is Carbamazepine (/medicine/carbamazepine). |
| valproic acid | WHO EML 24th | https://moonlightclues.com/medicine/valproic-acid | 303→200 | right | Opens /medicine/valproic-acid (Valproic Acid). |
| phenytoin | WHO EML 24th | https://moonlightclues.com/search?q=phenytoin | 200 | right | Stays on the results page. Exact match is Phenytoin (/medicine/phenytoin). |
| levetiracetam | WHO EML 24th | https://moonlightclues.com/medicine/levetiracetam | 303→200 | right | Opens /medicine/levetiracetam (Levetiracetam). |
| lamotrigine | WHO EML 24th | https://moonlightclues.com/search?q=lamotrigine | 200 | right | Stays on the results page. Exact match is Lamotrigine (/medicine/lamotrigine). |
| lithium carbonate | WHO EML 24th | https://moonlightclues.com/medicine/lithium-carbonate | 303→200 | right | Opens /medicine/lithium-carbonate (Lithium Carbonate). |
| olanzapine | WHO EML 24th | https://moonlightclues.com/search?q=olanzapine | 200 | right | Stays on the results page. Exact match is Olanzapine (/medicine/olanzapine). |
| quetiapine | WHO EML 24th | https://moonlightclues.com/search?q=quetiapine | 200 | right | Stays on the results page. Exact match is Quetiapine (/medicine/quetiapine). |
| risperidone | WHO EML 24th | https://moonlightclues.com/search?q=risperidone | 200 | right | Stays on the results page. Exact match is Risperidone (/medicine/risperidone). |
| haloperidol | WHO EML 24th | https://moonlightclues.com/search?q=haloperidol | 200 | right | Stays on the results page. Exact match is Haloperidol (/medicine/haloperidol). |
| amoxicillin | WHO EML 24th | https://moonlightclues.com/search?q=amoxicillin | 200 | right | Stays on the results page. Exact match is Amoxicillin (/medicine/amoxicillin). |
| amoxicillin + clavulanic acid | WHO EML 24th | https://moonlightclues.com/search?q=amoxicillin%20%2B%20clavulanic%20acid | 200 | nothing | The page says no page has this name. |
| ampicillin | WHO EML 24th | https://moonlightclues.com/search?q=ampicillin | 200 | right | Stays on the results page. Exact match is Ampicillin (/medicine/ampicillin). |
| phenoxymethylpenicillin | WHO EML 24th | https://moonlightclues.com/medicine/penicillin-v | 303→200 | right | Opens /medicine/penicillin-v (Penicillin V). |
| azithromycin | WHO EML 24th | https://moonlightclues.com/medicine/azithromycin | 303→200 | right | Opens /medicine/azithromycin (Azithromycin). |
| erythromycin | WHO EML 24th | https://moonlightclues.com/search?q=erythromycin | 200 | right | Stays on the results page. Exact match is Erythromycin (/medicine/erythromycin). |
| ciprofloxacin | WHO EML 24th | https://moonlightclues.com/medicine/ciprofloxacin | 303→200 | right | Opens /medicine/ciprofloxacin (Ciprofloxacin). |
| levofloxacin | WHO EML 24th | https://moonlightclues.com/medicine/levofloxacin | 303→200 | right | Opens /medicine/levofloxacin (Levofloxacin). |
| cefalexin | WHO EML 24th | https://moonlightclues.com/search?q=cefalexin | 200 | nothing | The page says no page has this name. The US spelling cephalexin opens /medicine/cephalexin. |
| ceftriaxone | WHO EML 24th | https://moonlightclues.com/medicine/ceftriaxone | 303→200 | right | Opens /medicine/ceftriaxone (Ceftriaxone). |
| doxycycline | WHO EML 24th | https://moonlightclues.com/medicine/doxycycline | 303→200 | right | Opens /medicine/doxycycline (Doxycycline). |
| metronidazole | WHO EML 24th | https://moonlightclues.com/medicine/metronidazole | 303→200 | right | Opens /medicine/metronidazole (Metronidazole). |
| nitrofurantoin | WHO EML 24th | https://moonlightclues.com/search?q=nitrofurantoin | 200 | right | Stays on the results page. Exact match is Nitrofurantoin (/medicine/nitrofurantoin). |
| sulfamethoxazole + trimethoprim | WHO EML 24th | https://moonlightclues.com/search?q=sulfamethoxazole%20%2B%20trimethoprim | 200 | nothing | The page says no page has this name. |
| clindamycin | WHO EML 24th | https://moonlightclues.com/medicine/clindamycin | 303→200 | right | Opens /medicine/clindamycin (Clindamycin). |
| vancomycin | WHO EML 24th | https://moonlightclues.com/search?q=vancomycin | 200 | right | Stays on the results page. Exact match is Vancomycin (/medicine/vancomycin). |
| fluconazole | WHO EML 24th | https://moonlightclues.com/medicine/fluconazole | 303→200 | right | Opens /medicine/fluconazole (Fluconazole). |
| aciclovir | WHO EML 24th | https://moonlightclues.com/medicine/acyclovir | 303→200 | right | Opens /medicine/acyclovir (Acyclovir). |
| valaciclovir | WHO EML 24th | https://moonlightclues.com/medicine/valacyclovir | 303→200 | right | Opens /medicine/valacyclovir (Valacyclovir). |
| oseltamivir | WHO EML 24th | https://moonlightclues.com/medicine/oseltamivir | 303→200 | right | Opens /medicine/oseltamivir (Oseltamivir). |
| clotrimazole | WHO EML 24th | https://moonlightclues.com/medicine/clotrimazole | 303→200 | right | Opens /medicine/clotrimazole (Clotrimazole). |
| miconazole | WHO EML 24th | https://moonlightclues.com/medicine/miconazole | 303→200 | right | Opens /medicine/miconazole (Miconazole). |
| terbinafine | WHO EML 24th | https://moonlightclues.com/search?q=terbinafine | 200 | right | Stays on the results page. Exact match is Terbinafine (/medicine/terbinafine). |
| albendazole | WHO EML 24th | https://moonlightclues.com/medicine/albendazole | 303→200 | right | Opens /medicine/albendazole (Albendazole). |
| mebendazole | WHO EML 24th | https://moonlightclues.com/medicine/mebendazole | 303→200 | right | Opens /medicine/mebendazole (Mebendazole). |
| ivermectin | WHO EML 24th | https://moonlightclues.com/medicine/ivermectin | 303→200 | right | Opens /medicine/ivermectin (Ivermectin). |
| permethrin | WHO EML 24th | https://moonlightclues.com/search?q=permethrin | 200 | right | Stays on the results page. Exact match is Permethrin (/medicine/permethrin). |
| chloroquine | WHO EML 24th | https://moonlightclues.com/search?q=chloroquine | 200 | right | Stays on the results page. Exact match is Chloroquine (/medicine/chloroquine). |
| hydroxychloroquine | WHO EML 24th | https://moonlightclues.com/medicine/hydroxychloroquine | 303→200 | right | Opens /medicine/hydroxychloroquine (Hydroxychloroquine). |
| artemether + lumefantrine | WHO EML 24th | https://moonlightclues.com/search?q=artemether%20%2B%20lumefantrine | 200 | nothing | The page says no page has this name. |
| isoniazid | WHO EML 24th | https://moonlightclues.com/medicine/isoniazid | 303→200 | right | Opens /medicine/isoniazid (Isoniazid). |
| rifampicin | WHO EML 24th | https://moonlightclues.com/search?q=rifampicin | 200 | right | Stays on the results page. Exact match is Rifampin (/medicine/rifampin). |
| amlodipine | WHO EML 24th | https://moonlightclues.com/search?q=amlodipine | 200 | right | Stays on the results page. Exact match is Amlodipine (/medicine/amlodipine). |
| nifedipine | WHO EML 24th | https://moonlightclues.com/medicine/nifedipine | 303→200 | right | Opens /medicine/nifedipine (Nifedipine). |
| losartan | WHO EML 24th | https://moonlightclues.com/search?q=losartan | 200 | right | Stays on the results page. Exact match is Losartan (/medicine/losartan). |
| enalapril | WHO EML 24th | https://moonlightclues.com/search?q=enalapril | 200 | right | Stays on the results page. Exact match is Enalapril (/medicine/enalapril). |
| atenolol | WHO EML 24th | https://moonlightclues.com/search?q=atenolol | 200 | right | Stays on the results page. Exact match is Atenolol (/medicine/atenolol). |
| bisoprolol | WHO EML 24th | https://moonlightclues.com/medicine/bisoprolol | 303→200 | right | Opens /medicine/bisoprolol (Bisoprolol). |
| metoprolol | WHO EML 24th | https://moonlightclues.com/medicine/metoprolol | 303→200 | right | Opens /medicine/metoprolol (Metoprolol). |
| carvedilol | WHO EML 24th | https://moonlightclues.com/medicine/carvedilol | 303→200 | right | Opens /medicine/carvedilol (Carvedilol). |
| propranolol | WHO EML 24th | https://moonlightclues.com/medicine/propranolol | 303→200 | right | Opens /medicine/propranolol (Propranolol). |
| hydrochlorothiazide | WHO EML 24th | https://moonlightclues.com/search?q=hydrochlorothiazide | 200 | right | Stays on the results page. Exact match is Hydrochlorothiazide (/medicine/hydrochlorothiazide). |
| chlortalidone | WHO EML 24th | https://moonlightclues.com/medicine/chlorthalidone | 303→200 | right | Opens /medicine/chlorthalidone (Chlorthalidone). |
| furosemide | WHO EML 24th | https://moonlightclues.com/medicine/furosemide | 303→200 | right | Opens /medicine/furosemide (Furosemide). |
| spironolactone | WHO EML 24th | https://moonlightclues.com/medicine/spironolactone | 303→200 | right | Opens /medicine/spironolactone (Spironolactone). |
| digoxin | WHO EML 24th | https://moonlightclues.com/search?q=digoxin | 200 | right | Stays on the results page. Exact match is Digoxin (/medicine/digoxin). |
| glyceryl trinitrate | WHO EML 24th | https://moonlightclues.com/search?q=glyceryl%20trinitrate | 200 | nothing | The page says no page has this name. The everyday word nitroglycerin opens /medicine/nitroglycerin. |
| atorvastatin | WHO EML 24th | https://moonlightclues.com/search?q=atorvastatin | 200 | right | Stays on the results page. Exact match is Atorvastatin (/medicine/atorvastatin). |
| simvastatin | WHO EML 24th | https://moonlightclues.com/search?q=simvastatin | 200 | right | Stays on the results page. Exact match is Simvastatin (/medicine/simvastatin). |
| pravastatin | WHO EML 24th | https://moonlightclues.com/medicine/pravastatin | 303→200 | right | Opens /medicine/pravastatin (Pravastatin). |
| warfarin | WHO EML 24th | https://moonlightclues.com/search?q=warfarin | 200 | right | Stays on the results page. Exact match is Warfarin (/medicine/warfarin). |
| apixaban | WHO EML 24th | https://moonlightclues.com/search?q=apixaban | 200 | right | Stays on the results page. Exact match is Apixaban (/medicine/apixaban). |
| rivaroxaban | WHO EML 24th | https://moonlightclues.com/medicine/rivaroxaban | 303→200 | right | Opens /medicine/rivaroxaban (Rivaroxaban). |
| enoxaparin | WHO EML 24th | https://moonlightclues.com/medicine/enoxaparin | 303→200 | right | Opens /medicine/enoxaparin (Enoxaparin). |
| heparin sodium | WHO EML 24th | https://moonlightclues.com/medicine/heparin | 303→200 | right | Opens /medicine/heparin (Heparin). |
| clopidogrel | WHO EML 24th | https://moonlightclues.com/search?q=clopidogrel | 200 | right | Stays on the results page. Exact match is Clopidogrel (/medicine/clopidogrel). |
| metformin | WHO EML 24th | https://moonlightclues.com/search?q=metformin | 200 | right | Stays on the results page. Exact match is Metformin (/medicine/metformin). |
| gliclazide | WHO EML 24th | https://moonlightclues.com/medicine/gliclazide | 303→200 | right | Opens /medicine/gliclazide (Gliclazide). |
| insulin glargine | WHO EML 24th | https://moonlightclues.com/medicine/insulin-glargine | 303→200 | right | Opens /medicine/insulin-glargine (Insulin Glargine). |
| insulin lispro | WHO EML 24th | https://moonlightclues.com/medicine/insulin-lispro | 303→200 | right | Opens /medicine/insulin-lispro (Insulin Lispro). |
| insulin aspart | WHO EML 24th | https://moonlightclues.com/medicine/insulin-aspart | 303→200 | right | Opens /medicine/insulin-aspart (Insulin Aspart). |
| semaglutide | WHO EML 24th | https://moonlightclues.com/medicine/semaglutide | 303→200 | right | Opens /medicine/semaglutide (Semaglutide). |
| liraglutide | WHO EML 24th | https://moonlightclues.com/medicine/liraglutide | 303→200 | right | Opens /medicine/liraglutide (Liraglutide). |
| tirzepatide | WHO EML 24th | https://moonlightclues.com/medicine/tirzepatide | 303→200 | right | Opens /medicine/tirzepatide (Tirzepatide). |
| empagliflozin | WHO EML 24th | https://moonlightclues.com/medicine/empagliflozin | 303→200 | right | Opens /medicine/empagliflozin (Empagliflozin). |
| dapagliflozin | WHO EML 24th | https://moonlightclues.com/medicine/dapagliflozin | 303→200 | right | Opens /medicine/dapagliflozin (Dapagliflozin). |
| levothyroxine | WHO EML 24th | https://moonlightclues.com/medicine/levothyroxine | 303→200 | right | Opens /medicine/levothyroxine (Levothyroxine). |
| methimazole | WHO EML 24th | https://moonlightclues.com/medicine/methimazole | 303→200 | right | Opens /medicine/methimazole (Methimazole). |
| hydrocortisone | WHO EML 24th | https://moonlightclues.com/search?q=hydrocortisone | 200 | right | Stays on the results page. Exact match is Hydrocortisone (/medicine/hydrocortisone). |
| prednisolone | WHO EML 24th | https://moonlightclues.com/search?q=prednisolone | 200 | right | Stays on the results page. Exact match is Prednisolone (/medicine/prednisolone). |
| prednisone | WHO EML 24th | https://moonlightclues.com/search?q=prednisone | 200 | right | Stays on the results page. Exact match is Prednisone (/medicine/prednisone). |
| dexamethasone | WHO EML 24th | https://moonlightclues.com/search?q=dexamethasone | 200 | right | Stays on the results page. Exact match is Dexamethasone (/medicine/dexamethasone). |
| omeprazole | WHO EML 24th | https://moonlightclues.com/search?q=omeprazole | 200 | right | Stays on the results page. Exact match is Omeprazole (/medicine/omeprazole). |
| ranitidine | WHO EML 24th | https://moonlightclues.com/medicine/ranitidine | 303→200 | right | Opens /medicine/ranitidine (Ranitidine). |
| loperamide | WHO EML 24th | https://moonlightclues.com/medicine/loperamide | 303→200 | right | Opens /medicine/loperamide (Loperamide). |
| senna | WHO EML 24th | https://moonlightclues.com/medicine/senna | 303→200 | right | Opens /medicine/senna (Senna). |
| lactulose | WHO EML 24th | https://moonlightclues.com/medicine/lactulose | 303→200 | right | Opens /medicine/lactulose (Lactulose). |
| mesalazine | WHO EML 24th | https://moonlightclues.com/medicine/mesalamine | 303→200 | right | Opens /medicine/mesalamine (Mesalamine). |
| hyoscine butylbromide | WHO EML 24th | https://moonlightclues.com/search?q=hyoscine%20butylbromide | 200 | nothing | The page says no page has this name. |
| oral rehydration salts | WHO EML 24th | https://moonlightclues.com/search?q=oral%20rehydration%20salts | 200 | nothing | The page says no page has this name. |
| salbutamol | WHO EML 24th | https://moonlightclues.com/search?q=salbutamol | 200 | right | Stays on the results page. Exact match is Albuterol (/medicine/albuterol). |
| budesonide | WHO EML 24th | https://moonlightclues.com/medicine/budesonide | 303→200 | right | Opens /medicine/budesonide (Budesonide). |
| beclometasone | WHO EML 24th | https://moonlightclues.com/search?q=beclometasone | 200 | nothing | The page says no page has this name. The US spelling beclomethasone stays on a results page whose exact match is /medicine/beclomethasone. |
| fluticasone | WHO EML 24th | https://moonlightclues.com/medicine/fluticasone | 303→200 | right | Opens /medicine/fluticasone (Fluticasone). |
| ipratropium bromide | WHO EML 24th | https://moonlightclues.com/medicine/ipratropium | 303→200 | right | Opens /medicine/ipratropium (Ipratropium). |
| tiotropium bromide | WHO EML 24th | https://moonlightclues.com/medicine/tiotropium | 303→200 | right | Opens /medicine/tiotropium (Tiotropium). |
| budesonide + formoterol | WHO EML 24th | https://moonlightclues.com/search?q=budesonide%20%2B%20formoterol | 200 | nothing | The page says no page has this name. |
| loratadine | WHO EML 24th | https://moonlightclues.com/search?q=loratadine | 200 | right | Stays on the results page. Exact match is Loratadine (/medicine/loratadine). |
| cetirizine | WHO EML 24th | https://moonlightclues.com/search?q=cetirizine | 200 | right | Stays on the results page. Exact match is Cetirizine (/medicine/cetirizine). |
| fexofenadine | WHO EML 24th | https://moonlightclues.com/medicine/fexofenadine | 303→200 | right | Opens /medicine/fexofenadine (Fexofenadine). |
| epinephrine | WHO EML 24th | https://moonlightclues.com/search?q=epinephrine | 200 | right | Stays on the results page. Exact match is Epinephrine (/medicine/epinephrine). |
| allopurinol | WHO EML 24th | https://moonlightclues.com/search?q=allopurinol | 200 | right | Stays on the results page. Exact match is Allopurinol (/medicine/allopurinol). |
| methotrexate | WHO EML 24th | https://moonlightclues.com/search?q=methotrexate | 200 | right | Stays on the results page. Exact match is Methotrexate (/medicine/methotrexate). |
| folic acid | WHO EML 24th | https://moonlightclues.com/search?q=folic%20acid | 200 | right | Stays on the results page. Exact match is Folic Acid (/medicine/folic-acid). |
| colecalciferol | WHO EML 24th | https://moonlightclues.com/medicine/cholecalciferol | 303→200 | right | Opens /medicine/cholecalciferol (Cholecalciferol). |
| ascorbic acid | WHO EML 24th | https://moonlightclues.com/search?q=ascorbic%20acid | 200 | right | Stays on the results page. Exact match is Ascorbic Acid (/medicine/ascorbic-acid). |
| ferrous salt | WHO EML 24th | https://moonlightclues.com/search?q=ferrous%20salt | 200 | nothing | The page says no page has this name. |
| oxytocin | WHO EML 24th | https://moonlightclues.com/medicine/oxytocin | 303→200 | right | Opens /medicine/oxytocin (Oxytocin). |
| misoprostol | WHO EML 24th | https://moonlightclues.com/medicine/misoprostol | 303→200 | right | Opens /medicine/misoprostol (Misoprostol). |
| levonorgestrel | WHO EML 24th | https://moonlightclues.com/medicine/levonorgestrel | 303→200 | right | Opens /medicine/levonorgestrel (Levonorgestrel). |
| ethinylestradiol + levonorgestrel | WHO EML 24th | https://moonlightclues.com/search?q=ethinylestradiol%20%2B%20levonorgestrel | 200 | nothing | The page says no page has this name. |
| medroxyprogesterone acetate | WHO EML 24th | https://moonlightclues.com/medicine/medroxyprogesterone-acetate | 303→200 | right | Opens /medicine/medroxyprogesterone-acetate (Medroxyprogesterone Acetate). |
| ulipristal | WHO EML 24th | https://moonlightclues.com/search?q=ulipristal | 200 | right | Stays on the results page. Exact match is Ulipristal (/medicine/ulipristal). |
| tranexamic acid | WHO EML 24th | https://moonlightclues.com/medicine/tranexamic-acid | 303→200 | right | Opens /medicine/tranexamic-acid (Tranexamic Acid). |
| naloxone | WHO EML 24th | https://moonlightclues.com/medicine/naloxone | 303→200 | right | Opens /medicine/naloxone (Naloxone). |
| lidocaine | WHO EML 24th | https://moonlightclues.com/medicine/lidocaine | 303→200 | right | Opens /medicine/lidocaine (Lidocaine). |
| tamoxifen | WHO EML 24th | https://moonlightclues.com/medicine/tamoxifen | 303→200 | right | Opens /medicine/tamoxifen (Tamoxifen). |
| adalimumab | WHO EML 24th | https://moonlightclues.com/medicine/adalimumab | 303→200 | right | Opens /medicine/adalimumab (Adalimumab). |
| azathioprine | WHO EML 24th | https://moonlightclues.com/medicine/azathioprine | 303→200 | right | Opens /medicine/azathioprine (Azathioprine). |
| ciclosporin | WHO EML 24th | https://moonlightclues.com/medicine/cyclosporine | 303→200 | right | Opens /medicine/cyclosporine (Cyclosporine). |
| tacrolimus | WHO EML 24th | https://moonlightclues.com/medicine/tacrolimus | 303→200 | right | Opens /medicine/tacrolimus (Tacrolimus). |
| levodopa + carbidopa | WHO EML 24th | https://moonlightclues.com/search?q=levodopa%20%2B%20carbidopa | 200 | nothing | The page says no page has this name. |
| acetaminophen | WHO EML 24th, other name (beside paracetamol) | https://moonlightclues.com/medicine/acetaminophen | 303→200 | right | Opens /medicine/acetaminophen (Acetaminophen). |
| adrenaline | WHO EML 24th, other name (beside epinephrine) | https://moonlightclues.com/medicine/epinephrine | 303→200 | right | Opens /medicine/epinephrine (Epinephrine). |
| sodium valproate | WHO EML 24th, other name (beside valproic acid) | https://moonlightclues.com/search?q=sodium%20valproate | 200 | nothing | The page says no page has this name. Valproic acid, the other name in the same list entry, opens /medicine/valproic-acid. |
| albuterol | US spelling of salbutamol | https://moonlightclues.com/medicine/albuterol | 303→200 | right | Opens /medicine/albuterol (Albuterol). |
| acyclovir | US spelling of aciclovir | https://moonlightclues.com/search?q=acyclovir | 200 | right | Stays on the results page. Exact match is Acyclovir (/medicine/acyclovir). |
| cephalexin | US spelling of cefalexin | https://moonlightclues.com/medicine/cephalexin | 303→200 | right | Opens /medicine/cephalexin (Cephalexin). |
| cyclosporine | US spelling of ciclosporin | https://moonlightclues.com/medicine/cyclosporine | 303→200 | right | Opens /medicine/cyclosporine (Cyclosporine). |
| chlorthalidone | US spelling of chlortalidone | https://moonlightclues.com/medicine/chlorthalidone | 303→200 | right | Opens /medicine/chlorthalidone (Chlorthalidone). |
| cholecalciferol | US spelling of colecalciferol | https://moonlightclues.com/medicine/cholecalciferol | 303→200 | right | Opens /medicine/cholecalciferol (Cholecalciferol). |
| indomethacin | US spelling of indometacin | https://moonlightclues.com/medicine/indomethacin | 303→200 | right | Opens /medicine/indomethacin (Indomethacin). |
| valacyclovir | US spelling of valaciclovir | https://moonlightclues.com/medicine/valacyclovir | 303→200 | right | Opens /medicine/valacyclovir (Valacyclovir). |
| beclomethasone | US spelling of beclometasone | https://moonlightclues.com/search?q=beclomethasone | 200 | right | Stays on the results page. Exact match is Beclomethasone (/medicine/beclomethasone). |
| rifampin | US spelling of rifampicin | https://moonlightclues.com/medicine/rifampin | 303→200 | right | Opens /medicine/rifampin (Rifampin). |
| insulin | everyday word (the insulin entries) | https://moonlightclues.com/search?q=insulin | 200 | right | Stays on the results page. No page is named exactly Insulin, so it does not jump. Diseases come first (Insulin resistance, Insulin secretion). The medicines on the page are Insulin Aspart, Insulin Degludec and Insulin Detemir. |
| aspirin | everyday word for acetylsalicylic acid | https://moonlightclues.com/search?q=aspirin | 200 | right | Stays on the results page. Exact match is Aspirin (/medicine/aspirin). |
| the pill | everyday word (an oral contraceptive on the list) | https://moonlightclues.com/search?q=the%20pill | 200 | nothing | The page says no page has this name. |
| statins | everyday word (the statin class on the list) | https://moonlightclues.com/search?q=statins | 200 | nothing | The page says no page has this name. |
| antibiotics | everyday word (the antibacterial class) | https://moonlightclues.com/search?q=antibiotics | 200 | nothing | The page says no page has this name. |
| birth control | everyday word (a contraceptive on the list) | https://moonlightclues.com/search?q=birth%20control | 200 | nothing | The page says no page has this name. |
| blood thinner | everyday word (an anticoagulant or antiplatelet on the list) | https://moonlightclues.com/search?q=blood%20thinner | 200 | nothing | The page says no page has this name. |
| water pill | everyday word (a diuretic on the list) | https://moonlightclues.com/search?q=water%20pill | 200 | nothing | The page says no page has this name. |
| painkiller | everyday word (an analgesic on the list) | https://moonlightclues.com/search?q=painkiller | 200 | nothing | The page says no page has this name. |
| inhaler | everyday word (an inhaled medicine, or asthma) | https://moonlightclues.com/search?q=inhaler | 200 | nothing | The page says no page has this name. |
| antidepressant | everyday word (an antidepressant on the list, or depression) | https://moonlightclues.com/search?q=antidepressant | 200 | wrong | The rows shown are not this medicine. First rows: Antidepressant-induced side effect (/disease/antidepressant-induced-side-effect); Antidepressant-induced dizziness (/disease/antidepressant-induced-dizziness); Antidepressant-induced hearing impairment (/disease/antidepressant-induced-hearing-impairment). |
| blood pressure medicine | everyday word (an antihypertensive on the list, or hypertension) | https://moonlightclues.com/search?q=blood%20pressure%20medicine | 200 | nothing | The page says no page has this name. |
| antacid | everyday word (a medicine for stomach acid, or reflux) | https://moonlightclues.com/search?q=antacid | 200 | nothing | The page says no page has this name. |
| steroid | everyday word (a corticosteroid on the list) | https://moonlightclues.com/search?q=steroid | 200 | wrong | The rows are steroid diseases (steroid-resistant nephrotic syndrome, steroid metabolic process, steroid biosynthetic process), not a corticosteroid medicine. |
| penicillin | everyday word (a penicillin on the list) | https://moonlightclues.com/search?q=penicillin | 200 | right | Stays on the results page. No exact match. Response to penicillin is listed first, then the medicines Penicillin G, Penicillin V and Procaine Benzylpenicillin. |
| cortisone | everyday word for hydrocortisone | https://moonlightclues.com/search?q=cortisone | 200 | right | Stays on the results page. Exact match is Cortisone (/medicine/cortisone). |
| vitamin D | everyday word for colecalciferol | https://moonlightclues.com/search?q=vitamin%20D | 200 | wrong | The rows are Vitamin deficiency, Vitamin D deficiency and Vitamin D metabolic process. The vitamin's own page is not among them. Colecalciferol, searched separately, opens /medicine/cholecalciferol. |
| vitamin C | everyday word for ascorbic acid | https://moonlightclues.com/search?q=vitamin%20C | 200 | nothing | The page says no page has this name. |
| iron tablets | everyday word for ferrous salt | https://moonlightclues.com/search?q=iron%20tablets | 200 | nothing | The page says no page has this name. |
| nitroglycerin | everyday word for glyceryl trinitrate | https://moonlightclues.com/medicine/nitroglycerin | 303→200 | right | Opens /medicine/nitroglycerin (Nitroglycerin). |
| lisinopril | everyday word (on the list inside ACE-inhibitor combinations) | https://moonlightclues.com/medicine/lisinopril | 303→200 | right | Opens /medicine/lisinopril (Lisinopril). |
| sildenafil | everyday word (widely said; not a 24th-list title) | https://moonlightclues.com/medicine/sildenafil | 303→200 | right | Opens /medicine/sildenafil (Sildenafil). |
| Tylenol | brand for paracetamol | https://moonlightclues.com/search?q=Tylenol | 200 | nothing | The page says no page has this name. |
| Advil | brand for ibuprofen | https://moonlightclues.com/search?q=Advil | 200 | nothing | The page says no page has this name. |
| Panadol | brand for paracetamol | https://moonlightclues.com/search?q=Panadol | 200 | nothing | The page says no page has this name. |
| Lipitor | brand for atorvastatin | https://moonlightclues.com/search?q=Lipitor | 200 | nothing | The page says no page has this name. |
| Glucophage | brand for metformin | https://moonlightclues.com/search?q=Glucophage | 200 | nothing | The page says no page has this name. |
| Ventolin | brand for salbutamol | https://moonlightclues.com/search?q=Ventolin | 200 | nothing | The page says no page has this name. |
| Prozac | brand for fluoxetine | https://moonlightclues.com/search?q=Prozac | 200 | nothing | The page says no page has this name. |
| Zoloft | brand for sertraline | https://moonlightclues.com/search?q=Zoloft | 200 | nothing | The page says no page has this name. |
| Viagra | brand for sildenafil | https://moonlightclues.com/search?q=Viagra | 200 | nothing | The page says no page has this name. |
| Lasix | brand for furosemide | https://moonlightclues.com/search?q=Lasix | 200 | nothing | The page says no page has this name. |
| Augmentin | brand for amoxicillin + clavulanic acid | https://moonlightclues.com/search?q=Augmentin | 200 | nothing | The page says no page has this name. |
| Zocor | brand for simvastatin | https://moonlightclues.com/search?q=Zocor | 200 | nothing | The page says no page has this name. |
| Norvasc | brand for amlodipine | https://moonlightclues.com/search?q=Norvasc | 200 | nothing | The page says no page has this name. |
| Prilosec | brand for omeprazole | https://moonlightclues.com/search?q=Prilosec | 200 | nothing | The page says no page has this name. |
| Crestor | brand for rosuvastatin | https://moonlightclues.com/search?q=Crestor | 200 | nothing | The page says no page has this name. |
| Ozempic | brand for semaglutide | https://moonlightclues.com/search?q=Ozempic | 200 | nothing | The page says no page has this name. |
| Humira | brand for adalimumab | https://moonlightclues.com/search?q=Humira | 200 | nothing | The page says no page has this name. |
| Synthroid | brand for levothyroxine | https://moonlightclues.com/search?q=Synthroid | 200 | nothing | The page says no page has this name. |
| Eliquis | brand for apixaban | https://moonlightclues.com/search?q=Eliquis | 200 | nothing | The page says no page has this name. |
| Plavix | brand for clopidogrel | https://moonlightclues.com/search?q=Plavix | 200 | nothing | The page says no page has this name. |
| Zithromax | brand for azithromycin | https://moonlightclues.com/search?q=Zithromax | 200 | nothing | The page says no page has this name. |
| Cipro | brand for ciprofloxacin | https://moonlightclues.com/search?q=Cipro | 200 | right | Stays on the results page. Ciprofloxacin (/medicine/ciprofloxacin) is listed, after an unrelated disease, Tachycardia, Reciprocating, and a different medicine, Ciprofibrate. The letters c-i-p-r-o sit inside those names. |
| Bactrim | brand for sulfamethoxazole + trimethoprim | https://moonlightclues.com/search?q=Bactrim | 200 | nothing | The page says no page has this name. |
| Tamiflu | brand for oseltamivir | https://moonlightclues.com/search?q=Tamiflu | 200 | nothing | The page says no page has this name. |
| EpiPen | brand for epinephrine | https://moonlightclues.com/search?q=EpiPen | 200 | nothing | The page says no page has this name. |

