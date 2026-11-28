# Read-only source raster QA: 100 cm integer window + negative nDSM thresholds
import json
from pathlib import Path
from datetime import datetime
import numpy as np
from osgeo import gdal

ROOT = Path(r"C:\Users\OS\Desktop\University\s5\Laser_scanner\lidar_project")
RASTERS = ROOT / "03_outputs" / "rasters"
OUT = ROOT / "07_logs" / "qa_reports"
gdal.UseExceptions()

def ds(name):
    return gdal.Open(str(RASTERS / name), gdal.GA_ReadOnly)

def read(dataset, x, y, w, h):
    b = dataset.GetRasterBand(1)
    a = b.ReadAsArray(x, y, w, h).astype(np.float64)
    valid = (b.GetMaskBand().ReadAsArray(x, y, w, h) != 0)
    valid &= np.isfinite(a) & (a != -9999)
    nd = b.GetNoDataValue()
    if nd is not None and np.isfinite(nd):
        valid &= a != nd
    return a, valid

def neg_stats(dataset):
    b = dataset.GetRasterBand(1)
    w, h = dataset.RasterXSize, dataset.RasterYSize
    thresholds = [0.0, -0.01, -0.05, -0.10, -0.50, -1.0, -2.0, -5.0]
    counts = {str(t): 0 for t in thresholds}
    valid_total = 0
    for y in range(0, h, 128):
        a, mask = read(dataset, 0, y, w, min(128, h-y))
        v = a[mask]
        valid_total += int(v.size)
        for t in thresholds:
            counts[str(t)] += int(np.count_nonzero(v < t))
    return {"valid_count": valid_total, "counts_strictly_below": counts,
            "percent_of_valid": {k: 100*v/valid_total if valid_total else None
                                 for k, v in counts.items()}}

dtm, dsm, ndsm = [ds(x+"_100cm.tif") for x in ("DTM","DSM","nDSM")]
t, s, n = [x.GetGeoTransform() for x in (dtm, dsm, ndsm)]
w, h = dtm.RasterXSize, dtm.RasterYSize
tol = 1e-7
def close(a,b): return abs(a-b) <= tol
assert all(close(a,b) for a,b in zip(t,n)), "DTM/nDSM transforms differ"
assert (ndsm.RasterXSize,ndsm.RasterYSize)==(w,h), "DTM/nDSM dimensions differ"
assert all(close(t[i],s[i]) for i in (1,2,4,5)), "Pixel geometry differs"
assert close(t[2],0) and close(t[4],0) and close(t[1],1) and close(t[5],-1), "Not a north-up 1 m grid"
assert all(dtm.GetSpatialRef().IsSame(x.GetSpatialRef()) for x in (dsm,ndsm)), "CRS differs"
xf, yf = (t[0]-s[0])/s[1], (t[3]-s[3])/s[5]
x,y = round(xf),round(yf)
assert close(x,xf) and close(y,yf), "Non-integer offset: do not crop"
assert x>=0 and y>=0 and x+w<=dsm.RasterXSize and y+h<=dsm.RasterYSize, "Window exceeds DSM"
a, av = read(dtm,0,0,w,h)
b, bv = read(dsm,x,y,w,h)
c, cv = read(ndsm,0,0,w,h)
expected = av & bv
common = expected & cv
err = (b[common]-a[common])-c[common]
report = {
    "created": datetime.now().isoformat(),
    "note": "Read-only raster windows; no interpolation or raster modification.",
    "DSM_100cm_window_xywh": [x,y,w,h],
    "expected_valid": int(expected.sum()),
    "compared_cells": int(common.sum()),
    "validity_mask_mismatch_count": int(np.count_nonzero(expected != cv)),
    "differences_over_0_0001": int(np.count_nonzero(np.abs(err)>0.0001)),
    "max_abs_difference": float(np.max(np.abs(err))) if err.size else None,
    "rmse_difference": float(np.sqrt(np.mean(err**2))) if err.size else None,
    "negative_ndsm_thresholds": {}
}
for r in ("025","050","100"):
    report["negative_ndsm_thresholds"][r+"cm"] = neg_stats(ds("nDSM_"+r+"cm.tif"))
OUT.mkdir(parents=True, exist_ok=True)
path = OUT / ("P3_followup_QA_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".json")
path.write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
print(json.dumps(report,indent=2))
print("Saved:",path)
