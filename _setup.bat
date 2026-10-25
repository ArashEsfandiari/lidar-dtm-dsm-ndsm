@echo off
cd /d "C:\Users\OS\Desktop\University\s5\Laser_scanner\lidar_project"

echo === Creating folder structure ===
mkdir 00_raw\point_cloud 2>nul
mkdir 00_raw\source_metadata 2>nul
mkdir 01_metadata 2>nul
mkdir 02_working\clipped_point_cloud 2>nul
mkdir 02_working\ground_points 2>nul
mkdir 02_working\pilot_outputs 2>nul
mkdir 02_working\temporary 2>nul
mkdir 03_outputs\rasters 2>nul
mkdir 03_outputs\vectors 2>nul
mkdir 03_outputs\tables 2>nul
mkdir 03_outputs\hillshade 2>nul
mkdir 03_outputs\height_class 2>nul
mkdir 03_outputs\validation 2>nul
mkdir 04_maps_figures\maps 2>nul
mkdir 04_maps_figures\profiles 2>nul
mkdir 04_maps_figures\comparison_charts 2>nul
mkdir 04_maps_figures\qgis_project 2>nul
mkdir 05_code\pdals 2>nul
mkdir 05_code\scripts 2>nul
mkdir 05_code\configs 2>nul
mkdir 05_code\tests 2>nul
mkdir 06_documentation\qa_qc_checklists 2>nul
mkdir 07_logs\processing_logs 2>nul
mkdir 07_logs\qa_reports 2>nul

echo === Creating .gitkeep files ===
type nul > 00_raw\point_cloud\.gitkeep
type nul > 00_raw\source_metadata\.gitkeep
type nul > 01_metadata\.gitkeep
type nul > 02_working\clipped_point_cloud\.gitkeep
type nul > 02_working\ground_points\.gitkeep
type nul > 02_working\pilot_outputs\.gitkeep
type nul > 02_working\temporary\.gitkeep
type nul > 03_outputs\rasters\.gitkeep
type nul > 03_outputs\vectors\.gitkeep
type nul > 03_outputs\tables\.gitkeep
type nul > 03_outputs\hillshade\.gitkeep
type nul > 03_outputs\height_class\.gitkeep
type nul > 03_outputs\validation\.gitkeep
type nul > 04_maps_figures\maps\.gitkeep
type nul > 04_maps_figures\profiles\.gitkeep
type nul > 04_maps_figures\comparison_charts\.gitkeep
type nul > 04_maps_figures\qgis_project\.gitkeep
type nul > 05_code\pdals\.gitkeep
type nul > 05_code\scripts\.gitkeep
type nul > 05_code\configs\.gitkeep
type nul > 05_code\tests\.gitkeep
type nul > 06_documentation\qa_qc_checklists\.gitkeep
type nul > 07_logs\processing_logs\.gitkeep
type nul > 07_logs\qa_reports\.gitkeep

echo.
echo === Done! ===
dir /b
pause