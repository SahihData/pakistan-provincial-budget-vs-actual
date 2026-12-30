"""Revision archive of provincial budget figures (budget estimate, revised estimate, actuals) read from
provincial budget documents collected for this release, plus Finance Division actuals.

Usage: python3 -I build_budget_archive.py <sources folder> <actuals_fiscal_ops csv> <out csv>
All values are stored in Rs million; value_as_published keeps the printed number and unit.
Items (as each document names them; 'current_total' = all non-development spending):
  current_revenue, current_capital, current_total, development, total, psdp_provincial
read_method: pdf_text (PDF text layer), app_text (text extracted from the PDF by software),
             chart_label (data label on a chart, Rs billion, 2 decimals), derived (sum of published parts)
"""
import csv, os, re, subprocess, sys
from collections import defaultdict

SRC, ACT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
rows = []
NUM = r"-?\(?[\d,]+(?:\.\d+)?\)?"

def num(s):
    s = s.strip()
    neg = s.startswith("(") or s.startswith("-")
    v = float(s.strip("()-").replace(",", ""))
    return -v if neg else v

def fy(label):  # "2023-24" -> "FY2024"
    a, b = re.match(r"(20\d\d)\s*-\s*(\d\d)", label).groups()
    return "FY" + a[:2] + b

def text(name, mode="raw"):
    p = os.path.join(SRC, name)
    if name.endswith(".txt"):
        return open(p, encoding="utf-8", errors="replace").read()
    return subprocess.run(["pdftotext", "-" + mode, p, "-"], capture_output=True, text=True).stdout

def numbers_after(line, label_re):
    m = re.search(label_re, line, re.I)
    return [num(x) for x in re.findall(NUM, line[m.end():])]

def find_line(lines, label_re, start=0, need=1):
    for i in range(start, len(lines)):
        if not re.search(label_re, lines[i], re.I): continue
        for j in range(0, 3):  # numbers may sit on the next line(s)
            joined = " ".join(lines[i:i + j + 1])
            if len(numbers_after(joined, label_re)) >= need:
                return i, numbers_after(joined, label_re)
    raise SystemExit(f"not found: {label_re}")

VER = {"Budget": "budget_estimate", "Revised": "revised_estimate", "Actuals": "actual", "Actuals*": "actual_provisional"}

def add(prov, year, item, version, value_m, printed, unit, doc, doc_year, where, method, note=""):
    rows.append(dict(province=prov, fiscal_year=year, item=item, version=version, rs_million=round(value_m, 3),
                     value_as_published=printed, unit_as_published=unit, source_doc=doc,
                     published=f"June {int(doc_year[:4])}" if doc_year else "", table=where, read_method=method, note=note))

# ---------- Sindh: Budget at a Glance (BE t-1, RE t-1, BE t), Rs million ----------
for f in sorted(os.listdir(SRC)):
    m = re.match(r"sindh_budget_at_a_glance_(20\d\d-\d\d)\.pdf$", f)
    if not m: continue
    y = m.group(1); prev = f"{int(y[:4])-1}-{y[2:4]}"
    L = text(f).splitlines()
    cols = [("budget_estimate", fy(prev)), ("revised_estimate", fy(prev)), ("budget_estimate", fy(y))]
    doc = f"Sindh Finance Department, Budget at a Glance {y}"
    got = {}
    for item, lab in [("current_revenue", r"^Current Revenue Expenditure"), ("current_capital", r"^Current Capital Expenditure"),
                      ("development", r"^Provincial Development Expenditure ADP"), ("total", r"^Total Expenditures of the Province")]:
        _, v = find_line(L, lab, need=3)
        for (ver, yr), x in zip(cols, v[-3:]):
            add("sindh", yr, item, ver, x, f"{x:,.1f}", "Rs million", doc, y, "Expenditure side", "pdf_text")
            got[(item, ver, yr)] = x
    for ver, yr in cols:
        cr, cc = got[("current_revenue", ver, yr)], got[("current_capital", ver, yr)]
        add("sindh", yr, "current_total", ver, cr + cc, "", "Rs million", doc, y, "Expenditure side", "derived",
            "current revenue + current capital expenditure")

# ---------- KP 2016-17 to 2018-19: Budget at a Glance (BE t-1, RE t-1, BE t), Rs million ----------
for y in ["2016-17", "2017-18", "2018-19"]:
    f = f"kp_white_paper_{y}.pdf.txt"
    if not os.path.exists(os.path.join(SRC, f)): continue
    prev = f"{int(y[:4])-1}-{y[2:4]}"
    L = text(f).splitlines()
    cols = [("budget_estimate", fy(prev)), ("revised_estimate", fy(prev)), ("budget_estimate", fy(y))]
    doc = f"KP Finance Department, White Paper {y}"
    i0, _ = find_line(L, r"^\s*Revenue Expenditure", need=3)
    got = {}
    for item, lab in [("current_revenue", r"^\s*Revenue Expenditure"), ("current_capital", r"^\s*Current Capital Expenditure"),
                      ("development", r"^\s*Development Expenditure"), ("total", r"^\s*Total Expenditure \(A\+B\+D\)")]:
        _, v = find_line(L, lab, start=i0, need=3)
        for (ver, yr), x in zip(cols, v[:3]):
            add("khyber_pakhtunkhwa", yr, item, ver, x, f"{x:,.3f}", "Rs million", doc, y, "Budget at a Glance", "app_text")
            got[(item, ver, yr)] = x
    for ver, yr in cols:
        add("khyber_pakhtunkhwa", yr, "current_total", ver, got[("current_revenue", ver, yr)] + got[("current_capital", ver, yr)],
            "", "Rs million", doc, y, "Budget at a Glance", "derived", "revenue + current capital expenditure")

# ---------- KP 2020-21 onwards: Table 1b Summary: Expenditure (actuals + BE/RE), Rs billion ----------
KPNEW = {"2020-21": "kp_white_paper_2020-21.pdf.txt", "2021-22": "kp_white_paper_2021-22.pdf.txt",
         "2022-23": "kp_white_paper_2022-23.pdf.txt", "2023-24": "kp_white_paper_2023-24.pdf",
         "2024-25": "kp_white_paper_2024-25.pdf.txt", "2025-26": "kp_white_paper_2025-26.pdf", "2026-27": "kp_white_paper_2026-27.pdf"}
for y, f in KPNEW.items():
    if not os.path.exists(os.path.join(SRC, f)): continue
    L = text(f).splitlines()
    method = "app_text" if f.endswith(".txt") else "pdf_text"
    doc = f"KP Finance Department, White Paper {y}"
    if y == "2026-27":
        s = next(i for i, l in enumerate(L) if l.startswith("Table 1 (b)"))
        where = "Table 1(b) Expenditure Estimates"
    else:
        s = next(i for i, l in enumerate(L) if "Summary: Expenditure" in l)
        where = "Table 1b Summary: Expenditure"
    e, _ = find_line(L, r"^Total Expenditure", start=s, need=3)
    head = " ".join(L[s:e]).replace("Estimates", "").replace("\u200b", "")
    cols = [(VER[t], fy(yr)) for t, yr in re.findall(r"(Actuals\*?|Budget|Revised)\s*(20\d\d\s*-\s*\d\d)", head)]
    got = {}
    for item, lab in [("total", r"^Total Expenditure"), ("current_total", r"^Current Revenue Expenditure"),
                      ("development", r"^(Total )?Development Expenditure")]:
        i, v = find_line(L, lab, start=s, need=len(cols))
        if y == "2025-26" and item == "development":  # in this PDF's text layer the numbers sit on the line before the label
            i = next(k for k in range(s, len(L)) if L[k].strip() == "Total Development Expenditure")
            v = [num(x) for x in re.findall(NUM, L[i - 1])]
        got[item] = v
        if len(v) != len(cols): raise SystemExit(f"KP {y} {item}: {len(v)} numbers for {len(cols)} columns")
        for (ver, yr), x in zip(cols, v):
            note = "provisional actual, part year as printed with *" if ver == "actual_provisional" else ""
            if y == "2020-21" and item == "current_total":
                note = "this paper's current revenue expenditure leaves out debt principal repayment (shown on its own line), so it is stored as current_revenue, not current_total"
            if y == "2020-21" and yr == "FY2019":
                note = (note + "; " if note else "") + "printed as 'Actuals 2018-19*'; later papers print a higher figure"
            it = "current_revenue" if (y == "2020-21" and item == "current_total") else item
            add("khyber_pakhtunkhwa", yr, it, ver, x * 1000, f"{x:,.1f}", "Rs billion", doc, y, where, method, note)

# ---------- KP 2019-20: Table 1 Summary of Receipts and Expenditure (Actual t-2, BE t-1, RE t-1, BE t), Rs million ----------
f = "kp_white_paper_2019-20.pdf"
if os.path.exists(os.path.join(SRC, f)):
    L = text(f).splitlines()
    cols = [("actual", "FY2018"), ("budget_estimate", "FY2019"), ("revised_estimate", "FY2019"), ("budget_estimate", "FY2020")]
    s0 = next(i for i, l in enumerate(L) if l.startswith("Table 1 Summary of Receipts and Expenditure"))
    for item, lab in [("current_revenue", r"^Current Revenue Expenditure"), ("current_capital", r"^Capital Expenditure"),
                      ("current_total", r"^Total Current Expenditure"), ("development", r"^Development Expenditure"), ("total", r"^Total Expenditure")]:
        _, v = find_line(L, lab, start=s0, need=4)
        for (ver, yr), x in zip(cols, v[:4]):
            add("khyber_pakhtunkhwa", yr, item, ver, x, f"{x:,.1f}", "Rs million", "KP Finance Department, White Paper 2019-20", "2019-20",
                "Table 1 Summary of Receipts and Expenditure", "pdf_text")

# ---------- Punjab: White Paper abstract of expenditure (BE t-1, RE t-1, BE t) ----------
for f in sorted(os.listdir(SRC)):
    m = re.match(r"punjab_white_paper_(20\d\d-\d\d)\.pdf(\.txt)?$", f)
    if not m: continue
    if m.group(1) in ("2025-26", "2026-27"): continue  # different layout, handled below
    y = m.group(1); prev = f"{int(y[:4])-1}-{y[2:4]}"
    method = "app_text" if f.endswith(".txt") else "pdf_text"
    L = re.sub(r"(\d)\. (\d)", r"\1.\2", text(f)).splitlines()
    cols = [("budget_estimate", fy(prev)), ("revised_estimate", fy(prev)), ("budget_estimate", fy(y))]
    doc = f"Punjab Finance Department, White Paper {y}"
    t_i = next(i for i, l in enumerate(L) if re.match(r"^\s*TOTAL EXPENDITURE\s+[\d,]", l, re.I) and i > 600)
    _, tv = find_line(L, r"^\s*TOTAL EXPENDITURE", start=t_i, need=3)
    unit = "Rs billion" if tv[0] < 20000 else "Rs million"; k = 1000 if unit == "Rs billion" else 1
    block = L[max(0, t_i - 60):t_i + 1]
    def last(lab):
        hits = [l for l in block if re.search(lab, l, re.I) and len(numbers_after(l, lab)) >= 3]
        return numbers_after(hits[-1], lab)[:3] if hits else None
    got = {}
    labs = [("total", r"^\s*TOTAL EXPENDITURE"), ("development", r"^\s*(C\.\s*)?DEVELOPMENT EXPENDITURE"),
            ("current_revenue", r"^\s*(A\.\s*)?CURRENT REVENUE EXPENDITURE"), ("current_capital", r"^\s*(B\.\s*)?CURRENT CAPITAL EXPENDITURE"),
            ("current_total_excl_food", r"^\s*Current Expenditure"), ("food_wheat_trading", r"^\s*State Trading \(Wheat\)"),
            ("food_bank_loan_repayment", r"^\s*Repayment of Commercial Bank Loans")]
    for item, lab in labs:
        v = last(lab)
        if v is None: continue
        got[item] = v
        for (ver, yr), x in zip(cols, v):
            add("punjab", yr, "current_capital_incl_food" if item == "current_capital" else item, ver, x * k, f"{x:,}", unit, doc, y, "Abstract of expenditure", method,
                "Account-II food operations (wheat trading, repayment of commercial bank loans)" if item.startswith("food") else "")
    if "current_revenue" not in got:  # 2024-25 prints it only in the budget-at-a-glance summary
        _, v = find_line(L, r"^\s*Current Revenue Expenditure", need=3)
        got["current_revenue"] = v[:3]
        for (ver, yr), x in zip(cols, v[:3]):
            add("punjab", yr, "current_revenue", ver, x * 1000, f"{x:,}", "Rs billion", doc, y, "Budget at a Glance", method)
    for j, (ver, yr) in enumerate(cols):
        food = got["food_wheat_trading"][j] + got["food_bank_loan_repayment"][j]
        if "current_total_excl_food" in got:
            ct = got["current_total_excl_food"][j]
        else:
            ct = got["current_revenue"][j] + got["current_capital"][j] - food
            add("punjab", yr, "current_total_excl_food", ver, ct * k, "", unit, doc, y, "Abstract of expenditure", "derived",
                "current revenue + current capital - Account-II food operations")
        add("punjab", yr, "current_total", ver, ct * k, "", unit, doc, y, "Abstract of expenditure", "derived",
            "same as current_total_excl_food; Account-II food operations kept out so it compares with other provinces and Finance Division")

# ---------- Punjab 2025-26: Major Components of Government Expenditure (BE 2024-25, RE 2024-25, BE 2025-26), Rs billion ----------
for py in ["2025-26", "2026-27"]:
    f = f"punjab_white_paper_{py}.pdf"
    if not os.path.exists(os.path.join(SRC, f)): continue
    L = text(f).splitlines()
    s0 = next(i for i, l in enumerate(L) if l.startswith("Major Components of Government Expenditure"))
    prev = f"{int(py[:4])-1}-{py[2:4]}"
    cols = [("budget_estimate", fy(prev)), ("revised_estimate", fy(prev)), ("budget_estimate", fy(py))]
    doc = f"Punjab Finance Department, White Paper {py}"; w = "Major Components of Government Expenditure"
    got = {}
    for item, lab in [("current_revenue", r"^Current Expenditure"), ("current_capital", r"^Capital Expenditure A/C-I\b"),
                      ("food_account_ii", r"^Capital Expenditure A/C-II"), ("development", r"^Development Expenditure"),
                      ("estimated_surplus", r"^Estimated Provincial Surplus"), ("total_incl_surplus", r"^Total Expenditure")]:
        _, v = find_line(L, lab, start=s0, need=3)
        got[item] = v[:3]
        for (ver, yr), x in zip(cols, v[:3]):
            add("punjab", yr, item, ver, x * 1000, f"{x:,.3f}", "Rs billion", doc, py, w, "pdf_text",
                "this table counts the estimated provincial surplus inside total expenditure" if item == "total_incl_surplus" else
                ("labelled 'Current Expenditure' here; it equals current revenue expenditure in the 2024-25 paper" if item == "current_revenue" else ""))
    for j, (ver, yr) in enumerate(cols):
        ct = got["current_revenue"][j] + got["current_capital"][j]
        add("punjab", yr, "current_total", ver, ct * 1000, "", "Rs billion", doc, py, w, "derived",
            "current expenditure + capital expenditure A/C-I; Account-II food left out")
        add("punjab", yr, "total", ver, (ct + got["food_account_ii"][j] + got["development"][j]) * 1000, "", "Rs billion", doc, py, w,
            "derived", "current + capital A/C-I + A/C-II food + development; the printed total also counts the estimated surplus")

# ---------- Punjab Annual Budget Statements: Estimates of Expenditure summary (Accounts t-2, BE t-1, RE t-1[, BE t]) ----------
PABS = {f"{y}-{str(y+1)[2:]}": [("actual", f"FY{y-1}"), ("budget_estimate", f"FY{y}"), ("revised_estimate", f"FY{y}"), ("budget_estimate", f"FY{y+1}")]
        for y in range(2018, 2023)}
PABS.update({"2023-24": [("actual", "FY2022"), ("budget_estimate", "FY2023"), ("revised_estimate", "FY2023"), ("budget_estimate", "FY2024")],
        "2024-25": [("actual", "FY2023"), ("budget_estimate", "FY2024"), ("revised_estimate", "FY2024"), ("budget_estimate", "FY2025")],
        "2025-26": [("actual", "FY2024"), ("budget_estimate", "FY2025"), ("revised_estimate", "FY2025"), ("budget_estimate", "FY2026")],
        "2026-27": [("actual", "FY2025"), ("budget_estimate", "FY2026"), ("revised_estimate", "FY2026")]})
for py, cols in PABS.items():
    f = next((x for x in (f"punjab_abs_{py}.pdf.txt", f"punjab_abs_{py}.pdf") if os.path.exists(os.path.join(SRC, x))), None)
    if f is None: continue
    meth = "app_text" if f.endswith(".txt") else "pdf_text"
    L = text(f).splitlines()
    n = len(cols)
    s0, _ = find_line(L, r"^\s*TOTAL PROVINCIAL CONSOLIDATED FUND", need=n)
    doc = f"Punjab Finance Department, Annual Budget Statement {py}"; w = "Estimates of Expenditure (summary)"
    def rd(lab):
        _, v = find_line(L, lab, start=s0, need=n)
        return v[:n]
    got = {"total": rd(r"^\s*TOTAL PROVINCIAL CONSOLIDATED FUND"),
           "current_capital": rd(r"^\s*i\) CURRENT CAPITAL EXPENDITURE A/C-I\b"),
           "food_account_ii": rd(r"^\s*ii\) CURRENT CAPITAL EXPENDITURE A/C-II"),
           # the parent lines carry stray row numbers in this text, so they are rebuilt from their two printed parts
           "current_revenue": ([x + y for x, y in zip(rd(r"^\s*i\) Current Expenditure"), rd(r"^\s*ii\) Service Delivery Expenditure"))]
                               if any(re.match(r"^\s*ii\) Service Delivery Expenditure", l) for l in L) else rd(r"^\s*1 CURRENT REVENUE EXPENDITURE")),
           "development": [x + y for x, y in zip(rd(r"^\s*i\) DEVELOPMENT REVENUE EXPENDITURE"), rd(r"^\s*ii\) DEVELOPMENT CAPITAL EXPENDITURE"))]}
    for item, vals in got.items():
        for (ver, yr), x in zip(cols, vals):
            add("punjab", yr, item, ver, x, f"{x:,.3f}", "Rs million", doc, py, w, "derived" if item in ("current_revenue", "development") else meth,
                ("sum of its two printed parts" if item in ("current_revenue", "development") else "") +
                ("; accounts (actual)" if ver == "actual" else ""))
    for j, (ver, yr) in enumerate(cols):
        add("punjab", yr, "current_total", ver, got["current_revenue"][j] + got["current_capital"][j], "", "Rs million", doc, py, w,
            "derived", "current revenue + current capital A/C-I; Account-II food left out")

# ---------- Balochistan: White Paper summary tables (BE t-1, RE t-1, BE t), Rs million ----------
B = {"2025-26": [("current_total", r"^CURRENT EXPENDITURE:"), ("development", r"^DEVELOPMENT EXPENDITURE:"),
                 ("total", r"^Total Consolidated Fund Payments")],
     "2026-27": [("current_revenue", r"^F\. CURRENT REVENUE EXPENDITURE"), ("current_capital", r"^G\. CAPITAL EXPENDITURE - NON-FOOD"),
                 ("current_total", r"^\(F\+G\+H\)"), ("development", r"^J\. DEVELOPMENT EXPENDITURE"),
                 ("psdp_provincial", r"^Public Sector Development Program"), ("total", r"^K\. TOTAL BUDGET OUTLAY")]}
for y, items in B.items():
    f = f"balochistan_white_paper_{y}.pdf"
    if not os.path.exists(os.path.join(SRC, f)): continue
    prev = f"{int(y[:4])-1}-{y[2:4]}"
    L = text(f).splitlines()
    cols = [("budget_estimate", fy(prev)), ("revised_estimate", fy(prev)), ("budget_estimate", fy(y))]
    doc = f"Balochistan Finance Department, Budget White Paper {y}"
    for item, lab in items:
        _, v = find_line(L, lab, need=3)
        for (ver, yr), x in zip(cols, v[:3]):
            add("balochistan", yr, item, ver, x, f"{x:,.3f}", "Rs million", doc, y,
                "Table 1 Overall summary" if y == "2025-26" else "Budget highlights", "pdf_text")
    # Chart data labels in the 2026-27 paper (Rs billion), FY2016-FY2027
    if y == "2026-27":
        yrs = [f"FY{2016 + k}" for k in range(12)]
        for caption, series in [("Fig-8: Budget Outlay", [("total", "budget_estimate", 12)]),
                                ("Fig-10: Trend of Non-Development", [("current_total", "budget_estimate", 12), ("current_total", "revised_estimate", 11)])]:
            i = next(k for k, l in enumerate(L) if l.startswith(caption))
            vals = []
            for l in L[i + 1:]:
                if re.fullmatch(r"-?[\d,]+\.\d{1,2}", l.strip()): vals.append(float(l.replace(",", "")))
                elif vals and not re.fullmatch(r"-?[\d,]+\.\d{1,2}", l.strip()): break
            pos = 0
            for item, ver, n in series:
                for yr, x in zip(yrs, vals[pos:pos + n]):
                    add("balochistan", yr, item, ver, x * 1000, f"{x:,.2f}", "Rs billion", doc, y, caption.split(":")[0], "chart_label",
                        "read from chart data label (Rs billion as printed)")
                pos += n
        i = next(k for k, l in enumerate(L) if l.startswith("Fig-16"))
        vals = [float(l) for l in L[i + 1:i + 21]]
        for k in range(10):
            yr = f"FY{2017 + k}"
            add("balochistan", yr, "psdp_provincial", "budget_estimate", vals[k] * 1000, f"{vals[k]:,.2f}", "Rs billion", doc, y, "Fig-16", "chart_label", "PSDP allocation")
            add("balochistan", yr, "psdp_provincial", "utilization_chart", vals[10 + k] * 1000, f"{vals[10+k]:,.2f}", "Rs billion", doc, y, "Fig-16",
                "chart_label", "labelled 'utilization'; FY2025-26 values equal the revised estimates")

# ---------- Balochistan older White Papers (copies held by the compiler; the official links now return 404) ----------
# Values typed from each paper's own text, as printed (Rs million unless noted). Parts are summed where the table prints no subtotal.
BOLD = []
def bm(doc_y, yr, item, ver, val, printed, unit, where, method, note=""):
    BOLD.append((doc_y, yr, item, ver, val, printed, unit, where, method, note))
COPY = "copy held by the compiler; the official finance.gob.pk link now returns 404"
# 2016-17 paper: Overview of expenditure (text) and Table 2.1
bm("2016-17", "FY2017", "total", "budget_estimate", 289355.770, "289,355.770", "Rs million", "Table 2.1", "pdf_text")
bm("2016-17", "FY2017", "current_total", "budget_estimate", 218173.357, "218,173.357", "Rs million", "Current revenue expenditure (text)", "pdf_text")
bm("2016-17", "FY2017", "development", "budget_estimate", 65001.000 + 6181.910, "", "Rs million", "Table 2.1", "derived", "PSDP 65,001.000 + foreign project assistance 6,181.910")
# 2017-18 paper: Table 2.1 and text
bm("2017-18", "FY2017", "total", "budget_estimate", 289355.770, "289,355.770", "Rs million", "Table 2.1", "pdf_text")
bm("2017-18", "FY2017", "current_total", "revised_estimate", 213461.0, "213.461", "Rs billion", "Current revenue expenditure (text)", "pdf_text")
bm("2017-18", "FY2017", "development", "revised_estimate", 62255.000 + 5722.000, "", "Rs million", "Table 2.1", "derived", "PSDP 62,255.000 + foreign project assistance 5,722.000")
bm("2017-18", "FY2017", "total", "revised_estimate", 213461.0 + 67977.0, "", "Rs million", "Table 2.1", "derived",
   "current + development; the table's printed RE total (233,727.357) repeats the previous paper's RE 2015-16 figure")
bm("2017-18", "FY2018", "total", "budget_estimate", 328502.595, "328,502.595", "Rs million", "Table 2.1", "pdf_text")
bm("2017-18", "FY2018", "current_total", "budget_estimate", 242491.0, "242.491", "Rs billion", "Current revenue expenditure (text)", "pdf_text")
bm("2017-18", "FY2018", "development", "budget_estimate", 80000.170 + 6011.000, "", "Rs million", "Table 2.1", "derived", "PSDP 80,000.170 + foreign project assistance 6,011.000")
# 2018-19 paper (an analysis paper): function-wise current estimates, page 80, printed in rupees
for yr, ver, x, pr in [("FY2018", "budget_estimate", 242646.384170, "242,646,384,170"), ("FY2018", "revised_estimate", 214435.497151, "214,435,497,151"),
                       ("FY2019", "budget_estimate", 232034.396807, "232,034,396,807")]:
    bm("2018-19", yr, "current_revenue", ver, x, pr, "Rs", "Major function-wise budget estimates (p. 80)", "pdf_text",
       "sum of 9 functions as printed; the paper says 2018-19 figures were before cabinet changes" if yr == "FY2019" else "sum of 9 functions as printed")
# 2020-21 paper: Abstract of Expenditure for Budget 2020-21 (components only; BE 2019-20, RE 2019-20, BE 2020-21)
cr = [[49511.955, 53387.150, 63834.487], [44692.019, 41402.669, 48571.008], [52144.262, 43713.410, 51815.863], [463.726, 336.864, 450.542],
      [18328.815, 18362.715, 18754.724], [22382.430, 23981.659, 31405.363], [3418.966, 3825.966, 3761.543], [62312.598, 57968.086, 70063.442],
      [4180.547, 6629.599, 5466.698]]
cc = [[7239.766, 7737.244, 5835.843], [7100.000, 0.0, 0.0], [15500.000, 11500.000, 3000.000]]
fd = [[3804.500, 4605.367, 4409.500], [2500.000, 2700.000, 1663.125]]
dv = [[100572.192, 74642.297, 106079.465], [7561.451, 9277.434, 12177.455], [18209.696, 20436.175, 38215.927]]
cols20 = [("FY2020", "budget_estimate"), ("FY2020", "revised_estimate"), ("FY2021", "budget_estimate")]
for j, (yr, ver) in enumerate(cols20):
    a = sum(r[j] for r in cr); b = sum(r[j] for r in cc); c = sum(r[j] for r in fd); d = sum(r[j] for r in dv)
    w = "Abstract of Expenditure for Budget 2020-21"
    bm("2020-21", yr, "current_revenue", ver, a, "", "Rs million", w, "derived", "sum of 9 functions; the paper prints 4,9511.955 for general public service BE, read as 49,511.955")
    bm("2020-21", yr, "current_capital", ver, b, "", "Rs million", w, "derived", "principal repayment + ways and means advance + investment")
    bm("2020-21", yr, "food_state_trading", ver, c, "", "Rs million", w, "derived", "wheat trading + commercial bank loan repayment (A/C-II); 2.500.000 read as 2,500.000")
    bm("2020-21", yr, "current_total", ver, a + b + c, "", "Rs million", w, "derived", "current revenue + current capital + food (A/C-II)")
    bm("2020-21", yr, "development", ver, d, "", "Rs million", w, "derived", "provincial PSDP + foreign project assistance + federal development grants")
    bm("2020-21", yr, "total", ver, a + b + c + d, "", "Rs million", w, "derived", "sum of all parts; the abstract prints no total")
# 2023-24 paper: Table-7 Classification of Budget (BE 2022-23, RE 2022-23, BE 2023-24)
t7 = {"current_revenue": [342816.354, 351209.889, 376919.950], "current_capital": [13406.002, 13535.069, 19114.489],
      "food_state_trading": [10495.250, 13826.675, 18130.225], "current_total": [366717.606, 378571.634, 437142.666],
      "development": [246928.291, 162467.000, 313336.600], "total": [613645.897, 541038.630, 750478.965]}
for it, vals in t7.items():
    for (yr, ver), x in zip([("FY2023", "budget_estimate"), ("FY2023", "revised_estimate"), ("FY2024", "budget_estimate")], vals):
        bm("2023-24", yr, it, ver, x, f"{x:,.3f}", "Rs million", "Table-7 Classification of Budget", "pdf_text",
           "this copy came from a document-sharing site, not the official site" + ("; the paper's own Table 1 prints RE total 541,038.414" if (it == "total" and ver == "revised_estimate") else ""))
# 2024-25 paper: Table-8 (Rs billion; BE 2023-24, RE 2023-24, BE 2024-25) and Table 1 (Rs million; BE/RE 2023-24)
t8 = {"current_total": [437.14, 436.51, 609.06], "development": [313.34, 187.05, 321.14], "total": [750.48, 623.60, 930.21]}
for it, vals in t8.items():
    for (yr, ver), x in zip([("FY2024", "budget_estimate"), ("FY2024", "revised_estimate"), ("FY2025", "budget_estimate")], vals):
        bm("2024-25", yr, it, ver, x * 1000, f"{x:,.2f}", "Rs billion", "Table-8 Function wise classification", "pdf_text")
t1 = {"current_revenue": [400097.96, 417956.0], "current_capital": [25824.82, 23981.10], "food_state_trading": [11219.90, 12456.00],
      "development": [313336.30, 187050.47]}
for it, vals in t1.items():
    for (yr, ver), x in zip([("FY2024", "budget_estimate"), ("FY2024", "revised_estimate")], vals):
        bm("2024-25", yr, it, ver, x, f"{x:,.2f}", "Rs million", "Table 1 Receipts and payments", "pdf_text",
           "Table 1 prints RE total outlay as 623.564.14 (typo); Table-8 gives 623.60 billion" if it == "development" and ver == "revised_estimate" else "")
for doc_y, yr, item, ver, val, printed, unit, where, method, note in BOLD:
    add("balochistan", yr, item, ver, val, printed, unit, f"Balochistan Finance Department, Budget White Paper {doc_y}", doc_y, where, method,
        (note + "; " if note else "") + COPY)

# ---------- KP Annual Budget Statements: Estimated Expenditure - Summary (Accounts t-2, BE t-1, RE t-1, BE t), Rs million ----------
KPABS = [("current_revenue", r"^Current(?=\s+[\d,]+\.)"), ("development", r"^(E )?Development Expenditure(?=\s+[\d,]+\.)"),
         ("total", r"^(E )?Total Expenditure from Provincial"), ("current_total", r"^Current Expenditure(?=\s+[\d,]+\.)")]
for f in sorted(os.listdir(SRC)):
    m = re.match(r"kp_abs_(20\d\d-\d\d)\.pdf$", f)
    if not m: continue
    y = m.group(1); s_ = int(y[:4])
    L = text(f).splitlines()
    a0 = next(k for k, l in enumerate(L) if l.strip() == "Accounts")
    acc = fy(L[a0 + 1].strip())  # the 2018-19 statement, presented late, prints 2017-18 accounts
    cols = [("actual", acc), ("budget_estimate", f"FY{s_}"), ("revised_estimate", f"FY{s_}"), ("budget_estimate", f"FY{s_+1}")]
    doc = f"KP Finance Department, Annual Budget Statement {y}"
    e0, _ = find_line(L, r"^(E )?Total Expenditure from Provincial", need=0)
    r0, _ = find_line(L, r"^A Expenditure on Revenue Account", need=0)
    got = {}
    for item, lab in KPABS:
        st = e0 if item in ("current_total", "development", "total") else r0
        _, v = find_line(L, lab, start=st, need=4)
        got[item] = v[:4]
        for (ver, yr), x in zip(cols, v[:4]):
            add("khyber_pakhtunkhwa", yr, item, ver, x, f"{x:,.3f}", "Rs million", doc, y, "Estimated Expenditure - Summary", "pdf_text",
                "copy held by the compiler" + ("; current revenue + current capital (Account-I), debt servicing included" if item == "current_total" else "")
                + ("; Account-I total, Account-II food trading nets to zero" if item == "total" else ""))
    for j, (ver, yr) in enumerate(cols):
        add("khyber_pakhtunkhwa", yr, "current_capital", ver, got["current_total"][j] - got["current_revenue"][j], "", "Rs million", doc, y,
            "Estimated Expenditure - Summary", "derived", "current expenditure minus current revenue expenditure")

# ---------- Balochistan Annual Budget Statements: Overall Summary of Receipts & Payments (copies held by the compiler) ----------
ABS_ITEMS = [("current_total", r"^CURRENT EXPENDITURE:?"), ("current_revenue", r"^Current Revenue Expenditure"),
             ("current_capital", r"^Current Capital Expenditure"), ("development", r"^DEVELOPMENT EXPENDITURE:?"),
             ("total", r"^Total Consolidated Fund Payments")]
for f in sorted(os.listdir(SRC)):
    m = re.match(r"balochistan_abs_(20\d\d-\d\d)\.pdf$", f)
    if not m: continue
    y = m.group(1)
    L = text(f).splitlines()
    i0, _ = find_line(L, ABS_ITEMS[0][1], need=3)
    hdr = next(L[k] for k in range(i0, max(0, i0 - 60), -1) if re.fullmatch(r"(20\d\d-\d\d\s*){3,4}", L[k].strip()))
    yrs = hdr.split()
    vers = (["actual"] if len(yrs) == 4 else []) + ["budget_estimate", "revised_estimate", "budget_estimate"]
    cols = list(zip(vers, [fy(x) for x in yrs]))
    doc = f"Balochistan Finance Department, Annual Budget Statement {y}"
    for item, lab in ABS_ITEMS:
        _, v = find_line(L, lab, start=i0 - 1, need=len(cols))
        for (ver, yr), x in zip(cols, v[:len(cols)]):
            add("balochistan", yr, item, ver, x, f"{x:,.3f}", "Rs million", doc, y, "Overall Summary of Receipts & Payments", "pdf_text",
                "copy held by the compiler" + ("; current expenditure includes food (state trading)" if item == "current_total" else ""))
    if y == "2019-20":  # its overall summary has no Accounts column; the function summary does
        add("balochistan", "FY2018", "current_total", "actual", 192160.988, "192,160.988", "Rs million", doc, y,
            "Estimates of Expenditure (Function Summary)", "pdf_text",
            "copy held by the compiler; the object summary in the same statement prints 183,059.249 for the same total")

# ---------- Balochistan audited Financial Statements: budget (original, revised) and actual, current and prior year ----------
FS_DATE = {"2016-17": "December 2017", "2018-19": "December 2019", "2022-23": "December 2023"}  # Auditor-General's report dates (31.12.2019, 19.12.2023)
for f in sorted(os.listdir(SRC)):
    m = re.match(r"balochistan_financial_statements_(20\d\d-\d\d)\.pdf$", f)
    if not m: continue
    y = m.group(1); prev = f"{int(y[:4])-1}-{y[2:4]}"
    L = text(f).splitlines()
    i0, _ = find_line(L, r"^Statement of Comparison of Budget and Actual Expenditure by Departments$", need=0)
    cols = [("budget_estimate", fy(y)), ("revised_estimate", fy(y)), ("actual", fy(y)),
            ("budget_estimate", fy(prev)), ("revised_estimate", fy(prev)), ("actual", fy(prev))]
    doc = f"Accountant General Balochistan, audited Financial Statements {y}"
    _, tot = find_line(L, r"^Payments of Provincial Government", start=i0, need=6)
    _, dev = find_line(L, r"^Development", start=i0, need=6)
    for (ver, yr), t, d in zip(cols, tot[:6], dev[:6]):
        for item, x, meth, note in [("total", t, "pdf_text", ""), ("development", d, "pdf_text", ""),
                                    ("current_total", t - d, "derived", "total payments minus development; includes food state trading, investments and debt repayment")]:
            add("balochistan", yr, item, ver, x, f"{x:,.0f}" if meth == "pdf_text" else "", "Rs million", doc, y,
                "Comparison of Budget and Actual Expenditure by Departments", meth, "copy held by the compiler" + ("; " + note if note else ""))
            rows[-1]["published"] = FS_DATE.get(y, "")

# ---------- Balochistan: Auditor-General's Audit Report, audit year 2021-22 (accounts of FY2021), Rs million ----------
f = "balochistan_audit_report_2021-22.pdf.txt"
if os.path.exists(os.path.join(SRC, f)):
    T = text(f)
    tot = float(re.search(r"^Total ([\d,]+) 100%", T, re.M).group(1).replace(",", ""))
    dev = float(re.search(r"expenditure incurred was Rs\. ([\d.]+) billion", T).group(1)) * 1000
    unspent = float(re.search(r"amount of Rs\. ([\d.]+) billion\s+remained unspent", T).group(1)) * 1000
    doc = "Auditor-General of Pakistan, Audit Report on the Accounts of Government of Balochistan, Audit Year 2021-22"
    for item, x, meth, w, note in [
            ("total", tot, "app_text", "Expenditure of GoB (from Financial Statements 2020-21)", ""),
            ("development", dev, "app_text", "Executive summary (PSDP)", "PSDP expenditure; the report gives the final development grant as Rs 104.645 billion"),
            ("current_total", tot - dev, "derived", "Expenditure of GoB minus PSDP expenditure", "total minus development")]:
        add("balochistan", "FY2021", item, "actual", x, (f"{x:,.0f}" if item == "total" else f"{x/1000:.3f}") if meth == "app_text" else "", "Rs million" if item == "total" else "Rs billion",
            doc, "2021-22", w, meth, "copy held by the compiler" + ("; " + note if note else ""))
        rows[-1]["published"] = "2022"
    add("balochistan", "FY2021", "total", "revised_estimate", tot + unspent, "", "Rs million", doc, "2021-22",
        "Executive summary: unspent Rs 43.763 billion (11.31% of revised estimates) plus total expenditure", "derived",
        "copy held by the compiler; revised total implied by the report")
    rows[-1]["published"] = "2022"

# ---------- Scanned copies held by the compiler, read by eye from page images (read_method image_read), Rs million ----------
# KP Annual Budget Statement 2026-27, III. Estimated Charged and Voted Expenditure (Accounts 2024-25, BE 2025-26, RE 2025-26, BE 2026-27)
KP2627 = {"total": [1505224.595, 1962000.000, 2041525.000, 2170000.000],
          "current_total": [1231994.050, 1415000.000, 1433000.000, 1645708.000],
          "development": [273230.545, 547000.000, 608525.000, 524292.000],
          "current_revenue": [1195740.228, 1364650.000, 1391942.759, 1600347.000]}
cols = [("actual", "FY2025"), ("budget_estimate", "FY2026"), ("revised_estimate", "FY2026"), ("budget_estimate", "FY2027")]
for item, vals in KP2627.items():
    for (ver, yr), x in zip(cols, vals):
        add("khyber_pakhtunkhwa", yr, item, ver, x, f"{x:,.3f}", "Rs million", "KP Finance Department, Annual Budget Statement 2026-27", "2026-27",
            "III. Estimated Charged and Voted Expenditure", "image_read", "scanned copy held by the compiler, read by eye")
for j, (ver, yr) in enumerate(cols):
    add("khyber_pakhtunkhwa", yr, "current_capital", ver, KP2627["current_total"][j] - KP2627["current_revenue"][j], "", "Rs million",
        "KP Finance Department, Annual Budget Statement 2026-27", "2026-27", "III. Estimated Charged and Voted Expenditure", "derived",
        "current expenditure minus current revenue expenditure")
# Sindh audited Financial Statements, Statement of Comparison of Budget and Actual Amounts by Function, TOTAL PAYMENTS
# (original budget, revised budget, actual) for the year and the year before. No development split is printed.
SFS = {"2016-17": ("December 2017", {"FY2017": (923322, 934255, 863363), "FY2016": (798646, 767302, 802245)}),
       "2018-19": ("December 2019", {"FY2019": (1146451, 965786, 860651), "FY2018": (1060950, 1020956, 936327)}),
       "2019-20": ("December 2020", {"FY2020": (1301365, 953747, 896654), "FY2019": (1146451, 965786, 860651)}),
       "2021-22": ("December 2022", {"FY2022": (1628194, 1532620, 1376825), "FY2021": (1341626, 1182617, 1100049)}),
       "2022-23": ("December 2023", {"FY2023": (1890774, 1985665, 1774040), "FY2022": (1628194, 1532620, 1376825)}),
       "2023-24": ("December 2024", {"FY2024": (2602406, 2513243, 2182375), "FY2023": (1890774, 1985665, 1774040)}),
       "2024-25": ("December 2025", {"FY2025": (3375905, 2954487, 2481651), "FY2024": (2602406, 2513243, 2182375)})}
for y, (pub, yrs) in SFS.items():
    doc = f"Accountant General Sindh, audited Financial Statements {y}"
    for yr, trio in yrs.items():
        for ver, x in zip(("budget_original_audited", "budget_revised_audited", "actual"), trio):
            add("sindh", yr, "total", ver, x, f"{x:,}", "Rs million", doc, y, "Comparison of Budget and Actual Amounts by Function (total payments)",
                "image_read", "scanned copy held by the compiler, read by eye; covers more than Budget at a Glance's total, so its budget columns are kept apart")
            rows[-1]["published"] = pub

# ---------- KP Actual Revenue & Expenditure Report 2018-19 (Finance Department, June 2020), Rs billion ----------
f = "kp_actual_revenue_expenditure_2018-19.pdf"
if os.path.exists(os.path.join(SRC, f)):
    L = text(f).splitlines()
    doc = "KP Finance Department, Actual Revenue & Expenditure Report 2018-19"
    def kpare(item, yr, ver, x, where, note=""):
        add("khyber_pakhtunkhwa", yr, item, ver, x * 1000, f"{x:.1f}", "Rs billion", doc, "2020-21", where, "pdf_text",
            "excludes ex-FATA; actual development appears to include foreign-funded projects (matches later White Papers)" + ("; " + note if note else ""))
        rows[-1]["published"] = "June 2020"
    # Introduction Table 1: budgeted and actual expenditure by year (columns: budgeted receipts, actual receipts, %, budgeted expenditure, actual expenditure, %)
    i, v = find_line(L, r"^2016-17 ", need=6)
    kpare("total", "FY2017", "actual", v[4], "Introduction Table 1")
    # Chapter 3 summary: BE 2017-18, actual 2017-18, %, BE 2018-19, actual 2018-19
    tc = next(k for k, l in enumerate(L) if l.startswith("Total Current ") and k > 550)
    tv = [float(x) for x in re.findall(r"\d+\.\d", L[tc - 1])]
    assert L[tc - 1].startswith("Total ") and len(tv) >= 4, L[tc - 1]
    kpare("total", "FY2018", "actual", tv[1], "Chapter 3 summary of expenditure")
    kpare("total", "FY2019", "actual", tv[3], "Chapter 3 summary of expenditure")
    for item, lab in [("current_total", r"^Total Current "), ("current_revenue", r"^Current Revenue (?=[\d.]+ [\d.]+ \d+%)"),
                      ("current_capital", r"^Current Capital (?=[\d.]+ [\d.]+ \d+%)"), ("development", r"^Total Development ")]:
        _, v = find_line(L, lab, start=550, need=5)
        kpare(item, "FY2018", "actual", v[1], "Chapter 3 summary of expenditure")
        kpare(item, "FY2019", "actual", v[4], "Chapter 3 summary of expenditure")

# ---------- Finance Division actuals (Fiscal Operations July-June), Rs million ----------
MAP = {"current": "current_total", "development": "development", "total_expenditure": "total_incl_discrepancy",
       "statistical_discrepancy": "statistical_discrepancy"}
for r in csv.DictReader(open(ACT)):
    yr = r["fiscal_year"]; y2 = int(yr[2:])
    add(r["province"], yr, MAP[r["item"]], "actual_finance_division", float(r["rs_million"]), f"{int(r['rs_million']):,}", "Rs million",
        r["source"].split(",")[0], "", r["source"].split(", ")[-1], "pdf_text",
        "Finance Division provisional year-end figures; development = PSDP")

# order and write
order = {"punjab": 0, "sindh": 1, "khyber_pakhtunkhwa": 2, "balochistan": 3}
rows.sort(key=lambda r: (order[r["province"]], r["fiscal_year"], r["item"], r["version"], r["source_doc"]))
with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(len(rows), "rows")
