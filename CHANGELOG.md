# Changelog

## 1.1 (30 December 2026)

Stata and R files. No figures changed.

- `stata/`: every table as a .dta file (Stata 14 or later) with variable labels, value labels for province and item, and a numeric fiscal year `fy`.
- `stata/load_budget_vs_actual.do`: builds the .dta files from the CSVs with all labels and runs a short example.
- `r/load_budget_vs_actual.R`: loads every CSV with readr, adds factors, labels and `fy`, and runs the same example.
- README: new section "Using it in Stata or R".

## 1.0 (30 December 2026)

First public release.

- Budget estimate, revised estimate, provincial actual and Finance Division actual for Punjab, Sindh, Khyber Pakhtunkhwa and Balochistan, FY2017-FY2026: current, development and total (120 rows).
- Revision archive of 1,419 published figures from 82 publications.
- Discrepancy log (115 cases), coverage table and Excel workbook with codebook.
