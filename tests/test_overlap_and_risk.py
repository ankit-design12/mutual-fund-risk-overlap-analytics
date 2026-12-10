"""Unit tests for ISIN overlap matrix, N_eff bounds, Sharpe/Sortino definitions, and Look-Through."""
import numpy as np
import pytest

from src.analytics import FUND_IDS, compute_look_through_and_neff, run_mf_analytics
from src.data_loader import load_project3_data


def test_overlap_matrix_and_neff_properties():
    ds = load_project3_data()
    res = run_mf_analytics(ds)
    O = res.overlap_matrix.loc[FUND_IDS, FUND_IDS].values
    # Symmetric & unit diagonal
    assert np.allclose(np.diag(O), 1.0, atol=1e-6)
    assert np.allclose(O, O.T, atol=1e-6)
    assert (O >= 0.0).all() and (O <= 1.0 + 1e-6).all()

    # N_eff must lie strictly in [1.0, 5.0] for equal weights
    n_eff = res.diversification_summary["n_eff"]
    assert 1.0 <= n_eff <= 5.0
    # Concentrating 100% into a single scheme yields exact N_eff == 1.0!
    single_w = {f: (1.0 if f == FUND_IDS[0] else 0.0) for f in FUND_IDS}
    single = compute_look_through_and_neff(ds.holdings, res.overlap_matrix, ds.schemes_df, single_w)
    assert single["n_eff"] == pytest.approx(1.0, abs=1e-6)


def test_r_ann_sharpe_sortino_and_look_through_totals():
    ds = load_project3_data()
    res = run_mf_analytics(ds)
    rf = ds.meta["risk_free_rate_annual"]
    rf_d = rf / 252.0
    rets = ds.navs["ICICI_LC"].pct_change().dropna()
    exp_rann = float(rets.mean() * 252.0)
    exp_vol = float(rets.std(ddof=1) * np.sqrt(252.0))
    exp_sharpe = (exp_rann - rf) / exp_vol
    exp_dd = float(np.sqrt(np.mean(np.minimum(0.0, rets.values - rf_d) ** 2)) * np.sqrt(252.0))
    exp_sortino = (exp_rann - rf) / exp_dd

    row = res.performance_table[res.performance_table["ID"] == "ICICI_LC"].iloc[0]
    assert row["R_ann_Arith_Pct"] == pytest.approx(exp_rann * 100.0, rel=1e-6)
    assert row["Sharpe_Ratio"] == pytest.approx(exp_sharpe, rel=1e-6)
    assert row["Sortino_Ratio"] == pytest.approx(exp_sortino, rel=1e-6)

    # Look-through Total NAV stocks + Cash/Other residual MUST sum to 100.00%
    tot_nav_eq = float(res.look_through_stocks["Combined_Total_NAV_Weight_Pct"].sum())
    cash_res = res.diversification_summary["weighted_cash_other_nav_pct"]
    assert tot_nav_eq + cash_res == pytest.approx(100.0, abs=1e-4)
