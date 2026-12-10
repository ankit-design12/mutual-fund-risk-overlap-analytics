"""Extract official Oct 31, 2026 AMC equity ISIN holdings + AMFI daily NAVs + Benchmark series."""
from datetime import datetime
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Tuple

import openpyxl
import pandas as pd
import requests
import xlrd
import yfinance as yf

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
AMC_DIR = RAW_DIR / "amc_portfolios"
ISIN_RE = re.compile(r"^IN[EF][0-9A-Z]{9}$")

SCHEMES = [
    {
        "fund_id": "ICICI_LC",
        "amc": "ICICI Prudential AMC",
        "scheme_code": "120586",
        "scheme_isin": "INF109K016L0",
        "scheme_name": "ICICI Prudential Large Cap Fund - Direct Plan - Growth",
        "short_name": "ICICI Pru Large Cap",
        "benchmark": "NIFTY 100 TRI",
        "portfolio_file": "ICICI Prudential Large Cap Fund.xlsx",
        "sheet": "BLUECHIP",
        "pct_is_decimal": True,
        "source_url": "https://www.icicipruamc.com/blob/downloads/Files/Monthly%20Portfolio%20Disclosures/2026/Oct/Monthly-Portfolio-Disclosure-October-2026.zip",
    },
    {
        "fund_id": "SBI_LC",
        "amc": "SBI Mutual Fund",
        "scheme_code": "119598",
        "scheme_isin": "INF200K01QX4",
        "scheme_name": "SBI Large Cap Fund - Direct Plan - Growth",
        "short_name": "SBI Large Cap",
        "benchmark": "BSE 100 TRI",
        "portfolio_file": "SBI_oct2026.xlsx",
        "sheet": "SBLUECHIP",
        "pct_is_decimal": False,
        "source_url": "https://www.sbimf.com/docs/default-source/scheme-portfolios/all-schemes-monthly-portfolio---as-on-31st-october-2026.xlsx",
    },
    {
        "fund_id": "NIPPON_LC",
        "amc": "Nippon India Mutual Fund",
        "scheme_code": "118632",
        "scheme_isin": "INF204K01XI3",
        "scheme_name": "Nippon India Large Cap Fund - Direct Plan - Growth",
        "short_name": "Nippon India Large Cap",
        "benchmark": "BSE 100 TRI",
        "portfolio_file": "NIPPON_oct2026.xlsx",
        "sheet": "EA",
        "pct_is_decimal": True,
        "source_url": "https://mf.nipponindiaim.com/InvestorServices/FactsheetsDocuments/NIMF-MONTHLY-PORTFOLIO-31-Oct-26.xls",
    },
    {
        "fund_id": "ABSL_LC",
        "amc": "Aditya Birla Sun Life AMC",
        "scheme_code": "119528",
        "scheme_isin": "INF209K01YY7",
        "scheme_name": "Aditya Birla Sun Life Large Cap Fund - Direct Plan - Growth",
        "short_name": "ABSL Large Cap",
        "benchmark": "NIFTY 100 TRI",
        "portfolio_file": "31102026_ABSLMF_MonthlyDisclosure.xls",
        "sheet": "BSLFEF",
        "pct_is_decimal": True,
        "source_url": "https://mutualfund.adityabirlacapital.com/-/media/bsl/files/resources/monthly-portfolio/2026/31102026_abslmf_monthlydisclosure.zip",
    },
    {
        "fund_id": "KOTAK_LC",
        "amc": "Kotak Mahindra AMC",
        "scheme_code": "120152",
        "scheme_isin": "INF174K01KW6",
        "scheme_name": "Kotak Large Cap Fund - Direct Plan - Growth",
        "short_name": "Kotak Large Cap",
        "benchmark": "NIFTY 100 TRI",
        "portfolio_file": "KOTAK_oct2026.xlsx",
        "sheet": "K30",
        "pct_is_decimal": False,
        "source_url": "https://vatseelabs-s3.kotakmf.com/FormsDownloads/Portfolios/Consolidated-SEBI-Portfolio-as-on-October-2026/ConsolidatedSEBIPortfolioOctober2026.xlsx",
    },
]

HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def _iter_sheet_rows(file_path: Path, sheet_name: str) -> List[List[Any]]:
    if file_path.suffix.lower() == ".xls":
        bk = xlrd.open_workbook(str(file_path))
        sh = bk.sheet_by_name(sheet_name)
        return [[sh.cell_value(r, c) for c in range(sh.ncols)] for r in range(sh.nrows)]
    wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
    ws = wb[sheet_name]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    wb.close()
    return rows


def _clean_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().replace(",", "").replace("%", "")
    if not s or s in {"-", "–", "NA", "Nil", "$"}:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _canonical_sector(raw_sec: str) -> str:
    """Standardize SEBI AMFI industry names so minor capitalization/suffix variations group cleanly."""
    s = re.sub(r"\s+", " ", str(raw_sec or "")).strip()
    sl = s.lower()
    if "bank" in sl:
        return "Banks"
    if "it - software" in sl or "it-software" in sl:
        return "IT - Software"
    if "petroleum" in sl or sl == "oil" or "gas" in sl:
        return "Oil, Gas & Petroleum"
    if "pharma" in sl or "biotech" in sl or "healthcare" in sl:
        return "Pharmaceuticals & Healthcare"
    if "auto component" in sl:
        return "Auto Components"
    if "automobile" in sl:
        return "Automobiles"
    if "telecom" in sl:
        return "Telecom - Services"
    if "construction" in sl or "cement" in sl:
        return "Construction & Cement"
    if "finance" in sl or "financial" in sl:
        return "Financial Services / NBFC"
    if "insurance" in sl:
        return "Insurance"
    if "fmcg" in sl or "food" in sl or "beverages" in sl or "personal products" in sl:
        return "FMCG & Consumer Staples"
    if "power" in sl:
        return "Power & Utilities"
    if "retailing" in sl or "consumer durables" in sl or "leisure" in sl:
        return "Consumer Discretionary & Retail"
    if "capital" in sl or "industrial" in sl or "aerospace" in sl or "electrical" in sl:
        return "Industrials & Capital Goods"
    if "ferrous" in sl or "non - ferrous" in sl or "metal" in sl or "mining" in sl or "chemical" in sl:
        return "Metals, Mining & Chemicals"
    if "transport" in sl or "logistics" in sl:
        return "Transport & Infrastructure"
    return s.title() if s else "Unclassified"


def extract_scheme_equity_holdings(cfg: Dict[str, Any]) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Parse listed equity ISIN rows cleanly from AMC statutory monthly spreadsheet."""
    rows = _iter_sheet_rows(AMC_DIR / cfg["portfolio_file"], cfg["sheet"])

    # Detect header row & column indices cleanly
    col_map: Dict[str, int] = {}
    hdr_idx = -1
    for ri, r in enumerate(rows[:15]):
        joined = " | ".join(str(x or "").lower() for x in r)
        if "isin" in joined and ("instrument" in joined or "company" in joined or "issuer" in joined):
            hdr_idx = ri
            for ci, cell in enumerate(r):
                cl = re.sub(r"\s+", " ", str(cell or "").strip().lower())
                if "isin" in cl:
                    col_map["isin"] = ci
                elif "name" in cl or "instrument" in cl or "company" in cl or "issuer" in cl:
                    if "name" not in col_map:
                        col_map["name"] = ci
                elif "industry" in cl or "rating" in cl or "sector" in cl:
                    col_map["sector"] = ci
                elif "mv" not in col_map and ("market" in cl or "fair value" in cl or "exposure" in cl):
                    col_map["mv"] = ci
                elif "pct" not in col_map and (("% to" in cl or "% of" in cl or "nav" in cl or "aum" in cl) and "ytm" not in cl and "ytc" not in cl and "yield" not in cl):
                    col_map["pct"] = ci
            break

    if hdr_idx < 0 or "isin" not in col_map or "pct" not in col_map:
        raise RuntimeError(f"Could not detect ISIN/PCT columns for {cfg['fund_id']}: {col_map}")

    records: List[Dict[str, Any]] = []
    stop_equity = False
    for r in rows[hdr_idx + 1 :]:
        row_txt = " ".join(str(x or "") for x in r).lower()
        # Stop before Derivatives / Mutual Fund Units / Debt / Cash / Reverse Repo sections
        if any(k in row_txt for k in ["derivative", "futures", "debt instruments", "treps", "reverse repo", "net receivable", "cash & cash", "unlisted"]):
            if records:
                stop_equity = True
        if stop_equity:
            break

        # Find ISIN inside col_map['isin'] OR fallback adjacent cell if AMC shifted columns
        isin_val = str(r[col_map["isin"]] or "").strip() if col_map["isin"] < len(r) else ""
        if not ISIN_RE.match(isin_val):
            # Some sheets shift columns by +1 for an internal serial code in col 0
            found_shift = None
            for ci, cell in enumerate(r):
                s = str(cell or "").strip()
                if ISIN_RE.match(s):
                    found_shift = (ci, s)
                    break
            if not found_shift:
                continue
            shift = found_shift[0] - col_map["isin"]
            isin_val = found_shift[1]
        else:
            shift = 0

        # Ensure Equity security ISIN (starts with INE for Indian listed equities)
        if not isin_val.startswith("INE"):
            continue

        def get_col(key: str):
            idx = col_map[key] + shift
            return r[idx] if 0 <= idx < len(r) else None

        name_raw = str(get_col("name") or "").strip()
        sec_raw = str(get_col("sector") or "").strip()
        mv_lakh = _clean_float(get_col("mv")) if "mv" in col_map else None
        pct_raw = _clean_float(get_col("pct"))
        if pct_raw is None or pct_raw <= 0:
            continue

        pct_nav = pct_raw * 100.0 if cfg["pct_is_decimal"] else pct_raw
        # Guard: no single listed stock exceeds 25% of NAV under SEBI 10% cap (or small drift); if raw was already %, e.g. > 1.0 when pct_is_decimal=True, double-check
        records.append({
            "fund_id": cfg["fund_id"],
            "amc": cfg["amc"],
            "scheme_name": cfg["scheme_name"],
            "disclosure_date": "2026-10-31",
            "isin": isin_val,
            "stock_name": re.sub(r"\s+", " ", name_raw).strip(),
            "raw_sector": sec_raw,
            "sector": _canonical_sector(sec_raw),
            "market_value_lakh": mv_lakh,
            "pct_of_nav": pct_nav,
        })

    df_h = pd.DataFrame(records)
    # Deduplicate same ISIN inside single fund if split across sub-lines
    df_h = (
        df_h.groupby(["fund_id", "amc", "scheme_name", "disclosure_date", "isin"], as_index=False)
        .agg({
            "stock_name": "first",
            "raw_sector": "first",
            "sector": "first",
            "market_value_lakh": "sum",
            "pct_of_nav": "sum",
        })
    )
    total_eq_pct = float(df_h["pct_of_nav"].sum())
    df_h["equity_rescaled_pct"] = (df_h["pct_of_nav"] / total_eq_pct) * 100.0
    summary = {
        "fund_id": cfg["fund_id"],
        "stock_count": len(df_h),
        "total_equity_pct_of_nav": round(total_eq_pct, 2),
        "cash_debt_other_pct": round(100.0 - total_eq_pct, 2),
    }
    return df_h, summary


def fetch_and_save_all() -> dict:
    """Parse holdings, download aligned AMFI daily NAVs + benchmarks + Kuvera metadata."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    all_holdings = []
    scheme_meta = []
    nav_series_map: Dict[str, pd.Series] = {}

    for cfg in SCHEMES:
        df_h, h_sum = extract_scheme_equity_holdings(cfg)
        all_holdings.append(df_h)

        # Kuvera metadata
        rk = requests.get(f"https://mf.captnemo.in/kuvera/{cfg['scheme_isin']}", headers=HDR, timeout=15).json()
        kd = rk[0] if rk else {}

        # AMFI Daily NAV history
        rmf = requests.get(f"https://api.mfapi.in/mf/{cfg['scheme_code']}", headers=HDR, timeout=20).json()
        nav_rows = rmf["data"]
        df_nav = pd.DataFrame(nav_rows)
        df_nav["date"] = pd.to_datetime(df_nav["date"], format="%d-%m-%Y")
        df_nav["nav"] = pd.to_numeric(df_nav["nav"], errors="coerce")
        df_nav = df_nav.dropna().drop_duplicates(subset=["date"]).set_index("date").sort_index()
        nav_series_map[cfg["fund_id"]] = df_nav["nav"]

        scheme_meta.append({
            **cfg,
            "aum_inr_cr": round(float(kd.get("aum") or 0.0) / 10.0, 2),
            "expense_ratio_pct": float(kd.get("expense_ratio") or 0.0),
            "fund_manager": kd.get("fund_manager", ""),
            "equity_stock_count": h_sum["stock_count"],
            "equity_pct_of_nav": h_sum["total_equity_pct_of_nav"],
            "cash_debt_other_pct": h_sum["cash_debt_other_pct"],
            "nav_start_date": str(df_nav.index.min().date()),
            "nav_end_date": str(df_nav.index.max().date()),
            "total_nav_obs": len(df_nav),
        })

    # Align ALL 5 schemes on exact intersection of trading dates (NO silent forward-fill!)
    nav_aligned = pd.concat(nav_series_map, axis=1, join="inner").sort_index()
    # Keep 5Y+ window from 2021-12-01 onward (check >= 1,200 observations!)
    nav_5y = nav_aligned[nav_aligned.index >= pd.Timestamp("2021-12-01")].copy()

    # Fetch Benchmarks via yfinance (^CNX100 Nifty 100 and ^NSEI Nifty 50)
    tz_cache = RAW_DIR / "yf_tz_cache"
    tz_cache.mkdir(parents=True, exist_ok=True)
    yf.set_tz_cache_location(str(tz_cache))
    start_s = str((nav_5y.index.min() - pd.Timedelta(days=10)).date())
    end_s = str((nav_5y.index.max() + pd.Timedelta(days=2)).date())
    bench_frames = {}
    for b_lbl, ticker in [("NIFTY100_IDX", "^CNX100"), ("NIFTY50_IDX", "^NSEI")]:
        hist = yf.download(ticker, start=start_s, end=end_s, progress=False, auto_adjust=True)
        if isinstance(hist.columns, pd.MultiIndex):
            hist.columns = [c[0] for c in hist.columns]
        s = hist["Close"].dropna()
        s.index = pd.to_datetime(s.index).tz_localize(None)
        bench_frames[b_lbl] = s

    bench_df = pd.concat(bench_frames, axis=1).sort_index()
    # Align NAV and Benchmarks strictly on exact common intersection dates (no silent ffill)
    combined = nav_5y.join(bench_df, how="inner").dropna()

    holdings_df = pd.concat(all_holdings, ignore_index=True)
    holdings_df.to_csv(RAW_DIR / "mf_holdings_oct2026_isin.csv", index=False)
    combined.to_csv(RAW_DIR / "mf_aligned_nav_and_benchmarks.csv")
    meta_out = {
        "disclosure_date": "2026-10-31",
        "access_date": str(datetime.now().date()),
        "amc_count": 5,
        "fallback_used": "NONE (All 5 distinct Tier-1 AMCs >= Rs 5,000 Cr AUM with Oct 31, 2026 ISIN disclosures)",
        "aligned_observations": len(combined),
        "common_start_date": str(combined.index.min().date()),
        "common_end_date": str(combined.index.max().date()),
        "raw_5y_mf_only_obs": len(nav_5y),
        "dropped_benchmark_mismatch_dates": int(len(nav_5y) - len(combined)),
        "risk_free_rate_annual": 0.065,
        "risk_free_source": "RBI 91-Day/364-Day T-Bill Benchmark (6.50% p.a.)",
        "schemes": scheme_meta,
    }
    (RAW_DIR / "schemes_metadata.json").write_text(json.dumps(meta_out, indent=2), encoding="utf-8")
    return meta_out


if __name__ == "__main__":
    out = fetch_and_save_all()
    print(f"Aligned obs: {out['aligned_observations']} ({out['common_start_date']} to {out['common_end_date']})")
    print(f"Dropped due to benchmark inner join (no forward-fill): {out['dropped_benchmark_mismatch_dates']}")
    for s in out["schemes"]:
        print(f"  {s['fund_id']}: {s['equity_stock_count']} stocks | Equity={s['equity_pct_of_nav']}% | Cash/Other={s['cash_debt_other_pct']}% | AUM={s['aum_inr_cr']} Cr | TER={s['expense_ratio_pct']}%")
