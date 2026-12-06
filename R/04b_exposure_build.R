# 04b_exposure_build.R
# Air chapter: "Who was under the smoke?" Builds the data the scroll draws from.
#
# Sources and licences (checked in 04a_exposure_explore.R):
#   - Smoke: NOAA/NESDIS Hazard Mapping System (HMS) Fire and Smoke Product,
#     daily analyst-drawn plumes marked Light, Medium, or Heavy.
#     Licence: public domain (US federal government data).
#   - Population: Statistics Canada, 2021 Census Geographic Attribute File
#     (BC extract, BC Data Catalogue). Licence: Statistics Canada Open Licence.
#   - Study area: BC Freshwater Atlas, Named Watersheds (Fraser River), plus
#     Metro Vancouver (census division 5915). Licence: Open Government
#     Licence - British Columbia.
#
# Definitions (agreed 6 Dec 2026):
#   - Seasons: 1 May to 31 October, 2015 to 2025.
#   - A dissemination area (DA) is "under heavy smoke" on a day when its
#     Statistics Canada representative point lies inside a Heavy plume.
#   - People under heavy smoke that day = sum of 2021 DA population under it.
#     The same 2021 population is used for every year (a fixed denominator).
#   - Person-days = people under heavy smoke, summed over the season.
#   - Heavy-smoke days per resident = person-days / study area population
#     (the population-weighted mean number of heavy-smoke days).
#   - HMS plumes describe smoke anywhere in the air column, not at ground
#     level. These are counts of people under overhead smoke, not PM2.5
#     concentrations and not health outcomes.
#
# Drawing:
#   - People are drawn as dotwork on a 5 km grid (BC Albers). Each grid cell
#     with people gets one dot, sized by its population. A cell is drawn as
#     "under heavy smoke" when at least half of its population is.
#     The counter uses the DA-level numbers, not the cells.
#   - All three plume densities are kept for drawing; only Heavy is counted.
#   - Coordinates are BC Albers (EPSG:3005) in kilometres, rounded, so the
#     page can draw them with a simple scale and no map library.
#
# Needs the downloads from 04a_exposure_explore.R (run that first).
# Run from the two-rivers project folder.
# Outputs:
#   data/processed/smoke_exposure_summary.json   study area, dots, yearly numbers, communities
#   data/processed/smoke_exposure_YYYY.json      one per year: daily counts, dot flags, plumes

library(sf)
library(dplyr)
library(readr)
library(bcdata)
library(jsonlite)
library(here)

sf_use_s2(FALSE)

years     <- 2015:2025
cell_km   <- 5      # dotwork grid spacing
simplify_m <- 2500  # plume outline simplification, metres
raw_dir   <- here("data", "raw", "hms")
out_dir   <- here("data", "processed")

# ---- 1. Study area ----

fraser <- bcdc_query_geodata("WHSE_BASEMAPPING.FWA_NAMED_WATERSHEDS_POLY") |>
  filter(GNIS_NAME == "Fraser River") |>
  collect() |>
  st_transform(3005) |>
  st_union()

# ---- 2. Population by DA, and the dotwork grid ----

das <- read_csv(here("data", "raw", "census_2021_gaf_bc.csv"), show_col_types = FALSE,
                col_types = cols(.default = col_character())) |>
  transmute(
    dauid = DAUID_ADIDU,
    cduid = CDUID_DRIDU,
    csd   = CSDNAME_SDRNOM,
    lat   = as.numeric(DARPLAT_ADLAT),
    lon   = as.numeric(DARPLONG_ADLONG),
    pop   = as.numeric(DBPOP2021_IDPOP2021)
  ) |>
  group_by(dauid, cduid, csd, lat, lon) |>
  summarise(pop = sum(pop, na.rm = TRUE), .groups = "drop") |>
  st_as_sf(coords = c("lon", "lat"), crs = 4326) |>
  st_transform(3005)

das <- das[lengths(st_within(das, fraser)) > 0 | das$cduid == "5915", ]
das <- das[das$pop > 0, ]
pop_total <- sum(das$pop)

# Study area outline for drawing (watershed plus Metro Vancouver DAs' division)
metro <- bcdc_query_geodata("WHSE_LEGAL_ADMIN_BOUNDARIES.ABMS_REGIONAL_DISTRICTS_SP") |>
  filter(ADMIN_AREA_NAME == "Metro Vancouver Regional District") |>
  collect() |>
  st_transform(3005) |>
  st_union()
study <- st_union(fraser, metro) |>
  st_simplify(dTolerance = 2000, preserveTopology = TRUE)

# Snap each DA to the centre of its 5 km grid cell
cell_m <- cell_km * 1000
xy <- st_coordinates(das)
das$cx <- (floor(xy[, 1] / cell_m) + 0.5) * cell_m
das$cy <- (floor(xy[, 2] / cell_m) + 0.5) * cell_m

cells <- das |>
  st_drop_geometry() |>
  group_by(cx, cy) |>
  summarise(pop = sum(pop), .groups = "drop") |>
  arrange(desc(cy), cx) |>
  mutate(cell = row_number())
das <- das |> left_join(cells |> select(cx, cy, cell), by = c("cx", "cy"))

# ---- 3. Daily plumes ----

# Older files store density as a number (5, 16, 27); newer ones as words
density_label <- function(x) {
  num  <- suppressWarnings(as.numeric(as.character(x)))
  word <- tolower(trimws(as.character(x)))
  case_when(
    num == 5  | word == "light"  ~ "Light",
    num == 16 | word == "medium" ~ "Medium",
    num == 27 | word == "heavy"  ~ "Heavy",
    TRUE ~ NA_character_
  )
}

# Some older HMS files have plume outlines whose last point does not repeat the
# first, which GEOS rejects. Close each ring, and drop rings too short to be
# an area (fewer than 4 points once closed).
close_ring <- function(m) {
  if (nrow(m) > 0 && any(m[1, ] != m[nrow(m), ])) m <- rbind(m, m[1, ])
  m
}
close_rings <- function(g) {
  keep <- rep(TRUE, length(g))
  fixed <- lapply(seq_along(g), function(i) {
    rings <- lapply(unclass(g[[i]]), close_ring)
    rings <- rings[vapply(rings, nrow, integer(1)) >= 4]
    if (length(rings) == 0) { keep[i] <<- FALSE; return(st_polygon()) }
    st_polygon(rings)
  })
  list(geom = st_sfc(fixed, crs = st_crs(g)), keep = keep)
}

# Drawing window: the study area plus a margin, so plumes drift in from outside
window <- st_as_sfc(st_bbox(st_buffer(study, 100000)))

# Returns the day's plumes (BC Albers) with a density column, a zero-row sf
# if there was no smoke, or NULL if NOAA has no file for that day.
# Files were downloaded by 04a_exposure_explore.R.
read_day <- function(d) {
  ymd <- format(d, "%Y%m%d")
  exdir <- file.path(raw_dir, format(d, "%Y"), ymd)
  shp <- list.files(exdir, pattern = "\\.shp$", full.names = TRUE, recursive = TRUE)[1]
  if (is.na(shp)) return(NULL)
  x <- tryCatch(suppressWarnings(st_read(shp, quiet = TRUE)), error = function(e) NULL)
  if (is.null(x)) return(NULL)
  empty <- st_sf(density = character(0), geometry = st_sfc(crs = 3005))
  dens_col <- intersect(c("Density", "DENSITY", "density"), names(x))[1]
  if (is.na(dens_col) || nrow(x) == 0) return(empty)
  if (is.na(st_crs(x))) st_crs(x) <- 4326
  if (any(st_is(x, "MULTIPOLYGON"))) x <- suppressWarnings(st_cast(x, "POLYGON"))
  dens <- density_label(x[[dens_col]])
  fixed <- close_rings(st_geometry(x))
  x <- st_sf(density = dens[fixed$keep], geometry = fixed$geom[fixed$keep])
  x <- x[!is.na(x$density), ]
  if (nrow(x) == 0) return(empty)
  x <- x |> st_make_valid() |> st_transform(3005)
  x <- suppressWarnings(st_intersection(x, window))
  x[!st_is_empty(x), ]
}

# Polygon rings as arrays of [x, y] in km, one decimal. g is an sfc; any
# geometry collections left by st_make_valid() are reduced to their polygons.
rings_km <- function(g) {
  g <- suppressWarnings(st_collection_extract(g, "POLYGON"))
  g <- suppressWarnings(st_cast(st_cast(g, "MULTIPOLYGON"), "POLYGON"))
  unlist(lapply(g, function(p) lapply(p, function(m) round(m[, 1:2] / 1000, 1))),
         recursive = FALSE)
}

# ---- 4. One file per year ----

by_year <- list()
das$heavy_days <- 0

for (y in years) {
  message("Building ", y)
  dates <- seq(as.Date(paste0(y, "-05-01")), as.Date(paste0(y, "-10-31")), by = "day")
  n_cells <- nrow(cells)
  people  <- rep(NA_real_, length(dates))
  dots    <- character(length(dates))   # cells under heavy smoke, as a 0/1 string
  plumes  <- vector("list", length(dates))

  for (i in seq_along(dates)) {
    x <- read_day(dates[i])
    if (is.null(x)) { dots[i] <- NA_character_; next }   # no NOAA file
    heavy <- st_union(x$geometry[x$density == "Heavy"])
    under <- if (length(heavy) == 0 || all(st_is_empty(heavy))) rep(FALSE, nrow(das)) else
      lengths(st_within(das, heavy)) > 0
    people[i] <- sum(das$pop[under])
    das$heavy_days <- das$heavy_days + under

    share <- tapply(das$pop * under, das$cell, sum) / tapply(das$pop, das$cell, sum)
    flag  <- rep(0L, n_cells)
    flag[as.integer(names(share))] <- as.integer(share >= 0.5)
    dots[i] <- paste(flag, collapse = "")

    # Simplified outlines, merged to one shape per density, for drawing
    if (nrow(x) > 0) {
      merged <- x |>
        st_simplify(dTolerance = simplify_m, preserveTopology = TRUE) |>
        st_make_valid() |>
        group_by(density) |>
        summarise(.groups = "drop")
      merged <- merged[!st_is_empty(merged), ]
      plumes[[i]] <- setNames(lapply(seq_len(nrow(merged)), function(k) rings_km(merged$geometry[k])),
                             merged$density)
    } else {
      plumes[[i]] <- list()
    }
  }

  ok <- !is.na(people)
  worst <- which.max(replace(people, !ok, -1))
  by_year[[as.character(y)]] <- list(
    year = y,
    days_with_file = sum(ok),
    heavy_days = sum(people[ok] > 0),
    person_days = sum(people[ok]),
    days_per_resident = round(sum(people[ok]) / pop_total, 1),
    worst_day = if (sum(people[ok]) > 0) format(dates[worst]) else NA,
    worst_day_people = if (sum(people[ok]) > 0) people[worst] else 0
  )

  write_json(
    list(
      year = y,
      dates = format(dates),
      people_heavy = people,
      dots_heavy = dots,
      plumes = plumes
    ),
    file.path(out_dir, paste0("smoke_exposure_", y, ".json")),
    auto_unbox = TRUE, na = "null", digits = NA
  )
}

# ---- 5. Summary file ----

communities <- das |>
  st_drop_geometry() |>
  group_by(csd) |>
  summarise(heavy_days = round(sum(heavy_days * pop) / sum(pop), 1),
            pop = sum(pop), .groups = "drop") |>
  filter(pop >= 5000) |>
  arrange(desc(heavy_days))

write_json(
  list(
    meta = list(
      title = "Who was under the smoke? Fraser watershed and Metro Vancouver, May to October 2015 to 2025",
      units = "Coordinates in km, BC Albers (EPSG:3005). Population: 2021 Census.",
      definition = paste(
        "A dissemination area is under heavy smoke on a day when its representative point lies inside a plume NOAA analysts marked Heavy.",
        "Plumes show smoke anywhere in the air column, not at ground level.",
        "Counts use 2021 population for every year."
      ),
      sources = list(
        list(name = "NOAA/NESDIS Hazard Mapping System Fire and Smoke Product", licence = "Public domain (US government)"),
        list(name = "Statistics Canada, 2021 Census Geographic Attribute File", licence = "Statistics Canada Open Licence"),
        list(name = "BC Freshwater Atlas, Named Watersheds; BC Regional Districts", licence = "Open Government Licence - British Columbia")
      ),
      cell_km = cell_km,
      population = pop_total
    ),
    study_area = rings_km(study),
    cells = lapply(seq_len(nrow(cells)), function(i)
      c(round(cells$cx[i] / 1000, 1), round(cells$cy[i] / 1000, 1), cells$pop[i])),
    years = unname(by_year),
    communities = communities
  ),
  file.path(out_dir, "smoke_exposure_summary.json"),
  auto_unbox = TRUE, na = "null", digits = NA
)

# ---- 6. Checks ----

message("\n--- Checks ---")
message("Population in study area: ", format(pop_total, big.mark = ","),
        " (04a gave 3,330,684)")
message("Dot cells: ", nrow(cells), "; largest cell: ", format(max(cells$pop), big.mark = ","), " people")
print(bind_rows(by_year) |> select(year, heavy_days, days_per_resident, worst_day, worst_day_people))
message("Communities (5,000 people or more), most heavy-smoke days first:")
print(head(communities, 10))
sizes <- file.size(list.files(out_dir, pattern = "^smoke_exposure_", full.names = TRUE))
message("Files written: ", length(sizes), "; total ", round(sum(sizes) / 1e6, 1),
        " MB; largest ", round(max(sizes) / 1e6, 2), " MB")
