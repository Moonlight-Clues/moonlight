"""DW1.1. Draw one medicine as a flat, one-colour SVG with RDKit (build time only).

Run: python3 docs/dw1/draw_molecule.py "<SMILES>" out.svg
The SMILES comes from Moonlight's Open Targets copy (26.09, drug_molecule
"canonicalSmiles", which Open Targets takes from ChEMBL). No other source.
"""
import re
import sys

from rdkit import Chem
from rdkit.Chem import rdDepictor
from rdkit.Chem.Draw import rdMolDraw2D

TEAL = (0x2F / 255, 0x77 / 255, 0x78 / 255)


def draw(smiles: str, width: int = 280, height: int = 200) -> str:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError("SMILES does not parse")
    rdDepictor.SetPreferCoordGen(True)
    rdDepictor.Compute2DCoords(mol)
    d = rdMolDraw2D.MolDraw2DSVG(width, height)
    o = d.drawOptions()
    o.useBWAtomPalette()
    o.updateAtomPalette({i: TEAL for i in range(119)})  # one colour: no colour-coded atoms
    o.setBackgroundColour((1, 1, 1, 0))                  # see-through: the page shows behind it
    o.bondLineWidth = 2
    o.padding = 0.06
    o.addStereoAnnotation = False
    d.DrawMolecule(mol)
    d.FinishDrawing()
    svg = d.GetDrawingText()
    svg = re.sub(r"<\?xml[^>]*>\s*", "", svg)
    svg = re.sub(r"<!-- .*? -->\s*", "", svg)
    svg = svg.replace("#000000", "#2F7778")
    return svg


if __name__ == "__main__":
    out = draw(sys.argv[1])
    with open(sys.argv[2], "w") as f:
        f.write(out)
    print(sys.argv[2], len(out), "bytes")
