"""Design review D-2. Joins each before/after crop pair into one picture. Not app code."""
import glob
import os
import pathlib

from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent / "crops"
LABEL = 44
for before_file in sorted(glob.glob(str(HERE / "*_before.png"))):
    name = before_file[:-len("_before.png")]
    before, after = Image.open(before_file), Image.open(name + "_after.png")
    if before.width + after.width + 60 <= 1700:  # side by side
        size = (before.width + after.width + 60, max(before.height, after.height) + LABEL + 20)
        places = [(20, LABEL), (before.width + 40, LABEL)]
    else:  # one above the other
        size = (max(before.width, after.width) + 40, before.height + after.height + 2 * LABEL + 20)
        places = [(20, LABEL), (20, before.height + 2 * LABEL)]
    sheet = Image.new("RGB", size, "#F5F0E8")
    draw = ImageDraw.Draw(sheet)
    for picture, (x, y), words in zip((before, after), places, ("BEFORE (live, 3 Dec 2026)", "AFTER (D-2 mockup)")):
        sheet.paste(picture, (x, y))
        draw.text((x, y - LABEL + 10), words, fill="#101F31", font_size=22)
    sheet.save(name + ".png")
    os.remove(before_file)
    os.remove(name + "_after.png")
