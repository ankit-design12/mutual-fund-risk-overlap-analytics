# Validation & Verification Report — Project 3 (Mutual Fund Risk & Overlap Analytics)

## 1. Automated Test Suite (`pytest`)
Executed via isolated Python 3.14.2 virtual environment (`.\.venv\Scripts\python.exe -m pytest -v tests/`):
- **Total Tests**: `6 passed`, `0 failed` (`1.37s`).
- **Scope Verified**:
  - `test_five_distinct_amcs_and_aum_floor`: Confirms `5/5` distinct Tier-1 AMCs, all `>= INR 5,000 Cr` AUM (`INR 10,500–76,895 Cr`), `1,230 >= 1,200` aligned daily NAVs, and zero missing values.
  - `test_holdings_isin_validity_and_equity_sums`: Confirms `100%` valid `^INE[0-9A-Z]{9}$` equity ISINs, zero duplicate `(fund_id, isin)` rows, and `100.000%` rescaled equity weight sums.
  - `test_overlap_matrix_and_neff_properties`: Confirms symmetric `5x5` overlap matrix with `1.0` diagonal, `1.0 <= N_eff <= 5.0` bounds, and exact `N_eff == 1.0` convergence under single-fund concentration.
  - `test_r_ann_sharpe_sortino_and_look_through_totals`: Independently verifies `R_ann = mean(r_d) * 252`, Sharpe, Sortino (MAR `= 0.065 / 252`), and exact `100.00%` Total-NAV equity + Cash/Other reconciliation.
  - `test_excel_sheets_and_formulas` & `test_pdf_7charts_and_streamlit_valid`: Verifies `1,848` workbook formulas across 6 tabs, PDF report, 7 charts, and Streamlit `app.py` runtime (`AppTest` verified cleanly: `5 metrics, 4 tabs`, zero runtime exceptions).

## 2. Three-Layer Excel Verification (`Mutual_Fund_Risk_Overlap_Model.xlsx`)
1. **Layer 1 (`openpyxl` Formula Audit)**: **PASS** (`1,848` dynamic formulas across 6 sheets, `0` defined names, `0` syntax errors).
2. **Layer 2 (Microsoft Excel 16.0 COM Live Recalculation)**: **PASS** (`0` Excel formula errors across all worksheets).
3. **Layer 3 (Numerical Parity — Excel COM vs. Python)**: **7 / 7 PASS**

| Parity Target Metric | Excel Cell | Excel Cached Value | Python Value | Abs Diff | Status |
|---|---|---|---|---|---|
| ICICI Rescaled Equity Sum (%) | `Common_Stocks!F179` | `100.0000` | `100.0000` | `5.68e-14` | PASS |
| Kotak Rescaled Equity Sum (%) | `Common_Stocks!J179` | `100.0000` | `100.0000` | `5.68e-14` | PASS |
| Consensus Stocks (`>= 3` Funds) | `Common_Stocks!E179` | `51` | `51` | `0.00` | PASS |
| ICICI vs. Kotak Pairwise Overlap | `Overlap_Matrix!G6` | `0.617154` | `0.617154` | `0.00` | PASS |
| Effective Number of Funds (`N_eff`) | `Overlap_Matrix!C21` | `1.564843` | `1.564843` | `2.22e-16` | PASS |
| Top 1 Look-Through Stock (`ICICI Bank`) | `Look_Through!F5` | `8.437019` | `8.437019` | `0.00` | PASS |
| Top 5 Look-Through Cumulative (%) | `Look_Through!H9` | `29.018292` | `29.018292` | `3.55e-15` | PASS |
