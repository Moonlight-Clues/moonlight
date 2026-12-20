"""Ticket INV1 (link preview). Draws moonlight/investors_gate/preview.png, the picture a shared /investors link shows.

1200 x 630: the gate's hero still (ERBB2's backbone in four depth layers, its active site as a gold dot) on the
hero colour, with the Moonlight wordmark in Space Grotesk 700 and its gold dot. Only public things are drawn: the
same backbone the gate already shows and the site's name. Run it again after the hero changes:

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
SCALE = 3  # drawn three times larger, then shrunk, for smooth lines
FONT = ROOT / "web" / "fonts" / "space-grotesk-latin-wght-normal.woff2"
TEXT = (255, 253, 248)  # --text on the gate


def _rgb(hex_colour):
    h = hex_colour.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def draw() -> Image.Image:
    pts = investors._hero_points()
    if not pts:
        raise SystemExit("ERBB2's backbone is not in the data; the preview needs it.")
    big = Image.new("RGB", (W * SCALE, H * SCALE), _rgb(investors.HERO_BG))
    d = ImageDraw.Draw(big)

    # The still sits in a square on the right, nearly as large as the picture is tall.
    side = H * SCALE * 0.88
    left = W * SCALE - side - 20 * SCALE
    top = (H * SCALE - side) / 2
    span = max(max(abs(p[1]), abs(p[2])) for p in pts) * 1.06

    def xy(p):
        return (left + side / 2 + p[1] / span * side / 2, top + side / 2 - p[2] / span * side / 2)

    zs = [p[3] for p in pts]
    lo, hi = min(zs), max(zs)
    layers = 4
    segs = [[] for _ in range(layers)]
    for a, b in zip(pts, pts[1:]):
        if b[0] != a[0] + 1:
            continue
        depth = ((a[3] + b[3]) / 2 - lo) / ((hi - lo) or 1)
        segs[min(layers - 1, int(depth * layers))].append((xy(a), xy(b)))
    unit = side / 600.0  # the still's own 600 box
    for k, layer in enumerate(segs):
        f = k / (layers - 1)
        colour = tuple(round(investors.INK_FAR[i] + (investors.INK_NEAR[i] - investors.INK_FAR[i]) * f)
                       for i in range(3))
        width = max(1, round((2.2 + 1.4 * f) * unit))
        r = width / 2
        for (x1, y1), (x2, y2) in layer:
            d.line((x1, y1, x2, y2), fill=colour, width=width)
            d.ellipse((x2 - r, y2 - r, x2 + r, y2 + r), fill=colour)  # round joins
    site = next(p for p in pts if p[0] == investors.SITE_RESIDUE)
    gx, gy = xy(site)
    gr = 9 * unit
    d.ellipse((gx - gr, gy - gr, gx + gr, gy + gr), fill=_rgb(investors.GOLD))

    # The wordmark on the left, as on the gate: the name, then a small gold dot.
    font = ImageFont.truetype(str(FONT), 96 * SCALE)
    font.set_variation_by_axes([700])
    name = investors.GATE_NAME
    x0, y_mid = 60 * SCALE, H * SCALE / 2
    box = d.textbbox((0, 0), name, font=font, anchor="ls")
    baseline = y_mid + (box[3] - box[1]) / 2
    d.text((x0, baseline), name, font=font, fill=TEXT, anchor="ls")
    end = x0 + d.textlength(name, font=font)
    dot = 11 * SCALE
    d.ellipse((end + 8 * SCALE, baseline - 2 * dot, end + 8 * SCALE + 2 * dot, baseline),
              fill=_rgb(investors.GOLD))
    return big.resize((W, H), Image.LANCZOS)


def main() -> int:
    out = investors.GATE_DIR / "preview.png"
    # A 256-colour palette keeps the file small; the picture has few colours anyway.
    draw().quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(out, "PNG", optimize=True)
    print("{} ({} bytes)".format(out.relative_to(ROOT), out.stat().st_size))
    return 0


if __name__ == "__main__":
    sys.exit(main())
