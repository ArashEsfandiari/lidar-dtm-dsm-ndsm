# Project 04 — Final reproducibility and handoff record (2026-11-28)

## Independent archive verification — PASS
The 435-file archive `Project4_Delivery_20261128_215402_416956.zip` was verified on a second team member’s PC at `D:/LiDAR_Test`. All 435 manifest entries passed SHA-256 checks; grid QA passed; 165 profile stations and 1,485 raster samples were checked with a maximum difference of 0 m. No errors were reported. This test applies to that specific archive, not a later modified archive.

## DTM 1 m rasterization repeat — PASS
ArcGIS Pro history (2026-11-06) confirms: input `portland_ground_layer`; ELEVATION; BINNING AVERAGE LINEAR; FLOAT; CELLSIZE 1; Z factor 1; default environments; elapsed 5 seconds for the historical run. Ground-class filter is reported in project methodology; the history screenshots do not independently show the filter settings.

The repeat using the existing LAS dataset matched the original `03_outputs/rasters/DTM_100cm.tif`: identical CRS, dimensions (1240 columns × 1239 rows), geotransform, data type, and NoData mask. All 998,112 valid cells were exactly equal; MAE, RMSE, bias and maximum absolute difference were 0 m, with a 0.01 m acceptance tolerance. No cells exceeded tolerance.

## Scope and remaining limitations
- The second-PC test establishes integrity and reproducibility of existing raster-window and profile checks. The DTM repeat establishes reproducibility of one rasterization step, not full LAZ-to-raster reconstruction or independent surveyed accuracy.
- Other DTM/DSM ArcGIS history parameters, SOR, official AOI tile boundary, and complete ArcGIS project path checks are not confirmed by these tests. The AOI is inferred; same-source point-cloud validation has incomplete reference support. Retain these limitations from the report.
- The original QGIS project had 13 valid layers on the source computer; portability of its project paths and ArcGIS projects was not established by the archive verification.
- Keep the previously verified archive unchanged. If building an updated archive including these records, its manifest and SHA-256 will differ; verify that new archive independently if claiming it passed the second-PC test.
- Git: keep large raw/raster/ZIP binaries out of the normal repository per the original plan; commit documentation, code, small CSV/JSON records and links/checksums. Git tag and submission are not confirmed until actually performed.

## Evidence
- `07_logs/qa_reports/P6_delivery_20261128_222515_797269.json`
- `07_logs/qa_reports/P6_DTM_reproduction_20261128_224356_690258.json`
- `07_logs/qa_reports/P6_delivery_20261128_215402_416956.json`
- `06_documentation/qa_qc_checklists/DTM_100cm_history_parameters.png`
- `06_documentation/qa_qc_checklists/DTM_100cm_history_environments.png`
