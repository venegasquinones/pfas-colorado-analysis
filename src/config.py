"""
config.py
Path configuration for the Colorado PFAS analysis.

Every path in this project resolves from the repository root, so a fresh clone
works with no editing. Two environment variables allow the defaults to be
overridden if the data live elsewhere:

    PFAS_DATA_ROOT   directory holding raw/ and gis/      (default: <repo>/data)
    PFAS_OUT_ROOT    directory for outputs/ and figures/  (default: <repo>)

The raw sample tables ship with the repository. The GIS layers do not, because
they total roughly 287 MB; see data/README.md for where to obtain them and
where to put them. Any script that needs a missing layer fails with an
explicit message naming the file rather than a bare FileNotFoundError.
"""
from __future__ import annotations

import os
from pathlib import Path

# --------------------------------------------------------------------------- #
# Roots
# --------------------------------------------------------------------------- #
REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = Path(os.environ.get("PFAS_DATA_ROOT", REPO_ROOT / "data")).resolve()
OUT_ROOT = Path(os.environ.get("PFAS_OUT_ROOT", REPO_ROOT)).resolve()

RAW_DIR = DATA_ROOT / "raw"
GIS_DIR = DATA_ROOT / "gis"

OUT_DIR = OUT_ROOT / "outputs"
FIG_DIR = OUT_ROOT / "figures"
CLEAN_DIR = OUT_ROOT / "data_clean"

for _d in (OUT_DIR, FIG_DIR, CLEAN_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------- #
# Inputs that ship with the repository
# --------------------------------------------------------------------------- #
SW_XLS = RAW_DIR / "SWSampleLocations.xls"
GW_XLS = RAW_DIR / "GWSampleLocations.xls"

# --------------------------------------------------------------------------- #
# Inputs that must be downloaded separately (see data/README.md)
# --------------------------------------------------------------------------- #
GDB_MAIN = GIS_DIR / "PFAS_CDPHE_database.gdb"      # HUC10, ColoradoCityBoundaries
GDB_PFAS = GIS_DIR / "pfas.gdb"                     # South_Platte_River, alluvial aquifer
GDB_SWRF = GIS_DIR / "Source_Water_Route_Framework.gdb"   # stream network
LAKES_SHP = GIS_DIR / "LAKES" / "LAKES.shp"         # statewide lakes

# Coordinate reference systems
CRS_GEO = "EPSG:4326"     # GCS_WGS_1984, as published by CDPHE
CRS_PROJ = "EPSG:26913"   # UTM Zone 13N (metres), for distance and area work

_WHERE = {
    SW_XLS: "ships with the repository under data/raw/",
    GW_XLS: "ships with the repository under data/raw/",
    GDB_MAIN: "CDPHE PFAS geodatabase; see data/README.md",
    GDB_PFAS: "South Platte / alluvial aquifer geodatabase; see data/README.md",
    GDB_SWRF: "Source Water Route Framework; see data/README.md",
    LAKES_SHP: "Colorado statewide lakes shapefile; see data/README.md",
}


def require(path: Path, purpose: str = "") -> Path:
    """Return `path`, or raise a FileNotFoundError that says what is missing and why."""
    path = Path(path)
    if path.exists():
        return path
    hint = _WHERE.get(path, "see data/README.md")
    msg = [f"Required dataset not found: {path}"]
    if purpose:
        msg.append(f"  needed for : {purpose}")
    msg.append(f"  where to get it: {hint}")
    msg.append(f"  expected under : {DATA_ROOT}")
    msg.append("  (override the location with the PFAS_DATA_ROOT environment variable)")
    raise FileNotFoundError("\n".join(msg))


def have_gis() -> bool:
    """True when the optional GIS layers are present, so callers can skip map steps."""
    return all(p.exists() for p in (GDB_MAIN, GDB_PFAS))


if __name__ == "__main__":
    print(f"repo root : {REPO_ROOT}")
    print(f"data root : {DATA_ROOT}")
    print(f"out root  : {OUT_ROOT}")
    print()
    for label, p in [("SW table", SW_XLS), ("GW table", GW_XLS), ("PFAS gdb", GDB_MAIN),
                     ("pfas.gdb", GDB_PFAS), ("SWRF gdb", GDB_SWRF), ("lakes", LAKES_SHP)]:
        print(f"  [{'x' if p.exists() else ' '}] {label:<9} {p}")
    print()
    print("GIS layers present:", have_gis())
