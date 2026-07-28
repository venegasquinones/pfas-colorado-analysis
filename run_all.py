#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
run_all.py — execute the full analysis pipeline in order.

Stages 1 to 3 are tabular and run from the two raw tables that ship with this
repository. Stages 4 to 6 are spatial and additionally need the GIS layers
described in data/README.md; they are skipped with a clear message when those
layers are absent, so the tabular half of the paper still reproduces on a
machine that has only the repository.

Usage
-----
    python run_all.py                 # run every stage that can run
    python run_all.py --tabular       # stages 1 to 3 only
    python run_all.py --list          # show the stages and stop
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent
SRC = REPO / "src"
NB = REPO / "notebooks"
sys.path.insert(0, str(SRC))

STAGES = [
    ("1", "notebook", NB / "01_data_audit_and_cleaning.ipynb",
     "Load, harmonize units, parse dates, write data_clean/", False),
    ("2", "notebook", NB / "02_summary_statistics.ipynb",
     "Detection frequencies, distributions, MCL exceedances", False),
    ("3", "notebook", NB / "03_temporal_analysis.ipynb",
     "Sampling effort, single-visit analysis, seasonal coverage", False),
    ("4", "notebook", NB / "04_spatial_analysis_hotspots.ipynb",
     "Spatial joins, distance to South Platte, hotspot ranking", True),
    ("5", "script", SRC / "hotspot_gistar.py",
     "Getis-Ord Gi* local hotspot statistics (Figure 7)", True),
    ("6", "notebook", NB / "05_publication_figures.ipynb",
     "Publication figures", True),
    ("7", "script", SRC / "study_area_map.py",
     "Study-area map (Figure 1)", True),
]


def run_notebook(path: Path) -> None:
    import nbformat
    from nbclient import NotebookClient

    nbk = nbformat.read(path, as_version=4)
    NotebookClient(nbk, timeout=1800, kernel_name="python3",
                   resources={"metadata": {"path": str(path.parent)}}).execute()
    nbformat.write(nbk, path)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tabular", action="store_true", help="run only the stages that need no GIS layers")
    ap.add_argument("--list", action="store_true", help="list the stages and exit")
    args = ap.parse_args()

    import config

    if args.list:
        for num, kind, path, desc, needs_gis in STAGES:
            flag = " [needs GIS layers]" if needs_gis else ""
            print(f"  {num}. {path.name:<38} {desc}{flag}")
        return 0

    gis = config.have_gis()
    print("=" * 72)
    print("  Colorado PFAS analysis — full pipeline")
    print(f"  repo      : {REPO}")
    print(f"  data root : {config.DATA_ROOT}")
    print(f"  GIS layers: {'present' if gis else 'ABSENT (spatial stages will be skipped)'}")
    print("=" * 72)

    failed, skipped = [], []
    for num, kind, path, desc, needs_gis in STAGES:
        if needs_gis and (args.tabular or not gis):
            reason = "--tabular requested" if args.tabular else "GIS layers not installed"
            print(f"\n[{num}] SKIP  {path.name}  ({reason})")
            skipped.append(path.name)
            continue
        print(f"\n[{num}] RUN   {path.name}\n      {desc}")
        t0 = time.time()
        try:
            if kind == "notebook":
                run_notebook(path)
            else:
                subprocess.run([sys.executable, str(path)], check=True, cwd=str(SRC))
            print(f"      done in {time.time() - t0:.1f} s")
        except Exception as exc:  # noqa: BLE001
            print(f"      FAILED after {time.time() - t0:.1f} s: {type(exc).__name__}: {exc}")
            failed.append(path.name)

    print("\n" + "=" * 72)
    print(f"  completed: {len(STAGES) - len(failed) - len(skipped)}   "
          f"skipped: {len(skipped)}   failed: {len(failed)}")
    if skipped:
        print(f"  skipped  : {', '.join(skipped)}")
        print("             see data/README.md to install the GIS layers")
    if failed:
        print(f"  FAILED   : {', '.join(failed)}")
    print("=" * 72)
    print("\nNow check the published numbers with:  python verify_claims.py")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
