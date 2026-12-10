"""Data loader and integrity validation for Project 3 (Mutual Fund Risk & Overlap Analytics)."""
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any, Dict
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"


@dataclass(frozen=True)
class Project3Dataset:
    holdings: pd.DataFrame
    navs: pd.DataFrame
    meta: Dict[str, Any]
    schemes_df: pd.DataFrame


def load_project3_data(raw_dir: Path = RAW_DIR) -> Project3Dataset:
    """Load verified Oct 31, 2026 ISIN holdings, aligned daily NAVs, and scheme metadata."""
    h_path = raw_dir / "mf_holdings_oct2026_isin.csv"
    n_path = raw_dir / "mf_aligned_nav_and_benchmarks.csv"
    m_path = raw_dir / "schemes_metadata.json"

    holdings = pd.read_csv(h_path)
    navs = pd.read_csv(n_path, index_col=0, parse_dates=True).sort_index()
    meta = json.loads(m_path.read_text(encoding="utf-8"))
    schemes_df = pd.DataFrame(meta["schemes"])

    if len(navs) < 1200:
        raise ValueError(f"Expected >= 1,200 aligned NAV observations, found {len(navs)}")
    if navs.isna().any().any():
        raise ValueError("Missing values found in aligned NAV series (no forward-fill allowed).")

    if holdings["isin"].isna().any() or not holdings["isin"].str.startswith("INE").all():
        raise ValueError("All equity holdings must carry valid INE ISIN identifiers.")
    dups = holdings.duplicated(subset=["fund_id", "isin"]).sum()
    if dups > 0:
        raise ValueError(f"Duplicate (fund_id, isin) rows detected: {dups}")

    return Project3Dataset(holdings=holdings, navs=navs, meta=meta, schemes_df=schemes_df)
