# -*- coding: utf-8 -*-
"""
figures_pro.py  —  Publication-grade (Elsevier / Science of the Total Environment)
figure set for the Colorado CDPHE PFAS database manuscript.

Design principles:
  * Colourblind-safe palette (Okabe-Ito derived): Groundwater = vermillion, Surface
    water = bluish-green, South Platte River = blue.
  * Consistent sans-serif typography, minimal chartjunk, de-spined axes.
  * Maps carry a Colorado state outline, scale bar, north arrow, and city labels.
  * Concentrations shown on a perceptually-uniform log colour scale where mapped.
Outputs overwrite figures/figN_*.png at 400 dpi (+ a .pdf vector copy).
"""
import os, warnings, calendar
import numpy as np, pandas as pd
import geopandas as gpd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, FancyArrow
import matplotlib.ticker as mticker
import seaborn as sns
warnings.filterwarnings("ignore")
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pfas_common as P

# --------------------------------------------------------------------------- #
# Global style
# --------------------------------------------------------------------------- #
mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold",
    "axes.labelsize": 9.5, "legend.fontsize": 8.5, "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5, "axes.linewidth": 0.8,
    "axes.grid": True, "grid.color": "0.90", "grid.linewidth": 0.6,
    "axes.axisbelow": True, "figure.dpi": 130, "savefig.dpi": 400,
    "savefig.bbox": "tight", "mathtext.default": "regular",
})
C_GW, C_SW, C_RIV = "#D55E00", "#009E73", "#0072B2"
C_GRID, C_STATE = "0.82", "0.25"
CMAP = "viridis"
FIG = P.FIG_DIR

# Colorado is (very nearly) a rectangle — accurate, clean state outline.
CO = dict(w=-109.06, e=-102.04, s=36.99, n=41.003)
CITIES = {  # label: (lon, lat, ha, va)
    "Denver": (-104.876, 39.762, "right", "center"),
    "Colorado Springs": (-104.760, 38.868, "left", "center"),
    "Fort Collins": (-105.066, 40.548, "right", "bottom"),
    "Greeley": (-104.771, 40.415, "left", "center"),
    "Boulder": (-105.252, 40.024, "right", "center"),
    "Pueblo": (-104.611, 38.269, "left", "center"),
}

def despine(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

def north_arrow(ax, x=0.06, y=0.92):
    ax.annotate("N", xy=(x, y - 0.06), xytext=(x, y), xycoords="axes fraction",
                ha="center", va="center", fontsize=10, fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color="0.15", lw=1.6))

def scale_bar(ax, lon0, lat0, km=100, lat_ref=39.0):
    """Draw a simple km scale bar in geographic axes."""
    deg = km / (111.32 * np.cos(np.radians(lat_ref)))  # km -> deg lon
    ax.plot([lon0, lon0 + deg], [lat0, lat0], color="0.1", lw=2.4, solid_capstyle="butt")
    ax.plot([lon0, lon0], [lat0, lat0 + 0.04], color="0.1", lw=1.2)
    ax.plot([lon0 + deg, lon0 + deg], [lat0, lat0 + 0.04], color="0.1", lw=1.2)
    ax.text(lon0 + deg / 2, lat0 + 0.07, f"{km} km", ha="center", va="bottom", fontsize=7.5)

# --------------------------------------------------------------------------- #
# Load data
# --------------------------------------------------------------------------- #
sw = pd.read_csv(os.path.join(P.CLEAN_DIR, "sw_geo_attr.csv"), parse_dates=["Sample_Date"])
gw = pd.read_csv(os.path.join(P.CLEAN_DIR, "gw_geo_attr.csv"), parse_dates=["Sample_Date"])
det = pd.read_csv(os.path.join(P.OUT_DIR, "02_detection_summary.csv"))
yr  = pd.read_csv(os.path.join(P.OUT_DIR, "03_samples_per_year.csv"))
rep = pd.read_csv(os.path.join(P.OUT_DIR, "03_single_vs_timeseries.csv"))
mon = pd.read_csv(os.path.join(P.OUT_DIR, "03_month_coverage.csv"), index_col=0)

def gdf(d):
    d = d.dropna(subset=["POINT_X", "POINT_Y"]).copy()
    return gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d.POINT_X, d.POINT_Y), crs=4326)
gsw, ggw = gdf(sw), gdf(gw)

splatte = gpd.read_file(P.GDB_PFAS, layer="South_Platte_River").to_crs(4326)
try:
    lakes = gpd.read_file(P.LAKES_SHP).to_crs(4326)
    lakes = lakes.cx[CO["w"]:CO["e"], CO["s"]:CO["n"]]
except Exception:
    lakes = None

def base_map(ax, extent=None, label_cities=True, lakes_on=True):
    if extent is None:
        extent = (CO["w"], CO["e"], CO["s"], CO["n"])
    ax.add_patch(Rectangle((CO["w"], CO["s"]), CO["e"]-CO["w"], CO["n"]-CO["s"],
                           fill=False, edgecolor=C_STATE, lw=1.4, zorder=2))
    if lakes_on and lakes is not None and len(lakes):
        lakes.plot(ax=ax, color="#cfe3f2", edgecolor="none", zorder=1, alpha=0.8)
    splatte.plot(ax=ax, color=C_RIV, lw=2.0, zorder=3)
    if label_cities:
        for name, (lo, la, ha, va) in CITIES.items():
            if extent[0] <= lo <= extent[1] and extent[2] <= la <= extent[3]:
                ax.plot(lo, la, marker="s", ms=3.2, color="0.2", zorder=6)
                dx = -0.06 if ha == "right" else 0.06
                ax.text(lo+dx, la, name, fontsize=7.2, ha=ha, va=va, color="0.15", zorder=6)
    ax.set_xlim(extent[0], extent[1]); ax.set_ylim(extent[2], extent[3])
    ax.set_xlabel("Longitude (°)"); ax.set_ylabel("Latitude (°)")
    ax.set_aspect(1/np.cos(np.radians((extent[2]+extent[3])/2)))
    ax.grid(True, color="0.93", lw=0.5)

def conc(g):
    return pd.to_numeric(g.Sum_PFOS_PFOA, errors="coerce").fillna(0).clip(lower=0)

# =========================================================================== #
# FIG 1 — Statewide two-panel concentration map (GW | SW)
# =========================================================================== #
def fig1():
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 6.2), constrained_layout=True)
    norm = LogNorm(vmin=1, vmax=1e6)
    panels = [(axes[0], ggw, "(a) Groundwater"), (axes[1], gsw, "(b) Surface water")]
    for ax, g, title in panels:
        base_map(ax)
        v = conc(g).replace(0, np.nan)
        nd = g[conc(g) == 0]
        ax.scatter(nd.POINT_X, nd.POINT_Y, s=7, facecolor="none", edgecolor="0.6",
                   lw=0.4, zorder=4, label="Non-detect / 0")
        sc = ax.scatter(g.POINT_X, g.POINT_Y, c=v, s=24, cmap=CMAP, norm=norm,
                        edgecolor="k", lw=0.2, alpha=0.9, zorder=5)
        ax.set_title(title, loc="left")
        scale_bar(ax, CO["w"]+0.4, CO["s"]+0.35, 150)
    north_arrow(axes[0])
    cb = fig.colorbar(sc, ax=axes, shrink=0.72, pad=0.012, location="right",
                      extend="both")
    cb.set_label("Sum(PFOS + PFOA)  (ng L$^{-1}$, log scale)")
    river_handle = Line2D([0],[0], color=C_RIV, lw=2, label="South Platte River")
    nd_handle = Line2D([0],[0], marker="o", color="0.6", lw=0, mfc="none",
                       label="Non-detect (0 ng L$^{-1}$)")
    axes[0].legend(handles=[river_handle, nd_handle], loc="lower left",
                   frameon=True, framealpha=0.9, fontsize=7.5)
    fig.suptitle("PFAS occurrence across Colorado in the CDPHE database",
                 fontsize=12, fontweight="bold")
    save(fig, "fig1_overview_map")

# =========================================================================== #
# FIG 2 — Detection frequency (grouped horizontal bars)
# =========================================================================== #
def fig2():
    top = (det.sort_values("N_detect", ascending=False)
              .drop_duplicates("Analyte").head(15).Analyte.tolist())
    piv = det[det.Analyte.isin(top)].pivot_table(index="Analyte", columns="Media",
            values="Detection_freq_pct").reindex(top)
    fig, ax = plt.subplots(figsize=(8.2, 6.4))
    y = np.arange(len(top)); h = 0.4
    gwv = piv.get("Groundwater"); swv = piv.get("Surface Water")
    ax.barh(y - h/2, gwv, h, color=C_GW, label="Groundwater", zorder=3)
    ax.barh(y + h/2, swv, h, color=C_SW, label="Surface water", zorder=3)
    for yi, val in zip(y - h/2, gwv):
        if pd.notna(val): ax.text(val+1, yi, f"{val:.0f}", va="center", fontsize=7)
    for yi, val in zip(y + h/2, swv):
        if pd.notna(val): ax.text(val+1, yi, f"{val:.0f}", va="center", fontsize=7)
    ax.set_yticks(y); ax.set_yticklabels(top); ax.invert_yaxis()
    ax.set_xlabel("Detection frequency (% of analysed samples)")
    ax.set_xlim(0, 100); despine(ax); ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", frameon=False)
    ax.set_title("Detection frequency of the most prevalent PFAS, by medium", loc="left")
    save(fig, "fig2_detection_freq")

# =========================================================================== #
# FIG 3 — Sampling effort over time (stacked bars) with regulatory milestones
# =========================================================================== #
def fig3():
    d = yr[yr.Year >= 2009].set_index("Year")
    fig, ax = plt.subplots(figsize=(9.2, 5.0))
    ax.bar(d.index, d["Groundwater"], color=C_GW, label="Groundwater", zorder=3)
    ax.bar(d.index, d["Surface Water"], bottom=d["Groundwater"], color=C_SW,
           label="Surface water", zorder=3)
    for x, lab in [(2016, "2016\nEPA LHA 70"), (2022, "2022\ninterim HA"),
                   (2024, "2024\nEPA MCLs")]:
        if x in d.index or x <= d.index.max():
            ax.axvline(x, color="0.45", ls="--", lw=0.9, zorder=2)
            ax.text(x, ax.get_ylim()[1]*0.96, lab, fontsize=6.8, ha="center",
                    va="top", color="0.3")
    ax.set_ylabel("Number of samples"); ax.set_xlabel("Year")
    despine(ax); ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", frameon=False)
    ax.set_title("PFAS sampling effort over time (records with a reported date)",
                 loc="left")
    note = (f"Note: a small number of legacy records (earliest {int(yr.Year.min())}) "
            "predate 2009 and are omitted for clarity.")
    ax.text(0.0, -0.18, note, transform=ax.transAxes, fontsize=6.8, color="0.4")
    save(fig, "fig3_samples_per_year")

# =========================================================================== #
# FIG 4 — Single-visit vs repeat monitoring (proportional stacked)
# =========================================================================== #
def fig4():
    fig, ax = plt.subplots(figsize=(7.0, 5.0))
    media = rep.Media.tolist(); x = np.arange(len(media)); w = 0.55
    single = rep["Sites_single_visit"].values
    repeat = rep["Sites_timeseries(>=2)"].values
    ax.bar(x, single, w, color="#E8A33D", label="Sampled once", zorder=3)
    ax.bar(x, repeat, w, bottom=single, color="#264653",
           label="Repeat (≥2 dates)", zorder=3)
    for i in range(len(media)):
        ax.text(i, single[i]/2, f"{single[i]}\n({rep['Pct_single_visit'][i]:.1f}%)",
                ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
        ax.text(i, single[i]+repeat[i]+8, f"{repeat[i]} repeat",
                ha="center", va="bottom", fontsize=8, color="0.2")
    ax.set_xticks(x); ax.set_xticklabels(media)
    ax.set_ylabel("Number of unique monitoring locations")
    despine(ax); ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right", frameon=False)
    ax.set_title("The single-measurement problem: most sites are visited only once",
                 loc="left")
    save(fig, "fig4_single_vs_timeseries")

# =========================================================================== #
# FIG 5 — Seasonal coverage (monthly grouped bars, snowmelt shaded)
# =========================================================================== #
def fig5():
    m = mon.T.copy(); m.index = m.index.astype(float).astype(int)
    m = m.reindex(range(1, 13)).fillna(0)
    fig, ax = plt.subplots(figsize=(9.2, 5.0))
    x = np.arange(1, 13); w = 0.4
    ax.axvspan(2.5, 5.5, color=C_RIV, alpha=0.07, zorder=0)
    ax.bar(x - w/2, m.get("Groundwater", 0), w, color=C_GW, label="Groundwater", zorder=3)
    ax.bar(x + w/2, m.get("Surface Water", 0), w, color=C_SW, label="Surface water", zorder=3)
    ax.text(4, 0.97, "spring snowmelt window", transform=ax.get_xaxis_transform(),
            ha="center", va="top", color=C_RIV, fontsize=7.5, style="italic")
    win = int(m.loc[[12, 1, 2], "Surface Water"].sum()) if "Surface Water" in m else 0
    ax.text(1, 0.55, f"only {win} winter\nSW samples", transform=ax.get_xaxis_transform(),
            ha="left", va="center", color=C_SW, fontsize=7)
    ax.set_xticks(x); ax.set_xticklabels([calendar.month_abbr[i] for i in range(1, 13)])
    ax.set_ylabel("Number of samples"); ax.set_xlabel("Month")
    despine(ax); ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right", frameon=False)
    ax.set_title("Seasonal distribution of PFAS sampling", loc="left")
    save(fig, "fig5_seasonal_coverage")

# =========================================================================== #
# FIG 6 — Concentration vs distance to South Platte (log y)
# =========================================================================== #
def fig6():
    fig, ax = plt.subplots(figsize=(8.6, 5.4))
    for g, c, l in [(ggw, C_GW, "Groundwater"), (gsw, C_SW, "Surface water")]:
        d = g.copy(); d["v"] = conc(g).clip(lower=0.5)
        ax.scatter(d.dist_SPlatte_km, d.v, s=20, c=c, alpha=0.45, edgecolor="none",
                   label=l, zorder=3)
    ax.axhline(8, ls="--", color="0.25", lw=1.0, zorder=2)
    ax.text(ax.get_xlim()[1], 9, "combined PFOS+PFOA MCL sum (8 ng L$^{-1}$)",
            ha="right", va="bottom", fontsize=7.5, color="0.25")
    ax.axvspan(0, 5, color=C_RIV, alpha=0.06, zorder=0)
    ax.text(2.5, ax.get_ylim()[1] if False else 3e5, "≤5 km\ncorridor", fontsize=7,
            color=C_RIV, ha="center", va="top")
    ax.set_yscale("log"); ax.set_xlabel("Distance to South Platte River main stem (km)")
    ax.set_ylabel("Sum(PFOS + PFOA)  (ng L$^{-1}$, log)")
    despine(ax); ax.legend(loc="upper right", frameon=False)
    ax.set_title("PFAS concentration vs. proximity to the South Platte River", loc="left")
    save(fig, "fig6_distance_splatte")

# =========================================================================== #
# FIG 7 — South Platte corridor zoom with labelled hotspots
# =========================================================================== #
def fig7():
    ext = (-105.45, -103.55, 39.30, 40.95)
    fig, ax = plt.subplots(figsize=(7.6, 7.6))
    base_map(ax, extent=ext, label_cities=True)
    norm = LogNorm(vmin=1, vmax=1e5)
    for g in (ggw, gsw):
        sub = g[(g.POINT_X.between(ext[0], ext[1])) & (g.POINT_Y.between(ext[2], ext[3]))]
        v = conc(sub).replace(0, np.nan)
        nd = sub[conc(sub) == 0]
        ax.scatter(nd.POINT_X, nd.POINT_Y, s=10, facecolor="none", edgecolor="0.6",
                   lw=0.4, zorder=4)
        sc = ax.scatter(sub.POINT_X, sub.POINT_Y, c=v, s=42, cmap=CMAP, norm=norm,
                        edgecolor="k", lw=0.25, alpha=0.9, zorder=5)
    hot = {"Suncor refinery": (-104.842, 39.864, 9, 6),
           "Rocky Mtn Arsenal": (-104.85, 39.83, 9, -18),
           "DDPHE Roslyn St": (-104.90, 39.78, -9, 8)}
    for name, (lo, la, dx, dy) in hot.items():
        ax.annotate(name, xy=(lo, la), xytext=(lo+dx*0.012, la+dy*0.012),
                    fontsize=7, fontweight="bold", color="#7a0010",
                    arrowprops=dict(arrowstyle="->", color="#7a0010", lw=0.8), zorder=7)
    scale_bar(ax, ext[0]+0.1, ext[2]+0.08, 25)
    north_arrow(ax)
    cb = fig.colorbar(sc, ax=ax, shrink=0.7, pad=0.02, extend="both")
    cb.set_label("Sum(PFOS + PFOA)  (ng L$^{-1}$, log)")
    ax.set_title("South Platte corridor: PFAS hotspots, Denver metro → plains", loc="left")
    save(fig, "fig7_southplatte_zoom")

# =========================================================================== #
# FIG 8 — Core PFAS concentration distributions by medium (box + strip)
# =========================================================================== #
def fig8():
    core = ["PFOS", "PFOA", "PFHxS", "PFNA", "PFBS"]
    recs = []
    for g, med in [(ggw, "Groundwater"), (gsw, "Surface water")]:
        for a in core:
            if a in g.columns:
                v = pd.to_numeric(g[a], errors="coerce"); v = v[v > 0]
                for val in v: recs.append({"Analyte": a, "Media": med, "C": val})
    bx = pd.DataFrame(recs)
    fig, ax = plt.subplots(figsize=(9.2, 5.4))
    pal = {"Groundwater": C_GW, "Surface water": C_SW}
    sns.boxplot(data=bx, x="Analyte", y="C", hue="Media", ax=ax, palette=pal,
                fliersize=0, linewidth=0.9, width=0.7, order=core)
    for mcl, lab in [(4, "PFOS/PFOA MCL = 4"), (10, "PFHxS/PFNA MCL = 10")]:
        ax.axhline(mcl, ls="--", lw=0.8, color="0.35")
    ax.text(4.45, 4, "4 ng L$^{-1}$", fontsize=6.8, color="0.35", va="bottom")
    ax.text(4.45, 10, "10 ng L$^{-1}$", fontsize=6.8, color="0.35", va="bottom")
    ax.set_yscale("log"); ax.set_ylim(3e-3, 3e3); ax.set_xlabel("")
    ax.text(0.0, 1.015, "Site maxima reach 7.6×10$^{5}$ (PFOS, SW) and 1.9×10$^{5}$ "
            "ng L$^{-1}$ (PFOA, GW), off-scale.", transform=ax.transAxes,
            fontsize=6.8, color="0.4")
    ax.set_ylabel("Detected concentration (ng L$^{-1}$, log)")
    despine(ax); ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right", frameon=False, title=None)
    ax.set_title("Detected concentrations of core PFAS by medium (detects only)", loc="left")
    save(fig, "fig8_boxplot_core")

# --------------------------------------------------------------------------- #
def save(fig, name):
    fig.savefig(os.path.join(FIG, name + ".png"))
    fig.savefig(os.path.join(FIG, name + ".pdf"))
    plt.close(fig)
    print("saved", name)

if __name__ == "__main__":
    fig1(); fig2(); fig3(); fig4(); fig5(); fig6(); fig7(); fig8()
    print("ALL PRO FIGURES DONE")
