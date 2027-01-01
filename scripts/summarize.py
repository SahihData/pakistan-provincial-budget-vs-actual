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

prompt = f"""Use only these numbers. Do not calculate anything new.
Write a 5-line summary of which provinces spent the least of their development budget.
Say that figures for {flagged} come partly from the Finance Division.
{summary.to_string()}"""

client = genai.Client()
reply = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)

with open("SUMMARY.md", "w") as f:
    f.write(reply.text)

msg = EmailMessage()
msg["Subject"] = "Provincial development spending summary"
msg["From"] = os.environ["GMAIL_USER"]
msg["To"] = os.environ["GMAIL_USER"]
msg.set_content(reply.text)

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
    server.login(os.environ["GMAIL_USER"], os.environ["GMAIL_APP_PASSWORD"])
    server.send_message(msg)
