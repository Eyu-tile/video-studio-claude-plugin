"""`vs match`: how a draft differs from a reference, on synthetic videos (needs ffmpeg + numpy).

Run: python3 -m unittest tests.test_match -v
"""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VS = ROOT / "plugins" / "video-studio" / "cli" / "vs"
COLORS = ("red", "lime", "blue", "yellow", "magenta", "cyan", "white", "orange")


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-v", "error", *map(str, args)], check=True)


def cuts_video(path, colors, shot, tmp):
    """Hard cuts between solid colours every `shot` seconds (moving noise on top so there is motion)."""
    parts = []
    for i, c in enumerate(colors):
        p = tmp / f"{path.stem}_{i}.mp4"
        ff("-f", "lavfi", "-i", f"color=c={c}:s=160x90:r=25:d={shot}", "-vf", "noise=alls=40:allf=t",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", p)
        parts.append(p)
    lst = tmp / f"{path.stem}.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", path)


class MatchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vs-match-"))
        cls.ref = cls.tmp / "ref.mp4"
        cuts_video(cls.ref, COLORS, 1.0, cls.tmp)                                      # 8 shots of 1 s
        cls.similar = cls.tmp / "similar.mp4"
        cuts_video(cls.similar, tuple(reversed(COLORS)), 1.0, cls.tmp)                # same pace, other order
        cls.slow = cls.tmp / "slow.mp4"
        ff("-f", "lavfi", "-i", "color=c=gray:s=160x90:r=25:d=8", "-c:v", "libx264", "-pix_fmt", "yuv420p", cls.slow)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def match(self, draft):
        out = self.tmp / f"m_{draft.stem}.json"
        p = subprocess.run([str(VS), "match", str(self.ref), str(draft), "-o", str(out)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return json.loads(out.read_text()), p.stdout

    def test_same_pace_scores_high(self):
        res, _ = self.match(self.similar)
        self.assertGreaterEqual(res["score"], 85)
        self.assertGreaterEqual(res["reference"]["cuts"], 6)
        self.assertFalse([n for n in res["notes"] if n["area"] == "pace"])

    def test_static_draft_gets_concrete_notes(self):
        res, out = self.match(self.slow)
        self.assertLess(res["score"], 40)
        areas = {n["area"] for n in res["notes"]}
        self.assertTrue({"pace", "motion", "hook"} <= areas, areas)
        self.assertIn("no cuts at all", out)
        self.assertEqual(len(res["draft"]["windows"]), 6)

    def test_default_report_stays_in_the_project(self):
        # run from the workspace root like the skills do: the report goes beside --edl, or into the project's
        # work/ for a draft in out/, never into a work/ folder in the current directory
        proj = self.tmp / "projects" / "p1"
        (proj / "out").mkdir(parents=True)
        (proj / "work").mkdir()
        draft = proj / "out" / "draft.mp4"
        shutil.copy(self.similar, draft)
        p = subprocess.run([str(VS), "match", str(self.ref), "projects/p1/out/draft.mp4"], capture_output=True,
                           text=True, cwd=self.tmp)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertTrue((proj / "work" / "match.json").exists())
        self.assertFalse((self.tmp / "work").exists())

    def test_missing_file(self):
        p = subprocess.run([str(VS), "match", str(self.ref), str(self.tmp / "nope.mp4")], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)


if __name__ == "__main__":
    unittest.main()
