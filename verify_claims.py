#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
verify_claims.py

Independently recomputes every headline number reported in the manuscript,
straight from the two raw CDPHE tables in data/raw/, and checks each one
against the value printed in the paper.

This script does NOT read the derived CSVs in outputs/. It recomputes from
source, so a PASS means the published numbers follow from the raw data and not
from a stale intermediate file.

Usage
-----
    python verify_claims.py            # check everything, print a table
    python verify_claims.py --quiet    # print only failures and the summary

Exit status is 0 when every claim passes and 1 otherwise, so this can be wired
into continuous integration.

No GIS layers are required: every claim below is tabular. The spatial claims
(hotspot rankings, Getis-Ord Gi*) need the geodatabases described in
data/README.md and are reproduced by running notebook 04 and src/hotspot_gistar.py.
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
import pfas_common as P  # noqa: E402

TOL_PCT = 0.05   # percentages are published to 1 decimal place
TOL_ABS = 0.05   # medians/means likewise

results: list[tuple[str, str, object, object, bool]] = []


def check(section: str, claim: str, got, want, tol: float = 0.0) -> bool:
    if isinstance(want, (int, np.integer)) and isinstance(got, (int, np.integer)):
        ok = int(got) == int(want)
    else:
        ok = abs(float(got) - float(want)) <= tol
    results.append((section, claim, got, want, ok))
    return ok


def pct(numer, denom) -> float:
    return round(100.0 * numer / denom, 1)


# --------------------------------------------------------------------------- #
# Load and clean straight from the raw .xls tables
# --------------------------------------------------------------------------- #
gw = P.clean("GW")
sw = P.clean("SW")
gw_an = P.analyte_columns(gw)
sw_an = P.analyte_columns(sw)

# --------------------------------------------------------------------------- #
# 1. Database composition  (Abstract, Sections 2.2 and 3.1, Table S1)
# --------------------------------------------------------------------------- #
S = "1. Database composition"
check(S, "groundwater records = 1547", len(gw), 1547)
check(S, "surface-water records = 325", len(sw), 325)
check(S, "total records = 1872", len(gw) + len(sw), 1872)
check(S, "surface-water analytes = 40", len(sw_an), 40)
check(S, "groundwater analytes = 32", len(gw_an), 32)
check(S, "analytes common to both = 29", len(set(gw_an) & set(sw_an)), 29)

raw_gw = P.load_raw("GW")
n_mg = int(raw_gw["Units"].astype("string").str.lower().eq("mg/l").sum())
check(S, "records needing mg/L -> ng/L conversion = 1", n_mg, 1)

# --------------------------------------------------------------------------- #
# 2. Temporal coverage  (Abstract, Sections 2.2 and 3.5, S1.2)
# --------------------------------------------------------------------------- #
S = "2. Temporal coverage"
check(S, "groundwater records with a usable date = 1410", int(gw.Has_Date.sum()), 1410)
check(S, "groundwater records with no date = 137", int((~gw.Has_Date).sum()), 137)
check(S, "undated groundwater share = 8.9 %", pct((~gw.Has_Date).sum(), len(gw)), 8.9, TOL_PCT)
check(S, "surface-water records with a usable date = 325", int(sw.Has_Date.sum()), 325)
check(S, "groundwater first year = 2008", int(gw.Year.min()), 2008)
check(S, "groundwater last year = 2024", int(gw.Year.max()), 2024)
check(S, "surface-water first year = 1975", int(sw.Year.min()), 1975)
check(S, "surface-water last year = 2023", int(sw.Year.max()), 2023)
check(S, "groundwater samples dated 2024 = 179", int((gw.Year == 2024).sum()), 179)

# --------------------------------------------------------------------------- #
# 3. Sum(PFOS+PFOA) distribution  (Section 3.2, Table 1)
# --------------------------------------------------------------------------- #
S = "3. Sum(PFOS+PFOA) distribution"
for name, d, want in [
    ("groundwater", gw, dict(zero=26.1, med=13.3, mean=559.5, p90=83.1, mx=205000.0)),
    ("surface water", sw, dict(zero=42.2, med=1.3, mean=2690.2, p90=28.0, mx=870000.0)),
]:
    v = pd.to_numeric(d.Sum_PFOS_PFOA, errors="coerce")
    check(S, f"{name}: zeros = {want['zero']} %", round(100 * (v == 0).mean(), 1), want["zero"], TOL_PCT)
    check(S, f"{name}: median = {want['med']}", round(v.median(), 1), want["med"], TOL_ABS)
    check(S, f"{name}: mean = {want['mean']}", round(v.mean(), 1), want["mean"], 0.5)
    check(S, f"{name}: 90th percentile = {want['p90']}", round(v.quantile(0.90), 1), want["p90"], TOL_ABS)
    check(S, f"{name}: maximum = {want['mx']:.0f}", round(v.max(), 1), want["mx"], 1.0)

# --------------------------------------------------------------------------- #
# 4. Detection frequencies  (Section 3.1, Figure 2, Table S2)
# --------------------------------------------------------------------------- #
S = "4. Detection frequencies"
det_gw = P.detection_summary(gw, gw_an).set_index("Analyte")
det_sw = P.detection_summary(sw, sw_an).set_index("Analyte")
for a, want in [("PFPeA", 80.3), ("PFHpA", 73.5), ("PFOA", 71.5), ("PFHxS", 70.8),
                ("PFBS", 70.3), ("PFHxA", 67.7), ("PFOS", 66.7)]:
    check(S, f"groundwater {a} = {want} %", det_gw.loc[a, "Detection_freq_pct"], want, TOL_PCT)
for a, want in [("PFBS", 79.7), ("PFHxS", 61.8), ("PFHxA", 58.2), ("PFOS", 53.5), ("PFOA", 52.3)]:
    check(S, f"surface water {a} = {want} %", det_sw.loc[a, "Detection_freq_pct"], want, TOL_PCT)

# --------------------------------------------------------------------------- #
# 5. Regulatory exceedances  (Abstract, Section 3.3, Table 2)
# --------------------------------------------------------------------------- #
S = "5. Regulatory exceedances (2024 EPA NPDWR)"
EXPECT = {
    "Groundwater": dict(PFOA=(865, 55.9), PFOS=(784, 50.7), PFHxS=(357, 23.7),
                        PFNA=(19, 1.3), HI=(513, 33.2), LHA=(187, 12.1)),
    "Surface Water": dict(PFOA=(103, 31.7), PFOS=(108, 33.2), PFHxS=(28, 9.3),
                          PFNA=(6, 1.9), HI=(48, 14.8), LHA=(13, 4.0)),
}
for name, d in [("Groundwater", gw), ("Surface Water", sw)]:
    exp = EXPECT[name]
    for a in ("PFOA", "PFOS", "PFHxS", "PFNA"):
        v = pd.to_numeric(d[a], errors="coerce")
        n_an = int(v.notna().sum())
        n_ex = int((v > P.EPA_MCL[a]).sum())
        check(S, f"{name} {a} > {P.EPA_MCL[a]:.0f} ng/L: n = {exp[a][0]}", n_ex, exp[a][0])
        check(S, f"{name} {a} > {P.EPA_MCL[a]:.0f} ng/L = {exp[a][1]} %", pct(n_ex, n_an), exp[a][1], TOL_PCT)
    hi = P.hazard_index(d)
    n_hi = int((hi > 1.0).sum())
    check(S, f"{name} Hazard Index > 1: n = {exp['HI'][0]}", n_hi, exp["HI"][0])
    check(S, f"{name} Hazard Index > 1 = {exp['HI'][1]} %", pct(n_hi, len(d)), exp["HI"][1], TOL_PCT)
    s = pd.to_numeric(d.Sum_PFOS_PFOA, errors="coerce")
    n_lha = int((s > P.LHA_2016_SUMPFOSPFOA).sum())
    check(S, f"{name} Sum > 70 ng/L (2016 LHA): n = {exp['LHA'][0]}", n_lha, exp["LHA"][0])
    check(S, f"{name} Sum > 70 ng/L (2016 LHA) = {exp['LHA'][1]} %", pct(n_lha, len(d)), exp["LHA"][1], TOL_PCT)

# --------------------------------------------------------------------------- #
# 6. Single-visit sampling  (Abstract, Section 3.5, Table 3)
#    Site identity = lowercase trimmed name + coordinates rounded to 5 dp.
# --------------------------------------------------------------------------- #
S = "6. Single-visit sampling"


def site_key(d: pd.DataFrame) -> pd.Series:
    x = pd.to_numeric(d.POINT_X, errors="coerce").round(5).astype("string")
    y = pd.to_numeric(d.POINT_Y, errors="coerce").round(5).astype("string")
    nm = d.Name_OR_Site.astype("string").str.strip().str.lower()
    return nm.fillna("na") + "@" + x.fillna("na") + "," + y.fillna("na")


for name, d, want in [
    ("groundwater", gw, dict(n=676, single=646, p=95.6, ts=30, ge4=26, mx=41)),
    ("surface water", sw, dict(n=289, single=267, p=92.4, ts=22, ge4=2, mx=7)),
]:
    nv = d.assign(site=site_key(d)).groupby("site")["Sample_Date"].nunique()
    check(S, f"{name}: unique locations = {want['n']}", len(nv), want["n"])
    check(S, f"{name}: sampled once = {want['single']}", int((nv <= 1).sum()), want["single"])
    check(S, f"{name}: single-visit share = {want['p']} %", round(100 * (nv <= 1).mean(), 1), want["p"], TOL_PCT)
    check(S, f"{name}: revisited locations = {want['ts']}", int((nv >= 2).sum()), want["ts"])
    check(S, f"{name}: locations with >= 4 visits = {want['ge4']}", int((nv >= 4).sum()), want["ge4"])
    check(S, f"{name}: most-visited location = {want['mx']} dates", int(nv.max()), want["mx"])

# --------------------------------------------------------------------------- #
# 7. Seasonal coverage  (Abstract, Section 3.6, Table 4)
# --------------------------------------------------------------------------- #
S = "7. Seasonal coverage"
EXPECT_SEASON = {
    "Groundwater": {"Autumn (baseflow)": 293, "Spring (snowmelt rising)": 544,
                    "Summer (peak/recession)": 240, "Winter (low flow)": 333},
    "Surface Water": {"Autumn (baseflow)": 153, "Spring (snowmelt rising)": 99,
                      "Summer (peak/recession)": 52, "Winter (low flow)": 21},
}
for name, d in [("Groundwater", gw), ("Surface Water", sw)]:
    counts = d.dropna(subset=["Month"]).Season.value_counts()
    for season, want in EXPECT_SEASON[name].items():
        check(S, f"{name} {season} = {want}", int(counts.get(season, 0)), want)
check(S, "surface water: winter share = 6.5 %",
      pct(EXPECT_SEASON["Surface Water"]["Winter (low flow)"], len(sw)), 6.5, TOL_PCT)

# --------------------------------------------------------------------------- #
# Report
# --------------------------------------------------------------------------- #
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true", help="print only failures")
    args = ap.parse_args()

    n_pass = sum(1 for *_, ok in results if ok)
    n_fail = len(results) - n_pass
    current = None
    for section, claim, got, want, ok in results:
        if args.quiet and ok:
            continue
        if section != current:
            print(f"\n{section}")
            current = section
        mark = "PASS" if ok else "FAIL"
        detail = "" if ok else f"   <-- recomputed {got}, paper says {want}"
        print(f"  [{mark}] {claim}{detail}")

    print("\n" + "=" * 66)
    print(f"  {n_pass} of {len(results)} published claims reproduced from the raw data")
    if n_fail:
        print(f"  {n_fail} FAILED")
    print("=" * 66)
    return 1 if n_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
