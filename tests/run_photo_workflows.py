#!/usr/bin/env python3
"""End-to-end digital regression: calibrated fixtures → outlines → printable tool bins."""
import argparse
import csv
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import ezdxf
import trimesh
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
SCRIPTS = ROOT / "scripts"
PAPERS = {"a3": (297,420), "a4": (210,297), "letter": (215.9,279.4),
          "legal": (215.9,355.6), "tabloid": (279.4,431.8)}


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def run(out, script, *args, json_output=True):
    out.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, str(SCRIPTS / script), *map(str,args), "--out", str(out)]
    proc = subprocess.run(command, capture_output=True, text=True, timeout=600)
    (out / "logs.txt").write_text(proc.stdout + "\n" + proc.stderr)
    require(proc.returncode == 0, f"{script} failed: {proc.stderr[-2000:]}")
    if not json_output:
        return None
    result = json.loads(proc.stdout)
    (out / "report.json").write_text(json.dumps(result, indent=2))
    return result


def page_check(path, size_mm, pages=1):
    info = subprocess.check_output(["pdfinfo", str(path)], text=True)
    n = re.search(r"^Pages:\s+(\d+)", info, re.M)
    size = re.search(r"^Page size:\s+([\d.]+) x ([\d.]+) pts", info, re.M)
    require(n and int(n[1]) == pages and size, f"PDF page count or geometry invalid: {path}")
    require(all(abs(float(v) - mm*72/25.4) < 1 for v, mm in zip(size.groups(),size_mm)),
            f"Incorrect PDF paper size: {path}")


def check_outline(path):
    j = json.loads(path.read_text())
    require(len(j["points"]) >= 10, f"Outline too small: {path}")
    ET.parse(path.with_suffix(".svg"))
    require(len(ezdxf.readfile(path.with_suffix(".dxf")).modelspace()) > 0, "Empty DXF")
    with path.with_suffix(".csv").open(newline="") as file:
        require(sum(1 for _ in csv.reader(file)) > 10, "Empty CSV")
    with Image.open(path.with_suffix(".png")) as image:
        image.verify()


def trace(out, photo, names, paper, dimensions, *flags):
    report = run(out, "trace_tool.py", FIXTURES / photo, "--names", ",".join(names), *flags)
    require(report["paper"] == paper and len(report["markers_used"]) == 4, "Missing four-marker calibration")
    require(report["marker_error_mm"] <= 1.5, "Excess marker reprojection error")
    require(len(report["tools"]) == len(names), "Wrong number of traced tools")
    outlines = []
    for tool, (length,width) in zip(report["tools"], dimensions):
        require(abs(tool["length_mm"]-length) <= 6 and abs(tool["width_mm"]-width) <= 6,
                f"Unexpected trace dimensions: {tool}")
        path = out / tool["outline"]
        check_outline(path)
        outlines.append(path)
    with Image.open(out / report["overview_image"]) as image:
        image.verify()
    return outlines


def fit_pdf(out, outlines, paper, *flags):
    report = run(out, "fit_sheet.py", *outlines, "--paper", paper, *flags)
    require(report["pdf"] and len(report["pages"]) == len(outlines), "Fit sheet did not cover every tool")
    page_check(Path(report["pdf"]), PAPERS[paper], len(outlines))
    return report


def as_list(value):
    return value if isinstance(value, list) else [value]


def check_mesh(path, bed):
    mesh = trimesh.load_mesh(path)
    require(mesh.is_watertight and mesh.is_volume, f"Mesh not a closed positive volume: {path}")
    x,y,z = mesh.extents
    require(z > 0 and ((x <= bed[0]+.01 and y <= bed[1]+.01) or
                       (x <= bed[1]+.01 and y <= bed[0]+.01)), f"Mesh does not fit bed: {path}")


def tool_bin(out, outlines, name, bed=(220,220), *flags, parts=1):
    out.mkdir(parents=True, exist_ok=True)
    defaults = out / "defaults.json"
    defaults.write_text(json.dumps({"printer_bed_mm": bed, "stacking_lip": False}))
    report = run(out, "tool_bin.py", *outlines, "--name", name, "--defaults", defaults,
                 "--height-units", 3, "--depth", 10, "--clearance", 1.5,
                 "--no-lip", "--fit-test", *flags)
    require(report["watertight"] and report["fit_test_watertight"] and report["individual_parts_bed_fit"],
            "Tool-bin or fit-test validation failed")
    stls = as_list(report["stl"])
    fits = as_list(report["fit_test"])
    require(len(stls) == len(fits) == parts, f"Unexpected component count: {len(stls)}")
    for file in stls + fits:
        check_mesh(Path(file), bed)
    with Image.open(report["render"]) as image:
        image.verify()
    for file in as_list(report["scad"]) + as_list(report["base"]):
        require(Path(file).is_file() and Path(file).stat().st_size > 0, "Missing reusable CAD source or base")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "tests" / "photo-results")
    args = parser.parse_args()
    output = args.out.resolve()
    summary = []
    def passed(name):
        summary.append({"case":name,"status":"PASS"})
        print(f"{name}: PASS", flush=True)

    mats = output / "mats"
    run(mats, "make_mat.py", "--paper", "all", json_output=False)
    for paper, size in PAPERS.items():
        filename = f"tool_tracing_mat_{paper}.pdf"
        page_check(mats / filename, size)
        page_check(ROOT / "assets" / "mats" / filename, size)
    passed("five_mat_sizes")

    pliers = trace(output / "pliers-trace", "example_pliers.jpg", ["Lineman pliers"], "letter",
                   [(161.7,56.5)], "--no-flatten", "--chroma", 30, "--dark", 110,
                   "--sym", "Lineman pliers=yes")
    fit_pdf(output / "pliers-fit", pliers, "letter")
    tool_bin(output / "pliers-bin", pliers, "Pliers photo insert", (220,220), "--foot", "half",
             "--scoops", "none", "--scoop-at", "Lineman pliers=-15,50;15,50")
    passed("real_photo_to_bin")
    tool_bin(output / "split-bin", pliers, "Split pliers insert", (160,160), "--foot", "half",
             "--scoops", "none", "--scoop-at", "Lineman pliers=-15,50;15,50", parts=2)
    passed("small_bed_split")

    two = trace(output / "two-tool-trace", "tools_on_a4_mat.jpg", ["Lineman pliers","Wrench"], "a4",
                [(162,56.3),(132.5,45.2)], "--sym", "Lineman pliers=yes", "--sym", "Wrench=no",
                "--flip", "Wrench")
    fit_pdf(output / "two-tool-fit", two, "a4")
    result = tool_bin(output / "two-tool-bin", two, "Two tool organizer", (256,256), "--foot", "full",
                      "--thickness", "Wrench=6", "--scoops", "0.3")
    require(len(result["tools"]) == 2 and abs(result["tools"][1]["pocket_depth_mm"]-4.2)<.01,
            "Different tool pocket depths were not preserved")
    passed("composite_two_tool_bin")

    closed = trace(output / "closed-trace", "adjustable_closed.jpg", ["closed_pose"], "a4",
                   [(167.6,46.5)], "--sym", "closed_pose=no")
    opened = trace(output / "open-trace", "adjustable_open.jpg", ["open_pose"], "a4",
                   [(168.1,64.2)], "--sym", "open_pose=no")
    pose_dir = output / "pose-union"
    combined = run(pose_dir, "range_outline.py", *closed, *opened, "--name", "Adjustable wrench range", "--flip-search")
    require(combined["poses"][0]["overlap_iou"] >= .55, "Adjustable pose alignment did not overlap")
    outlines = [pose_dir / combined["outline"]]
    check_outline(outlines[0])
    gap = "Adjustable wrench range=14"
    fit_pdf(output / "pose-fit", outlines, "a4", "--fill-gaps", gap)
    tool_bin(output / "pose-bin", outlines, "Adjustable wrench range insert", (220,220), "--foot","full",
             "--thickness", "Adjustable wrench range=6", "--fill-gaps",gap, "--scoops","0.3")
    passed("synthetic_adjustable_pose_union")

    (output / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"{len(summary)} photo/calibration cases passed; physical fit is not certified.")


if __name__ == "__main__":
    main()
