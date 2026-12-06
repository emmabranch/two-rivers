# 04a_exposure_explore.R
# Air chapter: "Who was under the smoke?" Data check only.
#
# Before building anything, this script checks three open data sources and
# gives a first look at the numbers:
#   1. Satellite smoke outlines, 1 May to 31 October, 2015 to 2025.
#      Source: NOAA/NESDIS Hazard Mapping System (HMS) Fire and Smoke Product.
#      Licence: public domain (US federal government data).
#   2. 2021 Census population by dissemination area (DA), from the 2021
#      Geographic Attribute File, BC extract on the BC Data Catalogue.
#      Source: Statistics Canada. Licence: Statistics Canada Open Licence.
#   3. The Fraser River watershed boundary.
#      Source: BC Freshwater Atlas, Named Watersheds.
#      Licence: Open Government Licence - British Columbia.
#
# Exposure definition (agreed 6 Dec 2026):
#   A DA counts as "under heavy smoke" on a day when its representative point
#   (a Statistics Canada point inside the DA) falls inside a plume that NOAA
#   analysts marked Heavy. People under heavy smoke that day = the sum of
#   2021 population in those DAs. Person-days = that count summed over days.
#   Note: HMS plumes describe smoke anywhere in the air column, not at ground
#   level, so this is a measure of exposure to overhead smoke, not of PM2.5
#   concentrations or of any health outcome.
#
# Study area: the Fraser watershed does not include Vancouver, Burnaby north
# of the ridge, the North Shore, or Port Moody (they drain to Burrard Inlet),
# so the numbers are given for two areas to choose between:
#   A. the Fraser watershed only
#   B. the Fraser watershed plus Metro Vancouver (census division 5915)
#
# Writes nothing to data/processed/. Downloads go to data/raw/ (not on GitHub).
# First run downloads about 2,000 small daily files and takes a while
# (roughly 10 to 30 minutes, depending on the connection). Later runs reuse them.
#
# Run from the two-rivers RStudio project.

library(sf)
library(dplyr)
library(readr)
library(bcdata)
library(here)

options(timeout = 600)
sf_use_s2(FALSE)

years   <- 2015:2025
raw_dir <- here("data", "raw", "hms")
dir.create(raw_dir, recursive = TRUE, showWarnings = FALSE)
hms_url <- "https://satepsanone.nesdis.noaa.gov/pub/FIRE/web/HMS/Smoke_Polygons/Shapefile"

# ---- 1. Study areas ----

# Fraser watershed, BC Albers (metres)
fraser <- bcdc_query_geodata("WHSE_BASEMAPPING.FWA_NAMED_WATERSHEDS_POLY") |>
  filter(GNIS_NAME == "Fraser River") |>
  collect() |>
  st_transform(3005) |>
  st_union()

# ---- 2. Population: 2021 census, one point per DA ----

gaf_file <- here("data", "raw", "census_2021_gaf_bc.csv")
if (!file.exists(gaf_file)) {
  download.file(
    "https://catalogue.data.gov.bc.ca/dataset/4ed0c389-43ed-4b00-b1be-7c259f47b6a0/resource/6c8eeb86-bb56-48e8-b734-0d25d6a51a7b/download/2021_92-151_x_bc.csv",
    gaf_file, mode = "wb"
  )
}

# The file has one row per dissemination block; add blocks up to their DA
das <- read_csv(gaf_file, show_col_types = FALSE,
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

das$in_fraser <- lengths(st_within(das, fraser)) > 0
das$in_metro  <- das$cduid == "5915"
das <- das |> filter(in_fraser | in_metro)

pop_a <- sum(das$pop[das$in_fraser])
pop_b <- sum(das$pop)

# ---- 3. Smoke: heavy plumes for each day, May to October ----

# Older files store density as a number (5, 16, 27); newer ones as words
density_label <- function(x) {
  num  <- suppressWarnings(as.numeric(as.character(x)))
  word <- tolower(trimws(as.character(x)))
  case_when(
    num == 5  | word == "light"  ~ "Light",
    num == 16 | word == "medium" ~ "Medium",
    num == 27 | word == "heavy"  ~ "Heavy",
    TRUE ~ "Unknown"
  )
}

# Returns the day's heavy plumes (BC Albers), an empty geometry if there were
# none, or NULL if NOAA has no file for that day
read_heavy <- function(d) {
  ymd <- format(d, "%Y%m%d")
  ydir <- file.path(raw_dir, format(d, "%Y"))
  dir.create(ydir, showWarnings = FALSE)
  zip <- file.path(ydir, paste0("hms_smoke", ymd, ".zip"))
  if (!file.exists(zip)) {
    url <- sprintf("%s/%s/%s/hms_smoke%s.zip", hms_url, format(d, "%Y"), format(d, "%m"), ymd)
    ok <- tryCatch({ download.file(url, zip, mode = "wb", quiet = TRUE); TRUE },
                   error = function(e) FALSE, warning = function(w) FALSE)
    if (!ok) { unlink(zip); return(NULL) }
  }
  exdir <- file.path(ydir, ymd)
  if (!dir.exists(exdir)) unzip(zip, exdir = exdir)
  shp <- list.files(exdir, pattern = "\\.shp$", full.names = TRUE, recursive = TRUE)[1]
  if (is.na(shp)) return(NULL)
  x <- tryCatch(st_read(shp, quiet = TRUE), error = function(e) NULL)
  if (is.null(x)) return(NULL)
  if (is.na(st_crs(x))) st_crs(x) <- 4326
  dens_col <- intersect(c("Density", "DENSITY", "density"), names(x))[1]
  if (is.na(dens_col) || nrow(x) == 0) return(st_sfc(crs = 3005))
  x <- x[density_label(x[[dens_col]]) == "Heavy", ]
  if (nrow(x) == 0) return(st_sfc(crs = 3005))
  close_rings(st_geometry(x)) |> st_make_valid() |> st_transform(3005)
}

# Some older HMS files have plume outlines whose last point does not repeat the
# first, which GEOS rejects. Close each ring, and drop any ring too short to be
# an area (fewer than 4 points once closed).
close_ring <- function(m) {
  if (nrow(m) > 0 && any(m[1, ] != m[nrow(m), ])) m <- rbind(m, m[1, ])
  m
}
close_rings <- function(g) {
  if (any(st_is(g, "MULTIPOLYGON"))) g <- st_cast(g, "POLYGON")
  fixed <- lapply(g, function(p) {
    rings <- lapply(unclass(p), close_ring)
    rings <- rings[vapply(rings, nrow, integer(1)) >= 4]
    if (length(rings) == 0) return(NULL)
    st_polygon(rings)
  })
  fixed <- fixed[!vapply(fixed, is.null, logical(1))]
  st_sfc(fixed, crs = st_crs(g))
}

dates <- unlist(lapply(years, function(y) {
  as.character(seq(as.Date(paste0(y, "-05-01")), as.Date(paste0(y, "-10-31")), by = "day"))
}))
dates <- as.Date(dates)

daily <- vector("list", length(dates))
das$heavy_days <- 0   # per-DA tally of heavy days, for the community check below
for (i in seq_along(dates)) {
  if (i %% 50 == 1) message("Smoke files: ", i, " of ", length(dates), " (", dates[i], ")")
  heavy <- read_heavy(dates[i])
  if (is.null(heavy)) {
    daily[[i]] <- tibble(date = dates[i], file = FALSE, heavy_any = NA,
                         people_a = NA_real_, people_b = NA_real_)
    next
  }
  under <- if (length(heavy) == 0) rep(FALSE, nrow(das)) else lengths(st_within(das, heavy)) > 0
  daily[[i]] <- tibble(
    date      = dates[i],
    file      = TRUE,
    heavy_any = any(under),
    people_a  = sum(das$pop[under & das$in_fraser]),
    people_b  = sum(das$pop[under])
  )
  das$heavy_days <- das$heavy_days + under
}
daily <- bind_rows(daily)

# ---- 4. Checks ----

message("\n--- Sources ---")
message("Fraser watershed area: ", round(as.numeric(st_area(fraser)) / 1e4 / 1e6, 1), " million ha")
message("DAs in area A (Fraser watershed): ", sum(das$in_fraser), "; population ", format(pop_a, big.mark = ","))
message("DAs in area B (plus Metro Vancouver): ", nrow(das), "; population ", format(pop_b, big.mark = ","))
message("Days requested: ", nrow(daily), "; days with no NOAA file: ", sum(!daily$file))
if (any(!daily$file)) print(table(format(daily$date[!daily$file], "%Y")))

message("\n--- Days with heavy smoke over at least one populated DA, by month (area B) ---")
daily |>
  filter(file, heavy_any) |>
  with(table(year  = format(date, "%Y"),
             month = factor(format(date, "%b"), levels = month.abb[5:10]))) |>
  print()

message("\n--- By year ---")
by_year <- daily |>
  filter(file) |>
  group_by(year = format(date, "%Y")) |>
  summarise(
    heavy_days        = sum(heavy_any),
    person_days_a     = sum(people_a),
    days_per_person_a = round(sum(people_a) / pop_a, 1),
    person_days_b     = sum(people_b),
    days_per_person_b = round(sum(people_b) / pop_b, 1),
    worst_day         = date[which.max(people_b)],
    worst_day_people_b = max(people_b),
    .groups = "drop"
  )
print(by_year, n = Inf, width = Inf)

message("\n--- Communities with the most heavy-smoke days, all years (population-weighted mean per census subdivision) ---")
das |>
  st_drop_geometry() |>
  group_by(csd) |>
  summarise(heavy_days = round(sum(heavy_days * pop) / sum(pop), 1),
            pop = sum(pop),
            .groups = "drop") |>
  filter(pop >= 5000) |>
  arrange(desc(heavy_days)) |>
  print(n = 15)
