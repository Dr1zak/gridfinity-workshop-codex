#!/usr/bin/env python3
"""Build and validate a clean, reproducible skill ZIP from the checked-out commit."""
import argparse
import hashlib
import re
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = ("SKILL.md", "LICENSE", "agents", "assets", "references", "scripts")
PREFIX = "gridfinity-workshop/"
REQUIRED = {
    "SKILL.md", "LICENSE", "agents/openai.yaml", "scripts/setup_env.sh",
    "scripts/make_bin.py", "scripts/trace_tool.py", "scripts/tool_bin.py",
    "scripts/fit_sheet.py", "scripts/range_outline.py",
    "references/photo-workflow.md", "references/openscad-params.md",
    *("assets/mats/tool_tracing_mat_" + paper + ".pdf"
      for paper in ("a3", "a4", "legal", "letter", "tabloid")),
}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    parser.add_argument("--ref", default="HEAD", help="Git commit or tag to package (default: HEAD)")
    args = parser.parse_args()
    destination = args.out.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / "gridfinity-workshop.zip"
    git = ["git", "-C", str(ROOT)]
    commit = subprocess.check_output(git + ["rev-parse", "--verify", args.ref + "^{commit}"], text=True).strip()
    tree = subprocess.check_output(git + ["ls-tree", "-r", "-z", commit, "--", *INCLUDE])
    expected = set()
    for item in tree.split(b"\0"):
        if not item:
            continue
        meta, filename = item.split(b"\t", 1)
        mode, kind, _ = meta.split()
        path = filename.decode("utf-8")
        require(kind == b"blob" and mode in (b"100644", b"100755"), f"Unexpected type/mode: {path}")
        require(not any(part in {".git", ".env", "__pycache__"} for part in Path(path).parts)
                and not path.endswith((".pyc", ".pyo")), f"Unexpected runtime file: {path}")
        expected.add(path)
    require(REQUIRED <= expected, f"Required files missing: {sorted(REQUIRED - expected)}")

    # git archive uses the commit timestamp; tracked bytes only, not workstation files.
    subprocess.run(git + ["archive", "--format=zip", "--prefix=" + PREFIX,
                          "--output=" + str(archive), commit, *INCLUDE], check=True)
    with zipfile.ZipFile(archive) as package:
        require(package.testzip() is None, "ZIP CRC validation failed")
        actual = {entry.filename.removeprefix(PREFIX) for entry in package.infolist()
                  if not entry.is_dir()}
        require(all(entry.filename.startswith(PREFIX) and ".." not in Path(entry.filename).parts
                    for entry in package.infolist()), "Unexpected archive path")
        require(actual == expected, "ZIP does not match the tracked skill manifest")
        skill_md = package.read(PREFIX + "SKILL.md").decode("utf-8")
        frontmatter = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", skill_md, re.S)
        require(frontmatter is not None and re.search(r"(?m)^name:\s*gridfinity-workshop\s*$", frontmatter[1])
                and re.search(r"(?m)^description:\s*\S", frontmatter[1]), "Invalid SKILL.md frontmatter")
        for name in sorted(actual):
            data = package.read(PREFIX + name)
            if name.endswith(".py"):
                compile(data, name, "exec")
            if name.endswith(".pdf"):
                require(data.startswith(b"%PDF-"), f"Invalid PDF: {name}")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (destination / "SHA256SUMS.txt").write_text(f"{digest}  {archive.name}\n", encoding="ascii")
    print(f"Validated {len(expected)} files from {commit}; {archive.stat().st_size} bytes")
    print(f"SHA-256: {digest}")


if __name__ == "__main__":
    main()
