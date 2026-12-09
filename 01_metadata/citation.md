# Dataset citation — OR OLCMetro 2019 A19

- Provider: USGS 3DEP / Oregon Lidar Consortium.
- Dataset: OR OLCMetro 2019 (project identifier OR_OLCMetro_2019_A19).
- Selected tile: w2057n2776; Portland, Oregon, USA.
- Project-level acquisition range recorded in the earlier citation: 2020-05-08 to 2020-09-03; publication date recorded: 2022-12-16. These dates have not been independently confirmed for the selected tile. The project name is not proof of the acquisition year.
- Source quality level: QL1 (reported); source specification: USGS Lidar Base Specification 1.3 (recorded).
- Horizontal CRS: NAD83(2011) / Conus Albers, EPSG:6350; vertical reference: NAVD88 / GEOID12B, metre. The sidecar PRJ conflicts with embedded WKT; see header QA.
- Target horizontal CRS used in this project: EPSG:26910, UTM zone 10N (not zone 15N). Exact geographic transformation and target vertical CRS encoding were not independently confirmed.
- Source data: compressed LAS 1.4 (LAZ); recorded count 9,528,105 points. Nominal all-return density 9.528 points/m² is not the official pulse density.
- Source terms recorded in the prior citation: public domain (USGS 3DEP); consult the provider's metadata for applicable terms.

## Access

- [USGS point-cloud project directory](https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/OR_OLCMetro_2019_A19/OR_OLCMetro_2019)
- [Source DEM listing](https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Elevation/OPR/Projects/OR_OLCMetro_2019_A19/OR_OLCMetro_2019)
- [Metadata listing](https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Elevation/metadata/OR_OLCMetro_2019_A19/OR_OLCMetro_2019)
- [Project summary report](https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/metadata/OR_OLCMetro_2019_A19/OR_OLCMetro_2019/reports/USGS_OR_OLCMetro_2019_Summary_Report.pdf)

The exact original tile download URL remains unverified. Project-level links are retained from the existing records. A local copy of the LAZ is required for processing; GitHub does not host it.

Suggested citation: U.S. Geological Survey (USGS). (2022, as recorded). *OR OLCMetro 2019* [LiDAR point cloud data]. USGS 3DEP. Tile w2057n2776. See project directory above.

Evidence: [source header QA](../07_logs/qa_reports/P1_source_header_QA_20261126_233450_139780.json), [grid definition](grid_definition_v3.txt). Historical citation content remains in Git history. QL1 is not the highest possible USGS quality level and does not certify a 0.25 m derived DEM.
