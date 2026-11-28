"""P4 raw LAS cross-check. Run in QGIS Python console; original inputs read only."""
from pathlib import Path
from datetime import datetime
from collections import Counter
import csv, json, math, struct, hashlib
import numpy as np
from osgeo import gdal, ogr, osr

ROOT = Path(r'C:\Users\OS\Desktop\University\s5\Laser_scanner\lidar_project')
RAW = ROOT/'00_raw'/'USGS_LPC_OR_OLCMetro_2019_A19_w2057n2776.las'
POINTS = ROOT/'03_outputs'/'validation'/'control_points_sampled.shp'
TABLE = ROOT/'03_outputs'/'tables'/'height_control_points.csv'
RASTERS = ROOT/'03_outputs'/'rasters_common_extent'
RADIUS = 0.5
RES = ('025cm','050cm','100cm')
MODELS = ('DTM','DSM','nDSM')


def srs(code):
    s = osr.SpatialReference(); s.ImportFromEPSG(code)
    s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    return s


def read_las(path):
    # LAS 1.4 point format 6, verified in the earlier header report.
    with path.open('rb') as f:
        h = f.read(375)
        if len(h)<375 or h[:4]!=b'LASF' or tuple(h[24:26])!=(1,4) or h[104]!=6:
            raise ValueError('Expected uncompressed LAS 1.4 format 6')
        offset, vlrs = struct.unpack_from('<II',h,96)
        header_size = struct.unpack_from('<H',h,94)[0]
        length = struct.unpack_from('<H',h,105)[0]
        count = struct.unpack_from('<Q',h,247)[0]
        scales = np.array(struct.unpack_from('<3d',h,131)); offsets=np.array(struct.unpack_from('<3d',h,155))
        if count!=9528105 or length<30 or offset+count*length>path.stat().st_size or np.any(scales<=0):
            raise ValueError('Unexpected LAS point count/record size')
        f.seek(header_size); wkts=[]
        for _ in range(vlrs):
            b=f.read(54)
            if len(b)!=54: raise ValueError('Truncated VLR')
            user=b[2:18].split(b'\0')[0]; rid,n=struct.unpack_from('<HH',b,18)
            data=f.read(n)
            if f.tell()>offset: raise ValueError('Invalid VLR extent')
            if user==b'LASF_Projection' and rid==2112: wkts.append(data.decode('utf-8',errors='strict').rstrip('\0'))
        if not wkts: raise ValueError('Missing embedded source WKT')
        sr=osr.SpatialReference(); sr.ImportFromWkt(wkts[0]); sr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        if not sr.IsCompound() or sr.GetAuthorityCode('VERT_CS')!='5703':
            # Some GDAL versions expose compound WKT authority differently.
            if 'NAVD88' not in wkts[0] or '5703' not in wkts[0]: raise ValueError('Unexpected vertical CRS')
        horiz=sr.Clone(); horiz.StripVertical(); horiz.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        if not horiz.IsSame(srs(6350)): raise ValueError('Unexpected raw horizontal CRS')
    dtype=np.dtype({'names':['x','y','z','returns','flags','cls'],'formats':['<i4','<i4','<i4','u1','u1','u1'],'offsets':[0,4,8,14,15,16],'itemsize':length})
    return np.memmap(path,mode='r',dtype=dtype,offset=offset,shape=(count,)),scales,offsets,wkts[0]


def controls():
    with TABLE.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    labels={r['ID'].strip():r['class'].strip().lower() for r in rows}
    if len(rows)!=24 or len(labels)!=24 or Counter(labels.values())!=Counter({'ground':8,'building':8,'vegetation':8}):
        raise ValueError('Expected 24 control points: eight per class')
    ds=ogr.Open(str(POINTS),0); layer=ds.GetLayer(0)
    sr=layer.GetSpatialRef()
    if sr is None: raise ValueError('Missing control point CRS')
    sr=sr.Clone(); sr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    tr=osr.CoordinateTransformation(sr,srs(26910)); inv=osr.CoordinateTransformation(srs(26910),srs(6350))
    field=next(n.GetName() for n in layer.schema if n.GetName().lower()=='id')
    out=[]; seen=set()
    for f in layer:
        ident=str(f.GetField(field)).strip(); g=f.GetGeometryRef()
        if ident in seen or ident not in labels or g is None or ogr.GT_Flatten(g.GetGeometryType())!=ogr.wkbPoint: raise ValueError('Invalid control point')
        g=g.Clone()
        if g.Transform(tr)!=0: raise ValueError('Control transformation failed')
        x,y=g.GetX(),g.GetY(); sx,sy,_=inv.TransformPoint(x,y)
        out.append(dict(ID=ident,cls=labels[ident],x=x,y=y,sx=sx,sy=sy)); seen.add(ident)
    if seen!=set(labels): raise ValueError('Missing control IDs')
    return sorted(out,key=lambda p:p['ID'])


def nearby(cloud,scales,offsets,pts):
    # Coarse search in source Albers (2 m square); exact radius in target UTM.
    # Source Z is not transformed. Exclude nothing from literal raw references.
    tr=osr.CoordinateTransformation(srs(6350),srs(26910))
    chunks={p['ID']:[] for p in pts}; classes=Counter(); flags=Counter()
    for lo in range(0,len(cloud),500000):
        a=cloud[lo:lo+500000]
        x=a['x'].astype('float64')*scales[0]+offsets[0]; y=a['y'].astype('float64')*scales[1]+offsets[1]
        classes.update({i:int(n) for i,n in enumerate(np.bincount(a['cls'],minlength=256)) if n})
        flags['withheld']+=int(np.count_nonzero(a['flags']&4))
        for p in pts:
            ix=np.flatnonzero((abs(x-p['sx'])<=2)&(abs(y-p['sy'])<=2))
            if not len(ix): continue
            xy=np.asarray(tr.TransformPoints(list(zip(x[ix].tolist(),y[ix].tolist()))))
            d=np.hypot(xy[:,0]-p['x'],xy[:,1]-p['y']); keep=d<=RADIUS+1e-10; ix=ix[keep]
            for j,dist in zip(ix,d[keep]):
                q=a[j]; chunks[p['ID']].append(dict(index=int(lo+j),d=float(dist),z=float(q['z'])*scales[2]+offsets[2],cls=int(q['cls']),ret=int(q['returns']&15),flags=int(q['flags'])))
    for v in chunks.values(): v.sort(key=lambda q:(q['d'],q['index']))
    return chunks,classes,flags


def eligible(q): return not (q['flags']&4) and q['cls'] not in (7,18,9) and q['ret']>0


def ref(qs):
    return {'count':len(qs),'nearest':qs[0]['z'] if qs else None,'nearest_distance_m':qs[0]['d'] if qs else None,'median5':float(np.median([q['z'] for q in qs[:5]])) if len(qs)>=5 else None,'fifth_distance_m':qs[4]['d'] if len(qs)>=5 else None,'indices':[q['index'] for q in qs[:5]],'classes':[q['cls'] for q in qs[:5]]}


def raster_sources():
    out={}
    for m in MODELS:
        for r in RES:
            name=f'{m}_{r}'; ds=gdal.Open(str(RASTERS/(name+'.tif')),gdal.GA_ReadOnly)
            if ds is None: raise ValueError('Missing '+name)
            sr=ds.GetSpatialRef(); sr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
            c=int(r[:3])/100; gt=ds.GetGeoTransform(); expected=(530181.008248822,c,0,5024596.804478203,0,-c)
            if not sr.IsSame(srs(26910)) or any(abs(a-b)>1e-6 for a,b in zip(gt,expected)) or (ds.RasterXSize,ds.RasterYSize)!=(round(1240/c),round(1239/c)): raise ValueError('Unexpected grid '+name)
            out[name]=ds
    return out


def value(ds,x,y):
    gt=ds.GetGeoTransform(); i=math.floor((x-gt[0])/gt[1]); j=math.floor((y-gt[3])/gt[5])
    if not (0<=i<ds.RasterXSize and 0<=j<ds.RasterYSize): return None
    b=ds.GetRasterBand(1); v=float(b.ReadAsArray(i,j,1,1)[0,0]); nd=b.GetNoDataValue()
    if not math.isfinite(v) or v==nd or b.GetMaskBand().ReadAsArray(i,j,1,1)[0,0]==0: return None
    return v


def write_csv(path,rows):
    if not rows: return
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(rows)


def metric(rows,model,res,method,group):
    rr=[r for r in rows if r['model']==model and r['resolution']==res and r['method']==method and (group=='all_applicable' or r['class']==group)]
    rr=[r for r in rr if r['status']!='not_applicable']; e=np.array([r['error_m'] for r in rr if r['error_m'] is not None],dtype=float)
    return dict(model=model,resolution=res,method=method,group=group,n_expected=len(rr),n_valid=len(e),n_missing_reference=sum(r['reference_m'] is None for r in rr),n_missing_raster=sum(r['raster_m'] is None for r in rr),MAE_m=float(np.mean(abs(e))) if len(e) else None,RMSE_m=float(np.sqrt(np.mean(e*e))) if len(e) else None,Bias_m=float(np.mean(e)) if len(e) else None,median_abs_m=float(np.median(abs(e))) if len(e) else None)


def main():
    gdal.UseExceptions(); ogr.UseExceptions(); osr.UseExceptions()
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f'); logs=ROOT/'07_logs'/'qa_reports'; logs.mkdir(parents=True,exist_ok=True)
    report={'status':'running','source':str(RAW),'radius_m':RADIUS,'limitations':['Same source used to build rasters; not independent accuracy.','Raw nearest/median references may mix returns or classes.','Class-aware ground uses class 2; surface uses first returns excluding noise, water and withheld.','nDSM candidate references require local ground and surface support; roof/vegetation candidates need manual edge review.','No ground borrowing beyond 0.5 m; missing reference remains missing.','Raw Z unchanged; horizontal coordinates transformed only.']}
    try:
        pts=controls(); cloud,sc,off,wkt=read_las(RAW); rs=raster_sources()
        sha=hashlib.sha256()
        with RAW.open('rb') as f:
            for block in iter(lambda:f.read(1024*1024),b''): sha.update(block)
        report['raw_sha256']=sha.hexdigest(); report['source_wkt']=wkt
        print('Scanning raw LAS...'); near,counts,flags=nearby(cloud,sc,off,pts)
        report['point_count']=len(cloud); report['class_counts']={str(k):v for k,v in sorted(counts.items())}; report['flags']=dict(flags)
        rows=[]; detail=[]; all_candidates=[]
        methods=('raw_nearest','raw_median5','class_aware_nearest','class_aware_median5')
        for p in pts:
            qs=near[p['ID']]; ground=[q for q in qs if eligible(q) and q['cls']==2]; surface=[q for q in qs if eligible(q) and q['ret']==1]
            refs={'raw':ref(qs),'ground':ref(ground),'surface':ref(surface)}
            vals={k:value(ds,p['x'],p['y']) for k,ds in rs.items()}
            detail.append({'ID':p['ID'],'class':p['cls'],'x':p['x'],'y':p['y'],'references':refs,'rasters':vals})
            for q in qs: all_candidates.append({'ID':p['ID'],**q,'ground_eligible':eligible(q) and q['cls']==2,'surface_eligible':eligible(q) and q['ret']==1})
            for m in MODELS:
                for r in RES:
                    v=vals[f'{m}_{r}']
                    for method in methods:
                        stat='median5' if method.endswith('median5') else 'nearest'; aware=method.startswith('class_aware'); z=None
                        applicable=not (m=='DTM' and p['cls']!='ground') and not (m=='nDSM' and not aware)
                        if applicable:
                            if m=='nDSM':
                                a,b=refs['surface'][stat],refs['ground'][stat]
                                if a is not None and b is not None: z=a-b
                            else: z=refs['ground' if m=='DTM' else 'surface'][stat] if aware else refs['raw'][stat]
                        status='not_applicable' if not applicable else 'missing_reference' if z is None else 'missing_raster' if v is None else 'candidate_review' if m=='nDSM' and p['cls']!='ground' else 'compared'
                        rows.append(dict(ID=p['ID'],**{'class':p['cls']},model=m,resolution=r,method=method,reference_m=z,raster_m=v,error_m=v-z if z is not None and v is not None and applicable else None,status=status))
        # Candidate nDSM values on roofs/vegetation are explicitly provisional.
        metrics=[metric(rows,m,r,method,group) for m in MODELS for r in RES for method in methods for group in ('ground','building','vegetation','all_applicable')]
        out=ROOT/'03_outputs'/'validation'/('pointcloud_check_'+stamp); out.mkdir(parents=True)
        write_csv(out/'pointcloud_samples.csv',rows); write_csv(out/'pointcloud_metrics.csv',metrics); write_csv(out/'raw_neighbor_points.csv',all_candidates)
        report.update(status='completed',output=str(out),controls=detail,metrics=metrics,coverage=dict(Counter(r['status'] for r in rows)),primary_method='class_aware_median5; raw_median5 and raw_nearest also recorded per original documents',ndsm_metrics_status='provisional where local ground/surface reference exists; manual review required for non-ground points',notes='Metrics include provisional nDSM candidates and must not be labeled independent accuracy.')
    except Exception as e:
        report.update(status='failed',error=repr(e)); raise
    finally:
        path=logs/('P4_pointcloud_validation_'+stamp+'.json'); path.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8'); print('Report:',path)

if __name__=='__main__': main()
