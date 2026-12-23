#!/usr/bin/env python3
"""Build a portable, skills-only directory-submission ZIP from committed sources.

The standalone skill remains canonical. The plugin embeds exactly the same
tracked skill files under skills/gridfinity-workshop/; no runtime or user
data, hooks, MCP servers, credentials, or test fixtures are included.
"""
import argparse
import hashlib
import json
import re
import stat
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
SKILL_PREFIX = "skills/gridfinity-workshop/"
PLUGIN_FILES = {
    "plugin.json": "plugin/plugin.json",
    "assets/icon.svg": "assets/icon.svg",
    "LICENSE": "LICENSE",
    "PRIVACY.md": "PRIVACY.md",
    "SUPPORT.md": "SUPPORT.md",
    "TERMS.md": "TERMS.md",
}
ALLOWED_ROOT_FIELDS = {"$schema", "name", "version", "description", "author",
                       "homepage", "repository", "license", "keywords", "extensions"}
SEMVER = re.compile(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)"
                    r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
                    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def limited_text(value, key, limit):
    require(isinstance(value, str) and value.strip() and len(value) <= limit,
            f"Invalid or missing {key} (maximum {limit} characters)")


def https_url(value, key):
    limited_text(value, key, 1024)
    parsed = urlsplit(value)
    require(parsed.scheme == "https" and parsed.hostname and
            not parsed.username and not parsed.password, f"Invalid HTTPS URL: {key}")


def valid_path(name):
    parts = name.split("/")
    return (name and not name.startswith("/") and "\\" not in name and
            all(p not in ("", ".", "..", ".git", ".env", "__pycache__") for p in parts))


def validate_icon(data):
    require(0 < len(data) <= 5 * 1024 * 1024, "Icon is missing or exceeds 5 MiB")
    root = ET.fromstring(data)
    require(root.tag == "{http://www.w3.org/2000/svg}svg", "Expected an SVG icon")
    width, height = float(root.attrib["width"]), float(root.attrib["height"])
    require(width == height and 48 <= width <= 4096, "Icon must be square and at least 48 px")
    box = [float(p) for p in root.attrib["viewBox"].split()]
    require(len(box) == 4 and box[2] == box[3] and box[2] >= 48, "Invalid icon viewBox")
    allowed_tags = {"svg", "title", "rect", "path", "g", "circle", "line", "polygon"}
    for node in root.iter():
        require(node.tag.rsplit("}", 1)[-1] in allowed_tags, "Unsupported SVG element")
        require(not any(k.lower().startswith("on") or "href" in k.lower() or
                        "url(" in v.lower() or "javascript:" in v.lower()
                        for k, v in node.attrib.items()), "Unsafe SVG attribute")


def validate_manifest(manifest, files):
    require(isinstance(manifest, dict) and set(manifest) <= ALLOWED_ROOT_FIELDS,
            "Unexpected portable manifest field")
    require(manifest.get("$schema") == SCHEMA, "Incorrect Agent Plugins schema")
    require(manifest.get("name") == "gridfinity-workshop", "Incorrect stable identifier")
    require(isinstance(manifest.get("version"), str) and SEMVER.fullmatch(manifest["version"]),
            "Version must be SemVer")
    limited_text(manifest.get("description"), "description", 4000)
    author = manifest.get("author", {})
    require(isinstance(author, dict) and set(author) <= {"name", "email", "url"}, "Invalid author")
    limited_text(author.get("name"), "author.name", 120)
    https_url(author.get("url"), "author.url")
    https_url(manifest.get("homepage"), "homepage")
    https_url(manifest.get("repository"), "repository")
    require(manifest.get("license") == "MIT", "Expected MIT license")
    keywords = manifest.get("keywords", [])
    require(isinstance(keywords, list) and len(keywords) <= 25 and
            all(isinstance(k, str) and k.strip() for k in keywords), "Invalid keywords")
    extensions = manifest.get("extensions", {})
    require(set(extensions) == {"com.openai"}, "Unexpected plugin extension")
    settings = extensions["com.openai"]
    require(set(settings) <= {"interface", "requires_local_executor", "publication"},
            "Unexpected OpenAI component (MCP and hooks are not permitted)")
    require(settings.get("requires_local_executor") is True, "Local execution declaration required")
    interface = settings["interface"]
    allowed = {"displayName", "shortDescription", "longDescription", "developerName", "category",
               "capabilities", "websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL",
               "defaultPrompt", "brandColor", "brandColorDark", "composerIcon", "logo"}
    require(set(interface) <= allowed, "Unexpected listing field")
    for field, limit in {"displayName": 30, "shortDescription": 30, "longDescription": 4000,
                         "developerName": 80, "category": 80}.items():
        limited_text(interface.get(field), field, limit)
    require(interface["category"] == "Productivity", "Unexpected category")
    capabilities = interface.get("capabilities", [])
    require(isinstance(capabilities, list) and len(capabilities) <= 20, "Invalid capabilities")
    for value in capabilities:
        limited_text(value, "capability", 120)
    for field in ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL"):
        https_url(interface.get(field), field)
    prompts = interface["defaultPrompt"]
    require(isinstance(prompts, list) and 1 <= len(prompts) <= 3 and
            len(set(prompts)) == len(prompts), "Include 1–3 unique starter prompts")
    for prompt in prompts:
        limited_text(prompt, "starter prompt", 128)
        require("@" not in prompt, "Do not include plugin mentions in starter prompts")
    for field in ("brandColor", "brandColorDark"):
        require(re.fullmatch(r"#[0-9A-Fa-f]{6}", interface[field]), f"Invalid {field}")
    for field in ("composerIcon", "logo"):
        path = interface[field]
        require(path.startswith("./") and valid_path(path[2:]) and path[2:] in files,
                f"Missing packaged {field}: {path}")
        validate_icon(files[path[2:]])
    require(set(settings.get("publication", {})) <= {"release_notes"}, "Unexpected publication field")


def validate_files(files, expected_skill):
    require(set(files) == set(PLUGIN_FILES) | set(expected_skill),
            "Plugin package file inventory differs from canonical skill")
    require(all(valid_path(path) for path in files), "Unsafe ZIP member path")
    require(all(files[path] == data for path, data in expected_skill.items()),
            "Packaged skill differs from the standalone skill")
    manifest = json.loads(files["plugin.json"])
    validate_manifest(manifest, files)
    for name in ("SKILL.md", "LICENSE", "agents/openai.yaml", "scripts/setup_env.sh"):
        require(SKILL_PREFIX + name in files, f"Missing skill component: {name}")
    return manifest


def read_tracked(commit, path):
    git = ["git", "-C", str(ROOT)]
    entry = subprocess.check_output(git + ["ls-tree", commit, "--", path], text=True).strip()
    require(entry and entry.split()[0] in ("100644", "100755"), f"Not a tracked regular file: {path}")
    return subprocess.check_output(git + ["show", f"{commit}:{path}"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    parser.add_argument("--ref", default="HEAD", help="Committed Git ref (default HEAD)")
    parser.add_argument("--release-tag", default="", help="Use a SemVer release tag as plugin version; otherwise keep manifest version")
    args = parser.parse_args()
    commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse",
                                      "--verify", "--end-of-options", args.ref + "^{commit}"], text=True).strip()
    destination = args.out.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / "gridfinity-workshop-plugin.zip"
    with tempfile.TemporaryDirectory() as scratch:
        subprocess.run([sys.executable, str(ROOT / "tools/build_release_zip.py"),
                        "--out", scratch, "--ref", commit], check=True)
        with zipfile.ZipFile(Path(scratch) / "gridfinity-workshop.zip") as standalone:
            skill = {SKILL_PREFIX + z.filename.removeprefix("gridfinity-workshop/"): standalone.read(z)
                     for z in standalone.infolist() if not z.is_dir()}
            modes = {SKILL_PREFIX + z.filename.removeprefix("gridfinity-workshop/"):
                     (z.external_attr >> 16) & 0o777 for z in standalone.infolist() if not z.is_dir()}
    files = {name: read_tracked(commit, source) for name, source in PLUGIN_FILES.items()}
    manifest = json.loads(files["plugin.json"])
    if args.release_tag:
        version = args.release_tag.removeprefix("v")
        if SEMVER.fullmatch(version):
            manifest["version"] = version
        else:
            print("Non-SemVer release tag; keeping source manifest version.", file=sys.stderr)
    files["plugin.json"] = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    files.update(skill)
    manifest = validate_files(files, skill)
    # Fixed ZIP metadata and sorted file names make repeated builds byte-identical.
    # The underlying skill contents come from git archive at the exact selected commit.
    with tempfile.NamedTemporaryFile(dir=destination, suffix=".zip", delete=False) as temp:
        temporary = Path(temp.name)
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as output:
            for name in sorted(files):
                info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | (modes.get(name, 0o644) or 0o644)) << 16
                output.writestr(info, files[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        with zipfile.ZipFile(temporary) as package:
            require(package.testzip() is None, "Plugin ZIP CRC failure")
            names = package.namelist()
            require(len(names) == len(set(names)), "Duplicate ZIP members")
            actual = {name: package.read(name) for name in names}
            require(actual == files, "ZIP bytes differ from validated input")
            validate_files(actual, skill)
        temporary.replace(archive)
    finally:
        temporary.unlink(missing_ok=True)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (destination / "PLUGIN-SHA256SUMS.txt").write_text(f"{digest}  {archive.name}\n", encoding="ascii")
    print(f"Validated plugin {manifest['name']} {manifest['version']} ({len(files)} files, {archive.stat().st_size} bytes)")
    print(f"SHA-256: {digest}")


if __name__ == "__main__":
    main()
