# -*- coding: utf-8 -*-
"""Build the Elsevier-style Word manuscript from the markdown draft + figures + CSV tables."""
import os, re
import pandas as pd
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

import pathlib
BASE = str(pathlib.Path(__file__).resolve().parents[1])
MD   = os.path.join(BASE, "PFAS_Colorado_Manuscript.md")
FIG  = os.path.join(BASE, "figures")
OUT  = os.path.join(BASE, "outputs")
DOCX = os.path.join(BASE, "PFAS_Colorado_Manuscript.docx")

doc = Document()
# base style
st = doc.styles['Normal']; st.font.name='Calibri'; st.font.size=Pt(11)
for s,sz in [('Heading 1',16),('Heading 2',13),('Heading 3',11.5),('Title',22)]:
    try:
        doc.styles[s].font.color.rgb=RGBColor(0,0,0)
    except Exception: pass

INLINE = re.compile(r'(\*\*.+?\*\*|\*.+?\*|`.+?`)')
def add_runs(p, text):
    text = text.replace('\\*','*')
    parts = INLINE.split(text)
    for part in parts:
        if not part: continue
        if part.startswith('**') and part.endswith('**'):
            r=p.add_run(part[2:-2]); r.bold=True
        elif part.startswith('`') and part.endswith('`'):
            r=p.add_run(part[1:-1]); r.font.name='Consolas'
        elif part.startswith('*') and part.endswith('*') and len(part)>2:
            r=p.add_run(part[1:-1]); r.italic=True
        else:
            p.add_run(part)

# ---- read markdown, split off Figures/Tables placeholder sections ----
raw = open(MD, encoding='utf-8').read()
body, _, _tail = raw.partition('\n## Figures')   # we rebuild Figures/Tables ourselves
lines = body.split('\n')

i=0
current_h1=None
while i < len(lines):
    ln = lines[i].rstrip()
    if ln.strip()=='---':
        i+=1; continue
    if ln.startswith('# '):
        p=doc.add_paragraph(ln[2:], style='Title'); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    elif ln.startswith('## '):
        current_h1=ln[3:].strip()
        doc.add_paragraph(current_h1, style='Heading 1')
    elif ln.startswith('### '):
        doc.add_paragraph(ln[4:], style='Heading 2')
    elif ln.startswith('#### '):
        doc.add_paragraph(ln[5:], style='Heading 3')
    elif re.match(r'^\d+\.\s', ln.strip()):
        p=doc.add_paragraph(style='List Number'); add_runs(p, re.sub(r'^\d+\.\s','',ln.strip()))
    elif ln.strip().startswith('- '):
        p=doc.add_paragraph(style='List Bullet'); add_runs(p, ln.strip()[2:])
    elif ln.strip()=='':
        pass
    elif current_h1=='References':
        # hanging-indent reference entry, 9.5pt
        p=doc.add_paragraph(); add_runs(p, ln.strip())
        pf=p.paragraph_format
        pf.left_indent=Inches(0.3); pf.first_line_indent=Inches(-0.3)
        pf.space_after=Pt(4)
        for r in p.runs: r.font.size=Pt(9.5)
    else:
        p=doc.add_paragraph(); add_runs(p, ln.strip())
    i+=1

# ============================ FIGURES ============================
doc.add_page_break()
doc.add_paragraph('Figures', style='Heading 1')
FIGS = [
 ('fig1_overview_map.png','Figure 1.','Statewide overview of PFAS occurrence in Colorado in two panels [(a) groundwater, (b) surface water]. Points are coloured by Sum(PFOS+PFOA) on a shared logarithmic scale (open circles = non-detect); HUC10 boundaries grey, South Platte River blue, major cities labelled; scale bar and north arrow shown.'),
 ('fig2_detection_freq.png','Figure 2.','Detection frequency (%) of the most frequently detected PFAS analytes, by medium.'),
 ('fig3_samples_per_year.png','Figure 3.','PFAS sampling effort over time (samples per year, stacked by medium), illustrating the post-2018 surge.'),
 ('fig4_single_vs_timeseries.png','Figure 4.','Single-visit versus repeat-monitoring locations by medium; percentage of single-visit locations annotated.'),
 ('fig5_seasonal_coverage.png','Figure 5.','Seasonal (monthly) distribution of sampling effort by medium; the spring snowmelt window (Mar-May) is shaded.'),
 ('fig6_distance_splatte.png','Figure 6.','Sum(PFOS+PFOA) concentration versus straight-line distance to the South Platte River (log scale), by medium.'),
 ('fig7_southplatte_zoom.png','Figure 7.','South Platte corridor (Denver metro to northeastern plains): points coloured by Sum(PFOS+PFOA) on a log scale, with the river main stem, lakes, city labels, and the Suncor, Rocky Mountain Arsenal, and DDPHE Roslyn Street hotspots annotated; scale bar and north arrow shown.'),
 ('fig8_boxplot_core.png','Figure 8.','Detected concentrations of the core PFAS (PFOS, PFOA, PFHxS, PFNA, PFBS) by medium (boxplots, log scale, detects only), with the 4 and 10 ng/L MCLs marked; extreme AFFF-impacted maxima (up to 7.6x10^5 ng/L) plot off-scale.'),
]
for fn,lab,cap in FIGS:
    path=os.path.join(FIG,fn)
    if os.path.exists(path):
        p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(path, width=Inches(5.6))
        cp=doc.add_paragraph()
        r=cp.add_run(lab+' '); r.bold=True
        cp.add_run(cap); cp.paragraph_format.space_after=Pt(14)

# ============================ TABLES ============================
def add_table(title_lab, caption, df, numfmt=None, maxrows=20):
    p=doc.add_paragraph()
    r=p.add_run(title_lab+' '); r.bold=True
    p.add_run(caption)
    df=df.head(maxrows).copy()
    t=doc.add_table(rows=1, cols=len(df.columns))
    t.style='Light Grid Accent 1'; t.alignment=WD_TABLE_ALIGNMENT.CENTER
    hdr=t.rows[0].cells
    for j,c in enumerate(df.columns):
        hdr[j].paragraphs[0].add_run(str(c)).bold=True
        hdr[j].paragraphs[0].runs[0].font.size=Pt(8)
    for _,row in df.iterrows():
        cells=t.add_row().cells
        for j,c in enumerate(df.columns):
            v=row[c]
            if isinstance(v,float) and pd.isna(v):
                s=''
            elif isinstance(v,float):
                s = f'{v:,.1f}' if abs(v)>=1000 else (f'{v:.2f}' if abs(v)<100 else f'{v:.1f}')
                if v==int(v) and abs(v)<10000: s=f'{int(v):,}'
            else:
                s=str(v)
            run=cells[j].paragraphs[0].add_run(s); run.font.size=Pt(8)
    doc.add_paragraph().paragraph_format.space_after=Pt(8)

doc.add_page_break()
doc.add_paragraph('Tables', style='Heading 1')

# Table 2 detection summary (top 12 each medium)
det=pd.read_csv(os.path.join(OUT,'02_detection_summary.csv'))
det_show=det[['Media','Analyte','N_analyzed','N_detect','Detection_freq_pct','Median_detect_ngL','Max_ngL']]
gw12=det_show[det_show.Media=='Groundwater'].sort_values('N_detect',ascending=False).head(12)
sw12=det_show[det_show.Media=='Surface Water'].sort_values('N_detect',ascending=False).head(12)
add_table('Table 2.','Per-analyte detection summary (top analytes by detections; concentrations in ng/L). Groundwater followed by surface water.',
          pd.concat([gw12,sw12]), maxrows=24)

# Table 3 distribution
d3=pd.read_csv(os.path.join(OUT,'02_sumPFOSPFOA_distribution.csv')).rename(columns={'Unnamed: 0':'Medium'})
add_table('Table 3.','Distribution of Sum(PFOS+PFOA) by medium (ng/L).', d3)

# Table 4 exceedances
d4=pd.read_csv(os.path.join(OUT,'02_mcl_exceedances.csv'))
add_table('Table 4.','Exceedance frequencies relative to the 2024 EPA NPDWR and the 2016 Lifetime Health Advisory.', d4, maxrows=20)

# Table 5 HUC10 hotspots
d5=pd.read_csv(os.path.join(OUT,'04_huc10_hotspots.csv'))[['Media','HUC10_Name','n_samples','median_sum','max_sum','n_exceed_2024']].head(12)
add_table('Table 5.','HUC10 sub-watershed hotspot ranking by maximum Sum(PFOS+PFOA) (ng/L).', d5, maxrows=12)

# Table 6 top sites
d6=pd.read_csv(os.path.join(OUT,'04_top_hotspot_sites.csv'))[['Media','Name_OR_Site','City','HUC10_Name','dist_SPlatte_km','Sum','PFOS','PFOA']].head(15)
d6=d6.rename(columns={'dist_SPlatte_km':'dist_SPlatte (km)','Sum':'Sum_PFOS_PFOA'})
add_table('Table 6.','Highest individual hotspot sites by Sum(PFOS+PFOA) (ng/L); distance to the South Platte River in km.', d6, maxrows=15)

# Table 7 single vs timeseries
d7=pd.read_csv(os.path.join(OUT,'03_single_vs_timeseries.csv'))
add_table('Table 7.','Single-visit versus time-series location statistics by medium.', d7)

# Table 8 season
d8=pd.read_csv(os.path.join(OUT,'03_season_coverage.csv'))
add_table('Table 8.','Seasonal sampling coverage by medium (number of samples).', d8)

doc.save(DOCX)
print('Saved', DOCX)
print('Paragraphs:', len(doc.paragraphs), '| Tables:', len(doc.tables))
