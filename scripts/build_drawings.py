"""Ticket DR1. Build the molecule drawings: one SVG per small molecule.

    python scripts/build_drawings.py build [--facts moonlight/medicine_facts.json]
                                           [--copy moonlight/moonlight_ot.sqlite]
                                           [--out moonlight/drawings] [--jobs N]
    python scripts/build_drawings.py check [--facts FILE] [--dir moonlight/drawings]
    python scripts/build_drawings.py sheet [--dir moonlight/drawings] [--out docs/dr1/sheet.html]

Source: the SMILES of each medicine in moonlight/medicine_facts.json (Open
Targets 26.09, drug_molecule, which Open Targets takes from ChEMBL). Nothing
else. The names in the titles come from Moonlight's Open Targets copy (the
drug table), written as the pages write them.

RDKit is a build-time tool only (requirements-build.txt). It lays the atoms
out in 2D and reads structures; it does not draw. The drawing itself is ours:
moonlight/drawings.py render(), the same code the site would use.

build: for each SMILES, lay it out (RDKit's own layout first, then CoordGen),
       turn it so the longest side lies flat, keep the stereo wedges, and keep
       the first layout with no quality problem (problems() below). A molecule
       with no clean layout gets NO drawing and a line in skipped.json saying
       why. Never a wrong or ugly one. Then every file is checked (below); any
       mismatch stops the build with a non-zero exit.
check: the chemistry check. Reads every SVG's own structure back (its atoms,
       bonds, wedges and places, as drawn) and confirms it is the SMILES again:
       same atoms, same bonds, same handedness. Also confirms the file is
       exactly what its record draws. Any mismatch: non-zero exit.
sheet: the contact sheet for Kashish (docs/dr1/sheet.html).
"""

import argparse
import html
import json
import math
import multiprocessing
import pathlib
import sqlite3
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rdkit import Chem, RDLogger  # noqa: E402
from rdkit.Chem import rdCoordGen, rdDepictor  # noqa: E402
from rdkit.Chem.Draw import rdMolDraw2D  # noqa: E402

from moonlight import drawings, explain  # noqa: E402
from moonlight.drawings import BOND, Atom, Bond, Drawing  # noqa: E402

RDLogger.DisableLog("rdApp.*")

FACTS = ROOT / "moonlight" / "medicine_facts.json"
COPY = ROOT / "moonlight" / "moonlight_ot.sqlite"
OUT = ROOT / "moonlight" / "drawings"
SHEET = ROOT / "docs" / "dr1" / "sheet.html"
DRAWN_TYPES = ("Small molecule", "Unknown")   # MAIN 8: "Unknown" only if it has a SMILES

# The reasons a molecule is skipped, as the skipped list says them.
# At 140 px: letters of two atoms stay this far apart, and two bonds that do not share an atom this far.
LETTER_GAP_PX = 0.75
BOND_GAP_PX = 2.5
TOO_BIG = "too large to read small"
TANGLED = "tangled"
NO_PARSE = "the SMILES could not be read"
NO_BONDS = "single atoms with no bond between them: not a molecule to draw"
NO_NAME = "the database gives it no name"
NO_STEREO = "its handedness could not be shown faithfully with wedges"


# ---- reading a drawing back into a structure -------------------------------------------

def read_back(drawing: Drawing):
    """The structure a drawing shows, rebuilt from its atoms, bonds, wedges and places alone."""
    mol = Chem.RWMol()
    for a in drawing.atoms:
        atom = Chem.Atom(a.symbol)
        atom.SetFormalCharge(a.q)
        atom.SetIsotope(a.iso)
        atom.SetNumExplicitHs(a.h)
        atom.SetNoImplicit(True)
        mol.AddAtom(atom)
    order = {1: Chem.BondType.SINGLE, 2: Chem.BondType.DOUBLE, 3: Chem.BondType.TRIPLE}
    for b in drawing.bonds:
        mol.AddBond(b.a, b.b, order[b.order])
        if b.order == 1 and b.mark in ("w", "h"):
            bond = mol.GetBondBetweenAtoms(b.a, b.b)
            bond.SetBondDir(Chem.BondDir.BEGINWEDGE if b.mark == "w" else Chem.BondDir.BEGINDASH)
    conformer = Chem.Conformer(len(drawing.atoms))
    conformer.Set3D(False)
    for i, a in enumerate(drawing.atoms):
        conformer.SetAtomPosition(i, (a.x, -a.y, 0.0))      # the screen's y grows downward
    mol.AddConformer(conformer)
    Chem.SanitizeMol(mol)
    Chem.AssignChiralTypesFromBondDirs(mol)          # handedness, from the wedges
    for bond in mol.GetBonds():
        bond.SetBondDir(Chem.BondDir.NONE)
    Chem.DetectBondStereochemistry(mol)              # double bonds: same side or opposite, from the places
    for b in drawing.bonds:
        if b.order == 2 and not b.mark.endswith("e"):
            # this double bond's shape is not part of the medicine: the drawing says nothing by it
            mol.GetBondBetweenAtoms(b.a, b.b).SetStereo(Chem.BondStereo.STEREOANY)
    Chem.AssignStereochemistry(mol, cleanIt=True, force=True)
    return Chem.RemoveHs(mol)                        # a drawn H goes back into its atom; heavy hydrogen stays


def canonical(mol) -> str:
    """One spelling per structure. Written, read and written again: RDKit then spells a ring's
    two matching handed atoms (as in tranexamic acid) the same way however they were first given."""
    return Chem.MolToSmiles(Chem.MolFromSmiles(Chem.MolToSmiles(mol)))


def matches(drawing: Drawing, smiles: str) -> bool:
    """True when the drawing, read back, is the SMILES again: same atoms, bonds and handedness."""
    source = Chem.MolFromSmiles(smiles)
    if source is None:
        return False
    try:
        return canonical(read_back(drawing)) == canonical(source)
    except Exception:
        return False


# ---- quality: rings regular, nothing overlapping ----------------------------------------

def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _seg_dist(p, a, b):
    """Distance from point p to the line a-b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    span = dx * dx + dy * dy
    t = 0.0 if span == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / span))
    return _dist(p, (a[0] + dx * t, a[1] + dy * t))


def _cross(a, b, c, d) -> bool:
    """Do the lines a-b and c-d cross?"""
    def turn(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0


def _line_hits_box(a, b, box, pad=0.5) -> bool:
    x0, y0, x1, y1 = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
    if x0 <= a[0] <= x1 and y0 <= a[1] <= y1 or x0 <= b[0] <= x1 and y0 <= b[1] <= y1:
        return True
    corners = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    return any(_cross(a, b, corners[k], corners[(k + 1) % 4]) for k in range(4))


def _boxes_overlap(a, b, gap=1.5) -> bool:
    """Do two letter boxes overlap, or come closer than a thin gap?"""
    return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap


def problems(drawing: Drawing) -> list:
    """Everything that would make this drawing hard to read. An empty list means it may be shown."""
    found = []
    atoms, bonds = drawing.atoms, drawing.bonds
    if drawing.bonds and drawings.bond_px(drawing) < drawings.MIN_BOND_PX:
        found.append(TOO_BIG)
    if drawing.height > drawing.width:
        found.append("the longest side does not lie flat")
    # Collisions are judged at the small size: a px there is this many drawing units.
    px = drawing.width / drawings.SMALL_PX
    letter_gap = max(1.5, LETTER_GAP_PX * px)
    bond_gap = max(0.3 * BOND, BOND_GAP_PX * px)
    at = [(a.x, a.y) for a in atoms]
    bonded = {frozenset((b.a, b.b)) for b in bonds}
    rings, caged = _rings(drawing)
    for b in bonds:
        # RDKit tucks a crowded atom in (a shorter bond) and draws cages in perspective: down to half is fine.
        if not 0.5 * BOND <= _dist(at[b.a], at[b.b]) <= 1.5 * BOND:
            found.append("a stretched or squeezed bond")
            break
    # atoms on top of each other, or on a bond that is not theirs
    cells = {}
    for i, p in enumerate(at):
        cells.setdefault((int(p[0] // BOND), int(p[1] // BOND)), []).append(i)
    close = False
    for (cx, cy), members in cells.items():
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in cells.get((cx + dx, cy + dy), ()):
                    for i in members:
                        if i < j and frozenset((i, j)) not in bonded and _dist(at[i], at[j]) < 0.55 * BOND:
                            close = True
    if close:
        found.append("atoms overlap")
    geometry = drawings.geometry(drawing)
    if any(end is None for end in geometry.ends.values()):
        found.append("a bond is hidden by letters")
    segments = [(k, (e[0], e[1]), (e[2], e[3])) for k, e in geometry.ends.items() if e]
    crossing = touching = False
    for n, (k, a, b) in enumerate(segments):
        ends = {bonds[k].a, bonds[k].b}
        for k2, c, d in segments[n + 1:]:
            if ends & {bonds[k2].a, bonds[k2].b}:
                continue
            if max(a[0], b[0]) < min(c[0], d[0]) - BOND or max(c[0], d[0]) < min(a[0], b[0]) - BOND:
                continue
            if _cross(a, b, c, d):
                crossing = True
            elif min(_seg_dist(a, c, d), _seg_dist(b, c, d), _seg_dist(c, a, b), _seg_dist(d, a, b)) < bond_gap:
                touching = True
    if crossing:
        found.append("bonds cross")
    if touching:
        found.append("bonds touch")
    # letters on other letters, or on a bond that is not theirs
    labels = geometry.labels
    ids = sorted(labels)
    on_letters = on_bond = False
    for n, i in enumerate(ids):
        for j in ids[n + 1:]:
            if abs(atoms[i].x - atoms[j].x) < 3 * BOND and abs(atoms[i].y - atoms[j].y) < 3 * BOND:
                if any(_boxes_overlap(r, s, letter_gap) for r in labels[i].rects + labels[i].marks
                       for s in labels[j].rects + labels[j].marks):
                    on_letters = True
        for k, a, b in segments:
            if i in (bonds[k].a, bonds[k].b):
                continue
            if any(_line_hits_box(a, b, r) for r in labels[i].rects + labels[i].marks):
                on_bond = True
    if on_letters:
        found.append("letters overlap")
    if on_bond:
        found.append("letters sit on a bond")
    # bonds leaving one atom almost on top of each other
    neighbours = [[] for _ in atoms]
    for b in bonds:
        neighbours[b.a].append(b.b)
        neighbours[b.b].append(b.a)
    for i, around in enumerate(neighbours):
        angles = sorted(math.atan2(at[j][1] - at[i][1], at[j][0] - at[i][0]) for j in around)
        if len(angles) > 1:
            gaps = [b - a for a, b in zip(angles, angles[1:])] + [angles[0] + 2 * math.pi - angles[-1]]
            if min(gaps) < math.radians(28):
                found.append("bonds leave an atom too close together")
                break
    found.extend(_ring_problems(rings, caged, at))
    return found


def _rings(drawing: Drawing):
    """(rings, caged): the smallest rings, read from the drawing's own bonds, and whether each is part of a cage.

    A cage (two rings sharing three or more atoms) is drawn in perspective: its rings cannot be regular.
    """
    mol = Chem.RWMol()
    for a in drawing.atoms:
        mol.AddAtom(Chem.Atom(0))
    for b in drawing.bonds:
        mol.AddBond(b.a, b.b, Chem.BondType.SINGLE)
    rings = [list(r) for r in Chem.GetSymmSSSR(mol)]
    sets = [set(r) for r in rings]
    caged = [any(k != n and len(sets[k] & sets[n]) > 2 for n in range(len(rings))) for k in range(len(rings))]
    return rings, caged


def _ring_problems(rings: list, cages: list, at: list) -> list:
    """Rings regular and unsquashed."""
    found = []
    for ring, caged in zip(rings, cages):
        size = len(ring)
        points = [at[i] for i in ring]
        sides = [_dist(points[k], points[(k + 1) % size]) for k in range(size)]
        area = abs(sum(points[k][0] * points[(k + 1) % size][1] - points[(k + 1) % size][0] * points[k][1]
                       for k in range(size))) / 2
        side = statistics.mean(sides)
        regular = size * side * side / (4 * math.tan(math.pi / size))
        if size <= 8 and not caged:
            if max(sides) / min(sides) > 1.12 or area < 0.9 * regular:
                found.append("a ring is not regular")
                break
        elif area < (0.45 if caged else 0.3) * regular:
            found.append("a ring is squashed")
            break
    return found


# ---- from a SMILES to a drawing -------------------------------------------------------------

def _layouts(mol):
    """The same molecule laid out in different ways, best-looking way first."""
    def native(templates):
        m = Chem.Mol(mol)
        rdDepictor.SetPreferCoordGen(False)
        rdDepictor.Compute2DCoords(m, useRingTemplates=templates)
        return m

    def coordgen():
        m = Chem.Mol(mol)
        rdCoordGen.AddCoords(m)
        rdDepictor.StraightenDepiction(m)
        return m

    yield lambda: native(True)
    yield lambda: native(False)
    if mol.GetNumAtoms() <= 80:
        yield coordgen


def _double_mark(mol, bond, at) -> str:
    """Where a double bond's second line goes: inside its ring, else toward its neighbours, else centred."""
    a, b = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
    p, q = at[a], at[b]

    def side(point):   # > 0: to the right of a -> b on the screen
        return (q[0] - p[0]) * (point[1] - p[1]) - (q[1] - p[1]) * (point[0] - p[0])

    rings = [r for r in mol.GetRingInfo().AtomRings() if a in r and b in r]
    if rings:
        ring = min(rings, key=len)
        centre = (statistics.mean(at[i][0] for i in ring), statistics.mean(at[i][1] for i in ring))
        return "r" if side(centre) > 0 else "l"
    begin, end = mol.GetAtomWithIdx(a), mol.GetAtomWithIdx(b)
    if begin.GetDegree() == 1 or end.GetDegree() == 1:
        return "c"
    score = sum((1 if side(at[n.GetIdx()]) > 0 else -1)
                for atom, other in ((begin, b), (end, a)) for n in atom.GetNeighbors() if n.GetIdx() != other)
    return "r" if score > 0 else "l"


def _to_drawing(mol, title: str, draw_h: bool = True, full_ends: bool = True) -> Drawing:
    """A laid-out molecule as a Drawing: scaled, turned flat, moved into its box.

    draw_h: draw an H at a handed atom where that reads best (ring joins), else wedge a ring bond.
    full_ends: RDKit tucks an end atom in (a short bond) to make room; put it back at full length.
    """
    mol = rdMolDraw2D.PrepareMolForDrawing(mol, kekulize=True, addChiralHs=draw_h, wedgeBonds=True, forceCoords=False)
    conformer = mol.GetConformer()
    raw = [(conformer.GetAtomPosition(i).x, -conformer.GetAtomPosition(i).y) for i in range(mol.GetNumAtoms())]
    lengths = [_dist(raw[b.GetBeginAtomIdx()], raw[b.GetEndAtomIdx()]) for b in mol.GetBonds()]
    unit = statistics.median(lengths) if lengths else 1.0
    scale = BOND / unit
    if full_ends:
        for atom in mol.GetAtoms():
            if atom.GetDegree() == 1 and atom.GetSymbol() != "H":
                i, j = atom.GetIdx(), atom.GetNeighbors()[0].GetIdx()
                length = _dist(raw[i], raw[j])
                if 0 < length < 0.9 * unit:
                    raw[i] = (raw[j][0] + (raw[i][0] - raw[j][0]) * unit / length,
                              raw[j][1] + (raw[i][1] - raw[j][1]) * unit / length)

    def atoms_at(points):
        return tuple(Atom(a.GetSymbol(), x, y, a.GetTotalNumHs(), a.GetFormalCharge(), a.GetIsotope())
                     for a, (x, y) in zip(mol.GetAtoms(), points))

    stereo_atoms = {a.GetIdx() for a in mol.GetAtoms() if a.GetChiralTag() != Chem.ChiralType.CHI_UNSPECIFIED}
    bonds = []
    scaled = [(x * scale, y * scale) for x, y in raw]
    for bond in mol.GetBonds():
        a, b = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        order = {Chem.BondType.SINGLE: 1, Chem.BondType.DOUBLE: 2, Chem.BondType.TRIPLE: 3}.get(bond.GetBondType())
        if order is None:
            raise ValueError("a bond that is not single, double or triple")
        mark = ""
        if order == 1 and bond.GetBondDir() in (Chem.BondDir.BEGINWEDGE, Chem.BondDir.BEGINDASH):
            mark = "w" if bond.GetBondDir() == Chem.BondDir.BEGINWEDGE else "h"
            if a not in stereo_atoms and b in stereo_atoms:
                a, b = b, a
        elif order == 2:
            mark = _double_mark(mol, bond, scaled)
            if bond.GetStereo() in (Chem.BondStereo.STEREOE, Chem.BondStereo.STEREOZ,
                                    Chem.BondStereo.STEREOCIS, Chem.BondStereo.STEREOTRANS):
                mark += "e"
        bonds.append(Bond(a, b, order, mark))
    bonds = tuple(bonds)

    # Turn in steps of 30 degrees (so rings keep their flat or pointed tops) to the lowest box.
    best = None
    for k in range(6):
        c, s = math.cos(math.radians(30 * k)), math.sin(math.radians(30 * k))
        turned = [(x * c - y * s, x * s + y * c) for x, y in scaled]
        trial = Drawing(title, 0, 0, atoms_at(turned), bonds)
        boxes = [r for label in drawings.geometry(trial).labels.values() for r in label.rects + label.marks]
        x0 = min([p[0] for p in turned] + [r[0] for r in boxes])
        x1 = max([p[0] for p in turned] + [r[2] for r in boxes])
        y0 = min([p[1] for p in turned] + [r[1] for r in boxes])
        y1 = max([p[1] for p in turned] + [r[3] for r in boxes])
        if best is None or (y1 - y0) < best[0] - 0.5:
            best = (y1 - y0, x1 - x0, x0, y0, turned)
    height, width, x0, y0, turned = best
    pad = drawings.PAD
    full = max(width + 2 * pad, drawings.MIN_WIDTH)
    shift_x = (full - width) / 2 - x0
    placed = [(round(x + shift_x, 1), round(y - y0 + pad, 1)) for x, y in turned]
    return Drawing(title, round(full, 1), round(height + 2 * pad, 1), atoms_at(placed), bonds)


def depict(smiles: str, name: str):
    """(drawing, "") or (None, why not)."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None or mol.GetNumAtoms() == 0:
        return None, NO_PARSE
    if mol.GetNumBonds() == 0:
        return None, NO_BONDS
    title = drawings.title_for(name)
    first_why = ""
    for make, draw_h, full_ends in ((m, h, e) for m in _layouts(mol) for h in (True, False) for e in (True, False)):
        try:
            drawing = _to_drawing(make(), title, draw_h, full_ends)
        except Exception as error:   # RDKit could not lay it out or kekulize it
            first_why = first_why or f"could not be laid out ({type(error).__name__})"
            continue
        # the file holds one decimal; judge exactly what the file will hold
        drawing = drawings.parse(drawings.render(drawing))
        found = problems(drawing)
        if TOO_BIG in found:
            first_why = first_why or TOO_BIG      # another layout may be more compact
            continue
        if not found and not matches(drawing, smiles):
            found = [NO_STEREO]
        if not found:
            return drawing, ""
        if not first_why or first_why in (NO_STEREO, TOO_BIG):
            first_why = NO_STEREO if found == [NO_STEREO] else f"{TANGLED}: " + ", ".join(found)
    return None, first_why


# ---- build and check --------------------------------------------------------------------------

def names_from_copy(copy: pathlib.Path) -> dict:
    lite = sqlite3.connect(f"file:{copy}?mode=ro", uri=True)
    try:
        return {i: explain._display(n) for i, n in lite.execute("select id, name from drug") if n}
    finally:
        lite.close()


def _one(job):
    chembl_id, smiles, name = job
    drawing, why = depict(smiles, name)
    return chembl_id, (drawings.render(drawing) if drawing else None), why


def build(facts_file: pathlib.Path, copy: pathlib.Path, out: pathlib.Path, jobs: int) -> int:
    facts = json.loads(facts_file.read_text(encoding="utf-8"))["medicines"]
    names = names_from_copy(copy)
    work = [(i, f["smiles"], names.get(i, i)) for i, f in sorted(facts.items())
            if f.get("smiles") and f.get("drugType") in DRAWN_TYPES]
    # A medicine the database gives no name (it sends the id as the name) has no page (MP2b) and no title to carry.
    skipped = {i: NO_NAME for i, _, n in work if n.upper() == i.upper()}
    work = [job for job in work if job[0] not in skipped]
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.svg"):
        old.unlink()
    size = 0
    with multiprocessing.Pool(jobs) as pool:
        for chembl_id, svg, why in pool.imap_unordered(_one, work, chunksize=20):
            if svg is None:
                skipped[chembl_id] = why
            else:
                (out / f"{chembl_id}.svg").write_bytes(svg.encode("utf-8"))
                size += len(svg.encode("utf-8"))
    skipped = dict(sorted(skipped.items(), key=lambda kv: int(kv[0][6:])))
    (out / "skipped.json").write_text(json.dumps(skipped, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    drawn = len(list(out.glob("*.svg")))
    print(f"build_drawings: {drawn + len(skipped)} SMILES, {drawn} drawn, {len(skipped)} skipped, "
          f"{size} bytes of SVG in all ({size / 1e6:.2f} MB)")
    wrong = check(out, facts)
    for line in wrong:
        print("build_drawings: MISMATCH", line)
    if wrong:
        print(f"build_drawings: STOP. {len(wrong)} drawings do not match their SMILES.")
        return 1
    print("build_drawings: chemistry check passed: every drawing reads back as its own SMILES.")
    return 0


def check(directory: pathlib.Path, facts: dict) -> list:
    """Every problem found, one line each. An empty list means every drawing is its SMILES."""
    wrong = []
    files = sorted(directory.glob("*.svg"))
    skipped = json.loads((directory / "skipped.json").read_text(encoding="utf-8"))
    for path in files:
        chembl_id = path.stem
        text = path.read_text(encoding="utf-8")
        smiles = (facts.get(chembl_id) or {}).get("smiles")
        if not smiles:
            wrong.append(f"{chembl_id}: a drawing, but no SMILES in the facts")
            continue
        if chembl_id in skipped:
            wrong.append(f"{chembl_id}: drawn and also on the skipped list")
        try:
            drawing = drawings.parse(text)
        except Exception as error:
            wrong.append(f"{chembl_id}: the file cannot be read back ({error})")
            continue
        if drawings.render(drawing) != text:
            wrong.append(f"{chembl_id}: the file is not what its own record draws")
        elif not matches(drawing, smiles):
            wrong.append(f"{chembl_id}: the drawing does not match the SMILES {smiles}")
    return wrong


# ---- the contact sheet ---------------------------------------------------------------------------

SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
# Shown first among the "30 more": DW1.1's three, then medicines many people know.
KNOWN = ("CHEMBL192", "CHEMBL628", "CHEMBL1747", "CHEMBL1431", "CHEMBL25", "CHEMBL112", "CHEMBL113", "CHEMBL521")


def _vars(colours: dict) -> str:
    return ";".join(f"{k}:{v}" for k, v in sorted(colours.items()))


def _pick(directory: pathlib.Path, facts: dict):
    """The 60 for the sheet: 10 biggest, 10 smallest, 10 with handedness, 30 more. Always the same 60."""
    parsed = {p.stem: drawings.parse(p.read_text(encoding="utf-8")) for p in sorted(directory.glob("*.svg"))}
    number = lambda i: int(i[6:])  # noqa: E731
    by_size = sorted(parsed, key=lambda i: (len(parsed[i].atoms), number(i)))
    smallest = by_size[:10]
    # the largest that pass the rule: the ones whose bonds come out shortest at 140 px
    biggest = sorted(parsed, key=lambda i: (round(drawings.bond_px(parsed[i]), 2), -len(parsed[i].atoms), number(i)))[:10]
    taken = set(smallest) | set(biggest)
    handed = sorted((i for i in parsed if i not in taken
                     and sum(b.mark in ("w", "h") for b in parsed[i].bonds) >= 3), key=number)
    handed = handed[::max(1, len(handed) // 10)][:10]
    taken |= set(handed)
    more = [i for i in KNOWN if i in parsed and i not in taken]
    rest = sorted((i for i in parsed if i not in taken and i not in more), key=number)
    more += rest[len(rest) // 44::len(rest) // 22][:30 - len(more)]
    return parsed, (("The 10 largest that pass the rule (shortest bonds at 140 px)", biggest), ("The 10 smallest", smallest),
                    ("10 with handedness (stereo wedges)", handed), ("30 more", more))


def sheet(facts_file: pathlib.Path, copy: pathlib.Path, directory: pathlib.Path, out: pathlib.Path) -> int:
    facts = json.loads(facts_file.read_text(encoding="utf-8"))["medicines"]
    names = names_from_copy(copy)
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    day, night = drawings.site_colours(page)
    parsed, groups = _pick(directory, facts)
    skipped = json.loads((directory / "skipped.json").read_text(encoding="utf-8"))
    total = sum(p.stat().st_size for p in directory.glob("*.svg"))
    esc = html.escape

    def card(i):
        figure = drawings.drawing_html(i, names[i])
        return (f'<div class="card"><p class="name"><b>{esc(names[i])}</b> <span>{i} · {len(parsed[i].atoms)} atoms · bonds {drawings.bond_px(parsed[i]):.1f} px</span></p>'
                f'<div class="pair"><div class="day">{figure}</div><div class="night">{figure}</div></div></div>')

    def large(i):
        d = parsed[i]
        figure = drawings.drawing_html(i, names[i])
        svg = figure[figure.index("<svg"):figure.index("</svg>") + 6]
        tail = figure[figure.index('<div class="mol-stage"></div>') + 29:figure.index('<button type="button" class="mol-close"')]
        inside = (f'<div class="mol large"><div class="mol-stage">{svg}</div>{tail}'
                  f'<button type="button" class="mol-close" disabled>{esc(drawings.WORDS["close"]["text"])}</button></div>')
        return (f'<div class="card wide"><p class="name"><b>{esc(names[i])}</b> <span>{i} · key: {" ".join(drawings.key_elements(d)) or "none"}</span></p>'
                f'<div class="pair"><div class="day">{inside}</div><div class="night">{inside}</div></div></div>')

    palette = drawings.palette(page)

    def contrast(a, b):
        def lum(rgb):
            return sum(w * drawings._linear(c) for w, c in zip((0.2126, 0.7152, 0.0722), rgb))
        hi, lo = sorted((lum(a), lum(b)), reverse=True)
        return (hi + 0.05) / (lo + 0.05)

    def swatches(view):
        p = palette[view]
        rows = []
        examples = {"O": "O", "N": "N", "S": "S", "halogen": "Cl", "P": "P", "other": "Na"}
        says = {"O": "oxygen", "N": "nitrogen", "S": "sulfur", "halogen": "fluorine, chlorine, bromine, iodine",
                "P": "phosphorus", "other": "every other element"}
        for group, rgb in p["dots"].items():
            seen = "".join(f'<i class="sw" title="{sight}" style="background:rgb{tuple(round(c) for c in drawings.as_seen(rgb, sight))}"></i>'
                           for sight in ("protan", "deutan", "tritan"))
            rows.append(f'<tr><td><span class="sw big" style="background:rgb{rgb};color:rgb{p["letter"]}">{examples[group]}</span></td>'
                        f'<td>{says[group]}</td><td>#{"%02X%02X%02X" % rgb}</td><td>{contrast(p["letter"], rgb):.1f} to 1</td><td>{seen}</td></tr>')
        return ('<table><tr><th>dot</th><th>for</th><th>colour</th><th>letter on dot</th><th>as seen with three kinds of colour-blind sight</th></tr>'
                + "".join(rows) + f'</table><p class="fine">Teal lines on the page: {contrast(p["line"], p["paper"]):.1f} to 1. '
                f'Letters on the page: {contrast(p["letter"], p["paper"]):.1f} to 1. The rule is at least 4.5 to 1.</p>')

    reasons = {}
    for i, why in skipped.items():
        reasons.setdefault(why.split(":")[0], []).append(i)
    words = json.loads(drawings.WORDS_FILE.read_text(encoding="utf-8"))["words"]
    elements = [w for w in words if w["key"].startswith("element-")]
    others = [w for w in words if not w["key"].startswith("element-")]
    drawn = len(parsed)
    parts = [
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">",
        "<title>DR1 contact sheet: molecule drawings</title><style>",
        f":root,.day{{{_vars(day)}}}.night{{{_vars(night)};color-scheme:dark}}",
        "body{margin:0;padding:20px;background:#F5F0E8;color:#101F31;font:400 15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}",
        "h1{font-size:26px;margin:0 0 6px}h2{font-size:19px;margin:34px 0 4px;color:#2F7778}h3{font-size:15px;margin:22px 0 8px}",
        ".safety{background:#101F31;color:#F5F0E8;padding:10px 14px;border-radius:10px;font-size:13px}",
        ".fine{font-size:12.5px;color:#566877}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:12px}",
        ".card{background:#fff;border:1px solid #D5E0E2;border-radius:12px;padding:10px;min-width:0}.card.wide{margin:0 0 12px}",
        ".name{margin:0 0 8px;font-size:13px}.name span{color:#566877;font-size:11.5px}",
        ".pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}.pair>div{background:var(--paper);color:var(--navy);border:1px solid var(--line);border-radius:10px;padding:8px;min-width:0}",
        ".mol.large{width:auto}table{border-collapse:collapse;background:#fff;font-size:13px}td,th{border:1px solid #D5E0E2;padding:5px 9px;text-align:left}",
        ".sw{display:inline-block;width:22px;height:22px;border-radius:50%;margin-right:4px;vertical-align:middle}",
        ".sw.big{width:34px;height:34px;line-height:34px;text-align:center;font-weight:600}",
        ".two{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:16px}details{background:#fff;border:1px solid #D5E0E2;border-radius:10px;padding:8px 12px;margin:8px 0}",
        "summary{cursor:pointer;font-weight:600}.skips{columns:3 260px;font-size:12px;margin:8px 0 0;padding-left:18px}",
        drawings.CSS,
        ".choose{display:grid;gap:12px}.choose-row{display:flex;flex-wrap:wrap;gap:14px;align-items:flex-end}"
        ".choose-one .day{background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:8px;box-sizing:content-box}"
        ".choose-one svg.mol-svg{display:block;width:100%;height:auto}.choose-one svg.mol-svg path{stroke-width:1.1px}.choose-one p{margin:4px 0 0}",
        "</style></head><body>",
        "<h1>DR1 contact sheet: the molecule drawings</h1>",
        f'<p class="safety">{esc(SAFETY)}</p>',
        "<p>Nothing on this sheet is live. Every drawing below is the real file from <code>moonlight/drawings/</code>, shown by the real page code "
        "(<code>moonlight/drawings.py</code>). Left box: day. Right box: night. <b>Tap any small drawing to open its large view</b> "
        "(Escape or Close shuts it).</p>",
        f"<p><b>{drawn:,}</b> molecules drawn · <b>{len(skipped):,}</b> skipped (listed at the end, with why) · "
        f"all the SVG files together: <b>{total:,} bytes</b> ({total / 1e6:.1f} MB, about {total / drawn / 1000:.1f} kB each).</p>",
        f"<p><b>The legibility rule (MAIN 8).</b> A molecule gets a drawing only if, shown {drawings.SMALL_PX} px wide, its usual bond "
        f"measures at least <b>{drawings.MIN_BOND_PX} px</b>, letters of different atoms stay {LETTER_GAP_PX} px apart and bonds that do not "
        f"share an atom stay {BOND_GAP_PX} px apart. It is measured on the finished drawing, not counted from atoms. "
        f"Shortest bond among the drawings kept: <b>{min(drawings.bond_px(d) for d in parsed.values()):.1f} px</b>. "
        "The zoom icon and the credit line sit in their own space under each drawing.</p>",
        "<h2>1. Sixty drawings at 140 px, day and night</h2>",
    ]
    for heading, ids in groups:
        parts.append(f"<h3>{esc(heading)}</h3><div class=\"grid\">" + "".join(card(i) for i in ids) + "</div>")
    # MAIN 8: the same three borderline molecules, each shown with its bonds 9, 10 and 11 px long
    def choose(i):
        figure = drawings.drawing_html(i, names[i])
        svg = figure[figure.index("<svg"):figure.index("</svg>") + 6]
        real = drawings.bond_px(parsed[i])
        cells = "".join(f'<div class="choose-one"><div class="day" style="width:{round(drawings.SMALL_PX * px / real)}px">{svg}</div>'
                        f'<p class="fine">bonds {px} px</p></div>' for px in (9, 10, 11))
        return f'<div class="card"><p class="name"><b>{esc(names[i])}</b> <span>{i} · {len(parsed[i].atoms)} atoms</span></p><div class="choose-row">{cells}</div></div>'

    def dropped(px):
        return sum(drawings.bond_px(d) < px for d in parsed.values())

    parts.append("<h3>Choosing the cut-off by eye: 9, 10 or 11</h3><p class=\"fine\">These three molecules sit right at today's cut-off "
                 f"({drawings.MIN_BOND_PX} px). Each is shown three times: as it is now (bonds 9 px), and enlarged until its bonds are 10 px "
                 "and 11 px. So the left picture is the hardest-to-read drawing the site keeps with a cut-off of 9, the middle one with 10, "
                 "the right one with 11. The page's small drawing is always 140 px wide, so a higher cut-off does not make these three bigger: "
                 f"it removes them. A cut-off of 10 would remove {dropped(10):,} of the {drawn:,} drawings; 11 would remove {dropped(11):,}.</p>"
                 '<div class="choose">' + "".join(choose(i) for i in groups[0][1][:3]) + "</div>")
    ten = [i for i in ("CHEMBL192", "CHEMBL628", "CHEMBL25", "CHEMBL113") if i in parsed]
    spread = groups[2][1][:3] + groups[0][1][:2] + groups[1][1][:1]
    ten = (ten + [i for i in spread if i not in ten])[:10]
    parts.append("<h2>2. Ten molecules in the large view</h2><p class=\"fine\">This is what opens when the small drawing is tapped: "
                 "the same drawing at full width, a gentle coloured dot behind each letter, the key for this molecule only, "
                 "and the carbon line.</p>" + "".join(large(i) for i in ten))
    parts.append("<h2>3. The palette</h2><p class=\"fine\">Each dot is one colour mixed into the page's own paper colour, so night needs no "
                 "second list. Sulfur is the site's gold and the halogens the site's teal; the other four were chosen by calculation "
                 "so every pair stays clearly apart, also for colour-blind readers. The letter is always shown, so colour is "
                 "never the only signal.</p><div class=\"two\"><div><h3>Day</h3>" + swatches("day")
                 + "</div><div><h3>Night</h3>" + swatches("night") + "</div></div>")
    parts.append("<h2>4. New words (all unsigned)</h2><table><tr><th>number</th><th>word</th></tr>"
                 + "".join(f"<tr><td>{w['n'] or 'from DW1.1'}</td><td>{esc(w['text'])}</td></tr>" for w in others)
                 + f"<tr><td>{elements[0]['n']} to {elements[-1]['n']}</td><td>the element names: "
                 + ", ".join(f"{w['key'][8:]} {esc(w['text'])}" for w in elements) + "</td></tr></table>")
    parts.append(f"<h2>5. Skipped: {len(skipped):,} molecules with no drawing</h2><p class=\"fine\">A molecule with no clean drawing "
                 "gets none: the spot on its page stays empty. Never a wrong or ugly one.</p>")
    for why, ids in sorted(reasons.items(), key=lambda kv: -len(kv[1])):
        items = "".join(f"<li>{esc(names.get(i, i))} ({i})" + (f": {esc(skipped[i].split(': ', 1)[1])}" if ": " in skipped[i] else "") + "</li>"
                        for i in ids)
        parts.append(f"<details><summary>{esc(why)}: {len(ids):,}</summary><ol class=\"skips\">{items}</ol></details>")
    parts.append(f"<script>{drawings.JS}</script></body></html>\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts), encoding="utf-8")
    print(f"build_drawings: sheet written to {out} ({out.stat().st_size:,} bytes); {drawn} drawn, {len(skipped)} skipped, {total:,} bytes of SVG")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("--facts", type=pathlib.Path, default=FACTS)
    b.add_argument("--copy", type=pathlib.Path, default=COPY)
    b.add_argument("--out", type=pathlib.Path, default=OUT)
    b.add_argument("--jobs", type=int, default=max(1, (multiprocessing.cpu_count() or 2) - 1))
    c = sub.add_parser("check")
    c.add_argument("--facts", type=pathlib.Path, default=FACTS)
    c.add_argument("--dir", type=pathlib.Path, default=OUT)
    s = sub.add_parser("sheet")
    s.add_argument("--facts", type=pathlib.Path, default=FACTS)
    s.add_argument("--copy", type=pathlib.Path, default=COPY)
    s.add_argument("--dir", type=pathlib.Path, default=OUT)
    s.add_argument("--out", type=pathlib.Path, default=SHEET)
    args = parser.parse_args(argv)
    if args.command == "build":
        return build(args.facts, args.copy, args.out, args.jobs)
    if args.command == "check":
        facts = json.loads(args.facts.read_text(encoding="utf-8"))["medicines"]
        wrong = check(args.dir, facts)
        for line in wrong:
            print("build_drawings: MISMATCH", line)
        count = len(list(args.dir.glob("*.svg")))
        print(f"build_drawings: checked {count} drawings, {len(wrong)} wrong.")
        return 1 if wrong else 0
    return sheet(args.facts, args.copy, args.dir, args.out)


if __name__ == "__main__":
    sys.exit(main())
