"""Project 4: AOI coverage, derivative rasters, and final comparison.
Run in QGIS Python Console. Never edits original inputs.
AOI is a nominal 1 km tile inferred from raw LAS header, NOT an official tile index.
"""
from pathlib import Path
from datetime import datetime
import csv, json, math
import numpy as np
from osgeo import gdal, ogr, osr
gdal.UseExceptions()

ROOT = Path(r"C:\Users\OS\Desktop\University\s5\Laser_scanner\lidar_project")
SRC = ROOT / "03_outputs" / "rasters_common_extent"
TABLES = ROOT / "03_outputs" / "tables"
# Set to a verified single-layer AOI polygon file only if available.
OFFICIAL_AOI = None
RES = {"025cm": .25, "050cm": .5, "100cm": 1.}
MODELS = ("DTM", "DSM", "nDSM")
BOUNDS = (530181.008248822, 5023357.804478203, 531421.008248822, 5024596.804478203)
NOMINAL = (-2057000., 2776000., -2056000., 2777000.)
THRESH = (0, -.01, -.05, -.1, -.5, -1., -2., -5.)

def srs(code):
    s = osr.SpatialReference()
    s.ImportFromEPSG(code)
    s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    return s

def read(ds, x, y, w, h):
    b = ds.GetRasterBand(1)
    v = b.ReadAsArray(x, y, w, h)
    bad = (b.GetMaskBand().ReadAsArray(x,y,w,h)==0) | ~np.isfinite(v) | (v==-9999)
    nd = b.GetNoDataValue()
    if nd is not None: bad |= v==nd
    return v, bad

def make_aoi(path):
    target = srs(26910)
    drv = ogr.GetDriverByName("GPKG")
    ds = drv.CreateDataSource(str(path))
    layer = ds.CreateLayer("study_aoi", target, ogr.wkbMultiPolygon)
    layer.CreateField(ogr.FieldDefn("basis", ogr.OFTString))
    if OFFICIAL_AOI:
        inp = ogr.Open(str(OFFICIAL_AOI), 0)
        if inp is None or inp.GetLayerCount()!=1: raise RuntimeError("Invalid AOI file")
        il = inp.GetLayer(0)
        src = il.GetSpatialRef()
        if src is None: raise RuntimeError("Missing AOI CRS")
        src = src.Clone(); src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        tr = osr.CoordinateTransformation(src,target)
        geoms = []
        for f in il:
            g = f.GetGeometryRef().Clone()
            if g.IsEmpty() or not g.IsValid() or ogr.GT_Flatten(g.GetGeometryType()) not in (ogr.wkbPolygon,ogr.wkbMultiPolygon):
                raise RuntimeError("Invalid AOI geometry")
            if g.Transform(tr)!=0: raise RuntimeError("AOI transform failed")
            geoms.append(g)
        basis = "User-supplied verified AOI"
    else:
        x0,y0,x1,y1 = NOMINAL
        ring = ogr.Geometry(ogr.wkbLinearRing)
        # Densify edges before projecting the nominal tile.
        corners = [(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]
        for (ax,ay),(bx,by) in zip(corners,corners[1:]):
            for i in range(100):
                ring.AddPoint_2D(ax+(bx-ax)*i/100,ay+(by-ay)*i/100)
        ring.AddPoint_2D(x0,y0)
        g = ogr.Geometry(ogr.wkbPolygon); g.AddGeometry(ring)
        if g.Transform(osr.CoordinateTransformation(srs(6350),target))!=0:
            raise RuntimeError("Nominal AOI transformation failed")
        geoms = [g]
        basis = "Inferred nominal tile from source header; not official index"
    if not geoms: raise RuntimeError("AOI empty")
    union = None
    for g in geoms:
        union = g.Clone() if union is None else union.Union(g)
    if union is None or union.IsEmpty() or not union.IsValid(): raise RuntimeError("AOI union invalid")
    feat = ogr.Feature(layer.GetLayerDefn())
    feat.SetField("basis",basis)
    feat.SetGeometry(ogr.ForceToMultiPolygon(union.Clone()))
    if layer.CreateFeature(feat)!=0: raise RuntimeError("AOI write failed")
    area = union.GetArea()
    feat=None; layer=None; ds=None
    return basis, area

def mask_for(ds, vector):
    v = ogr.Open(str(vector),0)
    layer=v.GetLayer(0)
    m=gdal.GetDriverByName("MEM").Create("",ds.RasterXSize,ds.RasterYSize,1,gdal.GDT_Byte)
    m.SetGeoTransform(ds.GetGeoTransform()); m.SetProjection(ds.GetProjection())
    m.GetRasterBand(1).Fill(0)
    if gdal.RasterizeLayer(m,[1],layer,burn_values=[1])!=0: raise RuntimeError("Rasterize AOI failed")
    return m

def new_byte(path, ref, description):
    ds=gdal.GetDriverByName("GTiff").Create(str(path),ref.RasterXSize,ref.RasterYSize,1,gdal.GDT_Byte,
                                           options=["COMPRESS=LZW","TILED=YES"])
    ds.SetGeoTransform(ref.GetGeoTransform()); ds.SetProjection(ref.GetProjection())
    b=ds.GetRasterBand(1); b.SetNoDataValue(255); b.SetDescription(description)
    return ds

def get_raster(model,res):
    ds=gdal.Open(str(SRC/f"{model}_{res}.tif"),gdal.GA_ReadOnly)
    if ds is None or ds.RasterCount!=1: raise RuntimeError("Missing raster")
    gt=ds.GetGeoTransform(); c=RES[res]
    expected=(BOUNDS[0],c,0,BOUNDS[3],0,-c)
    actual=ds.GetSpatialRef()
    if actual is None: raise RuntimeError("Missing raster CRS")
    actual.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    if not actual.IsSame(srs(26910)) or any(abs(a-b)>1e-7 for a,b in zip(gt,expected)) or (ds.RasterXSize,ds.RasterYSize)!=(round(1240/c),round(1239/c)):
        raise RuntimeError(f"Unexpected common grid: {model} {res}")
    return ds

def read_csv(path):
    if not path.exists(): return []
    with path.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))

def sample_check(out):
    pts=ROOT/"03_outputs"/"validation"/"control_points_sampled.shp"
    rows=read_csv(TABLES/"height_control_points.csv")
    if not pts.exists() or not rows: return {"status":"not checked; input missing"}
    v=ogr.Open(str(pts),0); layer=v.GetLayer(0)
    sr=layer.GetSpatialRef()
    if sr is None: return {"status":"point CRS missing"}
    sr=sr.Clone(); sr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    tr=osr.CoordinateTransformation(sr,srs(26910))
    names=[f.GetName() for f in layer.schema]
    id_field=next((n for n in names if n.lower()=="id"),None)
    if id_field is None: return {"status":"ID field not found","fields":names}
    samples={}
    for f in layer:
        ident=str(f.GetField(id_field)).strip()
        if ident in samples: raise RuntimeError("Duplicate point ID")
        geom=f.GetGeometryRef()
        if geom is None or ogr.GT_Flatten(geom.GetGeometryType())!=ogr.wkbPoint: raise RuntimeError("Non-point feature")
        g=geom.Clone()
        if g.Transform(tr)!=0: raise RuntimeError("Point transformation failed")
        samples[ident]=(g.GetX(),g.GetY())
    rasters={f"{m}_{r}":get_raster(m,r) for r in RES for m in MODELS}
    result=[]; missing=0; mismatch=0; compared=0
    for row in rows:
        ident=row["ID"].strip()
        if ident not in samples: missing+=9; continue
        x,y=samples[ident]
        item={"ID":ident,"class":row["class"],"X":x,"Y":y}
        for name,ds in rasters.items():
            gt=ds.GetGeoTransform()
            col=math.floor((x-gt[0])/gt[1]); rr=math.floor((gt[3]-y)/(-gt[5]))
            val=None
            if 0<=col<ds.RasterXSize and 0<=rr<ds.RasterYSize:
                a,bad=read(ds,col,rr,1,1)
                if not bad[0,0]: val=float(a[0,0])
            item[name]=val
            if val is None or row.get(name,"")=="":
                missing+=1
            else:
                compared+=1
                if abs(val-float(row[name]))>1e-4: mismatch+=1
        result.append(item)
    if result: write_csv(out/"control_points_common_check.csv",result)
    return {"status":"pass" if len(rows)==24 and len(samples)==24 and compared==216 and not missing and not mismatch else "review",
            "points_csv":len(rows),"points_vector":len(samples),"compared":compared,"missing":missing,
            "differences_over_0_0001":mismatch,"method":"pixel containing point; no interpolation"}

def write_csv(path, rows):
    if not rows: return
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(rows)

def main():
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out=ROOT/"03_outputs"/"final_products"/stamp
    out.mkdir(parents=True)
    report={"created":stamp,"output":str(out),"notes":[
        "Original raster files unchanged. AOI pixel-center inclusion within common extent.",
        "Nominal AOI is inferred from header bounds, not an official tile polygon.",
        "Height class 6 means negative nDSM; not a physical height class.",
        "Artifact thresholds are diagnostic, not verified error locations."],
        "rasters":[],"errors":[]}
    vector=out/"study_aoi.gpkg"
    report["aoi_basis"],report["aoi_projected_area_m2"]=make_aoi(vector)
    from collections import defaultdict
    metrics={}
    for row in read_csv(TABLES/"mae_rmse_results.csv"):
        if row.get("Scope")=="Primary": metrics[(row["Raster_Type"],float(row["Cell_Size_m"]))]=row
    old={(row["Raster_Type"],float(row["Cell_Size_m"])):row for row in read_csv(TABLES/"resolution_comparison.csv")}
    try: report["control_point_check"]=sample_check(out)
    except Exception as e: report["control_point_check"]={"status":"error","message":str(e)}
    for res,c in RES.items():
        for model in MODELS:
            ds=get_raster(model,res)
            w,h=ds.RasterXSize,ds.RasterYSize
            mask=mask_for(ds,vector)
            is_n=model=="nDSM"
            height=artifact=None
            if is_n:
                height=new_byte(out/f"height_class_{res}.tif",ds,"1=0-.5; 2=>.5-2; 3=>2-5; 4=>5-15; 5=>15; 6=negative; 255=NoData")
                artifact=new_byte(out/f"negative_artifacts_{res}.tif",ds,"0=not severe; 1=<-0.5; 2=<-1; 3=<-5; 255=NoData")
            aoi_n=aoi_bad=bad_n=outside_valid=0
            neg={str(t):0 for t in THRESH}; lo=hi=None
            for y in range(0,h,128):
                n=min(128,h-y)
                a,bad=read(ds,0,y,w,n)
                inside=mask.ReadAsArray(0,y,w,n)!=0
                valid=~bad; good=inside & valid
                aoi_n+=int(inside.sum()); aoi_bad+=int((inside & bad).sum())
                bad_n+=int(bad.sum()); outside_valid+=int((~inside & valid).sum())
                if valid.any():
                    mn,mx=float(a[valid].min()),float(a[valid].max())
                    lo=mn if lo is None else min(lo,mn); hi=mx if hi is None else max(hi,mx)
                if is_n:
                    for t in THRESH: neg[str(t)]+=int((good & (a<t)).sum())
                    hc=np.full(a.shape,255,np.uint8); ac=hc.copy()
                    hc[good]=1
                    for i,t in enumerate((.5,2,5,15),2): hc[good & (a>t)]=i
                    hc[good & (a<0)]=6
                    ac[good]=0
                    for i,t in enumerate((-.5,-1,-5),1): ac[good & (a<t)]=i
                    height.GetRasterBand(1).WriteArray(hc,0,y)
                    artifact.GetRasterBand(1).WriteArray(ac,0,y)
            if height is not None: height.FlushCache(); artifact.FlushCache(); height=None; artifact=None
            if not aoi_n: raise RuntimeError("AOI does not intersect raster")
            m=metrics.get((model,c),{}); o=old.get((model,c),{})
            row={"Raster_Type":model,"Cell_Size_m":c,"Cell_Count":w*h,
                 "NoData_Rectangle_Pct":100*bad_n/(w*h),"AOI_Cell_Count":aoi_n,
                 "AOI_NoData_Count":aoi_bad,"NoData_AOI_Pct":100*aoi_bad/aoi_n,
                 "AOI_Pixel_Area_m2":aoi_n*c*c,"Valid_Outside_AOI":outside_valid,
                 "AOI_Basis":report["aoi_basis"],"Z_Min":lo,"Z_Max":hi,
                 "File_Bytes":(SRC/f"{model}_{res}.tif").stat().st_size,
                 "MAE_m":m.get("MAE_m"),"RMSE_m":m.get("RMSE_m"),"Bias_m":m.get("Bias_m"),
                 "Validation_N":m.get("N"),"Validation_Reference":m.get("Reference"),
                 "Validation_Status":report["control_point_check"]["status"] if m else "metrics file missing",
                 "Processing_Time_s_reported_unverified":o.get("Processing_Time_s"),
                 "Detail_Score_reported_unverified":o.get("Detail_Preservation_1to5"),
                 "Artifacts_reported_unverified":o.get("Observed_Artifacts")}
            if is_n:
                for k,n in neg.items():
                    row[f"AOI_count_below_{k}"]=n
                    row[f"AOI_pct_below_{k}"]=100*n/(aoi_n-aoi_bad) if aoi_n>aoi_bad else None
            report["rasters"].append(row)
            print(model,res,"AOI NoData %",round(row["NoData_AOI_Pct"],4))
    try:
        hs=gdal.DEMProcessing(str(out/"hillshade_DTM_100cm.tif"),str(SRC/"DTM_100cm.tif"),"hillshade",
            options=gdal.DEMProcessingOptions(azimuth=315,altitude=45,zFactor=1,scale=1,
            computeEdges=False,creationOptions=["COMPRESS=LZW","TILED=YES"]))
        if hs is None: raise RuntimeError("Hillshade failed")
        hs=None
    except Exception as e: report["errors"].append("Hillshade: "+str(e))
    write_csv(out/"resolution_comparison_v2.csv",report["rasters"])
    report["outputs"]=[p.name for p in out.iterdir()]
    log=ROOT/"07_logs"/"qa_reports"/f"P4_consolidated_{stamp}.json"
    log.parent.mkdir(parents=True,exist_ok=True)
    log.write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
    print("Report:",log,"\nProducts:",out)

if __name__=="__main__":
    main()
