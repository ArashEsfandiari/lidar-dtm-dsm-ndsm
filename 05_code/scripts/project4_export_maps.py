"""Export report-ready maps from validated common rasters. No input edits."""
from pathlib import Path
from datetime import datetime
import json
import numpy as np
from osgeo import gdal, ogr
import matplotlib
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import ListedColormap, BoundaryNorm, TwoSlopeNorm
from matplotlib.patches import Patch
ROOT=Path(r'C:\Users\OS\Desktop\University\s5\Laser_scanner\lidar_project')
SRC=ROOT/'03_outputs/rasters_common_extent'
DER=ROOT/'03_outputs/final_products/20261126_233914_930265'
STAMP=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
OUT=ROOT/'04_maps_figures'/'final_maps'/STAMP
OUT.mkdir(parents=True)
LOG=ROOT/'07_logs/qa_reports'; LOG.mkdir(parents=True,exist_ok=True)
report={'output':str(OUT),'maps':[],'errors':[],'profile_line_candidates':[]}
gdal.UseExceptions()

def render(path,name,title,kind):
    ds=gdal.Open(str(path),gdal.GA_ReadOnly)
    if ds is None: raise RuntimeError(f'Cannot open {path}')
    b=ds.GetRasterBand(1); a=b.ReadAsArray(); gt=ds.GetGeoTransform()
    if gt[2]!=0 or gt[4]!=0: raise RuntimeError('Rotated raster not supported')
    bad=(b.GetMaskBand().ReadAsArray()==0)|(~np.isfinite(a))|(a==-9999)
    data=np.ma.array(a,mask=bad); x0,y1=gt[0],gt[3]; x1=x0+ds.RasterXSize*gt[1]; y0=y1+ds.RasterYSize*gt[5]
    fig=Figure(figsize=(10,7.5),facecolor='white'); FigureCanvasAgg(fig)
    ax=fig.add_axes([.08,.15,.72,.73]); ax.set_facecolor('#f0f0f0')
    opts={}; labels=None
    if kind=='DTM': opts=dict(cmap='terrain',vmin=2.39,vmax=54.85)
    elif kind=='DSM': opts=dict(cmap='terrain',vmin=2.43,vmax=85.29)
    elif kind=='nDSM': opts=dict(cmap='RdYlGn_r',norm=TwoSlopeNorm(vmin=-12,vcenter=0,vmax=58))
    elif kind=='hillshade': opts=dict(cmap='gray',vmin=0,vmax=255)
    elif kind=='height':
        colors=['#e4e4e4','#9acb82','#f0d34d','#f18e39','#b62432','#5266a5']; labels=['0–0.5','>0.5–2','>2–5','>5–15','>15','Negative']
        opts=dict(cmap=ListedColormap(colors),norm=BoundaryNorm(np.arange(.5,7.5),6))
    elif kind=='artifact':
        colors=['#e8e8e8','#f0bd43','#df6a2c','#a8213b']; labels=['≥ −0.5','−1 to < −0.5','−5 to < −1','< −5']; opts=dict(cmap=ListedColormap(colors),norm=BoundaryNorm(np.arange(-.5,4.5),4))
    im=ax.imshow(data,extent=(x0,x1,y0,y1),origin='upper',interpolation='nearest',**opts)
    ax.set_aspect('equal'); ax.set_xlabel('Easting (m)'); ax.set_ylabel('Northing (m)'); ax.ticklabel_format(style='plain',useOffset=False); ax.tick_params(labelsize=8)
    fig.suptitle(title,fontsize=16,fontweight='bold',y=.97)
    ax.annotate('N (grid)',xy=(.94,.95),xytext=(.94,.83),xycoords='axes fraction',ha='center',arrowprops={'arrowstyle':'-|>','lw':1.5},fontsize=9)
    sx=x0+(x1-x0)*.04; sy=y0+(y1-y0)*.05
    ax.plot([sx,sx+200],[sy,sy],color='black',lw=3); ax.text(sx+100,sy+15,'200 m',ha='center',fontsize=9,bbox={'facecolor':'white','alpha':.85,'edgecolor':'none','pad':1})
    if labels:
        ax.legend(handles=[Patch(facecolor=c,label=l) for c,l in zip(colors,labels)]+[Patch(facecolor='#f0f0f0',edgecolor='#bbb',label='NoData / outside AOI')],loc='upper left',bbox_to_anchor=(1.02,.95),frameon=False,fontsize=8,title='Height (m)' if kind=='height' else 'Diagnostic Z (m)')
    else:
        cax=fig.add_axes([.83,.27,.025,.47]); cb=fig.colorbar(im,cax=cax); cb.set_label('Hillshade intensity' if kind=='hillshade' else ('Height above ground (m)' if kind=='nDSM' else 'Elevation (m)')); cb.ax.tick_params(labelsize=8)
        fig.text(.82,.20,'Gray: NoData',fontsize=8)
    fig.text(.08,.07,'USGS 3DEP | OR OLCMetro 2019 | Tile w2057n2776 | Portland, Oregon, USA',fontsize=9)
    fig.text(.08,.045,'NAD83 / UTM Zone 10N (EPSG:26910) | Source Z: NAVD88 / GEOID12B (m)',fontsize=8)
    if kind in ('height','artifact'): fig.text(.08,.02,'Nominal inferred AOI; negative values are diagnostic, not verified errors.',fontsize=8)
    for ext in ('png','pdf'): fig.savefig(OUT/f'{name}.{ext}',dpi=300)
    fig.clear(); report['maps'].append(name)

def run_map(*args):
    try: render(*args)
    except Exception as e: report['errors'].append({'map':str(args[0]),'error':str(e)})

for res,cell in [('025cm','0.25'),('050cm','0.50'),('100cm','1.00')]:
    for m in ('DTM','DSM','nDSM'):
        name=f'{m}_{res}'; run_map(SRC/f'{name}.tif',name,f'{m} — {cell} m',m)
    run_map(DER/f'height_class_{res}.tif',f'height_class_{res}',f'Height classes — {cell} m','height')
    run_map(DER/f'negative_artifacts_{res}.tif',f'negative_artifacts_{res}',f'Negative-height diagnostics — {cell} m','artifact')
run_map(DER/'hillshade_DTM_100cm.tif','hillshade_DTM_100cm','DTM hillshade — 1.00 m','hillshade')
# Identify profile-line feature classes without changing their data.
for folder in [ROOT/'P4_Atena/LiDAR_Analysis.gdb',ROOT/'03_outputs/validation/Validation.gdb']:
    try:
        v=ogr.Open(str(folder),0)
        if v is None: continue
        for i in range(v.GetLayerCount()):
            l=v.GetLayerByIndex(i); gt=l.GetGeomType(); typ=ogr.GeometryTypeToName(gt)
            if 'Line' in typ or 'Curve' in typ: report['profile_line_candidates'].append({'gdb':str(folder),'layer':l.GetName(),'geometry':typ,'features':l.GetFeatureCount()})
    except Exception as e: report.setdefault('profile_scan_warnings',[]).append(str(e))
path=LOG/f'P5_map_export_{STAMP}.json'; path.write_text(json.dumps(report,indent=2),encoding='utf-8'); print(path)
