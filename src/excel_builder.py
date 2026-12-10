"""CFI-style Excel workbook builder for Project 3 (Mutual Fund Risk & Overlap Analytics)."""
from pathlib import Path
from typing import Dict
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .analytics import FUND_IDS, MutualFundAnalyticsResult
from .data_loader import Project3Dataset

FONT_NAME = "Calibri"
BLUE_INPUT = Font(name=FONT_NAME, size=10, color="0000FF")
BLACK_FORMULA = Font(name=FONT_NAME, size=10, color="000000")
GREEN_LINK = Font(name=FONT_NAME, size=10, color="008000")
BOLD_BLACK = Font(name=FONT_NAME, size=10, bold=True, color="000000")
HEADER_FONT = Font(name=FONT_NAME, size=10.5, bold=True, color="FFFFFF")
TITLE_FONT = Font(name=FONT_NAME, size=14, bold=True, color="1B365D")
SECTION_FONT = Font(name=FONT_NAME, size=10.5, bold=True, color="1B365D")
ITALIC_NOTE = Font(name=FONT_NAME, size=9, italic=True, color="475569")

FILL_NAVY = PatternFill("solid", fgColor="1B365D")
FILL_SUB = PatternFill("solid", fgColor="D9E2EC")
FILL_ALT = PatternFill("solid", fgColor="F8FAFC")
THIN_GRAY = Side(style="thin", color="CBD5E1")
THIN_NAVY = Side(style="thin", color="1B365D")
DOUBLE_NAVY = Side(style="double", color="1B365D")
BORDER_BOX = Border(left=THIN_GRAY, right=THIN_GRAY, top=THIN_GRAY, bottom=THIN_GRAY)
BORDER_TOTAL = Border(top=THIN_NAVY, bottom=DOUBLE_NAVY)


def _setup_sheet(ws):
    ws.views.sheetView[0].showGridLines = True
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0


def build_project3_workbook(
    out_path: Path, ds: Project3Dataset, res: MutualFundAnalyticsResult
) -> Dict[str, tuple]:
    """Generate Excel workbook with Dashboard, Holdings, Overlap_Matrix, Common_Stocks, Look_Through, Sources."""
    wb = openpyxl.Workbook()
    ws_dash = wb.active; ws_dash.title = "Dashboard"
    ws_hold = wb.create_sheet("Holdings")
    ws_ov = wb.create_sheet("Overlap_Matrix")
    ws_com = wb.create_sheet("Common_Stocks")
    ws_lt = wb.create_sheet("Look_Through")
    ws_src = wb.create_sheet("Sources")

    # =========================================================================
    # 1. HOLDINGS TAB (Normalized AMC Oct 31, 2026 ISIN Disclosures)
    # =========================================================================
    ws_hold["B2"] = "MONTHLY PORTFOLIO HOLDINGS — ALL 5 LARGE-CAP SCHEMES (AS OF 2026-10-31)"
    ws_hold["B2"].font = TITLE_FONT
    h_hdrs = ["Fund ID", "AMC", "ISIN", "Stock Name", "Canonical Sector", "Market Value (Lakh)", "% to Net Assets (NAV)", "Rescaled Equity Weight (%)"]
    for ci, h in enumerate(h_hdrs, start=2):
        c = ws_hold.cell(row=4, column=ci, value=h)
        c.fill = FILL_NAVY; c.font = HEADER_FONT; c.alignment = Alignment(horizontal="center", wrap_text=True)

    hdf = ds.holdings.copy().sort_values(["fund_id", "pct_of_nav"], ascending=[True, False]).reset_index(drop=True)
    h_start = 5
    h_end = h_start + len(hdf) - 1
    for idx, r in hdf.iterrows():
        rr = h_start + idx
        vals = [
            (r["fund_id"], BLUE_INPUT, "@"),
            (r["amc"], BLUE_INPUT, "@"),
            (r["isin"], BLUE_INPUT, "@"),
            (r["stock_name"], BLUE_INPUT, "@"),
            (r["sector"], BLUE_INPUT, "@"),
            (float(r["market_value_lakh"] or 0.0), BLUE_INPUT, "#,##0.00"),
            (float(r["pct_of_nav"]), BLUE_INPUT, "0.000"),
            # Rescaled dynamic formula: pct_of_nav / SUMIF(fund_id, pct_of_nav) * 100
            (f"=H{rr}/SUMIF($B${h_start}:$B${h_end},B{rr},$H${h_start}:$H${h_end})*100", BLACK_FORMULA, "0.000"),
        ]
        for ci, (v, fnt, nf) in enumerate(vals, start=2):
            c = ws_hold.cell(row=rr, column=ci, value=v)
            c.font = fnt; c.number_format = nf; c.border = BORDER_BOX

    # =========================================================================
    # 2. COMMON_STOCKS TAB (ALL unique ISINs aligned by SUMIFS -> feeds Overlap_Matrix & Look_Through!)
    # =========================================================================
    ws_com["B2"] = "ISIN-MATCHED SECURITY MATRIX ACROSS ALL 5 SCHEMES (RESCALED EQUITY %)"
    ws_com["B2"].font = TITLE_FONT
    c_hdrs = ["ISIN", "Stock Name", "Sector", "Held In # Funds", "ICICI_LC (%)", "SBI_LC (%)", "NIPPON_LC (%)", "ABSL_LC (%)", "KOTAK_LC (%)", "Avg Weight (Held %)", "Min Weight All 5 (%)"]
    for ci, h in enumerate(c_hdrs, start=2):
        c = ws_com.cell(row=4, column=ci, value=h)
        c.fill = FILL_NAVY; c.font = HEADER_FONT; c.alignment = Alignment(horizontal="center", wrap_text=True)

    cdf = res.common_stocks_full.copy().reset_index(drop=True)
    c_start = 5
    c_end = c_start + len(cdf) - 1
    # Columns in Common_Stocks: B=ISIN, C=Stock, D=Sector, E=Count, F=ICICI, G=SBI, H=NIPPON, I=ABSL, J=KOTAK, K=Avg, L=Min
    for idx, r in cdf.iterrows():
        rr = c_start + idx
        ws_com.cell(row=rr, column=2, value=r["isin"]).font = BLUE_INPUT
        ws_com.cell(row=rr, column=3, value=r["stock_name"]).font = BLUE_INPUT
        ws_com.cell(row=rr, column=4, value=r["sector"]).font = BLUE_INPUT
        ws_com.cell(row=rr, column=5, value=f"=COUNTIF(F{rr}:J{rr},\">0\")").font = BLACK_FORMULA
        for fi_off, fid in enumerate(FUND_IDS, start=6):
            # Pull Rescaled Equity Weight directly from Holdings by exact ISIN & Fund ID!
            fm = f"=SUMIFS(Holdings!$I${h_start}:$I${h_end},Holdings!$D${h_start}:$D${h_end},$B{rr},Holdings!$B${h_start}:$B${h_end},\"{fid}\")"
            cc = ws_com.cell(row=rr, column=fi_off, value=fm)
            cc.font = GREEN_LINK; cc.number_format = "0.00"
        c_avg = ws_com.cell(row=rr, column=11, value=f"=IF(E{rr}>0,SUM(F{rr}:J{rr})/E{rr},0)")
        c_avg.font = BLACK_FORMULA; c_avg.number_format = "0.00"
        c_min = ws_com.cell(row=rr, column=12, value=f"=MIN(F{rr}:J{rr})")
        c_min.font = BLACK_FORMULA; c_min.number_format = "0.00"
        for col in range(2, 13):
            ws_com.cell(row=rr, column=col).border = BORDER_BOX
            if idx % 2 == 1:
                ws_com.cell(row=rr, column=col).fill = FILL_ALT

    # Totals check row on Common_Stocks (all 5 funds MUST sum to 100.00%)
    r_csum = c_end + 1
    ws_com.cell(row=r_csum, column=2, value="TOTAL EQUITY CHECK (=100%)").font = BOLD_BLACK
    for col in range(6, 11):
        cl = get_column_letter(col)
        c = ws_com.cell(row=r_csum, column=col, value=f"=SUM({cl}{c_start}:{cl}{c_end})")
        c.font = BOLD_BLACK; c.number_format = "0.00"; c.border = BORDER_TOTAL
    ws_com.cell(row=r_csum, column=5, value=f"=COUNTIF(E{c_start}:E{c_end},\">=3\")").font = BOLD_BLACK

    # =========================================================================
    # 3. OVERLAP_MATRIX TAB (5x5 Pairwise Sum of Min Weights + N_eff Formula!)
    # =========================================================================
    ws_ov["B2"] = "5x5 PAIRWISE EQUITY OVERLAP MATRIX & EFFECTIVE NUMBER OF FUNDS (N_eff)"
    ws_ov["B2"].font = TITLE_FONT
    ws_ov["B3"] = "Formula: Overlap(A,B) = SUM_s MIN(w_A,s, w_B,s) on ISIN-matched equity weights. N_eff = 1 / SUM_{i,j} (a_i * a_j * O_ij)."
    ws_ov["B3"].font = ITALIC_NOTE

    col_map_cs = {fid: get_column_letter(6 + idx) for idx, fid in enumerate(FUND_IDS)}
    ws_ov.cell(row=5, column=2, value="Fund ID").fill = FILL_NAVY
    ws_ov.cell(row=5, column=2).font = HEADER_FONT
    for ci, fid in enumerate(FUND_IDS, start=3):
        c = ws_ov.cell(row=5, column=ci, value=fid)
        c.fill = FILL_NAVY; c.font = HEADER_FONT; c.alignment = Alignment(horizontal="center")

    for ri_idx, fi in enumerate(FUND_IDS):
        rr = 6 + ri_idx
        ws_ov.cell(row=rr, column=2, value=fi).font = BOLD_BLACK
        ci_col = col_map_cs[fi]
        for cj_idx, fj in enumerate(FUND_IDS):
            cc = 3 + cj_idx
            cj_col = col_map_cs[fj]
            rA = f"Common_Stocks!${ci_col}${c_start}:${ci_col}${c_end}"
            rB = f"Common_Stocks!${cj_col}${c_start}:${cj_col}${c_end}"
            # Non-CSE Excel identity: MIN(a, b) = (a<b)*a + (a>=b)*b inside SUMPRODUCT!
            fm = f"=SUMPRODUCT(({rA}<{rB})*{rA}+({rA}>={rB})*{rB})/100"
            cell = ws_ov.cell(row=rr, column=cc, value=fm)
            cell.font = GREEN_LINK; cell.number_format = "0.0%"; cell.border = BORDER_BOX

    # Editable Portfolio Allocation Vector + Live N_eff Calculation (Rows 13..20)
    ws_ov["B13"] = "ILLUSTRATIVE PORTFOLIO ALLOCATION WEIGHTS (EDITABLE BLUE INPUTS)"
    ws_ov["B13"].font = SECTION_FONT
    for ci, h in enumerate(["Fund ID", "Allocation Weight (a_i)", "Weighted Row Overlap Sum (O * a)_i", "Note"], start=2):
        c = ws_ov.cell(row=14, column=ci, value=h)
        c.fill = FILL_SUB; c.font = BOLD_BLACK; c.border = BORDER_BOX
    for idx_f, fid in enumerate(FUND_IDS):
        rr = 15 + idx_f
        ov_row = 6 + idx_f
        ws_ov.cell(row=rr, column=2, value=fid).font = BOLD_BLACK
        cw = ws_ov.cell(row=rr, column=3, value=0.20); cw.font = BLUE_INPUT; cw.number_format = "0.0%"; cw.border = BORDER_BOX
        # Sum of (O_{i,j} * a_j) across all 5 funds using TRANSPOSE or direct explicit sum so 100% classic Excel!
        terms = "+".join([f"C{ov_row+0}"])  # build clean 5-term dot product:
        dot_terms = "+".join([f"{get_column_letter(3+j)}{ov_row}*C${15+j}" for j in range(5)])
        cd = ws_ov.cell(row=rr, column=4, value=f"={dot_terms}"); cd.font = BLACK_FORMULA; cd.number_format = "0.000"; cd.border = BORDER_BOX
    ws_ov.cell(row=20, column=2, value="Allocation Sum (=100%)").font = BOLD_BLACK
    c_wsum = ws_ov.cell(row=20, column=3, value="=SUM(C15:C19)"); c_wsum.font = BOLD_BLACK; c_wsum.number_format = "0.0%"
    ws_ov.cell(row=21, column=2, value="Effective Number of Funds (N_eff)").font = BOLD_BLACK
    c_neff = ws_ov.cell(row=21, column=3, value="=1/SUMPRODUCT(C15:C19,D15:D19)")
    c_neff.font = BOLD_BLACK; c_neff.number_format = "0.00"; c_neff.border = BORDER_TOTAL
    ws_ov.cell(row=21, column=4, value="Illustrative diversification indicator (NOT an official SEBI metric)").font = ITALIC_NOTE

    # =========================================================================
    # 4. LOOK_THROUGH TAB (Top 15 Combined Stocks & Top 5 Sectors dynamically linked!)
    # =========================================================================
    ws_lt["B2"] = "LOOK-THROUGH COMBINED PORTFOLIO (EQUITY-SCALED WEIGHTS & TOTAL-NAV VIEW)"
    ws_lt["B2"].font = TITLE_FONT
    lt_hdrs = ["Rank", "ISIN", "Stock Name", "Sector", "Combined Equity Weight (%)", "Combined Total-NAV Weight (%)", "Cumulative Equity Weight (%)"]
    for ci, h in enumerate(lt_hdrs, start=2):
        c = ws_lt.cell(row=4, column=ci, value=h)
        c.fill = FILL_NAVY; c.font = HEADER_FONT

    top_lt = res.look_through_stocks.head(25).reset_index(drop=True)
    for idx, r in top_lt.iterrows():
        rr = 5 + idx
        isin = r["isin"]
        # Match row index in Common_Stocks dynamically via SUMIFS for each of the 5 funds weighted by Overlap_Matrix!$C$15:$C$19!
        eq_terms = "+".join([
            f"SUMIF(Common_Stocks!$B${c_start}:$B${c_end},C{rr},Common_Stocks!${col_map_cs[f]}${c_start}:${col_map_cs[f]}${c_end})*Overlap_Matrix!$C${15+fi}"
            for fi, f in enumerate(FUND_IDS)
        ])
        nav_terms = "+".join([
            f"SUMIFS(Holdings!$H${h_start}:$H${h_end},Holdings!$D${h_start}:$D${h_end},C{rr},Holdings!$B${h_start}:$B${h_end},\"{f}\")*Overlap_Matrix!$C${15+fi}"
            for fi, f in enumerate(FUND_IDS)
        ])
        ws_lt.cell(row=rr, column=2, value=idx + 1).font = BLUE_INPUT
        ws_lt.cell(row=rr, column=3, value=isin).font = BLUE_INPUT
        ws_lt.cell(row=rr, column=4, value=r["stock_name"]).font = BLUE_INPUT
        ws_lt.cell(row=rr, column=5, value=r["sector"]).font = BLUE_INPUT
        c_eq = ws_lt.cell(row=rr, column=6, value=f"={eq_terms}"); c_eq.font = GREEN_LINK; c_eq.number_format = "0.00"
        c_nv = ws_lt.cell(row=rr, column=7, value=f"={nav_terms}"); c_nv.font = GREEN_LINK; c_nv.number_format = "0.00"
        c_cum = ws_lt.cell(row=rr, column=8, value=f"=SUM($F$5:F{rr})"); c_cum.font = BLACK_FORMULA; c_cum.number_format = "0.00"
        for col in range(2, 9):
            ws_lt.cell(row=rr, column=col).border = BORDER_BOX

    # =========================================================================
    # 5. DASHBOARD TAB (Performance Summary Table & Portfolio Checks)
    # =========================================================================
    ws_dash["B2"] = "INDIAN LARGE-CAP MUTUAL FUND PERFORMANCE, RISK & OVERLAP DASHBOARD"
    ws_dash["B2"].font = TITLE_FONT
    ws_dash["B3"] = f"5 Distinct AMCs >= Rs 5,000 Cr AUM | {ds.meta['aligned_observations']} Common Aligned NAV Days ({ds.meta['common_start_date']} to {ds.meta['common_end_date']}) | Educational Analysis Only"
    ws_dash["B3"].font = ITALIC_NOTE

    p_hdrs = ["Scheme / Benchmark", "AMC", "AUM (Cr)", "TER (%)", "1Y Ret (%)", "3Y CAGR (%)", "5Y CAGR (%)", "R_ann (%)", "Vol (%)", "Sharpe", "Sortino", "Max DD (%)"]
    for ci, h in enumerate(p_hdrs, start=2):
        c = ws_dash.cell(row=5, column=ci, value=h)
        c.fill = FILL_NAVY; c.font = HEADER_FONT; c.alignment = Alignment(horizontal="center", wrap_text=True)

    for idx, pr in res.performance_table.iterrows():
        rr = 6 + idx
        vals = [
            (pr["Scheme_or_Benchmark"], "@"),
            (pr["AMC"], "@"),
            (float(pr["AUM_INR_Cr"]) if pr["AUM_INR_Cr"] == pr["AUM_INR_Cr"] else "-", "#,##0"),
            (float(pr["Expense_Ratio_Pct"]) if pr["Expense_Ratio_Pct"] == pr["Expense_Ratio_Pct"] else "-", "0.00"),
            (float(pr["Return_1Y_Pct"]), "0.00"),
            (float(pr["CAGR_3Y_Pct"]), "0.00"),
            (float(pr["CAGR_5Y_Window_Pct"]), "0.00"),
            (float(pr["R_ann_Arith_Pct"]), "0.00"),
            (float(pr["Volatility_Ann_Pct"]), "0.00"),
            (float(pr["Sharpe_Ratio"]), "0.00"),
            (float(pr["Sortino_Ratio"]), "0.00"),
            (float(pr["Max_Drawdown_Pct"]), "0.00"),
        ]
        for ci, (v, nf) in enumerate(vals, start=2):
            c = ws_dash.cell(row=rr, column=ci, value=v)
            c.font = BOLD_BLACK if ci == 2 else BLUE_INPUT
            c.number_format = nf; c.border = BORDER_BOX

    ws_dash["B15"] = "KEY PORTFOLIO OVERLAP & DIVERSIFICATION KPIS (DYNAMIC EXCEL LINKS)"
    ws_dash["B15"].font = SECTION_FONT
    d_kpis = [
        ("Effective Number of Funds (N_eff, Equal Weight)", "=Overlap_Matrix!C21", "0.00", "Drops from 5.00 to ~1.56 due to ~55% pairwise overlap"),
        ("Stocks Held in >= 3 Funds (Count)", f"=Common_Stocks!E{r_csum}", "0", "Core mega-cap consensus holdings"),
        ("Top 10 Stocks Combined Weight (Equity %)", "=Look_Through!H14", "0.00", "Concentration in top 10 underlying names"),
        ("Top 5 Stocks Combined Weight (Equity %)", "=Look_Through!H9", "0.00", "Top-5 concentration check"),
        ("Weighted Equity Exposure (NAV %)", f"=SUMPRODUCT(Holdings!H{h_start}:H{h_end})/5", "0.00", "Residual ~3.0% sits in Cash / TREPS / Debt"),
    ]
    for idx, (lbl, fm, nf, nt) in enumerate(d_kpis, start=16):
        ws_dash.cell(row=idx, column=2, value=lbl).font = BOLD_BLACK
        c_v = ws_dash.cell(row=idx, column=3, value=fm); c_v.font = GREEN_LINK; c_v.number_format = nf; c_v.border = BORDER_BOX
        ws_dash.cell(row=idx, column=4, value=nt).font = ITALIC_NOTE

    # =========================================================================
    # 6. SOURCES TAB
    # =========================================================================
    ws_src["B2"] = "DATA SOURCES, METADATA & NON-ADVISORY LIMITATIONS"
    ws_src["B2"].font = TITLE_FONT
    s_hdrs = ["Fund / Dataset", "Primary Source URL", "Period / As-Of Date", "Notes"]
    for ci, h in enumerate(s_hdrs, start=2):
        c = ws_src.cell(row=4, column=ci, value=h)
        c.fill = FILL_NAVY; c.font = HEADER_FONT
    for idx, sm in ds.schemes_df.iterrows():
        rr = 5 + idx
        for ci, val in enumerate([sm["scheme_name"], sm["source_url"], "2026-10-31", f"AMFI {sm['scheme_code']} | ISIN {sm['scheme_isin']} | AUM ₹{sm['aum_inr_cr']:,.0f} Cr"], start=2):
            c = ws_src.cell(row=rr, column=ci, value=val); c.font = BLACK_FORMULA; c.border = BORDER_BOX
    ws_src.cell(row=11, column=2, value="NAV Time Series (AMFI via api.mfapi.in) & Benchmarks (^CNX100 / ^NSEI)").font = BOLD_BLACK
    ws_src.cell(row=11, column=3, value=f"{ds.meta['common_start_date']} to {ds.meta['common_end_date']} ({ds.meta['aligned_observations']} common days; zero forward-fill)").font = BLACK_FORMULA
    ws_src.cell(row=12, column=2, value="Benchmark Basis Disclosure").font = BOLD_BLACK
    ws_src.cell(row=12, column=3, value="^CNX100 & ^NSEI are Price Return Indices whereas Scheme NAVs reflect Total Return (dividends reinvested); Rf = 6.50% T-Bill benchmark.").font = ITALIC_NOTE

    for ws in wb.worksheets:
        _setup_sheet(ws)
        ws.column_dimensions["A"].width = 3
        for col_idx in range(2, 15):
            ws.column_dimensions[get_column_letter(col_idx)].width = 16.0
        ws.column_dimensions["B"].width = 32.0
        ws.column_dimensions["C"].width = 24.0
        ws.column_dimensions["D"].width = 24.0

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)

    return {
        "ICICI_Equity_Sum_Check": ("Common_Stocks", f"F{r_csum}", 100.0, 0.05),
        "Kotak_Equity_Sum_Check": ("Common_Stocks", f"J{r_csum}", 100.0, 0.05),
        "Common_GE3_Count": ("Common_Stocks", f"E{r_csum}", len(res.common_stocks_ge3), 0.01),
        "Overlap_ICICI_KOTAK": ("Overlap_Matrix", "G6", float(res.overlap_matrix.loc["ICICI_LC", "KOTAK_LC"]), 0.005),
        "Effective_Funds_N_eff": ("Overlap_Matrix", "C21", res.diversification_summary["n_eff"], 0.02),
        "Top1_Stock_LookThrough": ("Look_Through", "F5", float(res.look_through_stocks.iloc[0]["Combined_Equity_Weight_Pct"]), 0.05),
        "Top5_LookThrough_Cum": ("Look_Through", "H9", res.diversification_summary["top5_stocks_equity_pct"], 0.15),
    }
