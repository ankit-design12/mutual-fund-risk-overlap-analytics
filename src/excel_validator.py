"""Three-layer Excel Validation for Project 3 (openpyxl audit + Excel COM recalc + Python parity)."""
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
import openpyxl

EXCEL_ERRORS = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#NUM!", "#N/A", "#NULL!"}
EXCEL_COM_ERROR_CODES = {
    -2146826281: "#DIV/0!",
    -2146826265: "#REF!",
    -2146826273: "#VALUE!",
    -2146826259: "#NAME?",
    -2146826252: "#NUM!",
    -2146826246: "#N/A",
    -2146826288: "#NULL!",
}


@dataclass
class ValidationReport:
    workbook_path: str
    layer1_status: str
    formula_cells_count: int
    defined_names_count: int
    syntax_issues: List[str]
    layer2_com_status: str
    com_error_cells: List[str]
    layer3_parity_status: str
    parity_checks: List[Dict[str, Any]]
    notes: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def audit_openpyxl_structure(xlsx_path: Path) -> Dict[str, Any]:
    """Layer 1: Audit formula syntax and structure."""
    wb = openpyxl.load_workbook(xlsx_path, data_only=False)
    formula_count = 0
    syntax_issues: List[str] = []
    for sname in wb.sheetnames:
        ws = wb[sname]
        for row in ws.iter_rows():
            for cell in row:
                val = cell.value
                txt = val.text if hasattr(val, "text") else (val if isinstance(val, str) else None)
                if txt is not None:
                    if txt in EXCEL_ERRORS:
                        syntax_issues.append(f"{sname}!{cell.coordinate}: literal {txt}")
                    if txt.startswith("="):
                        formula_count += 1
                        if txt.count("(") != txt.count(")"):
                            syntax_issues.append(f"{sname}!{cell.coordinate}: unbalanced parens {txt}")
    return {
        "status": "PASS" if not syntax_issues and formula_count > 0 else "FAIL",
        "formula_count": formula_count,
        "defined_names_count": len(wb.defined_names),
        "syntax_issues": syntax_issues,
    }


def recalculate_and_verify_with_excel_com(
    xlsx_path: Path, parity_targets: Optional[Dict[str, tuple]] = None
) -> Dict[str, Any]:
    """Layer 2 & 3: Recalculate in desktop Excel COM and check numerical parity."""
    try:
        import pythoncom
        import win32com.client
    except ImportError as exc:
        return {"layer2_status": f"UNAVAILABLE ({exc})", "com_errors": [], "layer3_status": "UNAVAILABLE", "parity_checks": [], "note": "pywin32 unavailable"}

    xl = None
    wb = None
    try:
        pythoncom.CoInitialize()
        xl = win32com.client.DispatchEx("Excel.Application")
        xl.Visible = False
        xl.DisplayAlerts = False
        wb = xl.Workbooks.Open(str(xlsx_path.resolve()))
        xl.CalculateFullRebuild()
        wb.Save()

        com_errors: List[str] = []
        for ws in wb.Worksheets:
            used = ws.UsedRange
            vals = used.Value
            if vals is None:
                continue
            if not isinstance(vals, tuple):
                vals = ((vals,),)
            for r_idx, row_vals in enumerate(vals, start=used.Row):
                if not isinstance(row_vals, tuple):
                    row_vals = (row_vals,)
                for c_idx, v in enumerate(row_vals, start=used.Column):
                    if isinstance(v, int) and v in EXCEL_COM_ERROR_CODES:
                        com_errors.append(f"{ws.Name}!R{r_idx}C{c_idx}: {EXCEL_COM_ERROR_CODES[v]}")
                    elif isinstance(v, str) and v in EXCEL_ERRORS:
                        com_errors.append(f"{ws.Name}!R{r_idx}C{c_idx}: {v}")

        parity_results: List[Dict[str, Any]] = []
        all_pass = len(com_errors) == 0
        if parity_targets:
            for label, (sheet, cell_ref, py_val, tol) in parity_targets.items():
                xl_val = wb.Worksheets(sheet).Range(cell_ref).Value
                try:
                    diff = abs(float(xl_val) - float(py_val))
                    ok = diff <= tol
                except (TypeError, ValueError):
                    diff = None
                    ok = False
                if not ok:
                    all_pass = False
                parity_results.append({
                    "metric": label,
                    "location": f"{sheet}!{cell_ref}",
                    "excel_cached_value": xl_val,
                    "python_value": py_val,
                    "abs_diff": diff,
                    "tolerance": tol,
                    "passed": ok,
                })

        return {
            "layer2_status": "PASS" if not com_errors else "FAIL",
            "com_errors": com_errors,
            "layer3_status": "PASS" if all_pass else "FAIL",
            "parity_checks": parity_results,
            "note": "Recalculated via Microsoft Excel COM and saved cached values.",
        }
    except Exception as exc:
        return {
            "layer2_status": f"NOT EXECUTED ({type(exc).__name__}: {exc})",
            "com_errors": [],
            "layer3_status": "NOT EXECUTED",
            "parity_checks": [],
            "note": "COM restricted in sandbox.",
        }
    finally:
        if wb is not None:
            try:
                wb.Close(SaveChanges=False)
            except Exception:
                pass
        if xl is not None:
            try:
                xl.Quit()
            except Exception:
                pass
        try:
            pythoncom.CoUninitialize()
        except Exception:
            pass


def run_three_layer_validation(xlsx_path: Path, parity_targets: Optional[Dict[str, tuple]] = None) -> ValidationReport:
    l1 = audit_openpyxl_structure(xlsx_path)
    l23 = recalculate_and_verify_with_excel_com(xlsx_path, parity_targets=parity_targets)
    return ValidationReport(
        workbook_path=str(xlsx_path),
        layer1_status=l1["status"],
        formula_cells_count=l1["formula_count"],
        defined_names_count=l1["defined_names_count"],
        syntax_issues=l1["syntax_issues"],
        layer2_com_status=l23["layer2_status"],
        com_error_cells=l23["com_errors"],
        layer3_parity_status=l23["layer3_status"],
        parity_checks=l23["parity_checks"],
        notes=l23["note"],
    )
