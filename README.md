# Zippto Night Owl — Night delivery profitability

India AI Open · Round 2 · Data Analyst (Gen AI) · Build

Does midnight grocery delivery generate enough incremental contribution to justify its operating cost? This project answers all twelve official questions, evaluates the randomized fee-waiver experiment, and delivers a decision-ready dashboard and report.

## Results

- 316,981 unique non-test delivered orders from 340,249 raw rows.
- 29,343 of 173,726 post-launch delivered orders occurred at night (16.89%).
- Night contribution: **INR -21.52 per order**, versus day INR +97.17.
- Treatment increased night orders per assigned user by 14.85%, but the allocated margin per assigned user was INR 19.17 worse than control.
- Observed frequency lift faded from 36.57% in week 9 to approximately zero in week 16.
- Recommendation: no blanket free-delivery expansion; pilot targeted changes and review the weakest city/store combinations.

The primary margin formula follows the explicit provided cost sheet; refund-adjusted sensitivity appears in Q6 and the report. All results are reproducible, not manually entered dashboard numbers.

## How to run (Windows PowerShell)

Extract this project folder to a suitable drive, for example `A:\zippto_night_owl`. Open PowerShell in that folder. Python 3.11 or 3.12 is recommended for dependency support (Python 3.13 may also work with current wheels).

```powershell
cd A:\zippto_night_owl
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the Local URL printed by Streamlit in your browser. The SQL model is bundled in compressed form so the dashboard does not require a database service. The underlying SQLite file is extracted on first use.

### Rebuild from the official source

Download or use your original Zippto v1.1 ZIP. Extract its nine files into `data/raw` (ignored by Git). Run:

```powershell
.\.venv\Scripts\python.exe analysis.py --data data/raw
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe report/build_report.py
```

Dataset: https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip

Rebuilding regenerates the cleaned database, compressed deployment model, audit and experiment results, SQL answer tables, city economics and bonuses. Do not push the raw ZIP or CSVs. The compact generated model contains only analytical columns and pseudonymous identifiers from the challenge dataset. Review competition data-sharing rules before committing it publicly. If you must omit the compressed model, add `outputs/zippto.sqlite.gz` to .gitignore; dashboard startup then downloads the official archive and rebuilds (requires access to the official CDN). Test this alternative after deployment.

## Repository layout

| File | Purpose |
|---|---|
| `analysis.py` | Canonical cleaning, refund attribution, ledger, statistics and forecasting |
| `sql/q01.sql`–`sql/q12.sql` | Exact official business answers |
| `sql/unit_economics.sql` | City-by-hour-band margin build-up |
| `dashboard_data.py` | Parameterized dashboard filtering, KPIs and drill-down |
| `app.py` | Streamlit dashboard |
| `outputs/audit.json` | Data-quality counts and validation |
| `outputs/answers.json`, `q*.csv` | Computed answers |
| `outputs/experiment.json` | Assignment checks, effects, significance, intervals, weekly trend |
| `outputs/bonus.json` | Daytime usage and short-horizon forecast |
| `outputs/zippto.sqlite.gz` | Compact analytical model (not raw dataset) |
| `tests/test_project.py` | Independent reconciliation checks |
| `report/Zippto_Night_Owl_Report.pdf` | Full report including one-page CFO memo and SQL answer table |
| `report/build_report.py` | Report generator |
| `WALKTHROUGH.md` | Review guide for the 20-minute AI interview |

## Definitions and analytical choices

- Night: [00:00, 04:00) IST. Day: everything else.
- Launch: 28 Sep 2026 00:00 IST. 16-week order observation: 3 Aug to 22 Nov inclusive.
- Different source system timestamps and city aliases are normalized before identifying duplicate order IDs. Normalized duplicates must agree on all business fields.
- Refund events have a distinct -R suffix and negative GMV. They are linked to the original delivered transaction, so refund amount and attribution are retained without double-counting orders.
- Margin = 22% × (GMV − discount) + delivery fee − rider − packaging − full night store cost. Full calendar uses all 16 enabled stores × 56 nights; observed idle store nights = 0. Idle costs are preserved separately in a ledger.
- ITT comparisons include all 42,000 assigned customers, including zero-order customers. Confidence intervals and tests use customer-level means or customer-clustered ratio estimates. All secondary/weekly results are exploratory; no correction for multiplicity.
- Repeat rate uses at least two selected delivered orders among customers with at least one selected order. In the official night repeat question, all selected orders are postlaunch night orders.
- Observational cohort analysis and simple four-week forecast are explicitly noncausal and directional; ask-data is deterministic query routing, not an LLM.

## Deploy for free

1. Create a **new public GitHub repository** named `zippto-night-owl` in your account (after 21 Dec, as required). Do not initialize it with files if pushing an existing local project.
2. From the extracted project root, after reviewing and testing:
   ```powershell
   git init
   git add .
   git commit -m "Build Zippto Night Owl analysis and dashboard"
   git branch -M main
   git remote add origin https://github.com/YOUR_GITHUB_USERNAME/zippto-night-owl.git
   git push -u origin main
   ```
3. Open https://share.streamlit.io/ and sign in with GitHub. Create a new app from that public repository, main branch, entrypoint `app.py`. Use Python 3.11 or 3.12 if asked for runtime settings. Deploy. Streamlit Community Cloud has a free tier subject to its current limits.
4. Copy the live `*.streamlit.app` URL, open it in an incognito window, test every filter and drill-down, and make sure no login is requested.
5. Open `report/Zippto_Night_Owl_Report.pdf` in the public GitHub repo; use its PDF page URL as report link, then verify incognito access. The challenge explicitly accepts a PDF in the public repository.
6. Make further genuine commits after review, fixes and improvements. Do not fabricate historical commits. Check all links together and only submit after personally understanding the project.

## Submission text (adapt after reviewing the code)

Built a reproducible Python/SQLite analysis of 340,249 raw Zippto transactions, cleaning duplicate IDs, mixed timestamps, aliases, test orders and refunds.
Measured city/hour-level unit economics and randomized free-delivery effects with confidence intervals and a weekly novelty check.
Designed a filterable Streamlit dashboard, SQL answer table, CFO recommendation, and bonus cohort/forecast analyses.

The contest allows AI assistance but requires understanding every line and an honest acknowledgement. The contestant should review and test the code personally, replace or expand the AI judgment notes based on their actual work, and submit only when they can truthfully confirm the required statement.

## Live project links

- [Live dashboard](https://zippto-night-owl-anzar.streamlit.app/)
- [Public repository](https://github.com/Anzar05/zippto-night-owl)
- [PDF report](https://github.com/Anzar05/zippto-night-owl/blob/main/report/Zippto_Night_Owl_Report.pdf)

## Verification

- All 12 business answers reproduced from the original dataset.
- 12/12 automated tests passed on Windows, including dashboard interface and filter validation.
- Dashboard filters tested locally.
- Public dashboard deployed and submission links verified in Incognito.

- Deterministic database compression and deployment database integrity verified.
