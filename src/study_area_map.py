# -*- coding: utf-8 -*-
"""
study_area_map.py — Figure 1: study area for the Colorado CDPHE PFAS review.
Shows HUC10 basins, the South Platte River basin (HUC4 1019) and its alluvial
aquifer, the mapped stream network, major Front Range cities, the approximate
Continental Divide, and the full PFAS sampling footprint.
"""
import os, sys, warnings, numpy as np, pandas as pd, geopandas as gpd
import matplotlib as mpl, matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, Patch
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pfas_common as P

mpl.rcParams.update({"font.family":"sans-serif","font.sans-serif":["Arial","DejaVu Sans"],
    "font.size":9,"axes.titlesize":10.5,"axes.titleweight":"bold","axes.labelsize":9.5,
    "figure.dpi":130,"savefig.dpi":400,"savefig.bbox":"tight"})
CO=dict(w=-109.06,e=-102.04,s=36.99,n=41.003)
C_RIV="#1f6fb4"; C_SP="#0b4f8a"; C_AQ="#f2c14e"; C_GW="#D55E00"; C_SW="#009E73"

print("loading layers ...")
huc=gpd.read_file(P.GDB_MAIN,layer="HUC10").to_crs(4326)
huc["h4"]=huc.HUC10.astype(str).str[:4]
sp_basin=huc[huc.h4=="1019"]
west=huc[huc.h4.str.startswith("14")]          # Colorado River side of the divide
splatte=gpd.read_file(P.GDB_PFAS,layer="South_Platte_River").to_crs(4326)
aq=gpd.read_file(P.GDB_PFAS,layer="ColoradoAlluvialAquifer").to_crs(4326)
aq_sp=aq[aq.River_Basin=="South Platte"]
try:
    streams=gpd.read_file(P.GDB_SWRF,layer="Source_Water_Route_Framework").to_crs(4326)
except Exception as e:
    streams=None; print("streams unavailable:",e)
lakes=gpd.read_file(P.LAKES_SHP).to_crs(4326)
lakes=lakes.cx[CO["w"]:CO["e"], CO["s"]:CO["n"]]
sw=pd.read_csv(os.path.join(P.CLEAN_DIR,"sw_clean.csv"))
gw=pd.read_csv(os.path.join(P.CLEAN_DIR,"gw_clean.csv"))

CITIES={"Denver":(-104.876,39.762,"right","center"),
        "Colorado Springs":(-104.760,38.868,"left","center"),
        "Fort Collins":(-105.066,40.548,"right","bottom"),
        "Greeley":(-104.771,40.415,"left","center"),
        "Boulder":(-105.252,40.024,"right","center"),
        "Pueblo":(-104.611,38.269,"left","center")}

fig,ax=plt.subplots(figsize=(9.4,6.6))
# basins
huc.plot(ax=ax,facecolor="#f7f7f5",edgecolor="0.86",lw=0.35,zorder=1)
sp_basin.plot(ax=ax,facecolor="#dbe9f6",edgecolor="none",zorder=2)
sp_basin.dissolve().boundary.plot(ax=ax,color=C_SP,lw=1.6,zorder=6)
# alluvial aquifer of the South Platte
aq_sp.plot(ax=ax,facecolor=C_AQ,edgecolor="none",alpha=0.85,zorder=3)
# hydrography
if streams is not None and len(streams):
    streams.plot(ax=ax,color=C_RIV,lw=0.28,alpha=0.5,zorder=4)
lakes.plot(ax=ax,facecolor="#bcd9ef",edgecolor="none",alpha=0.9,zorder=4)
splatte.plot(ax=ax,color=C_SP,lw=2.4,zorder=7)
# approximate Continental Divide = eastern edge of the Colorado-River basins
try:
    div=gpd.GeoSeries([west.geometry.union_all()],crs=4326).boundary
    div.plot(ax=ax,color="0.35",lw=1.1,linestyle="--",zorder=5)
    print("divide plotted")
except Exception as e:
    print("divide skipped:",e)
# sampling footprint
ax.scatter(gw.POINT_X,gw.POINT_Y,s=7,c=C_GW,alpha=0.55,lw=0,zorder=8)
ax.scatter(sw.POINT_X,sw.POINT_Y,s=13,c=C_SW,marker="^",alpha=0.75,lw=0,zorder=9)
# cities
for nm,(lo,la,ha,va) in CITIES.items():
    ax.plot(lo,la,marker="s",ms=4.2,color="0.12",zorder=11)
    ax.text(lo+(-0.08 if ha=="right" else 0.08),la,nm,fontsize=7.6,ha=ha,va=va,
            color="0.10",zorder=11,
            path_effects=None)
# annotations
ax.text(-105.9,40.75,"Continental\nDivide",fontsize=7.4,color="0.35",ha="center",style="italic",zorder=11)
ax.text(-103.45,39.95,"SOUTH PLATTE\nRIVER BASIN",fontsize=8.4,color=C_SP,ha="center",
        fontweight="bold",zorder=11)
ax.text(-103.15,38.15,"Great Plains",fontsize=7.6,color="0.45",ha="center",style="italic",zorder=11)
ax.text(-107.6,38.3,"Southern Rocky\nMountains",fontsize=7.6,color="0.45",ha="center",
        style="italic",zorder=11)
# state outline
ax.add_patch(Rectangle((CO["w"],CO["s"]),CO["e"]-CO["w"],CO["n"]-CO["s"],
                       fill=False,edgecolor="0.2",lw=1.5,zorder=12))
# scale bar (lower right, clear of the legend) + north arrow (pointing north)
lat0=37.20; km=150; deg=km/(111.32*np.cos(np.radians(39))); lon0=-102.35-deg
ax.plot([lon0,lon0+deg],[lat0,lat0],color="0.1",lw=2.6,solid_capstyle="butt",zorder=13)
ax.plot([lon0,lon0],[lat0,lat0+0.05],color="0.1",lw=1.2,zorder=13)
ax.plot([lon0+deg,lon0+deg],[lat0,lat0+0.05],color="0.1",lw=1.2,zorder=13)
ax.text(lon0+deg/2,lat0+0.09,f"{km} km",ha="center",va="bottom",fontsize=7.4,zorder=13)
# arrow tip at the TOP => points north
ax.annotate("",xy=(-102.55,38.05),xytext=(-102.55,37.62),xycoords="data",
            arrowprops=dict(arrowstyle="-|>",color="0.15",lw=1.7),zorder=13)
ax.text(-102.55,38.12,"N",ha="center",va="bottom",fontsize=10,fontweight="bold",zorder=13)

handles=[Patch(fc="#dbe9f6",ec=C_SP,lw=1.2,label="South Platte River basin (HUC4 1019)"),
         Patch(fc=C_AQ,ec="none",label="South Platte alluvial aquifer"),
         Line2D([0],[0],color=C_SP,lw=2.4,label="South Platte River main stem"),
         Line2D([0],[0],color=C_RIV,lw=0.9,alpha=0.7,label="Stream network"),
         Line2D([0],[0],color="0.35",lw=1.1,linestyle="--",label="Approx. Continental Divide"),
         Line2D([0],[0],marker="o",lw=0,mfc=C_GW,mec="none",ms=6,label="Groundwater sample (n = 1,547)"),
         Line2D([0],[0],marker="^",lw=0,mfc=C_SW,mec="none",ms=7,label="Surface-water sample (n = 325)"),
         Line2D([0],[0],marker="s",lw=0,mfc="0.12",mec="none",ms=6,label="Major city")]
ax.legend(handles=handles,loc="lower left",fontsize=7.2,framealpha=0.94,
          borderpad=0.6,labelspacing=0.42)
ax.set_xlim(CO["w"],CO["e"]); ax.set_ylim(CO["s"],CO["n"])
ax.set_aspect(1/np.cos(np.radians(39)))
ax.set_xlabel("Longitude (°)"); ax.set_ylabel("Latitude (°)")
ax.set_title("Study area: Colorado, the South Platte River basin, and the CDPHE PFAS sampling footprint",
             loc="left",fontsize=10)
ax.grid(True,color="0.93",lw=0.5,zorder=0)
fig.savefig(os.path.join(P.FIG_DIR,"fig1_study_area.png"))
fig.savefig(os.path.join(P.FIG_DIR,"fig1_study_area.pdf"))
plt.close(fig)
print("Saved fig1_study_area.png/.pdf")
