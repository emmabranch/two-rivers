# 03c_sockeye_journey.R
# River chapter: how far Fraser sockeye swim, and how few streams carry the run.
#
# 1. Distance: for every Fraser sockeye spawning stream, the distance along
#    the river network from the sea (the Fraser mouth) to the spawning site,
#    and the elevation of the site.
# 2. Concentration: in each cycle year (2014, 2018, 2022), how many streams
#    hold half of the spawners counted.
#
# Data:
#   Spawners: Carturan, B. & Peacock, S. (2026). Cleaned spawner survey data
#     (v4). Pacific Salmon Foundation. Zenodo.
#     https://doi.org/10.5281/zenodo.19959144. Licence: CC BY 4.0. Derived from
#     Fisheries and Oceans Canada NuSEDS (Open Government Licence - Canada).
#   River network: BC Freshwater Atlas Stream Network
#     (WHSE_BASEMAPPING.FWA_STREAM_NETWORKS_SP), via the bcdata package.
#     Licence: Open Government Licence - British Columbia.
#
# Method (distance):
#   Each NuSEDS stream carries a Freshwater Atlas watershed code, such as
#   100-458399-638146 (Fraser, then Quesnel River, then Horsefly River). The
#   code lists the chain of rivers from the sea to the stream. For each river
#   in a chain, the script downloads its main flow line from the Freshwater
#   Atlas, then:
#     - finds where the river joins its parent (the first point of its line)
#       and how far up the parent that is (route measure, in metres), and
#     - adds these up from the sea.
#   The spawning site is the NuSEDS stream location, placed on the nearest
#   point of its own river. Lake-shore sites (for example on Quesnel and
#   Shuswap lakes) can be far from their river's main line, which runs
#   through the middle of the lake; when a site is more than 2 km from it,
#   the site is instead placed on the nearest Freshwater Atlas line within
#   5 km that belongs to the same river system (often a small creek entering
#   the lake beside it). Distances are to the nearest vertex of the line
#   (vertices are tens of metres apart), so they are rounded to whole km.
#   Elevation comes from the Z values of the Freshwater Atlas lines.
#   NuSEDS gives one point per stream, so for long spawning reaches this is a
#   single representative point, not the full spread of spawning.
#
# Downloads are cached in data/raw/fwa/ (not on GitHub). First run makes
# about 250 small requests and takes a few minutes.
#
# Run from the two-rivers RStudio project (Terminal: Rscript R/03c_sockeye_journey.R).
# Outputs: data/processed/sockeye_journey.json (distances and summaries)
#          data/processed/sockeye_rivers.json  (river lines for the map)

library(readr)
library(dplyr)
library(sf)
library(bcdata)
library(here)
library(jsonlite)

sf_use_s2(FALSE)
cache_dir <- here("data", "raw", "fwa")
dir.create(cache_dir, recursive = TRUE, showWarnings = FALSE)

# ---- 1. Spawning streams ----

file_name <- "2_nuseds_cuid_streamid_2026-02-20.csv"
candidates <- c(here("data", "raw", file_name),
                here("..", "bc-salmon-explorer", "data-raw", file_name))
raw_path <- candidates[file.exists(candidates)][1]
if (is.na(raw_path)) stop("Download ", file_name, " from https://doi.org/10.5281/zenodo.19959144 into data/raw/")

sockeye <- read_csv(raw_path,
                    col_select = c("SPECIES_QUALIFIED", "region", "cuid", "cu_name_pse", "streamid",
                                   "sys_nm", "FWA_WATERSHED_CDE", "Y_LAT", "X_LONGT", "Year",
                                   "MAX_ESTIMATE"),
                    guess_max = 100000, show_col_types = FALSE) |>
  filter(region == "Fraser",
         SPECIES_QUALIFIED %in% c("SEL", "SER"),   # lake-type and river-type sockeye
         !is.na(cuid), !is.na(streamid))

streams <- sockeye |>
  group_by(streamid) |>
  summarise(stream = first(sys_nm), cu = first(cu_name_pse),
            wscode = first(FWA_WATERSHED_CDE),
            lat = first(Y_LAT), lon = first(X_LONGT), .groups = "drop") |>
  mutate(wscode = sub("(-000000)+$", "", wscode))   # drop the empty trailing parts

message("Streams: ", nrow(streams), "; without a watershed code or location: ",
        sum(is.na(streams$wscode) | is.na(streams$lat)))
streams <- streams |> filter(!is.na(wscode), !is.na(lat), !is.na(lon))

# ---- 2. Freshwater Atlas main flow lines, one river at a time ----

pad_code <- function(code) {
  parts <- strsplit(code, "-")[[1]]
  paste(c(parts, rep("000000", 21 - length(parts))), collapse = "-")
}

# Main flow line of the river with this watershed code, ordered from its mouth
# upstream. Side channels share the code but have their own blue line key, so
# only segments where BLUE_LINE_KEY equals WATERSHED_KEY are kept.
get_river <- function(code) {
  f <- file.path(cache_dir, paste0(code, ".rds"))
  if (file.exists(f)) return(readRDS(f))
  # The BC Data Catalogue occasionally drops a request, so try up to 4 times
  for (attempt in 1:4) {
    x <- tryCatch(
      bcdc_query_geodata("WHSE_BASEMAPPING.FWA_STREAM_NETWORKS_SP") |>
        filter(FWA_WATERSHED_CODE == !!pad_code(code)) |>
        select(BLUE_LINE_KEY, WATERSHED_KEY, DOWNSTREAM_ROUTE_MEASURE, LENGTH_METRE, GNIS_NAME) |>
        collect(),
      error = function(e) NULL)
    if (!is.null(x)) break
    Sys.sleep(5 * attempt)
  }
  if (is.null(x)) stop("Could not download the Freshwater Atlas line for ", code)
  if (nrow(x) > 0) {
    x <- x |>
      filter(BLUE_LINE_KEY == WATERSHED_KEY) |>
      arrange(DOWNSTREAM_ROUTE_MEASURE) |>
      st_transform(3005)
  }
  saveRDS(x, f)
  x
}

# Route measure (metres from the river's own mouth) and elevation of the
# point on a river nearest to pt (an sfc point in BC Albers)
locate_on <- function(river, pt) {
  i <- st_nearest_feature(pt, river)
  xyz <- st_coordinates(river[i, ])[, 1:3, drop = FALSE]
  p <- st_coordinates(pt)[1, 1:2]
  k <- which.min((xyz[, 1] - p[1])^2 + (xyz[, 2] - p[2])^2)
  along <- if (k == 1) 0 else sum(sqrt(diff(xyz[1:k, 1])^2 + diff(xyz[1:k, 2])^2))
  list(measure = river$DOWNSTREAM_ROUTE_MEASURE[i] + along,
       elev = xyz[k, 3],
       snap_m = sqrt(sum((xyz[k, 1:2] - p)^2)))
}

# First point of a river's main line: where it meets its parent
mouth_of <- function(river) {
  xy <- st_coordinates(river[1, ])[1, 1:2]
  st_sfc(st_point(xy), crs = 3005)
}

# Distance from the sea to the mouth of each river, worked out from the
# Fraser upward and remembered as it goes
mouth_km <- c("100" = 0)
join_km <- c("100" = 0)   # where each river joins its parent, in km up the parent
river_cache <- list()
river <- function(code) {
  if (is.null(river_cache[[code]])) river_cache[[code]] <<- get_river(code)
  river_cache[[code]]
}
dist_to_mouth <- function(code) {
  if (!is.na(mouth_km[code])) return(mouth_km[[code]])
  parent <- sub("-[0-9]{6}$", "", code)
  r <- river(code); p <- river(parent)
  if (nrow(r) == 0 || nrow(p) == 0) return(NA_real_)
  j <- locate_on(p, mouth_of(r))$measure / 1000
  m <- j + dist_to_mouth(parent)
  join_km[code] <<- j
  mouth_km[code] <<- m
  m
}

# Fallback for sites far from their own river's main line: the nearest main
# flow line within 5 km whose watershed code starts with the site's own code
near_site <- function(pt, code, id) {
  f <- file.path(cache_dir, paste0("near_", id, ".rds"))
  if (file.exists(f)) {
    x <- readRDS(f)
  } else {
    site <- st_as_sf(pt)
    x <- NULL
    for (attempt in 1:4) {
      x <- tryCatch(
        bcdc_query_geodata("WHSE_BASEMAPPING.FWA_STREAM_NETWORKS_SP") |>
          filter(DWITHIN(site, 5000, "meters")) |>
          select(FWA_WATERSHED_CODE, BLUE_LINE_KEY, WATERSHED_KEY, DOWNSTREAM_ROUTE_MEASURE) |>
          collect(),
        error = function(e) NULL)
      if (!is.null(x)) break
      Sys.sleep(5 * attempt)
    }
    if (is.null(x)) stop("Could not download Freshwater Atlas lines near stream ", id)
    saveRDS(x, f)
  }
  if (nrow(x) == 0) return(NULL)
  x <- x |>
    mutate(code = sub("(-000000)+$", "", FWA_WATERSHED_CODE)) |>
    filter(BLUE_LINE_KEY == WATERSHED_KEY) |>
    filter(code == !!code | startsWith(code, paste0(!!code, "-"))) |>
    st_transform(3005)
  if (nrow(x) == 0) return(NULL)
  loc <- locate_on(x, pt)
  i <- st_nearest_feature(pt, x)
  list(km = dist_to_mouth(x$code[i]) + loc$measure / 1000,
       elev_m = loc$elev, snap_m = loc$snap_m, placed_on = x$code[i],
       site_km = loc$measure / 1000)
}

# ---- 3. Distance and elevation for each spawning site ----

pts <- st_as_sf(streams, coords = c("lon", "lat"), crs = 4326, remove = FALSE) |>
  st_transform(3005)

res <- vector("list", nrow(pts))
for (i in seq_len(nrow(pts))) {
  if (i %% 25 == 1) message("Streams: ", i, " of ", nrow(pts))
  code <- pts$wscode[i]
  r <- river(code)
  if (nrow(r) == 0) {
    res[[i]] <- tibble(km = NA_real_, elev_m = NA_real_, snap_m = NA_real_,
                       placed_on = NA_character_, site_km = NA_real_)
    next
  }
  loc <- locate_on(r, st_geometry(pts)[i])
  out <- tibble(km = dist_to_mouth(code) + loc$measure / 1000,
                elev_m = loc$elev, snap_m = loc$snap_m, placed_on = code,
                site_km = loc$measure / 1000)
  if (loc$snap_m > 2000) {
    alt <- near_site(st_geometry(pts)[i], code, pts$streamid[i])
    if (!is.null(alt) && alt$snap_m < loc$snap_m) out <- as_tibble(alt)
  }
  res[[i]] <- out
}
streams <- bind_cols(streams, bind_rows(res)) |>
  mutate(km = round(km), elev_m = round(elev_m), site_km = round(site_km, 2))

# ---- 3b. River lines for the map ----
# For each river on a route, its main line from its mouth up to the highest
# point any route needs (the farthest spawning site on it, or the farthest
# tributary joining it). Coordinates in BC Albers km, with the route measure
# (km from that river's mouth) as a third value; vertices thinned to about
# one every 1 km, which is finer than the map can show.

need_km <- c(tapply(streams$site_km, streams$placed_on, max, na.rm = TRUE))
for (code in names(join_km)[names(join_km) != "100"]) {
  parent <- sub("-[0-9]{6}$", "", code)
  need_km[parent] <- max(need_km[parent], join_km[[code]], na.rm = TRUE)
}

river_line <- function(code, upto) {
  r <- river(code)
  pts <- do.call(rbind, lapply(seq_len(nrow(r)), function(i) {
    xy <- st_coordinates(r[i, ])[, 1:2, drop = FALSE]
    m <- r$DOWNSTREAM_ROUTE_MEASURE[i] + c(0, cumsum(sqrt(rowSums(diff(xy)^2))))
    cbind(xy / 1000, m / 1000)
  }))
  pts <- pts[pts[, 3] <= upto + 1, , drop = FALSE]
  keep <- c(TRUE, diff(floor(pts[, 3])) > 0)   # about one vertex per km
  keep[nrow(pts)] <- TRUE
  round(pts[keep, , drop = FALSE], 2)
}
rivers <- lapply(names(need_km), function(code) {
  list(code = code, join_km = round(join_km[[code]], 2),
       pts = river_line(code, need_km[[code]]))
})

# ---- 4. Spawners in the cycle years, and summaries ----

cycle_years <- c(2014, 2018, 2022)

counts <- sockeye |>
  filter(Year %in% cycle_years, !is.na(MAX_ESTIMATE)) |>
  group_by(streamid, year = as.integer(Year)) |>
  summarise(spawners = sum(MAX_ESTIMATE), .groups = "drop")

# NuSEDS can list one place more than once (for example the Adams River has
# separate records for its Early Summer and Late runs). For counting how many
# places hold the run, records are joined by stream name.

# Spawner-weighted quantile (each fish counts once)
wquantile <- function(x, w, q) {
  o <- order(x); x <- x[o]; w <- w[o]
  x[which(cumsum(w) / sum(w) >= q)[1]]
}

summaries <- lapply(cycle_years, function(y) {
  d <- counts |> filter(year == y, spawners > 0) |> left_join(streams, by = "streamid")
  located <- d |> filter(!is.na(km))
  by_place <- d |> group_by(stream) |> summarise(spawners = sum(spawners), km = first(km))
  sorted <- sort(by_place$spawners, decreasing = TRUE)
  list(
    year = y,
    spawners = sum(d$spawners),
    streams = nrow(by_place),
    streams_located = nrow(located),
    spawners_located = sum(located$spawners),
    fish_km = sum(located$spawners * located$km),
    median_km = wquantile(located$km, located$spawners, 0.5),
    median_elev_m = wquantile(located$elev_m, located$spawners, 0.5),
    # concentration: smallest number of streams holding half, and 90%, of spawners
    streams_half = which(cumsum(sorted) >= sum(sorted) / 2)[1],
    streams_90 = which(cumsum(sorted) >= 0.9 * sum(sorted))[1],
    top = by_place |> arrange(desc(spawners)) |> head(5) |>
      transmute(stream, spawners, share = spawners / sum(d$spawners), km)
  )
})

# ---- 5. Checks ----

message("\n--- Locating streams ---")
message("Located: ", sum(!is.na(streams$km)), " of ", nrow(streams))
message("Snap distance (m), median and max: ", round(median(streams$snap_m, na.rm = TRUE)),
        ", ", round(max(streams$snap_m, na.rm = TRUE)))
message("Sites placed on a nearby line in the same river system: ",
        sum(streams$placed_on != streams$wscode, na.rm = TRUE))
message("Sites still more than 2 km from any line used:")
print(streams |> filter(snap_m > 2000) |> select(stream, wscode, snap_m, km), n = Inf)
message("Check point: Fraser mouth to Lytton (Thompson confluence) about 270 km (verify)")
print(streams |> filter(grepl("^(CHILKO RIVER|ADAMS RIVER|HORSEFLY RIVER|WEAVER CREEK|EARLY STUART)", stream) |
                          stream %in% c("CHILKO RIVER", "ADAMS RIVER", "HORSEFLY RIVER")) |>
        select(stream, km, elev_m), n = Inf)
message("Farthest 5:")
print(streams |> arrange(desc(km)) |> head(5) |> select(stream, cu, km, elev_m))

for (s in summaries) {
  message(sprintf("\n%d: %s spawners in %d places (%d records located). Half in %d streams, 90%% in %d.",
                  s$year, format(s$spawners, big.mark = ","), s$streams, s$streams_located,
                  s$streams_half, s$streams_90))
  message(sprintf("  Fish-km: %.0f million; median trip %d km; median spawning elevation %d m",
                  s$fish_km / 1e6, s$median_km, s$median_elev_m))
  print(s$top)
}

# ---- 6. Save ----

write_json(
  list(
    meta = list(
      measure = "River distance from the Fraser mouth to each spawning stream (km), and elevation (m), from the BC Freshwater Atlas; spawners counted on the grounds",
      note = "One NuSEDS point per stream; distances to that point along the Freshwater Atlas main flow lines.",
      source = paste("Carturan, B. & Peacock, S. (2026). Cleaned spawner survey data (v4). Pacific Salmon Foundation.",
                     "https://doi.org/10.5281/zenodo.19959144. Derived from Fisheries and Oceans Canada NuSEDS.",
                     "BC Freshwater Atlas Stream Network, Province of British Columbia."),
      licence = "CC BY 4.0 (cleaned data); Open Government Licence - Canada (NuSEDS); Open Government Licence - British Columbia (Freshwater Atlas)"
    ),
    summaries = summaries,
    streams = streams |>
      left_join(tidyr::pivot_wider(counts, names_from = year, values_from = spawners,
                                   names_prefix = "y"), by = "streamid") |>
      select(-streamid, -snap_m) |>
      mutate(lat = round(lat, 3), lon = round(lon, 3))
  ),
  here("data", "processed", "sockeye_journey.json"),
  auto_unbox = TRUE, na = "null", digits = NA
)
message("Saved: data/processed/sockeye_journey.json")

write_json(
  list(
    meta = list(
      note = "Freshwater Atlas main lines used by the sockeye routes, BC Albers (EPSG:3005) km; third value is km from that river's mouth. join_km is where the river joins its parent.",
      source = "BC Freshwater Atlas Stream Network, Province of British Columbia",
      licence = "Open Government Licence - British Columbia"
    ),
    rivers = rivers
  ),
  here("data", "processed", "sockeye_rivers.json"),
  auto_unbox = TRUE, digits = NA
)
message("Saved: data/processed/sockeye_rivers.json (",
        round(file.size(here("data", "processed", "sockeye_rivers.json")) / 1e3), " KB)")
