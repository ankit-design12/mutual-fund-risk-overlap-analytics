"""Interactive Streamlit Application for Project 3: Mutual Fund Risk, Return & Overlap Analytics."""
import networkx as nx
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.analytics import FUND_IDS, compute_look_through_and_neff, run_mf_analytics
from src.data_loader import load_project3_data

st.set_page_config(page_title="Mutual Fund Risk & Overlap Analytics", page_icon="🥧", layout="wide")

st.title("🥧 Indian Large-Cap Mutual Fund Risk, Return & Portfolio Overlap Analytics")
st.caption(
    "5 Distinct Tier-1 AMCs (>= ₹5,000 Cr AUM) | Official Oct 31, 2026 ISIN Disclosures | "
    "**Educational Analysis Only — Zero Buy / Sell / Switch / Retain Recommendations**"
)

ds = load_project3_data()
scheme_names = ds.schemes_df.set_index("fund_id")["short_name"].to_dict()

# Sidebar interactive portfolio allocation + overlap network edge threshold
st.sidebar.header("Custom Portfolio Weights (%)")
raw_w = {}
for fid in FUND_IDS:
    raw_w[fid] = st.sidebar.slider(scheme_names[fid], min_value=0, max_value=100, value=20, step=5)

total_w = sum(raw_w.values())
if total_w == 0:
    st.sidebar.error("Weights sum to 0% — defaulting to equal 20% weights.")
    norm_w = {f: 0.20 for f in FUND_IDS}
else:
    norm_w = {f: v / total_w for f, v in raw_w.items()}
    st.sidebar.success(f"Active Normalized Sum = 100.0% (Raw total = {total_w}%)")

min_edge_pct = st.sidebar.slider("Network Graph Min Overlap Edge (%)", min_value=0, max_value=70, value=20, step=5)
lt_view_mode = st.sidebar.radio("Look-Through Weight Basis", ["Equity-Rescaled (Sums to 100%)", "Total NAV (Shows Cash/Other Residual)"])

res = run_mf_analytics(ds, weights=norm_w)
div = res.diversification_summary

st.info(
    f"**Data Freshness:** Monthly ISIN Portfolios as on **{ds.meta['disclosure_date']}** | "
    f"Aligned Daily NAV Window: **{ds.meta['common_start_date']} to {ds.meta['common_end_date']}** "
    f"(**{ds.meta['aligned_observations']}** common observations; Rf = **{ds.meta['risk_free_rate_annual']*100:.2f}%**; "
    f"AMC Diversification: **5/5 Distinct AMCs**, fallback `{ds.meta['fallback_used']}`)"
)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Effective Funds (N_eff)", f"{div['n_eff']:.2f} / 5.0", delta=f"{div['n_eff'] - 5.0:.2f} vs nominal")
k2.metric("Avg Pairwise Overlap", f"{div['avg_pairwise_overlap_pct']:.1f}%")
k3.metric("Common Stocks (>=3 Funds)", f"{len(res.common_stocks_ge3)}")
k4.metric("Top 10 Combined Equity %", f"{div['top10_stocks_equity_pct']:.1f}%")
k5.metric("Weighted Cash / Debt Residual", f"{div['weighted_cash_other_nav_pct']:.2f}% of NAV")

tab1, tab2, tab3, tab4 = st.tabs([
    "📉 Risk & Return Comparison", "🕸️ ISIN Overlap Matrix & Network", "🔍 Look-Through Portfolio", "📑 Holdings, Sources & Limitations"
])

with tab1:
    st.subheader("Aligned Performance & Risk Metrics (No Double Expense Deduction)")
    st.dataframe(res.performance_table[[
        "Scheme_or_Benchmark", "AMC", "AUM_INR_Cr", "Expense_Ratio_Pct", "Return_1Y_Pct",
        "CAGR_3Y_Pct", "CAGR_5Y_Window_Pct", "R_ann_Arith_Pct", "Volatility_Ann_Pct",
        "Sharpe_Ratio", "Sortino_Ratio", "Max_Drawdown_Pct"
    ]].round(2), width="stretch")

    c1, c2 = st.columns(2)
    with c1:
        pf = res.performance_table
        fig_rr = px.scatter(
            pf, x="Volatility_Ann_Pct", y="R_ann_Arith_Pct", text="Scheme_or_Benchmark",
            color=pf["ID"].isin(FUND_IDS), size_max=14,
            title="Annualized Volatility vs. Arithmetic Return R_ann",
            labels={"Volatility_Ann_Pct": "Annualized Volatility (%)", "R_ann_Arith_Pct": "R_ann (%)", "color": "Mutual Fund"},
        )
        fig_rr.update_traces(textposition="top center", marker=dict(size=12))
        st.plotly_chart(fig_rr, width="stretch")
    with c2:
        cum_df = res.cumulative_growth_index100.rename_axis("Date").reset_index().melt(id_vars="Date", var_name="Series", value_name="Index_100")
        fig_cum = px.line(cum_df, x="Date", y="Index_100", color="Series", title="Aligned Cumulative Growth of 100 (Dec 2021 - Dec 2026)")
        st.plotly_chart(fig_cum, width="stretch")

with tab2:
    c_left, c_right = st.columns(2)
    with c_left:
        ov_pct = (res.overlap_matrix.loc[FUND_IDS, FUND_IDS] * 100.0).round(1)
        ov_pct.index = [scheme_names[f] for f in ov_pct.index]
        ov_pct.columns = [scheme_names[f] for f in ov_pct.columns]
        fig_hm = px.imshow(ov_pct, text_auto=True, color_continuous_scale="YlOrRd", zmin=30, zmax=100, title="5x5 Equity ISIN Overlap Matrix (%)")
        st.plotly_chart(fig_hm, width="stretch")
    with c_right:
        G = nx.Graph()
        for fid in FUND_IDS:
            G.add_node(fid)
        for i, f1 in enumerate(FUND_IDS):
            for j in range(i + 1, len(FUND_IDS)):
                f2 = FUND_IDS[j]
                w_pct = float(res.overlap_matrix.loc[f1, f2] * 100.0)
                if w_pct >= min_edge_pct:
                    G.add_edge(f1, f2, weight=w_pct)
        pos = nx.circular_layout(G)
        edge_x, edge_y, annots = [], [], []
        for u, v, d in G.edges(data=True):
            x0, y0 = pos[u]; x1, y1 = pos[v]
            edge_x += [x0, x1, None]; edge_y += [y0, y1, None]
            annots.append(dict(x=(x0 + x1) / 2, y=(y0 + y1) / 2, text=f"{d['weight']:.1f}%", showarrow=False, font=dict(size=10, color="#1B365D")))
        fig_net = go.Figure()
        fig_net.add_trace(go.Scatter(x=edge_x, y=edge_y, mode="lines", line=dict(width=2.2, color="#D97706"), hoverinfo="none"))
        fig_net.add_trace(go.Scatter(
            x=[pos[f][0] for f in FUND_IDS], y=[pos[f][1] for f in FUND_IDS],
            mode="markers+text", text=[scheme_names[f].replace(" Large Cap", "") for f in FUND_IDS],
            textposition="bottom center", marker=dict(size=26, color="#1B365D"),
        ))
        fig_net.update_layout(
            title=f"Overlap Network Graph (Edges < {min_edge_pct}% Hidden; Active Edges = {G.number_of_edges()})",
            annotations=annots, showlegend=False, xaxis=dict(visible=False), yaxis=dict(visible=False),
        )
        st.plotly_chart(fig_net, width="stretch")

    st.subheader(f"Consensus Common Stocks Held in >= 3 Schemes ({len(res.common_stocks_ge3)} ISINs)")
    st.dataframe(res.common_stocks_ge3.round(2), width="stretch")

with tab3:
    w_col = "Combined_Equity_Weight_Pct" if "Equity" in lt_view_mode else "Combined_Total_NAV_Weight_Pct"
    st.write(
        f"**Effective Stocks (1/HHI):** `{div['effective_stock_count']:.1f}` (Stock HHI = `{div['stock_hhi']:.4f}`) | "
        f"**Top 5 Sectors Sum:** `{div['top5_sectors_equity_pct']:.1f}%` | "
        f"**Weighted Cash/Other Residual:** `{div['weighted_cash_other_nav_pct']:.2f}%` of NAV"
    )
    cl, cr = st.columns(2)
    with cl:
        top15 = res.look_through_stocks.head(15).iloc[::-1]
        fig_s = px.bar(top15, x=w_col, y="stock_name", orientation="h", color="sector", title="Top 15 Combined Look-Through Stocks")
        st.plotly_chart(fig_s, width="stretch")
    with cr:
        top5s = res.look_through_sectors.head(8).iloc[::-1]
        fig_sec = px.bar(top5s, x=w_col, y="sector", orientation="h", title="Combined Sector Concentration (%)")
        st.plotly_chart(fig_sec, width="stretch")

with tab4:
    st.subheader("Full Oct 31, 2026 Scheme Metadata & Primary Disclosure Sources")
    st.dataframe(ds.schemes_df[[
        "fund_id", "amc", "scheme_name", "scheme_code", "scheme_isin", "aum_inr_cr",
        "expense_ratio_pct", "equity_stock_count", "equity_pct_of_nav", "cash_debt_other_pct", "source_url"
    ]], width="stretch")
    st.markdown(
        "- **Formula Basis**: `R_ann = mean(r_d) * 252` for Sharpe & Sortino (`Rf = 6.50%`, `rf_daily = Rf/252`); `CAGR` computed separately over calendar days.\n"
        "- **Benchmark Disclosure**: `^CNX100` & `^NSEI` from Yahoo Finance are Price Return Indices (dividends excluded), whereas Scheme NAVs are Total Return after TER.\n"
        "- **Illustrative Indicator**: `N_eff` is an analytical concentration indicator and NOT an official SEBI metric.\n"
        "- **Non-Advisory Guarantee**: Past performance does not predict future returns; zero buy/sell/switch/retain advice."
    )
