"""`vs add`: bringing the editor's own files into a project (no network).

Run: python3 -m unittest tests.test_assets_add -v
"""
import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VS = ROOT / "plugins" / "video-studio" / "cli" / "vs"


class AddTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="vs-add-"))
        self.env = {**os.environ, "VS_WORKSPACE": str(self.tmp / "video-studio")}
        self.vs("new", "launch")
        self.kit = self.tmp / "brand kit"
        self.kit.mkdir()
        (self.kit / "look.cube").write_text("LUT_3D_SIZE 2\n" + "0 0 0\n" * 8)
        (self.kit / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 64)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def vs(self, *args):
        p = subprocess.run([str(VS), *map(str, args)], capture_output=True, text=True, env=self.env, cwd=self.tmp)
        if p.returncode != 0:
            raise AssertionError(f"vs {' '.join(map(str, args))}\n{p.stdout}\n{p.stderr[-3000:]}")
        return p

    def test_adding_the_same_files_again_makes_no_copies(self):
        z = self.tmp / "kit.zip"
        with zipfile.ZipFile(z, "w") as zf:
            zf.write(self.kit / "look.cube", "brand kit/look.cube")
        for _ in range(2):
            self.vs("add", self.kit, "--project", "launch")
            self.vs("add", z, "--project", "launch")
        assets = self.tmp / "video-studio" / "projects" / "launch" / "assets"
        self.assertEqual(sorted(p.name for p in (assets / "luts").iterdir()), ["look.cube"])
        # a different file with the same name still gets its own numbered name
        (self.kit / "look.cube").write_text("LUT_3D_SIZE 2\n" + "1 1 1\n" * 8)
        self.vs("add", self.kit / "look.cube", "--project", "launch")
        self.assertEqual(sorted(p.name for p in (assets / "luts").iterdir()), ["look.cube", "look_1.cube"])


if __name__ == "__main__":
    unittest.main()
