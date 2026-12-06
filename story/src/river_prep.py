"""river_prep.py

River chapter, "The run": turns the R outputs into one small JavaScript data
file that story/scroll-test.html loads with a <script> tag.

Reads (made by R/03c_sockeye_journey.R):
    data/processed/sockeye_journey.json   spawning sites, distances, spawners
    data/processed/sockeye_rivers.json    Freshwater Atlas river lines on the routes
and, for the map frame, data/processed/smoke_exposure_summary.json, so the
rivers line up exactly with the Air chapter's basin map.
Writes:
    story/js/river_run.js   (window.RIVER)

Each spawning site gets a route: up the Fraser from its mouth to where the
next river on its chain joins, up that river, and so on to the site. To keep
the file small, a site stores only its chain of rivers and how far up each
one to go; the page joins the river lines into a route, with km from the sea
at every vertex, so every fish moves at the same speed in real river km.

Dots: one dot per 10,000 spawners in the year shown. Dots are shared out
between sites by largest remainder, so the dot total matches the year's
total; sites with fewer fish than one dot are still drawn as spawning places.

Run from the repository root:  python3 story/src/river_prep.py
"""

import json
import math
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IN_DIR = os.path.join(ROOT, "data", "processed")
OUT = os.path.join(ROOT, "story", "js", "river_run.js")
YEARS = [2014, 2018, 2022]
FISH_PER_DOT = 10000
W = 600

# ---- Map frame: same as story/src/exposure_prep.py ----
summary = json.load(open(os.path.join(IN_DIR, "smoke_exposure_summary.json")))
outline = [r for r in summary["study_area"] if len(r) >= 10]
xs = [p[0] for r in outline for p in r]
ys = [p[1] for r in outline for p in r]
PAD = 12
x0, x1 = min(xs) - PAD, max(xs) + PAD
y0, y1 = min(ys) - PAD, max(ys) + PAD
K = W / (x1 - x0)


def P(x, y):
    """BC Albers km to viewBox units."""
    return round((x - x0) * K, 1), round((y1 - y) * K, 1)


journey = json.load(open(os.path.join(IN_DIR, "sockeye_journey.json")))
rivers = {r["code"]: r for r in json.load(open(os.path.join(IN_DIR, "sockeye_rivers.json")))["rivers"]}


# River lines in viewBox units, each vertex [x, y, km from that river's mouth]
codes = sorted(rivers)
idx = {c: k for k, c in enumerate(codes)}
river_out = []
for c in codes:
    flat = []
    for x, y, m in rivers[c]["pts"]:
        vx, vy = P(x, y)
        flat += [vx, vy, round(m, 1)]
    river_out.append({"pts": flat, "level": c.count("-")})


def chain_of(code, site_km):
    """The rivers from the sea to a site, and how far up each one to go."""
    parts = code.split("-")
    chain = ["-".join(parts[:k]) for k in range(1, len(parts) + 1)]
    ends = [rivers[chain[k + 1]]["join_km"] if k + 1 < len(chain) else site_km
            for k in range(len(chain))]
    return [idx[c] for c in chain], [round(e, 2) for e in ends]


# ---- Sites with spawners in any of the years ----
sites = []
for s in journey["streams"]:
    counts = {y: (s.get(f"y{y}") or 0) for y in YEARS}
    if s.get("km") is None or s.get("placed_on") is None or not any(counts.values()):
        continue
    ch, ends = chain_of(s["placed_on"], s["site_km"])
    # the route length should match the R script's distance (rounded km)
    assert abs(sum(ends) - s["km"]) < 2, (s["stream"], sum(ends), s["km"])
    sites.append({"name": s["stream"].title(), "km": s["km"], "elev": s["elev_m"],
                  "chain": ch, "ends": ends, "n": [round(counts[y]) for y in YEARS]})


def share_dots(counts):
    """Largest remainder: whole dots per site that add up to the year's total."""
    total = sum(counts)
    n = round(total / FISH_PER_DOT)
    raw = [c / total * n for c in counts]
    dots = [math.floor(v) for v in raw]
    order = sorted(range(len(raw)), key=lambda k: raw[k] - dots[k], reverse=True)
    for k in order[: n - sum(dots)]:
        dots[k] += 1
    return dots


dots = {y: share_dots([s["n"][k] for s in sites]) for k, y in enumerate(YEARS)}

out = {
    "years": YEARS,
    "fish_per_dot": FISH_PER_DOT,
    "sites": sites,
    "dots": {str(y): dots[y] for y in YEARS},
    "rivers": river_out,
    "summaries": [{k: v for k, v in s.items() if k != "top"} for s in journey["summaries"]],
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as f:
    f.write("window.RIVER=")
    json.dump(out, f, separators=(",", ":"))
    f.write(";\n")

print(f"{len(sites)} sites; dots per year: {[sum(dots[y]) for y in YEARS]}; "
      f"{len(river_out)} rivers; {os.path.getsize(OUT) / 1e3:.0f} KB")
