"""Generate standard Gridfinity parts with gridfinity_extended_openscad, applying saved defaults.

  Bin (cup):
    python3 make_bin.py cup --width 2 --depth 1 --height 3 [--dividers 3x1] [--label] [--scoop]
                        [--foot half] [--no-lip] [--set key=value ...] --out bins/ [--name "Screws"]
  Baseplate:
    python3 make_bin.py baseplate --width 5 --depth 4 [--magnets] [--split] [--set key=value ...] --out plates/
  Any other library generator (item holder, lid, drawers, silverware, ...):
    python3 make_bin.py script gridfinity_item_holder.scad --set itemholder_known_batteries=\\"aa\\" --set width=[2,0] --out x/

--width/--depth are grid units (0.5 steps allowed); --height in 7 mm units. --set passes any
customizer variable straight through (values in OpenSCAD syntax: 3, true, "text", [2,0]).
See references/openscad-params.md for the useful variables.
"""
import argparse, json, math, os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gf_common import load_defaults, find_library, run_scad, base_params


def parse_set(items):
    out = {}
    for s in items or []:
        k, v = s.split('=', 1)
        k = k.strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k):
            raise ValueError(f"Invalid customizer parameter name: {k}")
        try:
            out[k.strip()] = json.loads(v)
        except json.JSONDecodeError:
            out[k.strip()] = v           # bare word -> string
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('kind', choices=['cup', 'baseplate', 'script']); ap.add_argument('scad', nargs='?')
    ap.add_argument('--width', type=float); ap.add_argument('--depth', type=float); ap.add_argument('--height', type=float, default=3)
    ap.add_argument('--dividers', help='NxM chambers, e.g. 3x1 (3 along width, 1 along depth)')
    ap.add_argument('--label', action='store_true'); ap.add_argument('--scoop', action='store_true', help='finger slide on the front wall')
    ap.add_argument('--foot', choices=['full', 'half']); ap.add_argument('--lip', dest='lip', action='store_true', default=None)
    ap.add_argument('--no-lip', dest='lip', action='store_false')
    ap.add_argument('--magnets', dest='magnets', action='store_true', default=None); ap.add_argument('--no-magnets', dest='magnets', action='store_false')
    ap.add_argument('--split', action='store_true', help='baseplate: split into bed-sized pieces')
    ap.add_argument('--set', action='append'); ap.add_argument('--defaults'); ap.add_argument('--out', default='.'); ap.add_argument('--name')
    ap.add_argument('--no-render', action='store_true')
    ap.add_argument('--backend', choices=['auto','manifold','cgal'], default='auto', help='auto: retry invalid Manifold meshes using CGAL')
    a = ap.parse_args()
    D = load_defaults(a.defaults)
    if a.magnets is not None: D['magnets'] = a.magnets
    lib = find_library(); out = os.path.abspath(a.out); os.makedirs(out, exist_ok=True)
    warn = []
    if a.kind == 'cup':
        w, d = a.width or 1, a.depth or 1
        p = dict(base_params(D, a.foot, a.lip), width=[w, 0], depth=[d, 0], height=[a.height, 0])
        if a.dividers:
            nx, ny = [int(x) for x in a.dividers.lower().split('x')]
            p.update(vertical_chambers=nx, horizontal_chambers=ny)
        if a.label: p['label_style'] = 'normal'
        if a.scoop: p['fingerslide'] = 'rounded'
        script = 'gridfinity_basic_cup.scad'
        name = a.name or f"bin {w:g}x{d:g}x{a.height:g}U"
        mm = (w * D['grid_pitch_mm'] - 0.5, d * D['grid_pitch_mm'] - 0.5)
        lip = D['stacking_lip'] if a.lip is None else a.lip
        if D.get('max_height_units') and a.height + (0.53 if lip else 0) > D['max_height_units']:
            warn.append(f"{a.height}U{' + lip' if lip else ''} is taller than the saved limit of {D['max_height_units']}U.")
    elif a.kind == 'baseplate':
        w, d = a.width or 1, a.depth or 1
        p = dict(Width=[w, 0], Depth=[d, 0], Enable_Magnets=bool(D['magnets']), Magnet_Size=D['magnet_size_mm'])
        if a.split:
            p.update(build_plate_enabled='enabled', build_plate_size=D['printer_bed_mm'])
        script = 'gridfinity_baseplate.scad'; name = a.name or f"baseplate {w:g}x{d:g}"
        mm = (w * D['grid_pitch_mm'], d * D['grid_pitch_mm'])
    else:
        if not a.scad: sys.exit("give the library .scad file name, e.g. gridfinity_item_holder.scad")
        script = a.scad; p = {}; name = a.name or os.path.splitext(a.scad)[0]; mm = None
    overrides = parse_set(a.set)
    p.update(overrides)
    if not re.fullmatch(r"gridfinity_[A-Za-z0-9_]+\.scad", script):
        ap.error("Choose a bundled Gridfinity generator basename, not a path.")
    if os.path.basename(name) != name or name in (".", "..") or not name.strip():
        ap.error("Name must be a filename stem, not a path.")
    if script == 'gridfinity_item_holder.scad':
        selectors = ('itemholder_known_tools','itemholder_known_batteries','itemholder_known_cell_batteries',
                     'itemholder_known_cards','itemholder_known_cartridges')
        chosen = [k for k in selectors if k in overrides and overrides[k] != "custom"]
        if len(chosen) > 1:
            ap.error("Select exactly one known holder category; use separate models for different categories.")
        if chosen:
            for k in selectors:
                if k != chosen[0]:
                    p[k] = "custom"
    # When only outer dimensions are supplied, maximize whole cells and fill the
    # leftover edge strips. Explicit Width/Depth or CLI width/depth stay authoritative.
    if a.kind == 'baseplate':
        pitch = float(D['grid_pitch_mm'])
        for outer_key, inner_key, cli_value in [('outer_Width','Width',a.width),('outer_Depth','Depth',a.depth)]:
            if outer_key in p and inner_key not in overrides and cli_value is None:
                dim = p[outer_key]
                if isinstance(dim, list) and len(dim) == 2:
                    cells = math.floor((dim[0]*pitch+dim[1])/pitch + 1e-8)
                    if cells < 1:
                        ap.error(f"{outer_key} is smaller than one grid cell.")
                    p[inner_key] = [cells,0]
    bed = D['printer_bed_mm']
    stl = os.path.join(out, f"{name}.stl")
    png_path = os.path.join(out, f"{name}_render.png")
    parts_dir = os.path.join(out, f"{name}_parts")
    if any(os.path.exists(q) for q in (stl, png_path, parts_dir)):
        ap.error("Output already exists; choose a new name or output directory.")
    import trimesh
    backend = 'manifold' if a.backend == 'auto' else a.backend
    src = os.path.join(lib, script)
    run_scad(src, stl, p, cwd=lib, backend=backend)
    m = trimesh.load(stl, force="mesh")
    if a.backend == 'auto' and not m.is_watertight:
        # Use a fresh temporary path and replace only the just-created output.
        with tempfile.TemporaryDirectory(dir=out) as td:
            retry = os.path.join(td, "cgal.stl")
            try:
                run_scad(src, retry, p, cwd=lib, backend="cgal")
                candidate = trimesh.load(retry, force="mesh")
                if candidate.is_watertight:
                    os.replace(retry, stl)
                    m = candidate; backend = 'cgal'
                    warn.append("Manifold mesh was not watertight; regenerated using CGAL.")
            except (SystemExit, Exception) as exc:
                warn.append(f"CGAL retry failed: {exc}")
    if not m.is_watertight or not m.is_volume:
        warn.append("Mesh is not a closed, consistently oriented solid; do not print before repair.")
    parts = m.split(only_watertight=False) if m.is_watertight else [m]
    def dims(mesh): return [round(float(x), 2) for x in mesh.extents]
    def fits(mesh):
        x,y = mesh.extents[:2]; bx,by = bed
        return bool((x<=bx+1e-5 and y<=by+1e-5) or (y<=bx+1e-5 and x<=by+1e-5))
    pieces = []
    # Multipart library output is often laid out with gaps larger than the bed.
    # Export each closed component at its own origin and retain its packed bounds.
    if len(parts)>1 and all(q.is_watertight and q.is_volume for q in parts):
        os.makedirs(parts_dir)
        for i, q in enumerate(sorted(parts,key=lambda t:(float(t.bounds[0,0]),float(t.bounds[0,1]),float(t.bounds[0,2]))),1):
            path = os.path.join(parts_dir, f"part_{i:02d}.stl")
            bounds = q.bounds.tolist(); size = dims(q); bed_fit = fits(q)
            q.apply_translation(-q.bounds[0]); q.export(path)
            pieces.append(dict(stl=path,size_mm=size,packed_bounds_mm=bounds,bed_fit=bed_fit,watertight=True))
    all_fit=all(fits(q) for q in parts)
    if not all_fit:
        warn.append(f"At least one physical part exceeds the configured {bed[0]} x {bed[1]} mm bed; split or resize.")
    if D.get('max_height_units') is not None and max(q.extents[2] for q in parts)>D['max_height_units']*D['height_unit_mm']+1e-5:
        warn.append("Actual mesh height exceeds the configured drawer height limit.")
    png = None
    if not a.no_render:
        from render_stl import render
        png = png_path; render(stl, png, top_z=m.bounds[1, 2] + 1)
    report=dict(stl=stl,render=png,generator=script,backend=backend,params=p,size_mm=dims(m),
                watertight=bool(m.is_watertight),is_volume=bool(m.is_volume),
                components=len(parts),individual_parts=pieces,all_parts_bed_fit=all_fit,warnings=warn)
    print(json.dumps(report, indent=1))



if __name__ == '__main__':
    main()
