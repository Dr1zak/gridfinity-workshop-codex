#!/usr/bin/env python3
"""Basic whole-grid, offline Gridfinity models; no upstream OpenSCAD library needed.

Geometry uses the community 42 mm / 7 mm convention, 41.5 mm nominal
cell top, 4.75 mm foot (0.8 / 1.8 / 2.15 mm). See
https://gridfinity-docs.securedev.codes/reference/specification.html
and https://www.gridfinitylayouttool.com/docs/reference/dimensions .
Independent fallback, not a drop-in substitute for all library generators.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from gf_common import load_defaults

SCAD = r"""
$fn=48;
eps=0.015;
W=42*nx-0.5; D=42*ny-0.5; H=7*hu;
module rounded(w,d,r) {
  offset(r=r) square([w-2*r,d-2*r],center=true);
}
module slab(w,d,r,z,h) {
  translate([0,0,z]) linear_extrude(height=h) rounded(w,d,r);
}
module loft(w,d,r,w2,d2,r2,z,z2) {
  hull() {
    slab(w,d,r,z,eps);
    slab(w2,d2,r2,z2-eps,eps);
  }
}
module foot() {
  union(){
    loft(35.6,35.6,0.8,37.2,37.2,1.6,0,0.8+eps);
    slab(37.2,37.2,1.6,0.8,1.8+eps);
    loft(37.2,37.2,1.6,41.5,41.5,3.75,2.6,4.75+eps);
  }
}
module cells() {
  for(i=[0:nx-1],j=[0:ny-1])
    translate([(i-(nx-1)/2)*42,(j-(ny-1)/2)*42,0]) children();
}
module lip_cut() {
  // Conservative tapered stacking recess. Verify fit with a short test.
  loft(W-5.2,D-5.2,1.15,W-3.8,D-3.8,1.85,H-eps,H+.7+eps);
  slab(W-3.8,D-3.8,1.85,H+.7,1.8+eps);
  loft(W-3.8,D-3.8,1.85,W-.7,D-.7,3.4,H+2.5,H+4.4+2*eps);
}
module bin_shell() {
  difference(){
    union(){
      cells() foot();
      slab(W,D,3.75,4.75-eps,H-4.75+eps+(lip?4.4:0));
    }
    slab(W-2*wall,D-2*wall,max(0.25,3.75-wall),7,H-7+eps);
    if (lip) lip_cut();
    if (magnet || screws) cells()
      for(x=[-13,13], y=[-13,13]) translate([x,y,-eps]){
        if (magnet) cylinder(d=mag_d,h=mag_h+eps);
        if (screws) cylinder(d=3.3,h=4.5+eps);
      }
  }
}
module divided_bin() {
  union() {
    bin_shell();
    // Extend dividers into side walls, keeping the rim unbroken.
    if (dx>1) for(i=[1:dx-1])
      translate([-W/2+wall+(W-2*wall)*i/dx,-D/2+wall-eps,7-eps])
        translate([-divider/2,0,0]) cube([divider,D-2*wall+2*eps,H-7]);
    if (dy>1) for(j=[1:dy-1])
      translate([-W/2+wall-eps,-D/2+wall+(D-2*wall)*j/dy,7-eps])
        translate([0,-divider/2,0]) cube([W-2*wall+2*eps,divider,H-7]);
  }
}
module socket() {
  // Through-pocket frame supports the tapered foot; open bottom.
  union(){
    loft(36.3,36.3,1.15,37.7,37.7,1.85,-eps,.7+eps);
    slab(37.7,37.7,1.85,.7,1.8+eps);
    loft(37.7,37.7,1.85,41.8,41.8,3.9,2.5,4.65+eps);
  }
}
module plate(){
  difference(){
    slab(42*nx,42*ny,3.75,0,4.65);
    cells() socket();
  }
}
if(kind=="cup") divided_bin(); else plate();
"""

def read_stl(path):
    data = path.read_bytes()
    if len(data) >= 84:
        n = struct.unpack_from("<I", data, 80)[0]
        if 84 + 50*n == len(data):
            return [tuple(tuple(v[j:j+3]) for j in (3,6,9))
                    for i in range(n)
                    for v in [struct.unpack_from("<12fH", data, 84+50*i)]]
    verts = [tuple(map(float, v)) for v in
             re.findall(rb"(?m)^\s*vertex\s+(\S+)\s+(\S+)\s+(\S+)\s*$",data)]
    if not verts or len(verts)%3: raise ValueError("Invalid or empty STL")
    return [tuple(verts[i:i+3]) for i in range(0,len(verts),3)]

def mesh_report(tris):
    # Check incidence and connectivity independently of OpenSCAD status.
    def quant(v): return tuple(round(c,5) for c in v)
    edges=Counter(); adjacency=defaultdict(set); volume=0
    for a,b,c in tris:
        aq,bq,cq=map(quant,(a,b,c))
        for u,v in ((aq,bq),(bq,cq),(cq,aq)):
            edges[tuple(sorted((u,v)))] += 1
            adjacency[u].add(v); adjacency[v].add(u)
        volume += (a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6
    remaining=set(adjacency); components=0
    while remaining:
        components+=1; q=[remaining.pop()]
        while q:
            for v in adjacency[q.pop()]:
                if v in remaining: remaining.remove(v); q.append(v)
    allv=[v for t in tris for v in t]
    dims=[round(max(v[i] for v in allv)-min(v[i] for v in allv),3) for i in range(3)]
    deg=sum(1 for t in tris if len(set(map(quant,t)))!=3)
    return {"size_mm":dims,"triangles":len(tris),"watertight":bool(edges) and not deg and all(n==2 for n in edges.values()),
            "components":components,"volume_mm3":round(abs(volume),2),"degenerate_triangles":deg}

def preview(tris, path):
    import numpy as np
    from PIL import Image
    # Orthographic depth-buffer renderer: avoid painter-order artifacts on pocket walls.
    def transform(v):
        x,y,z=v; return (.82*x+.57*y, -.35*x+.5*y+.8*z, .45*x-.65*y+.61*z)
    pt=[transform(v) for t in tris for v in t]
    lo=[min(v[i] for v in pt) for i in (0,1)]; hi=[max(v[i] for v in pt) for i in (0,1)]
    scale=min(660/max(hi[0]-lo[0],1),660/max(hi[1]-lo[1],1))
    cx=(lo[0]+hi[0])/2; cy=(lo[1]+hi[1])/2
    rgb=np.full((800,800,3),[245,245,244],dtype=np.uint8)
    zbuf=np.full((800,800),-np.inf)
    for t in tris:
        p=list(map(transform,t)); a,b,c=t
        u=np.subtract(b,a); v=np.subtract(c,a); n=np.cross(u,v)
        norm=np.linalg.norm(n) or 1
        illum=max(0,float(np.dot(n,[.3,-.4,.85])/norm))
        col=tuple(round(v*(.57+.4*illum)) for v in (134,186,211))
        (x0,y0,z0),(x1,y1,z1),(x2,y2,z2)=[(400+(x-cx)*scale,400-(y-cy)*scale,z) for x,y,z in p]
        xmin=max(0,math.floor(min(x0,x1,x2))); xmax=min(799,math.ceil(max(x0,x1,x2)))
        ymin=max(0,math.floor(min(y0,y1,y2))); ymax=min(799,math.ceil(max(y0,y1,y2)))
        if xmin>xmax or ymin>ymax: continue
        den=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        if abs(den)<1e-10: continue
        yy,xx=np.mgrid[ymin:ymax+1,xmin:xmax+1]
        xx=xx+.5; yy=yy+.5
        q0=((y1-y2)*(xx-x2)+(x2-x1)*(yy-y2))/den
        q1=((y2-y0)*(xx-x2)+(x0-x2)*(yy-y2))/den
        q2=1-q0-q1
        z=q0*z0+q1*z1+q2*z2
        depth=zbuf[ymin:ymax+1,xmin:xmax+1]
        mask=(q0>=-1e-8)&(q1>=-1e-8)&(q2>=-1e-8)&(z>depth)
        depth[mask]=z[mask]; rgb[ymin:ymax+1,xmin:xmax+1][mask]=col
    Image.fromarray(rgb).save(path)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind",choices=["cup","baseplate"])
    p.add_argument("--width",type=int,required=True); p.add_argument("--depth",type=int,required=True)
    p.add_argument("--height",type=int,default=3); p.add_argument("--dividers",default="1x1")
    p.add_argument("--wall",type=float,default=1.6); p.add_argument("--divider",type=float,default=1.2)
    p.add_argument("--lip",action=argparse.BooleanOptionalAction,default=None)
    p.add_argument("--magnets",action=argparse.BooleanOptionalAction,default=None)
    p.add_argument("--screws",action=argparse.BooleanOptionalAction,default=None)
    p.add_argument("--defaults"); p.add_argument("--out",type=Path,required=True);p.add_argument("--name",required=True)
    p.add_argument("--scad-only",action="store_true");p.add_argument("--openscad",default=None)
    a=p.parse_args(); D=load_defaults(a.defaults)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _.-]{0,79}",a.name): p.error("use a simple filename, not a path")
    if not 1<=a.width<=30 or not 1<=a.depth<=30: p.error("whole grid width/depth must be 1..30")
    if not 2<=a.height<=80: p.error("height must be 2..80 units")
    if not 1.2<=a.wall<=3 or not .8<=a.divider<=3: p.error("wall 1.2..3 and divider 0.8..3 mm")
    try: dx,dy=map(int,a.dividers.lower().split("x"))
    except ValueError: p.error("dividers must be NxM")
    if not 1<=dx<=a.width*6 or not 1<=dy<=a.depth*6: p.error("invalid chamber count")
    lip=D["stacking_lip"] if a.lip is None else a.lip
    mag=D["magnets"] if a.magnets is None else a.magnets
    screws=D["screws"] if a.screws is None else a.screws
    if a.kind=="cup" and D["foot_style"]!="full": p.error("offline route supports full-grid feet only")
    if a.kind=="baseplate" and (mag or screws or (dx,dy)!=(1,1)): p.error("offline baseplate supports open sockets without hardware or dividers")
    md,mh=map(float,D["magnet_size_mm"])
    if mag and not (3<=md<=8 and 1<=mh<=3): p.error("unsupported magnet dimensions")
    params=dict(kind=a.kind,nx=a.width,ny=a.depth,hu=a.height,dx=dx,dy=dy,
        wall=a.wall,divider=a.divider,lip=bool(lip),magnet=bool(mag),screws=bool(screws),mag_d=md,mag_h=mh)
    a.out.mkdir(parents=True,exist_ok=True)
    scad=a.out/(a.name+".scad");stl=a.out/(a.name+".stl");png=a.out/(a.name+"_render.png");report=a.out/(a.name+"_report.json")
    if any(q.exists() for q in (scad,stl,png,report)): p.error("output exists; choose a new name")
    scad.write_text("// Offline Gridfinity basic model; physical fit not verified.\n"+"\n".join(f"{k}={json.dumps(v)};" for k,v in params.items())+"\n"+SCAD)
    result={"engine":"offline_basic","scad":str(scad.resolve()),"params":params,"stl":None,"render":None,"warnings":["Independent simplified Gridfinity geometry; physically test fit before printing a batch."]}
    if not a.scad_only:
        import os
        exe=a.openscad or os.getenv("OPENSCAD") or shutil.which("openscad")
        if not exe: result["warnings"].append("OpenSCAD unavailable; SCAD only.")
        else:
            run=subprocess.run([exe,"-o",str(stl.resolve()),str(scad.resolve())],capture_output=True,text=True,timeout=240)
            if run.returncode or not stl.exists() or not stl.stat().st_size: raise SystemExit(f"OpenSCAD failed: {run.stderr[-2000:]}")
            tris=read_stl(stl);result.update(mesh_report(tris));result["stl"]=str(stl.resolve())
            if not result["watertight"] or result["components"]!=1: result["warnings"].append("Mesh incidence/connectivity check failed; do not print without repair.")
            try: preview(tris,png);result["render"]=str(png.resolve())
            except ImportError: result["warnings"].append("Pillow or NumPy missing; no preview.")
            x,y,z=result["size_mm"];bx,by=D["printer_bed_mm"]
            if not ((x<=bx and y<=by) or (y<=bx and x<=by)): result["warnings"].append(f"Footprint exceeds configured {bx} x {by} mm bed.")
            lim=D.get("max_height_units")
            if lim is not None and z>7*lim: result["warnings"].append("Model exceeds configured height limit.")
    report.write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2))

if __name__=="__main__": main()
