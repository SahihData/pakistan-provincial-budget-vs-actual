* load_budget_vs_actual.do  -  Pakistan Provincial Budget vs Actual FY2017-FY2026, version 1.1 (Sahih Data)
* Loads every CSV of this dataset, adds value and variable labels, saves a .dta for each,
* then opens the main table and runs a short example. Works in Stata 14 or later.
*
* Run it from the repository folder, from its stata/ folder, or from the folder that holds the CSVs
* (on Kaggle all files sit in one folder). Or set the folder yourself first:
*     global SAHIH_DATA "C:/path/to/the/csv/files"
* The .dta files are saved to the current folder unless you set  global SAHIH_OUT "path".
* Ready-made .dta files ship with the dataset, so you can also just  use  them.

version 14
clear all
set more off

local datadir "$SAHIH_DATA"
if "`datadir'" == "" {
    foreach d in "data" "../data" "." "/kaggle/input/pakistan-provincial-budget-vs-actual-fy2017-fy2026" "/kaggle/input/datasets/faizan313354/pakistan-provincial-budget-vs-actual-fy2017-fy2026" {
        if "`datadir'" == "" {
            capture confirm file "`d'/provincial_budget_vs_actual_fy2017_fy2026_panel.csv"
            if !_rc local datadir "`d'"
        }
    }
}
if "`datadir'" == "" {
    display as error "Cannot find provincial_budget_vs_actual_fy2017_fy2026_panel.csv. Set  global SAHIH_DATA  to the folder that holds the CSVs."
    exit 601
}
local outdir "$SAHIH_OUT"
if "`outdir'" == "" local outdir "."
display as text "Reading CSVs from: `datadir'"

* ---- provincial_budget_vs_actual_fy2017_fy2026_panel.csv  ->  provincial_budget_vs_actual_fy2017_fy2026_panel.dta
local f "`datadir'/provincial_budget_vs_actual_fy2017_fy2026_panel.csv"
import delimited using "`f'", varnames(1) bindquotes(strict) encoding("utf-8") case(preserve) clear stringcols(1 2 3 9 10 11 12 13) numericcols(4 5 6 7 8)
label define province 1 `"Punjab"' 2 `"Sindh"' 3 `"Khyber Pakhtunkhwa"' 4 `"Balochistan"', replace
generate byte _code = .
replace _code = 1 if province == `"Punjab"'
replace _code = 2 if province == `"Sindh"'
replace _code = 3 if province == `"Khyber Pakhtunkhwa"'
replace _code = 4 if province == `"Balochistan"'
assert !missing(_code) if province != ""
order _code, after(province)
drop province
rename _code province
label values province province
label define item 1 `"Current (non-development)"' 2 `"Development"' 3 `"Total"', replace
generate byte _code = .
replace _code = 1 if item == `"current_total"'
replace _code = 2 if item == `"development"'
replace _code = 3 if item == `"total"'
assert !missing(_code) if item != ""
order _code, after(item)
drop item
rename _code item
label values item item
generate int fy = real(substr(fiscal_year, 3, 4))
order fy, after(fiscal_year)
label variable province `"Province"'
label variable fiscal_year `"Fiscal year (FY2017 = Jul 2016-Jun 2017)"'
label variable fy `"Fiscal year ending June (2002 = FY2002 = Jul 2001-Jun 2002)"'
label variable item `"Spending item"'
label variable budget_estimate `"Budget estimate, Rs million"'
label variable revised_estimate `"Revised estimate, Rs million"'
label variable actual_province `"Actual, province's own accounts, Rs million"'
label variable actual_finance_division `"Actual, Finance Division Fiscal Operations, Rs million"'
label variable fd_actual_pct_of_budget `"Finance Division actual as % of budget estimate"'
label variable budget_source `"Source of budget estimate"'
label variable revised_source `"Source of revised estimate"'
label variable actual_province_source `"Source of provincial actual"'
label variable actual_fd_source `"Source of Finance Division actual"'
label variable flags `"Flags and notes"'
label data `"Provincial budget vs actual FY2017-FY2026 (Rs million) - Sahih Data v1.1"'
compress
save "`outdir'/provincial_budget_vs_actual_fy2017_fy2026_panel.dta", replace

* ---- provincial_budget_revision_archive.csv  ->  provincial_budget_revision_archive.dta
local f "`datadir'/provincial_budget_revision_archive.csv"
import delimited using "`f'", varnames(1) bindquotes(strict) encoding("utf-8") case(preserve) clear stringcols(1 2 3 4 6 7 8 9 10 11 12) numericcols(5)
label define province 1 `"Punjab"' 2 `"Sindh"' 3 `"Khyber Pakhtunkhwa"' 4 `"Balochistan"', replace
generate byte _code = .
replace _code = 1 if province == `"punjab"'
replace _code = 2 if province == `"sindh"'
replace _code = 3 if province == `"khyber_pakhtunkhwa"'
replace _code = 4 if province == `"balochistan"'
assert !missing(_code) if province != ""
order _code, after(province)
drop province
rename _code province
label values province province
generate int fy = real(substr(fiscal_year, 3, 4))
order fy, after(fiscal_year)
label variable province `"Province"'
label variable fiscal_year `"Fiscal year the figure refers to"'
label variable fy `"Fiscal year ending June (2002 = FY2002 = Jul 2001-Jun 2002)"'
label variable item `"Spending item (see codebook)"'
label variable version `"Version: budget, revised, actual, etc."'
label variable rs_million `"Figure converted to Rs million"'
label variable value_as_published `"Figure exactly as printed"'
label variable unit_as_published `"Unit as printed"'
label variable source_doc `"Publication"'
label variable published `"When the publication came out"'
label variable table `"Table or chart in the publication"'
label variable read_method `"How the figure was read"'
label variable note `"Notes"'
label data `"Provincial budget revision archive: every published figure - Sahih Data v1.1"'
compress
save "`outdir'/provincial_budget_revision_archive.dta", replace

* ---- discrepancies.csv  ->  budget_vs_actual_discrepancies.dta
local f "`datadir'/discrepancies.csv"
import delimited using "`f'", varnames(1) bindquotes(strict) encoding("utf-8") case(preserve) clear stringcols(1 2 3 4 5 7 9 12) numericcols(6 8 10 11)
label define province 1 `"Punjab"' 2 `"Sindh"' 3 `"Khyber Pakhtunkhwa"' 4 `"Balochistan"', replace
generate byte _code = .
replace _code = 1 if province == `"punjab"'
replace _code = 2 if province == `"sindh"'
replace _code = 3 if province == `"khyber_pakhtunkhwa"'
replace _code = 4 if province == `"balochistan"'
assert !missing(_code) if province != ""
order _code, after(province)
drop province
rename _code province
label values province province
generate int fy = real(substr(fiscal_year, 3, 4))
order fy, after(fiscal_year)
label variable kind `"Kind of disagreement"'
label variable province `"Province"'
label variable fiscal_year `"Fiscal year"'
label variable fy `"Fiscal year ending June (2002 = FY2002 = Jul 2001-Jun 2002)"'
label variable item `"Spending item"'
label variable version `"Version"'
label variable value_a `"Figure in source A, Rs million"'
label variable source_a `"Source A"'
label variable value_b `"Figure in source B, Rs million"'
label variable source_b `"Source B"'
label variable diff_rs_million `"Difference between the two figures, Rs million"'
label variable pct `"Difference, %"'
label variable likely_reason `"Likely reason"'
label data `"Provincial budget vs actual: where official documents disagree - Sahih Data v1.1"'
compress
save "`outdir'/budget_vs_actual_discrepancies.dta", replace

* ---- coverage.csv  ->  budget_vs_actual_coverage.dta
local f "`datadir'/coverage.csv"
import delimited using "`f'", varnames(1) bindquotes(strict) encoding("utf-8") case(preserve) clear stringcols(1 2 3 4 5)
label define province 1 `"Punjab"' 2 `"Sindh"' 3 `"Khyber Pakhtunkhwa"' 4 `"Balochistan"', replace
generate byte _code = .
replace _code = 1 if province == `"Punjab"'
replace _code = 2 if province == `"Sindh"'
replace _code = 3 if province == `"Khyber Pakhtunkhwa"'
replace _code = 4 if province == `"Balochistan"'
assert !missing(_code) if province != ""
order _code, after(province)
drop province
rename _code province
label values province province
generate int fy = real(substr(fiscal_year, 3, 4))
order fy, after(fiscal_year)
label variable province `"Province"'
label variable fiscal_year `"Fiscal year"'
label variable fy `"Fiscal year ending June (2002 = FY2002 = Jul 2001-Jun 2002)"'
label variable current_total `"Versions found, current (B R P F; - = not found)"'
label variable development `"Versions found, development"'
label variable total `"Versions found, total"'
label data `"Provincial budget vs actual: versions found per province and year - Sahih Data v"'
compress
save "`outdir'/budget_vs_actual_coverage.dta", replace

* ======================================================================
* Example: main table
use "`outdir'/provincial_budget_vs_actual_fy2017_fy2026_panel.dta", clear
describe, short

* One panel unit per province and item, yearly
egen panel_id = group(province item), label
xtset panel_id fy

* How much of the budget each province spent (Finance Division actuals, total spending)
tabstat fd_actual_pct_of_budget if item == 3, by(province) statistics(mean min max) format(%5.1f)

* Is development spending cut more than current spending?
regress fd_actual_pct_of_budget i.province i.item fy if item < 3
