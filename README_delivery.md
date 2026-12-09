# Project 4 — delivery and reproducibility guide

This guide supersedes the November 26 delivery candidate README. See [final handoff evidence](06_documentation/FINAL_HANDOFF.md).

## Canonical local products

| Product | Path |
|---|---|
| Raw LAZ | `00_raw/point_cloud/USGS_LPC_OR_OLCMetro_2019_A19_w2057n2776.laz` |
| Reprojected LAS | `02_working/portland_utm.las` |
| Original rasters | `03_outputs/rasters/` |
| Common-grid rasters | `03_outputs/rasters_common_extent/` |
| Derived products | `03_outputs/final_products/20261126_233914_930265/` |
| Revised layouts | [16 PNG + 16 PDF](04_maps_figures/final_maps/revised_20261127_010157_621098/) |
| Map hillshades | `03_outputs/final_products/map_hillshades_20261127_010157_621098/` |
| Profiles | [165 stations, 3 lines](04_maps_figures/profiles/numeric_20261126_235347_624210/) |
| Point-cloud validation | [CSV tables](03_outputs/validation/pointcloud_check_20261128_214258_018796/) |

Large LAZ/LAS/TIFF and working files are intentionally absent from a normal Git clone. Use the existing local project or obtain the source dataset and required raster products. [Source access](Raw_Data_Link.txt).

## Archive and verify

1. Close GIS projects before packaging. Preserve original data and raster outputs.
2. In QGIS Python Console, execute the script with the actual local project root:
   ```python
   import runpy; runpy.run_path(r"C:\path\to\lidar_project\05_code\scripts\project4_delivery.py", run_name="__main__")
   ```
3. With no root SHA256_MANIFEST.json, the script builds an archive next to the project and reports missing required inputs if blocked. With a manifest in the extracted root, the script verifies checksums, grid QA and profile values instead.
4. Inspect the new P6_delivery JSON in `07_logs/qa_reports/`. Recheck every newly built archive before claiming independent verification.

The previously verified archive has 435 manifest entries; 165 stations and 1,485 profile values passed with zero difference. A separate DTM 1 m rerun from the existing LAS had 998,112 exactly matching valid cells. These results do not extend to modified archives or full source-to-raster reconstruction.

## Reproduction limitations

Some historical scripts use absolute workstation paths; inspect and adapt them before use. The original PDAL plan is not the actual rasterization workflow. The 1 m DTM history confirms BINNING AVERAGE LINEAR, Float, cell size 1 m, Z factor 1 and default environments. Other full ArcGIS histories and SOR are not confirmed. The AOI is inferred; no independent ground survey was available. GIS path portability is not established by archive verification.

The report and presentation currently in Git are the committed versions named Project4_*_updated. Later local presentation edits are not claimed to be included. No raw-data or ZIP upload is required for documentation changes.
