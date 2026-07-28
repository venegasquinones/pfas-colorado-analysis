# -*- coding: utf-8 -*-
"""
hotspot_gistar.py — Getis-Ord Gi* local hotspot analysis of Sum(PFOS+PFOA)
for the Colorado CDPHE PFAS database (site-aggregated). Produces:
  * outputs/06_gistar_sites.csv  (per-site Gi* z, p, classification)
  * outputs/06_gistar_summary.csv
  * figures/fig9_gistar_hotspots.png / .pdf
Method: unique locations (5-dp coordinate key); Gi* on log10(max Sum+1);
k-nearest-neighbour weights (k=8), 999 conditional permutations.
"""
import os, warnings, numpy as np, pandas as pd, geopandas as gpd
import matplotlib as mpl, matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import libpysal, esda
warnings.filterwarnings("ignore")
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pfas_common as P
from config import require

mpl.rcParams.update({"font.family":"sans-serif","font.sans-serif":["Arial","DejaVu Sans"],
    "font.size":9,"axes.titlesize":10,"axes.titleweight":"bold","axes.labelsize":9.5,
    "figure.dpi":130,"savefig.dpi":400,"savefig.bbox":"tight"})
CO = dict(w=-109.06,e=-102.04,s=36.99,n=41.003)
CITIES = {"Denver":(-104.876,39.762,"right"),"Colorado Springs":(-104.760,38.868,"left"),
          "Fort Collins":(-105.066,40.548,"right"),"Greeley":(-104.771,40.415,"left"),
          "Pueblo":(-104.611,38.269,"left"),"Boulder":(-105.252,40.024,"right")}

def site_key(d):
    x=pd.to_numeric(d.POINT_X,errors="coerce").round(5)
    y=pd.to_numeric(d.POINT_Y,errors="coerce").round(5)
    return x.astype("string")+"_"+y.astype("string")

def aggregate_sites(d):
    d=d.dropna(subset=["POINT_X","POINT_Y"]).copy()
    d["site"]=site_key(d); d["Sum"]=pd.to_numeric(d.Sum_PFOS_PFOA,errors="coerce")
    g=d.groupby("site").agg(POINT_X=("POINT_X","first"),POINT_Y=("POINT_Y","first"),
        Sum_max=("Sum","max"),Sum_med=("Sum","median"),n=("Sum","size"),
        City=("City","first") if "City" in d.columns else ("Sum","size"),
        HUC10_Name=("HUC10_Name","first") if "HUC10_Name" in d.columns else ("Sum","size"),
        dist=("dist_SPlatte_km","min") if "dist_SPlatte_km" in d.columns else ("Sum","min")).reset_index()
    return g

def gistar(sites, k=8, perms=999, seed=12345):
    g=gpd.GeoDataFrame(sites,geometry=gpd.points_from_xy(sites.POINT_X,sites.POINT_Y),crs=4326).to_crs(P.CRS_PROJ)
    y=np.log10(sites.Sum_max.fillna(0).clip(lower=0)+1.0).values
    w=libpysal.weights.KNN.from_dataframe(g,k=k)
    w.transform="R"
    np.random.seed(seed)
    lg=esda.G_Local(y,w,transform="R",permutations=perms,star=True,seed=seed)
    out=sites.copy()
    out["Gi_z"]=lg.Zs; out["Gi_p"]=lg.p_sim
    def classify(z,p):
        if p>=0.10: return "Not significant"
        tier="90%" if p<0.10 else ""
        if p<0.01: tier="99%"
        elif p<0.05: tier="95%"
        else: tier="90%"
        return ("Hot spot "+tier) if z>0 else ("Cold spot "+tier)
    out["Gi_class"]=[classify(z,p) for z,p in zip(out.Gi_z,out.Gi_p)]
    return out

def run(media_key, media_name):
    d=pd.read_csv(os.path.join(P.CLEAN_DIR, f"{media_key}_geo_attr.csv"))
    sites=aggregate_sites(d)
    res=gistar(sites)
    res["Media"]=media_name
    return res



def main():
    print("Running Gi* for groundwater and surface water ...")
    gw=run("gw","Groundwater"); sw=run("sw","Surface Water")
    allres=pd.concat([gw,sw],ignore_index=True)
    allres.to_csv(os.path.join(P.OUT_DIR,"06_gistar_sites.csv"),index=False)

    # ---- summary ----
    rows=[]
    for name,r in [("Groundwater",gw),("Surface Water",sw)]:
        hot=r[r.Gi_class.str.startswith("Hot")]
        hot95=r[r.Gi_class.isin(["Hot spot 95%","Hot spot 99%"])]
        inSP=hot95[(hot95.dist<=5) | (hot95.HUC10_Name.astype("string").str.lower().str.contains("platte",na=False))]
        rows.append(dict(Media=name,N_sites=len(r),
            Hot_90plus=int((r.Gi_class.str.startswith("Hot")).sum()),
            Hot_95plus=int(len(hot95)),
            Hot_99=int((r.Gi_class=="Hot spot 99%").sum()),
            Cold_95plus=int(r.Gi_class.isin(["Cold spot 95%","Cold spot 99%"]).sum()),
            Hot95_in_SouthPlatte=int(len(inSP)),
            Pct_hot95_in_SP=round(100*len(inSP)/max(len(hot95),1),1)))
    summ=pd.DataFrame(rows); summ.to_csv(os.path.join(P.OUT_DIR,"06_gistar_summary.csv"),index=False)
    print(summ.to_string(index=False))

    # top hot-spot sites (GW, 99%)
    top=gw[gw.Gi_class=="Hot spot 99%"].sort_values("Gi_z",ascending=False)
    cols=[c for c in ["City","HUC10_Name","dist","Sum_max","Gi_z","Gi_p"] if c in top.columns]
    top[cols].head(15).to_csv(os.path.join(P.OUT_DIR,"06_gistar_top_hot.csv"),index=False)

    # ---- Figure 9 ----
    COLORS={"Hot spot 99%":"#b2182b","Hot spot 95%":"#ef8a62","Hot spot 90%":"#fddbc7",
            "Not significant":"#dcdcdc","Cold spot 90%":"#d1e5f0","Cold spot 95%":"#67a9cf",
            "Cold spot 99%":"#2166ac"}
    ORDER=["Hot spot 99%","Hot spot 95%","Hot spot 90%","Not significant",
           "Cold spot 90%","Cold spot 95%","Cold spot 99%"]
    fig,axes=plt.subplots(1,2,figsize=(11.4,6.2),constrained_layout=True)
    splatte=gpd.read_file(require(P.GDB_PFAS, "Figure 7 Gi* map: South Platte main stem"),layer="South_Platte_River").to_crs(4326)
    for ax,r,title in [(axes[0],gw,"(a) Groundwater"),(axes[1],sw,"(b) Surface water")]:
        ax.add_patch(Rectangle((CO["w"],CO["s"]),CO["e"]-CO["w"],CO["n"]-CO["s"],fill=False,ec="0.25",lw=1.4))
        splatte.plot(ax=ax,color="#1f6fb4",lw=1.6,zorder=2)
        for cls in ORDER:
            sub=r[r.Gi_class==cls]
            if len(sub):
                z=6 if "99" in cls else (5 if "95" in cls else 3)
                ax.scatter(sub.POINT_X,sub.POINT_Y,s=(30 if "Hot" in cls else 14),
                           c=COLORS[cls],edgecolor="k" if "Hot" in cls else "none",
                           lw=0.2,alpha=0.9,zorder=z)
        for nm,(lo,la,ha) in CITIES.items():
            ax.plot(lo,la,marker="s",ms=3,color="0.2",zorder=7)
            ax.text(lo+(-0.06 if ha=="right" else 0.06),la,nm,fontsize=6.8,ha=ha,va="center",color="0.15",zorder=7)
        ax.set_xlim(CO["w"],CO["e"]); ax.set_ylim(CO["s"],CO["n"])
        ax.set_aspect(1/np.cos(np.radians(39))); ax.set_title(title,loc="left")
        ax.set_xlabel("Longitude (°)"); ax.grid(True,color="0.93",lw=0.5)
    axes[0].set_ylabel("Latitude (°)")
    handles=[Line2D([0],[0],marker="o",lw=0,mfc=COLORS[c],mec="k" if "Hot" in c else "none",ms=8,label=c) for c in ORDER]
    handles.append(Line2D([0],[0],color="#1f6fb4",lw=2,label="South Platte River"))
    axes[1].legend(handles=handles,loc="lower left",fontsize=7,framealpha=0.9)
    fig.suptitle("Getis-Ord Gi* hotspots of Sum(PFOS+PFOA) in the Colorado PFAS database",fontsize=12,fontweight="bold")
    fig.savefig(os.path.join(P.FIG_DIR,"fig9_gistar_hotspots.png"))
    fig.savefig(os.path.join(P.FIG_DIR,"fig9_gistar_hotspots.pdf"))
    plt.close(fig)
    print("Saved fig9 + outputs.")


if __name__ == "__main__":
    main()
