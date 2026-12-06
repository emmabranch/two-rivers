# Story source files

These Python scripts draw the illustrations (as SVG) and build `story/scroll-test.html`.
They were written in a Claude workspace, so the file paths inside them point to that
workspace (`/root/...` and `/mnt/user-data/uploads/...`). To rebuild, update those paths
to this repository first.

| File | What it makes |
|---|---|
| `art_sumas.py` | Sumas Prairie flood scene (also `story/art-test.html`) |
| `hero_frames.py` | Fraser and Eden opening frames (also `story/hero-test.html`) |
| `smoke_prep.py` | Projects the 2018 PM2.5 stations and NOAA smoke plumes for the map card |
| `build_scroll.py` | Joins all scenes (source, canyon, flood, dyke) into one tall SVG and fills the template |
| `scroll_template.html` | Page layout, cards, mini river, F/E switch, flood and smoke replays |
| `motif_raindrop.py` | The split raindrop motif mockups |
| `exposure_prep.py` | Turns the R smoke exposure outputs into `story/js/smokex_*.js` for the "Who was under the smoke?" map (paths already point to this repository; run from the repository root) |
| `river_prep.py` | Turns the R sockeye outputs (`sockeye_journey.json`, `sockeye_rivers.json`) into `story/js/river_run.js` for "The run" map (run from the repository root) |

Order to rebuild: `art_sumas.py` and `hero_frames.py` are imported by `build_scroll.py`;
run `smoke_prep.py` first, then `build_scroll.py`.
