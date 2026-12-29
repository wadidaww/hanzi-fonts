"""Check the two published ZIPs against a clean build and the shared assets."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


class ExtensionPackages(unittest.TestCase):
    def test_browser_packages(self):
        with tempfile.TemporaryDirectory() as output:
            subprocess.run(
                [sys.executable, str(ROOT / "scripts/build_extensions.py"), "--output", output],
                check=True,
            )
            for target in ("chrome", "firefox"):
                with self.subTest(target=target):
                    name = f"hanzi-font-replacer-{target}-extension.zip"
                    path = ROOT / "dist" / name
                    self.assertTrue(
                        path.read_bytes() == (Path(output) / name).read_bytes(),
                        f"Stale {name}. Run python3 scripts/build_extensions.py",
                    )
                    with ZipFile(path) as archive:
                        self.check_package(target, archive)

    def check_package(self, target, archive):
        self.assertIsNone(archive.testzip())
        manifest = json.loads(archive.read("manifest.json"))
        self.assertEqual(manifest["manifest_version"], 3)
        self.assertEqual(set(manifest["permissions"]), {"activeTab", "storage"})
        catalog = "shared/fonts-catalog.js"
        if target == "firefox":
            self.assertEqual(manifest["background"], {"scripts": [catalog, "background.js"]})
            gecko = manifest["browser_specific_settings"]["gecko"]
            self.assertTrue(gecko["id"])
            self.assertEqual(gecko["data_collection_permissions"]["required"], ["none"])
        else:
            self.assertEqual(manifest["background"], {"service_worker": "background.js"})
            self.assertNotIn("browser_specific_settings", manifest)

        files = set(archive.namelist())
        required = {"background.js", catalog, "popup/popup.css", "popup/popup.js",
                    manifest["action"]["default_popup"], *manifest["icons"].values()}
        for script in manifest["content_scripts"]:
            required.update(script["js"])
        self.assertFalse(required - files, required - files)
        fonts = {f"fonts/{file.name}" for file in (ROOT / "dist").glob("*.woff2")}
        self.assertTrue(fonts)
        self.assertEqual({name for name in files if name.endswith(".woff2")}, fonts)
        for font in fonts:
            self.assertIn(font, archive.read(catalog).decode())
            self.assertTrue(archive.read(font) == (ROOT / "dist" / Path(font).name).read_bytes(), font)


if __name__ == "__main__":
    unittest.main()
