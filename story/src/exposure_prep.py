"""exposure_prep.py

Air chapter, "Who was under the smoke?": turns the R outputs into small
JavaScript data files that story/scroll-test.html loads with <script> tags
(so the page also works when opened straight from the folder, without a server).

Reads (made by R/04b_exposure_build.R):
    data/processed/smoke_exposure_summary.json
    data/processed/smoke_exposure_YYYY.json   (2015 to 2025)
Writes:
    story/js/smokex_summary.js   map outline, river, labels, 10 km dots, yearly numbers
    story/js/smokex_YYYY.js      one per year, loaded when that year is picked

Coordinates come in as BC Albers kilometres. Here they are scaled to a
600-unit-wide SVG viewBox, with y flipped so north is up.

Run from the repository root:  python3 story/src/exposure_prep.py
Needs pyproj (only to place the river line and town labels).
"""

import json
import os
import re

from pyproj import Transformer

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IN_DIR = os.path.join(ROOT, "data", "processed")
OUT_DIR = os.path.join(ROOT, "story", "js")
YEARS = range(2015, 2026)
W = 600  # viewBox width

summary = json.load(open(os.path.join(IN_DIR, "smoke_exposure_summary.json")))

# Drop slivers left over from joining the watershed and Metro Vancouver
outline = [r for r in summary["study_area"] if len(r) >= 10]
xs = [p[0] for r in outline for p in r]
ys = [p[1] for r in outline for p in r]
PAD = 12  # km of paper around the outline
x0, x1 = min(xs) - PAD, max(xs) + PAD
y0, y1 = min(ys) - PAD, max(ys) + PAD
K = W / (x1 - x0)
H = round((y1 - y0) * K, 1)


def P(x, y):
    """BC Albers km to viewBox units."""
    return round((x - x0) * K, 1), round((y1 - y) * K, 1)


def path(rings):
    """Rings of [x, y] km to one SVG path string."""
    out = []
    for r in rings:
        pts = [P(*p) for p in r]
        out.append("M" + "L".join(f"{a:g} {b:g}" for a, b in pts) + "Z")
    return "".join(out)


# Lon/lat to BC Albers (EPSG:3005) km, for the river line and labels
to_albers = Transformer.from_crs("EPSG:4326", "EPSG:3005", always_xy=True)


def ll(lon, lat):
    x, y = to_albers.transform(lon, lat)
    return P(x / 1000, y / 1000)


# Simplified main stem of the Fraser through its towns (schematic, as on the
# 2018 station map card), and the Thompson from Kamloops to Lytton
FRASER = [(-118.4, 52.6), (-119.3, 52.83), (-120.2, 53.3), (-121.5, 53.95), (-122.75, 53.92),
          (-122.49, 52.98), (-122.28, 52.35), (-122.15, 51.7), (-121.94, 50.69), (-121.58, 50.23),
          (-121.44, 49.38), (-121.8, 49.2), (-122.3, 49.13), (-122.9, 49.2), (-123.18, 49.12)]
THOMPSON = [(-121.58, 50.23), (-121.28, 50.72), (-120.33, 50.67)]


def line(pts):
    return "M" + "L".join("%g %g" % ll(*p) for p in pts)


LABELS = [("Prince George", -122.75, 53.92), ("Quesnel", -122.49, 52.98),
          ("Williams Lake", -122.14, 52.13), ("Kamloops", -120.33, 50.67),
          ("Vancouver", -123.12, 49.28)]
HOME = ("Port Moody", -122.86, 49.28)

# Dots. R builds a 5 km grid; at the size the map is drawn that is too fine
# (city dots merge into one blob), so 2 x 2 blocks of cells are joined into one
# 10 km dot here. A 10 km dot counts as under heavy smoke when at least half
# of its population is (using the 5 km cells' flags, weighted by population).
BLOCK_KM = 10
blocks = {}
for k, (cx, cy, pop) in enumerate(summary["cells"]):
    key = (int(cx // BLOCK_KM), int(cy // BLOCK_KM))
    blocks.setdefault(key, []).append((k, pop))
block_keys = sorted(blocks, key=lambda b: (-b[1], b[0]))
cells = []
for bx, by in block_keys:
    pop = sum(p for _, p in blocks[(bx, by)])
    cells.append([*P((bx + 0.5) * BLOCK_KM, (by + 0.5) * BLOCK_KM), pop])


def block_flags(flags5):
    """0/1 string over 5 km cells to 0/1 string over 10 km blocks."""
    if flags5 is None:
        return None
    out = []
    for key in block_keys:
        members = blocks[key]
        tot = sum(p for _, p in members)
        under = sum(p for k, p in members if flags5[k] == "1")
        out.append("1" if tot > 0 and under / tot >= 0.5 else "0")
    return "".join(out)

# Communities for the end card: towns and cities only. Regional district
# electoral areas (names ending in a single capital letter, such as
# "Cariboo G") are left out because their names mean little to readers.
towns = [c for c in summary["communities"] if not re.search(r" [A-Z]$", c["csd"])]

summary_js = {
    "w": W, "h": H,
    "outline": path(outline),
    "fraser": line(FRASER), "thompson": line(THOMPSON),
    "labels": [[n, *ll(lon, lat)] for n, lon, lat in LABELS],
    "home": [HOME[0], *ll(HOME[1], HOME[2])],
    "cells": cells,
    "population": summary["meta"]["population"],
    "years": summary["years"],
    "towns": towns[:5],
}
os.makedirs(OUT_DIR, exist_ok=True)
with open(os.path.join(OUT_DIR, "smokex_summary.js"), "w") as f:
    f.write("window.SMOKEX=window.SMOKEX||{};SMOKEX.summary=")
    json.dump(summary_js, f, separators=(",", ":"))
    f.write(";\n")

total = 0
for y in YEARS:
    d = json.load(open(os.path.join(IN_DIR, f"smoke_exposure_{y}.json")))
    plumes = []
    for day in d["plumes"]:
        day = day or {}
        plumes.append({den: path(rings) for den, rings in day.items()})
    year_js = {"dates": d["dates"], "people": d["people_heavy"],
               "dots": [block_flags(f) for f in d["dots_heavy"]], "plumes": plumes}
    out = os.path.join(OUT_DIR, f"smokex_{y}.js")
    with open(out, "w") as f:
        f.write(f"window.SMOKEX=window.SMOKEX||{{}};SMOKEX[{y}]=")
        json.dump(year_js, f, separators=(",", ":"))
        f.write(";\n")
    total += os.path.getsize(out)

print(f"viewBox 0 0 {W} {H}; {len(cells)} dots; towns: {[t['csd'] for t in towns[:5]]}")
print(f"Year files: {total / 1e6:.2f} MB in all; summary "
      f"{os.path.getsize(os.path.join(OUT_DIR, 'smokex_summary.js')) / 1e3:.0f} KB")
