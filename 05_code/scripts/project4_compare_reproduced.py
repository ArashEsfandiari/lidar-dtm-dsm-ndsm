"""Read-only comparison of reproduced DTM against original ArcGIS output."""
from pathlib import Path
from datetime import datetime
import json
import numpy as np
from osgeo import gdal, osr

ROOT = Path(r"C:\Users\OS\Desktop\University\s5\Laser_scanner\lidar_project")
ORIGINAL = ROOT / "03_outputs/rasters/DTM_100cm.tif"
REPRODUCED = ROOT / "02_working/DTM_100cm_reproduced.tif"
TOLERANCE = 0.01
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
LOG = ROOT / "07_logs/qa_reports" / ("P6_DTM_reproduction_" + STAMP + ".json")

def valid(band, array, x, y, w, h):
    mask = (band.GetMaskBand().ReadAsArray(x, y, w, h) != 0) & np.isfinite(array)
    nd = band.GetNoDataValue()
    if nd is not None and np.isfinite(nd):
        mask &= array != nd
    return mask

def compare():
    gdal.UseExceptions()
    a = gdal.Open(str(ORIGINAL), gdal.GA_ReadOnly)
    b = gdal.Open(str(REPRODUCED), gdal.GA_ReadOnly)
    if a is None or b is None:
        raise RuntimeError("Cannot open one of the rasters")
    ra, rb = a.GetRasterBand(1), b.GetRasterBand(1)
    ga, gb = a.GetGeoTransform(), b.GetGeoTransform()
    sa, sb = a.GetSpatialRef(), b.GetSpatialRef()
    if sa is not None and sb is not None:
        sa.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        sb.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    same_crs = bool(sa is not None and sb is not None and sa.IsSame(sb))
    same_dimensions = (a.RasterXSize, a.RasterYSize) == (b.RasterXSize, b.RasterYSize)
    same_transform = bool(np.allclose(ga, gb, rtol=0, atol=1e-7))
    same_type = ra.DataType == rb.DataType
    r = {
        "original": str(ORIGINAL), "reproduced": str(REPRODUCED),
        "tolerance_m": TOLERANCE, "same_crs": same_crs,
        "same_dimensions": same_dimensions, "same_geotransform": same_transform,
        "same_data_type": same_type,
        "original_shape": [a.RasterYSize, a.RasterXSize],
        "reproduced_shape": [b.RasterYSize, b.RasterXSize],
        "original_geotransform": ga, "reproduced_geotransform": gb,
        "original_nodata": repr(ra.GetNoDataValue()),
        "reproduced_nodata": repr(rb.GetNoDataValue()),
        "scope": "Rasterization repeat using existing LAS dataset; not independent accuracy or full LAZ-to-raster reconstruction",
        "pass": False
    }
    if not (same_crs and same_dimensions and same_transform):
        r["reason"] = "Grid/CRS mismatch; no resampling or pixel comparison attempted"
        return r
    count = mismatch = exceed = exact = 0
    abs_sum = sq_sum = signed_sum = max_abs = 0.0
    for y in range(0, a.RasterYSize, 256):
        h = min(256, a.RasterYSize-y)
        w = a.RasterXSize
        v1 = ra.ReadAsArray(0, y, w, h)
        v2 = rb.ReadAsArray(0, y, w, h)
        m1 = valid(ra, v1, 0, y, w, h)
        m2 = valid(rb, v2, 0, y, w, h)
        mismatch += int(np.count_nonzero(m1 != m2))
        common = m1 & m2
        d = v2[common].astype(np.float64)-v1[common].astype(np.float64)
        if d.size:
            ad = np.abs(d)
            count += int(d.size)
            exceed += int(np.count_nonzero(ad > TOLERANCE))
            exact += int(np.count_nonzero(d == 0))
            abs_sum += float(ad.sum())
            sq_sum += float(np.dot(d, d))
            signed_sum += float(d.sum())
            max_abs = max(max_abs, float(ad.max()))
    r.update({
        "valid_cells_compared": count, "mask_mismatch_cells": mismatch,
        "cells_above_tolerance": exceed, "exact_equal_cells": exact,
        "max_abs_difference_m": max_abs if count else None,
        "mae_m": abs_sum/count if count else None,
        "rmse_m": (sq_sum/count)**0.5 if count else None,
        "bias_reproduced_minus_original_m": signed_sum/count if count else None,
        "pass": bool(count and same_type and mismatch == 0 and exceed == 0)
    })
    return r

if __name__ == "__main__":
    try:
        result = compare()
    except Exception as e:
        result = {"pass": False, "error": str(e), "original": str(ORIGINAL), "reproduced": str(REPRODUCED)}
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print("PASS" if result["pass"] else "FAIL")
    print(LOG)
