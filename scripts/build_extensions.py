#!/usr/bin/env python3
"""Package the shared extension for Chromium and Firefox using only Python 3."""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "chrome-extension"
DIST = ROOT / "dist"
TARGETS = ("chrome", "firefox")


def manifest_for(target):
    manifest = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))
    if target == "firefox":
        worker = manifest["background"]["service_worker"]
        manifest["background"] = {"scripts": ["shared/fonts-catalog.js", worker]}
        manifest["browser_specific_settings"] = {
            "gecko_android": {"strict_min_version": "142.0"},
            "gecko": {
                "id": "hanzi-font-replacer@wadidaww.github.io",
                "strict_min_version": "140.0",
                "data_collection_permissions": {"required": ["none"]},
            }
        }
    return manifest


def package_files(target):
    manifest = manifest_for(target)
    yield "manifest.json", (json.dumps(manifest, indent=2) + "\n").encode()
    for pattern in ("background.js", "content.js", "shared/*.js", "popup/*.html",
                    "popup/*.css", "popup/*.js", "icons/*.png", "fonts/*.woff2"):
        for path in sorted(SOURCE.glob(pattern)):
            data = path.read_bytes()
            if path.suffix in {".js", ".css", ".html"}:
                data = data.replace(b"\r\n", b"\n")
            yield path.relative_to(SOURCE).as_posix(), data


def build(target, output):
    # Fixed timestamps and no recompression of WOFF2 keep rebuilds byte-identical.
    path = output / f"hanzi-font-replacer-{target}-extension.zip"
    output.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "w") as archive:
        for name, data in package_files(target):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_STORED)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DIST)
    args = parser.parse_args()
    for browser in TARGETS:
        print(build(browser, args.output))
