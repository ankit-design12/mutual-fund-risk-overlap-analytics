"""Publication-grade Matplotlib & NetworkX charts for Project 3 (Mutual Fund Analytics)."""
from pathlib import Path
from typing import Dict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd

from .analytics import FUND_IDS, MutualFundAnalyticsResult

NAVY = "#1B365D"
TEAL = "#2E8B57"
AMBER = "#D97706"
CRIMSON = "#B91C1C"
SLATE = "#475569"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 9.3,
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
})


def generate_mf_charts(out_dir: Path, res: MutualFundAnalyticsResult) -> Dict[str, Path]:
    """Generate and save all 7 required Project 3 visualizations."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: Dict[str, Path] = {}
    pf = res.performance_table.copy()
    funds_only = pf[pf["ID"].isin(FUND_IDS)].copy()

    # 1. 3Y & 5Y CAGR Comparison
    fig, ax = plt.subplots(figsize=(9.0, 4.5))
    x = np.arange(len(pf))
    w = 0.36
    b1 = ax.bar(x - w / 2, pf["CAGR_3Y_Pct"], width=w, color="#60A5FA", label="3Y CAGR (%)")
    b2 = ax.bar(x + w / 2, pf["CAGR_5Y_Window_Pct"], width=w, color=NAVY, label="Aligned 5Y CAGR (%)")
    for b in b1:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.25, f"{b.get_height():.1f}%", ha="center", va="bottom", fontsize=7.5)
    for b in b2:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.25, f"{b.get_height():.1f}%", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color=NAVY)
    ax.set_xticks(x)
    ax.set_xticklabels([s.replace(" (Price Index Proxy)", "\n(Price Idx)") for s in pf["Scheme_or_Benchmark"]], rotation=14, ha="right", fontsize=8)
    ax.set_ylabel("Compounded Annualized Return (CAGR %)", fontweight="bold")
    ax.set_title("3-Year & 5-Year Aligned CAGR: Large-Cap Direct-Growth vs. Benchmarks", fontweight="bold", pad=10)
    ax.set_ylim(0, pf[["CAGR_3Y_Pct", "CAGR_5Y_Window_Pct"]].values.max() + 3.0)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper right")
    fig.tight_layout()
    p1 = out_dir / "returns_3y_5y_comparison.png"
    fig.savefig(p1, dpi=220); plt.close(fig); paths["returns_3y_5y_comparison"] = p1

    # 2. Risk vs. Return Scatter
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    for _, r in pf.iterrows():
        is_bench = r["ID"] not in FUND_IDS
        clr = CRIMSON if is_bench else TEAL
        mk = "^" if is_bench else "o"
        ax.scatter(r["Volatility_Ann_Pct"], r["R_ann_Arith_Pct"], color=clr, marker=mk, s=95, edgecolors="white", linewidth=0.9)
        ax.annotate(
            f"{r['Scheme_or_Benchmark'].replace(' (Price Index Proxy)', '*')}\n(SR={r['Sharpe_Ratio']:.2f})",
            (r["Volatility_Ann_Pct"], r["R_ann_Arith_Pct"]),
            textcoords="offset points", xytext=(6, 4), fontsize=7.8, fontweight="bold" if not is_bench else "normal",
        )
    ax.set_xlabel("Annualized Daily Volatility (%)", fontweight="bold")
    ax.set_ylabel("Annualized Arithmetic Mean Return R_ann (%)", fontweight="bold")
    ax.set_title("Risk vs. Return Profile (1,230 Common Aligned Days; Rf = 6.50%)", fontweight="bold", pad=10)
    ax.set_xlim(pf["Volatility_Ann_Pct"].min() - 0.5, pf["Volatility_Ann_Pct"].max() + 1.2)
    ax.set_ylim(pf["R_ann_Arith_Pct"].min() - 1.0, pf["R_ann_Arith_Pct"].max() + 1.8)
    ax.grid(True, linestyle="--", alpha=0.35)
    fig.tight_layout()
    p2 = out_dir / "risk_return_scatter.png"
    fig.savefig(p2, dpi=220); plt.close(fig); paths["risk_return_scatter"] = p2

    # 3. Expense Ratio Comparison
    fig, ax = plt.subplots(figsize=(7.6, 3.8))
    f_sorted = funds_only.sort_values("Expense_Ratio_Pct")
    bars = ax.barh(f_sorted["Scheme_or_Benchmark"], f_sorted["Expense_Ratio_Pct"], color=AMBER, height=0.52, alpha=0.88)
    for b in bars:
        ax.text(b.get_width() + 0.02, b.get_y() + b.get_height() / 2, f"{b.get_width():.2f}%", va="center", fontsize=8.5, fontweight="bold")
    ax.set_xlabel("Direct Plan Total Expense Ratio (%)", fontweight="bold")
    ax.set_title("Direct Plan Expense Ratio Comparison Across Selected Large-Cap Schemes", fontweight="bold", pad=10)
    ax.set_xlim(0, f_sorted["Expense_Ratio_Pct"].max() * 1.25)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    fig.tight_layout()
    p3 = out_dir / "expense_ratio_comparison.png"
    fig.savefig(p3, dpi=220); plt.close(fig); paths["expense_ratio_comparison"] = p3

    # 4. Max Drawdown Comparison
    fig, ax = plt.subplots(figsize=(8.2, 4.0))
    mdd_s = pf.sort_values("Max_Drawdown_Pct")
    clrs = [CRIMSON if i not in FUND_IDS else NAVY for i in mdd_s["ID"]]
    bars = ax.barh(mdd_s["Scheme_or_Benchmark"], mdd_s["Max_Drawdown_Pct"], color=clrs, height=0.55, alpha=0.88)
    for b in bars:
        ax.text(b.get_width() - 0.3, b.get_y() + b.get_height() / 2, f"{b.get_width():.1f}%", va="center", ha="right", color="white", fontsize=8, fontweight="bold")
    ax.set_xlabel("Maximum Peak-to-Trough Drawdown (%)", fontweight="bold")
    ax.set_title("Maximum Drawdown Over 5-Year Aligned Window (Dec 2021 - Dec 2026)", fontweight="bold", pad=10)
    ax.set_xlim(mdd_s["Max_Drawdown_Pct"].min() - 2.0, 0)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    fig.tight_layout()
    p4 = out_dir / "max_drawdown_comparison.png"
    fig.savefig(p4, dpi=220); plt.close(fig); paths["max_drawdown_comparison"] = p4

    # 5. 5x5 ISIN Holdings Overlap Matrix Heatmap
    fig, ax = plt.subplots(figsize=(7.2, 5.4))
    short_map = funds_only.set_index("ID")["Scheme_or_Benchmark"].to_dict()
    labels = [short_map[f].replace(" Large Cap", "\nLarge Cap") for f in FUND_IDS]
    mat = (res.overlap_matrix.loc[FUND_IDS, FUND_IDS].values) * 100.0
    im = ax.imshow(mat, cmap="YlOrRd", vmin=35, vmax=100)
    ax.set_xticks(np.arange(len(FUND_IDS))); ax.set_xticklabels(labels, fontsize=8, rotation=15, ha="right")
    ax.set_yticks(np.arange(len(FUND_IDS))); ax.set_yticklabels(labels, fontsize=8)
    for r in range(mat.shape[0]):
        for c in range(mat.shape[1]):
            clr = "white" if mat[r, c] > 72 else "black"
            ax.text(c, r, f"{mat[r, c]:.1f}%", ha="center", va="center", color=clr, fontsize=9, fontweight="bold")
    fig.colorbar(im, ax=ax, label="Equity ISIN Overlap (%)")
    ax.set_title("5x5 ISIN-Matched Equity Portfolio Overlap Matrix (Oct 31, 2026)", fontweight="bold", pad=10)
    fig.tight_layout()
    p5 = out_dir / "overlap_heatmap_5x5.png"
    fig.savefig(p5, dpi=220); plt.close(fig); paths["overlap_heatmap_5x5"] = p5

    # 6. Portfolio Overlap Network Graph (Hide edges < 20% strictly!)
    fig, ax = plt.subplots(figsize=(7.6, 5.4))
    G = nx.Graph()
    aum_map = funds_only.set_index("ID")["AUM_INR_Cr"].to_dict()
    for fid in FUND_IDS:
        G.add_node(fid, label=short_map[fid].replace(" Large Cap", ""), aum=aum_map[fid])
    for i, f1 in enumerate(FUND_IDS):
        for j in range(i + 1, len(FUND_IDS)):
            f2 = FUND_IDS[j]
            ov_pct = float(res.overlap_matrix.loc[f1, f2] * 100.0)
            if ov_pct >= 20.0:
                G.add_edge(f1, f2, weight=ov_pct)
    pos = nx.circular_layout(G)
    node_sizes = [max(1100, aum_map[f] / 38.0) for f in G.nodes()]
    nx.draw_networkx_nodes(G, pos, ax=ax, node_color=NAVY, node_size=node_sizes, alpha=0.92)
    edges = G.edges(data=True)
    widths = [max(1.2, (d["weight"] - 35.0) / 5.5) for _, _, d in edges]
    nx.draw_networkx_edges(G, pos, ax=ax, width=widths, edge_color=AMBER, alpha=0.78)
    edge_labels = {(u, v): f"{d['weight']:.1f}%" for u, v, d in edges}
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, ax=ax, font_size=7.5, font_color=NAVY, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    node_labels = {f: f"{short_map[f].replace(' Large Cap', '')}\n(₹{aum_map[f]/1000:.0f}k Cr)" for f in G.nodes()}
    nx.draw_networkx_labels(G, pos, labels=node_labels, ax=ax, font_size=8.0, font_color="white", font_weight="bold")
    ax.set_title("ISIN Overlap Network (Edges < 20% Hidden | Node Size ~ AUM | N_eff = 1.56 / 5.0)", fontweight="bold", pad=10)
    ax.axis("off")
    fig.tight_layout()
    p6 = out_dir / "overlap_network_graph.png"
    fig.savefig(p6, dpi=220); plt.close(fig); paths["overlap_network_graph"] = p6

    # 7. Look-Through Top 15 Stocks & Top 5 Sectors
    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(10.2, 4.8))
    top15 = res.look_through_stocks.head(15).iloc[::-1]
    ax_l.barh(top15["stock_name"].str.slice(0, 26), top15["Combined_Equity_Weight_Pct"], color=NAVY, alpha=0.90)
    for i, v in enumerate(top15["Combined_Equity_Weight_Pct"]):
        ax_l.text(v + 0.12, i, f"{v:.2f}%", va="center", fontsize=7.5)
    ax_l.set_xlabel("Equal-Weight Look-Through Equity Weight (%)", fontweight="bold")
    ax_l.set_title("Top 15 Underlying Holdings (Look-Through)", fontweight="bold")
    ax_l.set_xlim(0, top15["Combined_Equity_Weight_Pct"].max() * 1.24)
    ax_l.grid(axis="x", linestyle="--", alpha=0.35)

    top5s = res.look_through_sectors.head(5).iloc[::-1]
    ax_r.barh(top5s["sector"], top5s["Combined_Equity_Weight_Pct"], color=TEAL, alpha=0.90)
    for i, v in enumerate(top5s["Combined_Equity_Weight_Pct"]):
        ax_r.text(v + 0.4, i, f"{v:.1f}%", va="center", fontsize=8.0, fontweight="bold")
    ax_r.set_xlabel("Equal-Weight Look-Through Sector Exposure (%)", fontweight="bold")
    ax_r.set_title(f"Top 5 Sectors (Sum = {res.diversification_summary['top5_sectors_equity_pct']:.1f}% of Equity)", fontweight="bold")
    ax_r.set_xlim(0, top5s["Combined_Equity_Weight_Pct"].max() * 1.24)
    ax_r.grid(axis="x", linestyle="--", alpha=0.35)
    fig.tight_layout()
    p7 = out_dir / "look_through_top_stocks_sectors.png"
    fig.savefig(p7, dpi=220); plt.close(fig); paths["look_through_top_stocks_sectors"] = p7

    return paths
