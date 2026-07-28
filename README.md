# A statewide review of the Colorado PFAS monitoring database

Code and data for the manuscript:

> Venegas-Quiñones, H.L., Garcia-Chevesich, P.A., Guillen, M., González, E., Ticona, J.,
> Díaz, J., Zea, J., Alejo, F. and McCray, J.E. *A statewide review of the Colorado PFAS
> monitoring database: spatial hotspots, temporal sparsity, and the case for systematic
> sampling of the South Platte River Basin.*

This repository reproduces every number, table and figure in that paper from the raw
Colorado Department of Public Health and Environment (CDPHE) PFAS tables.

---

## Quick start

```bash
git clone https://github.com/venegasquinones/pfas-colorado-analysis.git
```

```bash
cd pfas-colorado-analysis && conda env create -f environment.yml && conda activate pfas-colorado
```

```bash
python verify_claims.py
```

That last command recomputes all 83 headline numbers reported in the manuscript directly
from the raw tables and checks each against the published value. It needs no GIS data and
takes a few seconds. Expected output:

```
==================================================================
  83 of 83 published claims reproduced from the raw data
==================================================================
```

To regenerate the derived tables and figures rather than just check them:

```bash
python run_all.py
```

---

## What is in here

| Path | Contents |
|---|---|
| `data/raw/` | The two source tables: 1 547 groundwater and 325 surface-water records (0.9 MB, public CDPHE data) |
| `data/gis/` | Empty. The 287 MB of ArcGIS layers go here; see [data/README.md](data/README.md) |
| `src/` | `config.py` (paths), `pfas_common.py` (cleaning, thresholds, statistics), figure and Gi\* modules |
| `notebooks/` | The five analysis notebooks, in execution order |
| `outputs/` | Derived summary tables as published, so you can diff your run against ours |
| `figures/` | The published figures at 400 dpi |
| `tools/` | Manuscript-production utilities (reference formatting, .docx build). Not part of the analysis |
| `docs/` | [reproducibility.md](docs/reproducibility.md): seeds, version sensitivities, known caveats |
| `verify_claims.py` | Independent recomputation of every published number |
| `run_all.py` | Runs the whole pipeline in order |

---

## Reproducing the results

### Tabular results (no extra downloads)

Everything in Sections 3.1, 3.2, 3.3, 3.5 and 3.6 of the paper, which covers Tables 1 to 4
and Figures 2, 5 and 6, comes from the two `.xls` tables in `data/raw/`. Run:

```bash
python run_all.py --tabular
```

### Spatial results (needs the GIS layers)

Sections 3.4, 3.7 and 3.8, covering Table 5 and Figures 1, 3, 4 and 7, additionally need
four GIS datasets totalling roughly 287 MB. They are too large to distribute here and are
third-party products. [data/README.md](data/README.md) says what each one is, where to get
it and where to put it. Once they are in `data/gis/`, `python run_all.py` runs everything.

Stages that need missing layers are skipped with an explicit message rather than failing
part-way, so the tabular half always reproduces.

### Execution order

| # | Step | Produces |
|---|---|---|
| 1 | `notebooks/01_data_audit_and_cleaning.ipynb` | `data_clean/`, `outputs/01_provenance.csv` |
| 2 | `notebooks/02_summary_statistics.ipynb` | `outputs/02_*.csv` (Tables 1, 2, S2) |
| 3 | `notebooks/03_temporal_analysis.ipynb` | `outputs/03_*.csv` (Tables 3, 4) |
| 4 | `notebooks/04_spatial_analysis_hotspots.ipynb` | `outputs/04_*.csv` (Tables S3, S4) |
| 5 | `src/hotspot_gistar.py` | `outputs/06_*.csv`, Figure 7 (Table 5) |
| 6 | `notebooks/05_publication_figures.ipynb` | Figures 2 to 6, S1 to S3 |
| 7 | `src/study_area_map.py` | Figure 1 |

Steps 2 and 3 depend on step 1. Steps 5 and 6 depend on step 4.

---

## Method summary

The database integrates 1 872 records covering up to 40 PFAS analytes: 1 547 groundwater
samples (2008 to 2024) and 325 surface-water samples (1975 to 2023).

- **Unit harmonization.** All concentrations are expressed in ng L⁻¹. One groundwater
  record reported in mg L⁻¹ is rescaled by 10⁶. `verify_claims.py` asserts that exactly one
  record needs this, because an unconverted value would be a million-fold error capable of
  dominating any hotspot ranking.
- **Detection definition.** Non-detects are stored as zeros without method reporting limits,
  so a detection is a reported concentration strictly greater than zero and all descriptive
  statistics are detect-only.
- **Screening benchmarks.** The 2024 EPA NPDWR (PFOA and PFOS 4 ng L⁻¹; PFHxS, PFNA and
  GenX 10 ng L⁻¹; Hazard Index 1) and, for historical context, the 2016 Lifetime Health
  Advisory of 70 ng L⁻¹ for combined PFOS+PFOA. These are applied to ambient water as
  screening benchmarks, not as compliance determinations.
- **Site identity.** A location is a lowercase trimmed site name plus coordinates rounded
  to five decimal places, which is how the 95.6 % and 92.4 % single-visit figures arise.
- **Getis-Ord Gi\*.** Computed on log₁₀(max Sum(PFOS+PFOA) + 1) per unique location, using
  eight-nearest-neighbour row-standardized weights and 999 conditional permutations, with
  the random seed fixed at 12345 in `src/hotspot_gistar.py`. Groundwater and surface water
  are analysed separately.

---

## Environment

Built and tested with Python 3.13.11 on Windows 11. Key versions are pinned in
`environment.yml`:

`pandas` 2.3.3, `numpy` 2.3.5, `geopandas` 1.1.2, `shapely` 2.1.2, `fiona` 1.10.1,
`pyproj` 3.7.2, `matplotlib` 3.11.0, `scipy` 1.16.3, `esda` 2.10.0, `libpysal` 4.15.0,
`xlrd` 2.0.2 (required to read the legacy `.xls` tables).

Paths resolve from the repository root, so nothing needs editing. If your data live
elsewhere, set `PFAS_DATA_ROOT`; to write results elsewhere, set `PFAS_OUT_ROOT`.

```bash
python src/config.py
```

prints the resolved paths and shows which datasets are present.

Please read [docs/reproducibility.md](docs/reproducibility.md) before reporting a
mismatch. It documents the two places where results are sensitive to library versions
rather than to the data.

---

## Data source and citation

The underlying records are compiled and published by the **Colorado Department of Public
Health and Environment**, which maintains the Colorado PFAS data inventory as an open
public resource. The tables redistributed here under `data/raw/` are unmodified exports.
Please cite CDPHE as the data source alongside this repository.

If you use this code or the derived datasets, please cite the paper and this repository.
Machine-readable metadata is in [CITATION.cff](CITATION.cff).

---

## License

- **Code** (`src/`, `tools/`, `notebooks/`, `run_all.py`, `verify_claims.py`): MIT, see [LICENSE](LICENSE).
- **Derived data and figures** (`outputs/`, `figures/`): CC BY 4.0, see [LICENSE-DATA](LICENSE-DATA).
- **Raw data** (`data/raw/`): public records of the Colorado Department of Public Health
  and Environment, redistributed unmodified with attribution.

---

## Contact

Héctor L. Venegas-Quiñones, Department of Civil and Environmental Engineering,
Colorado School of Mines. Issues and pull requests are welcome.
