# Gridfinity Workshop for ChatGPT & Codex

An MIT-licensed adaptation of [aaldrich29/gridfinity-workshop](https://github.com/aaldrich29/gridfinity-workshop) for ChatGPT and Codex, with full-engine OpenSCAD generation, image-calibrated custom tool bins, print-bed-aware component export, mesh validation, and a limited basic offline fallback.

**[Download the ready-to-install skill ZIP (v1.0.0)](https://github.com/Dr1zak/gridfinity-workshop-codex/releases/download/v1.0.0/gridfinity-workshop-v1.0.0.zip)** — [Latest release](https://github.com/Dr1zak/gridfinity-workshop-codex/releases/latest) · [SHA-256 checksum](https://github.com/Dr1zak/gridfinity-workshop-codex/releases/download/v1.0.0/SHA256SUMS.txt)

**Official Plugin Directory submission package:** [Preparation and upload guide](plugin/SUBMISSION.md) · [Latest CI builds](https://github.com/Dr1zak/gridfinity-workshop-codex/actions/workflows/skill-ci.yml) (not yet listed in the public directory).

![Custom pliers insert generated from a calibrated real photograph](validation/examples/pliers_bin.png)

## Features

- Full- and half-grid cups, dividers, labels, lips, finger scoops and hardware holes.
- Custom drawer baseplates, printable multipart bins, lids, drawer chests, sockets and item holders.
- Calibrated ArUco tool-photo tracing, contour correction, symmetry, rotation and adjustable pose unions.
- CAD cutouts with configurable clearance, pocket depth and finger access; STL, SCAD, SVG, DXF, CSV, JSON, fit-check PDF and mesh renders.
- Automatic Manifold-to-CGAL retry for invalid meshes and independent bed-fit checks.

## Install the skill

The repository root is a complete agent skill. Its entrypoint is [SKILL.md](SKILL.md); the accompanying `scripts/`, `references/`, `assets/` and `agents/` folders must stay together.

Choose the installation method for your environment:

| Environment | Installation | Invoke |
|---|---|---|
| ChatGPT (where standalone skill upload is available) | Upload the skill package in Plugins → Skills | `@gridfinity-workshop` |
| Codex CLI or IDE extension | Extract release ZIP or clone into your local skills directory | `$gridfinity-workshop` |
| Codex project only | Extract release ZIP or clone into the project's `.agents/skills/` directory | `$gridfinity-workshop` |
| Direct terminal use | Clone anywhere and run the included scripts | Command-line arguments |

### 1. Install in ChatGPT

1. Download the [ready-to-install skill ZIP (v1.0.0)](https://github.com/Dr1zak/gridfinity-workshop-codex/releases/download/v1.0.0/gridfinity-workshop-v1.0.0.zip) from the release assets. Do not use GitHub's automatically generated source-code ZIP; no extraction or repackaging is needed for ChatGPT.
2. Review the source and license before installing. The release archive contains the complete `gridfinity-workshop/` skill directory.
3. In ChatGPT, open **Plugins → Skills → Add → Upload from your computer** and select the downloaded ZIP.
4. Wait for the scan and review any warnings. Verify **Gridfinity Workshop** appears among your installed skills.
5. In a chat, type `@` and select **Gridfinity Workshop** if the skill selector is available. You can also ask ChatGPT to use the installed skill by name.

To build a minimal upload package yourself instead of using the release ZIP, run:

```bash
git clone https://github.com/Dr1zak/gridfinity-workshop-codex.git
cd gridfinity-workshop-codex
python3 tools/build_release_zip.py --out dist
```

This excludes the test fixtures, validation outputs, Git history and any untracked local files. The prebuilt [release ZIP](https://github.com/Dr1zak/gridfinity-workshop-codex/releases/download/v1.0.0/gridfinity-workshop-v1.0.0.zip) is recommended for most users.

**Availability:** Skill upload and standalone skill access depend on your account, workspace settings and ChatGPT surface. If you do not see the Skills upload option, check your workspace settings or use the desktop app where standalone skills are supported. Installing the skill does not automatically grant shell, internet, or CAD execution access. See [OpenAI's ChatGPT skills guide](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) and [Build skills](https://learn.chatgpt.com/docs/build-skills).

**Example ChatGPT prompt:**

> @gridfinity-workshop Create a Gridfinity organizer for my 380 × 270 mm drawer. My printer has a 180 × 180 mm bed. Generate the baseplate segments and a 2 × 2 × 3U divided bin, validate the STLs and show previews.

For a custom tool bin, attach an overhead photo of the tools on a printed tracing mat and give the measured tool thicknesses and printer bed dimensions. Ask ChatGPT to review the outline before generating CAD.

### 2. Install in Codex CLI or IDE extension

**From the release ZIP:** Download the [ready-to-install ZIP (v1.0.0)](https://github.com/Dr1zak/gridfinity-workshop-codex/releases/download/v1.0.0/gridfinity-workshop-v1.0.0.zip) and extract its `gridfinity-workshop/` directory into `~/.agents/skills/` (all projects) or `.agents/skills/` inside the target project. Confirm that `gridfinity-workshop/SKILL.md` is directly under your chosen skills directory. Choose only one method/scope to avoid duplicate skills.

**From Git:** Install once for all projects (Linux/macOS; also usable from WSL):

```bash
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/Dr1zak/gridfinity-workshop-codex.git \
  "$HOME/.agents/skills/gridfinity-workshop"
```

Or install for one project only, from that project's root:

```bash
mkdir -p .agents/skills
git clone https://github.com/Dr1zak/gridfinity-workshop-codex.git \
  .agents/skills/gridfinity-workshop
```

Choose one scope to avoid duplicate skill entries. Codex discovers skills in these directories (see the [official skill discovery guide](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)).

Alternatively, in Codex, invoke the bundled `$skill-installer` and ask it to install the skill from the root of [this repository](https://github.com/Dr1zak/gridfinity-workshop-codex). If your installer cannot import a repository-root skill, use the explicit clone method above.

In Codex CLI, start `codex` in your intended working directory. Type `$` to select Gridfinity Workshop, or open the `/skills` picker. In an IDE extension, use its skill selection interface or mention the skill directly in the prompt.

**Example Codex prompt:**

> $gridfinity-workshop Check the runtime dependencies, generate a 2 × 3 × 4U half-grid bin with dividers and a label shelf, and export a watertight STL and a render to output/.

To update a Git-cloned user-scope installation:

```bash
git -C "$HOME/.agents/skills/gridfinity-workshop" pull --ff-only
```

For a project-scoped installation, run the same command targeting `.agents/skills/gridfinity-workshop`. If the skill is not selectable after installing, open a new session in the target project and verify that `SKILL.md` exists directly inside the skill directory.

### 3. Set up the CAD runtime

Skill installation and CAD dependency installation are separate steps. In ChatGPT or Codex, ask the skill to check its execution environment first:

> Check the Gridfinity Workshop runtime. If required dependencies are missing and this environment permits installation, install them and run the CAD smoke test. Report any unavailable capabilities.

To set up manually, open a terminal in the repository or installed skill directory. On Linux x86_64 with permitted downloads:

```bash
bash scripts/setup_env.sh --check
# Run only if the check reports missing dependencies:
bash scripts/setup_env.sh --install
```

Copy and run the three `export` lines printed by a successful setup in the active shell. If launching Codex locally, launch it from that shell when you want it to inherit those exports.

Authorize dependency downloads explicitly before running the installer. It does not install software on skill invocation. The installer creates a private environment under `~/.gridfinity` instead of modifying system Python. It downloads a recent OpenSCAD snapshot, OpenCV with ArUco support, the Python geometry packages and the [Gridfinity Extended OpenSCAD](https://github.com/ostat/gridfinity_extended_openscad) library. On macOS or Windows, supply a compatible recent OpenSCAD version and the Python packages manually, or use an appropriate Linux/WSL environment. See [tested runtime](references/tested-runtime.md) for the exact validated versions.

- A ChatGPT or remote Codex executor is separate from your local machine. A fresh executor may need setup again.
- If dependency downloads or shell access are unavailable, the skill can provide the bundled mats and a limited offline workflow where supported. It will not claim to have generated or validated CAD without the necessary tools.
- The included preview and fit-test outputs are digital checks, not a guarantee of physical fit.

## Official ChatGPT and Codex Plugin Directory package

The repository now also builds a separate portable, skills-only plugin for submission to the shared official Plugin Directory. The manifest is [plugin/plugin.json](plugin/plugin.json); the builder copies the canonical skill into the plugin so both distributions use the same implementation. It declares local execution as required, includes no MCP server or hooks, and documents its privacy and runtime boundaries.

- **Standalone skill:** `gridfinity-workshop.zip` — upload through the Skills interface or extract into the Codex skill directory.
- **Directory plugin:** `gridfinity-workshop-plugin.zip` — upload through [OpenAI Platform → Plugins](https://platform.openai.com/plugins) for publisher verification and review, or extract into a local test marketplace. Do not upload this ZIP through the standalone Skills upload interface.

See the [submission and clean desktop test guide](plugin/SUBMISSION.md), [privacy policy](PRIVACY.md), [support](SUPPORT.md), and [terms of use](TERMS.md). This package has not been approved or listed by OpenAI. A verified publisher must submit it and address any platform scan findings. The desktop-only declaration reflects the local CAD dependencies; full CAD is not guaranteed in a web/mobile executor.

## Use the skill

You can use natural-language requests in ChatGPT or Codex without needing to run individual Python commands.

| Task | Example request after invoking the skill |
|---|---|
| Divided parts bin | Generate a 2 × 3 × 4U bin with six compartments, a label shelf and magnets. |
| Drawer baseplate | Fit a 381 × 279.4 mm drawer using a 180 × 180 mm print bed. Export individual printable pieces. |
| Photo-to-tool bin | Trace the attached calibrated photo, confirm each tool outline, and make a custom insert with finger scoops. |
| Adjustable tool | Combine my closed and open wrench photos to create a range-of-motion pocket and fit-test slice. |
| Validate a design | Check STL watertightness, positive volume, overall dimensions and bed fit; save a render. |

For photo-based inserts, print the appropriate [tracing mat](#tracing-mats) at 100% actual size, measure its scale bar, take a clear overhead picture with all four markers visible, and provide measured tool thickness, drawer dimensions, build-plate size and clearance preferences. Review the trace, print a fit-test piece, then print the final bin.

## Direct command-line examples

The following script examples assume you are in the skill directory and that the runtime exports are set as described above.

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

## Automated testing and release builds

[GitHub Actions workflow](https://github.com/Dr1zak/gridfinity-workshop-codex/actions/workflows/skill-ci.yml)

The workflow runs on pushes and pull requests to `main`, manual dispatch, and newly published GitHub releases. It installs the full CAD runtime, runs the 26-case CAD matrix and calibrated photo-to-bin regression suite (including adjustable tools, multi-tool pockets, small-bed splits, and all five tracing mat sizes), builds both ZIP formats only after the tests pass, validates the plugin metadata and archive, verifies that the two packages contain identical skill files, and smoke-tests a freshly extracted plugin. Failure diagnostics are available as workflow artifacts.

To publish a new version, create a release from a commit containing the workflow and publish it. After the release workflow succeeds, the following assets are attached automatically:

- `gridfinity-workshop.zip` — ready to upload into ChatGPT or extract into a Codex skills directory.
- `gridfinity-workshop-plugin.zip` — portable skills-only directory-submission package.
- `SHA256SUMS.txt` — SHA-256 checksums for both ZIPs.

The release-only upload job has permission to write release assets; the test job has read-only repository access. The workflow does not overwrite conflicting assets. A newly published release may be visible before testing completes. The original v1.0.0 assets retain their existing filenames; new releases use the stable filenames above. Find the current assets on the [latest release page](https://github.com/Dr1zak/gridfinity-workshop-codex/releases/latest).

To build the validated archives locally from a committed checkout:

```bash
python3 tools/build_release_zip.py --out dist
python3 tools/build_plugin_zip.py --out dist
(cd dist && sha256sum --check SHA256SUMS.txt && sha256sum --check PLUGIN-SHA256SUMS.txt)
python3 tests/check_plugin_package.py --dist dist --metadata-only
```

The Plugin Directory package version follows a SemVer release tag in release builds; otherwise it uses the version in `plugin/plugin.json`. GitHub Actions does not submit to or publish in the official Plugin Directory.

To re-run the photo regression suite locally after installing the CAD runtime and Poppler's `pdfinfo` utility:

```bash
"$GF_PYTHON" tests/run_photo_workflows.py
```

## License and attribution

[MIT](LICENSE), retaining the original Gridfinity Workshop contributors' copyright and license. The upstream CAD library and downloaded dependencies are separate projects with their own licensing. This adaptation is not affiliated with upstream maintainers. 
