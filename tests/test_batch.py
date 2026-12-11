"""`vs batch` (plan / setup / run / status / continue) with a stand-in for the `claude` command.

Run: python3 -m unittest tests.test_batch -v
"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VS = ROOT / "plugins" / "video-studio" / "cli" / "vs"

FAKE = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
prompt = args[args.index("-p") + 1]
sid = args[args.index("--resume") + 1] if "--resume" in args else "sess-" + str(abs(hash(prompt)) % 10000)
with open(os.environ["FAKE_LOG"], "a") as f:
    f.write(json.dumps({"args": args, "cwd": os.getcwd()}) + "\n")
fail = os.environ.get("FAKE_FAIL") and os.environ["FAKE_FAIL"] in prompt
print(json.dumps({"type": "result", "is_error": bool(fail), "result": "Plan written; need approval of the cut list.",
                  "session_id": sid, "total_cost_usd": 0.25}))
sys.exit(1 if fail else 0)
'''

BRIEF = """# Spring campaign

Intro text that is not an ad.

## Ad 1: Morning run
Runner laces up at sunrise. Hook: "I hated running."

## Ad 2: Office walk
Desk worker takes the stairs.

## Ad 3: Weekend hike
Family hike, product on every foot.
"""


class BatchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="vs-batch-"))
        self.ws = self.tmp / "video-studio"
        self.ws.mkdir()
        fake = self.tmp / "fake_claude"
        fake.write_text(FAKE.replace("#!/usr/bin/env python3", f"#!{sys.executable}", 1))
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        self.log = self.tmp / "calls.jsonl"
        self.env = {**os.environ, "VS_WORKSPACE": str(self.ws), "VS_CLAUDE_CMD": str(fake), "FAKE_LOG": str(self.log)}
        (self.tmp / "brief.md").write_text(BRIEF)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def vs(self, *args, ok=True, env=None):
        p = subprocess.run([str(VS), *map(str, args)], capture_output=True, text=True, env=env or self.env, cwd=self.tmp)
        if ok and p.returncode != 0:
            raise AssertionError(f"vs {' '.join(map(str, args))}\n{p.stdout}\n{p.stderr[-3000:]}")
        return p

    def calls(self):
        return [json.loads(x) for x in self.log.read_text().splitlines()] if self.log.exists() else []

    def test_plan_setup_run_status_continue(self):
        out = self.vs("batch", "plan", self.tmp / "brief.md", "--client", "AcmeShoes", "--prefix", "SP", "--name", "spring").stdout
        self.assertIn("3 ad(s)", out)
        bj = self.ws / "batch" / "spring" / "batch.json"
        b = json.loads(bj.read_text())
        self.assertEqual([i["code"] for i in b["items"]], ["SP01", "SP02", "SP03"])
        self.assertEqual(b["items"][0]["title"], "Ad 1: Morning run")
        self.assertIn("I hated running", (bj.parent / "briefs" / "SP01.md").read_text())

        self.vs("batch", "setup", bj)
        for it in b["items"]:
            self.assertTrue((self.ws / "projects" / it["project"] / "brief.md").exists())
            self.assertTrue((self.ws / "history" / f"{it['code']}.json").exists())
        self.vs("batch", "setup", bj)                                             # idempotent

        dry = self.vs("batch", "run", bj, "--dry-run").stdout
        self.assertIn("(dry run)", dry)
        self.assertEqual(self.calls(), [])

        env = {**self.env, "FAKE_FAIL": "Office walk"}
        self.vs("batch", "run", bj, "--parallel", "3", "--max-turns", "40", env=env)
        calls = self.calls()
        self.assertEqual(len(calls), 3)
        for c in calls:
            self.assertIn("--output-format", c["args"])
            self.assertEqual(c["args"][c["args"].index("--max-turns") + 1], "40")
            self.assertIn("FIRST approval gate", c["args"][c["args"].index("-p") + 1])
        b = json.loads(bj.read_text())
        st = {i["code"]: i["status"] for i in b["items"]}
        self.assertEqual(st, {"SP01": "plan: waiting for you", "SP02": "plan: failed", "SP03": "plan: waiting for you"})
        self.assertTrue(Path(b["items"][0]["runs"][0]["log"]).exists())

        board = self.vs("batch", "status", bj).stdout
        self.assertIn("SP02", board)
        self.assertIn("total run cost $0.75", board)

        self.vs("batch", "continue", bj, "SP01", "Approved: render the draft")
        last = self.calls()[-1]["args"]
        self.assertEqual(last[last.index("--resume") + 1], b["items"][0]["runs"][0]["session_id"])
        self.assertEqual(last[last.index("-p") + 1], "Approved: render the draft")

        self.vs("batch", "run", bj, "--only", "SP03", "--stage", "draft")
        self.assertIn("plan is approved", self.calls()[-1]["args"][self.calls()[-1]["args"].index("-p") + 1])

    def test_dashes_and_errors(self):
        doc = self.tmp / "d.txt"
        doc.write_text("First ad: a dog\nshots...\n---\nSecond ad: a cat\nmore\n")
        self.vs("batch", "plan", doc, "--prefix", "PT", "-o", self.tmp / "b.json")
        self.assertEqual(len(json.loads((self.tmp / "b.json").read_text())["items"]), 2)
        self.assertNotEqual(self.vs("batch", "run", self.tmp / "b.json", ok=False).returncode, 0)   # not set up
        empty = self.tmp / "e.md"
        empty.write_text("# Title only\n")
        self.assertNotEqual(self.vs("batch", "plan", empty, ok=False).returncode, 0)          # no ad with a brief

    def test_missing_claude_command_is_a_clear_error(self):
        self.vs("batch", "plan", self.tmp / "brief.md", "--prefix", "MC", "--name", "mc")
        bj = self.ws / "batch" / "mc" / "batch.json"
        self.vs("batch", "setup", bj)
        env = {**self.env, "VS_CLAUDE_CMD": str(self.tmp / "no-such-claude")}
        self.assertIn("(dry run)", self.vs("batch", "run", bj, "--dry-run", env=env).stdout)
        for args in (("run", bj), ("continue", bj, "MC01", "go")):
            p = self.vs("batch", *args, ok=False, env=env)
            self.assertNotEqual(p.returncode, 0)
            self.assertNotIn("Traceback", p.stderr)
            if args[0] == "run":
                self.assertIn("was not found", p.stderr)


if __name__ == "__main__":
    unittest.main()
