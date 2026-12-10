# Data Dictionary — Project 3 (Mutual Fund Risk & Overlap Analytics)

| Variable / Column | Definition / Formula | Unit |
|---|---|---|
| `isin` | 12-character SEBI equity identifier (`INE...`) used for exact security matching | Code |
| `pct_of_nav` | Official disclosed security market value divided by scheme Net Assets | % |
| `equity_rescaled_pct` | Equity holding weight rescaled within listed equities so sum per scheme = `100%` | % |
| `O_ij` (`overlap_matrix`) | `sum_s min(w_{i,s}, w_{j,s})` pairwise portfolio equity overlap | Fraction / % |
| `N_eff` | `1 / (a^T O a)` effective number of independent funds | Count |
| `R_ann_Arith_Pct` | `mean(daily_return) * 252 * 100` (used for Sharpe & Sortino) | % |
| `CAGR_3Y_Pct` / `CAGR_5Y_Window_Pct` | Calendar-day compounded annual growth rate over 3Y / aligned 5Y window | % |
| `Sharpe_Ratio` | `(R_ann - 0.065) / Vol_ann` | Ratio |
| `Sortino_Ratio` | `(R_ann - 0.065) / Downside_Dev_ann` (MAR = `0.065 / 252`) | Ratio |
| `Max_Drawdown_Pct` | Worst peak-to-trough decline over aligned window | % |
| `stock_hhi` / `effective_stock_count` | `sum(w_s^2)` and `1 / stock_hhi` over Look-Through equity fractions | Ratio / Count |
