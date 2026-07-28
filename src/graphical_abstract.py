# -*- coding: utf-8 -*-
"""Graphical abstract for the Colorado PFAS manuscript (STOTEN format).
Left: Gi* hotspots over Colorado with the South Platte highlighted.
Right: the core message and the call to action."""
import os, numpy as np, pandas as pd, geopandas as gpd
import matplotlib as mpl, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, FancyBboxPatch
from matplotlib.lines import Line2D
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pfas_common as P
mpl.rcParams.update({"font.family":"sans-serif","font.sans-serif":["Arial","DejaVu Sans"],
                     "savefig.dpi":300,"savefig.bbox":"tight"})
CO=dict(w=-109.06,e=-102.04,s=36.99,n=41.003)

sites=pd.read_csv(os.path.join(P.OUT_DIR,"06_gistar_sites.csv"))
splatte=gpd.read_file(P.GDB_PFAS,layer="South_Platte_River").to_crs(4326)

fig=plt.figure(figsize=(13.3/2.54*1.6, 6.6/2.54*1.6))  # ~ STOTEN landscape
gs=fig.add_gridspec(1,2,width_ratios=[1.15,1.0],wspace=0.04)

# ---------- LEFT: map ----------
ax=fig.add_subplot(gs[0,0])
ax.add_patch(Rectangle((CO["w"],CO["s"]),CO["e"]-CO["w"],CO["n"]-CO["s"],fill=False,ec="0.35",lw=1.3))
# faint all sites
ax.scatter(sites.POINT_X,sites.POINT_Y,s=4,c="0.80",zorder=1)
splatte.plot(ax=ax,color="#1f6fb4",lw=2.2,zorder=2)
hot=sites[sites.Gi_class.isin(["Hot spot 95%","Hot spot 99%"])]
ax.scatter(hot.POINT_X,hot.POINT_Y,s=26,c="#b2182b",edgecolor="k",lw=0.2,alpha=0.9,zorder=4,
           label="Significant PFAS hot spot")
for nm,(lo,la,dx,dy,ha) in {
    "Denver":(-104.99,39.74,-0.1,0.06,"right"),
    "Colorado Springs":(-104.82,38.83,0.1,-0.05,"left")}.items():
    ax.plot(lo,la,marker="s",ms=4,color="0.15",zorder=6)
    ax.text(lo+dx,la+dy,nm,fontsize=8,ha=ha,color="0.1",zorder=6,fontweight="bold")
ax.text(-103.4,40.55,"South Platte R.",fontsize=8,color="#1f6fb4",fontweight="bold",ha="center")
ax.set_xlim(CO["w"],CO["e"]); ax.set_ylim(CO["s"],CO["n"])
ax.set_aspect(1/np.cos(np.radians(39)))
ax.set_xticks([]); ax.set_yticks([])
ax.set_title("PFAS hotspots in Colorado (CDPHE database)",fontsize=9.5,fontweight="bold",loc="center")
ax.legend(loc="lower left",fontsize=7.5,framealpha=0.92)

# ---------- RIGHT: message ----------
ax2=fig.add_subplot(gs[0,1]); ax2.axis("off"); ax2.set_xlim(0,1); ax2.set_ylim(0,1)
def chip(y,big,small,color):
    ax2.add_patch(FancyBboxPatch((0.03,y-0.085),0.94,0.15,boxstyle="round,pad=0.012,rounding_size=0.02",
                                 fc=color,ec="none",alpha=0.14,transform=ax2.transAxes))
    ax2.text(0.07,y+0.028,big,fontsize=15,fontweight="bold",color=color,va="center",transform=ax2.transAxes)
    ax2.text(0.07,y-0.045,small,fontsize=8.2,color="0.25",va="center",transform=ax2.transAxes)
ax2.text(0.5,0.95,"1,872 samples  ·  40 PFAS  ·  1975–2024",fontsize=9.5,fontweight="bold",
         ha="center",color="0.15",transform=ax2.transAxes)
chip(0.78,">50%","of groundwater samples exceed the 2024 EPA PFOA/PFOS limit","#b2182b")
chip(0.58,"96%","of monitoring sites were sampled on only ONE date","#e08214")
chip(0.38,"77%","of surface-water hot spots lie on the South Platte corridor","#1f6fb4")
# arrow to call-to-action
ax2.annotate("",xy=(0.5,0.145),xytext=(0.5,0.235),xycoords="axes fraction",
             arrowprops=dict(arrowstyle="-|>",color="#2a7d2a",lw=2.4))
ax2.add_patch(FancyBboxPatch((0.03,0.01),0.94,0.12,boxstyle="round,pad=0.012,rounding_size=0.02",
                             fc="#2a7d2a",ec="none",alpha=0.16,transform=ax2.transAxes))
ax2.text(0.5,0.07,"Multi-season sampling of the\nSouth Platte River Basin is needed",
         fontsize=10.5,fontweight="bold",ha="center",va="center",color="#1d5c1d",transform=ax2.transAxes)

fig.savefig(os.path.join(P.FIG_DIR,"graphical_abstract.png"))
fig.savefig(os.path.join(P.FIG_DIR,"graphical_abstract.pdf"))
plt.close(fig)
print("Saved graphical_abstract.png/.pdf")
