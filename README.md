# Punjab Education Funding, 2025-26: federal and provincial schemes, overlaps and school running money

Where Punjab's education money came from in 2025-26 and where it went: the federal government's higher education projects in Punjab, Punjab's own higher education schemes, the schemes that both governments fund at the same time, the province's education current budget, and how district education authorities split their spending between salaries and running costs. Every figure is taken from a Government of Pakistan or Government of Punjab publication and carries its document and page.

- **Coverage:** Punjab, fiscal year 2025-26 (July 2025 to June 2026); district education authority actuals for 2023-24, the latest audited year
- **Tables:** 5 CSV files, 132 rows in all
- **Unit:** Rs million, nominal
- **Version:** 1.0, released 2 January 2027
- **Published by:** Sahih Data
- **Compiled by:** Faizan Ali

This is the third Sahih Data dataset. It is not an official statistic and is not endorsed by any of the publishers.

## What it shows

- **Three schemes are funded by both governments.** Student laptops: the federal Prime Minister's Laptop Scheme gets Rs 500m in 2025-26 and Punjab's two laptop programmes get Rs 15,100m, Rs 15,600m together. Ghazi University, Dera Ghazi Khan: the federal and Punjab schemes had spent Rs 1,156m and Rs 854m by June 2025. Emerson University, Multan: Punjab approved its upgrade in February 2025 and the federal government approved a Rs 920m academic block in June 2025.
- **Punjab's education current budget is Rs 669,767m** (provincial departments Rs 148,314m plus the district education authorities' grant Rs 521,453m). The extra running money for schools in 18 districts is Rs 16,355m, about 2.4% of it.
- **District education authorities spent 95.1% of their money on salaries in 2023-24**, 3.0% on running costs and 1.9% on development (all 36 districts, audited). Lahore spent 1.9% on running costs; Rajanpur spent 12.0%.

"Funded by both" means the same benefit or institution appears in both development programmes. The project documents (PC-1s) are not public, so it is not proof of double payment.

## Files

| File | What it holds |
|---|---|
| `data/punjab_education_overlap_schemes_2025_26.csv` | 7 scheme rows where the federal PSDP and the Punjab ADP fund the same benefit or university, each quoted word for word from the books |
| `data/federal_psdp_hec_projects_punjab_2025_26.csv` | 28 federal PSDP 2025-26 Higher Education Commission rows: 26 projects located in Punjab (Rs 4,429m in 2025-26) and 2 national schemes that reach Punjab (laptops, PAK-USAID scholarships) |
| `data/punjab_hed_adp_schemes_2025_26.csv` | All 76 schemes of Punjab's Higher Education Department in the ADP 2025-26, with every column of the ADP Book; allocations sum to Rs 39,500m |
| `data/punjab_education_current_spending_2025_26.csv` | 15 lines on education current spending and school running money, from the Annual Budget Statement, Current Expenditure books, ADP Highlights and White Paper |
| `data/punjab_dea_actual_spending_2023_24.csv` | Audited actual spending of district education authorities in 2023-24, split into salary, non-salary and development: South (17), North (19), all 36, and Hafizabad, Lahore and Rajanpur |
| `data/punjab_education_funding_2025_26.xlsx` | All five tables as one workbook, with read-me, codebook and flags sheets |
| `docs/codebook.md` | Every column of every table |
| `docs/sources.md` | Every publication used and what came from it |
| `scripts/` | The Python scripts that read the budget books and rebuild every file |
| `stata/*.dta` | Every table as a Stata file (Stata 14 or later), with variable labels |
| `stata/load_punjab_education_funding.do` | Do-file that builds the .dta files from the CSVs, with all labels, and runs a short example |
| `r/load_punjab_education_funding.R` | R script that loads every CSV with labels and runs the same example |

## Using it in Stata or R

**Stata:** open a ready-made file, for example `use stata/punjab_education_overlap_schemes_2025_26.dta`, or run `do stata/load_punjab_education_funding.do` from the repository folder to rebuild every .dta from the CSVs and run the example. On Kaggle all files sit in one folder, and the do-file finds the CSVs there too; elsewhere set `global SAHIH_DATA "path"` first.

**R:** `source("r/load_punjab_education_funding.R")` puts every table in the list `sahih_edu` and runs the example. It needs the readr package; with haven installed it also reads a .dta file.

The example shows what each government put into the schemes both of them fund, and how district education authorities split their spending.

The Stata and R files hold the same values as the CSVs. They add only this coding:

| Variable | Coding |
|---|---|
| `government` | Overlap table only: 1 Federal; 2 Punjab (a factor in R) |
| `fy` | District education authority table only: fiscal year as a number, the year it ends (2024 = July 2023 to June 2024) |

## How each row was checked (`check_flag`)

| Value | Meaning |
|---|---|
| `quoted_verbatim` | The row was quoted word for word from the official PDF |
| `checked_against_pdf_text` | Matched by script, figure for figure, against the text of the PSDP 2025-26 PDF (28 of 28 rows, no mismatch). Each row also passes two sums: cost minus spending to June 2025 equals the throw-forward, and foreign plus local equals the total |
| `parsed_from_official_text` | Read from the text of the official document: by script for whole tables, by hand for single lines. Whole tables were checked against printed totals (the 76 ADP allocations sum to the Rs 39,500m in ADP Highlights p.6) |
| `calculated` | Calculated from other rows of the same table; the calculation is in the row |

## Read before using

- **The district education authorities' grant is printed as one line.** The Rs 521,453m grant (revised estimate Rs 484,496m) has no salary and running-cost split in the provincial books (Current Expenditure Vol-II p.1656). The 2023-24 audited split is the closest official guide; it is two years older. District-level 2025-26 budgets were not found, and audits of 2025-26 accounts are not out yet.
- **The 18-district non-salary block is extra money, not all school running money.** Regular running costs sit inside the district authorities' grant.
- **Prior-year figures are not all the same kind.** `prior_year_basis` says whether each is a 2024-25 budget estimate, an ADP allocation or a figure as printed in the White Paper.
- **Federal scheme names are short forms.** The PSDP serial number is the key; the overlap table quotes the full names.
- **Rounding in the audits:** the audit reports print parts and totals rounded separately, so salary plus non-salary plus development can differ from the printed total by up to Rs 0.01m.
- **How school council (NSB) money moves:** the North audit (DEA Gujrat, p.340) says these funds came from the Finance Department and were passed to schools' NSB accounts. Whether all of it is counted in each authority's non-salary line is not stated.

## Left out on purpose

- PSDP item 406, National Sports City Narowal: sports, not education.
- PSDP item 429, labs at five engineering universities in several provinces (including UET Lahore and Taxila; cost Rs 6,636.506m, Rs 500m in 2025-26): Punjab's share is not shown separately.
- The girls' stipend line (A03977): its column position in the budget book text could not be read reliably.

## Rebuilding

The budget books are not included; `docs/sources.md` lists each one. Save their text with `pdftotext -layout`, then run, with Python 3, pandas and openpyxl:

```
python3 scripts/parse_adp_higher_education.py <ADP Book text> punjab_hed_adp_2025_26.csv
python3 scripts/check_psdp_rows.py <PSDP 2025-26 text> federal_psdp_2025_26_hec_in_punjab.csv
python3 scripts/build_release.py scripts/working <release folder>
python3 scripts/gen_scripts.py <release folder>
```

The overlap rows, the current-spending lines and the audit figures were typed from the books by hand, with their pages, and are kept in `scripts/working/`, the CSVs that `build_release.py` reads.

## Sources and credit

Figures are taken from publications of the Planning Commission (Ministry of Planning, Development and Special Initiatives), Government of Pakistan; the Finance Department and the Planning and Development Board, Government of Punjab; and the Auditor-General of Pakistan. The full list is in `docs/sources.md`. Rights in those publications stay with their publishers. Please cite them as well as this dataset.

## Licence

- **Data, codebook, flags, notes and documentation:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/). You may share and adapt them, including commercially, as long as you credit this dataset.
- **Scripts in `scripts/`:** MIT licence.

The licence covers this compilation and the work added to it. It does not grant any right in the source publications themselves. See `LICENSE.md`.

If you are a publisher of one of the sources and want a figure changed or removed, open an issue or write to affenay999@gmail.com.

## How to cite

> Faizan Ali (2027). *Punjab Education Funding, 2025-26: federal and provincial schemes, overlaps and school running money* (Version 1.0) [Data set]. Sahih Data. https://github.com/SahihData/punjab-education-funding-2025-26 (also on Kaggle: https://www.kaggle.com/datasets/faizan313354/punjab-education-funding-2025-26). Compiled from Planning Commission, Government of Punjab and Auditor-General of Pakistan publications.

A machine-readable citation is in `CITATION.cff`. Also from Sahih Data: *Pakistan Fiscal Panel, FY2002-FY2026* (https://github.com/SahihData/pakistan-fiscal-panel) and *Pakistan Provincial Budget vs Actual Spending, FY2017-FY2026* (https://github.com/SahihData/pakistan-provincial-budget-vs-actual).

## Corrections

Found an error? Open an issue with the table, the row and the page of the source publication. Corrections are listed in `CHANGELOG.md`.
