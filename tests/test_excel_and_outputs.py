"""Tests validating Excel workbook tabs/formulas, PDF, 7 charts, and Streamlit app."""
from pathlib import Path
import py_compile
import openpyxl

from src.excel_validator import audit_openpyxl_structure

BASE_DIR = Path(__file__).resolve().parents[1]
XLSX_PATH = BASE_DIR / "outputs" / "Mutual_Fund_Risk_Overlap_Model.xlsx"
PDF_PATH = BASE_DIR / "outputs" / "Project-3_Mutual_Fund_Case_Study.pdf"
CHARTS_DIR = BASE_DIR / "outputs" / "charts"


def test_excel_sheets_and_formulas():
    assert XLSX_PATH.exists()
    l1 = audit_openpyxl_structure(XLSX_PATH)
    assert l1["status"] == "PASS"
    assert l1["formula_count"] >= 1000
    assert l1["syntax_issues"] == []
    wb = openpyxl.load_workbook(XLSX_PATH, data_only=False)
    for tab in ["Dashboard", "Holdings", "Overlap_Matrix", "Common_Stocks", "Look_Through", "Sources"]:
        assert tab in wb.sheetnames


def test_pdf_7charts_and_streamlit_valid():
    assert PDF_PATH.exists() and PDF_PATH.stat().st_size > 20_000
    for fn in [
        "returns_3y_5y_comparison.png",
        "risk_return_scatter.png",
        "expense_ratio_comparison.png",
        "max_drawdown_comparison.png",
        "overlap_heatmap_5x5.png",
        "overlap_network_graph.png",
        "look_through_top_stocks_sectors.png",
    ]:
        p = CHARTS_DIR / fn
        assert p.exists() and p.stat().st_size > 5_000
    py_compile.compile(str(BASE_DIR / "app.py"), doraise=True)
