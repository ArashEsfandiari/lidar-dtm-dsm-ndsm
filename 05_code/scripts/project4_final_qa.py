"""Read-only QA for original and common-extent rasters; QGIS Python console.
Optional AOI: a verified single polygon/multipolygon layer in aoi_boundary.gpkg.
Does not edit raster files or infer AOI from valid data.
"""
from pathlib import Path
from datetime import datetime
import json
import math
import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()
ROOT = Path(r'C:\Users\OS\Desktop\University\s5\Laser_scanner\lidar_project')
SRC = ROOT / '03_outputs' / 'rasters'
DST = ROOT / '03_outputs' / 'rasters_common_extent'
# Set this only after confirming the polygon represents the true study area.
AOI = None  # e.g. ROOT / '03_outputs' / 'vectors' / 'aoi_boundary.gpkg'
XMIN, YMIN, XMAX, YMAX = 530181.008248822, 5023357.804478203, 531421.008248822, 5024596.804478203
SIZES = {'025cm': (0.25, 4960, 4956), '050cm': (0.5, 2480, 2478), '100cm': (1.0, 1240, 1239)}
MODELS = ('DTM', 'DSM', 'nDSM')
THRESHOLDS = (0, -0.01, -0.05, -0.1, -0.5, -1, -2, -5)
NODATA = -3.4028234663852886e38
TOL = 1e-4

def open_raster(path):
    ds = gdal.Open(str(path), gdal.GA_ReadOnly)
    if ds is None or ds.RasterCount != 1:
        raise RuntimeError(f'Cannot open single-band raster: {path}')
    return ds

def read(ds, x, y, w, h):
    band = ds.GetRasterBand(1)
    a = band.ReadAsArray(x, y, w, h)
    mask = band.GetMaskBand().ReadAsArray(x, y, w, h) == 0
    invalid = mask | ~np.isfinite(a) | (a == -9999)
    nd = band.GetNoDataValue()
    if nd is not None and math.isfinite(nd):
        invalid |= a == nd
    return a, invalid

def same_gt(a, b):
    return all(abs(x-y) < 1e-7 for x,y in zip(a,b))

def epsg_ok(ds):
    a = ds.GetSpatialRef()
    b = osr.SpatialReference(); b.ImportFromEPSG(26910)
    if a is None: return False
    a.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    b.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    return bool(a.IsSame(b))

def aoi_mask(ds):
    if AOI is None: return None
    source = ogr.Open(str(AOI), 0)
    if source is None or source.GetLayerCount() != 1:
        raise RuntimeError('AOI must be a readable single-layer polygon vector.')
    layer = source.GetLayer(0)
    src_srs = layer.GetSpatialRef()
    if src_srs is None: raise RuntimeError('AOI CRS missing.')
    src_srs = src_srs.Clone(); src_srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    dst_srs = ds.GetSpatialRef(); dst_srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    transform = osr.CoordinateTransformation(src_srs, dst_srs)
    memvec = ogr.GetDriverByName('Memory').CreateDataSource('aoi')
    target = memvec.CreateLayer('aoi', dst_srs, ogr.wkbUnknown)
    count = 0
    for feature in layer:
        geom = feature.GetGeometryRef()
        if geom is None or geom.IsEmpty() or not geom.IsValid(): raise RuntimeError('Invalid AOI geometry.')
        if ogr.GT_Flatten(geom.GetGeometryType()) not in (ogr.wkbPolygon, ogr.wkbMultiPolygon):
            raise RuntimeError('AOI geometry must be polygonal.')
        geom = geom.Clone()
        if geom.Transform(transform) != 0: raise RuntimeError('AOI reprojection failed.')
        f = ogr.Feature(target.GetLayerDefn()); f.SetGeometry(geom); target.CreateFeature(f); count += 1
    if not count: raise RuntimeError('AOI has no features.')
    mem = gdal.GetDriverByName('MEM').Create('', ds.RasterXSize, ds.RasterYSize, 1, gdal.GDT_Byte)
    mem.SetGeoTransform(ds.GetGeoTransform()); mem.SetProjection(ds.GetProjection())
    mem.GetRasterBand(1).Fill(0)
    if gdal.RasterizeLayer(mem, [1], target, burn_values=[1]) != 0: raise RuntimeError('AOI rasterization failed.')
    return mem

def main():
    report = {'created': datetime.now().isoformat(), 'source_folder': str(SRC), 'common_folder': str(DST),
              'bounds': [XMIN,YMIN,XMAX,YMAX], 'aoi_path': str(AOI) if AOI else None,
              'notes': ['AOI statistics, if available, use pixel-center inclusion and only the common rectangle.',
                        'NoData includes GDAL mask, metadata sentinel, -9999 and nonfinite values.',
                        'Negative thresholds are in stored Z units; vertical units not established by this script.',
                        'No input rasters modified.'], 'rasters': [], 'pairs': [], 'errors': []}
    for res,(cell,w,h) in SIZES.items():
        try:
            originals = {m:open_raster(SRC/f'{m}_{res}.tif') for m in MODELS}
            copies = {m:open_raster(DST/f'{m}_{res}.tif') for m in MODELS}
            gt = (XMIN,cell,0,YMAX,0,-cell)
            offsets = {}
            for m,ds in copies.items():
                if (ds.RasterXSize,ds.RasterYSize)!=(w,h) or not same_gt(ds.GetGeoTransform(),gt) or not epsg_ok(ds):
                    raise RuntimeError(f'Unexpected common geometry or CRS: {m}_{res}')
                old = originals[m]; t = old.GetGeoTransform()
                if not epsg_ok(old) or not same_gt((0,t[1],t[2],0,t[4],t[5]),(0,cell,0,0,0,-cell)):
                    raise RuntimeError(f'Unexpected original geometry or CRS: {m}_{res}')
                xf,yf=(XMIN-t[0])/cell,(t[3]-YMAX)/cell
                x,y=round(xf),round(yf)
                if abs(xf-x)>1e-6 or abs(yf-y)>1e-6 or min(x,y)<0 or x+w>old.RasterXSize or y+h>old.RasterYSize:
                    raise RuntimeError(f'Invalid source window: {m}_{res}')
                offsets[m]=(x,y)
            stats={m:{'name':f'{m}_{res}.tif','columns':w,'rows':h,'total_cells':w*h,'source_window':[*offsets[m],w,h],
                      'crs_epsg26910':True,'nodata_metadata':copies[m].GetRasterBand(1).GetNoDataValue(),
                      'data_type':gdal.GetDataTypeName(copies[m].GetRasterBand(1).DataType),
                      'validity_mismatches':0,'valid_pixel_value_mismatches':0,'invalid_cells':0,'aoi_cells':0,'aoi_invalid_cells':0,
                      'valid_min':None,'valid_max':None,'file_bytes':(DST/f'{m}_{res}.tif').stat().st_size} for m in MODELS}
            neg={str(t):0 for t in THRESHOLDS}
            neg_aoi={str(t):0 for t in THRESHOLDS}
            pair={'resolution':res,'compared_cells':0,'validity_mask_mismatch_count':0,'differences_over_tolerance':0,'max_abs_difference':0.0}
            ss=0.0
            aoi=None
            if AOI is not None:
                try: aoi=aoi_mask(copies['DTM'])
                except Exception as exc: report['errors'].append(f'AOI {res}: {exc}')
            for y in range(0,h,128):
                n=min(128,h-y); values={}; invalid={}
                inside=aoi.ReadAsArray(0,y,w,n)!=0 if aoi is not None else None
                for m in MODELS:
                    a,bad=read(copies[m],0,y,w,n); ox,oy=offsets[m]
                    old,oldbad=read(originals[m],ox,oy+y,w,n)
                    values[m],invalid[m]=a,bad; s=stats[m]; good=~bad
                    s['validity_mismatches']+=int(np.count_nonzero(bad!=oldbad))
                    s['valid_pixel_value_mismatches']+=int(np.count_nonzero(good & ~oldbad & (a!=old)))
                    s['invalid_cells']+=int(np.count_nonzero(bad))
                    if good.any():
                        lo,hi=float(a[good].min()),float(a[good].max())
                        s['valid_min']=lo if s['valid_min'] is None else min(s['valid_min'],lo)
                        s['valid_max']=hi if s['valid_max'] is None else max(s['valid_max'],hi)
                    if inside is not None:
                        s['aoi_cells']+=int(np.count_nonzero(inside)); s['aoi_invalid_cells']+=int(np.count_nonzero(inside & bad))
                    if m=='nDSM':
                        for t in THRESHOLDS:
                            neg[str(t)]+=int(np.count_nonzero(good & (a<t)))
                            if inside is not None: neg_aoi[str(t)]+=int(np.count_nonzero(inside & good & (a<t)))
                expected=~(invalid['DSM']|invalid['DTM']); actual=~invalid['nDSM']
                pair['validity_mask_mismatch_count']+=int(np.count_nonzero(expected!=actual))
                good=expected & actual
                if good.any():
                    diff=values['nDSM'][good].astype('float64')-(values['DSM'][good].astype('float64')-values['DTM'][good].astype('float64'))
                    pair['compared_cells']+=int(diff.size); pair['differences_over_tolerance']+=int(np.count_nonzero(abs(diff)>TOL))
                    pair['max_abs_difference']=max(pair['max_abs_difference'],float(abs(diff).max())); ss+=float(np.dot(diff,diff))
            for m,s in stats.items():
                s['valid_cells']=w*h-s['invalid_cells']; s['nodata_rectangle_pct']=100*s['invalid_cells']/(w*h)
                s['nodata_aoi_pct']=100*s['aoi_invalid_cells']/s['aoi_cells'] if s['aoi_cells'] else None
                s['copy_pass']=(s['validity_mismatches']==0 and s['valid_pixel_value_mismatches']==0 and s['valid_cells']>0 and s['nodata_metadata']==NODATA and s['data_type']=='Float32')
                if m=='nDSM':
                    s['negative_counts']=neg; s['negative_pct_of_valid']={k:100*v/s['valid_cells'] if s['valid_cells'] else None for k,v in neg.items()}
                    av=s['aoi_cells']-s['aoi_invalid_cells']; s['negative_aoi_counts']=neg_aoi if av else None
                    s['negative_aoi_pct_of_valid']={k:100*v/av for k,v in neg_aoi.items()} if av else None
                report['rasters'].append(s)
            pair['rmse_difference']=math.sqrt(ss/pair['compared_cells']) if pair['compared_cells'] else None
            pair['pass']=bool(pair['compared_cells'] and pair['validity_mask_mismatch_count']==0 and pair['differences_over_tolerance']==0)
            report['pairs'].append(pair)
            print(f'{res}: copy PASS = {all(s["copy_pass"] for s in stats.values())}, nDSM PASS = {pair["pass"]}')
        except Exception as exc:
            report['errors'].append(f'{res}: {exc}'); print(f'ERROR {res}: {exc}')
    report['pixel_qa_pass']=len(report['rasters'])==9 and len(report['pairs'])==3 and all(s['copy_pass'] for s in report['rasters']) and all(p['pass'] for p in report['pairs'])
    report['aoi_status']='not supplied' if AOI is None else ('computed' if len(report['rasters'])==9 and all(s['aoi_cells'] for s in report['rasters']) else 'incomplete')
    out=ROOT/'07_logs'/'qa_reports'/f'P3_final_QA_{datetime.now():%Y%m%d_%H%M%S_%f}.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print('Report:',out,'Pixel QA:',report['pixel_qa_pass'],'AOI:',report['aoi_status'])

if __name__=='__main__': main()
