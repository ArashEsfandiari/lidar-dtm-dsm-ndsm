"""Revised map exports: 6 shaded relief maps + 3 signed nDSM maps.
Preserves all original rasters and maps. Run in QGIS Python Console via runpy.
"""
from pathlib import Path
from datetime import datetime
import json, shutil, traceback
import numpy as np
from osgeo import gdal, osr
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import Normalize, TwoSlopeNorm, LinearSegmentedColormap
from matplotlib.cm import ScalarMappable
from matplotlib import colormaps
from matplotlib.patches import Patch

HERE = Path(__file__).resolve()
ROOT = HERE.parent if (HERE.parent/'03_outputs').is_dir() else HERE.parents[2]
SRC = ROOT/'03_outputs/rasters_common_extent'
OLD = ROOT/'04_maps_figures/final_maps/20261126_234322_366778'
STAMP = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
OUT = ROOT/'04_maps_figures/final_maps'/('revised_'+STAMP)
HS = ROOT/'03_outputs/final_products'/('map_hillshades_'+STAMP)
LOG = ROOT/'07_logs/qa_reports'
RES = [('025cm','0.25'),('050cm','0.50'),('100cm','1.00')]
NODATA_COLOR='#eeeeee'
ALPHA=.40  # grayscale hillshade weight; elevation tint weight is 60%
ND_CMAP=LinearSegmentedColormap.from_list('signed_height',[(0,'#164b8b'),(.30,'#82b9dc'),(.50,'#f5f5f1'),(.60,'#ffe5a2'),(.77,'#ed9950'),(.90,'#bc4b27'),(1,'#76231c')],N=1025)

def open_raster(path):
    ds=gdal.Open(str(path),gdal.GA_ReadOnly)
    if ds is None: raise RuntimeError('Cannot open '+str(path))
    gt=ds.GetGeoTransform(); s=osr.SpatialReference(); s.ImportFromWkt(ds.GetProjection()); target=osr.SpatialReference(); target.ImportFromEPSG(26910)
    if not s.IsSame(target) or gt[2]!=0 or gt[4]!=0 or gt[1]<=0 or gt[5]>=0: raise RuntimeError('Unexpected CRS/grid: '+str(path))
    return ds

def values(ds):
    b=ds.GetRasterBand(1); a=b.ReadAsArray(); nd=b.GetNoDataValue()
    ok=(b.GetMaskBand().ReadAsArray()!=0)&np.isfinite(a)&(a!=-9999)
    if nd is not None: ok &= (a!=nd)
    return a,ok

def make_shade(ds,path):
    opts=gdal.DEMProcessingOptions(format='GTiff',azimuth=315,altitude=45,zFactor=1,scale=1,computeEdges=True,creationOptions=['COMPRESS=DEFLATE','TILED=YES'])
    h=gdal.DEMProcessing(str(path),ds,'hillshade',options=opts)
    if h is None: raise RuntimeError('Hillshade failed')
    h.FlushCache(); h=None
    h=open_raster(path)
    if (h.RasterXSize,h.RasterYSize)!=(ds.RasterXSize,ds.RasterYSize) or h.GetGeoTransform()!=ds.GetGeoTransform(): raise RuntimeError('Hillshade grid mismatch')
    return h

def map_one(model,res,cell):
    name=f'{model}_{res}'; path=SRC/f'{name}.tif'; ds=open_raster(path); gt=ds.GetGeoTransform()
    if abs(gt[1]-float(cell))>1e-8 or abs(gt[5]+float(cell))>1e-8: raise RuntimeError('Cell size mismatch')
    a,ok=values(ds)
    if not ok.any(): raise RuntimeError('No valid pixels')
    extent=(gt[0],gt[0]+ds.RasterXSize*gt[1],gt[3]+ds.RasterYSize*gt[5],gt[3])
    fig=Figure(figsize=(10,7.5),facecolor='white'); FigureCanvasAgg(fig)
    ax=fig.add_axes([.09,.15,.70,.73]); ax.set_facecolor(NODATA_COLOR)
    hpath=None; shade_missing=0
    if model in ('DTM','DSM'):
        cmap=colormaps['terrain']; norm=Normalize(2.39,54.85,clip=True) if model=='DTM' else Normalize(2.43,85.29,clip=True)
        hpath=HS/f'hillshade_{name}.tif'; h=make_shade(ds,hpath); shade,hok=values(h)
        shade_missing=int(np.count_nonzero(ok&~hok))
        # Chunked blending to limit memory. Preserve original NoData as transparent.
        rgba=np.zeros((*a.shape,4),dtype=np.uint8)
        for y in range(0,a.shape[0],256):
            sl=slice(y,y+256); v=ok[sl]; t=np.where(v,a[sl],norm.vmin)
            colors=cmap(norm(t),bytes=True); s=shade[sl].astype(np.float32)
            weight=np.where(hok[sl],ALPHA,0).astype(np.float32)
            colors[:,:,:3]=np.rint(colors[:,:,:3].astype(np.float32)*(1-weight[:,:,None])+s[:,:,None]*weight[:,:,None]).astype(np.uint8)
            colors[:,:,3]=np.where(v,255,0); rgba[sl]=colors
        ax.imshow(rgba,extent=extent,origin='upper',interpolation='nearest')
        del rgba,shade,hok; h=None
        subtitle='Elevation tint + matching hillshade | 40% shade blend'
        label='Elevation (m)'; ticks=None
    else:
        cmap=ND_CMAP; norm=TwoSlopeNorm(vmin=-12,vcenter=0,vmax=58)
        cmap.set_bad((0,0,0,0))
        ax.imshow(np.ma.array(a,mask=~ok),extent=extent,origin='upper',interpolation='nearest',cmap=cmap,norm=norm)
        subtitle='Blue: negative diagnostic values | warm colors: positive heights'
        label='Relative height (m)'; ticks=[-12,-6,0,10,20,40,58]
    ax.set_aspect('equal'); ax.set_xlabel('Easting (m)'); ax.set_ylabel('Northing (m)'); ax.ticklabel_format(style='plain',useOffset=False); ax.tick_params(labelsize=8)
    fig.suptitle(f'{model} — {cell} m',fontsize=17,fontweight='bold',y=.97); fig.text(.5,.915,subtitle,ha='center',fontsize=10)
    ax.annotate('N (grid)',xy=(.94,.96),xytext=(.94,.85),xycoords='axes fraction',ha='center',arrowprops={'arrowstyle':'-|>','lw':1.5},fontsize=9,bbox={'facecolor':'white','alpha':.85,'edgecolor':'none','pad':2})
    x0,x1,y0,y1=extent; sx=x0+(x1-x0)*.04; sy=y0+(y1-y0)*.05
    ax.plot([sx,sx+200],[sy,sy],color='white',lw=5); ax.plot([sx,sx+200],[sy,sy],color='black',lw=2.5); ax.text(sx+100,sy+15,'200 m',ha='center',fontsize=9,bbox={'facecolor':'white','alpha':.9,'edgecolor':'none','pad':1})
    sm=ScalarMappable(norm=norm,cmap=cmap); sm.set_array([])
    cax=fig.add_axes([.82,.30,.025,.45]); cb=fig.colorbar(sm,cax=cax,ticks=ticks); cb.set_label(label); cb.ax.tick_params(labelsize=8)
    if model!='nDSM': fig.text(.81,.26,'Unshaded color scale',fontsize=8)
    else: fig.text(.81,.25,'0 = neutral\nSigned values retained',fontsize=8)
    fig.legend(handles=[Patch(facecolor=NODATA_COLOR,edgecolor='#999999',label='NoData')],loc='lower left',bbox_to_anchor=(.80,.15),frameon=False,fontsize=8)
    fig.text(.09,.075,'USGS 3DEP | OR OLCMetro 2019 | Tile w2057n2776 | Portland, Oregon, USA',fontsize=9)
    fig.text(.09,.05,'NAD83 / UTM Zone 10N (EPSG:26910) | Source Z: NAVD88 / GEOID12B (m)',fontsize=8)
    fig.text(.09,.025,'Hillshade: azimuth 315°, altitude 45°, z-factor 1; display only.' if hpath else 'Negative values shown for diagnostics; no clamping or raster edits.',fontsize=8)
    files=[]
    for ext in ('png','pdf'):
        dest=OUT/f'{name}.{ext}'; fig.savefig(dest,dpi=300); files.append({'name':dest.name,'bytes':dest.stat().st_size})
    fig.clear(); ds=None
    return {'name':name,'files':files,'hillshade':str(hpath) if hpath else None,'valid_pixels_without_shade':shade_missing,'range_m':[norm.vmin,norm.vmax]}

def main():
    gdal.UseExceptions(); OUT.mkdir(parents=True); HS.mkdir(parents=True); LOG.mkdir(parents=True,exist_ok=True)
    report={'output':str(OUT),'hillshade_folder':str(HS),'previous_maps':str(OLD),'revised':[],'retained':[],'errors':[],'shade_weight':ALPHA,'azimuth':315,'altitude':45,'z_factor':1,'ndsm_zero_centered':True,'source_rasters_changed':False}
    for res,cell in RES:
        for m in ('DTM','DSM','nDSM'):
            try: report['revised'].append(map_one(m,res,cell))
            except Exception as e: report['errors'].append({'map':f'{m}_{res}','error':str(e)}); traceback.print_exc()
    unchanged=[f'{m}_{res}' for res,_ in RES for m in ('height_class','negative_artifacts')]+['hillshade_DTM_100cm']
    for n in unchanged:
        try:
            for ext in ('png','pdf'): shutil.copy2(OLD/f'{n}.{ext}',OUT/f'{n}.{ext}')
            report['retained'].append(n)
        except Exception as e: report['errors'].append({'map':n,'error':str(e)})
    if len(report['revised'])==9:
        try:
            from PIL import Image, ImageOps
            sheet=Image.new('RGB',(2400,1800),'white')
            for row,m in enumerate(('DTM','DSM','nDSM')):
                for col,(res,_) in enumerate(RES):
                    with Image.open(OUT/f'{m}_{res}.png') as im:
                        thumb=ImageOps.contain(im.convert('RGB'),(800,600)); sheet.paste(thumb,(col*800,row*600))
            preview=OUT/'review_contact_sheet.jpg'; sheet.save(preview,quality=92); report['preview']=str(preview)
        except Exception as e: report['preview_warning']=str(e)
    report['map_count']=len(report['revised'])+len(report['retained']); report['status']='pass' if report['map_count']==16 and not report['errors'] else 'partial'
    log=LOG/f'P5_revised_maps_{STAMP}.json'; log.write_text(json.dumps(report,indent=2),encoding='utf-8'); print(log); print('Maps:',OUT)

if __name__=='__main__': main()
