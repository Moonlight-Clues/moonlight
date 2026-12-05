"""Ticket DR1. The molecule drawings for medicine pages.

Nothing here is live: no page calls this until MED3's switch is on, and the
words below are unsigned until Kashish signs them.

One file per medicine, moonlight/drawings/<ChEMBL id>.svg, made at build time
by scripts/build_drawings.py (RDKit lays the atoms out; RDKit is a build tool
only). This module needs the standard library only. It does five things:

1. render(drawing): the one way a drawing becomes SVG. Our own style, from
   DW1.1: one line weight, round joins, no background, no fixed size, and the
   site's teal through the CSS variable --teal-text, so night view recolours
   it. A corner with no letter is a carbon atom.
2. parse(svg): reads a file back. Each file carries its own structure (the
   data-mol attribute: every atom with its place, every bond). render(parse(f))
   is f again, byte for byte, so the picture is exactly what the record says,
   and the build's chemistry check compares that record with the SMILES.
3. drawing_html(id, name), CSS and JS: the markup for the medicine page's
   drawing spot, with the large view (a <dialog>: no new address, keyboard,
   Escape or Close; with scripts off the small drawing simply stays).
4. draw_plan(drawing) (ticket DR3): the first time the large view opens, the
   drawing traces itself in, bond by bond like a pen, then the letters and dots
   fade in, then the key. CSS does the moving (stroke-dasharray); the server
   writes the timing on the <dialog>, and JS only splits the copied drawing into
   one path per piece of line and starts or stops it. The small drawing never moves.
5. mark_spots(drawing) (ticket DR4): in the large view a reader taps an atom's
   letter or dot, or its row in the key, and every atom of that element is
   ringed, with one line under the drawing: the element's name and one fact
   (element_facts.json, unsigned). The server writes where each ring goes on
   the <dialog>; the JS turns the key's rows into buttons and adds the line, so
   with scripts off the large view is exactly as before.

The record, inside data-mol: atoms, then "|", then bonds, each list joined by ";".
    atom   "N 61.2 40.5 h1 q1 i15"  letter, x, y, then only when not zero:
           h = hydrogens written beside the letter, q = charge, i = isotope
    bond   "3 4 2 l"   first atom, second atom (counted from 0), 1/2/3 lines,
           then a mark: w = solid wedge and h = hashed wedge (narrow end at the
           first atom); l, r, c = where a double bond's second line goes (left,
           right, centred); a second letter e on a double bond means its
           shape (same side or opposite sides) is part of the medicine.
"""

import collections
import html
import json
import math
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
DIR = HERE / "drawings"
WORDS_FILE = HERE / "drawing_words.json"
FACTS_FILE = HERE / "element_facts.json"

BOND = 24.0            # one bond, in drawing units
FONT = 14.0            # letter size
SMALL = 10.0           # the little numbers and charges
PAD = 12.0             # empty edge around the molecule
MIN_WIDTH = 7 * BOND   # a tiny molecule is not blown up to fill the box
# The legibility rule (MAIN 8, 4 Dec). A molecule gets a small drawing only if,
# shown SMALL_PX wide, its usual bond is at least MIN_BOND_PX long. It is
# measured on the finished drawing (bond_px below), never guessed from the atom
# count. At 9 px a letter is 5 px tall and a double bond's two lines are 1.7 px apart.
SMALL_PX = 140
MIN_BOND_PX = 9
# DS1 (MAIN 8, 5 Dec, Q1). On a phone (390 px and below) the drawing sits beside the title at PHONE_PX
# when its usual bond is still MIN_BOND_PX or longer at that size, otherwise at SMALL_PX. Two sizes only,
# decided per drawing from its own stored record, so the 9 px rule holds on every screen.
PHONE_PX = 112
DOUBLE = 0.19 * BOND   # gap between a double bond's two lines
WEDGE = 0.12 * BOND    # half the wide end of a wedge
DOT = 0.4 * BOND       # the coloured dot's radius (large view)

Atom = collections.namedtuple("Atom", "symbol x y h q iso")
Bond = collections.namedtuple("Bond", "a b order mark")
Drawing = collections.namedtuple("Drawing", "title width height atoms bonds")

_SVG_OPEN = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" class="mol-svg" data-mol="{mol}" '
             'style="color:var(--teal-text,#2F7778)" fill="none" stroke="currentColor" stroke-width="1.5" '
             'stroke-linecap="round" stroke-linejoin="round">')
_OPEN_RE = re.compile(r'^<svg xmlns="http://www\.w3\.org/2000/svg" viewBox="0 0 (\S+) (\S+)" role="img" '
                      r'class="mol-svg" data-mol="([^"]*)" [^>]*>\n<title>(.*?)</title>\n')


def _n(value: float) -> str:
    """12.0 -> "12", 12.34 -> "12.3". One decimal is a seventh of a pixel at full width."""
    text = f"{value:.1f}"
    if text.endswith(".0"):
        text = text[:-2]
    return "0" if text == "-0" else text


def bond_px(drawing) -> float:
    """How long this drawing's usual (median) bond is, in px, when the drawing is shown SMALL_PX wide."""
    lengths = sorted(math.hypot(drawing.atoms[b.a].x - drawing.atoms[b.b].x, drawing.atoms[b.a].y - drawing.atoms[b.b].y)
                     for b in drawing.bonds)
    if not lengths:
        return 0.0
    middle = len(lengths) // 2
    median = lengths[middle] if len(lengths) % 2 else (lengths[middle - 1] + lengths[middle]) / 2
    return median * SMALL_PX / drawing.width


def phone_px(drawing) -> int:
    """The drawing's width on a phone: PHONE_PX if its bonds stay MIN_BOND_PX long there, else SMALL_PX."""
    return PHONE_PX if bond_px(drawing) * PHONE_PX / SMALL_PX >= MIN_BOND_PX else SMALL_PX


# ---- the record ---------------------------------------------------------------------

def record(drawing: Drawing) -> str:
    atoms = []
    for a in drawing.atoms:
        part = f"{a.symbol} {_n(a.x)} {_n(a.y)}"
        if a.h:
            part += f" h{a.h}"
        if a.q:
            part += f" q{a.q}"
        if a.iso:
            part += f" i{a.iso}"
        atoms.append(part)
    bonds = [f"{b.a} {b.b} {b.order}" + (f" {b.mark}" if b.mark else "") for b in drawing.bonds]
    return ";".join(atoms) + "|" + ";".join(bonds)


def parse(svg: str) -> Drawing:
    """Read a drawing file back: its title, its size and its own structure record."""
    found = _OPEN_RE.match(svg)
    if not found:
        raise ValueError("not a Moonlight molecule drawing")
    width, height, mol, title = found.groups()
    atom_part, _, bond_part = mol.partition("|")
    atoms = []
    for text in atom_part.split(";"):
        bits = text.split(" ")
        extra = {b[0]: int(b[1:]) for b in bits[3:]}
        atoms.append(Atom(bits[0], float(bits[1]), float(bits[2]), extra.get("h", 0), extra.get("q", 0), extra.get("i", 0)))
    bonds = []
    for text in filter(None, bond_part.split(";")):
        bits = text.split(" ")
        bonds.append(Bond(int(bits[0]), int(bits[1]), int(bits[2]), bits[3] if len(bits) > 3 else ""))
    return Drawing(html.unescape(title), float(width), float(height), tuple(atoms), tuple(bonds))


# ---- letters -------------------------------------------------------------------------

def letter(atom: Atom) -> str:
    """The letter drawn for an atom. Heavy hydrogen (deuterium) is written D."""
    if atom.symbol == "H" and atom.iso == 2:
        return "D"
    return atom.symbol


def _degrees(drawing: Drawing) -> list:
    degree = [0] * len(drawing.atoms)
    for b in drawing.bonds:
        degree[b.a] += 1
        degree[b.b] += 1
    return degree


def is_lettered(atom: Atom, degree: int) -> bool:
    """A carbon is a bare corner unless it stands alone or carries a charge or an isotope."""
    return atom.symbol != "C" or degree == 0 or bool(atom.q) or bool(atom.iso)


def has_dot(atom: Atom) -> bool:
    """Every atom that is not carbon gets a dot in the large view."""
    return atom.symbol != "C"


_WIDE = {"M": 0.86, "W": 0.92, "m": 0.84, "w": 0.76, "I": 0.3, "l": 0.26, "i": 0.26, "+": 0.6, "−": 0.6}


def _text_width(text: str, size: float) -> float:
    """A fair guess at a word's width in the system font. Only used to keep lines off letters."""
    total = 0.0
    for ch in text:
        total += _WIDE.get(ch, 0.68 if ch.isupper() else 0.56)
    return total * size


def _charge_text(q: int) -> str:
    sign = "+" if q > 0 else "−"
    return (str(abs(q)) if abs(q) > 1 else "") + sign


def _h_side(atom_index: int, drawing: Drawing, neighbours: list) -> str:
    """Where the H goes: r (NH2), l (H2N), u or d (above or below, for a ring's NH)."""
    a = drawing.atoms[atom_index]
    vectors = []
    for other in neighbours[atom_index]:
        o = drawing.atoms[other]
        length = math.hypot(o.x - a.x, o.y - a.y) or 1.0
        vectors.append(((o.x - a.x) / length, (o.y - a.y) / length))
    if not vectors:
        return "l" if a.symbol in ("O", "S", "F", "Cl", "Br", "I") else "r"   # H2O, HCl; but NH3, CH4
    if len(vectors) == 1:
        return "l" if vectors[0][0] > 0.25 else "r"
    best, best_room = "r", -1.0
    for side, (dx, dy) in (("r", (1, 0)), ("l", (-1, 0)), ("u", (0, -1)), ("d", (0, 1))):
        room = min(math.acos(max(-1.0, min(1.0, dx * vx + dy * vy))) for vx, vy in vectors)
        if room > best_room + 1e-6:
            best, best_room = side, room
    return best


# texts: (x, y, anchor, markup). rects: the letters' boxes (x0, y0, x1, y1), which the atom's own lines keep
# off. marks: the boxes of the small raised charge and isotope, which only other atoms' lines must keep off.
Label = collections.namedtuple("Label", "texts rects marks")


def _label(atom_index: int, drawing: Drawing, neighbours: list) -> Label:
    a = drawing.atoms[atom_index]
    name = letter(a)
    iso = a.iso if name != "D" else 0
    half = _text_width(name, FONT) / 2
    top, bottom = a.y - 0.36 * FONT, a.y + 0.36 * FONT      # a capital letter's height
    base = a.y + 0.36 * FONT
    texts = [(a.x, base, "", html.escape(name))]
    rects = [(a.x - half, top, a.x + half, bottom)]
    right, left = a.x + half, a.x - half
    if a.h:
        count = str(a.h) if a.h > 1 else ""
        sub = f'<tspan dy="3" font-size="{_n(SMALL)}">{count}</tspan>' if count else ""
        width = _text_width("H", FONT) + _text_width(count, SMALL)
        side = _h_side(atom_index, drawing, neighbours)
        if side == "r":
            texts.append((right + 0.5, base, "start", "H" + sub))
            rects.append((right, top, right + 0.5 + width, bottom + (3 if count else 0)))
            right += 0.5 + width
        elif side == "l":
            texts.append((left - 0.5, base, "end", "H" + sub))
            rects.append((left - 0.5 - width, top, left, bottom + (3 if count else 0)))
            left -= 0.5 + width
        else:
            shift = -0.98 * FONT if side == "u" else 0.98 * FONT
            texts.append((a.x, base + shift, "", "H" + sub))
            rects.append((a.x - width / 2, top + shift, a.x + width / 2, bottom + shift + (3 if count else 0)))
    marks = []
    if a.q:
        # The charge sits up and to the right, unless one of the atom's own bonds runs through
        # that spot and the spot up and to the left is free.
        text = _charge_text(a.q)
        width = _text_width(text, SMALL)
        at_right = (right, top - 0.4 * FONT, right + 0.5 + width, a.y - 0.1 * FONT)
        at_left = (left - 0.5 - width, top - 0.4 * FONT, left, a.y - 0.1 * FONT)

        def crossed(box):
            for other in neighbours[atom_index]:
                o = drawing.atoms[other]
                for step in range(1, 9):       # walk the first part of the bond
                    x, y = a.x + (o.x - a.x) * step / 12, a.y + (o.y - a.y) * step / 12
                    if box[0] - 1 <= x <= box[2] + 1 and box[1] - 1 <= y <= box[3] + 1:
                        return True
            return False

        if crossed(at_right) and not crossed(at_left) and not iso and left == a.x - half:
            texts.append((left - 0.5, base - 0.45 * FONT, "end", f'<tspan font-size="{_n(SMALL)}">{text}</tspan>'))
            marks.append(at_left)
        else:
            texts.append((right + 0.5, base - 0.45 * FONT, "start", f'<tspan font-size="{_n(SMALL)}">{text}</tspan>'))
            marks.append(at_right)
    if iso:
        width = _text_width(str(iso), SMALL)
        texts.append((left - 0.5, base - 0.45 * FONT, "end", f'<tspan font-size="{_n(SMALL)}">{iso}</tspan>'))
        marks.append((left - 0.5 - width, top - 0.3 * FONT, left, a.y))
    return Label(texts, rects, marks)


# ---- lines ---------------------------------------------------------------------------

def _leave(point, toward, rects, pad=1.4):
    """Start of a line from a lettered atom: the first spot outside its letters, going toward the other end."""
    px, py = point
    dx, dy = toward[0] - px, toward[1] - py
    start = 0.0
    spans = []
    for x0, y0, x1, y1 in rects:
        t0, t1 = 0.0, 1.0
        hit = True
        for p, d, lo, hi in ((px, dx, x0 - pad, x1 + pad), (py, dy, y0 - pad, y1 + pad)):
            if abs(d) < 1e-9:
                if p < lo or p > hi:
                    hit = False
                continue
            ta, tb = (lo - p) / d, (hi - p) / d
            if ta > tb:
                ta, tb = tb, ta
            t0, t1 = max(t0, ta), min(t1, tb)
        if hit and t0 < t1:
            spans.append((t0, t1))
    for t0, t1 in sorted(spans):
        if t0 <= start + 0.08:
            start = max(start, t1)
    return start


Geometry = collections.namedtuple("Geometry", "labels lines wedges ends")


def geometry(drawing: Drawing) -> Geometry:
    """Everything that is drawn, as numbers: used by render, and by the build's overlap checks.

    labels: {atom index: Label}; lines: [(bond index, x1, y1, x2, y2)];
    wedges: [(bond index, points)]; ends: {bond index: (x1, y1, x2, y2)} the main line after trimming.
    """
    atoms = drawing.atoms
    neighbours = [[] for _ in atoms]
    for b in drawing.bonds:
        neighbours[b.a].append(b.b)
        neighbours[b.b].append(b.a)
    degree = [len(n) for n in neighbours]
    labels = {i: _label(i, drawing, neighbours) for i, a in enumerate(atoms) if is_lettered(a, degree[i])}
    lines, wedges, ends = [], [], {}

    def trimmed(i, j, p, q):
        """The line p-q (atom i to atom j, maybe moved sideways), kept off both atoms' letters."""
        t0 = _leave(p, q, labels[i].rects) if i in labels else 0.0
        t1 = _leave(q, p, labels[j].rects) if j in labels else 0.0
        if (1 - t0 - t1) * math.hypot(q[0] - p[0], q[1] - p[1]) < 0.22 * BOND:
            return None
        return (p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0,
                q[0] + (p[0] - q[0]) * t1, q[1] + (p[1] - q[1]) * t1)

    for k, b in enumerate(drawing.bonds):
        p, q = (atoms[b.a].x, atoms[b.a].y), (atoms[b.b].x, atoms[b.b].y)
        length = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
        ux, uy = (q[0] - p[0]) / length, (q[1] - p[1]) / length
        nx, ny = -uy, ux                      # to the right of p -> q on the screen (y grows downward)
        main = trimmed(b.a, b.b, p, q)
        ends[k] = main
        if main is None:
            continue

        def moved(off, inset_a=0.0, inset_b=0.0):
            p2 = (p[0] + nx * off + ux * inset_a, p[1] + ny * off + uy * inset_a)
            q2 = (q[0] + nx * off - ux * inset_b, q[1] + ny * off - uy * inset_b)
            return trimmed(b.a, b.b, p2, q2)

        mark = b.mark[:1]
        if b.order == 1 and mark in ("w", "h"):
            x1, y1, x2, y2 = main
            if mark == "w":
                wedges.append((k, ((x1, y1), (x2 + nx * WEDGE, y2 + ny * WEDGE), (x2 - nx * WEDGE, y2 - ny * WEDGE))))
            else:
                steps = max(3, int(round(math.hypot(x2 - x1, y2 - y1) / (0.16 * BOND))))
                for s in range(steps):
                    t = (s + 0.6) / steps
                    cx, cy, half = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, WEDGE * t
                    lines.append((k, cx + nx * half, cy + ny * half, cx - nx * half, cy - ny * half))
        elif b.order == 2 and mark in ("l", "r"):
            lines.append((k,) + main)
            off = DOUBLE if mark == "r" else -DOUBLE
            inset_a = 0.0 if b.a in labels or degree[b.a] == 1 else 0.15 * BOND
            inset_b = 0.0 if b.b in labels or degree[b.b] == 1 else 0.15 * BOND
            second = moved(off, inset_a, inset_b)
            if second:
                lines.append((k,) + second)
        elif b.order == 2:
            for off in (DOUBLE / 2, -DOUBLE / 2):
                side = moved(off)
                if side:
                    lines.append((k,) + side)
        elif b.order == 3:
            lines.append((k,) + main)
            for off in (DOUBLE, -DOUBLE):
                side = moved(off)
                if side:
                    lines.append((k,) + side)
        else:
            lines.append((k,) + main)
    return Geometry(labels, lines, wedges, ends)


def render(drawing: Drawing) -> str:
    """The drawing as SVG text. The only place a drawing is turned into SVG."""
    g = geometry(drawing)
    out = [_SVG_OPEN.format(w=_n(drawing.width), h=_n(drawing.height), mol=html.escape(record(drawing), quote=True)),
           f"<title>{html.escape(drawing.title, quote=False)}</title>"]
    dots = [f'<circle class="d-{html.escape(letter(a))}" cx="{_n(a.x)}" cy="{_n(a.y)}" r="{_n(DOT)}"/>'
            for a in drawing.atoms if has_dot(a)]
    if dots:
        out.append('<g class="mol-dots" display="none" stroke="none">' + "".join(dots) + "</g>")
    if g.lines:
        d = "".join(f"M{_n(x1)} {_n(y1)}L{_n(x2)} {_n(y2)}" for _, x1, y1, x2, y2 in g.lines)
        out.append(f'<path vector-effect="non-scaling-stroke" d="{d}"/>')
    if g.wedges:
        d = "".join("M" + "L".join(f"{_n(x)} {_n(y)}" for x, y in points) + "Z" for _, points in g.wedges)
        out.append(f'<path vector-effect="non-scaling-stroke" fill="currentColor" d="{d}"/>')
    texts = []
    for i in sorted(g.labels):
        for x, y, anchor, markup in g.labels[i].texts:
            where = f' text-anchor="{anchor}"' if anchor else ""
            texts.append(f'<text x="{_n(x)}" y="{_n(y)}"{where}>{markup}</text>')
    if texts:
        out.append(f'<g class="mol-letters" fill="currentColor" stroke="none" font-family="system-ui,-apple-system,Segoe UI,sans-serif" '
                   f'font-size="{_n(FONT)}" font-weight="600" text-anchor="middle">' + "".join(texts) + "</g>")
    out.append("</svg>\n")
    return "\n".join(out)


# ---- words and the key ----------------------------------------------------------------

def _load_words() -> dict:
    if not WORDS_FILE.is_file():
        return {}
    return {w["key"]: w for w in json.loads(WORDS_FILE.read_text(encoding="utf-8"))["words"]}


WORDS = _load_words()

# The key's order: the three a reader meets most, the salt-makers, then the rest A to Z.
_KEY_FIRST = ("O", "N", "S", "F", "Cl", "Br", "I", "P")


def key_elements(drawing: Drawing) -> list:
    """The letters in the large view's key: only the letters this drawing shows, carbon aside."""
    seen = {letter(a) for a in drawing.atoms if has_dot(a)}
    degree = _degrees(drawing)
    if any(a.h and is_lettered(a, degree[i]) for i, a in enumerate(drawing.atoms)):
        seen.add("H")   # MAIN 8: the H written in OH or NH is a letter the reader sees
    return [e for e in _KEY_FIRST if e in seen] + sorted(seen - set(_KEY_FIRST))


def title_for(name: str) -> str:
    return WORDS["title"]["text"].format(name=name)


# ---- tap an atom (DR4) ------------------------------------------------------------------

def _load_facts() -> dict:
    if not FACTS_FILE.is_file():
        return {}
    return {f["element"]: f for f in json.loads(FACTS_FILE.read_text(encoding="utf-8"))["facts"]}


FACTS = _load_facts()
RING = DOT + 2.4         # a ring around a dotted atom, just outside its dot
RING_SMALL = 0.3 * BOND  # around a corner or a written H: well short of the next corner


def element_name(element: str) -> str:
    """DR1's word for the element; carbon, which DR1 never names, from element_facts.json."""
    word = WORDS.get("element-" + element)
    return word["text"] if word else FACTS[element]["name"]


def mark_spots(drawing: Drawing) -> "collections.OrderedDict":
    """Where the rings go, by element, in the key's order with carbon last.

    {element: [(x, y, r, tapped)]}. Every atom of the element, at its own place;
    the H written beside an atom (OH, NH) at that H's letters. tapped is False only
    for a bare corner: carbon is reached from the key.
    """
    g = geometry(drawing)
    degree = _degrees(drawing)
    found = collections.defaultdict(list)
    for i, a in enumerate(drawing.atoms):
        lettered = is_lettered(a, degree[i])
        found[letter(a)].append((a.x, a.y, RING if has_dot(a) else RING_SMALL, lettered))
        if a.h and lettered:
            x0, y0, x1, y1 = g.labels[i].rects[1]
            found["H"].append(((x0 + x1) / 2, (y0 + y1) / 2, RING_SMALL, True))
    order = [e for e in key_elements(drawing) if e in found] + sorted(set(found) - set(key_elements(drawing)) - {"C"})
    if "C" in found:
        order.append("C")
    return collections.OrderedDict((e, found[e]) for e in order)


def _marks_attr(spots) -> str:
    return ";".join(e + ":" + ",".join(f"{_n(x)} {_n(y)} {_n(r)}" + (" t" if tapped else "") for x, y, r, tapped in where)
                    for e, where in spots.items())


def _facts_attr(spots) -> str:
    facts = {e: [element_name(e).capitalize(), FACTS[e]["fact"]] for e in spots if e in FACTS}
    return json.dumps(facts, ensure_ascii=False, separators=(",", ":"))


# ---- drawing itself in (DR3) ------------------------------------------------------------

DRAW_MIN, DRAW_MAX = 1500, 2500     # ms, the whole drawing-in, smallest to largest molecule
DRAW_PER_BOND = 15                  # ms more for each bond, between those two
STROKE = 380                        # ms one bond takes to draw


def bond_order(drawing: Drawing) -> list:
    """The bonds in the order a pen would draw them.

    It starts at the leftmost atom and goes as deep as it can (so a ring is drawn
    round, one side after another); a bond back to an atom already reached is drawn
    as soon as the pen stands at its end. So every bond touches something already
    drawn, except the first bond of a second piece (a salt), which starts fresh.
    """
    atoms = drawing.atoms
    touching = [[] for _ in atoms]
    for k, b in enumerate(drawing.bonds):
        touching[b.a].append(k)
        touching[b.b].append(k)
    order, done, reached = [], set(), set()
    starts = sorted((i for i in range(len(atoms)) if touching[i]), key=lambda i: (atoms[i].x, atoms[i].y, i))
    for start in starts:
        if start in reached:
            continue
        reached.add(start)
        stack = [(start, iter(touching[start]))]
        while stack:
            here, bonds = stack[-1]
            for k in bonds:
                if k in done:
                    continue
                done.add(k)
                order.append(k)
                b = drawing.bonds[k]
                there = b.b if b.a == here else b.a
                if there not in reached:
                    reached.add(there)
                    stack.append((there, iter(touching[there])))
                break
            else:
                stack.pop()
    return order


def draw_plan(drawing: Drawing) -> dict:
    """The drawing-in's timing, in whole ms.

    total: the whole thing, 1.5 to 2.5 s by the molecule's size. Bond number r in
    the pen's order starts at r * gap and takes stroke; lines and wedges hold that
    step for each piece of line and each wedge, in the order the file draws them
    (both lines of a double bond, and all the hashes of a hashed wedge, share their
    bond's step). Letters and dots fade in from letters, the key from key; each
    fade takes fade.
    """
    n = len(drawing.bonds)
    total = max(DRAW_MIN, min(DRAW_MAX, 1350 + DRAW_PER_BOND * n))
    window = round(0.58 * total)        # all the strokes
    fade = round(0.2 * total)
    stroke = min(STROKE, window)
    gap = round((window - stroke) / (n - 1)) if n > 1 else 0
    rank = {k: r for r, k in enumerate(bond_order(drawing))}
    g = geometry(drawing)
    return {"total": total, "gap": gap, "stroke": stroke, "fade": fade,
            "letters": round(0.56 * total), "key": total - fade,
            "lines": [rank[line[0]] for line in g.lines], "wedges": [rank[k] for k, _ in g.wedges]}


# ---- the page's drawing spot ------------------------------------------------------------

def load(chembl_id: str):
    """The file's text, or None when this medicine has no drawing."""
    if not re.fullmatch(r"CHEMBL\d+", chembl_id or ""):
        return None
    path = DIR / f"{chembl_id}.svg"
    return path.read_text(encoding="utf-8") if path.is_file() else None


_MAGNIFIER = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
              'stroke-linecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21M10.5 8v5M8 10.5h5"/></svg>')


def drawing_html(chembl_id: str, name: str) -> str:
    """The medicine page's drawing: "" when there is none, else one <figure class="mol">.

    name is the page's own name for the medicine, so the title never disagrees
    with the page. The page needs CSS and JS (below) once each.
    """
    svg = load(chembl_id)
    if svg is None:
        return ""
    drawing = parse(svg)
    title = html.escape(title_for(name), quote=False)
    svg = re.sub(r' data-mol="[^"]*"', "", svg, count=1)
    svg = re.sub(r"<title>.*?</title>", lambda _: f"<title>{title}</title>", svg, count=1).strip()
    dotted = {letter(a) for a in drawing.atoms if has_dot(a)}   # the H of OH or NH has no dot of its own
    key = " · ".join('<span class="mol-k">' + (f'<i class="mol-sw d-{e}" aria-hidden="true"></i>' if e in dotted else "")
                     + f'<b>{e}</b> {html.escape(WORDS["element-" + e]["text"])}</span>' for e in key_elements(drawing))
    degree = _degrees(drawing)
    corners = any(not is_lettered(a, degree[i]) for i, a in enumerate(drawing.atoms))
    plan = draw_plan(drawing)
    steps = " ".join(map(str, plan["lines"])) + "|" + " ".join(map(str, plan["wedges"]))
    timing = ";".join(f"--mol-{k}:{plan[k]}ms" for k in ("gap", "stroke", "letters", "key", "fade"))
    spots = mark_spots(drawing)
    return (f'<figure class="mol" data-phone="{phone_px(drawing)}"><div class="mol-pic">' + svg
            + f'<button type="button" class="mol-open" aria-label="{html.escape(WORDS["open"]["text"])}" hidden>{_MAGNIFIER}</button></div>'
            + f'<figcaption class="mol-credit">{html.escape(WORDS["credit"]["text"])}</figcaption>'
            + f'<dialog class="mol-large" aria-label="{html.escape(title_for(name))}" data-draw-total="{plan["total"]}" '
            + f'data-draw-steps="{steps}" style="{timing}" data-marks="{html.escape(_marks_attr(spots))}" '
            + f'data-facts="{html.escape(_facts_attr(spots))}"><div class="mol-stage"></div>'
            + (f'<p class="mol-key">{key}</p>' if key else "")
            + (f'<p class="mol-corner">{html.escape(WORDS["corner"]["text"])}</p>' if corners else "")
            + f'<button type="button" class="mol-close">{html.escape(WORDS["close"]["text"])}</button>'
            + f'<button type="button" class="mol-again" hidden>{html.escape(WORDS["again"]["text"])}</button></dialog></figure>')


# The dots. Each is a hue mixed into the page's own paper colour, so day gives a
# soft tint and night a deep one with no second list: --paper, --navy and --teal
# are web/index.html's variables and NV1's night block (and its sun/moon button)
# changes them. Sulfur is the site's gold and the halogens the site's teal; the
# other four hues were chosen by calculation so that every pair of dots stays
# clearly apart for usual sight and for three kinds of colour-blind sight, day
# and night, with the letter on each dot at 4.5 to 1 or better (the tests hold
# both). The letter is always shown, so colour is never the only signal.
HUES = collections.OrderedDict((
    ("O", "#C44404"), ("N", "#2236F2"), ("S", "#E9B45B"), ("halogen", "var(--teal)"), ("P", "#8B339B"), ("other", "#4F5444")))
MIX = {"O": 53, "N": 44, "S": 35, "halogen": 42, "P": 47, "other": 49}   # percent of the hue
_HALOGENS = ("F", "Cl", "Br", "I")


# DS1 (item 7). Night only: every dot and key swatch is its hue mixed 50% with the night text colour
# (#E6DFD3), and the letters on the dots are the night page colour (#101F31). The night block of
# web/index.html sets --mol-mix, --mol-share and --mol-letter; by day they are unset, and the
# fallbacks below are the day colours, unchanged.
NIGHT_MIX, NIGHT_SHARE, NIGHT_LETTER = "#E6DFD3", 50, "#101F31"


def _dot_css() -> str:
    def mix(group):
        return f"color-mix(in srgb,{HUES[group]} var(--mol-share,{MIX[group]}%),var(--mol-mix,var(--paper)))"
    return ("".join(f".mol .d-{e}{{--d:{mix(e)}}}" for e in ("O", "N", "S", "P"))
            + ",".join(f".mol .d-{e}" for e in _HALOGENS) + f"{{--d:{mix('halogen')}}}")


CSS = (
    ".mol{position:relative;margin:8px 0 4px;width:140px}"
    ".mol-pic{position:relative;padding-bottom:24px}"
    ".mol-pic svg.mol-svg{display:block;width:140px;height:auto}"
    ".mol svg.mol-svg path{stroke-width:1.1px}"
    # The tap target covers the drawing and the strip under it; its magnifier sits in the strip, never on the drawing.
    ".mol-open{position:absolute;inset:0;display:flex;align-items:flex-end;justify-content:flex-end;width:100%;min-height:44px;padding:0 2px 4px;"
    "border:0;border-radius:10px;background:none;color:var(--muted);cursor:zoom-in}"
    ".mol-open[hidden]{display:none}"
    ".mol-open:focus-visible,.mol-close:focus-visible{outline:3px solid var(--focus,#287D7C);outline-offset:3px}"
    ".mol-credit{font-size:12px;line-height:1.4;color:var(--muted);margin-top:4px}"
    "dialog.mol-large{width:min(92vw,720px);max-height:92vh;padding:16px;border:1px solid var(--line);border-radius:14px;"
    "background:var(--paper);color:var(--navy)}"
    "dialog.mol-large::backdrop{background:#0D1626B3}"
    ".mol-stage svg.mol-svg{display:block;width:100%;height:auto;max-height:62vh}"
    ".mol .mol-stage svg.mol-svg path{stroke-width:2px}"
    ".mol-stage .mol-dots{display:inline}"
    ".mol-stage .mol-letters{fill:var(--mol-letter,var(--navy))}"
    # A letter not on a dot (the H of NH, a charge, a lettered carbon) stands on the paper: the page's text colour.
    ".mol-stage .mol-letters .off{fill:var(--navy)}"
    ".mol .mol-dots circle{fill:var(--d)}.mol .mol-sw{background:var(--d)}"
    f".mol [class^=\"d-\"],.mol [class*=\" d-\"]{{--d:color-mix(in srgb,{HUES['other']} var(--mol-share,{MIX['other']}%),"
    "var(--mol-mix,var(--paper)))}"
    + _dot_css() +
    ".mol-key{margin:12px 0 0;font-size:14px;line-height:1.9}"
    ".mol-k{white-space:nowrap}"
    ".mol-sw{display:inline-block;width:1.15em;height:1.15em;border-radius:50%;vertical-align:-.22em;margin-right:.3em}"
    ".mol-corner{margin:4px 0 12px;font-size:14px;color:var(--muted)}"
    ".mol-close{min-height:44px;min-width:88px;padding:0 18px;border:1px solid var(--line);border-radius:999px;"
    "background:var(--paper);color:var(--navy);font-weight:650}"
    # DR3. "Draw again" sits beside Close. It is in the layout before the drawing-in starts, and the
    # drawing-in moves only lines and opacity, so nothing on the page shifts.
    ".mol-again{min-height:44px;padding:0 18px;margin-left:8px;border:1px solid var(--line);border-radius:999px;"
    "background:var(--paper);color:var(--navy);font-weight:650}"
    ".mol-again[hidden]{display:none}.mol-again:focus-visible{outline:3px solid var(--focus,#287D7C);outline-offset:3px}"
    # Only a large view with the class mol-anim moves, and only when the reader has not asked for less motion.
    # --l is a piece's length on screen (set by the JS), --s its bond's step in the pen's order.
    "@media (prefers-reduced-motion:no-preference){"
    ".mol-anim .mol-s{stroke-dasharray:var(--l) calc(var(--l)*2);"
    "animation:mol-trace var(--mol-stroke) cubic-bezier(.45,.05,.3,1) calc(var(--s)*var(--mol-gap)) both}"
    ".mol-anim .mol-w{animation:mol-show var(--mol-stroke) ease-out calc(var(--s)*var(--mol-gap)) both}"
    ".mol-anim .mol-letters,.mol-anim .mol-dots{animation:mol-show var(--mol-fade) ease-out var(--mol-letters) both}"
    ".mol-anim .mol-key,.mol-anim .mol-corner{animation:mol-show var(--mol-fade) ease-out var(--mol-key) both}}"
    "@keyframes mol-trace{from{stroke-dashoffset:calc(var(--l) + 3px)}to{stroke-dashoffset:0}}"
    "@keyframes mol-show{from{opacity:0}to{opacity:1}}"
    # DR4. Only the script adds these (the line, the key's buttons, the rings), so with scripts off
    # nothing here applies. The line keeps room for two lines from the start: no jump when it fills.
    ".mol-fact{min-height:2.8em;margin:8px 0 0;font-size:14px;line-height:1.4;color:var(--navy)}"
    ".mol-fact b{font-weight:650}"
    ".mol-key.mol-tap{display:flex;flex-wrap:wrap;gap:6px;line-height:1.2}"
    # Not flex inside the button: that would drop the space between the letter and its name.
    ".mol-tap .mol-k{display:inline-block;box-sizing:border-box;min-height:44px;min-width:44px;padding:0 12px;line-height:42px;"
    "border:1px solid var(--line);border-radius:999px;background:var(--paper);color:var(--navy);font:inherit;cursor:pointer;white-space:nowrap}"
    ".mol-tap .mol-k[aria-pressed=true]{border-color:var(--navy);box-shadow:inset 0 0 0 1px var(--navy)}"
    ".mol-tap .mol-k:focus-visible{outline:3px solid var(--focus,#287D7C);outline-offset:2px}"
    ".mol-marks circle{fill:none;stroke:var(--navy);stroke-width:2.5px;pointer-events:none}"
)

JS = (
    # DS1: a letter whose middle is not inside a dot gets class "off" (it keeps the page's text colour at night).
    '(function(){function offDot(svg){var dots=svg.querySelectorAll(".mol-dots circle"),ts=svg.querySelectorAll(".mol-letters text");'
    "for(var k=0;k<ts.length;k++){var t=ts[k],x=+t.getAttribute(\"x\"),y=+t.getAttribute(\"y\")-5,on=false;"
    'if(!t.getAttribute("text-anchor"))for(var n=0;n<dots.length;n++){var c=dots[n],dx=x-c.getAttribute("cx"),dy=y-c.getAttribute("cy");'
    'if(dx*dx+dy*dy<=c.getAttribute("r")*c.getAttribute("r")){on=true;break}}'
    'if(!on)t.setAttribute("class","off")}}'
    'var figs=document.querySelectorAll("figure.mol");'
    'function calm(){return !window.matchMedia||matchMedia("(prefers-reduced-motion: reduce)").matches}'
    "for(var i=0;i<figs.length;i++)(function(fig){"
    'var open=fig.querySelector(".mol-open"),box=fig.querySelector("dialog.mol-large"),pic=fig.querySelector(".mol-pic svg.mol-svg");'
    "if(!open||!box||!pic||!box.showModal)return;"
    'var stage=box.querySelector(".mol-stage"),again=box.querySelector(".mol-again"),played=false,timer=0,svg,'
    'clear=function(){};'
    'var steps=(box.getAttribute("data-draw-steps")||"|").split("|").map(function(t){return t?t.split(" "):[]});'
    "open.hidden=false;"
    # DR3: the copy in the large view gets one path per piece of line (and per wedge), each with its bond's step.
    "function split(){var paths=svg.querySelectorAll(\"path\"),n=[0,0];"
    "for(var j=0;j<paths.length;j++){var p=paths[j],w=p.getAttribute(\"fill\")===\"currentColor\"?1:0,"
    'parts=p.getAttribute("d").match(/M[^M]*/g)||[];'
    "for(var m=0;m<parts.length;m++){var q=p.cloneNode(false),c=parts[m].slice(1).split(/[ L]/);"
    'q.setAttribute("d",parts[m]);q.setAttribute("class",w?"mol-w":"mol-s");'
    'q.style.setProperty("--s",steps[w][n[w]++]||0);'
    "if(!w)q.len=Math.hypot(c[2]-c[0],c[3]-c[1]);p.parentNode.insertBefore(q,p)}"
    "p.parentNode.removeChild(p)}}"
    "function finish(){clearTimeout(timer);box.classList.remove(\"mol-anim\")}"
    "function play(){var k=Math.max(1,svg.getBoundingClientRect().width/svg.viewBox.baseVal.width),"
    'lines=svg.querySelectorAll(".mol-s");'
    'for(var j=0;j<lines.length;j++)lines[j].style.setProperty("--l",(lines[j].len*k+4).toFixed(1)+"px");'
    'finish();void box.offsetWidth;box.classList.add("mol-anim");'
    'timer=setTimeout(finish,(+box.getAttribute("data-draw-total")||0)+100)}'
    # DR4: tap an atom. The rings' places and the facts come on the <dialog>; the key's rows become buttons
    # (carbon's row added, for the corners) and the line goes under the drawing, all before the view first shows.
    "function tap(){var marks={},order=[],facts={},chosen=null,buttons={},NS=svg.namespaceURI;"
    'try{facts=JSON.parse(box.getAttribute("data-facts")||"{}")}catch(e){}'
    '(box.getAttribute("data-marks")||"").split(";").forEach(function(part){var i=part.indexOf(":"),e=part.slice(0,i);'
    "if(i<1||!facts[e])return;order.push(e);"
    'marks[e]=part.slice(i+1).split(",").map(function(t){var b=t.split(" ");return{x:+b[0],y:+b[1],r:+b[2],t:b[3]==="t"}})});'
    "if(!order.length)return;"
    'var layer=svg.appendChild(document.createElementNS(NS,"g")),line=document.createElement("p"),'
    'key=box.querySelector(".mol-key");layer.setAttribute("class","mol-marks");'
    'line.className="mol-fact";line.setAttribute("aria-live","polite");stage.parentNode.insertBefore(line,stage.nextSibling);'
    'if(!key){key=document.createElement("p");key.className="mol-key";line.parentNode.insertBefore(key,line.nextSibling)}'
    "var rows={},old=key.querySelectorAll(\".mol-k\");"
    "for(var j=0;j<old.length;j++){var b=old[j].querySelector(\"b\");if(b)rows[b.textContent]=old[j]}"
    'key.textContent="";key.classList.add("mol-tap");'
    'order.forEach(function(e){var b=document.createElement("button"),from=rows[e];b.type="button";b.className="mol-k";'
    'b.setAttribute("data-el",e);b.setAttribute("aria-pressed","false");'
    "if(from)while(from.firstChild)b.appendChild(from.firstChild);"
    'else{var l=b.appendChild(document.createElement("b"));l.textContent=e;b.appendChild(document.createTextNode(" "+facts[e][0].toLowerCase()))}'
    'b.addEventListener("click",function(){pick(e)});buttons[e]=key.appendChild(b)});'
    'box.querySelector(".mol-close").autofocus=true;'
    "clear=function(){chosen=null;while(layer.firstChild)layer.removeChild(layer.firstChild);"
    'for(var e in buttons)buttons[e].setAttribute("aria-pressed","false");line.textContent=""};'
    # While the drawing-in runs a tap only finishes it.
    'function pick(e){if(box.classList.contains("mol-anim")){finish();return}'
    "var same=e===chosen;clear();if(same)return;chosen=e;"
    'marks[e].forEach(function(m){var c=layer.appendChild(document.createElementNS(NS,"circle"));'
    'c.setAttribute("cx",m.x);c.setAttribute("cy",m.y);c.setAttribute("r",m.r);c.setAttribute("vector-effect","non-scaling-stroke")});'
    'buttons[e].setAttribute("aria-pressed","true");'
    'line.appendChild(document.createElement("b")).textContent=facts[e][0];line.appendChild(document.createTextNode(": "+facts[e][1]))}'
    # A tap on the drawing picks the nearest letter or dot within 22 px (a 44 px tap area); corners are never tapped.
    'svg.addEventListener("click",function(ev){if(box.classList.contains("mol-anim")){finish();return}'
    "var m=svg.getScreenCTM();if(!m)return;var p=svg.createSVGPoint();p.x=ev.clientX;p.y=ev.clientY;p=p.matrixTransform(m.inverse());"
    "var best=null,room=22/m.a;"
    "order.forEach(function(e){marks[e].forEach(function(s){var d=Math.hypot(s.x-p.x,s.y-p.y);if(s.t&&d<=room){room=d;best=e}})});"
    "if(best)pick(best)})}"
    'open.addEventListener("click",function(){if(!stage.firstChild){svg=stage.appendChild(pic.cloneNode(true));offDot(svg);split();tap()}'
    "box.showModal();if(!played){played=true;if(!calm()){again.hidden=false;play()}}});"
    'again.addEventListener("click",function(){clear();if(!calm())play()});'
    'box.querySelector(".mol-close").addEventListener("click",function(){box.close()});'
    'box.addEventListener("click",function(e){if(e.target===box)box.close()});'
    'box.addEventListener("close",function(){finish();clear();open.focus()});'
    "})(figs[i])})();"
)


# ---- colours, as numbers (for the tests and the contact sheet) ----------------------------

def site_colours(page: str):
    """(day, night): the page's own CSS variables, read from web/index.html."""
    def variables(block):
        return dict(re.findall(r"(--[a-z-]+):\s*(#[0-9A-Fa-f]{6})\b", block))
    day = variables(page[page.index(":root{"):page.index("}", page.index(":root{"))])
    start = page.index('<style id="night"')
    night_block = page[page.index(":root{", start):page.index("}", page.index(":root{", start))]
    return day, {**day, **variables(night_block)}


def _rgb(colour: str):
    return tuple(int(colour[k:k + 2], 16) for k in (1, 3, 5))


def palette(page: str) -> dict:
    """What the browser will paint, worked out by hand:
    {"day"/"night": {paper, line, letter, dot_letter, dots{group: rgb}}}. letter stands on the paper;
    dot_letter is the letter on a dot (DS1: #101F31 at night, the day letter by day)."""
    out = {}
    for view, site in zip(("day", "night"), site_colours(page)):
        paper = _rgb(site["--paper"])
        base = _rgb(NIGHT_MIX) if view == "night" else paper
        dots = {}
        for group, hue in HUES.items():
            if hue.startswith("var("):
                hue = site[hue[4:-1]]
            share = (NIGHT_SHARE if view == "night" else MIX[group]) / 100
            dots[group] = tuple(round(h * share + p * (1 - share)) for h, p in zip(_rgb(hue), base))
        letter = _rgb(site["--navy"])
        out[view] = {"paper": paper, "line": _rgb(site["--teal-text"]), "letter": letter,
                     "dot_letter": _rgb(NIGHT_LETTER) if view == "night" else letter, "dots": dots}
    return out


def dot_group(element: str) -> str:
    return element if element in ("O", "N", "S", "P") else "halogen" if element in _HALOGENS else "other"


# Colour-blind sight, as Machado, Oliveira and Fernandes (2009) model it at full strength.
_SIGHT = {
    "protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "tritan": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)),
}


def _linear(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _screen(c):
    c = max(0.0, min(1.0, c))
    return 255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)


def as_seen(rgb, sight: str):
    """The colour as a reader with this kind of sight sees it ("usual" changes nothing)."""
    if sight == "usual":
        return tuple(rgb)
    lin = [_linear(c) for c in rgb]
    return tuple(_screen(sum(m * v for m, v in zip(row, lin))) for row in _SIGHT[sight])


def colour_distance(a, b) -> float:
    """How far apart two colours look (CIE76 in Lab; about 2 is just visible, 10 is clear)."""
    def lab(rgb):
        r, g, b_ = (_linear(c) for c in rgb)
        x = (0.4124 * r + 0.3576 * g + 0.1805 * b_) / 0.95047
        y = 0.2126 * r + 0.7152 * g + 0.0722 * b_
        z = (0.0193 * r + 0.1192 * g + 0.9505 * b_) / 1.08883
        f = [t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116 for t in (x, y, z)]
        return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])
    return math.dist(lab(a), lab(b))
