"""Ticket D-P (decision Q2). Draws the still picture of a protein's shape from its
AlphaFold model, so the page keeps its own copy and loads nothing from outside.

    python3 docs/page_design/draw_alphafold.py <model.pdb> <out.png>

The model file is AlphaFold DB's (EMBL-EBI, CC BY 4.0), for example
https://alphafold.ebi.ac.uk/files/AF-P00533-F1-model_v6.pdb. Only the backbone
(the C-alpha atoms) is read. It is turned so its widest side faces the reader,
and drawn as one thick line, the far parts paler. Mockup only: the real build
would make these pictures once per data release.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw

SIZE, SCALE = 480, 4
NEAR, FAR = np.array([40, 120, 118]), np.array([196, 222, 220])  # teal, from the page's palette


def backbone(path):
    points = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("ATOM") and line[12:16].strip() == "CA":
                points.append((float(line[30:38]), float(line[38:46]), float(line[46:54])))
    return np.array(points)


def draw(model, out):
    xyz = backbone(model)
    xyz -= xyz.mean(axis=0)
    _, _, axes = np.linalg.svd(xyz, full_matrices=False)
    flat = xyz @ axes.T  # widest direction first, depth last
    big = SIZE * SCALE
    margin = 0.08 * big
    span = np.ptp(flat[:, :2], axis=0).max()
    xy = (flat[:, :2] - flat[:, :2].min(axis=0)) / span * (big - 2 * margin) + margin
    xy[:, 1] = big - xy[:, 1]
    xy += (big - (xy.max(axis=0) + xy.min(axis=0))) / 2 - 0  # centre it
    depth = (flat[:, 2] - flat[:, 2].min()) / max(np.ptp(flat[:, 2]), 1e-6)
    image = Image.new("RGB", (big, big), "white")
    pen = ImageDraw.Draw(image)
    width = max(int(big / 90), 6)
    for i in sorted(range(len(xy) - 1), key=lambda i: -(depth[i] + depth[i + 1])):
        mix = (depth[i] + depth[i + 1]) / 2
        colour = tuple(int(c) for c in NEAR * (1 - mix) + FAR * mix)
        pen.line([tuple(xy[i]), tuple(xy[i + 1])], fill=colour, width=width, joint="curve")
    image.resize((SIZE, SIZE), Image.LANCZOS).save(out, optimize=True)


if __name__ == "__main__":
    draw(sys.argv[1], sys.argv[2])
