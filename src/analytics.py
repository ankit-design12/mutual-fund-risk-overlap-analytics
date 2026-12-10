"""Performance, Risk, ISIN Overlap, Effective Number of Funds (N_eff), and Look-Through Analytics."""
from dataclasses import dataclass
from typing import Dict, List
import numpy as np
import pandas as pd

from .data_loader import Project3Dataset

FUND_IDS = ["ICICI_LC", "SBI_LC", "NIPPON_LC", "ABSL_LC", "KOTAK_LC"]


def _cagr_from_dates(series: pd.Series, years_lookback: int | None = None) -> float:
    """Compute exact calendar-day CAGR using actual date span (no forward-fill)."""
    s = series.dropna()
    end_dt = s.index.max()
    if years_lookback is not None:
        target_start = end_dt - pd.DateOffset(years=years_lookback)
        sub = s[s.index >= target_start]
    else:
        sub = s
    start_dt = sub.index.min()
    days = (end_dt - start_dt).days
    if days <= 0 or float(sub.iloc[0]) <= 0 or float(sub.iloc[-1]) <= 0:
        return float("nan")
    return float((float(sub.iloc[-1]) / float(sub.iloc[0])) ** (365.25 / days) - 1.0)


def _one_year_return(series: pd.Series) -> float:
    s = series.dropna()
    end_dt = s.index.max()
    sub = s[s.index >= end_dt - pd.DateOffset(years=1)]
    return float(float(sub.iloc[-1]) / float(sub.iloc[0]) - 1.0)


def _max_drawdown(series: pd.Series) -> float:
    s = series.dropna()
    peak = s.cummax()
    dd = s / peak - 1.0
    return float(dd.min())


@dataclass
class MutualFundAnalyticsResult:
    performance_table: pd.DataFrame
    overlap_matrix: pd.DataFrame
    common_stocks_full: pd.DataFrame
    common_stocks_ge3: pd.DataFrame
    look_through_stocks: pd.DataFrame
    look_through_sectors: pd.DataFrame
    diversification_summary: Dict[str, object]
    cumulative_growth_index100: pd.DataFrame


def compute_look_through_and_neff(
    holdings_df: pd.DataFrame,
    overlap_df: pd.DataFrame,
    schemes_df: pd.DataFrame,
    weights: Dict[str, float],
) -> Dict[str, object]:
    """Compute N_eff, Look-Through stock & sector tables, Cash residual, and HHI for custom weights."""
    w_arr = np.array([weights[f] for f in FUND_IDS], dtype=float)
    w_sum = float(w_arr.sum())
    if w_sum <= 0:
        raise ValueError("Allocation weights must sum to > 0.")
    w_arr = w_arr / w_sum

    O = overlap_df.loc[FUND_IDS, FUND_IDS].values  # fractions in [0, 1]
    denom = float(w_arr @ O @ w_arr)
    n_eff = 1.0 / denom if denom > 0 else float("nan")

    # Build ISIN x Fund matrix for both Equity-Rescaled (%) and Total-NAV (%)
    piv_eq = holdings_df.pivot(index="isin", columns="fund_id", values="equity_rescaled_pct").fillna(0.0)
    piv_nav = holdings_df.pivot(index="isin", columns="fund_id", values="pct_of_nav").fillna(0.0)
    meta_isin = holdings_df.groupby("isin", as_index=False).agg({"stock_name": "first", "sector": "first"})

    comb_eq = np.zeros(len(piv_eq), dtype=float)
    comb_nav = np.zeros(len(piv_nav), dtype=float)
    for idx_f, fid in enumerate(FUND_IDS):
        if fid in piv_eq.columns:
            comb_eq += w_arr[idx_f] * piv_eq[fid].values
        if fid in piv_nav.columns:
            comb_nav += w_arr[idx_f] * piv_nav[fid].values

    lt_df = pd.DataFrame({
        "isin": piv_eq.index,
        "Combined_Equity_Weight_Pct": comb_eq,
        "Combined_Total_NAV_Weight_Pct": comb_nav,
    }).merge(meta_isin, on="isin", how="left")
    lt_df = lt_df.sort_values("Combined_Equity_Weight_Pct", ascending=False).reset_index(drop=True)

    # Sector aggregation (Equity-Scaled)
    sec_df = (
        lt_df.groupby("sector", as_index=False)[["Combined_Equity_Weight_Pct", "Combined_Total_NAV_Weight_Pct"]]
        .sum()
        .sort_values("Combined_Equity_Weight_Pct", ascending=False)
        .reset_index(drop=True)
    )

    # Residual Cash/Debt/Other Total-NAV weighted average directly from unrounded NAV weights
    weighted_eq_pct = float(np.sum(comb_nav))
    cash_residual_pct = 100.0 - weighted_eq_pct

    # HHI (0..1 scale on equity fractions) & Effective number of stocks
    eq_fracs = lt_df["Combined_Equity_Weight_Pct"].values / 100.0
    hhi_stocks = float(np.sum(eq_fracs ** 2))
    eff_stocks = 1.0 / hhi_stocks if hhi_stocks > 0 else float("nan")

    sec_fracs = sec_df["Combined_Equity_Weight_Pct"].values / 100.0
    hhi_sectors = float(np.sum(sec_fracs ** 2))

    return {
        "n_eff": float(n_eff),
        "avg_pairwise_overlap_pct": float((np.sum(O) - 5.0) / 20.0 * 100.0),
        "unique_stock_count": int((lt_df["Combined_Equity_Weight_Pct"] > 0).sum()),
        "top5_stocks_equity_pct": float(lt_df.head(5)["Combined_Equity_Weight_Pct"].sum()),
        "top10_stocks_equity_pct": float(lt_df.head(10)["Combined_Equity_Weight_Pct"].sum()),
        "top5_sectors_equity_pct": float(sec_df.head(5)["Combined_Equity_Weight_Pct"].sum()),
        "weighted_equity_nav_pct": float(weighted_eq_pct),
        "weighted_cash_other_nav_pct": float(cash_residual_pct),
        "stock_hhi": hhi_stocks,
        "effective_stock_count": eff_stocks,
        "sector_hhi": hhi_sectors,
        "look_through_stocks": lt_df,
        "look_through_sectors": sec_df,
    }


def run_mf_analytics(ds: Project3Dataset, weights: Dict[str, float] | None = None) -> MutualFundAnalyticsResult:
    """Compute aligned risk/return performance, ISIN overlap matrix, common holdings, N_eff, and Look-Through."""
    if weights is None:
        weights = {f: 0.20 for f in FUND_IDS}

    rf_ann = float(ds.meta["risk_free_rate_annual"])
    rf_daily = rf_ann / 252.0
    navs = ds.navs.copy()
    rets = navs.pct_change().dropna()
    bench_ret = rets["NIFTY100_IDX"]

    # 1. Performance & Risk Table (5 Schemes + Nifty 100 + Nifty 50)
    scheme_lookup = ds.schemes_df.set_index("fund_id").to_dict(orient="index")
    series_order = FUND_IDS + ["NIFTY100_IDX", "NIFTY50_IDX"]
    perf_rows = []
    for col in series_order:
        s_nav = navs[col]
        r_d = rets[col]
        n_obs = len(s_nav)
        r_1y = _one_year_return(s_nav)
        cagr_3y = _cagr_from_dates(s_nav, 3)
        cagr_5y = _cagr_from_dates(s_nav, None)  # exact aligned window (~5Y)
        r_ann = float(r_d.mean() * 252.0)  # Exact specified definition for Sharpe & Sortino
        vol_ann = float(r_d.std(ddof=1) * np.sqrt(252.0))
        excess_d = r_d - rf_daily
        downside_dev = float(np.sqrt(np.mean(np.minimum(0.0, excess_d.values) ** 2)) * np.sqrt(252.0))
        sharpe = (r_ann - rf_ann) / vol_ann if vol_ann > 0 else float("nan")
        sortino = (r_ann - rf_ann) / downside_dev if downside_dev > 0 else float("nan")
        mdd = _max_drawdown(s_nav)

        if col in scheme_lookup:
            te = float((r_d - bench_ret).std(ddof=1) * np.sqrt(252.0))
            info_r = float(((r_d - bench_ret).mean() * 252.0) / te) if te > 0 else float("nan")
            sm = scheme_lookup[col]
            lbl = sm["short_name"]
            amc = sm["amc"]
            aum = float(sm["aum_inr_cr"])
            ter = float(sm["expense_ratio_pct"])
            eq_pct = float(sm["equity_pct_of_nav"])
            stk_cnt = int(sm["equity_stock_count"])
        else:
            te, info_r = 0.0 if col == "NIFTY100_IDX" else float("nan"), float("nan")
            lbl = "NIFTY 100 (Price Index Proxy)" if col == "NIFTY100_IDX" else "NIFTY 50 (Price Index Proxy)"
            amc, aum, ter, eq_pct, stk_cnt = "NSE Indices", float("nan"), float("nan"), 100.0, 100 if col == "NIFTY100_IDX" else 50

        perf_rows.append({
            "ID": col,
            "Scheme_or_Benchmark": lbl,
            "AMC": amc,
            "AUM_INR_Cr": aum,
            "Expense_Ratio_Pct": ter,
            "Aligned_Obs": n_obs,
            "Equity_Pct_of_NAV": eq_pct,
            "Stock_Count": stk_cnt,
            "Return_1Y_Pct": r_1y * 100.0,
            "CAGR_3Y_Pct": cagr_3y * 100.0,
            "CAGR_5Y_Window_Pct": cagr_5y * 100.0,
            "R_ann_Arith_Pct": r_ann * 100.0,
            "Volatility_Ann_Pct": vol_ann * 100.0,
            "Downside_Dev_Ann_Pct": downside_dev * 100.0,
            "Sharpe_Ratio": sharpe,
            "Sortino_Ratio": sortino,
            "Max_Drawdown_Pct": mdd * 100.0,
            "Tracking_Error_vs_N100_Pct": te * 100.0 if pd.notna(te) else float("nan"),
            "Info_Ratio_vs_N100": info_r,
        })
    perf_df = pd.DataFrame(perf_rows)

    # 2. Strict ISIN-Matched 5x5 Equity Overlap Matrix (Rescaled Equity Weights)
    piv_eq = ds.holdings.pivot(index="isin", columns="fund_id", values="equity_rescaled_pct").fillna(0.0)
    piv_nav = ds.holdings.pivot(index="isin", columns="fund_id", values="pct_of_nav").fillna(0.0)
    overlap_mat = pd.DataFrame(index=FUND_IDS, columns=FUND_IDS, dtype=float)
    for fi in FUND_IDS:
        for fj in FUND_IDS:
            ov = float(np.sum(np.minimum(piv_eq[fi].values, piv_eq[fj].values))) / 100.0  # fraction 0..1
            overlap_mat.loc[fi, fj] = ov

    # 3. Common Stocks Table across all ISINs
    meta_isin = ds.holdings.groupby("isin", as_index=False).agg({"stock_name": "first", "sector": "first"})
    common = piv_eq[FUND_IDS].copy()
    common["Funds_Held_Count"] = (common[FUND_IDS] > 0).sum(axis=1)
    common["Avg_Weight_Held_Funds_Pct"] = common[FUND_IDS].replace(0.0, np.nan).mean(axis=1)
    common["Min_Weight_All5_Pct"] = common[FUND_IDS].min(axis=1)
    common = common.reset_index().merge(meta_isin, on="isin", how="left")
    cols_order = ["isin", "stock_name", "sector", "Funds_Held_Count"] + FUND_IDS + ["Avg_Weight_Held_Funds_Pct", "Min_Weight_All5_Pct"]
    common = common[cols_order].sort_values(["Funds_Held_Count", "Avg_Weight_Held_Funds_Pct"], ascending=[False, False]).reset_index(drop=True)
    common_ge3 = common[common["Funds_Held_Count"] >= 3].reset_index(drop=True)

    # 4. N_eff and Look-Through Combined Portfolio
    lt_res = compute_look_through_and_neff(ds.holdings, overlap_mat, ds.schemes_df, weights)
    cum_idx = (navs / navs.iloc[0]) * 100.0

    return MutualFundAnalyticsResult(
        performance_table=perf_df,
        overlap_matrix=overlap_mat,
        common_stocks_full=common,
        common_stocks_ge3=common_ge3,
        look_through_stocks=lt_res["look_through_stocks"],
        look_through_sectors=lt_res["look_through_sectors"],
        diversification_summary={k: v for k, v in lt_res.items() if k not in {"look_through_stocks", "look_through_sectors"}},
        cumulative_growth_index100=cum_idx,
    )
