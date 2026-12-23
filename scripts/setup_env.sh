#!/usr/bin/env bash
# ChatGPT/Codex adaptation of upstream MIT-licensed setup.
# --check is read-only and offline. --install uses network and a private venv.
set -euo pipefail
PREFIX="${GF_PREFIX:-$HOME/.gridfinity}"
LIB="${GRIDFINITY_LIB:-$HOME/gridfinity_extended_openscad}"
PY="${GF_PYTHON:-python3}"
MODE="${1:---check}"
[[ "$MODE" == --check || "$MODE" == --install ]] || { echo 'usage: setup_env.sh [--check|--install]' >&2; exit 2; }
if [[ -x "$PREFIX/venv/bin/python" && -z "${GF_PYTHON:-}" ]]; then PY="$PREFIX/venv/bin/python"; fi
deps_ok() { "$PY" -c 'import cv2, numpy, scipy, shapely, trimesh, ezdxf, reportlab, PIL, manifold3d, networkx; assert hasattr(cv2.aruco, "ArucoDetector")' 2>/dev/null; }
modern() { "$1" --version 2>&1 | grep -qE 'version 20(2[4-9]|[3-9][0-9])'; }
OSCAD=""
for c in "${OPENSCAD:-}" "$PREFIX/bin/oscad" openscad-nightly openscad; do
  if [[ -n "$c" ]] && command -v "$c" >/dev/null 2>&1 && modern "$c"; then OSCAD="$(command -v "$c")"; break; fi
done
if [[ "$MODE" == --install ]]; then
  mkdir -p "$PREFIX/bin"
  if ! deps_ok; then
    python3 -m venv "$PREFIX/venv"
    PY="$PREFIX/venv/bin/python"
    "$PY" -m pip install opencv-contrib-python-headless numpy scipy shapely trimesh ezdxf reportlab pillow manifold3d networkx
  fi
  if [[ -z "$OSCAD" ]]; then
    if [[ "$(uname -s)" != Linux || "$(uname -m)" != x86_64 ]]; then
      echo 'Install a current OpenSCAD snapshot manually and set OPENSCAD.' >&2; exit 1
    fi
    NAME=$(curl --connect-timeout 15 --max-time 45 -fsSL https://files.openscad.org/snapshots/ | grep -oE 'OpenSCAD-[0-9.]+-x86_64\.AppImage' | sort -Vu | tail -1)
    [[ -n "$NAME" ]] || { echo 'Cannot obtain OpenSCAD snapshot listing.' >&2; exit 1; }
    DEST="$PREFIX/$NAME.extracted"
    if [[ ! -x "$DEST/squashfs-root/AppRun" ]]; then
      mkdir -p "$DEST"
      curl --connect-timeout 15 --max-time 600 -fsSL -o "$DEST/snapshot.AppImage" "https://files.openscad.org/snapshots/$NAME"
      chmod +x "$DEST/snapshot.AppImage"
      (cd "$DEST" && ./snapshot.AppImage --appimage-extract >/dev/null)
    fi
    OSCAD="$DEST/squashfs-root/AppRun"
    ln -sfn "$OSCAD" "$PREFIX/bin/oscad"
  fi
  if [[ ! -f "$LIB/gridfinity_basic_cup.scad" ]]; then
    # Use the runtime's configured trusted CA bundle when present; never disable TLS.
    if [[ -n "${SSL_CERT_FILE:-}" && -r "$SSL_CERT_FILE" && -z "${GIT_SSL_CAINFO:-}" ]]; then
      GIT_SSL_CAINFO="$SSL_CERT_FILE" git clone --depth 1 https://github.com/ostat/gridfinity_extended_openscad "$LIB"
    else
      git clone --depth 1 https://github.com/ostat/gridfinity_extended_openscad "$LIB"
    fi
  fi
fi
ok=1
if deps_ok; then echo 'Python dependencies: OK'; else echo 'Python dependencies: MISSING (including OpenCV ArUco/geometry packages)'; ok=0; fi
if [[ -n "$OSCAD" ]] && modern "$OSCAD"; then echo "OpenSCAD: $("$OSCAD" --version 2>&1 | tail -1)"; else echo 'OpenSCAD development snapshot: MISSING'; ok=0; fi
if [[ -f "$LIB/gridfinity_basic_cup.scad" ]]; then echo "Library: $LIB"; else echo 'gridfinity_extended_openscad: MISSING'; ok=0; fi
if [[ "$ok" == 0 ]]; then
  echo 'Full engine unavailable. Use bundled mats or offline_basic.py for supported basic parts. Install missing dependencies in a permitted network environment.' >&2
  exit 1
fi
if [[ "$MODE" == --install ]]; then
  TMP="$(mktemp -d)"; trap 'rm -rf -- "$TMP"' EXIT
  "$OSCAD" --backend=manifold -o "$TMP/test.stl" -D 'width=[1,0]' -D 'depth=[1,0]' -D 'height=[2,0]' "$LIB/gridfinity_basic_cup.scad"
  test -s "$TMP/test.stl" || { echo 'Smoke test did not produce an STL' >&2; exit 1; }
fi
printf 'export GF_PYTHON=%q\nexport OPENSCAD=%q\nexport GRIDFINITY_LIB=%q\n' "$(command -v "$PY")" "$OSCAD" "$LIB"
