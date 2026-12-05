"""Plan the portrait sheets: 256 people (a matched pair is one person), 16 to a sheet, 4 by 4.

    uv run python tools/portrait_sheets.py plan            # print one prompt per sheet as JSON
    uv run python tools/portrait_sheets.py cut SHEETS_DIR  # cut sheets into portraits (needs ffmpeg)
"""
import json
import subprocess
import sys
from pathlib import Path

from consortium.core import pool

OUT = Path(__file__).resolve().parent.parent / "src" / "consortium" / "display"
AGE = {"8-12": "a child about 10 years old", "13-17": "a teenager about 15 years old",
       "18-35": "a young adult about 27 years old", "36-60": "an adult about 48 years old"}
REGION = {"western_europe": "Western European", "eastern_europe": "Eastern European", "north_america": "North American",
          "latin_america": "Latin American", "east_asia": "East Asian", "south_asia": "South Asian",
          "middle_east_north_africa": "Middle Eastern or North African", "sub_saharan_africa": "Sub-Saharan African"}
WORD = {("female", True): "girl", ("male", True): "boy", ("female", False): "woman", ("male", False): "man"}
PLACE = ["row 1, column 1", "row 1, column 2", "row 1, column 3", "row 1, column 4", "row 2, column 1", "row 2, column 2",
         "row 2, column 3", "row 2, column 4", "row 3, column 1", "row 3, column 2", "row 3, column 3", "row 3, column 4",
         "row 4, column 1", "row 4, column 2", "row 4, column 3", "row 4, column 4"]


def people() -> list:
    p = pool.build()
    return [r for r in p.reviewers if r.nars == "low"]  # one of each matched pair


def sheets() -> list[list]:
    ps = people()
    return [ps[i:i + 16] for i in range(0, len(ps), 16)]


def prompt(group: list) -> str:
    lines = [f"- {PLACE[i]}: {REGION[r.cultural_region]} {WORD[(r.gender, r.age_band in ('8-12', '13-17'))]}, {AGE[r.age_band]}"
             for i, r in enumerate(group)]
    return ("A contact sheet of 16 different head-and-shoulders portraits arranged in an exact 4 by 4 grid of equal square "
            "cells that fill the whole square image edge to edge, with no gaps, borders, frames, text, numbers or labels. "
            "Every portrait: friendly flat vector illustration, soft colours, plain pastel background of a different colour "
            "per cell, face centred, looking at the viewer, gentle neutral expression, everyday clothes, each person clearly "
            "different in hair, face and clothing. The 16 people, in reading order:\n" + "\n".join(lines))


if __name__ == "__main__":
    if sys.argv[1] == "plan":
        print(json.dumps([{"sheet": i + 1, "ids": [r.id for r in g], "prompt": prompt(g)} for i, g in enumerate(sheets())]))
    elif sys.argv[1] == "cut":
        src = Path(sys.argv[2])
        (OUT / "portraits").mkdir(parents=True, exist_ok=True)
        mapping = {}
        for i, g in enumerate(sheets()):
            sheet = src / f"sheet-{i + 1:02d}.png"
            if not sheet.exists():
                continue
            for j, r in enumerate(g):
                name = f"{r.id}.webp"
                crop = f"crop=iw/4:ih/4:{j % 4}*iw/4:{j // 4}*ih/4,crop=iw*0.94:ih*0.94,scale=256:256"
                subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(sheet), "-vf", crop, "-quality", "82",
                                str(OUT / "portraits" / name)], check=True)
                mapping[r.id] = mapping[r.partner] = name
        (OUT / "portraits.json").write_text(json.dumps(mapping, indent=0, sort_keys=True) + "\n")
        print(len(mapping), "reviewers mapped")
