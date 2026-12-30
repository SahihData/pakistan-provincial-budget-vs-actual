# load_budget_vs_actual.R  -  Pakistan Provincial Budget vs Actual FY2017-FY2026, version 1.1 (Sahih Data)
# Loads every CSV of this dataset with readr, turns coded columns into labelled factors,
# adds a numeric fiscal year (fy) and column labels, then runs a short example.
# Needs R 4.0+ and the readr package (install.packages("readr")). haven is optional:
# with it, the script also shows how to read the ready-made Stata .dta files.
#
# Run it from the repository folder, its r/ folder, or the folder that holds the CSVs
# (on Kaggle all files sit in one folder), or set SAHIH_DATA first:
#     Sys.setenv(SAHIH_DATA = "C:/path/to/the/csv/files")

suppressPackageStartupMessages(library(readr))

find_data_dir <- function() {
  env <- Sys.getenv("SAHIH_DATA")
  if (nzchar(env)) return(env)
  for (d in c("data", "../data", ".", "/kaggle/input/pakistan-provincial-budget-vs-actual-fy2017-fy2026", "/kaggle/input/datasets/faizan313354/pakistan-provincial-budget-vs-actual-fy2017-fy2026")) {
    if (file.exists(file.path(d, "provincial_budget_vs_actual_fy2017_fy2026_panel.csv"))) return(d)
  }
  stop("Cannot find provincial_budget_vs_actual_fy2017_fy2026_panel.csv. Set Sys.setenv(SAHIH_DATA = ...) to the folder that holds the CSVs.")
}
data_dir <- find_data_dir()
csv_path <- function(file, sub = "") {
  p <- file.path(data_dir, sub, file)
  if (nzchar(sub) && file.exists(p)) p else file.path(data_dir, file)
}
add_fy <- function(df) {
  if ("fiscal_year" %in% names(df) && all(grepl("^FY[0-9]{4}$", df$fiscal_year))) {
    pos <- match("fiscal_year", names(df))
    df$fy <- as.integer(substr(df$fiscal_year, 3, 6))
    attr(df$fy, "label") <- "Fiscal year ending June (2002 = FY2002 = Jul 2001-Jun 2002)"
    df <- df[, append(setdiff(names(df), "fy"), "fy", after = pos)]
  }
  df
}
set_labels <- function(df, labels) {
  for (v in names(labels)) attr(df[[v]], "label") <- labels[[v]]
  df
}

sahih <- list()

# ---- provincial_budget_vs_actual_fy2017_fy2026_panel.csv
df <- read_csv(csv_path("provincial_budget_vs_actual_fy2017_fy2026_panel.csv", ""), col_types = "cccdddddccccc", na = "", progress = FALSE)
df$province <- factor(df$province, levels = c("Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan"),
                 labels = c("Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan"))
stopifnot(!anyNA(df$province))
df$item <- factor(df$item, levels = c("current_total", "development", "total"),
                 labels = c("Current (non-development)", "Development", "Total"))
stopifnot(!anyNA(df$item))
df <- add_fy(df)
df <- set_labels(df, list(province = "Province", fiscal_year = "Fiscal year (FY2017 = Jul 2016-Jun 2017)", item = "Spending item", budget_estimate = "Budget estimate, Rs million", revised_estimate = "Revised estimate, Rs million", actual_province = "Actual, province's own accounts, Rs million", actual_finance_division = "Actual, Finance Division Fiscal Operations, Rs million", fd_actual_pct_of_budget = "Finance Division actual as % of budget estimate", budget_source = "Source of budget estimate", revised_source = "Source of revised estimate", actual_province_source = "Source of provincial actual", actual_fd_source = "Source of Finance Division actual", flags = "Flags and notes"))
sahih$provincial_budget_vs_actual_fy2017_fy2026_panel <- df

# ---- provincial_budget_revision_archive.csv
df <- read_csv(csv_path("provincial_budget_revision_archive.csv", ""), col_types = "ccccdccccccc", na = "", progress = FALSE)
df$province <- factor(df$province, levels = c("punjab", "sindh", "khyber_pakhtunkhwa", "balochistan"),
                 labels = c("Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan"))
stopifnot(!anyNA(df$province))
df <- add_fy(df)
df <- set_labels(df, list(province = "Province", fiscal_year = "Fiscal year the figure refers to", item = "Spending item (see codebook)", version = "Version: budget, revised, actual, etc.", rs_million = "Figure converted to Rs million", value_as_published = "Figure exactly as printed", unit_as_published = "Unit as printed", source_doc = "Publication", published = "When the publication came out", table = "Table or chart in the publication", read_method = "How the figure was read", note = "Notes"))
sahih$provincial_budget_revision_archive <- df

# ---- discrepancies.csv
df <- read_csv(csv_path("discrepancies.csv", ""), col_types = "cccccdcdcddc", na = "", progress = FALSE)
df$province <- factor(df$province, levels = c("punjab", "sindh", "khyber_pakhtunkhwa", "balochistan"),
                 labels = c("Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan"))
stopifnot(!anyNA(df$province))
df <- add_fy(df)
df <- set_labels(df, list(kind = "Kind of disagreement", province = "Province", fiscal_year = "Fiscal year", item = "Spending item", version = "Version", value_a = "Figure in source A, Rs million", source_a = "Source A", value_b = "Figure in source B, Rs million", source_b = "Source B", diff_rs_million = "Difference between the two figures, Rs million", pct = "Difference, %", likely_reason = "Likely reason"))
sahih$budget_vs_actual_discrepancies <- df

# ---- coverage.csv
df <- read_csv(csv_path("coverage.csv", ""), col_types = "ccccc", na = "", progress = FALSE)
df$province <- factor(df$province, levels = c("Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan"),
                 labels = c("Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan"))
stopifnot(!anyNA(df$province))
df <- add_fy(df)
df <- set_labels(df, list(province = "Province", fiscal_year = "Fiscal year", current_total = "Versions found, current (B R P F; - = not found)", development = "Versions found, development", total = "Versions found, total"))
sahih$budget_vs_actual_coverage <- df

# ======================================================================
# Example: main table
b <- sahih$provincial_budget_vs_actual_fy2017_fy2026_panel

# How much of the budget each province spent (Finance Division actuals, total spending)
tot <- subset(b, item == "Total")
print(aggregate(fd_actual_pct_of_budget ~ province, data = tot,
                FUN = function(x) round(c(mean = mean(x), min = min(x), max = max(x)), 1)))

# Is development spending cut more than current spending?
fit <- lm(fd_actual_pct_of_budget ~ province + item + fy, data = subset(b, item != "Total"))
print(summary(fit)$coefficients)

# ---- Optional: the same table from the ready-made Stata file (needs haven)
if (requireNamespace("haven", quietly = TRUE)) {
  dta <- Filter(file.exists, file.path(c("stata", "../stata", ".", data_dir, file.path(data_dir, "..", "stata")), "provincial_budget_vs_actual_fy2017_fy2026_panel.dta"))
  if (length(dta) > 0) {
    d <- haven::read_dta(dta[1])
    d$province <- haven::as_factor(d$province)
    stopifnot(nrow(d) == nrow(sahih$provincial_budget_vs_actual_fy2017_fy2026_panel))
    cat("Read", dta[1], "-", nrow(d), "rows\n")
  }
}
