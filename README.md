# Project 3 — Indian Mutual Fund Performance, Risk & Portfolio Overlap Analytics

[![pytest](https://img.shields.io/badge/pytest-6_passed-success.svg)](./tests/) ![Python 3.14](https://img.shields.io/badge/Python-3.14-blue.svg) ![Streamlit App](https://img.shields.io/badge/Streamlit-Interactive_App-FF4B4B.svg) ![Excel COM Verified](https://img.shields.io/badge/Excel_COM-1848_Formulas_PASS-success.svg)

**Quick Links:** [PDF Case Study](./outputs/Project-3_Mutual_Fund_Case_Study.pdf) · [Excel Overlap Model](./outputs/Mutual_Fund_Risk_Overlap_Model.xlsx) · [Streamlit App (`app.py`)](./app.py) · [Methodology](./docs/methodology.md) · [Interview Prep](./docs/interview_prep.md)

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


## Key Visualizations
| 5x5 ISIN Holdings Overlap Heatmap | Overlap Network (>=20% Edges) |
|---|---|
| ![Overlap Heatmap](outputs/charts/overlap_heatmap_5x5.png) | ![Overlap Network](outputs/charts/overlap_network_graph.png) |

## Deploy on Streamlit Community Cloud
Configured with `.streamlit/config.toml` and cross-platform `requirements.txt` (`pywin32` isolated to `win32`). When connecting on [share.streamlit.io](https://share.streamlit.io), choose **Main file path:** `app.py` and **Python 3.14** under Advanced Settings.

## Complete 5-Project Finance Portfolio
- [1. TCS Equity Research & DCF Valuation](https://github.com/ankit-design12/equity-research-tcs-dcf)
- [2. Indian Mainboard IPO Listing Reality Checker](https://github.com/ankit-design12/ipo-listing-reality-checker)
- [3. Mutual Fund Risk, Return & Overlap Analytics](https://github.com/ankit-design12/mutual-fund-risk-overlap-analytics) *(Current Repo)*
- [4. Forensic Accounting Red-Flag Screener](https://github.com/ankit-design12/forensic-accounting-red-flag-screener)
- [5. Apparel E-Commerce FP&A Model](https://github.com/ankit-design12/ecommerce-fpa-profitability-model)
