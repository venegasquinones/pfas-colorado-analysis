# Data

## What ships with this repository

`raw/` holds the two source tables, exported from the Colorado Department of Public Health
and Environment (CDPHE) PFAS data inventory and redistributed here unmodified:

| File | Records | Size | Contents |
|---|---:|---:|---|
| `raw/GWSampleLocations.xls` | 1 547 | 783 KB | Groundwater samples, 2008 to 2024, 32 analytes |
| `raw/SWSampleLocations.xls` | 325 | 154 KB | Surface-water samples, 1975 to 2023, 40 analytes |

Each row is one sampling event at a georeferenced location, with administrative and
sampling metadata, the pre-computed sum of PFOS and PFOA, and individual analyte
concentrations. Coordinates are decimal degrees in GCS_WGS_1984 (EPSG:4326).

These two files alone reproduce every tabular result in the paper. Run `python
verify_claims.py` from the repository root to confirm.

> **Legacy format.** These are OLE2/BIFF `.xls` files, not `.xlsx`. Reading them needs
> `xlrd` 2.0 or later, which is pinned in `environment.yml`.

---

## What does not ship, and why

Four GIS datasets are needed for the spatial analysis. They total roughly **287 MB**, which
is too large for a Git repository, and three of the four are third-party products that are
better obtained from their publishers than mirrored here.

| Dataset | Size | Needed for |
|---|---:|---|
| `PFAS_CDPHE_database.gdb` | 16.6 MB | HUC10 sub-watershed and municipal joins; Figures 1, 3, 4, 7; Tables S3, S4 |
| `pfas.gdb` | 218.5 MB | South Platte main stem and alluvial aquifer; distance calculations; Figures 1, 4, 7 |
| `Source_Water_Route_Framework.gdb` | 47.1 MB | Stream network drawn on Figure 1 |
| `LAKES` (shapefile set) | 4.8 MB | Lakes drawn on Figure 4 |

### Where to put them

Place them so the paths resolve as below, then re-run `python src/config.py` to confirm all
six boxes are ticked:

```
data/gis/PFAS_CDPHE_database.gdb/
data/gis/pfas.gdb/
data/gis/Source_Water_Route_Framework.gdb/
data/gis/LAKES/LAKES.shp
```

If you keep them somewhere else, point the pipeline at that directory instead:

```bash
export PFAS_DATA_ROOT=/path/to/your/data
```

Any script that needs a layer you have not installed fails immediately with a message
naming the missing file and what it was needed for, rather than a bare traceback.

### Where to get them

- **HUC10 sub-watersheds** are the USGS Watershed Boundary Dataset, available from
  the USGS National Map. The copy used here contains 718 Colorado polygons (EPSG:2877).
- **Colorado municipal boundaries** (482 polygons, EPSG:4269) and the **statewide lakes**
  layer are published through the Colorado Information Marketplace and the Colorado
  Department of Natural Resources open data portals.
- **The South Platte River main stem and the alluvial aquifer coverage** were assembled for
  this project from Colorado Division of Water Resources and USGS sources.
- **The Source Water Route Framework** is a CDPHE product distributed with its source-water
  assessment materials.

Because the exact bundles were assembled for this project rather than downloaded as a
single package, the most reliable way to obtain a byte-identical copy is to request the
geodatabases from the corresponding author. Contact details are in the repository README.
They are not redistributed here so that each layer keeps its own provenance and licence.

---

## Regenerated intermediates

`data_clean/` is created by notebook 01 and is not tracked by Git. It holds the cleaned and
harmonized tables that notebooks 02 to 05 consume:

| File | Contents |
|---|---|
| `gw_clean.csv`, `sw_clean.csv` | Cleaned records with parsed dates, harmonized units and canonical analyte names |
| `gw_geo_attr.csv`, `sw_geo_attr.csv` | The above plus HUC10, municipality and distance to the South Platte (needs the GIS layers) |
| `long_detections.csv` | Long-format detections, one row per sample-analyte pair |
| `common_analytes.csv` | The 29 analytes measured in both media |

Delete the folder and re-run notebook 01 to rebuild it.
