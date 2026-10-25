# LiDAR DTM / DSM / nDSM — Group 4

**Project:** Generation and Assessment of DTM, DSM and nDSM from LiDAR — Effect of Resolution
**Team (5):** Arash (PM), Mahan, Mohammad, Amir, Atana
**Duration:** 30 days · **Version:** v0.1 (P0)

## 📌 هدف پروژه
تولید DTM، DSM و nDSM از داده Airborne LiDAR در سه Resolution مختلف و بررسی اثر Cell Size بر جزئیات، Completeness و کیفیت ارتفاعی.

## 🛠 نرم‌افزارها
| نرم‌افزار | نسخه | نقش |
|---|---|---|
| QGIS | (P0-3) | Raster/Vector/Map |
| PDAL | (P0-3) | Point cloud processing |
| CloudCompare | (P0-3) | Inspection/Cross-Section |
| GDAL | (P0-3) | gdalinfo / gdalwarp |

## 📂 ساختار مخزن
- `00_raw/` ← فقط-خواندنی؛ داده خام + متادیتا منبع
- `01_metadata/` ← متادیتا، محیط، Grid، Citation
- `02_working/` ← میانی (در Git نیست)
- `03_outputs/` ← خروجی نهایی تأییدشده
- `04_maps_figures/` ← نقشه‌ها و پروفایل‌ها
- `05_code/` ← PDAL JSONs، اسکریپت‌ها
- `06_documentation/`← README، گزارش، اسلاید
- `07_logs/` ← لاگ‌ها و جلسات

## 🚀 Workflow گام‌به‌گام
مرجع اصلی: `06_documentation/sop.md`

## 📜 Citation
(از `01_metadata/citation.md` — در P1 تکمیل می‌شود)

## 📝 Roles
(از `06_documentation/roles.md`)
