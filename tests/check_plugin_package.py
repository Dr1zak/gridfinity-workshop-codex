#!/usr/bin/env python3
"""Verify both distribution ZIPs match, then execute a clean extracted skill."""
import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_plugin_zip import PLUGIN_FILES, SKILL_PREFIX, validate_files, validate_manifest


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def rejected(label, manifest, files):
    try:
        validate_manifest(manifest, files)
    except (ValueError, KeyError, TypeError):
        print(f"Rejected malformed manifest: {label}")
    else:
        raise RuntimeError(f"Invalid manifest accepted: {label}")


def run(command, cwd):
    completed = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=180)
    require(completed.returncode == 0, completed.stderr[-4000:] or completed.stdout[-4000:])
    return json.loads(completed.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=ROOT / "dist")
    parser.add_argument("--metadata-only", action="store_true", help="Skip local runtime smoke tests")
    args = parser.parse_args()
    with zipfile.ZipFile(args.dist / "gridfinity-workshop.zip") as skill_zip:
        expected = {SKILL_PREFIX + n.removeprefix("gridfinity-workshop/"): skill_zip.read(n)
                    for n in skill_zip.namelist() if not n.endswith("/")}
    with zipfile.ZipFile(args.dist / "gridfinity-workshop-plugin.zip") as plugin_zip:
        require(plugin_zip.testzip() is None, "Plugin archive CRC failed")
        names = plugin_zip.namelist()
        require(len(names) == len(set(names)), "Duplicate member")
        files = {name: plugin_zip.read(name) for name in names}
        require(set(files) - set(expected) == set(PLUGIN_FILES), "Unexpected plugin-level paths")
        manifest = validate_files(files, expected)
        for label, change in [
            ("invalid version", lambda m: m.update(version="latest")),
            ("MCP component", lambda m: m.update(mcpServers="./mcp.json")),
            ("missing local executor", lambda m: m["extensions"]["com.openai"].update(requires_local_executor=False)),
            ("excess subtitle", lambda m: m["extensions"]["com.openai"]["interface"].update(shortDescription="x"*31)),
            ("missing icon", lambda m: m["extensions"]["com.openai"]["interface"].update(logo="./missing.svg")),
            ("escaping icon path", lambda m: m["extensions"]["com.openai"]["interface"].update(logo="./../assets/icon.svg")),
            ("insecure privacy URL", lambda m: m["extensions"]["com.openai"]["interface"].update(privacyPolicyURL="http://example.test")),
        ]:
            revision = copy.deepcopy(manifest)
            change(revision)
            rejected(label, revision, files)
        print(f"Plugin {manifest['version']}: {len(expected)} skill files identical; {len(files)} total files.")
        if args.metadata_only:
            return
        with tempfile.TemporaryDirectory(prefix="gridfinity-plugin-test-") as tmp:
            work = Path(tmp)
            plugin_zip.extractall(work)
            skill = work / "skills" / "gridfinity-workshop"
            output = work / "output"
            output.mkdir()
            python = os.environ.get("GF_PYTHON", sys.executable)
            # All reads and generated output are confined to this isolated package or test fixture.
            check = subprocess.run(["bash", str(skill / "scripts/setup_env.sh"), "--check"],
                                   cwd=output, capture_output=True, text=True, timeout=60)
            require(check.returncode == 0, f"Extracted dependency check failed: {check.stdout} {check.stderr}")
            report = run([python, str(skill / "scripts/make_bin.py"), "cup",
                          "--width", "1", "--depth", "1", "--height", "2",
                          "--name", "plugin_smoke", "--out", str(output)], output)
            require(report["watertight"] and report["is_volume"] and report["all_parts_bed_fit"],
                    "Extracted plugin failed to generate a valid printable CAD bin")
            require(Path(report["stl"]).is_file() and Path(report["render"]).is_file(), "Missing CAD output")
            trace = run([python, str(skill / "scripts/trace_tool.py"), str(ROOT / "tests/fixtures/example_pliers.jpg"),
                         "--names", "Lineman pliers", "--no-flatten", "--chroma", "30", "--dark", "110",
                         "--sym", "Lineman pliers=yes", "--out", str(output / "trace")], output)
            require(len(trace["markers_used"]) == 4 and len(trace["tools"]) == 1, "Extracted photo trace failed")
            require(abs(trace["tools"][0]["length_mm"] - 161.7) < 6, "Unexpected pliers dimensions")
            print("Clean extracted package: offline runtime check, real CAD bin, and calibrated photo trace passed.")


if __name__ == "__main__":
    main()
