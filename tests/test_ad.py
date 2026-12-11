"""`vs ad` (from / split / info / render): hooks of one ad kept as a shared body plus openings. Needs ffmpeg.

Run: python3 -m unittest tests.test_ad -v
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


class AdTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vs-ad-"))
        cls.env = {**os.environ, "VS_HASH_CACHE": str(cls.tmp / "h.json")}
        for n, src in (("hook_a", "testsrc2=s=320x180:r=25:d=4"), ("hook_b", "smptebars=s=320x180:r=25:d=4"),
                       ("body1", "testsrc=s=320x180:r=25:d=4"), ("body2", "rgbtestsrc=s=320x180:r=25:d=4")):
            ff("-f", "lavfi", "-i", src, "-f", "lavfi", "-i", "sine=f=330:d=4", "-c:v", "libx264", "-pix_fmt",
               "yuv420p", "-c:a", "aac", "-shortest", cls.tmp / f"{n}.mp4")
        t = cls.tmp
        body = [{"src": str(t / "body1.mp4"), "start": 0, "end": 2, "mute": True},
                {"src": str(t / "body2.mp4"), "start": 0, "end": 2, "mute": True}]
        vo = lambda at: {"file": str(t / "body1.mp4"), "at": at}  # noqa: E731
        cls.h1 = {"grade": "natural", "music": {"file": str(t / "body2.mp4"), "gain_db": -20},
                  "segments": [{"src": str(t / "hook_a.mp4"), "start": 0, "end": 1.5}] + body,
                  "texts": [{"text": "Hook A", "start": 0, "end": 1.5}, {"text": "Body title", "start": 2.0, "end": 3.0}],
                  "tracks": [{"name": "vo", "gain_db": 0, "clips": [vo(1.5), {**vo(0.0), "file": str(t / "hook_a.mp4")}]}]}
        cls.h2 = {"grade": "natural", "music": {"file": str(t / "body2.mp4"), "gain_db": -18},
                  "segments": [{"src": str(t / "hook_b.mp4"), "start": 0, "end": 2.5}] + body,
                  "texts": [{"text": "Hook B", "start": 0, "end": 2.5}, {"text": "Body title", "start": 3.005, "end": 4.0}],
                  "tracks": [{"name": "vo", "gain_db": 0, "clips": [vo(2.5)]}]}
        for n, e in (("h1", cls.h1), ("h2", cls.h2)):
            (t / f"ad_{n}.edl.json").write_text(json.dumps(e))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def vs(self, *args, ok=True):
        p = subprocess.run([str(VS), *map(str, args)], capture_output=True, text=True, env=self.env, cwd=self.tmp)
        if ok and p.returncode != 0:
            raise AssertionError(f"vs {' '.join(map(str, args))}\n{p.stdout}\n{p.stderr[-3000:]}")
        return p

    def test_from_split_round_trip(self):
        t = self.tmp
        self.vs("ad", "from", t / "ad_h1.edl.json", t / "ad_h2.edl.json", "--names", "H1,H2", "--name", "ad", "-o", t / "ad.json")
        ad = json.loads((t / "ad.json").read_text())
        self.assertEqual(len(ad["body"]["segments"]), 2)
        self.assertEqual(ad["globals"], {"grade": "natural"})                       # music differs -> per hook
        self.assertEqual(ad["hooks"]["H2"]["globals"]["music"]["gain_db"], -18)
        self.assertEqual([x["text"] for x in ad["body"]["texts"]], ["Body title"])   # 5 ms apart: still shared
        self.assertAlmostEqual(ad["body"]["texts"][0]["start"], 0.5, places=3)
        self.assertEqual(len(ad["body"]["tracks"][0]["clips"]), 1)                   # the body VO clip
        self.assertEqual(len(ad["hooks"]["H1"]["tracks"][0]["clips"]), 1)            # H1's own hook line
        self.vs("ad", "split", t / "ad.json", "-o", t / "ads")
        for n, orig in (("h1", self.h1), ("h2", self.h2)):
            got = json.loads((t / "ads" / f"ad_{n}.edl.json").read_text())
            self.assertEqual(got["segments"], orig["segments"])
            self.assertEqual(got["music"], orig["music"])
            self.assertEqual(sorted(x["text"] for x in got["texts"]), sorted(x["text"] for x in orig["texts"]))
            body_title = next(x for x in got["texts"] if x["text"] == "Body title")
            self.assertAlmostEqual(body_title["start"], next(x for x in orig["texts"] if x["text"] == "Body title")["start"],
                                   delta=0.02)
            self.assertEqual(len(got["tracks"][0]["clips"]), len(orig["tracks"][0]["clips"]))
        self.assertIn("H2: 1 shots, 2.50s", self.vs("ad", "info", t / "ad.json").stdout)

    def test_body_fix_reaches_every_hook_and_render_reuses_the_body(self):
        t = self.tmp
        self.vs("ad", "from", t / "ad_h1.edl.json", t / "ad_h2.edl.json", "--names", "H1,H2", "--name", "fix", "-o", t / "fix.json")
        ad = json.loads((t / "fix.json").read_text())
        ad["body"]["segments"][1]["start"], ad["body"]["segments"][1]["end"] = 1.0, 3.0   # one body fix
        (t / "fix.json").write_text(json.dumps(ad))
        p = self.vs("ad", "render", t / "fix.json", "-o", t / "out", "--split-dir", t / "fixads")
        for n in ("h1", "h2"):
            e = json.loads((t / "fixads" / f"fix_{n}.edl.json").read_text())
            self.assertEqual((e["segments"][-1]["start"], e["segments"][-1]["end"]), (1.0, 3.0))
        self.assertTrue((t / "out" / "fix_H1.mp4").exists() and (t / "out" / "fix_H2.mp4").exists())
        self.assertIn("--since auto: reusing fix_H1.mp4", p.stdout + p.stderr)       # H2 re-encodes only its opening

    def test_rejects_unrelated_edits(self):
        t = self.tmp
        other = {"segments": [{"src": str(t / "hook_a.mp4"), "start": 0, "end": 1}]}
        (t / "other.json").write_text(json.dumps(other))
        p = self.vs("ad", "from", t / "ad_h1.edl.json", t / "other.json", "-o", t / "x.json", ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("share no ending shots", p.stderr)


if __name__ == "__main__":
    unittest.main()
