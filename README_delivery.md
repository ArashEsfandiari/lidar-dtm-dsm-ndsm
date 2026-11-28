# Project 4 — Delivery candidate (26 November 2026)

Canonical comparison rasters: `03_outputs/rasters_common_extent/`.
Original processing outputs: `03_outputs/rasters/` (preserved).
Derivatives and table: `03_outputs/final_products/20261126_233914_930265/`.
Maps: `04_maps_figures/final_maps/20261126_234322_366778/` (16 PNG + 16 PDF expected).
Numerical profiles: `04_maps_figures/profiles/numeric_20261126_235347_624210/` (3 lines, 165 stations, 1485 values, no missing samples reported).
Updated report and presentation: `06_documentation/Project4_*_updated.*`.

Run `05_code/scripts/project4_delivery.py` using QGIS Python Console and runpy.run_path(path, run_name='__main__'). On the original project this builds a ZIP with a SHA-256 manifest; on an extracted copy it verifies checksums and repeats raster and profile QA. On a second PC the same script is run from its extracted location. Close GIS projects before packaging to avoid changing files. Output P6_delivery_*.json in 07_logs/qa_reports. The ZIP is built next to the original project directory. No automatic Git push.

Release is conditional: inspect final map images visually; an independent team member must confirm QA. The check does not rebuild rasters from raw LAZ. Exact ArcGIS void fill, SOR, transformation and timing are not verified; the AOI is inferred, and internal raster reference is not independent accuracy. Earlier GIS project files may have absolute paths; reconnect sources as needed. Scripts from earlier phases retain original local paths unless specifically made portable. See SOP v2 and QA logs. A full raw-to-raster independent rerun must be recorded separately if required by the assignment.
