"""Read-only LAS/LAZ header and CRS audit. No point decompression required."""
from pathlib import Path
import struct
import json
from datetime import datetime

ROOT = Path(r"C:\Users\OS\Desktop\University\s5\Laser_scanner\lidar_project")
TILE = "USGS_LPC_OR_OLCMetro_2019_A19_w2057n2776"
FILES = [ROOT/"00_raw"/"point_cloud"/(TILE+".laz"),
         ROOT/"00_raw"/(TILE+".las"),
         ROOT/"02_working"/"portland_utm.las"]

def audit(path):
    size = path.stat().st_size
    with path.open("rb") as f:
        h = f.read(375)
        if len(h) < 227 or h[:4] != b"LASF":
            raise ValueError("Not a valid LAS header")
        ver = (h[24], h[25])
        get = lambda fmt, off: struct.unpack_from("<"+fmt, h, off)
        hs, po, nv = get("HII", 94)
        n = get("I",107)[0]
        if ver >= (1,4) and hs >= 375:
            ext = get("Q",247)[0]
            if ext: n = ext
        xx, xn, yx, yn, zx, zn = get("6d",179)
        result = {"file":str(path), "bytes":size, "version":list(ver),
                  "point_format":h[104]&63, "point_count":n,
                  "global_encoding":get("H",6)[0],
                  "scales_xyz":get("3d",131), "offsets_xyz":get("3d",155),
                  "bounds_xyz":[xn,yn,zn,xx,yx,zx], "projection_records":[]}
        def records(start, count, extended, limit):
            f.seek(start)
            for _ in range(count):
                headsize = 60 if extended else 54
                if f.tell()+headsize > limit:
                    raise ValueError("Invalid VLR/EVLR header boundary")
                b=f.read(headsize)
                uid=b[2:18].split(b"\0")[0].decode("ascii",errors="replace").strip()
                rid=struct.unpack_from("<H",b,18)[0]
                length=struct.unpack_from("<Q" if extended else "<H",b,20)[0]
                if f.tell()+length>limit:
                    raise ValueError("Invalid VLR/EVLR payload boundary")
                if uid.lower()!="lasf_projection":
                    f.seek(length,1)
                    continue
                if length>4*1024*1024:
                    result["projection_records"].append({"id":rid,"error":"Projection payload too large"})
                    f.seek(length,1)
                    continue
                data=f.read(length)
                rec={"id":rid,"extended":extended,"user_id":uid}
                if rid in (2111,2112,34737):
                    rec["text"]=data.rstrip(b"\0").decode("utf-8",errors="replace")
                elif rid==34735 and length%2==0:
                    vals=struct.unpack("<"+"H"*(length//2),data)
                    rec["geokey_directory"]=vals
                    if len(vals)>=4:
                        rec["keys"]=[{"key":vals[i],"location":vals[i+1],"count":vals[i+2],"value_or_offset":vals[i+3]}
                                     for i in range(4,min(len(vals)-3,4+4*vals[3]),4)]
                elif rid==34736 and length%8==0:
                    rec["double_params"]=struct.unpack("<"+"d"*(length//8),data)
                else:
                    rec["bytes"]=length
                result["projection_records"].append(rec)
        if not (227<=hs<=po<=size):
            raise ValueError("Invalid point data offset")
        records(hs,nv,False,po)
        if ver >= (1,4) and hs>=375:
            start,count=get("QI",235)
            if start and count:
                if start<po or start>=size: raise ValueError("Invalid EVLR offset")
                records(start,count,True,size)
        prj=path.with_suffix(".prj")
        result["sidecar_prj"]=prj.read_text(encoding="utf-8",errors="replace") if prj.exists() else None
        return result

def main():
    report={"created":datetime.now().isoformat(),"note":"Embedded CRS records and external PRJ are recorded separately. Header bounds do not establish the official tile polygon.","files":[]}
    for path in FILES:
        try:
            report["files"].append(audit(path))
        except Exception as exc:
            report["files"].append({"file":str(path),"error":str(exc)})
    dest=ROOT/"07_logs"/"qa_reports"
    dest.mkdir(parents=True,exist_ok=True)
    out=dest/("P1_source_header_QA_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".json")
    out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print("Report:",out)

if __name__=="__main__":
    main()
