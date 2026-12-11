"""`vs spend` (budget, check, log, outcome, recall, reuse, report) and its link from `vs gen done/fail`.

Run: python3 -m unittest tests.test_spend -v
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


class SpendTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="vs-spend-"))
        self.ws = self.tmp / "video-studio"
        (self.ws / "projects" / "launch" / "work" / "gen").mkdir(parents=True)
        (self.ws / "history").mkdir(parents=True)
        (self.ws / "history" / "AC0101.json").write_text(json.dumps({"code": "AC0101", "project": "launch",
                                                                     "client": "AcmeShoes"}))
        self.env = {**os.environ, "VS_WORKSPACE": str(self.ws)}
        self.ledger = self.ws / "library" / "AcmeShoes" / "generations.jsonl"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def vs(self, *args, ok=True):
        p = subprocess.run([str(VS), *map(str, args)], capture_output=True, text=True, env=self.env)
        if ok and p.returncode != 0:
            raise AssertionError(f"vs {' '.join(map(str, args))}\n{p.stdout}\n{p.stderr[-3000:]}")
        return p

    def rows(self):
        return [json.loads(x) for x in self.ledger.read_text().splitlines()]

    def test_budget_and_check(self):
        self.assertIn("no budget set", self.vs("spend", "budget", "--project", "launch").stdout)
        self.vs("spend", "budget", "--project", "launch", "--set", "100")
        self.vs("spend", "log", "--project", "launch", "--model", "soul_2", "--credits", "60", "--name", "hero")
        self.assertIn("spent 60 of 100 credits, 40 left", self.vs("spend", "budget", "--project", "launch").stdout)
        self.assertIn("ok: 30 credits fits", self.vs("spend", "check", "--project", "launch", "--need", "30").stdout)
        over = self.vs("spend", "check", "--project", "launch", "--need", "45", ok=False)
        self.assertEqual(over.returncode, 1)
        self.assertIn("OVER BUDGET", over.stdout)

    def test_unknown_project_is_not_created(self):
        p = self.vs("spend", "budget", "--project", "lanuch", "--set", "50", ok=False)
        self.assertIn("project lanuch not found", p.stderr)
        self.assertFalse((self.ws / "projects" / "lanuch").exists())

    def test_report_and_recall_without_scope_see_brand_ledgers(self):
        self.vs("spend", "log", "--project", "launch", "--model", "soul_2", "--credits", "12", "--name", "hero",
                "--prompt", "runner tying red laces at sunrise")
        self.assertTrue(self.ledger.exists())
        rep = self.vs("spend", "report").stdout
        self.assertIn("1 generations, 12 credits", rep)
        self.assertIn("hero", self.vs("spend", "recall", "red laces sunrise").stdout)

    def test_memory_recall_and_report(self):
        log = lambda *a: self.vs("spend", "log", "--project", "launch", *a)  # noqa: E731
        log("--model", "soul_2", "--credits", "8", "--name", "cake", "--prompt", "3D skin layers cross-section with a wart root",
            "--outcome", "rejected", "--why", "came out like cake blocks; use seedance with a frame reference")
        log("--model", "seedance_2_5", "--credits", "20", "--name", "layers", "--prompt",
            "3D skin layers cross-section, oil soaking down to the wart root", "--outcome", "kept")
        log("--model", "seedance_2_5", "--credits", "18", "--name", "kitchen", "--prompt", "mom in a kitchen holding the bottle")
        self.assertTrue(self.ledger.exists())                         # the brand ledger, via the task's client
        out = self.vs("spend", "recall", "skin cross-section wart root", "--project", "launch").stdout
        self.assertIn("KEPT", out)
        self.assertIn("REJECTED", out)
        self.assertIn("cake blocks", out)
        self.assertNotIn("kitchen", out.split("\n")[0])
        only = self.vs("spend", "recall", "skin layers", "--model", "soul_2", "--project", "launch").stdout
        self.assertIn("cake", only)
        self.assertNotIn("layers  (", only)                          # the seedance_2_5 generation is filtered out
        self.vs("spend", "outcome", "kitchen", "rejected", "--why", "wrong bottle label", "--project", "launch")
        self.assertEqual(next(r for r in self.rows() if r["name"] == "kitchen")["why"], "wrong bottle label")
        rep = self.vs("spend", "report", "--project", "launch").stdout
        self.assertIn("3 generations, 46 credits", rep)
        self.assertRegex(rep, r"seedance_2_5\s+2\s+38\s+1\s+1\s+50%")
        reuse = self.vs("spend", "reuse", "wart root soaking oil", "--project", "launch").stdout
        self.assertIn("layers", reuse)

    def test_import_catalogue_once(self):
        cat = self.tmp / "cat.jsonl"
        cat.write_text("\n".join(json.dumps(r) for r in [
            {"id": "j1", "model": "seedance_2_5", "name": "a", "notes": "bottle on a sink", "verdict": "use"},
            {"id": "j2", "model": "soul_2", "name": "b", "notes": "cake-like skin", "verdict": "reject"},
            {"id": "j3", "model": "kling3_0", "name": "c", "notes": "street"}]) + "\n")
        self.assertIn("imported 3", self.vs("spend", "import", cat, "--brand", "AcmeShoes").stdout)
        self.assertIn("imported 0", self.vs("spend", "import", cat, "--brand", "AcmeShoes").stdout)
        self.assertEqual([r["outcome"] for r in self.rows()], ["kept", "rejected", "pending"])

    def test_gen_done_and_fail_write_the_ledger(self):
        jobs = self.ws / "projects" / "launch" / "work" / "gen" / "v1.jobs.json"
        jobs.write_text(json.dumps({"jobs": [
            {"id": "broll1", "kind": "broll", "status": "todo", "needs": [], "prompt": "hands on a wooden stair"},
            {"id": "broll2", "kind": "broll", "status": "todo", "needs": [], "prompt": "knee sleeve close-up"}]}))
        self.vs("gen", "done", jobs, "broll1", "--url", "https://example.com/a.mp4", "--model", "seedance_2_5",
                "--credits", "12")
        self.vs("gen", "fail", jobs, "broll2", "--why", "extra fingers", "--credits", "12", "--model", "seedance_2_5")
        rows = {r["name"]: r for r in self.rows()}
        self.assertEqual((rows["broll1"]["outcome"], rows["broll1"]["credits"], rows["broll1"]["project"]),
                         ("kept", 12, "launch"))
        self.assertEqual((rows["broll2"]["outcome"], rows["broll2"]["why"]), ("rejected", "extra fingers"))
        self.assertIn("spent 24", self.vs("spend", "budget", "--project", "launch").stdout)


if __name__ == "__main__":
    unittest.main()
