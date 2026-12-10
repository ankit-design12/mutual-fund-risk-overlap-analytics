"""Data integrity, alignment (>=1200 obs, no forward-fill), and ISIN checks for Project 3."""
from src.data_loader import load_project3_data


def test_five_distinct_amcs_and_aum_floor():
    ds = load_project3_data()
    assert len(ds.schemes_df) == 5
    assert ds.schemes_df["amc"].nunique() == 5
    assert (ds.schemes_df["aum_inr_cr"] >= 5000.0).all()
    assert len(ds.navs) >= 1200
    assert ds.navs.isna().sum().sum() == 0


def test_holdings_isin_validity_and_equity_sums():
    ds = load_project3_data()
    assert ds.holdings["isin"].str.match(r"^INE[0-9A-Z]{9}$").all()
    assert ds.holdings.duplicated(subset=["fund_id", "isin"]).sum() == 0
    for fid, grp in ds.holdings.groupby("fund_id"):
        assert 90.0 <= float(grp["pct_of_nav"].sum()) <= 100.5
        assert abs(float(grp["equity_rescaled_pct"].sum()) - 100.0) < 1e-6
