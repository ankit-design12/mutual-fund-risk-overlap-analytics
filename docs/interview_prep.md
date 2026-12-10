# Interview Preparation Guide — Project 3 (Mutual Fund Risk & Overlap Analytics)

## 1. 60-Second Elevator Pitch
> "I built an institutional Mutual Fund Risk, Return, and ISIN-Level Overlap Analytics platform covering five major Indian Large-Cap Direct-Growth funds from five distinct AMCs—ICICI Prudential, SBI, Nippon India, ABSL, and Kotak—using 1,230 strictly aligned daily AMFI NAV observations and official October 31, 2026 SEBI Excel portfolio disclosures. Rather than ranking funds solely by past CAGR, the engine measures risk-adjusted performance via consistent daily-arithmetic Sharpe and Sortino ratios, matches underlying equities strictly by 12-character ISIN across all 174 unique stocks, and quantifies true look-through concentration. I found an average pairwise overlap of 54.9% (peaking at 61.7%), with 51 stocks owned by three or more funds. Under equal 20% allocations, the Effective Number of Funds (`N_eff`) drops from 5.00 to just 1.56, and Banking exposure hits 27.1%—demonstrating why owning multiple same-category large-cap funds creates a diversification illusion."

## 2. Worked Numerical Example (Overlap & `N_eff`)
Suppose Fund A holds `[HDFC 10%, ICICI 10%, Rest 80% disjoint]` and Fund B holds `[HDFC 8%, ICICI 12%, Rest 80% disjoint]`:
- Overlap `(A, B) = min(10%, 8%) + min(10%, 12%) = 8% + 10% = 18%` (`0.18`).
- At equal 50/50 weights (`a = [0.5, 0.5]`), `a^T O a = 0.25(1) + 0.25(1) + 2*0.25(0.18) = 0.59`.
- `N_eff = 1 / 0.59 = 1.69` effective funds instead of `2.00`.

## 3. 20 Likely Interview Questions & Answers
1. **Why match mutual fund holdings strictly by ISIN rather than company name?**
   Different AMCs spell company names inconsistently (`ICICI Bank Ltd.` vs `ICICI BANK LIMITED`), whereas the 12-character SEBI ISIN (`INE090A01021`) uniquely identifies the exact security.
2. **Why rescale equity weights to 100% before computing overlap, yet keep Cash/Debt separate in Look-Through?**
   Two funds holding 95% vs 98% equities have slight cash drag differences; rescaling equity holdings isolates pure stock-selection overlap, while Total-NAV Look-Through preserves the ~3% cash/TREPS cushion accurately.
3. **Why shouldn't you subtract Expense Ratio again from published NAV returns?**
   SEBI-mandated daily NAVs are already calculated *net* of the scheme's Total Expense Ratio (daily accrual); subtracting TER again double-counts costs.
4. **Why use `R_ann = mean(r_d) * 252` in Sharpe and Sortino while calculating CAGR separately?**
   Daily excess returns scale linearly in expectation (`mean * 252`) against `sqrt(252)` volatility, ensuring time-consistent mean-variance Sharpe/Sortino scaling, while CAGR measures true compounded wealth growth.
5. **Explain the difference between Sharpe and Sortino ratios.**
   Sharpe penalizes all volatility (upside rallies and crashes equally), whereas Sortino only penalizes downside deviations falling below the daily risk-free minimum acceptable return (`rf_daily = 6.50% / 252`).
6. **What is the Effective Number of Funds (`N_eff`) and is it an official SEBI metric?**
   `N_eff = 1 / (a^T O a)` measures how many zero-overlap funds provide equivalent idiosyncratic diversification (`1.56` here vs nominal `5.0`). It is an illustrative analytical metric, NOT an official SEBI disclosure.
7. **Why did `N_eff` collapse to 1.56 despite selecting 5 different Tier-1 AMCs?**
   Large-cap funds face an investable universe largely defined by SEBI's Top 100 market-cap list, creating ~55% average ISIN overlap and 51 consensus holdings held by >=3 funds.
8. **Why avoid silent forward-filling when aligning daily NAV dates?**
   Forward-filling a missing holiday NAV injects artificial `0.0%` daily returns, biasing daily volatility downward and artificially inflating Sharpe ratios. Inner-joining common dates (`1,230` obs; 8 dropped) keeps risk statistics honest.
9. **What important caveat separates Yahoo Finance `^CNX100` from SEBI's NIFTY 100 TRI benchmark?**
   Yahoo's `^CNX100` is a Price Return Index (dividends excluded), whereas TRI benchmarks and mutual fund NAVs include reinvested dividends—adding ~1–1.5% annual dividend drag to the Price Index comparison.
10. **Why choose the 5 schemes by AUM and distinct AMCs rather than top 5-year past returns?**
    Selecting by past performance creates survivorship/selection bias and implies hindsight chasing. Objective AUM + distinct AMC rules keep the study unbiased.
11. **What does a Stock HHI of 0.0279 (~35.8 effective stocks) tell you despite holding 174 unique equities?**
    174 raw stocks sounds broad, yet tail positions (<0.2%) barely move risk while Top 10 stocks absorb ~43.9% of combined capital—equivalent in concentration to an equal-weighted 36-stock portfolio.
12. **How did you hide network graph edges below 20% and why?**
    We filter `w_pct >= 20.0` before drawing edges to avoid visual clutter from minor overlap. Across these 5 Large-Cap funds, ALL 10 pairs exceed `50%`, proving extreme network density.
13. **Why did Nippon India have the highest Sharpe (0.65) AND highest Volatility (14.1%) in this window?**
    Higher exposure to cyclical/value recovery names drove both greater return variance and superior excess return above `6.5%` over `Dec 2021–Dec 2026`. Past Sharpe does NOT forecast future outperformance.
14. **How did you parse both `.xlsx`, `.zip`, and legacy `.xls` SEBI files reliably?**
    Inspected each AMC statutory structure, detected shifted serial-code columns, ignored non-equity `YTM %` columns, and extracted `^INE...$` listed equity rows while stopping before Derivatives/Cash sections.
15. **What does the Sortino MAR choice do in Python?**
    Using constant `rf_daily = 0.065 / 252` measures shortfall strictly relative to T-Bill opportunity cost across ALL `N` return periods (never dividing only by count of negative days, which distorts downside risk).
16. **How did your Excel workbook compute exact `MIN(w_A, w_B)` overlap without volatile CSE array formulas?**
    Using `=SUMPRODUCT((rangeA<rangeB)*rangeA + (rangeA>=rangeB)*rangeB)/100`, which computes `sum(min(a,b))` natively in Excel with zero `#VALUE!` or `_xlfn.` issues.
17. **What happens in your Streamlit app when a user moves all weight to 1 scheme?**
    `N_eff` updates live to `1.00`, confirming mathematical boundary consistency.
18. **Why avoid issuing a Buy/Hold/Switch recommendation in this case study?**
    Historical NAV ratios are backward-looking and portfolio overlap depends on personal existing holdings and tax/exit-load constraints; our mandate is objective analytics, not advice.
19. **Could two schemes share high overlap yet differ in sector bets?**
    Slightly, via weight sizing, though here `Banks` dominates every scheme (~27.1% combined Look-Through weight).
20. **How would you extend this pipeline to Mid-Cap + Flexi-Cap portfolios?**
    Include Mid/Small-Cap ISIN disclosures alongside Large-Cap schemes to test whether cross-category overlap drops meaningfully (`O_ij < 20%`) and raises `N_eff` closer to nominal fund count.
