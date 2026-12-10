"""End-to-end orchestration runner for Project 3 (Mutual Fund Risk & Overlap Analytics)."""
import json
from pathlib import Path

from .analytics import run_mf_analytics
from .charts import generate_mf_charts
from .data_loader import PROCESSED_DIR, load_project3_data
from .excel_builder import build_project3_workbook
from .excel_validator import run_three_layer_validation
from .report_pdf import build_project3_pdf_report

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"


def run_pipeline() -> dict:
    """Execute complete Project 3 pipeline, exports, and 3-layer Excel validation."""
    print("[1/5] Loading 5 Large-Cap ISIN holdings & aligned AMFI NAVs...", flush=True)
    ds = load_project3_data()
    res = run_mf_analytics(ds)

    print("[2/5] Generating 7 charts (incl. overlap heatmap & network >=20%)...", flush=True)
    chart_paths = generate_mf_charts(OUTPUT_DIR / "charts", res)

    print("[3/5] Building Excel workbook...", flush=True)
    xlsx_path = OUTPUT_DIR / "Mutual_Fund_Risk_Overlap_Model.xlsx"
    parity_targets = build_project3_workbook(xlsx_path, ds, res)

    print("[4/5] Running 3-layer Excel validation...", flush=True)
    val_rep = run_three_layer_validation(xlsx_path, parity_targets=parity_targets)

    print("[5/5] Building PDF Case Study...", flush=True)
    pdf_path = OUTPUT_DIR / "Project-3_Mutual_Fund_Case_Study.pdf"
    build_project3_pdf_report(pdf_path, ds, res, chart_paths)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    res.performance_table.to_csv(PROCESSED_DIR / "performance_risk_summary.csv", index=False)
    (res.overlap_matrix * 100.0).to_csv(PROCESSED_DIR / "overlap_matrix_pct.csv")
    res.common_stocks_ge3.to_csv(PROCESSED_DIR / "common_stocks_ge3.csv", index=False)
    res.look_through_stocks.to_csv(PROCESSED_DIR / "look_through_stocks.csv", index=False)
    res.look_through_sectors.to_csv(PROCESSED_DIR / "look_through_sectors.csv", index=False)

    summary = {
        "meta": ds.meta,
        "diversification_summary": res.diversification_summary,
        "common_stocks_ge3_count": len(res.common_stocks_ge3),
        "excel_validation": val_rep.to_dict(),
        "charts": {k: str(v) for k, v in chart_paths.items()},
        "excel_path": str(xlsx_path),
        "pdf_path": str(pdf_path),
    }
    (PROCESSED_DIR / "project3_summary_outputs.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    out = run_pipeline()
    print("PROJECT 3 PIPELINE COMPLETE", flush=True)
    print("L1:", out["excel_validation"]["layer1_status"], "formulas:", out["excel_validation"]["formula_cells_count"], flush=True)
    print("L2 COM:", out["excel_validation"]["layer2_com_status"], flush=True)
    print("L3 Parity:", out["excel_validation"]["layer3_parity_status"], flush=True)
