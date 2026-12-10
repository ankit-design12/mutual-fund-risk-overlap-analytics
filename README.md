# Project 3 — Indian Mutual Fund Performance, Risk & Portfolio Overlap Analytics

> **Non-Advisory Disclosure:** Educational portfolio analytics project using official SEBI/AMC monthly disclosures and AMFI NAV records. Provides **zero** buy, sell, switch, or retain recommendations.

## Key Analytical Results (`2026-10-31` Disclosures | `1,230` Aligned Days `2021-12-01` to `2026-12-09`)
- **Unbiased Cohort (5/5 Distinct Tier-1 AMCs `>= INR 5,000 Cr` AUM)**: `ICICI Prudential` (`₹76,895 Cr`), `SBI` (`₹52,416 Cr`), `Nippon India` (`₹52,109 Cr`), `Aditya Birla Sun Life` (`₹28,167 Cr`), and `Kotak` (`₹10,500 Cr`) Large-Cap Direct-Growth plans.
- **5-Year Risk & Return Range (`Rf = 6.50%`)**: Aligned 5Y CAGR spans `11.18%` (`SBI`/`ABSL`) to `15.24%` (`Nippon India`), Sharpe spans `0.40` to `0.65`, and Max Drawdown ranges `-15.37%` to `-16.68%` (Expense ratio is NOT double-deducted from published NAV returns).
- **Diversification Illusion (`54.9%` Avg Overlap)**: Strict ISIN matching (`174` unique `INE...` stocks) yields pairwise overlaps of `50.6%` to `61.7%` (`51` stocks held by `>=3` funds). Under equal `20%` allocations, **Effective Number of Funds `N_eff = 1.56 / 5.00`**, `Top 5` stocks absorb `29.0%` of equity, and `Banks` sector alone hits `27.1%` (`~3.0%` residual sits in cash/TREPS).

## Repository Structure
```text
Project-3-Mutual-Fund-Analytics/
├── app.py                     # Interactive Streamlit dashboard (live custom weights & network filter)
├── data/
│   ├── raw/                   # Official Oct 2026 AMC SEBI spreadsheets + mf_holdings + aligned NAVs
│   └── processed/             # Performance, 5x5 overlap, common >=3, Look-Through CSVs & JSON summary
├── docs/                      # methodology.md, data_dictionary.md, source_register.md, validation_report.md, interview_prep.md
├── outputs/
│   ├── Mutual_Fund_Risk_Overlap_Model.xlsx    # 6-tab workbook (1,848 formulas; Excel COM 7/7 parity PASS)
│   ├── Project-3_Mutual_Fund_Case_Study.pdf   # 4-page PDF case study
│   └── charts/                                # 7 PNG charts (incl. >=20% edge network & heatmap)
├── src/                       # Modular fetcher, loader, analytics, charts, Excel builder, validator, PDF builder
├── tests/                     # 6 pytest tests (all passing)
└── requirements.txt           # Pinned Python 3.14.2 dependencies
```

## How to Run Pipeline, Tests & Interactive Dashboard
```powershell
cd Project-3-Mutual-Fund-Analytics
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.run_all
.\.venv\Scripts\python.exe -m pytest -v tests/
.\.venv\Scripts\python.exe -m streamlit run app.py
```
