# Dataset Citation

**Dataset name:**
**Provider:** OpenTopography / USGS 3DEP / ...
**Direct download link:**
**Acquisition date:**
**License / Terms of use:**
**Citation (official):**
**Accessed on:** 

**Subset AOI (WGS84):**
- minX:  ...  minY:  ...
- maxX:  ...  maxY:  ...

**Notes:**
# Dataset Citation

**Dataset name:** OR OLCMetro 2019 (Oregon Lidar Consortium Portland Metro 2019)
**Project Code:** OR_OLCMetro_2019_A19
**Provider:** USGS 3DEP / Oregon Lidar Consortium (OLC)
**Direct download link (Point Cloud - LAZ):** 
https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/OR_OLCMetro_2019_A19/OR_OLCMetro_2019
**Source DEMs link:** 
https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Elevation/OPR/Projects/OR_OLCMetro_2019_A19/OR_OLCMetro_2019
**Metadata link:** 
https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Elevation/metadata/OR_OLCMetro_2019_A19/OR_OLCMetro_2019

**Acquisition date:** 2020/05/08 – 2020/09/03
**Publication date:** 2022/12/16
**License / Terms of use:** Public Domain (USGS 3DEP)
**Citation (official):** 
U.S. Geological Survey (USGS). (2022). *OR OLCMetro 2019* [LiDAR Point Cloud Data]. USGS 3DEP. Retrieved from https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/OR_OLCMetro_2019_A19/OR_OLCMetro_2019
**Accessed on:** 2026-11-01

**Subset AOI (WGS84):**
- minX:  ...  minY:  ...
- maxX:  ...  maxY:  ...
*(این بخش پس از انتخاب دقیق subset تکمیل می‌شود)*

**Subset AOI (Project CRS, EPSG:6350):**
- XMIN:  ...  YMIN:  ...
- XMAX:  ...  YMAX:  ...
*(این بخش پس از انتخاب دقیق subset تکمیل می‌شود)*

**Technical Specifications:**
- **CRS (Horizontal):** NAD83(2011) / Conus Albers (EPSG:6350)
- **Vertical Datum:** NAVD88 (GEOID12B)
- **Units:** Meters
- **Data Type:** LiDAR Point Cloud (LAS/LAZ)
- **Acquisition Quality Level (QL):** QL 1
- **Specification:** USGS Lidar Base Specification 1.3
- **Sensor Type:** Linear-mode LiDAR
- **Nominal Pulse Spacing (NPS):** ~0.35 m (equivalent to ~8 pulses/m²)
- **File Format:** LAZ (compressed LAS 1.4)
- **Additional Identifiers:** 
  - Dataset ID: 2227
  - Work Unit IDs: 176041, 176044
  - Other IDs: 5703, 356449.2764808612, 4002840720.0141506

**Notes:**
- دیتاست از نوع QL1 است که بالاترین کیفیت داده‌های LiDAR در برنامه 3DEP محسوب می‌شود.
- تراکم اسمی ۸ پالس بر متر مربع، الزام Cell Size = 0.25 m را طبق درخت تصمیم SOP برآورده می‌کند.
- CRS بومی Albers Equal Area Conic (EPSG:6350) متریک است و نیاز به تبدیل به UTM 15N (EPSG:26915) در PDAL دارد.
- Datum عمودی NAVD88 است که برای محاسبات nDSM مناسب است.