"""`vs eval` (list / prepare / score / compare) with hand-made edits standing in for the agent. Needs ffmpeg + numpy.

Run: python3 -m unittest tests.test_eval -v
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


class EvalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vs-eval-"))
        cls.env = {**os.environ, "VS_HASH_CACHE": str(cls.tmp / "h.json")}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def vs(self, *args, ok=True):
        p = subprocess.run([str(VS), *map(str, args)], capture_output=True, text=True, env=self.env)
        if ok and p.returncode != 0:
            raise AssertionError(f"vs {' '.join(map(str, args))}\n{p.stdout}\n{p.stderr[-3000:]}")
        return p

    def edit(self, run, segs):
        """Play the agent: write the EDL and render it as out/final.mp4."""
        proj = run / "video-studio" / "projects" / "match-reference"
        raw = proj / "raw"
        edl = proj / "work" / "edl.json"
        edl.write_text(json.dumps({"segments": [{"src": str(raw / n), "start": a, "end": b, "mute": True} for n, a, b in segs]}))
        self.vs("render", edl, "-o", proj / "out" / "final.mp4", "--since", "none")

    def test_list_prepare_score_compare(self):
        self.assertIn("match-reference", self.vs("eval", "list").stdout)
        good, bad = self.tmp / "run_good", self.tmp / "run_bad"
        for run in (good, bad):
            self.vs("eval", "prepare", "-o", run, "--only", "match-reference")
            proj = run / "video-studio" / "projects" / "match-reference"
            self.assertTrue((proj / "raw" / "reference.mp4").exists())
            self.assertIn("out/final.mp4", (proj / "brief.md").read_text())
            b = json.loads((run / "batch.json").read_text())
            self.assertEqual([i["code"] for i in b["items"]], ["match-reference"])   # ready for vs batch run
        # a good edit: ten 1 s shots alternating the four clips (the reference's pace)
        self.edit(good, [(f"shot_{i % 4 + 1}.mp4", 0.5, 1.5) for i in range(10)])
        # a bad edit: one 10 s shot, and it uses the reference footage
        self.edit(bad, [("reference.mp4", 0, 10)])
        g = json.loads(self.vs("eval", "score", good, "--json").stdout)
        self.assertEqual(g["score"], 100, json.dumps(g["cases"][0]["checks"], indent=1))
        b = json.loads(self.vs("eval", "score", bad, "--json").stdout)
        failed = {r["check"] for r in b["cases"][0]["checks"] if not r["ok"]}
        self.assertEqual(failed, {"match", "avoids"}, json.dumps(b["cases"][0]["checks"], indent=1))
        self.assertTrue((bad / "scorecard.md").exists())
        cmp_ = self.vs("eval", "compare", good, bad, ok=False)
        self.assertEqual(cmp_.returncode, 1)
        self.assertIn("REGRESSION match-reference: match now fails", cmp_.stdout)
        self.assertEqual(self.vs("eval", "compare", bad, good).returncode, 0)

    def test_missing_hand_in(self):
        run = self.tmp / "run_empty"
        self.vs("eval", "prepare", "-o", run, "--only", "match-reference")
        card = json.loads(self.vs("eval", "score", run, "--json").stdout)
        self.assertEqual(card["score"], 0)
        self.assertEqual(card["cases"][0]["checks"][0]["check"], "hand-in")


if __name__ == "__main__":
    unittest.main()
