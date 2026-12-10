# Methodology — Project 3 (Mutual Fund Risk, Return & Overlap Analytics)

## 1. Scheme Selection Criteria (No Return Bias)
Selected the top five Indian **Equity: Large Cap — Direct Plan — Growth** funds across **five distinct AMCs** meeting:
1. Assets Under Management `>= INR 5,000 Cr` (actual cohort ranges `INR 10,500 Cr` to `INR 76,895 Cr`).
2. Programmatically accessible official October 31, 2026 SEBI monthly portfolio disclosures containing `INE...` equity ISINs (Note: HDFC/Mirae lacked direct programmatic Excel links and Axis omitted ISINs in its summary sheet, so all five selected schemes come directly from official `.xlsx`/`.xls`/`.zip` disclosures with zero fallback required and `5/5` distinct AMCs).
3. At least `1,200` common aligned trading-day NAV observations (`1,230` days verified: `2021-12-01` to `2026-12-09`; 8 mismatch dates dropped without silent forward-filling).

## 2. Performance & Risk Formulas
- **CAGR (Separate from Sharpe/Sortino)**: `(NAV_end / NAV_start)^(365.25 / calendar_days) - 1`. Expense ratios are NOT deducted twice from published NAVs (NAV reflects daily TER accrual).
- **Arithmetic Return (`R_ann`)**: `mean(daily_return) * 252`.
- **Annualized Volatility**: `std(daily_return, ddof=1) * sqrt(252)`.
- **Sharpe Ratio**: `(R_ann - R_f) / Volatility`, where `R_f = 6.50%` (RBI T-Bill benchmark) and `rf_daily = R_f / 252`.
- **Sortino Ratio**: `(R_ann - R_f) / Downside_Dev`, where `Downside_Dev = sqrt(mean(min(0, r_d - rf_daily)^2)) * sqrt(252)`.
- **Maximum Drawdown**: `min(NAV_t / cummax(NAV_t) - 1)`.
- **Benchmark Note**: Yahoo Finance `^CNX100` / `^NSEI` are Price Return Indices (dividends excluded), whereas mutual fund NAVs are Total Return.

## 3. Overlap, `N_eff`, HHI & Look-Through
- **ISIN Matching & Rescaling**: Listed equity weights within each fund are rescaled to `100.0%` (`w_{i,s}^{Eq}`); unmatched derivatives/cash/debt are excluded from Equity Overlap and reported separately as `Cash/Debt/Other (% of Total NAV)`.
- **Pairwise Equity Overlap (`5x5`)**: `O_{ij} = sum_s min(w_{i,s}^{Eq}, w_{j,s}^{Eq})`.
- **Effective Number of Funds (`N_eff`)**: `N_eff = 1 / sum_{i,j} (a_i * a_j * O_{ij})`. Disclosed clearly as an illustrative diversification indicator, NOT an official SEBI metric.
- **Look-Through & HHI**: Combined stock weight `w_s = sum_i a_i * w_{i,s}` computed in both Equity-Rescaled (`100%`) and Total-NAV (`~97% equity + ~3% cash`) views; HHI `= sum(w_s^2)`.
