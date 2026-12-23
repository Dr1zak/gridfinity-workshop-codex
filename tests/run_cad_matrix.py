import json,os,subprocess,sys,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import trimesh
root=Path(__file__).resolve().parent
skill=Path(os.environ.get("GRIDFINITY_SKILL_DIR", str(root.parent))).resolve()
script=skill/"scripts/make_bin.py"
cases={
 "advanced_cup":["cup","--width","2.5","--depth","2","--height","4","--dividers","3x2","--foot","half","--label","--scoop","--lip","--magnets","--set","enable_screws=true"],
 "irregular_dividers":["cup","--width","3","--depth","2","--height","4","--set","vertical_irregular_subdivisions=true","--set",'vertical_separator_config="10.5|42|73.5"',"--set","vertical_chambers=4"],
 "patterned_walls":["cup","--width","2","--depth","2","--height","5","--set","wallpattern_enabled=true","--set",'wallpattern_style="hexgrid"'],
 "sliding_lid_cup":["cup","--width","2","--depth","1","--height","4","--set","sliding_lid_enabled=true"],
 "baseplate_hardware":["baseplate","--width","3","--depth","2","--magnets","--set","Corner_Screw_Enabled=true"],
 "drawer_split":["baseplate","--width","6","--depth","5","--set","outer_Width=[0,343]","--set","outer_Depth=[0,272]","--split"],
 "aa_holder":["script","gridfinity_item_holder.scad","--set",'itemholder_known_tools="custom"',"--set",'itemholder_known_batteries="aa"',"--set","width=[2,0]","--set","depth=[1,0]"],
 "hex_bits":["script","gridfinity_item_holder.scad","--set",'itemholder_known_tools="1/4hexshank"',"--set","width=[2,0]","--set","depth=[1,0]"],
 "sd_holder":["script","gridfinity_item_holder.scad","--set",'itemholder_known_tools="custom"',"--set",'itemholder_known_cards="sd"',"--set","width=[2,0]","--set","depth=[1,0]"],
 "coin_cell":["script","gridfinity_item_holder.scad","--set",'itemholder_known_tools="custom"',"--set",'itemholder_known_cell_batteries="cr2032"',"--set","width=[2,0]"],
 "usb_holder":["script","gridfinity_item_holder.scad","--set",'itemholder_known_tools="custom"',"--set",'itemholder_known_cards="usbc"'],
 "cartridge_holder":["script","gridfinity_item_holder.scad","--set",'itemholder_known_tools="custom"',"--set",'itemholder_known_cartridges="nintendoswitch"'],
 "router_bits":["script","gridfinity_item_holder.scad","--set",'itemholder_known_tools="1/4shank"'],
 "lid":["script","gridfinity_lid.scad","--set","width=[2,0]","--set","depth=[1,0]"],
 "sliding_lid":["script","gridfinity_sliding_lid.scad","--set","width=[2,0]","--set","depth=[1,0]"],
 "drawer_chest":["script","gridfinity_drawers.scad","--set","drawer_inner_width=2","--set","drawer_inner_depth=2","--set","drawer_count=2","--set",'render_choice="chest"'],
 "drawer_insert":["script","gridfinity_drawers.scad","--set","drawer_inner_width=2","--set","drawer_inner_depth=2","--set","drawer_count=2","--set",'render_choice="onedrawer"'],
 "silverware":["script","gridfinity_silverware.scad","--set","number_of_utensils=2","--set","height=[3,0]","--defaults",str(root/"bed256.json")],
 "sockets":["script","gridfinity_socket_holder.scad","--set","part=6"],
 "tray":["script","gridfinity_tray.scad","--set","width=[2,0]","--set","depth=[2,0]","--set","tray_vertical_compartments=2","--set","tray_horizontal_compartments=2"],
 "removable_walls":["script","gridfinity_bin_removable_walls.scad"],
 "vertical_divider":["script","gridfinity_vertical_divider.scad"],
 "sieve":["script","gridfinity_sieve.scad"],
 "glue_stick":["script","gridfinity_glue_stick.scad"],
 "marble":["script","gridfinity_marble.scad"],
 "chess":["script","gridfinity_chess.scad"],
}
def run(item):
 name,args=item;out=root/"cad-matrix"/name;out.mkdir(parents=True,exist_ok=True)
 cmd=[sys.executable,str(script),*args,"--out",str(out),"--name",name]
 t=time.perf_counter()
 try:
  proc=subprocess.run(cmd,capture_output=True,text=True,timeout=int(os.environ.get("GRIDFINITY_CASE_TIMEOUT","180")))
  (out/"logs.txt").write_text(proc.stdout+"\n"+proc.stderr)
  data={"case":name,"command":cmd,"elapsed_s":round(time.perf_counter()-t,2),"returncode":proc.returncode}
  if proc.returncode!=0: data.update(status="FAIL",error=proc.stderr[-2000:] or proc.stdout[-2000:])
  else:
   report=json.loads(proc.stdout);data.update(report)
   m=trimesh.load(report["stl"],force="mesh")
   parts=m.split(only_watertight=False)
   data["components"]=len(parts)
   data["component_bounds_mm"]=[p.extents.round(2).tolist() for p in parts][:100]
   data["all_parts_bed_fit"]=report["all_parts_bed_fit"]
   data["all_parts_watertight"]=all(p.is_watertight for p in parts)
   data["volume_mm3"]=round(float(m.volume),2)
   data["status"]="PASS" if m.is_watertight and data["all_parts_watertight"] and m.is_volume and data["all_parts_bed_fit"] else "FAIL"
   (out/"report.json").write_text(json.dumps(data,indent=2))
  return data
 except Exception as e: return {"case":name,"status":"FAIL","error":repr(e)}
results=[]
with ThreadPoolExecutor(max_workers=int(os.environ.get("GRIDFINITY_TEST_WORKERS","3"))) as pool:
 for future in as_completed([pool.submit(run,item) for item in cases.items()]):
  r=future.result();results.append(r)
  print(r["case"],r["status"],r.get("size_mm"),"components",r.get("components"),"bed fit",r.get("all_parts_bed_fit"),str(r.get("error",""))[:350],flush=True)
(root/"cad_matrix_results.json").write_text(json.dumps(sorted(results,key=lambda r:r["case"]),indent=2))

raise SystemExit(0 if all(r["status"]=="PASS" for r in results) else 1)
