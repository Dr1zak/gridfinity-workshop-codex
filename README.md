# Gridfinity Workshop for ChatGPT & Codex

An MIT-licensed adaptation of [aaldrich29/gridfinity-workshop](https://github.com/aaldrich29/gridfinity-workshop) for ChatGPT and Codex, with full-engine OpenSCAD generation, image-calibrated custom tool bins, print-bed-aware component export, mesh validation, and a limited basic offline fallback.

![Custom pliers insert generated from a calibrated real photograph](validation/examples/pliers_bin.png)

## Features

- Full- and half-grid cups, dividers, labels, lips, finger scoops and hardware holes.
- Custom drawer baseplates, printable multipart bins, lids, drawer chests, sockets and item holders.
- Calibrated ArUco tool-photo tracing, contour correction, symmetry, rotation and adjustable pose unions.
- CAD cutouts with configurable clearance, pocket depth and finger access; STL, SCAD, SVG, DXF, CSV, JSON, fit-check PDF and mesh renders.
- Automatic Manifold-to-CGAL retry for invalid meshes and independent bed-fit checks.

## Install and use

The repository root is a self-contained agent skill. Use [SKILL.md](SKILL.md) as the skill instructions in ChatGPT or Codex. The complete directory (including scripts, references and assets) is required; the Markdown file alone is insufficient.

For a Linux x86_64 environment with permitted downloads, run from the repository root:

```bash
bash scripts/setup_env.sh --check
# Install only if needed:
bash scripts/setup_env.sh --install
```

Copy the three environment exports printed by the setup script into the active shell. The installer creates a private environment under `~/.gridfinity` rather than modifying system Python; it fetches a recent OpenSCAD snapshot and the [Gridfinity Extended OpenSCAD](https://github.com/ostat/gridfinity_extended_openscad) library. On macOS or Windows, provide a compatible OpenSCAD snapshot and the Python dependencies manually. A fresh executor may require installation again. See [tested runtime](references/tested-runtime.md) for the exact validated versions.

### Generate a divided cup

```bash
"$GF_PYTHON" scripts/make_bin.py cup --width 2 --depth 1 --height 4   --dividers 3x1 --label --out output/cup --name screws
```

### Generate a calibrated custom tool insert

1. Print the [A4 tracing mat](assets/mats/tool_tracing_mat_a4.pdf) at actual size (100%); verify the scale bar, use flat even lighting and keep the four markers visible.
2. Trace the overhead tool photograph and visually inspect the outline. For the supplied real pliers fixture, the tested shadow correction is:

```bash
"$GF_PYTHON" scripts/trace_tool.py tests/fixtures/example_pliers.jpg   --names "Lineman pliers" --sym "Lineman pliers=yes"   --no-flatten --chroma 30 --dark 110 --out output/pliers-trace
```

3. Measure actual tool thickness and choose the pocket depth, clearance and finger access. Example geometry uses a 10 mm pocket and 1.5 mm clearance, not a universal fit specification:

```bash
"$GF_PYTHON" scripts/tool_bin.py output/pliers-trace/Lineman_pliers_outline.json   --name "Pliers insert" --out output/pliers-bin --height-units 3   --depth 10 --clearance 1.5 --foot half --no-lip --fit-test
```

4. Inspect the generated geometry and print the fit test before manufacturing the final organizer. See [photo workflow](references/photo-workflow.md) for manual mask corrections, multiple tools, adjustable-tool poses and matching fit sheets.

### Tracing mats

[A4](assets/mats/tool_tracing_mat_a4.pdf) · [A3](assets/mats/tool_tracing_mat_a3.pdf) · [Letter](assets/mats/tool_tracing_mat_letter.pdf) · [Legal](assets/mats/tool_tracing_mat_legal.pdf) · [Tabloid](assets/mats/tool_tracing_mat_tabloid.pdf)

## Validation

The full-engine regression ran 26 CAD cases; all passed watertightness, positive-volume and individual print-bed-fit checks. Nine 3 mm fit-test meshes and all five tracing-mat formats also passed digital checks. See [Validation](validation/README.md) and the [machine-readable matrix](validation/reports/cad_matrix_results.json).

Re-run the CAD matrix after setting the exports from setup:

```bash
"$GF_PYTHON" tests/run_cad_matrix.py
```

The runner creates local CAD outputs and a fresh JSON result under `tests/`; the committed historical results remain in `validation/reports/`.

The fixture images and renders are digital examples. No physical fit or printer tolerance was tested. Photo-based pockets require measured thicknesses and visual confirmation of the traced contour.

## License and attribution

[MIT](LICENSE), retaining the original Gridfinity Workshop contributors' copyright and license. The upstream CAD library and downloaded dependencies are separate projects with their own licensing. This adaptation is not affiliated with upstream maintainers. 
