Unsigned sentences on main
==========================

Kashish's signing sheet. Every unsigned sentence a reader can see in the words files and page modules on main `43fee7d3e1c7f1c220001407d2b40db8d68a8285`.

This is a first pass. Redo it once tonight's last PR is merged.

How to use the Sign or change column: write “sign” if the words can stay, or write the new words.

The Exact words column is byte for byte. Placeholders such as {name} or {q} stay in the words; a short note in that cell, in parentheses, says what fills them. That note is not part of the words.

MAIN named these sources: drawing_words.json, element_facts.json, protein_shape_words.json, one_search.py (H14–H19), medicine_page.py and disease_page.py constants marked UNSIGNED or signed: false, and the two CX1 descriptions. The last three files below also have unsigned sentences a reader can see; they are included so the sheet is complete.

Counts by file
--------------

- `moonlight/drawing_words.json`: 27
- `moonlight/protein_shape_words.json`: 5
- `moonlight/element_facts.json`: 23
- `moonlight/one_search.py`: 14
- `moonlight/medicine_page.py`: 50
- `moonlight/disease_page.py`: 27
- `moonlight/corrections_page.py`: 1
- `moonlight/api.py`: 1
- `web/index.html`: 1
- `moonlight/disease_index.py`: 32
- Main table total: 181
- Unsure (not in the main table): 3

moonlight/drawing_words.json (27)
---------------------------------

Medicine page, large molecule drawing (DR1, with M41 from DR3). Shown when MEDICINE_PAGES_ENABLED is on.

| Where | Key | Exact words | Ticket (commit, PR) | Sign or change |
| --- | --- | --- | --- | --- |
| moonlight/drawing_words.json:8; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (picture title / alt) | `M11 / title` | Drawing of the {name} molecule ({name} is the medicine or disease name the page is for) | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:14; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (button to open the large view) | `M17 / open` | See the molecule larger | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:20; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (button to close the large view) | `M18 / close` | Close | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:26; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (line under the large drawing) | `M19 / corner` | Each corner is a carbon atom. | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:32; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M20 / element-O` | oxygen | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:38; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M21 / element-N` | nitrogen | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:44; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M22 / element-S` | sulfur | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:50; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M23 / element-F` | fluorine | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:56; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M24 / element-Cl` | chlorine | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:62; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M25 / element-Br` | bromine | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:68; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M26 / element-I` | iodine | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:74; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M27 / element-P` | phosphorus | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:80; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M28 / element-Ag` | silver | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:86; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M29 / element-Al` | aluminium | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:92; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M30 / element-As` | arsenic | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:98; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M31 / element-B` | boron | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:104; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M32 / element-Ca` | calcium | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:110; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M33 / element-D` | heavy hydrogen | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:116; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M34 / element-H` | hydrogen | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:122; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M35 / element-K` | potassium | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:128; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M36 / element-Mg` | magnesium | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:134; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M37 / element-Na` | sodium | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:140; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M38 / element-Se` | selenium | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:146; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M39 / element-Si` | silicon | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:152; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (element name in the drawing key) | `M40 / element-Zn` | zinc | DR1 · `9a7e90aae8c5` · PR 270 |  |
| moonlight/drawing_words.json:158; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (button that redraws the molecule) | `M41 / again` | Draw again | DR3 · `ab96906fe53e` · PR 283 |  |
| moonlight/drawing_words.json:164; medicine page molecule drawing (large view), when MEDICINE_PAGES_ENABLED is on (credit line under the drawing) | `credit` | Drawn by Moonlight from ChEMBL data (CC BY-SA 3.0) | DR1 · `9a7e90aae8c5` · PR 270 |  |

moonlight/protein_shape_words.json (5)
--------------------------------------

Protein page shape drawing (PV-1). In the repo but not wired into any page yet; shown only when PROTEIN_PAGES_ENABLED is on.

| Where | Key | Exact words | Ticket (commit, PR) | Sign or change |
| --- | --- | --- | --- | --- |
| moonlight/protein_shape_words.json:8; protein page shape drawing, when PROTEIN_PAGES_ENABLED is on (not wired into any page yet) (picture title / alt) | `title` | A line drawing of the whole of {symbol}'s predicted shape ({symbol} is the protein's approved symbol) | PV-1 · `a89f7cb41e73` · PR 292 |  |
| moonlight/protein_shape_words.json:14; protein page shape drawing, when PROTEIN_PAGES_ENABLED is on (not wired into any page yet) (caption under the shape) | `W155 / caption` | A computer prediction of the shape of {symbol}, from the AlphaFold database. It was not measured in a lab. ({symbol} is the protein's approved symbol) | PV-1 · `a89f7cb41e73` · PR 292 |  |
| moonlight/protein_shape_words.json:20; protein page shape drawing, when PROTEIN_PAGES_ENABLED is on (not wired into any page yet) (credit line under the drawing) | `W156 / credit` | Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight. | PV-1 · `a89f7cb41e73` · PR 292 |  |
| moonlight/protein_shape_words.json:26; protein page shape drawing, when PROTEIN_PAGES_ENABLED is on (not wired into any page yet) (button to open the large view) | `open` | See the shape larger | PV-1 · `a89f7cb41e73` · PR 292 |  |
| moonlight/protein_shape_words.json:32; protein page shape drawing, when PROTEIN_PAGES_ENABLED is on (not wired into any page yet) (button to close the large view) | `M18 / close` | Close | PV-1 · `a89f7cb41e73` · PR 292 |  |

moonlight/element_facts.json (23)
---------------------------------

Medicine page, large molecule drawing: the tap-an-atom line (DR4). Shown as “Name: fact”. MEDICINE_PAGES_ENABLED.

| Where | Key | Exact words | Ticket (commit, PR) | Sign or change |
| --- | --- | --- | --- | --- |
| moonlight/element_facts.json:7; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-O` | About one fifth of the air is oxygen. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:16; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-N` | Nitrogen makes up most of the air. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:25; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-S` | Sulfur is most often found as yellow crystals or powder. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:34; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-F` | Fluorine is the most reactive of all the elements. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:43; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Cl` | Chlorine's name comes from the Greek word for greenish yellow. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:52; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Br` | Bromine is a deep red liquid at room temperature. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:61; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-I` | When warmed, black iodine crystals turn into a purple gas. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:70; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-P` | One form of phosphorus glows in the dark. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:79; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Ag` | Silver reflects light better than anything else known. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:88; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Al` | Aluminium is the most common metal in the Earth's crust. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:97; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-As` | When heated, arsenic turns straight from a solid into a gas. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:106; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-B` | Boron helps make glass that is tough and stands up to heat. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:115; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Ca` | Calcium is found in chalk and limestone. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:124; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-D` | Heavy hydrogen weighs about twice as much as ordinary hydrogen. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:133; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-H` | Hydrogen is the most common element in the whole universe. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:142; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-K` | Potassium is a soft metal that burns with a lavender flame. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:151; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Mg` | Magnesium is a silvery-white metal that burns with a bright light. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:160; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Na` | In a flame, sodium glows bright orange, like some street lamps. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:169; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Se` | Selenium's name comes from Selene, the Greek name for the Moon. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:178; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Si` | Silicon is used to make the chips inside computers. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:187; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-Zn` | Zinc coats iron and steel to stop them rusting. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:197; medicine page molecule drawing, large view tap-an-atom line (shown as “{Name}: {fact}”), when MEDICINE_PAGES_ENABLED is on | `fact-C` | Diamond and the graphite in pencils are both carbon. | DR4 · `e577818f7eb2` · PR 286 |  |
| moonlight/element_facts.json:196; medicine page molecule drawing key, carbon row (drawing_words.json has no carbon name), when MEDICINE_PAGES_ENABLED is on | `name-C` | carbon | DR4 · `e577818f7eb2` · PR 286 |  |

moonlight/one_search.py (14)
----------------------------

The one search page at /search (HP-3). H14 to H19, including the H16 kind tags and the words that fill H17's {kinds}. Shown when ONE_SEARCH_ENABLED is on.

| Where | Key | Exact words | Ticket (commit, PR) | Sign or change |
| --- | --- | --- | --- | --- |
| moonlight/one_search.py:64; one search page (/search): the “Pages matching …” line and the browser title, when something matches (ONE_SEARCH_ENABLED) | `H14` | Pages matching “{q}”. ({q} is the text the person typed) | HP-3 · `45c45cb31c0c` · PR 288 |  |
| moonlight/one_search.py:65; one search page: the “Exact match” heading over whole-name matches | `H15` | Exact match | HP-3 · `45c45cb31c0c` · PR 288 |  |
| moonlight/one_search.py:66; one search page: the “All N …” link under a group, when that group has more than three rows | `H17` | All {n} {kinds}. ({n} is a count; {kinds} is diseases, medicines or proteins (the group's plural)) | HP-3 · `45c45cb31c0c` · PR 288 |  |
| moonlight/one_search.py:67; one search page: the “No page has the name …” line and the browser title, when nothing matches | `H18` | No page has the name “{q}”. ({q} is the text the person typed) | HP-3 · `45c45cb31c0c` · PR 288 |  |
| moonlight/one_search.py:68; one search page: the line under H18, only when the typed text looks like a question | `H19` | Moonlight looks up names. It does not answer questions. | HP-3 · `45c45cb31c0c` · PR 288 |  |
| moonlight/one_search.py:87; one search page: the kind tag on each row (H16) for disease pages | `H16 / DISEASE.tag` | Disease | HP-3 · `45c45cb31c0c` · PR 288 |  |
| moonlight/one_search.py:87; one search page: the group heading (H16) for disease pages | `H16 / DISEASE.heading` | Diseases | HP-3 · `45c45cb31c0c` · PR 288 |  |
| moonlight/one_search.py:87; fills H17's {kinds} for disease pages | `H17 / DISEASE.plural` | diseases | HP-3 · `45c45cb31c0c` · PR 288 |  |
| moonlight/one_search.py:88; one search page: the kind tag on each row (H16) for medicine pages | `H16 / MEDICINE.tag` | Medicine | HP-3 · `45c45cb31c0c` · PR 288 |  |
| moonlight/one_search.py:88; one search page: the group heading (H16) for medicine pages | `H16 / MEDICINE.heading` | Medicines | HP-3 · `45c45cb31c0c` · PR 288 |  |
| moonlight/one_search.py:88; fills H17's {kinds} for medicine pages | `H17 / MEDICINE.plural` | medicines | HP-3 · `45c45cb31c0c` · PR 288 |  |
| moonlight/one_search.py:89; one search page: the kind tag on each row (H16) for protein pages | `H16 / PROTEIN.tag` | Protein | HP-3 · `45c45cb31c0c` · PR 288 |  |
| moonlight/one_search.py:89; one search page: the group heading (H16) for protein pages | `H16 / PROTEIN.heading` | Proteins | HP-3 · `45c45cb31c0c` · PR 288 |  |
| moonlight/one_search.py:89; fills H17's {kinds} for protein pages | `H17 / PROTEIN.plural` | proteins | HP-3 · `45c45cb31c0c` · PR 288 |  |

moonlight/medicine_page.py (50)
-------------------------------

Medicine pages and the /medicines A to Z list (MED3 / MP1), plus the /medicines meta description added in CX1 and the boxed-warning line from O1. Shown when MEDICINE_PAGES_ENABLED is on. M6 is listed under Unsure: it is not drawn.

| Where | Key | Exact words | Ticket (commit, PR) | Sign or change |
| --- | --- | --- | --- | --- |
| moonlight/medicine_page.py:64; medicines A to Z pages: breadcrumb (“Medicines”) and crumb of a medicine page | `W40` | Medicines | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:65; medicine page: the kind label under the breadcrumb | `W47` | Medicine | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:66; medicine page: tile, when the approved-disease count is not 1 | `W52` | diseases it is approved for | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:67; medicine page: tile, when the approved-disease count is 1 | `M1` | disease it is approved for | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:68; medicine page: tile, when the in-trials count is not 1 | `W53` | diseases it is in trials for | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:69; medicine page: tile, when the in-trials count is 1 | `M2` | disease it is in trials for | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:70; medicine page: tile, when the protein count is not 1 | `W54` | proteins it acts on | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:71; medicine page: tile, when the protein count is 1 | `M3` | protein it acts on | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:72; medicine page: the Approved tab's opening words | `W56` | Approved in at least one country, according to the database. Nothing here says how well it works. | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:74; medicine page: Approved tab order line, when the whole list is shown | `M4` | A to Z. | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:75; medicine page: Approved tab order line, when some rows are hidden | `M5` | A to Z. Showing {k} of {n}. ({k} is how many are shown before the rest are hidden; {n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:77; medicine page: the In trials tab's opening words | `M7` | Being tested for these diseases. | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:78; medicine page: In trials tab order line, when the whole list is shown | `M8` | Highest phase first, then most trials. | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:79; medicine page: In trials tab order line, when some rows are hidden | `M9` | Highest phase first, then most trials. Showing {k} of {n}. ({k} is how many are shown before the rest are hidden; {n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:80; medicine page: a trials-tab row, when that disease has more than one trial | `W66` | {n} trials ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:81; medicine page: a trials-tab row, when that disease has one trial | `W113` | {n} trial ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:82; medicine page: the New clues tab's opening words | `W77` | Diseases whose own page lists {name} as a new clue. Connections worth reading about, never treatments. ({name} is the medicine or disease name the page is for) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:84; medicine page: a New clues row, after the disease name | `W160` | through {proteins} ({proteins} is the protein names on that clue row) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:85; medicine page: the link on a New clues row | `W161` | Read this clue on its page → | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:86; medicine page: the New clues tab, when no disease lists this medicine as a new clue | `M10` | No disease page lists {name} as a new clue. ({name} is the medicine or disease name the page is for) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:87; medicine page: “Proteins it acts on” heading | `W44` | Proteins it acts on | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:88; medicine page: the line under the proteins heading | `W68` | Medicines work by acting on proteins. Source: Open Targets. | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:89; medicine page: a protein row that is a machine of several proteins | `W69` | A machine of {n} proteins. It counts once. ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:90; medicine page: the control that shows the rest of a protein machine | `W70` | Show the {n} proteins ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:91; medicine page: the proteins section, when the database names no protein | `W114` | The database names no protein for this medicine. | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:92; medicine page: the end of a long Forms line | `M12` | and {n} more ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:93; medicine page: a withdrawal line that names the year | `W162` | Withdrawn: {where}, {year}, according to the database. ({where} is the country or region of the withdrawal; {year} is the year of the withdrawal) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:95; medicine page: a withdrawal line when the database gives no year | `W162_NO_YEAR` | Withdrawn: {where}, according to the database. ({where} is the country or region of the withdrawal) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:96; short medicine page: the “Sources:” label over the links | `W163` | Sources: | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:97; medicine not-found page: the heading, and the browser title | `W131` | Moonlight has no page for this medicine. | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:98; medicine not-found page: the line under the heading | `W132` | Moonlight shows medicines that are approved for at least one disease. | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:99; medicine page: the browser title (and the Open Graph title) | `W133` | {name}: approvals, trials and proteins ({name} is the medicine or disease name the page is for) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:101; medicine page: the meta description, when it is approved for more than one disease | `W134` | {name} is approved for {disease} and {n} more disease{s}, and in trials for {t}, according to Open Targets. Not medical advice. ({name} is the medicine or disease name the page is for; {disease} is the first approved disease name; {n} is a count; {s} is "s" when n is 2 or more, otherwise empty; {t} is the number of diseases in trials (or the trials wording)) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:103; medicine page: the meta description, when it is approved for one disease | `M13` | {name} is approved for {disease}, and in trials for {t}, according to Open Targets. Not medical advice. ({name} is the medicine or disease name the page is for; {disease} is the first approved disease name; {t} is the number of diseases in trials (or the trials wording)) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:104; medicines A to Z landing: the heading, and the landing title | `M14` | Medicines, A to Z | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:105; medicines A to Z landing: the scope line under the heading | `M15` | {n} medicines are approved for at least one disease in the database. Each has a page. ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:106; medicines A to Z landing: the link to search the medicine list | `M16` | Or search every medicine by name | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:108; medicines A to Z landing: the meta description (one of the two CX1 descriptions) | `IX_LANDING_DESCRIPTION` | Medicines, A to Z, each with the diseases it is approved for, its trials and new clues, from public research data. | CX1 · `2a047b93f58f` · PR 294 |  |
| moonlight/medicine_page.py:110; medicines letter page: the heading, and the browser title | `IX_LETTER_H1` | Medicines: {letter} ({letter} is the letter (or 0–9)) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:111; medicines letter page: the count line, when more than one medicine starts with that letter | `IX_COUNT_MANY` | {n} medicines start with {letter}. ({n} is a count; {letter} is the letter (or 0–9)) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:112; medicines letter page: the count line, when one medicine starts with that letter | `IX_COUNT_ONE` | 1 medicine starts with {letter}. ({letter} is the letter (or 0–9)) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:113; medicines 0–9 page: the count line, when more than one medicine starts with a number | `IX_COUNT_DIGITS` | {n} medicines start with a number. ({n} is a count) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:114; medicines 0–9 page: the count line, when one medicine starts with a number | `IX_COUNT_DIGITS_ONE` | 1 medicine starts with a number. | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:115; medicines search page: the search box label | `IX_SEARCH_LABEL` | Search by medicine name | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:116; medicines search page: the heading | `IX_SEARCH_H1` | Search the medicine list | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:117; medicines search page: the heading over the matches | `IX_SEARCH_FOUND` | Medicines matching “{q}” ({q} is the text the person typed) | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:118; medicines search page: the heading when nothing matches | `IX_SEARCH_NONE` | No medicine found | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:119; medicines search page: the link back to the A to Z list (built as “Back to ” + M14) | `IX_SEARCH_BACK` | Back to Medicines, A to Z | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:120; medicines search page: the browser title | `IX_SEARCH_TITLE` | Search medicines | MED3 · `dcfd5e7ed787` · PR 271 |  |
| moonlight/medicine_page.py:123; medicine page: the grey boxed-warning line, only when the medicine has a boxed-warning source link | `BOXED_WARNING_LINE` | The US label carries a boxed warning, its strongest safety warning. | O1 · `dcfd5e7ed787` · PR 271 |  |

moonlight/disease_page.py (27)
------------------------------

Disease pages (D-P words first used in P6 / D-1; the count-is-1 tile words from G15). W209 and W209_ONE were signed by Kashish on 4 Dec 2026 and are left out.

| Where | Key | Exact words | Ticket (commit, PR) | Sign or change |
| --- | --- | --- | --- | --- |
| moonlight/disease_page.py:128; disease page: “On this page” label over the table of contents | `W41` | On this page | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:129; disease page: the “How we know” line, when the page lists trials (heading + rest shown as one line) | `W50` | How we know: from the Open Targets Platform {release}, read {read}, and ClinicalTrials.gov, checked {checked}. Each fact below names its source. ({release} is the Open Targets release, for example 26.09; {read} is the short date the copy was read; {checked} is the short date the trials were checked) | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:131; disease page: the hand-corrections line under “How we know”, linking to /corrections | `W51` | Hand corrections on this page: {n}. ({n} is a count) | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:132; disease page: the line under the proteins heading | `W96` | Strongest link first. Showing {k} of {n}. Source: Open Targets. ({k} is how many are shown before the rest are hidden; {n} is a count) | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:133; disease page: the “Diseases” breadcrumb link (also the disease-index crumb) | `W104` | Diseases | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:134; disease page: the proteins heading, and the table-of-contents link to it | `W105` | Proteins most linked to it | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:135; disease page: the kind label (“Disease”) under the breadcrumb | `W106` | Disease | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:136; disease page: the Approved tile, when the count is not 1 | `W107` | medicines approved for it | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:137; disease page: the In trials tile, when the count is not 1 | `W108` | medicines in trials for it | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:138; disease page: the proteins tile, when the count is not 1 | `W109` | proteins linked to it | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:140; disease page: the Approved tile, when the count is 1 | `W107_ONE` | medicine approved for it | G15 · `c47a76cfcefa` · PR 233 |  |
| moonlight/disease_page.py:141; disease page: the In trials tile, when the count is 1 | `W108_ONE` | medicine in trials for it | G15 · `c47a76cfcefa` · PR 233 |  |
| moonlight/disease_page.py:142; disease page: the proteins tile, when the count is 1 | `W109_ONE` | protein linked to it | G15 · `c47a76cfcefa` · PR 233 |  |
| moonlight/disease_page.py:143; disease page: “Show more proteins” | `W111` | Show more proteins | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:144; disease page: the extra tile for medicines approved for a wider group | `W121` | approved for a wider group | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:145; listed disease page: the browser title, when at least one medicine is on the main Approved list | `W137` | {name}: approved medicines and trials ({name} is the medicine or disease name the page is for) | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:146; listed disease page: the meta description, when two or more medicines are on the main Approved list | `W138` | {n} medicines approved for {name} and {t} in trials, according to Open Targets and ClinicalTrials.gov. Not medical advice. ({n} is a count; {name} is the medicine or disease name the page is for; {t} is the number of diseases in trials (or the trials wording)) | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:150; disease not-found page: the heading, and the browser title | `W201` | Moonlight has no page for this disease. | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:151; unlisted disease page: the grey line under the name (and these pages are not listed on search engines) | `W202` | Moonlight has little of its own to say about {name}, so this page is not listed on search engines. ({name} is the medicine or disease name the page is for) | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:152; listed disease page: the start of the meta description when the main Approved list is empty | `W203` | No medicine is listed as approved for this exact name in Open Targets. | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:153; listed disease page: the middle of that meta description, only when some medicines are approved for a wider group | `W203_WIDER` |  {w} approved for a wider group, ({w} is how many medicines are approved for a wider group) | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:154; listed disease page: the end of that meta description (the trials count and “Not medical advice.”) | `W203_END` |  {t} in trials. Not medical advice. ({t} is the number of diseases in trials (or the trials wording)) | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:155; listed disease page: the meta description, when exactly one medicine is on the main Approved list | `W204` | 1 medicine approved for {name} and {t} in trials, according to Open Targets and ClinicalTrials.gov. Not medical advice. ({name} is the medicine or disease name the page is for; {t} is the number of diseases in trials (or the trials wording)) | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:157; listed disease page: the browser title, when the main Approved list is empty | `W205` | {name}: medicines in trials ({name} is the medicine or disease name the page is for) | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:165; disease page New clues tab: the noscript line, when scripts are off | `W206` | New clues are worked out in your browser. Scripts are turned off here, so they cannot be shown. | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:166; disease page: the breadcrumb's aria-label (heard by a screen reader) | `W207` | Breadcrumb | P6 · `b6323c6123a8` · PR 221 |  |
| moonlight/disease_page.py:167; disease page: the “How we know” line when the page lists no trials (heading + rest shown as one line) | `W208` | How we know: from the Open Targets Platform {release}, read {read}. Each fact below names its source. ({release} is the Open Targets release, for example 26.09; {read} is the short date the copy was read) | P6 · `b6323c6123a8` · PR 221 |  |

moonlight/corrections_page.py (1)
---------------------------------

The /corrections page meta description. This and IX_LANDING_DESCRIPTION in medicine_page.py are the two CX1 descriptions.

| Where | Key | Exact words | Ticket (commit, PR) | Sign or change |
| --- | --- | --- | --- | --- |
| moonlight/corrections_page.py:249; /corrections page: the meta description (one of the two CX1 descriptions) | `DESCRIPTION` | Every change Moonlight has made by hand to its data, each with its reason and source. | CX1 · `2a047b93f58f` · PR 294 |  |

moonlight/api.py (1)
--------------------

Found in the same unsigned-word search, outside MAIN's named file list. Home page link, under “Browse diseases, A to Z”, when MEDICINE_PAGES_ENABLED is on (UI1).

| Where | Key | Exact words | Ticket (commit, PR) | Sign or change |
| --- | --- | --- | --- | --- |
| moonlight/api.py:1527; home page, under “Browse diseases, A to Z”, only when MEDICINE_PAGES_ENABLED is on (the words in the link) | `BROWSE_MEDICINES_LINE` | Browse medicines, A to Z | UI1 · `9184f94170df` · PR 282 |  |

web/index.html (1)
------------------

Found in the same unsigned-word search, outside MAIN's named file list. Printed In trials tab (SNAP1), only when a list holds more than 20 medicines.

| Where | Key | Exact words | Ticket (commit, PR) | Sign or change |
| --- | --- | --- | --- | --- |
| web/index.html:2787; printed In trials tab, only when a list holds more than 20 medicines (REGISTER_TRIALS). Built in JavaScript as 'Showing the first ' + shown + ' of ' + total + ' medicines in trials.' | `trialCapWords` | Showing the first {shown} of {total} medicines in trials. ({shown} is how many medicines are printed (20); {total} is how many medicines are in the list) | SNAP1 · `a352373fcaec` · PR 278 |  |

moonlight/disease_index.py (32)
-------------------------------

Found in the same unsigned-word search, outside MAIN's named file list. Diseases A to Z and its search. The words were designed in DW3 and added to the repo by ticket IX1. The comment in the file says none of them is signed yet. S_LABEL and S_BUTTON are listed under Unsure: they may already be signed on the home page.

| Where | Key | Exact words | Ticket (commit, PR) | Sign or change |
| --- | --- | --- | --- | --- |
| moonlight/disease_index.py:47; diseases A to Z landing: the heading (and the back-link target name) | `X1` | Diseases, A to Z | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:48; diseases A to Z landing: the definition line under the heading (AWAITING KASHISH) | `X2` | A disease is something that goes wrong in the body and makes a person unwell. | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:49; diseases A to Z landing: the scope line | `X4` | {n} diseases have at least one approved medicine or one trial in the database. Each has a page. ({n} is a count) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:50; diseases A to Z landing: the second scope line (AWAITING KASHISH) | `X5` | The database also files some signs, like pain, and some operations under diseases. They are on this list too. | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:52; diseases A to Z landing: the “Pick a letter” label | `X6` | Pick a letter | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:53; diseases A to Z landing: the link to search the disease list | `X7` | Or search every disease by name | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:54; diseases letter page: the heading | `X8` | Diseases: {letter} ({letter} is the letter (or 0–9)) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:55; diseases letter page: the count line, when more than one disease starts with that letter | `X9_MANY` | {n} diseases start with {letter}. ({n} is a count; {letter} is the letter (or 0–9)) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:56; diseases letter page: the count line, when one disease starts with that letter | `X9_ONE` | 1 disease starts with {letter}. ({letter} is the letter (or 0–9)) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:57; diseases 0–9 page: the count line, when more than one disease starts with a number | `X9_DIGITS` | {n} diseases start with a number. ({n} is a count) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:58; diseases 0–9 page: the count line, when one disease starts with a number | `X9_DIGITS_ONE` | 1 disease starts with a number. | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:59; diseases letter page: the “Jump to” label over the two-letter links | `X10` | Jump to | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:60; diseases letter page: the “Top” link | `X11` | Top | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:61; diseases letter page: the “Other letters” label | `X12` | Other letters | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:62; diseases letter page: the skip link (“Skip to the list”) | `X14` | Skip to the list | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:64; diseases A to Z landing: the browser title (AWAITING KASHISH) | `X15` | Diseases A to Z: approved medicines and trials | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:65; diseases A to Z landing: the meta description | `X16` | An A to Z list of {n} diseases with at least one approved medicine or trial, according to Open Targets and ClinicalTrials.gov. Not medical advice. ({n} is a count) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:67; diseases letter page: the browser title | `X17` | Diseases starting with {letter} ({letter} is the letter (or 0–9)) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:68; diseases 0–9 page: the browser title | `X17_DIGITS` | Diseases starting with a number | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:69; diseases letter page: the meta description, when more than one disease starts with that letter | `X18` | {n} diseases starting with {letter}, from {first} to {last}. Each page lists approved medicines and trials. Not medical advice. ({n} is a count; {letter} is the letter (or 0–9); {first} is the first name on that letter's list; {last} is the last name on that letter's list) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:71; diseases letter page: the meta description, when one disease starts with that letter | `X18_ONE` | 1 disease starting with {letter}: {first}. Its page lists approved medicines and trials. Not medical advice. ({letter} is the letter (or 0–9); {first} is the first name on that letter's list) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:72; diseases 0–9 page: the meta description, when more than one disease starts with a number | `X18_DIGITS` | {n} diseases starting with a number, from {first} to {last}. Each page lists approved medicines and trials. Not medical advice. ({n} is a count; {first} is the first name on that letter's list; {last} is the last name on that letter's list) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:74; diseases 0–9 page: the meta description, when one disease starts with a number | `X18_DIGITS_ONE` | 1 disease starting with a number: {first}. Its page lists approved medicines and trials. Not medical advice. ({first} is the first name on that letter's list) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:79; diseases search page: the heading | `S_H1` | Search the disease list | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:80; diseases search page: the heading over the matches | `S_FOUND` | Diseases matching “{q}” ({q} is the text the person typed) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:81; diseases search page: the count line, when more than one match is found | `S_COUNT_MANY` | {n} found. ({n} is a count) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:82; diseases search page: the count line, when one match is found | `S_COUNT_ONE` | 1 found. | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:83; diseases search page: the line when the list is capped at the first 50 | `S_COUNT_CAPPED` | Showing the first {n}. ({n} is a count) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:84; diseases (and one-search) result row: the “also called …” line | `S_ALSO` | also called {name} ({name} is the medicine or disease name the page is for) | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:85; diseases search page: the heading when nothing matches | `S_NONE` | No disease found | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:86; diseases search page: the link back to the A to Z list (built as “Back to ” + X1) | `S_BACK` | Back to Diseases, A to Z | IX1 · `330296dc7584` · PR 253 |  |
| moonlight/disease_index.py:87; diseases search page: the browser title | `S_TITLE` | Search diseases | IX1 · `330296dc7584` · PR 253 |  |

Unsure (not in the main table)
------------------------------

These are marked unsigned in the code, but it is not clear that a reader can see them on a page.

| Where | Key | Exact words | Ticket (commit, PR) | Why unsure |
| --- | --- | --- | --- | --- |
| moonlight/medicine_page.py:76; not drawn on any page (see the top of medicine_page.py): would have named the regions | `M6_NOT_DRAWN` | Approved in: {regions} | MED3 · `dcfd5e7ed787` · PR 271 | Marked UNSIGNED, but the file says it is not drawn: the built pages keep one Source record per card, not which regulators wrote a record. The name is only assigned, never used. |
| moonlight/disease_index.py:77; diseases search page: the search box label (the same words as the home page's label in web/index.html) | `S_LABEL` | Search by disease name | IX1 · `330296dc7584` · PR 253 | The comment says this is the home page's own label, reused. The same words already appear on the home page (web/index.html). They may already be signed there. |
| moonlight/disease_index.py:78; diseases search page: the Search button (and the one-search page heading/button, already on the site as a kept word) | `S_BUTTON` | Search | IX1 · `330296dc7584` · PR 253 | The one-search module lists “Search” as a kept word already on the site. It may already be signed. |

How to redo this sheet
----------------------

After tonight's last PR is merged, in a clone of the repo run `git fetch origin` and check out `origin/main`, then:

    python3 /workspace/nb18_extract.py --repo /workspace/moonlight-hp1

The script only reads the repo. It does not commit, push or post.

