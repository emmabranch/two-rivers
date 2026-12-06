# 03b_bigbar.R
# River chapter: did sockeye spawning above the Big Bar landslide fare worse
# after the slide than sockeye spawning below it?
#
# Background: a rock slide at Big Bar on the Fraser River, north of Lillooet,
# was found in June 2019. It partly blocked upstream migration in 2019, and
# fish passage works (including a fishway) followed in later years (verify).
# Every sockeye that spawns upstream of Big Bar has to pass it; sockeye
# spawning in the Thompson, Seton, Lillooet, Harrison, and lower Fraser
# tributaries do not.
#
# Data: the same cleaned NuSEDS file as R/03_sockeye.R
#   Carturan, B. & Peacock, S. (2026). Cleaned spawner survey data (v4).
#   Pacific Salmon Foundation. Zenodo. https://doi.org/10.5281/zenodo.19959144
#   Licence: CC BY 4.0. Derived from Fisheries and Oceans Canada NuSEDS
#   (Open Government Licence - Canada).
#
# Design (a controlled before-and-after comparison):
#   Unit:      a spawning stream in one year (spawners counted on the grounds)
#   Exposure:  stream lies above Big Bar
#   Periods:   before = 2015 to 2018, after = 2020 to 2023. The four years in
#              each period cover all four cycle lines once, so every stream and
#              cycle line is compared with itself four years later. 2019, the
#              year of the blockage, is left out of the main model and shown
#              on its own in the year-by-year model.
#   Model:     negative binomial regression of spawner counts with
#                - a fixed effect for each stream and cycle line (each stream's
#                  own level, allowing dominant and off years to differ),
#                - a fixed effect for each year (anything that hit the whole
#                  Fraser run in that year, such as ocean conditions),
#                - above x period: the measure of interest.
#              exp(above x period) is the ratio of the after/before change
#              above the slide to the after/before change below it (a ratio of
#              rate ratios). 1 means no difference; below 1 means streams above
#              the slide did worse.
#   Confidence intervals: Wald 95% intervals from the model.
#
# Run timing: sockeye return in timing groups (Early Stuart, Early Summer,
# Summer, Late). Timing is a likely confounder, because the groups faced
# different river and ocean conditions, but it lines up almost exactly with
# the exposure: Early Stuart and Summer runs are all above Big Bar and Late
# runs are all below it. Only the Early Summer group has streams on both
# sides. So timing cannot be adjusted for in the full model; instead,
# sensitivity analysis S1 compares like with like inside the Early Summer group.
#
# Sensitivity analyses:
#   S1. Early Summer timing group only (above vs below, same run timing)
#   S2. only streams counted in all eight study years
#   S3. after period 2021 to 2024 (dropping 2020, the year after the slide)
#
# Caveats: counts are spawners on the grounds (escapement), not total returns,
# so changes in fisheries also show up here. Survey methods and effort differ
# between streams and years. Fixed effects remove differences that stay
# constant within a stream and cycle line, but not changes in survey method
# over time.
#
# Run from the two-rivers RStudio project (Terminal: Rscript R/03b_bigbar.R).
# Output: data/processed/sockeye_bigbar.json

library(readr)
library(dplyr)
library(MASS)       # glm.nb()
library(here)
library(jsonlite)

select <- dplyr::select   # MASS also has a select()

# ---- 1. Read the cleaned NuSEDS file ----

file_name <- "2_nuseds_cuid_streamid_2026-02-20.csv"
candidates <- c(here("data", "raw", file_name),
                here("..", "bc-salmon-explorer", "data-raw", file_name))
raw_path <- candidates[file.exists(candidates)][1]
if (is.na(raw_path)) stop("Download ", file_name, " from https://doi.org/10.5281/zenodo.19959144 into data/raw/")

raw <- read_csv(raw_path,
                col_select = c("SPECIES_QUALIFIED", "region", "cuid", "cu_name_pse",
                               "streamid", "sys_nm", "Y_LAT", "X_LONGT", "Year", "MAX_ESTIMATE"),
                guess_max = 100000, show_col_types = FALSE)

# ---- 2. Above or below Big Bar ----

# Conservation units (CUs) whose spawning grounds are upstream of Big Bar
cu_above <- c("Takla-Trembleur-Early Stuart (cyclic)", "Takla-Trembleur-Stuart-Summer (cyclic)",
              "Fraser-Early Summer", "Francois-Fraser-Summer", "Nadina-Francois-Early Summer",
              "Bowron-Early Summer", "Quesnel-Summer (cyclic)", "Chilko-Summer",
              "Taseko-Early Summer")

# Records with no CU in the file (342 Fraser sockeye records) also have no
# stream id, so they are left out here, as in R/03_sockeye.R.

# Run timing group, read from the CU name
timing_of <- function(cu) {
  case_when(
    grepl("Early Stuart", cu) ~ "Early Stuart",
    grepl("Early Summer", cu) ~ "Early Summer",
    grepl("Late", cu)         ~ "Late",
    grepl("Summer", cu)       ~ "Summer",
    grepl("river-type", cu)   ~ "Late",     # Harrison and Widgeon river-type fish return late
    TRUE                      ~ "Unknown"
  )
}

streams <- raw |>
  filter(region == "Fraser",
         SPECIES_QUALIFIED %in% c("SEL", "SER"),   # lake-type and river-type sockeye
         !is.na(cuid), !is.na(streamid), !is.na(MAX_ESTIMATE)) |>
  mutate(year = as.integer(Year)) |>
  group_by(streamid, year) |>
  summarise(stream = first(sys_nm), cu = first(cu_name_pse),
            lat = first(Y_LAT), lon = first(X_LONGT),
            spawners = round(sum(MAX_ESTIMATE)), .groups = "drop") |>
  mutate(
    above  = cu %in% cu_above,
    timing = timing_of(cu),
    cycle  = year %% 4
  )

# ---- 3. Study years ----

before <- 2015:2018
after  <- 2020:2023

study <- streams |>
  filter(year %in% c(before, after)) |>
  mutate(after = as.integer(year %in% after),
         stream_cycle = paste(streamid, cycle)) |>
  # a stream and cycle line adds information only if it was counted in both periods
  group_by(stream_cycle) |>
  filter(n_distinct(after) == 2) |>
  ungroup()

# ---- 4. Models ----

fit_bigbar <- function(d) {
  # above_after = 1 for streams above Big Bar in the after period, else 0.
  # (Its main parts, "above" and "after", are absorbed by the fixed effects.)
  d <- d |> mutate(above_after = as.integer(above & after == 1))
  m <- glm.nb(spawners ~ factor(stream_cycle) + factor(year) + above_after,
              data = d, control = glm.control(maxit = 100))
  term <- "above_after"
  b  <- coef(m)[term]
  se <- sqrt(vcov(m)[term, term])
  list(rr = unname(exp(b)), lo = unname(exp(b - 1.96 * se)), hi = unname(exp(b + 1.96 * se)),
       p = unname(2 * pnorm(-abs(b / se))),
       streams = n_distinct(d$streamid), rows = nrow(d), theta = m$theta)
}

# Crude: same matched data, totals only (no model)
crude <- study |>
  group_by(above, after) |>
  summarise(spawners = sum(spawners), .groups = "drop")
crude_ratio <- function(a) {
  x <- crude |> filter(above == a)
  x$spawners[x$after == 1] / x$spawners[x$after == 0]
}
crude_rr <- crude_ratio(TRUE) / crude_ratio(FALSE)

main <- fit_bigbar(study)
s1   <- fit_bigbar(study |> filter(timing == "Early Summer"))

all8 <- study |>
  group_by(streamid) |>
  filter(n_distinct(year) == 8) |>
  ungroup()
s2 <- fit_bigbar(all8)

s3_data <- streams |>
  filter(year %in% c(before, 2021:2024)) |>
  mutate(after = as.integer(year >= 2021), stream_cycle = paste(streamid, cycle)) |>
  group_by(stream_cycle) |>
  filter(n_distinct(after) == 2) |>
  ungroup()
s3 <- fit_bigbar(s3_data)

# ---- 5. Year by year (for the chart) ----
# Each year from 2011 to 2024 compared with 2015 to 2018, above versus below,
# with the same stream-and-cycle and year fixed effects. 2019 shows the
# blockage year itself.

yby_data <- streams |>
  filter(year >= 2011) |>
  mutate(stream_cycle = paste(streamid, cycle),
         yr = factor(ifelse(year %in% before, "base", year))) |>
  group_by(stream_cycle) |>
  filter(any(year %in% before), n() >= 2) |>
  ungroup()
# above_yr: the year for streams above Big Bar, "base" otherwise
yby_data$above_yr <- relevel(factor(ifelse(yby_data$above, as.character(yby_data$yr), "base")),
                             ref = "base")
m_yby <- glm.nb(spawners ~ factor(stream_cycle) + factor(year) + above_yr,
                data = yby_data, control = glm.control(maxit = 100))
terms <- grep("^above_yr", names(coef(m_yby)), value = TRUE)
terms <- terms[!is.na(coef(m_yby)[terms])]
by_year <- tibble(
  year = as.integer(sub("above_yr", "", terms)),
  rr = exp(coef(m_yby)[terms]),
  lo = exp(coef(m_yby)[terms] - 1.96 * sqrt(diag(vcov(m_yby))[terms])),
  hi = exp(coef(m_yby)[terms] + 1.96 * sqrt(diag(vcov(m_yby))[terms]))
) |> arrange(year)

# ---- 6. Checks ----

fmt <- function(r) sprintf("%.2f (95%% CI %.2f to %.2f), %s; %d streams, %d stream-years",
                           r$rr, r$lo, r$hi, format.pval(r$p, digits = 2, eps = 0.001),
                           r$streams, r$rows)
message("\n--- Streams ---")
print(table(timing = study$timing, above = study$above))
print(streams |> filter(year %in% c(before, after)) |> distinct(streamid, above) |> count(above))

message("\n--- Crude (matched stream-cycles, totals) ---")
message(sprintf("Above: after/before %.2f; below: %.2f; ratio %.2f",
                crude_ratio(TRUE), crude_ratio(FALSE), crude_rr))

message("\n--- Ratio of rate ratios, above vs below Big Bar ---")
message("Main:                         ", fmt(main))
message("S1 Early Summer group only:    ", fmt(s1))
message("S2 streams counted all years: ", fmt(s2))
message("S3 after = 2021 to 2024:      ", fmt(s3))

message("\n--- Year by year vs 2015 to 2018 ---")
print(by_year |> mutate(across(rr:hi, \(x) round(x, 2))), n = Inf)

# ---- 7. Save ----

round_list <- function(r) lapply(r, \(x) if (is.numeric(x)) signif(x, 4) else x)
write_json(
  list(
    meta = list(
      question = "Did sockeye spawning above the Big Bar slide fare worse after 2019 than sockeye spawning below it?",
      measure = "Ratio of rate ratios (after/before change above Big Bar divided by the change below), negative binomial regression with stream-by-cycle and year fixed effects",
      before = before, after = after,
      note = "Spawners counted on the grounds (escapement), not total returns. Survey effort varies between streams and years.",
      source = "Carturan, B. & Peacock, S. (2026). Cleaned spawner survey data (v4). Pacific Salmon Foundation. https://doi.org/10.5281/zenodo.19959144. Derived from Fisheries and Oceans Canada NuSEDS.",
      licence = "CC BY 4.0 (cleaned data); Open Government Licence - Canada (NuSEDS)"
    ),
    crude = list(above = signif(crude_ratio(TRUE), 4), below = signif(crude_ratio(FALSE), 4),
                 ratio = signif(crude_rr, 4)),
    main = round_list(main),
    sensitivity = list(early_summer_only = round_list(s1), all_years = round_list(s2),
                       after_2021_2024 = round_list(s3)),
    by_year = by_year |> mutate(across(rr:hi, \(x) signif(x, 4)))
  ),
  here("data", "processed", "sockeye_bigbar.json"),
  auto_unbox = TRUE, digits = NA, pretty = TRUE
)
message("Saved: data/processed/sockeye_bigbar.json")
