# Ticket 3D1: for Kashish's sheet

Nothing here is live. It is all behind PROTEIN_PAGES_ENABLED, and every word below is UNSIGNED.

## 1. The rule change (needs Kashish's signature)

On 15 Nov Kashish decided: "the page loads nothing from outside." With 3D1, one thing can:
when a visitor taps "See the shape in 3D" on a protein page, their own browser asks
AlphaFold DB at alphafold.ebi.ac.uk (EMBL-EBI) for the shape file. Before the tap, nothing
from outside is loaded, and the page is exactly as it was.

- What EBI receives: the visitor's internet address and browser, and which protein file was
  asked for (for example AF-P05067-F1-model_v6.cif). No Moonlight address is sent with it
  (the request is sent with "no-referrer"), and no cookies.
- What Moonlight sends to EBI from its own code: nothing. The image build asks AlphaFold DB's
  API about 6 sample proteins to check the version (section 3); no visitor is involved.
- The 3D drawing program (3Dmol.js 2.5.5) comes from Moonlight itself, not from another site.

Proposed line for DECISIONS.md, once signed:
"A protein page's 3D view loads the shape from AlphaFold DB (EMBL-EBI) only when the visitor
taps 'See the shape in 3D', and the line under the button says so. Before the tap the page
loads nothing from outside. (Changes the 15 Nov rule. Ticket 3D1.)"

## 2. New words (all UNSIGNED, in moonlight/shape3d_words.json)

| Where | Words |
|---|---|
| Button | See the shape in 3D |
| Line under the button | Loads the shape from AlphaFold DB (EMBL-EBI) when you tap. |
| While loading | Loading the shape from AlphaFold DB… |
| If it fails | The 3D shape could not be loaded. The drawing above is still there. |
| Title of the 3D view | {symbol}'s predicted shape in 3D |
| How to move it | Drag to turn it. Pinch or scroll to zoom. On a keyboard: arrow keys turn it, + and − zoom. |
| Key title | The colours show how sure AlphaFold is about each part: |
| Key, dark blue | Very sure (score above 90) |
| Key, light blue | Fairly sure (70 to 90) |
| Key, yellow | Not very sure (50 to 70) |
| Key, orange | Unsure: this part may be floppy (below 50) |

Not new: the credit line is the drawing's own (W156), "Shape from AlphaFold DB, EMBL-EBI.
CC BY 4.0. Picture drawn by Moonlight.", and "Close" is M18. Both are still unsigned too.

The four colours are AlphaFold DB's own standard ones (#0053D6, #65CBF3, #FFDB13, #FF7D45),
for its four standard bands (pLDDT above 90, 70 to 90, 50 to 70, below 50).

## 3. Questions for Kashish

1. TP53 and INS: the ticket asks for screenshots of their 3D view, but neither protein has
   the drawing today. They are "unlisted" proteins, and PV-1's drawings (and the UniProt ids
   the 3D view needs) exist only for listed proteins. So their pages show no drawing and no
   button. AlphaFold DB does have models for both (P04637, P01308). Showing them would be a
   new ticket (ids and drawings for unlisted proteins).
2. The ticket says 23 proteins have no AlphaFold model. The repo's own count (NB-14's list,
   tests/test_protein_pages_pp2.py) is 18. The rule works either way: no drawing, no button.
3. Decided (MAIN 9, 3D1 ruling): the view asks for the .cif only. 3Dmol.js 2.5.5 (and
   3.0.0) misreads AlphaFold's .bcif three ways: it stops on a missing part, reads the
   coordinates as text so nothing is drawn, and marks helices wrongly. The .cif is bigger
   but drawn correctly, and AlphaFold DB sends it compressed: APP 152 KB over the wire
   (704 KB unpacked), TP53 79 KB (363 KB), INS 25 KB (109 KB). The helices and strands drawn
   are the file's own records: right-handed helices as helices, strands as strands, and
   everything else (including left-handed "polyproline" helices) as a plain loop.
4. The image build now needs AlphaFold DB to answer. If EBI is down during a build, the
   build fails (the ticket's "fail loudly"), and the live site stays as it is.
