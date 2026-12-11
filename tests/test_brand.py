"""vs brand: brand folders, one task + project + session per ad, the board, reopening, and the Codex manifest.

Sessions are opened through VS_TERMINAL_CMD (a fake terminal that records what it was asked to run) or printed,
so no real Claude Code / Codex session starts.

Run: python3 -m unittest tests.test_brand -v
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


class BrandTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="vs-brand-"))
        cls.term = cls.tmp / "term.sh"
        cls.log = cls.tmp / "launched.txt"
        cls.term.write_text(f"#!/bin/bash\necho \"$@\" >> {cls.log}\n")
        cls.term.chmod(0o755)
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "TMUX")}
        cls.env = {**env, "VS_BRANDS": str(cls.tmp / "brands"), "VS_TERMINAL_CMD": str(cls.term)}
        cls.vs("brand", "new", "Acme Shoes", "--prefix", "AC")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def vs(cls, *args, ok=True, cwd=None, env=None):
        p = subprocess.run([str(VS), *map(str, args)], capture_output=True, text=True, cwd=cwd or cls.tmp,
                           env={**cls.env, **(env or {})})
        if ok and p.returncode != 0:
            raise AssertionError(f"vs {' '.join(map(str, args))}\n{p.stdout}\n{p.stderr[-2000:]}")
        return p

    def brand(self):
        return self.tmp / "brands" / "Acme Shoes"

    def test_brand_folder_has_workspace_rules_and_meta(self):
        d = self.brand()
        for f in ("brand.json", "AGENTS.md", "CLAUDE.md", "video-studio/style/brand.md", "video-studio/history"):
            self.assertTrue((d / f).exists(), f)
        self.assertEqual(json.loads((d / "brand.json").read_text())["prefix"], "AC")
        self.assertIn("vs lessons brief --brand 'Acme Shoes'", (d / "AGENTS.md").read_text())
        self.assertIn("Acme Shoes", self.vs("brand", "list").stdout)
        self.assertNotEqual(self.vs("brand", "new", "Acme Shoes", ok=False).returncode, 0)

    def test_job_makes_task_project_and_opens_its_own_session(self):
        p = self.vs("brand", "job", "acme shoes", "Spring sale UGC ad. 30 s, three hooks.", "--host", "claude",
                    "--json")
        info = json.loads(p.stdout.strip().splitlines()[-1])
        code = info["code"]
        self.assertRegex(code, r"^AC\d{4}$")
        pd = Path(info["project"])
        self.assertEqual((pd / "brief.md").read_text().strip(), "Spring sale UGC ad. 30 s, three hooks.")
        script = Path(info["start"]).read_text()
        self.assertIn(f"claude --session-id {info['session_id']}", script)
        self.assertIn(str(self.brand()), script)                       # the session runs in the brand folder
        self.assertIn(f"vs task resume {code}", Path(info["prompt"]).read_text())
        self.assertIn(info["start"], self.log.read_text())            # the terminal was asked to run it
        t = json.loads((self.brand() / "video-studio" / "history" / f"{code}.json").read_text())
        self.assertEqual((t["client"], t["sessions"][-1]["id"]), ("Acme Shoes", info["session_id"]))
        board = self.vs("brand", "jobs", "Acme Shoes").stdout
        self.assertIn(code, board)
        self.vs("brand", "open", code)
        self.assertIn("resume-session.sh", self.log.read_text().splitlines()[-1])
        self.assertIn(f"claude --resume {info['session_id']}", (pd / "work" / "resume-session.sh").read_text())

    def test_codex_host_dot_brand_and_print(self):
        p = self.vs("brand", "job", ".", "Founder story ad", "--host", "codex", "--open", "print", "--json",
                    cwd=self.brand() / "video-studio")
        info = json.loads(p.stdout.strip().splitlines()[-1])
        self.assertEqual(info["host"], "codex")
        self.assertIsNone(info["session_id"])
        self.assertIn(f'codex -C {self.brand()}'.replace(str(self.brand()), "'" + str(self.brand()) + "'"),
                      Path(info["start"]).read_text())
        self.assertIn("bash ", p.stdout)                               # printed, not launched
        a, b = (json.loads(self.vs("brand", "job", "Acme Shoes", x, "--open", "none", "--json").stdout
                           .strip().splitlines()[-1])["code"] for x in ("ad one", "ad two"))
        self.assertEqual(int(b[2:]), int(a[2:]) + 1)                    # codes count up

    def test_rerun_with_an_existing_code_keeps_its_brief(self):
        info = json.loads(self.vs("brand", "job", "Acme Shoes", "Original brief", "--open", "none", "--json")
                          .stdout.strip().splitlines()[-1])
        p = self.vs("brand", "job", "Acme Shoes", "Another brief", "--code", info["code"].lower(), ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual((Path(info["project"]) / "brief.md").read_text().strip(), "Original brief")

    def test_second_brand_with_same_letters_gets_its_own_codes(self):
        self.vs("brand", "new", "Acorn \"Nuts\" Ltd's")
        meta = json.loads((self.tmp / "brands" / "Acorn \"Nuts\" Ltd's" / "brand.json").read_text())
        self.assertNotEqual(meta["prefix"], "AC")
        self.vs("brand", "new", "Acme Two", "--prefix", "AC")          # forced clash: open must not guess
        a = json.loads(self.vs("brand", "job", "Acme Shoes", "one", "--code", "AC0900", "--open", "none",
                               "--json").stdout.strip().splitlines()[-1])
        self.vs("brand", "job", "Acme Two", "two", "--code", "AC0900", "--open", "none")
        p = self.vs("brand", "open", "AC0900", "--open", "print", ok=False)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("Acme Two", p.stderr)
        self.assertIn(str(Path(a["project"]) / "work" / "resume-session.sh"), p.stderr)

    def test_macos_terminal_quotes_paths_with_spaces(self):
        import sys
        from unittest import mock
        sys.path.insert(0, str(ROOT / "plugins" / "video-studio" / "tools"))
        import brand
        with mock.patch.object(brand.sys, "platform", "darwin"), \
                mock.patch.object(brand.shutil, "which", lambda x: "/usr/bin/osascript"), \
                mock.patch.dict(os.environ, {"VS_TERMINAL_CMD": ""}), \
                mock.patch.object(brand.subprocess, "run") as run:
            brand.launch('/Users/me/VideoStudio/Acme "Co"/start-session.sh', "AC0001", "auto")
        script = run.call_args[0][0][2]
        self.assertIn('"bash " & quoted form of "/Users/me/VideoStudio/Acme \\"Co\\"/start-session.sh"', script)

    def test_codex_manifest_matches_the_plugin(self):
        cl = json.loads((ROOT / "plugins/video-studio/.claude-plugin/plugin.json").read_text())
        cx = json.loads((ROOT / "plugins/video-studio/.codex-plugin/plugin.json").read_text())
        self.assertEqual((cx["name"], cx["version"]), (cl["name"], cl["version"]))
        self.assertEqual(cx["skills"], "./skills")
        self.assertTrue((ROOT / "plugins/video-studio/skills/brand-studio/SKILL.md").exists())

    def test_session_start_hook_under_codex_links_vs_and_names_the_brand(self):
        home = self.tmp / "home"
        env = {**self.env, "HOME": str(home), "PLUGIN_ROOT": str(ROOT / "plugins/video-studio")}
        env.pop("CLAUDE_ENV_FILE", None)
        env.pop("CLAUDE_PLUGIN_ROOT", None)
        p = subprocess.run(["bash", str(ROOT / "plugins/video-studio/hooks/session-start.sh")], capture_output=True,
                           text=True, env=env, cwd=self.brand())
        self.assertTrue((home / ".local" / "bin" / "vs").is_symlink())
        self.assertIn("Acme Shoes brand folder", p.stdout)


if __name__ == "__main__":
    unittest.main()
