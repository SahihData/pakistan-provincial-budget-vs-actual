"""Discrepancy log for the budget revision archive.
Usage: python3 -I check_archive.py <archive csv> <out csv>
1. Same province, year, item and version printed differently in two documents (beyond rounding of the printed unit).
2. current_total + development differs from total within one document and version (beyond rounding).
3. Provincial documents' actuals vs Finance Division actuals, gap over 2%."""
import csv, sys
from collections import defaultdict
R = list(csv.DictReader(open(sys.argv[1])))
tol = lambda r: 100.0 if r["unit_as_published"] == "Rs billion" else 2.0  # Rs million
out = []
grp = defaultdict(list)
for r in R:
    grp[(r["province"], r["fiscal_year"], r["item"], r["version"])].append(r)
for k, rs in sorted(grp.items()):
    vals = sorted(rs, key=lambda r: r["source_doc"])
    for a in vals:
        for b in vals:
            if a["source_doc"] < b["source_doc"] or (a["source_doc"] == b["source_doc"] and a["table"] < b["table"]):
                d = float(b["rs_million"]) - float(a["rs_million"])
                if abs(d) > max(tol(a), tol(b)):
                    out.append(dict(kind="same figure, different documents", province=k[0], fiscal_year=k[1], item=k[2], version=k[3],
                                    value_a=a["rs_million"], source_a=f'{a["source_doc"]} ({a["table"]})', value_b=b["rs_million"],
                                    source_b=f'{b["source_doc"]} ({b["table"]})', diff_rs_million=round(d, 1), pct=round(100 * d / float(a["rs_million"]), 1)))
doc = defaultdict(dict)
for r in R:
    if r["read_method"] == "chart_label": continue
    doc[(r["province"], r["fiscal_year"], r["version"], r["source_doc"])][r["item"]] = r
for k, d in sorted(doc.items()):
    if {"current_total", "development", "total"} <= d.keys():
        food = sum(float(d[x]["rs_million"]) for x in ("food_wheat_trading", "food_bank_loan_repayment", "food_account_ii") if x in d)
        if not any(x in d for x in ("food_wheat_trading", "food_account_ii")) and k[0] == "punjab":  # 2024-25 paper prints Account-II food as one line
            food = float(d["total"]["rs_million"]) - float(d["current_total"]["rs_million"]) - float(d["development"]["rs_million"]) if k[3].endswith("2024-25") else 0
        diff = float(d["current_total"]["rs_million"]) + float(d["development"]["rs_million"]) + food - float(d["total"]["rs_million"])
        if abs(diff) > 2 * tol(d["total"]):
            out.append(dict(kind="parts do not add to total", province=k[0], fiscal_year=k[1], item="current_total + development vs total",
                            version=k[2], value_a=round(float(d["current_total"]["rs_million"]) + float(d["development"]["rs_million"]), 1),
                            source_a=k[3], value_b=d["total"]["rs_million"], source_b=k[3], diff_rs_million=round(diff, 1),
                            pct=round(100 * diff / float(d["total"]["rs_million"]), 1)))
fd = {(r["province"], r["fiscal_year"], r["item"]): r for r in R if r["version"] == "actual_finance_division"}
for r in R:
    if r["version"] != "actual" or r["item"] not in ("current_total", "development"): continue
    f = fd.get((r["province"], r["fiscal_year"], r["item"]))
    if not f: continue
    d = float(r["rs_million"]) - float(f["rs_million"])
    if abs(d) > 0.02 * float(f["rs_million"]):
        out.append(dict(kind="provincial actual vs Finance Division actual", province=r["province"], fiscal_year=r["fiscal_year"], item=r["item"],
                        version="actual", value_a=f["rs_million"], source_a=f["source_doc"], value_b=r["rs_million"], source_b=r["source_doc"],
                        diff_rs_million=round(d, 1), pct=round(100 * d / float(f["rs_million"]), 1)))
# keep one row per provincial actual (several papers repeat the same actual)
seen, final = set(), []
for o in out:
    key = (o["kind"], o["province"], o["fiscal_year"], o["item"], o["value_a"], o["value_b"])
    if key not in seen: seen.add(key); final.append(o)
with open(sys.argv[2], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(final[0].keys())); w.writeheader(); w.writerows(final)
print(len(final), "discrepancies")
