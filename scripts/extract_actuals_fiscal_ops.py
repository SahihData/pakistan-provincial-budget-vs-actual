"""Actual provincial spending, FY2017-FY2026, from Finance Division Fiscal Operations July-June reports
(Tables 6-9: Punjab, Sindh, Khyber Pakhtunkhwa, Balochistan). Rs million. Reads the PDF text layer.
Usage: python3 -I extract_actuals_fiscal_ops.py <folder with the PDFs> <out.csv>"""
import csv, re, subprocess, sys, os
FILES = {  # fiscal year -> uploaded file (saved name), report
 "FY2017": "98d35794-05d0-4665-a8f1-5859d7fc1f07", "FY2018": "e29e5dfa-0ef3-4cf6-8046-d0fbfedbe9f6",
 "FY2019": "fb7d8a61-2731-478f-afa6-da44c9991cca", "FY2020": "1d857325-8831-4bed-b1c1-ee9fe9bb80c6",
 "FY2021": "73420a43-4ffc-44aa-a9a4-09338b709ca2", "FY2022": "33fee23f-2e87-4371-9c89-42baec522daa",
 "FY2023": "c31b7db4-b9e6-416d-b808-1639e9b1b2b0", "FY2024": "895c7277-f48c-4a10-8ae8-e4c1591d45b7",
 "FY2025": "62e29501-da29-469c-8e12-ceb5989fd5d4", "FY2026": "695854a9-fe62-4093-9faa-064417953f17",
}
PROV = {"Table 6": "punjab", "Table 7": "sindh", "Table 8": "khyber_pakhtunkhwa", "Table 9": "balochistan"}
ITEMS = [("total_expenditure", r"^\s*(2\.)?\s*Total expenditure"), ("current", r"^\s*(\(a\))?\s*Current expenditure"),
         ("development", r"^\s*(\(b\))?\s*Development expenditure"), ("statistical_discrepancy", r"^\s*(\(c\))?\s*Statistical Discrepancy")]
NAMES = {"PUNJAB": "punjab", "SINDH": "sindh", "KHYBER": "khyber_pakhtunkhwa", "KPK": "khyber_pakhtunkhwa", "NWFP": "khyber_pakhtunkhwa", "BALOCHISTAN": "balochistan"}
NUM = re.compile(r"\(?-?[\d,]+\)?|-(?=\s|$)")
def val(tok):
    if tok == "-": return 0
    neg = tok.startswith("(") or tok.startswith("-")
    v = int(tok.strip("()-").replace(",", ""))
    return -v if neg else v
src, out = sys.argv[1], sys.argv[2]
rows = []
for fy, f in FILES.items():
    txt = subprocess.run(["pdftotext", "-layout", os.path.join(src, f), "-"], capture_output=True, text=True).stdout
    blocks = re.split(r"(?m)^\s*(Table \d+)\s*$", txt)
    for i in range(1, len(blocks), 2):
        t = blocks[i]
        if t not in PROV: continue
        body = blocks[i + 1]
        title = next((l for l in body.splitlines() if "Provincial Government" in l), "")
        prov = next((v for k, v in NAMES.items() if k in title.upper()), None)
        if prov != PROV[t]: raise SystemExit(f"{fy} {t}: title says {title.strip()!r}")
        got = {}
        for key, pat in ITEMS:
            line = next((l for l in body.splitlines() if re.search(pat, l, re.I) and re.search(r"\d", l)), None)
            if line is None: continue
            label_end = re.search(pat, line, re.I).end()
            toks = NUM.findall(line[label_end:].replace(")", ") "))
            toks = [x for x in toks if x not in ("",)]
            got[key] = val(toks[-1])
        chk = got["current"] + got["development"] + got.get("statistical_discrepancy", 0) - got["total_expenditure"]
        for k, v in got.items():
            rows.append([PROV[t], fy, k, v, f"Fiscal Operations July-June {int(fy[2:])-1}-{fy[4:]}, {t}", "abs(sum-total)=%d" % abs(chk)])
with open(out, "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["province", "fiscal_year", "item", "rs_million", "source", "check"]); w.writerows(rows)
print(len(rows), "rows")
