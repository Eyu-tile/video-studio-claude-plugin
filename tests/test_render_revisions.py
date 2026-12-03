"""Revision renders that only remove shots (vs render --since auto). Needs ffmpeg.

Removing shots from the middle of an edit leaves nothing new to encode: the render must join the old
picture's start and end, with the right length and frame count, and every frame must match a full render.

Run: python3 -m unittest tests.test_render_revisions -v
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VS = ROOT / "plugins" / "video-studio" / "bin" / "vs"


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-v", "error", *map(str, args)], check=True)


def frames(video):
    """Every frame as a small grey image (numpy array, frames x 36 x 64)."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", "scale=64:36", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, 36, 64).astype(float)


class RevisionRenderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="vs-rev-"))
        self.env = {**os.environ, "VS_HASH_CACHE": str(self.tmp / "h.json")}
        for name, src in (("a", "testsrc2=s=320x180:r=25:d=6"), ("b", "testsrc=s=320x180:r=25:d=6"),
                          ("c", "smptebars=s=320x180:r=25:d=6")):
            ff("-f", "lavfi", "-i", src, "-f", "lavfi", "-i", "sine=f=440:d=6", "-c:v", "libx264", "-pix_fmt",
               "yuv420p", "-c:a", "aac", "-shortest", self.tmp / f"{name}.mp4")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def render(self, name, segs, folder, *extra):
        folder.mkdir(exist_ok=True)
        edl = self.tmp / f"{name}.json"
        edl.write_text(json.dumps({"segments": segs}))
        p = subprocess.run([str(VS), "render", str(edl), "-o", str(folder / f"{name}.mp4"), *extra],
                           capture_output=True, text=True, env=self.env)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return folder / f"{name}.mp4", p.stdout + p.stderr

    def test_removing_middle_shots_joins_the_old_picture(self):
        t = self.tmp
        seg = lambda n, a, b, **k: {"src": str(t / f"{n}.mp4"), "start": a, "end": b, **k}  # noqa: E731
        v1 = [seg("a", 0, 2), seg("c", 0, 1.5, mute=True), seg("b", 1, 2.5, mute=True), seg("b", 0, 1, mute=True)]
        v2 = [seg("a", 0, 2), seg("b", 0, 1, mute=True)]
        out = t / "out"
        self.render("v1", v1, out)
        new, log = self.render("v2", v2, out)
        self.assertIn("shots removed", log)
        full, _ = self.render("v2_full", v2, t / "full", "--since", "none")
        a, b = frames(new), frames(full)
        self.assertEqual(len(a), len(b))
        # copied frames come from the earlier encode, so allow encoder noise; a wrong shot differs by far more
        worst = max(float(abs(x - y).mean()) for x, y in zip(a, b))
        self.assertLess(worst, 4.0)


if __name__ == "__main__":
    unittest.main()
