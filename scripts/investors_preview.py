"""Ticket INV1 (link preview). Draws moonlight/investors_gate/preview.png, the picture a shared /investors link shows.

1200 x 630, from the approved hero's own source, moonlight/investors_gate/hero-desktop-source.jpg (Design Desk 2,
1520 x 800): the close ribbon view of ERBB2 with its active site at amino acid 845 as gold spheres. The source's
thin frame is cut off, the picture is cut to 1200 x 630 round the middle, and the Moonlight wordmark (Space Grotesk
700, with its gold dot) is set at the bottom left on a soft shade of the hero colour, below the gold cluster and clear
of it. Only public things are drawn: the gate's own hero and the site's name. Run it again after the hero changes:

    python3 scripts/investors_preview.py

Needs the repo's own Pillow and font.
"""
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from moonlight import investors  # noqa: E402

W, H = 1200, 630
SOURCE = investors.GATE_DIR / "hero-desktop-source.jpg"
FRAME = (36, 0, 1484, 800)  # the source inside its thin frame lines (x 34-35 and 1484-1485)
FONT = ROOT / "web" / "fonts" / "space-grotesk-latin-wght-normal.woff2"
TEXT = (255, 253, 248)  # --text on the gate
WORD_SIZE = 96
WORD_LEFT = 60
WORD_BASELINE = 570  # the wordmark's baseline; its top is about 70 px above
SHADE_FROM = 430     # the shade starts here, under the gold cluster


def _rgb(hex_colour):
    h = hex_colour.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def picture() -> Image.Image:
    """The hero alone, 1200 x 630: the source inside its frame, cut round the middle to 1200 x 630."""
    src = Image.open(SOURCE).convert("RGB").crop(FRAME)
    w, h = src.size
    keep = round(w * H / W)
    top = (h - keep) // 2
    return src.crop((0, top, w, top + keep)).resize((W, H), Image.LANCZOS)


def wordmark_box(d: ImageDraw.ImageDraw, font) -> tuple:
    """(left, top, right, bottom) of the name and its dot."""
    name = investors.GATE_NAME
    box = d.textbbox((WORD_LEFT, WORD_BASELINE), name, font=font, anchor="ls")
    end = WORD_LEFT + d.textlength(name, font=font)
    return (box[0], box[1], end + 8 + 22, WORD_BASELINE)


def _font():
    font = ImageFont.truetype(str(FONT), WORD_SIZE)
    font.set_variation_by_axes([700])
    return font


def draw() -> Image.Image:
    img = picture()
    # A soft shade of the hero colour from SHADE_FROM down, so the name reads over the ribbons.
    bg = _rgb(investors.HERO_BG)
    shade = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(shade)
    for y in range(SHADE_FROM, H):
        sd.line((0, y, W, y), fill=round(215 * min(1.0, (y - SHADE_FROM) / 110)))
    img = Image.composite(Image.new("RGB", (W, H), bg), img, shade)
    d = ImageDraw.Draw(img)
    font = _font()
    d.text((WORD_LEFT, WORD_BASELINE), investors.GATE_NAME, font=font, fill=TEXT, anchor="ls")
    end = WORD_LEFT + d.textlength(investors.GATE_NAME, font=font)
    dot = 11
    d.ellipse((end + 8, WORD_BASELINE - 2 * dot, end + 8 + 2 * dot, WORD_BASELINE), fill=_rgb(investors.GOLD))
    return img


def main() -> int:
    out = investors.GATE_DIR / "preview.png"
    draw().quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(
        out, "PNG", optimize=True)
    print("{} ({} bytes)".format(out.relative_to(ROOT), out.stat().st_size))
    return 0


if __name__ == "__main__":
    sys.exit(main())
