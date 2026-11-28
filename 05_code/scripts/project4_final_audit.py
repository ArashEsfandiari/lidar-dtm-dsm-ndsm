"""Read-only pre-delivery audit. Run inside QGIS Python console. Writes only a JSON report."""
from pathlib import Path
from datetime import datetime
import json, ast, hashlib
from qgis.core import QgsProject
from osgeo import gdal
ROOT=Path(r'C:\Users\OS\Desktop\University\s5\Laser_scanner\lidar_project')
VALID=ROOT/'03_outputs/validation/pointcloud_check_20261128_214258_018796'
MAP=ROOT/'04_maps_figures/final_maps/revised_20261127_010157_621098'
RES=('025cm','050cm','100cm')
NAMES=[f'{m}_{r}' for m in ('DTM','DSM','nDSM','height_class','negative_artifacts') for r in RES]+['hillshade_DTM_100cm']
def main():
    if not ROOT.is_dir(): raise FileNotFoundError(ROOT)
    logs=ROOT/'07_logs/qa_reports'; logs.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    required=[VALID/f for f in ('pointcloud_samples.csv','pointcloud_metrics.csv','raw_neighbor_points.csv')]
    required += [MAP/(n+'.'+ext) for n in NAMES for ext in ('png','pdf')]
    required += [ROOT/'03_outputs/rasters_common_extent'/(f'{m}_{r}.tif') for m in ('DTM','DSM','nDSM') for r in RES]
    required += [ROOT/'06_documentation'/f'Project4_{a}_updated.{b}' for a,b in [('Report','docx'),('Report','pdf'),('Presentation','pptx'),('Presentation','pdf')]]
    required += [ROOT/'05_code/scripts/project4_delivery.py',ROOT/'05_code/scripts/project4_verify_grid.py']
    required += [ROOT/'03_outputs/validation'/('control_points_sampled.'+ext) for ext in ('shp','shx','dbf','prj')]
    required += [ROOT/'04_maps_figures/profiles/numeric_20261126_235347_624210'/f for f in ('lines.gpkg','profile_samples.csv')]
    report={'root':str(ROOT),'gdal_version':gdal.VersionInfo('--version'),'missing_or_empty':[str(p.relative_to(ROOT)) for p in required if not p.is_file() or p.stat().st_size==0],'qgis_projects':[],'arcgis_projects':[],'delivery_script':{},'metadata_evidence':[],'limitations':['ArcGIS layer validity and geoprocessing settings require ArcGIS Pro or arcpy; file presence does not confirm them.','No regeneration or independent accuracy test is performed here.']}
    def paths(suffix):
        return sorted(p for p in ROOT.rglob('*'+suffix) if '.git' not in p.parts and not any(x.lower() in ('__pycache__','archive') for x in p.parts))
    for p in paths('.qgz')+paths('.qgs'):
        item={'project':str(p.relative_to(ROOT)),'layers':[]}
        project=QgsProject()
        try:
            item['read_ok']=bool(project.read(str(p)))
            for l in project.mapLayers().values():
                item['layers'].append({'name':l.name(),'valid':bool(l.isValid()),'provider':l.providerType(),'source':l.source()})
            item['invalid_layers']=sum(not l['valid'] for l in item['layers'])
        except Exception as e:item['error']=repr(e)
        finally:project.clear()
        report['qgis_projects'].append(item)
    report['arcgis_projects']=[str(p.relative_to(ROOT)) for p in paths('.aprx')]
    p=ROOT/'05_code/scripts/project4_delivery.py'
    if p.is_file():
        t=p.read_text(encoding='utf-8-sig')
        try:ast.parse(t);report['delivery_script']['syntax_ok']=True
        except SyntaxError as e:report['delivery_script']['syntax_ok']=False;report['delivery_script']['error']=str(e)
        report['delivery_script']['mentions_new_validation']=('pointcloud_check' in t or '03_outputs/validation\'' in t or '03_outputs/validation"' in t)
        report['delivery_script']['mentions_revised_maps']=MAP.name in t
    for p in sorted(ROOT.rglob('*')):
        if not p.is_file() or '.git' in p.parts:continue
        n=p.name.lower()
        if any(x in n for x in ('pilot','parameter_log','environment','history','geoprocess','sor','void_fill','grid_definition')) and p.suffix.lower() in ('.xml','.json','.txt','.csv','.md','.log','.html'):
            report['metadata_evidence'].append({'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size})
    report['status']='completed'
    out=logs/f'P6_final_audit_{stamp}.json';out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');print(out)
if __name__=='__main__':main()
