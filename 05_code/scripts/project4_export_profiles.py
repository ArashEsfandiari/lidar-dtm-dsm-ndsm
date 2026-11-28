"""Export existing profile lines and sample all nine common-grid rasters. QGIS console."""
from pathlib import Path
from osgeo import ogr, osr, gdal
import math, csv, json, datetime
ROOT=Path(r'C:\Users\OS\Desktop\University\s5\Laser_scanner\lidar_project')
stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
out=ROOT/'04_maps_figures'/'profiles'/('numeric_'+stamp); out.mkdir(parents=True)
src=ogr.Open(str(ROOT/'P4_Atena'/'LiDAR_Analysis.gdb'))
if not src: raise RuntimeError('Cannot open source geodatabase')
ly=src.GetLayerByName('Profile_Lines')
if ly is None or ly.GetSpatialRef() is None: raise RuntimeError('Profile_Lines or CRS missing')
a=ly.GetSpatialRef().Clone(); b=osr.SpatialReference(); b.ImportFromEPSG(26910)
for s in (a,b): s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
tr=osr.CoordinateTransformation(a,b)
pg=ogr.GetDriverByName('GPKG').CreateDataSource(str(out/'lines.gpkg'))
ol=pg.CreateLayer('profile_lines',b,ogr.wkbMultiLineString)
ol.CreateField(ogr.FieldDefn('source_fid',ogr.OFTInteger64)); ol.CreateField(ogr.FieldDefn('source_attributes',ogr.OFTString))
names=[f'{m}_{r}cm' for r in ('025','050','100') for m in ('DTM','DSM','nDSM')]
ras=[]
for n in names:
    ds=gdal.Open(str(ROOT/'03_outputs'/'rasters_common_extent'/(n+'.tif')))
    if ds is None: raise RuntimeError(n)
    s=osr.SpatialReference(wkt=ds.GetProjection()); s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    if not s.IsSame(b): raise RuntimeError('Unexpected raster CRS '+n)
    inv=gdal.InvGeoTransform(ds.GetGeoTransform()); ras.append((ds,inv,ds.GetRasterBand(1)))
def sample(x,y):
    vals=[]
    for ds,inv,band in ras:
        c,r=gdal.ApplyGeoTransform(inv,x,y); c,r=math.floor(c),math.floor(r)
        if not (0<=c<ds.RasterXSize and 0<=r<ds.RasterYSize): vals.append(''); continue
        v=float(band.ReadAsArray(c,r,1,1)[0,0]); ok=band.GetMaskBand().ReadAsArray(c,r,1,1)[0,0]
        vals.append(v if ok and math.isfinite(v) and v!=band.GetNoDataValue() and v!=-9999 else '')
    return vals
summary=[]
with (out/'profile_samples.csv').open('w',newline='',encoding='utf-8-sig') as fp:
    w=csv.writer(fp); w.writerow(['source_fid','part','distance_m','x','y']+names)
    for f in ly:
        fid=f.GetFID(); attrs=f.items(); g=f.GetGeometryRef().Clone(); g.Transform(tr)
        g=ogr.ForceToMultiLineString(g)
        fo=ogr.Feature(ol.GetLayerDefn()); fo.SetField('source_fid',fid); fo.SetField('source_attributes',json.dumps(attrs,ensure_ascii=False,default=str)); fo.SetGeometry(g)
        if ol.CreateFeature(fo)!=0: raise RuntimeError('Failed to export line')
        parts=[]
        for k in range(g.GetGeometryCount()):
            part=g.GetGeometryRef(k); length=part.Length(); ds=[i*.25 for i in range(int(length/.25)+1)]
            if length-ds[-1]>1e-8: ds.append(length)
            missing=0
            for dist in ds:
                pt=part.Value(dist); x,y=pt.GetX(),pt.GetY(); vals=sample(x,y); missing+=sum(v=='' for v in vals); w.writerow([fid,k,dist,x,y]+vals)
            parts.append({'part':k,'length_m':length,'samples':len(ds),'missing_values':missing})
        summary.append({'source_fid':fid,'attributes':attrs,'parts':parts})
pg=None
# Label source FIDs rather than guessing feature types; retain part breaks and source attributes.
report={'output':str(out),'features':summary,'method':'0.25 m stations per part plus endpoint; containing pixel; no interpolation; missing values blank','note':'Confirm labels from source attributes/map; no independent accuracy test.'}
p=ROOT/'07_logs'/'qa_reports'/('P5_profiles_'+stamp+'.json'); p.write_text(json.dumps(report,indent=2,ensure_ascii=False,default=str),encoding='utf-8'); print(p)
