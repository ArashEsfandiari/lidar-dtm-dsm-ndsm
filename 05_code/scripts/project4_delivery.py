"""Create a selective delivery archive; verify checksums and numerical results on another PC.
Run via runpy.run_path(script, run_name='__main__') in QGIS. No source files changed.
"""
from pathlib import Path
import csv, hashlib, json, zipfile, datetime, os, sys, runpy
ROOT=Path(__file__).resolve().parents[2]
PRODUCT='03_outputs/final_products/20261126_233914_930265'
MAPS='04_maps_figures/final_maps/revised_20261127_010157_621098'
HILL='03_outputs/final_products/map_hillshades_20261127_010157_621098'
VALID='03_outputs/validation/pointcloud_check_20261128_214258_018796'
PROFILES='04_maps_figures/profiles/numeric_20261126_235347_624210'
NAMES=[f'{m}_{r}cm' for r in ('025','050','100') for m in ('DTM','DSM','nDSM')]
STAMP=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def report(data):
    p=ROOT/'07_logs/qa_reports'/('P6_delivery_'+STAMP+'.json');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8');print(p)
def build():
    folders=['00_raw','01_metadata','03_outputs/rasters','03_outputs/rasters_common_extent','03_outputs/tables',PRODUCT,MAPS,HILL,VALID,'03_outputs/hillshade','04_maps_figures/profiles','04_maps_figures/comparison_charts','05_code','06_documentation','07_logs','P4_Atena/LiDAR_Analysis.gdb']
    required=[f'{folder}/{n}.tif' for folder in ['03_outputs/rasters','03_outputs/rasters_common_extent'] for n in NAMES]
    required += [f'{PRODUCT}/height_class_{r}cm.tif' for r in ('025','050','100')]+[f'{PRODUCT}/negative_artifacts_{r}cm.tif' for r in ('025','050','100')]+[PRODUCT+'/'+n for n in ['study_aoi.gpkg','hillshade_DTM_100cm.tif','resolution_comparison_v2.csv']]
    names=NAMES+[f'{m}_{r}cm' for m in ('height_class','negative_artifacts') for r in ('025','050','100')]+['hillshade_DTM_100cm']
    required += [f'{MAPS}/{n}.{ext}' for n in names for ext in ('png','pdf')]
    required += [PROFILES+'/'+n for n in ['lines.gpkg','profile_samples.csv']]
    required += ['00_raw/point_cloud/USGS_LPC_OR_OLCMetro_2019_A19_w2057n2776.laz','02_working/portland_utm.las','03_outputs/tables/height_control_points.csv','03_outputs/tables/mae_rmse_results.csv']
    required += ['06_documentation/Project4_'+a+'_updated.'+b for a,b in [('Report','docx'),('Report','pdf'),('Presentation','pptx'),('Presentation','pdf')]]
    required += [VALID+'/'+n for n in ['pointcloud_samples.csv','pointcloud_metrics.csv','raw_neighbor_points.csv']]
    required += ['03_outputs/tables/pointcloud_validation_summary.csv','03_outputs/tables/lidar_class_counts.csv','06_documentation/pointcloud_validation_addendum.md']
    required += [HILL+'/'+f'hillshade_{m}_{r}cm.tif' for m in ('DTM','DSM') for r in ('025','050','100')]
    required += ['05_code/scripts/project4_delivery.py','05_code/scripts/project4_verify_grid.py','README_delivery.md']
    missing=[s for s in required if not (ROOT/s).is_file() or (ROOT/s).stat().st_size==0]
    if missing: report({'status':'blocked','missing':missing});return
    files={ROOT/s for s in required}
    for f in folders:
        files.update(p for p in (ROOT/f).rglob('*') if p.is_file() and not p.is_symlink())
    for f in ['README.md','README_v2.md','README_delivery.md','Raw_Data_Link.txt','.gitignore','P4_LiDAR/P4_LiDAR.aprx','P4_LiDAR_QGis.qgz','P4_Atena/LiDAR_Analysis_backup.aprx','P4_Atena/LiDAR_Analysis_fromBackups.aprx']:
        if (ROOT/f).is_file():files.add(ROOT/f)
    files.update((ROOT/'03_outputs/validation').glob('control_points*'))
    files.update(ROOT.glob('project4_*.py'))
    files=sorted(p for p in files if p.is_file() and not p.is_symlink() and not p.name.startswith('~$') and p.name.lower() not in ('qa17.qgz','qa17.qgs') and p.suffix.lower() not in ('.lock','.pyc') and '__pycache__' not in p.parts)
    target=ROOT.parent/('Project4_Delivery_'+STAMP+'.zip'); tmp=target.with_suffix('.tmp')
    manifest=[]
    try:
        with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
            for p in files:
                name=p.relative_to(ROOT).as_posix(); before=p.stat(); h=digest(p);z.write(p,name);after=p.stat()
                if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise RuntimeError('File changed during packaging: '+name)
                manifest.append({'path':name,'bytes':before.st_size,'sha256':h})
            z.writestr('SHA256_MANIFEST.json',json.dumps(manifest,indent=2))
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() is not None:raise RuntimeError('Archive CRC check failed')
            for item in manifest:
                h=hashlib.sha256()
                with z.open(item['path']) as f:
                    for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
                if h.hexdigest()!=item['sha256']:raise RuntimeError('Archive SHA256 mismatch: '+item['path'])
        tmp.replace(target)
    except Exception:
        tmp.unlink(missing_ok=True);raise
    report({'status':'packaged','archive':str(target),'file_count':len(manifest),'archive_bytes':target.stat().st_size,'archive_sha256':digest(target),'independent_reproduction':'pending'})
    print(target)
def verify():
    import math
    from osgeo import gdal
    errors=[]; m=json.loads((ROOT/'SHA256_MANIFEST.json').read_text(encoding='utf-8'))
    for x in m:
        p=ROOT/x['path']
        if not p.is_file() or p.stat().st_size!=x['bytes'] or digest(p)!=x['sha256']:errors.append(x['path'])
    if errors:report({'status':'checksum_failed','errors':errors});return
    old=set((ROOT/'07_logs/qa_reports').glob('P3_final_QA_*.json'))
    runpy.run_path(str(ROOT/'05_code/scripts/project4_verify_grid.py'),run_name='__main__')
    fresh=set((ROOT/'07_logs/qa_reports').glob('P3_final_QA_*.json'))-old
    if len(fresh)!=1:report({'status':'failed','errors':['Expected exactly one fresh grid QA report']});return
    q=fresh.pop()
    qa=json.loads(q.read_text(encoding='utf-8'));errs=[]; checked=0; maxdiff=0
    ras=[gdal.Open(str(ROOT/'03_outputs/rasters_common_extent'/f'{n}.tif')) for n in NAMES]
    with (ROOT/PROFILES/'profile_samples.csv').open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    for row in rows:
        for n,ds in zip(NAMES,ras):
            c,r=gdal.ApplyGeoTransform(gdal.InvGeoTransform(ds.GetGeoTransform()),float(row['x']),float(row['y']));c,r=math.floor(c),math.floor(r)
            if not (0<=c<ds.RasterXSize and 0<=r<ds.RasterYSize):errs.append(n+': outside');continue
            b=ds.GetRasterBand(1);v=float(b.ReadAsArray(c,r,1,1)[0,0]); valid=bool(b.GetMaskBand().ReadAsArray(c,r,1,1)[0,0]) and math.isfinite(v) and v!=b.GetNoDataValue() and v!=-9999
            if not valid or not row[n]:errs.append(n+': missing');continue
            diff=abs(v-float(row[n]));maxdiff=max(maxdiff,diff);checked+=1
            if diff>0.01:errs.append(n+': discrepancy')
    passed=qa.get('pixel_qa_pass') is True and not errs and len(rows)==165 and checked==1485
    report({'status':'pass' if passed else 'failed','checksum_files':len(m),'grid_qa':str(q),'grid_pass':qa.get('pixel_qa_pass'),'profile_stations':len(rows),'profile_values_checked':checked,'profile_max_abs_difference_m':maxdiff,'errors':errs,'scope':'Recheck archived raster windows, nDSM and profile samples; not regeneration from source LAZ.'})
if __name__=='__main__':
    verify() if (ROOT/'SHA256_MANIFEST.json').is_file() else build()
