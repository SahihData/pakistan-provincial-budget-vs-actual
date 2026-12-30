"""Budget vs actual panel + release files for Sahih Data dataset 2.
Usage: python3 -I build_release.py <folder with budget_revision_archive.csv and discrepancies.csv> <out folder>
Panel rule per province x year x item (current_total, development, total):
  budget_estimate  = first published (the year's own budget document); a table beats a chart
  revised_estimate = last published revised estimate (normally the next year's document)
  actual_province  = last published provincial actual (not provisional)
  actual_finance_division = Finance Division Fiscal Operations July-June (total = current + development, no statistical discrepancy)
"""
import csv, os, sys
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
A = list(csv.DictReader(open(os.path.join(SRC, "budget_revision_archive.csv"), encoding="utf-8")))
D = list(csv.DictReader(open(os.path.join(SRC, "discrepancies.csv"), encoding="utf-8")))
PROV = ["punjab", "sindh", "khyber_pakhtunkhwa", "balochistan"]
NAME = {"punjab": "Punjab", "sindh": "Sindh", "khyber_pakhtunkhwa": "Khyber Pakhtunkhwa", "balochistan": "Balochistan"}
YEARS = [f"FY{y}" for y in range(2017, 2027)]
ITEMS = ["current_total", "development", "total"]

def pubkey(r):  # order of publication: budget documents by their year; Finance Division reports come after the year ends
    d = r["published"]
    if not d: return int(r["fiscal_year"][2:]) + 0.5
    mon = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    return int(d.split()[-1]) + (mon.index(d.split()[0]) / 12 if d.split()[0] in mon else 0.4)

by = defaultdict(list)
for r in A:
    by[(r["province"], r["fiscal_year"], r["item"], r["version"])].append(r)

# Balochistan FY2017-FY2024: development budget estimate only from the 2026-27 paper's charts (outlay minus non-development)
for yr in YEARS:
    t = [r for r in by.get(("balochistan", yr, "total", "budget_estimate"), []) if r["read_method"] == "chart_label"]
    c = [r for r in by.get(("balochistan", yr, "current_total", "budget_estimate"), []) if r["read_method"] == "chart_label"]
    if t and c and not [r for r in by.get(("balochistan", yr, "development", "budget_estimate"), []) if r["read_method"] != "chart_label"]:
        v = float(t[0]["rs_million"]) - float(c[0]["rs_million"])
        r = dict(t[0], item="development", rs_million=round(v, 3), value_as_published="", read_method="derived",
                 note="budget outlay minus non-development, both read from chart labels (Fig-8, Fig-10)")
        by[("balochistan", yr, "development", "budget_estimate")].append(r)
        A.append(r)

def pick(rows, first=True):
    if not rows: return None
    for methods in (("pdf_text", "app_text", "image_read"), ("derived",), ("chart_label",)):  # printed table figures first
        pool = [r for r in rows if r["read_method"] in methods]
        if pool: break
    pool = sorted(pool, key=pubkey)
    return pool[0] if first else pool[-1]

def label(r):
    if r is None: return ""
    s = r["source_doc"] + (f" ({r['table']})" if r["table"] else "")
    return s

panel = []
for p in PROV:
    for yr in YEARS:
        for it in ITEMS:
            be = pick(by.get((p, yr, it, "budget_estimate"), []), True)
            re_ = pick(by.get((p, yr, it, "revised_estimate"), []), False)
            ap = pick(by.get((p, yr, it, "actual"), []), False)
            if it == "total":
                fc = by.get((p, yr, "current_total", "actual_finance_division"), [])
                fd = by.get((p, yr, "development", "actual_finance_division"), [])
                fdv = float(fc[0]["rs_million"]) + float(fd[0]["rs_million"]) if fc and fd else None
            else:
                f = by.get((p, yr, it, "actual_finance_division"), [])
                fdv = float(f[0]["rs_million"]) if f else None
            flags = []
            for r in (be, re_, ap):
                if r and r["read_method"] == "chart_label": flags.append("from chart label")
                if r and r["read_method"] == "image_read": flags.append("read by eye from a scanned page")
                if r and r["read_method"] == "derived": flags.append("derived: " + r["note"].split(";")[0])
            if p == "punjab" and it == "current_total": flags.append("excludes Account-II food operations")
            if p == "sindh" and it == "total" and ap:
                rv = [r for r in by.get((p, yr, "total", "budget_revised_audited"), [])]
                flags.append("actual from Sindh's audited statements, which cover more than Budget at a Glance"
                             + (f"; the same statement's revised budget is {float(rv[0]['rs_million']):,.0f}, so actual is {100*float(ap['rs_million'])/float(rv[0]['rs_million']):.1f}% of it" if rv else ""))
            if p == "khyber_pakhtunkhwa" and it in ("current_total", "total") and ap:
                flags.append("KP actuals count debt principal and Ways & Means repayment as current")
            if p == "balochistan" and it == "development" and be is not None and be["read_method"] == "derived":
                ps = [r for r in by.get((p, yr, "psdp_provincial", "budget_estimate"), [])]
                if ps and float(be["rs_million"]) < float(ps[0]["rs_million"]):
                    flags.append("derived development is below the PSDP allocation in Fig-16, so the chart figures don't fit together; treat with care")
            if be is None: flags.append("no budget estimate found")
            if re_ is None and yr != "FY2027": flags.append("no revised estimate found")
            bev = float(be["rs_million"]) if be else None
            panel.append({
                "province": NAME[p], "fiscal_year": yr, "item": it,
                "budget_estimate": round(bev, 1) if bev is not None else "",
                "revised_estimate": round(float(re_["rs_million"]), 1) if re_ else "",
                "actual_province": round(float(ap["rs_million"]), 1) if ap else "",
                "actual_finance_division": round(fdv, 1) if fdv is not None else "",
                "fd_actual_pct_of_budget": round(100 * fdv / bev, 1) if (fdv is not None and bev) else "",
                "budget_source": label(be), "revised_source": label(re_), "actual_province_source": label(ap),
                "actual_fd_source": f"Finance Division, Fiscal Operations July-June {int(yr[2:])-1}-{yr[4:]}" if fdv is not None else "",
                "flags": "; ".join(dict.fromkeys(flags)),
            })

REASON = {
 ("provincial actual vs Finance Division actual", "khyber_pakhtunkhwa"): "KP's own accounts count debt principal repayment and, in FY2022-23, repayment of the Ways & Means advance to the federal government as current spending; Finance Division's provincial table does not",
 ("same figure, different documents", "khyber_pakhtunkhwa"): "KP's 2020-21 White Paper printed FY2019 actuals marked with *, lower than every later paper (likely before merged-district spending was added)",
 ("parts do not add to total", "punjab"): "printed in the source: current revenue + current capital + development differs from the printed total",
 ("same figure, different documents", "balochistan"): "table figure vs chart label; chart rounds to Rs 10 million",
}
def reason(d):
    if d["kind"] == "same figure, different documents" and d["pct"] not in ("", None) and abs(float(d["pct"])) < 0.1:
        return "under 0.1%: rounding or a small late revision between two documents"
    if d["province"] == "balochistan":
        if d["item"] == "current_capital":
            return "the Annual Budget Statement's current capital includes state trading in food; the White Paper shows food on its own line"
        if d["kind"] == "same figure, different documents" and ("Fig-" in d["source_a"] + d["source_b"]):
            return "table figure vs chart label; the chart may round or use another definition"
        if d["kind"] == "same figure, different documents":
            return "small reclassification between the Annual Budget Statement and the White Paper of the same year, or between years"
        if d["kind"] == "provincial actual vs Finance Division actual":
            return "provincial accounts include items (e.g. food, capital) that Finance Division's provincial table leaves out"
    if d["kind"] == "parts do not add to total" and d["province"] == "balochistan":
        return "printed in the source"
    if d["province"] == "punjab" and d["item"] == "current_capital" and d["kind"] == "same figure, different documents":
        return "the White Papers' current capital includes Account-II food; the Annual Budget Statement's figure here is Account-I only"
    if d["province"] == "punjab" and d["kind"] == "provincial actual vs Finance Division actual" and d["item"] == "current_total":
        return "Finance Division's figure matches Punjab's current revenue expenditure alone; the gap is Punjab's current capital spending (A/C-I)"
    if d["kind"] == "provincial actual vs Finance Division actual" and d["province"] == "khyber_pakhtunkhwa" and d["item"] == "development":
        return "Finance Division matches the first-published accounts; later White Papers revise development upward, likely adding foreign-funded projects"
    if d["kind"].startswith("same figure") and d["province"] == "khyber_pakhtunkhwa" and d["item"] in ("development", "total") and d["version"] == "actual":
        return "later KP documents (White Papers from 2021-22, the 2018-19 Actual Revenue & Expenditure Report) revise actual development spending upward from the accounts; likely foreign-funded projects added"
    if d["kind"] == "provincial actual vs Finance Division actual" and d["item"] == "development" and d["province"] == "punjab":
        return "Finance Division reports provisional PSDP spending; Punjab's accounts give final gross development spending"
    return REASON.get((d["kind"], d["province"]), "")
for d in D:
    d["likely_reason"] = reason(d)

# ---------- write CSVs ----------
def wcsv(name, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
arch = sorted(A, key=lambda r: (PROV.index(r["province"]), r["fiscal_year"], r["item"], r["version"], pubkey(r)))
wcsv("provincial_budget_vs_actual_fy2017_fy2026_panel.csv", panel)
wcsv("provincial_budget_revision_archive.csv", arch)
wcsv("discrepancies.csv", D)

# ---------- coverage ----------
cov = []
for p in PROV:
    for yr in YEARS:
        row = {"province": NAME[p], "fiscal_year": yr}
        for it in ITEMS:
            x = next(r for r in panel if r["province"] == NAME[p] and r["fiscal_year"] == yr and r["item"] == it)
            row[it] = "".join(c if x[k] != "" else "-" for c, k in (("B", "budget_estimate"), ("R", "revised_estimate"), ("P", "actual_province"), ("F", "actual_finance_division")))
        cov.append(row)
wcsv("coverage.csv", cov)

CODEBOOK = [
 ("What this is", "Provincial budget vs actual spending for Punjab, Sindh, Khyber Pakhtunkhwa and Balochistan, FY2017-FY2026, with every published version of each figure kept (revision archive)."),
 ("fiscal_year", "FY2017 = July 2016 to June 2017, and so on."),
 ("item", "current_total = all non-development spending (current revenue + current capital; for Punjab without Account-II wheat trading and commercial bank loan repayment); development = development spending as each province reports it (ADP, foreign project assistance, federal grants; Finance Division: PSDP); total = current_total + development, plus Account-II food operations for Punjab in its own documents."),
 ("archive items", "current_revenue, current_capital, current_capital_incl_food (Punjab White Papers: A/C-I plus A/C-II food), current_total, current_total_excl_food, food_wheat_trading, food_bank_loan_repayment, development, psdp_provincial, total, total_incl_discrepancy, statistical_discrepancy."),
 ("version", "budget_estimate (passed in June before the year), revised_estimate (published in June at the year's end), actual (provincial accounts, printed in later budget documents or audited financial statements), actual_provisional (part-year actual marked *), actual_finance_division (Finance Division Fiscal Operations July-June, provisional), utilization_chart (Balochistan PSDP chart)."),
 ("values", "Rs million, nominal. value_as_published and unit_as_published keep the printed number; Rs billion figures are rounded to 0.1 or 0.001 billion in the source."),
 ("published", "Month the document was presented (budget documents: June of the budget year)."),
 ("read_method", "pdf_text = PDF text layer; app_text = text extracted from the PDF by software; image_read = read by eye from a scanned page (no text layer), so check against the scan; chart_label = data label on a chart; derived = calculated from published parts (see note)."),
 ("panel rule", "budget_estimate = first published table figure; revised_estimate = last published; actual_province = last published provincial actual; actual_finance_division total = current + development (statistical discrepancy left out)."),
 ("fd_actual_pct_of_budget", "Finance Division actual as % of the first budget estimate. Definitions differ by province (see flags), so compare within a province over time first."),
 ("Finance Division definition", "Finance Division's provincial current expenditure looks like current revenue expenditure only: Punjab's own accounts print current revenue expenditure within 1% of Finance Division's current expenditure in FY2018-FY2025 (e.g. FY2025: Rs 2,568,369 vs 2,568,664 million); FY2017 is the exception (851,098 vs 716,090). So where a province's current capital spending is large, fd_actual_pct_of_budget for current_total understates execution; the archive keeps current_revenue separately for a like-for-like check."),
 ("coverage.csv", "B = budget estimate, R = revised estimate, P = provincial actual, F = Finance Division actual; '-' = not found."),
 ("Known gaps", "Balochistan White Papers before 2025-26 are no longer on the Finance Department site. The compiler holds copies of the 2016-17, 2017-18, 2018-19, 2020-21, 2023-24 and 2024-25 White Papers (the 2023-24 copy is from a document-sharing site; the 2018-19 copy's summary tables are images, so not read) and the Annual Budget Statements 2019-20, 2020-21, 2021-22, 2023-24, 2025-26 and 2026-27, which also give provincial accounts (actuals) for FY2018-FY2020, FY2022, FY2024 and FY2025. Revised FY2018 and FY2022, and audited actuals for FY2018, FY2019, FY2022 and FY2023, also come from the Accountant General's audited Financial Statements 2016-17, 2018-19 and 2022-23 (Statement of Comparison of Budget and Actual Expenditure by Departments; each gives the year and the year before), which the compiler holds; FY2021 actuals come from the Auditor-General's Audit Report on the Accounts of Government of Balochistan, audit year 2021-22 (total expenditure Rs 343,253 million from the 2020-21 Financial Statements, PSDP spending Rs 98.684 billion; its unspent Rs 43.763 billion plus spending gives the revised total 387,016, matching the 2021-22 budget statement); their revised FY2019 total (308,072) is lower than the 2019-20 budget statement's (313,116), and its current plus development parts match the statement's. Other Balochistan development budget figures before FY2025 come from charts in the 2026-27 paper (derived). Balochistan current_total includes state trading in food (Rs 10-18 billion a year to FY2025). Punjab White Paper 2023-24 not found; its figures come from the Annual Budget Statement 2023-24 instead. Punjab's own accounts for FY2017-FY2025 come from its Annual Budget Statements 2018-19 to 2026-27; the 2025-26 paper counts the estimated provincial surplus inside total expenditure, so its total is recalculated without it. Sindh Budget at a Glance prints no actuals. Sindh's actual total spending comes from the Accountant General's audited Financial Statements 2016-17, 2018-19, 2019-20, 2021-22, 2022-23, 2023-24 and 2024-25 (scanned copies held by the compiler, read by eye; each total checked as the sum of its revenue and capital payments where legible), covering FY2017-FY2025; where two statements print the same year they agree. These statements print no current/development split, and their total covers more than Budget at a Glance's (their own original budget runs 0.2% to 14% above Budget at a Glance's), so their budget columns are kept apart as budget_original_audited and budget_revised_audited, and the panel's flags give actual as a share of the same statement's revised budget. KP's FY2025 actuals and FY2026 revised come from its scanned Annual Budget Statement 2026-27, read by eye. KP White Papers 2022-23 and 2024-25 print 11-month actuals in place of revised estimates, so KP's revised FY2022 and FY2024 (and revised current spending for FY2020) come from its Annual Budget Statements (copies held by the compiler); KP's own figures count debt servicing in current expenditure, and from the 2021-22 White Paper on, KP's actual development spending is revised upward from the accounts its budget statements print (FY2019: 114,120 to 143,000; FY2021: 190,027 to 214,200 Rs million), likely because the later figures add foreign-funded project spending (not confirmed in the papers). The 2018-19 statement, presented late, prints 2017-18 accounts, not 2016-17. KP's own FY2017 actual total (Rs 458.2 billion, against a Rs 505.0 billion budget) comes from the Finance Department's Actual Revenue & Expenditure Report 2018-19 (June 2020, Introduction Table 1; excludes ex-FATA), which prints no FY2017 current/development split; the same report gives FY2018 and FY2019 actuals on the later, higher development basis (FY2018: 148.9 against 117.4 billion in the accounts), and the panel uses it for FY2018 so that KP's actual series follows one basis. KP's audited Financial Statements 2017-18 (scanned; held by the compiler, read by eye, not used) consolidate district governments' own payments and split spending into revenue and capital, not current and development: total payments Rs 606,543 million for FY2017 and 655,064 million for FY2018 (517,871 before district governments), against 472,701 million in KP's own FY2018 accounts. Its 2016-17 statement (also scanned and supplied) has the same consolidated layout, so it is not used either."),
 ("Sources", "Sindh Finance Department Budget at a Glance 2016-17 to 2026-27; Accountant General Sindh audited Financial Statements 2016-17, 2018-19, 2019-20 and 2021-22 to 2024-25; KP Finance Department White Papers 2016-17 to 2026-27 and Annual Budget Statements 2018-19, 2020-21, 2022-23, 2024-25 and 2026-27, and Actual Revenue & Expenditure Report 2018-19; Punjab Finance Department White Papers 2016-17 to 2022-23 and 2024-25 to 2026-27, and Annual Budget Statements 2018-19 to 2026-27; Balochistan Finance Department Budget White Papers 2016-17, 2017-18, 2020-21, 2023-24 to 2026-27 and Annual Budget Statements 2019-20 to 2021-22, 2023-24, 2025-26 and 2026-27; Accountant General Balochistan audited Financial Statements 2016-17, 2018-19 and 2022-23; Auditor-General of Pakistan Audit Report on the Accounts of Government of Balochistan, audit year 2021-22; Finance Division Fiscal Operations July-June 2016-17 to 2025-26, Tables 6-9."),
 ("Licence", "Data CC BY 4.0, scripts MIT, as in dataset 1. Source documents publish no reuse terms."),
]
wb = Workbook()
ws = wb.active; ws.title = "read_me"
ws.append(["Field / topic", "Description"]); [ws.append(list(r)) for r in CODEBOOK]
for name, rows in (("panel", panel), ("revision_archive", arch), ("discrepancies", D), ("coverage", cov)):
    s = wb.create_sheet(name); s.append(list(rows[0])); [s.append([r[k] for k in rows[0]]) for r in rows]
for s in wb.worksheets:
    for c in s[1]: c.font = Font(bold=True)
    s.freeze_panes = "A2"
    for col in s.columns:
        width = min(60, max(len(str(c.value or "")) for c in col[:200]) + 2); s.column_dimensions[col[0].column_letter].width = width
ws.column_dimensions["B"].width = 120
for r in ws.iter_rows(min_row=2):
    r[1].alignment = Alignment(wrap_text=True, vertical="top")
wb.save(os.path.join(OUT, "provincial_budget_vs_actual_fy2017_fy2026.xlsx"))
print(len(panel), "panel rows;", len(arch), "archive rows;", len(D), "discrepancies")
