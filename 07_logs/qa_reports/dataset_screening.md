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
