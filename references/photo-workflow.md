# Photo-to-tool-bin workflow

Contents: [Tracing mat](#3a-give-the-user-a-tracing-mat) · [Inspect photo](#3b-look-before-you-trace) · [Trace and correct](#3c-trace-then-inspect-and-correct) · [Design](#3d-design-the-bin) · [Validate and deliver](#3e-check-then-deliver)

Adapted from the MIT-licensed upstream workflow. Run scripts from the skill directory, or use absolute paths to scripts with absolute paths to input and output files. Use the dependency environment selected in SKILL.md. Never claim submillimetre precision or fit from imagery alone; measured thickness and a physical calibration check are required for precision.

## 3. Tool bins from a photo — you are the tracer

This is what makes the skill better than a tracing website: **you look at the photo and understand the
tools.** The scripts are your measuring instruments (perspective correction, millimetre-accurate edges,
OpenSCAD geometry); every decision about *what* the tool is, what the outline should be, how the tool
should sit and where fingers go is yours, made by looking. Never hand over a bin you haven't looked at.

### 3a. Give the user a tracing mat
Send `assets/mats/tool_tracing_mat_<paper>.pdf` (letter, a4, legal, a3, tabloid; regenerate any with
`scripts/make_mat.py --paper <name>`). Tell them:
- Print at **100% / Actual size** (not "Fit to page"); the 100 mm bar should measure 100 mm.
- Lay tools flat inside the dashed box, not touching each other or the box edge, in the pose they
  should sit in the bin (pliers closed or open, etc.).
- Photograph straight down, all four corner squares visible, soft even light (no hard shadows). A darker
  table under the sheet lets the script verify the print scale. Step back and zoom 2×.
- Tools longer than the box need the bigger paper (Legal/A3/Tabloid).

### 3b. Look before you trace
Open the photo and study it. For each tool, work out:
- **What it is** — "8-inch lineman pliers", "Phillips #2 screwdriver", "10 mm combination wrench". Use
  this to name the tool and to sanity-check the measured size later (lineman pliers are ~160–240 mm;
  if the trace says 90 mm, something is wrong).
- **Is it mirror-symmetric as it lies?** Pliers, cutters, screwdrivers, files, chisels: yes. Scissors
  (blades overlap), combination and adjustable wrenches (angled heads), utility knives: no. Your call
  beats the measured mirror score — a slightly uneven handle spread doesn't make pliers asymmetric, and a
  near-symmetric wrench still isn't.
- **Which end is the working end** (jaws, tip, blade, head).
- **Thickness** — from what the tool is (pliers ~12–18 mm at the joint, flat wrenches 4–8 mm,
  screwdriver handles 25–35 mm round). Ask the user only if it matters and you can't tell.
- **Trouble spots** — chrome that matches the paper, black parts in shadow, a lanyard or price sticker,
  a tool touching another.

Tell the user the tool identities and measured dimensions after the trace; distinguish visual guesses from measured geometry.

**Tools with more than one position or setting.** If the tool's shape changes — locking pliers open or
clamped shut, groove-joint/slip-joint pliers, adjustable wrenches, spring clamps and cutters, scissors,
folding tools — ask whether they want the pocket to take it in more than one position. If yes, ask for one
photo at each extreme they actually use (e.g. fully closed and opened as far as they open it; separate
photos, or side by side on one mat with names like `--names "Vise grip closed,Vise grip open"`), trace each,
then combine them:
```bash
python3 scripts/range_outline.py traced/Vise_grip_closed_outline.json traced/Vise_grip_open_outline.json \
        --name "Vise grip (closed to open)" --out traced/        # [--fixed 2=dx,dy,deg] [--flip-search]
```
Each pose is placed on the first by rotation and translation only — never a mirror; the tool lies the same
side up in every photo — choosing the placement that makes the combined shape smallest, so the parts that
don't move overlap. That's a heuristic: **open `<name>_poses.png`, check that the pose overlap matches how
the tool really moves** (pivot on pivot; for locking pliers, the fixed handle and jaw stay together), and
show it to the user. If it lined up the wrong parts, place the pose yourself with `--fixed INPUT=dx,dy,deg`
(1-based input order; mm and degrees CCW in the outline frame). Poses should all have the working end up
before you combine — fix an upside-down one with `trace_tool.py --flip`.
Build with `tool_bin.py ... --fill-gaps "<name>=14"` so the pocket can cover intermediate settings; use the same `--fill-gaps` setting in fit_sheet.py. Inspect both the alignment and physical fit; extreme-pose union and morphological closing are heuristics, not a proof of fit at all intermediate settings. The result is a
normal outline (use it in `fit_sheet.py` too); keep the per-pose outlines as well. Place finger scoops where
they work for every pose.

### 3c. Trace, then inspect and correct
```bash
python3 scripts/trace_tool.py photo.jpg --out traced/ --names "Lineman pliers,13mm wrench" \
        --sym "13mm wrench=no" [--flip NAME] [--include "x,y x,y ..."] [--exclude "x,y x,y ..."]
```
Names are assigned left-to-right as the tools lie on the mat. Outputs per tool: the true outline
(no clearance, no scoops; mm, centred, long axis vertical) as `<name>_outline.svg/.dxf/.csv/.json`, a
`<name>_outline.png` picture of it on a grid in its own coordinates, a `_symmetric` version for symmetric
tools, and a `<name>_check.jpg` close-up of the trace over the photo with a 5 mm grid in mat coordinates.
Plus `trace_overview.jpg` (all close-ups side by side — the one to show the user), `trace_check.jpg`,
`trace_grid.jpg` (whole page, 10 mm grid) and `trace_report.json`.

Now inspect, the way a careful person would:
1. **`<name>_check.jpg` for every tool** — does the line hug the real edge all the way round? Look
   closely at jaws, tips, the pivot, chrome, dark rubber, and the shadow side. If something is wrong,
   read the coordinates off the grid and rerun with `--include` (add a missed region — polygon in mat mm)
   or `--exclude` (cut away a shadow, sticker or lanyard). Repeat until it's right; usually 0–2 passes.
   Prefer better segmentation over hand polygons: light silver/chrome is handled by the paper flattening and
   metal-texture detection (on by default; `--texture N` sets the grain threshold, lower finds more,
   `--no-flatten` turns it off); then `--dark`/`--chroma`. When you do use `--include`, read coordinates off
   the labelled grid *lines*, not where the label text sits (a polygon placed by eye from a scaled crop once
   landed 6 mm off), then re-open the close-up and confirm it covers the part without spilling into a jaw mouth.
2. **`<name>_outline.png`** — is the working end up (+y)? If not, `--flip NAME`. Is the shape what the
   tool looks like? Does the symmetric decision match your judgment (`--sym NAME=yes|no`)?
3. **`trace_report.json`** — measured length vs. what you expect for that tool; warnings:
   print scale off >1.5% → reprint at 100%; tool touching the box edge (a straight cut across the tool in
   the check image, and it measures short) → rerun with the `--zone x0,y0,x1,y1` the warning suggests rather
   than asking for a new photo;
   tool missing → `--dark 60 --chroma 12` or `--include`; two tools merged → retake with a gap, or split
   them with an `--exclude` line between them; one tool split in two → `--include` a bridge.

**Always show the user `trace_overview.jpg` (attach the verified image or link the saved file) before building a final bin, and again after any retrace.** It puts every tool's close-up (photo, outline, 5 mm grid) side
by side. Also send a zoomed crop of anything you corrected or are unsure of (jaws, tips, chrome). Give the
measured sizes and ask them to confirm; their eye on the overlay catches errors you won't.

**Offer a paper fit check** (always offer it the first time someone makes a tool bin, or when they're unsure
about the fit). It costs a sheet of paper instead of an hour of printing:
```bash
python3 scripts/fit_sheet.py traced/Lineman_pliers_outline.json traced/13mm_wrench_outline.json         --defaults gridfinity_defaults.json --out traced/      # [--clearances 0.75,1.5,2] [--paper a4]
```
One PDF page per tool, at true size: the traced silhouette in grey, plus one coloured pocket line per
clearance (snug 0.75 / their saved clearance / loose 2 mm by default), using the same clearance shape as
`tool_bin.py` before scoop, top-chamfer and island adjustments. For pose ranges pass the same `--fill-gaps NAME=R`. Tell them to print at 100% (check the 100 mm bar), lay the tool on the grey shape,
and tell you which line leaves a small, even gap all round. Use that as `--clearance` and save it as
`clearance_mm` if it's a general preference. If a tool overhangs the grey shape somewhere, the trace is off
there — fix it with `--include` before building.

### 3d. Design the bin
Decide, from what the tools are and how the user will use them (ask only what you can't infer):
- **Grouping** — one bin per tool by default; group tools that are used together or that the user asked
  to keep together. Several outlines in one call share a bin, stacked side by side; to nest them
  head-to-tail or turn one, lay them out yourself with `--place NAME=ROT,X,Y`.
- **Adjustable / springy tools** — `--fill-gaps NAME=R` fills the jaw mouth and the space between handles
  (gaps up to ~2R mm), so the tool still drops in at other settings. Small islands of bin material left
  inside a pocket are removed (`--min-island`, default 150 mm²).
- **Pocket depth** — the tool only has to be held in place, not buried. Default 10 mm. Thin tools: about
  70% of thickness (`--thickness NAME=MM`). Round handles: about half the diameter (`--depth-for NAME=MM`).
  Keep the floors flat — that's what prints well and holds best.
- **Finger scoops** — place them where a hand actually grabs this tool, looking at `<name>_outline.png`
  and reading coordinates in that frame: `--scoop-at "NAME=x,y;x,y"` (scoop centres, usually just
  outside the outline edge). Pliers/cutters: both sides of the head. Screwdrivers, files: both sides of
  the handle. Wrenches: at the shaft middle. Scissors: through a finger loop. A scoop should let a finger
  get under the tool's edge — not sit next to a part that's flush. Use `--scoops auto` only for quick drafts.
```bash
python3 scripts/tool_bin.py traced/Lineman_pliers_outline.json --name "Lineman pliers" \
        --defaults gridfinity_defaults.json --out bins/ --scoops none \
        --scoop-at "Lineman pliers=-16,45;16,45" --fit-test
```
What the script handles: solid bin from the library with the user's feet/lip/magnet settings, pockets =
outline + clearance with a small top chamfer, slivers narrower than 5 mm removed, symmetric tools
aligned on their mirror axis with a perfectly symmetric pocket (people notice a tilted tool instantly),
and the smallest footprint with `wall_mm` of material all round. A bin too long for the bed is split into
side-by-side bins at the grid line where the pocket is narrowest (`--no-split` to turn off).

**Long tools near the bed limit:** scoops at a pocket's ends can push it over (a 182 mm pliers pocket on a
220 mm bed became 5.5 units and split into a useless 0.5-unit sliver plus a 5-unit bin). If the report shows a
split like that, move the scoops to the sides of the handles, or trim any `--include` overreach at the tips,
and rebuild before accepting a split.

### 3e. Check, then deliver
Look at `<name>_bin_render.png` (grey = pocket floor): is every pocket there, are the scoops where you
meant them, does the layout look sensible? Read the report: `watertight`, `warnings` (bed size, height
limit), bin size. Fix and rebuild if anything is off. Stacking-lip bins show the library's anti-slide
notches above dividers — they look like defects in renders; explain them rather than removing them. When a
rebuild changes the footprint (5×3 → 5×3.5), the old STL keeps its old name beside the new one; tell the
user which file is superseded. Then give the user:
- the bin STL, plus the fit-test STL (the top 3 mm of the bin — a 10-minute print to try the fit; offer
  it alongside the paper fit check, it's the next step up),
- the render,
- the outline files (SVG/DXF/CSV/JSON). **Always keep the outlines** — they let the user drop the tool
  into any other bin, layout or program later, and re-tracing a tool is a hassle.

If the user has a place they keep files, save everything per tool (e.g. `<output_folder>/<Tool>/`)
including the photo and `trace_overview.jpg`. The `.scad` file next to the STL references the base STL
beside it, so keep them together; anyone can open it in OpenSCAD and tweak.

### When the print comes back
If the user reports a fit issue, inspect their photo if supplied.
- Too tight/loose → adjust `clearance_mm` (save it if the user confirms it is a general preference). Err loose: an extra
  0.5 mm of slop is barely noticed, a pocket that's too tight is a reprint. To loosen an existing bin
  without retracing, wrap each pocket module in its `.scad` with `offset(r=EXTRA)` — e.g.
  `module cut0() { offset(r=0.75) polygon(...); }` — and re-render (render the bin before its fit-test
  `.scad`, which imports the bin STL).
- Tool sits tilted → symmetric tool not treated as symmetric; rerun with `--sym NAME=yes`.
- Hard to grab → move or add scoops.
Record lessons that apply to all future bins in the defaults `notes` only if the user makes them standing preferences.

