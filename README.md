# LiDAR DTM / DSM / nDSM — Group 4

**Project:** Generation and Assessment of DTM, DSM and nDSM from LiDAR — Effect of Resolution
**Team (5):** Arash (PM), Mahan, Mohammad, Amir, Atana
**Status:** Phase P3 Completed (Rasters Generated)

## 📌 Project Overview
This project aims to generate and evaluate Digital Terrain Models (DTM), Digital Surface Models (DSM), and Normalized DSMs (nDSM) from Airborne LiDAR data in Portland, OR. The core objective is to analyze the impact of varying spatial resolutions (0.25m, 0.50m, and 1.00m) on feature detail, completeness, and vertical accuracy.

## 🛠 Software Stack
- **ArcGIS Pro (3D Analyst):** Main processing engine (LAS conversion, rasterization, nDSM calculation).
- **QGIS:** Secondary visualization and layout.
- **Git/GitHub:** Version control and collaboration.

## 📂 Repository Structure
- `00_raw/` ← Read-only raw LAZ data and original metadata.
- `01_metadata/` ← Environment, CRS, Grid definitions, Parameter log.
- `02_working/` ← Intermediate files (ignored in Git).
- `03_outputs/` ← Final approved rasters (DTM, DSM, nDSM) and tables.
- `04_maps_figures/` ← Final maps, profiles, and charts.
- `05_code/` ← Automation scripts.
- `06_documentation/` ← SOP, Reports, Slides.
- `07_logs/` ← Meeting notes, QA reports.

## 🚀 Workflow Summary

### Phase P1: Data Preparation
- Downloaded USGS 3DEP QL1 LiDAR data (`OR_OLCMetro_2019`).
- Dataset Density: ~9.5 pts/m² (Spacing: 0.324m). **Gate 1 Passed.**
- CRS was reprojected from EPSG:6350 (Albers) to EPSG:26910 (UTM 10N).

### Phase P2: Ground Classification & QA
- The original USGS data included a pre-classified Ground layer (Class 2).
- SMRF algorithm was skipped to preserve data integrity.
- AOI and Extent were locked.

### Phase P3: Raster Generation (Completed)
- **DTM Generation:** Ground points filtered, interpolated using *Binning (Average)*.
- **DSM Generation:** First Return points filtered, interpolated using *Binning (Maximum)* to capture rooftops and vegetation.
- **nDSM Calculation:** Calculated using `Con()` expression to handle NoData safely.
- Rasters generated for 0.25m, 0.50m, and 1.00m resolutions.

## 📜 Citation
U.S. Geological Survey (USGS). (2022). *OR OLCMetro 2019* [LiDAR Point Cloud Data]. Retrieved from USGS 3DEP.