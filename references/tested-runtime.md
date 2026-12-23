# Verified full-engine runtime

Validated on a Linux x86_64 ChatGPT/Codex executor with Python 3.12 and OpenSCAD 2026.12.21 (Manifold and CGAL). Library: https://github.com/ostat/gridfinity_extended_openscad at commit `94d5a3e2d39e0b90894c042a255fc487cfcc9197`.

Direct Python dependencies tested:
- opencv-contrib-python-headless 5.1.0.95
- numpy 2.5.5
- scipy 1.18.1
- shapely 2.2.0
- trimesh 5.2.6
- ezdxf 1.4.5
- reportlab 5.2.0
- pillow 13.0.0
- manifold3d 4.0.0
- networkx 3.7

Use setup_env.sh --check, then --install if needed. Installation uses the runtime's trusted certificates and a private venv. The environment may be fresh on later executions, so do not assume packages are still installed. No need to install the legacy OpenSCAD package.

Validated representative customizers: half-grid feet, lips, label shelves, equal and irregular dividers, scoops, hardware holes, patterned walls, sliding lids, rectangular/outer-dimension split plates, item holders (AA, coin cell, hex, cards, USB, cartridge, router bits), drawer chest and insert, sockets, silverware, trays, removable walls (CGAL fallback), vertical dividers, sieve, glue stick, marble, and chess tile. Validate actual per-piece bed fit because packed layouts and long silverware may exceed a particular bed. These are representative cases, not all possible parameter combinations.

Photo workflow validated using upstream example real pliers photograph, upstream two-tool composite test image, synthetic calibrated adjustable-tool pose fixtures, and small-bed split tool-bin tests. The initial pliers trace contained shadows; `--no-flatten --chroma 30 --dark 110` corrected it to 161.7 × 56.5 mm. Do not blindly apply that threshold to silver/metal tools; inspect the photograph. Digital tests establish geometry and export, not physical print fit.
