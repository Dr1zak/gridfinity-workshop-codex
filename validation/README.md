# Advanced validation

Full-engine tests run 23 December 2026 using OpenSCAD 2026.12.21 and Gridfinity Extended OpenSCAD commit `94d5a3e2d39e0b90894c042a255fc487cfcc9197`. See [runtime details](../references/tested-runtime.md).

- 26/26 CAD cases passed the mesh and per-piece build-plate checks. The removable-wall example needed automatic CGAL fallback; its 37 individual components passed.
- Exact 381 × 279.4 mm drawer baseplate split into six printable pieces for a 180 × 180 mm bed.
- The real pliers photo detected four markers (0.33 mm reprojection error); refined outline measured 161.7 × 56.5 mm. Resulting 4.5 × 2 × 3U bin measured 188.5 × 83.5 × 21 mm.
- Upstream A4 composite with two tools traced four markers and generated a watertight 209.5 × 167.5 × 21 mm bin. Manual layout also passed.
- Synthetic adjustable-tool pose alignment and gap closure passed digital checks; manual registration overlap IoU was 0.847. Physical scale could not be independently verified for the synthetic fixtures.
- Small-bed split generated two watertight pliers parts and fit-test pieces for a 160 × 160 mm bed.
- Nine watertight fit-test STL files and three fit-check PDFs validated; seven SVG, DXF and CSV files independently parsed; five calibration mat page sizes checked.
- Long silverware case fits a 256 mm build plate, not a 220 mm bed.

## Examples

![Real pliers trace](examples/pliers_trace.jpg)

![Pliers insert](examples/pliers_bin.png)

![Two-tool composite organizer](examples/two_tool_bin.png)

![Synthetic adjustable-wrench range organizer](examples/adjustable_bin.png)

[Single-tool paper fit-check](examples/pliers_fit_check.pdf) · [Two-tool paper fit-check](examples/two_tool_fit_check.pdf)

The initial pliers image segmentation included handle shadows; threshold corrections resolved them for this example. These are representative digital test cases, not every possible combination, and neither physical fit nor 3D printing was verified. 
