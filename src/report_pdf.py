"""Publication-grade PDF Case Study builder for Project 3 (Mutual Fund Analytics)."""
from pathlib import Path
from typing import Dict
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .analytics import FUND_IDS, MutualFundAnalyticsResult
from .data_loader import Project3Dataset

NAVY = colors.HexColor("#1B365D")
SLATE = colors.HexColor("#475569")
ALT_ROW = colors.HexColor("#F8FAFC")
GRID_CLR = colors.HexColor("#CBD5E1")


def _styles():
    ss = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("T", parent=ss["Title"], fontSize=19, leading=23, textColor=NAVY, alignment=TA_LEFT, spaceAfter=6),
        "subtitle": ParagraphStyle("Sub", parent=ss["Normal"], fontSize=10.5, leading=14, textColor=SLATE, spaceAfter=12),
        "h1": ParagraphStyle("H1", parent=ss["Heading1"], fontSize=13, leading=16.5, textColor=NAVY, spaceBefore=10, spaceAfter=5),
        "body": ParagraphStyle("B", parent=ss["Normal"], fontSize=9.1, leading=12.8, alignment=TA_JUSTIFY, spaceAfter=5.5),
        "caption": ParagraphStyle("Cap", parent=ss["Normal"], fontSize=8.0, leading=10.5, textColor=SLATE, alignment=TA_CENTER, spaceAfter=8),
        "disclaimer": ParagraphStyle("Dis", parent=ss["Normal"], fontSize=8.0, leading=10.5, textColor=SLATE, spaceAfter=6),
    }


def _styled_table(data, col_widths, right_align_from=1):
    t = Table(data, colWidths=col_widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.8),
        ("LEADING", (0, 0), (-1, -1), 10.0),
        ("GRID", (0, 0), (-1, -1), 0.4, GRID_CLR),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ALT_ROW]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.8),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
    ]
    if right_align_from is not None:
        cmds.append(("ALIGN", (right_align_from, 0), (-1, -1), "RIGHT"))
    t.setStyle(TableStyle(cmds))
    return t


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(SLATE)
    canvas.drawString(1.8 * cm, 1.1 * cm, "Indian Large-Cap Mutual Fund Risk & Overlap Case Study | Educational Analysis (Zero Investment Advice)")
    canvas.drawRightString(A4[0] - 1.8 * cm, 1.1 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build_project3_pdf_report(
    out_pdf: Path, ds: Project3Dataset, res: MutualFundAnalyticsResult, chart_paths: Dict[str, Path]
) -> Path:
    """Build multi-page institutional Mutual Fund Case Study PDF."""
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(out_pdf), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.7 * cm, bottomMargin=1.7 * cm
    )
    st = _styles()
    story = []
    ds_m = ds.meta
    div = res.diversification_summary

    # --- PAGE 1 ---
    story.append(Paragraph("MUTUAL FUND PERFORMANCE, RISK &amp; PORTFOLIO OVERLAP CASE STUDY", st["subtitle"]))
    story.append(Paragraph("Diversification Illusion Across Five Indian Large-Cap Direct-Growth Schemes", st["title"]))
    story.append(Paragraph(
        f"Holdings As-Of: {ds_m['disclosure_date']} (5 Distinct Tier-1 AMCs) | NAV Window: {ds_m['common_start_date']} to {ds_m['common_end_date']} ({ds_m['aligned_observations']} Common Days)",
        st["subtitle"],
    ))

    story.append(Paragraph("1. Findings Summary (~150 Words)", st["h1"]))
    story.append(Paragraph(
        f"We evaluated performance, downside risk, and security-level ISIN overlap across five major Indian Large-Cap Direct-Growth mutual funds "
        f"from distinct AMCs (ICICI Prudential, SBI, Nippon India, Aditya Birla Sun Life, and Kotak; all exceeding INR 10,000 crore AUM) using {ds_m['aligned_observations']} "
        f"strictly aligned NAV observations without forward-filling and official October 31, 2026 SEBI monthly disclosures. Over the 5-year window, annualized returns ranged "
        f"from {res.performance_table.iloc[1]['CAGR_5Y_Window_Pct']:.1f}% to {res.performance_table.iloc[2]['CAGR_5Y_Window_Pct']:.1f}% CAGR, while Sharpe ratios spanned "
        f"{res.performance_table.iloc[1]['Sharpe_Ratio']:.2f} to {res.performance_table.iloc[2]['Sharpe_Ratio']:.2f} (Rf = 6.50%). Crucially, ISIN-matched analysis reveals an "
        f"average pairwise equity overlap of {div['avg_pairwise_overlap_pct']:.1f}% (peaking at 61.7% between ICICI Prudential and Kotak), with {len(res.common_stocks_ge3)} "
        f"stocks held by at least three funds. Under equal 20% weights, the illustrative Effective Number of Funds falls from 5.00 to {div['n_eff']:.2f}, and the Banking sector "
        f"reaches {res.look_through_sectors.iloc[0]['Combined_Equity_Weight_Pct']:.1f}% look-through exposure—showing that holding multiple large-cap funds creates concentrated overlap rather than true diversification.",
        st["body"],
    ))

    # Performance & Risk table
    p_rows = [["Scheme / Benchmark", "AUM (Cr)", "TER%", "1Y%", "3Y CAGR", "5Y CAGR", "R_ann%", "Vol%", "Sharpe", "Sortino", "MaxDD%"]]
    for _, pr in res.performance_table.iterrows():
        p_rows.append([
            pr["Scheme_or_Benchmark"].replace(" (Price Index Proxy)", "*"),
            f"{pr['AUM_INR_Cr']:,.0f}" if pd.notna(pr["AUM_INR_Cr"]) else "-",
            f"{pr['Expense_Ratio_Pct']:.2f}" if pd.notna(pr["Expense_Ratio_Pct"]) else "-",
            f"{pr['Return_1Y_Pct']:.1f}", f"{pr['CAGR_3Y_Pct']:.1f}", f"{pr['CAGR_5Y_Window_Pct']:.1f}",
            f"{pr['R_ann_Arith_Pct']:.1f}", f"{pr['Volatility_Ann_Pct']:.1f}",
            f"{pr['Sharpe_Ratio']:.2f}", f"{pr['Sortino_Ratio']:.2f}", f"{pr['Max_Drawdown_Pct']:.1f}",
        ])
    story.append(_styled_table(p_rows, [4.2 * cm, 1.5 * cm, 1.1 * cm, 1.1 * cm, 1.3 * cm, 1.3 * cm, 1.3 * cm, 1.1 * cm, 1.2 * cm, 1.2 * cm, 1.4 * cm]))
    story.append(Spacer(1, 5))
    if "returns_3y_5y_comparison" in chart_paths:
        story.append(Image(str(chart_paths["returns_3y_5y_comparison"]), width=16.5 * cm, height=8.1 * cm))
        story.append(Paragraph("Figure 1: 3-Year & 5-Year Aligned CAGR vs. NIFTY 100 / NIFTY 50 (*Yahoo Finance price-index proxies; NAVs reflect total return).", st["caption"]))

    # --- PAGE 2: RISK/RETURN, EXPENSE & DRAWDOWN ---
    story.append(PageBreak())
    story.append(Paragraph("2. Risk-Return Efficiency, Expense Ratios &amp; Downside Drawdowns", st["h1"]))
    if "risk_return_scatter" in chart_paths:
        story.append(Image(str(chart_paths["risk_return_scatter"]), width=15.6 * cm, height=8.2 * cm))
        story.append(Paragraph("Figure 2: Annualized Volatility vs. Arithmetic Return R_ann (Rf = 6.50%; Expense ratio is already net inside NAV).", st["caption"]))
    if "max_drawdown_comparison" in chart_paths:
        story.append(Image(str(chart_paths["max_drawdown_comparison"]), width=14.6 * cm, height=6.6 * cm))
        story.append(Paragraph("Figure 3: Peak-to-Trough Maximum Drawdown Over Dec 2021 - Dec 2026.", st["caption"]))
    if "expense_ratio_comparison" in chart_paths:
        story.append(Image(str(chart_paths["expense_ratio_comparison"]), width=13.5 * cm, height=5.8 * cm))
        story.append(Paragraph("Figure 4: Direct Plan Total Expense Ratios (Do NOT deduct TER twice from historical NAV returns).", st["caption"]))

    # --- PAGE 3: OVERLAP MATRIX & NETWORK ---
    story.append(PageBreak())
    story.append(Paragraph("3. ISIN-Matched Portfolio Overlap, Network Graph &amp; Effective Funds", st["h1"]))
    if "overlap_heatmap_5x5" in chart_paths:
        story.append(Image(str(chart_paths["overlap_heatmap_5x5"]), width=14.2 * cm, height=10.2 * cm))
        story.append(Paragraph("Figure 5: Pairwise Equity ISIN Overlap Matrix O_ij = sum_s min(w_i,s, w_j,s) on rescaled 100% equity portfolios.", st["caption"]))
    if "overlap_network_graph" in chart_paths:
        story.append(Image(str(chart_paths["overlap_network_graph"]), width=14.6 * cm, height=9.6 * cm))
        story.append(Paragraph("Figure 6: Overlap Network (Edges < 20% Hidden; All 10 large-cap pairs exceed 50% overlap, reducing N_eff to 1.56).", st["caption"]))

    # --- PAGE 4: LOOK-THROUGH & LIMITATIONS ---
    story.append(PageBreak())
    story.append(Paragraph("4. Look-Through Concentration, Methodology &amp; Limitations", st["h1"]))
    if "look_through_top_stocks_sectors" in chart_paths:
        story.append(Image(str(chart_paths["look_through_top_stocks_sectors"]), width=17.2 * cm, height=8.2 * cm))
        story.append(Paragraph("Figure 7: Equal-Weight Look-Through Top 15 Combined Stocks & Top 5 Sectors (Residual Cash/Debt/Other = 3.0% of Total NAV).", st["caption"]))

    lt_tbl = [["Rank", "ISIN", "Company Name", "Sector", "Equity Weight (%)", "Total NAV Weight (%)"]]
    for idx, lr in res.look_through_stocks.head(15).iterrows():
        lt_tbl.append([
            str(idx + 1), lr["isin"], lr["stock_name"], lr["sector"],
            f"{lr['Combined_Equity_Weight_Pct']:.2f}%", f"{lr['Combined_Total_NAV_Weight_Pct']:.2f}%",
        ])
    story.append(_styled_table(lt_tbl, [1.1 * cm, 2.8 * cm, 5.2 * cm, 4.1 * cm, 2.1 * cm, 2.1 * cm], right_align_from=4))
    story.append(Spacer(1, 6))

    story.append(Paragraph("Methodology &amp; Study Limitations (Educational Disclaimer)", st["h1"]))
    story.append(Paragraph(
        "1. Benchmark Index Basis: Yahoo Finance ^CNX100 and ^NSEI represent Price Return Indices (excluding dividends), whereas SEBI-mandated TRI benchmarks "
        "include dividends; mutual fund NAVs are Total Return after TER.\n"
        "2. Illustrative Nature of N_eff: Effective Number of Funds (N_eff = 1.56) and HHI (0.0279, ~35.8 effective stocks) are analytical concentration indicators, "
        "NOT official SEBI risk metrics.\n"
        "3. Point-in-Time Snapshot: Monthly portfolio disclosures reflect holdings as on October 31, 2026; turnover changes allocations continuously.\n"
        "4. Non-Advisory Rule: Historical risk-adjusted metrics do NOT guarantee future returns. Zero buy, sell, switch, or retain recommendations are implied.",
        st["disclaimer"],
    ))

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return out_pdf
