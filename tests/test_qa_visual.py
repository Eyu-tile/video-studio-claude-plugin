"""`vs qa visual` on rendered synthetic edits (needs ffmpeg).

A bad edit carries every planted problem (black picture, a frozen video shot, the same footage twice,
b-roll under the brand minimum) and must FAIL with each named at its shot; a clean edit must PASS and
still produce the sheets, board and review for the agent to look at.

Run: python3 -m unittest tests.test_qa_visual -v
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VS = ROOT / "plugins" / "video-studio" / "cli" / "vs"


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-v", "error", *map(str, args)], check=True)


class QaVisualTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vs-qav-"))
        cls.ws = cls.tmp / "video-studio"
        raw = cls.tmp / "raw"
        raw.mkdir(parents=True)
        cls.env = {**os.environ, "VS_WORKSPACE": str(cls.ws), "VS_HASH_CACHE": str(cls.tmp / "h.json")}
        for name, src in (("moving_a", "testsrc2=s=320x180:r=25:d=6"), ("moving_b", "testsrc=s=320x180:r=25:d=6"),
                          ("black", "color=c=black:s=320x180:r=25:d=6"), ("still", "color=c=0x3366aa:s=320x180:r=25:d=6")):
            ff("-f", "lavfi", "-i", src, "-f", "lavfi", "-i", "sine=f=440:d=6", "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-shortest", raw / f"{name}.mp4")
        cls.raw = raw

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def vs(self, *args, ok=True):
        p = subprocess.run([str(VS), *map(str, args)], capture_output=True, text=True, env=self.env, cwd=self.tmp)
        if ok and p.returncode != 0:
            raise AssertionError(f"vs {' '.join(map(str, args))}\n{p.stdout}\n{p.stderr[-3000:]}")
        return p

    def render(self, name, segs):
        edl = self.tmp / f"{name}.json"
        edl.write_text(json.dumps({"segments": segs}))
        out = self.tmp / f"{name}.mp4"
        self.vs("render", edl, "-o", out)
        return edl, out

    def test_bad_edit_fails_with_every_problem(self):
        r = self.raw
        edl, video = self.render("bad", [
            {"src": str(r / "moving_a.mp4"), "start": 0, "end": 2},
            {"src": str(r / "black.mp4"), "start": 0, "end": 1.5, "mute": True},          # black picture
            {"src": str(r / "still.mp4"), "start": 0, "end": 2.5, "mute": True},          # frozen video
            {"src": str(r / "moving_a.mp4"), "start": 1, "end": 3},                        # same footage again
            {"src": str(r / "moving_b.mp4"), "start": 0, "end": 1.0, "mute": True}])      # b-roll too short
        lib = self.ws / "style"
        lib.mkdir(parents=True)
        (lib / "lessons.json").write_text(json.dumps({"version": 1, "lessons": [
            {"id": "L1", "rule": "b-roll at least 2 s", "check": {"broll_min": 2}, "must": True, "status": "active"}]}))
        out = self.tmp / "qa_bad"
        p = self.vs("qa", "visual", edl, "--video", video, "-o", out, ok=False)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        rep = json.loads((out / "report.json").read_text())
        msgs = {(f["level"], f["shot"], f["msg"].split()[0]) for f in rep["findings"]}
        self.assertIn(("FAIL", 2, "black"), msgs)
        self.assertIn(("FAIL", 3, "picture"), msgs)                 # frozen
        self.assertIn(("FAIL", 4, "same"), msgs)
        self.assertIn(("FAIL", 5, "b-roll"), msgs)                  # MUST lesson -> FAIL
        self.assertEqual(rep["min_broll"], 2)
        for i in range(1, 6):
            self.assertTrue((out / f"shot_{i:02d}.jpg").exists())
        self.assertTrue((out / "board.jpg").exists())
        self.assertIn("does the picture show what is said", (out / "review.md").read_text())
        (lib / "lessons.json").unlink()

    def test_clean_edit_passes(self):
        r = self.raw
        edl, video = self.render("good", [
            {"src": str(r / "moving_a.mp4"), "start": 0, "end": 2},
            {"src": str(r / "moving_b.mp4"), "start": 0, "end": 2.5, "mute": True},
            {"src": str(r / "moving_a.mp4"), "start": 3, "end": 5}])
        tx = self.tmp / "tx.json"
        tx.write_text(json.dumps({"words": [{"w": "hello", "s": 0.2, "e": 0.6}, {"w": "world", "s": 2.4, "e": 2.9}]}))
        out = self.tmp / "qa_good"
        p = self.vs("qa", "visual", edl, "--video", video, "--transcript", tx, "--min-broll", "2", "-o", out)
        self.assertIn("PASS", p.stdout)
        rows = json.loads((out / "report.json").read_text())["shots"]
        self.assertEqual([r["said"] for r in rows], ["hello", "world", ""])
        self.assertEqual([r["broll"] for r in rows], [False, True, False])

    def test_short_broll_without_must_is_a_warning(self):
        r = self.raw
        edl, video = self.render("short", [
            {"src": str(r / "moving_a.mp4"), "start": 0, "end": 2},
            {"src": str(r / "moving_b.mp4"), "start": 0, "end": 1.0, "mute": True}])
        p = self.vs("qa", "visual", edl, "--video", video, "--min-broll", "3", "-o", self.tmp / "qa_short")
        self.assertEqual(p.returncode, 0)
        self.assertIn("WARN  shot 2: b-roll 1.00s", p.stdout)

    def test_default_output_is_next_to_the_edl(self):
        # the skills run `vs qa visual $P/work/edl.json ...` from the workspace root: the sheets belong in the
        # project's work/, not in a work/ folder wherever the command happened to run (shared by every project)
        r = self.raw
        edl, video = self.render("where", [{"src": str(r / "moving_a.mp4"), "start": 0, "end": 2}])
        proj_work = self.tmp / "projects" / "p1" / "work"
        proj_work.mkdir(parents=True)
        moved = proj_work / "edl.json"
        moved.write_text(edl.read_text())
        self.vs("qa", "visual", moved.relative_to(self.tmp), "--video", video)
        self.assertTrue((proj_work / "qa_visual" / "board.jpg").exists())
        self.assertFalse((self.tmp / "work" / "qa_visual").exists())

    def test_repeat_warning_only_for_nearby_footage(self):
        r = self.raw
        long = r / "long.mp4"
        ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=50", "-c:v", "libx264", "-pix_fmt", "yuv420p", long)
        edl, video = self.render("parts", [
            {"src": str(r / "moving_a.mp4"), "start": 0, "end": 2},
            {"src": str(long), "start": 1, "end": 3, "mute": True},
            {"src": str(long), "start": 40, "end": 42, "mute": True},   # another part of the film: fine
            {"src": str(long), "start": 4, "end": 6, "mute": True}])    # right next to shot 2: a repeat
        p = self.vs("qa", "visual", edl, "--video", video, "-o", self.tmp / "qa_parts", ok=False)
        self.assertNotIn("shot 3: long.mp4 also used", p.stdout)
        self.assertIn("shot 4: long.mp4 also used as b-roll in shot 2", p.stdout)


if __name__ == "__main__":
    unittest.main()
