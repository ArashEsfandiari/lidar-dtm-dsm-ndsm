# LiDAR elevation models — DTM, DSM and nDSM

**Group 4 · Shahid Beheshti University · Surveying Engineering**

[فارسی](README.fa.md) · [Project report (PDF)](06_documentation/Project4_Report_updated.pdf) · [Presentation (PDF)](06_documentation/Project4_Presentation_updated.pdf) · [Final QA & handoff](06_documentation/FINAL_HANDOFF.md)

A comparative academic study of airborne LiDAR-derived elevation models at **0.25 m, 0.50 m and 1.00 m** cell sizes in Portland, Oregon, USA. The research evaluates spatial detail, relative elevation consistency, raster coverage and storage cost. It does not claim independently surveyed vertical accuracy.

## Results at a glance

| Dataset | Models | Resolutions | Points | Independent archive check |
|---|---|---|---:|---|
| USGS 3DEP OR OLCMetro 2019 A19 | DTM / DSM / nDSM | 0.25 / 0.50 / 1.00 m | 9,528,105 | PASS (435 files) |

![Final map gallery: DTM, DSM and nDSM at three cell sizes](04_maps_figures/final_maps/revised_20261127_010157_621098/review_contact_sheet.jpg)

[All 16 final map layouts (PNG and PDF)](04_maps_figures/final_maps/revised_20261127_010157_621098/) · [Charts](04_maps_figures/comparison_charts/) · [Profiles](04_maps_figures/profiles/)

## Dataset and coordinate reference

- Source: USGS 3DEP / Oregon Lidar Consortium, project OR_OLCMetro_2019_A19, tile `w2057n2776`. QL1 is the source quality level, not a certification of our derived rasters.
- Source horizontal CRS: NAD83(2011) / Conus Albers (EPSG:6350); source Z: NAVD88 / GEOID12B, metres. Target horizontal CRS: NAD83 / UTM zone 10N (EPSG:26910).
- The dataset name contains 2019; the project's citation record lists acquisition in 2020. Exact acquisition dates for this tile have not been independently verified.
- Nominal tile area: 1 km². Density calculated from all recorded returns: 9.528 points/m²; estimated spacing 0.324 m. These are not the official pulse density/spacing.
- Ground class 2: 1,547,817 points (~16.24%). Unclassified points are not necessarily invalid.
- [Dataset citation](01_metadata/citation.md) · [Raw data access](Raw_Data_Link.txt) · [Class counts](03_outputs/tables/lidar_class_counts.csv) · [Source header QA](07_logs/qa_reports/P1_source_header_QA_20261126_233450_139780.json).

## As-executed methodology

```mermaid
flowchart TD
 A["USGS LAZ"] --> B["LAS / reprojection in QGIS"]
 B --> C["ArcGIS Pro LAS Dataset"]
 C --> D["Ground class 2 / Binning Average"]
 C --> E["First return / Binning Maximum"]
 D --> F["DTM"]
 E --> G["DSM"]
 F --> H["nDSM = DSM - DTM"]
 G --> H
 F --> I["QA / common grid"]
 G --> I
 H --> I
 I --> J["Maps, profiles and validation"]
```

The initial PDAL/IDW plan was superseded by ArcGIS rasterization. Existing ground classification was used instead of rerunning SMRF; a separate SOR operation is not verified. ArcGIS history confirms **BINNING AVERAGE LINEAR**, Float, 1 m cell size, Z factor 1 and default environments for the 1 m DTM only. Other full rasterization histories are not independently confirmed. Signed nDSM values were preserved, including negative values for diagnosis.

Nine Float32 rasters were cropped to a common extent using GDAL Translate (`srcWin`), without resampling or changing retained valid pixels. The rectangle (1,240 × 1,239 m) is not the study polygon. The AOI is an inferred nominal tile, not an official tile index.

| Cell size | Raster dimensions (columns × rows) | Total cells per raster | DTM / DSM / nDSM size (MB) |
|---|---:|---:|---:|
| 0.25 m | 4960 × 4956 | 24,581,760 | 32.551 / 46.521 / 54.988 |
| 0.50 m | 2480 × 2478 | 6,145,440 | 9.601 / 11.091 / 14.573 |
| 1.00 m | 1240 × 1239 | 1,536,360 | 2.760 / 2.736 / 3.859 |

[Grid definition](01_metadata/grid_definition_v3.txt) · [Raster QA table](03_outputs/tables/raster_QA_common_extent.csv) · [SOP v2 (historical review draft)](06_documentation/sop_v2.md)

## Quantitative evaluation

### Relative nDSM differences (RMSE, metres)
Reference: nDSM at 0.25 m; eight samples per feature group. The reference compared with itself gives zero, not proof of accuracy.

| Feature | 0.50 m | 1.00 m |
|---|---:|---:|
| Ground | 0.011 | 0.018 |
| Building | 0.053 | 0.116 |
| Vegetation | 3.168 | 3.665 |

The sample results indicate greater resolution sensitivity for vegetation. Sample V1 strongly affects the statistics; do not generalize to all features or infer a universally best resolution.

### Same-source point-cloud checks (RMSE, metres)

| Reference method | N | 0.25 m | 0.50 m | 1.00 m |
|---|---:|---:|---:|---:|
| DTM, ground nearest | 8 | 0.01024 | 0.00824 | 0.01144 |
| DSM, filtered first-return nearest | 24 | 0.51271 | 1.79729 | 1.95873 |
| DSM, filtered first-return median of five | 22 | 1.86810 | 0.09182 | 0.60202 |
| nDSM, nearest, ground only | 8 | 0.02296 | 0.02820 | 0.02769 |

Search radius: 0.5 m. The two DSM reference methods have different sample counts (V6 and V8 lack five eligible neighbours), so the rows are not a controlled head-to-head comparison. V1 reference heights differ (40.36 m nearest vs 48.84 m median5). No building nDSM sample had local ground support; vegetation nDSM support was limited. These are same-source consistency checks, not independent ground truth.

[Relative MAE/RMSE/Bias table](03_outputs/tables/mae_rmse_results.csv) · [Point-cloud summary](03_outputs/tables/pointcloud_validation_summary.csv) · [Full validation tables](03_outputs/validation/pointcloud_check_20261128_214258_018796/) · [Validation addendum](06_documentation/pointcloud_validation_addendum.md)

## Reproducibility and quality assurance

- Common-grid pixel QA passed; retained pixel values and masks were unchanged.
- Second-computer verification of archive `Project4_Delivery_20261128_215402_416956.zip`: 435 SHA-256 entries, 165 profile stations, 1,485 raster samples, maximum difference 0 m.
- DTM 1 m rasterization repeated from the existing LAS: 998,112 valid pixels exactly matched, 0 m maximum difference, no mask mismatches.
- These tests apply to the identified archive and one DTM rasterization step. They do not establish full raw-LAZ-to-nine-raster reproduction or independent surveyed accuracy.

[Independent check JSON](07_logs/qa_reports/P6_delivery_20261128_222515_797269.json) · [DTM repeat JSON](07_logs/qa_reports/P6_DTM_reproduction_20261128_224356_690258.json) · [Handoff](06_documentation/FINAL_HANDOFF.md)

## Repository navigation

| Folder | Contents |
|---|---|
| [00_raw](00_raw/) | Source metadata and placeholders; large point clouds excluded |
| [01_metadata](01_metadata/) | CRS, parameters, checksums and data citation |
| [02_working](02_working/) | Intermediate-work structure; large local files excluded |
| [03_outputs](03_outputs/) | CSV results, validation samples and geometry files |
| [04_maps_figures](04_maps_figures/) | Final maps, charts and numerical profiles |
| [05_code](05_code/) | Python QA/export scripts; historical PDAL configurations |
| [06_documentation](06_documentation/) | Reports, presentation and methodology |
| [07_logs](07_logs/) | QA evidence and project records |

### Getting started

Review the published maps, tables and reports directly in GitHub. To run raster QA or build a delivery archive, first obtain the source data and local raster products using the [delivery guide](README_delivery.md). A clone alone is **not** a complete executable dataset. Some historical scripts contain workstation-specific paths. Do not use the historical PDAL configurations as the actual ArcGIS workflow.

## Limitations

No independently surveyed check points; small feature samples; inferred AOI; incomplete historical parameter and transformation records; uncertain causes of water-area interpolation artifacts; full LAZ-to-raster reconstruction not tested. NoData percentages over the bounding rectangle and inferred AOI are distinct. Fine raster cell size does not create new measured returns or guarantee accuracy.

## Team

Group 4: Arash (project coordination), Mahan (methodology and data curation), Mohammad (software), Amir (validation and QA/QC), Atana (visualization and documentation). [Recorded roles and ownership](06_documentation/roles.md).

## References

- USGS 3DEP, OR OLCMetro 2019 A19. [Source project validation report](https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/metadata/OR_OLCMetro_2019_A19/OR_OLCMetro_2019/reports/USGS_OR_OLCMetro_2019_Summary_Report.pdf)
- Esri, ArcGIS Pro: LAS Dataset To Raster. [Tool documentation](https://pro.arcgis.com/en/pro-app/latest/tool-reference/conversion/las-dataset-to-raster.htm)
- GDAL: [gdal_translate documentation](https://gdal.org/en/stable/programs/gdal_translate.html).
- Project-specific data and scripts: cite the repository commit used. No new license is assigned by this documentation update.
