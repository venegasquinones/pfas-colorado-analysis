"""
pfas_common.py
Shared configuration, compound dictionaries, regulatory thresholds and helper
functions for the CDPHE Colorado PFAS analysis.

All paths come from config.py, which resolves them relative to the repository
root, so this module needs no editing on a new machine. All concentrations are
normalized to ng/L (parts per trillion). Sample coordinates are GCS_WGS_1984
(EPSG:4326), X = longitude, Y = latitude.
"""
from __future__ import annotations
import os
import sys
import warnings
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import (                                   # noqa: E402
    REPO_ROOT, DATA_ROOT, RAW_DIR, GIS_DIR,
    OUT_DIR, FIG_DIR, CLEAN_DIR,
    SW_XLS, GW_XLS,
    GDB_MAIN, GDB_PFAS, GDB_SWRF, LAKES_SHP,
    CRS_GEO, CRS_PROJ,
    require, have_gis,
)

warnings.filterwarnings("ignore")


# --------------------------------------------------------------------------- #
# 2. METADATA (non-analyte) COLUMNS
# --------------------------------------------------------------------------- #
META_COLS = {
    "OBJECTID", "Data_Source", "Media", "Name_OR_Site", "Facility_Type",
    "Sample_Location", "Notes", "Link_More_Info", "Sample_Date",
    "Number_Samples", "Number_Fish_Samples", "Units", "Sample_ID",
    "Permittee", "NAICS_Code", "Public_Water_System", "Address",
    "POINT_X", "POINT_Y", "Sum_PFOS_PFOA",
    # derived / engineered fields (never treat as analytes):
    "Year", "Month", "Has_Date", "Season",
    "n_compounds_detected", "any_detect",
}

# --------------------------------------------------------------------------- #
# 3. REGULATORY THRESHOLDS  (US EPA final PFAS NPDWR, April 2024)
#    MCLs in ng/L; Hazard Index components use Health-Based Water Conc. (HBWC).
# --------------------------------------------------------------------------- #
EPA_MCL = {           # enforceable Maximum Contaminant Levels (ng/L)
    "PFOA": 4.0,
    "PFOS": 4.0,
    "PFHxS": 10.0,
    "PFNA": 10.0,
    "GenX": 10.0,     # HFPO-DA
}
# Hazard Index (unitless) = sum(C_i / HBWC_i); MCL = 1.0
HI_HBWC = {           # Health-Based Water Concentrations (ng/L)
    "PFHxS": 10.0,
    "PFNA": 10.0,
    "GenX": 10.0,
    "PFBS": 2000.0,
}
# Pre-2024 EPA Lifetime Health Advisory for combined PFOS+PFOA (historical context)
LHA_2016_SUMPFOSPFOA = 70.0   # ng/L

# Human-readable names for the core analyte suite
PFAS_LONGNAMES = {
    "PFOA": "Perfluorooctanoic acid",
    "PFOS": "Perfluorooctane sulfonic acid",
    "PFHxS": "Perfluorohexane sulfonic acid",
    "PFNA": "Perfluorononanoic acid",
    "PFBS": "Perfluorobutane sulfonic acid",
    "GenX": "Hexafluoropropylene oxide dimer acid (HFPO-DA / GenX)",
    "PFBA": "Perfluorobutanoic acid",
    "PFHxA": "Perfluorohexanoic acid",
    "PFHpA": "Perfluoroheptanoic acid",
    "PFDA": "Perfluorodecanoic acid",
    "PFPeA": "Perfluoropentanoic acid",
    "PFOSA_or_FOSA": "Perfluorooctane sulfonamide",
    "FOSA": "Perfluorooctane sulfonamide",
}

# Map media-specific column synonyms to a canonical analyte name so that
# groundwater and surface water can be compared on the same chemical basis.
ANALYTE_SYNONYMS = {
    "PFUdA": "PFUnA",          # perfluoroundecanoic acid (C11)
    "PFTrDA": "PFTriA",        # perfluorotridecanoic acid (C13)
    "PFTeDA": "PFTeA",         # perfluorotetradecanoic acid (C14)
    "PFOSA_or_FOSA": "FOSA",   # perfluorooctane sulfonamide
}

# --------------------------------------------------------------------------- #
# 4. LOADERS / CLEANERS
# --------------------------------------------------------------------------- #
def _analyte_cols(df: pd.DataFrame) -> list[str]:
    """Numeric PFAS analyte columns = float columns not in META_COLS."""
    out = []
    for c in df.columns:
        if c in META_COLS:
            continue
        if pd.api.types.is_numeric_dtype(df[c]):
            out.append(c)
    return out

def load_raw(media: str) -> pd.DataFrame:
    """media in {'SW','GW'}. Returns raw dataframe as read from xls."""
    path = require(SW_XLS if media == "SW" else GW_XLS,
                   f"raw {media} sample table")
    df = pd.read_excel(path)
    df["Media"] = "Surface Water" if media == "SW" else "Groundwater"
    return df

def clean_dates(s: pd.Series) -> pd.Series:
    """Parse mixed date formats incl. trailing ' UTC' strings -> tz-naive datetime."""
    if pd.api.types.is_datetime64_any_dtype(s):
        return pd.to_datetime(s, errors="coerce")
    s2 = s.astype("string").str.replace(" UTC", "", regex=False).str.strip()
    return pd.to_datetime(s2, errors="coerce")

def clean(media: str) -> pd.DataFrame:
    """
    Full cleaning pipeline for one medium:
      * parse dates,
      * convert any mg/L rows to ng/L (x1e6) across all analytes + Sum,
      * rename synonym analyte columns to canonical names,
      * add derived fields (year, month, season, n_compounds_detected).
    """
    df = load_raw(media).copy()

    # --- dates ---
    df["Sample_Date"] = clean_dates(df["Sample_Date"])
    df["Year"]  = df["Sample_Date"].dt.year
    df["Month"] = df["Sample_Date"].dt.month
    df["Has_Date"] = df["Sample_Date"].notna()

    # --- unit harmonization to ng/L ---
    analytes = _analyte_cols(df)
    conc_cols = analytes + (["Sum_PFOS_PFOA"] if "Sum_PFOS_PFOA" in df.columns else [])
    if "Units" in df.columns:
        mgmask = df["Units"].astype("string").str.lower().eq("mg/l")
        if mgmask.any():
            df.loc[mgmask, conc_cols] = df.loc[mgmask, conc_cols] * 1.0e6
            df.loc[mgmask, "Units"] = "ng/L"

    # --- canonical analyte names ---
    df = df.rename(columns={k: v for k, v in ANALYTE_SYNONYMS.items() if k in df.columns})

    # recompute analyte list after renames (collapse possible duplicates by summing)
    df = df.loc[:, ~df.columns.duplicated(keep="first")]
    analytes = _analyte_cols(df)

    # --- detection richness per sample (count analytes > 0) ---
    df["n_compounds_detected"] = (df[analytes] > 0).sum(axis=1)
    df["any_detect"] = df["n_compounds_detected"] > 0

    # --- season (water-year relevant) ---
    df["Season"] = df["Month"].map(month_to_season)

    return df

def month_to_season(m):
    if pd.isna(m):
        return np.nan
    m = int(m)
    if m in (12, 1, 2):   return "Winter (low flow)"
    if m in (3, 4, 5):    return "Spring (snowmelt rising)"
    if m in (6, 7, 8):    return "Summer (peak/recession)"
    return "Autumn (baseflow)"

def analyte_columns(df: pd.DataFrame) -> list[str]:
    """Public accessor for analyte columns of a cleaned frame."""
    return _analyte_cols(df)

# --------------------------------------------------------------------------- #
# 5. STAT HELPERS
# --------------------------------------------------------------------------- #
def detection_summary(df: pd.DataFrame, analytes: list[str]) -> pd.DataFrame:
    """Per-analyte detection frequency and detect-only descriptive stats."""
    rows = []
    n = len(df)
    for a in analytes:
        v = pd.to_numeric(df[a], errors="coerce")
        det = v > 0
        d = v[det]
        rows.append({
            "Analyte": a,
            "Long_Name": PFAS_LONGNAMES.get(a, ""),
            "N_analyzed": int(v.notna().sum()),
            "N_detect": int(det.sum()),
            "Detection_freq_pct": round(100 * det.sum() / max(v.notna().sum(), 1), 1),
            "Median_detect_ngL": round(d.median(), 3) if len(d) else np.nan,
            "Mean_detect_ngL": round(d.mean(), 3) if len(d) else np.nan,
            "P95_detect_ngL": round(d.quantile(0.95), 3) if len(d) else np.nan,
            "Max_ngL": round(d.max(), 3) if len(d) else np.nan,
        })
    return (pd.DataFrame(rows)
            .sort_values("N_detect", ascending=False)
            .reset_index(drop=True))

def hazard_index(df: pd.DataFrame) -> pd.Series:
    """EPA Hazard Index = sum(C_i / HBWC_i) over PFHxS, PFNA, GenX, PFBS."""
    hi = pd.Series(0.0, index=df.index)
    for a, hbwc in HI_HBWC.items():
        if a in df.columns:
            hi = hi + pd.to_numeric(df[a], errors="coerce").fillna(0) / hbwc
    return hi

if __name__ == "__main__":
    for m in ("SW", "GW"):
        d = clean(m)
        print(m, d.shape, "analytes:", len(analyte_columns(d)),
              "detect rows:", int(d["any_detect"].sum()))
