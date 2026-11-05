
import arcpy
import os
from arcpy.sa import *

# Folder containing all input rasters
input_folder = r"C:\Users\Ayatolah\Downloads\rasters-20261105T090601Z-1-001\rasters"

# Output folder
output_folder = os.path.join(input_folder, "Height_Results")

if not os.path.exists(output_folder):
    os.makedirs(output_folder)

# Check Spatial Analyst license
arcpy.CheckOutExtension("Spatial")

try:

    arcpy.env.overwriteOutput = True

    # Matching DSM and DTM files
    raster_pairs = [
        ("DSM_025cm.tif", "DTM_025cm.tif", "Height_025cm.tif"),
        ("DSM_050cm.tif", "DTM_50cm.tif", "Height_050cm.tif"),
        ("DSM_100cm.tif", "DTM_100cm.tif", "Height_100cm.tif")
    ]

    for dsm_name, dtm_name, output_name in raster_pairs:

        dsm_path = os.path.join(input_folder, dsm_name)
        dtm_path = os.path.join(input_folder, dtm_name)

        if arcpy.Exists(dsm_path) and arcpy.Exists(dtm_path):

            DSM = Raster(dsm_path)
            DTM = Raster(dtm_path)

            arcpy.env.snapRaster = dsm_path
            arcpy.env.cellSize = dsm_path
            arcpy.env.extent = dsm_path

            # DSM - DTM calculation
            result = Con(
                (DSM != -9999) & (DTM != -9999),
                DSM - DTM,
                -9999
            )

            output_path = os.path.join(output_folder, output_name)

            result.save(output_path)

            print("Successfully processed:", output_name)

        else:
            print("Input raster missing:", dsm_name, dtm_name)

    print("All processing completed!")

finally:
    arcpy.CheckInExtension("Spatial")
