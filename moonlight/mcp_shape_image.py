"""Ticket SHAPE1. A still picture of the protein's backbone in an MCP answer: moonlight_show_protein_shape's since
ticket SHAPE3 (moonlight_get_protein is text only again).

For assistants that cannot show SHAPE2's panel (no MCP Apps). Off unless MCP_SHAPE_IMAGE_ENABLED is set when the
MCP server is built (moonlight-mcp only: the website never reads it), and then only while PROTEIN_PAGES_ENABLED and
DATA_JSON_ENABLED are on too.

1. png(acc): the protein page's still (protein_shape.load, orient and still_plan: the same backbone, turned the same
   way, cut into the same pieces and depth layers), drawn with Pillow as a 600 x 600 PNG. The colours are the page's
   fixed day colours (web/index.html's --teal-text, --gold and --navy, with protein_shape.CSS's mixes), on a white
   background; the paper colour each far layer fades into, and each piece's edge, is that same white. Drawn at
   SUPER times the size and shrunk once, so the line is smooth, then cut to a palette of at most COLOURS colours,
   so the file stays small. No time, name or other metadata is written, so the same protein gives the same bytes.
2. Only a protein whose Open Targets id is in protein_shape_ids.json and whose file is in protein_shapes/ gets one;
   any other gives None (no picture).
3. credit(url): the one text line after the picture. UNSIGNED, in mcp_shape_image_words.json.
4. IMAGE_TOKENS: what the picture is counted as toward the answer's 20,000-token cap. An assistant reads an image
   by its pixels, not its bytes: for 600 x 600, Claude counts about 600 * 600 / 750 = 480 tokens, OpenAI's high
   detail 85 + 170 * 4 tiles = 765, Gemini 258. The largest of those, 765, is used.
"""

import base64
import io
import json
import os
import pathlib
from typing import Optional

from PIL import Image, ImageDraw

from moonlight import data_json, protein_page, protein_shape

SETTING = "MCP_SHAPE_IMAGE_ENABLED"
NEEDS = (protein_shape.SETTING, data_json.SETTING)  # PROTEIN_PAGES_ENABLED and DATA_JSON_ENABLED
WORDS_FILE = pathlib.Path(__file__).with_name("mcp_shape_image_words.json")
MIME = "image/png"
BOX = 600  # pixels each way
MOST_BYTES = 100 * 1024  # 100 KB at most
SUPER = 2  # drawn this many times larger, then shrunk once
COLOURS = 128  # the palette the picture is cut to
IMAGE_TOKENS = 765  # see 4. above
# The page's day colours (web/index.html :root) and the still's gold share by day (protein_shape.CSS).
DAY = {"teal-text": "#2F7778", "gold": "#E9B45B", "navy": "#101F31", "paper": "#FFFFFF"}
GOLD_SHARE = 50


def _on(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "on", "yes")


def enabled() -> bool:
    """True only when this switch and the two the protein answer needs are all on."""
    return _on(SETTING) and all(_on(name) for name in NEEDS)


def _load_words() -> dict:
    return json.loads(WORDS_FILE.read_text(encoding="utf-8"))


WORDS = _load_words()


def credit(url: str) -> str:
    """The text line after the picture (UNSIGNED)."""
    return WORDS["credit"]["text"].format(url=url)


# ---- the colours ---------------------------------------------------------------------------------

def _rgb(colour: str):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def _mix(a, b, share):
    """color-mix(in srgb, a share%, b)."""
    return tuple(a[k] * share / 100 + b[k] * (100 - share) / 100 for k in range(3))


def _whole(c):
    return tuple(max(0, min(255, round(v))) for v in c)


def colour(step: int, layer: int):
    """One piece's colour: colour step head to tail, faded into the paper by its depth layer, as protein_shape.CSS
    gives it by day (.ps-c<step> inside .ps-l<layer>)."""
    head = _rgb(DAY["teal-text"])
    tail = _mix(_rgb(DAY["gold"]), _rgb(DAY["navy"]), GOLD_SHARE)
    along = _mix(tail, head, round(100 * step / (protein_shape.STEPS - 1)))
    return _whole(_mix(along, _rgb(DAY["paper"]), protein_shape.FOG[layer]))


# ---- the picture ---------------------------------------------------------------------------------

def accession(protein_id: str) -> Optional[str]:
    """The UniProt accession of a protein's pinned AlphaFold file, or None (not pinned, or no file)."""
    acc = protein_page.shape_ids().get(protein_id)
    return acc if acc and protein_shape.load(acc) is not None else None


def _round_line(draw, xy, fill, width, caps):
    """A line through xy, with round joints (and round ends when caps)."""
    draw.line(xy, fill=fill, width=max(1, round(width)), joint="curve")
    if caps:
        r = width / 2
        for x, y in (xy[0], xy[-1]):
            draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def png(acc: str) -> Optional[bytes]:
    """The still as PNG bytes, or None (no readable file)."""
    rows = protein_shape.load(acc)
    if rows is None:
        return None
    points = protein_shape.orient(rows)
    size = BOX * SUPER
    # still_svg's own sizes: the same scale, line width and edge, in this picture's pixels.
    s = protein_shape._scale(points, BOX)
    xy = [((BOX / 2 + x * s) * SUPER, (BOX / 2 - y * s) * SUPER) for x, y, _ in points]
    tube = min(protein_shape.TUBE * s, BOX / protein_shape.MAX_TUBE) * SUPER
    paper = _rgb(DAY["paper"])
    image = Image.new("RGB", (size, size), paper)
    draw = ImageDraw.Draw(image)
    plan = protein_shape.still_plan(points, BOX)
    for layer in range(protein_shape.LAYERS):
        mine = [p for p in plan if p["layer"] == layer]
        width = tube * protein_shape.WIDTH[layer]
        edge = width + max(2.0 * SUPER, tube * 0.55)
        for p in mine:  # each layer's edge first, in the paper colour (butt ends), as the still's ps-h group
            _round_line(draw, xy[p["first"]:p["last"] + 1], paper, edge, caps=False)
        for p in mine:
            _round_line(draw, xy[p["first"]:p["last"] + 1], colour(p["step"], layer), width, caps=True)
    image = image.resize((BOX, BOX), Image.Resampling.LANCZOS)
    image = image.quantize(colors=COLOURS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    out = io.BytesIO()
    image.save(out, format="PNG", optimize=True)
    return out.getvalue()


def for_protein(protein_id: str) -> Optional[str]:
    """The picture as base64 text for an MCP image item, or None (no pinned shape, or over MOST_BYTES)."""
    acc = accession(protein_id)
    data = png(acc) if acc else None
    if data is None or len(data) > MOST_BYTES:
        return None
    return base64.b64encode(data).decode("ascii")
