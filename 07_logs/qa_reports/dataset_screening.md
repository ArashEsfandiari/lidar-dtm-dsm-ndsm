# Dataset Screening Report

**Region:** Portland, Oregon, USA
**Purpose:** Selecting the best Airborne LiDAR dataset for DTM/DSM/nDSM generation.

## Candidate Datasets

| # | Dataset Name | Source | Density | CRS / Units | Status |
|---|---|---|---|---|---|
| 1 | **2019 OLC Lidar: Portland Metro, OR** | USGS 3DEP / NOAA | ~8 pts/m² | Albers / Meters | 🟢 **Selected (Ideal)** |
| 2 | 2007 DOGAMI LiDAR: Portland Metro | OpenTopography | ~8 pts/m² | Lambert / Feet | 🟡 Backup (Needs conversion) |
| 3 | 2014 OLC Lidar: Metro | USGS 3DEP | Unknown (likely QL2) | Lambert / Feet | 🔴 Rejected (Low density risk) |

## Decision & Justification
**Selected Dataset:** 2019 OLC Lidar: Portland Metro
**Reasoning:**
1. **High Density:** ~8 points/m² meets our Gate 1 requirement for Cell Size = 0.25m.
2. **Metric Units:** Horizontal and vertical units are in Meters, avoiding the Feet-to-Meter conversion trap.
3. **Feature Rich:** The Portland Metro area contains a perfect mix of Ground, Streets, Buildings, and Vegetation.


# Dataset Screening Report — P0-2

**Date:** 2026-11-01
**Prepared by:** Arash (PM, performing Mahan's task)
**Project:** LiDAR DTM/DSM/nDSM — Group 4
**Phase:** P0-2 (Dataset Screening)

---

## 1. Candidate Dataset Evaluation

| Criterion | Requirement (from SOP) | OR OLCMetro 2019 (Selected) | Status |
|-----------|------------------------|----------------------------|--------|
| **Provider** | USGS / OpenTopography | USGS 3DEP | ✅ |
| **Density** | ≥ 4 pts/m² (for 0.25m cells) | ~8 pts/m² (QL1) | ✅ |
| **Format** | LAS/LAZ | LAZ | ✅ |
| **Horizontal CRS** | Metric | EPSG:6350 (Albers, meters) | ✅ |
| **Vertical Datum** | Orthometric (if possible) | NAVD88 (GEOID12B) | ✅ |
| **Classification** | Class 2 available or SMRF applicable | Class 2 (Ground) available | ✅ |
| **AOI Coverage** | Ground + Street + Building + Vegetation | Urban Portland Metro | ✅ |
| **AOI Size** | ≤ 2–3 km² | Will select ~1 km² subset | ✅ |
| **Access** | Free & direct | Direct from USGS rockyweb | ✅ |

---

## 2. Selected Dataset: **OR OLCMetro 2019**

**Project Code:** `OR_OLCMetro_2019_A19`
**Acquisition Period:** 2020/05/08 – 2020/09/03
**Publication Date:** 2022/12/16
**Quality Level:** QL1 (highest 3DEP quality)
**Specification:** USGS Lidar Base Specification 1.3
**Sensor Type:** Linear-mode LiDAR

### Technical Details
- **Horizontal CRS:** NAD83(2011) / Conus Albers (EPSG:6350)
- **Vertical Datum:** NAVD88 (GEOID12B)
- **Units:** Meters
- **Nominal Pulse Spacing:** ~0.35 m (~8 pulses/m²)
- **File Format:** LAZ

### Download Links
- **Point Cloud (LAZ):**  
  https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/OR_OLCMetro_2019_A19/OR_OLCMetro_2019
- **Source DEMs:**  
  https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Elevation/OPR/Projects/OR_OLCMetro_2019_A19/OR_OLCMetro_2019
- **Metadata:**  
  https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Elevation/metadata/OR_OLCMetro_2019_A19/OR_OLCMetro_2019

---

## 3. Decision & Rationale

- **Decision:** OR OLCMetro 2019 selected as the primary dataset for the project.
- **Rationale:**
  1. Density is well above the 4 pts/m² threshold, enabling Cell Size = 0.25 m as per SOP decision tree.
  2. QL1 data quality ensures reliable ground classification and surface modeling.
  3. Urban coverage includes buildings, streets, and vegetation — exactly what is needed for DTM/DSM/nDSM comparison.
  4. Metric CRS (EPSG:6350) simplifies unit handling; reprojection to UTM 15N (EPSG:26915) is straightforward in PDAL.
  5. Orthometric vertical datum (NAVD88) is ideal for height validation.
  6. Direct download from USGS ensures stable access without account requirements.

---

## 4. Next Steps (P1)

- [ ] Download a subset (~1 km²) of LAZ tiles from the selected AOI.
- [ ] Store raw LAZ in `00_raw/point_cloud/` (read-only).
- [ ] Compute SHA-256 checksum and record in `01_metadata/checksums.txt`.
- [ ] Run `pdal info --summary` to extract actual point count, extent, and CRS.
- [ ] Calculate actual Density and Spacing from the subset.
- [ ] Update `citation.md` with subset-specific AOI coordinates.
- [ ] Prepare for **Gate 1** review (density confirmation).

---

## 5. Notes

- Subset AOI will be selected in the Portland downtown or a mixed-use neighborhood to ensure presence of all feature types.
- The nominal density of 8 pts/m² is from metadata; actual density will be computed after download.
- If actual density falls below 4 pts/m² in some areas, the SOP decision tree will be followed (possibly adjusting Cell Sizes to 0.5, 1.0, 2.0 m).

---

**Report Status:** ✅ Complete for P0-2
**Approved by (self-check):** Arash
**Date:** 2026-11-01