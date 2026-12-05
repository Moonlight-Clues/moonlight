"""Ticket PV-1. A standalone preview of the protein shape figure, for the report's recordings.

    MOONLIGHT_SHAPES_DIR=<folder of NB-1 files> python3 scripts/preview_protein_shape.py out.html P13569:CFTR P04150:NR3C1 P62942:FKBP1A

It writes one HTML file with web/index.html's own styles and night view (so day and
night are the site's), then each protein's figure and its small still beside the
name, as a medicine page would show it. Nothing here is a page of the site: the
figure is wired into pages only after Kashish's go.
"""

import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("PROTEIN_PAGES_ENABLED", "1")

from moonlight import protein_shape  # noqa: E402

SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")


def page(pairs) -> str:
    index = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    style = re.search(r"<style>.*?</style>", index, re.S).group(0)
    night = re.search(r"<!-- night:start -->.*?<!-- night:end -->", index, re.S).group(0)
    parts = []
    for acc, symbol in pairs:
        figure = protein_shape.shape_html(acc, symbol)
        small = protein_shape.small_html(acc, symbol)
        parts.append(f'<section class="card" style="padding:16px;margin:0 0 16px"><h2 style="margin:0 0 4px">{symbol}</h2>'
                     + (figure or "<p>(no model: no picture, no gap)</p>")
                     + f'<p style="margin:12px 0 0">{small}<a href="#">{symbol}</a> (small still, as on a medicine page)</p></section>')
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark">'
            f"<title>PV-1 preview</title>{style}{night}<style>{protein_shape.CSS}</style></head>"
            '<body><main style="max-width:720px;margin:0 auto;padding:16px">'
            f'<p class="safety">{SAFETY}</p>' + "".join(parts)
            + f"</main><script>{protein_shape.JS}</script></body></html>")


if __name__ == "__main__":
    out, *args = sys.argv[1:]
    pathlib.Path(out).write_text(page([a.split(":", 1) for a in args]), encoding="utf-8")
