"""QGIS Python Console: crop existing rasters to their shared 1 m-aligned extent.
Original files are read-only; no resampling. Creates a new output directory.
"""
from pathlib import Path
from osgeo import gdal, osr
import json, math
from datetime import datetime

gdal.UseExceptions()
root = Path(r'C:\Users\OS\Desktop\University\s5\Laser_scanner\lidar_project')
src = root / '03_outputs' / 'rasters'
out = root / '03_outputs' / 'rasters_common_extent'
qa = root / '07_logs' / 'qa_reports'

def integer(v):
    n = round(v)
    if not math.isclose(v, n, rel_tol=0, abs_tol=1e-6):
        raise ValueError(f'Not an integer pixel offset: {v}')
    return int(n)

def main():
    target = osr.SpatialReference(); target.ImportFromEPSG(26910)
    datasets = {}
    for suffix, cell in [('025cm', .25), ('050cm', .5), ('100cm', 1.)]:
        for model in ('DTM','DSM','nDSM'):
            name = f'{model}_{suffix}.tif'
            ds = gdal.Open(str(src / name), gdal.GA_ReadOnly)
            gt = ds.GetGeoTransform()
            sr = ds.GetSpatialRef()
            if not sr or not sr.IsSame(target) or not all(abs(a-b)<1e-8 for a,b in zip((gt[1],gt[2],gt[4],gt[5]),(cell,0,0,-cell))):
                raise ValueError(f'Unexpected CRS or grid: {name}')
            datasets[name] = ds
    ref = datasets['DTM_100cm.tif']; g = ref.GetGeoTransform()
    xmin, ymax = g[0], g[3]
    xmax = xmin + ref.RasterXSize; ymin = ymax - ref.RasterYSize
    windows = {}
    for name, ds in datasets.items():
        t = ds.GetGeoTransform(); c = t[1]
        x,y,w,h = integer((xmin-t[0])/c), integer((t[3]-ymax)/c), integer((xmax-xmin)/c), integer((ymax-ymin)/c)
        if min(x,y)<0 or min(w,h)<=0 or x+w>ds.RasterXSize or y+h>ds.RasterYSize:
            raise ValueError(f'Common extent not covered: {name}')
        windows[name] = [x,y,w,h]
    if out.exists():
        raise FileExistsError(f'Will not overwrite existing directory: {out}')
    out.mkdir(); qa.mkdir(parents=True, exist_ok=True)
    results = []
    for name, ds in datasets.items():
        win=windows[name]; path=out/name
        dest = gdal.Translate(str(path), ds, format='GTiff', srcWin=win, creationOptions=['COMPRESS=LZW','TILED=YES','PREDICTOR=3'])
        dest = None
        check = gdal.Open(str(path), gdal.GA_ReadOnly)
        t=check.GetGeoTransform(); c=t[1]
        bounds=[t[0],t[3]-check.RasterYSize*c,t[0]+check.RasterXSize*c,t[3]]
        if any(abs(a-b)>1e-6 for a,b in zip(bounds,[xmin,ymin,xmax,ymax])) or (check.RasterXSize,check.RasterYSize)!=tuple(win[2:]):
            raise ValueError(f'Output geometry mismatch: {name}')
        results.append({'name':name,'source_window':win,'bounds':bounds,'transform':list(t),'columns':check.RasterXSize,'rows':check.RasterYSize,'nodata':check.GetRasterBand(1).GetNoDataValue()})
        check=None
        print('Created:', path)
    report=qa/f'P3_common_grid_{datetime.now():%Y%m%d_%H%M%S_%f}.json'
    report.write_text(json.dumps({'method':'GDAL Translate srcWin, no resampling','reference':'DTM_100cm.tif','bounds':[xmin,ymin,xmax,ymax],'outputs':results,'note':'Output geometry checked; pixel-level QA and AOI coverage remain separate.'},indent=2),encoding='utf-8')
    print('Report:',report)

if __name__=='__main__':
    main()
