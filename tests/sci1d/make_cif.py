"""Ticket SCI1d. Writes fixtures/sci1d/AF-P04626-CA-v6.cif, the .cif the browser test hands to the 3D view
for ERBB2 in place of the network.

AlphaFold DB's own file cannot be saved from an agent session (its host is refused), so this one is made from
Moonlight's pinned copy of AlphaFold's ERBB2 backbone, moonlight/protein_shapes/P04626.csv.gz (NB-1's file, made
from AF-P04626-F1-model_v6): one CA atom per amino acid, 1 to 1255, with AlphaFold's own coordinates and its
confidence (pLDDT) as the B factor, which is where the view reads it. Each amino acid also gets one O atom placed by
this script, 1.24 A off its CA, only so that 3Dmol.js can lay the cartoon flat (it draws no cartoon from CA atoms
alone); its position is not AlphaFold's. The residue name is UNK: NB-1's file does
not keep it. No helix records, so the view draws it all as loops.

    python tests/sci1d/make_cif.py
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from moonlight import protein_shape  # noqa: E402

ACC = "P04626"
OUT = ROOT / "fixtures" / "sci1d" / f"AF-{ACC}-CA-v6.cif"
COLUMNS = ("group_PDB", "id", "type_symbol", "label_atom_id", "label_alt_id", "label_comp_id", "label_asym_id",
           "label_entity_id", "label_seq_id", "pdbx_PDB_ins_code", "Cartn_x", "Cartn_y", "Cartn_z", "occupancy",
           "B_iso_or_equiv", "pdbx_formal_charge", "auth_seq_id", "auth_comp_id", "auth_asym_id", "auth_atom_id",
           "pdbx_PDB_model_num")


def text() -> str:
    rows = protein_shape.load(ACC)
    assert rows, ACC
    lines = [f"data_AF-{ACC}-CA", "#", f"_entry.id AF-{ACC}-CA", "#", "loop_"]
    lines += [f"_atom_site.{c}" for c in COLUMNS]
    n = 0
    for k, (residue, x, y, z, plddt) in enumerate(rows):
        n += 1
        lines.append(f"ATOM {n} C CA . UNK A 1 {residue} ? {x:.3f} {y:.3f} {z:.3f} 1.00 {plddt:.2f} ? "
                     f"{residue} UNK A CA 1")
        # A placed O, so 3Dmol.js can lay the cartoon flat: 1.24 A from the CA, across the turn from the CA before
        # to the CA after. Not AlphaFold's position: only a plane for the ribbon.
        before, after = rows[max(k - 1, 0)], rows[min(k + 1, len(rows) - 1)]
        bend = [2 * c - b - a for c, b, a in zip((x, y, z), before[1:4], after[1:4])]
        size = sum(v * v for v in bend) ** 0.5 or 1.0
        ox, oy, oz = (c + 1.24 * v / size for c, v in zip((x, y, z), bend))
        n += 1
        lines.append(f"ATOM {n} O O . UNK A 1 {residue} ? {ox:.3f} {oy:.3f} {oz:.3f} 1.00 {plddt:.2f} ? "
                     f"{residue} UNK A O 1")
    return "\n".join(lines + ["#", ""])


if __name__ == "__main__":
    OUT.write_text(text(), encoding="utf-8")
    print(OUT, OUT.stat().st_size)
