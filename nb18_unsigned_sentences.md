Unsigned sentences on main
==========================

Kashish's signing sheet. Every unsigned sentence a reader can see in the words files and page modules on main `2811431a5b16992b23a05e2765a48a29dcec1fcb` (tag v1.5.0).

This is the rerun against final main for v1.5.0 (includes PR 312 AF3 and PR 309 REL1). first_live_date is the date the sentence first appeared on main, as the committer date of the earliest `git log -S` commit in that file, in IST (Asia/Calcutta), YYYY-MM-DD. If that date could not be resolved, the cell is left blank and marked unresolved.

How to use the Sign or change column: write “sign” if the words can stay, or write the new words.

The Exact words column is byte for byte. Placeholders such as {name} or {q} stay in the words; a short note in that cell, in parentheses, says what fills them. That note is not part of the words.

The first NB-18 pass named these sources: drawing_words.json, element_facts.json, protein_shape_words.json, one_search.py (H14–H19), medicine_page.py and disease_page.py constants marked UNSIGNED or signed: false, and the two CX1 descriptions, plus corrections_page.py, api.py, web/index.html and disease_index.py so the sheet was complete. This rerun also includes unsigned reader-visible sentences added since that pass in home_page.py (HP-4), protein_page.py (PP-2 / PP-3) and guide_page.py (HP-6 / AF3).

Counts by file
--------------

- `moonlight/drawing_words.json`: 27
- `moonlight/protein_shape_words.json`: 5
- `moonlight/element_facts.json`: 23
- `moonlight/home_page.py`: 18
- `moonlight/one_search.py`: 14
- `moonlight/medicine_page.py`: 50
- `moonlight/disease_page.py`: 27
- `moonlight/protein_page.py`: 32
- `moonlight/guide_page.py`: 68
- `moonlight/corrections_page.py`: 1
- `moonlight/api.py`: 1
- `web/index.html`: 1
- `moonlight/disease_index.py`: 32
- Main table total: 299
- With first_live_date: 299
- first_live_date unresolved: 0
- Unsure (not in the main table): 3

moonlight/drawing_words.json (27)
---------------------------------

Medicine page, large molecule drawing (DR1, with M41 from DR3). Shown when MEDICINE_PAGES_ENABLED is on.

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Sign or change |
| --- | --- | --- | --- | --- | --- |
| moonlight/drawing_words.json:8; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (picture title / alt) | `M11 / title` | Drawing of the {name} molecule ({name} is the medicine or disease name the page is for) | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:14; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (button to open the large view) | `M17 / open` | See the molecule larger | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:20; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (button to close the large view) | `M18 / close` | Close | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:26; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (line under the large drawing) | `M19 / corner` | Each corner is a carbon atom. | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:32; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M20 / element-O` | oxygen | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:38; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M21 / element-N` | nitrogen | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:44; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M22 / element-S` | sulfur | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:50; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M23 / element-F` | fluorine | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:56; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M24 / element-Cl` | chlorine | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:62; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M25 / element-Br` | bromine | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:68; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M26 / element-I` | iodine | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:74; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M27 / element-P` | phosphorus | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:80; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M28 / element-Ag` | silver | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:86; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M29 / element-Al` | aluminium | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:92; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M30 / element-As` | arsenic | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:98; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M31 / element-B` | boron | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:104; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M32 / element-Ca` | calcium | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:110; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M33 / element-D` | heavy hydrogen | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:116; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M34 / element-H` | hydrogen | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:122; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M35 / element-K` | potassium | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:128; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M36 / element-Mg` | magnesium | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:134; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M37 / element-Na` | sodium | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:140; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M38 / element-Se` | selenium | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:146; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M39 / element-Si` | silicon | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:152; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M40 / element-Zn` | zinc | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |
| moonlight/drawing_words.json:158; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (button that redraws the molecule) | `M41 / again` | Draw again | DR3 · `ab96906fe53e` · PR 283 | 2026-12-05 |  |
| moonlight/drawing_words.json:164; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (credit line under the drawing) | `credit` | Drawn by Moonlight from ChEMBL data (CC BY-SA 3.0) | DR1 · `9a7e90aae8c5` · PR 270 | 2026-12-04 |  |

moonlight/protein_shape_words.json (5)
--------------------------------------

Protein page shape drawing (PV-1). Shown on a protein page when PROTEIN_PAGES_ENABLED is on.

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Sign or change |
| --- | --- | --- | --- | --- | --- |
| moonlight/protein_shape_words.json:8; protein page shape drawing, when PROTEIN_PAGES_ENABLED is on (picture title / alt) | `title` | A line drawing of the whole of {symbol}'s predicted shape ({symbol} is the protein's approved symbol) | PV-1 · `a89f7cb41e73` · PR 292 | 2026-12-05 |  |
| moonlight/protein_shape_words.json:14; protein page shape drawing, when PROTEIN_PAGES_ENABLED is on (caption under the shape) | `W155 / caption` | A computer prediction of the shape of {symbol}, from the AlphaFold database. It was not measured in a lab. ({symbol} is the protein's approved symbol) | PV-1 · `a89f7cb41e73` · PR 292 | 2026-12-05 |  |
| moonlight/protein_shape_words.json:20; protein page shape drawing, when PROTEIN_PAGES_ENABLED is on (credit line under the drawing) | `W156 / credit` | Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight. | PV-1 · `a89f7cb41e73` · PR 292 | 2026-12-05 |  |
| moonlight/protein_shape_words.json:26; protein page shape drawing, when PROTEIN_PAGES_ENABLED is on (button to open the large view) | `open` | See the shape larger | PV-1 · `a89f7cb41e73` · PR 292 | 2026-12-05 |  |
| moonlight/protein_shape_words.json:32; protein page shape drawing, when PROTEIN_PAGES_ENABLED is on (button to close the large view) | `M18 / close` | Close | PV-1 · `a89f7cb41e73` · PR 292 | 2026-12-05 |  |

moonlight/element_facts.json (23)
---------------------------------

Medicine page, large molecule drawing: the tap-an-atom line (DR4). Shown as “Name: fact”. MEDICINE_PAGES_ENABLED.

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Sign or change |
| --- | --- | --- | --- | --- | --- |
| moonlight/element_facts.json:7; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-O` | About one fifth of the air is oxygen. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:16; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-N` | Nitrogen makes up most of the air. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:25; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-S` | Sulfur is most often found as yellow crystals or powder. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:34; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-F` | Fluorine is the most reactive of all the elements. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:43; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Cl` | Chlorine's name comes from the Greek word for greenish yellow. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:52; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Br` | Bromine is a deep red liquid at room temperature. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:61; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-I` | When warmed, black iodine crystals turn into a purple gas. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:70; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-P` | One form of phosphorus glows in the dark. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:79; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Ag` | Silver reflects light better than anything else known. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:88; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Al` | Aluminium is the most common metal in the Earth's crust. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:97; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-As` | When heated, arsenic turns straight from a solid into a gas. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:106; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-B` | Boron helps make glass that is tough and stands up to heat. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:115; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Ca` | Calcium is found in chalk and limestone. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:124; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-D` | Heavy hydrogen weighs about twice as much as ordinary hydrogen. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:133; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-H` | Hydrogen is the most common element in the whole universe. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:142; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-K` | Potassium is a soft metal that burns with a lavender flame. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:151; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Mg` | Magnesium is a silvery-white metal that burns with a bright light. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:160; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Na` | In a flame, sodium glows bright orange, like some street lamps. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:169; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Se` | Selenium's name comes from Selene, the Greek name for the Moon. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:178; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Si` | Silicon is used to make the chips inside computers. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:187; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Zn` | Zinc coats iron and steel to stop them rusting. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:197; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-C` | Diamond and the graphite in pencils are both carbon. | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |
| moonlight/element_facts.json:196; medicine page molecule drawing key, carbon row (drawing_words.json has no carbon name), when MEDICINE_PAGES_ENABLED is on | `name-C` | carbon | DR4 · `e577818f7eb2` · PR 286 | 2026-12-05 |  |

moonlight/home_page.py (18)
---------------------------

The home page as design A (HP-4, H1 to H13), shown when HOME_V2_ENABLED is on. H1, H2, H4 and H13 each have a no-proteins variant, used when PROTEIN_PAGES_ENABLED is off. H3_KEPT and the guide line are today's home words, kept word for word, and are left out.

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Sign or change |
| --- | --- | --- | --- | --- | --- |
| moonlight/home_page.py:30; home page (design A): the tagline, when HOME_V2_ENABLED and PROTEIN_PAGES_ENABLED are on | `H1` | An open-source explorer of diseases, medicines and proteins, built from public research data. | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:31; home page (design A): the tagline, when HOME_V2_ENABLED is on and PROTEIN_PAGES_ENABLED is off | `H1_NO_PROTEINS` | An open-source explorer of diseases and medicines, built from public research data. | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:32; home page (design A): the headline, when PROTEIN_PAGES_ENABLED is on | `H2` | Look up a disease, a medicine or a protein. | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:33; home page (design A): the headline, when PROTEIN_PAGES_ENABLED is off | `H2_NO_PROTEINS` | Look up a disease or a medicine. | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:34; home page (design A): the line under the headline | `H3` | Type a name to begin. | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:36; home page (design A): the search box's accessible name, when PROTEIN_PAGES_ENABLED is on | `H4` | Search diseases, medicines and proteins | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:37; home page (design A): the search box's accessible name, when PROTEIN_PAGES_ENABLED is off | `H4_NO_PROTEINS` | Search diseases and medicines | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:38; home page (design A): the search box placeholder | `H5` | Type a name | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:39; home page (design A): the Search button (the same word already appears on the site) | `H6` | Search | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:40; home page (design A): the “Or browse, A to Z” line over the cards | `H8` | Or browse, A to Z | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:41; home page (design A): each A to Z card's line ({kind} · {n} {pages} · A to Z) | `H9` | {kind} · {n} {pages} · A to Z ({kind} is diseases, medicines or proteins (the card's kind, plural); {n} is a count; {pages} is "pages" when n is 2 or more, otherwise "page") | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:43; home page (design A): the line under the cards (“Each card names its source.”) | `H10` | Each card names its source. | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:44; home page (design A): the corrections line, with {link} filled by H11_LINK | `H11` | Every change made by hand is listed: {link}. ({link} is the Corrections or GitHub link words) | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:45; home page (design A): the Corrections link words inside H11 | `H11_LINK` | Corrections | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:46; home page (design A): the open-code line, with {link} filled by H12_LINK | `H12` | The code is open for anyone to read: {link}. ({link} is the Corrections or GitHub link words) | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:47; home page (design A): the GitHub link words inside H12 | `H12_LINK` | GitHub | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:48; home page (design A): the browser title, when PROTEIN_PAGES_ENABLED is on | `H13` | Moonlight: look up a disease, a medicine or a protein | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |
| moonlight/home_page.py:49; home page (design A): the browser title, when PROTEIN_PAGES_ENABLED is off | `H13_NO_PROTEINS` | Moonlight: look up a disease or a medicine | HP-4 · `c32ade1f2bb0` · PR 300 | 2026-12-05 |  |

moonlight/one_search.py (14)
----------------------------

The one search page at /search (HP-3). H14 to H19, including the H16 kind tags and the words that fill H17's {kinds}. Shown when ONE_SEARCH_ENABLED is on.

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Sign or change |
| --- | --- | --- | --- | --- | --- |
| moonlight/one_search.py:68; one search page (/search): the “Pages matching …” line and the browser title, when something matches (ONE_SEARCH_ENABLED) | `H14` | Pages matching “{q}”. ({q} is the text the person typed) | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |
| moonlight/one_search.py:69; one search page: the “Exact match” heading over whole-name matches | `H15` | Exact match | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |
| moonlight/one_search.py:70; one search page: the “All N …” link under a group, when that group has more than three rows | `H17` | All {n} {kinds}. ({n} is a count; {kinds} is diseases, medicines or proteins (the group's plural)) | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |
| moonlight/one_search.py:71; one search page: the “No page has the name …” line and the browser title, when nothing matches | `H18` | No page has the name “{q}”. ({q} is the text the person typed) | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |
| moonlight/one_search.py:72; one search page: the line under H18, only when the typed text looks like a question | `H19` | Moonlight looks up names. It does not answer questions. | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |
| moonlight/one_search.py:91; one search page: the kind tag on each row (H16) for disease pages | `H16 / DISEASE.tag` | Disease | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |
| moonlight/one_search.py:91; one search page: the group heading (H16) for disease pages | `H16 / DISEASE.heading` | Diseases | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |
| moonlight/one_search.py:91; fills H17's {kinds} for disease pages | `H17 / DISEASE.plural` | diseases | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |
| moonlight/one_search.py:92; one search page: the kind tag on each row (H16) for medicine pages | `H16 / MEDICINE.tag` | Medicine | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |
| moonlight/one_search.py:92; one search page: the group heading (H16) for medicine pages | `H16 / MEDICINE.heading` | Medicines | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |
| moonlight/one_search.py:92; fills H17's {kinds} for medicine pages | `H17 / MEDICINE.plural` | medicines | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |
| moonlight/one_search.py:93; one search page: the kind tag on each row (H16) for protein pages | `H16 / PROTEIN.tag` | Protein | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |
| moonlight/one_search.py:93; one search page: the group heading (H16) for protein pages | `H16 / PROTEIN.heading` | Proteins | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |
| moonlight/one_search.py:93; fills H17's {kinds} for protein pages | `H17 / PROTEIN.plural` | proteins | HP-3 · `45c45cb31c0c` · PR 288 | 2026-12-05 |  |

moonlight/medicine_page.py (50)
-------------------------------

Medicine pages and the /medicines A to Z list (MED3 / MP1), plus the /medicines meta description added in CX1 and the boxed-warning line from O1. Shown when MEDICINE_PAGES_ENABLED is on. M6 is listed under Unsure: it is not drawn.

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Sign or change |
| --- | --- | --- | --- | --- | --- |
| moonlight/medicine_page.py:64; medicines A to Z pages: breadcrumb (“Medicines”) and crumb of a medicine page | `W40` | Medicines | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:65; medicine page: the kind label under the breadcrumb | `W47` | Medicine | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:66; medicine page: tile, when the approved-disease count is not 1 | `W52` | diseases it is approved for | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:67; medicine page: tile, when the approved-disease count is 1 | `M1` | disease it is approved for | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:68; medicine page: tile, when the in-trials count is not 1 | `W53` | diseases it is in trials for | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:69; medicine page: tile, when the in-trials count is 1 | `M2` | disease it is in trials for | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:70; medicine page: tile, when the protein count is not 1 | `W54` | proteins it acts on | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:71; medicine page: tile, when the protein count is 1 | `M3` | protein it acts on | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:72; medicine page: the Approved tab's opening words | `W56` | Approved in at least one country, according to the database. Nothing here says how well it works. | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:74; medicine page: Approved tab order line, when the whole list is shown | `M4` | A to Z. | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:75; medicine page: Approved tab order line, when some rows are hidden | `M5` | A to Z. Showing {k} of {n}. ({k} is how many are shown before the rest are hidden; {n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:77; medicine page: the In trials tab's opening words | `M7` | Being tested for these diseases. | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:78; medicine page: In trials tab order line, when the whole list is shown | `M8` | Highest phase first, then most trials. | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:79; medicine page: In trials tab order line, when some rows are hidden | `M9` | Highest phase first, then most trials. Showing {k} of {n}. ({k} is how many are shown before the rest are hidden; {n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:80; medicine page: a trials-tab row, when that disease has more than one trial | `W66` | {n} trials ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:81; medicine page: a trials-tab row, when that disease has one trial | `W113` | {n} trial ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:82; medicine page: the New clues tab's opening words | `W77` | Diseases whose own page lists {name} as a new clue. Connections worth reading about, never treatments. ({name} is the medicine or disease name the page is for) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:84; medicine page: a New clues row, after the disease name | `W160` | through {proteins} ({proteins} is the protein names on that clue row) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:85; medicine page: the link on a New clues row | `W161` | Read this clue on its page → | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:86; medicine page: the New clues tab, when no disease lists this medicine as a new clue | `M10` | No disease page lists {name} as a new clue. ({name} is the medicine or disease name the page is for) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:87; medicine page: “Proteins it acts on” heading | `W44` | Proteins it acts on | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:88; medicine page: the line under the proteins heading | `W68` | Medicines work by acting on proteins. Source: Open Targets. | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:89; medicine page: a protein row that is a machine of several proteins | `W69` | A machine of {n} proteins. It counts once. ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:90; medicine page: the control that shows the rest of a protein machine | `W70` | Show the {n} proteins ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:91; medicine page: the proteins section, when the database names no protein | `W114` | The database names no protein for this medicine. | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:92; medicine page: the end of a long Forms line | `M12` | and {n} more ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:93; medicine page: a withdrawal line that names the year | `W162` | Withdrawn: {where}, {year}, according to the database. ({where} is the country or region of the withdrawal; {year} is the year of the withdrawal) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:95; medicine page: a withdrawal line when the database gives no year | `W162_NO_YEAR` | Withdrawn: {where}, according to the database. ({where} is the country or region of the withdrawal) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:96; short medicine page: the “Sources:” label over the links | `W163` | Sources: | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:97; medicine not-found page: the heading, and the browser title | `W131` | Moonlight has no page for this medicine. | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:98; medicine not-found page: the line under the heading | `W132` | Moonlight shows medicines that are approved for at least one disease. | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:99; medicine page: the browser title (and the Open Graph title) | `W133` | {name}: approvals, trials and proteins ({name} is the medicine or disease name the page is for) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:101; medicine page: the meta description, when it is approved for more than one disease | `W134` | {name} is approved for {disease} and {n} more disease{s}, and in trials for {t}, according to Open Targets. Not medical advice. ({name} is the medicine or disease name the page is for; {disease} is the first approved disease name; {n} is a count; {s} is "s" when n is 2 or more, otherwise empty; {t} is the number of diseases in trials (or the trials wording)) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:103; medicine page: the meta description, when it is approved for one disease | `M13` | {name} is approved for {disease}, and in trials for {t}, according to Open Targets. Not medical advice. ({name} is the medicine or disease name the page is for; {disease} is the first approved disease name; {t} is the number of diseases in trials (or the trials wording)) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:104; medicines A to Z landing: the heading, and the landing title | `M14` | Medicines, A to Z | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:105; medicines A to Z landing: the scope line under the heading | `M15` | {n} medicines are approved for at least one disease in the database. Each has a page. ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:106; medicines A to Z landing: the link to search the medicine list | `M16` | Or search every medicine by name | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:108; medicines A to Z landing: the meta description (one of the two CX1 descriptions) | `IX_LANDING_DESCRIPTION` | Medicines, A to Z, each with the diseases it is approved for, its trials and new clues, from public research data. | CX1 · `2a047b93f58f` · PR 294 | 2026-12-05 |  |
| moonlight/medicine_page.py:110; medicines letter page: the heading, and the browser title | `IX_LETTER_H1` | Medicines: {letter} ({letter} is the letter (or 0–9)) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:111; medicines letter page: the count line, when more than one medicine starts with that letter | `IX_COUNT_MANY` | {n} medicines start with {letter}. ({n} is a count; {letter} is the letter (or 0–9)) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:112; medicines letter page: the count line, when one medicine starts with that letter | `IX_COUNT_ONE` | 1 medicine starts with {letter}. ({letter} is the letter (or 0–9)) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:113; medicines 0–9 page: the count line, when more than one medicine starts with a number | `IX_COUNT_DIGITS` | {n} medicines start with a number. ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:114; medicines 0–9 page: the count line, when one medicine starts with a number | `IX_COUNT_DIGITS_ONE` | 1 medicine starts with a number. | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:115; medicines search page: the search box label | `IX_SEARCH_LABEL` | Search by medicine name | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:116; medicines search page: the heading | `IX_SEARCH_H1` | Search the medicine list | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:117; medicines search page: the heading over the matches | `IX_SEARCH_FOUND` | Medicines matching “{q}” ({q} is the text the person typed) | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:118; medicines search page: the heading when nothing matches | `IX_SEARCH_NONE` | No medicine found | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:119; medicines search page: the link back to the A to Z list (built as “Back to ” + M14) | `IX_SEARCH_BACK` | Back to Medicines, A to Z | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:120; medicines search page: the browser title | `IX_SEARCH_TITLE` | Search medicines | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |
| moonlight/medicine_page.py:123; medicine page: the grey boxed-warning line, only when the medicine has a boxed-warning source link | `BOXED_WARNING_LINE` | The US label carries a boxed warning, its strongest safety warning. | O1 · `dcfd5e7ed787` · PR 271 | 2026-12-04 |  |

moonlight/disease_page.py (27)
------------------------------

Disease pages (D-P words first used in P6 / D-1; the count-is-1 tile words from G15). W209 and W209_ONE were signed by Kashish on 4 Dec 2026 and are left out.

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Sign or change |
| --- | --- | --- | --- | --- | --- |
| moonlight/disease_page.py:129; disease page: “On this page” label over the table of contents | `W41` | On this page | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:130; disease page: the “How we know” line, when the page lists trials (heading + rest shown as one line) | `W50` | How we know: from the Open Targets Platform {release}, read {read}, and ClinicalTrials.gov, checked {checked}. Each fact below names its source. ({release} is the Open Targets release, for example 26.09; {read} is the short date the copy was read; {checked} is the short date the trials were checked) | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:132; disease page: the hand-corrections line under “How we know”, linking to /corrections | `W51` | Hand corrections on this page: {n}. ({n} is a count) | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:133; disease page: the line under the proteins heading | `W96` | Strongest link first. Showing {k} of {n}. Source: Open Targets. ({k} is how many are shown before the rest are hidden; {n} is a count) | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:134; disease page: the “Diseases” breadcrumb link (also the disease-index crumb) | `W104` | Diseases | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:135; disease page: the proteins heading, and the table-of-contents link to it | `W105` | Proteins most linked to it | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:136; disease page: the kind label (“Disease”) under the breadcrumb | `W106` | Disease | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:137; disease page: the Approved tile, when the count is not 1 | `W107` | medicines approved for it | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:138; disease page: the In trials tile, when the count is not 1 | `W108` | medicines in trials for it | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:139; disease page: the proteins tile, when the count is not 1 | `W109` | proteins linked to it | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:141; disease page: the Approved tile, when the count is 1 | `W107_ONE` | medicine approved for it | G15 · `c47a76cfcefa` · PR 233 | 2026-12-03 |  |
| moonlight/disease_page.py:142; disease page: the In trials tile, when the count is 1 | `W108_ONE` | medicine in trials for it | G15 · `c47a76cfcefa` · PR 233 | 2026-12-03 |  |
| moonlight/disease_page.py:143; disease page: the proteins tile, when the count is 1 | `W109_ONE` | protein linked to it | G15 · `c47a76cfcefa` · PR 233 | 2026-12-03 |  |
| moonlight/disease_page.py:144; disease page: “Show more proteins” | `W111` | Show more proteins | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:145; disease page: the extra tile for medicines approved for a wider group | `W121` | approved for a wider group | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:146; listed disease page: the browser title, when at least one medicine is on the main Approved list | `W137` | {name}: approved medicines and trials ({name} is the medicine or disease name the page is for) | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:147; listed disease page: the meta description, when two or more medicines are on the main Approved list | `W138` | {n} medicines approved for {name} and {t} in trials, according to Open Targets and ClinicalTrials.gov. Not medical advice. ({n} is a count; {name} is the medicine or disease name the page is for; {t} is the number of diseases in trials (or the trials wording)) | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:151; disease not-found page: the heading, and the browser title | `W201` | Moonlight has no page for this disease. | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:152; unlisted disease page: the grey line under the name (and these pages are not listed on search engines) | `W202` | Moonlight has little of its own to say about {name}, so this page is not listed on search engines. ({name} is the medicine or disease name the page is for) | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:153; listed disease page: the start of the meta description when the main Approved list is empty | `W203` | No medicine is listed as approved for this exact name in Open Targets. | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:154; listed disease page: the middle of that meta description, only when some medicines are approved for a wider group | `W203_WIDER` |  {w} approved for a wider group, ({w} is how many medicines are approved for a wider group) | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:155; listed disease page: the end of that meta description (the trials count and “Not medical advice.”) | `W203_END` |  {t} in trials. Not medical advice. ({t} is the number of diseases in trials (or the trials wording)) | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:156; listed disease page: the meta description, when exactly one medicine is on the main Approved list | `W204` | 1 medicine approved for {name} and {t} in trials, according to Open Targets and ClinicalTrials.gov. Not medical advice. ({name} is the medicine or disease name the page is for; {t} is the number of diseases in trials (or the trials wording)) | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:158; listed disease page: the browser title, when the main Approved list is empty | `W205` | {name}: medicines in trials ({name} is the medicine or disease name the page is for) | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:166; disease page New clues tab: the noscript line, when scripts are off | `W206` | New clues are worked out in your browser. Scripts are turned off here, so they cannot be shown. | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:167; disease page: the breadcrumb's aria-label (heard by a screen reader) | `W207` | Breadcrumb | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |
| moonlight/disease_page.py:168; disease page: the “How we know” line when the page lists no trials (heading + rest shown as one line) | `W208` | How we know: from the Open Targets Platform {release}, read {read}. Each fact below names its source. ({release} is the Open Targets release, for example 26.09; {read} is the short date the copy was read) | P6 · `b6323c6123a8` · PR 221 | 2026-12-03 |  |

moonlight/protein_page.py (32)
------------------------------

Protein pages and the /proteins A to Z list (PP-2 / PP-3). Shown when PROTEIN_PAGES_ENABLED is on. W161 is medicine_page.W161 reused and is listed only there.

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Sign or change |
| --- | --- | --- | --- | --- | --- |
| moonlight/protein_page.py:69; proteins A to Z pages: breadcrumb (“Proteins”) and crumb of a protein page | `W78` | Proteins | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:70; protein page: the diseases heading (and the table-of-contents link to it) | `W80` | Diseases linked to it | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:71; protein page: the medicines heading (and the table-of-contents link to it) | `W81` | Medicines that act on it | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:72; protein page: the kind label under the breadcrumb | `W83` | Protein | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:73; protein page: the “Full name:” label before the approved name | `W84` | Full name: | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:74; protein page: the “In UniProt's words:” label over the description | `W91` | In UniProt's words: | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:75; protein page: the line under the medicines heading | `W99` | Approved for at least one disease, according to the database. A to Z. Source: Open Targets. | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:76; protein page: the New clues heading | `W102` | New clues that go through {symbol} ({symbol} is the protein's approved symbol) | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:77; protein page: the browser title (and the Open Graph title) | `W135` | {symbol} protein: linked diseases and medicines ({symbol} is the protein's approved symbol) | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:79; protein page: the “Approved for:” label on a medicine row | `P1` | Approved for: | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:80; protein page: the medicines section, when no medicine with a page acts on this protein | `P2` | No medicine with a page on Moonlight acts on {symbol}. ({symbol} is the protein's approved symbol) | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:82; protein page: the line under the diseases heading | `P3` | Diseases whose own page lists {symbol} among its most linked proteins. Strongest link first. Source: Open Targets. ({symbol} is the protein's approved symbol) | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:83; protein page: the heading of the wide-groups box | `P4` | Wide groups of diseases linked to it | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:84; protein page: the New clues tab's opening words | `P5` | Diseases whose own page lists a medicine that acts on {symbol} as a new clue, through {symbol}. Connections worth reading about, never treatments. ({symbol} is the protein's approved symbol; {symbol} is the protein's approved symbol) | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:86; protein page: a New clues row, after the disease name | `P6` | with {medicines} ({medicines} is the medicine names on that clue row) | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:87; protein page: the New clues tab, when no disease lists a new clue through this protein | `P7` | No disease page lists a new clue through {symbol}. ({symbol} is the protein's approved symbol) | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:88; protein not-found page: the heading, and the browser title | `P8` | Moonlight has no page for this protein. | PP-2 · `40f2a9699af4` · PR 296 | 2026-12-05 |  |
| moonlight/protein_page.py:274; proteins A to Z landing: the heading, and the landing title | `PX1` | Proteins, A to Z | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:275; proteins A to Z landing: the scope line under the heading | `PX2` | {n} proteins are acted on by at least one approved medicine in the database. Each has a page. ({n} is a count) | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:276; proteins A to Z landing: the link to search the protein list | `PX3` | Or search every protein by symbol | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:277; proteins A to Z landing: the meta description | `PX_LANDING_DESCRIPTION` | Proteins, A to Z, each with the diseases it is linked to, the medicines that act on it and its new clues, from public research data. | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:279; proteins letter page: the heading, and the browser title | `PX_LETTER_H1` | Proteins: {letter} ({letter} is the letter (or 0–9)) | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:280; proteins letter page: the count line, when more than one protein starts with that letter | `PX_COUNT_MANY` | {n} proteins start with {letter}. ({n} is a count; {letter} is the letter (or 0–9)) | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:281; proteins letter page: the count line, when one protein starts with that letter | `PX_COUNT_ONE` | 1 protein starts with {letter}. ({letter} is the letter (or 0–9)) | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:282; proteins 0–9 page: the count line, when more than one protein starts with a number | `PX_COUNT_DIGITS` | {n} proteins start with a number. ({n} is a count) | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:283; proteins 0–9 page: the count line, when one protein starts with a number | `PX_COUNT_DIGITS_ONE` | 1 protein starts with a number. | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:284; proteins search page: the search box label | `PX_SEARCH_LABEL` | Search by protein symbol | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:285; proteins search page: the heading | `PX_SEARCH_H1` | Search the protein list | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:286; proteins search page: the heading over the matches | `PX_SEARCH_FOUND` | Proteins matching “{q}” ({q} is the text the person typed) | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:287; proteins search page: the heading when nothing matches | `PX_SEARCH_NONE` | No protein found | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:288; proteins search page: the link back to the A to Z list (built as “Back to ” + PX1) | `PX_SEARCH_BACK` | Back to Proteins, A to Z | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |
| moonlight/protein_page.py:289; proteins search page: the browser title | `PX_SEARCH_TITLE` | Search proteins | PP-3 · `037878fd3992` · PR 308 | 2026-12-05 |  |

moonlight/guide_page.py (68)
----------------------------

The guide at /guide (HP-6), shown when GUIDE_PAGE_ENABLED is on. Only new sentences marked UNSIGNED are listed. Kept words, read from web/index.html, are left out. The Visits and Reports rows of “What you type” are kept from today's guide and are left out; the heading and the Words row (AF3) are included. Medicine and protein parts follow their switches.

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Sign or change |
| --- | --- | --- | --- | --- | --- |
| moonlight/guide_page.py:55; guide page, and the “How to read this page” link on a disease or medicine page, when GUIDE_PAGE_ENABLED is on | `H21` | How to read this page | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:58; guide page: the “Three kinds of page” heading (only when MEDICINE_PAGES_ENABLED is on) | `KINDS_TITLE` | Three kinds of page | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:59; guide page: the kinds sentence, when PROTEIN_PAGES_ENABLED is also on | `KINDS_THREE` | Moonlight has pages for diseases, medicines and proteins. They hold the same facts, seen from three ends. | AF3 · `03966d2e3e0b` · PR 312 | 2026-12-06 |  |
| moonlight/guide_page.py:62; guide page: the kinds sentence, when PROTEIN_PAGES_ENABLED is off (AF3) | `KINDS_TWO` | Moonlight has pages for diseases and medicines. They hold the same facts, seen from two ends. | AF3 · `2f4fdaf74c9f` · PR 312 | 2026-12-06 |  |
| moonlight/guide_page.py:68; guide page: the “Finding a page” heading | `FINDING_TITLE` | Finding a page | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:69; guide page: the first Finding a page line | `FINDING_1` | Search by name, or browse A to Z. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:70; guide page: the second Finding a page line | `FINDING_2` | The search knows other names and short forms. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:74; guide page: the extra line under the kept tabs part (AF3: protein pages have no tabs) | `TABS_SAME` | They mean the same on disease and medicine pages. | AF3 · `50e06a468d2c` · PR 312 | 2026-12-06 |  |
| moonlight/guide_page.py:76; guide page: the “Reading a disease page” heading | `DISEASE_TITLE` | Reading a disease page | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:77; guide page: the “The numbers at the top” heading, in the disease part | `TILES_TITLE` | The numbers at the top | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:78; guide page: the line under that heading | `TILES_LINE` | Each number counts what is on the page. Tap one to go there. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:79; guide page: the “Folded boxes” heading, in the disease part | `BOXES_TITLE` | Folded boxes | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:80; guide page: the line under that heading | `BOXES_LINE` | Some medicines are kept in folded boxes at the bottom of the Approved tab. Tap a box to open it. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:81; guide page: the explanation of the wider-group folded box | `BOX_WIDER` | Approved for a group this disease belongs to, not for this exact disease. Not a new clue. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:82; guide page: the explanation of the no-regulator folded box | `BOX_NO_REGULATOR` | Kept apart from the main list. The box never opens by itself. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:83; guide page: the explanation of the red-warning folded box (AF3) | `BOX_WRONG` | Each card carries a red warning. This box never opens by itself. | AF3 · `50e06a468d2c` · PR 312 | 2026-12-06 |  |
| moonlight/guide_page.py:85; guide page: the “Reading a medicine page” heading, only when MEDICINE_PAGES_ENABLED is on | `MEDICINE_TITLE` | Reading a medicine page | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:86; guide page: the opening line of the medicine part | `MEDICINE_LINE` | A medicine page is a disease page turned around. The same three tabs list diseases where a disease page lists medicines. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:88; guide page: the line over the sample medicine page | `MEDICINE_EXAMPLE` | A real medicine page, from the top. Follow the gold letters. | AF3 · `50e06a468d2c` · PR 312 | 2026-12-06 |  |
| moonlight/guide_page.py:94; guide page: the line about the wider-group box on a medicine page | `MEDICINE_WIDER` | On a medicine page, “{title}” holds the diseases that list it only for a wider group. ({title} is the folded box's title) | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:95; guide page: the line about a short (withdrawn) medicine page | `MEDICINE_SHORT` | A medicine withdrawn in some country that no disease page shows has a short page: where and when it was withdrawn, and the sources. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:99; guide page: the “Reading a protein page” heading, only when PROTEIN_PAGES_ENABLED is on | `PROTEIN_TITLE` | Reading a protein page | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:106; guide page: the “Why a name may be missing” heading | `MISSING_TITLE` | Why a name may be missing | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:135; guide page: the Sources heading | `SOURCES_TITLE` | Sources | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:157; guide page: the “What Moonlight does with what you type” heading (AF3) | `TYPED_TITLE` | What Moonlight does with what you type | AF3 · `50e06a468d2c` · PR 312 | 2026-12-06 |  |
| moonlight/guide_page.py:158; guide page: the Words row under that heading (AF3) | `TYPED_WORDS` | What you type may be sent to Gemini and to Open Targets to find names. So type no names or private details. | AF3 · `50e06a468d2c` · PR 312 | 2026-12-06 |  |
| moonlight/guide_page.py:160; guide page: the “Changes made by hand” heading | `CORRECTIONS_TITLE` | Changes made by hand | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:89; guide page: a gold letter and its caption on the sample medicine page (letter A) | `MEDICINE_KEY / A` | The medicine. Its salt forms are the same medicine, listed inside it. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:89; guide page: a gold letter and its caption on the sample medicine page (letter B) | `MEDICINE_KEY / B` | The first approval the database records, with its source | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:89; guide page: a gold letter and its caption on the sample medicine page (letter C) | `MEDICINE_KEY / C` | The molecule. A medicine made of protein says “{protein}” instead. ({protein} is the words shown instead of a molecule drawing, for a medicine made of protein) | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:100; guide page: line 1 of the protein part, only when PROTEIN_PAGES_ENABLED is on | `PROTEIN_LINES / 1` | The medicines that act on it, each with Up, Down or Unknown. Up or down is not good or bad. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:100; guide page: line 2 of the protein part, only when PROTEIN_PAGES_ENABLED is on | `PROTEIN_LINES / 2` | The diseases whose own pages list it among their most linked proteins. | AF3 · `50e06a468d2c` · PR 312 | 2026-12-06 |  |
| moonlight/guide_page.py:100; guide page: line 3 of the protein part, only when PROTEIN_PAGES_ENABLED is on | `PROTEIN_LINES / 3` | The picture is a computer prediction. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:107; guide page: “Why a name may be missing”, row 1 heading | `MISSING_LINES / 1 / title` | Not approved for any disease. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:107; guide page: “Why a name may be missing”, row 1 explanation | `MISSING_LINES / 1 / body` | Moonlight shows only medicines approved for at least one disease. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:107; guide page: “Why a name may be missing”, row 2 heading | `MISSING_LINES / 2 / title` | Withdrawn. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:107; guide page: “Why a name may be missing”, row 2 explanation | `MISSING_LINES / 2 / body` | A medicine withdrawn in any country is left out, unless a regulator approved it for that disease. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:107; guide page: “Why a name may be missing”, row 3 heading | `MISSING_LINES / 3 / title` | A brand name. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:107; guide page: “Why a name may be missing”, row 3 explanation | `MISSING_LINES / 3 / body` | Moonlight does not list brand names. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:107; guide page: “Why a name may be missing”, row 4 heading | `MISSING_LINES / 4 / title` | Not recorded yet. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:107; guide page: “Why a name may be missing”, row 4 explanation | `MISSING_LINES / 4 / body` | The database does not have it yet. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:107; guide page: “Why a name may be missing”, row 5 heading | `MISSING_LINES / 5 / title` | Not in the A to Z. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:107; guide page: “Why a name may be missing”, row 5 explanation | `MISSING_LINES / 5 / body` | Some pages exist but are not listed. The search still finds them. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the source's name (Open Targets) | `SOURCES / Open Targets / name` | Open Targets | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, what that source is used for (Open Targets) | `SOURCES / Open Targets / descriptor` | Diseases, medicines, proteins, links | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the licence and credit line (Open Targets) | `SOURCES / Open Targets / credit` | CC0 1.0. | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the source's name (ClinicalTrials.gov) | `SOURCES / ClinicalTrials.gov / name` | ClinicalTrials.gov | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, what that source is used for (ClinicalTrials.gov) | `SOURCES / ClinicalTrials.gov / descriptor` | Trials and recruiting status | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the licence and credit line (ClinicalTrials.gov) | `SOURCES / ClinicalTrials.gov / credit` | Terms: ClinicalTrials.gov terms and conditions. (the ClinicalTrials.gov terms page is a link) | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the source's name (ChEMBL) | `SOURCES / ChEMBL / name` | ChEMBL | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, what that source is used for (ChEMBL) | `SOURCES / ChEMBL / descriptor` | Molecule structures for drawings | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the licence and credit line (ChEMBL) | `SOURCES / ChEMBL / credit` | Drawn by Moonlight from ChEMBL data (CC BY-SA 3.0). | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the source's name (UniProt) | `SOURCES / UniProt / name` | UniProt | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, what that source is used for (UniProt) | `SOURCES / UniProt / descriptor` | What each protein does | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the licence and credit line (UniProt) | `SOURCES / UniProt / credit` | Written by UniProt, read through Open Targets. CC BY 4.0. | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the source's name (HGNC) | `SOURCES / HGNC / name` | HGNC | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, what that source is used for (HGNC) | `SOURCES / HGNC / descriptor` | Protein symbols and names | AF3 · `03966d2e3e0b` · PR 312 | 2026-12-06 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the licence and credit line (HGNC) | `SOURCES / HGNC / credit` | CC0. | AF3 · `03966d2e3e0b` · PR 312 | 2026-12-06 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the source's name (AlphaFold) | `SOURCES / AlphaFold / name` | AlphaFold | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, what that source is used for (AlphaFold) | `SOURCES / AlphaFold / descriptor` | Predicted protein shapes | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the licence and credit line (AlphaFold) | `SOURCES / AlphaFold / credit` | Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight. | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the source's name (FDA, EMA, PMDA) | `SOURCES / FDA / name` | FDA, EMA, PMDA | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, what that source is used for (FDA, EMA, PMDA) | `SOURCES / FDA / descriptor` | Approvals and boxed warnings | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:136; guide page: Sources row, the licence and credit line (FDA, EMA, PMDA) | `SOURCES / FDA / credit` | FDA (openFDA): CC0 1.0. FDA labels, read on DailyMed: Source: National Library of Medicine. EMA: Source: European Medicines Agency. PMDA: Public Data License 1.0. Source: Pharmaceuticals and Medical Devices Agency (PMDA) website, linked on each card. | HP-6 · `813220b0977c` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:161; guide page: line 1 of the “Changes made by hand” part | `CORRECTIONS_LINES / 1` | Some entries are changed by hand, after a person reads a regulator's official label. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:161; guide page: line 2 of the “Changes made by hand” part | `CORRECTIONS_LINES / 2` | Every change made by hand is listed: {link}. ({link} is the Corrections or GitHub link words) | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |
| moonlight/guide_page.py:161; guide page: line 3 of the “Changes made by hand” part | `CORRECTIONS_LINES / 3` | A red warning on a card means the database's entry looks like a mistake. A person has read the official label, or a doctor has told us. | AF3 · `03966d2e3e0b` · PR 312 | 2026-12-06 |  |
| moonlight/guide_page.py:161; guide page: line 4 of the “Changes made by hand” part | `CORRECTIONS_LINES / 4` | Seen a mistake? Tap Report on a card, or write to us. | HP-6 · `620177e9f519` · PR 299 | 2026-12-05 |  |

moonlight/corrections_page.py (1)
---------------------------------

The /corrections page meta description. This and IX_LANDING_DESCRIPTION in medicine_page.py are the two CX1 descriptions.

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Sign or change |
| --- | --- | --- | --- | --- | --- |
| moonlight/corrections_page.py:249; /corrections page: the meta description (one of the two CX1 descriptions) | `DESCRIPTION` | Every change Moonlight has made by hand to its data, each with its reason and source. | CX1 · `2a047b93f58f` · PR 294 | 2026-12-05 |  |

moonlight/api.py (1)
--------------------

Found in the same unsigned-word search, outside MAIN's named file list. Home page link, under “Browse diseases, A to Z”, when MEDICINE_PAGES_ENABLED is on (UI1).

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Sign or change |
| --- | --- | --- | --- | --- | --- |
| moonlight/api.py:1633; home page, under “Browse diseases, A to Z”, only when MEDICINE_PAGES_ENABLED is on (the words in the link; the constant is disease_index.BROWSE_MEDICINES) | `BROWSE_MEDICINES_LINE` | Browse medicines, A to Z | UI1 · `9184f94170df` · PR 282 | 2026-12-05 |  |

web/index.html (1)
------------------

Found in the same unsigned-word search, outside MAIN's named file list. Printed In trials tab (SNAP1), only when a list holds more than 20 medicines.

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Sign or change |
| --- | --- | --- | --- | --- | --- |
| web/index.html:2811; printed In trials tab, only when a list holds more than 20 medicines (REGISTER_TRIALS). Built in JavaScript as 'Showing the first ' + shown + ' of ' + total + ' medicines in trials.' | `trialCapWords` | Showing the first {shown} of {total} medicines in trials. ({shown} is how many medicines are printed (20); {total} is how many medicines are in the list) | SNAP1 · `a352373fcaec` · PR 278 | 2026-12-05 |  |

moonlight/disease_index.py (32)
-------------------------------

Found in the same unsigned-word search, outside MAIN's named file list. Diseases A to Z and its search. The words were designed in DW3 and added to the repo by ticket IX1. The comment in the file says none of them is signed yet. S_LABEL and S_BUTTON are listed under Unsure: they may already be signed on the home page.

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Sign or change |
| --- | --- | --- | --- | --- | --- |
| moonlight/disease_index.py:47; diseases A to Z landing: the heading (and the back-link target name) | `X1` | Diseases, A to Z | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:48; diseases A to Z landing: the definition line under the heading (AWAITING KASHISH) | `X2` | A disease is something that goes wrong in the body and makes a person unwell. | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:49; diseases A to Z landing: the scope line | `X4` | {n} diseases have at least one approved medicine or one trial in the database. Each has a page. ({n} is a count) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:50; diseases A to Z landing: the second scope line (AWAITING KASHISH) | `X5` | The database also files some signs, like pain, and some operations under diseases. They are on this list too. | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:52; diseases A to Z landing: the “Pick a letter” label | `X6` | Pick a letter | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:53; diseases A to Z landing: the link to search the disease list | `X7` | Or search every disease by name | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:54; diseases letter page: the heading | `X8` | Diseases: {letter} ({letter} is the letter (or 0–9)) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:55; diseases letter page: the count line, when more than one disease starts with that letter | `X9_MANY` | {n} diseases start with {letter}. ({n} is a count; {letter} is the letter (or 0–9)) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:56; diseases letter page: the count line, when one disease starts with that letter | `X9_ONE` | 1 disease starts with {letter}. ({letter} is the letter (or 0–9)) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:57; diseases 0–9 page: the count line, when more than one disease starts with a number | `X9_DIGITS` | {n} diseases start with a number. ({n} is a count) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:58; diseases 0–9 page: the count line, when one disease starts with a number | `X9_DIGITS_ONE` | 1 disease starts with a number. | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:59; diseases letter page: the “Jump to” label over the two-letter links | `X10` | Jump to | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:60; diseases letter page: the “Top” link | `X11` | Top | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:61; diseases letter page: the “Other letters” label | `X12` | Other letters | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:62; diseases letter page: the skip link (“Skip to the list”) | `X14` | Skip to the list | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:64; diseases A to Z landing: the browser title (AWAITING KASHISH) | `X15` | Diseases A to Z: approved medicines and trials | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:65; diseases A to Z landing: the meta description | `X16` | An A to Z list of {n} diseases with at least one approved medicine or trial, according to Open Targets and ClinicalTrials.gov. Not medical advice. ({n} is a count) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:67; diseases letter page: the browser title | `X17` | Diseases starting with {letter} ({letter} is the letter (or 0–9)) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:68; diseases 0–9 page: the browser title | `X17_DIGITS` | Diseases starting with a number | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:69; diseases letter page: the meta description, when more than one disease starts with that letter | `X18` | {n} diseases starting with {letter}, from {first} to {last}. Each page lists approved medicines and trials. Not medical advice. ({n} is a count; {letter} is the letter (or 0–9); {first} is the first name on that letter's list; {last} is the last name on that letter's list) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:71; diseases letter page: the meta description, when one disease starts with that letter | `X18_ONE` | 1 disease starting with {letter}: {first}. Its page lists approved medicines and trials. Not medical advice. ({letter} is the letter (or 0–9); {first} is the first name on that letter's list) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:72; diseases 0–9 page: the meta description, when more than one disease starts with a number | `X18_DIGITS` | {n} diseases starting with a number, from {first} to {last}. Each page lists approved medicines and trials. Not medical advice. ({n} is a count; {first} is the first name on that letter's list; {last} is the last name on that letter's list) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:74; diseases 0–9 page: the meta description, when one disease starts with a number | `X18_DIGITS_ONE` | 1 disease starting with a number: {first}. Its page lists approved medicines and trials. Not medical advice. ({first} is the first name on that letter's list) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:79; diseases search page: the heading | `S_H1` | Search the disease list | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:80; diseases search page: the heading over the matches | `S_FOUND` | Diseases matching “{q}” ({q} is the text the person typed) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:81; diseases search page: the count line, when more than one match is found | `S_COUNT_MANY` | {n} found. ({n} is a count) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:82; diseases search page: the count line, when one match is found | `S_COUNT_ONE` | 1 found. | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:83; diseases search page: the line when the list is capped at the first 50 | `S_COUNT_CAPPED` | Showing the first {n}. ({n} is a count) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:84; diseases (and one-search) result row: the “also called …” line | `S_ALSO` | also called {name} ({name} is the medicine or disease name the page is for) | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:85; diseases search page: the heading when nothing matches | `S_NONE` | No disease found | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:86; diseases search page: the link back to the A to Z list (built as “Back to ” + X1) | `S_BACK` | Back to Diseases, A to Z | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |
| moonlight/disease_index.py:87; diseases search page: the browser title | `S_TITLE` | Search diseases | IX1 · `330296dc7584` · PR 253 | 2026-12-04 |  |

Unsure (not in the main table)
------------------------------

These are marked unsigned in the code, but it is not clear that a reader can see them on a page.

| Where | Key | Exact words | Ticket (commit, PR) | First live (IST) | Why unsure |
| --- | --- | --- | --- | --- | --- |
| moonlight/medicine_page.py:76; not drawn on any page (see the top of medicine_page.py): would have named the regions | `M6_NOT_DRAWN` | Approved in: {regions} | MED3 · `dcfd5e7ed787` · PR 271 | 2026-12-04 | Marked UNSIGNED, but the file says it is not drawn: the built pages keep one Source record per card, not which regulators wrote a record. The name is only assigned, never used. |
| moonlight/disease_index.py:77; diseases search page: the search box label (the same words as the home page's label in web/index.html) | `S_LABEL` | Search by disease name | IX1 · `330296dc7584` · PR 253 | 2026-12-04 | The comment says this is the home page's own label, reused. The same words already appear on the home page (web/index.html). They may already be signed there. |
| moonlight/disease_index.py:78; diseases search page: the Search button (and the one-search page heading/button, already on the site as a kept word) | `S_BUTTON` | Search | IX1 · `330296dc7584` · PR 253 | 2026-12-04 | The one-search module lists “Search” as a kept word already on the site. It may already be signed. |

How to redo this sheet
----------------------

To redo this sheet, in a clone of the repo check out the intended main sha, then:

    python3 /workspace/nb18v15/nb18_extract.py --repo /workspace/moonlight-hp1

The script only reads the repo. It does not commit, push or post.

