# Pluto Packaging • Customer intelligence and retention

**Start here** — unzip and double-click **demo-results/index.html** for the synthetic report. No installation is needed to view it.

Who has gone quiet, how often do accounts order and what is their gross sales value? Use the report to investigate accounts with the sales team. Inactivity is an observation over 90 days, not evidence of permanent churn.

## How it works

1. accounts.csv contains RFM measures for customers who bought in the trailing 365 days. Recency measures days since last sale, frequency counts distinct purchase dates so multiple lines on one day count once, monetary value sums gross sales. Older dormant accounts are outside this scope.
2. segments.csv describes three K-Means groups built from log1p-transformed, standardised RFM values. Group 1 has the lowest median spend. Group identities can change each run as the data changes. Skip clustering below 12 accounts or three unique profiles. Review suggestions are separate rules at 90 and 180 days. Check seasonal patterns before contacting anyone.
3. history.csv recreates snapshots every 90 days going backwards. A label of 1 means no accepted sale in the following 90 days. Each snapshot uses a full prior year and a completed outcome period. The last two snapshots form a chronological test. The same accounts may recur. This evaluates later behaviour among known customers.
4. Logistic regression uses scaled log RFM features. Require four snapshots, 80 training rows, 30 distinct training accounts, 12 examples per training class, and 30 test rows with both outcomes. These are conservative pilot rules, not statistical guarantees. When eligible, evaluation.csv compares Brier score (mean squared probability error, lower is better) and ROC AUC (ranking) against a constant training inactivity rate.
5. Only when Brier improves do we refit on all labelled windows and show exploratory percentages. The test influences this display decision. Validate again on fresh data before acting. If evidence is sparse, use RFM and the review rules. Never interpret a missing score as zero risk.

Keep customer IDs consistent across years. A change in ledger naming can look like a lost customer. The tool sends no messages.

## Run locally on Mac

Open Terminal in the unzipped project directory. Use Python 3.12 or 3.13. The first installation needs internet access. The analysis runs locally.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python app.py
open demo-results/index.html
```

## Run privately on a copy of the ledger

Keep the workbook outside your repository. Adjust the path and date. September 2026 is an example cutoff for a historical run. Use the last fully reconciled month-end.

```bash
python app.py --input "$HOME/Downloads/PLUTO TRADING COMPANY.xlsx" --as-of 2026-09-30 && open private-results/index.html
```

Alternatively supply a CSV using the same command with a different filename. Input is one row per confirmed gross sale, one currency, comparable units, ISO dates, plain numeric fields. No payments or returns. Example below.

```csv
date,customer,units,amount
2025-04-10,Account-001,500,17500
2025-04-11,Account-002,200,8000
```

**Pluto workbook mapping** — reads cached Excel values from each supported customer sheet. Recalculate and save formulas in Excel first. Sheet name is the account. Header within first six rows includes DESCRIPTION, CATEGORY or CAT, Qty, DUE or AMOUNT DUE. DATE is used when present, otherwise two columns before DESCRIPTION. Only sale, sales, C.sale, C.sales and credit sale variants are included. Dates must be Excel dates or ISO text from 2020 through the cutoff. Quantity and billings must be positive. No dates are inferred from adjacent rows. Summary, UK orders, cheque and unsupported sheets are skipped. Check excluded.csv, where row 0 indicates a whole sheet. Blank rows are ignored. Review duplicate lines manually. Returns and rejects are excluded rather than netted off. No exchange-rate conversion.

**Privacy** — private-results contains sensitive data. Keep it local. Each successful run replaces prior reports in its mode. Share only the original ZIP or synthetic demo. No real ledger, trained private models or credentials are bundled.

**Code tour** — common.py covers data import, demo generation and HTML. app.py contains the business logic. Read the tests for examples and change one assumption at a time.
