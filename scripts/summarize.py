import os
import smtplib
from email.message import EmailMessage

import pandas as pd
from google import genai

df = pd.read_csv("data/provincial_budget_vs_actual_fy2017_fy2026_panel.csv")
dev = df[df["item"] == "development"].copy()
dev = dev[dev["fiscal_year"] != "FY2026"]
dev["actual"] = dev["actual_province"].fillna(dev["actual_finance_division"])
dev["flag"] = dev["actual_province"].isna()
dev = dev.dropna(subset=["actual"])

summary = dev.groupby("province")[["budget_estimate", "actual"]].sum()
summary["spent_pct"] = (summary["actual"] / summary["budget_estimate"] * 100).round(1)
summary = summary.sort_values("spent_pct")
flagged = dev[dev["flag"]]["province"].unique().tolist()

table = summary.copy()
table["budget_estimate"] = (table["budget_estimate"] / 1000).round(1)
table["actual"] = (table["actual"] / 1000).round(1)
table = table.rename(columns={
    "budget_estimate": "Budget (Rs billion)",
    "actual": "Spent (Rs billion)",
    "spent_pct": "Share spent (%)",
})

prompt = f"""Use only these numbers. Do not calculate anything new.
Write one line for each of the four provinces, from lowest share spent to highest, then one line of notes.
Say that figures for {", ".join(flagged)} come partly from the Finance Division.
These are totals for FY2017 to FY2025 combined, not yearly figures.
{table.to_string()}"""

client = genai.Client()
reply = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)

with open("SUMMARY.md", "w") as f:
    f.write(reply.text)

user = os.environ["GMAIL_USER"].strip()
password = os.environ["GMAIL_APP_PASSWORD"].replace(" ", "").strip()
print("user length:", len(user), "password length:", len(password))

msg = EmailMessage()
msg["Subject"] = "Provincial development spending summary"
msg["From"] = user
msg["To"] = user
msg.set_content(reply.text)

with smtplib.SMTP("smtp.gmail.com", 587) as server:
    server.starttls()
    server.login(user, password)
    server.send_message(msg)
