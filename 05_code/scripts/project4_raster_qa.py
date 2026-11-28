"""Read-only QA for Project 4. Run inside the QGIS Python Console."""
from pathlib import Path
from datetime import datetime
import json
import math
import platform
import numpy as np
from osgeo import gdal, osr
from qgis.core import Qgis

ROOT = Path(r'C:\Users\OS\Desktop\University\s5\Laser_scanner\lidar_project')
RASTERS = ROOT / '03_outputs' / 'rasters'
OUT = ROOT / '07_logs' / 'qa_reports'
TOL = 1e-6
Z_TOL = 0.0001

def nearly(a, b):
    return bool(np.allclose(a, b, rtol=0, atol=TOL))

def read_block(band, y, h, w):
    a = band.ReadAsArray(0, y, w, h).astype(np.float64)
    badmask = band.GetMaskBand().ReadAsArray(0, y, w, h) == 0
    sentinel = a == -9999
    nonfinite = ~np.isfinite(a)
    return a, badmask, sentinel, nonfinite, ~(badmask | sentinel | nonfinite)

def audit():
    target = osr.SpatialReference()
    target.ImportFromEPSG(26910)
    if hasattr(target, 'SetAxisMappingStrategy'):
        target.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    report = {'created': datetime.now().isoformat(timespec='seconds'),
              'qgis': Qgis.QGIS_VERSION, 'gdal': gdal.VersionInfo('--version'),
              'os': platform.platform(), 'python': platform.python_version(),
              'notes': ['Counts use the full rectangular raster, not a polygon AOI.',
                        'Effective invalid cells are the union of GDAL mask, -9999 and non-finite values.',
                        'Valid values below zero are retained and counted, not edited.',
                        'Pair test assumes the original nDSM is an unclipped DSM minus DTM.'],
              'rasters': [], 'pairs': [], 'missing': [], 'errors': []}
    datasets, meta = {}, {}
    for suffix, res in [('025cm', .25), ('050cm', .5), ('100cm', 1.)]:
        for model in ['DTM', 'DSM', 'nDSM']:
            name = f'{model}_{suffix}.tif'
            p = RASTERS / name
            if not p.is_file():
                report['missing'].append(name)
                continue
            try:
                ds = gdal.Open(str(p), gdal.GA_ReadOnly)
                if ds is None:
                    raise RuntimeError('GDAL could not open raster')
                b = ds.GetRasterBand(1)
                w, h = ds.RasterXSize, ds.RasterYSize
                gt = ds.GetGeoTransform()
                corners = [gdal.ApplyGeoTransform(gt, x, y) for x,y in [(0,0),(w,0),(0,h),(w,h)]]
                bounds = [min(x for x,y in corners), min(y for x,y in corners), max(x for x,y in corners), max(y for x,y in corners)]
                srs = ds.GetSpatialRef()
                if srs and hasattr(srs, 'SetAxisMappingStrategy'):
                    srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
                horiz = srs.Clone() if srs else None
                if horiz and horiz.IsCompound():
                    horiz.StripVertical()
                crs_ok = bool(horiz and horiz.IsSame(target))
                mask_n = sentinel_n = nonfinite_n = invalid_n = unmasked_sentinel_n = neg_n = 0
                vmin, vmax = math.inf, -math.inf
                for y in range(0,h,256):
                    a, m, s, f, valid = read_block(b,y,min(256,h-y),w)
                    mask_n += int(m.sum()); sentinel_n += int(s.sum()); nonfinite_n += int(f.sum())
                    unmasked_sentinel_n += int((s & ~m).sum())
                    invalid_n += int((~valid).sum()); neg_n += int((valid & (a < 0)).sum())
                    if valid.any():
                        vals=a[valid]; vmin=min(vmin,float(vals.min())); vmax=max(vmax,float(vals.max()))
                nodata=b.GetNoDataValue()
                if nodata is not None and not math.isfinite(nodata): nodata=str(nodata)
                row = dict(name=name, expected_cell_m=res, columns=w, rows=h, total_cells=w*h,
                           transform=list(gt), bounds=bounds, crs_epsg26910=crs_ok,
                           crs_wkt=ds.GetProjection(), pixel_size_matches=nearly([gt[1],gt[2],gt[4],gt[5]],[res,0,0,-res]),
                           nodata_metadata=nodata, band_unit=b.GetUnitType(), data_type=gdal.GetDataTypeName(b.DataType),
                           gdal_mask_flags=b.GetMaskFlags(), mask_invalid=mask_n, minus9999_count=sentinel_n,
                           unmasked_minus9999=unmasked_sentinel_n, nonfinite_count=nonfinite_n,
                           effective_invalid=invalid_n, invalid_pct_full_rectangle=100*invalid_n/(w*h),
                           valid_negative_count=neg_n, valid_min=None if math.isinf(vmin) else vmin,
                           valid_max=None if math.isinf(vmax) else vmax, file_bytes=p.stat().st_size)
                datasets[name]=ds; meta[name]=row; report['rasters'].append(row)
                print('Checked:', name)
            except Exception as exc:
                report['errors'].append({'name':name,'error':str(exc)})
    ref=meta.get('DTM_100cm.tif')
    for row in report['rasters']:
        row['same_bounds_as_DTM_100cm']=nearly(row['bounds'],ref['bounds']) if ref else None
        row['same_origin_as_DTM_100cm']=nearly([row['transform'][0],row['transform'][3]],[ref['transform'][0],ref['transform'][3]]) if ref else None
    for suffix in ['025cm','050cm','100cm']:
        names=[f'{model}_{suffix}.tif' for model in ['DTM','DSM','nDSM']]
        if not all(n in meta for n in names): continue
        d,s,n=[meta[k] for k in names]
        ds=[datasets[k] for k in names]
        w,h=d['columns'],d['rows']
        aligned=all(r['columns']==w and r['rows']==h and nearly(r['transform'],d['transform']) and r['crs_epsg26910'] for r in [d,s,n])
        pair={'resolution':suffix,'same_grid_and_expected_crs':aligned,'tolerance_elevation_units':Z_TOL}
        if aligned:
            both=comp=maskdiff=errcount=0; maxerr=0.; sumsq=0.
            for y in range(0,h,256):
                blocks=[read_block(x.GetRasterBand(1),y,min(256,h-y),w) for x in ds]
                a,b,c=[x[0] for x in blocks]; va,vb,vc=[x[4] for x in blocks]
                expected=va & vb; ok=expected & vc
                both+=int(expected.sum()); maskdiff+=int((expected!=vc).sum()); comp+=int(ok.sum())
                if ok.any():
                    e=np.abs(c[ok]-(b[ok]-a[ok])); errcount+=int((e>Z_TOL).sum()); maxerr=max(maxerr,float(e.max())); sumsq+=float(np.dot(e,e))
            pair.update(expected_valid_count=both, compared_cells=comp, validity_mask_mismatch_count=maskdiff,
                        differences_over_tolerance=errcount, max_abs_difference=maxerr if comp else None,
                        rmse_difference=math.sqrt(sumsq/comp) if comp else None)
        report['pairs'].append(pair)
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT / ('P3_raster_QA_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.json')
    path.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    print('\nQA report saved:', path)
    return path

if __name__ == '__main__':
    audit()
